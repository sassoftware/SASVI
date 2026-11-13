# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Admin services call generated operations as typed bound methods.

`_AdminServiceBase` used to dispatch generated operations by string
(`self._call("get_all_strategies", ...)`) and built the async name by
concatenation, so a misspelled operation passed type checking and failed on a
tenant. A first pass bound each string site to its facade by AST, and a second
began moving services to `self._invoke(self._api.get_queue, ...)`, whose `ParamSpec` lets
mypy check the operation name, its keywords and their types.

Every admin service now calls the typed way and the string dispatchers are gone.
A typo stays impossible to ship only while three things hold, and this guards
them:

- no admin module names a generated operation in a string, whether as the first
  argument of a call or through ``getattr`` on a facade (a ``hasattr`` probe
  that only picks between two spelled-out calls needs a reason in
  ``_NAME_PROBES_ALLOWED``);
- every service that calls ``self._api.<operation>`` annotates
  ``_api: <Facade>API``, and nothing builds a bare ``_AdminServiceBase``, whose
  ``_api`` is ``Any`` and so checks nothing;
- ``_AdminServiceBase`` has no string dispatcher left to call.

`tests/type_checks/admin_typed_dispatch.py` holds the mypy half: it fails the
gate if a misspelled operation, a wrong keyword or a missing argument stops
being a type error.
"""

from __future__ import annotations

import ast
import pathlib
from dataclasses import dataclass

import pytest

import sasvi.api as raw
from sasvi.admin._base import _AdminServiceBase

_ADMIN = pathlib.Path(__file__).resolve().parent.parent / "src" / "sasvi" / "admin"

_FACADES: dict[str, type] = {
    name: getattr(raw, name)
    for name in dir(raw)
    if name.endswith("API") and isinstance(getattr(raw, name), type)
}

# Every public operation any facade exposes, sync and async.
_OPERATIONS = frozenset(
    name for facade in _FACADES.values() for name in vars(facade) if not name.startswith("_")
)

# The removed string dispatchers. One of them coming back would reopen the
# path a typo took to a tenant.
_REMOVED_DISPATCHERS = (
    "_operation",
    "_call",
    "_call_async",
    "_python_call",
    "_python_call_async",
    "_bind_many",
    "_bind_many_async",
    "_bind_one",
    "_bind_one_async",
)


# (module, operation) -> reason. A `hasattr` probe that picks between two typed
# calls is not dispatch, but it still names an operation in a string, so each
# one needs a reason here. An entry that stops matching fails the run.
_NAME_PROBES_ALLOWED: dict[tuple[str, str], str] = {
    ("_config.py", "get_config_detailed"): (
        "ConfigService._export_alerts calls get_config_detailed() when the facade has it "
        "and get_config() otherwise; both calls are spelled out, and AlertsAPI always "
        "has the detailed one, so the probe only ever picks a branch"
    ),
    ("_config.py", "get_config_detailed_async"): (
        "ConfigService._export_alerts_async is the twin of _export_alerts and probes for "
        "get_config_detailed_async the same way; both calls are spelled out"
    ),
}


@dataclass(frozen=True)
class _Problem:
    """One reason an admin module could ship an operation typo.

    Attributes:
        module: File name of the admin module.
        lineno: Line of the offending node.
        message: What is wrong.
    """

    module: str
    lineno: int
    message: str

    def __str__(self) -> str:
        """Return ``module:line: message``."""
        return f"{self.module}:{self.lineno}: {self.message}"


def _is_facade_receiver(expr: ast.expr) -> bool:
    """Say whether ``expr`` reads like a facade: ``self._api``, ``sand_api`` and so on.

    Args:
        expr: The first argument of a ``getattr`` call.

    Returns:
        ``True`` when the expression's last name ends in ``_api``.
    """
    if isinstance(expr, ast.Attribute):
        return expr.attr.endswith("_api")
    if isinstance(expr, ast.Name):
        return expr.id.endswith("_api")
    return False


def _string_dispatch(tree: ast.AST, module: str) -> list[_Problem]:
    """Find every place ``tree`` names a generated operation in a string.

    Args:
        tree: Parsed module.
        module: File name used in messages.

    Returns:
        One problem per site.
    """
    found: list[_Problem] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        callee = ast.unparse(node.func)
        if callee in {"getattr", "hasattr"} and len(node.args) >= 2:
            receiver, name = node.args[0], node.args[1]
            literal = name.value if isinstance(name, ast.Constant) else None
            if isinstance(literal, str) and literal in _OPERATIONS:
                if callee == "hasattr" and (module, literal) in _NAME_PROBES_ALLOWED:
                    continue
                found.append(
                    _Problem(
                        module,
                        node.lineno,
                        f"{callee}() resolves the operation {literal!r} by name; "
                        "call the bound facade method instead",
                    )
                )
            elif not isinstance(literal, str) and _is_facade_receiver(receiver):
                found.append(
                    _Problem(
                        module,
                        node.lineno,
                        f"{callee}({ast.unparse(receiver)}, ...) resolves a facade attribute "
                        "computed at runtime; call the bound facade method instead",
                    )
                )
            continue
        first = node.args[0] if node.args else None
        if (
            isinstance(first, ast.Constant)
            and isinstance(first.value, str)
            and first.value in _OPERATIONS
        ):
            found.append(
                _Problem(
                    module,
                    node.lineno,
                    f"{callee}() takes the operation {first.value!r} as a string; "
                    "pass the bound facade method to _invoke instead",
                )
            )
    return found


def _base_names(cls: ast.ClassDef) -> set[str]:
    """Return the source of each base class of ``cls``.

    Args:
        cls: The class definition.

    Returns:
        The base class expressions, unparsed.
    """
    return {ast.unparse(base) for base in cls.bases}


def _untyped_facades(tree: ast.AST, module: str) -> list[_Problem]:
    """Find services whose ``_api`` mypy would see as ``Any``.

    Args:
        tree: Parsed module.
        module: File name used in messages.

    Returns:
        One problem per untyped service or bare ``_AdminServiceBase``.
    """
    found: list[_Problem] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and ast.unparse(node.func) == "_AdminServiceBase":
            found.append(
                _Problem(
                    module,
                    node.lineno,
                    "a bare _AdminServiceBase has an untyped _api; subclass it and "
                    "annotate `_api: <Facade>API`",
                )
            )
        if not isinstance(node, ast.ClassDef) or node.name == "_AdminServiceBase":
            continue
        calls_api = any(
            isinstance(inner, ast.Attribute)
            and isinstance(inner.value, ast.Attribute)
            and inner.value.attr == "_api"
            and ast.unparse(inner.value.value) == "self"
            for inner in ast.walk(node)
        )
        if not calls_api or "_AdminServiceBase" not in _base_names(node):
            continue
        annotations = [
            ast.unparse(item.annotation)
            for item in node.body
            if isinstance(item, ast.AnnAssign)
            and isinstance(item.target, ast.Name)
            and item.target.id == "_api"
        ]
        if not any(annotation in _FACADES for annotation in annotations):
            found.append(
                _Problem(
                    module,
                    node.lineno,
                    f"{node.name} calls self._api.<operation> but does not annotate "
                    "`_api: <Facade>API`, so mypy checks none of those calls",
                )
            )
    return found


def _problems(source: str, module: str) -> list[_Problem]:
    """Run every check over one module.

    Args:
        source: Module source text.
        module: File name used in messages.

    Returns:
        The problems, in source order.
    """
    tree = ast.parse(source)
    problems = _string_dispatch(tree, module) + _untyped_facades(tree, module)
    return sorted(problems, key=lambda problem: problem.lineno)


def _admin_sources() -> dict[str, str]:
    """Return every admin module's source.

    Returns:
        Module file name to source text.
    """
    return {path.name: path.read_text(encoding="utf-8") for path in sorted(_ADMIN.glob("*.py"))}


def test_the_scan_sees_the_admin_services() -> None:
    """A guard that scans nothing passes for the wrong reason."""
    sources = _admin_sources()
    typed = [
        node
        for text in sources.values()
        for node in ast.walk(ast.parse(text))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr.startswith("_invoke")
    ]
    assert len(sources) >= 20, sorted(sources)
    assert len(typed) >= 150, len(typed)
    assert set(_FACADES) >= {"AlertsAPI", "DatahubAPI", "SandAPI"}
    assert {"get_queue", "get_queue_async", "get_shape_detailed"} <= _OPERATIONS


def test_no_admin_module_names_an_operation_in_a_string() -> None:
    """mypy cannot follow a string, so a misspelled name would reach a tenant."""
    problems = [
        str(problem)
        for module, text in _admin_sources().items()
        for problem in _problems(text, module)
    ]
    assert not problems, "admin operations reached by name:\n  " + "\n  ".join(problems)


def test_the_probe_allowlist_names_probes_that_still_exist() -> None:
    """A stale entry would excuse the next probe to reuse the name."""
    probes = {
        (module, node.args[1].value)
        for module, text in _admin_sources().items()
        for node in ast.walk(ast.parse(text))
        if isinstance(node, ast.Call)
        and ast.unparse(node.func) == "hasattr"
        and len(node.args) >= 2
        and isinstance(node.args[1], ast.Constant)
    }
    assert set(_NAME_PROBES_ALLOWED) <= probes
    assert all(reason.strip() for reason in _NAME_PROBES_ALLOWED.values())


@pytest.mark.parametrize("name", _REMOVED_DISPATCHERS)
def test_the_string_dispatchers_stay_removed(name: str) -> None:
    assert not hasattr(_AdminServiceBase, name)


_FIXTURE = """
class TypedProbe(_AdminServiceBase):
    _api: AlertsAPI

    def cases(self, name):
        self._invoke(self._api.get_queue, queue_id="q")
        self._call("get_queue", queue_id="q")
        self._dispatch("create_queue_async", body={})
        getattr(self._api, "get_queues")
        getattr(self._api, name)
        getattr(self._api, "_client", None)
        logger.info("get_queue failed")


class UntypedProbe(_AdminServiceBase):
    def cases(self):
        self._invoke(self._api.get_queue, queue_id="q")


class WrongAnnotationProbe(_AdminServiceBase):
    _api: Any

    def cases(self):
        self._invoke(self._api.get_queue, queue_id="q")


class HolderProbe:
    def __init__(self, *, datahub_api):
        self._datahub = _AdminServiceBase(api=datahub_api)


class FacadeFreeProbe(_AdminServiceBase):
    def cases(self):
        return self._helper()
"""


def _fixture_problems() -> dict[int, list[str]]:
    """Run the guard over the negative fixture.

    Returns:
        Fixture line number to the messages reported for that line.
    """
    found: dict[int, list[str]] = {}
    for problem in _problems(_FIXTURE, "fixture.py"):
        found.setdefault(problem.lineno, []).append(problem.message)
    return found


def _line(fragment: str) -> int:
    """Return the fixture line holding ``fragment``.

    Args:
        fragment: Text to find; must occur on exactly one line.

    Returns:
        The 1-based line number.
    """
    (line,) = [n for n, text in enumerate(_FIXTURE.splitlines(), start=1) if fragment in text]
    return line


def test_a_typed_call_is_clean() -> None:
    problems = _fixture_problems()
    assert _line("class TypedProbe") not in problems
    first_typed_call = _line("    _api: AlertsAPI") + 3
    assert "self._invoke(self._api.get_queue" in _FIXTURE.splitlines()[first_typed_call - 1]
    assert first_typed_call not in problems


def test_a_string_dispatcher_call_is_reported() -> None:
    (message,) = _fixture_problems()[_line('self._call("get_queue"')]
    assert "'get_queue' as a string" in message


def test_a_renamed_string_dispatcher_is_reported_too() -> None:
    """The check keys on the operation name, not on the helper's name."""
    (message,) = _fixture_problems()[_line("self._dispatch(")]
    assert "'create_queue_async' as a string" in message


def test_getattr_with_an_operation_name_is_reported() -> None:
    (message,) = _fixture_problems()[_line('getattr(self._api, "get_queues")')]
    assert "resolves the operation 'get_queues' by name" in message


def test_getattr_with_a_computed_name_on_a_facade_is_reported() -> None:
    (message,) = _fixture_problems()[_line("getattr(self._api, name)")]
    assert "computed at runtime" in message


def test_private_attributes_and_log_text_are_not_operations() -> None:
    problems = _fixture_problems()
    assert _line('getattr(self._api, "_client", None)') not in problems
    assert _line('logger.info("get_queue failed")') not in problems


def test_a_service_without_a_facade_annotation_is_reported() -> None:
    (message,) = _fixture_problems()[_line("class UntypedProbe")]
    assert "does not annotate `_api: <Facade>API`" in message


def test_an_annotation_that_is_not_a_facade_is_reported() -> None:
    (message,) = _fixture_problems()[_line("class WrongAnnotationProbe")]
    assert "UntypedProbe" not in message
    assert "WrongAnnotationProbe" in message


def test_a_bare_base_instance_is_reported() -> None:
    (message,) = _fixture_problems()[_line("_AdminServiceBase(api=datahub_api)")]
    assert "bare _AdminServiceBase" in message


def test_a_service_that_never_calls_the_facade_needs_no_annotation() -> None:
    assert _line("class FacadeFreeProbe") not in _fixture_problems()

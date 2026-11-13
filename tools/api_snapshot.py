# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Snapshot of the public names and signatures, to catch an accidental breaking change.

Nothing recorded what the SDK's public surface is. A renamed keyword, a
dropped method or a name that fell out of ``__all__`` passed every gate step,
and the first person to notice was a caller whose code stopped working.

``tests/snapshots/public_api.json`` records the surface in three sections:

* ``modules``: for each public module, every name in ``__all__`` with its kind.
  A function carries its signature. A class carries its bases, the signature of
  its ``__init__``, its own public methods, properties and annotated attributes,
  and the dunders it defines in its own source (``__exit__``, ``__iter__``). An
  enum carries its members, a typing alias its rendered value.
  ``sasvi.auth`` and ``sasvi.config`` define no ``__all__``, so their surface is the
  public classes and functions defined in the module itself.
* ``facades``: for each ``sasvi.api.*API`` class, method name to signature.
* ``types``: the names each ``sasvi.types.<service>`` module exports: the
  generated wire types and, for the four services that have them, the generated
  models. A baseline cut before these modules held the models has a ``models``
  section instead, the names each ``sasvi.models.<service>`` module exported;
  ``flatten`` still reads it, so removing that package shows up as a break.

A class lists only what it defines. What it inherits is recorded on the base,
and ``bases`` says which base that is, so removing ``Document.update`` shows up
once and not again under ``Alert``.

``python -m tools.api_snapshot --check`` compares the file with the code, prints
what was added, removed and changed, and exits 1 on any difference. ``--write``
rewrites the file after an intentional change. ``--write-baseline`` copies the
surface to ``public_api_baseline.json`` when a release is cut:
``tests/test_public_api_snapshot.py`` requires every name removed or changed
since that baseline to be mentioned under "Unreleased" in ``CHANGELOG.md``.

Signatures are rendered by this module and not by ``str(inspect.signature())``,
whose output depends on the Python version: it quotes string annotations, and
the repr of ``typing.Union`` and of a default object changed between 3.11 and
3.14. Nothing here reads a docstring.
"""

from __future__ import annotations

import argparse
import dataclasses
import enum
import functools
import importlib
import inspect
import json
import pkgutil
import re
import sys
import types
import typing
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "tests" / "snapshots" / "public_api.json"
BASELINE = ROOT / "tests" / "snapshots" / "public_api_baseline.json"

PUBLIC_MODULES = (
    "sasvi",
    "sasvi.errors",
    "sasvi.admin",
    "sasvi.search",
    "sasvi.documents",
    "sasvi.alerts",
    "sasvi.workflows",
    "sasvi.reference_lists",
    "sasvi.auth",
    "sasvi.config",
    "sasvi.types",
    "sasvi.cli",
    # These are documented import paths (website/docs/Guides and the
    # notebooks import from them), and they are in pydoc-markdown.yml, but the
    # snapshot never recorded them, so a renamed InsightCell keyword or a dropped
    # raw_get passed --check. tests/test_public_api_snapshot.py pins the list
    # against pydoc-markdown.yml.
    "sasvi.insights",
    "sasvi.handles",
    "sasvi.values",
    "sasvi.entities",
    "sasvi.custom",
    "sasvi.documents.workspaces",
    "sasvi.redaction",
    "sasvi.settings",
    "sasvi.profiles",
)

_SOURCE_TREE = str(ROOT / "src" / "sasvi")

# A path from the ``types`` section: ``sasvi.types.<service>.<Name>``. A service is a
# lower-case module name, which a class recorded under ``sasvi.types`` never is.
_GENERATED_TYPE_PATH = re.compile(r"^sasvi\.types\.[a-z_]+\.[^.]+$")

_COMMENT = (
    "The public names and signatures of the sasvi SDK. Written by "
    "`python -m tools.api_snapshot --write`; never edit it by hand. A removed or "
    "changed entry is a breaking change and needs a CHANGELOG entry."
)

_ADDRESS = re.compile(r" at 0x[0-9a-fA-F]+")
_NO_SIGNATURE = "<no signature>"


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def render_annotation(annotation: Any) -> str:
    """Render an annotation the same way on every supported Python version.

    Args:
        annotation: A string annotation, a type, or a typing construct.

    Returns:
        The rendered text. A string annotation is returned unchanged.
    """
    if isinstance(annotation, str):
        return annotation
    if annotation is None or annotation is type(None):
        return "None"
    if annotation is Ellipsis:
        return "..."
    if annotation is Any:
        return "Any"
    if isinstance(annotation, typing.ForwardRef):
        return annotation.__forward_arg__
    if isinstance(annotation, typing.TypeVar):
        return annotation.__name__
    if isinstance(annotation, list):
        return "[" + ", ".join(render_annotation(item) for item in annotation) + "]"
    origin = typing.get_origin(annotation)
    if origin is not None:
        args = typing.get_args(annotation)
        if origin is typing.Union or origin is types.UnionType:
            return " | ".join(render_annotation(arg) for arg in args)
        if origin is typing.Literal:
            return "Literal[" + ", ".join(render_default(arg) for arg in args) + "]"
        if origin is typing.Annotated:
            return render_annotation(args[0])
        name = getattr(origin, "__qualname__", None) or getattr(origin, "_name", None)
        rendered = ", ".join(render_annotation(arg) for arg in args)
        return f"{name or _stable_repr(origin)}[{rendered}]"
    if isinstance(annotation, type):
        return annotation.__qualname__
    name = getattr(annotation, "_name", None) or getattr(annotation, "__qualname__", None)
    if isinstance(name, str):
        return name
    return _stable_repr(annotation)


def render_default(value: Any) -> str:
    """Render a default value without a memory address or a version-specific repr.

    Args:
        value: The default of a parameter, or a ``Literal`` member.

    Returns:
        ``UNSET`` for a generated ``Unset`` sentinel, ``Class.NAME`` for an enum
        member, the ``repr`` of a plain scalar, the qualified name of a class or
        function, and ``<ClassName>`` for any other object.
    """
    if value is None or isinstance(value, (bool, int, float, str, bytes)):
        return repr(value)
    if isinstance(value, enum.Enum):
        return f"{type(value).__qualname__}.{value.name}"
    if type(value).__name__ == "Unset":
        return "UNSET"
    if value is Ellipsis:
        return "..."
    if isinstance(value, tuple):
        inner = ", ".join(render_default(item) for item in value)
        return f"({inner},)" if len(value) == 1 else f"({inner})"
    if isinstance(value, list):
        return "[" + ", ".join(render_default(item) for item in value) + "]"
    if isinstance(value, (set, frozenset)):
        inner = ", ".join(sorted(render_default(item) for item in value))
        return f"{type(value).__name__}({{{inner}}})"
    if isinstance(value, Mapping):
        pairs = sorted(
            f"{render_default(key)}: {render_default(item)}" for key, item in value.items()
        )
        return "{" + ", ".join(pairs) + "}"
    if isinstance(value, type) or inspect.isroutine(value):
        return str(getattr(value, "__qualname__", type(value).__qualname__))
    if value is getattr(dataclasses, "_HAS_DEFAULT_FACTORY", object()):
        return "<factory>"
    return f"<{type(value).__qualname__}>"


def _stable_repr(value: Any) -> str:
    return _ADDRESS.sub("", repr(value))


def render_signature(target: Callable[..., Any]) -> str:
    """Render the signature of a callable as one line.

    Args:
        target: A function, a method or a class.

    Returns:
        The signature, or ``<no signature>`` when Python cannot produce one.
    """
    try:
        signature = inspect.signature(target, eval_str=False)
    except (TypeError, ValueError):
        return _NO_SIGNATURE
    parts: list[str] = []
    parameters = list(signature.parameters.values())
    seen_keyword_only_marker = False
    for index, parameter in enumerate(parameters):
        kind = parameter.kind
        if kind is inspect.Parameter.KEYWORD_ONLY and not seen_keyword_only_marker:
            parts.append("*")
            seen_keyword_only_marker = True
        text = parameter.name
        if kind is inspect.Parameter.VAR_POSITIONAL:
            text = "*" + text
            seen_keyword_only_marker = True
        elif kind is inspect.Parameter.VAR_KEYWORD:
            text = "**" + text
        if parameter.annotation is not inspect.Parameter.empty:
            text += ": " + render_annotation(parameter.annotation)
        if parameter.default is not inspect.Parameter.empty:
            joiner = " = " if parameter.annotation is not inspect.Parameter.empty else "="
            text += joiner + render_default(parameter.default)
        parts.append(text)
        if kind is inspect.Parameter.POSITIONAL_ONLY:
            following = parameters[index + 1] if index + 1 < len(parameters) else None
            if following is None or following.kind is not inspect.Parameter.POSITIONAL_ONLY:
                parts.append("/")
    rendered = "(" + ", ".join(parts) + ")"
    if signature.return_annotation is not inspect.Signature.empty:
        rendered += " -> " + render_annotation(signature.return_annotation)
    return rendered


# ---------------------------------------------------------------------------
# Describing
# ---------------------------------------------------------------------------


def _is_sdk_class(klass: type) -> bool:
    return (getattr(klass, "__module__", "") or "").split(".")[0] == "sasvi"


def _is_own_dunder(name: str, value: Any) -> bool:
    """Report whether ``name`` is a dunder the SDK defines in its own source.

    ``describe_class`` skipped every underscore name but ``__init__``, so
    removing ``SVIClient.__exit__`` or ``SearchResults.__iter__`` was "no
    difference". Only functions whose code lives under ``src/sasvi`` count: a
    dataclass-synthesised ``__eq__``/``__repr__`` or an enum helper from the
    standard library would otherwise enter the snapshot with a rendering that
    changes between Python versions.
    """
    if not (name.startswith("__") and name.endswith("__")) or name == "__init__":
        return False
    function = getattr(value, "__func__", value)
    code = getattr(function, "__code__", None)
    filename = getattr(code, "co_filename", "")
    return isinstance(filename, str) and filename.startswith(_SOURCE_TREE)


def _describe_member(value: Any) -> str | None:
    if isinstance(value, staticmethod):
        return "staticmethod " + render_signature(value.__func__)
    if isinstance(value, classmethod):
        return "classmethod " + render_signature(value.__func__)
    if isinstance(value, property):
        text = "property"
        if value.fset is not None:
            text += " (settable)"
        if value.fget is not None:
            returns = getattr(value.fget, "__annotations__", {}).get("return")
            if returns is not None:
                text += " -> " + render_annotation(returns)
        return text
    if isinstance(value, functools.cached_property):
        returns = getattr(value.func, "__annotations__", {}).get("return")
        return "cached_property" + (f" -> {render_annotation(returns)}" if returns else "")
    if inspect.isfunction(value):
        return render_signature(value)
    return None


def _own_annotations(klass: type | types.ModuleType) -> dict[str, Any]:
    # ``vars()`` and not ``klass.__annotations__``: before 3.14 the attribute
    # lookup falls through to a base class that has annotations of its own.
    own = vars(klass).get("__annotations__")
    if isinstance(own, dict):
        return own
    try:
        return dict(inspect.get_annotations(klass, eval_str=False)) if own is None else {}
    except Exception:  # a class whose lazy annotations cannot be evaluated
        return {}


def describe_class(klass: type) -> dict[str, Any]:
    """Describe a class by what it defines, not by what it inherits.

    Args:
        klass: The class to describe.

    Returns:
        ``kind``, ``bases`` and ``members``. An enum lists its member names and
        values under ``members`` instead.
    """
    bases = [base.__qualname__ for base in klass.__bases__ if base is not object]
    if issubclass(klass, enum.Enum):
        return {
            "kind": "enum",
            "bases": bases,
            "members": {member.name: render_default(member.value) for member in klass},
        }
    members: dict[str, str] = {}
    init = vars(klass).get("__init__")
    if inspect.isfunction(init):
        members["__init__"] = render_signature(init)
    for name, value in vars(klass).items():
        if name.startswith("_") and not _is_own_dunder(name, value):
            continue
        described = _describe_member(value)
        if described is not None:
            members[name] = described
    for name, annotation in _own_annotations(klass).items():
        if not name.startswith("_") and name not in members:
            members[name] = "attribute: " + render_annotation(annotation)
    kind = "exception" if issubclass(klass, BaseException) else "class"
    if dataclasses.is_dataclass(klass):
        kind = "dataclass"
    return {"kind": kind, "bases": bases, "members": dict(sorted(members.items()))}


def describe(value: Any) -> dict[str, Any]:
    """Describe one exported name.

    Args:
        value: The object the name resolves to.

    Returns:
        A mapping with a ``kind`` and whatever that kind records.
    """
    if isinstance(value, types.ModuleType):
        return {"kind": "module"}
    if isinstance(value, type):
        return describe_class(value)
    if inspect.isroutine(value):
        return {"kind": "function", "signature": render_signature(value)}
    if isinstance(value, typing.TypeVar):
        return {"kind": "typevar"}
    if typing.get_origin(value) is not None or isinstance(value, typing.ForwardRef):
        return {"kind": "alias", "value": render_annotation(value)}
    if value is None or isinstance(value, (bool, int, float, str, bytes, tuple, frozenset)):
        # The value is left out: ``__version__`` would change the file every release.
        return {"kind": "constant", "type": type(value).__qualname__}
    return {"kind": "instance", "type": type(value).__qualname__}


def _exported_names(module: types.ModuleType) -> list[str]:
    declared = getattr(module, "__all__", None)
    if declared is not None:
        return sorted(str(name) for name in declared)
    return sorted(
        name
        for name, value in vars(module).items()
        if not name.startswith("_")
        and (isinstance(value, type) or inspect.isfunction(value))
        and getattr(value, "__module__", None) == module.__name__
    )


def describe_module(module_name: str) -> dict[str, Any]:
    """Describe every exported name of one module.

    Names are read with ``getattr`` so a lazily imported name
    resolves the same way it does for a caller.

    Args:
        module_name: Dotted module name.

    Returns:
        Name to description, sorted by name.
    """
    module = importlib.import_module(module_name)
    annotations = _own_annotations(module)
    described: dict[str, Any] = {}
    for name in _exported_names(module):
        value = getattr(module, name)
        # ``FieldValue: TypeAlias = "str | int | ..."`` is a string at runtime.
        if isinstance(value, str) and "TypeAlias" in render_annotation(annotations.get(name, "")):
            described[name] = {"kind": "alias", "value": value}
        else:
            described[name] = describe(value)
    return described


def describe_facades() -> dict[str, dict[str, str]]:
    """Describe every ``sasvi.api.*API`` facade class.

    Returns:
        Class name to a mapping of method name to signature.
    """
    api = importlib.import_module("sasvi.api")
    facades: dict[str, dict[str, str]] = {}
    for name in sorted(getattr(api, "__all__", [])):
        if not name.endswith("API"):
            continue
        klass = getattr(api, name)
        if not isinstance(klass, type):
            continue
        methods = {
            member: described
            for member, value in vars(klass).items()
            if (not member.startswith("_") or _is_own_dunder(member, value))
            and (described := _describe_member(value)) is not None
        }
        facades[name] = dict(sorted(methods.items()))
    return facades


def describe_types() -> dict[str, list[str]]:
    """List the names each ``sasvi.types.<service>`` module exports.

    Returns:
        Service name to its sorted exported names.
    """
    package = importlib.import_module("sasvi.types")
    services: dict[str, list[str]] = {}
    for info in sorted(pkgutil.iter_modules(package.__path__), key=lambda item: item.name):
        if info.name.startswith("_"):
            continue
        module = importlib.import_module(f"sasvi.types.{info.name}")
        declared = getattr(module, "__all__", None)
        names = declared if declared is not None else [n for n in vars(module) if n[:1] != "_"]
        services[info.name] = sorted(str(name) for name in names)
    return services


def build_snapshot() -> dict[str, Any]:
    """Build the snapshot from the imported package.

    Returns:
        The snapshot, ready for ``json.dumps(..., sort_keys=True)``.
    """
    return {
        "comment": _COMMENT,
        "modules": {name: describe_module(name) for name in PUBLIC_MODULES},
        "facades": describe_facades(),
        "types": describe_types(),
    }


# ---------------------------------------------------------------------------
# Diffing
# ---------------------------------------------------------------------------


def flatten(snapshot: Mapping[str, Any]) -> dict[str, str]:
    """Flatten a snapshot to public dotted path to one-line description.

    Args:
        snapshot: A snapshot as ``build_snapshot`` returns it.

    Returns:
        For example ``sasvi.documents.Document.update`` to its signature, and
        ``sasvi.documents.Document`` to ``class(RawBackedHandle)``.
    """
    flat: dict[str, str] = {}
    for module_name, names in snapshot.get("modules", {}).items():
        for name, description in names.items():
            key = f"{module_name}.{name}"
            flat[key] = _headline(description)
            for member, text in description.get("members", {}).items():
                flat[f"{key}.{member}"] = text
    for class_name, methods in snapshot.get("facades", {}).items():
        for method, text in methods.items():
            flat[f"sasvi.api.{class_name}.{method}"] = text
    for service, names in snapshot.get("types", {}).items():
        for name in names:
            flat[f"sasvi.types.{service}.{name}"] = "generated"
    # A baseline cut before the models moved to ``sasvi.types`` records them here.
    for service, names in snapshot.get("models", {}).items():
        for name in names:
            flat[f"sasvi.models.{service}.{name}"] = "model"
    return flat


def _headline(description: Mapping[str, Any]) -> str:
    kind = str(description.get("kind"))
    if "bases" in description:
        return f"{kind}({', '.join(description['bases'])})"
    for detail in ("signature", "value", "type"):
        if detail in description:
            return f"{kind} {description[detail]}"
    return kind


@dataclasses.dataclass(frozen=True)
class Difference:
    """What differs between a recorded surface and a current one.

    Attributes:
        added: Paths in the current surface only.
        removed: Paths in the recorded surface only.
        changed: Paths in both, with the recorded and the current description.
    """

    added: dict[str, str]
    removed: dict[str, str]
    changed: dict[str, tuple[str, str]]

    def __bool__(self) -> bool:
        """Report whether anything differs."""
        return bool(self.added or self.removed or self.changed)

    @property
    def breaking(self) -> list[str]:
        """The removed and changed paths, sorted. An addition breaks no caller."""
        return sorted([*self.removed, *self.changed])

    def render(self) -> str:
        """Render the difference for a terminal, one path per line."""
        lines: list[str] = []
        for path, text in sorted(self.removed.items()):
            lines.append(f"  removed  {path}: {text}")
        for path, (before, after) in sorted(self.changed.items()):
            lines.append(f"  changed  {path}")
            lines.append(f"      was  {before}")
            lines.append(f"      now  {after}")
        for path, text in sorted(self.added.items()):
            lines.append(f"  added    {path}: {text}")
        return "\n".join(lines)


def diff(recorded: Mapping[str, Any], current: Mapping[str, Any]) -> Difference:
    """Compare two snapshots.

    Args:
        recorded: The snapshot read from disk.
        current: The snapshot built from the code.

    Returns:
        The added, removed and changed paths.
    """
    before, after = flatten(recorded), flatten(current)
    return Difference(
        added={path: after[path] for path in after.keys() - before.keys()},
        removed={path: before[path] for path in before.keys() - after.keys()},
        changed={
            path: (before[path], after[path])
            for path in before.keys() & after.keys()
            if before[path] != after[path]
        },
    )


def mention_tokens(path: str) -> list[str]:
    """Return the spellings that count as naming ``path`` in the changelog.

    Args:
        path: A flattened path such as ``sasvi.documents.Document.update``.

    Returns:
        The full path, then the shorter forms a changelog entry normally uses:
        ``Document.update`` for a member, ``Document`` for a module-level name or
        for ``Document.__init__``, the bare method name for a facade method, the
        bare name for a generated model or wire type.
    """
    if path.startswith("sasvi.api."):
        rest = path[len("sasvi.api.") :]
        return [path, rest, rest.split(".", 1)[-1]]
    if path.startswith("sasvi.models.") or _GENERATED_TYPE_PATH.match(path):
        return [path, path.rsplit(".", 1)[-1]]
    for module_name in sorted(PUBLIC_MODULES, key=len, reverse=True):
        if path.startswith(module_name + "."):
            short = path[len(module_name) + 1 :]
            # A changelog writes a constructor change as ``Thing(...)``, not ``Thing.__init__``.
            constructor = [short[: -len(".__init__")]] if short.endswith(".__init__") else []
            return [path, short, *constructor]
    return [path]


def unmentioned(paths: Iterable[str], changelog_section: str) -> list[str]:
    """Return the paths that the changelog section does not name.

    A path is named by any of its ``mention_tokens`` as a whole word, or by a
    wildcard over one of its parents, written ``sasvi.api.AlertsAPI.*``. The
    wildcard is for a regeneration that changes a facade wholesale.

    Args:
        paths: Flattened paths that were removed or changed.
        changelog_section: The text under "Unreleased".

    Returns:
        The paths with no mention, sorted.
    """
    missing: list[str] = []
    for path in sorted(paths):
        tokens = mention_tokens(path)
        parts = path.split(".")
        wildcards = [".".join(parts[:count]) + ".*" for count in range(2, len(parts))]
        named = any(
            re.search(rf"(?<![\w.]){re.escape(token)}(?![\w])", changelog_section)
            for token in tokens
        ) or any(wildcard in changelog_section for wildcard in wildcards)
        if not named:
            missing.append(path)
    return missing


def unreleased_section(changelog: str) -> str:
    """Return the text between ``## Unreleased`` and the next ``## `` heading.

    Args:
        changelog: The whole of ``CHANGELOG.md``.

    Returns:
        The section's text, or an empty string when there is no such heading.
    """
    match = re.search(r"^## Unreleased\s*$(.*?)(?=^## |\Z)", changelog, re.MULTILINE | re.DOTALL)
    return match.group(1) if match else ""


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------


def dumps(snapshot: Mapping[str, Any]) -> str:
    """Serialize a snapshot so that a diff of the file reviews well.

    Args:
        snapshot: The snapshot to serialize.

    Returns:
        Sorted, two-space indented JSON that ends with a newline.
    """
    return json.dumps(snapshot, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def check(path: Path = SNAPSHOT) -> int:
    """Compare the recorded snapshot with the code and report the difference.

    Args:
        path: The snapshot file.

    Returns:
        ``0`` when they match, ``1`` on any difference or a missing file.
    """
    if not path.is_file():
        print(f"{path} does not exist. Run: python -m tools.api_snapshot --write")
        return 1
    recorded = json.loads(path.read_text(encoding="utf-8"))
    difference = diff(recorded, build_snapshot())
    if not difference:
        print(f"public API snapshot: {len(flatten(recorded))} entries, no difference")
        return 0
    print("The public API differs from tests/snapshots/public_api.json:")
    print(difference.render())
    print(
        "\nIf the change is intended, run `python -m tools.api_snapshot --write` and review "
        "the diff of the JSON with the code. A removed or changed entry is a breaking "
        "change: name it under 'Unreleased' in CHANGELOG.md."
    )
    return 1


def main(argv: list[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: Arguments, or ``None`` for ``sys.argv``.

    Returns:
        The process exit code.
    """
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="fail on any difference (default)")
    group.add_argument("--write", action="store_true", help="rewrite the snapshot")
    group.add_argument(
        "--write-baseline",
        action="store_true",
        help="record the surface as the released baseline, when a release is cut",
    )
    arguments = parser.parse_args(argv)
    if arguments.write or arguments.write_baseline:
        target = BASELINE if arguments.write_baseline else SNAPSHOT
        target.write_text(dumps(build_snapshot()), encoding="utf-8")
        print(f"wrote {target.relative_to(ROOT)}")
        return 0
    return check()


if __name__ == "__main__":
    sys.exit(main())

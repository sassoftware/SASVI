# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""One deprecation helper, and a removal version the suite enforces.

Deprecation was a private helper in ``admin`` plus bare ``warnings.warn`` calls
that promised removal "in a later release". No alias named the release, so none
could ever be held to it. ``sasvi._deprecation`` records every alias with its
``removed_in``, and the registry test here fails in the release that owes the
deletion.

1.0 removed every alias the 0.x line shipped, so the table of shipped aliases is
empty. The helper stays for later deprecations; the tests below exercise it
against synthetic entries they register in a scratch registry, so none of them
leaks into the real one.
"""

from __future__ import annotations

import asyncio
import importlib
import inspect
import json
import pathlib
import subprocess
import sys
import warnings
from collections.abc import Iterable
from typing import Any

import pytest

import sasvi
from sasvi import _deprecation
from sasvi._deprecation import (
    Deprecation,
    deprecated,
    register_deprecation,
    registered_deprecations,
    warn_deprecated,
)

_SOURCE = pathlib.Path(sasvi.__file__).resolve().parent

# Every deprecation the shipped SDK registers. Add a name here with the
# deprecation; the import test below fails until the two agree.
_ALIASES: frozenset[str] = frozenset()


def _version_tuple(version: str) -> tuple[int, ...]:
    """Return the numeric release of a version string, ignoring any suffix."""
    parts: list[int] = []
    for piece in version.split(".")[:3]:
        digits = ""
        for character in piece:
            if not character.isdigit():
                break
            digits += character
        parts.append(int(digits or 0))
    return tuple(parts)


def _next_major(version: str) -> str:
    """Return the major release after ``version``, such as ``"2.0.0"`` after ``"1.4.2"``."""
    return f"{_version_tuple(version)[0] + 1}.0.0"


def _registry_problems(entries: Iterable[Deprecation], version: str) -> list[str]:
    """Return every entry that is overdue at ``version`` or names an inverted window."""
    current = _version_tuple(version)
    problems: list[str] = []
    for entry in entries:
        if _version_tuple(entry.removed_in) <= current:
            problems.append(f"{entry.name} reached removed_in={entry.removed_in}")
        if _version_tuple(entry.since) >= _version_tuple(entry.removed_in):
            problems.append(f"{entry.name} since={entry.since} is not before {entry.removed_in}")
    return problems


def _assert_registry_is_clean(entries: Iterable[Deprecation], version: str) -> None:
    problems = _registry_problems(entries, version)
    assert not problems, (
        f"sasvi {version} has reached the removal release of these aliases, or an alias "
        "names a window that ends before it starts. Delete them, and give the removal a "
        "breaking changelog entry:\n  " + "\n  ".join(problems)
    )


def _import_every_handwritten_module() -> None:
    for path in sorted(_SOURCE.rglob("*.py")):
        relative = path.relative_to(_SOURCE).with_suffix("")
        if relative.parts[0] in {"_generated", "api"}:
            continue
        parts = [part for part in relative.parts if part != "__init__"]
        if parts and parts[-1] == "__main__":
            continue
        importlib.import_module(".".join(["sasvi", *parts]))


@pytest.fixture
def scratch_registry(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Keep the aliases these tests invent out of the real registry."""
    registry: dict[str, Any] = {}
    monkeypatch.setattr(_deprecation, "_REGISTRY", registry)
    return registry


def test_version_tuples_compare_numerically() -> None:
    assert _version_tuple("0.10.0") > _version_tuple("0.9.3")
    assert _version_tuple("0.3.0rc1") == (0, 3, 0)
    assert _version_tuple("0.3") == (0, 3)
    assert _next_major("1.4.2") == "2.0.0"


def test_every_alias_is_still_ahead_of_its_removal_release() -> None:
    """The release named in ``removed_in`` must delete the alias to pass."""
    _import_every_handwritten_module()
    entries = registered_deprecations()

    assert _ALIASES <= {entry.name for entry in entries}
    _assert_registry_is_clean(entries, sasvi.__version__)


def test_every_shipped_alias_is_registered_by_import_alone() -> None:
    """A site registered on first use is invisible to the removal guard.

    The guard runs after importing every module; in the gate it ran before
    any test read a deprecated property, so the six property deprecations were
    not in the registry it checked. Prove the registration needs no call, in
    an interpreter where nothing else has run, and that the shipped table names
    exactly what importing the SDK registers.
    """
    script = (
        "import importlib, json, pathlib, warnings, sasvi\n"
        "from sasvi._deprecation import registered_deprecations\n"
        f"source = pathlib.Path({str(_SOURCE)!r})\n"
        "with warnings.catch_warnings(record=True) as caught:\n"
        "    warnings.simplefilter('always')\n"
        "    for path in sorted(source.rglob('*.py')):\n"
        "        relative = path.relative_to(source).with_suffix('')\n"
        "        if relative.parts[0] in {'_generated', 'api'}:\n"
        "            continue\n"
        "        parts = [part for part in relative.parts if part != '__init__']\n"
        "        if parts and parts[-1] == '__main__':\n"
        "            continue\n"
        "        importlib.import_module('.'.join(['sasvi', *parts]))\n"
        "warned = [str(w.message) for w in caught if 'sasvi' in str(w.message)]\n"
        "print(json.dumps({'registered': [e.name for e in registered_deprecations()],"
        " 'warned': warned}))\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, timeout=300, check=False
    )
    assert result.returncode == 0, result.stderr[-2000:]
    report = json.loads(result.stdout)
    assert set(report["registered"]) == _ALIASES
    # Registering is not warning: importing the SDK emits none of its own.
    assert report["warned"] == []


def test_the_removal_check_fails_once_the_version_arrives(
    scratch_registry: dict[str, Any],
) -> None:
    """A guard that cannot fail proves nothing."""
    removed_in = _next_major(sasvi.__version__)
    register_deprecation(
        "scratch.alias", since=sasvi.__version__, removed_in=removed_in, replacement="new()"
    )

    _assert_registry_is_clean(registered_deprecations(), sasvi.__version__)
    with pytest.raises(AssertionError, match="reached the removal release"):
        _assert_registry_is_clean(registered_deprecations(), removed_in)


def test_an_alias_must_name_a_window_that_ends_after_it_starts(
    scratch_registry: dict[str, Any],
) -> None:
    removed_in = _next_major(sasvi.__version__)
    entry = register_deprecation(
        "scratch.window", since=sasvi.__version__, removed_in=removed_in, replacement="new()"
    )
    assert registered_deprecations() == (entry,)
    assert (entry.since, entry.removed_in) == (sasvi.__version__, removed_in)
    assert _registry_problems([entry], sasvi.__version__) == []

    inverted = Deprecation(
        name="scratch.inverted", since=removed_in, removed_in=removed_in, replacement="new()"
    )
    assert _registry_problems([inverted], sasvi.__version__) == [
        f"scratch.inverted since={removed_in} is not before {removed_in}"
    ]


def test_no_handwritten_module_warns_about_deprecation_by_hand() -> None:
    """A bare ``warnings.warn(..., DeprecationWarning)`` has no removal release."""
    offenders = []
    for path in sorted(_SOURCE.rglob("*.py")):
        relative = path.relative_to(_SOURCE)
        if relative.parts[0] in {"_generated", "api"} or relative.name == "_deprecation.py":
            continue
        if "DeprecationWarning," in path.read_text(encoding="utf-8"):
            offenders.append(str(relative))
    assert not offenders, f"use sasvi._deprecation.deprecated instead: {offenders}"


def _make_subject() -> type[Any]:
    """Build a class with deprecated members; call it under ``scratch_registry``."""

    class _Subject:
        @deprecated(since="0.1.0", removed_in="0.3.0", replacement="_Subject.new()")
        def old(self, value: int, *, scale: int = 2) -> int:
            """Return the scaled value."""
            return value * scale

        @deprecated(since="0.1.0", removed_in="0.3.0", replacement="_Subject.new_async()")
        async def old_async(self, value: int) -> int:
            return value + 1

        @property
        def legacy(self) -> str:
            warn_deprecated(
                "_Subject.legacy", since="0.1.0", removed_in="0.3.0", replacement="_Subject.modern"
            )
            return "value"

    return _Subject


def _one_warning(caught: list[warnings.WarningMessage]) -> warnings.WarningMessage:
    deprecations = [item for item in caught if item.category is DeprecationWarning]
    assert len(deprecations) == 1, [str(item.message) for item in caught]
    return deprecations[0]


def test_a_sync_method_warns_once_and_blames_the_caller(
    scratch_registry: dict[str, Any],
) -> None:
    subject = _make_subject()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert subject().old(3, scale=5) == 15

    warning = _one_warning(caught)
    assert warning.filename == __file__
    message = str(warning.message)
    assert "_Subject.old()" in message
    assert "since sasvi 0.1.0" in message and "removed in 0.3.0" in message
    assert "use _Subject.new()" in message


def test_an_async_method_stays_a_coroutine_function_and_blames_the_caller(
    scratch_registry: dict[str, Any],
) -> None:
    subject = _make_subject()
    assert inspect.iscoroutinefunction(subject.old_async)

    async def _run() -> int:
        return int(await subject().old_async(1))

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert asyncio.run(_run()) == 2

    assert _one_warning(caught).filename == __file__


def test_a_plain_function_and_a_property_blame_the_caller(
    scratch_registry: dict[str, Any],
) -> None:
    @deprecated(since="0.1.0", removed_in="0.3.0", replacement="new_function()")
    def old_function() -> str:
        return "done"

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert old_function() == "done"
    assert _one_warning(caught).filename == __file__

    subject = _make_subject()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert subject().legacy == "value"
    warning = _one_warning(caught)
    assert warning.filename == __file__
    assert "_Subject.legacy" in str(warning.message)


def test_the_decorator_keeps_the_signature_and_marks_the_callable(
    scratch_registry: dict[str, Any],
) -> None:
    subject = _make_subject()
    assert subject.old.__deprecated__ == ("0.1.0", "0.3.0", "_Subject.new()")
    assert subject.old.__doc__ == "Return the scaled value."
    assert list(inspect.signature(subject.old).parameters) == ["self", "value", "scale"]


def test_decorating_and_warning_both_reach_the_registry(
    scratch_registry: dict[str, Any],
) -> None:
    @deprecated(since="0.1.0", removed_in="0.2.0", replacement="other()")
    def scratch() -> None:
        return None

    with pytest.warns(DeprecationWarning):
        warn_deprecated("thing.attr", since="0.1.0", removed_in="0.2.0", replacement="thing.new")

    names = [entry.name for entry in registered_deprecations()]
    assert names == sorted(names)
    assert "thing.attr" in names
    assert any(name.endswith("scratch") for name in names)


def test_an_alias_forwards_to_its_replacement_and_warns_once_at_the_caller(
    scratch_registry: dict[str, Any],
) -> None:
    class _Service:
        def export_bundle(self, **kwargs: Any) -> str:
            return f"bundle:{sorted(kwargs)}"

        @deprecated(since="0.1.0", removed_in="0.3.0", replacement="_Service.export_bundle()")
        def export_configuration(self, **kwargs: Any) -> str:
            return self.export_bundle(**kwargs)

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert _Service().export_configuration(include=("sand",)) == "bundle:['include']"

    warning = _one_warning(caught)
    assert warning.filename == __file__
    assert "_Service.export_bundle()" in str(warning.message)
    assert [entry.name for entry in registered_deprecations()] == [
        f"{__name__}.test_an_alias_forwards_to_its_replacement_and_warns_once_at_the_caller."
        "<locals>._Service.export_configuration"
    ]

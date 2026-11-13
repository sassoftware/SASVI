# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The internal error builders are imported from one named module.

Three underscore-private helpers in ``sasvi/errors.py`` had 24 importers across
packages, so a private name was the de-facto internal API for building a typed
error. ``sasvi/_errors_build.py`` re-exports them under names without the
underscore, and handwritten code imports from there.

The generated ``sasvi/api`` facades are exempt. ``tools/generate_sdk`` writes
their ``from ..errors import _translate_generated_error`` line, and nobody
edits those files by hand, so they keep the original name until the generator
changes. ``sasvi/_generated`` imports nothing from the handwritten package.
"""

from __future__ import annotations

import ast
import pathlib

from sasvi import _errors_build, errors

SOURCE = pathlib.Path(__file__).resolve().parents[1] / "src" / "sasvi"
ALLOWED = {"errors.py", "_errors_build.py"}
GENERATED = ("api/", "_generated/")


def _private_imports_from_errors(path: pathlib.Path) -> list[str]:
    found: list[str] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not isinstance(node, ast.ImportFrom):
            continue
        module = node.module or ""
        if module.split(".")[-1] != "errors" or (node.level == 0 and module != "sasvi.errors"):
            continue
        found.extend(alias.name for alias in node.names if alias.name.startswith("_"))
    return found


def test_no_handwritten_module_imports_a_private_name_from_errors() -> None:
    offenders: dict[str, list[str]] = {}
    for path in sorted(SOURCE.rglob("*.py")):
        relative = path.relative_to(SOURCE).as_posix()
        if relative in ALLOWED or relative.startswith(GENERATED):
            continue
        names = _private_imports_from_errors(path)
        if names:
            offenders[relative] = names

    assert offenders == {}, (
        "Import the builder from sasvi._errors_build instead of a private name "
        f"from sasvi.errors: {offenders}"
    )


def test_the_scan_sees_a_private_import(tmp_path: pathlib.Path) -> None:
    module = tmp_path / "probe.py"
    module.write_text(
        "from ..errors import SVIError, _http_status_error\n"
        "from sasvi.errors import _malformed_success_error\n"
        "from .other import _unrelated\n",
        encoding="utf-8",
    )

    assert _private_imports_from_errors(module) == [
        "_http_status_error",
        "_malformed_success_error",
    ]


def test_the_build_module_re_exports_and_defines_nothing() -> None:
    assert sorted(_errors_build.__all__) == [
        "error_family",
        "http_status_error",
        "malformed_success_error",
        "translate_generated_error",
    ]
    for name in _errors_build.__all__:
        assert getattr(_errors_build, name) is getattr(errors, f"_{name}")

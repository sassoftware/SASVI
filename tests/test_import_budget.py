# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``import sasvi`` and the CLI's cheap paths stay cheap.

``sasvi/__init__`` imported the client, every domain and the admin layer, and
``sasvi.cli.app`` imported all eleven command modules. ``import sasvi`` loaded 1,421
``sasvi.*`` modules before imports became lazy and 346 after, and ``sasvi --help`` paid
the same before printing a line. Both now import names on first use.

Every case runs in a fresh interpreter and counts modules. A timing would
depend on the machine, and these tests run beside other agents and in CI.

The cold-import cases exist because the package still has a recorded import
cycle (``tests/snapshots/import_cycles.json``). A cycle works or fails depending
on which of its modules is imported first, and a lazy ``__init__`` changes that:
``import sasvi.documents`` used to find the client already imported, and now it is
the first import.
"""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import sasvi

_ROOT = Path(__file__).resolve().parent.parent
_SOURCE = _ROOT / "src" / "sasvi"

_REPORT = """
import json, sys
mods = sorted(m for m in sys.modules if m == "sasvi" or m.startswith("sasvi."))
print(json.dumps({
    "sasvi": len(mods),
    "generated": [m for m in mods if m.startswith("sasvi._generated")],
    "models": [m for m in mods if m.startswith("sasvi._generated") and ".models." in m],
    "commands": [m for m in mods if m.startswith("sasvi.cli.commands.")],
}))
"""

# `import sasvi` loads `sasvi` and `sasvi._version` today. The bound leaves room for
# a few foundation modules and none for the client (about 390).
_IMPORT_SASVI_MAX = 20
# Building a client loads about 390 `sasvi.*` modules today, 251 of them generated: the
# facades plus the models the handwritten layer names directly. Every model of
# every service would be about 1,400.
_BUILD_CLIENT_MAX = 420
_BUILD_CLIENT_MODELS_MAX = 260


def _run(code: str, *, env: dict[str, str] | None = None) -> dict:
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        cwd=_ROOT,
        timeout=120,
        env={**os.environ, **(env or {})},
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.strip().splitlines()[-1])


def test_import_sasvi_loads_no_generated_model_and_few_modules() -> None:
    state = _run("import sasvi\n" + _REPORT)

    assert state["models"] == []
    assert state["generated"] == []
    assert state["sasvi"] <= _IMPORT_SASVI_MAX, state


def test_import_sasvi_types_loads_no_generated_model() -> None:
    # `sasvi.types` imports every service module, and four of them forward the
    # generated models. Each model must still load only when it is named.
    state = _run("import sasvi.types\n" + _REPORT)

    assert state["models"] == []


def test_building_a_client_stays_under_the_recorded_bound() -> None:
    state = _run(
        "from sasvi import SVIClient\n"
        "from sasvi.auth import StaticTokenProvider\n"
        "SVIClient(base_url='https://viya.example.test', auth=StaticTokenProvider('t'))\n" + _REPORT
    )

    assert state["sasvi"] <= _BUILD_CLIENT_MAX, state["sasvi"]
    assert len(state["models"]) <= _BUILD_CLIENT_MODELS_MAX, len(state["models"])


_CLI = """
import contextlib, io, sys
from sasvi.cli.app import main
out = io.StringIO()
with contextlib.redirect_stdout(out):
    try:
        main({argv!r})
    except SystemExit as exc:
        code = exc.code
"""


@pytest.mark.parametrize(
    ("argv", "exit_code"),
    [(["--help"], 0), (["--version"], 0), ([], 2)],
    ids=["help", "version-flag", "bare"],
)
def test_root_help_loads_no_command_module_and_no_generated_code(
    argv: list[str], exit_code: int
) -> None:
    # A bare `sasvi` prints the help and exits 2, as it did before.
    state = _run(_CLI.format(argv=argv) + f"assert code == {exit_code}, code\n" + _REPORT)

    assert state["generated"] == []
    assert state["commands"] == []


def test_shell_completion_loads_no_command_module_and_no_generated_code() -> None:
    state = _run(
        _CLI.format(argv=[]) + "assert 'workflow' in out.getvalue(), out.getvalue()\n" + _REPORT,
        env={"_SASVI_COMPLETE": "complete_zsh", "_TYPER_COMPLETE_ARGS": "sasvi "},
    )

    assert state["generated"] == []
    assert state["commands"] == []


def test_sasvi_version_loads_neither_the_client_nor_another_command() -> None:
    state = _run(
        _CLI.format(argv=["version"]) + "assert code == 0, code\n"
        "assert 'sasvi ' in out.getvalue(), out.getvalue()\n"
        "assert 'sasvi._client' not in sys.modules\n" + _REPORT
    )

    assert state["commands"] == ["sasvi.cli.commands.version"]
    assert state["models"] == []


def test_completing_inside_a_command_loads_that_command_only() -> None:
    state = _run(
        _CLI.format(argv=[]) + "assert 'get' in out.getvalue(), out.getvalue()\n" + _REPORT,
        env={"_SASVI_COMPLETE": "complete_zsh", "_TYPER_COMPLETE_ARGS": "sasvi doc "},
    )

    assert state["commands"] == ["sasvi.cli.commands.doc"]


# Cold imports


def _public_modules() -> list[str]:
    packages = sorted(
        f"sasvi.{path.name}"
        for path in _SOURCE.iterdir()
        if path.is_dir() and (path / "__init__.py").exists() and path.name != "_generated"
    )
    modules = sorted(
        f"sasvi.{path.stem}"
        for path in _SOURCE.glob("*.py")
        if path.stem not in {"__init__", "__main__"}
    )
    # The service modules of `sasvi.types` forward the generated models; each one
    # must import cold too.
    types_modules = sorted(
        f"sasvi.types.{path.stem}"
        for path in (_SOURCE / "types").glob("*.py")
        if not path.stem.startswith("_")
    )
    return [*packages, *modules, *types_modules]


_LAZY: dict[str, str] = getattr(sasvi, "_LAZY", {})
_COLD = sorted({*_public_modules(), *_LAZY.values()})


def test_the_cold_import_list_covers_the_package() -> None:
    assert {
        "sasvi.documents",
        "sasvi.admin",
        "sasvi.cli",
        "sasvi._client",
        "sasvi.types",
        "sasvi.types.datahub",
    } <= set(_COLD)
    assert _LAZY, "sasvi/__init__ has no lazy name map"
    assert set(_LAZY.values()) <= set(_COLD)


@pytest.mark.parametrize("module", _COLD)
def test_a_module_imports_cold(module: str) -> None:
    result = subprocess.run(
        [sys.executable, "-c", f"import {module}"],
        capture_output=True,
        text=True,
        cwd=_ROOT,
        timeout=120,
    )

    assert result.returncode == 0, result.stderr[-2000:]


@pytest.mark.parametrize("name", sorted(_LAZY))
def test_a_lazy_name_resolves_cold(name: str) -> None:
    # One interpreter per name: the first attribute read decides the import order.
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            f"import sasvi; assert sasvi.{name} is not None; from sasvi import {name}",
        ],
        capture_output=True,
        text=True,
        cwd=_ROOT,
        timeout=120,
    )

    assert result.returncode == 0, result.stderr[-2000:]


def _names_in_type_checking_block() -> dict[str, str]:
    """Return name -> module of every import under ``if TYPE_CHECKING:`` in the package init."""
    tree = ast.parse((_SOURCE / "__init__.py").read_text(encoding="utf-8"))
    names: dict[str, str] = {}
    for node in tree.body:
        if not (
            isinstance(node, ast.If)
            and isinstance(node.test, ast.Name)
            and node.test.id == "TYPE_CHECKING"
        ):
            continue
        for statement in node.body:
            assert isinstance(statement, ast.ImportFrom), ast.dump(statement)
            for alias in statement.names:
                # ``from .alerts import Alert`` -> module "alerts", level 1;
                # ``from . import errors`` -> module None, level 1.
                package = "sasvi" if statement.level else ""
                module = ".".join(part for part in (package, statement.module) if part)
                if statement.module is None:
                    module = f"{module}.{alias.name}"
                names[alias.asname or alias.name] = module
    return names


def test_the_type_checking_block_lists_the_lazy_names_from_the_same_modules() -> None:
    """The block mypy and IDEs read is the third copy of the surface (C1-13).

    A name in ``_LAZY`` and ``__all__`` but not here type-checks as missing while
    resolving at runtime; the reverse hides a runtime ``AttributeError`` behind a
    green type check.
    """
    typed = _names_in_type_checking_block()
    assert set(typed) == set(sasvi._LAZY), {
        "only typed": sorted(set(typed) - set(sasvi._LAZY)),
        "only lazy": sorted(set(sasvi._LAZY) - set(typed)),
    }
    assert {name: module for name, module in typed.items() if module != sasvi._LAZY[name]} == {}


def test_the_lazy_map_and_all_agree_and_dir_lists_them() -> None:
    assert set(_LAZY) | {"__version__"} == set(sasvi.__all__)
    assert len(sasvi.__all__) == len(set(sasvi.__all__))
    assert set(sasvi.__all__) <= set(dir(sasvi))
    with pytest.raises(AttributeError, match="no_such_name"):
        _ = sasvi.no_such_name


def test_a_lazy_name_is_the_object_its_module_defines() -> None:
    import sasvi._client
    import sasvi.errors

    assert sasvi.SVIClient is sasvi._client.SVIClient
    assert sasvi.errors is sys.modules["sasvi.errors"]
    assert sasvi.SVIClient.__module__ == "sasvi._client"
    assert "SVIClient" in vars(sasvi), "the first read caches the name on the module"


def test_a_public_submodule_is_still_an_attribute_of_the_package() -> None:
    # `import sasvi; sasvi.auth.StaticTokenProvider("t")` worked while `sasvi/__init__`
    # imported everything, and scripts rely on it.
    names = sorted(sasvi._SUBMODULES)
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sasvi\n"
            f"for name in {names!r}:\n"
            "    assert getattr(sasvi, name).__name__ == f'sasvi.{name}', name\n"
            "sasvi.auth.StaticTokenProvider('t')\n",
        ],
        capture_output=True,
        text=True,
        cwd=_ROOT,
        timeout=120,
    )

    assert result.returncode == 0, result.stderr[-2000:]
    on_disk = {
        path.stem if path.is_file() else path.name
        for path in _SOURCE.iterdir()
        if not path.name.startswith("_") and (path.suffix == ".py" or path.is_dir())
    }
    assert sasvi._SUBMODULES == on_disk - {"cli", "errors"}

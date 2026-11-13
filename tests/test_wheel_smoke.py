# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for the wheel smoke check (`tools/wheel_smoke.py`).

The check itself builds a wheel and installs it, which is far too slow for the
gate and needs network access. These tests run its logic against synthetic
wheels and a stubbed runner, so the packaging assertions themselves are
regression-tested even though the real run is opt-in.
"""

from __future__ import annotations

import io
import tarfile
import zipfile
from pathlib import Path

import pytest

from tools import wheel_smoke

_REPO_ROOT = Path(__file__).resolve().parent.parent


def _wheel(path: Path, members: dict[str, str]) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        for name, content in members.items():
            archive.writestr(name, content)
    return path


_SOUND = {
    "sasvi/__init__.py": "",
    "sasvi/py.typed": "",
    "sasvi-0.1.0.dist-info/METADATA": "Name: sasvi\n",
}


def test_a_sound_wheel_passes(tmp_path: Path) -> None:
    wheel_smoke.check_wheel_contents(_wheel(tmp_path / "sasvi-0.1.0.whl", _SOUND))


def test_a_wheel_without_py_typed_is_rejected(tmp_path: Path) -> None:
    # Without it every downstream type checker silently treats sasvi as Any.
    members = {name: content for name, content in _SOUND.items() if name != "sasvi/py.typed"}
    with pytest.raises(wheel_smoke.SmokeFailure, match="py.typed"):
        wheel_smoke.check_wheel_contents(_wheel(tmp_path / "sasvi-0.1.0.whl", members))


@pytest.mark.parametrize(
    "leaked",
    [
        "tests/test_capabilities.py",
        "tools/verify.py",
        "scripts/build_docs.sh",
        "docs/index.md",
        "website/docs/index.md",
        # These passed the old six-prefix deny list.
        "internal/AGENTS.md",
        "security/LEARNINGS.md",
        "artifacts/x.txt",
        "src/sasvi/x.py",
        "openapi_definitions/a.yml",
        ".env",
        "sasvi/dev.ipynb",
        "sasvi/token.b64",
    ],
)
def test_a_wheel_that_ships_private_trees_is_rejected(tmp_path: Path, leaked: str) -> None:
    with pytest.raises(wheel_smoke.SmokeFailure, match="private files"):
        wheel_smoke.check_wheel_contents(_wheel(tmp_path / "w.whl", {**_SOUND, leaked: ""}))


def test_the_wheel_rule_is_an_allow_list(tmp_path: Path) -> None:
    """Only ``sasvi/`` and the dist-info may be in the wheel."""
    members = {
        **_SOUND,
        "sasvi/documents/__init__.py": "",
        "sasvi-0.1.0.dist-info/RECORD": "",
        "sasvi-0.1.0.dist-info/licenses/LICENSE": "",
    }
    wheel_smoke.check_wheel_contents(_wheel(tmp_path / "ok.whl", members))
    with pytest.raises(wheel_smoke.SmokeFailure, match="only sasvi/ and its dist-info"):
        wheel_smoke.check_wheel_contents(
            _wheel(tmp_path / "bad.whl", {**members, "sasvi_extras/__init__.py": ""})
        )


def _sdist(path: Path, names: list[str]) -> Path:
    with tarfile.open(path, "w:gz") as archive:
        for name in names:
            info = tarfile.TarInfo(f"sasvi-0.1.0/{name}")
            info.size = 0
            archive.addfile(info, io.BytesIO(b""))
    return path


_SDIST_SOUND = [
    "PKG-INFO",
    "LICENSE",
    "README.md",
    "MANIFEST.in",
    "CHANGELOG.md",
    "pyproject.toml",
    "setup.cfg",
    "src/sasvi/__init__.py",
    "src/sasvi/py.typed",
    "src/sasvi.egg-info/PKG-INFO",
]


def test_a_sound_sdist_passes(tmp_path: Path) -> None:
    wheel_smoke.check_sdist_contents(_sdist(tmp_path / "sasvi-0.1.0.tar.gz", _SDIST_SOUND))


@pytest.mark.parametrize(
    "leaked",
    [
        "tests/test_capabilities.py",
        "tests/live/conftest.py",
        "internal/AGENTS.md",
        "security/reviews/x.md",
        ".env",
        "artifacts/perf/micro-benchmark.json",
        "examples/alerts_examples.ipynb",
        "src/sasvi/dev.ipynb",
    ],
)
def test_an_sdist_that_ships_private_trees_is_rejected(tmp_path: Path, leaked: str) -> None:
    """The sdist was never opened; setuptools ships tests/test*.py by default."""
    with pytest.raises(wheel_smoke.SmokeFailure, match="private files"):
        wheel_smoke.check_sdist_contents(
            _sdist(tmp_path / "sasvi-0.1.0.tar.gz", [*_SDIST_SOUND, leaked])
        )


def test_an_sdist_without_the_source_tree_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(wheel_smoke.SmokeFailure, match="no src/sasvi"):
        wheel_smoke.check_sdist_contents(
            _sdist(tmp_path / "sasvi-0.1.0.tar.gz", ["PKG-INFO", "pyproject.toml"])
        )


def test_the_manifest_prunes_the_trees_setuptools_would_ship() -> None:
    """``prune tests`` keeps 190-odd test modules out of the sdist."""
    manifest = (_REPO_ROOT / "MANIFEST.in").read_text(encoding="utf-8")
    for tree in ("tests", "internal", "security", "artifacts", "website", "examples"):
        assert f"prune {tree}" in manifest, tree


def test_the_core_only_install_must_name_the_cli_extra(monkeypatch: pytest.MonkeyPatch) -> None:
    """``pip install sasvi`` (no extra) was never exercised.

    The SDK must import without typer, and the ``sasvi`` entry point must exit
    2 with the install hint instead of failing on the missing module.
    """
    import json

    def probe(payload: dict[str, object]) -> None:
        monkeypatch.setattr(wheel_smoke, "run_in_wheel", lambda *a, **k: json.dumps(payload))
        wheel_smoke.check_core_install(Path("python"), Path("."))

    hint = "The 'sasvi' CLI requires the [cli] extras. Install with:\n  pip install 'sasvi[cli]'"
    probe({"file": "x", "typer": False, "exit": 2, "stderr": hint})
    with pytest.raises(wheel_smoke.SmokeFailure, match="has typer"):
        probe({"file": "x", "typer": True, "exit": 2, "stderr": hint})
    with pytest.raises(wheel_smoke.SmokeFailure, match="exit 2 and name the extra"):
        probe({"file": "x", "typer": False, "exit": 1, "stderr": hint})
    with pytest.raises(wheel_smoke.SmokeFailure, match="exit 2 and name the extra"):
        probe({"file": "x", "typer": False, "exit": 2, "stderr": "ModuleNotFoundError: typer"})


def test_the_core_probe_matches_the_cli_guard() -> None:
    """The hint the probe looks for is the one ``sasvi.cli.app`` prints."""
    import importlib

    cli_app = importlib.import_module("sasvi.cli.app")
    assert wheel_smoke.CORE_INSTALL_HINT in cli_app._INSTALL_HINT
    probe = 'importlib.import_module("sasvi.cli.app")'
    assert probe in wheel_smoke._CORE_CHECK, "probe the console entry point"
    source = (_REPO_ROOT / "tools" / "wheel_smoke.py").read_text(encoding="utf-8")
    body = source.split("def smoke(")[1]
    assert "venv-core" in body and "check_core_install(" in body
    assert "build_sdist(" in body and "check_sdist_contents(sdist)" in body


def test_project_version_matches_the_installed_package() -> None:
    import sasvi

    assert wheel_smoke.project_version() == sasvi.__version__


def test_build_requires_exactly_one_wheel(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Two wheels in the output directory means a stale artifact is in play, and
    # the check would go on to install whichever sorted first.
    monkeypatch.setattr(wheel_smoke.subprocess, "run", lambda *a, **k: None)
    destination = tmp_path / "dist"
    destination.mkdir()
    with pytest.raises(wheel_smoke.SmokeFailure, match="exactly one wheel"):
        wheel_smoke.build_wheel(destination, root=tmp_path)

    _wheel(destination / "sasvi-0.1.0.whl", _SOUND)
    _wheel(destination / "sasvi-0.0.9.whl", _SOUND)
    with pytest.raises(wheel_smoke.SmokeFailure, match="exactly one wheel"):
        wheel_smoke.build_wheel(destination, root=tmp_path)


def test_run_in_wheel_reports_the_failing_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class _Done:
        returncode = 1
        stdout = "partial output"
        stderr = "ModuleNotFoundError: No module named 'sasvi.api'"

    monkeypatch.setattr(wheel_smoke.subprocess, "run", lambda *a, **k: _Done())
    with pytest.raises(wheel_smoke.SmokeFailure, match="No module named"):
        wheel_smoke.run_in_wheel(Path("python"), "import sasvi", tmp_path)


def test_main_returns_one_on_a_packaging_defect(monkeypatch: pytest.MonkeyPatch) -> None:
    def _boom(keep: bool = False, dist: Path | None = None) -> None:
        raise wheel_smoke.SmokeFailure("sasvi/py.typed missing")

    monkeypatch.setattr(wheel_smoke, "smoke", _boom)
    assert wheel_smoke.main([]) == 1


def test_main_returns_zero_when_the_wheel_is_sound(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wheel_smoke, "smoke", lambda keep=False, dist=None: None)
    assert wheel_smoke.main([]) == 0


def test_the_smoke_venv_is_built_from_the_base_interpreter() -> None:
    """A clean environment means clean, not a copy of the developer's.

    ``make_venv`` used ``venv.EnvBuilder``, which builds from the
    *running* interpreter. Run from a uv-managed virtualenv on macOS that makes
    a venv of a venv, whose Python cannot find ``libpython3.14.dylib``, so
    ``ensurepip`` aborted with SIGABRT. The check is a release-acceptance step,
    and it could not run on the machine doing the release.
    """
    source = (_REPO_ROOT / "tools" / "wheel_smoke.py").read_text(encoding="utf-8")

    assert "_base_executable" in source, (
        "Build the throwaway venv from the base interpreter, not from "
        "whatever virtualenv happens to be running this"
    )
    body = source.split("def make_venv")[1].split("\ndef ")[0]
    assert "EnvBuilder(" not in body, (
        "EnvBuilder inherits the running interpreter, which is the bug"
    )
    assert '-m", "venv' in body or '"venv"' in body, (
        "The environment is created by running venv on the base interpreter"
    )


def test_the_smoke_test_invokes_the_cli_the_way_the_cli_works() -> None:
    """``--json`` is a global option, so ``sasvi version --json`` exits 2.

    The check asked for ``sasvi version --json`` and nobody found out,
    because it aborted before reaching that line every time it was run.
    """
    source = (_REPO_ROOT / "tools" / "wheel_smoke.py").read_text(encoding="utf-8")

    assert '"version", "--json"' not in source, (
        "--json is a root-level option; this invocation exits 2"
    )
    assert '"--json", "version"' in source


# --- The source distribution -----------------------------------------


def _sdist(path: Path, members: list[str]) -> Path:
    import io
    import tarfile

    with tarfile.open(path, "w:gz") as archive:
        for name in members:
            info = tarfile.TarInfo(f"sasvi-0.1.0/{name}")
            info.size = 0
            archive.addfile(info, io.BytesIO(b""))
    return path


_SOUND_SDIST = [*wheel_smoke.REQUIRED_SDIST_MEMBERS, "src/sasvi/__init__.py", "PKG-INFO"]


def test_a_sound_sdist_with_the_required_members_passes(tmp_path: Path) -> None:
    wheel_smoke.check_sdist_contents(_sdist(tmp_path / "sasvi-0.1.0.tar.gz", _SOUND_SDIST))


@pytest.mark.parametrize(
    "leaked", ["tests/test_capabilities.py", "tools/verify.py", "internal/x.md"]
)
def test_an_sdist_that_ships_half_runnable_trees_is_rejected(tmp_path: Path, leaked: str) -> None:
    # setuptools' default pattern shipped tests/test_*.py without conftest.py
    # or the subpackages, so a packager's test run failed at import.
    with pytest.raises(wheel_smoke.SmokeFailure, match="cannot run from an sdist"):
        wheel_smoke.check_sdist_contents(
            _sdist(tmp_path / "sasvi-0.1.0.tar.gz", [*_SOUND_SDIST, leaked])
        )


def test_an_sdist_without_the_changelog_is_rejected(tmp_path: Path) -> None:
    members = [name for name in _SOUND_SDIST if name != "CHANGELOG.md"]
    with pytest.raises(wheel_smoke.SmokeFailure, match="CHANGELOG.md"):
        wheel_smoke.check_sdist_contents(_sdist(tmp_path / "sasvi-0.1.0.tar.gz", members))


def test_the_manifest_keeps_the_tests_out_of_the_sdist() -> None:
    manifest = (_REPO_ROOT / "MANIFEST.in").read_text(encoding="utf-8").splitlines()
    assert "prune tests" in manifest
    assert "include CHANGELOG.md" in manifest


def test_dist_smokes_the_given_files_and_builds_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The release must smoke the bytes it uploads, not a second build."""
    dist = tmp_path / "dist"
    dist.mkdir()
    wheel = _wheel(dist / "sasvi-0.1.0-py3-none-any.whl", _SOUND)
    (dist / "sasvi-0.1.0.tar.gz").write_bytes(b"")
    seen: list[Path] = []

    def _no_build(*_args: object, **_kwargs: object) -> Path:
        raise AssertionError("--dist must not build")

    def _stop(path: Path) -> None:
        seen.append(path)
        raise wheel_smoke.SmokeFailure("stop here")

    monkeypatch.setattr(wheel_smoke, "build_wheel", _no_build)
    monkeypatch.setattr(wheel_smoke, "build_sdist", _no_build)
    monkeypatch.setattr(wheel_smoke, "check_wheel_contents", _stop)

    with pytest.raises(wheel_smoke.SmokeFailure, match="stop here"):
        wheel_smoke.smoke(dist=dist)
    assert seen == [wheel]


@pytest.mark.parametrize(
    "names",
    [[], ["a.whl"], ["a.tar.gz"], ["a.whl", "b.whl", "a.tar.gz"]],
)
def test_dist_needs_exactly_one_wheel_and_one_sdist(tmp_path: Path, names: list[str]) -> None:
    for name in names:
        (tmp_path / name).write_bytes(b"")

    with pytest.raises(wheel_smoke.SmokeFailure, match="exactly one wheel and one sdist"):
        wheel_smoke.prebuilt_artifacts(tmp_path)


def test_main_passes_dist_through(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    received: dict[str, object] = {}

    def _record(keep: bool = False, dist: Path | None = None) -> None:
        received["dist"] = dist

    monkeypatch.setattr(wheel_smoke, "smoke", _record)
    assert wheel_smoke.main(["--dist", str(tmp_path)]) == 0
    assert received["dist"] == tmp_path

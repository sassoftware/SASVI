# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Install the built wheel into a clean venv and check it actually works.

Every other gate step runs against the source tree with the repo on
``sys.path``, so a packaging mistake — a module missing from the wheel, a
missing ``py.typed``, tests shipped to users, an entry point that does not
resolve — passes the whole gate and fails on the user's first ``pip install``.

This builds the wheel and the sdist, checks that each ships only the package
(``sasvi/`` and its ``dist-info``, or ``src/sasvi`` and the packaging files),
installs the wheel into a throwaway stdlib venv with the ``[cli]`` extra and
into a second one without any extra, and exercises both from a directory that
contains no copy of the source, with ``python -I`` so the ambient environment
cannot supply what the wheel forgot. The core-only install is the default
``pip install sasvi``; it must import, and its ``sasvi`` entry point must say
that the CLI needs the extra instead of failing on a missing ``typer``.

Opt-in: it is slow (a build plus a real install) and needs network access for
dependencies, so ``tools.verify`` does not run it. Run it before a release::

    python -m tools.wheel_smoke

Exits 0 when the wheel is sound, 1 with the first failure otherwise.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

#: Shipped so type checkers trust the package's annotations. A wheel without it
#: silently downgrades every downstream `mypy` run to `Any`.
REQUIRED_MEMBERS = ("sasvi/py.typed",)

# The check forbade six prefixes, so a wheel that shipped internal/,
# security/, artifacts/, openapi_definitions/, src/ or .env passed. Only the
# package and its metadata belong in a wheel; everything else is a leak.
WHEEL_ALLOWED = re.compile(r"^(sasvi/|sasvi-[^/]+\.dist-info/)")
#: What an sdist may hold besides ``src/sasvi``: the packaging files at its root.
SDIST_ALLOWED = re.compile(
    r"^(src/sasvi/|src/sasvi\.egg-info/|PKG-INFO$|pyproject\.toml$|setup\.cfg$|setup\.py$"
    r"|README\.md$|LICENSE$|MANIFEST\.in$|CHANGELOG\.md$)"
)
#: Scratch files that are git-ignored and would only reach an archive by mistake.
FORBIDDEN_SUFFIXES = (".ipynb", ".env", ".b64", ".png")

#: What the sdist must carry besides the package. CHANGELOG.md because
#: project.urls points at it; MANIFEST.in because it is what shaped the archive.
REQUIRED_SDIST_MEMBERS = ("pyproject.toml", "README.md", "LICENSE", "CHANGELOG.md", "MANIFEST.in")

#: Setuptools' default pattern shipped the top-level tests without
#: conftest.py or the repository files they read, so they could not run. The
#: tests run from a checkout; an sdist with any of them is one with a broken
#: half of them.
FORBIDDEN_SDIST_PREFIXES = ("tests/", "tools/", "scripts/", "examples/", "website/", "internal/")


class SmokeFailure(Exception):
    """A packaging defect the wheel would have shipped to users."""


def project_version(root: Path = ROOT) -> str:
    """Read the declared version from ``pyproject.toml``.

    Args:
        root: Repository root holding ``pyproject.toml``.

    Returns:
        The ``project.version`` string.
    """
    import tomllib

    with (root / "pyproject.toml").open("rb") as handle:
        return str(tomllib.load(handle)["project"]["version"])


def build_wheel(destination: Path, root: Path = ROOT) -> Path:
    """Build the wheel into ``destination``.

    Args:
        destination: Directory to write the wheel into.
        root: Repository root to build from.

    Returns:
        Path to the built wheel.

    Raises:
        SmokeFailure: When the build produces no wheel, or more than one.
    """
    subprocess.run(
        [sys.executable, "-m", "build", "--wheel", "--outdir", str(destination)],
        cwd=root,
        check=True,
    )
    wheels = sorted(destination.glob("*.whl"))
    if len(wheels) != 1:
        raise SmokeFailure(f"expected exactly one wheel, found {[w.name for w in wheels]}")
    return wheels[0]


def check_wheel_contents(wheel: Path) -> None:
    """Check what the wheel ships before installing it.

    Args:
        wheel: The built wheel.

    Raises:
        SmokeFailure: When a required file is missing or a private tree shipped.
    """
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
    missing = [member for member in REQUIRED_MEMBERS if member not in names]
    if missing:
        raise SmokeFailure(f"{wheel.name} is missing {missing}")
    _reject_leaks(wheel.name, names, WHEEL_ALLOWED, "sasvi/ and its dist-info")


def _reject_leaks(archive: str, names: set[str], allowed: re.Pattern[str], expected: str) -> None:
    leaked = sorted(
        name
        for name in names
        if not name.endswith("/") and (not allowed.match(name) or name.endswith(FORBIDDEN_SUFFIXES))
    )
    if leaked:
        raise SmokeFailure(
            f"{archive} ships private files (only {expected} belong there): {leaked[:10]}"
        )


def build_sdist(destination: Path, root: Path = ROOT) -> Path:
    """Build the sdist into ``destination``.

    Args:
        destination: Directory to write the archive into.
        root: Repository root to build from.

    Returns:
        Path to the built ``.tar.gz``.

    Raises:
        SmokeFailure: When the build produces no sdist, or more than one.
    """
    subprocess.run(
        [sys.executable, "-m", "build", "--sdist", "--outdir", str(destination)],
        cwd=root,
        check=True,
    )
    archives = sorted(destination.glob("*.tar.gz"))
    if len(archives) != 1:
        raise SmokeFailure(f"expected exactly one sdist, found {[a.name for a in archives]}")
    return archives[0]


def check_sdist_contents(sdist: Path) -> None:
    """Check that the sdist holds the source tree, the packaging files and nothing else.

    The sdist was never opened, so ``internal/`` or ``.env`` could reach
    PyPI unnoticed. Setuptools' default pattern shipped the top-level
    tests without ``conftest.py`` or the files they read, and left out the
    changelog that ``project.urls`` points at.

    Args:
        sdist: The built archive.

    Raises:
        SmokeFailure: When the source tree or a required packaging file is
            missing, or a file outside ``src/sasvi`` and the packaging files is
            in the archive.
    """
    with tarfile.open(sdist) as archive:
        members = [member.name for member in archive.getmembers() if member.isfile()]
    # Every member sits under one `<name>-<version>/` directory.
    names = {name.split("/", 1)[1] for name in members if "/" in name}
    if not any(name.startswith("src/sasvi/") for name in names):
        raise SmokeFailure(f"{sdist.name} holds no src/sasvi tree")
    missing = [member for member in REQUIRED_SDIST_MEMBERS if member not in names]
    if missing:
        raise SmokeFailure(f"{sdist.name} is missing {missing}")
    half_trees = sorted(name for name in names if name.startswith(FORBIDDEN_SDIST_PREFIXES))
    if half_trees:
        raise SmokeFailure(
            f"{sdist.name} ships private files, trees that cannot run from an sdist: "
            f"{half_trees[:10]}"
        )
    _reject_leaks(sdist.name, names, SDIST_ALLOWED, "src/sasvi and the packaging files")


def make_venv(directory: Path) -> Path:
    """Create a venv with pip and return its interpreter.

    This used ``venv.EnvBuilder``, which builds the environment from the
    *running* interpreter. Run from a uv-managed virtualenv on macOS that makes
    a venv of a venv, and the result cannot find ``libpython3.14.dylib``, so
    ``ensurepip`` aborts with SIGABRT and the whole check dies -- on a release
    step, on the machine doing the release. Building from the base interpreter
    is also more honest about what the check is for: a clean environment, not a
    copy of the developer's one.

    Args:
        directory: Directory to create the environment in.

    Returns:
        Path to the environment's ``python``.

    Raises:
        subprocess.CalledProcessError: If the environment cannot be created.
    """
    base_executable = getattr(sys, "_base_executable", None) or sys.executable
    subprocess.run(
        [str(base_executable), "-m", "venv", "--clear", str(directory)],
        check=True,
        capture_output=True,
    )
    return directory / ("Scripts" if sys.platform == "win32" else "bin") / "python"


def run_in_wheel(python: Path, code: str, cwd: Path) -> str:
    """Run a snippet against the installed wheel in isolated mode.

    ``-I`` ignores ``PYTHONPATH`` and the user site directory, and ``cwd`` is a
    directory with no ``src/`` in it, so an import can only resolve to the
    installed wheel.

    Args:
        python: Interpreter of the environment holding the wheel.
        code: Python source to execute.
        cwd: Working directory to run from.

    Returns:
        The snippet's stdout.

    Raises:
        SmokeFailure: When the snippet exits non-zero.
    """
    done = subprocess.run(
        [str(python), "-I", "-c", code], cwd=cwd, capture_output=True, text=True, check=False
    )
    if done.returncode != 0:
        raise SmokeFailure(f"wheel check failed:\n{done.stdout}\n{done.stderr}")
    return done.stdout.strip()


_IMPORT_CHECK = """
import json
import sasvi
import sasvi.api
import sasvi.cli.app

print(json.dumps({
    "file": sasvi.__file__,
    "version": sasvi.__version__,
    "sdk_version": sasvi.compatibility().sdk_version,
}))
"""

# The default install has no typer. The SDK must import, and the CLI
# entry point must explain the extra rather than fail on the missing module.
_CORE_CHECK = """
import contextlib, importlib, io, json
import sasvi
import sasvi.api
# `sasvi.cli` re-exports its `app` object, which shadows the submodule as an
# attribute; the console script resolves the module, so load it the same way.
cli_app = importlib.import_module("sasvi.cli.app")
try:
    import typer
except ImportError:
    typer = None
stderr = io.StringIO()
code = None
with contextlib.redirect_stderr(stderr):
    try:
        cli_app.main([])
    except SystemExit as exc:
        code = exc.code
print(json.dumps({
    "file": sasvi.__file__,
    "typer": typer is not None,
    "exit": code,
    "stderr": stderr.getvalue(),
}))
"""

CORE_INSTALL_HINT = "requires the [cli] extras"


def check_core_install(python: Path, cwd: Path) -> None:
    """Exercise a wheel installed without extras.

    Args:
        python: Interpreter of the environment holding the core-only install.
        cwd: A directory with no copy of the source.

    Raises:
        SmokeFailure: When the environment carries typer after all, when the
            CLI entry point does not exit 2, or when it does not print the
            install hint.
    """
    payload = json.loads(run_in_wheel(python, _CORE_CHECK, cwd))
    if payload["typer"]:
        raise SmokeFailure("the core-only environment has typer; the check proves nothing")
    if payload["exit"] != 2 or CORE_INSTALL_HINT not in payload["stderr"]:
        raise SmokeFailure(
            "without the [cli] extra the `sasvi` entry point must exit 2 and name the extra; "
            f"got exit {payload['exit']!r} and stderr {payload['stderr']!r}"
        )


def prebuilt_artifacts(dist: Path) -> tuple[Path, Path]:
    """Return the one wheel and the one sdist in ``dist``.

    Args:
        dist: Directory holding the artifacts to smoke.

    Returns:
        The wheel and the sdist.

    Raises:
        SmokeFailure: When ``dist`` does not hold exactly one of each.
    """
    wheels = sorted(dist.glob("*.whl"))
    sdists = sorted(dist.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        raise SmokeFailure(
            f"{dist} must hold exactly one wheel and one sdist; found "
            f"{[path.name for path in wheels + sdists]}"
        )
    return wheels[0], sdists[0]


def smoke(keep: bool = False, dist: Path | None = None) -> None:
    """Build, install and exercise the wheel.

    Args:
        keep: Leave the temporary directory in place for inspection.
        dist: Smoke the wheel and sdist already in this directory instead of
            building them.

    Raises:
        SmokeFailure: On the first packaging defect found.
    """
    expected_version = project_version()
    # Resolved like the imported path below. On a GitHub Windows runner TEMP is
    # the short 8.3 form (C:\Users\RUNNER~1\...), which resolve() expands, so the
    # unresolved workspace never matched and the check failed on every Windows job.
    workspace = Path(tempfile.mkdtemp(prefix="sasvi-wheel-smoke-")).resolve()
    try:
        # The release uploads the files it built. Smoking a second build
        # would vouch for bytes that are never published.
        if dist is not None:
            wheel, sdist = prebuilt_artifacts(dist)
        else:
            wheel = build_wheel(workspace / "dist")
            sdist = build_sdist(workspace / "sdist")
        check_wheel_contents(wheel)
        check_sdist_contents(sdist)

        python = make_venv(workspace / "venv")
        subprocess.run(
            [str(python), "-m", "pip", "install", "--quiet", f"{wheel}[cli]"], check=True
        )

        # Run from a directory that holds no copy of the source.
        elsewhere = workspace / "elsewhere"
        elsewhere.mkdir()
        payload = json.loads(run_in_wheel(python, _IMPORT_CHECK, elsewhere))

        installed = Path(payload["file"]).resolve()
        if workspace / "venv" not in installed.parents and str(workspace) not in str(installed):
            raise SmokeFailure(f"imported sasvi from {installed}, not from the installed wheel")
        if ROOT in installed.parents:
            raise SmokeFailure(f"imported sasvi from the source tree at {installed}")
        for field in ("version", "sdk_version"):
            if payload[field] != expected_version:
                raise SmokeFailure(
                    f"{field} is {payload[field]!r}, pyproject declares {expected_version!r}"
                )

        # This asked for `sasvi version --json`. `--json` is a global
        # option on the root app, so the real CLI answers "No such option" and
        # exits 2. Nobody found out, because this check could not run at all.
        cli = subprocess.run(
            [str(python.parent / "sasvi"), "--json", "version"],
            cwd=elsewhere,
            capture_output=True,
            text=True,
            check=False,
        )
        if cli.returncode != 0:
            raise SmokeFailure(f"`sasvi --json version` exited {cli.returncode}:\n{cli.stderr}")
        # Every --json result is an envelope, {"schema": ..., "data": {...}}; the
        # version is in data. Reading the top level found None on every OS.
        reported = json.loads(cli.stdout).get("data") or {}
        if reported.get("version") != expected_version:
            raise SmokeFailure(f"CLI reports {reported.get('version')!r}, not {expected_version!r}")

        core_python = make_venv(workspace / "venv-core")
        subprocess.run(
            [str(core_python), "-m", "pip", "install", "--quiet", str(wheel)], check=True
        )
        check_core_install(core_python, elsewhere)

        print(f"wheel smoke passed: {wheel.name} installs and runs {expected_version}")
    finally:
        if keep:
            print(f"workspace kept at {workspace}")
        else:
            import shutil

            shutil.rmtree(workspace, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    """Run the wheel smoke test.

    Args:
        argv: Optional argument list.

    Returns:
        Process exit code: 0 when the wheel is sound, 1 otherwise.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--keep", action="store_true", help="Keep the temporary build/venv directory."
    )
    parser.add_argument(
        "--dist",
        type=Path,
        help="Smoke the wheel and sdist already in this directory instead of building them.",
    )
    args = parser.parse_args(argv)
    try:
        smoke(keep=args.keep, dist=args.dist)
    except (SmokeFailure, subprocess.CalledProcessError) as exc:
        print(f"wheel smoke FAILED: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

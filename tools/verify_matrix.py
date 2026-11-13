# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Run the offline suite on every supported Python, and install the declared minimums.

``tools.verify`` runs on one interpreter. CI runs a 3.11-3.14 matrix, but only
where GitHub Actions runs, and until the repository moves there nothing executes
it. A defect that only older interpreters hit then passes every local gate: the
typed administration inputs crashed on 3.11-3.13 for exactly that reason, while
a unit test that would have caught it sat in the suite.

For each requested Python this builds an environment from the committed lock,
outside the checkout, and runs the offline suite against the source tree.

``--lowest`` adds one more check per interpreter. It resolves the core and CLI
requirements from ``pyproject.toml`` at their declared minimums, installs the
built wheel on top with ``--no-deps``, and runs the CLI and a typed SDK call from
a directory that holds no source. A lower bound nobody installs is a promise
nobody tested; this is where it gets tested.

``--highest`` adds the opposite check. Over the locked environment it upgrades
the core and CLI requirements to the newest releases their declared ranges
allow, then runs the offline suite against them. The lock pins what CI
installs, so a fresh ``pip install "sasvi[cli]"`` can resolve a typer or click
the suite has never seen; this cell is where that install gets tested.

``--latest-typer`` adds a CLI check per interpreter. The lock pins typer 0.24,
but ``pip install "sasvi[cli]"`` resolves the latest typer, which vendors click
and raises that copy's exceptions. The locked environment is copied, typer is
upgraded to the newest release the package accepts, and ``tests/cli`` runs on
it, so a typer release that moves the exception classes again fails here and
not on a user's machine.

Opt-in, because it needs network access and a few minutes per interpreter::

    python -m tools.verify_matrix
    python -m tools.verify_matrix --lowest --python 3.11 --python 3.14
    python -m tools.verify_matrix --highest --skip-suite --python 3.14
    python -m tools.verify_matrix --latest-typer --skip-suite --python 3.14

Exits 0 when every cell passes, 1 otherwise.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

#: The interpreters ``pyproject.toml`` declares in its classifiers.
SUPPORTED_PYTHONS = ("3.11", "3.12", "3.13", "3.14")

#: The marker expression ``tools.coverage_check`` uses for the offline suite.
OFFLINE_MARKERS = "not live and not perf and not perf_live and not perf_micro"

LATEST_TYPER_SPEC = "typer>=0.27,<1"

#: Run against the installed wheel. The typed input is the call that crashed on
#: 3.11-3.13; the client build proves the minimum httpx2/pydantic/attrs combine.
_LOWEST_SMOKE = """
import sasvi
from sasvi import SVIClient, StaticTokenProvider
from sasvi.admin import QueueInput

assert QueueInput(queue_name="Q").to_payload().to_dict() == {"queueName": "Q"}
with SVIClient(base_url="https://viya.example", auth=StaticTokenProvider("t")) as client:
    assert client.runtime_config.base_url == "https://viya.example"
print(sasvi.__file__)
"""


@dataclass(frozen=True)
class CellResult:
    """The outcome of one interpreter and one check."""

    python: str
    check: str
    ok: bool
    detail: str


def minimum_roots(root: Path = ROOT, *, extras: tuple[str, ...] = ("cli",)) -> list[str]:
    """Read the core requirements and the named extras from ``pyproject.toml``.

    Args:
        root: Repository root holding ``pyproject.toml``.
        extras: Optional-dependency groups to include.

    Returns:
        The requirement strings, core first, in declaration order.
    """
    with (root / "pyproject.toml").open("rb") as handle:
        project = tomllib.load(handle)["project"]
    roots = list(project["dependencies"])
    optional = project.get("optional-dependencies", {})
    for extra in extras:
        roots.extend(optional[extra])
    return roots


def _run(command: list[str], *, cwd: Path, env: dict[str, str] | None = None) -> tuple[bool, str]:
    done = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, check=False)
    # Stdout and stderr were joined before taking the last 15 lines, so a
    # traceback a test server thread wrote to stderr at exit pushed pytest's
    # summary out of the window, and a passing interpreter was reported FAIL.
    # The two tails are kept apart; stdout, where the summary is, comes last.
    stdout_tail = done.stdout.strip().splitlines()[-15:]
    stderr_tail = done.stderr.strip().splitlines()[-15:]
    tail = [*stderr_tail, "--- stdout ---", *stdout_tail] if stderr_tail else stdout_tail
    return done.returncode == 0, "\n".join(tail)


def offline_suite(python: str, workspace: Path, root: Path = ROOT) -> CellResult:
    """Sync the locked dev environment for ``python`` and run the offline suite.

    Args:
        python: Interpreter version, such as ``"3.11"``.
        workspace: Scratch directory outside the checkout.
        root: Repository root.

    Returns:
        The cell result, with the tail of the pytest output.
    """
    environment = workspace / f"locked-py{python}"
    env = {**os.environ, "UV_PROJECT_ENVIRONMENT": str(environment)}
    ok, detail = _run(
        ["uv", "sync", "--frozen", "--extra", "dev", "--python", python, "--quiet"],
        cwd=root,
        env=env,
    )
    if not ok:
        return CellResult(python, "offline suite", False, f"uv sync failed:\n{detail}")
    ok, detail = _run(
        [
            str(_interpreter(environment)),
            "-m",
            "pytest",
            "tests",
            "-m",
            OFFLINE_MARKERS,
            "-q",
            "-p",
            "no:cacheprovider",
        ],
        cwd=root,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    if not ok:
        return CellResult(python, "offline suite", False, detail)
    summary = _pytest_summary(detail)
    if summary is None:
        # The cell's "pass" was the return code alone, and the summary
        # column fell back to the last line of output, so the release record
        # for one interpreter read "pass ----------" with no test count.
        return CellResult(
            python,
            "offline suite",
            False,
            f"pytest exited 0 but printed no 'N passed' summary:\n{detail}",
        )
    return CellResult(python, "offline suite", True, summary)


def _pytest_summary(output: str) -> str | None:
    """Return pytest's final ``N passed ...`` line, or ``None`` when there is none."""
    for line in reversed(output.splitlines()):
        if re.search(r"\d+ (passed|failed)", line):
            return line.strip("= ")
    return None


def lowest_install(python: str, wheel: Path, workspace: Path, root: Path = ROOT) -> CellResult:
    """Install the declared minimums plus the wheel, then run the CLI from outside the tree.

    Args:
        python: Interpreter version.
        wheel: The built wheel.
        workspace: Scratch directory outside the checkout.
        root: Repository root, read only for ``pyproject.toml``.

    Returns:
        The cell result.
    """
    environment = workspace / f"lowest-py{python}"
    requirements = workspace / f"lowest-py{python}.in"
    requirements.write_text("\n".join(minimum_roots(root)) + "\n")
    ok, detail = _run(
        ["uv", "venv", "--quiet", "--python", python, str(environment)], cwd=workspace
    )
    if not ok:
        return CellResult(python, "lowest install", False, f"uv venv failed:\n{detail}")
    interpreter = _interpreter(environment)
    ok, detail = _run(
        [
            "uv",
            "pip",
            "install",
            "--quiet",
            "--python",
            str(interpreter),
            "--resolution",
            "lowest-direct",
            "-r",
            str(requirements),
        ],
        cwd=workspace,
    )
    if not ok:
        return CellResult(python, "lowest install", False, f"minimum closure failed:\n{detail}")
    ok, detail = _run(
        ["uv", "pip", "install", "--quiet", "--python", str(interpreter), "--no-deps", str(wheel)],
        cwd=workspace,
    )
    if not ok:
        return CellResult(python, "lowest install", False, f"wheel install failed:\n{detail}")
    elsewhere = workspace / f"elsewhere-py{python}"
    elsewhere.mkdir(exist_ok=True)
    cli = environment / ("Scripts" if sys.platform == "win32" else "bin") / "sasvi"
    for command in ([str(cli), "--help"], [str(cli), "--json", "version"]):
        ok, detail = _run(command, cwd=elsewhere)
        if not ok:
            return CellResult(
                python, "lowest install", False, f"{' '.join(command[1:])}:\n{detail}"
            )
    ok, detail = _run([str(interpreter), "-I", "-c", _LOWEST_SMOKE], cwd=elsewhere)
    if not ok:
        return CellResult(python, "lowest install", False, f"SDK smoke:\n{detail}")
    if str(environment) not in detail:
        return CellResult(python, "lowest install", False, f"imported sasvi from {detail}")
    return CellResult(python, "lowest install", True, "CLI and typed SDK call work")


def highest_install(python: str, workspace: Path, root: Path = ROOT) -> CellResult:
    """Upgrade the declared requirements to their newest allowed releases and run the suite.

    ``uv.lock`` pinned typer 0.24 while the declared range admitted
    0.27, which vendors click; every CI job installed the frozen lock, so the
    release candidate's own typer-0.27 code path ran nowhere.

    Args:
        python: Interpreter version.
        workspace: Scratch directory outside the checkout.
        root: Repository root.

    Returns:
        The cell result, with the tail of the pytest output.
    """
    environment = workspace / f"highest-py{python}"
    env = {**os.environ, "UV_PROJECT_ENVIRONMENT": str(environment)}
    ok, detail = _run(
        ["uv", "sync", "--frozen", "--extra", "dev", "--python", python, "--quiet"],
        cwd=root,
        env=env,
    )
    if not ok:
        return CellResult(python, "highest install", False, f"uv sync failed:\n{detail}")
    interpreter = _interpreter(environment)
    requirements = workspace / f"highest-py{python}.in"
    requirements.write_text("\n".join(minimum_roots(root)) + "\n")
    ok, detail = _run(
        [
            "uv",
            "pip",
            "install",
            "--quiet",
            "--python",
            str(interpreter),
            "--upgrade",
            "--resolution",
            "highest",
            "-r",
            str(requirements),
        ],
        cwd=workspace,
    )
    if not ok:
        return CellResult(python, "highest install", False, f"upgrade failed:\n{detail}")
    ok, detail = _run(
        [
            str(interpreter),
            "-m",
            "pytest",
            "tests",
            "-m",
            OFFLINE_MARKERS,
            "-q",
            "-p",
            "no:cacheprovider",
        ],
        cwd=root,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    return CellResult(python, "highest install", ok, _pytest_summary(detail) if ok else detail)


def latest_typer_cli(python: str, workspace: Path, root: Path = ROOT) -> CellResult:
    """Sync the lock, upgrade typer to the latest accepted release, run ``tests/cli``.

    Args:
        python: Interpreter version.
        workspace: Scratch directory outside the checkout.
        root: Repository root.

    Returns:
        The cell result, with the tail of the pytest output.
    """
    # Typer 0.27 raises its vendored click's exceptions, and the CLI
    # caught the `click` package's. The lock never sees that typer, so only a
    # run on the latest release does.
    environment = workspace / f"typer-latest-py{python}"
    env = {**os.environ, "UV_PROJECT_ENVIRONMENT": str(environment)}
    ok, detail = _run(
        ["uv", "sync", "--frozen", "--extra", "dev", "--python", python, "--quiet"],
        cwd=root,
        env=env,
    )
    if not ok:
        return CellResult(python, "latest typer", False, f"uv sync failed:\n{detail}")
    interpreter = _interpreter(environment)
    ok, detail = _run(
        [
            "uv",
            "pip",
            "install",
            "--quiet",
            "--python",
            str(interpreter),
            "--upgrade",
            LATEST_TYPER_SPEC,
        ],
        cwd=workspace,
    )
    if not ok:
        return CellResult(python, "latest typer", False, f"typer upgrade failed:\n{detail}")
    ok, version = _run(
        [str(interpreter), "-c", "import typer; print(typer.__version__)"], cwd=workspace
    )
    if not ok:
        return CellResult(python, "latest typer", False, f"typer import failed:\n{version}")
    ok, detail = _run(
        [str(interpreter), "-m", "pytest", "tests/cli", "-q", "-p", "no:cacheprovider"],
        cwd=root,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    summary = f"typer {version.strip()}: {_pytest_summary(detail)}" if ok else detail
    return CellResult(python, "latest typer", ok, summary)


def _interpreter(environment: Path) -> Path:
    if sys.platform == "win32":
        return environment / "Scripts" / "python.exe"
    return environment / "bin" / "python"


def build_wheel(destination: Path, root: Path = ROOT) -> Path:
    """Build the wheel once for every ``--lowest`` cell.

    Args:
        destination: Directory to write the wheel into.
        root: Repository root to build from.

    Returns:
        Path to the wheel.

    Raises:
        RuntimeError: When the build fails or does not produce exactly one wheel.
    """
    ok, detail = _run(["uv", "build", "--wheel", "--out-dir", str(destination)], cwd=root)
    wheels = sorted(destination.glob("*.whl"))
    if not ok or len(wheels) != 1:
        raise RuntimeError(f"wheel build failed:\n{detail}")
    return wheels[0]


def render(results: list[CellResult]) -> str:
    """Format the results as a fixed-width table followed by failure details.

    Args:
        results: Every cell result, in run order.

    Returns:
        The report text.
    """
    lines = [f"{'python':<8}{'check':<16}result"]
    for result in results:
        status = "pass" if result.ok else "FAIL"
        summary = result.detail.splitlines()[0] if result.ok and result.detail else ""
        lines.append(f"{result.python:<8}{result.check:<16}{status}  {summary}".rstrip())
    for result in results:
        if not result.ok:
            lines += ["", f"--- {result.python} {result.check} ---", result.detail]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Run the requested matrix and print the report.

    Args:
        argv: Command-line arguments, without the program name.

    Returns:
        ``0`` when every cell passes, ``1`` otherwise.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--python",
        action="append",
        choices=SUPPORTED_PYTHONS,
        help="Interpreter to test; repeat for several. Default: every supported version.",
    )
    parser.add_argument(
        "--lowest", action="store_true", help="Also install the declared minimum dependencies."
    )
    parser.add_argument(
        "--highest",
        action="store_true",
        help="Also upgrade the declared dependencies to their newest allowed releases.",
    )
    parser.add_argument(
        "--latest-typer",
        action="store_true",
        help="Also run tests/cli on the latest typer release the package accepts.",
    )
    parser.add_argument(
        "--skip-suite",
        action="store_true",
        help="Run only the --lowest, --highest and --latest-typer cells.",
    )
    parser.add_argument("--keep", action="store_true", help="Keep the scratch directory.")
    args = parser.parse_args(argv)
    if args.skip_suite and not (args.lowest or args.highest or args.latest_typer):
        parser.error("--skip-suite needs --lowest, --highest or --latest-typer")
    if shutil.which("uv") is None:
        print("uv is not on PATH; install it first: https://docs.astral.sh/uv/", file=sys.stderr)
        return 1

    pythons = tuple(args.python or SUPPORTED_PYTHONS)
    workspace = Path(tempfile.mkdtemp(prefix="sasvi-matrix-"))
    results: list[CellResult] = []
    try:
        wheel = build_wheel(workspace / "dist") if args.lowest else None
        for python in pythons:
            if not args.skip_suite:
                results.append(offline_suite(python, workspace))
            if wheel is not None:
                results.append(lowest_install(python, wheel, workspace))
            if args.highest:
                results.append(highest_install(python, workspace))
            if args.latest_typer:
                results.append(latest_typer_cli(python, workspace))
            print(render(results[-1:]).splitlines()[-1], flush=True)
    finally:
        if args.keep:
            print(f"kept {workspace}")
        else:
            shutil.rmtree(workspace, ignore_errors=True)
    print()
    print(render(results))
    return 0 if all(result.ok for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())

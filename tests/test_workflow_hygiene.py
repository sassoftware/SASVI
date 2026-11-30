# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: GitHub Actions supply-chain hygiene.

- Every ``uses:`` entry must be pinned to at least a patch version
  (eventually a 40-char commit SHA). Floating ``@v4`` tags are forbidden.
- Tenant credentials in ``perf.yml`` must NOT be declared at the job
  level — they must be scoped to the single step that needs them.
- ``deploy-doc.yml`` is a manual, main-only deploy; the site
  otherwise deploys with each release from ``release.yml``.
- ``release.yml`` runs only for a version tag whose commit is on main,
  publishes with trusted publishing only, keeps
  ``id-token: write`` on the publishing jobs, and uploads to PyPI only after
  the TestPyPI install passed.
- Every ``actions/checkout@...`` invocation must set
  ``persist-credentials: false`` so ``GITHUB_TOKEN`` is not left in
  ``.git/config`` for downstream steps to harvest.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent
_WORKFLOWS = sorted((_REPO_ROOT / ".github" / "workflows").glob("*.yml"))


@pytest.fixture(scope="module")
def workflow_sources() -> dict[str, str]:
    return {path.name: path.read_text() for path in _WORKFLOWS}


def test_actions_pinned_to_patch_or_sha(workflow_sources: dict[str, str]) -> None:
    """Every ``uses:`` line must reference a patch tag or a 40-char SHA, never a floating major.

    Calls into ``tools.check_actions_pinned`` for the canonical implementation.
    """

    from tools import check_actions_pinned

    failures: list[str] = []
    for path in _WORKFLOWS:
        findings = check_actions_pinned._scan_workflow(path)
        failures.extend(findings)
    assert not failures, "" + "\n".join(failures)


def test_action_pin_scan_catches_name_first_unpinned_step(tmp_path) -> None:
    """A ``name:``-first step with a dash-less ``uses:`` must still be flagged.

    Regression for the blind spot where the scan regex required a leading list
    dash, so any step written with ``name:`` before ``uses:`` (or a
    reusable-workflow ``uses:`` at job level) escaped pinning entirely.
    """

    from tools import check_actions_pinned

    workflow = tmp_path / "danger.yml"
    workflow.write_text(
        "jobs:\n  build:\n    steps:\n      - name: Publish\n        uses: attacker/action@main\n"
    )
    findings = check_actions_pinned._scan_workflow(workflow)
    assert any("attacker/action@main" in f for f in findings), findings


def test_checkout_disables_persist_credentials(workflow_sources: dict[str, str]) -> None:
    """Every ``actions/checkout@...`` block must set ``persist-credentials: false``."""

    for filename, content in workflow_sources.items():
        # Trivial textual check — within ~6 lines after a checkout, we expect
        # to see "persist-credentials: false".
        if "actions/checkout@" not in content:
            continue
        for chunk in content.split("actions/checkout@")[1:]:
            snippet = chunk[:400]
            assert "persist-credentials: false" in snippet, (
                f"{filename} contains an actions/checkout without "
                "persist-credentials: false (GITHUB_TOKEN would be left in "
                ".git/config for downstream steps)."
            )


def test_perf_yml_scopes_tenant_credentials_to_step(workflow_sources: dict[str, str]) -> None:
    """``perf.yml`` must NOT declare ``SASVI_USERNAME`` / ``SASVI_PASSWORD`` at the job level."""

    perf = workflow_sources.get("perf.yml")
    assert perf is not None
    # Locate the live-perf job block.
    assert "live-perf:" in perf
    after_label = perf.split("live-perf:", 1)[1]
    # The first "steps:" block within the live-perf job must NOT see
    # SASVI_PASSWORD as a sibling of the steps list.
    job_header, _, _ = after_label.partition("steps:")
    # Secrets must NOT appear in the live-perf job header (i.e. between
    # `live-perf:` and `steps:`). They should only appear in a per-step env
    # block further down.
    forbidden = ["SASVI_USERNAME", "SASVI_PASSWORD", "SASVI_BASE_URL"]
    for marker in forbidden:
        assert marker not in job_header, (
            f"perf.yml live-perf job-level env still declares {marker}; "
            "move it into a per-step env: block."
        )
    # Sanity: the secrets ARE used somewhere in the workflow.
    for marker in forbidden:
        assert marker in perf


def _workflow(name: str) -> dict:
    import yaml

    data = yaml.safe_load((_REPO_ROOT / ".github" / "workflows" / name).read_text())
    # PyYAML reads the bare key `on` as the boolean True.
    data["on"] = data.pop(True, data.get("on"))
    return data


def test_deploy_docs_is_manual_and_main_only() -> None:
    """The site deploys with each release; this is the manual path, on main only.

    The automatic deploy waits for ci and refuses fork runs.
    A manual dispatch can name any branch, so the job itself refuses every ref
    but main, and no other trigger exists.
    """
    docs = _workflow("deploy-doc.yml")

    assert set(docs["on"]) == {"workflow_dispatch"}
    assert docs["jobs"]["deploy"]["if"] == "${{ github.ref == 'refs/heads/main' }}"
    assert docs["concurrency"]["group"] == "docs-pages"


def test_live_perf_never_runs_on_the_schedule() -> None:
    """GitHub's runners cannot reach a tenant; only a manual run tries."""
    perf = _workflow("perf.yml")

    assert perf["jobs"]["live-perf"]["if"] == "${{ github.event_name == 'workflow_dispatch' }}"


_PUBLISH_ACTION = "pypa/gh-action-pypi-publish@"


def test_release_runs_only_for_a_version_tag() -> None:
    release = _workflow("release.yml")

    assert release["on"] == {"push": {"tags": ["v*"]}}
    assert release["jobs"]["detect"]["if"] == (
        "${{ startsWith(github.ref, 'refs/tags/v') && vars.SASVI_RELEASE_ENABLED == 'true' }}"
    )
    assert release["permissions"] == {"contents": "read"}


def test_release_jobs_wait_for_detect() -> None:
    """A skipped or failed ``detect`` skips every job that needs it.

    A job-level ``if`` using ``always()`` or ``failure()`` would break that, so
    only ``detect`` has one.
    """
    jobs = _workflow("release.yml")["jobs"]

    for name, job in jobs.items():
        if name == "detect":
            continue
        assert "if" not in job, name
        assert "detect" in job["needs"], name


@pytest.mark.parametrize(
    ("tag", "on_main", "accepted"),
    [
        ("v1.2.3", True, True),
        ("v1.2.4", True, False),
        ("v1.2.3rc1", True, False),
        ("v1.2.3", False, False),
    ],
)
def test_release_tag_must_name_the_version_and_be_on_main(
    tmp_path: Path, tag: str, on_main: bool, accepted: bool
) -> None:
    """Run the ``detect`` script against a real repository."""
    steps = _workflow("release.yml")["jobs"]["detect"]["steps"]
    script = next(step["run"] for step in steps if step.get("id") == "version")
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args: str) -> None:
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run(
            ["git", *identity, "-c", "commit.gpgsign=false", *args],
            cwd=repo,
            check=True,
            capture_output=True,
        )

    git("init", "-b", "main")
    (repo / "pyproject.toml").write_text('[project]\nversion = "1.2.3"\n')
    git("add", ".")
    git("commit", "-m", "release")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    if not on_main:
        git("commit", "--allow-empty", "-m", "not on main")

    output = tmp_path / "output"
    env = {
        **os.environ,
        "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}",
        "GITHUB_REF": f"refs/tags/{tag}",
        "GITHUB_OUTPUT": str(output),
        "GITHUB_STEP_SUMMARY": str(tmp_path / "summary"),
    }
    result = subprocess.run(
        ["bash", "-e", "-c", script], cwd=repo, env=env, capture_output=True, text=True
    )

    assert (result.returncode == 0) is accepted, result.stdout + result.stderr
    assert output.exists() is accepted
    if accepted:
        assert output.read_text() == "version=1.2.3\n"


def test_release_grants_oidc_only_to_the_jobs_that_need_it() -> None:
    """An OIDC token can publish, so only build and the two uploads get one."""
    jobs = _workflow("release.yml")["jobs"]

    with_oidc = {
        name
        for name, job in jobs.items()
        if (job.get("permissions") or {}).get("id-token") == "write"
    }
    assert with_oidc == {"build", "testpypi", "pypi"}
    assert jobs["testpypi"]["environment"]["name"] == "testpypi"
    assert jobs["pypi"]["environment"]["name"] == "pypi"


def test_release_publishes_without_any_stored_credential() -> None:
    """Trusted publishing only; a password or PyPI secret is a regression."""
    jobs = _workflow("release.yml")["jobs"]
    source = (_REPO_ROOT / ".github" / "workflows" / "release.yml").read_text()

    assert not re.search(r"secrets\.[A-Z_]*PYPI", source)
    publishers = 0
    for job in jobs.values():
        for step in job.get("steps", []):
            if str(step.get("uses", "")).startswith(_PUBLISH_ACTION):
                publishers += 1
                assert "password" not in (step.get("with") or {})
    assert publishers == 2


def test_release_uploads_to_pypi_only_after_the_testpypi_install() -> None:
    jobs = _workflow("release.yml")["jobs"]

    assert "testpypi-install" in jobs["pypi"]["needs"]
    assert "testpypi" in jobs["testpypi-install"]["needs"]
    assert "pypi" in jobs["github-release"]["needs"]
    assert "pypi" in jobs["docs"]["needs"]
    assert jobs["docs"]["concurrency"]["group"] == "docs-pages"


def test_release_skips_the_spec_steps_for_0_1_0_only() -> None:
    steps = _workflow("release.yml")["jobs"]["check"]["steps"]
    gate = next(step["run"] for step in steps if step.get("name") == "Full gate")

    assert gate == (
        'if [ "$VERSION" = "0.1.0" ]; then\n'
        "  .venv/bin/python -m tools.verify --skip-specs\n"
        "else\n"
        "  .venv/bin/python -m tools.verify\n"
        "fi\n"
    )


def test_github_release_uses_the_pushed_tag() -> None:
    """``gh release create`` makes a missing tag itself; here it must not."""
    steps = _workflow("release.yml")["jobs"]["github-release"]["steps"]
    script = " ".join(step.get("run", "") for step in steps)

    assert "--verify-tag" in script
    assert "--target" not in script


def test_release_smokes_the_files_it_uploads() -> None:
    build = _workflow("release.yml")["jobs"]["build"]
    runs = " ".join(step.get("run", "") for step in build["steps"])

    assert "tools.wheel_smoke --dist dist" in runs
    assert any(
        str(step.get("uses", "")).startswith("actions/attest-build-provenance@")
        for step in build["steps"]
    )


def _script_lines(workflow: str) -> list[str]:
    """Return a workflow's shell lines, joined across backslash continuations.

    The guards below read ``ci.yml`` as text. A ``pip-audit`` invocation
    split over two lines with a trailing ``\\`` put the flags that prove it is
    pointed at the project on the *second* line, so a per-line scan read the
    first half and saw an invocation with no ``-r``. Join first, then judge.

    Args:
        workflow: Raw workflow YAML.

    Returns:
        Stripped command lines, with comments and YAML scaffolding removed.
    """
    joined: list[str] = []
    buffer = ""
    for raw in workflow.splitlines():
        line = raw.strip().removeprefix("run:").strip().removeprefix("- ").strip()
        if not line or line.startswith("#"):
            continue
        if line.endswith("\\"):
            buffer += line[:-1].strip() + " "
            continue
        joined.append((buffer + line).strip())
        buffer = ""
    if buffer:
        joined.append(buffer.strip())
    return [line.removeprefix("if ").strip() for line in joined]


def test_ci_yml_runs_pip_audit_and_lockfile_check(workflow_sources: dict[str, str]) -> None:
    """``ci.yml`` must install the frozen lockfile closure and run ``pip-audit``.

    ``uv sync --frozen`` installs exactly the committed ``uv.lock``
    closure with its pinned hashes and fails if the lock is stale — so it
    subsumes the old ``uv lock --check`` step. A bare ``uv pip install -e`` must
    NOT reappear, since it would resolve fresh from ``pyproject.toml`` and defeat
    the hash-checked-install guarantee.
    """

    ci = workflow_sources.get("ci.yml")
    assert ci is not None
    assert "uv sync --frozen" in ci, (
        "ci.yml must install the frozen uv.lock closure via `uv sync --frozen`"
    )
    # `uv pip install` is still banned for installing *this project* --
    # that is the unpinned resolution the frozen install exists to prevent. The audit
    # canary installs one known-vulnerable release into a throwaway environment,
    # which is neither this project nor a resolution, and says so with
    # `--no-deps --python`. Anything else is the original defect.
    for line in _script_lines(ci):
        if "uv pip install" not in line:
            continue
        assert "--no-deps" in line and "--python" in line, (
            f"ci.yml must not fall back to an unpinned `uv pip install` resolution: {line!r}"
        )
    # `assert "pip-audit" in ci` used to live here. It is the assertion
    # that let the broken `uvx pip-audit` invocation through for as long as it was
    # broken --
    # a substring check the defect satisfied. The real guarantees are asserted
    # in test_ci_yml_audits_the_project_closure_not_the_scanner below.


def test_ci_yml_audits_the_project_closure_not_the_scanner(
    workflow_sources: dict[str, str],
) -> None:
    """The scan must name what it audits, and the scanner must be pinned.

    The step was ``uvx --quiet pip-audit --strict``. ``uvx`` runs the
    tool in its own ephemeral environment, and ``pip-audit`` with no
    requirements file audits the environment it happens to be in, so CI was
    scanning pip-audit's own dependencies. A CVE in ``httpx2`` or ``pydantic``
    could not have failed the build, because neither was ever in the inventory.
    """

    ci = workflow_sources.get("ci.yml")
    assert ci is not None

    invocations = [line for line in _script_lines(ci) if line.startswith(("uvx", "pip-audit"))]
    assert invocations, "No pip-audit invocation found in ci.yml"

    for line in invocations:
        assert "-r " in line or "--requirement" in line or "--path" in line, (
            "Pip-audit must be pointed at the project's dependency "
            f"closure, not at whatever environment it lands in: {line!r}"
        )
        assert "--strict" in line, f"Pip-audit must fail on collection errors: {line!r}"
        assert "--from 'pip-audit==" in line or '--from "pip-audit==' in line, (
            f"Pin the scanner so the gate cannot move under us: {line!r}"
        )

    assert "uv export --frozen" in ci, (
        "The audited closure must come from the committed lock, not a fresh resolution"
    )
    # Both the core install and the CLI extra ship to users, so both are audited.
    assert "--extra cli" in ci, "The CLI extra's dependencies must be audited too"
    # The dev tooling runs on maintainer machines and inside this
    # workflow, so a CVE there is worth stopping for even though it never ships.
    assert "--extra dev" in ci, "The dev extra's dependencies must be audited too"


def test_ci_yml_asserts_what_the_audit_actually_covered(
    workflow_sources: dict[str, str],
) -> None:
    """The scan's inventory is checked, and the gate is proven able to fail.

    Pointing the scanner at an export fixed what it scanned, but nothing looked
    at what came back. ``pip-audit --strict -r <empty file>`` exits 0, so a renamed uv flag
    or a silently short export reproduces the original failure -- a green gate
    covering nothing -- one level removed. And a gate nobody has watched go red
    is a gate nobody has tested.
    """

    ci = workflow_sources.get("ci.yml")
    assert ci is not None

    # The packages whose absence from an inventory would mean the SDK itself, or
    # the tooling that builds it, went unscanned.
    checks = {
        line.split()[1]: set(line.split()[2:])
        for line in _script_lines(ci)
        if line.startswith("check audit-")
    }
    assert {"httpx2", "pydantic"} <= checks.get("audit-core.txt", set()), (
        "The core inventory must be asserted to contain httpx2 and pydantic"
    )
    assert {"typer", "rich"} <= checks.get("audit-cli.txt", set()), (
        "The CLI inventory must be asserted to contain the CLI dependencies"
    )
    assert {"mypy", "ruff", "pytest"} <= checks.get("audit-dev.txt", set()), (
        "The dev inventory must be asserted to contain the build tooling"
    )
    assert "the audit did not cover it" in ci, (
        "A missing package must fail the step with a message that says why"
    )

    assert "--path" in ci and "jinja2==2.10" in ci, (
        "ci.yml must prove the audit gate can fail, against a release with known advisories"
    )
    assert "the gate proves nothing" in ci, (
        "The canary must fail loudly when pip-audit clears a vulnerable release"
    )

    assert "--format json --output" in ci, (
        "Audit results must be machine-readable, not only console output"
    )
    assert "upload-artifact" in ci, "Audit inventories must outlive the run"


def test_uv_lock_is_committed() -> None:
    """``uv.lock`` must be committed alongside ``pyproject.toml`` for reproducible installs."""

    assert (_REPO_ROOT / "uv.lock").exists(), (
        "uv.lock is missing — regenerate via `uv lock` and commit."
    )


def test_scratch_artifacts_ignored() -> None:
    """Local scratch artifacts must be gitignored (dev.ipynb leaked a JWT once)."""

    gitignore = (_REPO_ROOT / ".gitignore").read_text()
    for entry in ("dev.ipynb", "test.ipynb", ".ipynb_checkpoints/"):
        assert entry in gitignore.splitlines(), (
            f".gitignore is missing the scratch-artifact entry {entry!r}."
        )
    # `*.png` and `*.b64` must be ignored. Only two
    # fixed file names were, so a screenshot or a base64 token dump under any
    # other name was one `git add .` from a commit.
    for pattern in ("*.png", "*.b64"):
        assert pattern in gitignore.splitlines(), f".gitignore is missing the {pattern!r} pattern."


_ALLOWED_PNG_REINCLUDES = {"!website/static/img/contributing/*.png"}


def test_png_reincludes_stay_narrow() -> None:
    """Docs screenshots are the only PNGs git may track.

    A broad negation such as ``!*.png`` would undo the ``*.png`` ignore rule for
    every screenshot.
    """
    gitignore = (_REPO_ROOT / ".gitignore").read_text().splitlines()
    reincludes = {line for line in gitignore if line.startswith("!") and ".png" in line}
    assert reincludes <= _ALLOWED_PNG_REINCLUDES, reincludes
    tracked = subprocess.run(
        ["git", "ls-files", "*.png"], cwd=_REPO_ROOT, capture_output=True, text=True, check=True
    ).stdout.split()
    stray = [path for path in tracked if not path.startswith("website/static/img/contributing/")]
    assert stray == [], f"PNG files tracked outside the docs screenshot folder: {stray}"


def test_openapi_specs_are_not_committed() -> None:
    """The OpenAPI specs are SAS's files; only the lock and SOURCES.md are tracked."""

    gitignore = (_REPO_ROOT / ".gitignore").read_text().splitlines()
    assert "openapi_definitions/*.yml" in gitignore
    tracked = subprocess.run(
        ["git", "ls-files", "openapi_definitions"],
        cwd=_REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert tracked == ["openapi_definitions/SOURCES.md"], tracked


# The branching page, the changelog and a Contributing page once named
# maintainer-only paths that live in the maintainers' private repository, so
# the published copies pointed at nothing.
_INTERNAL_PATH = re.compile(
    r"(?<![/\w.-])(?:internal|security)/"  # a directory, not a URL segment
    r"|backlog\.md|LEARNINGS\.md|\.claude/|\.vscode/"
)
_PUBLISHED_PROSE = sorted(
    path
    for pattern in (
        "README.md",
        "CONTRIBUTING.md",
        "CHANGELOG.md",
        "SECURITY.md",
        "SUPPORT.md",
        "website/docs/**/*.md",
        "website/docs/**/*.mdx",
        "examples/**/*.md",
        "examples/**/*.ipynb",
    )
    for path in _REPO_ROOT.glob(pattern)
    if "website/docs/api/generated" not in path.as_posix()
)


@pytest.mark.parametrize("path", _PUBLISHED_PROSE, ids=lambda p: str(p.relative_to(_REPO_ROOT)))
def test_published_prose_names_no_internal_path(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    hits = sorted({match.group() for match in _INTERNAL_PATH.finditer(text)})
    assert not hits, (
        f"{path.relative_to(_REPO_ROOT)} is published and names maintainer-only paths "
        f"that do not exist in this repository: {hits}"
    )


def test_scratch_artifacts_not_tracked() -> None:
    """Scratch artifacts must never be tracked in git."""

    import subprocess

    if not (_REPO_ROOT / ".git").exists():
        pytest.skip("not a git checkout (sdist run)")
    result = subprocess.run(
        ["git", "ls-files", "dev.ipynb", "test.ipynb", "alert_refs.json"],
        cwd=_REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == "", "Scratch artifacts are tracked in git: " + result.stdout


def test_ci_yml_installs_docs_tooling_from_the_lock(
    workflow_sources: dict[str, str],
) -> None:
    """Every job installs the committed closure, not a fresh resolution.

    The docs job used ``pip install -e '.[dev]'`` while the verify job
    used ``uv sync --frozen``. The docs job's whole purpose is comparing
    generated output against what is committed, so an upstream
    ``pydoc-markdown`` release inside the ``>=4.8,<5`` range could turn it red
    with no change in this repository.
    """
    unpinned = sorted(
        name for name, source in workflow_sources.items() if "pip install -e" in source
    )
    assert not unpinned, (
        "Every workflow installs the frozen lock closure; an unpinned "
        f"editable install defeats the hash-checked-install guarantee: {unpinned}"
    )

    ci = workflow_sources.get("ci.yml")
    assert ci is not None
    assert ci.count("uv sync --frozen") >= 2, (
        "The verify job and the docs job must both install from the lock"
    )

    # The deployed site and the drift check must render the reference the same
    # way; deploy-doc used to hand-roll the __init__.md rename instead.
    # Both deploying workflows build through one composite action.
    action = (_REPO_ROOT / ".github" / "actions" / "build-docs" / "action.yml").read_text()
    assert "tools.merge_api_reference" in action, (
        "The docs build must fold the reference with the same tool ci.yml "
        "checks it against, or the published site can differ from the check"
    )
    assert "uv lock --check" in action and "uv sync --frozen" in action
    for name in ("deploy-doc.yml", "release.yml"):
        assert "uses: ./.github/actions/build-docs" in workflow_sources[name], name


def test_ci_yml_smoke_tests_the_installed_package(
    workflow_sources: dict[str, str],
) -> None:
    """The artifact users install is tested, on the platforms we claim.

    ``tools/wheel_smoke.py`` builds the wheel, installs it into a clean
    venv and imports it from a directory holding no source. It was added under
    Named in the release-acceptance doc, and run by no automation. The
    package metadata also declares ``OS Independent`` while every job ran on
    Ubuntu.
    """
    ci = workflow_sources.get("ci.yml")
    assert ci is not None

    assert "tools.wheel_smoke" in ci, (
        "The wheel smoke test must run in CI, not only in release prose"
    )
    for platform in ("macos-latest", "windows-latest"):
        assert platform in ci, f"Pyproject declares OS Independent; {platform} must be exercised"


# --- Workflow parsing and install steps --------------------------------------


def _run_blocks(path: Path) -> list[str]:
    import yaml

    workflow = yaml.safe_load(path.read_text())
    return [
        str(step["run"])
        for job in workflow.get("jobs", {}).values()
        for step in job.get("steps", [])
        if "run" in step
    ]


@pytest.mark.parametrize("path", _WORKFLOWS, ids=lambda path: path.name)
def test_every_workflow_is_valid_yaml(path: Path) -> None:
    """A step name with ": " in it made perf.yml unparseable, so it never ran."""
    import yaml

    assert isinstance(yaml.safe_load(path.read_text()), dict)


@pytest.mark.parametrize("path", _WORKFLOWS, ids=lambda path: path.name)
def test_every_frozen_install_follows_a_lock_check(path: Path) -> None:
    """`uv sync --frozen` installs a stale lock without complaint."""
    for block in _run_blocks(path):
        lines = [line.strip() for line in block.splitlines()]
        for index, line in enumerate(lines):
            if line.startswith(("uv sync --frozen", "uv export --frozen")):
                assert "uv lock --check" in lines[:index] or any(
                    "uv lock --check" in earlier for earlier in _run_blocks(path)
                ), f"{path.name}: {line!r} runs without `uv lock --check`"


@pytest.mark.parametrize("path", _WORKFLOWS, ids=lambda path: path.name)
def test_uv_is_installed_at_a_pinned_version(path: Path) -> None:
    for block in _run_blocks(path):
        for line in block.splitlines():
            if "pip install" in line and " uv" in line:
                assert '"uv==' in line, f"{path.name}: {line.strip()!r} does not pin uv"


def test_the_audit_canary_requires_the_planted_advisories() -> None:
    """Any non-zero scanner exit used to count as detection."""
    ci = _REPO_ROOT / ".github" / "workflows" / "ci.yml"
    canary = next(block for block in _run_blocks(ci) if "audit-canary-venv" in block)
    assert "--output audit-canary.json" in canary
    assert '"jinja2"' in canary
    assert "status != 1" in canary


# --- Dependency drift and audit exceptions -----------------------------------


def test_ci_runs_the_suite_against_the_highest_allowed_dependencies() -> None:
    """The frozen lock pinned typer 0.24; a fresh install resolved 0.27.

    Every CI job installed the lock, so the typer-0.27 code path the
    release candidate was written for ran nowhere in CI.
    """
    ci = _REPO_ROOT / ".github" / "workflows" / "ci.yml"
    assert any("tools.verify_matrix --highest" in block for block in _run_blocks(ci)), (
        "ci.yml must run tools.verify_matrix --highest"
    )


def test_the_python_audit_exception_is_dated_not_a_literal_flag() -> None:
    """A `--ignore-vuln` written into the workflow has no expiry anything enforces."""
    ci = (_REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "--ignore-vuln GHSA" not in ci, (
        "Put the exception in audit-exceptions.json with a review_by date"
    )
    assert "tools.check_pip_audit" in ci
    assert (_REPO_ROOT / "audit-exceptions.json").is_file()

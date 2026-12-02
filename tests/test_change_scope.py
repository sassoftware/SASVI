# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Tests for tools.change_scope, which picks the offline tests a change needs."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from tools import change_scope

_REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize(
    ("paths", "scope"),
    [
        (["examples/alerts_examples.ipynb"], "docs"),
        (["examples/README.md", "website/docs/Guides/examples.md"], "docs"),
        (["examples/sas_studio_example.py"], "docs"),
        (["examples/alerts_examples.ipynb", "src/sasvi/alerts/_alert.py"], "full"),
        # The root README is the PyPI project page, so it is part of the package.
        (["README.md"], "full"),
        (["tests/test_examples_hygiene.py"], "full"),
        (["examplesX/a.py"], "full"),
        # No file list means the range was not read.
        ([], "full"),
        ([""], "full"),
    ],
)
def test_scope_for(paths: list[str], scope: str) -> None:
    assert change_scope.scope_for(paths) == scope


def test_an_unreadable_range_runs_the_full_suite() -> None:
    assert change_scope.changed_files("no-such-ref-x", "HEAD") is None
    assert change_scope.scope_for(change_scope.changed_files("no-such-ref-x") or []) == "full"


@pytest.mark.parametrize(
    ("environ", "expected"),
    [
        ({"PRE_COMMIT_FROM_REF": "a" * 40, "PRE_COMMIT_TO_REF": "b" * 40}, ("a" * 40, "b" * 40)),
        # A new branch: pre-commit passes 40 zeros as the remote ref.
        (
            {"PRE_COMMIT_FROM_REF": "0" * 40, "PRE_COMMIT_TO_REF": "b" * 40},
            ("origin/main", "b" * 40),
        ),
        ({}, ("origin/main", "HEAD")),
    ],
)
def test_push_range(environ: dict[str, str], expected: tuple[str, str]) -> None:
    assert change_scope.push_range(environ) == expected


def test_the_docs_scope_runs_only_existing_offline_test_files() -> None:
    args = change_scope.pytest_args("docs")
    targets = [arg for arg in args if arg.startswith("tests/")]
    assert targets and all((_REPO_ROOT / target).is_file() for target in targets)
    assert "tests/test_examples_hygiene.py" in targets
    assert args[args.index("-m") + 1] == change_scope.OFFLINE_MARKERS
    assert change_scope.pytest_args("full")[0] == "tests"


def test_the_pre_push_hook_runs_the_scoped_tests() -> None:
    config = yaml.safe_load((_REPO_ROOT / ".pre-commit-config.yaml").read_text())
    hooks = {hook["id"]: hook for repo in config["repos"] for hook in repo.get("hooks", [])}
    assert "tools.change_scope --run-tests" in hooks["offline-tests"]["entry"]


def test_ci_skips_the_package_jobs_only_for_a_docs_only_pull_request() -> None:
    """A push to main always runs every job; only a pull request can be scoped."""
    jobs = yaml.safe_load((_REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text())["jobs"]
    for name in ("verify", "cli-highest", "package"):
        assert jobs[name]["needs"] == "changes"
        assert jobs[name]["if"] == "needs.changes.outputs.scope == 'full'"
    assert jobs["examples-and-docs"]["if"] == "needs.changes.outputs.scope == 'docs'"
    script = jobs["changes"]["steps"][-1]["run"]
    assert 'if [ "$EVENT" = pull_request ]' in script and "scope=full" in script
    # Every job other than `changes` waits for it, so no job runs unscoped.
    assert {name for name, job in jobs.items() if job.get("needs") != "changes"} == {
        "changes",
        "docs",
    }

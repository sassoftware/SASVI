# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``scripts/promote.sh`` against scratch repositories.

A bare repository stands in for the public GitHub remote. Each test builds a
private ``dev`` with an internal-only path, seeds the public ``main`` with a
promote, and runs the script from the private clone.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "promote.sh"
_PROMOTE = "chore: promote production from dev"

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")


def _env(home: Path) -> dict[str, str]:
    (home / "gitconfig").write_text("[init]\n\tdefaultBranch = dev\n")
    return {
        **os.environ,
        "GIT_CONFIG_GLOBAL": str(home / "gitconfig"),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }


class Repos:
    """A private working clone and a bare public remote."""

    def __init__(self, tmp_path: Path) -> None:
        self.env = _env(tmp_path)
        self.public = tmp_path / "public.git"
        self.work = tmp_path / "work"
        self.git("init", "--bare", "-b", "main", str(self.public), cwd=tmp_path)
        self.work.mkdir()
        self.git("init", "-b", "dev")
        self.git("remote", "add", "public", str(self.public))
        self.write("README.md", "hello\n")
        self.write("pyproject.toml", '[project]\nname = "x"\nversion = "1.0.0"\n')
        self.write("internal/plan.md", "private\n")
        self.commit("start")
        # Seed the public main with a promote of dev minus internal/.
        self.git("checkout", "-q", "--orphan", "seed")
        self.git("rm", "-r", "-q", "--cached", "internal")
        self.git("commit", "-q", "-m", _PROMOTE)
        self.git("push", "-q", "public", "seed:main")
        self.git("checkout", "-q", "-f", "dev")
        self.git("branch", "-q", "-D", "seed")

    def git(self, *args: str, cwd: Path | None = None) -> str:
        return subprocess.run(
            ["git", *args],
            cwd=cwd or self.work,
            env=self.env,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

    def write(self, name: str, text: str) -> None:
        path = self.work / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def commit(self, message: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def promote(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(_SCRIPT), "--no-pr", *args],
            cwd=self.work,
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )

    def public_branches(self) -> list[str]:
        out = self.git("for-each-ref", "--format=%(refname:short)", "refs/heads", cwd=self.public)
        return out.split()

    def public_file(self, ref: str, name: str) -> str:
        return self.git("show", f"{ref}:{name}", cwd=self.public)

    def foreign_commit_on_main(self, name: str, text: str) -> None:
        """Simulate a contributor pull request merged on the public main."""
        clone = self.work.parent / "contributor"
        self.git("clone", "-q", "-b", "main", str(self.public), str(clone), cwd=self.work.parent)
        (clone / name).write_text(text)
        self.git("commit", "-q", "-am", "Fix a typo", cwd=clone)
        self.git("push", "-q", "origin", "main", cwd=clone)


@pytest.fixture
def repos(tmp_path: Path) -> Repos:
    return Repos(tmp_path)


def test_a_promote_goes_to_a_branch_on_top_of_public_main(repos: Repos) -> None:
    main_before = repos.git("rev-parse", "public/main")
    repos.write("README.md", "hello again\n")
    repos.commit("change")

    result = repos.promote()

    assert result.returncode == 0, result.stderr
    branches = [b for b in repos.public_branches() if b.startswith("promote/")]
    assert len(branches) == 1
    branch = branches[0]
    # main itself is untouched; the pull request changes it.
    assert repos.git("rev-parse", "main", cwd=repos.public) == main_before
    assert repos.git("rev-parse", f"{branch}^", cwd=repos.public) == main_before
    assert repos.git("log", "-1", "--format=%s", branch, cwd=repos.public) == _PROMOTE
    assert repos.public_file(branch, "README.md") == "hello again"
    files = repos.git("ls-tree", "-r", "--name-only", branch, cwd=repos.public).split()
    assert "internal/plan.md" not in files
    # The private checkout is left alone.
    assert repos.git("rev-parse", "--abbrev-ref", "HEAD") == "dev"


def test_a_version_bump_names_the_branch_after_the_version(repos: Repos) -> None:
    repos.write("pyproject.toml", '[project]\nname = "x"\nversion = "1.1.0"\n')
    repos.commit("release 1.1.0")

    result = repos.promote()

    assert result.returncode == 0, result.stderr
    assert "promote/v1.1.0" in repos.public_branches()


def test_nothing_to_promote_pushes_nothing(repos: Repos) -> None:
    result = repos.promote()

    assert result.returncode == 0, result.stderr
    assert "Nothing to promote" in result.stdout
    assert repos.public_branches() == ["main"]


def test_no_push_shows_the_commit_and_pushes_nothing(repos: Repos) -> None:
    repos.write("README.md", "changed\n")
    repos.commit("change")

    result = repos.promote("--no-push")

    assert result.returncode == 0, result.stderr
    assert "--no-push" in result.stdout
    assert repos.public_branches() == ["main"]


def test_a_contributor_change_on_main_blocks_the_promote(repos: Repos) -> None:
    """The promote would revert a pull request merged on main."""
    repos.foreign_commit_on_main("README.md", "hello, fixed\n")
    repos.write("pyproject.toml", '[project]\nname = "x"\nversion = "1.1.0"\n')
    repos.commit("release")

    result = repos.promote()

    assert result.returncode == 1
    assert "Fix a typo" in result.stderr
    assert "README.md" in result.stderr
    assert repos.public_branches() == ["main"]


def test_the_contributor_change_passes_once_it_is_in_dev(repos: Repos) -> None:
    repos.foreign_commit_on_main("README.md", "hello, fixed\n")
    repos.write("README.md", "hello, fixed\n")
    repos.write("pyproject.toml", '[project]\nname = "x"\nversion = "1.1.0"\n')
    repos.commit("bring the fix into dev")

    result = repos.promote()

    assert result.returncode == 0, result.stderr
    assert repos.public_file("promote/v1.1.0", "README.md") == "hello, fixed"


def test_allow_overwrite_reverts_on_purpose_with_a_warning(repos: Repos) -> None:
    repos.foreign_commit_on_main("README.md", "hello, fixed\n")
    repos.write("pyproject.toml", '[project]\nname = "x"\nversion = "1.1.0"\n')
    repos.commit("release")

    result = repos.promote("--allow-overwrite")

    assert result.returncode == 0, result.stderr
    assert "WARNING" in result.stderr
    assert repos.public_file("promote/v1.1.0", "README.md") == "hello"


def test_a_missing_public_remote_is_explained(repos: Repos) -> None:
    result = repos.promote("--remote", "github")

    assert result.returncode == 1
    assert "git remote add" in result.stderr


def test_the_first_promote_onto_a_main_without_pyproject_succeeds(tmp_path: Path) -> None:
    """The public main starts as the starter kit, which has no pyproject.toml.

    Reading the old version failed under ``set -o pipefail`` and ended the script
    with no message after the overwrite warning.
    """
    env = _env(tmp_path)
    public = tmp_path / "kit.git"
    work = tmp_path / "work"
    kit = tmp_path / "kit"

    def git(*args: str, cwd: Path) -> str:
        return subprocess.run(
            ["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True
        ).stdout.strip()

    git("init", "--bare", "-b", "main", str(public), cwd=tmp_path)
    kit.mkdir()
    git("init", "-b", "main", cwd=kit)
    (kit / "README.md").write_text("PROJECT_NAME\n")
    git("add", "-A", cwd=kit)
    git("commit", "-q", "-m", "Initial commit", cwd=kit)
    git("push", "-q", str(public), "main", cwd=kit)
    work.mkdir()
    git("init", "-b", "dev", cwd=work)
    git("remote", "add", "public", str(public), cwd=work)
    (work / "README.md").write_text("hello\n")
    (work / "pyproject.toml").write_text('[project]\nname = "x"\nversion = "0.1.0"\n')
    git("add", "-A", cwd=work)
    git("commit", "-q", "-m", "start", cwd=work)

    result = subprocess.run(
        ["bash", str(_SCRIPT), "--no-pr", "--allow-overwrite"],
        cwd=work,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    branches = git("for-each-ref", "--format=%(refname:short)", "refs/heads", cwd=public).split()
    assert "promote/v0.1.0" in branches

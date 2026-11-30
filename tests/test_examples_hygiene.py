# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression guards for the committed example notebooks.

The examples are the canonical learn-by-doing on-ramp for the SDK, so they
must never carry credentials, cached bearer tokens, or an unexplained
``verify_ssl=False`` that teaches users to disable TLS verification.
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path
from typing import Any

import pytest

from tests.doc_fences import python_fences_from_text

_REPO_ROOT = Path(__file__).resolve().parent.parent
_EXAMPLES_DIR = _REPO_ROOT / "examples"
_DOCS_DIR = _REPO_ROOT / "website" / "docs"
# Notebooks in subfolders (examples/custom_endpoints/) get the same checks.
_NOTEBOOKS = sorted(_EXAMPLES_DIR.rglob("*.ipynb"))
# Script examples are committed and copied just like notebooks, so they
# get the same secret and hostname guards.
_SCRIPT_EXAMPLES = sorted(_EXAMPLES_DIR.rglob("*.py"))
# Docs pages are published, so a
# verify_ssl=False in a published python fence must carry the warning too.
_DOC_PAGES = sorted([*_DOCS_DIR.rglob("*.md"), *_DOCS_DIR.rglob("*.mdx")])

# JWTs are three base64url segments; the eyJ prefix is the encoded '{"' of the
# header. Long matches are token-shaped, not vocabulary.
_JWT_RE = re.compile(r"eyJ[A-Za-z0-9_-]{20,}")

# The full mandated two-sentence comment. Both sentences
# are required — a half-comment dropping the production warning is not enough.
_TLS_WARNING_FULL = (
    "Only for testing with self-signed certificates. Do not disable SSL verification in production."
)

# Internal SAS infrastructure hostnames must never be committed (hard rule 1).
# example.com placeholders are allowed.
# The guard matched only ``*.race.sas.com`` and ``*.unx.sas.com``, so a
# tenant on any other SAS subdomain passed. Every ``*.sas.com`` host now trips
# it unless it is one of the public SAS web properties the docs link to, or the
# ``example.sas.com`` placeholder the redaction tests use. The lookbehinds keep
# a pattern such as ``*.race.sas.com`` or ``*.race/unx.sas.com`` in prose from
# matching while a real ``https://`` URL still does.
_SAS_HOST_RE = re.compile(r"(?<![\w.-])(?<!(?<!/)/)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.sas\.com\b")
_PUBLIC_SAS_HOSTS = frozenset({
    "communities.sas.com",
    "developer.sas.com",
    "documentation.sas.com",
    "go.documentation.sas.com",
    "support.sas.com",
    "www.sas.com",
})
_PLACEHOLDER_SAS_HOSTS = frozenset({"example.sas.com"})


def internal_sas_hosts(text: str) -> list[str]:
    """Return the ``*.sas.com`` hosts in ``text`` that are neither public nor placeholders."""
    allowed = _PUBLIC_SAS_HOSTS | _PLACEHOLDER_SAS_HOSTS
    return sorted({host for host in _SAS_HOST_RE.findall(text) if host.lower() not in allowed})


def _normalize_ws(text: str) -> str:
    return " ".join(text.split())


def _notebook_code_lines(path: Path) -> list[str]:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    lines: list[str] = []
    for cell in notebook.get("cells", []):
        # Markdown cells may discuss verify_ssl=False in prose; only code
        # cells teach by example.
        if cell.get("cell_type") != "code":
            continue
        source = cell.get("source", [])
        if isinstance(source, str):
            lines.extend(source.split("\n"))
        else:
            lines.extend(source)
    return lines


def test_examples_exist() -> None:
    assert _NOTEBOOKS, "examples/ should contain the documented notebooks"


@pytest.mark.parametrize("path", [*_NOTEBOOKS, *_SCRIPT_EXAMPLES], ids=lambda p: p.name)
def test_example_notebooks_carry_no_secrets(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert not _JWT_RE.search(text), (
        f"{path.name} contains a JWT-shaped string; strip outputs and never commit cached tokens."
    )
    assert "Orion123" not in text, f"{path.name} contains a hardcoded tenant password."


@pytest.mark.parametrize(
    "path",
    [*_NOTEBOOKS, *_SCRIPT_EXAMPLES, *_DOC_PAGES],
    ids=lambda p: str(p.relative_to(_REPO_ROOT)),
)
def test_no_internal_hostnames(path: Path) -> None:
    # Reject committed internal SAS tenant hostnames in notebooks
    # (including output cells — whole-file scan) and published docs.
    hits = internal_sas_hosts(path.read_text(encoding="utf-8"))
    assert not hits, (
        f"{path.relative_to(_REPO_ROOT)} contains internal SAS hostname(s) {hits}; "
        "use an example.com placeholder."
    )


def test_no_tracked_file_names_an_internal_host() -> None:
    """No tracked file, on any branch that may be published, names an internal host.

    The guard above covered notebooks, examples and the published docs.
    A security report once named three real tenants in a tracked file. Every
    tracked file may be published, so the check covers all of them.
    """
    import shutil
    import subprocess

    git = shutil.which("git")
    if git is None or not (_REPO_ROOT / ".git").exists():
        pytest.skip("not a git checkout")
    tracked = subprocess.run(
        [git, "ls-files", "-z"], cwd=_REPO_ROOT, capture_output=True, check=True
    ).stdout.split(b"\0")
    offenders: dict[str, list[str]] = {}
    for name in filter(None, tracked):
        path = _REPO_ROOT / name.decode()
        if not path.is_file():
            continue
        hits = internal_sas_hosts(path.read_bytes().decode("utf-8", "replace"))
        if hits:
            offenders[name.decode()] = hits
    assert not offenders, f"internal SAS hostnames in tracked files: {sorted(offenders)}"


def test_any_sas_subdomain_counts_as_internal_unless_public_or_placeholder() -> None:
    # The internal hosts are assembled at run time so this file, which the
    # tracked-file scan below reads too, never carries one as a literal.
    tenant = "tenant.unx" + ".sas.com"
    remote = "gitlab" + ".sas.com"
    text = f"""
    SASVI_BASE_URL=https://{tenant}
    remote: {remote}
    docs: https://developer.sas.com/apis and https://support.sas.com/x
    placeholder: https://example.sas.com
    the guard used to match only *.race.sas.com and *.unx.sas.com
    a review wrote the same as `*.race/unx{".sas.com"}`
    viya.example.com is not a SAS host
    """
    assert internal_sas_hosts(text) == [remote, tenant]
    assert internal_sas_hosts("Developer.SAS.com") == []


@pytest.mark.parametrize("path", _NOTEBOOKS, ids=lambda p: p.name)
def test_example_notebooks_explain_disabled_tls(path: Path) -> None:
    for line in _notebook_code_lines(path):
        if "verify_ssl=False" in line:
            assert _TLS_WARNING_FULL in _normalize_ws(line), (
                f"{path.name} disables TLS verification without the full "
                "self-signed-certificates warning comment (both sentences)."
            )


def _python_fences(text: str) -> list[str]:
    """Return the body of each ```python / ```py fenced code block in ``text``."""
    return [fence.source for fence in python_fences_from_text(text)]


@pytest.mark.parametrize("path", _DOC_PAGES, ids=lambda p: str(p.relative_to(_REPO_ROOT)))
def test_docs_explain_disabled_tls(path: Path) -> None:
    # Only python code fences teach by example; prose mentions of verify_ssl are
    # explanatory. Within a fence that disables TLS, the full two-sentence
    # warning must appear somewhere in that same fence (a preceding-line comment
    # is the doc convention).
    for fence in _python_fences(path.read_text(encoding="utf-8")):
        if "verify_ssl=False" in fence or "verify=False" in fence:
            assert _TLS_WARNING_FULL in _normalize_ws(fence), (
                f"{path.relative_to(_REPO_ROOT)} disables TLS verification in a python code "
                "block without the full self-signed-certificates warning comment (both sentences)."
            )


# --- Notebook write gates, owned cleanup and setup ---------------------

#: Bound-object methods that create, change or delete tenant data.
#: `disposition` and `rate_productivity` were missing, so the alerts
#: notebook dispositioned and rated pre-existing tenant alerts while this gate
#: passed vacuously. The set now names every verb the notebooks use for a write.
_MUTATING_METHODS = frozenset({
    "add",
    "add_cell",
    "add_document",
    "assign",
    "bulk_upsert",
    "cancel",
    "claim",
    "complete",
    "create",
    "delete",
    "disposition",
    "duplicate",
    "post",
    "put",
    "rate_productivity",
    "release",
    "remove",
    "start",
    "style",
    "submit_async_job",
    "sync",
    "update",
    "update_fields",
    "upload",
    "upsert",
})


def _code_cells(path: Path) -> list[str]:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    return [
        "".join(cell.get("source", []))
        for cell in notebook.get("cells", [])
        if cell.get("cell_type") == "code"
    ]


def _markdown(path: Path) -> str:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    return "\n".join(
        "".join(cell.get("source", []))
        for cell in notebook.get("cells", [])
        if cell.get("cell_type") == "markdown"
    )


def _is_dry_run(call: ast.Call) -> bool:
    """True for a call that passes ``dry_run=True``, which only plans and writes nothing."""
    return any(
        keyword.arg == "dry_run"
        and isinstance(keyword.value, ast.Constant)
        and keyword.value.value is True
        for keyword in call.keywords
    )


def _ungated_writes(source: str, flag: str) -> list[str]:
    """Return mutating calls in ``source`` that no ``if <flag>:`` encloses."""
    import ast

    found: list[str] = []

    def visit(node: ast.AST, gated: bool) -> None:
        if isinstance(node, ast.If) and isinstance(node.test, ast.Name) and node.test.id == flag:
            for child in node.body:
                visit(child, True)
            for child in node.orelse:
                visit(child, gated)
            return
        if (
            not gated
            and isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in _MUTATING_METHODS
            and not _is_dry_run(node)
        ):
            found.append(ast.unparse(node)[:80])
        for child in ast.iter_child_nodes(node):
            visit(child, gated)

    visit(ast.parse(source), False)
    return found


@pytest.mark.parametrize("path", _NOTEBOOKS, ids=lambda p: p.name)
def test_a_write_flag_named_in_prose_gates_every_write(path: Path) -> None:
    """A notebook that promises a write gate defines it and puts every write behind it.

    The documents notebook said comment creation stayed behind
    ``RUN_WRITES``; no cell defined the flag, and every write ran
    unconditionally against an existing tenant document.
    """
    for flag in sorted(set(re.findall(r"\b(RUN_[A-Z_]+)\b", _markdown(path)))):
        cells = _code_cells(path)
        assert any(re.search(rf"^{flag}\s*=\s*False\b", cell, re.M) for cell in cells), (
            f"{path.name} names {flag} in prose but no code cell sets it to False"
        )
        ungated: list[str] = []
        for cell in cells:
            if _is_write_guard(cell, flag):
                # Run All stops at the guard, so no later cell runs with the flag off.
                break
            ungated.extend(_ungated_writes(cell, flag))
        assert not ungated, f"{path.name}: writes outside `if {flag}:`: {ungated}"


def _is_write_guard(source: str, flag: str) -> bool:
    """True when a top-level statement of ``source`` raises unless ``flag`` is set."""
    for node in ast.parse(source).body:
        if (
            isinstance(node, ast.If)
            and isinstance(node.test, ast.UnaryOp)
            and isinstance(node.test.op, ast.Not)
            and isinstance(node.test.operand, ast.Name)
            and node.test.operand.id == flag
            and any(isinstance(child, ast.Raise) for child in node.body)
        ):
            return True
    return False


def test_a_write_guard_cell_gates_the_cells_after_it() -> None:
    guard = "RUN_WRITES = False\nif not RUN_WRITES:\n    raise RuntimeError('off')\n"
    assert _is_write_guard(guard, "RUN_WRITES")
    assert not _is_write_guard("if not RUN_WRITES:\n    print('off')\n", "RUN_WRITES")
    assert not _is_write_guard("if RUN_WRITES:\n    raise RuntimeError\n", "RUN_WRITES")


def test_a_dry_run_is_not_a_write() -> None:
    assert _ungated_writes("svi.admin.synonyms.sync(desired, dry_run=True)", "RUN_WRITES") == []
    assert _ungated_writes("svi.admin.synonyms.sync(desired)", "RUN_WRITES")
    assert _ungated_writes("svi.admin.synonyms.sync(desired, dry_run=flag)", "RUN_WRITES")


def test_the_documents_notebook_writes_only_to_documents_it_created() -> None:
    cells = _code_cells(_EXAMPLES_DIR / "documents_examples.ipynb")
    write = re.compile(r"\brecord\.\w+\.(create|upload|delete)\(|\brecord\.delete\(")
    writes_to_existing = [
        line.strip()
        for cell in cells
        for line in cell.splitlines()
        if write.search(line) and not line.lstrip().startswith("#")
    ]
    assert not writes_to_existing, writes_to_existing
    assert any("owned.delete()" in cell for cell in cells), "no clean-up cell"
    # `workspace = record.workspaces.get(...)` bound a pre-existing
    # workspace to a name a later clean-up cell called `.delete()` on, which
    # the pattern above cannot see.
    derived = {
        match.group(1)
        for cell in cells
        for match in re.finditer(r"^\s*(\w+)\s*=\s*record\.", cell, re.M)
    }
    deleted = sorted(
        name for name in derived if any(re.search(rf"\b{name}\.delete\(", cell) for cell in cells)
    )
    assert not deleted, f"these names are bound from `record` and then deleted: {deleted}"


def test_the_sas_studio_example_opts_out_of_the_plaintext_guard_only_for_http() -> None:
    """The script set SASVI_ALLOW_INSECURE before it knew the scheme of the host."""
    source = (_EXAMPLES_DIR / "sas_studio_example.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    guarded = False
    for node in ast.walk(tree):
        if isinstance(node, ast.If) and "startswith('http://')" in ast.unparse(node.test):
            guarded = any("SASVI_ALLOW_INSECURE" in ast.unparse(child) for child in node.body)
    assert guarded, "SASVI_ALLOW_INSECURE must be set only when the host is http://"
    assert source.count("SASVI_ALLOW_INSECURE") == 1


# --- Notebook calls match the installed signatures ---------------------


def _offline_client() -> Any:
    from sasvi import SVIClient
    from sasvi.auth import StaticTokenProvider

    return SVIClient(base_url="https://viya.example", auth=StaticTokenProvider("t"))


def _unbound_calls(source: str, client: Any) -> list[str]:
    """Return ``svi.<...>(...)`` calls whose keywords or arity the real signature rejects."""
    import inspect

    found: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        chain: list[str] = []
        target = node.func
        while isinstance(target, ast.Attribute):
            chain.append(target.attr)
            target = target.value
        if not (isinstance(target, ast.Name) and target.id == "svi"):
            continue
        chain.reverse()
        obj = client
        try:
            for part in chain:
                obj = getattr(obj, part)
        except AttributeError:
            found.append(f"svi.{'.'.join(chain)}: no such attribute")
            continue
        if not callable(obj) or any(keyword.arg is None for keyword in node.keywords):
            continue
        keywords = {keyword.arg: None for keyword in node.keywords if keyword.arg}
        try:
            inspect.signature(obj).bind_partial(*[None] * len(node.args), **keywords)
        except TypeError as exc:
            found.append(f"svi.{'.'.join(chain)}(...): {exc}")
    return found


@pytest.mark.parametrize("path", _NOTEBOOKS, ids=lambda p: p.name)
def test_notebook_calls_bind_to_the_installed_signatures(path: Path) -> None:
    """Every ``svi.<service>.<method>(...)`` call in a notebook binds to the real signature.

    The admin notebook called ``create_from_mapping(mapping=...)`` for a
    parameter named ``items``, so the whole reference-list section raised
    ``TypeError`` on the first cell; nothing checked notebook calls.
    """
    client = _offline_client()
    unbound = [call for cell in _code_cells(path) for call in _unbound_calls(cell, client)]
    assert not unbound, f"{path.name}: {unbound}"


def test_the_call_check_sees_a_wrong_keyword() -> None:
    source = 'svi.admin.reference_lists.create_from_mapping(name="x", mapping={"A": "a"})'
    assert _unbound_calls(source, _offline_client()) == [
        "svi.admin.reference_lists.create_from_mapping(...): "
        "got an unexpected keyword argument 'mapping'"
    ]
    assert _unbound_calls("svi.alerts.list(limit=5)", _offline_client()) == []


# --- Notebook outputs ---------------------------------------------------

# A traceback frame or a printed path that names the maintainer's machine.
_LOCAL_PATH_RE = re.compile(r"~/|/Users/|/home/")


def _output_text(output: dict[str, Any]) -> str:
    parts: list[str] = []
    for key in ("text", "ename", "evalue"):
        value = output.get(key)
        if value:
            parts.append("".join(value) if isinstance(value, list) else str(value))
    parts.extend("".join(line) for line in output.get("traceback", []))
    for value in output.get("data", {}).values():
        parts.append("".join(value) if isinstance(value, list) else str(value))
    return "\n".join(parts)


@pytest.mark.parametrize("path", _NOTEBOOKS, ids=lambda p: p.name)
def test_notebook_outputs_are_one_clean_run(path: Path) -> None:
    """Committed outputs carry no traceback, no local path, and come from one run.

    Two notebooks committed tracebacks with twelve frames under the
    maintainer's home directory, one of them a tenant 500 presented as the
    example's result; nine cells carried outputs with no execution count,
    which Jupyter never produces, and eight notebooks had non-monotonic counts
    from several runs stitched together.
    """
    notebook = json.loads(path.read_text(encoding="utf-8"))
    code_cells = [cell for cell in notebook.get("cells", []) if cell.get("cell_type") == "code"]
    problems: list[str] = []
    counts: list[int] = []
    for index, cell in enumerate(code_cells):
        count = cell.get("execution_count")
        outputs = cell.get("outputs", [])
        if count is None and outputs:
            problems.append(f"code cell {index} has outputs but no execution count")
        if count is not None:
            counts.append(count)
        for output in outputs:
            if output.get("output_type") == "error":
                problems.append(
                    f"code cell {index} commits an error output ({output.get('ename')})"
                )
            hit = _LOCAL_PATH_RE.search(_output_text(output))
            if hit:
                problems.append(f"code cell {index} output names a local path ({hit.group()!r})")
    if counts and counts != sorted(set(counts)):
        problems.append(f"execution counts are not strictly increasing: {counts}")
    assert not problems, f"{path.name}: {problems}"


def test_the_output_check_sees_a_committed_traceback(tmp_path: Path) -> None:
    notebook = {
        "cells": [
            {
                "cell_type": "code",
                "execution_count": 1,
                "source": ["x"],
                "outputs": [
                    {
                        "output_type": "error",
                        "ename": "KeyError",
                        "evalue": "x",
                        "traceback": ["File ~/code/svi-sdk/src/sasvi/x.py"],
                    }
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "source": [],
                "outputs": [{"output_type": "stream", "name": "stdout", "text": ["hi"]}],
            },
            {"cell_type": "code", "execution_count": 1, "source": [], "outputs": []},
        ]
    }
    path = tmp_path / "bad.ipynb"
    path.write_text(json.dumps(notebook))
    with pytest.raises(AssertionError) as info:
        test_notebook_outputs_are_one_clean_run(path)
    message = str(info.value)
    assert "error output" in message and "local path" in message
    assert "no execution count" in message and "not strictly increasing" in message


def test_the_admin_synonym_example_removes_only_what_it_added() -> None:
    """``add`` is a no-op for an existing entry, so removing a fixed one
    could delete tenant configuration the notebook never created."""
    cells = _code_cells(_EXAMPLES_DIR / "admin_examples.ipynb")
    removing = [cell for cell in cells if "synonyms.remove(" in cell]
    assert removing
    for cell in removing:
        assert "run_suffix" in cell and "finally:" in cell, cell[:200]
    guide = (_DOCS_DIR / "Guides" / "synonyms.md").read_text(encoding="utf-8")
    assert "if not already_there:" in guide


@pytest.mark.parametrize(
    "page",
    [_EXAMPLES_DIR / "README.md", _DOCS_DIR / "Guides" / "examples.md"],
    ids=lambda p: str(p.relative_to(_REPO_ROOT)),
)
def test_notebook_setup_names_the_packages_the_notebooks_import(page: Path) -> None:
    importing_dotenv = [
        nb.name for nb in _NOTEBOOKS if any("from dotenv" in cell for cell in _code_cells(nb))
    ]
    text = page.read_text(encoding="utf-8")
    if importing_dotenv:
        assert "python-dotenv" in text and "jupyter" in text, (
            f"{page.name} does not say to install python-dotenv and jupyter, which "
            f"{importing_dotenv} need"
        )


# --- Links to and from the examples ------------------------------------------

#: A relative Markdown link target, without its #fragment.
_RELATIVE_LINK_RE = re.compile(r"\]\((?!https?://|mailto:|#)([^)#\s]+)(?:#[^)\s]*)?\)")
#: A link to a repository file from a published docs page: a GitHub blob URL
#: on main, or the RepoLink component that builds one.
_REPO_FILE_LINK_RE = re.compile(
    r"github\.com/sassoftware/SASVI/blob/main/([^)\"'#\s]+)|<RepoLink path=\"([^\"]+)\""
)


def _relative_links(path: Path) -> list[str]:
    text = _markdown(path) if path.suffix == ".ipynb" else path.read_text(encoding="utf-8")
    return _RELATIVE_LINK_RE.findall(text)


@pytest.mark.parametrize(
    "page",
    [_EXAMPLES_DIR / "README.md", *_NOTEBOOKS],
    ids=lambda p: str(p.relative_to(_REPO_ROOT)),
)
def test_relative_links_in_the_examples_resolve(page: Path) -> None:
    """A relative link from the examples README or a notebook names a file that exists.

    Two notebooks moved into ``examples/custom_endpoints/`` while the READMEs,
    the docs and the admin notebook kept linking to the old paths.
    """
    broken = [
        target for target in _relative_links(page) if not (page.parent / target).resolve().exists()
    ]
    assert not broken, f"{page.relative_to(_REPO_ROOT)} links to missing files: {broken}"


def test_the_readme_has_no_relative_links() -> None:
    """PyPI renders README.md as the project page and leaves relative links broken."""
    assert not _relative_links(_REPO_ROOT / "README.md")


@pytest.mark.parametrize(
    "page",
    [_REPO_ROOT / "README.md", *_DOC_PAGES],
    ids=lambda p: str(p.relative_to(_REPO_ROOT)),
)
def test_docs_links_to_repository_files_resolve(page: Path) -> None:
    """The README or a docs page that links to a file in the repository names one that exists."""
    text = page.read_text(encoding="utf-8")
    targets = [blob or repo for blob, repo in _REPO_FILE_LINK_RE.findall(text)]
    missing = [target for target in targets if not (_REPO_ROOT / target).exists()]
    assert not missing, (
        f"{page.relative_to(_REPO_ROOT)} links to missing repository files: {missing}"
    )


# --- Notebook setup -------------------------------------------------------------


def _dotenv_paths(source: str) -> list[Path | None]:
    """Return the path each ``load_dotenv(...)`` call names, ``None`` when it is not literal.

    Understands the shape the notebooks use: ``Path("..", ...) / ".env"``.
    """

    def literal_path(node: ast.expr) -> Path | None:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return Path(node.value)
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "Path"
            and all(isinstance(arg, ast.Constant) for arg in node.args)
        ):
            return Path(*(str(arg.value) for arg in node.args))  # type: ignore[union-attr]
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            left, right = literal_path(node.left), literal_path(node.right)
            return left / right if left is not None and right is not None else None
        return None

    paths: list[Path | None] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "load_dotenv":
            arg = (
                node.args[0]
                if node.args
                else next((kw.value for kw in node.keywords if kw.arg == "dotenv_path"), None)
            )
            paths.append(literal_path(arg) if arg is not None else None)
    return paths


@pytest.mark.parametrize("path", _NOTEBOOKS, ids=lambda p: p.name)
def test_notebooks_build_the_client_from_the_environment(path: Path) -> None:
    """Every notebook connects through ``SVIClient.from_env()`` and loads the repository .env.

    The notebooks each built a username/password client with ``verify_ssl=False``
    hard-coded, and the two in ``examples/custom_endpoints/`` loaded
    ``examples/.env`` rather than the ``.env`` at the repository root.
    ``from_env()`` takes any credential type and ``SASVI_VERIFY_SSL``, so TLS
    verification stays on unless the reader turns it off.
    """
    source = "\n".join(_code_cells(path))
    assert "SVIClient.from_env(" in source, f"{path.name} does not use SVIClient.from_env()"
    assert "verify_ssl=False" not in source, f"{path.name} hard-codes verify_ssl=False"
    dotenv = [p for cell in _code_cells(path) for p in _dotenv_paths(_strip_magics(cell))]
    for target in dotenv:
        assert target is not None, f"{path.name}: load_dotenv() path is not a literal Path"
        resolved = (path.parent / target).resolve()
        assert resolved == (_REPO_ROOT / ".env").resolve(), (
            f"{path.name} loads {resolved}, not the .env at the repository root"
        )


def _strip_magics(source: str) -> str:
    return "\n".join(
        line for line in source.splitlines() if not line.lstrip().startswith(("%", "!"))
    )


def test_the_dotenv_check_resolves_the_notebook_form() -> None:
    assert _dotenv_paths('load_dotenv(Path("..", "..") / ".env", override=False)') == [
        Path("..", "..", ".env")
    ]
    assert _dotenv_paths("load_dotenv(dotenv_path=Path('..') / '.env')") == [Path("..", ".env")]
    assert _dotenv_paths("load_dotenv(somewhere)") == [None]

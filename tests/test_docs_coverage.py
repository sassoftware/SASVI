# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Meta-tests guarding documentation coverage of the public surface.

These enforce, in the pytest gate, that (a) every handwritten public module
appears in the generated API reference and (b) every public symbol carries a
docstring. Both had silent gaps before the 2026-07 documentation sweep
(``sasvi.entities`` was absent from the reference; ruff's ``D`` rules under-report
on large modules), so they are codified here rather than left to convention.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import yaml

from tools.check_docstrings import find_undocumented

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC = _REPO_ROOT / "src" / "sasvi"

# Public top-level modules/packages that are intentionally NOT in the handwritten
# API reference:
#   - cli: an optional extra, documented in its own Guide, not the library API.
#   - api: the generated raw-bindings layer (``client.api.*``) — generated, not
#     hand-maintained, so it is not part of the handwritten reference.
_REFERENCE_EXCLUDED = {"cli", "api"}


def _public_top_level_modules() -> set[str]:
    """Return the public top-level module/package names under ``src/sasvi``."""
    names: set[str] = set()
    for entry in _SRC.iterdir():
        if entry.name.startswith("_") or entry.name in {"py.typed"}:
            continue
        if entry.is_dir() and (entry / "__init__.py").exists():
            names.add(entry.name)
        elif entry.suffix == ".py":
            names.add(entry.stem)
    return names


def test_all_public_modules_are_in_the_api_reference() -> None:
    """Every public capability module must appear in ``pydoc-markdown.yml``.

    Catches the class of gap where a new public package ships with no generated
    API-reference page (as ``sasvi.entities`` once did).
    """
    config = yaml.safe_load((_REPO_ROOT / "pydoc-markdown.yml").read_text())
    documented = {
        name.split(".", 1)[1]
        for loader in config["loaders"]
        for key in ("modules", "packages")
        for name in loader.get(key) or ()
        if name != "sasvi" and name.startswith("sasvi.")
    }
    expected = _public_top_level_modules() - _REFERENCE_EXCLUDED
    missing = sorted(expected - documented)
    assert not missing, (
        "Public modules missing from pydoc-markdown.yml (add them or, if "
        f"deliberately excluded, to _REFERENCE_EXCLUDED): {missing}"
    )


def test_pyproject_lists_scripts_as_docstring_exempt() -> None:
    """The docstring ``D`` exemptions must cover internal (non-API) code.

    Guards the ruff per-file-ignore set so a future edit does not accidentally
    start (or stop) gating docstrings on tests/tooling/scripts.
    """
    pyproject = tomllib.loads((_REPO_ROOT / "pyproject.toml").read_text())
    per_file = pyproject["tool"]["ruff"]["lint"]["per-file-ignores"]
    for pattern in ("tests/**", "tools/**", "scripts/**"):
        assert "D" in per_file.get(pattern, []), (
            f"{pattern} must be exempt from ruff D (internal code, not public API)"
        )


def test_no_undocumented_public_symbols() -> None:
    """Every public symbol in the handwritten layer must carry a docstring.

    This is the authoritative docstring-coverage contract (full pydocstyle),
    reliable where ruff's ``D`` rules silently skip large modules.
    """
    gaps = find_undocumented(_SRC)
    formatted = [
        f"{path}:{lineno}: {name}" for path, items in gaps.items() for lineno, name in items
    ]
    assert not formatted, "Undocumented public symbols:\n" + "\n".join(formatted)


def test_advertised_client_attributes_are_mounted() -> None:
    """Services the docs advertise as ``client.<x>`` must actually be mounted.

    Closes the doc-vs-mount blind spot: the docs once
    billed ``sasvi.insights`` / ``sasvi.reference_lists`` as client attributes even
    though ``SVIClient`` never mounted them, so ``client.insights`` raised
    ``AttributeError``. Reference lists live at ``client.admin.reference_lists``
    and insights via a bound document's ``document.insights``.
    """
    from sasvi import SVIClient
    from sasvi.auth import StaticTokenProvider

    client = SVIClient(base_url="https://viya.example", auth=StaticTokenProvider("X"))
    try:
        for attr in ("documents", "alerts", "search", "workflows", "admin", "custom", "api"):
            assert hasattr(client, attr), f"SVIClient must mount client.{attr}"
        # These are NOT client attributes — guard against re-introducing the
        # false advertising.
        assert not hasattr(client, "insights"), "insights is document.insights, not client.insights"
        assert not hasattr(client, "reference_lists"), (
            "reference lists live at client.admin.reference_lists"
        )
        assert hasattr(client.admin, "reference_lists")
    finally:
        client.close()


# --- Sidebar reachability ---------------------------------------------------
#
# Docusaurus creates a route for every page under ``website/docs/`` whether or not the
# hand-written sidebar references it. An unlisted page is still built, indexed by
# the search plugin and listed in the sitemap, but no navigation reaches it.
# Three pages sat that way until 2026-09-16 (``website/docs/README.md``, the three
# notebook walkthroughs, ``Contributing/Api-Version-Updates.md``), and nothing
# caught them: no test read ``website/sidebars.ts``, and the Docusaurus build has
# no orphan check to turn on. Hence this test.

_DOCS = _REPO_ROOT / "website" / "docs"
_SIDEBARS = _REPO_ROOT / "website" / "sidebars.ts"
_DOCUSAURUS_CONFIG = _REPO_ROOT / "website" / "docusaurus.config.ts"

# ``api/generated`` is pulled in wholesale by a ``{type: "autogenerated"}`` entry,
# so its pages are reachable without being named individually.
_AUTOGENERATED_DIRS = ("api/generated",)

# A doc id appears in sidebars.ts in exactly two positions: as a bare array item
# on its own line, or as the `id:` of a category link. Matching every quoted
# string instead would also catch `type: "category"` and `label: "Concepts"`.
_BARE_ITEM_PATTERN = re.compile(r'^\s*"([^"]+)",?\s*$', re.MULTILINE)
_LINK_ID_PATTERN = re.compile(r'\bid:\s*"([^"]+)"')


def _doc_ids_on_disk() -> set[str]:
    """Return the Docusaurus id of every page under ``website/docs/``."""
    ids: set[str] = set()
    for path in sorted(_DOCS.rglob("*")):
        if path.suffix not in {".md", ".mdx"} or not path.is_file():
            continue
        ids.add(path.relative_to(_DOCS).with_suffix("").as_posix())
    return ids


def _sidebar_text() -> str:
    """Return the raw text of the hand-written sidebar definition."""
    return _SIDEBARS.read_text(encoding="utf-8")


def _excluded_ids() -> set[str]:
    """Return the doc ids the Docusaurus ``exclude`` list keeps off the site."""
    config = _DOCUSAURUS_CONFIG.read_text(encoding="utf-8")
    block = config.split("exclude: [", 1)
    if len(block) == 1:
        return set()
    listed = block[1].split("]", 1)[0]
    return {
        entry.strip().strip("\"',").removesuffix(".md").removesuffix(".mdx")
        for entry in listed.split("\n")
        if entry.strip().startswith(("'", '"'))
    }


def _sidebar_doc_ids(sidebar: str) -> set[str]:
    """Return every doc id the hand-written sidebar names."""
    return set(_BARE_ITEM_PATTERN.findall(sidebar)) | set(_LINK_ID_PATTERN.findall(sidebar))


def test_every_docs_page_is_reachable_or_excluded() -> None:
    """Every page under ``website/docs/`` is in the sidebar, autogenerated, or excluded."""
    sidebar = _sidebar_text()
    excluded = _excluded_ids()
    orphans = sorted(
        doc_id
        for doc_id in _doc_ids_on_disk()
        if doc_id not in excluded
        and not doc_id.startswith(_AUTOGENERATED_DIRS)
        and f'"{doc_id}"' not in sidebar
    )
    assert not orphans, (
        "These pages under website/docs/ are published but unreachable from navigation. "
        "Add each to website/sidebars.ts, or to the Docusaurus `exclude` list in "
        f"website/docusaurus.config.ts if it is internal: {orphans}"
    )


def test_sidebar_entries_all_exist() -> None:
    """Every doc id named in the sidebar resolves to a file on disk."""
    sidebar = _sidebar_text()
    on_disk = _doc_ids_on_disk()
    missing = sorted(
        doc_id
        for doc_id in _sidebar_doc_ids(sidebar)
        if doc_id not in on_disk and not doc_id.startswith(_AUTOGENERATED_DIRS)
    )
    assert not missing, f"website/sidebars.ts names pages that do not exist: {missing}"


# --- The reference must contain the API, not just its names --------------------
#
# Listing a package under `modules:` in pydoc-markdown.yml renders its
# __init__.py alone. Re-exported classes then come out as bare headings with no
# signature, no docstring and no members, and re-exported functions do not come
# out at all. The whole feature layer shipped that way until 2026-09-16:
# sasvi.workflows was 16 names in 39 lines while the guides linked to it for
# "exact parameter-level detail". The name-level check above passed throughout,
# because the module name was in the YAML. This checks the page has content.

_REFERENCE_ROOT = _REPO_ROOT / "website" / "docs" / "api" / "generated" / "sasvi"

# A rendered method or function is a `####`/`###` heading followed by a fenced
# python signature block. Counting those distinguishes a real page from a stub.
_SIGNATURE_BLOCK = re.compile(r"^```python\n(?:def |class |@)", re.MULTILINE)

# Floor per package. Deliberately far below the real counts (sasvi.documents has
# hundreds) so ordinary API churn never trips it; a stub page renders zero.
_MINIMUM_SIGNATURES = 5

# sasvi.types is Literal and type aliases only. It has no class or function to give
# a signature, so the floor cannot apply; its page is checked by the module-name
# test above and by the site build.
_ALIAS_ONLY_PACKAGES = {"types"}


def _generated_package_pages() -> list[Path]:
    """Return the generated ``index.md`` of every public package."""
    return sorted(_REFERENCE_ROOT.glob("*/index.md"))


def test_generated_reference_pages_have_content() -> None:
    """Every generated package page documents real members, not bare names."""
    assert _generated_package_pages(), (
        f"no generated package pages under {_REFERENCE_ROOT} — run scripts/build_docs.sh"
    )
    stubs = {
        page.parent.name: len(_SIGNATURE_BLOCK.findall(page.read_text(encoding="utf-8")))
        for page in _generated_package_pages()
    }
    too_thin = sorted(
        name
        for name, count in stubs.items()
        if count < _MINIMUM_SIGNATURES and name not in _ALIAS_ONLY_PACKAGES
    )
    assert not too_thin, (
        "These generated reference pages carry almost no API detail, which means "
        "pydoc-markdown rendered a package's __init__.py instead of its submodules. "
        f"Check the `packages:` list in pydoc-markdown.yml. Signature counts: {stubs}; "
        f"below the floor of {_MINIMUM_SIGNATURES}: {too_thin}"
    )


def test_generated_reference_publishes_no_private_module_path() -> None:
    """No page advertises a private module as an import path."""
    offenders = sorted(
        str(path.relative_to(_REPO_ROOT))
        for path in _REFERENCE_ROOT.rglob("*.md")
        if path.name.startswith("_")
    )
    assert not offenders, (
        "Private module pages reached the published reference. "
        "tools/merge_api_reference.py folds them into the package index; "
        f"check that scripts/build_docs.sh still runs it. Found: {offenders}"
    )


def test_reference_filter_drops_import_statements() -> None:
    """The configured filter removes ``import`` statements from the reference.

    Until 2026-09-16 the filter kept them, so ``sasvi.handles`` published
    ``annotations``, ``copy``, ``Mapping``, ``Any``, ``TypeVar``, ``cast`` and
    ``overload`` as if they were SDK API. This asserts the property where it is
    still decidable: docspec models an import as an ``Indirection``, and by the
    time the page is rendered an imported ``warnings`` looks exactly like the
    real ``TransportImportResult.warnings`` field, so a name blocklist over the
    Markdown would flag genuine API.
    """
    from docspec import Indirection
    from docspec_python import load_python_modules

    config = yaml.safe_load((_REPO_ROOT / "pydoc-markdown.yml").read_text())
    expression = next(
        processor["expression"]
        for processor in config["processors"]
        if processor.get("type") == "filter"
    )

    # Modules chosen because each leaked a different set of import names.
    probes = ["sasvi.handles", "sasvi.documents._managers", "sasvi.insights.models"]
    survivors: dict[str, list[str]] = {}
    for module in load_python_modules(modules=probes, search_path=[str(_REPO_ROOT / "src")]):
        kept = [
            member.name
            for member in module.members
            if isinstance(member, Indirection)
            and eval(expression, {"name": member.name, "obj": member})  # noqa: S307
        ]
        if kept:
            survivors[module.name] = sorted(kept)
    assert not survivors, (
        "The filter expression in pydoc-markdown.yml lets import statements through, "
        f"so they render as API headings: {survivors}"
    )


# --- Every public export must actually be documented ---------------------------

# Import-time module objects and the version string have no class or function body
# to render, so they never produce a heading.
_UNRENDERABLE_EXPORTS = {"__version__", "errors"}

_DOCUMENTED_PACKAGES = (
    "sasvi",
    "sasvi.search",
    "sasvi.documents",
    "sasvi.alerts",
    "sasvi.admin",
    "sasvi.workflows",
    "sasvi.reference_lists",
    "sasvi.insights",
    "sasvi.entities",
    "sasvi.types",
    "sasvi.errors",
    "sasvi.config",
    "sasvi.auth",
    "sasvi.custom",
    "sasvi.handles",
    "sasvi.values",
)

_HEADING = re.compile(r"^#{2,4} ([A-Za-z_][\w\\]*)", re.MULTILINE)


def test_every_public_export_appears_in_the_reference() -> None:
    """Every name in a public ``__all__`` renders as a heading in the reference.

    This is the completeness check the module-name test cannot make. ``sasvi.search``
    exports ``RequestPreview``, but the class is defined in the private module
    ``sasvi._preview``; until that module was listed in ``pydoc-markdown.yml`` the
    class rendered nowhere, and a recipe linking to it broke the site build on a
    missing anchor.
    """
    import importlib
    import inspect

    rendered = {
        heading.replace("\\", "")
        for path in _REFERENCE_ROOT.parent.rglob("*.md")
        for heading in _HEADING.findall(path.read_text(encoding="utf-8"))
    }

    undocumented: list[str] = []
    for package in _DOCUMENTED_PACKAGES:
        module = importlib.import_module(package)
        for symbol in getattr(module, "__all__", ()):
            if symbol in rendered or symbol in _UNRENDERABLE_EXPORTS:
                continue
            if inspect.ismodule(getattr(module, symbol, None)):
                continue
            undocumented.append(f"{package}.{symbol}")

    assert not undocumented, (
        "These public exports have no heading in website/docs/api/generated. The module "
        "that defines each one is probably missing from pydoc-markdown.yml: "
        f"{sorted(undocumented)}"
    )


# A rendered Google-style argument is `- \`name\` - description`. Two things corrupt
# that shape.
#
# pydoc-markdown splits an Args description at its FIRST colon, so a JSON literal
# inside one is torn in half and its tail is rendered as the next argument, e.g.
# ``- ```{"type"` - ...``. The stray backtick run then swallows the following brace,
# which reaches MDX unescaped and fails the site build with "Could not parse expression
# with acorn" and NO filename. Authors fix it by moving the example into the docstring
# body. That is what this test catches.
#
# pydoc-markdown 4.8.2 also restored its code-span placeholders in index order, so
# from the eleventh span of a docstring on, a span rendered as an earlier one followed
# by a digit (`\`client_secret\`0`). tools/render_api_reference.py replaces that
# escape step; the second test below fails if a render bypasses it.
_ARG_BULLET = re.compile(r"^- (?P<name>`+[^`]*`+|\S+) - ")
_PLACEHOLDER_ARG = re.compile(r"^`+[^`]*`+\d+$")
_SPHINX_ROLE = re.compile(r":(?:py:)?(?:attr|class|const|data|exc|func|meth|mod|obj):`")


def test_generated_reference_has_no_literal_torn_argument_bullets() -> None:
    """No argument bullet was produced by splitting a literal at a colon."""
    torn: dict[str, list[str]] = {}
    for page in sorted(_REFERENCE_ROOT.parent.rglob("*.md")):
        hits = [
            line.strip()[:90]
            for line in page.read_text(encoding="utf-8").splitlines()
            if (match := _ARG_BULLET.match(line)) and set(match.group("name")) & {"{", '"', "'"}
        ]
        if hits:
            torn[str(page.relative_to(_REPO_ROOT))] = hits
    assert not torn, (
        "These argument bullets were torn out of a literal, which means a docstring has a "
        "colon inside a literal in an Args:/Returns:/Raises: description. The rendered page "
        "will fail the site build without naming itself. Move the example into the docstring "
        f"body. Found: {torn}"
    )


def test_generated_reference_has_no_placeholder_spans_or_sphinx_roles() -> None:
    """Every page was rendered through ``tools.render_api_reference``.

    Pydoc-markdown's own escape step turned the eleventh and later code
    span of a docstring into an earlier span plus a digit, and Sphinx roles
    reached the published page verbatim.
    """
    bad: dict[str, list[str]] = {}
    for page in sorted(_REFERENCE_ROOT.parent.rglob("*.md")):
        hits = [
            line.strip()[:90]
            for line in page.read_text(encoding="utf-8").splitlines()
            if ((match := _ARG_BULLET.match(line)) and _PLACEHOLDER_ARG.match(match.group("name")))
            or _SPHINX_ROLE.search(line)
            or "BLOCKQUOTE_TOKEN_" in line
        ]
        if hits:
            bad[str(page.relative_to(_REPO_ROOT))] = hits
    assert not bad, (
        "These lines were rendered without tools/render_api_reference.py. Run "
        f"scripts/build_docs.sh, not pydoc-markdown directly. Found: {bad}"
    )


def test_the_async_guide_does_not_promise_cancellation_it_cannot_give() -> None:
    """The cancellation paragraph must qualify the thread bridges.

    ``website/docs/Guides/async.md`` stated "The SDK propagates cancellation
    through httpx2's async client" without qualification. That is true of the
    natively async methods and false of every ``asyncio.to_thread`` bridge,
    where the worker thread runs to completion. One of those bridges is
    ``Alert.disposition_async``, a write, so the guide described a cancelled
    disposition as cancelled when its outcome is actually unknown.
    """
    guide = (_REPO_ROOT / "website" / "docs" / "Guides" / "async.md").read_text(encoding="utf-8")

    assert "propagates that cancellation" in guide or "For a natively async" in guide, (
        "the cancellation claim must be scoped to natively async methods"
    )
    assert "Cancelling a thread-bridged call does not stop it" in guide
    assert "outcome" in guide and "unknown" in guide, (
        "a cancelled bridged write leaves an uncertain outcome; the guide must say so"
    )


def test_the_bridge_inventory_names_every_module_that_bridges() -> None:
    """The documented bridge list must not silently fall behind the source.

    The inventory listed five groups and omitted the auth providers
    (one of which can open a browser window in an uncancellable thread),
    reference lists, relationship types, document helpers and the admin base.
    """
    import re

    guide = (_REPO_ROOT / "website" / "docs" / "Guides" / "async.md").read_text(encoding="utf-8")
    block = re.search(
        r"<!-- bridge-inventory:start -->(.*?)<!-- bridge-inventory:end -->", guide, re.S
    )
    assert block is not None, "the bridge inventory markers are missing"
    documented = block.group(1)

    source_root = _REPO_ROOT / "src" / "sasvi"
    bridging_modules = {
        str(path.relative_to(source_root))
        for path in source_root.rglob("*.py")
        if path.parts[len(source_root.parts) :][0] not in {"_generated", "api"}
        and "asyncio.to_thread(" in path.read_text(encoding="utf-8")
    }
    assert bridging_modules, "found no thread bridges, so this guard checks nothing"

    # Every bridging module must be represented in the documented inventory by
    # something a reader can match it to.
    # `get_token_async` alone let async.md name two auth classes that do
    # not exist (`PasswordGrantAuth`, `AuthorizationCodeAuth`); the mention
    # has to be a real class.
    expected_mentions = {
        "auth.py": "UsernamePasswordTokenProvider.get_token_async",
        "documents/_managers.py": "AttachmentsManager.download_to_async",
    }
    missing = sorted(
        module
        for module in bridging_modules
        if expected_mentions.get(module, "\0") not in documented
    )
    assert not missing, (
        "these modules bridge through asyncio.to_thread but nothing in the "
        f"documented inventory names them: {missing}"
    )


def test_an_empty_docstring_is_undocumented(tmp_path: Path) -> None:
    """``""" """`` passed the authoritative coverage gate."""
    import textwrap

    seed = tmp_path / "seed.py"
    seed.write_text(
        textwrap.dedent(
            '''
            """ """


            class Thing:
                """"""

                def run(self) -> None:
                    """   """

                def documented(self) -> None:
                    """Does the thing."""
            '''
        ),
        encoding="utf-8",
    )
    gaps = find_undocumented(seed)
    names = sorted(name for items in gaps.values() for _, name in items)
    assert names == ["<module>", "Thing", "run"]

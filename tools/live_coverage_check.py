# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Measure what a real tenant run actually exercises.

This used to report a number that was not live coverage. The live session ran
``tests/live/test_local_handwritten_coverage_live.py``, a module whose only job
was to re-call the offline `MockTransport` tests under the ``live`` marker so
their lines counted. The headline figure therefore mixed tenant round-trips with
fake ones, and a line that no tenant had ever executed could hold it up.

Now the run writes ``.coverage.live`` and reports tenant-only coverage.
``--include-offline`` additionally runs the offline suite into
``.coverage.offline`` and prints both figures plus their union, each labelled,
so the two kinds of evidence stay distinguishable.

The same accounting applies to :func:`report_public_surface_gaps`: a public
symbol counts as live-tested when ``tests/live`` references it *as code*, not
when any test anywhere happens to mention it.
"""

from __future__ import annotations

import argparse
import ast
import enum
import importlib
import inspect
import io
import os
import pkgutil
import re
import subprocess
import sys
import tokenize
from pathlib import Path

import pytest
from coverage import Coverage

from ._live_env import _apply_env_overrides, _env, _load_dotenv

DEFAULT_SOURCE = ["src/sasvi"]
DEFAULT_OMIT = [
    "src/sasvi/_generated/*",
    "src/sasvi/api/*",
]
DEFAULT_PYTEST_ARGS = ["--run-live", "-m", "live", "tests/live"]

# Kept apart so a combined report can never be mistaken for the tenant figure.
LIVE_DATA_FILE = ".coverage.live"
OFFLINE_DATA_FILE = ".coverage.offline"
COMBINED_DATA_FILE = ".coverage.combined"

# `# live-waiver: Name, Other.method -- reason`. The token must be in a comment:
# prose that merely says "live-waiver:" (this module's own docstring, or a test
# describing the convention) is not a waiver.
_WAIVER_COMMENT = re.compile(r"#\s*live-waiver:\s*(?P<body>.*)")
_COMMENT_BODY = re.compile(r"^#\s?(?P<body>.*)")
#: ``# ----`` ends a comment block, so a waiver cannot run on into the next section.
_RULER = re.compile(r"^#\s*-{3,}")
#: ``Name`` or ``Class.method``; a dotted name waives one method of one class.
_WAIVED_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?")
#: Separates the waived names from the reason, so prose cannot waive a symbol.
_REASON_SEPARATOR = "--"

# The gap report read ``sasvi.__all__`` only, so a public write method
# with no live test and no waiver (fifty of them in the 2026-10 audit) was
# invisible. These verbs name the methods that send a body the tenant must
# accept; a read method is covered by the tenant coverage figure instead.
_WRITE_VERBS = (
    "add",
    "append",
    "apply",
    "archive",
    "assign",
    "bulk",
    "cancel",
    "checkin",
    "checkout",
    "claim",
    "clear",
    "complete",
    "copy",
    "create",
    "delete",
    "destroy",
    "disposition",
    "duplicate",
    "edit",
    "ensure",
    "execute",
    "import",
    "ingest",
    "insert",
    "layout",
    "lock",
    "make_",
    "move",
    "patch",
    "perform",
    "put",
    "rate_",
    "refresh_configuration",
    "reindex",
    "release",
    "remove",
    "rename",
    "reorder",
    "replace",
    "resume",
    "save",
    "set_",
    "start",
    "style",
    "submit",
    "suspend",
    "unlock",
    "update",
    "upload",
    "upsert",
    "validate",
    "write",
)
_SKIPPED_PACKAGES = ("api", "cli")
# The service modules below ``sasvi.types`` (``sasvi.types.datahub``) re-export
# generated wire types and models only. Walking them would import every model and
# find no handwritten class. ``sasvi.types`` itself is still walked.
_GENERATED_REEXPORT_PACKAGES = ("types",)


def _referenced_in_code(paths: list[Path]) -> set[str]:
    """Collect every name the given modules use as code.

    Reading the source as text counted a name that appeared only in a docstring
    or a comment. This parses instead, so a symbol is referenced when a test
    actually names it: a call, an attribute, or an import.

    Args:
        paths: Python files to parse. Unparseable files are skipped.

    Returns:
        The set of identifiers used as code across those files.
    """
    names: set[str] = set()
    for path in paths:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
        except SyntaxError:  # pragma: no cover - the suite must parse to run
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                names.add(node.id)
            elif isinstance(node, ast.Attribute):
                names.add(node.attr)
            elif isinstance(node, ast.alias):
                names.add((node.asname or node.name).split(".")[-1])
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                # `getattr(client, "WorkflowTask")` and pytest id strings.
                if node.value.isidentifier():
                    names.add(node.value)
    return names


def _comment_blocks(source: str) -> list[list[str]]:
    """Split a module's comments into blocks of consecutive whole-line comments.

    The waiver scanner matched the marker on raw lines, so a waiver
    quoted inside a string literal counted, and it kept appending comment
    lines until any line carried ``--``, so a ruler three comments later turned
    a reason-less waiver into a waiver of every word above it. Comments are
    read from the tokenizer here (a string is never a comment), a block ends
    at the first line that is not a whole-line comment, and a ruler
    (``# ----``) ends it too.

    Args:
        source: The module text.

    Returns:
        Blocks, each a list of comment lines without their indentation.
    """
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, SyntaxError):  # pragma: no cover - the suite must parse
        return []
    comments: dict[int, str] = {}
    code_lines: set[int] = set()
    for token in tokens:
        if token.type == tokenize.COMMENT:
            comments[token.start[0]] = token.string
        elif token.type not in (
            tokenize.NL,
            tokenize.NEWLINE,
            tokenize.INDENT,
            tokenize.DEDENT,
            tokenize.ENDMARKER,
        ):
            code_lines.update(range(token.start[0], token.end[0] + 1))
    blocks: list[list[str]] = []
    current: list[str] = []
    previous_line = 0
    for line_number in sorted(comments):
        whole_line = line_number not in code_lines
        text = comments[line_number]
        if not whole_line or line_number != previous_line + 1 or _RULER.match(text):
            if current:
                blocks.append(current)
            current = []
        if _RULER.match(text):
            previous_line = line_number
            continue
        current.append(text)
        previous_line = line_number if whole_line else 0
    if current:
        blocks.append(current)
    return blocks


def _waived_names(paths: list[Path]) -> set[str]:
    """Collect the symbols waived by ``# live-waiver:`` comments.

    A waiver reads ``# live-waiver: <names> -- <reason>`` and may wrap across
    the comment lines that follow it in the same block. The ``--`` is required
    and must be inside the waiver's own run: only the part before it waives
    anything, and the names in it are read as whole tokens, so the reason text
    cannot waive a symbol by mentioning it and a waiver for ``AlertRecord`` does
    not waive every name containing it. A comment with no ``--`` waives nothing;
    it reads as a note. A ``Class.method`` token waives that one method; a bare
    name waives the exported symbol, a class and its methods, or any method of
    that name.

    Reading only the marker's own line was a real gap: the repo already
    had waivers listing seven names across two lines, of which four were
    silently not waived. A waiver inside a docstring or any other string is
    not a waiver.

    Args:
        paths: Python files to scan.

    Returns:
        The set of waived names, dotted where the waiver was.
    """
    waived: set[str] = set()
    for path in paths:
        for block in _comment_blocks(path.read_text(encoding="utf-8", errors="ignore")):
            index = 0
            while index < len(block):
                match = _WAIVER_COMMENT.search(block[index])
                if match is None:
                    index += 1
                    continue
                body = match.group("body")
                # Keep reading wrapped comment lines of this block until the
                # reason begins or the next waiver starts.
                while _REASON_SEPARATOR not in body and index + 1 < len(block):
                    following = block[index + 1]
                    if _WAIVER_COMMENT.search(following):
                        break
                    index += 1
                    continuation = _COMMENT_BODY.match(following)
                    body = f"{body} {continuation.group('body') if continuation else ''}"
                # The separator is required. Without it there is no way to tell
                # the names from the reason, and treating the whole comment as
                # names lets prose waive a symbol by mentioning it.
                names, separator, _ = body.partition(_REASON_SEPARATOR)
                if separator:
                    waived.update(_WAIVED_NAME.findall(names))
                index += 1
    return waived


def _is_waived(class_name: str, method: str, waived: set[str]) -> bool:
    twin = _twin_name(method)
    return (
        f"{class_name}.{method}" in waived
        or f"{class_name}.{twin}" in waived
        or class_name in waived
        or method in waived
        or twin in waived
    )


def _twin_name(method: str) -> str:
    """Return the other half of a sync/async pair, so one live call credits both."""
    return method[: -len("_async")] if method.endswith("_async") else f"{method}_async"


def _is_write_method(name: str) -> bool:
    return any(name.startswith(verb) for verb in _WRITE_VERBS)


def public_write_methods() -> dict[str, list[str]]:
    """List every public write method of the public service and handle classes.

    A class counts when a public ``sasvi`` module exports it (its ``__all__``, or
    the classes it defines when it has none), it is handwritten, and it is
    neither an exception nor an enum. A method counts when the class defines it
    itself, its name is public, and it starts with one of ``_WRITE_VERBS``.

    Returns:
        Class name to its sorted write-method names.
    """
    import sasvi

    found: dict[str, set[str]] = {}
    for info in pkgutil.walk_packages(sasvi.__path__, "sasvi."):
        parts = info.name.split(".")
        if (
            any(part.startswith("_") for part in parts[1:])
            or parts[1] in _SKIPPED_PACKAGES
            or (len(parts) > 2 and parts[1] in _GENERATED_REEXPORT_PACKAGES)
        ):
            continue
        module = importlib.import_module(info.name)
        declared = getattr(module, "__all__", None)
        names = (
            [str(name) for name in declared]
            if declared is not None
            else [
                name
                for name, value in vars(module).items()
                if not name.startswith("_") and getattr(value, "__module__", None) == info.name
            ]
        )
        for class_name in names:
            klass = getattr(module, class_name, None)
            if not inspect.isclass(klass) or not klass.__module__.startswith("sasvi."):
                continue
            if "._generated" in klass.__module__ or issubclass(klass, (BaseException, enum.Enum)):
                continue
            methods = found.setdefault(class_name, set())
            for method, member in vars(klass).items():
                if isinstance(member, (staticmethod, classmethod)):
                    member = member.__func__
                if method.startswith("_") or not inspect.isfunction(member):
                    continue
                if _is_write_method(method):
                    methods.add(method)
    return {name: sorted(methods) for name, methods in sorted(found.items()) if methods}


def report_public_surface_gaps(root: Path | None = None) -> list[str]:
    """Report exported symbols that no live test references.

    The live-coverage convention -- new public SDK surface needs a
    live test at the right tier or an explicit ``# live-waiver:`` comment -- has
    no gate. This is a network-free, tenant-free proxy for it.

    References are counted from ``tests/live`` only. They used to be
    counted from all of ``tests/``, which made an offline-only test look like
    tenant evidence and is the same accounting error the coverage figure had.
    Waivers are still read from anywhere under ``tests/``, because the reason a
    symbol cannot be live-tested is often written where it is unit-tested.

    Besides the top-level exports, every public write method of the public
    service and handle classes is checked: a method is referenced when
    a live test names it or its sync/async twin as code, and waived by its
    ``Class.method``, its class, or its bare name. Waivers are also read from
    the handwritten source, where a method's own comment is the natural place
    for one.

    This is advisory only; callers must treat the result as a warning, never as
    a gate failure.

    Args:
        root: Repository root to scan. Defaults to the SDK repository root.

    Returns:
        Sorted list of exported public symbol names and ``Class.method`` write
        methods with no live-test reference and no live-waiver. Empty when every
        public symbol is accounted for.
    """
    repo = Path(root) if root is not None else Path(__file__).resolve().parent.parent
    try:
        import sasvi
    except Exception:  # pragma: no cover - sasvi is always importable in-repo
        return []
    names = [
        name
        for name in getattr(sasvi, "__all__", ())
        if not name.startswith("_") and name != "errors"
    ]
    tests_dir = repo / "tests"
    if not tests_dir.is_dir():
        return []
    live_dir = tests_dir / "live"
    referenced = _referenced_in_code(sorted(live_dir.rglob("*.py")) if live_dir.is_dir() else [])
    source_dir = repo / "src" / "sasvi"
    source_files = [
        path
        for path in sorted(source_dir.rglob("*.py"))
        if not {"_generated", "api"} & set(path.relative_to(source_dir).parts)
    ]
    waived = _waived_names(sorted(tests_dir.rglob("*.py")) + source_files)
    gaps = [name for name in names if name not in waived and name not in referenced]
    for class_name, methods in public_write_methods().items():
        for method in methods:
            if method in referenced or _twin_name(method) in referenced:
                continue
            if not _is_waived(class_name, method, waived):
                gaps.append(f"{class_name}.{method}")
    return sorted(gaps)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    _load_dotenv()
    parser = argparse.ArgumentParser(
        description="Run the strict live pytest suite under coverage for handwritten SVI code."
    )
    parser.add_argument("--base-url", default=_env("SASVI_BASE_URL", None, aliases=("VIYA_URL",)))
    parser.add_argument("--username", default=_env("SASVI_USERNAME", None))
    parser.add_argument("--password", default=_env("SASVI_PASSWORD", None))
    parser.add_argument("--verify-ssl", default=_env("SASVI_VERIFY_SSL", None))
    parser.add_argument("--timeout", default=_env("SASVI_TIMEOUT", None))
    parser.add_argument(
        "--source",
        action="append",
        dest="sources",
        help="Override the coverage source roots. Repeat for multiple roots.",
    )
    parser.add_argument(
        "--omit",
        action="append",
        dest="omit_patterns",
        help="Override coverage omit patterns. Repeat for multiple patterns.",
    )
    parser.add_argument(
        "--fail-under",
        type=float,
        default=None,
        help="Optional live-only coverage threshold. Omit to report coverage without gating.",
    )
    parser.add_argument(
        "--xml-output",
        default="live-coverage.xml",
        help="Write the XML report to this path.",
    )
    parser.add_argument(
        "--include-offline",
        action="store_true",
        help=(
            "Also run the offline suite into .coverage.offline and print the union. "
            "The live figure is still reported on its own, and is the one that gates."
        ),
    )
    args, extra_pytest_args = parser.parse_known_args(argv)
    args.sources = list(args.sources or DEFAULT_SOURCE)
    args.omit_patterns = list(args.omit_patterns or DEFAULT_OMIT)
    args.pytest_args = [*DEFAULT_PYTEST_ARGS, *extra_pytest_args]
    return args


def run_offline_suite(args: argparse.Namespace) -> int:
    """Run the offline suite in a subprocess, writing ``.coverage.offline``.

    A subprocess keeps its ``COVERAGE_FILE`` and its already-imported ``sasvi``
    modules away from the live measurement in this process.

    Args:
        args: Parsed arguments; only the source and omit lists are used.

    Returns:
        The subprocess exit status.
    """
    environment = dict(os.environ, COVERAGE_FILE=OFFLINE_DATA_FILE)
    command = [
        sys.executable,
        "-m",
        "tools.coverage_check",
        "--fail-under",
        "0",
        "--xml-output",
        "offline-coverage.xml",
    ]
    for source in args.sources:
        command += ["--source", source]
    for pattern in args.omit_patterns:
        command += ["--omit", pattern]
    return subprocess.run(command, env=environment, check=False).returncode


def combined_total(args: argparse.Namespace) -> float:
    """Report the union of the live and offline runs.

    Args:
        args: Parsed arguments; only the source and omit lists are used.

    Returns:
        The combined coverage percentage.
    """
    combined = Coverage(
        config_file=True,
        data_file=COMBINED_DATA_FILE,
        source=args.sources,
        omit=args.omit_patterns,
    )
    combined.erase()
    # keep=True: the two inputs stay on disk for a later run or for CI upload.
    combined.combine([LIVE_DATA_FILE, OFFLINE_DATA_FILE], keep=True)
    return combined.report()


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.base_url:
        raise ValueError("Provide --base-url or set SASVI_BASE_URL")
    _apply_env_overrides(args)

    coverage = Coverage(
        config_file=True,
        data_file=LIVE_DATA_FILE,
        source=args.sources,
        omit=args.omit_patterns,
    )
    coverage.erase()
    coverage.start()
    pytest_exit_code = pytest.main(args.pytest_args)
    coverage.stop()
    coverage.save()
    coverage.xml_report(outfile=args.xml_output)
    print("\n=== Live (tenant) coverage — lines a real tenant executed ===")
    live_total = coverage.report()

    if args.include_offline:
        offline_status = run_offline_suite(args)
        if offline_status != 0:
            print(
                f"Offline suite exited {offline_status}; the combined figure is omitted.",
                file=sys.stderr,
            )
        else:
            print("\n=== Live + offline coverage — union, NOT the tenant figure ===")
            total = combined_total(args)
            print(f"\nLive (tenant): {live_total:.2f}%    Live + offline: {total:.2f}%")

    if pytest_exit_code != 0:
        return int(pytest_exit_code)
    if args.fail_under is not None and live_total + 1e-9 < args.fail_under:
        print(
            f"Live coverage {live_total:.2f}% is below fail-under {args.fail_under:.2f}%",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Run pydoc-markdown with two docstring fixes applied.

Usage: ``python -m tools.render_api_reference [pydoc-markdown arguments]``.
``scripts/build_docs.sh``, the CI docs jobs and the drift check in
``tools.verify`` all render through this module, so they produce the same
pages.

pydoc-markdown 4.8.2 hides each code span behind a ``BLOCKQUOTE_TOKEN_<i>``
placeholder before it HTML-escapes a docstring, then restores the spans with
``str.replace`` in index order. Restoring token 1 also rewrites the front of
tokens 10 to 19, so from the eleventh span of a docstring on, a span came out
as an earlier span followed by a digit (`` `client_secret`0 ``). Here the
docstring is split on code spans in one pass and only the text between them
is escaped, so no placeholder exists to collide.

The same step turns Sphinx cross-reference roles (``:class:`Foo` ``), which
Markdown shows verbatim, into plain code spans.
"""

from __future__ import annotations

import html
import re
import sys

# Placeholder restore corrupted spans; see the module docstring.
# A fence, a double-backtick span (which may hold single backticks), or a
# single-backtick span. pydoc-markdown read ``x`` as two empty spans and
# escaped x, so quotes in a double-backtick literal showed as &quot;.
_CODE_SPAN = re.compile(r"```[\s\S]*?```|``(?:[^`]|`(?!`))+?``|`[^`]*`")
_SPHINX_ROLE = re.compile(
    r":(?:py:)?(?:attr|class|const|data|exc|func|meth|mod|obj):`(?P<target>[^`]+)`"
)


def _role_text(match: re.Match[str]) -> str:
    target = match.group("target").strip()
    titled = re.fullmatch(r"(?P<title>.+?)\s*<[^<>]+>", target)
    if titled:
        target = titled.group("title")
    elif target.startswith("~"):
        target = target[1:].rsplit(".", 1)[-1]
    return f"`{target}`"


def convert_sphinx_roles(text: str) -> str:
    """Rewrite Sphinx cross-reference roles as Markdown code spans.

    Args:
        text: Docstring text.

    Returns:
        The text with ``:role:`target` `` replaced by `` `target` ``. A leading
        ``~`` keeps only the last dotted component, as Sphinx renders it, and
        ``title <target>`` keeps the title.
    """
    return _SPHINX_ROLE.sub(_role_text, text)


def escape_except_code(text: str) -> str:
    """HTML-escape a docstring everywhere except inside code spans and fences.

    Args:
        text: Docstring text.

    Returns:
        The text with Sphinx roles converted and everything outside code
        spans HTML-escaped. Code spans and fenced blocks are kept byte for byte.
    """
    text = convert_sphinx_roles(text)
    pieces: list[str] = []
    position = 0
    for span in _CODE_SPAN.finditer(text):
        pieces.append(html.escape(text[position : span.start()]))
        pieces.append(span.group())
        position = span.end()
    pieces.append(html.escape(text[position:]))
    return "".join(pieces)


def install() -> None:
    """Replace pydoc-markdown's escape function in the module that calls it."""
    from pydoc_markdown.contrib.renderers import markdown

    markdown.escape_except_blockquotes = escape_except_code  # type: ignore[attr-defined]


def main(argv: list[str] | None = None) -> int:
    """Render the API reference with the fixed escape function.

    Args:
        argv: pydoc-markdown arguments; defaults to the process arguments.

    Returns:
        pydoc-markdown's exit status.
    """
    install()
    from pydoc_markdown.main import cli

    try:
        cli.main(args=sys.argv[1:] if argv is None else argv, prog_name="pydoc-markdown")
    except SystemExit as exc:
        code = exc.code
        return code if isinstance(code, int) else (0 if code is None else 1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

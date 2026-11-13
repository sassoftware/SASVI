# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The API reference escape step keeps every code span intact.

pydoc-markdown 4.8.2 restored its ``BLOCKQUOTE_TOKEN_<i>`` placeholders with
``str.replace`` in index order, so token 1 also rewrote tokens 10 to 19 and
the eleventh span of a docstring came out as an earlier span plus a digit.
"""

from __future__ import annotations

from pydoc_markdown.util.misc import escape_except_blockquotes

from tools.render_api_reference import convert_sphinx_roles, escape_except_code, install

_TWELVE_ARGS = "\n".join(f"- `arg_{index}` - value {index} <b>" for index in range(12))


def test_upstream_escape_corrupts_the_eleventh_span() -> None:
    # The control: the bug this module exists to work around is still upstream.
    assert "- `arg_1`0 - " in escape_except_blockquotes(_TWELVE_ARGS)


def test_every_span_survives_and_text_is_escaped() -> None:
    rendered = escape_except_code(_TWELVE_ARGS)
    for index in range(12):
        assert f"- `arg_{index}` - value {index} &lt;b&gt;" in rendered


def test_double_backtick_literals_are_not_escaped() -> None:
    text = 'Pass ``{"items": [1]}`` or ``a ` b`` and "quote".'
    assert escape_except_code(text) == (
        'Pass ``{"items": [1]}`` or ``a ` b`` and &quot;quote&quot;.'
    )


def test_fenced_blocks_are_kept_byte_for_byte() -> None:
    text = 'Before <x>\n```python\nif a < b and "c":\n    pass\n```\nafter'
    assert escape_except_code(text) == (
        'Before &lt;x&gt;\n```python\nif a < b and "c":\n    pass\n```\nafter'
    )


def test_sphinx_roles_become_code_spans() -> None:
    assert convert_sphinx_roles(":class:`SVIConfig`") == "`SVIConfig`"
    assert convert_sphinx_roles(":meth:`~sasvi.SVIClient.close`") == "`close`"
    assert convert_sphinx_roles(":py:func:`the helper <sasvi.helper>`") == "`the helper`"
    assert convert_sphinx_roles("a :exc:`ValueError` b") == "a `ValueError` b"
    assert convert_sphinx_roles(":unknown:`x`") == ":unknown:`x`"


def test_install_replaces_the_renderer_binding() -> None:
    from pydoc_markdown.contrib.renderers import markdown

    original = markdown.escape_except_blockquotes
    try:
        install()
        assert markdown.escape_except_blockquotes is escape_except_code
    finally:
        markdown.escape_except_blockquotes = original

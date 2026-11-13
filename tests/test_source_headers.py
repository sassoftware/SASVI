# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Every source file carries the copyright and license header.

The SAS open source starter kit requires the header at the top of each source
file, above any other header. ``tools.check_source_headers`` enforces it in the
gate; these tests pin how the header is placed.
"""

from __future__ import annotations

from tools import check_source_headers as headers

_PY_HEADER = (
    "# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.\n"
    "# SPDX-License-Identifier: Apache-2.0\n"
)


def test_no_source_file_is_missing_the_header() -> None:
    missing = [path.relative_to(headers.ROOT).as_posix() for path in headers.missing_headers()]
    assert not missing, (
        f"Run `python -m tools.check_source_headers --fix` to add the header to: {missing}"
    )


def test_the_header_goes_above_the_module_docstring() -> None:
    assert headers.add_header('"""Doc."""\n', ".py") == _PY_HEADER + '"""Doc."""\n'


def test_the_header_goes_below_a_shebang() -> None:
    stamped = headers.add_header("#!/usr/bin/env bash\nset -e\n", ".sh")
    assert stamped == "#!/usr/bin/env bash\n" + _PY_HEADER + "set -e\n"


def test_an_empty_file_gets_only_the_header() -> None:
    assert headers.add_header("", ".py") == _PY_HEADER


def test_adding_the_header_twice_changes_nothing() -> None:
    once = headers.add_header("x = 1\n", ".py")
    assert headers.add_header(once, ".py") == once


def test_css_uses_block_comments() -> None:
    assert headers.render_header(".css") == (
        "/* Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved. */\n"
        "/* SPDX-License-Identifier: Apache-2.0 */\n"
    )

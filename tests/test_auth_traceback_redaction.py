# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: token-refresh debug logs must not pass ``exc_info=True``.

The four refresh-failure DEBUG sites in ``sasvi.auth`` previously logged with
``exc_info=True``, which causes ``logging.LogRecord.exc_text`` to embed the
formatted traceback. Sentry's LoggingIntegration with ``with_locals=True``,
structlog, and ``traceback.TracebackException(capture_locals=True)`` then
serialize the captured frame's locals — including ``self`` (a token provider)
and any ``data`` mapping holding the OAuth grant body — via ``repr()``.

The token providers already redact their ``repr``; this regression test pins
the secondary defense by walking ``sasvi.auth`` for any ``logger.debug(...)``
call site that still includes ``exc_info=True`` inside a token-refresh path.
"""

from __future__ import annotations

import ast
from pathlib import Path

import sasvi.auth


def _module_source_path() -> Path:
    src = Path(sasvi.auth.__file__)
    assert src.exists(), f"sasvi.auth source missing: {src}"
    return src


def _logger_debug_calls() -> list[ast.Call]:
    source = _module_source_path().read_text()
    tree = ast.parse(source)
    calls: list[ast.Call] = []
    # Scan EVERY logging level, not just
    # ``debug`` — a locals-capturing handler serializes frame locals for
    # info/warning/error/exception too, so exc_info=True is unsafe on any of
    # them on the token path.
    log_methods = {"debug", "info", "warning", "error", "exception", "critical", "log"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute) and func.attr in log_methods:
                target = func.value
                if isinstance(target, ast.Name) and target.id == "logger":
                    calls.append(node)
    return calls


def test_no_logger_call_passes_exc_info_true() -> None:
    """No ``logger.<level>`` call in ``sasvi.auth`` may pass ``exc_info=True``.

    This pins the fix across all logging levels — locals-capturing log
    handlers must not be invited by the SDK's own logging on the token path.
    ``logger.exception`` implies ``exc_info=True`` and is flagged unconditionally.
    """

    offenders: list[tuple[int, str]] = []
    for call in _logger_debug_calls():
        func = call.func
        # logger.exception(...) always captures the active exception.
        if isinstance(func, ast.Attribute) and func.attr == "exception":
            offenders.append((call.lineno, ast.unparse(call)))
            continue
        for kw in call.keywords:
            if kw.arg == "exc_info":
                value = kw.value
                if isinstance(value, ast.Constant) and value.value is True:
                    offenders.append((call.lineno, ast.unparse(call)))
    assert not offenders, f"logger.<level>(..., exc_info=True) still present: {offenders}"


_LOG_METHODS = {"debug", "info", "warning", "error", "exception", "critical", "log"}


#: The comment every logging token-refresh failure handler carries.
_MARKER = "Avoid exc_info=True"


def _handler_logs(handler: ast.ExceptHandler) -> bool:
    """Return whether an except handler body contains a ``logger.<level>`` call.

    A failure handler that emits a log record is exactly where the
    ``exc_info=True`` locals-capture threat lives; a handler that only cleans
    up / re-raises without logging (e.g. the refresh fallbacks) has no
    log record to protect and is therefore out of scope for the marker.
    """
    for node in ast.walk(handler):
        if isinstance(node, ast.Call):
            func = node.func
            if (
                isinstance(func, ast.Attribute)
                and func.attr in _LOG_METHODS
                and isinstance(func.value, ast.Name)
                and func.value.id == "logger"
            ):
                return True
    return False


def _logging_except_handlers() -> list[ast.ExceptHandler]:
    """Return every ``except`` handler in ``sasvi.auth`` that logs on failure."""
    tree = ast.parse(_module_source_path().read_text())
    return [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.ExceptHandler) and _handler_logs(node)
    ]


def test_token_refresh_failure_sites_have_redaction_comment() -> None:
    """Every logging token-refresh failure handler carries its own redaction marker.

    A whole-module substring check for the marker is too weak: a single
    stray comment anywhere satisfies it while another refresh-failure site
    silently loses its marker and could re-grow ``exc_info=True`` unnoticed.

    This walks ``sasvi.auth`` for each ``except`` handler that emits a
    ``logger.<level>`` record (the sites where the locals-capture threat
    applies) and asserts the ``Avoid exc_info=True`` marker appears within that handler's own
    source line span. Removing the marker from any single site fails the test.
    """

    lines = _module_source_path().read_text().splitlines()
    handlers = _logging_except_handlers()

    # Guard the matcher itself: the four known refresh-failure DEBUG sites
    # (sync/async client-credentials, password + refresh-token grant) must be
    # found. A matcher that silently discovers nothing would otherwise vacuously
    # pass.
    assert len(handlers) >= 4, (
        "Expected at least the four token-refresh failure DEBUG handlers in "
        f"sasvi.auth; the AST matcher found {len(handlers)}. The handler-detection "
        "logic is likely broken."
    )

    missing: list[int] = []
    for handler in handlers:
        start = handler.lineno
        end = handler.end_lineno or handler.lineno
        span = "\n".join(lines[start - 1 : end])
        if _MARKER not in span:
            missing.append(handler.lineno)

    assert not missing, (
        "Each token-refresh failure handler that logs must carry its own inline "
        f"'# {_MARKER}' marker; handlers missing it start at these sasvi.auth lines: "
        f"{missing}. Re-add the marker at each site so future maintainers know "
        "exc_info=True is unsafe on the token path (locals-capture threat)."
    )

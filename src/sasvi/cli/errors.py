# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""SDK exception → CLI exit code mapping and error rendering."""

from __future__ import annotations

import math
import os
import sys
from collections.abc import Callable
from typing import Any, NamedTuple

import httpx2

from sasvi.errors import (
    AuthConfigurationError,
    AuthServiceUnavailableError,
    ConflictError,
    NetworkError,
    NotFoundError,
    ServiceUnreachableError,
    SVIConfigurationError,
    SVIError,
    TLSError,
)

from . import _click_compat
from ._abort import CLIAbort
from .context import CLIContext
from .output import render_error

EXIT_ABORTED = 130
EXIT_BROKEN_PIPE = 141

# mypy accepts a tuple variable in `except`, not a starred one.
_CONTROL_FLOW: tuple[type[BaseException], ...] = (*_click_compat.ABORT, *_click_compat.EXIT)


def silence_stdout() -> None:
    """Point stdout at the null device so the exit-time flush cannot fail again."""
    try:
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
    except (OSError, ValueError):
        # stdout has no file descriptor (a captured or replaced stream), so
        # there is no exit-time flush into the closed pipe to prevent.
        return


class Classified(NamedTuple):
    """What the boundary shows and exits with for one exception.

    Attributes:
        exit_code: Process exit code.
        message: Text shown to the user.
        hint: Follow-up suggestion, or ``None``.
        status: HTTP status behind the failure, or ``None``.
    """

    exit_code: int
    message: str
    hint: str | None = None
    status: int | None = None


EXIT_FAILED = 1
EXIT_USAGE = 2
EXIT_UNREACHABLE = 3
EXIT_NOT_FOUND = 4
EXIT_FORBIDDEN = 5
EXIT_CONFLICT = 6
EXIT_INTERNAL = 70

_LOGIN_HINT = (
    "Run `sasvi auth login` or set SASVI_BASE_URL plus SASVI_ACCESS_TOKEN "
    "(or SASVI_USERNAME + SASVI_PASSWORD, or SASVI_CLIENT_ID + SASVI_CLIENT_SECRET)."
)
_EXPIRED_HINT = (
    "The tenant rejected the credential (HTTP 401). Run `sasvi auth login` for a new token, "
    "or refresh SASVI_ACCESS_TOKEN."
)
_FORBIDDEN_HINT = (
    "The tenant accepted the credential but refused the operation (HTTP 403). "
    "`sasvi whoami` shows the identity in use; ask an administrator for the missing permission."
)
_CONFLICT_HINT = (
    "The resource changed, is locked, or is in a state that does not allow this. "
    "Read it again and retry."
)
_TRACE_HINT = "Re-run with `--verbose` to see the full HTTP trace."
_LOGON_DOWN_HINT = (
    "The credential was not rejected: SAS Logon did not answer the token request. "
    "Retry once the service is back; do not rotate the credential."
)
_CONFIG_HINT = "Check the SASVI_* variables (`sasvi auth status` shows where each one came from)."

# The exit code depended on which service raised the error. A 401 exited
# 1 without a hint from an alert command and 4 from an admin command, so a
# script could not tell "log in again" from "not found". The status decides.
_STATUS_TABLE: dict[int, tuple[int, str | None]] = {
    401: (EXIT_USAGE, _EXPIRED_HINT),
    403: (EXIT_FORBIDDEN, _FORBIDDEN_HINT),
    404: (EXIT_NOT_FOUND, None),
    409: (EXIT_CONFLICT, _CONFLICT_HINT),
    412: (EXIT_CONFLICT, _CONFLICT_HINT),
}


def exit_code_for_status(status: int | None) -> int:
    """Return the exit code for an HTTP failure status.

    Args:
        status: HTTP status of the failed response, or ``None``.

    Returns:
        2 for 401, 5 for 403, 4 for 404, 6 for 409 and 412, otherwise 1.
    """
    if status is None:
        return EXIT_FAILED
    return _STATUS_TABLE.get(status, (EXIT_FAILED, None))[0]


def http_status_abort(message: str, *, status: int, hint: str | None = None) -> CLIAbort:
    """Build the abort for a failed raw HTTP response.

    Args:
        message: Text shown to the user.
        status: HTTP status of the response.
        hint: Overrides the status table's hint when given.

    Returns:
        A :class:`CLIAbort` whose exit code follows ``status``.
    """
    exit_code, table_hint = _STATUS_TABLE.get(status, (EXIT_FAILED, None))
    return CLIAbort(message, exit_code=exit_code, hint=hint or table_hint, status=status)


def usage_error(message: str, hint: str | None = None) -> CLIAbort:
    """Build the abort for a bad invocation (exit 2).

    Args:
        message: Text shown to the user.
        hint: Follow-up suggestion shown below the error.

    Returns:
        A :class:`CLIAbort` with exit code 2.
    """
    return CLIAbort(message, exit_code=EXIT_USAGE, hint=hint)


def check_timeout(timeout: float | None) -> None:
    """Reject a non-positive or non-finite ``--timeout`` before any prompt or call.

    Args:
        timeout: The option's value, or ``None`` when it was not passed.

    Raises:
        CLIAbort: Exit 2 when the value is zero, negative, NaN or infinite.
    """
    if timeout is not None and not (math.isfinite(timeout) and timeout > 0):
        raise usage_error(f"--timeout must be a positive number of seconds, got {timeout:g}.")


def parse_type_id_ref(value: str, *, option: str) -> tuple[str, str]:
    """Split a ``TYPE/ID`` option value into its two parts.

    Args:
        value: The value as typed.
        option: The option's name, for the error message.

    Returns:
        The entity type name and the document id, both stripped.

    Raises:
        CLIAbort: Exit 2 when the value is not ``TYPE/ID`` with one slash.
    """
    entity_type, separator, document_id = value.partition("/")
    if not separator or not entity_type.strip() or not document_id.strip() or "/" in document_id:
        raise usage_error(
            f"{option} {value!r} must be TYPE/ID.",
            hint=f"Example: {option} person/7a943c9e-b531-4882-8351-20179eee6a29",
        )
    return entity_type.strip(), document_id.strip()


def _status_of(exc: BaseException) -> int | None:
    """Return the HTTP status an exception carries, if any."""
    status = getattr(exc, "status_code", None)
    if isinstance(status, int):
        return status
    response_status = getattr(getattr(exc, "response", None), "status_code", None)
    return response_status if isinstance(response_status, int) else None


def _classify(exc: BaseException) -> Classified:
    """Map an exception to what the boundary shows and exits with."""
    if isinstance(exc, CLIAbort):
        return Classified(exc.exit_code, exc.message, exc.hint, exc.status)
    # This subclasses AuthConfigurationError, so a SAS Logon outage
    # exited 2 "no usable credential" with the login hint and no status, and
    # an on-call rotated a credential that was never rejected. It is exit 3,
    # like any other unreachable service.
    if isinstance(exc, AuthServiceUnavailableError):
        return Classified(
            EXIT_UNREACHABLE, str(exc), exc.remediation or _LOGON_DOWN_HINT, _status_of(exc)
        )
    if isinstance(exc, AuthConfigurationError):
        return Classified(EXIT_USAGE, str(exc) or "Authentication is not configured.", _LOGIN_HINT)
    # A bad SASVI_VERIFY_SSL, SASVI_TIMEOUT or base URL exited 1 with
    # "re-run with --verbose to see the HTTP trace" although nothing was sent.
    if isinstance(exc, SVIConfigurationError):
        return Classified(EXIT_USAGE, str(exc), _CONFIG_HINT)
    known = isinstance(exc, SVIError | httpx2.HTTPStatusError)
    status = _status_of(exc) if known else None
    if status in _STATUS_TABLE:
        exit_code, hint = _STATUS_TABLE[status]
        return Classified(exit_code, str(exc) or f"HTTP {status}", hint, status)
    # Unreachable-service and TLS failures are typed SDK errors.
    if isinstance(exc, ServiceUnreachableError | TLSError):
        return Classified(
            EXIT_UNREACHABLE,
            f"Cannot reach the configured Viya base URL: {exc}",
            "Check SASVI_BASE_URL and your network/TLS configuration. If a private CA "
            "issued the tenant's certificate, set SASVI_VERIFY_SSL to the path of its CA "
            "bundle (PEM). SASVI_VERIFY_SSL=false is only for throwaway dev tenants.",
            status,
        )
    if isinstance(exc, NetworkError):
        return Classified(
            EXIT_UNREACHABLE,
            str(exc),
            "The connection failed after the request left. A write may have been applied, "
            "so check the resource before you retry.",
            status,
        )
    # The SDK also raises these without a response, for a lookup it resolved
    # itself. They mean the same to a script as the status would.
    if isinstance(exc, NotFoundError):
        return Classified(EXIT_NOT_FOUND, str(exc), None, status)
    if isinstance(exc, ConflictError):
        return Classified(EXIT_CONFLICT, str(exc), _CONFLICT_HINT, status)
    if known:
        return Classified(EXIT_FAILED, str(exc), _TRACE_HINT, status)
    return Classified(
        EXIT_INTERNAL,
        f"{type(exc).__name__}: {exc}",
        "Re-run with `--debug` for a full traceback.",
    )


def install_error_boundary(
    callback: Callable[..., Any],
    ctx_getter: Callable[[], CLIContext],
) -> Callable[..., Any]:
    """Decorate a Typer command so SDK exceptions render via :func:`render_error`."""
    import functools

    @functools.wraps(callback)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return callback(*args, **kwargs)
        except CLIAbort as exc:
            ctx = ctx_getter()
            render_error(exc.message, exc.hint, ctx, status=exc.status, exit_code=exc.exit_code)
            raise SystemExit(exc.exit_code) from exc
        # A declined prompt (`click.Abort`) and a deliberate exit
        # (`click.exceptions.Exit`, which `typer.Exit` aliases) are not
        # failures of the command. Caught below, they exited 70 "unexpected
        # internal error". `main()` owns their exit codes.
        # Typer 0.27 raises its vendored copies of both, which the
        # `click` package's classes do not match, so they fell through to the
        # branch below again.
        except _CONTROL_FLOW:
            raise
        # `sasvi ... | head -1` closes stdout while the command still
        # writes. That also exited 70. Click would turn it into exit 1, so the
        # conventional 128 + SIGPIPE is set here.
        except BrokenPipeError as exc:
            silence_stdout()
            raise SystemExit(EXIT_BROKEN_PIPE) from exc
        except Exception as exc:  # noqa: BLE001 - top-level boundary
            ctx = ctx_getter()
            found = _classify(exc)
            # `--debug` prints the traceback for any error. `--verbose` prints
            # the HTTP trace, and the traceback of an internal error.
            if getattr(ctx, "debug", False) or (ctx.verbose and found.exit_code == EXIT_INTERNAL):
                import traceback

                traceback.print_exc()
            render_error(
                found.message, found.hint, ctx, status=found.status, exit_code=found.exit_code
            )
            raise SystemExit(found.exit_code) from exc

    return wrapper

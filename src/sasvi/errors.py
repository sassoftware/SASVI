# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Public exception hierarchy for the sasvi SDK.

Every error raised by handwritten SDK code derives from :class:`SVIError`. Catch
the base class to handle any SDK failure; catch one of the typed subclasses
(:class:`NotFoundError`, :class:`ConflictError`, :class:`ValidationError`, or a
domain-specific class like :class:`WorkflowNotFoundError`) to branch precisely.

Transport failures are part of that contract. A request that never produced a
usable response raises :class:`ServiceUnreachableError`,
:class:`NetworkError`, :class:`TLSError`, :class:`DeadlineExceededError` or
:class:`MalformedResponseError`, each keeping the originating ``httpx2``
exception as ``__cause__``. Before resending a write after a
:class:`NetworkError`, check ``outcome_unknown``: the server may already have
applied it.

Errors carry structured data:

- ``status_code``: HTTP status returned by the upstream service, when known.
- ``error_code``: Server-defined error code (e.g. ``"VI-1234"``), when known.
- ``details``: Detail strings extracted from the error payload.
- ``remediation``: User-facing remediation hint when the server provided one.
- ``raw``: The upstream error for advanced inspection: the generated error
  model when the generated layer parsed one, else the response body bytes.

A caller that branches on failure can write::

    try:
        alert = client.alerts.get(alert_id="alert-1")
        if alert is not None:
            alert.disposition(resolution_code="FALSE_POSITIVE")
    except DispositionPromptRequiredError as exc:
        prompt_user(missing=exc.missing)
    except ConflictError as exc:
        retry_after_refresh()
    except SVIError as exc:
        log.exception("SVI failure (status=%s, code=%s)", exc.status_code, exc.error_code)
"""

from __future__ import annotations

import json
import ssl
from collections.abc import Generator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal, TypeVar, cast

from ._logging import _redact_body_text, _redact_body_value

if TYPE_CHECKING:
    # Import the generated error models only for type
    # checking. At runtime the ensure_* helpers classify results by class NAME
    # (see _is_generated_error), so this public module carries no import-time
    # dependency on the generated tree — a codegen reshape/rename can no longer
    # break `import sasvi.errors`.
    from ._generated.alerts.models.error_2 import Error2 as AlertsError2
    from ._generated.alerts.models.validation_failure import (
        ValidationFailure as AlertsValidationFailure,
    )
    from ._generated.datahub.models.sas_error import SasError
    from ._generated.sand.models.error_2 import Error2 as SandError2
    from ._generated.workflows.models.error_2 import Error2 as WorkflowsError2


def _is_generated_error(result: object, *names: str) -> bool:
    """Return whether ``result`` is a generated error model named one of ``names``.

    Duck-types by class name so this module never imports the generated error
    classes at runtime.

    Args:
        result: A candidate generated payload.
        *names: Accepted generated class names (e.g. ``"SasError"``).

    Returns:
        ``True`` when ``result``'s class name matches one of ``names``.
    """
    return type(result).__name__ in names


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------


class SVIError(Exception):
    """Base for every error raised by the sasvi SDK.

    Catch this to handle any SDK failure uniformly. Prefer catching a typed
    subclass when you can act on a specific failure mode.
    """

    status_code: int | None
    error_code: str | None
    details: tuple[str, ...]
    remediation: str | None
    raw: Any

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        error_code: str | None = None,
        details: Sequence[str] = (),
        remediation: str | None = None,
        raw: Any = None,
    ) -> None:
        """Initialize the error with a message and structured error fields.

        Args:
            message: Human-readable failure description.
            status_code: Upstream HTTP status, when known.
            error_code: Server-defined error code, when known.
            details: Detail strings extracted from the error payload.
            remediation: User-facing remediation hint, when provided.
            raw: Raw upstream error model, for advanced inspection.
        """
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.details = tuple(details)
        self.remediation = remediation
        self.raw = raw


# ---------------------------------------------------------------------------
# Cross-cutting markers
# ---------------------------------------------------------------------------


class NotFoundError(SVIError):
    """Marker for missing-resource failures (HTTP 404 or equivalent)."""


class ConflictError(SVIError):
    """Marker for state-conflict or optimistic-concurrency failures (HTTP 409 or 412)."""


class ValidationError(SVIError):
    """Marker for input-validation failures rejected by the SDK or server."""


class TransientError(SVIError):
    """Marker for retryable transport- or server-side failures."""


class ResponseTooLargeError(SVIError):
    """Raised when a response body passes ``SVIConfig.max_response_bytes``.

    The body is read in chunks and counted, so the cap is a read budget rather
    than a ``Content-Length`` assertion. A chunked response, a
    missing or dishonest ``Content-Length``, and a compressed body that expands
    past the cap are all bounded; an honestly declared oversize response is
    rejected before its body is read at all. A size violation is never retried.
    """

    # The cap was checked against ``Content-Length`` after the whole body was

    # buffered.


# ---------------------------------------------------------------------------
# Transport (no usable HTTP response reached the SDK)
# ---------------------------------------------------------------------------


class _TransportFailure(SVIError):
    """Shared fields for failures that carry a request but no usable response.

    Args:
        message: Human-readable failure description.
        method: HTTP method of the failed request, when known.
        url: Redacted request URL, when known.
        attempts: Number of attempts made before the failure was raised.
        status_code: Upstream HTTP status, when known.
        error_code: Server-defined error code, when known.
        details: Detail strings extracted from the error payload.
        remediation: User-facing remediation hint, when provided.
        raw: Raw upstream payload, for advanced inspection.
    """

    method: str | None
    url: str | None
    attempts: int

    def __init__(
        self,
        message: str,
        *,
        method: str | None = None,
        url: str | None = None,
        attempts: int = 1,
        status_code: int | None = None,
        error_code: str | None = None,
        details: Sequence[str] = (),
        remediation: str | None = None,
        raw: Any = None,
    ) -> None:
        """Initialize the failure with the request that produced it."""
        super().__init__(
            message,
            status_code=status_code,
            error_code=error_code,
            details=details,
            remediation=remediation,
            raw=raw,
        )
        self.method = method
        self.url = url
        self.attempts = attempts


class NetworkError(_TransportFailure, TransientError):
    """Raised when a request failed before a complete response arrived.

    The originating ``httpx2`` exception is kept as ``__cause__``. Inspect
    :attr:`outcome_unknown` before resending a non-idempotent request: a failure
    after the request left the client may still have been applied server-side.

    Args:
        message: Human-readable failure description.
        outcome_unknown: Whether the server may still have applied the request.
        **kwargs: Shared transport fields (``method``, ``url``, ``attempts``)
            and the structured :class:`SVIError` fields.
    """

    # A transport failure reached the caller as a bare httpx2 exception.

    outcome_unknown: bool
    # A multi-step operation (a configuration bundle import) re-raises
    # this error as itself and hangs what it finished so far here.
    result: Any | None = None
    """Partial result of the multi-step operation that failed, when there is one."""

    def __init__(self, message: str, *, outcome_unknown: bool = True, **kwargs: Any) -> None:
        """Initialize the failure, recording whether the outcome is knowable."""
        super().__init__(message, **kwargs)
        self.outcome_unknown = outcome_unknown


class ServiceUnreachableError(NetworkError):
    """Raised when the service could not be reached at all.

    DNS, connection and proxy failures never reached the server, so
    :attr:`NetworkError.outcome_unknown` is ``False`` and resending is safe.

    Args:
        message: Human-readable failure description.
        **kwargs: Fields accepted by :class:`NetworkError`.
    """

    # See NetworkError.

    def __init__(self, message: str, **kwargs: Any) -> None:
        """Initialize the failure with ``outcome_unknown`` fixed to ``False``."""
        kwargs["outcome_unknown"] = False
        super().__init__(message, **kwargs)


class TLSError(_TransportFailure):
    """Raised when TLS negotiation or certificate validation failed.

    TLS failures are never retried: they are the signal an operator needs about
    certificate trust, pinning, or an active downgrade attempt. Not a
    :class:`TransientError`.

    Args:
        message: Human-readable failure description.
        **kwargs: Shared transport fields and structured :class:`SVIError` fields.
    """

    # See NetworkError.


class DeadlineExceededError(_TransportFailure, TransientError):
    """Raised when ``request_deadline_seconds`` ran out.

    Args:
        message: Human-readable failure description.
        deadline_seconds: The configured budget, in seconds.
        outcome_unknown: Whether the server may still have applied the request.
        **kwargs: Shared transport fields and structured :class:`SVIError` fields.
    """

    # See NetworkError.

    deadline_seconds: float | None
    outcome_unknown: bool

    def __init__(
        self,
        message: str,
        *,
        deadline_seconds: float | None = None,
        outcome_unknown: bool = False,
        **kwargs: Any,
    ) -> None:
        """Initialize the failure with the budget that elapsed."""
        super().__init__(message, **kwargs)
        self.deadline_seconds = deadline_seconds
        self.outcome_unknown = outcome_unknown


class ClientClosedError(SVIError):
    """Raised when a request is made through a client that was closed.

    Closing is final, so this is not a :class:`TransientError`. Handles kept
    from a closed client, such as a ``Document``, raise it too. Build a new
    :class:`sasvi.SVIClient` and fetch the object again.
    """

    # A request through a closed client raised a bare RuntimeError from httpx2.


class EventLoopChangedError(SVIError):
    """Raised when an async client is used on a second event loop.

    The async transports hold connections that belong to the event loop they
    were first used on. Each ``asyncio.run()`` call starts a new loop, so a
    client reused across two of them cannot send. Create one
    :class:`sasvi.SVIClient` per event loop, or make every call inside one
    ``asyncio.run()``.
    """

    # A client reused on a second event loop failed deep inside the transport.


class MalformedResponseError(SVIError):
    """Raised when a response body could not be read as the documented shape.

    A successful status whose body is not decodable JSON, or does not match the
    generated model, is a failure of the response contract rather than a
    successful call. ``raw`` carries the body bytes for triage.
    """

    # An undecodable 2xx body raised a bare decoding error.

    # See ``NetworkError.result``.
    result: Any | None = None
    """Partial result of the multi-step operation that failed, when there is one."""


_TLS_CHAIN_DEPTH_CAP = 50


def is_tls_failure(exc: BaseException) -> bool:
    """Return ``True`` when a TLS failure is anywhere in an exception's chain.

    HTTPX wraps a certificate or handshake failure, so the ``ssl.SSLError`` is
    rarely the exception a caller catches. The walk follows ``__cause__`` and
    ``__context__``, stops on a cycle, and looks at no more than 50 links.

    Args:
        exc: The exception to inspect.

    Returns:
        ``True`` if any link is a :class:`TLSError` or an ``ssl.SSLError``.
    """
    # The CLI imported `sasvi._runtime._has_tls_cause` to pick its exit
    # code and hint, so a transport refactor could break `sasvi auth login`.
    seen: set[int] = set()
    current: BaseException | None = exc
    for _ in range(_TLS_CHAIN_DEPTH_CAP):
        if current is None or id(current) in seen:
            return False
        if isinstance(current, (TLSError, ssl.SSLError)):
            return True
        seen.add(id(current))
        current = current.__cause__ or current.__context__
    return False


# ---------------------------------------------------------------------------
# Configuration / auth (apply to local SDK setup, not remote calls)
# ---------------------------------------------------------------------------


class SVIConfigurationError(SVIError):
    """Raised when local SDK configuration is missing or malformed."""


class AuthConfigurationError(SVIConfigurationError):
    """Raised when authentication configuration is missing or invalid."""


class AuthServiceUnavailableError(AuthConfigurationError, TransientError):
    """Raised when SAS Logon answers a token request with 408, 429 or 5xx.

    The credentials were not rejected: the token endpoint is down or
    overloaded, for example during a Viya rolling restart. It stays an
    :class:`AuthConfigurationError` so existing handlers still catch it, and it
    is a :class:`TransientError` so retry logic can act on it. The SDK has
    already retried a client-credentials or password grant twice. It is not a
    :class:`NetworkError`, which the request loop would retry a second time.
    The response body is never kept, because it can echo the submitted grant.

    Args:
        message: Human-readable failure description.
        retry_after: Seconds SAS Logon asked the caller to wait, when it sent a
            ``Retry-After`` header.
        **kwargs: The structured :class:`SVIError` fields, ``status_code`` among
            them.
    """

    # A SAS Logon outage was reported as rejected credentials and never retried.

    retry_after: float | None

    def __init__(self, message: str, *, retry_after: float | None = None, **kwargs: Any) -> None:
        """Initialize the error with the optional ``Retry-After`` delay."""
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


# These two used to be bare ``ValueError``s, so ``except SVIError`` around
# client construction or a request missed them. They stay ``ValueError``s as
# well, because callers and the CLI already catch that.
class InvalidBaseURLError(SVIConfigurationError, ValueError):
    """Raised when a base URL, service URL, or custom target URL is refused.

    Covers an unsupported scheme, credentials embedded in the URL, and plaintext
    ``http://`` to a non-loopback host without the insecure opt-in.
    """


class AuthInputError(AuthConfigurationError, ValueError):
    """Raised when an auth flow lacks an input it needs to proceed.

    Covers a missing SAS Logon URL, a missing authorization code, a missing
    refresh token, and a token response the provider cannot store.
    """


# ---------------------------------------------------------------------------
# Admin / configuration
# ---------------------------------------------------------------------------


class AdminOperationError(SVIError):
    """Raised when an admin/configuration operation fails."""


class AdminNotFoundError(AdminOperationError, NotFoundError):
    """Raised when an admin/configuration resource is not found (HTTP 404)."""


class AdminConflictError(AdminOperationError, ConflictError):
    """Raised when an admin/configuration operation conflicts (HTTP 409 or 412)."""


class ConfigurationImportError(AdminOperationError):
    """Raised when a multi-component configuration import fails.

    Args:
        message: Human-readable failure description.
        result: Partial import result, when available.
        outcome_unknown: Whether the failed step may still have been applied.
    """

    result: Any | None
    outcome_unknown: bool

    def __init__(
        self,
        message: str,
        *,
        result: Any | None = None,
        status_code: int | None = None,
        error_code: str | None = None,
        details: Sequence[str] = (),
        remediation: str | None = None,
        raw: Any = None,
        outcome_unknown: bool = False,
    ) -> None:
        """Initialize the error, retaining any partial import result.

        Args:
            message: Human-readable failure description.
            result: Partial import result, when available.
            status_code: Upstream HTTP status, when known.
            error_code: Server-defined error code, when known.
            details: Detail strings extracted from the error payload.
            remediation: User-facing remediation hint, when provided.
            raw: Raw upstream error model, for advanced inspection.
            outcome_unknown: Whether the failed step may still have been
                applied, so resending could apply it twice.
        """
        super().__init__(
            message,
            status_code=status_code,
            error_code=error_code,
            details=details,
            remediation=remediation,
            raw=raw,
        )
        self.result = result
        self.outcome_unknown = outcome_unknown


# ---------------------------------------------------------------------------
# Documents
# ---------------------------------------------------------------------------


class DocumentOperationError(SVIError):
    """Raised when a document-backed operation fails."""


class DocumentNotFoundError(DocumentOperationError, NotFoundError):
    """Raised when a Data Hub document/resource is not found (HTTP 404)."""


class DocumentConflictError(DocumentOperationError, ConflictError):
    """Raised when a Data Hub operation conflicts (HTTP 409 or 412).

    A 412 means the ``If-Match`` precondition the SDK sent no longer matches
    the server's current version: refresh the resource and retry the edit.
    """


class InvalidDocumentReferenceError(DocumentOperationError, TypeError):
    """Raised when a value cannot be interpreted as a document reference."""


class RelationshipAmbiguousError(DocumentOperationError):
    """Raised when a relationship type cannot be uniquely resolved."""


class BulkOperationError(DocumentOperationError):
    """Raised when a bulk Data Hub operation failed at the request or row level.

    Args:
        message: Human-readable failure description.
        failures: Per-row results whose ``error`` was set. Empty for request-level
            failures. Each element is a
            ``BulkOperationResult`` / ``BulkLinkOperationResult`` from
            :mod:`sasvi.documents`.
    """

    # The exception carried only the first failed row.

    failures: tuple[Any, ...]

    def __init__(
        self,
        message: str,
        *,
        failures: Sequence[Any] = (),
        status_code: int | None = None,
        error_code: str | None = None,
        details: Sequence[str] = (),
        remediation: str | None = None,
        raw: Any = None,
    ) -> None:
        """Initialize the error, retaining any per-row failure results.

        Args:
            message: Human-readable failure description.
            failures: Per-row results whose ``error`` was set. Empty for
                request-level failures.
            status_code: Upstream HTTP status, when known.
            error_code: Server-defined error code, when known.
            details: Detail strings extracted from the error payload.
            remediation: User-facing remediation hint, when provided.
            raw: Raw upstream error model, for advanced inspection.
        """
        super().__init__(
            message,
            status_code=status_code,
            error_code=error_code,
            details=details,
            remediation=remediation,
            raw=raw,
        )
        self.failures = tuple(failures)


class BulkRequestError(BulkOperationError):
    """Raised when a bulk request itself failed, not just some of its rows.

    A chunked upsert used to lose everything it had already done: the rows from
    earlier chunks lived in a local list that the exception unwound past, so a
    caller could neither report what had been created nor resume without
    risking duplicates.

    Args:
        message: Human-readable failure description.
        completed: Result rows the server confirmed before the failure.
        input_offset: Index of the first input that was not confirmed.
        item_count: Number of inputs in the failed request; ``0`` when the
            failure happened before anything was sent.
        outcome_unknown: Whether the failed request may still have been applied.
        failures: Per-row failures inside ``completed``.
        status_code: Upstream HTTP status, when known.
        error_code: Server-defined error code, when known.
        details: Detail strings extracted from the error payload.
        remediation: User-facing remediation hint, when provided.
        raw: Raw upstream payload, for advanced inspection.
    """

    # A failed chunk lost the rows the earlier chunks had written.

    completed: tuple[Any, ...]
    input_offset: int
    item_count: int
    outcome_unknown: bool

    def __init__(
        self,
        message: str,
        *,
        completed: Sequence[Any] = (),
        input_offset: int = 0,
        item_count: int = 0,
        outcome_unknown: bool = False,
        failures: Sequence[Any] = (),
        status_code: int | None = None,
        error_code: str | None = None,
        details: Sequence[str] = (),
        remediation: str | None = None,
        raw: Any = None,
    ) -> None:
        """Initialize the error, retaining everything the caller can still use."""
        super().__init__(
            message,
            failures=failures,
            status_code=status_code,
            error_code=error_code,
            details=details,
            remediation=remediation,
            raw=raw,
        )
        self.completed = tuple(completed)
        self.input_offset = input_offset
        self.item_count = item_count
        self.outcome_unknown = outcome_unknown


# ---------------------------------------------------------------------------
# Alerts
# ---------------------------------------------------------------------------


class AlertOperationError(DocumentOperationError):
    """Raised when an alert-specific handwritten operation fails."""


class AlertNotFoundError(AlertOperationError, NotFoundError):
    """Raised when an alert is not found (HTTP 404)."""


class DispositionPromptRequiredError(AlertOperationError, ValidationError):
    """Raised when a disposition requires fields the caller did not supply.

    Inspect :attr:`missing` for the list of field names that need to be passed
    on the retry call.
    """

    disposition_id: str | None
    missing: tuple[str, ...]

    def __init__(
        self,
        message: str,
        *,
        disposition_id: str | None = None,
        missing: Sequence[str] = (),
        status_code: int | None = None,
        error_code: str | None = None,
        details: Sequence[str] = (),
        remediation: str | None = None,
        raw: Any = None,
    ) -> None:
        """Initialize the error, recording the disposition and missing fields.

        Args:
            message: Human-readable failure description.
            disposition_id: Identifier of the disposition requiring input.
            missing: Field names the caller must supply on retry.
            status_code: Upstream HTTP status, when known.
            error_code: Server-defined error code, when known.
            details: Detail strings extracted from the error payload.
            remediation: User-facing remediation hint, when provided.
            raw: Raw upstream error model, for advanced inspection.
        """
        super().__init__(
            message,
            status_code=status_code,
            error_code=error_code,
            details=details,
            remediation=remediation,
            raw=raw,
        )
        self.disposition_id = disposition_id
        self.missing = tuple(missing)


class AlertCreationFailedError(AlertOperationError):
    """Raised when alert creation did not produce an identifiable result."""


class AlertConflictError(AlertOperationError, ConflictError):
    """Raised when the Alerts service answers 409 or 412.

    A 409 means the write conflicts with the alert's current state (another
    user holds the checkout, the disposition was already applied); a 412 means
    the version the request carried is stale. Refresh the alert and decide
    whether to reapply.
    """


class AlertNotCheckedOutError(AlertConflictError):
    """Raised when an action requires the alert to be checked out to the caller.

    The SDK raises it before sending a write it knows the service would refuse,
    such as a productivity rating on an alert another user holds.
    """

    checkout_user_id: str | None

    def __init__(
        self,
        message: str,
        *,
        checkout_user_id: str | None = None,
        status_code: int | None = None,
        error_code: str | None = None,
        details: Sequence[str] = (),
        remediation: str | None = None,
        raw: Any = None,
    ) -> None:
        """Initialize the error with the user who holds the checkout.

        Args:
            message: Human-readable failure description.
            checkout_user_id: The user the alert is checked out to, when known.
            status_code: Upstream HTTP status, when known.
            error_code: Server-defined error code, when known.
            details: Detail strings extracted from the error payload.
            remediation: User-facing remediation hint, when provided.
            raw: Raw upstream error model, for advanced inspection.
        """
        super().__init__(
            message,
            status_code=status_code,
            error_code=error_code,
            details=details,
            remediation=remediation,
            raw=raw,
        )
        self.checkout_user_id = checkout_user_id


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------


class SearchOperationError(SVIError):
    """Raised when a SAND search operation fails."""


class InvalidSearchQueryError(SearchOperationError, ValidationError):
    """Raised when the assembled search query was rejected as invalid."""


class InvalidSearchInputError(SearchOperationError, TypeError):
    """Raised when an input shape passed to the search builder is unsupported."""


class SearchScopeError(SearchOperationError):
    """Raised when the search builder is invoked in an invalid context."""


# ---------------------------------------------------------------------------
# Workflows
# ---------------------------------------------------------------------------


class WorkflowOperationError(SVIError):
    """Raised when a workflow-specific handwritten operation fails."""


class WorkflowNotFoundError(WorkflowOperationError, NotFoundError):
    """Raised when a workflow definition or instance cannot be located."""


class WorkflowStateError(WorkflowOperationError, ConflictError):
    """Raised when a workflow operation is incompatible with the current state."""


class WorkflowDocumentUpdateError(WorkflowOperationError):
    """Raised when a task completed but its document update then failed.

    ``WorkflowTask.complete(document_field_values=...)`` sends the completion
    first and writes the document fields second. Completion cannot be undone, so
    when the document write fails the task is already complete on the server.

    Do not retry ``complete()`` after this error. The task is gone and the retry
    gets 404. Retry the document update instead, with ``task_id``,
    ``document_type`` and ``document_id`` to find the target. The failure that
    stopped the update is chained as ``__cause__``.

    Args:
        message: Human-readable failure description.
        task_completed: Always ``True``. The completion request succeeded.
        task_id: Id of the task that completed.
        document_type: Entity type name of the document that was not updated.
        document_id: Id of the document that was not updated.
        status_code: Upstream HTTP status of the failed update, when known.
        error_code: Server-defined error code, when known.
        details: Detail strings from the failed update.
        remediation: User-facing remediation hint, when provided.
        raw: Raw upstream error model, for advanced inspection.
    """

    # A failed document update after a completion looked like a failed completion.

    task_completed: bool
    task_id: str | None
    document_type: str | None
    document_id: str | None

    def __init__(
        self,
        message: str,
        *,
        task_completed: bool = True,
        task_id: str | None = None,
        document_type: str | None = None,
        document_id: str | None = None,
        status_code: int | None = None,
        error_code: str | None = None,
        details: Sequence[str] = (),
        remediation: str | None = None,
        raw: Any = None,
    ) -> None:
        """Initialize the error with the completed task and the unwritten target."""
        # Every keyword has a default so ``cls(*args)`` works when unpickled
        # The instance ``__dict__`` then restores the fields.
        super().__init__(
            message,
            status_code=status_code,
            error_code=error_code,
            details=details,
            remediation=remediation,
            raw=raw,
        )
        self.task_completed = task_completed
        self.task_id = task_id
        self.document_type = document_type
        self.document_id = document_id


# ---------------------------------------------------------------------------
# Reference lists
# ---------------------------------------------------------------------------


class ReferenceListError(SVIError):
    """Raised when a reference-list operation fails."""


class ReferenceListNotFoundError(ReferenceListError, NotFoundError):
    """Raised when a reference list cannot be located."""


class ReferenceListItemError(ReferenceListError):
    """Raised when a reference-list item is malformed or rejected."""


class ReferenceListValidationError(ReferenceListError, ValidationError):
    """Raised when a reference-list payload fails validation."""


class ReferenceListConcurrentModificationError(ReferenceListError, ConflictError):
    """Raised when a reference-list change conflicts with concurrent modification."""


class IncompleteListingError(SVIError):
    """Raised when an exhaustive listing could not be finished.

    The guards that keep a listing from spinning forever used to log a WARNING
    and return what they had, so a caller could not tell a complete result from
    a truncated one. A read-modify-write built on the short read would then
    delete everything it never saw.

    Args:
        message: Human-readable failure description.
        reason: Why the walk stopped: ``"repeated_page"`` when the server stopped
            advancing, ``"page_cap"`` when the page ceiling was hit,
            ``"short_of_total"`` when the server ran out of rows before its own
            reported total, or ``"server_rejected_offset"`` when the service
            answered 400 or 422 for a page after the first.
        label: The collection being listed.
        partial: Items collected before the walk stopped. Empty when the caller
            consumed an iterator, which already holds them.
        pages_fetched: Requests made before the walk stopped.
        next_start: Offset the walk stopped at, for resuming.
        server_total: The server's reported total, when it sent one.
    """

    # A listing guard logged a WARNING and returned a partial result. A page refused

    # deep into a listing lost how far it got.

    reason: Literal["repeated_page", "page_cap", "short_of_total", "server_rejected_offset"]
    label: str
    partial: tuple[Any, ...]
    pages_fetched: int
    next_start: int
    server_total: int | None

    def __init__(
        self,
        message: str,
        *,
        reason: Literal["repeated_page", "page_cap", "short_of_total", "server_rejected_offset"],
        label: str,
        partial: Sequence[Any] = (),
        pages_fetched: int = 0,
        next_start: int = 0,
        server_total: int | None = None,
    ) -> None:
        """Initialize the error with everything needed to resume or report."""
        super().__init__(message)
        self.reason = reason
        self.label = label
        self.partial = tuple(partial)
        self.pages_fetched = pages_fetched
        self.next_start = next_start
        self.server_total = server_total

    def __reduce__(self) -> tuple[Any, ...]:
        """Rebuild through the keyword-only constructor when unpickled."""
        # BaseException pickles as ``cls(*args)``. ``reason`` and ``label``
        # are keyword-only, so a worker process handing this error back to its
        # parent raised TypeError there instead, and ``partial`` -- the rows the
        # error exists to preserve -- never arrived.
        return (
            _rebuild_incomplete_listing,
            (
                type(self),
                self.args[0] if self.args else "",
                {
                    "reason": self.reason,
                    "label": self.label,
                    "partial": self.partial,
                    "pages_fetched": self.pages_fetched,
                    "next_start": self.next_start,
                    "server_total": self.server_total,
                },
            ),
            vars(self),
        )


def _rebuild_incomplete_listing(
    cls: type[IncompleteListingError], message: str, fields: dict[str, Any]
) -> IncompleteListingError:
    return cls(message, **fields)


# ---------------------------------------------------------------------------
# Insights
# ---------------------------------------------------------------------------


class InsightsError(SVIError):
    """Raised when an insights operation cannot be completed successfully."""


class InsightInputError(InsightsError, ValidationError, ValueError):
    """Raised when an insight cell builder is given input it cannot use.

    A document that is neither a bound handle nor a mapping, a shorthand tuple
    of the wrong length, an endpoint that matches no document, or a result
    passed next to the documents it would be derived from. It is a
    ``ValueError`` as well, so an existing ``except ValueError`` still catches it.
    """


# ---------------------------------------------------------------------------
# Preview
# ---------------------------------------------------------------------------


class PreviewMultiCallError(SVIError):
    """Raised when the previewed handwritten call fires more than one HTTP request.

    The universal preview entry points (:meth:`SVIClient.preview_next`,
    :meth:`SVIClient.preview`) capture exactly **one** request. If a
    handwritten method issues multiple HTTP calls (e.g. bulk upsert
    loops, fetch-then-update flows), the second request triggers this
    error.

    For multi-call methods, use the explicit ``*_preview`` method on the
    operation (which can preview the primary call deterministically), or
    refactor the call site to invoke the single underlying operation
    directly.

    Note: because the captured first request returns a stand-in empty
    response under preview, a method that issues a second request only
    conditionally (e.g. a fallback when the first response is empty) can
    also raise this, even though against a real response it makes a single
    call. Such methods are best previewed via their explicit ``*_preview``.
    """


class PreviewNotCapturedError(SVIError):
    """Raised when a previewed call returned without firing any HTTP request.

    The call ran to completion (no exception) but never touched the
    network: likely a no-op, a cache hit, or a method that does not wrap
    a generated endpoint at all. There's nothing to preview.
    """


class PreviewIncompleteError(SVIError):
    """Raised when the previewed call failed after a captured read.

    The first request of the call was a read (``GET``, ``HEAD`` or
    ``OPTIONS``), and the call then raised before building the request the
    caller asked about. Such a read is a prerequisite of the operation
    (entity metadata, a lock, an ETag) rather than the operation itself, so
    it is not returned as the preview. It stays reachable on ``captured``.

    Use the explicit ``*_preview`` method for the operation when one exists,
    or preview the single underlying API call directly.

    Attributes:
        captured: The read that was captured before the call failed.
    """

    def __init__(self, message: str, *, captured: Any) -> None:
        """Initialize the error with the captured read.

        Args:
            message: The failure text.
            captured: The read that was captured before the call failed, a
                ``sasvi.RequestPreview``.
        """
        super().__init__(message)
        self.captured = captured

    def __reduce__(self) -> tuple[Any, ...]:
        """Rebuild through the keyword-only constructor when unpickled."""
        # BaseException pickles as ``cls(*args)``; ``captured`` is keyword-only,
        # so a worker process handing this error back would raise TypeError.
        return (_rebuild_preview_incomplete, (str(self), self.captured))


def _rebuild_preview_incomplete(message: str, captured: Any) -> PreviewIncompleteError:
    return PreviewIncompleteError(message, captured=captured)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


ResultT = TypeVar("ResultT")


def _is_unset(value: Any) -> bool:
    return value is not None and value.__class__.__name__ == "Unset"


def _status_code(result: Any) -> int | None:
    value = getattr(result, "http_status_code", None)
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    # Models without the field (alerts' ValidationFailure) and bodies
    # that omitted it carry the real status in additional_properties instead.
    extra = getattr(result, "additional_properties", None)
    if isinstance(extra, Mapping):
        extra_value = extra.get("httpStatusCode")
        if isinstance(extra_value, int) and not isinstance(extra_value, bool):
            return extra_value
    return None


# C13-11: the keys an error code may arrive under, shared by the generated-model
# and raw-body extractors so one payload reads the same through either.
_ERROR_CODE_KEYS = ("error_code", "errorCode", "code")


def _error_code(result: Any) -> str | None:
    for attr in _ERROR_CODE_KEYS:
        value = getattr(result, attr, None)
        if _is_unset(value):
            continue
        if isinstance(value, str) and value:
            return value
    return None


def _detail_strings(result: Any) -> list[str]:
    # The parsed error model's strings get the same redaction as a raw
    # error body; see _redact_error_text.
    rendered: list[str] = []
    details = getattr(result, "details", None)
    if isinstance(details, list):
        rendered.extend(
            _redact_error_text(item) for item in details if isinstance(item, str) and item
        )
    errors = getattr(result, "errors", None)
    if isinstance(errors, list):
        for item in errors:
            message = getattr(item, "message", None)
            if isinstance(message, str) and message:
                rendered.append(_redact_error_text(message))
    return rendered


def _remediation(result: Any) -> str | None:
    value = getattr(result, "remediation", None)
    if _is_unset(value):
        return None
    if isinstance(value, str) and value:
        return _redact_error_text(value)
    return None


def _message(result: Any) -> str | None:
    value = getattr(result, "message", None)
    if _is_unset(value):
        value = None
    message = _redact_error_text(value) if isinstance(value, str) and value else None

    detail_parts = _detail_strings(result)
    remediation = _remediation(result)
    if remediation:
        detail_parts = [*detail_parts, remediation]

    if message and detail_parts:
        return f"{message} Details: " + " | ".join(detail_parts)
    if message:
        return message
    if detail_parts:
        return " | ".join(detail_parts)
    return None


def _error_attrs(result: Any) -> dict[str, Any]:
    """Extract structured error attributes from an upstream error payload.

    Used by ``_ensure_*_success`` helpers to populate :class:`SVIError`
    constructor kwargs uniformly.
    """
    return {
        "status_code": _status_code(result),
        "error_code": _error_code(result),
        "details": _detail_strings(result),
        "remediation": _remediation(result),
        "raw": result,
    }


def _resolve_error_class(
    default: type[SVIError],
    status_code: int | None,
    *,
    not_found: type[SVIError] | None = None,
    conflict: type[SVIError] | None = None,
    validation: type[SVIError] | None = None,
) -> type[SVIError]:
    """Pick the most specific error class registered for a given status code."""
    if status_code is None:
        return default
    if status_code == 404 and not_found is not None:
        return not_found
    # A stale If-Match answers 412, which is the optimistic-concurrency
    # failure the conflict class exists for. Left on the generic class, callers
    # who `except ConflictError` to refresh-and-retry would silently miss the
    # lost-update case that matters most.
    if status_code in {409, 412} and conflict is not None:
        return conflict
    # Only genuine validation statuses map to the
    # validation class. Previously any 4xx did, so e.g. a search 401/403/404
    # surfaced as InvalidSearchQueryError rather than the base operation error.
    if status_code in {400, 422} and validation is not None:
        return validation
    return default


# ---------------------------------------------------------------------------
# Generated-error translation
# ---------------------------------------------------------------------------

# Longest slice of an unparseable error body kept as a detail string. Long
# enough for a proxy's error page headline, short enough not to flood a log.
_ERROR_TEXT_MAX_CHARS = 512


@dataclass(frozen=True)
class _ErrorFamily:
    """The typed classes one service family raises, by HTTP status."""

    label: str
    default: type[SVIError]
    not_found: type[SVIError] | None = None
    conflict: type[SVIError] | None = None
    validation: type[SVIError] | None = None


_FAMILIES: dict[str, _ErrorFamily] = {
    "document": _ErrorFamily(
        "Data Hub",
        DocumentOperationError,
        not_found=DocumentNotFoundError,
        conflict=DocumentConflictError,
    ),
    "alert": _ErrorFamily(
        "Alerts",
        AlertOperationError,
        not_found=AlertNotFoundError,
        conflict=AlertConflictError,
    ),
    "search": _ErrorFamily("Search", SearchOperationError, validation=InvalidSearchQueryError),
    "workflow": _ErrorFamily(
        "Workflow",
        WorkflowOperationError,
        not_found=WorkflowNotFoundError,
        conflict=WorkflowStateError,
    ),
    "admin": _ErrorFamily(
        "Configuration",
        AdminOperationError,
        not_found=AdminNotFoundError,
        conflict=AdminConflictError,
    ),
}

# Which family a raw service belongs to when no caller scoped it explicitly.
_SERVICE_FAMILIES: dict[str, str] = {
    "datahub": "document",
    "files": "document",
    "folders": "document",
    "alerts": "alert",
    "sand": "search",
    "workflows": "workflow",
    "transport": "admin",
}

# The admin services reach several raw services, so the family follows the
# calling manager rather than the service the request happens to hit.
_ERROR_FAMILY: ContextVar[str | None] = ContextVar("sasvi_error_family", default=None)


@contextmanager
def _error_family(name: str) -> Generator[None, None, None]:
    """Scope generated-error translation to one domain family.

    Args:
        name: Key into :data:`_FAMILIES`.

    Yields:
        ``None``; the scope is the effect.
    """
    token = _ERROR_FAMILY.set(name)
    try:
        yield
    finally:
        _ERROR_FAMILY.reset(token)


def _family_for(service: str) -> _ErrorFamily:
    scoped = _ERROR_FAMILY.get()
    return _FAMILIES[scoped or _SERVICE_FAMILIES.get(service, "document")]


def _redact_error_text(text: str) -> str:
    """Redact credential-shaped pairs in error text and cap its length.

    Args:
        text: A message or detail string taken from an error body.

    Returns:
        The text with ``key=value`` and quoted ``"key": "value"`` secrets
        replaced by ``<redacted>``, at most :data:`_ERROR_TEXT_MAX_CHARS` long.
    """
    # Error bodies became the exception message and details verbatim, so
    # a gateway page that echoes request headers, or a service message quoting
    # a token, reached every log line that prints the exception. The HTTP log
    # policy already redacted the same body; reuse its patterns here. Redact
    # before truncating so a cut cannot split a secret away from its key.
    return _redact_body_text(text, "text/plain")[:_ERROR_TEXT_MAX_CHARS]


def _redact_error_value(value: Any) -> Any:
    """Redact secrets in a decoded JSON error body, keeping its shape.

    Args:
        value: A decoded JSON value.

    Returns:
        The value with sensitive keys masked and credential-shaped pairs in
        every string redacted.
    """
    if isinstance(value, Mapping):
        return {key: _redact_error_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_redact_error_value(item) for item in value]
    if isinstance(value, str):
        return _redact_body_text(value, "text/plain")
    return value


def _redacted_error_body(content: bytes) -> bytes:
    """Return the error body with credential-shaped pairs redacted.

    Args:
        content: Raw response body.

    Returns:
        ``content`` unchanged when it carries nothing to redact. Otherwise a
        JSON body is re-serialized with its secrets masked, so it still parses,
        and any other body is returned as redacted UTF-8 text.
    """
    # ``raw`` travels with the exception into any log or crash report
    # that serializes it, so it gets the same redaction as the message.
    if not content:
        return content
    text = content.decode(errors="ignore")
    try:
        payload = json.loads(text)
    except ValueError:
        redacted_text = _redact_body_text(text, "text/plain")
        return content if redacted_text == text else redacted_text.encode()
    redacted = _redact_error_value(_redact_body_value(payload))
    return content if redacted == payload else json.dumps(redacted).encode()


def _error_fields_from_content(content: bytes) -> dict[str, Any]:
    """Pull structured fields out of an error body the generated layer rejected.

    Args:
        content: Raw response body.

    Returns:
        ``message``, ``details``, ``remediation`` and ``error_code`` as far as
        the body provides them; a body that is not a JSON object is kept as
        the single detail. Every message and detail string has credential-shaped
        pairs redacted and is truncated.
    """
    text = content.decode(errors="ignore").strip() if content else ""
    fields: dict[str, Any] = {
        "message": None,
        "details": [],
        "remediation": None,
        "error_code": None,
    }
    try:
        payload = json.loads(text) if text else None
    except ValueError:
        payload = None
    if not isinstance(payload, Mapping):
        if text:
            fields["details"].append(_redact_error_text(text))
        return fields

    message = payload.get("message")
    if isinstance(message, str) and message:
        fields["message"] = _redact_error_text(message)
    details = payload.get("details")
    if isinstance(details, list):
        fields["details"].extend(
            _redact_error_text(item) for item in details if isinstance(item, str) and item
        )
    nested = payload.get("errors")
    if isinstance(nested, list):
        for item in nested:
            nested_message = item.get("message") if isinstance(item, Mapping) else None
            if isinstance(nested_message, str) and nested_message:
                fields["details"].append(_redact_error_text(nested_message))
    remediation = payload.get("remediation")
    if isinstance(remediation, str) and remediation:
        fields["remediation"] = _redact_error_text(remediation)
    for key in _ERROR_CODE_KEYS:
        error_code = payload.get(key)
        if error_code is not None and not isinstance(error_code, bool) and str(error_code):
            fields["error_code"] = str(error_code)
            break
    return fields


def _status_error(
    family: _ErrorFamily,
    operation: str,
    *,
    status_code: int,
    content: bytes,
) -> SVIError:
    """Build the typed error for one failed HTTP response.

    Args:
        family: Typed classes the calling domain raises.
        operation: Human-readable operation name used in the message.
        status_code: HTTP status of the response.
        content: Raw response body.

    Returns:
        The typed error to raise.
    """
    fields = _error_fields_from_content(content)
    error_class = _resolve_error_class(
        family.default,
        status_code,
        not_found=family.not_found,
        conflict=family.conflict,
        validation=family.validation,
    )
    summary = f"{family.label} {operation} failed with HTTP {status_code}"
    # A body that is not a JSON object (a proxy's HTML or plain text) still says
    # more than the status alone, so surface it in the message as well.
    detail = fields["message"] or (fields["details"][0] if fields["details"] else None)
    message = f"{summary}: {detail}" if detail else summary
    return error_class(
        message,
        status_code=status_code,
        error_code=fields["error_code"],
        details=fields["details"],
        remediation=fields["remediation"],
        raw=_redacted_error_body(content),
    )


def _http_status_error(
    family_name: str,
    operation: str,
    *,
    status_code: int,
    content: bytes,
) -> SVIError:
    """Build the typed error for a request the SDK drove over raw HTTP.

    Handwritten code reaches past the generated client where the spec does not
    model an operation the service supports. Each of those sites used to map
    statuses itself, and most dropped the status entirely.

    Args:
        family_name: Key into the family table (for example ``"document"``).
        operation: Human-readable operation name used in the message.
        status_code: HTTP status of the response.
        content: Raw response body.

    Returns:
        The typed error to raise.
    """
    return _status_error(
        _FAMILIES[family_name],
        operation,
        status_code=status_code,
        content=content,
    )


def _malformed_success_error(
    family_name: str,
    operation: str,
    *,
    status_code: int,
    content: bytes,
) -> MalformedResponseError:
    """Build the typed error for a success status whose body could not be read.

    A raw-HTTP write whose 2xx body is unparseable is not a failed write.
    The server accepted it, and the SDK simply cannot report what it did. Raw
    call sites used to let ``json.JSONDecodeError`` escape or wrapped it in a
    plain operation error, and ``_outcome_unknown`` reads neither as uncertain,
    so a bulk caller was told "nothing was applied" and resending duplicated
    rows. The generated layer already produces this error for the same body
    (see :func:`_translate_generated_error`); this is the raw-HTTP twin.

    Args:
        family_name: Key into the family table (for example ``"document"``).
        operation: Human-readable operation name used in the message.
        status_code: HTTP status the server returned.
        content: Raw response body, kept on the error for triage.

    Returns:
        The typed error to raise in place of the decode failure.
    """
    family = _FAMILIES[family_name]
    return MalformedResponseError(
        f"{family.label} {operation} returned a response the SDK could not read "
        f"(HTTP {status_code}); the request may have been applied",
        status_code=status_code,
        raw=content,
    )


def _bounded_text(value: object) -> str:
    """Return ``value`` when it is a string, capped at 300 characters."""
    return value[:300] if isinstance(value, str) else ""


def _translate_generated_error(service: str, operation: str, exc: Exception) -> SVIError:
    """Map a generated-layer exception onto the SDK's typed hierarchy.

    The generated clients raise their own ``UnexpectedStatus`` for a status the
    spec does not model and ``MalformedResponse`` for a body that cannot be
    read. Neither derives from :class:`SVIError`, so every caller of
    ``client.api.*`` and every handwritten service leaked them. Classes are
    matched by name so this module keeps no runtime dependency on the
    generated tree.

    Args:
        service: Raw service key the operation belongs to.
        operation: Raw operation name, used in the message.
        exc: The generated exception to translate.

    Returns:
        The typed error to raise in its place.
    """
    family = _family_for(service)
    status = getattr(exc, "status_code", None)
    content = cast(bytes, getattr(exc, "content", b"") or b"")
    status_code = status if isinstance(status, int) else None

    # A status below 400 the spec never modelled is a response-shape failure,
    # not a server-side rejection: the call may well have been applied.
    if type(exc).__name__ == "MalformedResponse" or status_code is None or status_code < 400:
        status_note = f" (HTTP {status_code})" if status_code is not None else ""
        # The error used to say only "could not read", with empty
        # ``details``, so nobody could tell which model and key the tenant had
        # changed. The generated layer records both. It leaves ``reason`` out
        # for SAS Logon, whose bodies can hold a token.
        model_path = _bounded_text(getattr(exc, "model_path", ""))
        reason = _bounded_text(getattr(exc, "reason", ""))
        where = f" while parsing {model_path}" if model_path else ""
        why = f": {reason}" if reason else ""
        return MalformedResponseError(
            f"{family.label} {operation} returned a response the SDK could not read"
            f"{status_note}{where}{why}",
            status_code=status_code,
            details=tuple(part for part in (model_path, reason) if part),
            raw=content,
        )

    return _status_error(family, operation, status_code=status_code, content=content)


# ---------------------------------------------------------------------------
# `ensure_*_success` family (kept callable for back-compat; not in __all__)
# ---------------------------------------------------------------------------


def ensure_admin_success(
    result: ResultT | None, *, missing_is_none: bool = False
) -> ResultT | None:
    """Normalize a generated admin/configuration response into SDK behavior.

    Args:
        result: Generated client payload or error model.
        missing_is_none: When ``True``, a 404 response returns ``None`` instead
            of raising :class:`NotFoundError`.

    Returns:
        The successful payload, or ``None`` for tolerated missing resources.

    Raises:
        AdminOperationError: When the payload represents a failed admin operation.
        NotFoundError: When the upstream service returned 404 and
            ``missing_is_none`` is ``False``.
    """
    if result is None:
        return None
    # F-582: Data Hub v12 answers a refused entity-type or field delete with a
    # FieldDeletionError (DH3353). A name missing here passes that 400 through
    # as success, so the caller believes the delete happened.
    if _is_generated_error(result, "Error2", "FieldDeletionError", "SasError", "ValidationFailure"):
        attrs = _error_attrs(result)
        status = attrs["status_code"]
        if missing_is_none and status == 404:
            return None
        message = _message(result) or "Configuration operation failed"
        # Map 404/409 to typed subclasses so callers
        # can uniformly `except NotFoundError`/`except ConflictError`. Both
        # inherit AdminOperationError, so existing catches still fire.
        cls = _resolve_error_class(
            AdminOperationError,
            status,
            not_found=AdminNotFoundError,
            conflict=AdminConflictError,
        )
        raise cls(message, **attrs)
    # The error branch above always raises, so result is ResultT | None here.
    return cast("ResultT | None", result)


def ensure_datahub_success(
    result: ResultT | SasError | None,
    *,
    missing_is_none: bool = False,
) -> ResultT | None:
    """Normalize a generated Data Hub response into document-layer exceptions.

    Args:
        result: Generated client payload or error model.
        missing_is_none: When ``True``, a 404 response returns ``None`` instead
            of raising :class:`NotFoundError`.

    Returns:
        The successful payload, or ``None`` for tolerated missing resources.

    Raises:
        DocumentOperationError: When the payload represents a Data Hub failure.
        NotFoundError: When the upstream service returned 404 and
            ``missing_is_none`` is ``False``.
    """
    if result is None:
        return None
    if _is_generated_error(result, "SasError"):
        attrs = _error_attrs(result)
        status = attrs["status_code"]
        if missing_is_none and status == 404:
            return None
        message = _message(result) or "Data Hub operation failed"
        # Typed 404/409 subclasses (both inherit
        # DocumentOperationError, so existing catches still fire).
        cls = _resolve_error_class(
            DocumentOperationError,
            status,
            not_found=DocumentNotFoundError,
            conflict=DocumentConflictError,
        )
        raise cls(message, **attrs)
    # The error branch above always raises, so result is ResultT | None here.
    return cast("ResultT | None", result)


def ensure_alerts_success(
    result: ResultT | AlertsError2 | AlertsValidationFailure | None,
    *,
    missing_is_none: bool = False,
) -> ResultT | None:
    """Normalize a generated Alerts response into alert-layer exceptions.

    Args:
        result: Generated client payload or error model.
        missing_is_none: When ``True``, a 404 response returns ``None`` instead
            of raising :class:`NotFoundError`.

    Returns:
        The successful payload, or ``None`` for tolerated missing resources.

    Raises:
        AlertOperationError: When the payload represents an Alerts failure.
        AlertNotFoundError: When the failure is a 404 and ``missing_is_none``
            is ``False``. It is an ``AlertOperationError``.
    """
    if result is None:
        return None
    if _is_generated_error(result, "Error2", "ValidationFailure"):
        attrs = _error_attrs(result)
        status = attrs["status_code"]
        if missing_is_none and status == 404:
            return None
        message = _message(result) or "Alerts operation failed"
        # Typed 404 subclass (inherits
        # AlertOperationError, so existing catches still fire).
        # 409 and 412 stayed on the base class, so the refresh-and-retry
        # pattern the guides document (``except ConflictError``) never fired for
        # a disposition on a stale alert or an action another user's checkout
        # blocks; the caller got a generic error and the documented recovery was
        # unreachable. The conflict class is passed like every other family's.
        cls = _resolve_error_class(
            AlertOperationError,
            status,
            not_found=AlertNotFoundError,
            conflict=AlertConflictError,
        )
        raise cls(message, **attrs)
    # The error branch above always raises, so result is ResultT | None here.
    return cast("ResultT | None", result)


def ensure_search_success(
    result: ResultT | SandError2 | None,
    *,
    missing_is_none: bool = False,
) -> ResultT | None:
    """Normalize a generated SAND response into search-layer exceptions.

    Args:
        result: Generated client payload or error model.
        missing_is_none: When ``True``, a 404 response returns ``None`` instead
            of raising :class:`NotFoundError`.

    Returns:
        The successful payload, or ``None`` for tolerated missing resources.

    Raises:
        SearchOperationError: When the payload represents a SAND failure.
        InvalidSearchQueryError: When the SAND error is a 400 or 422. It is a
            ``SearchOperationError``.
    """
    if result is None:
        return None
    if _is_generated_error(result, "Error2"):
        attrs = _error_attrs(result)
        status = attrs["status_code"]
        if missing_is_none and status == 404:
            return None
        message = _message(result) or "Search operation failed"
        cls = _resolve_error_class(SearchOperationError, status, validation=InvalidSearchQueryError)
        raise cls(message, **attrs)
    # The error branch above always raises, so result is ResultT | None here.
    return cast("ResultT | None", result)


def ensure_workflows_success(
    result: ResultT | WorkflowsError2 | None,
    *,
    missing_is_none: bool = False,
) -> ResultT | None:
    """Normalize a generated Workflows response into workflow-layer exceptions.

    Args:
        result: Generated client payload or error model.
        missing_is_none: When ``True``, a 404 response returns ``None`` instead
            of raising :class:`NotFoundError`.

    Returns:
        The successful payload, or ``None`` for tolerated missing resources.

    Raises:
        WorkflowOperationError: When the payload represents a workflow failure.
        WorkflowNotFoundError: When the upstream service returned 404 and
            ``missing_is_none`` is ``False``.
    """
    if result is None:
        return None
    if _is_generated_error(result, "Error2"):
        attrs = _error_attrs(result)
        status = attrs["status_code"]
        if missing_is_none and status == 404:
            return None
        message = _message(result) or "Workflow operation failed"
        cls = _resolve_error_class(
            WorkflowOperationError,
            status,
            not_found=WorkflowNotFoundError,
            conflict=WorkflowStateError,
        )
        raise cls(message, **attrs)
    # The error branch above always raises, so result is ResultT | None here.
    return cast("ResultT | None", result)


__all__ = [
    # Base + cross-cutting markers
    "SVIError",
    "NotFoundError",
    "ConflictError",
    "ValidationError",
    "TransientError",
    "ResponseTooLargeError",
    "IncompleteListingError",
    # Transport
    "NetworkError",
    "ServiceUnreachableError",
    "TLSError",
    "is_tls_failure",
    "DeadlineExceededError",
    "MalformedResponseError",
    "ClientClosedError",
    "EventLoopChangedError",
    # Configuration / auth
    "SVIConfigurationError",
    "AuthConfigurationError",
    "AuthServiceUnavailableError",
    "AuthInputError",
    "InvalidBaseURLError",
    # Admin
    "AdminOperationError",
    "AdminNotFoundError",
    "AdminConflictError",
    "ConfigurationImportError",
    # Documents
    "DocumentOperationError",
    "DocumentNotFoundError",
    "DocumentConflictError",
    "InvalidDocumentReferenceError",
    "RelationshipAmbiguousError",
    "BulkOperationError",
    "BulkRequestError",
    # Alerts
    "AlertOperationError",
    "AlertNotFoundError",
    "DispositionPromptRequiredError",
    "AlertConflictError",
    "AlertCreationFailedError",
    "AlertNotCheckedOutError",
    # Search
    "SearchOperationError",
    "InvalidSearchQueryError",
    "InvalidSearchInputError",
    "SearchScopeError",
    # Workflows
    "WorkflowOperationError",
    "WorkflowNotFoundError",
    "WorkflowStateError",
    "WorkflowDocumentUpdateError",
    # Reference lists
    "ReferenceListError",
    "ReferenceListNotFoundError",
    "ReferenceListItemError",
    "ReferenceListValidationError",
    "ReferenceListConcurrentModificationError",
    # Insights
    "InsightInputError",
    "InsightsError",
    # Preview
    "PreviewIncompleteError",
    "PreviewMultiCallError",
    "PreviewNotCapturedError",
]

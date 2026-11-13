# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

from .types import Unset


"""Contains shared errors types that can be raised from API functions"""


class UnexpectedStatus(Exception):
    """Raised by api functions when the response status an undocumented status and Client.raise_on_unexpected_status is True"""

    def __init__(self, status_code: int, content: bytes):
        self.status_code = status_code
        self.content = content

        super().__init__(
            f"Unexpected status code: {status_code}\n\nResponse content:\n{content.decode(errors='ignore')}"
        )


class MalformedResponse(Exception):
    """Raised when a response body cannot be read as the shape the spec documents."""

    def __init__(
        self,
        status_code: int,
        content: bytes,
        reason: str = "",
        model_path: str = "",
        content_type: str = "",
        etag: str = "",
    ):
        self.status_code = status_code
        self.content = content
        self.reason = reason
        self.model_path = model_path
        # Only the media type and the entity tag, never the other headers: a
        # Set-Cookie must not ride on an exception that can be logged or pickled.
        self.content_type = content_type
        self.etag = etag

        super().__init__(f"Malformed response body for status code: {status_code}")

    def __reduce__(self) -> tuple[Any, ...]:
        return (
            type(self),
            (
                self.status_code,
                self.content,
                self.reason,
                self.model_path,
                self.content_type,
                self.etag,
            ),
        )


def _model_path(exc: BaseException) -> str:
    """Name the models being parsed when ``exc`` was raised, outermost first."""
    names: list[str] = []
    traceback = exc.__traceback__
    while traceback is not None:
        frame = traceback.tb_frame
        if frame.f_code.co_name == "from_dict":
            name = getattr(frame.f_locals.get("cls"), "__name__", None)
            if isinstance(name, str):
                names.append(name)
        traceback = traceback.tb_next
    return " > ".join(names)


def response_status(response: Any) -> Any:
    """Return the response status, tolerating codes outside the HTTPStatus enum.

    Proxies and CDNs answer with codes such as 499 or 520 that HTTPStatus does
    not know, and constructing the enum for them raises ValueError before any
    parsing happens.
    """
    try:
        return HTTPStatus(response.status_code)
    except ValueError:
        return response.status_code


def _with_status(parsed: Any, response: Any) -> Any:
    """Fill in the HTTP status when the error body left it out."""
    current = getattr(parsed, "http_status_code", None)
    if current is not None and not isinstance(current, Unset):
        return parsed
    if hasattr(parsed, "http_status_code"):
        parsed.http_status_code = response.status_code
        return parsed
    extra = getattr(parsed, "additional_properties", None)
    if isinstance(extra, dict):
        extra.setdefault("httpStatusCode", response.status_code)
    return parsed


def parse_error_model(model: Any, response: Any, parse: Any = None) -> Any:
    """Build a documented error model from a body that may not match it.

    Services answer with proxy HTML, an empty body, or an error object missing
    fields the spec marks required. Returning the documented model anyway keeps
    404-tolerant callers working and carries the real status up to the SDK.
    ``parse`` is the generated union parser for a status documented with
    several error models; it is tried first on an object body, and ``model``
    is the first member of that union, used when it fails.
    """
    try:
        payload = response.json()
    except ValueError:
        payload = None
    if isinstance(payload, dict):
        if parse is not None:
            try:
                return _with_status(parse(payload), response)
            except Exception:
                pass
        candidates = (
            payload,
            {"httpStatusCode": response.status_code, "version": 2, **payload},
        )
        for candidate in candidates:
            try:
                return _with_status(model.from_dict(candidate), response)
            except Exception:
                continue
    text = response.text.strip() if response.content else ""
    fallback: dict[str, Any] = {
        "httpStatusCode": response.status_code,
        "version": 2,
        "message": text[:512] or f"HTTP {response.status_code}",
    }
    if text:
        fallback["details"] = [text[:512]]
    try:
        return _with_status(model.from_dict(fallback), response)
    except Exception as exc:
        raise UnexpectedStatus(response.status_code, response.content) from exc


def checked_parse(parse: Any, *, client: Any, response: Any) -> Any:
    """Run a generated response parser without letting its failures escape raw.

    A body that cannot be read is a failure of the response contract, not a
    programming error in the caller: below 400 it becomes MalformedResponse,
    and at 400 or above it becomes the undocumented-status error the client is
    already configured to raise.
    """
    # The stand-in response of an SDK preview parses to nothing. Keyed on
    # a plain string so this module imports nothing from the handwritten package.
    if getattr(response, "extensions", {}).get("sasvi_preview_stub"):
        return None
    try:
        return parse(client=client, response=response)
    except (MalformedResponse, UnexpectedStatus):
        raise
    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as exc:
        if response.status_code >= 400:
            if getattr(client, "raise_on_unexpected_status", False):
                raise UnexpectedStatus(response.status_code, response.content) from exc
            return None
        # No reason here: the exception text can quote a body that holds a token.
        raise MalformedResponse(
            response.status_code,
            response.content,
            model_path=_model_path(exc),
            content_type=response.headers.get("Content-Type", ""),
            etag=response.headers.get("ETag", ""),
        ) from exc


__all__ = [
    "MalformedResponse",
    "UnexpectedStatus",
    "checked_parse",
    "parse_error_model",
    "response_status",
]

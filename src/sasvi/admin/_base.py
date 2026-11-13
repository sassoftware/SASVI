# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Shared base classes, helpers, and constants for the admin service layer.

The common ``_AdminServiceBase`` / ``_AlertAdminRecord`` couplers, the
configuration-bundle component constants, and the small binary/JSON/path
helpers that the per-domain admin modules build on.
"""

from __future__ import annotations

import contextlib
import functools
import inspect
import io
import json
import logging
import types
import typing
from collections.abc import Awaitable, Callable, Generator, Mapping, Sequence
from dataclasses import fields as dataclass_fields
from dataclasses import replace as dataclass_replace
from datetime import datetime, timezone
from os import PathLike
from pathlib import Path
from typing import Any, BinaryIO, ClassVar, ParamSpec, TypeVar, cast

# The admin error scope is defined below this package, because the
# relationship-type reader the documents layer uses needs it too.
from .._admin_scope import admin_scoped
from .._fsutil import write_private_bytes
from .._service_utils import Page, filtered_kwargs
from .._typing import JsonObject
from ..errors import (
    AdminConflictError,
    AdminOperationError,
    ensure_admin_success,
)
from ..handles import RawBackedHandle, raw_to_python

logger = logging.getLogger(__name__)

OperationP = ParamSpec("OperationP")
ResultT = TypeVar("ResultT")
ValueT = TypeVar("ValueT")
UnsetT = TypeVar("UnsetT")


def _given(value: ValueT | None, unset: UnsetT) -> ValueT | UnsetT:
    """Return ``value``, or the service's ``UNSET`` sentinel when it is ``None``.

    Each generated service has its own ``Unset`` class, so the caller passes the
    sentinel of the facade it calls and the result type-checks against that
    facade's ``<type> | Unset`` parameters.

    Args:
        value: The caller's optional argument.
        unset: ``UNSET`` from the service's generated ``types`` module.

    Returns:
        ``value`` when given, else ``unset``.
    """
    return value if value is not None else unset


def _given_header(value: str | None, unset: object) -> Any:
    """Return a header override as the facade's enum-typed parameter accepts it.

    The generated ``accept_item`` parameters are typed as a per-operation enum,
    but the wire value is ``str(value)`` and the public methods take any
    ``str``. Converting to the enum would reject a media type the spec does not
    list, so the value passes through and only this one argument is untyped.

    Args:
        value: The caller's optional header value.
        unset: ``UNSET`` from the service's generated ``types`` module.

    Returns:
        ``value`` when given, else ``unset``.
    """
    return value if value is not None else unset


def _sand_if_match(etag: str | None) -> int:
    """Return an ETag as the ``int`` the SAND facade types ``if_match`` as.

    The SAND spec declares ``If-Match`` on ``updateType`` and ``updateShape``
    as an integer, but an ETag is an opaque string. The generated request
    builder sends ``str(if_match)``, so the ETag reaches the header unchanged;
    parsing it as an integer would reject a quoted or weak ETag. Callers
    refuse a missing ETag before they get here.

    Args:
        etag: The ETag the caller read or passed.

    Returns:
        The same value, typed for the facade.
    """
    return cast(int, etag)


@functools.cache
def _body_models_of(function: Callable[..., Any]) -> tuple[type[Any], ...]:
    """Return the generated model classes a facade function's ``body`` accepts."""
    try:
        parameter = inspect.signature(function, eval_str=True).parameters.get("body")
    except (NameError, TypeError, ValueError):
        return ()
    if parameter is None:
        return ()
    annotation = parameter.annotation
    if typing.get_origin(annotation) in (typing.Union, types.UnionType):
        candidates = typing.get_args(annotation)
    else:
        candidates = (annotation,)
    return tuple(
        candidate
        for candidate in candidates
        if isinstance(candidate, type) and callable(getattr(candidate, "from_dict", None))
    )


def _body_models(operation: Callable[..., Any]) -> tuple[type[Any], ...]:
    """Return the model classes the generated operation behind ``operation`` accepts."""
    target = inspect.unwrap(operation)
    return _body_models_of(getattr(target, "__func__", target))


@functools.cache
def _body_file_type_of(function: Callable[..., Any]) -> type[Any] | None:
    """Return the generated ``File`` class a facade function's ``body`` accepts, if any."""
    try:
        parameter = inspect.signature(function, eval_str=True).parameters.get("body")
    except (NameError, TypeError, ValueError):
        return None
    if parameter is None:
        return None
    annotation = parameter.annotation
    if typing.get_origin(annotation) in (typing.Union, types.UnionType):
        candidates = typing.get_args(annotation)
    else:
        candidates = (annotation,)
    for candidate in candidates:
        if (
            isinstance(candidate, type)
            and candidate.__name__ == "File"
            and callable(getattr(candidate, "to_tuple", None))
        ):
            return candidate
    return None


def _wire_file_body(file_type: type[Any], body: Any) -> Any:
    """Build the generated ``File`` an upload operation sends from what the caller gave.

    Args:
        file_type: The generated ``File`` class of the service.
        body: The caller's body: the ``File`` itself, ZIP bytes, an open
            binary file, or a package exposing ``raw_bytes()``.

    Returns:
        A ``File`` whose payload streams the bytes.

    Raises:
        AdminOperationError: When ``body`` is a mapping or anything else the
            operation cannot send. Nothing has been sent.
    """
    # The docstring invited `body={...}` or `body=zip_bytes`, and the body
    # converter passed both through because the generated `File` has no
    # `from_dict`. The request builder then did `body.payload` and raised a
    # bare AttributeError before anything was sent.
    if isinstance(body, file_type):
        return body
    if isinstance(body, bytes | bytearray | memoryview):
        return file_type(payload=io.BytesIO(bytes(body)))
    raw_bytes = getattr(body, "raw_bytes", None)
    if callable(raw_bytes) and not isinstance(body, Mapping):
        return file_type(payload=io.BytesIO(bytes(raw_bytes())))
    if isinstance(body, Mapping):
        raise AdminOperationError(
            "body= takes ZIP bytes, an open binary file or an AlertsConfigurationPackage, "
            "not a mapping. Nothing was sent.",
            remediation="Pass the package ZIP as bytes, or export_package()'s result.",
        )
    if callable(getattr(body, "read", None)):
        return file_type(payload=body)
    raise AdminOperationError(
        f"body= must be ZIP bytes, an open binary file or an AlertsConfigurationPackage, "
        f"not {type(body).__name__}. Nothing was sent.",
        remediation="Pass the package ZIP as bytes, or export_package()'s result.",
    )


def _wire_body(operation: Callable[..., Any], body: Any) -> Any:
    """Convert a raw mapping body into the generated model ``operation`` sends.

    The generated request builders serialize a body only when it is an instance
    of the documented model, and silently send nothing for anything else. A
    mapping therefore left as a bodyless POST or PUT, or raised a bare
    ``AttributeError`` from ``body.to_dict()``. Bodies of the documented model
    pass through, as do bodies of operations that take no model (files, JSON
    Patch lists).

    Args:
        operation: The bound facade operation about to be called.
        body: The caller's body.

    Returns:
        The body to hand to the generated operation.

    Raises:
        AdminOperationError: When the body is neither the model nor a mapping,
            the mapping matches more than one model, or the model rejects it.
            Nothing has been sent.
    """
    # A raw-mapping body, the documented escape hatch, reached the wire as
    # an empty request on about twenty admin creates and updates, or raised an
    # untyped AttributeError before sending.
    models = _body_models(operation)
    if not models:
        target = inspect.unwrap(operation)
        file_type = _body_file_type_of(getattr(target, "__func__", target))
        if file_type is not None:
            return _wire_file_body(file_type, body)
        return body
    if isinstance(body, models):
        return body
    if not isinstance(body, Mapping):
        names = " or ".join(m.__name__ for m in models)
        raise AdminOperationError(
            f"body= must be a {names} or a mapping, not {type(body).__name__}. Nothing was sent.",
            remediation="Pass the generated model, a mapping with its wire keys, or spec=.",
        )
    model = models[0]
    if len(models) > 1:
        collections = [m for m in models if m.__name__.endswith("CollectionRep")]
        singles = [m for m in models if m not in collections]
        if len(collections) != 1 or len(singles) != 1:
            names = ", ".join(m.__name__ for m in models)
            raise AdminOperationError(
                f"A raw mapping body is ambiguous here: it could be any of {names}. "
                "Nothing was sent.",
                remediation="Pass the generated model you mean as body= instead of a mapping.",
            )
        model = collections[0] if "items" in body else singles[0]
    try:
        return model.from_dict(dict(body))
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise AdminOperationError(
            f"The raw body is not a valid {model.__name__}: {exc}. Nothing was sent.",
            remediation=f"Use the wire (camelCase) keys of {model.__name__}, or pass spec=.",
        ) from exc


@functools.cache
def _required_keywords_of(function: Callable[..., Any]) -> frozenset[str]:
    """Return the keywords a facade function requires, ``body`` and ``self`` aside."""
    try:
        parameters = inspect.signature(function).parameters
    except (TypeError, ValueError):
        return frozenset()
    return frozenset(
        name
        for name, parameter in parameters.items()
        if name not in {"self", "body"} and parameter.default is inspect.Parameter.empty
    )


def _required_path_id(name: str, value: Any) -> None:
    """Refuse an empty value for a keyword that names a record in the request path.

    Args:
        name: The keyword, e.g. ``"queue_id"``.
        value: The caller's value.

    Raises:
        AdminOperationError: When ``value`` is ``None`` or an empty string.
            Nothing has been sent.
    """
    # A path id that came back `None` or `""` from a listing, or from a
    # blank CLI argument, was formatted into the path as nothing. `GET
    # /queues/` is the collection route, so `get(queue_id="")` bound the whole
    # collection as one record, and `delete(queue_id="")` sent a DELETE to the
    # collection. Only the empty case changes the route: httpx2 percent-encodes
    # every other value.
    if value is None or (isinstance(value, str) and value == ""):
        raise AdminOperationError(
            f"{name} must not be empty; nothing was sent",
            remediation=f"Pass the record's {name}.",
        )


def _wire_kwargs(operation: Callable[..., Any], kwargs: Mapping[str, Any]) -> dict[str, object]:
    """Drop ``UNSET`` keywords and convert a raw mapping ``body`` for ``operation``.

    Args:
        operation: The bound facade operation about to be called.
        kwargs: The keywords for the call.

    Returns:
        The keywords to pass to ``operation``.

    Raises:
        AdminOperationError: When a mapping body cannot be converted, or a
            keyword the operation requires (a path id) is empty.
    """
    wired = filtered_kwargs(**kwargs)
    target = inspect.unwrap(operation)
    for name in _required_keywords_of(getattr(target, "__func__", target)):
        if name in wired:
            _required_path_id(name, wired[name])
    if "body" in wired:
        wired["body"] = _wire_body(operation, wired["body"])
        if inspect.iscoroutinefunction(target):
            wired["body"] = _async_file_body(wired["body"])
    return wired


def _async_file_body(body: Any) -> Any:
    """Return a generated ``File`` body whose payload an async request can send.

    The generated request builders pass ``File.payload`` to httpx2 as the
    request content. ``AsyncClient`` refuses a synchronous stream there
    ("Attempted to send an sync request with an AsyncClient instance"), so the
    async twin of an upload reads the stream into bytes first. Any other body
    is returned unchanged.

    Args:
        body: The body about to be sent.

    Returns:
        ``body``, or a copy of the ``File`` with its payload read into bytes.
    """
    payload = getattr(body, "payload", None)
    read = getattr(payload, "read", None)
    if not callable(read) or not hasattr(body, "file_name"):
        return body
    return type(body)(
        payload=cast(Any, bytes(read())),
        file_name=body.file_name,
        mime_type=getattr(body, "mime_type", None),
    )


def _resolve_body(*, spec: Any, body: Any, noun: str) -> Any:
    """Pick the wire payload from a typed ``spec`` or a raw ``body``.

    Exactly one of the two must be given. A typed input is serialized through
    its ``to_payload()``; a raw body is passed through untouched (the
    documented escape hatch).

    Args:
        spec: Typed input dataclass exposing ``to_payload()``, or ``None``.
        body: Raw mapping or generated model, or ``None``.
        noun: Human-readable name of the object, used in error messages.

    Returns:
        The payload to send.

    Raises:
        AdminOperationError: When both or neither of ``spec`` and ``body`` are
            given.
    """
    if spec is not None and body is not None:
        raise AdminOperationError(
            f"Pass either a typed {noun} spec or a raw body, not both",
            remediation=(
                f"Drop body= to use the typed {noun} input, or drop spec= to send body= as is."
            ),
        )
    if spec is None and body is None:
        raise AdminOperationError(
            f"A {noun} payload is required",
            remediation=f"Pass spec=<{noun} input> or body=<raw payload>.",
        )
    if spec is not None:
        to_payload = getattr(spec, "to_payload", None)
        if to_payload is None:
            raise AdminOperationError(
                f"spec must be a typed {noun} input with to_payload(); got {type(spec).__name__}",
                remediation="Pass the matching <Noun>Input dataclass, or send body= instead.",
            )
        return to_payload()
    return body


def _fill_path_id(spec: Any, *, field: str, value: str) -> Any:
    """Copy the path id into ``spec.<field>`` when the spec leaves it empty.

    Args:
        spec: A frozen ``<Noun>Input`` dataclass, or ``None``.
        field: The id field name on the input, e.g. ``"queue_id"``.
        value: The id from the request path.

    Returns:
        ``spec`` with the id filled in, or ``None`` when ``spec`` is ``None``.

    Raises:
        AdminOperationError: When the spec already carries a different id.
    """
    if spec is None:
        return None
    current = getattr(spec, field)
    if current is None:
        return dataclass_replace(spec, **{field: value})
    if current != value:
        raise AdminOperationError(
            f"spec.{field} {current!r} does not match the path id {value!r}",
            remediation=f"Drop {field} from the spec; update() fills it in.",
        )
    return spec


def _require_payload(payload: Any, *, action: str) -> Any:
    """Return ``payload`` or raise when the server answered with no body.

    Args:
        payload: The generated response payload, possibly ``None``.
        action: Human-readable description of the call, used in the error.

    Returns:
        ``payload`` unchanged when it is not ``None``.

    Raises:
        AdminOperationError: When ``payload`` is ``None``.
    """
    if payload is None:
        raise AdminOperationError(f"{action} returned no payload")
    return payload


def _iso(value: datetime | str) -> str:
    """Render a timestamp the way the VI services expect (UTC, ``Z`` suffix).

    Strings pass through untouched so callers can hand over a server-formatted
    value verbatim.

    Args:
        value: An aware ``datetime`` or a pre-formatted ISO-8601 string.

    Returns:
        The ISO-8601 text, normalized to UTC with a ``Z`` suffix for datetimes.

    Raises:
        AdminOperationError: When ``value`` is a naive ``datetime``; without an
            offset the server would read it in its own zone.
    """
    if isinstance(value, str):
        return value
    if value.tzinfo is None or value.utcoffset() is None:
        raise AdminOperationError(
            "Timestamps must carry a UTC offset; got a naive datetime",
            remediation="Pass an aware datetime, e.g. datetime.now(timezone.utc).",
        )
    utc = value.astimezone(timezone.utc)
    text = utc.strftime("%Y-%m-%dT%H:%M:%S")
    if utc.microsecond:
        # Millisecond precision, matching the examples the services publish.
        text += f".{utc.microsecond // 1000:03d}"
    return text + "Z"


def _camel(name: str) -> str:
    """Return a snake_case name in the camelCase spelling the services use.

    Args:
        name: snake_case attribute name.

    Returns:
        The camelCase wire key.
    """
    head, *rest = name.split("_")
    return head + "".join(part.capitalize() for part in rest)


def _converted(value: Any, *, serializer: str) -> Any:
    """Convert a value for the wire or for a snapshot, recursively.

    This was two functions differing in one word -- ``raw_dict`` for the
    wire, ``to_dict`` for a snapshot -- and every other line identical, down to
    the ``datetime`` handling and the string/bytes exclusion. Two copies of a
    recursive conversion is two chances to fix a nesting bug once.

    Args:
        value: Value to convert.
        serializer: Method name a handle exposes for this direction, either
            ``"raw_dict"`` or ``"to_dict"``.

    Returns:
        The converted value, with mappings and sequences walked through.
    """
    if isinstance(value, datetime):
        return _iso(value)
    convert = getattr(value, serializer, None)
    if convert is not None and not isinstance(value, Mapping):
        return convert()
    if isinstance(value, Mapping):
        return {str(key): _converted(item, serializer=serializer) for key, item in value.items()}
    if isinstance(value, Sequence) and not isinstance(value, str | bytes):
        return [_converted(item, serializer=serializer) for item in value]
    return value


def _wire_value(value: Any) -> Any:
    """Convert a value into the shape the service expects on the wire.

    Args:
        value: Value to convert.

    Returns:
        The wire representation.
    """
    return _converted(value, serializer="raw_dict")


def _snapshot_value(value: Any) -> Any:
    """Convert a value into a plain JSON-serializable snapshot.

    Args:
        value: Value to convert.

    Returns:
        The snapshot representation.
    """
    return _converted(value, serializer="to_dict")


class _TypedInput:
    """Shared behaviour for the ``<Noun>Input`` dataclasses of the alert config plane.

    Subclasses are frozen dataclasses whose field names are the snake_case
    spellings of the generated ``<Noun>Rep`` attributes. ``to_payload()`` builds
    the generated model through ``Rep.from_dict`` so nested mappings are parsed
    into the right sub-models; ``from_record`` reads a bound record back into
    the input so callers can ``dataclasses.replace`` a field and resend.
    """

    _rep_class: ClassVar[type[Any]]
    _wire_keys: ClassVar[Mapping[str, str]] = {}

    @classmethod
    def _wire_key(cls, name: str) -> str:
        return cls._wire_keys.get(name, _camel(name))

    def _wire(self) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        for field in dataclass_fields(cast(Any, self)):
            value = getattr(self, field.name)
            if value is None:
                continue
            payload[self._wire_key(field.name)] = _wire_value(value)
        return payload

    @classmethod
    def _from_wire_value(cls, name: str, value: Any) -> Any:
        return raw_to_python(value)

    def to_dict(self) -> JsonObject:
        """Return a constructor-shaped snapshot of the input."""
        return {
            field.name: _snapshot_value(getattr(self, field.name))
            for field in dataclass_fields(cast(Any, self))
        }

    def to_payload(self) -> Any:
        """Return the generated representation model for the wire.

        Only fields that are not ``None`` are set; everything else stays
        ``UNSET`` so the server applies its defaults.
        """
        # Subclasses are slots=True dataclasses. Before Python 3.14 a
        # zero-argument super() in their overrides raised TypeError, so they call
        # _TypedInput.to_payload(self) explicitly. tests/test_slots_super_hygiene.py
        # fails on the pattern.
        return self._rep_class.from_dict(self._wire())

    def raw_dict(self) -> JsonObject:
        """Return the wire payload as plain JSON-serializable data."""
        return cast(JsonObject, raw_to_python(self.to_payload().to_dict()))

    @classmethod
    def from_record(cls, record: Any) -> Any:
        """Build an input from a bound record (or generated model or mapping).

        Audit fields and ``links`` are dropped because the input has no field
        for them.

        Args:
            record: A curated record, a generated ``<Noun>Rep``, or a mapping
                with camelCase or snake_case keys.

        Returns:
            A new input carrying every field the record supplied.

        Raises:
            AdminOperationError: When ``record`` does not convert to a mapping.
        """
        raw = raw_to_python(getattr(record, "raw", record))
        if not isinstance(raw, Mapping):
            raise AdminOperationError(
                f"Cannot build {cls.__name__} from {type(record).__name__}: not a mapping"
            )
        values: dict[str, Any] = {}
        for field in dataclass_fields(cast(Any, cls)):
            wire_key = cls._wire_key(field.name)
            value = raw.get(wire_key, raw.get(field.name))
            if value is None:
                continue
            values[field.name] = cls._from_wire_value(field.name, value)
        try:
            return cls(**values)
        except TypeError as exc:
            raise AdminOperationError(
                f"Cannot build {cls.__name__} from the record: {exc}",
                remediation="The record lacks a field the input requires; pass it explicitly.",
            ) from exc


CONFIGURATION_BUNDLE_FORMAT = "sasvi.config-bundle"


CONFIGURATION_BUNDLE_FORMAT_VERSION = 1


SAND_COMPONENT = "sand"


ALERTS_COMPONENT = "alerts"


CONFIGURATION_COMPONENTS = frozenset({SAND_COMPONENT, ALERTS_COMPONENT})


SAND_CONFIG_MEDIA_TYPE = "application/vnd.sas.sand.config+json"


ALERTS_CONFIG_MEDIA_TYPE = "application/zip"


def _normalize_configuration_include(include: Sequence[str] | None) -> tuple[str, ...]:
    if include is None:
        return ()
    normalized = tuple(dict.fromkeys(item.strip().lower() for item in include if item.strip()))
    unknown = [item for item in normalized if item not in CONFIGURATION_COMPONENTS]
    if unknown:
        raise AdminOperationError(
            "Unknown configuration component(s): "
            + ", ".join(repr(item) for item in unknown)
            + ". Expected 'sand' and/or 'alerts'."
        )
    if not normalized:
        raise AdminOperationError("At least one configuration component must be selected")
    return normalized


def _write_path(path: str | PathLike[str], data: bytes, *, overwrite: bool) -> None:
    # This used Path.write_bytes(), which inherits the process umask (a
    # tenant configuration export landed 0644 under the common 022), follows a
    # symlink planted at the destination, and leaves an existing file's
    # permissive mode alone. The exists() check was also separate from the
    # write, so "refuse to overwrite" lost a race. The shared writer makes all
    # four the file descriptor's problem instead.
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        write_private_bytes(target, data, overwrite=overwrite)
    except FileExistsError as exc:
        raise FileExistsError(
            f"{target} already exists; pass overwrite=True to replace it"
        ) from exc


def _read_binary_source(
    source: str | PathLike[str] | bytes | BinaryIO,
    *,
    max_bytes: int | None = None,
    label: str = "Archive",
) -> bytes:
    # The expansion limit bounded how far a bundle's *entries* expand, but the
    # compressed source was still slurped whole and measured afterwards, so a
    # 20 GiB path or file object exhausted memory before the limit could reject
    # it. Check the size first where the filesystem can tell us, and read one
    # byte past the cap where it cannot.
    if max_bytes is None:
        return _read_binary_source_unbounded(source)
    if isinstance(source, bytes):
        if len(source) > max_bytes:
            raise AdminOperationError(
                f"{label} is {len(source)} bytes, above the {max_bytes}-byte limit; "
                "refusing to load it"
            )
        return source
    if isinstance(source, str | PathLike):
        path = Path(source)
        size = path.stat().st_size
        if size > max_bytes:
            raise AdminOperationError(
                f"{label} is {size} bytes, above the {max_bytes}-byte limit; refusing to load it"
            )
        # The stat is advisory -- the file can grow between the check and the
        # read -- so the read is bounded too, and the length decides.
        # The comment said so, but path.read_bytes() read everything. A
        # FIFO or /dev/stdin reports size 0, so the stat passed and the whole
        # stream was buffered before the limit applied.
        with path.open("rb") as handle:
            data = _coerce_bytes(handle.read(max_bytes + 1))
    else:
        data = _coerce_bytes(source.read(max_bytes + 1))
    if len(data) > max_bytes:
        raise AdminOperationError(
            f"{label} is larger than the {max_bytes}-byte limit; refusing to load it"
        )
    return data


def _coerce_bytes(data: bytes | str) -> bytes:
    """Return ``data`` as bytes, encoding text as UTF-8.

    Args:
        data: Value read from a binary or text source.

    Returns:
        The value as bytes.
    """
    return data.encode() if isinstance(data, str) else bytes(data)


def _read_binary_source_unbounded(source: str | PathLike[str] | bytes | BinaryIO) -> bytes:
    """Read a whole binary source with no size limit.

    Args:
        source: Path, raw bytes, or binary file object.

    Returns:
        The source's bytes.
    """
    if isinstance(source, bytes):
        return source
    if isinstance(source, str | PathLike):
        return Path(source).read_bytes()
    return _coerce_bytes(source.read())


def _json_bytes(payload: Mapping[str, Any]) -> bytes:
    return json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")


def _plain_mapping(payload: Any) -> dict[str, Any]:
    if isinstance(payload, Mapping):
        return dict(cast(Mapping[str, Any], raw_to_python(payload)))
    if hasattr(payload, "to_dict"):
        converted = raw_to_python(payload)
        if isinstance(converted, Mapping):
            return dict(cast(Mapping[str, Any], converted))
    raise AdminOperationError("Expected a dictionary-like configuration payload")


class _AlertAdminRecord(RawBackedHandle):
    _etag: str | None = None

    def __init__(self, raw: Any) -> None:
        object.__setattr__(self, "_raw", raw)

    @property
    def etag(self) -> str | None:
        """The ``ETag`` the server sent with this record, when ``get`` read it.

        Pass it as ``if_match=`` to ``update`` so an edit made by someone else
        since this read fails with ``AdminConflictError``. ``None`` for records
        that came from a listing, a create or an update.
        """
        return self._etag


RecordT = TypeVar("RecordT", bound=RawBackedHandle)


def _response_etag(response: Any) -> str | None:
    """Return the ``ETag`` header of a generated detailed response.

    Args:
        response: A generated ``Response``, or ``None``.

    Returns:
        The header value, or ``None`` when the server sent none.
    """
    headers = getattr(response, "headers", None)
    if headers is None:
        return None
    etag = headers.get("ETag")
    return etag if isinstance(etag, str) and etag else None


def _bind_with_etag(response: Any, binder: Callable[[Any], RecordT]) -> RecordT | None:
    """Bind the payload of a detailed GET and keep the ``ETag`` it came with.

    ``get`` called the plain operation, which returns the parsed body
    and drops the headers, so a caller had no ``ETag`` to guard the write that
    follows a read.

    Args:
        response: The generated ``Response`` of a ``*_detailed`` GET.
        binder: Record class applied to the parsed payload.

    Returns:
        The bound record with ``etag`` set, or ``None`` on a 404.

    Raises:
        AdminOperationError: When the payload is a failed admin operation.
    """
    parsed = ensure_admin_success(getattr(response, "parsed", None), missing_is_none=True)
    if parsed is None:
        return None
    record = binder(parsed)
    object.__setattr__(record, "_etag", _response_etag(response))
    return record


def _checked_if_match(source: Any, *, label: str) -> str | None:
    """Return the ``ETag`` of a pre-update read, warning when there is none.

    Args:
        source: The generated ``Response`` of a ``*_detailed`` GET, or a record
            ``get`` bound from one.
        label: Names the record in the log line, e.g. ``"queue 'q1'"``.

    Returns:
        The ``ETag``, or ``None`` when the update goes out unguarded.
    """
    if isinstance(source, RawBackedHandle):
        etag = cast("str | None", getattr(source, "etag", None))
    else:
        etag = _response_etag(source)
    if etag is None and getattr(source, "status_code", None) != 404:
        # A 404 is left to the PUT, whose error names the missing record.
        logger.warning("%s: server returned no ETag; update is unguarded", label)
    return etag


def _same_etag(left: str, right: str) -> bool:
    """Whether two ETags name one version, ignoring the weak-validator prefix."""
    return left.removeprefix("W/") == right.removeprefix("W/")


def _verified_if_match(if_match: str, observed: Any, *, label: str) -> str:
    """Refuse a caller's ETag that is no longer the record's, before any write.

    Args:
        if_match: The ETag the caller read the record at.
        observed: A ``*_detailed`` GET response, or a record bound from one,
            read just before the update.
        label: Names the record in the error and the log line.

    Returns:
        ``if_match``, to send with the update.

    Raises:
        AdminConflictError: When the record's current ETag differs.
    """
    # The alert service sends an ETag and then accepts a PUT whose
    # If-Match names an older one (live-verified 2026-09-18), so the header
    # alone let two admins overwrite each other. The comparison happens here.
    # It is not atomic: an edit landing between this read and the PUT is still
    # lost. It closes the common case, a record read minutes ago.
    if isinstance(observed, RawBackedHandle):
        current = cast("str | None", getattr(observed, "etag", None))
    else:
        current = _response_etag(observed)
    if current is None:
        if getattr(observed, "status_code", None) != 404:
            logger.warning(
                "%s: server returned no ETag, so the caller's If-Match cannot be checked "
                "before the update; sending it as given",
                label,
            )
        return if_match
    if not _same_etag(current, if_match):
        raise AdminConflictError(
            f"{label} changed since it was read: its ETag is now {current}, and the update "
            f"was prepared against {if_match}. Nothing was written.",
            remediation="Read the record again, re-apply the change, and update with its new etag.",
        )
    return if_match


def _forced_update(label: str) -> None:
    """Log that ``force=True`` sends an update with no precondition.

    Args:
        label: Names the record in the log line.
    """
    logger.warning(
        "%s: force=True sends the update without If-Match; "
        "an edit made since the last read is overwritten",
        label,
    )


@contextlib.contextmanager
def _update_conflicts(label: str) -> Generator[None, None, None]:
    """Report a 409 or 412 from a guarded update as ``AdminConflictError``.

    Args:
        label: Names the record in the message.

    Yields:
        Nothing; the update runs inside the block.

    Raises:
        AdminConflictError: When the update answers 409 or 412.
    """
    try:
        yield
    except AdminOperationError as exc:
        # Branch on the status, not on message text.
        if isinstance(exc, AdminConflictError) or exc.status_code in {409, 412}:
            raise AdminConflictError(
                f"{label} changed on the server since it was read: "
                "fetch it again, reapply the edit and retry.",
                status_code=exc.status_code,
                error_code=exc.error_code,
                details=exc.details,
                raw=exc.raw,
            ) from exc
        raise


PageRowT = TypeVar("PageRowT")


def _first_page(
    page: Page[PageRowT],
    *,
    label: str,
    start: int | None,
    limit: int | None,
    reader: str = "list_all()",
) -> list[PageRowT]:
    """Return one page's rows, warning when the caller got fewer than exist.

    Args:
        page: The page a ``list()`` call read.
        label: Noun for the collection, used in the message.
        start: The ``start`` the caller passed, or ``None``.
        limit: The ``limit`` the caller passed, or ``None``.
        reader: The method that reads the whole collection.

    Returns:
        The rows of ``page``.
    """
    # `list()` sent no limit, so the server applied its own default page
    # (10 rows, 20 for search types) and the caller got a short list that looked
    # complete. A caller who passed `start` or `limit` chose the window, and a
    # server that sent no count gives nothing to compare against.
    if start is None and limit is None and page.total is not None and page.total > page.raw_length:
        logger.warning(
            "%s: returned %s of %s; use %s to read them all",
            label,
            page.raw_length,
            page.total,
            reader,
        )
    return page.items


class _AdminServiceBase:
    def __init__(self, *, api: Any) -> None:
        self._api = admin_scoped(api)

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}()"

    # Admin services used to reach the facade by string through
    # `getattr`, so a wrong keyword, a missing required argument or a renamed
    # operation passed mypy and failed on a tenant. `_invoke` takes the bound
    # facade method itself, and its `ParamSpec` makes mypy check the keywords
    # against that method's signature. It drops `UNSET` keywords, so an omitted
    # `start` or `limit` falls back to the facade's own default. Every service
    # annotates `_api: <Facade>API`, which is what types the bound method;
    # `tests/test_admin_operation_names.py` fails on a service that does not.
    def _invoke(
        self,
        operation: Callable[OperationP, ResultT],
        *args: OperationP.args,
        **kwargs: OperationP.kwargs,
    ) -> ResultT | None:
        """Call a bound facade operation, raising admin errors on failure.

        Args:
            operation: Bound generated operation, e.g. ``self._api.get_queue``.
            *args: Unused; generated operations are keyword-only.
            **kwargs: The operation's keywords. ``UNSET`` values are dropped.

        Returns:
            The successful payload.
        """
        return ensure_admin_success(operation(*args, **_wire_kwargs(operation, kwargs)))  # type: ignore[arg-type]

    def _invoke_or_none(
        self,
        operation: Callable[OperationP, ResultT],
        *args: OperationP.args,
        **kwargs: OperationP.kwargs,
    ) -> ResultT | None:
        """Call a bound facade operation, returning ``None`` on a 404.

        Args:
            operation: Bound generated operation.
            *args: Unused; generated operations are keyword-only.
            **kwargs: The operation's keywords. ``UNSET`` values are dropped.

        Returns:
            The successful payload, or ``None`` when the resource is missing.
        """
        return ensure_admin_success(
            operation(*args, **_wire_kwargs(operation, kwargs)),  # type: ignore[arg-type]
            missing_is_none=True,
        )

    async def _invoke_async(
        self,
        operation: Callable[OperationP, Awaitable[ResultT]],
        *args: OperationP.args,
        **kwargs: OperationP.kwargs,
    ) -> ResultT | None:
        """Async variant of :meth:`_invoke`, over the generated ``_async`` twin.

        Args:
            operation: Bound generated coroutine, e.g. ``self._api.get_queue_async``.
            *args: Unused; generated operations are keyword-only.
            **kwargs: The operation's keywords. ``UNSET`` values are dropped.

        Returns:
            The successful payload.
        """
        return ensure_admin_success(await operation(*args, **_wire_kwargs(operation, kwargs)))  # type: ignore[arg-type]

    async def _invoke_or_none_async(
        self,
        operation: Callable[OperationP, Awaitable[ResultT]],
        *args: OperationP.args,
        **kwargs: OperationP.kwargs,
    ) -> ResultT | None:
        """Async variant of :meth:`_invoke_or_none`.

        Args:
            operation: Bound generated coroutine.
            *args: Unused; generated operations are keyword-only.
            **kwargs: The operation's keywords. ``UNSET`` values are dropped.

        Returns:
            The successful payload, or ``None`` when the resource is missing.
        """
        return ensure_admin_success(
            await operation(*args, **_wire_kwargs(operation, kwargs)),  # type: ignore[arg-type]
            missing_is_none=True,
        )

    # An alert-plane `update` was a blind full-replace PUT, so two admins
    # (or two MCP agents) editing one record overwrote each other silently. The
    # update now sends the caller's ETag, or reads one just before the PUT.
    def _guarded_if_match(
        self,
        label: str,
        *,
        if_match: str | None,
        force: bool,
        fetch: Callable[[], Any],
        current: RawBackedHandle | None = None,
    ) -> str | None:
        """Pick the ``If-Match`` value an update sends.

        Args:
            label: Names the record in log lines, e.g. ``"queue 'q1'"``.
            if_match: The caller's ETag, or ``None``.
            force: When ``True`` no precondition is sent and a WARNING is logged.
            fetch: Runs the ``*_detailed`` GET that supplies an ETag when the
                caller gave none.
            current: A record this update already read with ``get``. Its
                ``etag`` is used and ``fetch`` is not called.

        Returns:
            The ETag to send, or ``None`` for an unguarded update.
        """
        if force:
            _forced_update(label)
            return None
        if if_match is not None:
            observed = current if current is not None else fetch()
            return _verified_if_match(if_match, observed, label=label)
        if current is not None:
            return _checked_if_match(current, label=label)
        return _checked_if_match(fetch(), label=label)

    async def _guarded_if_match_async(
        self,
        label: str,
        *,
        if_match: str | None,
        force: bool,
        fetch: Callable[[], Awaitable[Any]],
        current: RawBackedHandle | None = None,
    ) -> str | None:
        """Async variant of :meth:`_guarded_if_match`.

        Args:
            label: Names the record in log lines.
            if_match: The caller's ETag, or ``None``.
            force: When ``True`` no precondition is sent and a WARNING is logged.
            fetch: Awaits the ``*_detailed`` GET that supplies an ETag.
            current: A record this update already read with ``get_async``.

        Returns:
            The ETag to send, or ``None`` for an unguarded update.
        """
        if force:
            _forced_update(label)
            return None
        if if_match is not None:
            observed = current if current is not None else await fetch()
            return _verified_if_match(if_match, observed, label=label)
        if current is not None:
            return _checked_if_match(current, label=label)
        return _checked_if_match(await fetch(), label=label)

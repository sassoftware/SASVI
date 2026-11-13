# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Public handle base class for raw-payload wrappers.

Every result object that wraps a generated openapi model extends
:class:`RawBackedHandle`. That covers ``Document``, ``Alert``,
``WorkspaceHandle``, ``InsightHandle`` and the rest. The base class provides:

- a stable ``.raw`` accessor for the underlying generated model or mapping
- ``.raw_dict()`` to deep-convert the payload into plain Python data (useful
  for logging or round-tripping through ``json.dumps``)

Most users never construct handles directly; they receive them from a service
method like ``client.documents.get(...)`` or ``client.search.run().items``.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from typing import Any, TypeVar, cast, overload

from ._typing import PythonValue

DefaultT = TypeVar("DefaultT")
T = TypeVar("T")


def _is_unset(value: Any) -> bool:
    return bool(value.__class__.__name__ == "Unset")


def unset_to_none(value: T | Any) -> T | None:
    """Return ``None`` when ``value`` is an openapi-generated ``Unset`` sentinel.

    Used by handwritten result wrappers (``Vertex``, ``Edge``,
    ``CommentRecord``, …) to translate the generated ``X | Unset`` field
    types into the cleaner ``X | None`` shape that Pylance/Pyright narrow
    correctly and that reads naturally in user code.

    Args:
        value: Any value, possibly an ``Unset`` sentinel from the generated
            openapi models.

    Returns:
        ``None`` if ``value`` is an ``Unset`` sentinel, otherwise ``value``
        unchanged.
    """
    if _is_unset(value):
        return None
    return cast(T, value)


@overload
def raw_get(raw: object, *names: str) -> object | None:  # noqa: D418
    """Overload: return ``None`` when no name resolves and no default is given."""
    ...


@overload
def raw_get(raw: object, *names: str, default: DefaultT) -> object | DefaultT:  # noqa: D418
    """Overload: return the typed ``default`` when no name resolves."""
    ...


def raw_get(raw: object, *names: str, default: DefaultT | None = None) -> object | DefaultT | None:
    """Read the first non-UNSET value from a raw model or mapping.

    Args:
        raw: Generated model or mapping to inspect.
        *names: Candidate attribute or key names to try in order.
        default: Fallback value returned when none of the names resolve.

    Returns:
        The first resolved non-``Unset`` value, or ``default``.
    """
    if isinstance(raw, Mapping):
        for name in names:
            if name in raw and not _is_unset(raw[name]):
                return cast(object, raw[name])
        return default

    for name in names:
        value = getattr(raw, name, default)
        if value is default or _is_unset(value):
            continue
        return cast(object, value)
    return default


@overload
def raw_str(raw: object, *names: str) -> str | None:  # noqa: D418
    """Overload: return ``None`` when no name resolves to a ``str``."""
    ...


@overload
def raw_str(raw: object, *names: str, default: DefaultT) -> str | DefaultT:  # noqa: D418
    """Overload: return the typed ``default`` when no name resolves to a ``str``."""
    ...


def raw_str(raw: object, *names: str, default: DefaultT | None = None) -> str | DefaultT | None:
    """Read the first name that resolves to a ``str`` from a raw model or mapping.

    Delegates to :func:`raw_get`, then applies a runtime ``isinstance`` check.
    Mirrors ``raw_get``'s lenient contract: a resolved value of the wrong type
    is treated as absent rather than raising.

    Args:
        raw: Generated model or mapping to inspect.
        *names: Candidate attribute or key names to try in order.
        default: Fallback returned when no name resolves to a ``str``.

    Returns:
        The first resolved ``str`` value, or ``default``.
    """
    value = raw_get(raw, *names)
    if isinstance(value, str):
        return value
    return default


@overload
def raw_int(raw: object, *names: str) -> int | None:  # noqa: D418
    """Overload: return ``None`` when no name resolves to an ``int``."""
    ...


@overload
def raw_int(raw: object, *names: str, default: DefaultT) -> int | DefaultT:  # noqa: D418
    """Overload: return the typed ``default`` when no name resolves to an ``int``."""
    ...


def raw_int(raw: object, *names: str, default: DefaultT | None = None) -> int | DefaultT | None:
    """Read the first name that resolves to an ``int`` from a raw model or mapping.

    Delegates to :func:`raw_get`, then applies a runtime ``isinstance`` check.
    A ``bool`` is *not* accepted as an ``int``: although ``bool`` is a subclass
    of ``int`` in Python, callers asking for an integer never want ``True``/
    ``False``, so a resolved ``bool`` is treated as a type mismatch and yields
    ``default``. Mirrors ``raw_get``'s lenient contract, so a wrong-typed value
    is treated as absent rather than raising.

    Args:
        raw: Generated model or mapping to inspect.
        *names: Candidate attribute or key names to try in order.
        default: Fallback returned when no name resolves to a non-``bool`` ``int``.

    Returns:
        The first resolved ``int`` value (excluding ``bool``), or ``default``.
    """
    value = raw_get(raw, *names)
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    return default


@overload
def raw_float(raw: object, *names: str) -> float | None:  # noqa: D418
    """Overload: return ``None`` when no name resolves to a ``float``."""
    ...


@overload
def raw_float(raw: object, *names: str, default: DefaultT) -> float | DefaultT:  # noqa: D418
    """Overload: return the typed ``default`` when no name resolves to a ``float``."""
    ...


def raw_float(raw: object, *names: str, default: DefaultT | None = None) -> float | DefaultT | None:
    """Read the first name that resolves to a ``float`` from a raw model or mapping.

    Delegates to :func:`raw_get`, then applies a runtime ``isinstance`` check.
    A non-``bool`` ``int`` is accepted and widened via ``float()`` so that
    JSON integers land cleanly in float-typed fields. A ``bool`` is *not*
    accepted (``bool`` is an ``int`` subclass but never a meaningful number
    here). Mirrors ``raw_get``'s lenient contract, so a wrong-typed value is
    treated as absent rather than raising.

    Args:
        raw: Generated model or mapping to inspect.
        *names: Candidate attribute or key names to try in order.
        default: Fallback returned when no name resolves to a ``float`` or ``int``.

    Returns:
        The first resolved ``float`` value (integers widened via ``float()``),
        or ``default``.
    """
    value = raw_get(raw, *names)
    if isinstance(value, bool):
        return default
    if isinstance(value, float):
        return value
    if isinstance(value, int):
        return float(value)
    return default


@overload
def raw_bool(raw: object, *names: str) -> bool | None:  # noqa: D418
    """Overload: return ``None`` when no name resolves to a ``bool``."""
    ...


@overload
def raw_bool(raw: object, *names: str, default: DefaultT) -> bool | DefaultT:  # noqa: D418
    """Overload: return the typed ``default`` when no name resolves to a ``bool``."""
    ...


def raw_bool(raw: object, *names: str, default: DefaultT | None = None) -> bool | DefaultT | None:
    """Read the first name that resolves to a ``bool`` from a raw model or mapping.

    Delegates to :func:`raw_get`, then applies a runtime ``isinstance`` check.
    Only a true ``bool`` matches; integers such as ``0``/``1`` are *not*
    coerced. Mirrors ``raw_get``'s lenient contract, so a wrong-typed value is
    treated as absent rather than raising.

    Args:
        raw: Generated model or mapping to inspect.
        *names: Candidate attribute or key names to try in order.
        default: Fallback returned when no name resolves to a ``bool``.

    Returns:
        The first resolved ``bool`` value, or ``default``.
    """
    value = raw_get(raw, *names)
    if isinstance(value, bool):
        return value
    return default


@overload
def raw_list(raw: object, *names: str) -> list[object] | None:  # noqa: D418
    """Overload: return ``None`` when no name resolves to a ``list``."""
    ...


@overload
def raw_list(raw: object, *names: str, default: DefaultT) -> list[object] | DefaultT:  # noqa: D418
    """Overload: return the typed ``default`` when no name resolves to a ``list``."""
    ...


def raw_list(
    raw: object, *names: str, default: DefaultT | None = None
) -> list[object] | DefaultT | None:
    """Read the first name that resolves to a ``list`` from a raw model or mapping.

    Delegates to :func:`raw_get`, then applies a runtime ``isinstance`` check.
    Only a ``list`` matches; tuples and other sequences are treated as a type
    mismatch. Mirrors ``raw_get``'s lenient contract, so a wrong-typed value is
    treated as absent rather than raising.

    Args:
        raw: Generated model or mapping to inspect.
        *names: Candidate attribute or key names to try in order.
        default: Fallback returned when no name resolves to a ``list``.

    Returns:
        The first resolved ``list`` value, or ``default``.
    """
    value = raw_get(raw, *names)
    if isinstance(value, list):
        return value
    return default


@overload
def raw_mapping(raw: object, *names: str) -> Mapping[str, object] | None:  # noqa: D418
    """Overload: return ``None`` when no name resolves to a ``Mapping``."""
    ...


@overload
def raw_mapping(  # noqa: D418
    raw: object, *names: str, default: DefaultT
) -> Mapping[str, object] | DefaultT:
    """Overload: return the typed ``default`` when no name resolves to a ``Mapping``."""
    ...


def raw_mapping(
    raw: object, *names: str, default: DefaultT | None = None
) -> Mapping[str, object] | DefaultT | None:
    """Read the first name that resolves to a ``Mapping`` from a raw model or mapping.

    Delegates to :func:`raw_get`, then applies a runtime ``isinstance`` check
    against :class:`collections.abc.Mapping` (so plain ``dict`` and other
    mapping types both match). Mirrors ``raw_get``'s lenient contract, so a
    wrong-typed value is treated as absent rather than raising.

    Args:
        raw: Generated model or mapping to inspect.
        *names: Candidate attribute or key names to try in order.
        default: Fallback returned when no name resolves to a ``Mapping``.

    Returns:
        The first resolved ``Mapping`` value, or ``default``.
    """
    value = raw_get(raw, *names)
    if isinstance(value, Mapping):
        return value
    return default


def raw_to_python(value: object) -> PythonValue:
    """Deep-convert generated models and ``Unset`` values into plain Python data.

    Args:
        value: Generated model, container, or scalar value to normalize.

    Returns:
        A deep-copied Python value composed of built-in containers and scalars.
    """
    if _is_unset(value):
        return None
    if isinstance(value, Mapping):
        return {key: raw_to_python(item) for key, item in value.items()}
    if isinstance(value, list):
        return [raw_to_python(item) for item in value]
    if isinstance(value, tuple):
        return tuple(raw_to_python(item) for item in value)
    if hasattr(value, "to_dict"):
        return raw_to_python(copy.deepcopy(value.to_dict()))
    if hasattr(value, "__dict__"):
        return raw_to_python(copy.deepcopy(vars(value)))
    return cast(PythonValue, copy.deepcopy(value))


class RawBackedHandle:
    """Mixin for lightweight wrappers backed by a raw generated payload.

    Subclasses store the underlying model on an attribute named ``_raw`` (the
    default; override :attr:`_raw_attr` to use a different attribute name).
    The handle then exposes:

    - :attr:`raw` gives direct access to the original generated model or mapping.
    - :meth:`raw_dict` returns a deep, JSON-friendly copy via
      :func:`raw_to_python`.

    The class itself is rarely instantiated directly; it is mixed into
    handle dataclasses such as :class:`sasvi.Document` and :class:`sasvi.Alert`.
    """

    _raw_attr = "_raw"
    _hidden_raw_keys: frozenset[str] = frozenset()

    @property
    def raw(self) -> object:
        """Return the underlying generated or mapping payload."""
        return object.__getattribute__(self, self._raw_attr)

    def raw_dict(self) -> PythonValue:
        """Return the raw payload converted into plain Python data."""
        return raw_to_python(self.raw)

    def _curated_raw_dict(
        self,
        *,
        hidden_keys: frozenset[str] | None = None,
    ) -> PythonValue:
        payload = self.raw_dict()
        keys_to_hide = self._hidden_raw_keys if hidden_keys is None else hidden_keys
        if isinstance(payload, dict):
            return {key: value for key, value in payload.items() if key not in keys_to_hide}
        return payload


__all__ = [
    "RawBackedHandle",
    "raw_bool",
    "raw_float",
    "raw_get",
    "raw_int",
    "raw_list",
    "raw_mapping",
    "raw_str",
    "raw_to_python",
]

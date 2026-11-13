# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Tests for the typed narrowing accessors in :mod:`sasvi.handles`.

Covers correct-type extraction from both mappings and attribute-backed
objects, type-mismatch fallback (None / explicit default), ``Unset`` handling,
name-fallback ordering, the bool-vs-int edge cases, and default passthrough.
"""

from __future__ import annotations

from typing import Any

from sasvi.handles import (
    raw_bool,
    raw_float,
    raw_int,
    raw_list,
    raw_mapping,
    raw_str,
)


class _Unset:
    """Minimal stand-in for the generated ``Unset`` sentinel (matched by name)."""


UNSET = _Unset()


class _Obj:
    """Attribute-backed object mirroring a generated model's field access."""

    def __init__(self, **fields: Any) -> None:
        """Store arbitrary keyword fields as attributes.

        Args:
            **fields: Attribute name/value pairs to set on the instance.
        """
        for key, value in fields.items():
            setattr(self, key, value)


# --- raw_str -----------------------------------------------------------------


def test_raw_str_from_mapping() -> None:
    assert raw_str({"name": "hello"}, "name") == "hello"


def test_raw_str_from_object() -> None:
    assert raw_str(_Obj(name="hello"), "name") == "hello"


def test_raw_str_type_mismatch_returns_none() -> None:
    assert raw_str({"name": 123}, "name") is None


def test_raw_str_type_mismatch_returns_default() -> None:
    assert raw_str({"name": 123}, "name", default="fallback") == "fallback"


def test_raw_str_missing_returns_none() -> None:
    assert raw_str({}, "name") is None


def test_raw_str_unset_returns_default() -> None:
    assert raw_str({"name": UNSET}, "name", default="fb") == "fb"


def test_raw_str_name_fallback_order() -> None:
    assert raw_str({"b": "second"}, "a", "b") == "second"
    assert raw_str({"a": "first", "b": "second"}, "a", "b") == "first"


# --- raw_int -----------------------------------------------------------------


def test_raw_int_from_mapping() -> None:
    assert raw_int({"n": 42}, "n") == 42


def test_raw_int_from_object() -> None:
    assert raw_int(_Obj(n=7), "n") == 7


def test_raw_int_bool_returns_none() -> None:
    # bool is an int subclass, but must be rejected as a type mismatch.
    assert raw_int({"n": True}, "n") is None
    assert raw_int({"n": False}, "n") is None


def test_raw_int_bool_returns_default() -> None:
    assert raw_int({"n": True}, "n", default=-1) == -1


def test_raw_int_str_mismatch_returns_none() -> None:
    assert raw_int({"n": "42"}, "n") is None


def test_raw_int_default_passthrough() -> None:
    assert raw_int({}, "n", default=0) == 0


# --- raw_float ---------------------------------------------------------------


def test_raw_float_from_mapping() -> None:
    assert raw_float({"x": 1.5}, "x") == 1.5


def test_raw_float_widens_int() -> None:
    result = raw_float({"x": 3}, "x")
    assert result == 3.0
    assert isinstance(result, float)


def test_raw_float_bool_returns_none() -> None:
    assert raw_float({"x": True}, "x") is None


def test_raw_float_str_mismatch_returns_default() -> None:
    assert raw_float({"x": "nope"}, "x", default=9.9) == 9.9


def test_raw_float_missing_returns_none() -> None:
    assert raw_float({}, "x") is None


# --- raw_bool ----------------------------------------------------------------


def test_raw_bool_true() -> None:
    assert raw_bool({"flag": True}, "flag") is True


def test_raw_bool_false() -> None:
    assert raw_bool({"flag": False}, "flag") is False


def test_raw_bool_from_object() -> None:
    assert raw_bool(_Obj(flag=True), "flag") is True


def test_raw_bool_int_returns_none() -> None:
    # A plain int (0/1) must not be coerced into a bool.
    assert raw_bool({"flag": 1}, "flag") is None
    assert raw_bool({"flag": 0}, "flag") is None


def test_raw_bool_default_passthrough() -> None:
    assert raw_bool({}, "flag", default=False) is False


# --- raw_list ----------------------------------------------------------------


def test_raw_list_from_mapping() -> None:
    assert raw_list({"items": [1, 2, 3]}, "items") == [1, 2, 3]


def test_raw_list_tuple_mismatch_returns_none() -> None:
    assert raw_list({"items": (1, 2)}, "items") is None


def test_raw_list_type_mismatch_returns_default() -> None:
    sentinel: list[Any] = []
    assert raw_list({"items": "nope"}, "items", default=sentinel) is sentinel


def test_raw_list_unset_returns_none() -> None:
    assert raw_list({"items": UNSET}, "items") is None


# --- raw_mapping -------------------------------------------------------------


def test_raw_mapping_from_mapping() -> None:
    assert raw_mapping({"meta": {"k": "v"}}, "meta") == {"k": "v"}


def test_raw_mapping_from_object() -> None:
    assert raw_mapping(_Obj(meta={"k": "v"}), "meta") == {"k": "v"}


def test_raw_mapping_type_mismatch_returns_none() -> None:
    assert raw_mapping({"meta": [1, 2]}, "meta") is None


def test_raw_mapping_type_mismatch_returns_default() -> None:
    assert raw_mapping({"meta": 5}, "meta", default={}) == {}


def test_raw_mapping_name_fallback_order() -> None:
    assert raw_mapping({"b": {"k": 2}}, "a", "b") == {"k": 2}

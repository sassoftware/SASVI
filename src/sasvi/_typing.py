# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Shared JSON and Python value type aliases used across the SDK surface."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date, datetime
from decimal import Decimal
from typing import TypeAlias

# ``sasvi.types`` defined a second, wider ``JsonObject`` (``dict[str, Any]``)
# and narrower ``JsonValue`` and ``JsonScalar``, so a public annotation disagreed
# with what the methods return. These are the only definitions; ``sasvi.types``
# re-exports them.
JsonScalar: TypeAlias = str | int | float | bool | date | datetime | Decimal | None
"""A leaf value the SDK returns. Field values arrive deserialized, so dates and decimals count."""
JsonValue: TypeAlias = JsonScalar | Sequence["JsonValue"] | Mapping[str, "JsonValue"]
"""A scalar, or a sequence or mapping of values."""
JsonObject: TypeAlias = dict[str, JsonValue]
"""A JSON object keyed by string. Public as ``sasvi.types.JsonObject``."""

PythonScalar: TypeAlias = JsonScalar
PythonValue: TypeAlias = PythonScalar | Sequence["PythonValue"] | Mapping[str, "PythonValue"]
PythonObject: TypeAlias = dict[str, PythonValue]

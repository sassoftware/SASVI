# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Helpers for building SCIM-style filter expressions for VI service calls.

Provides scalar-literal quoting and comparison/boolean clause constructors
(``eq``/``ge``/``le`` plus ``and``/``or``) used by the handwritten service
layer to assemble filter strings safely. Field names are validated and value
types narrowed so untrusted input cannot inject unintended filter syntax.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from typing import Any

from .errors import ValidationError

# Field names must be syntactic identifiers — no spaces, no
# commas, no parentheses (which would break the SCIM-ish filter expression).
_FIELD_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _validate_field_name(field_name: str) -> str:
    if not _FIELD_NAME_RE.match(field_name):
        raise ValidationError(
            f"Invalid filter field name {field_name!r}: must match "
            "[A-Za-z_][A-Za-z0-9_]* (no spaces, no operators)."
        )
    return field_name


def quote_filter_string(value: str) -> str:
    """Quote and escape a string value for use inside a filter expression.

    Args:
        value: The raw string to embed.

    Returns:
        The value wrapped in single quotes with backslashes and quotes escaped.
    """
    escaped = value.replace("\\", "\\\\").replace("'", "\\'")
    return f"'{escaped}'"


def filter_literal(value: Any) -> str:
    """Render a scalar Python value as a filter-expression literal.

    Args:
        value: A ``str``, ``int``, ``float``, ``bool``, or ``None`` value.

    Returns:
        The literal token for the value (quoted for strings, ``true``/``false``
        for booleans, ``null`` for ``None``).

    Raises:
        ValidationError: If a float value is not finite, or the value is not a
            supported scalar type.
    """
    # Narrow the accepted value types so non-scalar callers cannot
    # silently stringify into the filter expression (e.g. an attacker
    # passing a list builds an unintended OR clause).
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, str):
        return quote_filter_string(value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValidationError(f"Filter literal numeric values must be finite; got {value!r}")
        return repr(value)
    raise ValidationError(
        f"Unsupported filter literal type {type(value).__name__}: must be "
        "str, int, float, bool, or None."
    )


def filter_eq(field_name: str, value: Any) -> str:
    """Build an ``eq(field,value)`` equality clause.

    Args:
        field_name: The field to compare; must be a valid identifier.
        value: The scalar value to compare against.

    Returns:
        The rendered equality clause.

    Raises:
        ValidationError: If the field name is not a valid identifier or the value
            is an unsupported literal.
    """
    return f"eq({_validate_field_name(field_name)},{filter_literal(value)})"


def filter_ge(field_name: str, value: Any) -> str:
    """Build a ``ge(field,value)`` greater-than-or-equal clause.

    Args:
        field_name: The field to compare; must be a valid identifier.
        value: The scalar value to compare against.

    Returns:
        The rendered comparison clause.

    Raises:
        ValidationError: If the field name is not a valid identifier or the value
            is an unsupported literal.
    """
    return f"ge({_validate_field_name(field_name)},{filter_literal(value)})"


def filter_le(field_name: str, value: Any) -> str:
    """Build a ``le(field,value)`` less-than-or-equal clause.

    Args:
        field_name: The field to compare; must be a valid identifier.
        value: The scalar value to compare against.

    Returns:
        The rendered comparison clause.

    Raises:
        ValidationError: If the field name is not a valid identifier or the value
            is an unsupported literal.
    """
    return f"le({_validate_field_name(field_name)},{filter_literal(value)})"


def filter_and(*clauses: str | None) -> str | None:
    """Combine clauses with a logical ``and``, dropping empty clauses.

    Args:
        *clauses: Filter clauses to combine; falsy clauses are ignored.

    Returns:
        The combined clause, a single clause when only one remains, or ``None``
        when no clauses are present.
    """
    return combine_filter_clauses("and", clauses)


def filter_or(*clauses: str | None) -> str | None:
    """Combine clauses with a logical ``or``, dropping empty clauses.

    Args:
        *clauses: Filter clauses to combine; falsy clauses are ignored.

    Returns:
        The combined clause, a single clause when only one remains, or ``None``
        when no clauses are present.
    """
    return combine_filter_clauses("or", clauses)


def combine_filter_clauses(operator: str, clauses: Iterable[str | None]) -> str | None:
    """Join filter clauses under one boolean operator.

    Args:
        operator: The boolean operator name (``"and"`` or ``"or"``).
        clauses: Filter clauses to combine; falsy clauses are ignored.

    Returns:
        The combined ``operator(...)`` clause, the sole remaining clause, or
        ``None`` when no clauses are present.
    """
    normalized = [clause for clause in clauses if clause]
    if not normalized:
        return None
    if len(normalized) == 1:
        return normalized[0]
    return f"{operator}({','.join(normalized)})"

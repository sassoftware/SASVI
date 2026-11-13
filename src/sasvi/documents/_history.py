# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Private helpers shared by the document and link history readers.

Validates the ``action_type`` filter accepted by the action-history readers
and renders it into the pipe-joined query value the Data Hub expects.
"""

from __future__ import annotations

from collections.abc import Sequence

from .._generated.datahub.models.action_summary_action_type import (
    ACTION_SUMMARY_ACTION_TYPE_VALUES,
)
from .._generated.datahub.types import UNSET, Unset
from ..errors import DocumentOperationError


def _action_type_query(action_type: str | Sequence[str] | None) -> str | Unset:
    """Render the ``action_type`` filter into the wire ``actionType`` query value.

    Args:
        action_type: One action type, a sequence of action types, or ``None``
            for no filter.

    Returns:
        The pipe-joined query value, or ``UNSET`` when no filter was given.

    Raises:
        DocumentOperationError: If any element is not one of the closed set
            of action types the Data Hub declares.
    """
    if action_type is None:
        return UNSET
    values = [action_type] if isinstance(action_type, str) else list(action_type)
    if not values:
        return UNSET
    # The server takes ``actionType`` as a pipe-joined list. Joining
    # caller strings verbatim would let a value such as "DOCUMENT_EDIT|x"
    # smuggle extra filter terms into the query, so every element must be one
    # of the sixteen declared action types before it is joined.
    invalid = [value for value in values if value not in ACTION_SUMMARY_ACTION_TYPE_VALUES]
    if invalid:
        raise DocumentOperationError(
            f"Unknown action type(s) {invalid!r}; expected one of "
            f"{sorted(ACTION_SUMMARY_ACTION_TYPE_VALUES)}",
            remediation="Pass values from sasvi.types.ActionType.",
        )
    return "|".join(values)


__all__ = ["_action_type_query"]

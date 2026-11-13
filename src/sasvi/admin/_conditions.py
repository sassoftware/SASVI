# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Styling-condition records and the ``ConditionsService`` handle."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

# The records are defined below the document runtime, which builds them and
# which this package imports. They stay importable from here.
from .._condition_records import ConfiguredConditionRecord, DocumentConditionEvaluationResult
from .._service_utils import pythonize
from ._base import _AdminServiceBase

if TYPE_CHECKING:
    from ..api import DatahubAPI

logger = logging.getLogger(__name__)

__all__ = [
    "ConditionsService",
    "ConfiguredConditionRecord",
    "DocumentConditionEvaluationResult",
]


class ConditionsService(_AdminServiceBase):
    """Service for evaluating configuration conditions.

    Args:
        datahub_api: Generated Data Hub API namespace used for condition calls.
    """

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: DatahubAPI

    def __init__(self, *, datahub_api: Any) -> None:
        """Bind the service to a generated Data Hub API namespace.

        Args:
            datahub_api: Generated Data Hub API namespace.
        """
        super().__init__(api=datahub_api)

    def evaluate(self, *, body: Any) -> object | None:
        """Evaluate a configuration condition payload.

        Args:
            body: Raw or generated condition-evaluation payload.

        Returns:
            The generated evaluation response payload.

        Raises:
            AdminOperationError: When ``body`` is neither the generated model
                nor a mapping it accepts (nothing is sent), or the server
                rejects the evaluation.
        """
        return pythonize(self._invoke(self._api.create_condition_evaluations, body=body))

    async def evaluate_async(self, *, body: Any) -> object | None:
        """Asynchronously evaluate a configuration condition payload.

        Args:
            body: Raw or generated condition-evaluation payload.

        Returns:
            The generated evaluation response payload.

        Raises:
            AdminOperationError: When ``body`` is neither the generated model
                nor a mapping it accepts (nothing is sent), or the server
                rejects the evaluation.
        """
        return pythonize(
            await self._invoke_async(self._api.create_condition_evaluations_async, body=body)
        )

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Contains all the data models used in inputs/outputs"""

# This file is rewritten by tools/generate_sdk (write_lazy_models_init). A model
# is imported the first time it is named, not when the package is.

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .action_rep import ActionRep
    from .base_collection_2 import BaseCollection2
    from .column_preference_rep import ColumnPreferenceRep
    from .column_setting_rep import ColumnSettingRep
    from .error_2 import Error2
    from .generic_reference_rep import GenericReferenceRep
    from .generic_version_reference_rep import GenericVersionReferenceRep
    from .historical_metrics_summary_rep import HistoricalMetricsSummaryRep
    from .historical_metrics_summary_rep_resource_collection import HistoricalMetricsSummaryRepResourceCollection
    from .historical_workflow_task_rep import HistoricalWorkflowTaskRep
    from .historical_workflow_task_rep_resource_collection import HistoricalWorkflowTaskRepResourceCollection
    from .link import Link
    from .page_details_rep import PageDetailsRep
    from .page_prompt_rep import PagePromptRep
    from .participant_rep import ParticipantRep
    from .participant_rep_type import ParticipantRepType
    from .selection_rep import SelectionRep
    from .sort_preference_rep import SortPreferenceRep
    from .variable_rep import VariableRep
    from .variable_rep_type import VariableRepType
    from .variable_rep_user_selection_strategy import VariableRepUserSelectionStrategy
    from .workflow_instance_context_rep import WorkflowInstanceContextRep
    from .workflow_instance_context_rep_variables import WorkflowInstanceContextRepVariables
    from .workflow_process_rep import WorkflowProcessRep
    from .workflow_process_rep_resource_collection import WorkflowProcessRepResourceCollection
    from .workflow_process_rep_state import WorkflowProcessRepState
    from .workflow_rep import WorkflowRep
    from .workflow_rep_resource_collection import WorkflowRepResourceCollection
    from .workflow_rep_resource_strings import WorkflowRepResourceStrings
    from .workflow_setting_rep import WorkflowSettingRep
    from .workflow_setting_rep_resource_collection import WorkflowSettingRepResourceCollection
    from .workflow_task_rep import WorkflowTaskRep
    from .workflow_task_rep_boundary_event_type import WorkflowTaskRepBoundaryEventType
    from .workflow_task_rep_resource_collection import WorkflowTaskRepResourceCollection

_LAZY: dict[str, str] = {
    "ActionRep": "action_rep",
    "BaseCollection2": "base_collection_2",
    "ColumnPreferenceRep": "column_preference_rep",
    "ColumnSettingRep": "column_setting_rep",
    "Error2": "error_2",
    "GenericReferenceRep": "generic_reference_rep",
    "GenericVersionReferenceRep": "generic_version_reference_rep",
    "HistoricalMetricsSummaryRep": "historical_metrics_summary_rep",
    "HistoricalMetricsSummaryRepResourceCollection": "historical_metrics_summary_rep_resource_collection",
    "HistoricalWorkflowTaskRep": "historical_workflow_task_rep",
    "HistoricalWorkflowTaskRepResourceCollection": "historical_workflow_task_rep_resource_collection",
    "Link": "link",
    "PageDetailsRep": "page_details_rep",
    "PagePromptRep": "page_prompt_rep",
    "ParticipantRep": "participant_rep",
    "ParticipantRepType": "participant_rep_type",
    "SelectionRep": "selection_rep",
    "SortPreferenceRep": "sort_preference_rep",
    "VariableRep": "variable_rep",
    "VariableRepType": "variable_rep_type",
    "VariableRepUserSelectionStrategy": "variable_rep_user_selection_strategy",
    "WorkflowInstanceContextRep": "workflow_instance_context_rep",
    "WorkflowInstanceContextRepVariables": "workflow_instance_context_rep_variables",
    "WorkflowProcessRep": "workflow_process_rep",
    "WorkflowProcessRepResourceCollection": "workflow_process_rep_resource_collection",
    "WorkflowProcessRepState": "workflow_process_rep_state",
    "WorkflowRep": "workflow_rep",
    "WorkflowRepResourceCollection": "workflow_rep_resource_collection",
    "WorkflowRepResourceStrings": "workflow_rep_resource_strings",
    "WorkflowSettingRep": "workflow_setting_rep",
    "WorkflowSettingRepResourceCollection": "workflow_setting_rep_resource_collection",
    "WorkflowTaskRep": "workflow_task_rep",
    "WorkflowTaskRepBoundaryEventType": "workflow_task_rep_boundary_event_type",
    "WorkflowTaskRepResourceCollection": "workflow_task_rep_resource_collection",
}

__all__ = (
    "ActionRep",
    "BaseCollection2",
    "ColumnPreferenceRep",
    "ColumnSettingRep",
    "Error2",
    "GenericReferenceRep",
    "GenericVersionReferenceRep",
    "HistoricalMetricsSummaryRep",
    "HistoricalMetricsSummaryRepResourceCollection",
    "HistoricalWorkflowTaskRep",
    "HistoricalWorkflowTaskRepResourceCollection",
    "Link",
    "PageDetailsRep",
    "PagePromptRep",
    "ParticipantRep",
    "ParticipantRepType",
    "SelectionRep",
    "SortPreferenceRep",
    "VariableRep",
    "VariableRepType",
    "VariableRepUserSelectionStrategy",
    "WorkflowInstanceContextRep",
    "WorkflowInstanceContextRepVariables",
    "WorkflowProcessRep",
    "WorkflowProcessRepResourceCollection",
    "WorkflowProcessRepState",
    "WorkflowRep",
    "WorkflowRepResourceCollection",
    "WorkflowRepResourceStrings",
    "WorkflowSettingRep",
    "WorkflowSettingRepResourceCollection",
    "WorkflowTaskRep",
    "WorkflowTaskRepBoundaryEventType",
    "WorkflowTaskRepResourceCollection",
)


def __getattr__(name: str) -> Any:
    try:
        submodule = _LAZY[name]
    except KeyError:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from None
    value = getattr(importlib.import_module(f".{submodule}", __name__), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted({*globals(), *__all__})

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Contains all the data models used in inputs/outputs"""

# This file is rewritten by tools/generate_sdk (write_lazy_models_init). A model
# is imported the first time it is named, not when the package is.

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .api import Api
    from .error_response import ErrorResponse
    from .import_results import ImportResults
    from .import_results_component_service_responses import ImportResultsComponentServiceResponses
    from .link import Link
    from .snapshot_response_rep import SnapshotResponseRep
    from .snapshot_response_rep_component_service_responses import SnapshotResponseRepComponentServiceResponses
    from .solution_configuration import SolutionConfiguration
    from .solution_configuration_items_item import SolutionConfigurationItemsItem
    from .solution_configuration_properties import SolutionConfigurationProperties
    from .solution_configuration_selected_item_branch_list_item import SolutionConfigurationSelectedItemBranchListItem

_LAZY: dict[str, str] = {
    "Api": "api",
    "ErrorResponse": "error_response",
    "ImportResults": "import_results",
    "ImportResultsComponentServiceResponses": "import_results_component_service_responses",
    "Link": "link",
    "SnapshotResponseRep": "snapshot_response_rep",
    "SnapshotResponseRepComponentServiceResponses": "snapshot_response_rep_component_service_responses",
    "SolutionConfiguration": "solution_configuration",
    "SolutionConfigurationItemsItem": "solution_configuration_items_item",
    "SolutionConfigurationProperties": "solution_configuration_properties",
    "SolutionConfigurationSelectedItemBranchListItem": "solution_configuration_selected_item_branch_list_item",
}

__all__ = (
    "Api",
    "ErrorResponse",
    "ImportResults",
    "ImportResultsComponentServiceResponses",
    "Link",
    "SnapshotResponseRep",
    "SnapshotResponseRepComponentServiceResponses",
    "SolutionConfiguration",
    "SolutionConfigurationItemsItem",
    "SolutionConfigurationProperties",
    "SolutionConfigurationSelectedItemBranchListItem",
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

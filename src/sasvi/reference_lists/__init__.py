# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Public surface for the reference-lists feature layer.

Re-exports the reference-list and item record types, the validation
issue/result types, and the :class:`ReferenceListsService` handle so callers
can import them from ``sasvi.reference_lists`` without reaching into private
submodules.
"""

from .service import (
    ReferenceListItemInput,
    ReferenceListItemRecord,
    ReferenceListRecord,
    ReferenceListsService,
    ReferenceListValidationIssue,
    ReferenceListValidationResult,
)

__all__ = [
    "ReferenceListItemInput",
    "ReferenceListItemRecord",
    "ReferenceListRecord",
    "ReferenceListValidationIssue",
    "ReferenceListValidationResult",
    "ReferenceListsService",
]

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Aggregate facade re-exporting the split document-runtime implementation.

Collects the runtime classes and helpers from the ``_document_runtime_*``
submodules into one import surface for the handwritten document/alert service
layer. ``DocumentRuntime`` comes from ``_document_runtime_core``, which combines
the per-resource operation modules; the helpers come from the files, metadata
and sheets modules.
"""

from ._document_runtime_children import (
    ChildDocumentRuntime,
    _rewrite_children_locked,
    _rewrite_children_locked_async,
)
from ._document_runtime_core import (
    DocumentRuntime,
    DocumentRuntimeError,
    ensure_datahub_success,
    ensure_search_success,
)
from ._document_runtime_files import (
    _error_message,
    _folder_uri,
    _guess_content_type,
    _is_image_content_type,
)
from ._document_runtime_metadata import (
    _build_field_values,
    _document_identifier,
    _document_label,
    _field_values,
)
from ._document_runtime_sheets import (
    _json_compatible,
    _sanitize_sheet_cell_payload,
    _sanitize_sheet_payload,
    _sheet_type,
)

__all__ = [
    "ChildDocumentRuntime",
    "_rewrite_children_locked",
    "_rewrite_children_locked_async",
    "DocumentRuntime",
    "DocumentRuntimeError",
    "ensure_datahub_success",
    "ensure_search_success",
    "_build_field_values",
    "_document_identifier",
    "_document_label",
    "_error_message",
    "_field_values",
    "_folder_uri",
    "_guess_content_type",
    "_is_image_content_type",
    "_json_compatible",
    "_sanitize_sheet_cell_payload",
    "_sanitize_sheet_payload",
    "_sheet_type",
]

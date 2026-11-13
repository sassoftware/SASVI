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
    from .attributes_map import AttributesMap
    from .base_collection_2 import BaseCollection2
    from .create_new_file_multi_part_body import CreateNewFileMultiPartBody
    from .error_2 import Error2
    from .field import Field
    from .file_resource import FileResource
    from .file_resource_collection import FileResourceCollection
    from .file_resource_index import FileResourceIndex
    from .file_resource_index_collection import FileResourceIndexCollection
    from .file_resource_properties import FileResourceProperties
    from .file_resource_summary import FileResourceSummary
    from .file_resource_summary_collection import FileResourceSummaryCollection
    from .file_to_patch import FileToPatch
    from .file_to_patch_properties import FileToPatchProperties
    from .indexable_data_element import IndexableDataElement
    from .link import Link
    from .metadata_archive import MetadataArchive
    from .metadata_archive_anchor import MetadataArchiveAnchor
    from .metadata_archive_classifications_item import MetadataArchiveClassificationsItem
    from .metadata_archive_entities_item import MetadataArchiveEntitiesItem
    from .metadata_archive_relationships_item import MetadataArchiveRelationshipsItem
    from .quarantine_file_to_patch import QuarantineFileToPatch
    from .schema import Schema
    from .selection import Selection
    from .selection_type import SelectionType
    from .settings import Settings
    from .transfer_object import TransferObject
    from .transfer_object_connector import TransferObjectConnector
    from .transfer_object_connector_hints import TransferObjectConnectorHints
    from .transfer_object_substitutions import TransferObjectSubstitutions
    from .updated_file_content_body import UpdatedFileContentBody

_LAZY: dict[str, str] = {
    "Api": "api",
    "AttributesMap": "attributes_map",
    "BaseCollection2": "base_collection_2",
    "CreateNewFileMultiPartBody": "create_new_file_multi_part_body",
    "Error2": "error_2",
    "Field": "field",
    "FileResource": "file_resource",
    "FileResourceCollection": "file_resource_collection",
    "FileResourceIndex": "file_resource_index",
    "FileResourceIndexCollection": "file_resource_index_collection",
    "FileResourceProperties": "file_resource_properties",
    "FileResourceSummary": "file_resource_summary",
    "FileResourceSummaryCollection": "file_resource_summary_collection",
    "FileToPatch": "file_to_patch",
    "FileToPatchProperties": "file_to_patch_properties",
    "IndexableDataElement": "indexable_data_element",
    "Link": "link",
    "MetadataArchive": "metadata_archive",
    "MetadataArchiveAnchor": "metadata_archive_anchor",
    "MetadataArchiveClassificationsItem": "metadata_archive_classifications_item",
    "MetadataArchiveEntitiesItem": "metadata_archive_entities_item",
    "MetadataArchiveRelationshipsItem": "metadata_archive_relationships_item",
    "QuarantineFileToPatch": "quarantine_file_to_patch",
    "Schema": "schema",
    "Selection": "selection",
    "SelectionType": "selection_type",
    "Settings": "settings",
    "TransferObject": "transfer_object",
    "TransferObjectConnector": "transfer_object_connector",
    "TransferObjectConnectorHints": "transfer_object_connector_hints",
    "TransferObjectSubstitutions": "transfer_object_substitutions",
    "UpdatedFileContentBody": "updated_file_content_body",
}

__all__ = (
    "Api",
    "AttributesMap",
    "BaseCollection2",
    "CreateNewFileMultiPartBody",
    "Error2",
    "Field",
    "FileResource",
    "FileResourceCollection",
    "FileResourceIndex",
    "FileResourceIndexCollection",
    "FileResourceProperties",
    "FileResourceSummary",
    "FileResourceSummaryCollection",
    "FileToPatch",
    "FileToPatchProperties",
    "IndexableDataElement",
    "Link",
    "MetadataArchive",
    "MetadataArchiveAnchor",
    "MetadataArchiveClassificationsItem",
    "MetadataArchiveEntitiesItem",
    "MetadataArchiveRelationshipsItem",
    "QuarantineFileToPatch",
    "Schema",
    "Selection",
    "SelectionType",
    "Settings",
    "TransferObject",
    "TransferObjectConnector",
    "TransferObjectConnectorHints",
    "TransferObjectSubstitutions",
    "UpdatedFileContentBody",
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

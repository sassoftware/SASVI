# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Contains all the data models used in inputs/outputs"""

# This file is rewritten by tools/generate_sdk (write_lazy_models_init). A model
# is imported the first time it is named, not when the package is.

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .ancestor import Ancestor
    from .ancestor_collection import AncestorCollection
    from .base_collection import BaseCollection
    from .delegate import Delegate
    from .delegate_collection import DelegateCollection
    from .error_response import ErrorResponse
    from .folder import Folder
    from .folder_collection import FolderCollection
    from .folder_in import FolderIn
    from .folder_properties import FolderProperties
    from .folder_type import FolderType
    from .folder_type_collection import FolderTypeCollection
    from .link import Link
    from .member import Member
    from .member_collection import MemberCollection
    from .member_in import MemberIn
    from .metadata_archive import MetadataArchive
    from .metadata_archive_anchor import MetadataArchiveAnchor
    from .metadata_archive_entities_item import MetadataArchiveEntitiesItem
    from .metadata_archive_relationships_item import MetadataArchiveRelationshipsItem
    from .path import Path
    from .summary import Summary
    from .validation import Validation

_LAZY: dict[str, str] = {
    "Ancestor": "ancestor",
    "AncestorCollection": "ancestor_collection",
    "BaseCollection": "base_collection",
    "Delegate": "delegate",
    "DelegateCollection": "delegate_collection",
    "ErrorResponse": "error_response",
    "Folder": "folder",
    "FolderCollection": "folder_collection",
    "FolderIn": "folder_in",
    "FolderProperties": "folder_properties",
    "FolderType": "folder_type",
    "FolderTypeCollection": "folder_type_collection",
    "Link": "link",
    "Member": "member",
    "MemberCollection": "member_collection",
    "MemberIn": "member_in",
    "MetadataArchive": "metadata_archive",
    "MetadataArchiveAnchor": "metadata_archive_anchor",
    "MetadataArchiveEntitiesItem": "metadata_archive_entities_item",
    "MetadataArchiveRelationshipsItem": "metadata_archive_relationships_item",
    "Path": "path",
    "Summary": "summary",
    "Validation": "validation",
}

__all__ = (
    "Ancestor",
    "AncestorCollection",
    "BaseCollection",
    "Delegate",
    "DelegateCollection",
    "ErrorResponse",
    "Folder",
    "FolderCollection",
    "FolderIn",
    "FolderProperties",
    "FolderType",
    "FolderTypeCollection",
    "Link",
    "Member",
    "MemberCollection",
    "MemberIn",
    "MetadataArchive",
    "MetadataArchiveAnchor",
    "MetadataArchiveEntitiesItem",
    "MetadataArchiveRelationshipsItem",
    "Path",
    "Summary",
    "Validation",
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

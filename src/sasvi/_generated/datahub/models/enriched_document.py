# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.client_field_properties_object_map import ClientFieldPropertiesObjectMap
    from ..models.comment import Comment
    from ..models.document_field_values import DocumentFieldValues
    from ..models.field_restrictions import FieldRestrictions
    from ..models.sheet import Sheet


T = TypeVar("T", bound="EnrichedDocument")


@_attrs_define
class EnrichedDocument:
    """The actual data that is associated with a particular Entity Type. Entity Types are the metadata and Documents are
    the data. The document is "enriched" with additional data such as comments, insights, and workspaces.

        Attributes:
            object_type_name (str | Unset): The name of the entity type with which the document is associated.
            object_type_id (int | Unset): The ID of the entity type with which the document is associated.
            object_type_version (int | Unset): The internal Data Hub version for the entity type that is associated with the
                document.
            id (str | Unset): The qualified ID that uniquely identifies the document.
            display_label (str | Unset): The value to use for displaying the ID of the document.
            field_values (DocumentFieldValues | Unset): The values for the fields and child objects that are defined for the
                related entity type. The actual data of the document exists here.
            valid_from (datetime.datetime | Unset): The timestamp value that indicates the starting datetime for when the
                document is valid.
            valid_to (datetime.datetime | Unset): The timestamp value that indicates the ending datetime for when the
                document is valid.
            created_at (datetime.datetime | Unset): The timestamp that indicates when the document was created.
            last_updated_at (datetime.datetime | Unset): The timestamp that indicates when the document was last modified.
            comments (list[Comment] | Unset): The comments that are associated with the document.
            sheets (list[Sheet] | Unset): The insights and workspaces that are associated with the document.
            attachments_count (int | Unset): The number of attachments that are associated with the document.
            field_restrictions (FieldRestrictions | Unset): Represents a bundle of field restrictions for related data
                object types, as a map of object type name to Restricted Fields Map object. The keys of this map are strings
                representing object type names. The value mapped by each key is the Restricted Fields Map object for that data
                object type. The purpose of this representation is to allow the field restrictions for a top-level entity type
                to be bundled with the field restrictions for all of its child entity types, in one map. In this case, the top-
                level entity name and the child entity names will all be sibling keys in the Field Restrictions Bundle map.
            client_field_properties (ClientFieldPropertiesObjectMap | Unset): Represents a bundle of client field properties
                for related data object types, as a map of object type name to a Field Properties Map object. The keys of this
                map are strings representing object type names. The value mapped by each key is the Field Properties Field-Name
                Map object  for that data object type.
    """

    object_type_name: str | Unset = UNSET
    object_type_id: int | Unset = UNSET
    object_type_version: int | Unset = UNSET
    id: str | Unset = UNSET
    display_label: str | Unset = UNSET
    field_values: DocumentFieldValues | Unset = UNSET
    valid_from: datetime.datetime | Unset = UNSET
    valid_to: datetime.datetime | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    last_updated_at: datetime.datetime | Unset = UNSET
    comments: list[Comment] | Unset = UNSET
    sheets: list[Sheet] | Unset = UNSET
    attachments_count: int | Unset = UNSET
    field_restrictions: FieldRestrictions | Unset = UNSET
    client_field_properties: ClientFieldPropertiesObjectMap | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        object_type_name = self.object_type_name

        object_type_id = self.object_type_id

        object_type_version = self.object_type_version

        id = self.id

        display_label = self.display_label

        field_values: dict[str, Any] | Unset = UNSET
        if not isinstance(self.field_values, Unset):
            field_values = self.field_values.to_dict()

        valid_from: str | Unset = UNSET
        if not isinstance(self.valid_from, Unset):
            valid_from = self.valid_from.isoformat()

        valid_to: str | Unset = UNSET
        if not isinstance(self.valid_to, Unset):
            valid_to = self.valid_to.isoformat()

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        last_updated_at: str | Unset = UNSET
        if not isinstance(self.last_updated_at, Unset):
            last_updated_at = self.last_updated_at.isoformat()

        comments: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.comments, Unset):
            comments = []
            for comments_item_data in self.comments:
                comments_item = comments_item_data.to_dict()
                comments.append(comments_item)

        sheets: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.sheets, Unset):
            sheets = []
            for sheets_item_data in self.sheets:
                sheets_item = sheets_item_data.to_dict()
                sheets.append(sheets_item)

        attachments_count = self.attachments_count

        field_restrictions: dict[str, Any] | Unset = UNSET
        if not isinstance(self.field_restrictions, Unset):
            field_restrictions = self.field_restrictions.to_dict()

        client_field_properties: dict[str, Any] | Unset = UNSET
        if not isinstance(self.client_field_properties, Unset):
            client_field_properties = self.client_field_properties.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if object_type_name is not UNSET:
            field_dict["objectTypeName"] = object_type_name
        if object_type_id is not UNSET:
            field_dict["objectTypeId"] = object_type_id
        if object_type_version is not UNSET:
            field_dict["objectTypeVersion"] = object_type_version
        if id is not UNSET:
            field_dict["id"] = id
        if display_label is not UNSET:
            field_dict["displayLabel"] = display_label
        if field_values is not UNSET:
            field_dict["fieldValues"] = field_values
        if valid_from is not UNSET:
            field_dict["validFrom"] = valid_from
        if valid_to is not UNSET:
            field_dict["validTo"] = valid_to
        if created_at is not UNSET:
            field_dict["createdAt"] = created_at
        if last_updated_at is not UNSET:
            field_dict["lastUpdatedAt"] = last_updated_at
        if comments is not UNSET:
            field_dict["comments"] = comments
        if sheets is not UNSET:
            field_dict["sheets"] = sheets
        if attachments_count is not UNSET:
            field_dict["attachmentsCount"] = attachments_count
        if field_restrictions is not UNSET:
            field_dict["fieldRestrictions"] = field_restrictions
        if client_field_properties is not UNSET:
            field_dict["clientFieldProperties"] = client_field_properties

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.client_field_properties_object_map import (
            ClientFieldPropertiesObjectMap,  # noqa: PLC0415
        )
        from ..models.comment import Comment  # noqa: PLC0415
        from ..models.document_field_values import DocumentFieldValues  # noqa: PLC0415
        from ..models.field_restrictions import FieldRestrictions  # noqa: PLC0415
        from ..models.sheet import Sheet  # noqa: PLC0415

        d = dict(src_dict)
        object_type_name = d.pop("objectTypeName", UNSET)

        object_type_id = d.pop("objectTypeId", UNSET)

        object_type_version = d.pop("objectTypeVersion", UNSET)

        id = d.pop("id", UNSET)

        display_label = d.pop("displayLabel", UNSET)

        _field_values = d.pop("fieldValues", UNSET)
        if _field_values is None:
            _field_values = null_as_unset(cls.__name__, "fieldValues")
        field_values: DocumentFieldValues | Unset
        if isinstance(_field_values, Unset):
            field_values = UNSET
        else:
            field_values = DocumentFieldValues.from_dict(_field_values)

        _valid_from = d.pop("validFrom", UNSET)
        if _valid_from is None:
            _valid_from = null_as_unset(cls.__name__, "validFrom")
        valid_from: datetime.datetime | Unset
        if isinstance(_valid_from, Unset):
            valid_from = UNSET
        else:
            valid_from = datetime.datetime.fromisoformat(_valid_from)

        _valid_to = d.pop("validTo", UNSET)
        if _valid_to is None:
            _valid_to = null_as_unset(cls.__name__, "validTo")
        valid_to: datetime.datetime | Unset
        if isinstance(_valid_to, Unset):
            valid_to = UNSET
        else:
            valid_to = datetime.datetime.fromisoformat(_valid_to)

        _created_at = d.pop("createdAt", UNSET)
        if _created_at is None:
            _created_at = null_as_unset(cls.__name__, "createdAt")
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _last_updated_at = d.pop("lastUpdatedAt", UNSET)
        if _last_updated_at is None:
            _last_updated_at = null_as_unset(cls.__name__, "lastUpdatedAt")
        last_updated_at: datetime.datetime | Unset
        if isinstance(_last_updated_at, Unset):
            last_updated_at = UNSET
        else:
            last_updated_at = datetime.datetime.fromisoformat(_last_updated_at)

        _comments = d.pop("comments", UNSET)
        if _comments is None:
            _comments = null_as_unset(cls.__name__, "comments")
        comments: list[Comment] | Unset = UNSET
        if _comments is not UNSET:
            comments = []
            for comments_item_data in _comments:
                comments_item = Comment.from_dict(comments_item_data)

                comments.append(comments_item)

        _sheets = d.pop("sheets", UNSET)
        if _sheets is None:
            _sheets = null_as_unset(cls.__name__, "sheets")
        sheets: list[Sheet] | Unset = UNSET
        if _sheets is not UNSET:
            sheets = []
            for sheets_item_data in _sheets:
                sheets_item = Sheet.from_dict(sheets_item_data)

                sheets.append(sheets_item)

        attachments_count = d.pop("attachmentsCount", UNSET)

        _field_restrictions = d.pop("fieldRestrictions", UNSET)
        if _field_restrictions is None:
            _field_restrictions = null_as_unset(cls.__name__, "fieldRestrictions")
        field_restrictions: FieldRestrictions | Unset
        if isinstance(_field_restrictions, Unset):
            field_restrictions = UNSET
        else:
            field_restrictions = FieldRestrictions.from_dict(_field_restrictions)

        _client_field_properties = d.pop("clientFieldProperties", UNSET)
        if _client_field_properties is None:
            _client_field_properties = null_as_unset(cls.__name__, "clientFieldProperties")
        client_field_properties: ClientFieldPropertiesObjectMap | Unset
        if isinstance(_client_field_properties, Unset):
            client_field_properties = UNSET
        else:
            client_field_properties = ClientFieldPropertiesObjectMap.from_dict(
                _client_field_properties
            )

        enriched_document = cls(
            object_type_name=object_type_name,
            object_type_id=object_type_id,
            object_type_version=object_type_version,
            id=id,
            display_label=display_label,
            field_values=field_values,
            valid_from=valid_from,
            valid_to=valid_to,
            created_at=created_at,
            last_updated_at=last_updated_at,
            comments=comments,
            sheets=sheets,
            attachments_count=attachments_count,
            field_restrictions=field_restrictions,
            client_field_properties=client_field_properties,
        )

        enriched_document.additional_properties = d
        return enriched_document

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties

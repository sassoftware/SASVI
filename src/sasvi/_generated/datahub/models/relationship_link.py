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
    from ..models.relationship_link_field_values import RelationshipLinkFieldValues
    from ..models.restricted_fields import RestrictedFields


T = TypeVar("T", bound="RelationshipLink")


@_attrs_define
class RelationshipLink:
    """A link between two documents as defined by a relationship type. If a field is masked, its value will not appear in
    the `fieldValues` object.

        Attributes:
            relationship_type_name (str | Unset): The name of the relationship type that defines this link.
            relationship_type_version (int | Unset): The internal Data Hub version of the relationship type.
            relationship_type_label (str | Unset): The display label for the relationship type.
            id (str | Unset): The ID of the link.
            qualified_type_name (str | Unset): The qualified name of the relationship type. Qualified names are in the
                format: fromObjectTypeName + "__" + relationshipTypeName.
            from_object_type_name (str | Unset): The entity type name for the "From" side of the relationship type.
            from_object_type_version (int | Unset): The internal Data Hub version for the entity type for the "From" side of
                the relationship type.
            from_object_id (str | Unset): The document ID for the "From" side of the relationship type.
            from_object_display_label (str | Unset): The display label for the document on the "From" side of the
                relationship type.
            to_object_type_name (str | Unset): The entity type name for the "To" side of the relationship type.
            to_object_type_version (int | Unset): The internal Data Hub version for the entity type for the "To" side of the
                relationship type.
            to_object_id (str | Unset): The document ID for the "To" side of the relationship type.
            to_object_display_label (str | Unset): The display label for the document on the "To" side of the relationship
                type.
            valid_from (datetime.datetime | Unset): The timestamp value that indicates the starting datetime for when the
                link is valid.
            valid_to (datetime.datetime | Unset): The timestamp value that indicates the ending datetime for when the link
                is valid.
            field_values (RelationshipLinkFieldValues | Unset): The values for the fields that are defined as the attributes
                of the link.
            restricted_fields (RestrictedFields | Unset): Represents all of the field restrictions of a data type as a map
                of field name to field restriction object. The keys of this map are strings representing field names. The value
                mapped by each key is the Field Restriction object containing all the field restrictions for the field with that
                name.
            created_at (datetime.datetime | Unset): The timestamp value that indicates when this link was created.
            last_updated_at (datetime.datetime | Unset): The timestamp value that indicates when this link was last
                modified.
            type_ (str | Unset): Data type that describes the link object. The value is always "DocumentLink".
    """

    relationship_type_name: str | Unset = UNSET
    relationship_type_version: int | Unset = UNSET
    relationship_type_label: str | Unset = UNSET
    id: str | Unset = UNSET
    qualified_type_name: str | Unset = UNSET
    from_object_type_name: str | Unset = UNSET
    from_object_type_version: int | Unset = UNSET
    from_object_id: str | Unset = UNSET
    from_object_display_label: str | Unset = UNSET
    to_object_type_name: str | Unset = UNSET
    to_object_type_version: int | Unset = UNSET
    to_object_id: str | Unset = UNSET
    to_object_display_label: str | Unset = UNSET
    valid_from: datetime.datetime | Unset = UNSET
    valid_to: datetime.datetime | Unset = UNSET
    field_values: RelationshipLinkFieldValues | Unset = UNSET
    restricted_fields: RestrictedFields | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    last_updated_at: datetime.datetime | Unset = UNSET
    type_: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        relationship_type_name = self.relationship_type_name

        relationship_type_version = self.relationship_type_version

        relationship_type_label = self.relationship_type_label

        id = self.id

        qualified_type_name = self.qualified_type_name

        from_object_type_name = self.from_object_type_name

        from_object_type_version = self.from_object_type_version

        from_object_id = self.from_object_id

        from_object_display_label = self.from_object_display_label

        to_object_type_name = self.to_object_type_name

        to_object_type_version = self.to_object_type_version

        to_object_id = self.to_object_id

        to_object_display_label = self.to_object_display_label

        valid_from: str | Unset = UNSET
        if not isinstance(self.valid_from, Unset):
            valid_from = self.valid_from.isoformat()

        valid_to: str | Unset = UNSET
        if not isinstance(self.valid_to, Unset):
            valid_to = self.valid_to.isoformat()

        field_values: dict[str, Any] | Unset = UNSET
        if not isinstance(self.field_values, Unset):
            field_values = self.field_values.to_dict()

        restricted_fields: dict[str, Any] | Unset = UNSET
        if not isinstance(self.restricted_fields, Unset):
            restricted_fields = self.restricted_fields.to_dict()

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        last_updated_at: str | Unset = UNSET
        if not isinstance(self.last_updated_at, Unset):
            last_updated_at = self.last_updated_at.isoformat()

        type_ = self.type_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if relationship_type_name is not UNSET:
            field_dict["relationshipTypeName"] = relationship_type_name
        if relationship_type_version is not UNSET:
            field_dict["relationshipTypeVersion"] = relationship_type_version
        if relationship_type_label is not UNSET:
            field_dict["relationshipTypeLabel"] = relationship_type_label
        if id is not UNSET:
            field_dict["id"] = id
        if qualified_type_name is not UNSET:
            field_dict["qualifiedTypeName"] = qualified_type_name
        if from_object_type_name is not UNSET:
            field_dict["fromObjectTypeName"] = from_object_type_name
        if from_object_type_version is not UNSET:
            field_dict["fromObjectTypeVersion"] = from_object_type_version
        if from_object_id is not UNSET:
            field_dict["fromObjectId"] = from_object_id
        if from_object_display_label is not UNSET:
            field_dict["fromObjectDisplayLabel"] = from_object_display_label
        if to_object_type_name is not UNSET:
            field_dict["toObjectTypeName"] = to_object_type_name
        if to_object_type_version is not UNSET:
            field_dict["toObjectTypeVersion"] = to_object_type_version
        if to_object_id is not UNSET:
            field_dict["toObjectId"] = to_object_id
        if to_object_display_label is not UNSET:
            field_dict["toObjectDisplayLabel"] = to_object_display_label
        if valid_from is not UNSET:
            field_dict["validFrom"] = valid_from
        if valid_to is not UNSET:
            field_dict["validTo"] = valid_to
        if field_values is not UNSET:
            field_dict["fieldValues"] = field_values
        if restricted_fields is not UNSET:
            field_dict["restrictedFields"] = restricted_fields
        if created_at is not UNSET:
            field_dict["createdAt"] = created_at
        if last_updated_at is not UNSET:
            field_dict["lastUpdatedAt"] = last_updated_at
        if type_ is not UNSET:
            field_dict["@type"] = type_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.relationship_link_field_values import (
            RelationshipLinkFieldValues,  # noqa: PLC0415
        )
        from ..models.restricted_fields import RestrictedFields  # noqa: PLC0415

        d = dict(src_dict)
        relationship_type_name = d.pop("relationshipTypeName", UNSET)

        relationship_type_version = d.pop("relationshipTypeVersion", UNSET)

        relationship_type_label = d.pop("relationshipTypeLabel", UNSET)

        id = d.pop("id", UNSET)

        qualified_type_name = d.pop("qualifiedTypeName", UNSET)

        from_object_type_name = d.pop("fromObjectTypeName", UNSET)

        from_object_type_version = d.pop("fromObjectTypeVersion", UNSET)

        from_object_id = d.pop("fromObjectId", UNSET)

        from_object_display_label = d.pop("fromObjectDisplayLabel", UNSET)

        to_object_type_name = d.pop("toObjectTypeName", UNSET)

        to_object_type_version = d.pop("toObjectTypeVersion", UNSET)

        to_object_id = d.pop("toObjectId", UNSET)

        to_object_display_label = d.pop("toObjectDisplayLabel", UNSET)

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

        _field_values = d.pop("fieldValues", UNSET)
        if _field_values is None:
            _field_values = null_as_unset(cls.__name__, "fieldValues")
        field_values: RelationshipLinkFieldValues | Unset
        if isinstance(_field_values, Unset):
            field_values = UNSET
        else:
            field_values = RelationshipLinkFieldValues.from_dict(_field_values)

        _restricted_fields = d.pop("restrictedFields", UNSET)
        if _restricted_fields is None:
            _restricted_fields = null_as_unset(cls.__name__, "restrictedFields")
        restricted_fields: RestrictedFields | Unset
        if isinstance(_restricted_fields, Unset):
            restricted_fields = UNSET
        else:
            restricted_fields = RestrictedFields.from_dict(_restricted_fields)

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

        type_ = d.pop("@type", UNSET)

        relationship_link = cls(
            relationship_type_name=relationship_type_name,
            relationship_type_version=relationship_type_version,
            relationship_type_label=relationship_type_label,
            id=id,
            qualified_type_name=qualified_type_name,
            from_object_type_name=from_object_type_name,
            from_object_type_version=from_object_type_version,
            from_object_id=from_object_id,
            from_object_display_label=from_object_display_label,
            to_object_type_name=to_object_type_name,
            to_object_type_version=to_object_type_version,
            to_object_id=to_object_id,
            to_object_display_label=to_object_display_label,
            valid_from=valid_from,
            valid_to=valid_to,
            field_values=field_values,
            restricted_fields=restricted_fields,
            created_at=created_at,
            last_updated_at=last_updated_at,
            type_=type_,
        )

        relationship_link.additional_properties = d
        return relationship_link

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

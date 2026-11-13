# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CountLinksResult")


@_attrs_define
class CountLinksResult:
    """This type represents an individual result from counting the relationship links for a document. The "linkCount"
    property contains the total number of links that were found for each type. There will be one entry for each "to"
    entity type. Note that if the relationship type is  heterogeneous, then the "from" entity type will have a value,
    but the "to" entity type will be null.

        Attributes:
            relationship_id (int | Unset): The id of the relationship type
            relationship_name (str | Unset): The name of the relationship type
            relationship_label (str | Unset): The localized name of the relationship type
            relationship_qualified_name (str | Unset): The full name of the relationship type, which is based on the "from"
                entity type and the relationship name
            relationship_reverse_name (str | Unset): The name of the relationship from the opposite perspective
            relationship_reverse_label (str | Unset): The label for the relationship from the opposite perspective
            from_entity_type_name (str | Unset): The type of the "from" entity type
            from_entity_type_label (str | Unset): The localized label for the "to" entity type
            to_entity_type_name (str | Unset): The type of the "to" entity type
            to_entity_type_label (str | Unset): The localized label for the "to" entity type
            link_count (int | Unset): The number of matching links that were found
    """

    relationship_id: int | Unset = UNSET
    relationship_name: str | Unset = UNSET
    relationship_label: str | Unset = UNSET
    relationship_qualified_name: str | Unset = UNSET
    relationship_reverse_name: str | Unset = UNSET
    relationship_reverse_label: str | Unset = UNSET
    from_entity_type_name: str | Unset = UNSET
    from_entity_type_label: str | Unset = UNSET
    to_entity_type_name: str | Unset = UNSET
    to_entity_type_label: str | Unset = UNSET
    link_count: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        relationship_id = self.relationship_id

        relationship_name = self.relationship_name

        relationship_label = self.relationship_label

        relationship_qualified_name = self.relationship_qualified_name

        relationship_reverse_name = self.relationship_reverse_name

        relationship_reverse_label = self.relationship_reverse_label

        from_entity_type_name = self.from_entity_type_name

        from_entity_type_label = self.from_entity_type_label

        to_entity_type_name = self.to_entity_type_name

        to_entity_type_label = self.to_entity_type_label

        link_count = self.link_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if relationship_id is not UNSET:
            field_dict["relationshipId"] = relationship_id
        if relationship_name is not UNSET:
            field_dict["relationshipName"] = relationship_name
        if relationship_label is not UNSET:
            field_dict["relationshipLabel"] = relationship_label
        if relationship_qualified_name is not UNSET:
            field_dict["relationshipQualifiedName"] = relationship_qualified_name
        if relationship_reverse_name is not UNSET:
            field_dict["relationshipReverseName"] = relationship_reverse_name
        if relationship_reverse_label is not UNSET:
            field_dict["relationshipReverseLabel"] = relationship_reverse_label
        if from_entity_type_name is not UNSET:
            field_dict["fromEntityTypeName"] = from_entity_type_name
        if from_entity_type_label is not UNSET:
            field_dict["fromEntityTypeLabel"] = from_entity_type_label
        if to_entity_type_name is not UNSET:
            field_dict["toEntityTypeName"] = to_entity_type_name
        if to_entity_type_label is not UNSET:
            field_dict["toEntityTypeLabel"] = to_entity_type_label
        if link_count is not UNSET:
            field_dict["linkCount"] = link_count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        relationship_id = d.pop("relationshipId", UNSET)

        relationship_name = d.pop("relationshipName", UNSET)

        relationship_label = d.pop("relationshipLabel", UNSET)

        relationship_qualified_name = d.pop("relationshipQualifiedName", UNSET)

        relationship_reverse_name = d.pop("relationshipReverseName", UNSET)

        relationship_reverse_label = d.pop("relationshipReverseLabel", UNSET)

        from_entity_type_name = d.pop("fromEntityTypeName", UNSET)

        from_entity_type_label = d.pop("fromEntityTypeLabel", UNSET)

        to_entity_type_name = d.pop("toEntityTypeName", UNSET)

        to_entity_type_label = d.pop("toEntityTypeLabel", UNSET)

        link_count = d.pop("linkCount", UNSET)

        count_links_result = cls(
            relationship_id=relationship_id,
            relationship_name=relationship_name,
            relationship_label=relationship_label,
            relationship_qualified_name=relationship_qualified_name,
            relationship_reverse_name=relationship_reverse_name,
            relationship_reverse_label=relationship_reverse_label,
            from_entity_type_name=from_entity_type_name,
            from_entity_type_label=from_entity_type_label,
            to_entity_type_name=to_entity_type_name,
            to_entity_type_label=to_entity_type_label,
            link_count=link_count,
        )

        count_links_result.additional_properties = d
        return count_links_result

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

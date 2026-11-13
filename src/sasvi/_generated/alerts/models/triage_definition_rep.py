# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.link import Link
    from ..models.triage_definition_rep_column_definitions_json_item import (
        TriageDefinitionRepColumnDefinitionsJsonItem,
    )


T = TypeVar("T", bound="TriageDefinitionRep")


@_attrs_define
class TriageDefinitionRep:
    """A triage definition representation.

    Attributes:
        triage_definition_id (str | Unset):
        triage_definition_name (str | Unset):
        triage_definition_description (str | Unset):
        default_sort_field_name (str | Unset):
        default_sort_order_code (str | Unset):
        default_filter_text (str | Unset):
        column_definitions_json (list[TriageDefinitionRepColumnDefinitionsJsonItem] | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        links (list[Link] | Unset):
    """

    triage_definition_id: str | Unset = UNSET
    triage_definition_name: str | Unset = UNSET
    triage_definition_description: str | Unset = UNSET
    default_sort_field_name: str | Unset = UNSET
    default_sort_order_code: str | Unset = UNSET
    default_filter_text: str | Unset = UNSET
    column_definitions_json: list[TriageDefinitionRepColumnDefinitionsJsonItem] | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        triage_definition_id = self.triage_definition_id

        triage_definition_name = self.triage_definition_name

        triage_definition_description = self.triage_definition_description

        default_sort_field_name = self.default_sort_field_name

        default_sort_order_code = self.default_sort_order_code

        default_filter_text = self.default_filter_text

        column_definitions_json: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.column_definitions_json, Unset):
            column_definitions_json = []
            for column_definitions_json_item_data in self.column_definitions_json:
                column_definitions_json_item = column_definitions_json_item_data.to_dict()
                column_definitions_json.append(column_definitions_json_item)

        creation_time_stamp = self.creation_time_stamp

        modified_time_stamp = self.modified_time_stamp

        created_by = self.created_by

        modified_by = self.modified_by

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if triage_definition_id is not UNSET:
            field_dict["triageDefinitionId"] = triage_definition_id
        if triage_definition_name is not UNSET:
            field_dict["triageDefinitionName"] = triage_definition_name
        if triage_definition_description is not UNSET:
            field_dict["triageDefinitionDescription"] = triage_definition_description
        if default_sort_field_name is not UNSET:
            field_dict["defaultSortFieldName"] = default_sort_field_name
        if default_sort_order_code is not UNSET:
            field_dict["defaultSortOrderCode"] = default_sort_order_code
        if default_filter_text is not UNSET:
            field_dict["defaultFilterText"] = default_filter_text
        if column_definitions_json is not UNSET:
            field_dict["columnDefinitionsJson"] = column_definitions_json
        if creation_time_stamp is not UNSET:
            field_dict["creationTimeStamp"] = creation_time_stamp
        if modified_time_stamp is not UNSET:
            field_dict["modifiedTimeStamp"] = modified_time_stamp
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if modified_by is not UNSET:
            field_dict["modifiedBy"] = modified_by
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415
        from ..models.triage_definition_rep_column_definitions_json_item import (
            TriageDefinitionRepColumnDefinitionsJsonItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        triage_definition_id = d.pop("triageDefinitionId", UNSET)

        triage_definition_name = d.pop("triageDefinitionName", UNSET)

        triage_definition_description = d.pop("triageDefinitionDescription", UNSET)

        default_sort_field_name = d.pop("defaultSortFieldName", UNSET)

        default_sort_order_code = d.pop("defaultSortOrderCode", UNSET)

        default_filter_text = d.pop("defaultFilterText", UNSET)

        _column_definitions_json = d.pop("columnDefinitionsJson", UNSET)
        if _column_definitions_json is None:
            _column_definitions_json = null_as_unset(cls.__name__, "columnDefinitionsJson")
        column_definitions_json: list[TriageDefinitionRepColumnDefinitionsJsonItem] | Unset = UNSET
        if _column_definitions_json is not UNSET:
            column_definitions_json = []
            for column_definitions_json_item_data in _column_definitions_json:
                column_definitions_json_item = (
                    TriageDefinitionRepColumnDefinitionsJsonItem.from_dict(
                        column_definitions_json_item_data
                    )
                )

                column_definitions_json.append(column_definitions_json_item)

        creation_time_stamp = d.pop("creationTimeStamp", UNSET)

        modified_time_stamp = d.pop("modifiedTimeStamp", UNSET)

        created_by = d.pop("createdBy", UNSET)

        modified_by = d.pop("modifiedBy", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        triage_definition_rep = cls(
            triage_definition_id=triage_definition_id,
            triage_definition_name=triage_definition_name,
            triage_definition_description=triage_definition_description,
            default_sort_field_name=default_sort_field_name,
            default_sort_order_code=default_sort_order_code,
            default_filter_text=default_filter_text,
            column_definitions_json=column_definitions_json,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            links=links,
        )

        triage_definition_rep.additional_properties = d
        return triage_definition_rep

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

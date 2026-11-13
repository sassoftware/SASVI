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


T = TypeVar("T", bound="EnrichmentFieldRep")


@_attrs_define
class EnrichmentFieldRep:
    """An enrichment field representation.

    Attributes:
        enrichment_field_id (str | Unset):
        enrichment_field_name (str | Unset):
        enrichment_field_header (str | Unset):
        enrichment_field_label (str | Unset):
        enrichment_field_description (str | Unset):
        enrichment_field_id_data_type_code (str | Unset):
        solution_id (str | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        links (list[Link] | Unset):
    """

    enrichment_field_id: str | Unset = UNSET
    enrichment_field_name: str | Unset = UNSET
    enrichment_field_header: str | Unset = UNSET
    enrichment_field_label: str | Unset = UNSET
    enrichment_field_description: str | Unset = UNSET
    enrichment_field_id_data_type_code: str | Unset = UNSET
    solution_id: str | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enrichment_field_id = self.enrichment_field_id

        enrichment_field_name = self.enrichment_field_name

        enrichment_field_header = self.enrichment_field_header

        enrichment_field_label = self.enrichment_field_label

        enrichment_field_description = self.enrichment_field_description

        enrichment_field_id_data_type_code = self.enrichment_field_id_data_type_code

        solution_id = self.solution_id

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
        if enrichment_field_id is not UNSET:
            field_dict["enrichmentFieldId"] = enrichment_field_id
        if enrichment_field_name is not UNSET:
            field_dict["enrichmentFieldName"] = enrichment_field_name
        if enrichment_field_header is not UNSET:
            field_dict["enrichmentFieldHeader"] = enrichment_field_header
        if enrichment_field_label is not UNSET:
            field_dict["enrichmentFieldLabel"] = enrichment_field_label
        if enrichment_field_description is not UNSET:
            field_dict["enrichmentFieldDescription"] = enrichment_field_description
        if enrichment_field_id_data_type_code is not UNSET:
            field_dict["enrichmentFieldIdDataTypeCode"] = enrichment_field_id_data_type_code
        if solution_id is not UNSET:
            field_dict["solutionId"] = solution_id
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

        d = dict(src_dict)
        enrichment_field_id = d.pop("enrichmentFieldId", UNSET)

        enrichment_field_name = d.pop("enrichmentFieldName", UNSET)

        enrichment_field_header = d.pop("enrichmentFieldHeader", UNSET)

        enrichment_field_label = d.pop("enrichmentFieldLabel", UNSET)

        enrichment_field_description = d.pop("enrichmentFieldDescription", UNSET)

        enrichment_field_id_data_type_code = d.pop("enrichmentFieldIdDataTypeCode", UNSET)

        solution_id = d.pop("solutionId", UNSET)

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

        enrichment_field_rep = cls(
            enrichment_field_id=enrichment_field_id,
            enrichment_field_name=enrichment_field_name,
            enrichment_field_header=enrichment_field_header,
            enrichment_field_label=enrichment_field_label,
            enrichment_field_description=enrichment_field_description,
            enrichment_field_id_data_type_code=enrichment_field_id_data_type_code,
            solution_id=solution_id,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            links=links,
        )

        enrichment_field_rep.additional_properties = d
        return enrichment_field_rep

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

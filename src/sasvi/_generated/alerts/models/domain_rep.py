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
    from ..models.domain_rep_sfe_disposition_reason_productivity_mapping_json import (
        DomainRepSfeDispositionReasonProductivityMappingJson,
    )
    from ..models.link import Link


T = TypeVar("T", bound="DomainRep")


@_attrs_define
class DomainRep:
    """A domain representation.

    Attributes:
        domain_id (str | Unset):
        domain_name (str | Unset):
        domain_description (str | Unset):
        score_aggregation_policy (str | Unset):
        user_created_domain (bool | Unset):
        assignment_enabled_flag (bool | Unset):
        disposition_reason_reference_table_name (str | Unset):
        default_manual_alert_score (int | Unset):
        default_alert_score (int | Unset):
        solution_id (str | Unset):
        prompt_for_sfe_reason_code (bool | Unset):
        suppress_queue_id (str | Unset):
        sfe_disposition_reason_productivity_mapping_json (DomainRepSfeDispositionReasonProductivityMappingJson | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        links (list[Link] | Unset):
    """

    domain_id: str | Unset = UNSET
    domain_name: str | Unset = UNSET
    domain_description: str | Unset = UNSET
    score_aggregation_policy: str | Unset = UNSET
    user_created_domain: bool | Unset = UNSET
    assignment_enabled_flag: bool | Unset = UNSET
    disposition_reason_reference_table_name: str | Unset = UNSET
    default_manual_alert_score: int | Unset = UNSET
    default_alert_score: int | Unset = UNSET
    solution_id: str | Unset = UNSET
    prompt_for_sfe_reason_code: bool | Unset = UNSET
    suppress_queue_id: str | Unset = UNSET
    sfe_disposition_reason_productivity_mapping_json: (
        DomainRepSfeDispositionReasonProductivityMappingJson | Unset
    ) = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain_id = self.domain_id

        domain_name = self.domain_name

        domain_description = self.domain_description

        score_aggregation_policy = self.score_aggregation_policy

        user_created_domain = self.user_created_domain

        assignment_enabled_flag = self.assignment_enabled_flag

        disposition_reason_reference_table_name = self.disposition_reason_reference_table_name

        default_manual_alert_score = self.default_manual_alert_score

        default_alert_score = self.default_alert_score

        solution_id = self.solution_id

        prompt_for_sfe_reason_code = self.prompt_for_sfe_reason_code

        suppress_queue_id = self.suppress_queue_id

        sfe_disposition_reason_productivity_mapping_json: dict[str, Any] | Unset = UNSET
        if not isinstance(self.sfe_disposition_reason_productivity_mapping_json, Unset):
            sfe_disposition_reason_productivity_mapping_json = (
                self.sfe_disposition_reason_productivity_mapping_json.to_dict()
            )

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
        if domain_id is not UNSET:
            field_dict["domainId"] = domain_id
        if domain_name is not UNSET:
            field_dict["domainName"] = domain_name
        if domain_description is not UNSET:
            field_dict["domainDescription"] = domain_description
        if score_aggregation_policy is not UNSET:
            field_dict["scoreAggregationPolicy"] = score_aggregation_policy
        if user_created_domain is not UNSET:
            field_dict["userCreatedDomain"] = user_created_domain
        if assignment_enabled_flag is not UNSET:
            field_dict["assignmentEnabledFlag"] = assignment_enabled_flag
        if disposition_reason_reference_table_name is not UNSET:
            field_dict["dispositionReasonReferenceTableName"] = (
                disposition_reason_reference_table_name
            )
        if default_manual_alert_score is not UNSET:
            field_dict["defaultManualAlertScore"] = default_manual_alert_score
        if default_alert_score is not UNSET:
            field_dict["defaultAlertScore"] = default_alert_score
        if solution_id is not UNSET:
            field_dict["solutionId"] = solution_id
        if prompt_for_sfe_reason_code is not UNSET:
            field_dict["promptForSFEReasonCode"] = prompt_for_sfe_reason_code
        if suppress_queue_id is not UNSET:
            field_dict["suppressQueueId"] = suppress_queue_id
        if sfe_disposition_reason_productivity_mapping_json is not UNSET:
            field_dict["sfeDispositionReasonProductivityMappingJson"] = (
                sfe_disposition_reason_productivity_mapping_json
            )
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
        from ..models.domain_rep_sfe_disposition_reason_productivity_mapping_json import (
            DomainRepSfeDispositionReasonProductivityMappingJson,  # noqa: PLC0415
        )
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        domain_id = d.pop("domainId", UNSET)

        domain_name = d.pop("domainName", UNSET)

        domain_description = d.pop("domainDescription", UNSET)

        score_aggregation_policy = d.pop("scoreAggregationPolicy", UNSET)

        user_created_domain = d.pop("userCreatedDomain", UNSET)

        assignment_enabled_flag = d.pop("assignmentEnabledFlag", UNSET)

        disposition_reason_reference_table_name = d.pop(
            "dispositionReasonReferenceTableName", UNSET
        )

        default_manual_alert_score = d.pop("defaultManualAlertScore", UNSET)

        default_alert_score = d.pop("defaultAlertScore", UNSET)

        solution_id = d.pop("solutionId", UNSET)

        prompt_for_sfe_reason_code = d.pop("promptForSFEReasonCode", UNSET)

        suppress_queue_id = d.pop("suppressQueueId", UNSET)

        _sfe_disposition_reason_productivity_mapping_json = d.pop(
            "sfeDispositionReasonProductivityMappingJson", UNSET
        )
        if _sfe_disposition_reason_productivity_mapping_json is None:
            _sfe_disposition_reason_productivity_mapping_json = null_as_unset(cls.__name__, "sfeDispositionReasonProductivityMappingJson")
        sfe_disposition_reason_productivity_mapping_json: (
            DomainRepSfeDispositionReasonProductivityMappingJson | Unset
        )
        if isinstance(_sfe_disposition_reason_productivity_mapping_json, Unset):
            sfe_disposition_reason_productivity_mapping_json = UNSET
        else:
            sfe_disposition_reason_productivity_mapping_json = (
                DomainRepSfeDispositionReasonProductivityMappingJson.from_dict(
                    _sfe_disposition_reason_productivity_mapping_json
                )
            )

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

        domain_rep = cls(
            domain_id=domain_id,
            domain_name=domain_name,
            domain_description=domain_description,
            score_aggregation_policy=score_aggregation_policy,
            user_created_domain=user_created_domain,
            assignment_enabled_flag=assignment_enabled_flag,
            disposition_reason_reference_table_name=disposition_reason_reference_table_name,
            default_manual_alert_score=default_manual_alert_score,
            default_alert_score=default_alert_score,
            solution_id=solution_id,
            prompt_for_sfe_reason_code=prompt_for_sfe_reason_code,
            suppress_queue_id=suppress_queue_id,
            sfe_disposition_reason_productivity_mapping_json=sfe_disposition_reason_productivity_mapping_json,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            links=links,
        )

        domain_rep.additional_properties = d
        return domain_rep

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

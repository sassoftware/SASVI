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
    from ..models.dispositionqueue_rep import DispositionqueueRep
    from ..models.link import Link


T = TypeVar("T", bound="AlertDispositionRep")


@_attrs_define
class AlertDispositionRep:
    """An alert disposition representation.

    Attributes:
        alert_disposition_id (str | Unset):
        alert_disposition_name (str | Unset):
        alert_disposition_description (str | Unset):
        alert_disposition_resolution_code (str | Unset):
        auto_close_days (int | Unset):
        reroute_queue_prompt_flag (bool | Unset):
        reroute_queue_id (str | Unset):
        auto_activate_minutes (int | Unset):
        auto_activate_days (int | Unset):
        auto_activate_score (int | Unset):
        auto_activate_delta (int | Unset):
        auto_activate_percent (int | Unset):
        rest_url (str | Unset):
        rest_page_template (str | Unset):
        document_type (str | Unset):
        document_type_id (int | Unset):
        relationship_name (str | Unset):
        relationship_type_id (int | Unset):
        scenario_disposition_prompt_flag (bool | Unset):
        grid_display_flag (bool | Unset):
        display_order (int | Unset):
        logical_delete_flag (bool | Unset):
        prompt_for_note_flag (bool | Unset):
        generate_comment_flag (bool | Unset):
        comment_template (str | Unset):
        comment_category (str | Unset):
        scenario_productivity_code (str | Unset):
        queues (list[DispositionqueueRep] | Unset):
        prompt_for_reason_flag (bool | Unset):
        solution_id (str | Unset):
        automation_compatible (bool | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        links (list[Link] | Unset):
    """

    alert_disposition_id: str | Unset = UNSET
    alert_disposition_name: str | Unset = UNSET
    alert_disposition_description: str | Unset = UNSET
    alert_disposition_resolution_code: str | Unset = UNSET
    auto_close_days: int | Unset = UNSET
    reroute_queue_prompt_flag: bool | Unset = UNSET
    reroute_queue_id: str | Unset = UNSET
    auto_activate_minutes: int | Unset = UNSET
    auto_activate_days: int | Unset = UNSET
    auto_activate_score: int | Unset = UNSET
    auto_activate_delta: int | Unset = UNSET
    auto_activate_percent: int | Unset = UNSET
    rest_url: str | Unset = UNSET
    rest_page_template: str | Unset = UNSET
    document_type: str | Unset = UNSET
    document_type_id: int | Unset = UNSET
    relationship_name: str | Unset = UNSET
    relationship_type_id: int | Unset = UNSET
    scenario_disposition_prompt_flag: bool | Unset = UNSET
    grid_display_flag: bool | Unset = UNSET
    display_order: int | Unset = UNSET
    logical_delete_flag: bool | Unset = UNSET
    prompt_for_note_flag: bool | Unset = UNSET
    generate_comment_flag: bool | Unset = UNSET
    comment_template: str | Unset = UNSET
    comment_category: str | Unset = UNSET
    scenario_productivity_code: str | Unset = UNSET
    queues: list[DispositionqueueRep] | Unset = UNSET
    prompt_for_reason_flag: bool | Unset = UNSET
    solution_id: str | Unset = UNSET
    automation_compatible: bool | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        alert_disposition_id = self.alert_disposition_id

        alert_disposition_name = self.alert_disposition_name

        alert_disposition_description = self.alert_disposition_description

        alert_disposition_resolution_code = self.alert_disposition_resolution_code

        auto_close_days = self.auto_close_days

        reroute_queue_prompt_flag = self.reroute_queue_prompt_flag

        reroute_queue_id = self.reroute_queue_id

        auto_activate_minutes = self.auto_activate_minutes

        auto_activate_days = self.auto_activate_days

        auto_activate_score = self.auto_activate_score

        auto_activate_delta = self.auto_activate_delta

        auto_activate_percent = self.auto_activate_percent

        rest_url = self.rest_url

        rest_page_template = self.rest_page_template

        document_type = self.document_type

        document_type_id = self.document_type_id

        relationship_name = self.relationship_name

        relationship_type_id = self.relationship_type_id

        scenario_disposition_prompt_flag = self.scenario_disposition_prompt_flag

        grid_display_flag = self.grid_display_flag

        display_order = self.display_order

        logical_delete_flag = self.logical_delete_flag

        prompt_for_note_flag = self.prompt_for_note_flag

        generate_comment_flag = self.generate_comment_flag

        comment_template = self.comment_template

        comment_category = self.comment_category

        scenario_productivity_code = self.scenario_productivity_code

        queues: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.queues, Unset):
            queues = []
            for queues_item_data in self.queues:
                queues_item = queues_item_data.to_dict()
                queues.append(queues_item)

        prompt_for_reason_flag = self.prompt_for_reason_flag

        solution_id = self.solution_id

        automation_compatible = self.automation_compatible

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
        if alert_disposition_id is not UNSET:
            field_dict["alertDispositionId"] = alert_disposition_id
        if alert_disposition_name is not UNSET:
            field_dict["alertDispositionName"] = alert_disposition_name
        if alert_disposition_description is not UNSET:
            field_dict["alertDispositionDescription"] = alert_disposition_description
        if alert_disposition_resolution_code is not UNSET:
            field_dict["alertDispositionResolutionCode"] = alert_disposition_resolution_code
        if auto_close_days is not UNSET:
            field_dict["autoCloseDays"] = auto_close_days
        if reroute_queue_prompt_flag is not UNSET:
            field_dict["rerouteQueuePromptFlag"] = reroute_queue_prompt_flag
        if reroute_queue_id is not UNSET:
            field_dict["rerouteQueueId"] = reroute_queue_id
        if auto_activate_minutes is not UNSET:
            field_dict["autoActivateMinutes"] = auto_activate_minutes
        if auto_activate_days is not UNSET:
            field_dict["autoActivateDays"] = auto_activate_days
        if auto_activate_score is not UNSET:
            field_dict["autoActivateScore"] = auto_activate_score
        if auto_activate_delta is not UNSET:
            field_dict["autoActivateDelta"] = auto_activate_delta
        if auto_activate_percent is not UNSET:
            field_dict["autoActivatePercent"] = auto_activate_percent
        if rest_url is not UNSET:
            field_dict["restUrl"] = rest_url
        if rest_page_template is not UNSET:
            field_dict["restPageTemplate"] = rest_page_template
        if document_type is not UNSET:
            field_dict["documentType"] = document_type
        if document_type_id is not UNSET:
            field_dict["documentTypeId"] = document_type_id
        if relationship_name is not UNSET:
            field_dict["relationshipName"] = relationship_name
        if relationship_type_id is not UNSET:
            field_dict["relationshipTypeId"] = relationship_type_id
        if scenario_disposition_prompt_flag is not UNSET:
            field_dict["scenarioDispositionPromptFlag"] = scenario_disposition_prompt_flag
        if grid_display_flag is not UNSET:
            field_dict["gridDisplayFlag"] = grid_display_flag
        if display_order is not UNSET:
            field_dict["displayOrder"] = display_order
        if logical_delete_flag is not UNSET:
            field_dict["logicalDeleteFlag"] = logical_delete_flag
        if prompt_for_note_flag is not UNSET:
            field_dict["promptForNoteFlag"] = prompt_for_note_flag
        if generate_comment_flag is not UNSET:
            field_dict["generateCommentFlag"] = generate_comment_flag
        if comment_template is not UNSET:
            field_dict["commentTemplate"] = comment_template
        if comment_category is not UNSET:
            field_dict["commentCategory"] = comment_category
        if scenario_productivity_code is not UNSET:
            field_dict["scenarioProductivityCode"] = scenario_productivity_code
        if queues is not UNSET:
            field_dict["queues"] = queues
        if prompt_for_reason_flag is not UNSET:
            field_dict["promptForReasonFlag"] = prompt_for_reason_flag
        if solution_id is not UNSET:
            field_dict["solutionId"] = solution_id
        if automation_compatible is not UNSET:
            field_dict["automationCompatible"] = automation_compatible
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
        from ..models.dispositionqueue_rep import DispositionqueueRep  # noqa: PLC0415
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        alert_disposition_id = d.pop("alertDispositionId", UNSET)

        alert_disposition_name = d.pop("alertDispositionName", UNSET)

        alert_disposition_description = d.pop("alertDispositionDescription", UNSET)

        alert_disposition_resolution_code = d.pop("alertDispositionResolutionCode", UNSET)

        auto_close_days = d.pop("autoCloseDays", UNSET)

        reroute_queue_prompt_flag = d.pop("rerouteQueuePromptFlag", UNSET)

        reroute_queue_id = d.pop("rerouteQueueId", UNSET)

        auto_activate_minutes = d.pop("autoActivateMinutes", UNSET)

        auto_activate_days = d.pop("autoActivateDays", UNSET)

        auto_activate_score = d.pop("autoActivateScore", UNSET)

        auto_activate_delta = d.pop("autoActivateDelta", UNSET)

        auto_activate_percent = d.pop("autoActivatePercent", UNSET)

        rest_url = d.pop("restUrl", UNSET)

        rest_page_template = d.pop("restPageTemplate", UNSET)

        document_type = d.pop("documentType", UNSET)

        document_type_id = d.pop("documentTypeId", UNSET)

        relationship_name = d.pop("relationshipName", UNSET)

        relationship_type_id = d.pop("relationshipTypeId", UNSET)

        scenario_disposition_prompt_flag = d.pop("scenarioDispositionPromptFlag", UNSET)

        grid_display_flag = d.pop("gridDisplayFlag", UNSET)

        display_order = d.pop("displayOrder", UNSET)

        logical_delete_flag = d.pop("logicalDeleteFlag", UNSET)

        prompt_for_note_flag = d.pop("promptForNoteFlag", UNSET)

        generate_comment_flag = d.pop("generateCommentFlag", UNSET)

        comment_template = d.pop("commentTemplate", UNSET)

        comment_category = d.pop("commentCategory", UNSET)

        scenario_productivity_code = d.pop("scenarioProductivityCode", UNSET)

        _queues = d.pop("queues", UNSET)
        if _queues is None:
            _queues = null_as_unset(cls.__name__, "queues")
        queues: list[DispositionqueueRep] | Unset = UNSET
        if _queues is not UNSET:
            queues = []
            for queues_item_data in _queues:
                queues_item = DispositionqueueRep.from_dict(queues_item_data)

                queues.append(queues_item)

        prompt_for_reason_flag = d.pop("promptForReasonFlag", UNSET)

        solution_id = d.pop("solutionId", UNSET)

        automation_compatible = d.pop("automationCompatible", UNSET)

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

        alert_disposition_rep = cls(
            alert_disposition_id=alert_disposition_id,
            alert_disposition_name=alert_disposition_name,
            alert_disposition_description=alert_disposition_description,
            alert_disposition_resolution_code=alert_disposition_resolution_code,
            auto_close_days=auto_close_days,
            reroute_queue_prompt_flag=reroute_queue_prompt_flag,
            reroute_queue_id=reroute_queue_id,
            auto_activate_minutes=auto_activate_minutes,
            auto_activate_days=auto_activate_days,
            auto_activate_score=auto_activate_score,
            auto_activate_delta=auto_activate_delta,
            auto_activate_percent=auto_activate_percent,
            rest_url=rest_url,
            rest_page_template=rest_page_template,
            document_type=document_type,
            document_type_id=document_type_id,
            relationship_name=relationship_name,
            relationship_type_id=relationship_type_id,
            scenario_disposition_prompt_flag=scenario_disposition_prompt_flag,
            grid_display_flag=grid_display_flag,
            display_order=display_order,
            logical_delete_flag=logical_delete_flag,
            prompt_for_note_flag=prompt_for_note_flag,
            generate_comment_flag=generate_comment_flag,
            comment_template=comment_template,
            comment_category=comment_category,
            scenario_productivity_code=scenario_productivity_code,
            queues=queues,
            prompt_for_reason_flag=prompt_for_reason_flag,
            solution_id=solution_id,
            automation_compatible=automation_compatible,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            links=links,
        )

        alert_disposition_rep.additional_properties = d
        return alert_disposition_rep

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

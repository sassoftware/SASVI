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
    from ..models.queue_rep import QueueRep
    from ..models.triage_definition_rep import TriageDefinitionRep


T = TypeVar("T", bound="StrategyRep")


@_attrs_define
class StrategyRep:
    """A strategy representation.

    Attributes:
        domain_id (str | Unset):
        strategy_id (str | Unset):
        strategy_name (str | Unset):
        strategy_description (str | Unset):
        user_created_strategy (bool | Unset):
        strategy_priority (int | Unset):
        strategy_status (str | Unset):
        presentation_mode (str | Unset):
        auto_service_type (str | Unset):
        all_users (bool | Unset):
        group_id (str | Unset):
        disp_url_template (str | Unset):
        disp_document_type_name (str | Unset):
        disp_document_type_id (int | Unset):
        score_range_low (int | Unset):
        score_range_high (int | Unset):
        triage_definition_id (str | Unset):
        triage_definition (TriageDefinitionRep | Unset): A triage definition representation.
        generate_workspace (bool | Unset):
        workspace_level (int | Unset):
        solution_id (str | Unset):
        queues (list[QueueRep] | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        links (list[Link] | Unset):
    """

    domain_id: str | Unset = UNSET
    strategy_id: str | Unset = UNSET
    strategy_name: str | Unset = UNSET
    strategy_description: str | Unset = UNSET
    user_created_strategy: bool | Unset = UNSET
    strategy_priority: int | Unset = UNSET
    strategy_status: str | Unset = UNSET
    presentation_mode: str | Unset = UNSET
    auto_service_type: str | Unset = UNSET
    all_users: bool | Unset = UNSET
    group_id: str | Unset = UNSET
    disp_url_template: str | Unset = UNSET
    disp_document_type_name: str | Unset = UNSET
    disp_document_type_id: int | Unset = UNSET
    score_range_low: int | Unset = UNSET
    score_range_high: int | Unset = UNSET
    triage_definition_id: str | Unset = UNSET
    triage_definition: TriageDefinitionRep | Unset = UNSET
    generate_workspace: bool | Unset = UNSET
    workspace_level: int | Unset = UNSET
    solution_id: str | Unset = UNSET
    queues: list[QueueRep] | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain_id = self.domain_id

        strategy_id = self.strategy_id

        strategy_name = self.strategy_name

        strategy_description = self.strategy_description

        user_created_strategy = self.user_created_strategy

        strategy_priority = self.strategy_priority

        strategy_status = self.strategy_status

        presentation_mode = self.presentation_mode

        auto_service_type = self.auto_service_type

        all_users = self.all_users

        group_id = self.group_id

        disp_url_template = self.disp_url_template

        disp_document_type_name = self.disp_document_type_name

        disp_document_type_id = self.disp_document_type_id

        score_range_low = self.score_range_low

        score_range_high = self.score_range_high

        triage_definition_id = self.triage_definition_id

        triage_definition: dict[str, Any] | Unset = UNSET
        if not isinstance(self.triage_definition, Unset):
            triage_definition = self.triage_definition.to_dict()

        generate_workspace = self.generate_workspace

        workspace_level = self.workspace_level

        solution_id = self.solution_id

        queues: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.queues, Unset):
            queues = []
            for queues_item_data in self.queues:
                queues_item = queues_item_data.to_dict()
                queues.append(queues_item)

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
        if strategy_id is not UNSET:
            field_dict["strategyId"] = strategy_id
        if strategy_name is not UNSET:
            field_dict["strategyName"] = strategy_name
        if strategy_description is not UNSET:
            field_dict["strategyDescription"] = strategy_description
        if user_created_strategy is not UNSET:
            field_dict["userCreatedStrategy"] = user_created_strategy
        if strategy_priority is not UNSET:
            field_dict["strategyPriority"] = strategy_priority
        if strategy_status is not UNSET:
            field_dict["strategyStatus"] = strategy_status
        if presentation_mode is not UNSET:
            field_dict["presentationMode"] = presentation_mode
        if auto_service_type is not UNSET:
            field_dict["autoServiceType"] = auto_service_type
        if all_users is not UNSET:
            field_dict["allUsers"] = all_users
        if group_id is not UNSET:
            field_dict["groupId"] = group_id
        if disp_url_template is not UNSET:
            field_dict["dispUrlTemplate"] = disp_url_template
        if disp_document_type_name is not UNSET:
            field_dict["dispDocumentTypeName"] = disp_document_type_name
        if disp_document_type_id is not UNSET:
            field_dict["dispDocumentTypeId"] = disp_document_type_id
        if score_range_low is not UNSET:
            field_dict["scoreRangeLow"] = score_range_low
        if score_range_high is not UNSET:
            field_dict["scoreRangeHigh"] = score_range_high
        if triage_definition_id is not UNSET:
            field_dict["triageDefinitionId"] = triage_definition_id
        if triage_definition is not UNSET:
            field_dict["triageDefinition"] = triage_definition
        if generate_workspace is not UNSET:
            field_dict["generateWorkspace"] = generate_workspace
        if workspace_level is not UNSET:
            field_dict["workspaceLevel"] = workspace_level
        if solution_id is not UNSET:
            field_dict["solutionId"] = solution_id
        if queues is not UNSET:
            field_dict["queues"] = queues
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
        from ..models.queue_rep import QueueRep  # noqa: PLC0415
        from ..models.triage_definition_rep import TriageDefinitionRep  # noqa: PLC0415

        d = dict(src_dict)
        domain_id = d.pop("domainId", UNSET)

        strategy_id = d.pop("strategyId", UNSET)

        strategy_name = d.pop("strategyName", UNSET)

        strategy_description = d.pop("strategyDescription", UNSET)

        user_created_strategy = d.pop("userCreatedStrategy", UNSET)

        strategy_priority = d.pop("strategyPriority", UNSET)

        strategy_status = d.pop("strategyStatus", UNSET)

        presentation_mode = d.pop("presentationMode", UNSET)

        auto_service_type = d.pop("autoServiceType", UNSET)

        all_users = d.pop("allUsers", UNSET)

        group_id = d.pop("groupId", UNSET)

        disp_url_template = d.pop("dispUrlTemplate", UNSET)

        disp_document_type_name = d.pop("dispDocumentTypeName", UNSET)

        disp_document_type_id = d.pop("dispDocumentTypeId", UNSET)

        score_range_low = d.pop("scoreRangeLow", UNSET)

        score_range_high = d.pop("scoreRangeHigh", UNSET)

        triage_definition_id = d.pop("triageDefinitionId", UNSET)

        _triage_definition = d.pop("triageDefinition", UNSET)
        if _triage_definition is None:
            _triage_definition = null_as_unset(cls.__name__, "triageDefinition")
        triage_definition: TriageDefinitionRep | Unset
        if isinstance(_triage_definition, Unset):
            triage_definition = UNSET
        else:
            triage_definition = TriageDefinitionRep.from_dict(_triage_definition)

        generate_workspace = d.pop("generateWorkspace", UNSET)

        workspace_level = d.pop("workspaceLevel", UNSET)

        solution_id = d.pop("solutionId", UNSET)

        _queues = d.pop("queues", UNSET)
        if _queues is None:
            _queues = null_as_unset(cls.__name__, "queues")
        queues: list[QueueRep] | Unset = UNSET
        if _queues is not UNSET:
            queues = []
            for queues_item_data in _queues:
                queues_item = QueueRep.from_dict(queues_item_data)

                queues.append(queues_item)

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

        strategy_rep = cls(
            domain_id=domain_id,
            strategy_id=strategy_id,
            strategy_name=strategy_name,
            strategy_description=strategy_description,
            user_created_strategy=user_created_strategy,
            strategy_priority=strategy_priority,
            strategy_status=strategy_status,
            presentation_mode=presentation_mode,
            auto_service_type=auto_service_type,
            all_users=all_users,
            group_id=group_id,
            disp_url_template=disp_url_template,
            disp_document_type_name=disp_document_type_name,
            disp_document_type_id=disp_document_type_id,
            score_range_low=score_range_low,
            score_range_high=score_range_high,
            triage_definition_id=triage_definition_id,
            triage_definition=triage_definition,
            generate_workspace=generate_workspace,
            workspace_level=workspace_level,
            solution_id=solution_id,
            queues=queues,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            links=links,
        )

        strategy_rep.additional_properties = d
        return strategy_rep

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

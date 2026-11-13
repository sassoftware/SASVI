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
    from ..models.logic_expression_rep import LogicExpressionRep


T = TypeVar("T", bound="RoutingRuleRep")


@_attrs_define
class RoutingRuleRep:
    """A routing rule representation.

    Attributes:
        routing_rule_id (str | Unset):
        queue_id (str | Unset):
        routing_rule_name (str | Unset):
        routing_rule_description (str | Unset):
        user_created_routing_rule_flag (bool | Unset):
        routing_rule_priority (int | Unset):
        routing_rule_status_code (str | Unset):
        disjunction_flag (bool | Unset):
        logic_expressions (list[LogicExpressionRep] | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        links (list[Link] | Unset):
    """

    routing_rule_id: str | Unset = UNSET
    queue_id: str | Unset = UNSET
    routing_rule_name: str | Unset = UNSET
    routing_rule_description: str | Unset = UNSET
    user_created_routing_rule_flag: bool | Unset = UNSET
    routing_rule_priority: int | Unset = UNSET
    routing_rule_status_code: str | Unset = UNSET
    disjunction_flag: bool | Unset = UNSET
    logic_expressions: list[LogicExpressionRep] | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        routing_rule_id = self.routing_rule_id

        queue_id = self.queue_id

        routing_rule_name = self.routing_rule_name

        routing_rule_description = self.routing_rule_description

        user_created_routing_rule_flag = self.user_created_routing_rule_flag

        routing_rule_priority = self.routing_rule_priority

        routing_rule_status_code = self.routing_rule_status_code

        disjunction_flag = self.disjunction_flag

        logic_expressions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.logic_expressions, Unset):
            logic_expressions = []
            for logic_expressions_item_data in self.logic_expressions:
                logic_expressions_item = logic_expressions_item_data.to_dict()
                logic_expressions.append(logic_expressions_item)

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
        if routing_rule_id is not UNSET:
            field_dict["routingRuleId"] = routing_rule_id
        if queue_id is not UNSET:
            field_dict["queueId"] = queue_id
        if routing_rule_name is not UNSET:
            field_dict["routingRuleName"] = routing_rule_name
        if routing_rule_description is not UNSET:
            field_dict["routingRuleDescription"] = routing_rule_description
        if user_created_routing_rule_flag is not UNSET:
            field_dict["userCreatedRoutingRuleFlag"] = user_created_routing_rule_flag
        if routing_rule_priority is not UNSET:
            field_dict["routingRulePriority"] = routing_rule_priority
        if routing_rule_status_code is not UNSET:
            field_dict["routingRuleStatusCode"] = routing_rule_status_code
        if disjunction_flag is not UNSET:
            field_dict["disjunctionFlag"] = disjunction_flag
        if logic_expressions is not UNSET:
            field_dict["logicExpressions"] = logic_expressions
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
        from ..models.logic_expression_rep import LogicExpressionRep  # noqa: PLC0415

        d = dict(src_dict)
        routing_rule_id = d.pop("routingRuleId", UNSET)

        queue_id = d.pop("queueId", UNSET)

        routing_rule_name = d.pop("routingRuleName", UNSET)

        routing_rule_description = d.pop("routingRuleDescription", UNSET)

        user_created_routing_rule_flag = d.pop("userCreatedRoutingRuleFlag", UNSET)

        routing_rule_priority = d.pop("routingRulePriority", UNSET)

        routing_rule_status_code = d.pop("routingRuleStatusCode", UNSET)

        disjunction_flag = d.pop("disjunctionFlag", UNSET)

        _logic_expressions = d.pop("logicExpressions", UNSET)
        if _logic_expressions is None:
            _logic_expressions = null_as_unset(cls.__name__, "logicExpressions")
        logic_expressions: list[LogicExpressionRep] | Unset = UNSET
        if _logic_expressions is not UNSET:
            logic_expressions = []
            for logic_expressions_item_data in _logic_expressions:
                logic_expressions_item = LogicExpressionRep.from_dict(logic_expressions_item_data)

                logic_expressions.append(logic_expressions_item)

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

        routing_rule_rep = cls(
            routing_rule_id=routing_rule_id,
            queue_id=queue_id,
            routing_rule_name=routing_rule_name,
            routing_rule_description=routing_rule_description,
            user_created_routing_rule_flag=user_created_routing_rule_flag,
            routing_rule_priority=routing_rule_priority,
            routing_rule_status_code=routing_rule_status_code,
            disjunction_flag=disjunction_flag,
            logic_expressions=logic_expressions,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            links=links,
        )

        routing_rule_rep.additional_properties = d
        return routing_rule_rep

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

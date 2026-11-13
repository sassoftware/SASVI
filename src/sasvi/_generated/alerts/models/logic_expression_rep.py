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


T = TypeVar("T", bound="LogicExpressionRep")


@_attrs_define
class LogicExpressionRep:
    """A logic expression representation.

    Attributes:
        logic_expression_id (str | Unset):
        routing_rule_id (str | Unset):
        property_name (str | Unset):
        condition_code (str | Unset):
        value_text (str | Unset):
        links (list[Link] | Unset):
    """

    logic_expression_id: str | Unset = UNSET
    routing_rule_id: str | Unset = UNSET
    property_name: str | Unset = UNSET
    condition_code: str | Unset = UNSET
    value_text: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        logic_expression_id = self.logic_expression_id

        routing_rule_id = self.routing_rule_id

        property_name = self.property_name

        condition_code = self.condition_code

        value_text = self.value_text

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if logic_expression_id is not UNSET:
            field_dict["logicExpressionId"] = logic_expression_id
        if routing_rule_id is not UNSET:
            field_dict["routingRuleId"] = routing_rule_id
        if property_name is not UNSET:
            field_dict["propertyName"] = property_name
        if condition_code is not UNSET:
            field_dict["conditionCode"] = condition_code
        if value_text is not UNSET:
            field_dict["valueText"] = value_text
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        logic_expression_id = d.pop("logicExpressionId", UNSET)

        routing_rule_id = d.pop("routingRuleId", UNSET)

        property_name = d.pop("propertyName", UNSET)

        condition_code = d.pop("conditionCode", UNSET)

        value_text = d.pop("valueText", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        logic_expression_rep = cls(
            logic_expression_id=logic_expression_id,
            routing_rule_id=routing_rule_id,
            property_name=property_name,
            condition_code=condition_code,
            value_text=value_text,
            links=links,
        )

        logic_expression_rep.additional_properties = d
        return logic_expression_rep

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.entity_type_expression_type import (
    EntityTypeExpressionType,
    check_entity_type_expression_type,
)

T = TypeVar("T", bound="EntityTypeExpression")


@_attrs_define
class EntityTypeExpression:
    """The abstract parent class for expression types. Subclasses include the following expression types: <ul>
      <li>Arithmetic</li>
      <li>Boolean</li>
      <li>Conditional</li>
      <li>Field Reference</li>
      <li>Function Call</li>
      <li>Literal</li>
      <li>Logical</li>
      <li>Named Parameter</li>
      <li>String</li>
    </ul>

        Attributes:
            type_ (EntityTypeExpressionType): The type of expression. Valid values include: <ul>
                  <li>FieldRef</li>
                  <li>Literal</li>
                  <li>StrExpr</li>
                  <li>BoolExpr</li>
                  <li>Function</li>
                  <li>ArithExpr</li>
                <ul>
    """

    type_: EntityTypeExpressionType
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str = self.type_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "type": type_,
        })

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = check_entity_type_expression_type(d.pop("type"))

        entity_type_expression = cls(
            type_=type_,
        )

        entity_type_expression.additional_properties = d
        return entity_type_expression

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

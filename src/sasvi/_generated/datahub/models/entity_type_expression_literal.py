# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.entity_type_expression_type import (
    EntityTypeExpressionType,
    check_entity_type_expression_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.entity_type_expression_literal_value import EntityTypeExpressionLiteralValue


T = TypeVar("T", bound="EntityTypeExpressionLiteral")


@_attrs_define
class EntityTypeExpressionLiteral:
    """A literal value to be used in an expression.

    Attributes:
        type_ (EntityTypeExpressionType | Unset): The type of expression. Valid values include: <ul>
              <li>FieldRef</li>
              <li>Literal</li>
              <li>StrExpr</li>
              <li>BoolExpr</li>
              <li>Function</li>
              <li>ArithExpr</li>
            <ul>
        value (EntityTypeExpressionLiteralValue | Unset): A literal value that is referenced in an expression.
    """

    type_: EntityTypeExpressionType | Unset = UNSET
    value: EntityTypeExpressionLiteralValue | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        value: dict[str, Any] | Unset = UNSET
        if not isinstance(self.value, Unset):
            value = self.value.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if value is not UNSET:
            field_dict["value"] = value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.entity_type_expression_literal_value import (
            EntityTypeExpressionLiteralValue,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: EntityTypeExpressionType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_entity_type_expression_type(_type_)

        _value = d.pop("value", UNSET)
        if _value is None:
            _value = null_as_unset(cls.__name__, "value")
        value: EntityTypeExpressionLiteralValue | Unset
        if isinstance(_value, Unset):
            value = UNSET
        else:
            value = EntityTypeExpressionLiteralValue.from_dict(_value)

        entity_type_expression_literal = cls(
            type_=type_,
            value=value,
        )

        entity_type_expression_literal.additional_properties = d
        return entity_type_expression_literal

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

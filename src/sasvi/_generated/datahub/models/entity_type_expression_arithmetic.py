# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.entity_type_expression_arithmetic_operator import (
    EntityTypeExpressionArithmeticOperator,
    check_entity_type_expression_arithmetic_operator,
)
from ..models.entity_type_expression_type import (
    EntityTypeExpressionType,
    check_entity_type_expression_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.entity_type_expression import EntityTypeExpression


T = TypeVar("T", bound="EntityTypeExpressionArithmetic")


@_attrs_define
class EntityTypeExpressionArithmetic:
    """Arithmetic expression of the form: leftOperand operator rightOperand. The expression evaluates to a Boolean result.

    Attributes:
        type_ (EntityTypeExpressionType | Unset): The type of expression. Valid values include: <ul>
              <li>FieldRef</li>
              <li>Literal</li>
              <li>StrExpr</li>
              <li>BoolExpr</li>
              <li>Function</li>
              <li>ArithExpr</li>
            <ul>
        left_operand (EntityTypeExpression | Unset): The abstract parent class for expression types. Subclasses include
            the following expression types: <ul>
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
        operator (EntityTypeExpressionArithmeticOperator | Unset): The arithmetic operator for the expression: <ul>
              <li>`ADD` - add</li>
              <li>`MINUS` - subtract</li>
              <li>`PROD` - multiply</li>
              <li>`DIV` - division</li>
            </ul>
        right_operand (EntityTypeExpression | Unset): The abstract parent class for expression types. Subclasses include
            the following expression types: <ul>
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
    """

    type_: EntityTypeExpressionType | Unset = UNSET
    left_operand: EntityTypeExpression | Unset = UNSET
    operator: EntityTypeExpressionArithmeticOperator | Unset = UNSET
    right_operand: EntityTypeExpression | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        left_operand: dict[str, Any] | Unset = UNSET
        if not isinstance(self.left_operand, Unset):
            left_operand = self.left_operand.to_dict()

        operator: str | Unset = UNSET
        if not isinstance(self.operator, Unset):
            operator = self.operator

        right_operand: dict[str, Any] | Unset = UNSET
        if not isinstance(self.right_operand, Unset):
            right_operand = self.right_operand.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if left_operand is not UNSET:
            field_dict["leftOperand"] = left_operand
        if operator is not UNSET:
            field_dict["operator"] = operator
        if right_operand is not UNSET:
            field_dict["rightOperand"] = right_operand

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.entity_type_expression import EntityTypeExpression  # noqa: PLC0415

        d = dict(src_dict)
        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: EntityTypeExpressionType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_entity_type_expression_type(_type_)

        _left_operand = d.pop("leftOperand", UNSET)
        if _left_operand is None:
            _left_operand = null_as_unset(cls.__name__, "leftOperand")
        left_operand: EntityTypeExpression | Unset
        if isinstance(_left_operand, Unset):
            left_operand = UNSET
        else:
            left_operand = EntityTypeExpression.from_dict(_left_operand)

        _operator = d.pop("operator", UNSET)
        if _operator is None:
            _operator = null_as_unset(cls.__name__, "operator")
        operator: EntityTypeExpressionArithmeticOperator | Unset
        if isinstance(_operator, Unset):
            operator = UNSET
        else:
            operator = check_entity_type_expression_arithmetic_operator(_operator)

        _right_operand = d.pop("rightOperand", UNSET)
        if _right_operand is None:
            _right_operand = null_as_unset(cls.__name__, "rightOperand")
        right_operand: EntityTypeExpression | Unset
        if isinstance(_right_operand, Unset):
            right_operand = UNSET
        else:
            right_operand = EntityTypeExpression.from_dict(_right_operand)

        entity_type_expression_arithmetic = cls(
            type_=type_,
            left_operand=left_operand,
            operator=operator,
            right_operand=right_operand,
        )

        entity_type_expression_arithmetic.additional_properties = d
        return entity_type_expression_arithmetic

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

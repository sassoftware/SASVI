# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.entity_type_expression_conditional_operator import (
    EntityTypeExpressionConditionalOperator,
    check_entity_type_expression_conditional_operator,
)
from ..models.entity_type_expression_type import (
    EntityTypeExpressionType,
    check_entity_type_expression_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.entity_type_expression import EntityTypeExpression


T = TypeVar("T", bound="EntityTypeExpressionConditional")


@_attrs_define
class EntityTypeExpressionConditional:
    """A conditional expression of the form: leftOperand operator rightOperands.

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
        operator (EntityTypeExpressionConditionalOperator | Unset): The operator for the expression. The supported
            values are: "eq" (equal), "ne" (not equal), "gt" (greater than), "lt" (less than), "ge" (greater than or equal),
            "le" (less than or equal), "in", "notIn", "between", "isNull", "isNotNull", "startsWith", "endsWith", and
            "contains".
        right_operands (list[EntityTypeExpression] | Unset): An array of expressions on the right side to which the left
            operand and the operator are applied.
    """

    type_: EntityTypeExpressionType | Unset = UNSET
    left_operand: EntityTypeExpression | Unset = UNSET
    operator: EntityTypeExpressionConditionalOperator | Unset = UNSET
    right_operands: list[EntityTypeExpression] | Unset = UNSET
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

        right_operands: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.right_operands, Unset):
            right_operands = []
            for right_operands_item_data in self.right_operands:
                right_operands_item = right_operands_item_data.to_dict()
                right_operands.append(right_operands_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if left_operand is not UNSET:
            field_dict["leftOperand"] = left_operand
        if operator is not UNSET:
            field_dict["operator"] = operator
        if right_operands is not UNSET:
            field_dict["rightOperands"] = right_operands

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
        operator: EntityTypeExpressionConditionalOperator | Unset
        if isinstance(_operator, Unset):
            operator = UNSET
        else:
            operator = check_entity_type_expression_conditional_operator(_operator)

        _right_operands = d.pop("rightOperands", UNSET)
        if _right_operands is None:
            _right_operands = null_as_unset(cls.__name__, "rightOperands")
        right_operands: list[EntityTypeExpression] | Unset = UNSET
        if _right_operands is not UNSET:
            right_operands = []
            for right_operands_item_data in _right_operands:
                right_operands_item = EntityTypeExpression.from_dict(right_operands_item_data)

                right_operands.append(right_operands_item)

        entity_type_expression_conditional = cls(
            type_=type_,
            left_operand=left_operand,
            operator=operator,
            right_operands=right_operands,
        )

        entity_type_expression_conditional.additional_properties = d
        return entity_type_expression_conditional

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

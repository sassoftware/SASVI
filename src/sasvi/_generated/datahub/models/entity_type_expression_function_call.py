# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.entity_type_expression_function_call_function_name import (
    EntityTypeExpressionFunctionCallFunctionName,
    check_entity_type_expression_function_call_function_name,
)
from ..models.entity_type_expression_type import (
    EntityTypeExpressionType,
    check_entity_type_expression_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.entity_type_expression import EntityTypeExpression


T = TypeVar("T", bound="EntityTypeExpressionFunctionCall")


@_attrs_define
class EntityTypeExpressionFunctionCall:
    """An expression that makes a function call.

    Attributes:
        type_ (EntityTypeExpressionType | Unset): The type of expression. Valid values include: <ul>
              <li>FieldRef</li>
              <li>Literal</li>
              <li>StrExpr</li>
              <li>BoolExpr</li>
              <li>Function</li>
              <li>ArithExpr</li>
            <ul>
        function_name (EntityTypeExpressionFunctionCallFunctionName | Unset): The name of the function to call. Valid
            values are: <br/> <br/> "toString": Convert other data type values into String.
                          <ul><li>Minimum arguments: 1</li><li>Maximum arguments: 2</li></ul>
                          <p>Depending on the underlying data store, a second argument can be passed while converting
            datetime
                          values into String. This indicates the format of the returned value.
                          The exact behavior is dependent on the underlying data store. Refer to the data store
            documentation for details.</p>
            "toDate": Convert other data types to a datetime value.
                          <ul><li>Minimum arguments: 1</li><li>Maximum arguments: 2</li></ul>
                          <p>Depending on the underlying data store, a second argument that indicates the format of the
            source data
                          can be passed. The content of the format string is also dependent on the underlying data store.
                          Refer to the data store documentation for supported formats.</p>
                          <p>Only String input values in a format that is supported by the underlying data store are
            supported.</p>
            "toNumber": Convert a String input value into a number. The exact behavior is dependent on the underlying data
            store.<br/> <br/> "upperCase": Convert all characters in the input String to uppercase.<br/> <br/> "lowerCase":
            Convert all characters in the input String to lowercase.<br/> <br/> "mod": Calculate modulus of two integer
            values.<br/> <br/> "pow": Perform exponentiation of the first argument (number) raised to the power of the
            second argument.<br/>
        arguments (list[EntityTypeExpression] | Unset): An array of parameters to pass to the function.
    """

    type_: EntityTypeExpressionType | Unset = UNSET
    function_name: EntityTypeExpressionFunctionCallFunctionName | Unset = UNSET
    arguments: list[EntityTypeExpression] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        function_name: str | Unset = UNSET
        if not isinstance(self.function_name, Unset):
            function_name = self.function_name

        arguments: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.arguments, Unset):
            arguments = []
            for arguments_item_data in self.arguments:
                arguments_item = arguments_item_data.to_dict()
                arguments.append(arguments_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if function_name is not UNSET:
            field_dict["functionName"] = function_name
        if arguments is not UNSET:
            field_dict["arguments"] = arguments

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

        _function_name = d.pop("functionName", UNSET)
        if _function_name is None:
            _function_name = null_as_unset(cls.__name__, "functionName")
        function_name: EntityTypeExpressionFunctionCallFunctionName | Unset
        if isinstance(_function_name, Unset):
            function_name = UNSET
        else:
            function_name = check_entity_type_expression_function_call_function_name(_function_name)

        _arguments = d.pop("arguments", UNSET)
        if _arguments is None:
            _arguments = null_as_unset(cls.__name__, "arguments")
        arguments: list[EntityTypeExpression] | Unset = UNSET
        if _arguments is not UNSET:
            arguments = []
            for arguments_item_data in _arguments:
                arguments_item = EntityTypeExpression.from_dict(arguments_item_data)

                arguments.append(arguments_item)

        entity_type_expression_function_call = cls(
            type_=type_,
            function_name=function_name,
            arguments=arguments,
        )

        entity_type_expression_function_call.additional_properties = d
        return entity_type_expression_function_call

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

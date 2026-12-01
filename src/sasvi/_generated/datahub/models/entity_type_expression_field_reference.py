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
from ..types import UNSET, Unset

T = TypeVar("T", bound="EntityTypeExpressionFieldReference")


@_attrs_define
class EntityTypeExpressionFieldReference:
    """A data object field that is used as an Expression in queries and SortCriteria.

    Attributes:
        type_ (EntityTypeExpressionType): The type of expression. Valid values include: <ul>
              <li>FieldRef</li>
              <li>Literal</li>
              <li>StrExpr</li>
              <li>BoolExpr</li>
              <li>Function</li>
              <li>ArithExpr</li>
            <ul>
        object_name (str | Unset): The name of the object that is being referenced.
        field_name (str | Unset): The name of the field within the object that is being referenced.
    """

    type_: EntityTypeExpressionType
    object_name: str | Unset = UNSET
    field_name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str = self.type_

        object_name = self.object_name

        field_name = self.field_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "type": type_,
        })
        if object_name is not UNSET:
            field_dict["objectName"] = object_name
        if field_name is not UNSET:
            field_dict["fieldName"] = field_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = check_entity_type_expression_type(d.pop("type"))

        object_name = d.pop("objectName", UNSET)

        field_name = d.pop("fieldName", UNSET)

        entity_type_expression_field_reference = cls(
            type_=type_,
            object_name=object_name,
            field_name=field_name,
        )

        entity_type_expression_field_reference.additional_properties = d
        return entity_type_expression_field_reference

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

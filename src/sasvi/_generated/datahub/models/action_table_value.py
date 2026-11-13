# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.action_table_value_type import ActionTableValueType, check_action_table_value_type
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.action_table_value_value import ActionTableValueValue
    from ..models.field_restriction import FieldRestriction
    from ..models.number_field_properties import NumberFieldProperties


T = TypeVar("T", bound="ActionTableValue")


@_attrs_define
class ActionTableValue:
    """Represents a table cell within a table action item. If the field value is masked, the representation includes a
    field restriction object containing some additional masking metadata for the field value.

        Attributes:
            value (ActionTableValueValue | Unset): The value of the cell. If the field is configured for masking, this value
                is replaced with dots.
            field_restriction (FieldRestriction | Unset): A representation of the set of field restrictions that are applied
                to a single field. Not every type of restriction applies to every field. For example, the "maxLength"
                restriction does not apply to numerical fields, but "precision" and "scale" might. Note that many endpoints
                documented in this REST API populate only a subset of these field restrictions (often only "masked").
            client_field_properties (NumberFieldProperties | Unset): A representation of the set of client field properties
                that have been set for the given number field.
            type_ (ActionTableValueType | Unset): Indicates the type of value to the client. This is for display and format
                purposes.
    """

    value: ActionTableValueValue | Unset = UNSET
    field_restriction: FieldRestriction | Unset = UNSET
    client_field_properties: NumberFieldProperties | Unset = UNSET
    type_: ActionTableValueType | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        value: dict[str, Any] | Unset = UNSET
        if not isinstance(self.value, Unset):
            value = self.value.to_dict()

        field_restriction: dict[str, Any] | Unset = UNSET
        if not isinstance(self.field_restriction, Unset):
            field_restriction = self.field_restriction.to_dict()

        client_field_properties: dict[str, Any] | Unset = UNSET
        if not isinstance(self.client_field_properties, Unset):
            client_field_properties = self.client_field_properties.to_dict()

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if value is not UNSET:
            field_dict["value"] = value
        if field_restriction is not UNSET:
            field_dict["fieldRestriction"] = field_restriction
        if client_field_properties is not UNSET:
            field_dict["clientFieldProperties"] = client_field_properties
        if type_ is not UNSET:
            field_dict["type"] = type_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.action_table_value_value import ActionTableValueValue  # noqa: PLC0415
        from ..models.field_restriction import FieldRestriction  # noqa: PLC0415
        from ..models.number_field_properties import NumberFieldProperties  # noqa: PLC0415

        d = dict(src_dict)
        _value = d.pop("value", UNSET)
        if _value is None:
            _value = null_as_unset(cls.__name__, "value")
        value: ActionTableValueValue | Unset
        if isinstance(_value, Unset):
            value = UNSET
        else:
            value = ActionTableValueValue.from_dict(_value)

        _field_restriction = d.pop("fieldRestriction", UNSET)
        if _field_restriction is None:
            _field_restriction = null_as_unset(cls.__name__, "fieldRestriction")
        field_restriction: FieldRestriction | Unset
        if isinstance(_field_restriction, Unset):
            field_restriction = UNSET
        else:
            field_restriction = FieldRestriction.from_dict(_field_restriction)

        _client_field_properties = d.pop("clientFieldProperties", UNSET)
        if _client_field_properties is None:
            _client_field_properties = null_as_unset(cls.__name__, "clientFieldProperties")
        client_field_properties: NumberFieldProperties | Unset
        if isinstance(_client_field_properties, Unset):
            client_field_properties = UNSET
        else:
            client_field_properties = NumberFieldProperties.from_dict(_client_field_properties)

        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: ActionTableValueType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_action_table_value_type(_type_)

        action_table_value = cls(
            value=value,
            field_restriction=field_restriction,
            client_field_properties=client_field_properties,
            type_=type_,
        )

        action_table_value.additional_properties = d
        return action_table_value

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

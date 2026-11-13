# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.field_restriction_field_data_type import (
    FieldRestrictionFieldDataType,
    check_field_restriction_field_data_type,
)
from ..models.field_restriction_user_selection_strategy import (
    FieldRestrictionUserSelectionStrategy,
    check_field_restriction_user_selection_strategy,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.field_masking_configuration import FieldMaskingConfiguration


T = TypeVar("T", bound="FieldRestriction")


@_attrs_define
class FieldRestriction:
    """A representation of the set of field restrictions that are applied to a single field. Not every type of restriction
    applies to every field. For example, the "maxLength" restriction does not apply to numerical fields, but "precision"
    and "scale" might. Note that many endpoints documented in this REST API populate only a subset of these field
    restrictions (often only "masked").

        Attributes:
            masked (FieldMaskingConfiguration | Unset): A representation of the masking configuration for a single field.
            required (bool | Unset): Indicates whether the field is required.
            read_only (bool | Unset): Indicates whether the field can be modified.
            max_length (int | Unset): The maximum length of value allowed for the field.
            system_reserved (bool | Unset): Indicates whether the field is reserved for system use. System-reserved fields
                are not normally writable. Also, they cannot be masked.
            field_data_type (FieldRestrictionFieldDataType | Unset): The data type of the field.
            precision (int | Unset): The numerical precision of the field.
            scale (int | Unset): The numerical scale of the field.
            constraining_list_name (str | Unset): The reference list that constrains the possible values of this field.
            cascading_reference_data_filter_by_code (str | Unset): The code used to filter the cascading reference data
                constraining the value of this field.
            cascading_reference_data_filter_by_field (str | Unset): The name of the field used to filter the cascading
                reference data constraining the value of this field.
            allow_multiple_selections (bool | Unset): Indicates whether this field allows multiple selections of users
                and/or groups.
            user_selection_strategy (FieldRestrictionUserSelectionStrategy | Unset): Used with user/group selection fields.
                The possible values are: - "USERS": This field can only indicate a set of users. - "GROUPS": This field can only
                indicate a set of groups. - "USERS_AND_GROUPS": This field can indicate a set containing both users and groups.
    """

    masked: FieldMaskingConfiguration | Unset = UNSET
    required: bool | Unset = UNSET
    read_only: bool | Unset = UNSET
    max_length: int | Unset = UNSET
    system_reserved: bool | Unset = UNSET
    field_data_type: FieldRestrictionFieldDataType | Unset = UNSET
    precision: int | Unset = UNSET
    scale: int | Unset = UNSET
    constraining_list_name: str | Unset = UNSET
    cascading_reference_data_filter_by_code: str | Unset = UNSET
    cascading_reference_data_filter_by_field: str | Unset = UNSET
    allow_multiple_selections: bool | Unset = UNSET
    user_selection_strategy: FieldRestrictionUserSelectionStrategy | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        masked: dict[str, Any] | Unset = UNSET
        if not isinstance(self.masked, Unset):
            masked = self.masked.to_dict()

        required = self.required

        read_only = self.read_only

        max_length = self.max_length

        system_reserved = self.system_reserved

        field_data_type: str | Unset = UNSET
        if not isinstance(self.field_data_type, Unset):
            field_data_type = self.field_data_type

        precision = self.precision

        scale = self.scale

        constraining_list_name = self.constraining_list_name

        cascading_reference_data_filter_by_code = self.cascading_reference_data_filter_by_code

        cascading_reference_data_filter_by_field = self.cascading_reference_data_filter_by_field

        allow_multiple_selections = self.allow_multiple_selections

        user_selection_strategy: str | Unset = UNSET
        if not isinstance(self.user_selection_strategy, Unset):
            user_selection_strategy = self.user_selection_strategy

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if masked is not UNSET:
            field_dict["masked"] = masked
        if required is not UNSET:
            field_dict["required"] = required
        if read_only is not UNSET:
            field_dict["readOnly"] = read_only
        if max_length is not UNSET:
            field_dict["maxLength"] = max_length
        if system_reserved is not UNSET:
            field_dict["systemReserved"] = system_reserved
        if field_data_type is not UNSET:
            field_dict["fieldDataType"] = field_data_type
        if precision is not UNSET:
            field_dict["precision"] = precision
        if scale is not UNSET:
            field_dict["scale"] = scale
        if constraining_list_name is not UNSET:
            field_dict["constrainingListName"] = constraining_list_name
        if cascading_reference_data_filter_by_code is not UNSET:
            field_dict["cascadingReferenceDataFilterByCode"] = (
                cascading_reference_data_filter_by_code
            )
        if cascading_reference_data_filter_by_field is not UNSET:
            field_dict["cascadingReferenceDataFilterByField"] = (
                cascading_reference_data_filter_by_field
            )
        if allow_multiple_selections is not UNSET:
            field_dict["allowMultipleSelections"] = allow_multiple_selections
        if user_selection_strategy is not UNSET:
            field_dict["userSelectionStrategy"] = user_selection_strategy

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.field_masking_configuration import FieldMaskingConfiguration  # noqa: PLC0415

        d = dict(src_dict)
        _masked = d.pop("masked", UNSET)
        if _masked is None:
            _masked = null_as_unset(cls.__name__, "masked")
        masked: FieldMaskingConfiguration | Unset
        if isinstance(_masked, Unset):
            masked = UNSET
        else:
            masked = FieldMaskingConfiguration.from_dict(_masked)

        required = d.pop("required", UNSET)

        read_only = d.pop("readOnly", UNSET)

        max_length = d.pop("maxLength", UNSET)

        system_reserved = d.pop("systemReserved", UNSET)

        _field_data_type = d.pop("fieldDataType", UNSET)
        if _field_data_type is None:
            _field_data_type = null_as_unset(cls.__name__, "fieldDataType")
        field_data_type: FieldRestrictionFieldDataType | Unset
        if isinstance(_field_data_type, Unset):
            field_data_type = UNSET
        else:
            field_data_type = check_field_restriction_field_data_type(_field_data_type)

        precision = d.pop("precision", UNSET)

        scale = d.pop("scale", UNSET)

        constraining_list_name = d.pop("constrainingListName", UNSET)

        cascading_reference_data_filter_by_code = d.pop("cascadingReferenceDataFilterByCode", UNSET)

        cascading_reference_data_filter_by_field = d.pop(
            "cascadingReferenceDataFilterByField", UNSET
        )

        allow_multiple_selections = d.pop("allowMultipleSelections", UNSET)

        _user_selection_strategy = d.pop("userSelectionStrategy", UNSET)
        if _user_selection_strategy is None:
            _user_selection_strategy = null_as_unset(cls.__name__, "userSelectionStrategy")
        user_selection_strategy: FieldRestrictionUserSelectionStrategy | Unset
        if isinstance(_user_selection_strategy, Unset):
            user_selection_strategy = UNSET
        else:
            user_selection_strategy = check_field_restriction_user_selection_strategy(
                _user_selection_strategy
            )

        field_restriction = cls(
            masked=masked,
            required=required,
            read_only=read_only,
            max_length=max_length,
            system_reserved=system_reserved,
            field_data_type=field_data_type,
            precision=precision,
            scale=scale,
            constraining_list_name=constraining_list_name,
            cascading_reference_data_filter_by_code=cascading_reference_data_filter_by_code,
            cascading_reference_data_filter_by_field=cascading_reference_data_filter_by_field,
            allow_multiple_selections=allow_multiple_selections,
            user_selection_strategy=user_selection_strategy,
        )

        field_restriction.additional_properties = d
        return field_restriction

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

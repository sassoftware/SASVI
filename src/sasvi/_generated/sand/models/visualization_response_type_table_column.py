# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visualization_response_type_table_column_type import (
    VisualizationResponseTypeTableColumnType,
    check_visualization_response_type_table_column_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.masked_field_configuration import MaskedFieldConfiguration


T = TypeVar("T", bound="VisualizationResponseTypeTableColumn")


@_attrs_define
class VisualizationResponseTypeTableColumn:
    """A column within the context of the Table visualization.

    Attributes:
        field (str | Unset): The name of the field.
        label (str | Unset): The localized display name for the field.
        type_ (VisualizationResponseTypeTableColumnType | Unset): The type of field data.
        masked (MaskedFieldConfiguration | Unset): The configuration for a masked field.
    """

    field: str | Unset = UNSET
    label: str | Unset = UNSET
    type_: VisualizationResponseTypeTableColumnType | Unset = UNSET
    masked: MaskedFieldConfiguration | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        field = self.field

        label = self.label

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        masked: dict[str, Any] | Unset = UNSET
        if not isinstance(self.masked, Unset):
            masked = self.masked.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if field is not UNSET:
            field_dict["field"] = field
        if label is not UNSET:
            field_dict["label"] = label
        if type_ is not UNSET:
            field_dict["type"] = type_
        if masked is not UNSET:
            field_dict["masked"] = masked

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.masked_field_configuration import MaskedFieldConfiguration  # noqa: PLC0415

        d = dict(src_dict)
        field = d.pop("field", UNSET)

        label = d.pop("label", UNSET)

        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: VisualizationResponseTypeTableColumnType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_visualization_response_type_table_column_type(_type_)

        _masked = d.pop("masked", UNSET)
        if _masked is None:
            _masked = null_as_unset(cls.__name__, "masked")
        masked: MaskedFieldConfiguration | Unset
        if isinstance(_masked, Unset):
            masked = UNSET
        else:
            masked = MaskedFieldConfiguration.from_dict(_masked)

        visualization_response_type_table_column = cls(
            field=field,
            label=label,
            type_=type_,
            masked=masked,
        )

        visualization_response_type_table_column.additional_properties = d
        return visualization_response_type_table_column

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

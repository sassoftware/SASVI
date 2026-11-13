# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.type_configuration_summary_highlighting import (
        TypeConfigurationSummaryHighlighting,
    )


T = TypeVar("T", bound="TypeConfigurationSummary")


@_attrs_define
class TypeConfigurationSummary:
    """The configuration options for the Summary visualization.

    Attributes:
        version (int | Unset): The representation version (2).
        fields (list[str] | Unset): The names of the fields whose values are included in the summary.
        highlighting (TypeConfigurationSummaryHighlighting | Unset): The highlighting options keyed by field name.
    """

    version: int | Unset = UNSET
    fields: list[str] | Unset = UNSET
    highlighting: TypeConfigurationSummaryHighlighting | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        fields: list[str] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = self.fields

        highlighting: dict[str, Any] | Unset = UNSET
        if not isinstance(self.highlighting, Unset):
            highlighting = self.highlighting.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if fields is not UNSET:
            field_dict["fields"] = fields
        if highlighting is not UNSET:
            field_dict["highlighting"] = highlighting

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.type_configuration_summary_highlighting import (
            TypeConfigurationSummaryHighlighting,  # noqa: PLC0415
        )

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        fields = cast(list[str], d.pop("fields", UNSET))

        _highlighting = d.pop("highlighting", UNSET)
        if _highlighting is None:
            _highlighting = null_as_unset(cls.__name__, "highlighting")
        highlighting: TypeConfigurationSummaryHighlighting | Unset
        if isinstance(_highlighting, Unset):
            highlighting = UNSET
        else:
            highlighting = TypeConfigurationSummaryHighlighting.from_dict(_highlighting)

        type_configuration_summary = cls(
            version=version,
            fields=fields,
            highlighting=highlighting,
        )

        type_configuration_summary.additional_properties = d
        return type_configuration_summary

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

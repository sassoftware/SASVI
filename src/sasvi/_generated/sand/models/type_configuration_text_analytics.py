# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TypeConfigurationTextAnalytics")


@_attrs_define
class TypeConfigurationTextAnalytics:
    """The configuration options for the Text Analytics visualization.

    Attributes:
        version (int | Unset): The representation version (1).
        fields (list[str] | Unset): The names of the fields whose values are included in the Corpus.
        from_field (str | Unset): The optional name of the field whose values are used for the `from` nodes in the
            Sankey diagram.
        to_fields (list[str] | Unset): The optional names of the fields whose values are used for the `to` nodes in the
            Sankey diagram.
    """

    version: int | Unset = UNSET
    fields: list[str] | Unset = UNSET
    from_field: str | Unset = UNSET
    to_fields: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        fields: list[str] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = self.fields

        from_field = self.from_field

        to_fields: list[str] | Unset = UNSET
        if not isinstance(self.to_fields, Unset):
            to_fields = self.to_fields

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if fields is not UNSET:
            field_dict["fields"] = fields
        if from_field is not UNSET:
            field_dict["fromField"] = from_field
        if to_fields is not UNSET:
            field_dict["toFields"] = to_fields

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version", UNSET)

        fields = cast(list[str], d.pop("fields", UNSET))

        from_field = d.pop("fromField", UNSET)

        to_fields = cast(list[str], d.pop("toFields", UNSET))

        type_configuration_text_analytics = cls(
            version=version,
            fields=fields,
            from_field=from_field,
            to_fields=to_fields,
        )

        type_configuration_text_analytics.additional_properties = d
        return type_configuration_text_analytics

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

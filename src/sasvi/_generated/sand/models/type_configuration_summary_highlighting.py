# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.type_configuration_summary_highlighting_highlighter import (
    TypeConfigurationSummaryHighlightingHighlighter,
    check_type_configuration_summary_highlighting_highlighter,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="TypeConfigurationSummaryHighlighting")


@_attrs_define
class TypeConfigurationSummaryHighlighting:
    """The highlighting options keyed by field name.

    Attributes:
        highlighter (TypeConfigurationSummaryHighlightingHighlighter | Unset): The name of the highlighter to use.
            Accepted values are unified (the default highlighter), plain, and fvh (fast vector highlighter). For details
            about the supported highlighters, when to use them and the related field configuration see [Highlighting in
            OpenSearch](https://opensearch.org/docs/2.19/search-plugins/searching-data/highlight/#highlighter-types). For
            fields with encrypted_for_search enabled, only the unified highlighter is supported.
        fragments (int | Unset): The maximum number of text fragments to include for this field.
        fragment_size (int | Unset): The maximum number of characters to include in each text fragment.
    """

    highlighter: TypeConfigurationSummaryHighlightingHighlighter | Unset = UNSET
    fragments: int | Unset = UNSET
    fragment_size: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        highlighter: str | Unset = UNSET
        if not isinstance(self.highlighter, Unset):
            highlighter = self.highlighter

        fragments = self.fragments

        fragment_size = self.fragment_size

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if highlighter is not UNSET:
            field_dict["highlighter"] = highlighter
        if fragments is not UNSET:
            field_dict["fragments"] = fragments
        if fragment_size is not UNSET:
            field_dict["fragmentSize"] = fragment_size

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _highlighter = d.pop("highlighter", UNSET)
        if _highlighter is None:
            _highlighter = null_as_unset(cls.__name__, "highlighter")
        highlighter: TypeConfigurationSummaryHighlightingHighlighter | Unset
        if isinstance(_highlighter, Unset):
            highlighter = UNSET
        else:
            highlighter = check_type_configuration_summary_highlighting_highlighter(_highlighter)

        fragments = d.pop("fragments", UNSET)

        fragment_size = d.pop("fragmentSize", UNSET)

        type_configuration_summary_highlighting = cls(
            highlighter=highlighter,
            fragments=fragments,
            fragment_size=fragment_size,
        )

        type_configuration_summary_highlighting.additional_properties = d
        return type_configuration_summary_highlighting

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

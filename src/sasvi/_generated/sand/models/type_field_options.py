# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TypeFieldOptions")


@_attrs_define
class TypeFieldOptions:
    """Any options relating to this field as map of string to object. The boolean option indexed_for_search specifies
    whether this field can be indexed (defaults to true). The boolean option encrypted_for_search enables field-level
    encryption for supported field types: double, float, integer, long, and text. The format option specifies how to
    parse the date time values. See [OpenSearch date formats](https://opensearch.org/docs/2.19/field-types/supported-
    field-types/date/#formats) for details. Text fields support a features option that accepts an array containing zero
    or more of the following: `search`, `facet`, `sort`, `html`, `phonetic`, `synonym`. The search feature allows the
    text field to be used in free-text queries by ensuring that the text is analyzed using the configured search
    analyzers. The facet feature allows the text field to be used in terms filters and facets by ensuring that the text
    is analyzed using the configured facet analyzer. The sort feature allows the text field to be used to order search
    results by ensuring that the text is analyzed using the configured sort analyzer. The html feature ensures any html
    tags contained in the text field are removed when the data is indexed. The phonetic feature allows the text field to
    be used in phonetic searches by ensuring that the text is analyzed using the sand_phonetic analyzer. The synonym
    feature allows the text field to be used in synonym searches by ensuring that the text is analyzed using the
    sand_synonym analyzer. By default, only the search feature is enabled. However, the facet and sort features are
    automatically enabled when a text field is used in a terms facet or in the Table visualization, respectively. An
    empty array specifies that the text field should not support any of these features. In this case, search results can
    still be based on the content of the field but queries specifically on this field must match the content exactly.
    Text fields support five analyzer options to precisely control the search, facet and sort behavior. The analyzer
    option specifies which analyzer to use when indexing and searching the data in this text field. The default value is
    the most appropriate language analyzer determined by the global or tenant locale setting. This option accepts any of
    the standard, language or sand analyzers except for sand_not_analyzed, sand_icu_sort, sand_icu_shingle, and
    sand_phonetic. Note that analyzers that produce a single token are less appropriate for free-text search. The
    search_analyzer option specifies which analyzer to use, as an alternative to the analyzer option, when searching the
    data in this text field (making the analyzer option only affect the indexing of the data). Note that the output of
    the search analyzer must match the output of the index analyzer for there to be any results. For example, the Stop
    and Simple analyzers or the Synonym and appropriate language analyzers work well together. The search_quote_analyzer
    option specifies which analyzer to use, as an alternative to the analyzer and search_analyzer options, specifically
    when using quotation marks around query terms to search the data in this text field (making the search analyzer
    apply to unquoted queries). Note that the output of the quote analyzer needs to match the output of the index
    analyzer for there to be any results. For example, the Stop and Simple analyzers or the Synonym and appropriate
    language analyzers work well together. The facet_analyzer option specifies which analyzer to use for terms facets on
    this text field. The default value is sand_not_analyzed. This option accepts any of the standard, language or sand
    analyzers except for sand_icu_sort. Note that analyzers that produce a single token are more appropriate for terms
    facets. The sort_analyzer option specifies which analyzer to use when sorting search results based on this text
    field. The default value is sand_icu_sort. This option accepts any of the standard, language or sand analyzers but
    the default value should be used to sort results correctly for non-English locales.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_field_options = cls()

        type_field_options.additional_properties = d
        return type_field_options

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Field")


@_attrs_define
class Field:
    """The file service field to be indexed.

    Attributes:
        primary_key (bool | Unset): The boolean value to represent if the field is primary key.
        name (str | Unset): The name of the field.
        type_ (str | Unset): The type of the field.
        label (str | Unset): The label given to the field.
        facetable (bool | Unset): It indicates if the field is facetable.
        searchable (bool | Unset): It indicates if the field is searchable.
        default_facet (bool | Unset): It indicates if the field is default facet.
        multi_valued (bool | Unset): It indicates if the field is multivalued.
        displayable_facet (bool | Unset): It indicates if the field should be displayed.
    """

    primary_key: bool | Unset = UNSET
    name: str | Unset = UNSET
    type_: str | Unset = UNSET
    label: str | Unset = UNSET
    facetable: bool | Unset = UNSET
    searchable: bool | Unset = UNSET
    default_facet: bool | Unset = UNSET
    multi_valued: bool | Unset = UNSET
    displayable_facet: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        primary_key = self.primary_key

        name = self.name

        type_ = self.type_

        label = self.label

        facetable = self.facetable

        searchable = self.searchable

        default_facet = self.default_facet

        multi_valued = self.multi_valued

        displayable_facet = self.displayable_facet

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if primary_key is not UNSET:
            field_dict["primaryKey"] = primary_key
        if name is not UNSET:
            field_dict["name"] = name
        if type_ is not UNSET:
            field_dict["type"] = type_
        if label is not UNSET:
            field_dict["label"] = label
        if facetable is not UNSET:
            field_dict["facetable"] = facetable
        if searchable is not UNSET:
            field_dict["searchable"] = searchable
        if default_facet is not UNSET:
            field_dict["defaultFacet"] = default_facet
        if multi_valued is not UNSET:
            field_dict["multiValued"] = multi_valued
        if displayable_facet is not UNSET:
            field_dict["displayableFacet"] = displayable_facet

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        primary_key = d.pop("primaryKey", UNSET)

        name = d.pop("name", UNSET)

        type_ = d.pop("type", UNSET)

        label = d.pop("label", UNSET)

        facetable = d.pop("facetable", UNSET)

        searchable = d.pop("searchable", UNSET)

        default_facet = d.pop("defaultFacet", UNSET)

        multi_valued = d.pop("multiValued", UNSET)

        displayable_facet = d.pop("displayableFacet", UNSET)

        field = cls(
            primary_key=primary_key,
            name=name,
            type_=type_,
            label=label,
            facetable=facetable,
            searchable=searchable,
            default_facet=default_facet,
            multi_valued=multi_valued,
            displayable_facet=displayable_facet,
        )

        field.additional_properties = d
        return field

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

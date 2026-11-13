# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Link")


@_attrs_define
class Link:
    """A link to a related operation or resource.

    Attributes:
        method (str | Unset): The HTTP method to invoke this endpoint.
        rel (str | Unset): The relationship of this URL to the object.
        uri (str | Unset): The relative URI of the REST endpoint.
        href (str | Unset): The full URL of the REST endpoint.
        type_ (str | Unset): The media type consumed/produced.
    """

    method: str | Unset = UNSET
    rel: str | Unset = UNSET
    uri: str | Unset = UNSET
    href: str | Unset = UNSET
    type_: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        method = self.method

        rel = self.rel

        uri = self.uri

        href = self.href

        type_ = self.type_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if method is not UNSET:
            field_dict["method"] = method
        if rel is not UNSET:
            field_dict["rel"] = rel
        if uri is not UNSET:
            field_dict["uri"] = uri
        if href is not UNSET:
            field_dict["href"] = href
        if type_ is not UNSET:
            field_dict["type"] = type_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        method = d.pop("method", UNSET)

        rel = d.pop("rel", UNSET)

        uri = d.pop("uri", UNSET)

        href = d.pop("href", UNSET)

        type_ = d.pop("type", UNSET)

        link = cls(
            method=method,
            rel=rel,
            uri=uri,
            href=href,
            type_=type_,
        )

        link.additional_properties = d
        return link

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

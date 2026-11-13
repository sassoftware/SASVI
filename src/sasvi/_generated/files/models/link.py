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
        href (str | Unset): The URL for the link.
        item_type (str | Unset): If this is a link to a container, `itemType` is the media type or link type for the
            items in the container.
        method (str | Unset): The HTTP method for the link.
        rel (str | Unset): The relationship of the link to the resource.
        response_item_type (str | Unset): The media type or link type of the items in the response body for a `PUT`,
            `POST`, or `PATCH` operation.
        response_type (str | Unset): The media type or link type of the response body for a `PUT`, `POST`, or `PATCH`
            operation.
        title (str | Unset): The title for the link.
        type_ (str | Unset): The media type or link type for the link.
        uri (str | Unset): The relative URI for the link.
    """

    href: str | Unset = UNSET
    item_type: str | Unset = UNSET
    method: str | Unset = UNSET
    rel: str | Unset = UNSET
    response_item_type: str | Unset = UNSET
    response_type: str | Unset = UNSET
    title: str | Unset = UNSET
    type_: str | Unset = UNSET
    uri: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        href = self.href

        item_type = self.item_type

        method = self.method

        rel = self.rel

        response_item_type = self.response_item_type

        response_type = self.response_type

        title = self.title

        type_ = self.type_

        uri = self.uri

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if href is not UNSET:
            field_dict["href"] = href
        if item_type is not UNSET:
            field_dict["itemType"] = item_type
        if method is not UNSET:
            field_dict["method"] = method
        if rel is not UNSET:
            field_dict["rel"] = rel
        if response_item_type is not UNSET:
            field_dict["responseItemType"] = response_item_type
        if response_type is not UNSET:
            field_dict["responseType"] = response_type
        if title is not UNSET:
            field_dict["title"] = title
        if type_ is not UNSET:
            field_dict["type"] = type_
        if uri is not UNSET:
            field_dict["uri"] = uri

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        href = d.pop("href", UNSET)

        item_type = d.pop("itemType", UNSET)

        method = d.pop("method", UNSET)

        rel = d.pop("rel", UNSET)

        response_item_type = d.pop("responseItemType", UNSET)

        response_type = d.pop("responseType", UNSET)

        title = d.pop("title", UNSET)

        type_ = d.pop("type", UNSET)

        uri = d.pop("uri", UNSET)

        link = cls(
            href=href,
            item_type=item_type,
            method=method,
            rel=rel,
            response_item_type=response_item_type,
            response_type=response_type,
            title=title,
            type_=type_,
            uri=uri,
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

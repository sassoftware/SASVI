# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SasLink")


@_attrs_define
class SasLink:
    """A link to a related operation or resource. This schema is based on http://{SAS API
    Portal}/reference/schema/link/v1/link.json.

        Attributes:
            method (str | Unset): The HTTP method for the link.
            rel (str | Unset): The relationship of the link to the resource.
            uri (str | Unset): The relative URI for the link.
            href (str | Unset): The URL for the link.
            title (str | Unset): The title for the link.
            type_ (str | Unset): The media type or link type for the link.
            item_type (str | Unset): If this is a link to a container, `itemType` is the media type or link type for the
                items in the container.
            response_type (str | Unset): The media type or link type of the response body for a `PUT`, `POST`, or `PATCH`
                operation.
            response_item_type (str | Unset): The media type or link type of the items in the response body for a `PUT`,
                `POST`, or `PATCH` operation.
    """

    method: str | Unset = UNSET
    rel: str | Unset = UNSET
    uri: str | Unset = UNSET
    href: str | Unset = UNSET
    title: str | Unset = UNSET
    type_: str | Unset = UNSET
    item_type: str | Unset = UNSET
    response_type: str | Unset = UNSET
    response_item_type: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        method = self.method

        rel = self.rel

        uri = self.uri

        href = self.href

        title = self.title

        type_ = self.type_

        item_type = self.item_type

        response_type = self.response_type

        response_item_type = self.response_item_type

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
        if title is not UNSET:
            field_dict["title"] = title
        if type_ is not UNSET:
            field_dict["type"] = type_
        if item_type is not UNSET:
            field_dict["itemType"] = item_type
        if response_type is not UNSET:
            field_dict["responseType"] = response_type
        if response_item_type is not UNSET:
            field_dict["responseItemType"] = response_item_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        method = d.pop("method", UNSET)

        rel = d.pop("rel", UNSET)

        uri = d.pop("uri", UNSET)

        href = d.pop("href", UNSET)

        title = d.pop("title", UNSET)

        type_ = d.pop("type", UNSET)

        item_type = d.pop("itemType", UNSET)

        response_type = d.pop("responseType", UNSET)

        response_item_type = d.pop("responseItemType", UNSET)

        sas_link = cls(
            method=method,
            rel=rel,
            uri=uri,
            href=href,
            title=title,
            type_=type_,
            item_type=item_type,
            response_type=response_type,
            response_item_type=response_item_type,
        )

        sas_link.additional_properties = d
        return sas_link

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

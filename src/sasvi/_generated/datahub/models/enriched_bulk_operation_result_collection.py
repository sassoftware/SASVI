# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.enriched_bulk_operation_result import EnrichedBulkOperationResult
    from ..models.sas_link import SasLink


T = TypeVar("T", bound="EnrichedBulkOperationResultCollection")


@_attrs_define
class EnrichedBulkOperationResultCollection:
    """A collection of enriched bulk operation results. Each item represents whether a bulk patch operation succeeded or
    failed for an individual document. Result items are in the same order as the input collection.

        Attributes:
            items (list[EnrichedBulkOperationResult]): The array that contains the enriched bulk operation results.
            name (str | Unset): The name of the collection.
            start (int | Unset): The zero-based index of the first item in the collection.
            limit (int | Unset): The number of items that were requested for the collection.
            count (int | Unset): If populated, indicates the number of items in the collection.
            accept (str | Unset): A space-delimited list of media types from which an `Accept` header can be constructed.
            links (list[SasLink] | Unset): The links that apply to the collection.
            version (int | Unset): The version number of the collection representation. This representation is version 2.
    """

    items: list[EnrichedBulkOperationResult]
    name: str | Unset = UNSET
    start: int | Unset = UNSET
    limit: int | Unset = UNSET
    count: int | Unset = UNSET
    accept: str | Unset = UNSET
    links: list[SasLink] | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        name = self.name

        start = self.start

        limit = self.limit

        count = self.count

        accept = self.accept

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "items": items,
        })
        if name is not UNSET:
            field_dict["name"] = name
        if start is not UNSET:
            field_dict["start"] = start
        if limit is not UNSET:
            field_dict["limit"] = limit
        if count is not UNSET:
            field_dict["count"] = count
        if accept is not UNSET:
            field_dict["accept"] = accept
        if links is not UNSET:
            field_dict["links"] = links
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.enriched_bulk_operation_result import (
            EnrichedBulkOperationResult,  # noqa: PLC0415
        )
        from ..models.sas_link import SasLink  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items") or []
        for items_item_data in _items:
            items_item = EnrichedBulkOperationResult.from_dict(items_item_data)

            items.append(items_item)

        name = d.pop("name", UNSET)

        start = d.pop("start", UNSET)

        limit = d.pop("limit", UNSET)

        count = d.pop("count", UNSET)

        accept = d.pop("accept", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[SasLink] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = SasLink.from_dict(links_item_data)

                links.append(links_item)

        version = d.pop("version", UNSET)

        enriched_bulk_operation_result_collection = cls(
            items=items,
            name=name,
            start=start,
            limit=limit,
            count=count,
            accept=accept,
            links=links,
            version=version,
        )

        enriched_bulk_operation_result_collection.additional_properties = d
        return enriched_bulk_operation_result_collection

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

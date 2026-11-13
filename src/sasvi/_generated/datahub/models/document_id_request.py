# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DocumentIdRequest")


@_attrs_define
class DocumentIdRequest:
    """A request for a collection of documents by ID.

    Attributes:
        document_ids (list[str] | Unset): An array of document ID values for the entity type that is associated with the
            request.
        start (int | Unset): The starting index of the first document in a page. Default: 0.
        limit (int | Unset): The maximum number of documents to return in this page of results. The actual number of
            returned documents is fewer if the collection is exhausted.
             Default: 20.
        depth (str | Unset): Supported values: <ul>
              <li>'0' - No child documents are included in each document</li>
              <li>'1' - Child documents are included in each document if they exist for that document</li>
            </ul>
             Default: '0'.
        include_display_label (bool | Unset): Generate and include the display label in the document. Default: False.
        sort_by (str | Unset): Sort a collection by field name. The sorting syntax is defined in the [SAS REST reference
            guide](https://developer.sas.com/rest-apis/svi-datahub-v{{latest_version}}/docs/getting-started/usage-
            notes#sorting). Only "ascending" and "descending" are supported. Sorting
            behavior is dependent on the type of underlying database in which the document data is stored. Because of this,
            there is a chance that the sorting behavior might differ between entity types. Sorting is not applied by
            default.
    """

    document_ids: list[str] | Unset = UNSET
    start: int | Unset = 0
    limit: int | Unset = 20
    depth: str | Unset = "0"
    include_display_label: bool | Unset = False
    sort_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        document_ids: list[str] | Unset = UNSET
        if not isinstance(self.document_ids, Unset):
            document_ids = self.document_ids

        start = self.start

        limit = self.limit

        depth = self.depth

        include_display_label = self.include_display_label

        sort_by = self.sort_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if document_ids is not UNSET:
            field_dict["documentIds"] = document_ids
        if start is not UNSET:
            field_dict["start"] = start
        if limit is not UNSET:
            field_dict["limit"] = limit
        if depth is not UNSET:
            field_dict["depth"] = depth
        if include_display_label is not UNSET:
            field_dict["includeDisplayLabel"] = include_display_label
        if sort_by is not UNSET:
            field_dict["sortBy"] = sort_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        document_ids = cast(list[str], d.pop("documentIds", UNSET))

        start = d.pop("start", UNSET)

        limit = d.pop("limit", UNSET)

        depth = d.pop("depth", UNSET)

        include_display_label = d.pop("includeDisplayLabel", UNSET)

        sort_by = d.pop("sortBy", UNSET)

        document_id_request = cls(
            document_ids=document_ids,
            start=start,
            limit=limit,
            depth=depth,
            include_display_label=include_display_label,
            sort_by=sort_by,
        )

        document_id_request.additional_properties = d
        return document_id_request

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

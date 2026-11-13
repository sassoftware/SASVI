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
    from ..models.object_identifier import ObjectIdentifier


T = TypeVar("T", bound="AnalyticsSankeyLink")


@_attrs_define
class AnalyticsSankeyLink:
    """A link in a Sankey diagram.

    Attributes:
        from_node (int | Unset): The unique identifier of the `from` node.
        to_node (int | Unset): The unique identifier of the `to` node.
        frequency_count (int | Unset): The number of times the `from` and `to` values or phrases appear in the Corpus.
        object_ids (list[ObjectIdentifier] | Unset): The list of identifiers for the objects that contain the `from` and
            `to` values or phrases. These can be used in a request to /searches to retrieve the objects.
    """

    from_node: int | Unset = UNSET
    to_node: int | Unset = UNSET
    frequency_count: int | Unset = UNSET
    object_ids: list[ObjectIdentifier] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from_node = self.from_node

        to_node = self.to_node

        frequency_count = self.frequency_count

        object_ids: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.object_ids, Unset):
            object_ids = []
            for object_ids_item_data in self.object_ids:
                object_ids_item = object_ids_item_data.to_dict()
                object_ids.append(object_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if from_node is not UNSET:
            field_dict["fromNode"] = from_node
        if to_node is not UNSET:
            field_dict["toNode"] = to_node
        if frequency_count is not UNSET:
            field_dict["frequencyCount"] = frequency_count
        if object_ids is not UNSET:
            field_dict["objectIds"] = object_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.object_identifier import ObjectIdentifier  # noqa: PLC0415

        d = dict(src_dict)
        from_node = d.pop("fromNode", UNSET)

        to_node = d.pop("toNode", UNSET)

        frequency_count = d.pop("frequencyCount", UNSET)

        _object_ids = d.pop("objectIds", UNSET)
        if _object_ids is None:
            _object_ids = null_as_unset(cls.__name__, "objectIds")
        object_ids: list[ObjectIdentifier] | Unset = UNSET
        if _object_ids is not UNSET:
            object_ids = []
            for object_ids_item_data in _object_ids:
                object_ids_item = ObjectIdentifier.from_dict(object_ids_item_data)

                object_ids.append(object_ids_item)

        analytics_sankey_link = cls(
            from_node=from_node,
            to_node=to_node,
            frequency_count=frequency_count,
            object_ids=object_ids,
        )

        analytics_sankey_link.additional_properties = d
        return analytics_sankey_link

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

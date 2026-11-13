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


T = TypeVar("T", bound="QueryTypeObject")


@_attrs_define
class QueryTypeObject:
    """This query allows objects to be searched by their type and identifier. Objects with matching types and identifiers
    are included in the search results. These values are not necessarily expected to be known by users and clients but
    rather they can be extracted from an earlier search result.

        Attributes:
            object_ids (list[ObjectIdentifier] | Unset): The identifiers for the objects to be included in the search
                results.
    """

    object_ids: list[ObjectIdentifier] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        object_ids: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.object_ids, Unset):
            object_ids = []
            for object_ids_item_data in self.object_ids:
                object_ids_item = object_ids_item_data.to_dict()
                object_ids.append(object_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if object_ids is not UNSET:
            field_dict["objectIds"] = object_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.object_identifier import ObjectIdentifier  # noqa: PLC0415

        d = dict(src_dict)
        _object_ids = d.pop("objectIds", UNSET)
        if _object_ids is None:
            _object_ids = null_as_unset(cls.__name__, "objectIds")
        object_ids: list[ObjectIdentifier] | Unset = UNSET
        if _object_ids is not UNSET:
            object_ids = []
            for object_ids_item_data in _object_ids:
                object_ids_item = ObjectIdentifier.from_dict(object_ids_item_data)

                object_ids.append(object_ids_item)

        query_type_object = cls(
            object_ids=object_ids,
        )

        query_type_object.additional_properties = d
        return query_type_object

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

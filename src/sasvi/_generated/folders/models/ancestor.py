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
    from ..models.folder import Folder


T = TypeVar("T", bound="Ancestor")


@_attrs_define
class Ancestor:
    """An ancestor entry that is returned from an ancestor's request.

    Attributes:
        child_uri (str | Unset): The URI whose ancestry was requested.
        ancestors (list[Folder] | Unset): An ordered list of the folders that parent the URI, starting with the
            immediate parent.
        version (int | Unset): This media type's schema version number. This representation is version 1.
    """

    child_uri: str | Unset = UNSET
    ancestors: list[Folder] | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        child_uri = self.child_uri

        ancestors: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.ancestors, Unset):
            ancestors = []
            for ancestors_item_data in self.ancestors:
                ancestors_item = ancestors_item_data.to_dict()
                ancestors.append(ancestors_item)

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if child_uri is not UNSET:
            field_dict["childUri"] = child_uri
        if ancestors is not UNSET:
            field_dict["ancestors"] = ancestors
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.folder import Folder  # noqa: PLC0415

        d = dict(src_dict)
        child_uri = d.pop("childUri", UNSET)

        _ancestors = d.pop("ancestors", UNSET)
        if _ancestors is None:
            _ancestors = null_as_unset(cls.__name__, "ancestors")
        ancestors: list[Folder] | Unset = UNSET
        if _ancestors is not UNSET:
            ancestors = []
            for ancestors_item_data in _ancestors:
                ancestors_item = Folder.from_dict(ancestors_item_data)

                ancestors.append(ancestors_item)

        version = d.pop("version", UNSET)

        ancestor = cls(
            child_uri=child_uri,
            ancestors=ancestors,
            version=version,
        )

        ancestor.additional_properties = d
        return ancestor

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

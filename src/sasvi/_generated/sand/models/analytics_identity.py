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
    from ..models.analytics_identity_alias import AnalyticsIdentityAlias


T = TypeVar("T", bound="AnalyticsIdentity")


@_attrs_define
class AnalyticsIdentity:
    """The identity for a person, organization, or location entity that was resolved by the text analytics job.

    Attributes:
        name (str | Unset): The identity name.
        frequency_count (int | Unset): The total number of occurrences of this identity.
        aliases (list[AnalyticsIdentityAlias] | Unset): The aliases for this identity.
    """

    name: str | Unset = UNSET
    frequency_count: int | Unset = UNSET
    aliases: list[AnalyticsIdentityAlias] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        frequency_count = self.frequency_count

        aliases: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.aliases, Unset):
            aliases = []
            for aliases_item_data in self.aliases:
                aliases_item = aliases_item_data.to_dict()
                aliases.append(aliases_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if frequency_count is not UNSET:
            field_dict["frequencyCount"] = frequency_count
        if aliases is not UNSET:
            field_dict["aliases"] = aliases

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.analytics_identity_alias import AnalyticsIdentityAlias  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name", UNSET)

        frequency_count = d.pop("frequencyCount", UNSET)

        _aliases = d.pop("aliases", UNSET)
        if _aliases is None:
            _aliases = null_as_unset(cls.__name__, "aliases")
        aliases: list[AnalyticsIdentityAlias] | Unset = UNSET
        if _aliases is not UNSET:
            aliases = []
            for aliases_item_data in _aliases:
                aliases_item = AnalyticsIdentityAlias.from_dict(aliases_item_data)

                aliases.append(aliases_item)

        analytics_identity = cls(
            name=name,
            frequency_count=frequency_count,
            aliases=aliases,
        )

        analytics_identity.additional_properties = d
        return analytics_identity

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

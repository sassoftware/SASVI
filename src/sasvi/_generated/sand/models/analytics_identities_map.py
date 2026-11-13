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
    from ..models.analytics_identity import AnalyticsIdentity


T = TypeVar("T", bound="AnalyticsIdentitiesMap")


@_attrs_define
class AnalyticsIdentitiesMap:
    """The identities keyed by category (person, organization, or location). Resolved entity results matching any of the
    aliases are grouped under the respective identity name.

        Attributes:
            person (list[AnalyticsIdentity] | Unset): The resolved person entities.
            organization (list[AnalyticsIdentity] | Unset): The resolved organization entities.
            location (list[AnalyticsIdentity] | Unset): The resolved location entities.
    """

    person: list[AnalyticsIdentity] | Unset = UNSET
    organization: list[AnalyticsIdentity] | Unset = UNSET
    location: list[AnalyticsIdentity] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        person: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.person, Unset):
            person = []
            for person_item_data in self.person:
                person_item = person_item_data.to_dict()
                person.append(person_item)

        organization: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.organization, Unset):
            organization = []
            for organization_item_data in self.organization:
                organization_item = organization_item_data.to_dict()
                organization.append(organization_item)

        location: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.location, Unset):
            location = []
            for location_item_data in self.location:
                location_item = location_item_data.to_dict()
                location.append(location_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if person is not UNSET:
            field_dict["person"] = person
        if organization is not UNSET:
            field_dict["organization"] = organization
        if location is not UNSET:
            field_dict["location"] = location

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.analytics_identity import AnalyticsIdentity  # noqa: PLC0415

        d = dict(src_dict)
        _person = d.pop("person", UNSET)
        if _person is None:
            _person = null_as_unset(cls.__name__, "person")
        person: list[AnalyticsIdentity] | Unset = UNSET
        if _person is not UNSET:
            person = []
            for person_item_data in _person:
                person_item = AnalyticsIdentity.from_dict(person_item_data)

                person.append(person_item)

        _organization = d.pop("organization", UNSET)
        if _organization is None:
            _organization = null_as_unset(cls.__name__, "organization")
        organization: list[AnalyticsIdentity] | Unset = UNSET
        if _organization is not UNSET:
            organization = []
            for organization_item_data in _organization:
                organization_item = AnalyticsIdentity.from_dict(organization_item_data)

                organization.append(organization_item)

        _location = d.pop("location", UNSET)
        if _location is None:
            _location = null_as_unset(cls.__name__, "location")
        location: list[AnalyticsIdentity] | Unset = UNSET
        if _location is not UNSET:
            location = []
            for location_item_data in _location:
                location_item = AnalyticsIdentity.from_dict(location_item_data)

                location.append(location_item)

        analytics_identities_map = cls(
            person=person,
            organization=organization,
            location=location,
        )

        analytics_identities_map.additional_properties = d
        return analytics_identities_map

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

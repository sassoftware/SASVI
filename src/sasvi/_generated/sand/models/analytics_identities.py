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
    from ..models.analytics_identities_map import AnalyticsIdentitiesMap
    from ..models.error_2 import Error2
    from ..models.link import Link


T = TypeVar("T", bound="AnalyticsIdentities")


@_attrs_define
class AnalyticsIdentities:
    """The response from /analytics/{jobId}/identities containing the identities for the person, organization, and location
    entities that were resolved by the text analytics job.

        Attributes:
            version (int | Unset): The representation version (2).
            identifier (str | Unset): The identifier for the analytics job from the request.
            identities (AnalyticsIdentitiesMap | Unset): The identities keyed by category (person, organization, or
                location). Resolved entity results matching any of the aliases are grouped under the respective identity name.
            errors (list[Error2] | Unset): Any errors relating to the text analytics job.
            links (list[Link] | Unset): Zero or more links to related resources or operations. See the link relations table
                for a description of the link types.
    """

    version: int | Unset = UNSET
    identifier: str | Unset = UNSET
    identities: AnalyticsIdentitiesMap | Unset = UNSET
    errors: list[Error2] | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        identifier = self.identifier

        identities: dict[str, Any] | Unset = UNSET
        if not isinstance(self.identities, Unset):
            identities = self.identities.to_dict()

        errors: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.errors, Unset):
            errors = []
            for errors_item_data in self.errors:
                errors_item = errors_item_data.to_dict()
                errors.append(errors_item)

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if identifier is not UNSET:
            field_dict["identifier"] = identifier
        if identities is not UNSET:
            field_dict["identities"] = identities
        if errors is not UNSET:
            field_dict["errors"] = errors
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.analytics_identities_map import AnalyticsIdentitiesMap  # noqa: PLC0415
        from ..models.error_2 import Error2  # noqa: PLC0415
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        identifier = d.pop("identifier", UNSET)

        _identities = d.pop("identities", UNSET)
        if _identities is None:
            _identities = null_as_unset(cls.__name__, "identities")
        identities: AnalyticsIdentitiesMap | Unset
        if isinstance(_identities, Unset):
            identities = UNSET
        else:
            identities = AnalyticsIdentitiesMap.from_dict(_identities)

        _errors = d.pop("errors", UNSET)
        if _errors is None:
            _errors = null_as_unset(cls.__name__, "errors")
        errors: list[Error2] | Unset = UNSET
        if _errors is not UNSET:
            errors = []
            for errors_item_data in _errors:
                errors_item = Error2.from_dict(errors_item_data)

                errors.append(errors_item)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        analytics_identities = cls(
            version=version,
            identifier=identifier,
            identities=identities,
            errors=errors,
            links=links,
        )

        analytics_identities.additional_properties = d
        return analytics_identities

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

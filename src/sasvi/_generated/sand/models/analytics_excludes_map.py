# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AnalyticsExcludesMap")


@_attrs_define
class AnalyticsExcludesMap:
    """The optional list of terms, phrases, topics, and entities to exclude from the analytics results keyed by category.

    Attributes:
        unigram (list[str] | Unset): The list of terms to exclude.
        bigram (list[str] | Unset): The list of bigram phrases to exclude.
        trigram (list[str] | Unset): The list of trigram phrases to exclude.
        person (list[str] | Unset): The list of person entities to exclude.
        organization (list[str] | Unset): The list of organization entities to exclude.
        location (list[str] | Unset): The list of location entities to exclude.
        significant_term (list[str] | Unset): The list of significant terms to exclude.
        topic (list[str] | Unset): The list of topics to exclude.
    """

    unigram: list[str] | Unset = UNSET
    bigram: list[str] | Unset = UNSET
    trigram: list[str] | Unset = UNSET
    person: list[str] | Unset = UNSET
    organization: list[str] | Unset = UNSET
    location: list[str] | Unset = UNSET
    significant_term: list[str] | Unset = UNSET
    topic: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        unigram: list[str] | Unset = UNSET
        if not isinstance(self.unigram, Unset):
            unigram = self.unigram

        bigram: list[str] | Unset = UNSET
        if not isinstance(self.bigram, Unset):
            bigram = self.bigram

        trigram: list[str] | Unset = UNSET
        if not isinstance(self.trigram, Unset):
            trigram = self.trigram

        person: list[str] | Unset = UNSET
        if not isinstance(self.person, Unset):
            person = self.person

        organization: list[str] | Unset = UNSET
        if not isinstance(self.organization, Unset):
            organization = self.organization

        location: list[str] | Unset = UNSET
        if not isinstance(self.location, Unset):
            location = self.location

        significant_term: list[str] | Unset = UNSET
        if not isinstance(self.significant_term, Unset):
            significant_term = self.significant_term

        topic: list[str] | Unset = UNSET
        if not isinstance(self.topic, Unset):
            topic = self.topic

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if unigram is not UNSET:
            field_dict["unigram"] = unigram
        if bigram is not UNSET:
            field_dict["bigram"] = bigram
        if trigram is not UNSET:
            field_dict["trigram"] = trigram
        if person is not UNSET:
            field_dict["person"] = person
        if organization is not UNSET:
            field_dict["organization"] = organization
        if location is not UNSET:
            field_dict["location"] = location
        if significant_term is not UNSET:
            field_dict["significantTerm"] = significant_term
        if topic is not UNSET:
            field_dict["topic"] = topic

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        unigram = cast(list[str], d.pop("unigram", UNSET))

        bigram = cast(list[str], d.pop("bigram", UNSET))

        trigram = cast(list[str], d.pop("trigram", UNSET))

        person = cast(list[str], d.pop("person", UNSET))

        organization = cast(list[str], d.pop("organization", UNSET))

        location = cast(list[str], d.pop("location", UNSET))

        significant_term = cast(list[str], d.pop("significantTerm", UNSET))

        topic = cast(list[str], d.pop("topic", UNSET))

        analytics_excludes_map = cls(
            unigram=unigram,
            bigram=bigram,
            trigram=trigram,
            person=person,
            organization=organization,
            location=location,
            significant_term=significant_term,
            topic=topic,
        )

        analytics_excludes_map.additional_properties = d
        return analytics_excludes_map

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

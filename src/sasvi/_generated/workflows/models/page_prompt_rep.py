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
    from ..models.page_details_rep import PageDetailsRep


T = TypeVar("T", bound="PagePromptRep")


@_attrs_define
class PagePromptRep:
    """The page template used when completing workflow tasks.

    Attributes:
        defaults (list[PageDetailsRep] | Unset): The default page template used.
        mobile (list[PageDetailsRep] | Unset): The page template used for mobile clients.
    """

    defaults: list[PageDetailsRep] | Unset = UNSET
    mobile: list[PageDetailsRep] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        defaults: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.defaults, Unset):
            defaults = []
            for defaults_item_data in self.defaults:
                defaults_item = defaults_item_data.to_dict()
                defaults.append(defaults_item)

        mobile: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.mobile, Unset):
            mobile = []
            for mobile_item_data in self.mobile:
                mobile_item = mobile_item_data.to_dict()
                mobile.append(mobile_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if defaults is not UNSET:
            field_dict["defaults"] = defaults
        if mobile is not UNSET:
            field_dict["mobile"] = mobile

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.page_details_rep import PageDetailsRep  # noqa: PLC0415

        d = dict(src_dict)
        _defaults = d.pop("defaults", UNSET)
        if _defaults is None:
            _defaults = null_as_unset(cls.__name__, "defaults")
        defaults: list[PageDetailsRep] | Unset = UNSET
        if _defaults is not UNSET:
            defaults = []
            for defaults_item_data in _defaults:
                defaults_item = PageDetailsRep.from_dict(defaults_item_data)

                defaults.append(defaults_item)

        _mobile = d.pop("mobile", UNSET)
        if _mobile is None:
            _mobile = null_as_unset(cls.__name__, "mobile")
        mobile: list[PageDetailsRep] | Unset = UNSET
        if _mobile is not UNSET:
            mobile = []
            for mobile_item_data in _mobile:
                mobile_item = PageDetailsRep.from_dict(mobile_item_data)

                mobile.append(mobile_item)

        page_prompt_rep = cls(
            defaults=defaults,
            mobile=mobile,
        )

        page_prompt_rep.additional_properties = d
        return page_prompt_rep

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

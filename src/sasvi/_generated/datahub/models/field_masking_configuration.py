# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="FieldMaskingConfiguration")


@_attrs_define
class FieldMaskingConfiguration:
    """A representation of the masking configuration for a single field.

    Attributes:
        current_user_is_authorized_to_reveal (bool | Unset): Indicates whether the current user is authorized to reveal
            the masked value.
        reveal_url (str | Unset): A URL that can be used to request the raw (unmasked) value of the field.
    """

    current_user_is_authorized_to_reveal: bool | Unset = UNSET
    reveal_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        current_user_is_authorized_to_reveal = self.current_user_is_authorized_to_reveal

        reveal_url = self.reveal_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if current_user_is_authorized_to_reveal is not UNSET:
            field_dict["currentUserIsAuthorizedToReveal"] = current_user_is_authorized_to_reveal
        if reveal_url is not UNSET:
            field_dict["revealUrl"] = reveal_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        current_user_is_authorized_to_reveal = d.pop("currentUserIsAuthorizedToReveal", UNSET)

        reveal_url = d.pop("revealUrl", UNSET)

        field_masking_configuration = cls(
            current_user_is_authorized_to_reveal=current_user_is_authorized_to_reveal,
            reveal_url=reveal_url,
        )

        field_masking_configuration.additional_properties = d
        return field_masking_configuration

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ClientSecretIn")


@_attrs_define
class ClientSecretIn:
    """The client secret information.

    Attributes:
        client_id (str): The client identifier that is unique within identity zone.
        secret (str): The new client secret.
        old_secret (str | Unset): The valid client secret before updating. This is optional if authenticated as an admin
            client. Otherwise, it is required.
        change_mode (str | Unset): (Optional) The default is UPDATE. If change mode is set to ADD, then the new secret
            is added to the existing one. If the change mode is set to DELETE, then the old secret is deleted to support
            secret rotation. Only two client secrets are supported at any given time.
    """

    client_id: str
    secret: str
    old_secret: str | Unset = UNSET
    change_mode: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        client_id = self.client_id

        secret = self.secret

        old_secret = self.old_secret

        change_mode = self.change_mode

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "clientId": client_id,
            "secret": secret,
        })
        if old_secret is not UNSET:
            field_dict["oldSecret"] = old_secret
        if change_mode is not UNSET:
            field_dict["changeMode"] = change_mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        client_id = d.pop("clientId")

        secret = d.pop("secret")

        old_secret = d.pop("oldSecret", UNSET)

        change_mode = d.pop("changeMode", UNSET)

        client_secret_in = cls(
            client_id=client_id,
            secret=secret,
            old_secret=old_secret,
            change_mode=change_mode,
        )

        client_secret_in.additional_properties = d
        return client_secret_in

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

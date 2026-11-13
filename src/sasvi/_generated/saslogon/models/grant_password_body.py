# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GrantPasswordBody")


@_attrs_define
class GrantPasswordBody:
    """
    Attributes:
        grant_type (str): The type of authentication used to obtain the token. In this case, 'password'.
        username (str): The username of the end user for whom the client is obtaining an access token on behalf of.
        password (str): The end user's password.
        client_id (str | Unset): The client identifier for the registered OAuth client and recipient of the token.
            Optional if this information is passed as part of the Authorization header.
        client_secret (str | Unset): The client secret for the registered OAuth client. Optional if this information is
            passed as part of the Authorization header.
        response_type (str | Unset): The type of token that should be issued.
        scope (str | Unset): The space-limited list of scopes. Usually omitted, defaults to the scope registered to the
            client.
    """

    grant_type: str
    username: str
    password: str
    client_id: str | Unset = UNSET
    client_secret: str | Unset = UNSET
    response_type: str | Unset = UNSET
    scope: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        grant_type = self.grant_type

        username = self.username

        password = self.password

        client_id = self.client_id

        client_secret = self.client_secret

        response_type = self.response_type

        scope = self.scope

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "grant_type": grant_type,
            "username": username,
            "password": password,
        })
        if client_id is not UNSET:
            field_dict["client_id"] = client_id
        if client_secret is not UNSET:
            field_dict["client_secret"] = client_secret
        if response_type is not UNSET:
            field_dict["response_type"] = response_type
        if scope is not UNSET:
            field_dict["scope"] = scope

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        grant_type = d.pop("grant_type")

        username = d.pop("username")

        password = d.pop("password")

        client_id = d.pop("client_id", UNSET)

        client_secret = d.pop("client_secret", UNSET)

        response_type = d.pop("response_type", UNSET)

        scope = d.pop("scope", UNSET)

        grant_password_body = cls(
            grant_type=grant_type,
            username=username,
            password=password,
            client_id=client_id,
            client_secret=client_secret,
            response_type=response_type,
            scope=scope,
        )

        grant_password_body.additional_properties = d
        return grant_password_body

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

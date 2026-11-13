# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GrantPasswordResponse200")


@_attrs_define
class GrantPasswordResponse200:
    """
    Attributes:
        access_token (str | Unset): The access token to use for subsequent API calls.
        token_type (str | Unset): The type of access token issued (for example, 'bearer').
        id_token (str | Unset): The OIDC token that may be used by the client to authenticate the end user.
        refresh_token (str | Unset): The refresh token that may be used by the client to obtain new access tokens.
        expires_in (int | Unset): The number of seconds until the token expires.
        scope (str | Unset): The space-limited list of scopes authorized for this client.
        refresh_expires_in (int | Unset): The number of seconds until the refresh token expires.
        refresh_revocable (bool | Unset): Indicates if the returned refresh token is revocable.
        revocable (bool | Unset): Indicates if the returned token is revocable.
        jti (str | Unset): The globally unique identifier for this token.
    """

    access_token: str | Unset = UNSET
    token_type: str | Unset = UNSET
    id_token: str | Unset = UNSET
    refresh_token: str | Unset = UNSET
    expires_in: int | Unset = UNSET
    scope: str | Unset = UNSET
    refresh_expires_in: int | Unset = UNSET
    refresh_revocable: bool | Unset = UNSET
    revocable: bool | Unset = UNSET
    jti: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        access_token = self.access_token

        token_type = self.token_type

        id_token = self.id_token

        refresh_token = self.refresh_token

        expires_in = self.expires_in

        scope = self.scope

        refresh_expires_in = self.refresh_expires_in

        refresh_revocable = self.refresh_revocable

        revocable = self.revocable

        jti = self.jti

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if access_token is not UNSET:
            field_dict["access_token"] = access_token
        if token_type is not UNSET:
            field_dict["token_type"] = token_type
        if id_token is not UNSET:
            field_dict["id_token"] = id_token
        if refresh_token is not UNSET:
            field_dict["refresh_token"] = refresh_token
        if expires_in is not UNSET:
            field_dict["expires_in"] = expires_in
        if scope is not UNSET:
            field_dict["scope"] = scope
        if refresh_expires_in is not UNSET:
            field_dict["refresh_expires_in"] = refresh_expires_in
        if refresh_revocable is not UNSET:
            field_dict["refresh_revocable"] = refresh_revocable
        if revocable is not UNSET:
            field_dict["revocable"] = revocable
        if jti is not UNSET:
            field_dict["jti"] = jti

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        access_token = d.pop("access_token", UNSET)

        token_type = d.pop("token_type", UNSET)

        id_token = d.pop("id_token", UNSET)

        refresh_token = d.pop("refresh_token", UNSET)

        expires_in = d.pop("expires_in", UNSET)

        scope = d.pop("scope", UNSET)

        refresh_expires_in = d.pop("refresh_expires_in", UNSET)

        refresh_revocable = d.pop("refresh_revocable", UNSET)

        revocable = d.pop("revocable", UNSET)

        jti = d.pop("jti", UNSET)

        grant_password_response_200 = cls(
            access_token=access_token,
            token_type=token_type,
            id_token=id_token,
            refresh_token=refresh_token,
            expires_in=expires_in,
            scope=scope,
            refresh_expires_in=refresh_expires_in,
            refresh_revocable=refresh_revocable,
            revocable=revocable,
            jti=jti,
        )

        grant_password_response_200.additional_properties = d
        return grant_password_response_200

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

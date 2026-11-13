# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Client")


@_attrs_define
class Client:
    """The OAuth client information that is returned from the server response.

    Attributes:
        client_id (str): The client identifier that is unique within identity zone.
        authorized_grant_types (list[str]): The list of grant types that can be used to obtain a token with this client.
            Types can include authorization_code, password, implicit, and client_credentials.
        redirect_uri (list[str] | Unset): The allowed URI pattern for redirect during authorization or
            "urn:ietf:wg:oauth:2.0:oob" for out-of-band delivery.
        scope (list[str] | Unset): The list of scopes allowed for the client to obtain on behalf of users, when using
            any grant type other than "client_credentials". For most SAS Viya APIs, "openid" and "uaa.user" are sufficient.
            For client applications that only use the grant type "client_credentials" and therefore do not act on behalf of
            users, use the default scope "uaa.none".
        resource_ids (list[str] | Unset): The resources that the client is allowed to access.
        authorities (list[str] | Unset): The list of groups the client is a member of, to access resources and
            endpoints.
        autoapprove (list[str] | Unset): The scopes that do not require user approval, or a simple Boolean value to
            apply to all scopes.
        access_token_validity (int | Unset): The time in seconds to access token expiration after it is issued.
        refresh_token_validity (int | Unset): The time in seconds to refresh token expiration after it is issued.
        allowedproviders (list[str] | Unset): The list of the origin keys (alias) for identity providers that the client
            is limited to. Null implies any identity provider is allowed.
        name (str | Unset): The human-readable name for the client.
        token_salt (str | Unset): A random string that is used to generate the client's revocation key. Change this
            value to revoke all active tokens for the client.
        createdwith (str | Unset): The scope that the bearer token had when the client was created.
        approvals_deleted (bool | Unset): An indication whether the approvals were deleted for the client and an audit
            event was sent.
        required_user_groups (list[str] | Unset): A list of group names. If a user does not belong to all the required
            groups, the user will not be authenticated and no tokens are issued to this client for that user. If this field
            is not specified, authentication and token issuance proceeds normally.
        client_secret (str | Unset): The secret string used for authenticating as this client. To support secret
            rotation this can be a space-delimited string of two secrets. This is required if the client allows
            authorization_code or client_credentials grant type.
        last_modified (int | Unset): The epoch (milliseconds) of the moment the client information was last altered.
    """

    client_id: str
    authorized_grant_types: list[str]
    redirect_uri: list[str] | Unset = UNSET
    scope: list[str] | Unset = UNSET
    resource_ids: list[str] | Unset = UNSET
    authorities: list[str] | Unset = UNSET
    autoapprove: list[str] | Unset = UNSET
    access_token_validity: int | Unset = UNSET
    refresh_token_validity: int | Unset = UNSET
    allowedproviders: list[str] | Unset = UNSET
    name: str | Unset = UNSET
    token_salt: str | Unset = UNSET
    createdwith: str | Unset = UNSET
    approvals_deleted: bool | Unset = UNSET
    required_user_groups: list[str] | Unset = UNSET
    client_secret: str | Unset = UNSET
    last_modified: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        client_id = self.client_id

        authorized_grant_types = self.authorized_grant_types

        redirect_uri: list[str] | Unset = UNSET
        if not isinstance(self.redirect_uri, Unset):
            redirect_uri = self.redirect_uri

        scope: list[str] | Unset = UNSET
        if not isinstance(self.scope, Unset):
            scope = self.scope

        resource_ids: list[str] | Unset = UNSET
        if not isinstance(self.resource_ids, Unset):
            resource_ids = self.resource_ids

        authorities: list[str] | Unset = UNSET
        if not isinstance(self.authorities, Unset):
            authorities = self.authorities

        autoapprove: list[str] | Unset = UNSET
        if not isinstance(self.autoapprove, Unset):
            autoapprove = self.autoapprove

        access_token_validity = self.access_token_validity

        refresh_token_validity = self.refresh_token_validity

        allowedproviders: list[str] | Unset = UNSET
        if not isinstance(self.allowedproviders, Unset):
            allowedproviders = self.allowedproviders

        name = self.name

        token_salt = self.token_salt

        createdwith = self.createdwith

        approvals_deleted = self.approvals_deleted

        required_user_groups: list[str] | Unset = UNSET
        if not isinstance(self.required_user_groups, Unset):
            required_user_groups = self.required_user_groups

        client_secret = self.client_secret

        last_modified = self.last_modified

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "client_id": client_id,
            "authorized_grant_types": authorized_grant_types,
        })
        if redirect_uri is not UNSET:
            field_dict["redirect_uri"] = redirect_uri
        if scope is not UNSET:
            field_dict["scope"] = scope
        if resource_ids is not UNSET:
            field_dict["resource_ids"] = resource_ids
        if authorities is not UNSET:
            field_dict["authorities"] = authorities
        if autoapprove is not UNSET:
            field_dict["autoapprove"] = autoapprove
        if access_token_validity is not UNSET:
            field_dict["access_token_validity"] = access_token_validity
        if refresh_token_validity is not UNSET:
            field_dict["refresh_token_validity"] = refresh_token_validity
        if allowedproviders is not UNSET:
            field_dict["allowedproviders"] = allowedproviders
        if name is not UNSET:
            field_dict["name"] = name
        if token_salt is not UNSET:
            field_dict["token_salt"] = token_salt
        if createdwith is not UNSET:
            field_dict["createdwith"] = createdwith
        if approvals_deleted is not UNSET:
            field_dict["approvals_deleted"] = approvals_deleted
        if required_user_groups is not UNSET:
            field_dict["required_user_groups"] = required_user_groups
        if client_secret is not UNSET:
            field_dict["client_secret"] = client_secret
        if last_modified is not UNSET:
            field_dict["lastModified"] = last_modified

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        client_id = d.pop("client_id")

        authorized_grant_types = cast(list[str], d.pop("authorized_grant_types"))

        redirect_uri = cast(list[str], d.pop("redirect_uri", UNSET))

        scope = cast(list[str], d.pop("scope", UNSET))

        resource_ids = cast(list[str], d.pop("resource_ids", UNSET))

        authorities = cast(list[str], d.pop("authorities", UNSET))

        autoapprove = cast(list[str], d.pop("autoapprove", UNSET))

        access_token_validity = d.pop("access_token_validity", UNSET)

        refresh_token_validity = d.pop("refresh_token_validity", UNSET)

        allowedproviders = cast(list[str], d.pop("allowedproviders", UNSET))

        name = d.pop("name", UNSET)

        token_salt = d.pop("token_salt", UNSET)

        createdwith = d.pop("createdwith", UNSET)

        approvals_deleted = d.pop("approvals_deleted", UNSET)

        required_user_groups = cast(list[str], d.pop("required_user_groups", UNSET))

        client_secret = d.pop("client_secret", UNSET)

        last_modified = d.pop("lastModified", UNSET)

        client = cls(
            client_id=client_id,
            authorized_grant_types=authorized_grant_types,
            redirect_uri=redirect_uri,
            scope=scope,
            resource_ids=resource_ids,
            authorities=authorities,
            autoapprove=autoapprove,
            access_token_validity=access_token_validity,
            refresh_token_validity=refresh_token_validity,
            allowedproviders=allowedproviders,
            name=name,
            token_salt=token_salt,
            createdwith=createdwith,
            approvals_deleted=approvals_deleted,
            required_user_groups=required_user_groups,
            client_secret=client_secret,
            last_modified=last_modified,
        )

        client.additional_properties = d
        return client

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.link import Link


T = TypeVar("T", bound="Error2")


@_attrs_define
class Error2:
    """A schema of the standard error format for the alert service.

    Attributes:
        details (list[str] | Unset): Specifies messages that provide additional details about the cause of the error.
        error_code (int | Unset): Specifies the numeric identifier for the error.
        errors (list[Error2] | Unset): Specifies any additional errors that occurred.
        http_status_code (int | Unset): Specifies the HTTP status code for the error.
        id (str | Unset): Specifies the string identifier for the error.
        links (list[Link] | Unset): Specifies the links that apply to the error.
        message (str | Unset): Specifies the message for the error.
        remediation (str | Unset): Specifies a message that describes how to resolve the error.
        version (int | Unset): Specifies the version number of the error representation. This representation is version
            2.
    """

    details: list[str] | Unset = UNSET
    error_code: int | Unset = UNSET
    errors: list[Error2] | Unset = UNSET
    http_status_code: int | Unset = UNSET
    id: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    message: str | Unset = UNSET
    remediation: str | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        details: list[str] | Unset = UNSET
        if not isinstance(self.details, Unset):
            details = self.details

        error_code = self.error_code

        errors: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.errors, Unset):
            errors = []
            for errors_item_data in self.errors:
                errors_item = errors_item_data.to_dict()
                errors.append(errors_item)

        http_status_code = self.http_status_code

        id = self.id

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        message = self.message

        remediation = self.remediation

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if details is not UNSET:
            field_dict["details"] = details
        if error_code is not UNSET:
            field_dict["errorCode"] = error_code
        if errors is not UNSET:
            field_dict["errors"] = errors
        if http_status_code is not UNSET:
            field_dict["httpStatusCode"] = http_status_code
        if id is not UNSET:
            field_dict["id"] = id
        if links is not UNSET:
            field_dict["links"] = links
        if message is not UNSET:
            field_dict["message"] = message
        if remediation is not UNSET:
            field_dict["remediation"] = remediation
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        details = cast(list[str], d.pop("details", UNSET))

        error_code = d.pop("errorCode", UNSET)

        _errors = d.pop("errors", UNSET)
        if _errors is None:
            _errors = null_as_unset(cls.__name__, "errors")
        errors: list[Error2] | Unset = UNSET
        if _errors is not UNSET:
            errors = []
            for errors_item_data in _errors:
                errors_item = Error2.from_dict(errors_item_data)

                errors.append(errors_item)

        http_status_code = d.pop("httpStatusCode", UNSET)

        id = d.pop("id", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        message = d.pop("message", UNSET)

        remediation = d.pop("remediation", UNSET)

        version = d.pop("version", UNSET)

        error_2 = cls(
            details=details,
            error_code=error_code,
            errors=errors,
            http_status_code=http_status_code,
            id=id,
            links=links,
            message=message,
            remediation=remediation,
            version=version,
        )

        error_2.additional_properties = d
        return error_2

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

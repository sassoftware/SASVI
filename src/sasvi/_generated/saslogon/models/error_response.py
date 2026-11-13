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


T = TypeVar("T", bound="ErrorResponse")


@_attrs_define
class ErrorResponse:
    """The representation of an error.

    Attributes:
        http_status_code (int): The HTTP status code for the error.
        version (int): The version number of the error representation. This representation is version 2.
        message (str | Unset): The error message.
        id (str | Unset): The string ID for the error.
        error_code (int | Unset): The numeric ID for the error.
        details (list[str] | Unset): Messages that provide additional details about the cause of the error.
        remediation (str | Unset): A message that describes how to resolve the error.
        errors (list[ErrorResponse] | Unset): Any additional errors that occurred
        links (list[Link] | Unset): The links that apply to the error.
    """

    http_status_code: int
    version: int
    message: str | Unset = UNSET
    id: str | Unset = UNSET
    error_code: int | Unset = UNSET
    details: list[str] | Unset = UNSET
    remediation: str | Unset = UNSET
    errors: list[ErrorResponse] | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        http_status_code = self.http_status_code

        version = self.version

        message = self.message

        id = self.id

        error_code = self.error_code

        details: list[str] | Unset = UNSET
        if not isinstance(self.details, Unset):
            details = self.details

        remediation = self.remediation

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
        field_dict.update({
            "httpStatusCode": http_status_code,
            "version": version,
        })
        if message is not UNSET:
            field_dict["message"] = message
        if id is not UNSET:
            field_dict["id"] = id
        if error_code is not UNSET:
            field_dict["errorCode"] = error_code
        if details is not UNSET:
            field_dict["details"] = details
        if remediation is not UNSET:
            field_dict["remediation"] = remediation
        if errors is not UNSET:
            field_dict["errors"] = errors
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        http_status_code = d.pop("httpStatusCode")

        version = d.pop("version")

        message = d.pop("message", UNSET)

        id = d.pop("id", UNSET)

        error_code = d.pop("errorCode", UNSET)

        details = cast(list[str], d.pop("details", UNSET))

        remediation = d.pop("remediation", UNSET)

        _errors = d.pop("errors", UNSET)
        if _errors is None:
            _errors = null_as_unset(cls.__name__, "errors")
        errors: list[ErrorResponse] | Unset = UNSET
        if _errors is not UNSET:
            errors = []
            for errors_item_data in _errors:
                errors_item = ErrorResponse.from_dict(errors_item_data)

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

        error_response = cls(
            http_status_code=http_status_code,
            version=version,
            message=message,
            id=id,
            error_code=error_code,
            details=details,
            remediation=remediation,
            errors=errors,
            links=links,
        )

        error_response.additional_properties = d
        return error_response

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ErrorResponse")


@_attrs_define
class ErrorResponse:
    """Standard error payload returned by the service.

    Attributes:
        details (list[str] | Unset): Additional details about the error.
        error_code (int | Unset): Application-specific error code.
        http_status_code (int | Unset): HTTP status code associated with the error.
        message (str | Unset):
    """

    details: list[str] | Unset = UNSET
    error_code: int | Unset = UNSET
    http_status_code: int | Unset = UNSET
    message: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        details: list[str] | Unset = UNSET
        if not isinstance(self.details, Unset):
            details = self.details

        error_code = self.error_code

        http_status_code = self.http_status_code

        message = self.message

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if details is not UNSET:
            field_dict["details"] = details
        if error_code is not UNSET:
            field_dict["errorCode"] = error_code
        if http_status_code is not UNSET:
            field_dict["httpStatusCode"] = http_status_code
        if message is not UNSET:
            field_dict["message"] = message

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        details = cast(list[str], d.pop("details", UNSET))

        error_code = d.pop("errorCode", UNSET)

        http_status_code = d.pop("httpStatusCode", UNSET)

        message = d.pop("message", UNSET)

        error_response = cls(
            details=details,
            error_code=error_code,
            http_status_code=http_status_code,
            message=message,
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

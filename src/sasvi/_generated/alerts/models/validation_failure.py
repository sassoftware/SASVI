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
    from ..models.validation_failure_item import ValidationFailureItem


T = TypeVar("T", bound="ValidationFailure")


@_attrs_define
class ValidationFailure:
    """A schema of the generic validation failed response by input validation.

    Attributes:
        error_code (int | Unset): Specifies the numeric identifier for the error.
        message (str | Unset): Specifies the message for the error.
        details (list[str] | Unset): Specifies messages that provide additional details about the cause(s) of the error.
        remediation (str | Unset): Specifies a message that describes how to resolve the error.
        errors (list[ValidationFailureItem] | Unset): List of all validation errors.
    """

    error_code: int | Unset = UNSET
    message: str | Unset = UNSET
    details: list[str] | Unset = UNSET
    remediation: str | Unset = UNSET
    errors: list[ValidationFailureItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        error_code = self.error_code

        message = self.message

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

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if error_code is not UNSET:
            field_dict["errorCode"] = error_code
        if message is not UNSET:
            field_dict["message"] = message
        if details is not UNSET:
            field_dict["details"] = details
        if remediation is not UNSET:
            field_dict["remediation"] = remediation
        if errors is not UNSET:
            field_dict["errors"] = errors

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.validation_failure_item import ValidationFailureItem  # noqa: PLC0415

        d = dict(src_dict)
        error_code = d.pop("errorCode", UNSET)

        message = d.pop("message", UNSET)

        details = cast(list[str], d.pop("details", UNSET))

        remediation = d.pop("remediation", UNSET)

        _errors = d.pop("errors", UNSET)
        if _errors is None:
            _errors = null_as_unset(cls.__name__, "errors")
        errors: list[ValidationFailureItem] | Unset = UNSET
        if _errors is not UNSET:
            errors = []
            for errors_item_data in _errors:
                errors_item = ValidationFailureItem.from_dict(errors_item_data)

                errors.append(errors_item)

        validation_failure = cls(
            error_code=error_code,
            message=message,
            details=details,
            remediation=remediation,
            errors=errors,
        )

        validation_failure.additional_properties = d
        return validation_failure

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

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
    from ..models.sas_error_errors_item import SasErrorErrorsItem
    from ..models.sas_link import SasLink


T = TypeVar("T", bound="SasError")


@_attrs_define
class SasError:
    """The representation of an error. This schema is based on http://{SAS API
    Portal}/reference/schema/application/vnd.sas.error/v2/error2.json.

        Attributes:
            message (str | Unset): The message for the error.
            id (str | Unset): The string ID for the error.
            error_code (int | Unset): The numeric ID for the error.
            http_status_code (int | Unset): The HTTP status code for the error.
            details (list[str] | Unset): Messages that provide additional details about the cause of the error.
            remediation (str | Unset): A message that describes how to resolve the error.
            errors (list[SasErrorErrorsItem] | Unset): Any additional errors that occurred.
            links (list[SasLink] | Unset): The links that apply to the error.
            version (int | Unset): The version number of the error representation. This representation is version 2.
    """

    message: str | Unset = UNSET
    id: str | Unset = UNSET
    error_code: int | Unset = UNSET
    http_status_code: int | Unset = UNSET
    details: list[str] | Unset = UNSET
    remediation: str | Unset = UNSET
    errors: list[SasErrorErrorsItem] | Unset = UNSET
    links: list[SasLink] | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        message = self.message

        id = self.id

        error_code = self.error_code

        http_status_code = self.http_status_code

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

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if message is not UNSET:
            field_dict["message"] = message
        if id is not UNSET:
            field_dict["id"] = id
        if error_code is not UNSET:
            field_dict["errorCode"] = error_code
        if http_status_code is not UNSET:
            field_dict["httpStatusCode"] = http_status_code
        if details is not UNSET:
            field_dict["details"] = details
        if remediation is not UNSET:
            field_dict["remediation"] = remediation
        if errors is not UNSET:
            field_dict["errors"] = errors
        if links is not UNSET:
            field_dict["links"] = links
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.sas_error_errors_item import SasErrorErrorsItem  # noqa: PLC0415
        from ..models.sas_link import SasLink  # noqa: PLC0415

        d = dict(src_dict)
        message = d.pop("message", UNSET)

        id = d.pop("id", UNSET)

        error_code = d.pop("errorCode", UNSET)

        http_status_code = d.pop("httpStatusCode", UNSET)

        details = cast(list[str], d.pop("details", UNSET))

        remediation = d.pop("remediation", UNSET)

        _errors = d.pop("errors", UNSET)
        if _errors is None:
            _errors = null_as_unset(cls.__name__, "errors")
        errors: list[SasErrorErrorsItem] | Unset = UNSET
        if _errors is not UNSET:
            errors = []
            for errors_item_data in _errors:
                errors_item = SasErrorErrorsItem.from_dict(errors_item_data)

                errors.append(errors_item)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[SasLink] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = SasLink.from_dict(links_item_data)

                links.append(links_item)

        version = d.pop("version", UNSET)

        sas_error = cls(
            message=message,
            id=id,
            error_code=error_code,
            http_status_code=http_status_code,
            details=details,
            remediation=remediation,
            errors=errors,
            links=links,
            version=version,
        )

        sas_error.additional_properties = d
        return sas_error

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

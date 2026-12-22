# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.field_deletion_error_version import (
    FieldDeletionErrorVersion,
    check_field_deletion_error_version,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.field_deletion_reference import FieldDeletionReference
    from ..models.sas_link import SasLink


T = TypeVar("T", bound="FieldDeletionError")


@_attrs_define
class FieldDeletionError:
    """A version 1 SAS error returned when field deletion validation fails. For error code DH3353,
    references identifies the metadata dependencies that prevent deletion. Other validation errors,
    such as failed attempts to delete protected fields, do not include references.
    The details property remains an array of complete localized messages for clients that do not
    use structured references. Do not parse messages or details to identify dependencies.
    These operations require both svi.administration.core_metadata and svi.administration.fields.delete.

        Attributes:
            version (FieldDeletionErrorVersion): The version of the SAS error representation.
            http_status_code (int): The HTTP status code of the response.
            error_code (str): The Data Hub error code. DH3353 indicates blocking field references.
            message (str): A complete localized description of the error.
            details (list[str]): Complete localized reference messages in the same order as references when present.
            references (list[FieldDeletionReference] | Unset): Distinct metadata references blocking field deletion.
                References are deduplicated by type,
                owner, and parameters, not by localized text. Their ordering is deterministic but has no
                semantic significance. Clients must tolerate additional reference types and parameters.
            remediation (str | Unset): Optional guidance for resolving the error.
            links (list[SasLink] | Unset): Links associated with the error.
    """

    version: FieldDeletionErrorVersion
    http_status_code: int
    error_code: str
    message: str
    details: list[str]
    references: list[FieldDeletionReference] | Unset = UNSET
    remediation: str | Unset = UNSET
    links: list[SasLink] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version: int = self.version

        http_status_code = self.http_status_code

        error_code = self.error_code

        message = self.message

        details = self.details

        references: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.references, Unset):
            references = []
            for references_item_data in self.references:
                references_item = references_item_data.to_dict()
                references.append(references_item)

        remediation = self.remediation

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "version": version,
            "httpStatusCode": http_status_code,
            "errorCode": error_code,
            "message": message,
            "details": details,
        })
        if references is not UNSET:
            field_dict["references"] = references
        if remediation is not UNSET:
            field_dict["remediation"] = remediation
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.field_deletion_reference import FieldDeletionReference  # noqa: PLC0415
        from ..models.sas_link import SasLink  # noqa: PLC0415

        d = dict(src_dict)
        version = check_field_deletion_error_version(d.pop("version"))

        http_status_code = d.pop("httpStatusCode")

        error_code = d.pop("errorCode")

        message = d.pop("message")

        details = cast(list[str], d.pop("details"))

        _references = d.pop("references", UNSET)
        if _references is None:
            _references = null_as_unset(cls.__name__, "references")
        references: list[FieldDeletionReference] | Unset = UNSET
        if _references is not UNSET:
            references = []
            for references_item_data in _references:
                references_item = FieldDeletionReference.from_dict(references_item_data)

                references.append(references_item)

        remediation = d.pop("remediation", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[SasLink] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = SasLink.from_dict(links_item_data)

                links.append(links_item)

        field_deletion_error = cls(
            version=version,
            http_status_code=http_status_code,
            error_code=error_code,
            message=message,
            details=details,
            references=references,
            remediation=remediation,
            links=links,
        )

        field_deletion_error.additional_properties = d
        return field_deletion_error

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

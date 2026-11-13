# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AlertVersionSummaryRep")


@_attrs_define
class AlertVersionSummaryRep:
    """A contributing object flag representation.

    Attributes:
        alert_id (str | Unset):
        alert_version (float | Unset):
        version_status_id (str | Unset):
        version_creation_time_stamp (str | Unset):
        version_disposition_id (str | Unset):
        version_disposition_resolution_code (str | Unset):
        version_score (int | Unset):
        version_last_update_time_stamp (str | Unset):
    """

    alert_id: str | Unset = UNSET
    alert_version: float | Unset = UNSET
    version_status_id: str | Unset = UNSET
    version_creation_time_stamp: str | Unset = UNSET
    version_disposition_id: str | Unset = UNSET
    version_disposition_resolution_code: str | Unset = UNSET
    version_score: int | Unset = UNSET
    version_last_update_time_stamp: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        alert_id = self.alert_id

        alert_version = self.alert_version

        version_status_id = self.version_status_id

        version_creation_time_stamp = self.version_creation_time_stamp

        version_disposition_id = self.version_disposition_id

        version_disposition_resolution_code = self.version_disposition_resolution_code

        version_score = self.version_score

        version_last_update_time_stamp = self.version_last_update_time_stamp

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if alert_id is not UNSET:
            field_dict["alertId"] = alert_id
        if alert_version is not UNSET:
            field_dict["alertVersion"] = alert_version
        if version_status_id is not UNSET:
            field_dict["versionStatusId"] = version_status_id
        if version_creation_time_stamp is not UNSET:
            field_dict["versionCreationTimeStamp"] = version_creation_time_stamp
        if version_disposition_id is not UNSET:
            field_dict["versionDispositionId"] = version_disposition_id
        if version_disposition_resolution_code is not UNSET:
            field_dict["versionDispositionResolutionCode"] = version_disposition_resolution_code
        if version_score is not UNSET:
            field_dict["versionScore"] = version_score
        if version_last_update_time_stamp is not UNSET:
            field_dict["versionLastUpdateTimeStamp"] = version_last_update_time_stamp

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        alert_id = d.pop("alertId", UNSET)

        alert_version = d.pop("alertVersion", UNSET)

        version_status_id = d.pop("versionStatusId", UNSET)

        version_creation_time_stamp = d.pop("versionCreationTimeStamp", UNSET)

        version_disposition_id = d.pop("versionDispositionId", UNSET)

        version_disposition_resolution_code = d.pop("versionDispositionResolutionCode", UNSET)

        version_score = d.pop("versionScore", UNSET)

        version_last_update_time_stamp = d.pop("versionLastUpdateTimeStamp", UNSET)

        alert_version_summary_rep = cls(
            alert_id=alert_id,
            alert_version=alert_version,
            version_status_id=version_status_id,
            version_creation_time_stamp=version_creation_time_stamp,
            version_disposition_id=version_disposition_id,
            version_disposition_resolution_code=version_disposition_resolution_code,
            version_score=version_score,
            version_last_update_time_stamp=version_last_update_time_stamp,
        )

        alert_version_summary_rep.additional_properties = d
        return alert_version_summary_rep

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.alerting_event_in_nested_alerting_data_rep import (
        AlertingEventInNestedAlertingDataRep,
    )


T = TypeVar("T", bound="AlertingDataNestedRep")


@_attrs_define
class AlertingDataNestedRep:
    """An alerting data representation in the nested format.

    Attributes:
        version (int | Unset):
        json_layout (str | Unset):  Default: 'nested'.
        alerting_events (list[AlertingEventInNestedAlertingDataRep] | Unset):
    """

    version: int | Unset = UNSET
    json_layout: str | Unset = "nested"
    alerting_events: list[AlertingEventInNestedAlertingDataRep] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        json_layout = self.json_layout

        alerting_events: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.alerting_events, Unset):
            alerting_events = []
            for alerting_events_item_data in self.alerting_events:
                alerting_events_item = alerting_events_item_data.to_dict()
                alerting_events.append(alerting_events_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if json_layout is not UNSET:
            field_dict["jsonLayout"] = json_layout
        if alerting_events is not UNSET:
            field_dict["alertingEvents"] = alerting_events

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.alerting_event_in_nested_alerting_data_rep import (
            AlertingEventInNestedAlertingDataRep,  # noqa: PLC0415
        )

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        json_layout = d.pop("jsonLayout", UNSET)

        _alerting_events = d.pop("alertingEvents", UNSET)
        if _alerting_events is None:
            _alerting_events = null_as_unset(cls.__name__, "alertingEvents")
        alerting_events: list[AlertingEventInNestedAlertingDataRep] | Unset = UNSET
        if _alerting_events is not UNSET:
            alerting_events = []
            for alerting_events_item_data in _alerting_events:
                alerting_events_item = AlertingEventInNestedAlertingDataRep.from_dict(
                    alerting_events_item_data
                )

                alerting_events.append(alerting_events_item)

        alerting_data_nested_rep = cls(
            version=version,
            json_layout=json_layout,
            alerting_events=alerting_events,
        )

        alerting_data_nested_rep.additional_properties = d
        return alerting_data_nested_rep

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

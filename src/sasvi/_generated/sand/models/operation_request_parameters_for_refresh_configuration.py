# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="OperationRequestParametersForRefreshConfiguration")


@_attrs_define
class OperationRequestParametersForRefreshConfiguration:
    """The parameters for the refresh configuration operation

    Attributes:
        type_ (str | Unset): The name of the type whose configuration is to be refreshed. If not specified, the
            configuration for all types is refreshed.
        status_only (bool | Unset): Whether to return only status information instead of performing the refresh. The
            default value is true.
        wait_for_refresh (bool | Unset): Whether to wait for any index-related operations to be applied prior to the
            response being returned. The default value is false.
    """

    type_: str | Unset = UNSET
    status_only: bool | Unset = UNSET
    wait_for_refresh: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_

        status_only = self.status_only

        wait_for_refresh = self.wait_for_refresh

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if status_only is not UNSET:
            field_dict["statusOnly"] = status_only
        if wait_for_refresh is not UNSET:
            field_dict["waitForRefresh"] = wait_for_refresh

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = d.pop("type", UNSET)

        status_only = d.pop("statusOnly", UNSET)

        wait_for_refresh = d.pop("waitForRefresh", UNSET)

        operation_request_parameters_for_refresh_configuration = cls(
            type_=type_,
            status_only=status_only,
            wait_for_refresh=wait_for_refresh,
        )

        operation_request_parameters_for_refresh_configuration.additional_properties = d
        return operation_request_parameters_for_refresh_configuration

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

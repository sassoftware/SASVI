# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CentralityMetrics")


@_attrs_define
class CentralityMetrics:
    """The different centrality values for an object on the network.

    Attributes:
        version (int | Unset): The representation version (1).
        id (str | Unset): The unique identifier for the object.
        degree (float | Unset): The degree of the object.
        eigen (float | Unset): The eigen centrality of the object.
        close (float | Unset): The closeness centrality of the object.
        between (float | Unset): The betweenness centrality of the object.
        influence1 (float | Unset): The influence1 centrality of the object.
        influence2 (float | Unset): The influence2 centrality of the object.
    """

    version: int | Unset = UNSET
    id: str | Unset = UNSET
    degree: float | Unset = UNSET
    eigen: float | Unset = UNSET
    close: float | Unset = UNSET
    between: float | Unset = UNSET
    influence1: float | Unset = UNSET
    influence2: float | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        id = self.id

        degree = self.degree

        eigen = self.eigen

        close = self.close

        between = self.between

        influence1 = self.influence1

        influence2 = self.influence2

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if id is not UNSET:
            field_dict["id"] = id
        if degree is not UNSET:
            field_dict["degree"] = degree
        if eigen is not UNSET:
            field_dict["eigen"] = eigen
        if close is not UNSET:
            field_dict["close"] = close
        if between is not UNSET:
            field_dict["between"] = between
        if influence1 is not UNSET:
            field_dict["influence1"] = influence1
        if influence2 is not UNSET:
            field_dict["influence2"] = influence2

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version", UNSET)

        id = d.pop("id", UNSET)

        degree = d.pop("degree", UNSET)

        eigen = d.pop("eigen", UNSET)

        close = d.pop("close", UNSET)

        between = d.pop("between", UNSET)

        influence1 = d.pop("influence1", UNSET)

        influence2 = d.pop("influence2", UNSET)

        centrality_metrics = cls(
            version=version,
            id=id,
            degree=degree,
            eigen=eigen,
            close=close,
            between=between,
            influence1=influence1,
            influence2=influence2,
        )

        centrality_metrics.additional_properties = d
        return centrality_metrics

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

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
    from ..models.strategy_node import StrategyNode


T = TypeVar("T", bound="DomainNode")


@_attrs_define
class DomainNode:
    """A domain node representation.

    Attributes:
        version (int | Unset):
        domain_name (str | Unset):
        domain_id (str | Unset):
        strategies (list[StrategyNode] | Unset):
    """

    version: int | Unset = UNSET
    domain_name: str | Unset = UNSET
    domain_id: str | Unset = UNSET
    strategies: list[StrategyNode] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        domain_name = self.domain_name

        domain_id = self.domain_id

        strategies: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.strategies, Unset):
            strategies = []
            for strategies_item_data in self.strategies:
                strategies_item = strategies_item_data.to_dict()
                strategies.append(strategies_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if domain_name is not UNSET:
            field_dict["domainName"] = domain_name
        if domain_id is not UNSET:
            field_dict["domainId"] = domain_id
        if strategies is not UNSET:
            field_dict["strategies"] = strategies

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.strategy_node import StrategyNode  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        domain_name = d.pop("domainName", UNSET)

        domain_id = d.pop("domainId", UNSET)

        _strategies = d.pop("strategies", UNSET)
        if _strategies is None:
            _strategies = null_as_unset(cls.__name__, "strategies")
        strategies: list[StrategyNode] | Unset = UNSET
        if _strategies is not UNSET:
            strategies = []
            for strategies_item_data in _strategies:
                strategies_item = StrategyNode.from_dict(strategies_item_data)

                strategies.append(strategies_item)

        domain_node = cls(
            version=version,
            domain_name=domain_name,
            domain_id=domain_id,
            strategies=strategies,
        )

        domain_node.additional_properties = d
        return domain_node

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

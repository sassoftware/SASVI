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
    from ..models.queue_node import QueueNode


T = TypeVar("T", bound="StrategyNode")


@_attrs_define
class StrategyNode:
    """A strategy node representation.

    Attributes:
        version (int | Unset):
        strategy_id (str | Unset):
        strategy_name (str | Unset):
        queues (list[QueueNode] | Unset):
    """

    version: int | Unset = UNSET
    strategy_id: str | Unset = UNSET
    strategy_name: str | Unset = UNSET
    queues: list[QueueNode] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        strategy_id = self.strategy_id

        strategy_name = self.strategy_name

        queues: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.queues, Unset):
            queues = []
            for queues_item_data in self.queues:
                queues_item = queues_item_data.to_dict()
                queues.append(queues_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if strategy_id is not UNSET:
            field_dict["strategyId"] = strategy_id
        if strategy_name is not UNSET:
            field_dict["strategyName"] = strategy_name
        if queues is not UNSET:
            field_dict["queues"] = queues

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.queue_node import QueueNode  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        strategy_id = d.pop("strategyId", UNSET)

        strategy_name = d.pop("strategyName", UNSET)

        _queues = d.pop("queues", UNSET)
        if _queues is None:
            _queues = null_as_unset(cls.__name__, "queues")
        queues: list[QueueNode] | Unset = UNSET
        if _queues is not UNSET:
            queues = []
            for queues_item_data in _queues:
                queues_item = QueueNode.from_dict(queues_item_data)

                queues.append(queues_item)

        strategy_node = cls(
            version=version,
            strategy_id=strategy_id,
            strategy_name=strategy_name,
            queues=queues,
        )

        strategy_node.additional_properties = d
        return strategy_node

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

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
    from ..models.centrality_edge import CentralityEdge


T = TypeVar("T", bound="CentralityNetwork")


@_attrs_define
class CentralityNetwork:
    """The request to /centrality for calculating the centrality metrics for the objects on a network. The network is
    represented by a collection of edges, that is, the relationships between the objects.

        Attributes:
            version (int | Unset): The representation version (1).
            edges (list[CentralityEdge] | Unset): The edges in the network.
    """

    version: int | Unset = UNSET
    edges: list[CentralityEdge] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        edges: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.edges, Unset):
            edges = []
            for edges_item_data in self.edges:
                edges_item = edges_item_data.to_dict()
                edges.append(edges_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if edges is not UNSET:
            field_dict["edges"] = edges

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.centrality_edge import CentralityEdge  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        _edges = d.pop("edges", UNSET)
        if _edges is None:
            _edges = null_as_unset(cls.__name__, "edges")
        edges: list[CentralityEdge] | Unset = UNSET
        if _edges is not UNSET:
            edges = []
            for edges_item_data in _edges:
                edges_item = CentralityEdge.from_dict(edges_item_data)

                edges.append(edges_item)

        centrality_network = cls(
            version=version,
            edges=edges,
        )

        centrality_network.additional_properties = d
        return centrality_network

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

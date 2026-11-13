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
    from ..models.edge import Edge
    from ..models.error_2 import Error2
    from ..models.graph_counts import GraphCounts
    from ..models.object_identifier import ObjectIdentifier
    from ..models.vertex import Vertex


T = TypeVar("T", bound="Graph")


@_attrs_define
class Graph:
    """The response from /graphs and /traversals in relation to the Network visualization. In the network, objects are
    represented by vertices and the relationships between them are represented by edges.

        Attributes:
            version (int | Unset): The representation version (1).
            counts (GraphCounts | Unset): The total number of vertices and edges in the graph
            vertices (list[Vertex] | Unset): The collection of vertices in the graph.
            edges (list[Edge] | Unset): The collection of edges in the graph.
            expansion_limit (int | Unset): The maximum adjacent count a vertex is allowed to have to be expanded via a call
                to /traversals. This member is returned when at least one vertex is present in the graph whose adjacent count
                exceeds this limit. The expansion limit is currently set to 2000 meaning that an object with relationships to
                more than 2000 other objects are not expanded. This is primarily to prevent a denial of service but it is also
                assumed that a network of such proportions could not be meaningfully visualized and explored by end users.
            expansion_limit_exceeded (list[ObjectIdentifier] | Unset): The identifiers for vertices whose adjacent count
                exceeds the expansion limit. This member is returned when at least one vertex is present in the graph whose
                adjacent count exceeds this limit.
            errors (list[Error2] | Unset): Work SAND cancelled while it built the graph.
    """

    version: int | Unset = UNSET
    counts: GraphCounts | Unset = UNSET
    vertices: list[Vertex] | Unset = UNSET
    edges: list[Edge] | Unset = UNSET
    expansion_limit: int | Unset = UNSET
    expansion_limit_exceeded: list[ObjectIdentifier] | Unset = UNSET
    errors: list[Error2] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        counts: dict[str, Any] | Unset = UNSET
        if not isinstance(self.counts, Unset):
            counts = self.counts.to_dict()

        vertices: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.vertices, Unset):
            vertices = []
            for vertices_item_data in self.vertices:
                vertices_item = vertices_item_data.to_dict()
                vertices.append(vertices_item)

        edges: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.edges, Unset):
            edges = []
            for edges_item_data in self.edges:
                edges_item = edges_item_data.to_dict()
                edges.append(edges_item)

        expansion_limit = self.expansion_limit

        expansion_limit_exceeded: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.expansion_limit_exceeded, Unset):
            expansion_limit_exceeded = []
            for expansion_limit_exceeded_item_data in self.expansion_limit_exceeded:
                expansion_limit_exceeded_item = expansion_limit_exceeded_item_data.to_dict()
                expansion_limit_exceeded.append(expansion_limit_exceeded_item)

        errors: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.errors, Unset):
            errors = []
            for errors_item_data in self.errors:
                errors_item = errors_item_data.to_dict()
                errors.append(errors_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if counts is not UNSET:
            field_dict["counts"] = counts
        if vertices is not UNSET:
            field_dict["vertices"] = vertices
        if edges is not UNSET:
            field_dict["edges"] = edges
        if expansion_limit is not UNSET:
            field_dict["expansionLimit"] = expansion_limit
        if expansion_limit_exceeded is not UNSET:
            field_dict["expansionLimitExceeded"] = expansion_limit_exceeded
        if errors is not UNSET:
            field_dict["errors"] = errors

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.edge import Edge  # noqa: PLC0415
        from ..models.error_2 import Error2  # noqa: PLC0415
        from ..models.graph_counts import GraphCounts  # noqa: PLC0415
        from ..models.object_identifier import ObjectIdentifier  # noqa: PLC0415
        from ..models.vertex import Vertex  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        _counts = d.pop("counts", UNSET)
        if _counts is None:
            _counts = null_as_unset(cls.__name__, "counts")
        counts: GraphCounts | Unset
        if isinstance(_counts, Unset):
            counts = UNSET
        else:
            counts = GraphCounts.from_dict(_counts)

        _vertices = d.pop("vertices", UNSET)
        if _vertices is None:
            _vertices = null_as_unset(cls.__name__, "vertices")
        vertices: list[Vertex] | Unset = UNSET
        if _vertices is not UNSET:
            vertices = []
            for vertices_item_data in _vertices:
                vertices_item = Vertex.from_dict(vertices_item_data)

                vertices.append(vertices_item)

        _edges = d.pop("edges", UNSET)
        if _edges is None:
            _edges = null_as_unset(cls.__name__, "edges")
        edges: list[Edge] | Unset = UNSET
        if _edges is not UNSET:
            edges = []
            for edges_item_data in _edges:
                edges_item = Edge.from_dict(edges_item_data)

                edges.append(edges_item)

        expansion_limit = d.pop("expansionLimit", UNSET)

        _expansion_limit_exceeded = d.pop("expansionLimitExceeded", UNSET)
        if _expansion_limit_exceeded is None:
            _expansion_limit_exceeded = null_as_unset(cls.__name__, "expansionLimitExceeded")
        expansion_limit_exceeded: list[ObjectIdentifier] | Unset = UNSET
        if _expansion_limit_exceeded is not UNSET:
            expansion_limit_exceeded = []
            for expansion_limit_exceeded_item_data in _expansion_limit_exceeded:
                expansion_limit_exceeded_item = ObjectIdentifier.from_dict(
                    expansion_limit_exceeded_item_data
                )

                expansion_limit_exceeded.append(expansion_limit_exceeded_item)

        _errors = d.pop("errors", UNSET)
        if _errors is None:
            _errors = null_as_unset(cls.__name__, "errors")
        errors: list[Error2] | Unset = UNSET
        if _errors is not UNSET:
            errors = []
            for errors_item_data in _errors:
                errors_item = Error2.from_dict(errors_item_data)

                errors.append(errors_item)

        graph = cls(
            version=version,
            counts=counts,
            vertices=vertices,
            edges=edges,
            expansion_limit=expansion_limit,
            expansion_limit_exceeded=expansion_limit_exceeded,
            errors=errors,
        )

        graph.additional_properties = d
        return graph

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

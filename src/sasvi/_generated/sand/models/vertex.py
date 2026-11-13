# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.object_type_style import ObjectTypeStyle
    from ..models.summary_field import SummaryField
    from ..models.vertex_adjacent_by_type import VertexAdjacentByType
    from ..models.vertex_degree_by_type import VertexDegreeByType


T = TypeVar("T", bound="Vertex")


@_attrs_define
class Vertex:
    """The response from /vertices/{type}/{identifier} as well as more generally a vertex within the context of the Network
    visualization

        Attributes:
            version (int | Unset): The representation version (2).
            id (str | Unset): The identifier of the vertex.
            type_ (str | Unset): The object type of the vertex.
            type_label (str | Unset): The localized display name of the object type.
            compound_values (list[str] | Unset): The list of compound values if this vertex is a resolved object.
            label (str | Unset): The summary label for the vertex.
            attachments_count (int | Unset): The number of attachments if the vertex is an internal or external object.
            adjacent (int | Unset): The number of vertices one edge away from this vertex.
            degree (int | Unset): The number of edges entering and leaving this vertex.
            adjacent_by_type (VertexAdjacentByType | Unset): The adjacent count broken down by object type. The key is the
                object type name; the value is the adjacent count for that object type.
            degree_by_type (VertexDegreeByType | Unset): The degree count broken down by relationship type. The key is the
                relationship type name; the value is the degree count for that relationship type.
            fields (list[SummaryField] | Unset): The field values (according to the object type's graph configuration).
            valid_from (datetime.datetime | Unset): The optional datetime that the vertex is valid from as an ISO formatted
                string.
            valid_to (datetime.datetime | Unset): The optional datetime that the vertex is valid to as an ISO formatted
                string.
            selected (bool | Unset): True if the vertex matches the selection criteria in the search request.
            style (ObjectTypeStyle | Unset): A collection of properties that determine the style for an object type
    """

    version: int | Unset = UNSET
    id: str | Unset = UNSET
    type_: str | Unset = UNSET
    type_label: str | Unset = UNSET
    compound_values: list[str] | Unset = UNSET
    label: str | Unset = UNSET
    attachments_count: int | Unset = UNSET
    adjacent: int | Unset = UNSET
    degree: int | Unset = UNSET
    adjacent_by_type: VertexAdjacentByType | Unset = UNSET
    degree_by_type: VertexDegreeByType | Unset = UNSET
    fields: list[SummaryField] | Unset = UNSET
    valid_from: datetime.datetime | Unset = UNSET
    valid_to: datetime.datetime | Unset = UNSET
    selected: bool | Unset = UNSET
    style: ObjectTypeStyle | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        id = self.id

        type_ = self.type_

        type_label = self.type_label

        compound_values: list[str] | Unset = UNSET
        if not isinstance(self.compound_values, Unset):
            compound_values = self.compound_values

        label = self.label

        attachments_count = self.attachments_count

        adjacent = self.adjacent

        degree = self.degree

        adjacent_by_type: dict[str, Any] | Unset = UNSET
        if not isinstance(self.adjacent_by_type, Unset):
            adjacent_by_type = self.adjacent_by_type.to_dict()

        degree_by_type: dict[str, Any] | Unset = UNSET
        if not isinstance(self.degree_by_type, Unset):
            degree_by_type = self.degree_by_type.to_dict()

        fields: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = []
            for fields_item_data in self.fields:
                fields_item = fields_item_data.to_dict()
                fields.append(fields_item)

        valid_from: str | Unset = UNSET
        if not isinstance(self.valid_from, Unset):
            valid_from = self.valid_from.isoformat()

        valid_to: str | Unset = UNSET
        if not isinstance(self.valid_to, Unset):
            valid_to = self.valid_to.isoformat()

        selected = self.selected

        style: dict[str, Any] | Unset = UNSET
        if not isinstance(self.style, Unset):
            style = self.style.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if id is not UNSET:
            field_dict["id"] = id
        if type_ is not UNSET:
            field_dict["type"] = type_
        if type_label is not UNSET:
            field_dict["typeLabel"] = type_label
        if compound_values is not UNSET:
            field_dict["compoundValues"] = compound_values
        if label is not UNSET:
            field_dict["label"] = label
        if attachments_count is not UNSET:
            field_dict["attachmentsCount"] = attachments_count
        if adjacent is not UNSET:
            field_dict["adjacent"] = adjacent
        if degree is not UNSET:
            field_dict["degree"] = degree
        if adjacent_by_type is not UNSET:
            field_dict["adjacentByType"] = adjacent_by_type
        if degree_by_type is not UNSET:
            field_dict["degreeByType"] = degree_by_type
        if fields is not UNSET:
            field_dict["fields"] = fields
        if valid_from is not UNSET:
            field_dict["validFrom"] = valid_from
        if valid_to is not UNSET:
            field_dict["validTo"] = valid_to
        if selected is not UNSET:
            field_dict["selected"] = selected
        if style is not UNSET:
            field_dict["style"] = style

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.object_type_style import ObjectTypeStyle  # noqa: PLC0415
        from ..models.summary_field import SummaryField  # noqa: PLC0415
        from ..models.vertex_adjacent_by_type import VertexAdjacentByType  # noqa: PLC0415
        from ..models.vertex_degree_by_type import VertexDegreeByType  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        id = d.pop("id", UNSET)

        type_ = d.pop("type", UNSET)

        type_label = d.pop("typeLabel", UNSET)

        compound_values = cast(list[str], d.pop("compoundValues", UNSET))

        label = d.pop("label", UNSET)

        attachments_count = d.pop("attachmentsCount", UNSET)

        adjacent = d.pop("adjacent", UNSET)

        degree = d.pop("degree", UNSET)

        _adjacent_by_type = d.pop("adjacentByType", UNSET)
        if _adjacent_by_type is None:
            _adjacent_by_type = null_as_unset(cls.__name__, "adjacentByType")
        adjacent_by_type: VertexAdjacentByType | Unset
        if isinstance(_adjacent_by_type, Unset):
            adjacent_by_type = UNSET
        else:
            adjacent_by_type = VertexAdjacentByType.from_dict(_adjacent_by_type)

        _degree_by_type = d.pop("degreeByType", UNSET)
        if _degree_by_type is None:
            _degree_by_type = null_as_unset(cls.__name__, "degreeByType")
        degree_by_type: VertexDegreeByType | Unset
        if isinstance(_degree_by_type, Unset):
            degree_by_type = UNSET
        else:
            degree_by_type = VertexDegreeByType.from_dict(_degree_by_type)

        _fields = d.pop("fields", UNSET)
        if _fields is None:
            _fields = null_as_unset(cls.__name__, "fields")
        fields: list[SummaryField] | Unset = UNSET
        if _fields is not UNSET:
            fields = []
            for fields_item_data in _fields:
                fields_item = SummaryField.from_dict(fields_item_data)

                fields.append(fields_item)

        _valid_from = d.pop("validFrom", UNSET)
        if _valid_from is None:
            _valid_from = null_as_unset(cls.__name__, "validFrom")
        valid_from: datetime.datetime | Unset
        if isinstance(_valid_from, Unset):
            valid_from = UNSET
        else:
            valid_from = datetime.datetime.fromisoformat(_valid_from)

        _valid_to = d.pop("validTo", UNSET)
        if _valid_to is None:
            _valid_to = null_as_unset(cls.__name__, "validTo")
        valid_to: datetime.datetime | Unset
        if isinstance(_valid_to, Unset):
            valid_to = UNSET
        else:
            valid_to = datetime.datetime.fromisoformat(_valid_to)

        selected = d.pop("selected", UNSET)

        _style = d.pop("style", UNSET)
        if _style is None:
            _style = null_as_unset(cls.__name__, "style")
        style: ObjectTypeStyle | Unset
        if isinstance(_style, Unset):
            style = UNSET
        else:
            style = ObjectTypeStyle.from_dict(_style)

        vertex = cls(
            version=version,
            id=id,
            type_=type_,
            type_label=type_label,
            compound_values=compound_values,
            label=label,
            attachments_count=attachments_count,
            adjacent=adjacent,
            degree=degree,
            adjacent_by_type=adjacent_by_type,
            degree_by_type=degree_by_type,
            fields=fields,
            valid_from=valid_from,
            valid_to=valid_to,
            selected=selected,
            style=style,
        )

        vertex.additional_properties = d
        return vertex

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

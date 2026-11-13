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
    from ..models.endpoint import Endpoint
    from ..models.relationship_style import RelationshipStyle
    from ..models.summary_field import SummaryField


T = TypeVar("T", bound="Edge")


@_attrs_define
class Edge:
    """An edge within the context of the Network visualization. An edge represents a relationship between two internal or
    external objects, or between a resolved object and one of its contributing objects. Note the fields property is
    returned only from /graphs/edges.

        Attributes:
            version (int | Unset): The representation version (2).
            id (str | Unset): The unique identifier for the edge.
            type_ (str | Unset): The relationship type of the edge.
            subtype (str | Unset): The sub-type of the relationship if applicable.
            compound_values (list[str] | Unset): The list of compound values if this edge involves a resolved object.
            label (str | Unset): The summary label for the edge.
            fields (list[SummaryField] | Unset): The enrichment information for custom relationship fields.
            endpoints (list[Endpoint] | Unset): The identifiers for the vertices on either end of the edge.
            valid_from (datetime.datetime | Unset): The optional datetime that the edge is valid from as an ISO formatted
                string.
            valid_to (datetime.datetime | Unset): The optional datetime that the edge is valid to as an ISO formatted
                string.
            style (RelationshipStyle | Unset): A collection of properties that determine the style for a relationship.
    """

    version: int | Unset = UNSET
    id: str | Unset = UNSET
    type_: str | Unset = UNSET
    subtype: str | Unset = UNSET
    compound_values: list[str] | Unset = UNSET
    label: str | Unset = UNSET
    fields: list[SummaryField] | Unset = UNSET
    endpoints: list[Endpoint] | Unset = UNSET
    valid_from: datetime.datetime | Unset = UNSET
    valid_to: datetime.datetime | Unset = UNSET
    style: RelationshipStyle | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        id = self.id

        type_ = self.type_

        subtype = self.subtype

        compound_values: list[str] | Unset = UNSET
        if not isinstance(self.compound_values, Unset):
            compound_values = self.compound_values

        label = self.label

        fields: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = []
            for fields_item_data in self.fields:
                fields_item = fields_item_data.to_dict()
                fields.append(fields_item)

        endpoints: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.endpoints, Unset):
            endpoints = []
            for endpoints_item_data in self.endpoints:
                endpoints_item = endpoints_item_data.to_dict()
                endpoints.append(endpoints_item)

        valid_from: str | Unset = UNSET
        if not isinstance(self.valid_from, Unset):
            valid_from = self.valid_from.isoformat()

        valid_to: str | Unset = UNSET
        if not isinstance(self.valid_to, Unset):
            valid_to = self.valid_to.isoformat()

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
        if subtype is not UNSET:
            field_dict["subtype"] = subtype
        if compound_values is not UNSET:
            field_dict["compoundValues"] = compound_values
        if label is not UNSET:
            field_dict["label"] = label
        if fields is not UNSET:
            field_dict["fields"] = fields
        if endpoints is not UNSET:
            field_dict["endpoints"] = endpoints
        if valid_from is not UNSET:
            field_dict["validFrom"] = valid_from
        if valid_to is not UNSET:
            field_dict["validTo"] = valid_to
        if style is not UNSET:
            field_dict["style"] = style

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.endpoint import Endpoint  # noqa: PLC0415
        from ..models.relationship_style import RelationshipStyle  # noqa: PLC0415
        from ..models.summary_field import SummaryField  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        id = d.pop("id", UNSET)

        type_ = d.pop("type", UNSET)

        subtype = d.pop("subtype", UNSET)

        compound_values = cast(list[str], d.pop("compoundValues", UNSET))

        label = d.pop("label", UNSET)

        _fields = d.pop("fields", UNSET)
        if _fields is None:
            _fields = null_as_unset(cls.__name__, "fields")
        fields: list[SummaryField] | Unset = UNSET
        if _fields is not UNSET:
            fields = []
            for fields_item_data in _fields:
                fields_item = SummaryField.from_dict(fields_item_data)

                fields.append(fields_item)

        _endpoints = d.pop("endpoints", UNSET)
        if _endpoints is None:
            _endpoints = null_as_unset(cls.__name__, "endpoints")
        endpoints: list[Endpoint] | Unset = UNSET
        if _endpoints is not UNSET:
            endpoints = []
            for endpoints_item_data in _endpoints:
                endpoints_item = Endpoint.from_dict(endpoints_item_data)

                endpoints.append(endpoints_item)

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

        _style = d.pop("style", UNSET)
        if _style is None:
            _style = null_as_unset(cls.__name__, "style")
        style: RelationshipStyle | Unset
        if isinstance(_style, Unset):
            style = UNSET
        else:
            style = RelationshipStyle.from_dict(_style)

        edge = cls(
            version=version,
            id=id,
            type_=type_,
            subtype=subtype,
            compound_values=compound_values,
            label=label,
            fields=fields,
            endpoints=endpoints,
            valid_from=valid_from,
            valid_to=valid_to,
            style=style,
        )

        edge.additional_properties = d
        return edge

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

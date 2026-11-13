# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.summary_field import SummaryField
    from ..models.visualization_response_type_summary_result_highlighting import (
        VisualizationResponseTypeSummaryResultHighlighting,
    )


T = TypeVar("T", bound="VisualizationResponseTypeSummaryResult")


@_attrs_define
class VisualizationResponseTypeSummaryResult:
    """The result object for a single hit.

    Attributes:
        id (str | Unset): The identifier of the object.
        type_ (str | Unset): The type of the object.
        type_label (str | Unset): The localized display name for the type.
        compound_values (list[str] | Unset): The list of compound values if this summary is for a resolved object.
        label (str | Unset): The summary label for the object.
        attachments_count (int | Unset): The number of attachments on the object if this summary is for an internal or
            external object.
        fields (list[SummaryField] | Unset): The field values (according to the object type's summary configuration).
        highlighting (VisualizationResponseTypeSummaryResultHighlighting | Unset): The highlighted text fragments
            matching the search query keyed on the field name (according to the object type's summary configuration).
    """

    id: str | Unset = UNSET
    type_: str | Unset = UNSET
    type_label: str | Unset = UNSET
    compound_values: list[str] | Unset = UNSET
    label: str | Unset = UNSET
    attachments_count: int | Unset = UNSET
    fields: list[SummaryField] | Unset = UNSET
    highlighting: VisualizationResponseTypeSummaryResultHighlighting | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        type_ = self.type_

        type_label = self.type_label

        compound_values: list[str] | Unset = UNSET
        if not isinstance(self.compound_values, Unset):
            compound_values = self.compound_values

        label = self.label

        attachments_count = self.attachments_count

        fields: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = []
            for fields_item_data in self.fields:
                fields_item = fields_item_data.to_dict()
                fields.append(fields_item)

        highlighting: dict[str, Any] | Unset = UNSET
        if not isinstance(self.highlighting, Unset):
            highlighting = self.highlighting.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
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
        if fields is not UNSET:
            field_dict["fields"] = fields
        if highlighting is not UNSET:
            field_dict["highlighting"] = highlighting

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.summary_field import SummaryField  # noqa: PLC0415
        from ..models.visualization_response_type_summary_result_highlighting import (
            VisualizationResponseTypeSummaryResultHighlighting,  # noqa: PLC0415
        )

        d = dict(src_dict)
        id = d.pop("id", UNSET)

        type_ = d.pop("type", UNSET)

        type_label = d.pop("typeLabel", UNSET)

        compound_values = cast(list[str], d.pop("compoundValues", UNSET))

        label = d.pop("label", UNSET)

        attachments_count = d.pop("attachmentsCount", UNSET)

        _fields = d.pop("fields", UNSET)
        if _fields is None:
            _fields = null_as_unset(cls.__name__, "fields")
        fields: list[SummaryField] | Unset = UNSET
        if _fields is not UNSET:
            fields = []
            for fields_item_data in _fields:
                fields_item = SummaryField.from_dict(fields_item_data)

                fields.append(fields_item)

        _highlighting = d.pop("highlighting", UNSET)
        if _highlighting is None:
            _highlighting = null_as_unset(cls.__name__, "highlighting")
        highlighting: VisualizationResponseTypeSummaryResultHighlighting | Unset
        if isinstance(_highlighting, Unset):
            highlighting = UNSET
        else:
            highlighting = VisualizationResponseTypeSummaryResultHighlighting.from_dict(
                _highlighting
            )

        visualization_response_type_summary_result = cls(
            id=id,
            type_=type_,
            type_label=type_label,
            compound_values=compound_values,
            label=label,
            attachments_count=attachments_count,
            fields=fields,
            highlighting=highlighting,
        )

        visualization_response_type_summary_result.additional_properties = d
        return visualization_response_type_summary_result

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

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
    from ..models.indicator_icon import IndicatorIcon


T = TypeVar("T", bound="ObjectTypeStyle")


@_attrs_define
class ObjectTypeStyle:
    """A collection of properties that determine the style for an object type

    Attributes:
        icon_name (str | Unset): The name of the icon to use.
        marker_color (str | Unset): The marker color.
        background_color (str | Unset): The background color.
        shape (str | Unset): The shape to use.
        scale (int | Unset): The scale value.
        additional_label (str | Unset): An additional label.
        border_width (int | Unset): The width of the border.
        border_color (str | Unset): The border color.
        indicator_icons (list[IndicatorIcon] | Unset): The collection of indicator icons.
    """

    icon_name: str | Unset = UNSET
    marker_color: str | Unset = UNSET
    background_color: str | Unset = UNSET
    shape: str | Unset = UNSET
    scale: int | Unset = UNSET
    additional_label: str | Unset = UNSET
    border_width: int | Unset = UNSET
    border_color: str | Unset = UNSET
    indicator_icons: list[IndicatorIcon] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        icon_name = self.icon_name

        marker_color = self.marker_color

        background_color = self.background_color

        shape = self.shape

        scale = self.scale

        additional_label = self.additional_label

        border_width = self.border_width

        border_color = self.border_color

        indicator_icons: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.indicator_icons, Unset):
            indicator_icons = []
            for indicator_icons_item_data in self.indicator_icons:
                indicator_icons_item = indicator_icons_item_data.to_dict()
                indicator_icons.append(indicator_icons_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if icon_name is not UNSET:
            field_dict["iconName"] = icon_name
        if marker_color is not UNSET:
            field_dict["markerColor"] = marker_color
        if background_color is not UNSET:
            field_dict["backgroundColor"] = background_color
        if shape is not UNSET:
            field_dict["shape"] = shape
        if scale is not UNSET:
            field_dict["scale"] = scale
        if additional_label is not UNSET:
            field_dict["additionalLabel"] = additional_label
        if border_width is not UNSET:
            field_dict["borderWidth"] = border_width
        if border_color is not UNSET:
            field_dict["borderColor"] = border_color
        if indicator_icons is not UNSET:
            field_dict["indicatorIcons"] = indicator_icons

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.indicator_icon import IndicatorIcon  # noqa: PLC0415

        d = dict(src_dict)
        icon_name = d.pop("iconName", UNSET)

        marker_color = d.pop("markerColor", UNSET)

        background_color = d.pop("backgroundColor", UNSET)

        shape = d.pop("shape", UNSET)

        scale = d.pop("scale", UNSET)

        additional_label = d.pop("additionalLabel", UNSET)

        border_width = d.pop("borderWidth", UNSET)

        border_color = d.pop("borderColor", UNSET)

        _indicator_icons = d.pop("indicatorIcons", UNSET)
        if _indicator_icons is None:
            _indicator_icons = null_as_unset(cls.__name__, "indicatorIcons")
        indicator_icons: list[IndicatorIcon] | Unset = UNSET
        if _indicator_icons is not UNSET:
            indicator_icons = []
            for indicator_icons_item_data in _indicator_icons:
                indicator_icons_item = IndicatorIcon.from_dict(indicator_icons_item_data)

                indicator_icons.append(indicator_icons_item)

        object_type_style = cls(
            icon_name=icon_name,
            marker_color=marker_color,
            background_color=background_color,
            shape=shape,
            scale=scale,
            additional_label=additional_label,
            border_width=border_width,
            border_color=border_color,
            indicator_icons=indicator_icons,
        )

        object_type_style.additional_properties = d
        return object_type_style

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

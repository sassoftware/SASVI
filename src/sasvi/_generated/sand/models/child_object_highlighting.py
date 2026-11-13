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
    from ..models.child_object_highlighting_highlighting import ChildObjectHighlightingHighlighting
    from ..models.child_object_highlighting_masked_fields import ChildObjectHighlightingMaskedFields


T = TypeVar("T", bound="ChildObjectHighlighting")


@_attrs_define
class ChildObjectHighlighting:
    """The part of the response from /highlighting that captures highlighting snippets for a single child object.

    Attributes:
        id (str | Unset): The identifier of the child object.
        name (str | Unset): The name of the child object.
        highlighting (ChildObjectHighlightingHighlighting | Unset): The highlighting snippets for the child object
            fields keyed by field name.
        masked_fields (ChildObjectHighlightingMaskedFields | Unset): The masked field configuration for the child object
            fields keyed by field name.
    """

    id: str | Unset = UNSET
    name: str | Unset = UNSET
    highlighting: ChildObjectHighlightingHighlighting | Unset = UNSET
    masked_fields: ChildObjectHighlightingMaskedFields | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        highlighting: dict[str, Any] | Unset = UNSET
        if not isinstance(self.highlighting, Unset):
            highlighting = self.highlighting.to_dict()

        masked_fields: dict[str, Any] | Unset = UNSET
        if not isinstance(self.masked_fields, Unset):
            masked_fields = self.masked_fields.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if name is not UNSET:
            field_dict["name"] = name
        if highlighting is not UNSET:
            field_dict["highlighting"] = highlighting
        if masked_fields is not UNSET:
            field_dict["maskedFields"] = masked_fields

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.child_object_highlighting_highlighting import (
            ChildObjectHighlightingHighlighting,  # noqa: PLC0415
        )
        from ..models.child_object_highlighting_masked_fields import (
            ChildObjectHighlightingMaskedFields,  # noqa: PLC0415
        )

        d = dict(src_dict)
        id = d.pop("id", UNSET)

        name = d.pop("name", UNSET)

        _highlighting = d.pop("highlighting", UNSET)
        if _highlighting is None:
            _highlighting = null_as_unset(cls.__name__, "highlighting")
        highlighting: ChildObjectHighlightingHighlighting | Unset
        if isinstance(_highlighting, Unset):
            highlighting = UNSET
        else:
            highlighting = ChildObjectHighlightingHighlighting.from_dict(_highlighting)

        _masked_fields = d.pop("maskedFields", UNSET)
        if _masked_fields is None:
            _masked_fields = null_as_unset(cls.__name__, "maskedFields")
        masked_fields: ChildObjectHighlightingMaskedFields | Unset
        if isinstance(_masked_fields, Unset):
            masked_fields = UNSET
        else:
            masked_fields = ChildObjectHighlightingMaskedFields.from_dict(_masked_fields)

        child_object_highlighting = cls(
            id=id,
            name=name,
            highlighting=highlighting,
            masked_fields=masked_fields,
        )

        child_object_highlighting.additional_properties = d
        return child_object_highlighting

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

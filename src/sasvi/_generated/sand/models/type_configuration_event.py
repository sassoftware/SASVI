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
    from ..models.type_configuration_event_fields import TypeConfigurationEventFields


T = TypeVar("T", bound="TypeConfigurationEvent")


@_attrs_define
class TypeConfigurationEvent:
    """The configuration for extracting an event from the objects of a single type. Events capture what, when, where
    information and serve as the units of data for the Map, Map Feature, Time Line, and Time Bar visualizations.

        Attributes:
            version (int | Unset): The representation version (2).
            root (str | Unset): The root path. The context for the field names or paths used elsewhere in the event
                configuration. The path must be / delimited and end with an object or array field but not a primitive field.
                Also, the path is limited to going via object fields and not via array fields. The default value of a single /
                sets the context as the top-level fields in the object. A path ending in an array field causes at most one event
                to be extracted for each entry in the array.
            fields (TypeConfigurationEventFields | Unset): The prescription for extracting each event field and an event's
                location value. The prescriptions can be static text, which is literal text not extracted from the object. In
                other words, the event field is populated with this exact value; a field specifier (the name of a field at the
                specified root level or a / delimited path to a field elsewhere in the object. Field paths can be relative to
                the root path or absolute paths (by starting with a /). Note these paths must end in a field containing a
                primitive value but like the root path cannot go via fields containing arrays. The event field is populated with
                the value of the specified field); or tokenized text (a combination of literal text and tokens. A token is
                specified with {} brackets between which is a field specifier. Tokens are replaced with field values when the
                event is extracted).
            required_fields (list[str] | Unset): Optional list of field specifiers for object fields that must contain a
                value so that the event can be extracted. This can do the following`:` make the event extraction conditional on
                the content of fields that are not referenced elsewhere in the event configuration; enforce that an event has
                both time and location values; or ensure values exist for the fields used to construct the event's label or
                description.
    """

    version: int | Unset = UNSET
    root: str | Unset = UNSET
    fields: TypeConfigurationEventFields | Unset = UNSET
    required_fields: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        root = self.root

        fields: dict[str, Any] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = self.fields.to_dict()

        required_fields: list[str] | Unset = UNSET
        if not isinstance(self.required_fields, Unset):
            required_fields = self.required_fields

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if root is not UNSET:
            field_dict["root"] = root
        if fields is not UNSET:
            field_dict["fields"] = fields
        if required_fields is not UNSET:
            field_dict["requiredFields"] = required_fields

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.type_configuration_event_fields import (
            TypeConfigurationEventFields,  # noqa: PLC0415
        )

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        root = d.pop("root", UNSET)

        _fields = d.pop("fields", UNSET)
        if _fields is None:
            _fields = null_as_unset(cls.__name__, "fields")
        fields: TypeConfigurationEventFields | Unset
        if isinstance(_fields, Unset):
            fields = UNSET
        else:
            fields = TypeConfigurationEventFields.from_dict(_fields)

        required_fields = cast(list[str], d.pop("requiredFields", UNSET))

        type_configuration_event = cls(
            version=version,
            root=root,
            fields=fields,
            required_fields=required_fields,
        )

        type_configuration_event.additional_properties = d
        return type_configuration_event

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

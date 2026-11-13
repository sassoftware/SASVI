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
    from ..models.field_restriction import FieldRestriction


T = TypeVar("T", bound="VersionValue")


@_attrs_define
class VersionValue:
    """A comparison of a field value between the requested and previous version of a document or link.

    Attributes:
        name (str | Unset): The field name of the underlying field.
        label (str | Unset): The localized label for the underlying field.
        previous_version_value (Any | Unset): The value of the field in the previous version of the document or link. If
            the field is currently configured for masking, this value is masked with dots.
        previous_value_field_restriction (FieldRestriction | Unset): A representation of the set of field restrictions
            that are applied to a single field. Not every type of restriction applies to every field. For example, the
            "maxLength" restriction does not apply to numerical fields, but "precision" and "scale" might. Note that many
            endpoints documented in this REST API populate only a subset of these field restrictions (often only "masked").
        value (Any | Unset): The value of the field in the requested version of the document or link. If the field is
            currently configured for masking, this value is masked with dots.
        field_restriction (FieldRestriction | Unset): A representation of the set of field restrictions that are applied
            to a single field. Not every type of restriction applies to every field. For example, the "maxLength"
            restriction does not apply to numerical fields, but "precision" and "scale" might. Note that many endpoints
            documented in this REST API populate only a subset of these field restrictions (often only "masked").
        type_ (str | Unset): The data type of the field. This can be used by clients for formatting and display
            purposes.
        value_changed (bool | Unset): Indicates whether the value has changed between the previous and requested version
            of the document or link.
    """

    name: str | Unset = UNSET
    label: str | Unset = UNSET
    previous_version_value: Any | Unset = UNSET
    previous_value_field_restriction: FieldRestriction | Unset = UNSET
    value: Any | Unset = UNSET
    field_restriction: FieldRestriction | Unset = UNSET
    type_: str | Unset = UNSET
    value_changed: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        label = self.label

        previous_version_value = self.previous_version_value

        previous_value_field_restriction: dict[str, Any] | Unset = UNSET
        if not isinstance(self.previous_value_field_restriction, Unset):
            previous_value_field_restriction = self.previous_value_field_restriction.to_dict()

        value = self.value

        field_restriction: dict[str, Any] | Unset = UNSET
        if not isinstance(self.field_restriction, Unset):
            field_restriction = self.field_restriction.to_dict()

        type_ = self.type_

        value_changed = self.value_changed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if label is not UNSET:
            field_dict["label"] = label
        if previous_version_value is not UNSET:
            field_dict["previousVersionValue"] = previous_version_value
        if previous_value_field_restriction is not UNSET:
            field_dict["previousValueFieldRestriction"] = previous_value_field_restriction
        if value is not UNSET:
            field_dict["value"] = value
        if field_restriction is not UNSET:
            field_dict["fieldRestriction"] = field_restriction
        if type_ is not UNSET:
            field_dict["type"] = type_
        if value_changed is not UNSET:
            field_dict["valueChanged"] = value_changed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.field_restriction import FieldRestriction  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name", UNSET)

        label = d.pop("label", UNSET)

        previous_version_value = d.pop("previousVersionValue", UNSET)

        _previous_value_field_restriction = d.pop("previousValueFieldRestriction", UNSET)
        if _previous_value_field_restriction is None:
            _previous_value_field_restriction = null_as_unset(cls.__name__, "previousValueFieldRestriction")
        previous_value_field_restriction: FieldRestriction | Unset
        if isinstance(_previous_value_field_restriction, Unset):
            previous_value_field_restriction = UNSET
        else:
            previous_value_field_restriction = FieldRestriction.from_dict(
                _previous_value_field_restriction
            )

        value = d.pop("value", UNSET)

        _field_restriction = d.pop("fieldRestriction", UNSET)
        if _field_restriction is None:
            _field_restriction = null_as_unset(cls.__name__, "fieldRestriction")
        field_restriction: FieldRestriction | Unset
        if isinstance(_field_restriction, Unset):
            field_restriction = UNSET
        else:
            field_restriction = FieldRestriction.from_dict(_field_restriction)

        type_ = d.pop("type", UNSET)

        value_changed = d.pop("valueChanged", UNSET)

        version_value = cls(
            name=name,
            label=label,
            previous_version_value=previous_version_value,
            previous_value_field_restriction=previous_value_field_restriction,
            value=value,
            field_restriction=field_restriction,
            type_=type_,
            value_changed=value_changed,
        )

        version_value.additional_properties = d
        return version_value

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

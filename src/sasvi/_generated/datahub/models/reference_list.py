# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.description_localized import DescriptionLocalized
    from ..models.label_localized import LabelLocalized
    from ..models.reference_list_item import ReferenceListItem


T = TypeVar("T", bound="ReferenceList")


@_attrs_define
class ReferenceList:
    """Represents a list of choices that the user can select as the value for a field. Common examples might include "Size"
    (small, medium, large) or "Color" (red, green, blue). In the first example, "Size" is the list and (small, medium,
    large) are items of that list.

        Attributes:
            name (str): The name of the reference list. The name is limited to 50 characters.
            archived (bool): Indicates whether the reference list is archived.
            max_code_length (int): The maximum length of the string that is used as the code for list items.
            alphabetical_sort (bool): Indicates whether the reference list is sorted alphabetically.
            id (int | Unset): The primary key that uniquely identifies this metadata object.
            created_by (str | Unset): The user ID that created this metadata object.
            created_at (datetime.datetime | Unset): The timestamp that indicates when this metadata object was created.
            last_updated_by (str | Unset): The user ID that most recently modified this metadata object.
            last_updated_at (datetime.datetime | Unset): The timestamp that indicates when this metadata object was last
                modified.
            label (str | Unset): The locale neutral label for this metadata object.
            description (str | Unset): The locale neutral description for this metadata object.
            localized_labels (list[LabelLocalized] | Unset): The localized labels that are associated with this metadata
                object.
            localized_descriptions (list[DescriptionLocalized] | Unset): The localized descriptions that are associated with
                this metadata object.
            items (list[ReferenceListItem] | Unset): The collection of reference list items.
    """

    name: str
    archived: bool
    max_code_length: int
    alphabetical_sort: bool
    id: int | Unset = UNSET
    created_by: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    last_updated_by: str | Unset = UNSET
    last_updated_at: datetime.datetime | Unset = UNSET
    label: str | Unset = UNSET
    description: str | Unset = UNSET
    localized_labels: list[LabelLocalized] | Unset = UNSET
    localized_descriptions: list[DescriptionLocalized] | Unset = UNSET
    items: list[ReferenceListItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        archived = self.archived

        max_code_length = self.max_code_length

        alphabetical_sort = self.alphabetical_sort

        id = self.id

        created_by = self.created_by

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        last_updated_by = self.last_updated_by

        last_updated_at: str | Unset = UNSET
        if not isinstance(self.last_updated_at, Unset):
            last_updated_at = self.last_updated_at.isoformat()

        label = self.label

        description = self.description

        localized_labels: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.localized_labels, Unset):
            localized_labels = []
            for localized_labels_item_data in self.localized_labels:
                localized_labels_item = localized_labels_item_data.to_dict()
                localized_labels.append(localized_labels_item)

        localized_descriptions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.localized_descriptions, Unset):
            localized_descriptions = []
            for localized_descriptions_item_data in self.localized_descriptions:
                localized_descriptions_item = localized_descriptions_item_data.to_dict()
                localized_descriptions.append(localized_descriptions_item)

        items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.items, Unset):
            items = []
            for items_item_data in self.items:
                items_item = items_item_data.to_dict()
                items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "name": name,
            "archived": archived,
            "maxCodeLength": max_code_length,
            "alphabeticalSort": alphabetical_sort,
        })
        if id is not UNSET:
            field_dict["id"] = id
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if created_at is not UNSET:
            field_dict["createdAt"] = created_at
        if last_updated_by is not UNSET:
            field_dict["lastUpdatedBy"] = last_updated_by
        if last_updated_at is not UNSET:
            field_dict["lastUpdatedAt"] = last_updated_at
        if label is not UNSET:
            field_dict["label"] = label
        if description is not UNSET:
            field_dict["description"] = description
        if localized_labels is not UNSET:
            field_dict["localizedLabels"] = localized_labels
        if localized_descriptions is not UNSET:
            field_dict["localizedDescriptions"] = localized_descriptions
        if items is not UNSET:
            field_dict["items"] = items

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.description_localized import DescriptionLocalized  # noqa: PLC0415
        from ..models.label_localized import LabelLocalized  # noqa: PLC0415
        from ..models.reference_list_item import ReferenceListItem  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        archived = d.pop("archived")

        max_code_length = d.pop("maxCodeLength")

        alphabetical_sort = d.pop("alphabeticalSort")

        id = d.pop("id", UNSET)

        created_by = d.pop("createdBy", UNSET)

        _created_at = d.pop("createdAt", UNSET)
        if _created_at is None:
            _created_at = null_as_unset(cls.__name__, "createdAt")
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        last_updated_by = d.pop("lastUpdatedBy", UNSET)

        _last_updated_at = d.pop("lastUpdatedAt", UNSET)
        if _last_updated_at is None:
            _last_updated_at = null_as_unset(cls.__name__, "lastUpdatedAt")
        last_updated_at: datetime.datetime | Unset
        if isinstance(_last_updated_at, Unset):
            last_updated_at = UNSET
        else:
            last_updated_at = datetime.datetime.fromisoformat(_last_updated_at)

        label = d.pop("label", UNSET)

        description = d.pop("description", UNSET)

        _localized_labels = d.pop("localizedLabels", UNSET)
        if _localized_labels is None:
            _localized_labels = null_as_unset(cls.__name__, "localizedLabels")
        localized_labels: list[LabelLocalized] | Unset = UNSET
        if _localized_labels is not UNSET:
            localized_labels = []
            for localized_labels_item_data in _localized_labels:
                localized_labels_item = LabelLocalized.from_dict(localized_labels_item_data)

                localized_labels.append(localized_labels_item)

        _localized_descriptions = d.pop("localizedDescriptions", UNSET)
        if _localized_descriptions is None:
            _localized_descriptions = null_as_unset(cls.__name__, "localizedDescriptions")
        localized_descriptions: list[DescriptionLocalized] | Unset = UNSET
        if _localized_descriptions is not UNSET:
            localized_descriptions = []
            for localized_descriptions_item_data in _localized_descriptions:
                localized_descriptions_item = DescriptionLocalized.from_dict(
                    localized_descriptions_item_data
                )

                localized_descriptions.append(localized_descriptions_item)

        _items = d.pop("items", UNSET)
        if _items is None:
            _items = null_as_unset(cls.__name__, "items")
        items: list[ReferenceListItem] | Unset = UNSET
        if _items is not UNSET:
            items = []
            for items_item_data in _items:
                items_item = ReferenceListItem.from_dict(items_item_data)

                items.append(items_item)

        reference_list = cls(
            name=name,
            archived=archived,
            max_code_length=max_code_length,
            alphabetical_sort=alphabetical_sort,
            id=id,
            created_by=created_by,
            created_at=created_at,
            last_updated_by=last_updated_by,
            last_updated_at=last_updated_at,
            label=label,
            description=description,
            localized_labels=localized_labels,
            localized_descriptions=localized_descriptions,
            items=items,
        )

        reference_list.additional_properties = d
        return reference_list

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

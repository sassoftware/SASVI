# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.action_summary_action_type import (
    ActionSummaryActionType,
    check_action_summary_action_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.action_items_item import ActionItemsItem
    from ..models.sas_link import SasLink


T = TypeVar("T", bound="Action")


@_attrs_define
class Action:
    """A representation of an action against a document or link.
    For example, an action could be: <ul>
      <li>Created the document</li>
      <li>Added a comment</li>
      <li>Deleted an attachment</li>
    </ul>
    This representation contains detailed information about the action. For example, field value changes that occur when
    a document is edited.

        Attributes:
            action_id (str | Unset): An ID that represents this action.
            action (str | Unset): A localized message that describes the action. For example, "Attached a file".
            action_type (ActionSummaryActionType | Unset): A string that represents this action. This can be used to filter
                actions.
            object_type (str | Unset): The type of the underlying document or link to which the action was applied.
            object_id (str | Unset): The ID of the underlying document or link to which the action was applied.
            object_version (str | Unset): The version of the underlying document or link to which the action was applied.
            created_by (str | Unset): The ID of the user who created this action.
            created_at (datetime.datetime | Unset): The timestamp that indicates when this action was created.
            links (list[SasLink] | Unset): A list of links that are available for this action. This contains the link to
                fetch the full action representation.
            version (int | Unset): The version number of the Action Summary MediaType.
            items (list[ActionItemsItem] | Unset): A list of action items. This represents detailed information about the
                action. This array can contain: <ul>
                  <li>Sub-Action Items</li>
                  <li>Label Action Items</li>
                  <li>Table Action Items</li>
                </ul>
    """

    action_id: str | Unset = UNSET
    action: str | Unset = UNSET
    action_type: ActionSummaryActionType | Unset = UNSET
    object_type: str | Unset = UNSET
    object_id: str | Unset = UNSET
    object_version: str | Unset = UNSET
    created_by: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    links: list[SasLink] | Unset = UNSET
    version: int | Unset = UNSET
    items: list[ActionItemsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action_id = self.action_id

        action = self.action

        action_type: str | Unset = UNSET
        if not isinstance(self.action_type, Unset):
            action_type = self.action_type

        object_type = self.object_type

        object_id = self.object_id

        object_version = self.object_version

        created_by = self.created_by

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        version = self.version

        items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.items, Unset):
            items = []
            for items_item_data in self.items:
                items_item = items_item_data.to_dict()
                items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if action_id is not UNSET:
            field_dict["actionId"] = action_id
        if action is not UNSET:
            field_dict["action"] = action
        if action_type is not UNSET:
            field_dict["actionType"] = action_type
        if object_type is not UNSET:
            field_dict["objectType"] = object_type
        if object_id is not UNSET:
            field_dict["objectId"] = object_id
        if object_version is not UNSET:
            field_dict["objectVersion"] = object_version
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if created_at is not UNSET:
            field_dict["createdAt"] = created_at
        if links is not UNSET:
            field_dict["links"] = links
        if version is not UNSET:
            field_dict["version"] = version
        if items is not UNSET:
            field_dict["items"] = items

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.action_items_item import ActionItemsItem  # noqa: PLC0415
        from ..models.sas_link import SasLink  # noqa: PLC0415

        d = dict(src_dict)
        action_id = d.pop("actionId", UNSET)

        action = d.pop("action", UNSET)

        _action_type = d.pop("actionType", UNSET)
        if _action_type is None:
            _action_type = null_as_unset(cls.__name__, "actionType")
        action_type: ActionSummaryActionType | Unset
        if isinstance(_action_type, Unset):
            action_type = UNSET
        else:
            action_type = check_action_summary_action_type(_action_type)

        object_type = d.pop("objectType", UNSET)

        object_id = d.pop("objectId", UNSET)

        object_version = d.pop("objectVersion", UNSET)

        created_by = d.pop("createdBy", UNSET)

        _created_at = d.pop("createdAt", UNSET)
        if _created_at is None:
            _created_at = null_as_unset(cls.__name__, "createdAt")
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[SasLink] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = SasLink.from_dict(links_item_data)

                links.append(links_item)

        version = d.pop("version", UNSET)

        _items = d.pop("items", UNSET)
        if _items is None:
            _items = null_as_unset(cls.__name__, "items")
        items: list[ActionItemsItem] | Unset = UNSET
        if _items is not UNSET:
            items = []
            for items_item_data in _items:
                items_item = ActionItemsItem.from_dict(items_item_data)

                items.append(items_item)

        action = cls(
            action_id=action_id,
            action=action,
            action_type=action_type,
            object_type=object_type,
            object_id=object_id,
            object_version=object_version,
            created_by=created_by,
            created_at=created_at,
            links=links,
            version=version,
            items=items,
        )

        action.additional_properties = d
        return action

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

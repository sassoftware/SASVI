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
    from ..models.column_setting_rep import ColumnSettingRep
    from ..models.link import Link


T = TypeVar("T", bound="WorkflowSettingRep")


@_attrs_define
class WorkflowSettingRep:
    """A representation of workflow settings applied per user.

    Attributes:
        created_at (datetime.datetime | Unset): The time of creation.
        created_by (str | Unset): The name of the user who created the settings.
        last_updated_at (datetime.datetime | Unset): The time of the last update.
        columns (ColumnSettingRep | Unset): A collection of settings for displaying grid columns.
        links (list[Link] | Unset): The links that apply to this resource.
        id (str | Unset): The ID of the setting.
        user (str | Unset): The name of user for these settings.
        version (int | Unset): This media type's schema version number. This representation is version 1.
        last_updated_by (str | Unset): The name of the user who last updated the settings.
    """

    created_at: datetime.datetime | Unset = UNSET
    created_by: str | Unset = UNSET
    last_updated_at: datetime.datetime | Unset = UNSET
    columns: ColumnSettingRep | Unset = UNSET
    links: list[Link] | Unset = UNSET
    id: str | Unset = UNSET
    user: str | Unset = UNSET
    version: int | Unset = UNSET
    last_updated_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        created_by = self.created_by

        last_updated_at: str | Unset = UNSET
        if not isinstance(self.last_updated_at, Unset):
            last_updated_at = self.last_updated_at.isoformat()

        columns: dict[str, Any] | Unset = UNSET
        if not isinstance(self.columns, Unset):
            columns = self.columns.to_dict()

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        id = self.id

        user = self.user

        version = self.version

        last_updated_by = self.last_updated_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if created_at is not UNSET:
            field_dict["createdAt"] = created_at
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if last_updated_at is not UNSET:
            field_dict["lastUpdatedAt"] = last_updated_at
        if columns is not UNSET:
            field_dict["columns"] = columns
        if links is not UNSET:
            field_dict["links"] = links
        if id is not UNSET:
            field_dict["id"] = id
        if user is not UNSET:
            field_dict["user"] = user
        if version is not UNSET:
            field_dict["version"] = version
        if last_updated_by is not UNSET:
            field_dict["lastUpdatedBy"] = last_updated_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.column_setting_rep import ColumnSettingRep  # noqa: PLC0415
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        _created_at = d.pop("createdAt", UNSET)
        if _created_at is None:
            _created_at = null_as_unset(cls.__name__, "createdAt")
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        created_by = d.pop("createdBy", UNSET)

        _last_updated_at = d.pop("lastUpdatedAt", UNSET)
        if _last_updated_at is None:
            _last_updated_at = null_as_unset(cls.__name__, "lastUpdatedAt")
        last_updated_at: datetime.datetime | Unset
        if isinstance(_last_updated_at, Unset):
            last_updated_at = UNSET
        else:
            last_updated_at = datetime.datetime.fromisoformat(_last_updated_at)

        _columns = d.pop("columns", UNSET)
        if _columns is None:
            _columns = null_as_unset(cls.__name__, "columns")
        columns: ColumnSettingRep | Unset
        if isinstance(_columns, Unset):
            columns = UNSET
        else:
            columns = ColumnSettingRep.from_dict(_columns)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        id = d.pop("id", UNSET)

        user = d.pop("user", UNSET)

        version = d.pop("version", UNSET)

        last_updated_by = d.pop("lastUpdatedBy", UNSET)

        workflow_setting_rep = cls(
            created_at=created_at,
            created_by=created_by,
            last_updated_at=last_updated_at,
            columns=columns,
            links=links,
            id=id,
            user=user,
            version=version,
            last_updated_by=last_updated_by,
        )

        workflow_setting_rep.additional_properties = d
        return workflow_setting_rep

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

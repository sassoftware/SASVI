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
    from ..models.comment_user import CommentUser


T = TypeVar("T", bound="Comment")


@_attrs_define
class Comment:
    """Additional text on an internal document.
    During an Update operation, all properties of a comment are read-only except the category. This is for security and
    audit purposes to keep historical data accurate.

        Attributes:
            id (int | Unset): The unique identifier for the comment.
            category (str | Unset): The category of the comment.
            author (CommentUser | Unset): Information about an author of a comment.
            create_date (datetime.datetime | Unset): The date on which the comment was created.
            last_updated_at (datetime.datetime | Unset): The date on which the comment was updated.
            last_updated_by (str | Unset): The user who last updated the comment.
            detail (str | Unset): Text of the comment.
    """

    id: int | Unset = UNSET
    category: str | Unset = UNSET
    author: CommentUser | Unset = UNSET
    create_date: datetime.datetime | Unset = UNSET
    last_updated_at: datetime.datetime | Unset = UNSET
    last_updated_by: str | Unset = UNSET
    detail: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        category = self.category

        author: dict[str, Any] | Unset = UNSET
        if not isinstance(self.author, Unset):
            author = self.author.to_dict()

        create_date: str | Unset = UNSET
        if not isinstance(self.create_date, Unset):
            create_date = self.create_date.isoformat()

        last_updated_at: str | Unset = UNSET
        if not isinstance(self.last_updated_at, Unset):
            last_updated_at = self.last_updated_at.isoformat()

        last_updated_by = self.last_updated_by

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if category is not UNSET:
            field_dict["category"] = category
        if author is not UNSET:
            field_dict["author"] = author
        if create_date is not UNSET:
            field_dict["createDate"] = create_date
        if last_updated_at is not UNSET:
            field_dict["lastUpdatedAt"] = last_updated_at
        if last_updated_by is not UNSET:
            field_dict["lastUpdatedBy"] = last_updated_by
        if detail is not UNSET:
            field_dict["detail"] = detail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.comment_user import CommentUser  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id", UNSET)

        category = d.pop("category", UNSET)

        _author = d.pop("author", UNSET)
        if _author is None:
            _author = null_as_unset(cls.__name__, "author")
        author: CommentUser | Unset
        if isinstance(_author, Unset):
            author = UNSET
        else:
            author = CommentUser.from_dict(_author)

        _create_date = d.pop("createDate", UNSET)
        if _create_date is None:
            _create_date = null_as_unset(cls.__name__, "createDate")
        create_date: datetime.datetime | Unset
        if isinstance(_create_date, Unset):
            create_date = UNSET
        else:
            create_date = datetime.datetime.fromisoformat(_create_date)

        _last_updated_at = d.pop("lastUpdatedAt", UNSET)
        if _last_updated_at is None:
            _last_updated_at = null_as_unset(cls.__name__, "lastUpdatedAt")
        last_updated_at: datetime.datetime | Unset
        if isinstance(_last_updated_at, Unset):
            last_updated_at = UNSET
        else:
            last_updated_at = datetime.datetime.fromisoformat(_last_updated_at)

        last_updated_by = d.pop("lastUpdatedBy", UNSET)

        detail = d.pop("detail", UNSET)

        comment = cls(
            id=id,
            category=category,
            author=author,
            create_date=create_date,
            last_updated_at=last_updated_at,
            last_updated_by=last_updated_by,
            detail=detail,
        )

        comment.additional_properties = d
        return comment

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="JsonPatchMoveOperation")


@_attrs_define
class JsonPatchMoveOperation:
    """Specifies a patch operation that moves a value from one location to another.

    Attributes:
        from_ (str | Unset): A JSON Pointer path from which the value is moved.
        path (str | Unset): A JSON Pointer path to which the value is moved.
        op (str | Unset): The operation to perform. For Move operations, this is always "move".
    """

    from_: str | Unset = UNSET
    path: str | Unset = UNSET
    op: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from_ = self.from_

        path = self.path

        op = self.op

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if from_ is not UNSET:
            field_dict["from"] = from_
        if path is not UNSET:
            field_dict["path"] = path
        if op is not UNSET:
            field_dict["op"] = op

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        from_ = d.pop("from", UNSET)

        path = d.pop("path", UNSET)

        op = d.pop("op", UNSET)

        json_patch_move_operation = cls(
            from_=from_,
            path=path,
            op=op,
        )

        return json_patch_move_operation

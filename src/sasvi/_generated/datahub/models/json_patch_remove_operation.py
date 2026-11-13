# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="JsonPatchRemoveOperation")


@_attrs_define
class JsonPatchRemoveOperation:
    """Specifies a patch operation that removes a value.

    Attributes:
        path (str | Unset): A JSON Pointer path where the Remove operation is applied.
        op (str | Unset): The operation to perform. For Remove operations, this is always "remove".
    """

    path: str | Unset = UNSET
    op: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        op = self.op

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if path is not UNSET:
            field_dict["path"] = path
        if op is not UNSET:
            field_dict["op"] = op

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path", UNSET)

        op = d.pop("op", UNSET)

        json_patch_remove_operation = cls(
            path=path,
            op=op,
        )

        return json_patch_remove_operation

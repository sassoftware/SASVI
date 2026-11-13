# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.json_patch_add_operation import JsonPatchAddOperation
    from ..models.json_patch_remove_operation import JsonPatchRemoveOperation
    from ..models.json_patch_replace_operation import JsonPatchReplaceOperation


T = TypeVar("T", bound="BulkDocumentPatchItem")


@_attrs_define
class BulkDocumentPatchItem:
    """Represents a single document to be patched in a bulk patch operation. Each item identifies a document by its entity
    type and ID, and includes a list of JSON Patch operations to apply to it.

        Attributes:
            object_type_name (str): The entity type name of the document to patch.
            id (str): The ID of the document to patch.
            if_match (int | None | Unset): The expected version of the document for optimistic locking. If provided and the
                document has been modified since this version, the patch operation fails with a conflict error.
            patches (list[JsonPatchAddOperation | JsonPatchRemoveOperation | JsonPatchReplaceOperation] | None | Unset): The
                list of JSON Patch operations to apply to the document. Only `add`, `remove`, and `replace`  operations are
                supported for bulk document patches. JSON Patch operations are defined by RFC 6902.
    """

    object_type_name: str
    id: str
    if_match: int | None | Unset = UNSET
    patches: (
        list[JsonPatchAddOperation | JsonPatchRemoveOperation | JsonPatchReplaceOperation]
        | None
        | Unset
    ) = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.json_patch_add_operation import JsonPatchAddOperation  # noqa: PLC0415
        from ..models.json_patch_replace_operation import JsonPatchReplaceOperation  # noqa: PLC0415

        object_type_name = self.object_type_name

        id = self.id

        if_match: int | None | Unset
        if isinstance(self.if_match, Unset):
            if_match = UNSET
        else:
            if_match = self.if_match

        patches: list[dict[str, Any]] | None | Unset
        if isinstance(self.patches, Unset):
            patches = UNSET
        elif isinstance(self.patches, list):
            patches = []
            for patches_type_0_item_data in self.patches:
                patches_type_0_item: dict[str, Any]
                if isinstance(patches_type_0_item_data, JsonPatchAddOperation):
                    patches_type_0_item = patches_type_0_item_data.to_dict()
                elif isinstance(patches_type_0_item_data, JsonPatchReplaceOperation):
                    patches_type_0_item = patches_type_0_item_data.to_dict()
                else:
                    patches_type_0_item = patches_type_0_item_data.to_dict()

                patches.append(patches_type_0_item)

        else:
            patches = self.patches

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "objectTypeName": object_type_name,
            "id": id,
        })
        if if_match is not UNSET:
            field_dict["ifMatch"] = if_match
        if patches is not UNSET:
            field_dict["patches"] = patches

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.json_patch_add_operation import JsonPatchAddOperation  # noqa: PLC0415
        from ..models.json_patch_remove_operation import JsonPatchRemoveOperation  # noqa: PLC0415
        from ..models.json_patch_replace_operation import JsonPatchReplaceOperation  # noqa: PLC0415

        d = dict(src_dict)
        object_type_name = d.pop("objectTypeName")

        id = d.pop("id")

        def _parse_if_match(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        if_match = _parse_if_match(d.pop("ifMatch", UNSET))

        def _parse_patches(
            data: object,
        ) -> (
            list[JsonPatchAddOperation | JsonPatchRemoveOperation | JsonPatchReplaceOperation]
            | None
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                patches_type_0 = []
                _patches_type_0 = data
                for patches_type_0_item_data in _patches_type_0:

                    def _parse_patches_type_0_item(
                        data: object,
                    ) -> (
                        JsonPatchAddOperation | JsonPatchRemoveOperation | JsonPatchReplaceOperation
                    ):
                        try:
                            if not isinstance(data, dict):
                                raise TypeError()
                            patches_type_0_item_type_0 = JsonPatchAddOperation.from_dict(data)

                            return patches_type_0_item_type_0
                        except (TypeError, ValueError, AttributeError, KeyError):
                            pass
                        try:
                            if not isinstance(data, dict):
                                raise TypeError()
                            patches_type_0_item_type_1 = JsonPatchReplaceOperation.from_dict(data)

                            return patches_type_0_item_type_1
                        except (TypeError, ValueError, AttributeError, KeyError):
                            pass
                        if not isinstance(data, dict):
                            raise TypeError()
                        patches_type_0_item_type_2 = JsonPatchRemoveOperation.from_dict(data)

                        return patches_type_0_item_type_2

                    patches_type_0_item = _parse_patches_type_0_item(patches_type_0_item_data)

                    patches_type_0.append(patches_type_0_item)

                return patches_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                list[JsonPatchAddOperation | JsonPatchRemoveOperation | JsonPatchReplaceOperation]
                | None
                | Unset,
                data,
            )

        patches = _parse_patches(d.pop("patches", UNSET))

        bulk_document_patch_item = cls(
            object_type_name=object_type_name,
            id=id,
            if_match=if_match,
            patches=patches,
        )

        bulk_document_patch_item.additional_properties = d
        return bulk_document_patch_item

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

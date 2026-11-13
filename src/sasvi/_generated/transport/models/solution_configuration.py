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
    from ..models.solution_configuration_items_item import SolutionConfigurationItemsItem
    from ..models.solution_configuration_properties import SolutionConfigurationProperties
    from ..models.solution_configuration_selected_item_branch_list_item import (
        SolutionConfigurationSelectedItemBranchListItem,
    )


T = TypeVar("T", bound="SolutionConfiguration")


@_attrs_define
class SolutionConfiguration:
    """Configuration details for a solution.

    Attributes:
        include_all (bool | Unset): Flag indicating whether to include all items.
        items (list[SolutionConfigurationItemsItem] | Unset): List of solution configuration selection items.
        properties (SolutionConfigurationProperties | Unset): Properties used for creating the presentation tree.
        zip_data (str | Unset): Byte array containing ZIP data.
        general_warnings (list[str] | Unset): Set of general warnings likely resolvable by the user.
        warnings (list[str] | Unset): List of warnings more likely to be understood by someone who edits configuration
            ZIP files.
        all_zip_config_providers (list[str] | Unset): List of all available configuration provider identifiers.
        selected_item_branch_list (list[SolutionConfigurationSelectedItemBranchListItem] | Unset): List of selected item
            branches for the configuration.
    """

    include_all: bool | Unset = UNSET
    items: list[SolutionConfigurationItemsItem] | Unset = UNSET
    properties: SolutionConfigurationProperties | Unset = UNSET
    zip_data: str | Unset = UNSET
    general_warnings: list[str] | Unset = UNSET
    warnings: list[str] | Unset = UNSET
    all_zip_config_providers: list[str] | Unset = UNSET
    selected_item_branch_list: list[SolutionConfigurationSelectedItemBranchListItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        include_all = self.include_all

        items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.items, Unset):
            items = []
            for items_item_data in self.items:
                items_item = items_item_data.to_dict()
                items.append(items_item)

        properties: dict[str, Any] | Unset = UNSET
        if not isinstance(self.properties, Unset):
            properties = self.properties.to_dict()

        zip_data = self.zip_data

        general_warnings: list[str] | Unset = UNSET
        if not isinstance(self.general_warnings, Unset):
            general_warnings = self.general_warnings

        warnings: list[str] | Unset = UNSET
        if not isinstance(self.warnings, Unset):
            warnings = self.warnings

        all_zip_config_providers: list[str] | Unset = UNSET
        if not isinstance(self.all_zip_config_providers, Unset):
            all_zip_config_providers = self.all_zip_config_providers

        selected_item_branch_list: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.selected_item_branch_list, Unset):
            selected_item_branch_list = []
            for selected_item_branch_list_item_data in self.selected_item_branch_list:
                selected_item_branch_list_item = selected_item_branch_list_item_data.to_dict()
                selected_item_branch_list.append(selected_item_branch_list_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if include_all is not UNSET:
            field_dict["includeAll"] = include_all
        if items is not UNSET:
            field_dict["items"] = items
        if properties is not UNSET:
            field_dict["properties"] = properties
        if zip_data is not UNSET:
            field_dict["zipData"] = zip_data
        if general_warnings is not UNSET:
            field_dict["generalWarnings"] = general_warnings
        if warnings is not UNSET:
            field_dict["warnings"] = warnings
        if all_zip_config_providers is not UNSET:
            field_dict["allZipConfigProviders"] = all_zip_config_providers
        if selected_item_branch_list is not UNSET:
            field_dict["selectedItemBranchList"] = selected_item_branch_list

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.solution_configuration_items_item import (
            SolutionConfigurationItemsItem,  # noqa: PLC0415
        )
        from ..models.solution_configuration_properties import (
            SolutionConfigurationProperties,  # noqa: PLC0415
        )
        from ..models.solution_configuration_selected_item_branch_list_item import (
            SolutionConfigurationSelectedItemBranchListItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        include_all = d.pop("includeAll", UNSET)

        _items = d.pop("items", UNSET)
        if _items is None:
            _items = null_as_unset(cls.__name__, "items")
        items: list[SolutionConfigurationItemsItem] | Unset = UNSET
        if _items is not UNSET:
            items = []
            for items_item_data in _items:
                items_item = SolutionConfigurationItemsItem.from_dict(items_item_data)

                items.append(items_item)

        _properties = d.pop("properties", UNSET)
        if _properties is None:
            _properties = null_as_unset(cls.__name__, "properties")
        properties: SolutionConfigurationProperties | Unset
        if isinstance(_properties, Unset):
            properties = UNSET
        else:
            properties = SolutionConfigurationProperties.from_dict(_properties)

        zip_data = d.pop("zipData", UNSET)

        general_warnings = cast(list[str], d.pop("generalWarnings", UNSET))

        warnings = cast(list[str], d.pop("warnings", UNSET))

        all_zip_config_providers = cast(list[str], d.pop("allZipConfigProviders", UNSET))

        _selected_item_branch_list = d.pop("selectedItemBranchList", UNSET)
        if _selected_item_branch_list is None:
            _selected_item_branch_list = null_as_unset(cls.__name__, "selectedItemBranchList")
        selected_item_branch_list: list[SolutionConfigurationSelectedItemBranchListItem] | Unset = (
            UNSET
        )
        if _selected_item_branch_list is not UNSET:
            selected_item_branch_list = []
            for selected_item_branch_list_item_data in _selected_item_branch_list:
                selected_item_branch_list_item = (
                    SolutionConfigurationSelectedItemBranchListItem.from_dict(
                        selected_item_branch_list_item_data
                    )
                )

                selected_item_branch_list.append(selected_item_branch_list_item)

        solution_configuration = cls(
            include_all=include_all,
            items=items,
            properties=properties,
            zip_data=zip_data,
            general_warnings=general_warnings,
            warnings=warnings,
            all_zip_config_providers=all_zip_config_providers,
            selected_item_branch_list=selected_item_branch_list,
        )

        solution_configuration.additional_properties = d
        return solution_configuration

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

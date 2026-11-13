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
    from ..models.data_field import DataField
    from ..models.entity_style_dto import EntityStyleDTO
    from ..models.file_category import FileCategory
    from ..models.localized_description import LocalizedDescription
    from ..models.localized_label import LocalizedLabel
    from ..models.relationship import Relationship
    from ..models.sortable_name_reference import SortableNameReference
    from ..models.stored_object_rep_default_map_icon import StoredObjectRepDefaultMapIcon
    from ..models.stored_object_rep_default_regular_icon import StoredObjectRepDefaultRegularIcon
    from ..models.stored_object_rep_node_decoration import StoredObjectRepNodeDecoration


T = TypeVar("T", bound="StoredObjectRep")


@_attrs_define
class StoredObjectRep:
    """A stored object representation.

    Attributes:
        data_store_name (str | Unset):
        system_reserved (bool | Unset):
        archived (bool | Unset):
        localized_labels (list[LocalizedLabel] | Unset):
        localized_descriptions (list[LocalizedDescription] | Unset):
        default_regular_icon (StoredObjectRepDefaultRegularIcon | Unset):
        default_map_icon (StoredObjectRepDefaultMapIcon | Unset):
        fields (list[DataField] | Unset):
        relationships_from (list[Relationship] | Unset):
        relationships_to (list[Relationship] | Unset):
        parent_name (str | Unset):
        type_ (str | Unset):
        indexed_for_search (bool | Unset):
        node_color (str | Unset):
        marker_color (str | Unset):
        node_shape (str | Unset):
        border_color (str | Unset):
        border_width (float | Unset):
        scale (float | Unset):
        node_decoration (StoredObjectRepNodeDecoration | Unset):
        element_group_root (bool | Unset):
        require_search_before_create (bool | Unset):
        mobile_offline_enabled (bool | Unset):
        enable_cas_distributed_data_load (bool | Unset):
        file_categories (list[FileCategory] | Unset):
        styles (list[EntityStyleDTO] | Unset):
        id (float | Unset):
        name (str | Unset):
        data_store_default_schema_name (str | Unset):
        table_name (str | Unset):
        label (str | Unset):
        description (str | Unset):
        read_only (bool | Unset):
        history_enabled (bool | Unset):
        version (int | Unset):
        valid_from_field_name (str | Unset):
        valid_to_field_name (str | Unset):
        last_updated_at_time_field_name (str | Unset):
        created_at_time_field_name (str | Unset):
        data_store_assigned_time_zone (str | Unset):
        solution_name (str | Unset):
        solution_label (str | Unset):
        display_text_fields (list[SortableNameReference] | Unset):
        allowed_redacted_field_groups (list[str] | Unset):
    """

    data_store_name: str | Unset = UNSET
    system_reserved: bool | Unset = UNSET
    archived: bool | Unset = UNSET
    localized_labels: list[LocalizedLabel] | Unset = UNSET
    localized_descriptions: list[LocalizedDescription] | Unset = UNSET
    default_regular_icon: StoredObjectRepDefaultRegularIcon | Unset = UNSET
    default_map_icon: StoredObjectRepDefaultMapIcon | Unset = UNSET
    fields: list[DataField] | Unset = UNSET
    relationships_from: list[Relationship] | Unset = UNSET
    relationships_to: list[Relationship] | Unset = UNSET
    parent_name: str | Unset = UNSET
    type_: str | Unset = UNSET
    indexed_for_search: bool | Unset = UNSET
    node_color: str | Unset = UNSET
    marker_color: str | Unset = UNSET
    node_shape: str | Unset = UNSET
    border_color: str | Unset = UNSET
    border_width: float | Unset = UNSET
    scale: float | Unset = UNSET
    node_decoration: StoredObjectRepNodeDecoration | Unset = UNSET
    element_group_root: bool | Unset = UNSET
    require_search_before_create: bool | Unset = UNSET
    mobile_offline_enabled: bool | Unset = UNSET
    enable_cas_distributed_data_load: bool | Unset = UNSET
    file_categories: list[FileCategory] | Unset = UNSET
    styles: list[EntityStyleDTO] | Unset = UNSET
    id: float | Unset = UNSET
    name: str | Unset = UNSET
    data_store_default_schema_name: str | Unset = UNSET
    table_name: str | Unset = UNSET
    label: str | Unset = UNSET
    description: str | Unset = UNSET
    read_only: bool | Unset = UNSET
    history_enabled: bool | Unset = UNSET
    version: int | Unset = UNSET
    valid_from_field_name: str | Unset = UNSET
    valid_to_field_name: str | Unset = UNSET
    last_updated_at_time_field_name: str | Unset = UNSET
    created_at_time_field_name: str | Unset = UNSET
    data_store_assigned_time_zone: str | Unset = UNSET
    solution_name: str | Unset = UNSET
    solution_label: str | Unset = UNSET
    display_text_fields: list[SortableNameReference] | Unset = UNSET
    allowed_redacted_field_groups: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data_store_name = self.data_store_name

        system_reserved = self.system_reserved

        archived = self.archived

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

        default_regular_icon: dict[str, Any] | Unset = UNSET
        if not isinstance(self.default_regular_icon, Unset):
            default_regular_icon = self.default_regular_icon.to_dict()

        default_map_icon: dict[str, Any] | Unset = UNSET
        if not isinstance(self.default_map_icon, Unset):
            default_map_icon = self.default_map_icon.to_dict()

        fields: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = []
            for fields_item_data in self.fields:
                fields_item = fields_item_data.to_dict()
                fields.append(fields_item)

        relationships_from: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.relationships_from, Unset):
            relationships_from = []
            for relationships_from_item_data in self.relationships_from:
                relationships_from_item = relationships_from_item_data.to_dict()
                relationships_from.append(relationships_from_item)

        relationships_to: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.relationships_to, Unset):
            relationships_to = []
            for relationships_to_item_data in self.relationships_to:
                relationships_to_item = relationships_to_item_data.to_dict()
                relationships_to.append(relationships_to_item)

        parent_name = self.parent_name

        type_ = self.type_

        indexed_for_search = self.indexed_for_search

        node_color = self.node_color

        marker_color = self.marker_color

        node_shape = self.node_shape

        border_color = self.border_color

        border_width = self.border_width

        scale = self.scale

        node_decoration: dict[str, Any] | Unset = UNSET
        if not isinstance(self.node_decoration, Unset):
            node_decoration = self.node_decoration.to_dict()

        element_group_root = self.element_group_root

        require_search_before_create = self.require_search_before_create

        mobile_offline_enabled = self.mobile_offline_enabled

        enable_cas_distributed_data_load = self.enable_cas_distributed_data_load

        file_categories: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.file_categories, Unset):
            file_categories = []
            for file_categories_item_data in self.file_categories:
                file_categories_item = file_categories_item_data.to_dict()
                file_categories.append(file_categories_item)

        styles: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.styles, Unset):
            styles = []
            for styles_item_data in self.styles:
                styles_item = styles_item_data.to_dict()
                styles.append(styles_item)

        id = self.id

        name = self.name

        data_store_default_schema_name = self.data_store_default_schema_name

        table_name = self.table_name

        label = self.label

        description = self.description

        read_only = self.read_only

        history_enabled = self.history_enabled

        version = self.version

        valid_from_field_name = self.valid_from_field_name

        valid_to_field_name = self.valid_to_field_name

        last_updated_at_time_field_name = self.last_updated_at_time_field_name

        created_at_time_field_name = self.created_at_time_field_name

        data_store_assigned_time_zone = self.data_store_assigned_time_zone

        solution_name = self.solution_name

        solution_label = self.solution_label

        display_text_fields: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.display_text_fields, Unset):
            display_text_fields = []
            for display_text_fields_item_data in self.display_text_fields:
                display_text_fields_item = display_text_fields_item_data.to_dict()
                display_text_fields.append(display_text_fields_item)

        allowed_redacted_field_groups: list[str] | Unset = UNSET
        if not isinstance(self.allowed_redacted_field_groups, Unset):
            allowed_redacted_field_groups = self.allowed_redacted_field_groups

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if data_store_name is not UNSET:
            field_dict["dataStoreName"] = data_store_name
        if system_reserved is not UNSET:
            field_dict["systemReserved"] = system_reserved
        if archived is not UNSET:
            field_dict["archived"] = archived
        if localized_labels is not UNSET:
            field_dict["localizedLabels"] = localized_labels
        if localized_descriptions is not UNSET:
            field_dict["localizedDescriptions"] = localized_descriptions
        if default_regular_icon is not UNSET:
            field_dict["defaultRegularIcon"] = default_regular_icon
        if default_map_icon is not UNSET:
            field_dict["defaultMapIcon"] = default_map_icon
        if fields is not UNSET:
            field_dict["fields"] = fields
        if relationships_from is not UNSET:
            field_dict["relationshipsFrom"] = relationships_from
        if relationships_to is not UNSET:
            field_dict["relationshipsTo"] = relationships_to
        if parent_name is not UNSET:
            field_dict["parentName"] = parent_name
        if type_ is not UNSET:
            field_dict["type"] = type_
        if indexed_for_search is not UNSET:
            field_dict["indexedForSearch"] = indexed_for_search
        if node_color is not UNSET:
            field_dict["nodeColor"] = node_color
        if marker_color is not UNSET:
            field_dict["markerColor"] = marker_color
        if node_shape is not UNSET:
            field_dict["nodeShape"] = node_shape
        if border_color is not UNSET:
            field_dict["borderColor"] = border_color
        if border_width is not UNSET:
            field_dict["borderWidth"] = border_width
        if scale is not UNSET:
            field_dict["scale"] = scale
        if node_decoration is not UNSET:
            field_dict["nodeDecoration"] = node_decoration
        if element_group_root is not UNSET:
            field_dict["elementGroupRoot"] = element_group_root
        if require_search_before_create is not UNSET:
            field_dict["requireSearchBeforeCreate"] = require_search_before_create
        if mobile_offline_enabled is not UNSET:
            field_dict["mobileOfflineEnabled"] = mobile_offline_enabled
        if enable_cas_distributed_data_load is not UNSET:
            field_dict["enableCasDistributedDataLoad"] = enable_cas_distributed_data_load
        if file_categories is not UNSET:
            field_dict["fileCategories"] = file_categories
        if styles is not UNSET:
            field_dict["styles"] = styles
        if id is not UNSET:
            field_dict["id"] = id
        if name is not UNSET:
            field_dict["name"] = name
        if data_store_default_schema_name is not UNSET:
            field_dict["dataStoreDefaultSchemaName"] = data_store_default_schema_name
        if table_name is not UNSET:
            field_dict["tableName"] = table_name
        if label is not UNSET:
            field_dict["label"] = label
        if description is not UNSET:
            field_dict["description"] = description
        if read_only is not UNSET:
            field_dict["readOnly"] = read_only
        if history_enabled is not UNSET:
            field_dict["historyEnabled"] = history_enabled
        if version is not UNSET:
            field_dict["version"] = version
        if valid_from_field_name is not UNSET:
            field_dict["validFromFieldName"] = valid_from_field_name
        if valid_to_field_name is not UNSET:
            field_dict["validToFieldName"] = valid_to_field_name
        if last_updated_at_time_field_name is not UNSET:
            field_dict["lastUpdatedAtTimeFieldName"] = last_updated_at_time_field_name
        if created_at_time_field_name is not UNSET:
            field_dict["createdAtTimeFieldName"] = created_at_time_field_name
        if data_store_assigned_time_zone is not UNSET:
            field_dict["dataStoreAssignedTimeZone"] = data_store_assigned_time_zone
        if solution_name is not UNSET:
            field_dict["solutionName"] = solution_name
        if solution_label is not UNSET:
            field_dict["solutionLabel"] = solution_label
        if display_text_fields is not UNSET:
            field_dict["displayTextFields"] = display_text_fields
        if allowed_redacted_field_groups is not UNSET:
            field_dict["allowedRedactedFieldGroups"] = allowed_redacted_field_groups

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.data_field import DataField  # noqa: PLC0415
        from ..models.entity_style_dto import EntityStyleDTO  # noqa: PLC0415
        from ..models.file_category import FileCategory  # noqa: PLC0415
        from ..models.localized_description import LocalizedDescription  # noqa: PLC0415
        from ..models.localized_label import LocalizedLabel  # noqa: PLC0415
        from ..models.relationship import Relationship  # noqa: PLC0415
        from ..models.sortable_name_reference import SortableNameReference  # noqa: PLC0415
        from ..models.stored_object_rep_default_map_icon import (
            StoredObjectRepDefaultMapIcon,  # noqa: PLC0415
        )
        from ..models.stored_object_rep_default_regular_icon import (
            StoredObjectRepDefaultRegularIcon,  # noqa: PLC0415
        )
        from ..models.stored_object_rep_node_decoration import (
            StoredObjectRepNodeDecoration,  # noqa: PLC0415
        )

        d = dict(src_dict)
        data_store_name = d.pop("dataStoreName", UNSET)

        system_reserved = d.pop("systemReserved", UNSET)

        archived = d.pop("archived", UNSET)

        _localized_labels = d.pop("localizedLabels", UNSET)
        if _localized_labels is None:
            _localized_labels = null_as_unset(cls.__name__, "localizedLabels")
        localized_labels: list[LocalizedLabel] | Unset = UNSET
        if _localized_labels is not UNSET:
            localized_labels = []
            for localized_labels_item_data in _localized_labels:
                localized_labels_item = LocalizedLabel.from_dict(localized_labels_item_data)

                localized_labels.append(localized_labels_item)

        _localized_descriptions = d.pop("localizedDescriptions", UNSET)
        if _localized_descriptions is None:
            _localized_descriptions = null_as_unset(cls.__name__, "localizedDescriptions")
        localized_descriptions: list[LocalizedDescription] | Unset = UNSET
        if _localized_descriptions is not UNSET:
            localized_descriptions = []
            for localized_descriptions_item_data in _localized_descriptions:
                localized_descriptions_item = LocalizedDescription.from_dict(
                    localized_descriptions_item_data
                )

                localized_descriptions.append(localized_descriptions_item)

        _default_regular_icon = d.pop("defaultRegularIcon", UNSET)
        if _default_regular_icon is None:
            _default_regular_icon = null_as_unset(cls.__name__, "defaultRegularIcon")
        default_regular_icon: StoredObjectRepDefaultRegularIcon | Unset
        if isinstance(_default_regular_icon, Unset):
            default_regular_icon = UNSET
        else:
            default_regular_icon = StoredObjectRepDefaultRegularIcon.from_dict(
                _default_regular_icon
            )

        _default_map_icon = d.pop("defaultMapIcon", UNSET)
        if _default_map_icon is None:
            _default_map_icon = null_as_unset(cls.__name__, "defaultMapIcon")
        default_map_icon: StoredObjectRepDefaultMapIcon | Unset
        if isinstance(_default_map_icon, Unset):
            default_map_icon = UNSET
        else:
            default_map_icon = StoredObjectRepDefaultMapIcon.from_dict(_default_map_icon)

        _fields = d.pop("fields", UNSET)
        if _fields is None:
            _fields = null_as_unset(cls.__name__, "fields")
        fields: list[DataField] | Unset = UNSET
        if _fields is not UNSET:
            fields = []
            for fields_item_data in _fields:
                fields_item = DataField.from_dict(fields_item_data)

                fields.append(fields_item)

        _relationships_from = d.pop("relationshipsFrom", UNSET)
        if _relationships_from is None:
            _relationships_from = null_as_unset(cls.__name__, "relationshipsFrom")
        relationships_from: list[Relationship] | Unset = UNSET
        if _relationships_from is not UNSET:
            relationships_from = []
            for relationships_from_item_data in _relationships_from:
                relationships_from_item = Relationship.from_dict(relationships_from_item_data)

                relationships_from.append(relationships_from_item)

        _relationships_to = d.pop("relationshipsTo", UNSET)
        if _relationships_to is None:
            _relationships_to = null_as_unset(cls.__name__, "relationshipsTo")
        relationships_to: list[Relationship] | Unset = UNSET
        if _relationships_to is not UNSET:
            relationships_to = []
            for relationships_to_item_data in _relationships_to:
                relationships_to_item = Relationship.from_dict(relationships_to_item_data)

                relationships_to.append(relationships_to_item)

        parent_name = d.pop("parentName", UNSET)

        type_ = d.pop("type", UNSET)

        indexed_for_search = d.pop("indexedForSearch", UNSET)

        node_color = d.pop("nodeColor", UNSET)

        marker_color = d.pop("markerColor", UNSET)

        node_shape = d.pop("nodeShape", UNSET)

        border_color = d.pop("borderColor", UNSET)

        border_width = d.pop("borderWidth", UNSET)

        scale = d.pop("scale", UNSET)

        _node_decoration = d.pop("nodeDecoration", UNSET)
        if _node_decoration is None:
            _node_decoration = null_as_unset(cls.__name__, "nodeDecoration")
        node_decoration: StoredObjectRepNodeDecoration | Unset
        if isinstance(_node_decoration, Unset):
            node_decoration = UNSET
        else:
            node_decoration = StoredObjectRepNodeDecoration.from_dict(_node_decoration)

        element_group_root = d.pop("elementGroupRoot", UNSET)

        require_search_before_create = d.pop("requireSearchBeforeCreate", UNSET)

        mobile_offline_enabled = d.pop("mobileOfflineEnabled", UNSET)

        enable_cas_distributed_data_load = d.pop("enableCasDistributedDataLoad", UNSET)

        _file_categories = d.pop("fileCategories", UNSET)
        if _file_categories is None:
            _file_categories = null_as_unset(cls.__name__, "fileCategories")
        file_categories: list[FileCategory] | Unset = UNSET
        if _file_categories is not UNSET:
            file_categories = []
            for file_categories_item_data in _file_categories:
                file_categories_item = FileCategory.from_dict(file_categories_item_data)

                file_categories.append(file_categories_item)

        _styles = d.pop("styles", UNSET)
        if _styles is None:
            _styles = null_as_unset(cls.__name__, "styles")
        styles: list[EntityStyleDTO] | Unset = UNSET
        if _styles is not UNSET:
            styles = []
            for styles_item_data in _styles:
                styles_item = EntityStyleDTO.from_dict(styles_item_data)

                styles.append(styles_item)

        id = d.pop("id", UNSET)

        name = d.pop("name", UNSET)

        data_store_default_schema_name = d.pop("dataStoreDefaultSchemaName", UNSET)

        table_name = d.pop("tableName", UNSET)

        label = d.pop("label", UNSET)

        description = d.pop("description", UNSET)

        read_only = d.pop("readOnly", UNSET)

        history_enabled = d.pop("historyEnabled", UNSET)

        version = d.pop("version", UNSET)

        valid_from_field_name = d.pop("validFromFieldName", UNSET)

        valid_to_field_name = d.pop("validToFieldName", UNSET)

        last_updated_at_time_field_name = d.pop("lastUpdatedAtTimeFieldName", UNSET)

        created_at_time_field_name = d.pop("createdAtTimeFieldName", UNSET)

        data_store_assigned_time_zone = d.pop("dataStoreAssignedTimeZone", UNSET)

        solution_name = d.pop("solutionName", UNSET)

        solution_label = d.pop("solutionLabel", UNSET)

        _display_text_fields = d.pop("displayTextFields", UNSET)
        if _display_text_fields is None:
            _display_text_fields = null_as_unset(cls.__name__, "displayTextFields")
        display_text_fields: list[SortableNameReference] | Unset = UNSET
        if _display_text_fields is not UNSET:
            display_text_fields = []
            for display_text_fields_item_data in _display_text_fields:
                display_text_fields_item = SortableNameReference.from_dict(
                    display_text_fields_item_data
                )

                display_text_fields.append(display_text_fields_item)

        allowed_redacted_field_groups = cast(list[str], d.pop("allowedRedactedFieldGroups", UNSET))

        stored_object_rep = cls(
            data_store_name=data_store_name,
            system_reserved=system_reserved,
            archived=archived,
            localized_labels=localized_labels,
            localized_descriptions=localized_descriptions,
            default_regular_icon=default_regular_icon,
            default_map_icon=default_map_icon,
            fields=fields,
            relationships_from=relationships_from,
            relationships_to=relationships_to,
            parent_name=parent_name,
            type_=type_,
            indexed_for_search=indexed_for_search,
            node_color=node_color,
            marker_color=marker_color,
            node_shape=node_shape,
            border_color=border_color,
            border_width=border_width,
            scale=scale,
            node_decoration=node_decoration,
            element_group_root=element_group_root,
            require_search_before_create=require_search_before_create,
            mobile_offline_enabled=mobile_offline_enabled,
            enable_cas_distributed_data_load=enable_cas_distributed_data_load,
            file_categories=file_categories,
            styles=styles,
            id=id,
            name=name,
            data_store_default_schema_name=data_store_default_schema_name,
            table_name=table_name,
            label=label,
            description=description,
            read_only=read_only,
            history_enabled=history_enabled,
            version=version,
            valid_from_field_name=valid_from_field_name,
            valid_to_field_name=valid_to_field_name,
            last_updated_at_time_field_name=last_updated_at_time_field_name,
            created_at_time_field_name=created_at_time_field_name,
            data_store_assigned_time_zone=data_store_assigned_time_zone,
            solution_name=solution_name,
            solution_label=solution_label,
            display_text_fields=display_text_fields,
            allowed_redacted_field_groups=allowed_redacted_field_groups,
        )

        stored_object_rep.additional_properties = d
        return stored_object_rep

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

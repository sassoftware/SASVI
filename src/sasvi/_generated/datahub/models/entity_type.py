# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.entity_type_node_shape import EntityTypeNodeShape, check_entity_type_node_shape
from ..models.entity_type_publish_code import EntityTypePublishCode, check_entity_type_publish_code
from ..models.entity_type_type import EntityTypeType, check_entity_type_type
from ..models.entity_type_urn_type import EntityTypeUrnType, check_entity_type_urn_type
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.description_localized import DescriptionLocalized
    from ..models.entity_style import EntityStyle
    from ..models.entity_type_field import EntityTypeField
    from ..models.icon import Icon
    from ..models.label_localized import LabelLocalized
    from ..models.relationship_type import RelationshipType
    from ..models.sortable_name_reference import SortableNameReference


T = TypeVar("T", bound="EntityType")


@_attrs_define
class EntityType:
    """The metadata that defines a class of entities. This definition includes a list of fields, language-specific labels,
    icons, and other relevant information.

        Attributes:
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
            name (str | Unset): The name of this metadata object.
            data_store_name (str | Unset): The name of the data store where this type of metadata is stored.
            table_name (str | Unset): The name of the database table where this type of metadata is stored.
            system_reserved (bool | Unset): Specifies whether this metadata object is reserved for internal use only.
            history_enabled (bool | Unset): Specifies whether changes to instances of this entity will be audited.
            version (int | Unset): The internal Data Hub version for this metadata object.
            valid_from_field_name (str | Unset): The name of the field that contain the validFrom date/time value.
            valid_to_field_name (str | Unset): The name of the field that contains the validTo date/time value.
            last_updated_at_time_field_name (str | Unset): The name of the field that contains the last updated date/time
                value.
            created_at_time_field_name (str | Unset): The name of the field that contains the creation date/time value.
            display_text_fields (list[SortableNameReference] | Unset): Specifies the fields to be concatenated to form the
                display label. The values of any masked fields will appear in their raw, unmasked form in the display label.
            data_store_assigned_time_zone (str | Unset): The value of the "assignedTimeZone" property in the data store that
                is associated with this metadata object. This property is read-only.
            type_ (EntityTypeType | Unset): Indicates whether the entity type is managed internally or exists in an external
                read-only database: <ul>
                  <li>`MANAGED` - an internal entity type</li>
                  <li>`SOURCE` - an external entity type</li>
                </ul>
            marker_color (str | Unset): The color that is used to display the marker for this entity type on a network
                diagram.
            node_shape (EntityTypeNodeShape | Unset): The shape that is used to display the marker for this entity type on a
                network diagram.
            node_color (str | Unset): The color that is used to display the marker for this entity type on a network
                diagram.
            border_color (str | Unset): The color that is used to display the border for this entity type on a network
                diagram.
            border_width (float | Unset): The width of the border when displaying this entity type as a selected node on a
                network diagram.
            scale (float | Unset): A value that adjusts the relative size when selecting a node of this entity type on a
                network diagram.  The value is applied as a ratio to 1. For example, a value of 2 doubles the size and a value
                of 1 does not change the size.
            styles (list[EntityStyle] | Unset): Additional styling that is conditional.
            element_group_root (bool | Unset): Indicates whether this entity type is the root for an element group.
            indexed_for_search (bool | Unset): Indicates whether this entity type should be indexed for full text searching.
            fields (list[EntityTypeField] | Unset): An array that contains the fields that are associated with this entity
                type.
            relationships_from (list[RelationshipType] | Unset): A collection of relationships that point from this entity
                type.
            relationships_to (list[RelationshipType] | Unset): A collection of relationships that point toward this entity
                type.
            default_regular_icon (Icon | Unset): The information that describes an icon.
            default_map_icon (Icon | Unset): The information that describes an icon.
            parent_name (str | Unset): The name of the parent entity type for this entity type.
            allow_element_group_root_assignment (bool | Unset): Indicates whether this entity can be used as an element
                group root.
            delete_table_name (str | Unset): The name of SQL table where deleted records are tracked.
            urn_format (str | Unset): The URN format string that is used to automatically generate primary keys.
            urn_length (int | Unset): The maximum length of the generated URN.
            urn_start_value (int | Unset): If sequential numbers are used as part of the URN, the start value to use for
                that sequence.
            urn_type (EntityTypeUrnType | Unset): The type of URN generation that this entity uses.
            require_search_before_create (bool | Unset): Indicates whether a search operation must be performed before
                inserting a new instance of this entity. Set to true to require this.
            enable_cas_distributed_data_load (bool | Unset): Indicates whether all nodes on the grid are used for table
                loading. This option affects only data for use with Scenario Administration.
                When set to true, this option uses the value distribution of the first numeric column in the table to structure
                the shared load. Therefore, you should confirm that the first numeric column contains well-dispersed values.
                For example, if the first numeric column contains binary flag data with a 90/10 value distribution, 90% of the
                table is loaded to one node and the remaining 10% is loaded to a second node.
            attachments_indexed_for_search (bool | Unset): Indicates whether entity type attachment content is added to the
                search index.
                When instances of this entity type have files attached to them, if this flag is set to "true", the contents of
                those attachments are extracted and added to the search index. This allows users to find instances of this
                entity type by searching for terms that might be in files attached to them.
                When this flag is updated from "false" to "true", if there are attachments to any instances of this entity type,
                the entity type must be reindexed before searching can match on attachment contents as described above.
                Attachment content must not be indexed for search when access to attachment downloads is restricted. If
                attachment download access is restricted by either the `svi.attachment.manage` or `svi.attachment.download.any`
                capability, or by the `DOWNLOAD_ATTACHMENT` permission configured in the  [enrichment entity-level security
                rules](#/paths/~1access~1{entityType}~1enrichment/get), set this property  to `false`.
                When attachment download access is not restricted, attachment content can be indexed.
            reindex_required (bool | Unset): Read only. Setting this property on input has no effect.
                Certain Update operations on entity types require the entity type to be reindexed before changes can be fully
                active. When such an update has been made, this flag is set to "true" in the representation of the entity type
                that is provided in the response to the update. This is not a persistent state of the entity type. It is
                provided as advice to the client once per such an update. Subsequent responses representing the entity type
                might not have this flag set, even if the advised reindex has not been performed.
                For example, a client sends a `PUT` request to update an entity type's `attachmentsIndexedForSearch` flag from
                "false" to "true". There are instances of the entity type that have attachments; therefore reindexing becomes
                necessary before searching can match based on attachment contents. This is indicated by a "true" value in this
                property in the response to the `PUT` request. Subsequent `GET` or `PUT` requests that return a representation
                of the entity type might have `reindexRequired` set to "false" even if the entity type has not been reindexed.
                This is because in that subsequent request, no update was made that would require reindexing before taking
                effect.
            mobile_offline_enabled (bool | Unset): Indicates whether offline support is enabled for SAS Mobile Investigator.
            publish_code (EntityTypePublishCode | Unset): Indicates the publication status that is assigned to an item: <ul>
                  <li>OPEN - Content that is free to customize</li>
                  <li>PUBLISHED - Content that might be upgraded in the future and should be customized with care </li>
                  <li>MODIFIED - Published content that has been customized </li>
                </ul>
    """

    id: int | Unset = UNSET
    created_by: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    last_updated_by: str | Unset = UNSET
    last_updated_at: datetime.datetime | Unset = UNSET
    label: str | Unset = UNSET
    description: str | Unset = UNSET
    localized_labels: list[LabelLocalized] | Unset = UNSET
    localized_descriptions: list[DescriptionLocalized] | Unset = UNSET
    name: str | Unset = UNSET
    data_store_name: str | Unset = UNSET
    table_name: str | Unset = UNSET
    system_reserved: bool | Unset = UNSET
    history_enabled: bool | Unset = UNSET
    version: int | Unset = UNSET
    valid_from_field_name: str | Unset = UNSET
    valid_to_field_name: str | Unset = UNSET
    last_updated_at_time_field_name: str | Unset = UNSET
    created_at_time_field_name: str | Unset = UNSET
    display_text_fields: list[SortableNameReference] | Unset = UNSET
    data_store_assigned_time_zone: str | Unset = UNSET
    type_: EntityTypeType | Unset = UNSET
    marker_color: str | Unset = UNSET
    node_shape: EntityTypeNodeShape | Unset = UNSET
    node_color: str | Unset = UNSET
    border_color: str | Unset = UNSET
    border_width: float | Unset = UNSET
    scale: float | Unset = UNSET
    styles: list[EntityStyle] | Unset = UNSET
    element_group_root: bool | Unset = UNSET
    indexed_for_search: bool | Unset = UNSET
    fields: list[EntityTypeField] | Unset = UNSET
    relationships_from: list[RelationshipType] | Unset = UNSET
    relationships_to: list[RelationshipType] | Unset = UNSET
    default_regular_icon: Icon | Unset = UNSET
    default_map_icon: Icon | Unset = UNSET
    parent_name: str | Unset = UNSET
    allow_element_group_root_assignment: bool | Unset = UNSET
    delete_table_name: str | Unset = UNSET
    urn_format: str | Unset = UNSET
    urn_length: int | Unset = UNSET
    urn_start_value: int | Unset = UNSET
    urn_type: EntityTypeUrnType | Unset = UNSET
    require_search_before_create: bool | Unset = UNSET
    enable_cas_distributed_data_load: bool | Unset = UNSET
    attachments_indexed_for_search: bool | Unset = UNSET
    reindex_required: bool | Unset = UNSET
    mobile_offline_enabled: bool | Unset = UNSET
    publish_code: EntityTypePublishCode | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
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

        name = self.name

        data_store_name = self.data_store_name

        table_name = self.table_name

        system_reserved = self.system_reserved

        history_enabled = self.history_enabled

        version = self.version

        valid_from_field_name = self.valid_from_field_name

        valid_to_field_name = self.valid_to_field_name

        last_updated_at_time_field_name = self.last_updated_at_time_field_name

        created_at_time_field_name = self.created_at_time_field_name

        display_text_fields: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.display_text_fields, Unset):
            display_text_fields = []
            for display_text_fields_item_data in self.display_text_fields:
                display_text_fields_item = display_text_fields_item_data.to_dict()
                display_text_fields.append(display_text_fields_item)

        data_store_assigned_time_zone = self.data_store_assigned_time_zone

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        marker_color = self.marker_color

        node_shape: str | Unset = UNSET
        if not isinstance(self.node_shape, Unset):
            node_shape = self.node_shape

        node_color = self.node_color

        border_color = self.border_color

        border_width = self.border_width

        scale = self.scale

        styles: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.styles, Unset):
            styles = []
            for styles_item_data in self.styles:
                styles_item = styles_item_data.to_dict()
                styles.append(styles_item)

        element_group_root = self.element_group_root

        indexed_for_search = self.indexed_for_search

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

        default_regular_icon: dict[str, Any] | Unset = UNSET
        if not isinstance(self.default_regular_icon, Unset):
            default_regular_icon = self.default_regular_icon.to_dict()

        default_map_icon: dict[str, Any] | Unset = UNSET
        if not isinstance(self.default_map_icon, Unset):
            default_map_icon = self.default_map_icon.to_dict()

        parent_name = self.parent_name

        allow_element_group_root_assignment = self.allow_element_group_root_assignment

        delete_table_name = self.delete_table_name

        urn_format = self.urn_format

        urn_length = self.urn_length

        urn_start_value = self.urn_start_value

        urn_type: str | Unset = UNSET
        if not isinstance(self.urn_type, Unset):
            urn_type = self.urn_type

        require_search_before_create = self.require_search_before_create

        enable_cas_distributed_data_load = self.enable_cas_distributed_data_load

        attachments_indexed_for_search = self.attachments_indexed_for_search

        reindex_required = self.reindex_required

        mobile_offline_enabled = self.mobile_offline_enabled

        publish_code: str | Unset = UNSET
        if not isinstance(self.publish_code, Unset):
            publish_code = self.publish_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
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
        if name is not UNSET:
            field_dict["name"] = name
        if data_store_name is not UNSET:
            field_dict["dataStoreName"] = data_store_name
        if table_name is not UNSET:
            field_dict["tableName"] = table_name
        if system_reserved is not UNSET:
            field_dict["systemReserved"] = system_reserved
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
        if display_text_fields is not UNSET:
            field_dict["displayTextFields"] = display_text_fields
        if data_store_assigned_time_zone is not UNSET:
            field_dict["dataStoreAssignedTimeZone"] = data_store_assigned_time_zone
        if type_ is not UNSET:
            field_dict["type"] = type_
        if marker_color is not UNSET:
            field_dict["markerColor"] = marker_color
        if node_shape is not UNSET:
            field_dict["nodeShape"] = node_shape
        if node_color is not UNSET:
            field_dict["nodeColor"] = node_color
        if border_color is not UNSET:
            field_dict["borderColor"] = border_color
        if border_width is not UNSET:
            field_dict["borderWidth"] = border_width
        if scale is not UNSET:
            field_dict["scale"] = scale
        if styles is not UNSET:
            field_dict["styles"] = styles
        if element_group_root is not UNSET:
            field_dict["elementGroupRoot"] = element_group_root
        if indexed_for_search is not UNSET:
            field_dict["indexedForSearch"] = indexed_for_search
        if fields is not UNSET:
            field_dict["fields"] = fields
        if relationships_from is not UNSET:
            field_dict["relationshipsFrom"] = relationships_from
        if relationships_to is not UNSET:
            field_dict["relationshipsTo"] = relationships_to
        if default_regular_icon is not UNSET:
            field_dict["defaultRegularIcon"] = default_regular_icon
        if default_map_icon is not UNSET:
            field_dict["defaultMapIcon"] = default_map_icon
        if parent_name is not UNSET:
            field_dict["parentName"] = parent_name
        if allow_element_group_root_assignment is not UNSET:
            field_dict["allowElementGroupRootAssignment"] = allow_element_group_root_assignment
        if delete_table_name is not UNSET:
            field_dict["deleteTableName"] = delete_table_name
        if urn_format is not UNSET:
            field_dict["urnFormat"] = urn_format
        if urn_length is not UNSET:
            field_dict["urnLength"] = urn_length
        if urn_start_value is not UNSET:
            field_dict["urnStartValue"] = urn_start_value
        if urn_type is not UNSET:
            field_dict["urnType"] = urn_type
        if require_search_before_create is not UNSET:
            field_dict["requireSearchBeforeCreate"] = require_search_before_create
        if enable_cas_distributed_data_load is not UNSET:
            field_dict["enableCasDistributedDataLoad"] = enable_cas_distributed_data_load
        if attachments_indexed_for_search is not UNSET:
            field_dict["attachmentsIndexedForSearch"] = attachments_indexed_for_search
        if reindex_required is not UNSET:
            field_dict["reindexRequired"] = reindex_required
        if mobile_offline_enabled is not UNSET:
            field_dict["mobileOfflineEnabled"] = mobile_offline_enabled
        if publish_code is not UNSET:
            field_dict["publishCode"] = publish_code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.description_localized import DescriptionLocalized  # noqa: PLC0415
        from ..models.entity_style import EntityStyle  # noqa: PLC0415
        from ..models.entity_type_field import EntityTypeField  # noqa: PLC0415
        from ..models.icon import Icon  # noqa: PLC0415
        from ..models.label_localized import LabelLocalized  # noqa: PLC0415
        from ..models.relationship_type import RelationshipType  # noqa: PLC0415
        from ..models.sortable_name_reference import SortableNameReference  # noqa: PLC0415

        d = dict(src_dict)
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

        name = d.pop("name", UNSET)

        data_store_name = d.pop("dataStoreName", UNSET)

        table_name = d.pop("tableName", UNSET)

        system_reserved = d.pop("systemReserved", UNSET)

        history_enabled = d.pop("historyEnabled", UNSET)

        version = d.pop("version", UNSET)

        valid_from_field_name = d.pop("validFromFieldName", UNSET)

        valid_to_field_name = d.pop("validToFieldName", UNSET)

        last_updated_at_time_field_name = d.pop("lastUpdatedAtTimeFieldName", UNSET)

        created_at_time_field_name = d.pop("createdAtTimeFieldName", UNSET)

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

        data_store_assigned_time_zone = d.pop("dataStoreAssignedTimeZone", UNSET)

        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: EntityTypeType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_entity_type_type(_type_)

        marker_color = d.pop("markerColor", UNSET)

        _node_shape = d.pop("nodeShape", UNSET)
        if _node_shape is None:
            _node_shape = null_as_unset(cls.__name__, "nodeShape")
        node_shape: EntityTypeNodeShape | Unset
        if isinstance(_node_shape, Unset):
            node_shape = UNSET
        else:
            node_shape = check_entity_type_node_shape(_node_shape)

        node_color = d.pop("nodeColor", UNSET)

        border_color = d.pop("borderColor", UNSET)

        border_width = d.pop("borderWidth", UNSET)

        scale = d.pop("scale", UNSET)

        _styles = d.pop("styles", UNSET)
        if _styles is None:
            _styles = null_as_unset(cls.__name__, "styles")
        styles: list[EntityStyle] | Unset = UNSET
        if _styles is not UNSET:
            styles = []
            for styles_item_data in _styles:
                styles_item = EntityStyle.from_dict(styles_item_data)

                styles.append(styles_item)

        element_group_root = d.pop("elementGroupRoot", UNSET)

        indexed_for_search = d.pop("indexedForSearch", UNSET)

        _fields = d.pop("fields", UNSET)
        if _fields is None:
            _fields = null_as_unset(cls.__name__, "fields")
        fields: list[EntityTypeField] | Unset = UNSET
        if _fields is not UNSET:
            fields = []
            for fields_item_data in _fields:
                fields_item = EntityTypeField.from_dict(fields_item_data)

                fields.append(fields_item)

        _relationships_from = d.pop("relationshipsFrom", UNSET)
        if _relationships_from is None:
            _relationships_from = null_as_unset(cls.__name__, "relationshipsFrom")
        relationships_from: list[RelationshipType] | Unset = UNSET
        if _relationships_from is not UNSET:
            relationships_from = []
            for relationships_from_item_data in _relationships_from:
                relationships_from_item = RelationshipType.from_dict(relationships_from_item_data)

                relationships_from.append(relationships_from_item)

        _relationships_to = d.pop("relationshipsTo", UNSET)
        if _relationships_to is None:
            _relationships_to = null_as_unset(cls.__name__, "relationshipsTo")
        relationships_to: list[RelationshipType] | Unset = UNSET
        if _relationships_to is not UNSET:
            relationships_to = []
            for relationships_to_item_data in _relationships_to:
                relationships_to_item = RelationshipType.from_dict(relationships_to_item_data)

                relationships_to.append(relationships_to_item)

        _default_regular_icon = d.pop("defaultRegularIcon", UNSET)
        if _default_regular_icon is None:
            _default_regular_icon = null_as_unset(cls.__name__, "defaultRegularIcon")
        default_regular_icon: Icon | Unset
        if isinstance(_default_regular_icon, Unset):
            default_regular_icon = UNSET
        else:
            default_regular_icon = Icon.from_dict(_default_regular_icon)

        _default_map_icon = d.pop("defaultMapIcon", UNSET)
        if _default_map_icon is None:
            _default_map_icon = null_as_unset(cls.__name__, "defaultMapIcon")
        default_map_icon: Icon | Unset
        if isinstance(_default_map_icon, Unset):
            default_map_icon = UNSET
        else:
            default_map_icon = Icon.from_dict(_default_map_icon)

        parent_name = d.pop("parentName", UNSET)

        allow_element_group_root_assignment = d.pop("allowElementGroupRootAssignment", UNSET)

        delete_table_name = d.pop("deleteTableName", UNSET)

        urn_format = d.pop("urnFormat", UNSET)

        urn_length = d.pop("urnLength", UNSET)

        urn_start_value = d.pop("urnStartValue", UNSET)

        _urn_type = d.pop("urnType", UNSET)
        if _urn_type is None:
            _urn_type = null_as_unset(cls.__name__, "urnType")
        urn_type: EntityTypeUrnType | Unset
        if isinstance(_urn_type, Unset):
            urn_type = UNSET
        else:
            urn_type = check_entity_type_urn_type(_urn_type)

        require_search_before_create = d.pop("requireSearchBeforeCreate", UNSET)

        enable_cas_distributed_data_load = d.pop("enableCasDistributedDataLoad", UNSET)

        attachments_indexed_for_search = d.pop("attachmentsIndexedForSearch", UNSET)

        reindex_required = d.pop("reindexRequired", UNSET)

        mobile_offline_enabled = d.pop("mobileOfflineEnabled", UNSET)

        _publish_code = d.pop("publishCode", UNSET)
        if _publish_code is None:
            _publish_code = null_as_unset(cls.__name__, "publishCode")
        publish_code: EntityTypePublishCode | Unset
        if isinstance(_publish_code, Unset):
            publish_code = UNSET
        else:
            publish_code = check_entity_type_publish_code(_publish_code)

        entity_type = cls(
            id=id,
            created_by=created_by,
            created_at=created_at,
            last_updated_by=last_updated_by,
            last_updated_at=last_updated_at,
            label=label,
            description=description,
            localized_labels=localized_labels,
            localized_descriptions=localized_descriptions,
            name=name,
            data_store_name=data_store_name,
            table_name=table_name,
            system_reserved=system_reserved,
            history_enabled=history_enabled,
            version=version,
            valid_from_field_name=valid_from_field_name,
            valid_to_field_name=valid_to_field_name,
            last_updated_at_time_field_name=last_updated_at_time_field_name,
            created_at_time_field_name=created_at_time_field_name,
            display_text_fields=display_text_fields,
            data_store_assigned_time_zone=data_store_assigned_time_zone,
            type_=type_,
            marker_color=marker_color,
            node_shape=node_shape,
            node_color=node_color,
            border_color=border_color,
            border_width=border_width,
            scale=scale,
            styles=styles,
            element_group_root=element_group_root,
            indexed_for_search=indexed_for_search,
            fields=fields,
            relationships_from=relationships_from,
            relationships_to=relationships_to,
            default_regular_icon=default_regular_icon,
            default_map_icon=default_map_icon,
            parent_name=parent_name,
            allow_element_group_root_assignment=allow_element_group_root_assignment,
            delete_table_name=delete_table_name,
            urn_format=urn_format,
            urn_length=urn_length,
            urn_start_value=urn_start_value,
            urn_type=urn_type,
            require_search_before_create=require_search_before_create,
            enable_cas_distributed_data_load=enable_cas_distributed_data_load,
            attachments_indexed_for_search=attachments_indexed_for_search,
            reindex_required=reindex_required,
            mobile_offline_enabled=mobile_offline_enabled,
            publish_code=publish_code,
        )

        entity_type.additional_properties = d
        return entity_type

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

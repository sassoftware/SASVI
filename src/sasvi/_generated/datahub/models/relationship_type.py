# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.relationship_type_cardinality import (
    RelationshipTypeCardinality,
    check_relationship_type_cardinality,
)
from ..models.relationship_type_dash_type import (
    RelationshipTypeDashType,
    check_relationship_type_dash_type,
)
from ..models.relationship_type_type import RelationshipTypeType, check_relationship_type_type
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.description_localized import DescriptionLocalized
    from ..models.entity_type_expression import EntityTypeExpression
    from ..models.label_localized import LabelLocalized
    from ..models.relationship_style import RelationshipStyle
    from ..models.relationship_type_field import RelationshipTypeField
    from ..models.sort_criteria import SortCriteria
    from ..models.sortable_name_reference import SortableNameReference


T = TypeVar("T", bound="RelationshipType")


@_attrs_define
class RelationshipType:
    """The definition of a connection that can be established between two entities.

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
        reverse_name (str | Unset): The name of the relationship from the opposite perspective.
        reverse_label (str | Unset): The label for the relationship from the opposite perspective.
        from_object_name (str | Unset): The name of the side of the relationship that is pointed away from another
            entity.
        from_object_label (str | Unset): The label for the side of the relationship that is pointed away from another
            entity.
        to_object_name (str | Unset): The name of the side of the relationship that is pointed toward another entity.
        to_object_label (str | Unset): The label for the side of the relationship that is pointed toward another entity.
        required (bool | Unset): Indicates whether the relationship is required.
        cardinality (RelationshipTypeCardinality | Unset): The cardinality for the relationship. The possible values
            are: "ONE_TO_ONE", "ONE_TO_MANY", "MANY_TO_ONE", "MANY_TO_MANY"
        sort_criteria (SortCriteria | Unset): The criteria that specify how to sort a collection.
        type_ (RelationshipTypeType | Unset): The type of relationship. DIRECT_CHILD relationships are parent-child
            relationships. LINK relationships are general relationships between one type and another.
        symmetric (bool | Unset): Indicates whether the relationship is symmetric.
        managed (bool | Unset): Indicates whether the relationship is managed.
        to_object_type_field_name (str | Unset): Used only for heterogeneous relationships with no bridge table. The
            value indicates a field in the "from" entity type. If a document of the "from" entity type has a value for this
            field, it will contain the entity type name of a document of the "to" entity type to which it is linked under
            this relationship type. This field in the "from" entity type must not be masked.
        to_object_type_names (list[str] | Unset): The names of the entity types on the "to" side of the relationship.
        join_key_field_name (str | Unset): Used only for heterogeneous relationships with no bridge table. The value
            indicates a field in "from" entity type. If a document of the "from" entity type has a value for this field, it
            will contain the entity ID of a document of the "to" entity type to which it is linked under this relationship
            type. This field in the "from" entity type must not be masked.
        join_conditions (list[EntityTypeExpression] | Unset): The list of expressions that are used to perform the join.
            Join conditions must not reference masked fields.
        fields (list[RelationshipTypeField] | Unset): The list of fields that are part of the relationship.
        localized_reverse_labels (list[LabelLocalized] | Unset):
        delete_table_name (str | Unset): The name of the table that is used for tracking deleted records.
        use_custom_index (bool | Unset): Indicates whether the relationship should use a custom index.
        color (str | Unset): The color of links displayed in network view for this relationship type.
        width (float | Unset): The width of links displayed in network view for this relationship type.
        dash_type (RelationshipTypeDashType | Unset): The type of line displayed when viewing a relationship link.
        styles (list[RelationshipStyle] | Unset): Additional styling that is conditional.
        reindex_required (bool | Unset): Indicates whether reindexing is required. After a relationship type is updated,
            this value is true if the relationship needs to be reindexed.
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
    reverse_name: str | Unset = UNSET
    reverse_label: str | Unset = UNSET
    from_object_name: str | Unset = UNSET
    from_object_label: str | Unset = UNSET
    to_object_name: str | Unset = UNSET
    to_object_label: str | Unset = UNSET
    required: bool | Unset = UNSET
    cardinality: RelationshipTypeCardinality | Unset = UNSET
    sort_criteria: SortCriteria | Unset = UNSET
    type_: RelationshipTypeType | Unset = UNSET
    symmetric: bool | Unset = UNSET
    managed: bool | Unset = UNSET
    to_object_type_field_name: str | Unset = UNSET
    to_object_type_names: list[str] | Unset = UNSET
    join_key_field_name: str | Unset = UNSET
    join_conditions: list[EntityTypeExpression] | Unset = UNSET
    fields: list[RelationshipTypeField] | Unset = UNSET
    localized_reverse_labels: list[LabelLocalized] | Unset = UNSET
    delete_table_name: str | Unset = UNSET
    use_custom_index: bool | Unset = UNSET
    color: str | Unset = UNSET
    width: float | Unset = UNSET
    dash_type: RelationshipTypeDashType | Unset = UNSET
    styles: list[RelationshipStyle] | Unset = UNSET
    reindex_required: bool | Unset = UNSET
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

        reverse_name = self.reverse_name

        reverse_label = self.reverse_label

        from_object_name = self.from_object_name

        from_object_label = self.from_object_label

        to_object_name = self.to_object_name

        to_object_label = self.to_object_label

        required = self.required

        cardinality: str | Unset = UNSET
        if not isinstance(self.cardinality, Unset):
            cardinality = self.cardinality

        sort_criteria: dict[str, Any] | Unset = UNSET
        if not isinstance(self.sort_criteria, Unset):
            sort_criteria = self.sort_criteria.to_dict()

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        symmetric = self.symmetric

        managed = self.managed

        to_object_type_field_name = self.to_object_type_field_name

        to_object_type_names: list[str] | Unset = UNSET
        if not isinstance(self.to_object_type_names, Unset):
            to_object_type_names = self.to_object_type_names

        join_key_field_name = self.join_key_field_name

        join_conditions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.join_conditions, Unset):
            join_conditions = []
            for join_conditions_item_data in self.join_conditions:
                join_conditions_item = join_conditions_item_data.to_dict()
                join_conditions.append(join_conditions_item)

        fields: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = []
            for fields_item_data in self.fields:
                fields_item = fields_item_data.to_dict()
                fields.append(fields_item)

        localized_reverse_labels: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.localized_reverse_labels, Unset):
            localized_reverse_labels = []
            for localized_reverse_labels_item_data in self.localized_reverse_labels:
                localized_reverse_labels_item = localized_reverse_labels_item_data.to_dict()
                localized_reverse_labels.append(localized_reverse_labels_item)

        delete_table_name = self.delete_table_name

        use_custom_index = self.use_custom_index

        color = self.color

        width = self.width

        dash_type: str | Unset = UNSET
        if not isinstance(self.dash_type, Unset):
            dash_type = self.dash_type

        styles: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.styles, Unset):
            styles = []
            for styles_item_data in self.styles:
                styles_item = styles_item_data.to_dict()
                styles.append(styles_item)

        reindex_required = self.reindex_required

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
        if reverse_name is not UNSET:
            field_dict["reverseName"] = reverse_name
        if reverse_label is not UNSET:
            field_dict["reverseLabel"] = reverse_label
        if from_object_name is not UNSET:
            field_dict["fromObjectName"] = from_object_name
        if from_object_label is not UNSET:
            field_dict["fromObjectLabel"] = from_object_label
        if to_object_name is not UNSET:
            field_dict["toObjectName"] = to_object_name
        if to_object_label is not UNSET:
            field_dict["toObjectLabel"] = to_object_label
        if required is not UNSET:
            field_dict["required"] = required
        if cardinality is not UNSET:
            field_dict["cardinality"] = cardinality
        if sort_criteria is not UNSET:
            field_dict["sortCriteria"] = sort_criteria
        if type_ is not UNSET:
            field_dict["type"] = type_
        if symmetric is not UNSET:
            field_dict["symmetric"] = symmetric
        if managed is not UNSET:
            field_dict["managed"] = managed
        if to_object_type_field_name is not UNSET:
            field_dict["toObjectTypeFieldName"] = to_object_type_field_name
        if to_object_type_names is not UNSET:
            field_dict["toObjectTypeNames"] = to_object_type_names
        if join_key_field_name is not UNSET:
            field_dict["joinKeyFieldName"] = join_key_field_name
        if join_conditions is not UNSET:
            field_dict["joinConditions"] = join_conditions
        if fields is not UNSET:
            field_dict["fields"] = fields
        if localized_reverse_labels is not UNSET:
            field_dict["localizedReverseLabels"] = localized_reverse_labels
        if delete_table_name is not UNSET:
            field_dict["deleteTableName"] = delete_table_name
        if use_custom_index is not UNSET:
            field_dict["useCustomIndex"] = use_custom_index
        if color is not UNSET:
            field_dict["color"] = color
        if width is not UNSET:
            field_dict["width"] = width
        if dash_type is not UNSET:
            field_dict["dashType"] = dash_type
        if styles is not UNSET:
            field_dict["styles"] = styles
        if reindex_required is not UNSET:
            field_dict["reindexRequired"] = reindex_required

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.description_localized import DescriptionLocalized  # noqa: PLC0415
        from ..models.entity_type_expression import EntityTypeExpression  # noqa: PLC0415
        from ..models.label_localized import LabelLocalized  # noqa: PLC0415
        from ..models.relationship_style import RelationshipStyle  # noqa: PLC0415
        from ..models.relationship_type_field import RelationshipTypeField  # noqa: PLC0415
        from ..models.sort_criteria import SortCriteria  # noqa: PLC0415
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

        reverse_name = d.pop("reverseName", UNSET)

        reverse_label = d.pop("reverseLabel", UNSET)

        from_object_name = d.pop("fromObjectName", UNSET)

        from_object_label = d.pop("fromObjectLabel", UNSET)

        to_object_name = d.pop("toObjectName", UNSET)

        to_object_label = d.pop("toObjectLabel", UNSET)

        required = d.pop("required", UNSET)

        _cardinality = d.pop("cardinality", UNSET)
        if _cardinality is None:
            _cardinality = null_as_unset(cls.__name__, "cardinality")
        cardinality: RelationshipTypeCardinality | Unset
        if isinstance(_cardinality, Unset):
            cardinality = UNSET
        else:
            cardinality = check_relationship_type_cardinality(_cardinality)

        _sort_criteria = d.pop("sortCriteria", UNSET)
        if _sort_criteria is None:
            _sort_criteria = null_as_unset(cls.__name__, "sortCriteria")
        sort_criteria: SortCriteria | Unset
        if isinstance(_sort_criteria, Unset):
            sort_criteria = UNSET
        else:
            sort_criteria = SortCriteria.from_dict(_sort_criteria)

        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: RelationshipTypeType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_relationship_type_type(_type_)

        symmetric = d.pop("symmetric", UNSET)

        managed = d.pop("managed", UNSET)

        to_object_type_field_name = d.pop("toObjectTypeFieldName", UNSET)

        to_object_type_names = cast(list[str], d.pop("toObjectTypeNames", UNSET))

        join_key_field_name = d.pop("joinKeyFieldName", UNSET)

        _join_conditions = d.pop("joinConditions", UNSET)
        if _join_conditions is None:
            _join_conditions = null_as_unset(cls.__name__, "joinConditions")
        join_conditions: list[EntityTypeExpression] | Unset = UNSET
        if _join_conditions is not UNSET:
            join_conditions = []
            for join_conditions_item_data in _join_conditions:
                join_conditions_item = EntityTypeExpression.from_dict(join_conditions_item_data)

                join_conditions.append(join_conditions_item)

        _fields = d.pop("fields", UNSET)
        if _fields is None:
            _fields = null_as_unset(cls.__name__, "fields")
        fields: list[RelationshipTypeField] | Unset = UNSET
        if _fields is not UNSET:
            fields = []
            for fields_item_data in _fields:
                fields_item = RelationshipTypeField.from_dict(fields_item_data)

                fields.append(fields_item)

        _localized_reverse_labels = d.pop("localizedReverseLabels", UNSET)
        if _localized_reverse_labels is None:
            _localized_reverse_labels = null_as_unset(cls.__name__, "localizedReverseLabels")
        localized_reverse_labels: list[LabelLocalized] | Unset = UNSET
        if _localized_reverse_labels is not UNSET:
            localized_reverse_labels = []
            for localized_reverse_labels_item_data in _localized_reverse_labels:
                localized_reverse_labels_item = LabelLocalized.from_dict(
                    localized_reverse_labels_item_data
                )

                localized_reverse_labels.append(localized_reverse_labels_item)

        delete_table_name = d.pop("deleteTableName", UNSET)

        use_custom_index = d.pop("useCustomIndex", UNSET)

        color = d.pop("color", UNSET)

        width = d.pop("width", UNSET)

        _dash_type = d.pop("dashType", UNSET)
        if _dash_type is None:
            _dash_type = null_as_unset(cls.__name__, "dashType")
        dash_type: RelationshipTypeDashType | Unset
        if isinstance(_dash_type, Unset):
            dash_type = UNSET
        else:
            dash_type = check_relationship_type_dash_type(_dash_type)

        _styles = d.pop("styles", UNSET)
        if _styles is None:
            _styles = null_as_unset(cls.__name__, "styles")
        styles: list[RelationshipStyle] | Unset = UNSET
        if _styles is not UNSET:
            styles = []
            for styles_item_data in _styles:
                styles_item = RelationshipStyle.from_dict(styles_item_data)

                styles.append(styles_item)

        reindex_required = d.pop("reindexRequired", UNSET)

        relationship_type = cls(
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
            reverse_name=reverse_name,
            reverse_label=reverse_label,
            from_object_name=from_object_name,
            from_object_label=from_object_label,
            to_object_name=to_object_name,
            to_object_label=to_object_label,
            required=required,
            cardinality=cardinality,
            sort_criteria=sort_criteria,
            type_=type_,
            symmetric=symmetric,
            managed=managed,
            to_object_type_field_name=to_object_type_field_name,
            to_object_type_names=to_object_type_names,
            join_key_field_name=join_key_field_name,
            join_conditions=join_conditions,
            fields=fields,
            localized_reverse_labels=localized_reverse_labels,
            delete_table_name=delete_table_name,
            use_custom_index=use_custom_index,
            color=color,
            width=width,
            dash_type=dash_type,
            styles=styles,
            reindex_required=reindex_required,
        )

        relationship_type.additional_properties = d
        return relationship_type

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

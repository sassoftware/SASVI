# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.transaction_type_line_color_function_type import (
    TransactionTypeLineColorFunctionType,
    check_transaction_type_line_color_function_type,
)
from ..models.transaction_type_line_width_function_type import (
    TransactionTypeLineWidthFunctionType,
    check_transaction_type_line_width_function_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.description_localized import DescriptionLocalized
    from ..models.entity_type_expression import EntityTypeExpression
    from ..models.label_localized import LabelLocalized
    from ..models.sortable_name_reference import SortableNameReference
    from ..models.transaction_type_field import TransactionTypeField


T = TypeVar("T", bound="TransactionType")


@_attrs_define
class TransactionType:
    """The metadata that defines a class of transactions. This definition includes a "from" entity type, a "to" entity
    type, a date-time field, as well as on optional list of additional fields. A transaction, which is an instance of a
    transaction type, defines an action that is performed between two entities at a specific point in time.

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
            valid_from_field_name (str | Unset): The field that is used to determine the earliest time this transaction is
                valid. This field cannot be masked.
            valid_to_field_name (str | Unset): The name of the field that contains the validTo date/time value.
            last_updated_at_time_field_name (str | Unset): The name of the field that contains the last updated date/time
                value.
            created_at_time_field_name (str | Unset): The name of the field that contains the creation date/time value.
            display_text_fields (list[SortableNameReference] | Unset): Specifies the fields to be concatenated to form the
                display label. The values of any masked fields will appear in their raw, unmasked form in the display label.
            data_store_assigned_time_zone (str | Unset): The value of the "assignedTimeZone" property in the data store that
                is associated with this metadata object. This property is read-only.
            from_object_name (str | Unset): The entity type on the "from" side of the transaction.
            to_object_name (str | Unset): The entity type on the "to" side of the transaction.
            from_obj_join_condition (EntityTypeExpression | Unset): The abstract parent class for expression types.
                Subclasses include the following expression types: <ul>
                  <li>Arithmetic</li>
                  <li>Boolean</li>
                  <li>Conditional</li>
                  <li>Field Reference</li>
                  <li>Function Call</li>
                  <li>Literal</li>
                  <li>Logical</li>
                  <li>Named Parameter</li>
                  <li>String</li>
                </ul>
            to_obj_join_condition (EntityTypeExpression | Unset): The abstract parent class for expression types. Subclasses
                include the following expression types: <ul>
                  <li>Arithmetic</li>
                  <li>Boolean</li>
                  <li>Conditional</li>
                  <li>Field Reference</li>
                  <li>Function Call</li>
                  <li>Literal</li>
                  <li>Logical</li>
                  <li>Named Parameter</li>
                  <li>String</li>
                </ul>
            from_object_ref_field_name (str | Unset): The name of the field that contains the reference key to the "from"
                entity. This field cannot be masked.
            to_object_ref_field_name (str | Unset): The name of the field that contains the reference key to the "to"
                entity. This field cannot be masked.
            from_object_type_field_name (str | Unset): If the transactions can have different "from" entity types, the name
                of the field that contains the "from" entity type. This field cannot be masked.
            to_object_type_field_name (str | Unset): If the transactions can have different "to" entity types, name of the
                field that contains the "to" entity type. This field cannot be masked.
            line_width_field_name (str | Unset): The field that is used to calculate the line width used when displaying the
                transaction on a network diagram.
            line_width_function_type (TransactionTypeLineWidthFunctionType | Unset): The aggregate function that is used (on
                the field identified in lineWidthFieldName property) to calculate the line width when displaying the transaction
                on a network diagram.
            line_color_field_name (str | Unset): The field that is used to determine line color when displaying the
                transaction on a network diagram.
            line_color_function_type (TransactionTypeLineColorFunctionType | Unset): The aggregate function that is used (on
                field identified in lineColorFieldName property) to determine the line color when displaying the transaction on
                a network diagram.
            fields (list[TransactionTypeField] | Unset): The array that contains the fields that are associated with this
                transaction type.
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
    from_object_name: str | Unset = UNSET
    to_object_name: str | Unset = UNSET
    from_obj_join_condition: EntityTypeExpression | Unset = UNSET
    to_obj_join_condition: EntityTypeExpression | Unset = UNSET
    from_object_ref_field_name: str | Unset = UNSET
    to_object_ref_field_name: str | Unset = UNSET
    from_object_type_field_name: str | Unset = UNSET
    to_object_type_field_name: str | Unset = UNSET
    line_width_field_name: str | Unset = UNSET
    line_width_function_type: TransactionTypeLineWidthFunctionType | Unset = UNSET
    line_color_field_name: str | Unset = UNSET
    line_color_function_type: TransactionTypeLineColorFunctionType | Unset = UNSET
    fields: list[TransactionTypeField] | Unset = UNSET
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

        from_object_name = self.from_object_name

        to_object_name = self.to_object_name

        from_obj_join_condition: dict[str, Any] | Unset = UNSET
        if not isinstance(self.from_obj_join_condition, Unset):
            from_obj_join_condition = self.from_obj_join_condition.to_dict()

        to_obj_join_condition: dict[str, Any] | Unset = UNSET
        if not isinstance(self.to_obj_join_condition, Unset):
            to_obj_join_condition = self.to_obj_join_condition.to_dict()

        from_object_ref_field_name = self.from_object_ref_field_name

        to_object_ref_field_name = self.to_object_ref_field_name

        from_object_type_field_name = self.from_object_type_field_name

        to_object_type_field_name = self.to_object_type_field_name

        line_width_field_name = self.line_width_field_name

        line_width_function_type: str | Unset = UNSET
        if not isinstance(self.line_width_function_type, Unset):
            line_width_function_type = self.line_width_function_type

        line_color_field_name = self.line_color_field_name

        line_color_function_type: str | Unset = UNSET
        if not isinstance(self.line_color_function_type, Unset):
            line_color_function_type = self.line_color_function_type

        fields: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = []
            for fields_item_data in self.fields:
                fields_item = fields_item_data.to_dict()
                fields.append(fields_item)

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
        if from_object_name is not UNSET:
            field_dict["fromObjectName"] = from_object_name
        if to_object_name is not UNSET:
            field_dict["toObjectName"] = to_object_name
        if from_obj_join_condition is not UNSET:
            field_dict["fromObjJoinCondition"] = from_obj_join_condition
        if to_obj_join_condition is not UNSET:
            field_dict["toObjJoinCondition"] = to_obj_join_condition
        if from_object_ref_field_name is not UNSET:
            field_dict["fromObjectRefFieldName"] = from_object_ref_field_name
        if to_object_ref_field_name is not UNSET:
            field_dict["toObjectRefFieldName"] = to_object_ref_field_name
        if from_object_type_field_name is not UNSET:
            field_dict["fromObjectTypeFieldName"] = from_object_type_field_name
        if to_object_type_field_name is not UNSET:
            field_dict["toObjectTypeFieldName"] = to_object_type_field_name
        if line_width_field_name is not UNSET:
            field_dict["lineWidthFieldName"] = line_width_field_name
        if line_width_function_type is not UNSET:
            field_dict["lineWidthFunctionType"] = line_width_function_type
        if line_color_field_name is not UNSET:
            field_dict["lineColorFieldName"] = line_color_field_name
        if line_color_function_type is not UNSET:
            field_dict["lineColorFunctionType"] = line_color_function_type
        if fields is not UNSET:
            field_dict["fields"] = fields

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.description_localized import DescriptionLocalized  # noqa: PLC0415
        from ..models.entity_type_expression import EntityTypeExpression  # noqa: PLC0415
        from ..models.label_localized import LabelLocalized  # noqa: PLC0415
        from ..models.sortable_name_reference import SortableNameReference  # noqa: PLC0415
        from ..models.transaction_type_field import TransactionTypeField  # noqa: PLC0415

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

        from_object_name = d.pop("fromObjectName", UNSET)

        to_object_name = d.pop("toObjectName", UNSET)

        _from_obj_join_condition = d.pop("fromObjJoinCondition", UNSET)
        if _from_obj_join_condition is None:
            _from_obj_join_condition = null_as_unset(cls.__name__, "fromObjJoinCondition")
        from_obj_join_condition: EntityTypeExpression | Unset
        if isinstance(_from_obj_join_condition, Unset):
            from_obj_join_condition = UNSET
        else:
            from_obj_join_condition = EntityTypeExpression.from_dict(_from_obj_join_condition)

        _to_obj_join_condition = d.pop("toObjJoinCondition", UNSET)
        if _to_obj_join_condition is None:
            _to_obj_join_condition = null_as_unset(cls.__name__, "toObjJoinCondition")
        to_obj_join_condition: EntityTypeExpression | Unset
        if isinstance(_to_obj_join_condition, Unset):
            to_obj_join_condition = UNSET
        else:
            to_obj_join_condition = EntityTypeExpression.from_dict(_to_obj_join_condition)

        from_object_ref_field_name = d.pop("fromObjectRefFieldName", UNSET)

        to_object_ref_field_name = d.pop("toObjectRefFieldName", UNSET)

        from_object_type_field_name = d.pop("fromObjectTypeFieldName", UNSET)

        to_object_type_field_name = d.pop("toObjectTypeFieldName", UNSET)

        line_width_field_name = d.pop("lineWidthFieldName", UNSET)

        _line_width_function_type = d.pop("lineWidthFunctionType", UNSET)
        if _line_width_function_type is None:
            _line_width_function_type = null_as_unset(cls.__name__, "lineWidthFunctionType")
        line_width_function_type: TransactionTypeLineWidthFunctionType | Unset
        if isinstance(_line_width_function_type, Unset):
            line_width_function_type = UNSET
        else:
            line_width_function_type = check_transaction_type_line_width_function_type(
                _line_width_function_type
            )

        line_color_field_name = d.pop("lineColorFieldName", UNSET)

        _line_color_function_type = d.pop("lineColorFunctionType", UNSET)
        if _line_color_function_type is None:
            _line_color_function_type = null_as_unset(cls.__name__, "lineColorFunctionType")
        line_color_function_type: TransactionTypeLineColorFunctionType | Unset
        if isinstance(_line_color_function_type, Unset):
            line_color_function_type = UNSET
        else:
            line_color_function_type = check_transaction_type_line_color_function_type(
                _line_color_function_type
            )

        _fields = d.pop("fields", UNSET)
        if _fields is None:
            _fields = null_as_unset(cls.__name__, "fields")
        fields: list[TransactionTypeField] | Unset = UNSET
        if _fields is not UNSET:
            fields = []
            for fields_item_data in _fields:
                fields_item = TransactionTypeField.from_dict(fields_item_data)

                fields.append(fields_item)

        transaction_type = cls(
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
            from_object_name=from_object_name,
            to_object_name=to_object_name,
            from_obj_join_condition=from_obj_join_condition,
            to_obj_join_condition=to_obj_join_condition,
            from_object_ref_field_name=from_object_ref_field_name,
            to_object_ref_field_name=to_object_ref_field_name,
            from_object_type_field_name=from_object_type_field_name,
            to_object_type_field_name=to_object_type_field_name,
            line_width_field_name=line_width_field_name,
            line_width_function_type=line_width_function_type,
            line_color_field_name=line_color_field_name,
            line_color_function_type=line_color_function_type,
            fields=fields,
        )

        transaction_type.additional_properties = d
        return transaction_type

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

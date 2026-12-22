# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.data_field_data_type import DataFieldDataType, check_data_field_data_type
from ..models.data_field_logical_data_type import (
    DataFieldLogicalDataType,
    check_data_field_logical_data_type,
)
from ..models.data_field_user_selection_strategy import (
    DataFieldUserSelectionStrategy,
    check_data_field_user_selection_strategy,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.description_localized import DescriptionLocalized
    from ..models.label_localized import LabelLocalized
    from ..models.number_field_properties import NumberFieldProperties
    from ..models.user_group_chooser_selection import UserGroupChooserSelection


T = TypeVar("T", bound="RelationshipTypeField")


@_attrs_define
class RelationshipTypeField:
    """A field within a relationship type.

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
        name (str | Unset): The name of the field.
        column_name (str | Unset): The name of the database column that is associated with this field.
        data_type (DataFieldDataType | Unset): The type of the database column that is associated with this field. Note:
            The "json" data type is only partially supported for internal use with Postgres.
        length (int | Unset): The size of the data type. This value is used primarily for managing the length of string
            fields.
        precision (int | Unset): The number of significant digits for a numeric type. The maximum value for precision is
            database dependent. For example, it is 38 for Oracle.
        scale (int | Unset): The number of decimal digits for a numeric type. Integers have a scale of zero. A negative
            scale value can be used to control the maximum number of digits to the left of the decimal point.
        required (bool | Unset): Indicates whether the field value must be provided.
        primary_key_field (bool | Unset): Indicates whether the field value is used as part of primary key. Primary key
            fields cannot be masked.
        unique (bool | Unset): Indicates whether duplicate values are allowed for the field.
        auto_generated (bool | Unset): Indicates whether the values for this field are automatically generated.
        system_reserved (bool | Unset): Indicates whether modifications are allowed for this field type. Some fields are
            created for internal use only. System reserved fields cannot be masked.
        display_index (int | Unset): The order in which fields occur within the database. This index is one-based.
        version (int | Unset): The internal Data Hub version for this field.
        constraining_list_name (str | Unset): The name of a Reference List that determines the list of valid values for
            this field.
        user_selection_strategy (DataFieldUserSelectionStrategy | Unset): Indicates the types of values that are allowed
            in this field.
        allow_multiple_selections (bool | Unset): Indicates whether multiple selections are allowed.
        primary_key_seq_no (int | Unset): The position this field occupies in a primary key. This index is one-based.
        read_only (bool | Unset): Indicates whether modifications are allowed for this field type.
        indexed_for_search (bool | Unset): Indicates whether this field should be added to the search index.
        encrypted_for_search (bool | Unset): Indicates whether values for this field are encrypted in the search index.

            Set this property to true only when:
            - indexedForSearch is also set to true.
            - The field's data type is STRING, SMALLINT, INTEGER, LONG, FLOAT, DOUBLE, or NUMERIC.

            A field cannot be encrypted for search if it:
            - Is a primary key field.
            - Is system reserved.
            - Is a reference data field or is used for user-group selection.
            - Is referenced in displayTextFields.
            - Is referenced in an entity-level security rule condition.
            - Is referenced in a join condition for a Relationship Type or Transaction Type.
        logical_data_type (DataFieldLogicalDataType | Unset): Optional data subtype value for handling user groups and
            reference data.
        masked (bool | Unset): Indicates whether this field should be masked from users and groups that are not
            authorized to reveal the masking. Fields cannot be masked if they are system reserved, if they participate in a
            primary key, or if they are referenced in a Relationship Type or Transaction Type's join configuration.
        authorized_to_reveal_masked (list[UserGroupChooserSelection] | Unset): A list of users or groups that identifies
            who is authorized to reveal the field if it is masked.
        primary_key_user_selected (bool | Unset): Indicates whether the primary key was specified by the user or by the
            database schema.  This value is true if the database table does not define a primary key field or if a specified
            key is different from the underlying schema. Note: In most cases, this value is false because the primary key
            definition exactly matches the underlying database schema.
        client_field_properties (NumberFieldProperties | Unset): A representation of the set of client field properties
            that have been set for the given number field.
        owner_name (str | Unset): The owner of the relationship type
        write_only_at_create (bool | Unset): Flag to indicate that a read-only field can be modified when a link is
            created
        hidden (bool | Unset): Flag to indicate if the field should be visible to end-users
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
    column_name: str | Unset = UNSET
    data_type: DataFieldDataType | Unset = UNSET
    length: int | Unset = UNSET
    precision: int | Unset = UNSET
    scale: int | Unset = UNSET
    required: bool | Unset = UNSET
    primary_key_field: bool | Unset = UNSET
    unique: bool | Unset = UNSET
    auto_generated: bool | Unset = UNSET
    system_reserved: bool | Unset = UNSET
    display_index: int | Unset = UNSET
    version: int | Unset = UNSET
    constraining_list_name: str | Unset = UNSET
    user_selection_strategy: DataFieldUserSelectionStrategy | Unset = UNSET
    allow_multiple_selections: bool | Unset = UNSET
    primary_key_seq_no: int | Unset = UNSET
    read_only: bool | Unset = UNSET
    indexed_for_search: bool | Unset = UNSET
    encrypted_for_search: bool | Unset = UNSET
    logical_data_type: DataFieldLogicalDataType | Unset = UNSET
    masked: bool | Unset = UNSET
    authorized_to_reveal_masked: list[UserGroupChooserSelection] | Unset = UNSET
    primary_key_user_selected: bool | Unset = UNSET
    client_field_properties: NumberFieldProperties | Unset = UNSET
    owner_name: str | Unset = UNSET
    write_only_at_create: bool | Unset = UNSET
    hidden: bool | Unset = UNSET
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

        column_name = self.column_name

        data_type: str | Unset = UNSET
        if not isinstance(self.data_type, Unset):
            data_type = self.data_type

        length = self.length

        precision = self.precision

        scale = self.scale

        required = self.required

        primary_key_field = self.primary_key_field

        unique = self.unique

        auto_generated = self.auto_generated

        system_reserved = self.system_reserved

        display_index = self.display_index

        version = self.version

        constraining_list_name = self.constraining_list_name

        user_selection_strategy: str | Unset = UNSET
        if not isinstance(self.user_selection_strategy, Unset):
            user_selection_strategy = self.user_selection_strategy

        allow_multiple_selections = self.allow_multiple_selections

        primary_key_seq_no = self.primary_key_seq_no

        read_only = self.read_only

        indexed_for_search = self.indexed_for_search

        encrypted_for_search = self.encrypted_for_search

        logical_data_type: str | Unset = UNSET
        if not isinstance(self.logical_data_type, Unset):
            logical_data_type = self.logical_data_type

        masked = self.masked

        authorized_to_reveal_masked: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.authorized_to_reveal_masked, Unset):
            authorized_to_reveal_masked = []
            for authorized_to_reveal_masked_item_data in self.authorized_to_reveal_masked:
                authorized_to_reveal_masked_item = authorized_to_reveal_masked_item_data.to_dict()
                authorized_to_reveal_masked.append(authorized_to_reveal_masked_item)

        primary_key_user_selected = self.primary_key_user_selected

        client_field_properties: dict[str, Any] | Unset = UNSET
        if not isinstance(self.client_field_properties, Unset):
            client_field_properties = self.client_field_properties.to_dict()

        owner_name = self.owner_name

        write_only_at_create = self.write_only_at_create

        hidden = self.hidden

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
        if column_name is not UNSET:
            field_dict["columnName"] = column_name
        if data_type is not UNSET:
            field_dict["dataType"] = data_type
        if length is not UNSET:
            field_dict["length"] = length
        if precision is not UNSET:
            field_dict["precision"] = precision
        if scale is not UNSET:
            field_dict["scale"] = scale
        if required is not UNSET:
            field_dict["required"] = required
        if primary_key_field is not UNSET:
            field_dict["primaryKeyField"] = primary_key_field
        if unique is not UNSET:
            field_dict["unique"] = unique
        if auto_generated is not UNSET:
            field_dict["autoGenerated"] = auto_generated
        if system_reserved is not UNSET:
            field_dict["systemReserved"] = system_reserved
        if display_index is not UNSET:
            field_dict["displayIndex"] = display_index
        if version is not UNSET:
            field_dict["version"] = version
        if constraining_list_name is not UNSET:
            field_dict["constrainingListName"] = constraining_list_name
        if user_selection_strategy is not UNSET:
            field_dict["userSelectionStrategy"] = user_selection_strategy
        if allow_multiple_selections is not UNSET:
            field_dict["allowMultipleSelections"] = allow_multiple_selections
        if primary_key_seq_no is not UNSET:
            field_dict["primaryKeySeqNo"] = primary_key_seq_no
        if read_only is not UNSET:
            field_dict["readOnly"] = read_only
        if indexed_for_search is not UNSET:
            field_dict["indexedForSearch"] = indexed_for_search
        if encrypted_for_search is not UNSET:
            field_dict["encryptedForSearch"] = encrypted_for_search
        if logical_data_type is not UNSET:
            field_dict["logicalDataType"] = logical_data_type
        if masked is not UNSET:
            field_dict["masked"] = masked
        if authorized_to_reveal_masked is not UNSET:
            field_dict["authorizedToRevealMasked"] = authorized_to_reveal_masked
        if primary_key_user_selected is not UNSET:
            field_dict["primaryKeyUserSelected"] = primary_key_user_selected
        if client_field_properties is not UNSET:
            field_dict["clientFieldProperties"] = client_field_properties
        if owner_name is not UNSET:
            field_dict["ownerName"] = owner_name
        if write_only_at_create is not UNSET:
            field_dict["writeOnlyAtCreate"] = write_only_at_create
        if hidden is not UNSET:
            field_dict["hidden"] = hidden

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.description_localized import DescriptionLocalized  # noqa: PLC0415
        from ..models.label_localized import LabelLocalized  # noqa: PLC0415
        from ..models.number_field_properties import NumberFieldProperties  # noqa: PLC0415
        from ..models.user_group_chooser_selection import UserGroupChooserSelection  # noqa: PLC0415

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

        column_name = d.pop("columnName", UNSET)

        _data_type = d.pop("dataType", UNSET)
        if _data_type is None:
            _data_type = null_as_unset(cls.__name__, "dataType")
        data_type: DataFieldDataType | Unset
        if isinstance(_data_type, Unset):
            data_type = UNSET
        else:
            data_type = check_data_field_data_type(_data_type)

        length = d.pop("length", UNSET)

        precision = d.pop("precision", UNSET)

        scale = d.pop("scale", UNSET)

        required = d.pop("required", UNSET)

        primary_key_field = d.pop("primaryKeyField", UNSET)

        unique = d.pop("unique", UNSET)

        auto_generated = d.pop("autoGenerated", UNSET)

        system_reserved = d.pop("systemReserved", UNSET)

        display_index = d.pop("displayIndex", UNSET)

        version = d.pop("version", UNSET)

        constraining_list_name = d.pop("constrainingListName", UNSET)

        _user_selection_strategy = d.pop("userSelectionStrategy", UNSET)
        if _user_selection_strategy is None:
            _user_selection_strategy = null_as_unset(cls.__name__, "userSelectionStrategy")
        user_selection_strategy: DataFieldUserSelectionStrategy | Unset
        if isinstance(_user_selection_strategy, Unset):
            user_selection_strategy = UNSET
        else:
            user_selection_strategy = check_data_field_user_selection_strategy(
                _user_selection_strategy
            )

        allow_multiple_selections = d.pop("allowMultipleSelections", UNSET)

        primary_key_seq_no = d.pop("primaryKeySeqNo", UNSET)

        read_only = d.pop("readOnly", UNSET)

        indexed_for_search = d.pop("indexedForSearch", UNSET)

        encrypted_for_search = d.pop("encryptedForSearch", UNSET)

        _logical_data_type = d.pop("logicalDataType", UNSET)
        if _logical_data_type is None:
            _logical_data_type = null_as_unset(cls.__name__, "logicalDataType")
        logical_data_type: DataFieldLogicalDataType | Unset
        if isinstance(_logical_data_type, Unset):
            logical_data_type = UNSET
        else:
            logical_data_type = check_data_field_logical_data_type(_logical_data_type)

        masked = d.pop("masked", UNSET)

        _authorized_to_reveal_masked = d.pop("authorizedToRevealMasked", UNSET)
        if _authorized_to_reveal_masked is None:
            _authorized_to_reveal_masked = null_as_unset(cls.__name__, "authorizedToRevealMasked")
        authorized_to_reveal_masked: list[UserGroupChooserSelection] | Unset = UNSET
        if _authorized_to_reveal_masked is not UNSET:
            authorized_to_reveal_masked = []
            for authorized_to_reveal_masked_item_data in _authorized_to_reveal_masked:
                authorized_to_reveal_masked_item = UserGroupChooserSelection.from_dict(
                    authorized_to_reveal_masked_item_data
                )

                authorized_to_reveal_masked.append(authorized_to_reveal_masked_item)

        primary_key_user_selected = d.pop("primaryKeyUserSelected", UNSET)

        _client_field_properties = d.pop("clientFieldProperties", UNSET)
        if _client_field_properties is None:
            _client_field_properties = null_as_unset(cls.__name__, "clientFieldProperties")
        client_field_properties: NumberFieldProperties | Unset
        if isinstance(_client_field_properties, Unset):
            client_field_properties = UNSET
        else:
            client_field_properties = NumberFieldProperties.from_dict(_client_field_properties)

        owner_name = d.pop("ownerName", UNSET)

        write_only_at_create = d.pop("writeOnlyAtCreate", UNSET)

        hidden = d.pop("hidden", UNSET)

        relationship_type_field = cls(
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
            column_name=column_name,
            data_type=data_type,
            length=length,
            precision=precision,
            scale=scale,
            required=required,
            primary_key_field=primary_key_field,
            unique=unique,
            auto_generated=auto_generated,
            system_reserved=system_reserved,
            display_index=display_index,
            version=version,
            constraining_list_name=constraining_list_name,
            user_selection_strategy=user_selection_strategy,
            allow_multiple_selections=allow_multiple_selections,
            primary_key_seq_no=primary_key_seq_no,
            read_only=read_only,
            indexed_for_search=indexed_for_search,
            encrypted_for_search=encrypted_for_search,
            logical_data_type=logical_data_type,
            masked=masked,
            authorized_to_reveal_masked=authorized_to_reveal_masked,
            primary_key_user_selected=primary_key_user_selected,
            client_field_properties=client_field_properties,
            owner_name=owner_name,
            write_only_at_create=write_only_at_create,
            hidden=hidden,
        )

        relationship_type_field.additional_properties = d
        return relationship_type_field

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

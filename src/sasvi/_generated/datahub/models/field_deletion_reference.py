# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.field_deletion_reference_owner_type_0 import FieldDeletionReferenceOwnerType0
    from ..models.field_deletion_reference_parameters import FieldDeletionReferenceParameters


T = TypeVar("T", bound="FieldDeletionReference")


@_attrs_define
class FieldDeletionReference:
    """A semantic metadata dependency, independent of UI navigation and localization resource keys.
    A type describes the referenced setting, not the type of field being deleted. For example,
    TRANSACTION_FROM_JOIN is used whether the join references an entity field or a transaction field.
    Internal and external owners share types because the metadata dependency has the same meaning.
    Entity and child-entity settings also share types; owner.type distinguishes the two.
    Owner names and parameter names identify metadata, not translated display labels, except for
    itemLabel and objectManagerLabel, which are configured display values.

    Named parameters by type:

    | Type | Parameters |
    | --- | --- |
    | ENTITY_AUTHORIZATION | groupId, conditionName |
    | ENTITY_CONDITION, RELATIONSHIP_CONDITION | ownerName, conditionName |
    | ENTITY_PAGE_CONTEXT | ownerName, event |
    | ENTITY_TOOLBAR_ACTION | ownerName, actionName |
    | ENTITY_FILTER_FACET | fieldPath (child fields use childName.fieldName) |
    | ENTITY_CONDITIONAL_VIEW_STYLE | conditionName |
    | ENTITY_DATE_LOCATION | itemLabel, rootName (empty when not configured) |
    | FIELD_AUDIT_ROLE, ENTITY_FIELD_REQUIRED_CONDITION, ENTITY_FIELD_READ_ONLY_CONDITION | fieldName |
    | ENTITY_FIELD_CASCADING_FILTER | fieldName (the field whose cascading reference data is filtered by the deleted
    field) |
    | RELATIONSHIP_JOIN, RELATIONSHIP_LABEL, RELATIONSHIP_NETWORK_VIEW, RELATIONSHIP_SUMMARY_VIEW, RELATIONSHIP_SORT |
    relationshipName (qualified name) |
    | CHILD_ENTITY_PARENT_JOIN | entityName (the child entity name) |
    | TRANSACTION_FROM_JOIN, TRANSACTION_TO_JOIN, TRANSACTION_FROM_REFERENCE, TRANSACTION_TO_REFERENCE,
    TRANSACTION_FROM_TYPE, TRANSACTION_TO_TYPE, TRANSACTION_TIMESTAMP, TRANSACTION_LINE_WIDTH, TRANSACTION_LINE_COLOR |
    transactionName |
    | PAGE_TEMPLATE | templateName |
    | OBJECT_MANAGER_FIELDS, OBJECT_MANAGER_SORT, OBJECT_MANAGER_QUERY | objectManagerId, objectManagerLabel |
    | All other types | No parameters |

    Some references identify a configuration setting, not an independently addressable resource.
    A missing configured value is represented by an empty string, not a fabricated identifier.

        Attributes:
            type_ (str): A stable semantic dependency type. Clients must handle unknown future values.
            parameters (FieldDeletionReferenceParameters): Named, nonlocalized values that identify the referenced metadata
                or setting.
            message (str): A complete localized message for this reference, suitable for display without assembly.
            owner (FieldDeletionReferenceOwnerType0 | None | Unset): The data-object context of the referenced metadata.
                Null for global page templates or
                Object Managers, or when an associated condition owner is outside of the inspected family.
                For entity views configured on a parent, this identifies the parent even when the
                referenced field belongs to a child. Transactions use external storage.
    """

    type_: str
    parameters: FieldDeletionReferenceParameters
    message: str
    owner: FieldDeletionReferenceOwnerType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.field_deletion_reference_owner_type_0 import FieldDeletionReferenceOwnerType0  # noqa: PLC0415

        type_ = self.type_

        parameters = self.parameters.to_dict()

        message = self.message

        owner: dict[str, Any] | None | Unset
        if isinstance(self.owner, Unset):
            owner = UNSET
        elif isinstance(self.owner, FieldDeletionReferenceOwnerType0):
            owner = self.owner.to_dict()
        else:
            owner = self.owner

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "type": type_,
            "parameters": parameters,
            "message": message,
        })
        if owner is not UNSET:
            field_dict["owner"] = owner

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.field_deletion_reference_owner_type_0 import FieldDeletionReferenceOwnerType0  # noqa: PLC0415
        from ..models.field_deletion_reference_parameters import FieldDeletionReferenceParameters  # noqa: PLC0415

        d = dict(src_dict)
        type_ = d.pop("type")

        parameters = FieldDeletionReferenceParameters.from_dict(d.pop("parameters"))

        message = d.pop("message")

        def _parse_owner(data: object) -> FieldDeletionReferenceOwnerType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                owner_type_0 = FieldDeletionReferenceOwnerType0.from_dict(data)

                return owner_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(FieldDeletionReferenceOwnerType0 | None | Unset, data)

        owner = _parse_owner(d.pop("owner", UNSET))

        field_deletion_reference = cls(
            type_=type_,
            parameters=parameters,
            message=message,
            owner=owner,
        )

        field_deletion_reference.additional_properties = d
        return field_deletion_reference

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

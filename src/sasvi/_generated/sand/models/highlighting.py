# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.error_2 import Error2
    from ..models.highlighting_child_entity_highlighting import HighlightingChildEntityHighlighting
    from ..models.highlighting_field_highlighting import HighlightingFieldHighlighting
    from ..models.highlighting_masked_fields import HighlightingMaskedFields
    from ..models.query_type_and import QueryTypeAnd
    from ..models.query_type_compound import QueryTypeCompound
    from ..models.query_type_object import QueryTypeObject
    from ..models.query_type_or import QueryTypeOr
    from ..models.query_type_text import QueryTypeText


T = TypeVar("T", bound="Highlighting")


@_attrs_define
class Highlighting:
    """The response from /highlighting containing highlighting snippets for a single object based on a given query.

    Attributes:
        version (int | Unset): The representation version (1).
        type_ (str | Unset): The object type from the request.
        id (str | Unset): The identifier of the object from the request.
        query (QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset): The different
            query types that can be used to search for objects. See specific query definitions for more details.
        include_field_highlighting (bool | Unset): Whether to include highlighting snippets for the top-level fields.
        default_child_entity_limit (int | Unset): The default limit for child object types from the request.
        field_highlighting (HighlightingFieldHighlighting | Unset): The highlighting snippets for the top-level fields
            keyed by field name.
        child_entity_highlighting (HighlightingChildEntityHighlighting | Unset): The highlighting snippets for child
            objects grouped by child object type name.
        masked_fields (HighlightingMaskedFields | Unset): The masked field configuration for the top-level fields keyed
            by field name.
        errors (list[Error2] | Unset): Any errors relating to the search.
    """

    version: int | Unset = UNSET
    type_: str | Unset = UNSET
    id: str | Unset = UNSET
    query: (
        QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset
    ) = UNSET
    include_field_highlighting: bool | Unset = UNSET
    default_child_entity_limit: int | Unset = UNSET
    field_highlighting: HighlightingFieldHighlighting | Unset = UNSET
    child_entity_highlighting: HighlightingChildEntityHighlighting | Unset = UNSET
    masked_fields: HighlightingMaskedFields | Unset = UNSET
    errors: list[Error2] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.query_type_and import QueryTypeAnd  # noqa: PLC0415
        from ..models.query_type_compound import QueryTypeCompound  # noqa: PLC0415
        from ..models.query_type_object import QueryTypeObject  # noqa: PLC0415
        from ..models.query_type_or import QueryTypeOr  # noqa: PLC0415

        version = self.version

        type_ = self.type_

        id = self.id

        query: dict[str, Any] | Unset
        if isinstance(self.query, Unset):
            query = UNSET
        elif isinstance(self.query, QueryTypeAnd):
            query = self.query.to_dict()
        elif isinstance(self.query, QueryTypeCompound):
            query = self.query.to_dict()
        elif isinstance(self.query, QueryTypeObject):
            query = self.query.to_dict()
        elif isinstance(self.query, QueryTypeOr):
            query = self.query.to_dict()
        else:
            query = self.query.to_dict()

        include_field_highlighting = self.include_field_highlighting

        default_child_entity_limit = self.default_child_entity_limit

        field_highlighting: dict[str, Any] | Unset = UNSET
        if not isinstance(self.field_highlighting, Unset):
            field_highlighting = self.field_highlighting.to_dict()

        child_entity_highlighting: dict[str, Any] | Unset = UNSET
        if not isinstance(self.child_entity_highlighting, Unset):
            child_entity_highlighting = self.child_entity_highlighting.to_dict()

        masked_fields: dict[str, Any] | Unset = UNSET
        if not isinstance(self.masked_fields, Unset):
            masked_fields = self.masked_fields.to_dict()

        errors: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.errors, Unset):
            errors = []
            for errors_item_data in self.errors:
                errors_item = errors_item_data.to_dict()
                errors.append(errors_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if type_ is not UNSET:
            field_dict["type"] = type_
        if id is not UNSET:
            field_dict["id"] = id
        if query is not UNSET:
            field_dict["query"] = query
        if include_field_highlighting is not UNSET:
            field_dict["includeFieldHighlighting"] = include_field_highlighting
        if default_child_entity_limit is not UNSET:
            field_dict["defaultChildEntityLimit"] = default_child_entity_limit
        if field_highlighting is not UNSET:
            field_dict["fieldHighlighting"] = field_highlighting
        if child_entity_highlighting is not UNSET:
            field_dict["childEntityHighlighting"] = child_entity_highlighting
        if masked_fields is not UNSET:
            field_dict["maskedFields"] = masked_fields
        if errors is not UNSET:
            field_dict["errors"] = errors

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.error_2 import Error2  # noqa: PLC0415
        from ..models.highlighting_child_entity_highlighting import (
            HighlightingChildEntityHighlighting,  # noqa: PLC0415
        )
        from ..models.highlighting_field_highlighting import (
            HighlightingFieldHighlighting,  # noqa: PLC0415
        )
        from ..models.highlighting_masked_fields import HighlightingMaskedFields  # noqa: PLC0415
        from ..models.query_type_and import QueryTypeAnd  # noqa: PLC0415
        from ..models.query_type_compound import QueryTypeCompound  # noqa: PLC0415
        from ..models.query_type_object import QueryTypeObject  # noqa: PLC0415
        from ..models.query_type_or import QueryTypeOr  # noqa: PLC0415
        from ..models.query_type_text import QueryTypeText  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        type_ = d.pop("type", UNSET)

        id = d.pop("id", UNSET)

        def _parse_query(
            data: object,
        ) -> (
            QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset
        ):
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_0 = QueryTypeAnd.from_dict(data)

                return componentsschemasquery_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_1 = QueryTypeCompound.from_dict(data)

                return componentsschemasquery_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_2 = QueryTypeObject.from_dict(data)

                return componentsschemasquery_type_2
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_3 = QueryTypeOr.from_dict(data)

                return componentsschemasquery_type_3
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            componentsschemasquery_type_4 = QueryTypeText.from_dict(data)

            return componentsschemasquery_type_4

        query = _parse_query(d.pop("query", UNSET))

        include_field_highlighting = d.pop("includeFieldHighlighting", UNSET)

        default_child_entity_limit = d.pop("defaultChildEntityLimit", UNSET)

        _field_highlighting = d.pop("fieldHighlighting", UNSET)
        if _field_highlighting is None:
            _field_highlighting = null_as_unset(cls.__name__, "fieldHighlighting")
        field_highlighting: HighlightingFieldHighlighting | Unset
        if isinstance(_field_highlighting, Unset):
            field_highlighting = UNSET
        else:
            field_highlighting = HighlightingFieldHighlighting.from_dict(_field_highlighting)

        _child_entity_highlighting = d.pop("childEntityHighlighting", UNSET)
        if _child_entity_highlighting is None:
            _child_entity_highlighting = null_as_unset(cls.__name__, "childEntityHighlighting")
        child_entity_highlighting: HighlightingChildEntityHighlighting | Unset
        if isinstance(_child_entity_highlighting, Unset):
            child_entity_highlighting = UNSET
        else:
            child_entity_highlighting = HighlightingChildEntityHighlighting.from_dict(
                _child_entity_highlighting
            )

        _masked_fields = d.pop("maskedFields", UNSET)
        if _masked_fields is None:
            _masked_fields = null_as_unset(cls.__name__, "maskedFields")
        masked_fields: HighlightingMaskedFields | Unset
        if isinstance(_masked_fields, Unset):
            masked_fields = UNSET
        else:
            masked_fields = HighlightingMaskedFields.from_dict(_masked_fields)

        _errors = d.pop("errors", UNSET)
        if _errors is None:
            _errors = null_as_unset(cls.__name__, "errors")
        errors: list[Error2] | Unset = UNSET
        if _errors is not UNSET:
            errors = []
            for errors_item_data in _errors:
                errors_item = Error2.from_dict(errors_item_data)

                errors.append(errors_item)

        highlighting = cls(
            version=version,
            type_=type_,
            id=id,
            query=query,
            include_field_highlighting=include_field_highlighting,
            default_child_entity_limit=default_child_entity_limit,
            field_highlighting=field_highlighting,
            child_entity_highlighting=child_entity_highlighting,
            masked_fields=masked_fields,
            errors=errors,
        )

        highlighting.additional_properties = d
        return highlighting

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

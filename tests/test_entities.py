# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import pytest

from sasvi._generated.datahub.models.data_field_data_type import DataFieldDataType
from sasvi._generated.datahub.models.data_field_logical_data_type import DataFieldLogicalDataType
from sasvi._generated.datahub.models.entity_type import EntityType
from sasvi._generated.datahub.models.entity_type_field import EntityTypeField
from sasvi._generated.datahub.types import UNSET
from sasvi.entities.base import BaseVIEntity
from sasvi.entities.metadata import EntityMetadataFacade, filter_entity_types
from sasvi.errors import NotFoundError


def build_field(
    *,
    name: str,
    data_type: DataFieldDataType = "STRING",
    required: bool = False,
    allow_multiple_selections: bool = False,
    description: str | None = None,
    auto_generated: bool = False,
    read_only: bool = False,
    logical_data_type: DataFieldLogicalDataType | None = None,
) -> EntityTypeField:
    return EntityTypeField(
        name=name,
        data_type=data_type,
        required=required,
        allow_multiple_selections=allow_multiple_selections,
        description=description if description is not None else UNSET,
        auto_generated=auto_generated,
        read_only=read_only,
        logical_data_type=logical_data_type if logical_data_type is not None else UNSET,
    )


def build_entity_type(name: str, *fields: EntityTypeField) -> EntityType:
    return EntityType(name=name, label=name, fields=list(fields))


def test_filter_entity_types_validates_missing_include() -> None:
    entity_types = [build_entity_type("Person"), build_entity_type("Case")]

    # Now a typed sasvi.errors.NotFoundError.
    with pytest.raises(NotFoundError, match="Requested entity types were not found: Missing"):
        filter_entity_types(entity_types, include=["Missing"])

    filtered = filter_entity_types(entity_types, include=["Person"], exclude=["Case"])
    assert [entity_type.name for entity_type in filtered] == ["Person"]


def test_entity_metadata_facade_lists_gets_and_hydrates() -> None:
    entity_type = build_entity_type("Person", build_field(name="firstName", required=True))

    class FakeDataHubAPI:
        def get_all_stored_objects(self, *, exclude_unauthorized: bool = False) -> list[EntityType]:
            assert exclude_unauthorized is True
            return [entity_type]

        def get_stored_object_by_name(
            self,
            *,
            name: str,
            exclude_unauthorized: bool = False,
        ) -> EntityType:
            assert name == "Person"
            assert exclude_unauthorized is False
            return entity_type

    class Person(BaseVIEntity):
        first_name: str

    facade = EntityMetadataFacade(datahub_api=FakeDataHubAPI())
    assert facade.list_entity_types(exclude_unauthorized=True) == [entity_type]
    assert facade.get_entity_type(name="Person") == entity_type

    hydrated = facade.hydrate(Person, {"first_name": "Ada", "unknown": "x"})
    assert hydrated.first_name == "Ada"
    assert hydrated.model_extra == {"unknown": "x"}

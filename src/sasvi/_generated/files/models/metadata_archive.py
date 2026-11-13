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
    from ..models.metadata_archive_anchor import MetadataArchiveAnchor
    from ..models.metadata_archive_classifications_item import MetadataArchiveClassificationsItem
    from ..models.metadata_archive_entities_item import MetadataArchiveEntitiesItem
    from ..models.metadata_archive_relationships_item import MetadataArchiveRelationshipsItem


T = TypeVar("T", bound="MetadataArchive")


@_attrs_define
class MetadataArchive:
    """Catalog metadata archive for a file resource.

    Attributes:
        anchor (MetadataArchiveAnchor | Unset):
        classifications (list[MetadataArchiveClassificationsItem] | Unset):
        entities (list[MetadataArchiveEntitiesItem] | Unset):
        relationships (list[MetadataArchiveRelationshipsItem] | Unset):
        version (int | Unset):
    """

    anchor: MetadataArchiveAnchor | Unset = UNSET
    classifications: list[MetadataArchiveClassificationsItem] | Unset = UNSET
    entities: list[MetadataArchiveEntitiesItem] | Unset = UNSET
    relationships: list[MetadataArchiveRelationshipsItem] | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        anchor: dict[str, Any] | Unset = UNSET
        if not isinstance(self.anchor, Unset):
            anchor = self.anchor.to_dict()

        classifications: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.classifications, Unset):
            classifications = []
            for classifications_item_data in self.classifications:
                classifications_item = classifications_item_data.to_dict()
                classifications.append(classifications_item)

        entities: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.entities, Unset):
            entities = []
            for entities_item_data in self.entities:
                entities_item = entities_item_data.to_dict()
                entities.append(entities_item)

        relationships: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.relationships, Unset):
            relationships = []
            for relationships_item_data in self.relationships:
                relationships_item = relationships_item_data.to_dict()
                relationships.append(relationships_item)

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if anchor is not UNSET:
            field_dict["anchor"] = anchor
        if classifications is not UNSET:
            field_dict["classifications"] = classifications
        if entities is not UNSET:
            field_dict["entities"] = entities
        if relationships is not UNSET:
            field_dict["relationships"] = relationships
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.metadata_archive_anchor import MetadataArchiveAnchor  # noqa: PLC0415
        from ..models.metadata_archive_classifications_item import (
            MetadataArchiveClassificationsItem,  # noqa: PLC0415
        )
        from ..models.metadata_archive_entities_item import (
            MetadataArchiveEntitiesItem,  # noqa: PLC0415
        )
        from ..models.metadata_archive_relationships_item import (
            MetadataArchiveRelationshipsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _anchor = d.pop("anchor", UNSET)
        if _anchor is None:
            _anchor = null_as_unset(cls.__name__, "anchor")
        anchor: MetadataArchiveAnchor | Unset
        if isinstance(_anchor, Unset):
            anchor = UNSET
        else:
            anchor = MetadataArchiveAnchor.from_dict(_anchor)

        _classifications = d.pop("classifications", UNSET)
        if _classifications is None:
            _classifications = null_as_unset(cls.__name__, "classifications")
        classifications: list[MetadataArchiveClassificationsItem] | Unset = UNSET
        if _classifications is not UNSET:
            classifications = []
            for classifications_item_data in _classifications:
                classifications_item = MetadataArchiveClassificationsItem.from_dict(
                    classifications_item_data
                )

                classifications.append(classifications_item)

        _entities = d.pop("entities", UNSET)
        if _entities is None:
            _entities = null_as_unset(cls.__name__, "entities")
        entities: list[MetadataArchiveEntitiesItem] | Unset = UNSET
        if _entities is not UNSET:
            entities = []
            for entities_item_data in _entities:
                entities_item = MetadataArchiveEntitiesItem.from_dict(entities_item_data)

                entities.append(entities_item)

        _relationships = d.pop("relationships", UNSET)
        if _relationships is None:
            _relationships = null_as_unset(cls.__name__, "relationships")
        relationships: list[MetadataArchiveRelationshipsItem] | Unset = UNSET
        if _relationships is not UNSET:
            relationships = []
            for relationships_item_data in _relationships:
                relationships_item = MetadataArchiveRelationshipsItem.from_dict(
                    relationships_item_data
                )

                relationships.append(relationships_item)

        version = d.pop("version", UNSET)

        metadata_archive = cls(
            anchor=anchor,
            classifications=classifications,
            entities=entities,
            relationships=relationships,
            version=version,
        )

        metadata_archive.additional_properties = d
        return metadata_archive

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

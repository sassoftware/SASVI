# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.enriched_document import EnrichedDocument
    from ..models.relationship_link import RelationshipLink


T = TypeVar("T", bound="MaskedDocumentAndLink")


@_attrs_define
class MaskedDocumentAndLink:
    """A representation that bundles together a Masked Enriched Document and a Masked Relationship Link.

    Attributes:
        document (EnrichedDocument): The actual data that is associated with a particular Entity Type. Entity Types are
            the metadata and Documents are the data. The document is "enriched" with additional data such as comments,
            insights, and workspaces.
        document_link (RelationshipLink): A link between two documents as defined by a relationship type. If a field is
            masked, its value will not appear in the `fieldValues` object.
    """

    document: EnrichedDocument
    document_link: RelationshipLink
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        document = self.document.to_dict()

        document_link = self.document_link.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "document": document,
            "documentLink": document_link,
        })

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.enriched_document import EnrichedDocument  # noqa: PLC0415
        from ..models.relationship_link import RelationshipLink  # noqa: PLC0415

        d = dict(src_dict)
        document = EnrichedDocument.from_dict(d.pop("document"))

        document_link = RelationshipLink.from_dict(d.pop("documentLink"))

        masked_document_and_link = cls(
            document=document,
            document_link=document_link,
        )

        masked_document_and_link.additional_properties = d
        return masked_document_and_link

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Unit tests for the handwritten document-domain wrappers.

These wrappers replace the raw openapi-generated ``Comment``,
``AttachmentFile``, ``RelationshipLink``, and ``Sheet`` models on the
manager surfaces. They normalize ``X | Unset`` field types to ``X | None``
and provide a ``.raw`` escape hatch.
"""

from __future__ import annotations

from sasvi._generated.datahub.models.comment import Comment as GeneratedComment
from sasvi._generated.datahub.models.file import File as GeneratedFile
from sasvi._generated.datahub.models.relationship_link import (
    RelationshipLink as GeneratedRelationshipLink,
)
from sasvi._generated.datahub.models.sheet import Sheet as GeneratedSheet
from sasvi.documents import (
    AttachmentRecord,
    CommentRecord,
    RelationshipLinkRecord,
    SheetRecord,
)


def test_comment_record_wraps_generated_comment() -> None:
    raw = GeneratedComment(id=42, category="GENERAL", detail="Hello world")
    record = CommentRecord(raw)

    assert record.id == 42
    assert record.category == "GENERAL"
    assert record.detail == "Hello world"
    assert record.author is None  # Unset → None
    assert record.create_date is None  # Unset → None
    assert record.raw is raw

    # Repr is clean (no Unset noise)
    assert "Unset" not in repr(record)
    assert "CommentRecord" in repr(record)

    # to_dict round-trips JSON-safe data
    payload = record.to_dict()
    assert payload["id"] == 42
    assert payload["category"] == "GENERAL"


def test_attachment_record_wraps_generated_file() -> None:
    raw = GeneratedFile(name="report.pdf", category="docs", size=1024)
    record = AttachmentRecord(raw)

    assert record.name == "report.pdf"
    assert record.category == "docs"
    assert record.size == 1024
    assert record.original_name is None
    assert record.type_name is None
    assert record.raw is raw
    assert isinstance(record.links, list)
    assert "Unset" not in repr(record)


def test_relationship_link_record_wraps_generated_link() -> None:
    raw = GeneratedRelationshipLink(
        id="rel-1",
        relationship_type_name="employs",
        from_object_type_name="organisation",
        from_object_id="org-1",
        to_object_type_name="employee",
        to_object_id="emp-1",
    )
    record = RelationshipLinkRecord(raw)

    assert record.id == "rel-1"
    assert record.relationship_type_name == "employs"
    assert record.from_object_type_name == "organisation"
    assert record.from_object_id == "org-1"
    assert record.to_object_type_name == "employee"
    assert record.to_object_id == "emp-1"
    assert record.valid_from is None  # Unset → None
    assert record.raw is raw
    assert "Unset" not in repr(record)


def test_sheet_record_wraps_generated_sheet() -> None:
    raw = GeneratedSheet(id=1, name="Overview", tab_order=0)
    record = SheetRecord(raw)

    assert record.id == 1
    assert record.name == "Overview"
    assert record.tab_order == 0
    assert record.sheet_type is None  # Unset → None
    assert isinstance(record.cells, list)
    assert record.cells == []
    assert record.raw is raw
    assert "Unset" not in repr(record)


def test_record_equality_keys_on_id() -> None:
    a = CommentRecord(GeneratedComment(id=1, detail="first"))
    b = CommentRecord(GeneratedComment(id=1, detail="updated"))
    c = CommentRecord(GeneratedComment(id=2, detail="second"))

    assert a == b  # same id
    assert a != c
    assert hash(a) == hash(b)
    assert hash(a) != hash(c)


def test_record_equality_without_an_id_is_identity() -> None:
    """Two id-less records are not the same record."""
    from sasvi._generated.datahub.models.file import File
    from sasvi._generated.datahub.models.sheet import Sheet
    from sasvi.documents import AttachmentRecord, RelationshipLinkRecord, SheetRecord

    for a, b in (
        (
            CommentRecord(GeneratedComment(detail="one")),
            CommentRecord(GeneratedComment(detail="two")),
        ),
        (AttachmentRecord(File()), AttachmentRecord(File())),
        (
            RelationshipLinkRecord(GeneratedRelationshipLink()),
            RelationshipLinkRecord(GeneratedRelationshipLink()),
        ),
        (SheetRecord(Sheet()), SheetRecord(Sheet())),
    ):
        assert a != b
        assert a == a
        assert len({a, b}) == 2


def test_document_handles_for_the_same_document_are_equal() -> None:
    """A handle names a document; two handles for one document are equal."""
    from typing import Any, cast

    from sasvi._document_runtime import ChildDocumentRuntime, DocumentRuntime
    from sasvi._generated.datahub.models.document import Document as PlainDocument
    from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
    from sasvi.documents import ChildDocument, Document

    def document(document_id: str, title: str) -> Document:
        snapshot = EnrichedDocument.from_dict({
            "id": document_id,
            "objectTypeName": "person",
            "fieldValues": {"title": title},
        })
        return Document(
            DocumentRuntime(
                datahub_api=cast(Any, object()),
                document_type="person",
                document_id=document_id,
                snapshot=snapshot,
            )
        )

    def child(child_id: str) -> ChildDocument:
        snapshot = PlainDocument.from_dict({"id": child_id, "fieldValues": {}})
        return ChildDocument(
            ChildDocumentRuntime(
                datahub_api=cast(Any, object()),
                parent_type="person",
                parent_id="p1",
                child_type="address",
                child_id=child_id,
                snapshot=snapshot,
            )
        )

    assert document("p1", "old") == document("p1", "new")
    assert hash(document("p1", "old")) == hash(document("p1", "new"))
    assert document("p1", "x") != document("p2", "x")
    assert len({document("p1", "a"), document("p1", "b"), document("p2", "a")}) == 2
    assert child("c1") == child("c1")
    assert child("c1") != child("c2")
    assert len({child("c1"), child("c1")}) == 1


def test_comment_record_exposes_author_name_and_id() -> None:
    record = CommentRecord(
        GeneratedComment.from_dict({"id": 1, "author": {"id": "u-1", "name": "Analyst"}})
    )
    assert record.author_name == "Analyst"
    assert record.author_id == "u-1"
    assert CommentRecord(GeneratedComment(id=2)).author_name is None


def test_attachment_and_link_records_expose_dict_helpers() -> None:
    attachment = AttachmentRecord(
        GeneratedFile.from_dict({"name": "a.txt", "properties": {"pages": 3}})
    )
    assert attachment.properties_dict() == {"pages": 3}
    assert AttachmentRecord(GeneratedFile(name="b")).properties_dict() == {}

    link = RelationshipLinkRecord(
        GeneratedRelationshipLink.from_dict({
            "id": "rel-1",
            "fromObjectTypeName": "organisation",
            "fromObjectId": "org-1",
            "toObjectTypeName": "employee",
            "toObjectId": "emp-1",
            "fieldValues": {"role": "owner"},
        })
    )
    assert link.field_values_dict() == {"role": "owner"}
    assert link.other_end("organisation", "org-1") == ("employee", "emp-1")
    assert link.other_end("employee", "emp-1") == ("organisation", "org-1")
    assert link.other_end("employee", "other") is None
    assert RelationshipLinkRecord(GeneratedRelationshipLink(id="x")).field_values_dict() == {}


def test_version_and_action_records_hide_noise_and_compare_by_identity_tuple() -> None:
    from sasvi._generated.datahub.models.action import Action
    from sasvi._generated.datahub.models.version import Version
    from sasvi._generated.datahub.models.version_summary import VersionSummary
    from sasvi.documents import ActionRecord, VersionRecord, VersionSummaryRecord

    summary = VersionSummaryRecord(
        VersionSummary.from_dict({
            "typeName": "person",
            "id": "p-1",
            "version": "4",
            "operation": "update",
            "links": [{"rel": "self", "href": "/x"}],
        })
    )
    assert summary.version_number == 4
    assert "links" not in summary.to_dict()
    assert summary == VersionSummaryRecord(
        VersionSummary.from_dict({"typeName": "person", "id": "p-1", "version": "4"})
    )
    assert summary != VersionSummaryRecord(VersionSummary.from_dict({"id": "p-1", "version": "5"}))
    assert VersionSummaryRecord(VersionSummary.from_dict({"version": "x"})).version_number is None

    version = VersionRecord(
        Version.from_dict({
            "id": "p-1",
            "version": "4",
            "values": [
                {"name": "a", "value": 1, "valueChanged": True, "fieldRestriction": {"masked": {}}},
                {"name": "b", "value": 2, "valueChanged": False},
            ],
        })
    )
    assert [item.name for item in version.changed_values] == ["a"]
    a = version.value_of("a")
    assert a is not None and a.masked is True
    b = version.value_of("b")
    assert b is not None and b.masked is False and b.changed is False
    assert "Unset" not in repr(version) and "Unset" not in repr(a)

    action = ActionRecord(
        Action.from_dict({
            "actionId": "a-1",
            "actionType": "DOCUMENT_EDIT",
            "objectType": "person",
            "objectId": "p-1",
            "links": [],
            "version": 1,
            "items": [{"@type": "tableItem", "label": "Changes"}],
        })
    )
    assert action.to_dict().keys() >= {"actionId", "items"}
    assert "links" not in action.to_dict() and "version" not in action.to_dict()
    assert action.items[0].kind == "tableItem" and action.items[0].label == "Changes"
    assert action == ActionRecord(action.raw)
    assert hash(action) == hash(ActionRecord(action.raw))

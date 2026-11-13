# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Filtered and batch document reads plus comment categories (workstreams 5.6, 5.7).

Covers ``DocumentCollection.list(filter_=, where=, sort_by=)``, ``list_all``,
``get_many`` (chunking, ordering, missing ids) and the comment
``update_category``/``categories`` helpers, sync and ``_async``.
"""

from __future__ import annotations

import asyncio
from typing import Any, cast

import pytest

from sasvi._generated.datahub.models.comment import Comment
from sasvi._generated.datahub.models.comment_category_summary import CommentCategorySummary
from sasvi._generated.datahub.models.document_filter_request import DocumentFilterRequest
from sasvi._generated.datahub.models.document_id_request import DocumentIdRequest
from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi._generated.datahub.models.enriched_document_collection import (
    EnrichedDocumentCollection,
)
from sasvi._generated.datahub.types import UNSET
from sasvi.documents import CommentCategoryRecord, CommentRecord, DocumentCollection
from sasvi.documents._reads import _GET_MANY_CHUNK
from sasvi.errors import DocumentNotFoundError, DocumentOperationError, ValidationError
from tests.test_insights import FakeDatahubAPI, client_document

_ENRICHED = "application/vnd.sas.investigation.data.enriched.document+json"


def _doc(document_id: str) -> dict[str, Any]:
    return {
        "objectTypeName": "investigation",
        "id": document_id,
        "fieldValues": {"status": "OPEN"},
    }


class _ReadsAPI(FakeDatahubAPI):
    """FakeDatahubAPI plus collection listing, filtered reads, and comment ops."""

    def __init__(self) -> None:
        super().__init__()
        self.known = {f"doc-{index}" for index in range(1, 400)}
        self.filtered = [_doc(f"f-{index}") for index in range(1, 6)]

    def get_documents(self, **kwargs: Any) -> list[EnrichedDocument]:
        self.calls.append(("get_documents", kwargs))
        return [EnrichedDocument.from_dict(_doc("plain-1"))]

    async def get_documents_async(self, **kwargs: Any) -> list[EnrichedDocument]:
        self.calls.append(("get_documents_async", kwargs))
        return self.get_documents(**kwargs)

    def get_filtered_document_collection(self, **kwargs: Any) -> EnrichedDocumentCollection:
        self.calls.append(("get_filtered_document_collection", kwargs))
        body = kwargs["body"]
        if isinstance(body, DocumentIdRequest):
            ids = [doc_id for doc_id in cast(list[str], body.document_ids) if doc_id in self.known]
            # Serve the chunk in reverse so the SDK has to restore input order.
            return EnrichedDocumentCollection.from_dict({
                "items": [_doc(doc_id) for doc_id in reversed(ids)],
                "count": len(ids),
            })
        assert isinstance(body, DocumentFilterRequest)
        start = cast(int, body.start)
        limit = cast(int, body.limit)
        return EnrichedDocumentCollection.from_dict({
            "items": self.filtered[start : start + limit],
            "count": len(self.filtered),
        })

    async def get_filtered_document_collection_async(
        self, **kwargs: Any
    ) -> EnrichedDocumentCollection:
        self.calls.append(("get_filtered_document_collection_async", kwargs))
        return self.get_filtered_document_collection(**kwargs)

    async def get_record_comments_async(self, **kwargs: Any) -> Any:
        self.calls.append(("get_record_comments_async", kwargs))
        return self.get_record_comments(**kwargs)

    def update_comment(self, **kwargs: Any) -> Comment:
        self.calls.append(("update_comment", kwargs))
        body = cast(Comment, kwargs["body"])
        for index, comment in enumerate(self.comments):
            if comment.id == body.id:
                self.comments[index] = body
        return body

    async def update_comment_async(self, **kwargs: Any) -> Comment:
        self.calls.append(("update_comment_async", kwargs))
        return self.update_comment(**kwargs)

    def get_comment_categories(self, **kwargs: Any) -> list[CommentCategorySummary]:
        self.calls.append(("get_comment_categories", kwargs))
        counts: dict[str, int] = {}
        for comment in self.comments:
            counts[cast(str, comment.category)] = counts.get(cast(str, comment.category), 0) + 1
        return [
            CommentCategorySummary(category=category, count=count)
            for category, count in sorted(counts.items())
        ]

    async def get_comment_categories_async(self, **kwargs: Any) -> list[CommentCategorySummary]:
        self.calls.append(("get_comment_categories_async", kwargs))
        return self.get_comment_categories(**kwargs)


def _calls(api: Any, name: str) -> list[dict[str, Any]]:
    return [kwargs for op, kwargs in api.calls if op == name]


def _documents(api: _ReadsAPI) -> DocumentCollection:
    return DocumentCollection(datahub_api=cast(Any, api))


# ---------------------------------------------------------------------------
# list / list_all
# ---------------------------------------------------------------------------


def test_list_without_filters_keeps_the_plain_collection_read() -> None:
    api = _ReadsAPI()
    documents = _documents(api)

    listed = documents.list(entity_type_name="investigation", limit=5)

    assert [item.document_id for item in listed] == ["plain-1"]
    assert _calls(api, "get_documents")[0]["limit"] == 5
    assert not _calls(api, "get_filtered_document_collection")


def test_list_with_where_posts_a_filter_request() -> None:
    api = _ReadsAPI()
    documents = _documents(api)

    listed = documents.list(
        entity_type_name="investigation",
        where={"status": "OPEN", "score": 5},
        sort_by="score:descending",
        start=2,
        limit=3,
        depth="1",
    )

    assert [item.document_id for item in listed] == ["f-3", "f-4", "f-5"]
    assert not _calls(api, "get_documents")
    call = _calls(api, "get_filtered_document_collection")[0]
    assert call["entity_type_name"] == "investigation"
    assert call["accept_item"] == _ENRICHED
    body = call["body"]
    assert isinstance(body, DocumentFilterRequest)
    assert body.to_dict() == {
        "filter": "and(eq(status,'OPEN'),eq(score,5))",
        "start": 2,
        "limit": 3,
        "depth": "1",
        "includeDisplayLabel": True,
        "sortBy": "score:descending",
    }


def test_list_ands_filter_with_where_and_supports_sort_only() -> None:
    api = _ReadsAPI()
    documents = _documents(api)

    documents.list(entity_type_name="investigation", filter_="eq(a,1)", where={"flag": True})
    body = _calls(api, "get_filtered_document_collection")[-1]["body"]
    assert body.filter_ == "and(eq(a,1),eq(flag,true))"

    documents.list(entity_type_name="investigation", sort_by="name:ascending")
    body = _calls(api, "get_filtered_document_collection")[-1]["body"]
    assert body.filter_ is UNSET
    assert body.sort_by == "name:ascending"

    with pytest.raises(ValidationError):
        documents.list(entity_type_name="investigation", where={"bad name": "x"})


def test_list_all_paginates_and_rejects_bad_batch_size() -> None:
    api = _ReadsAPI()
    documents = _documents(api)

    everything = documents.list_all(
        entity_type_name="investigation", batch_size=2, where={"status": "OPEN"}
    )

    assert [item.document_id for item in everything] == ["f-1", "f-2", "f-3", "f-4", "f-5"]
    assert len(_calls(api, "get_filtered_document_collection")) == 3
    assert isinstance(everything, list)

    with pytest.raises(DocumentOperationError, match="batch_size"):
        documents.list_all(entity_type_name="investigation", batch_size=0)


# ---------------------------------------------------------------------------
# get_many
# ---------------------------------------------------------------------------


def test_get_many_chunks_dedupes_orders_and_omits_missing() -> None:
    """250 ids go out as 100/100/50 and come back in input order."""
    api = _ReadsAPI()
    documents = _documents(api)
    ids = [f"doc-{index}" for index in range(250, 0, -1)]
    requested = ["doc-7", *ids, "doc-7", "ghost-1"]

    result = documents.get_many(entity_type_name="investigation", document_ids=requested)

    calls = _calls(api, "get_filtered_document_collection")
    assert [len(call["body"].document_ids) for call in calls] == [_GET_MANY_CHUNK, 100, 51]
    assert all(call["accept_item"] == _ENRICHED for call in calls)
    assert all(isinstance(call["body"], DocumentIdRequest) for call in calls)
    assert calls[0]["body"].to_dict()["limit"] == 100
    assert calls[0]["body"].to_dict()["includeDisplayLabel"] is True
    assert [item.document_id for item in result] == ["doc-7", *[i for i in ids if i != "doc-7"]]
    assert len(result) == 250  # ghost-1 omitted, doc-7 once

    assert documents.get_many(entity_type_name="investigation", document_ids=[]) == []
    assert len(_calls(api, "get_filtered_document_collection")) == 3

    with pytest.raises(DocumentOperationError, match=r"document_ids\[1\]"):
        documents.get_many(entity_type_name="investigation", document_ids=["doc-1", ""])


def test_reads_async_twins() -> None:
    api = _ReadsAPI()
    documents = _documents(api)

    async def _run() -> None:
        plain = await documents.list_async(entity_type_name="investigation")
        assert [item.document_id for item in plain] == ["plain-1"]
        filtered = await documents.list_async(
            entity_type_name="investigation", where={"status": "OPEN"}, limit=2
        )
        assert [item.document_id for item in filtered] == ["f-1", "f-2"]
        everything = await documents.list_all_async(
            entity_type_name="investigation", batch_size=2, where={"status": "OPEN"}
        )
        assert len(everything) == 5
        with pytest.raises(DocumentOperationError, match="batch_size"):
            await documents.list_all_async(entity_type_name="investigation", batch_size=0)
        many = await documents.get_many_async(
            entity_type_name="investigation",
            document_ids=[f"doc-{index}" for index in range(1, 151)] + ["ghost"],
        )
        assert [item.document_id for item in many][:3] == ["doc-1", "doc-2", "doc-3"]
        assert len(many) == 150
        assert (
            await documents.get_many_async(entity_type_name="investigation", document_ids=[]) == []
        )

    asyncio.run(_run())

    assert _calls(api, "get_documents_async")
    filtered_calls = _calls(api, "get_filtered_document_collection_async")
    assert len(filtered_calls) == 1 + 3 + 2
    assert [len(c["body"].document_ids) for c in filtered_calls[-2:]] == [100, 51]


# ---------------------------------------------------------------------------
# Comments
# ---------------------------------------------------------------------------


def _with_comments(api: _ReadsAPI) -> Any:
    api.comments = [
        Comment.from_dict({
            "id": 1,
            "category": "GENERAL",
            "detail": "first",
            "author": {"id": "u-1", "name": "Analyst"},
            "createDate": "2024-01-01T00:00:00Z",
        }),
        Comment.from_dict({"id": 2, "category": "GENERAL", "detail": "second"}),
    ]
    return client_document(api)


def test_update_category_round_trips_read_only_fields() -> None:
    api = _ReadsAPI()
    document = _with_comments(api)

    updated = document.comments.update_category(comment_id=1, category="TRIAGE")

    assert isinstance(updated, CommentRecord)
    assert updated.category == "TRIAGE"
    assert updated.detail == "first"
    assert updated.author_name == "Analyst"
    assert updated.author_id == "u-1"
    call = _calls(api, "update_comment")[0]
    assert call["object_type_name"] == "alerts" and call["object_id"] == "alert-1"
    assert "if_match" not in call
    body = cast(Comment, call["body"]).to_dict()
    assert body["id"] == 1
    assert body["category"] == "TRIAGE"
    assert body["detail"] == "first"
    assert body["createDate"].startswith("2024-01-01")

    with pytest.raises(DocumentNotFoundError, match="Comment 99"):
        document.comments.update_category(comment_id=99, category="TRIAGE")
    assert len(_calls(api, "update_comment")) == 1


def test_categories_are_typed() -> None:
    api = _ReadsAPI()
    document = _with_comments(api)

    categories = document.comments.categories()

    assert [(item.category, item.count) for item in categories] == [("GENERAL", 2)]
    assert isinstance(categories[0], CommentCategoryRecord)
    assert categories[0].to_dict() == {"category": "GENERAL", "count": 2}
    assert categories[0] == CommentCategoryRecord(categories[0].raw)
    assert ".update_category(...)" in repr(document.comments)


def test_comment_async_twins_use_async_ops() -> None:
    api = _ReadsAPI()
    document = _with_comments(api)

    async def _run() -> None:
        listed = await document.comments.list_async()
        assert [item.id for item in listed] == [1, 2]
        updated = await document.comments.update_category_async(comment_id=2, category="PROGRESS")
        assert updated.category == "PROGRESS"
        with pytest.raises(DocumentNotFoundError):
            await document.comments.update_category_async(comment_id=99, category="PROGRESS")
        categories = await document.comments.categories_async()
        assert {(item.category, item.count) for item in categories} == {
            ("GENERAL", 1),
            ("PROGRESS", 1),
        }

    asyncio.run(_run())

    names = {op for op, _ in api.calls}
    assert {
        "get_record_comments_async",
        "update_comment_async",
        "get_comment_categories_async",
    } <= names

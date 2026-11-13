# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import inspect
import json
from collections.abc import Mapping
from datetime import datetime, timezone
from http import HTTPStatus
from typing import Any, cast
from uuid import uuid4

import httpx2
import pytest

from sasvi import SVIClient
from sasvi._document_runtime import ChildDocumentRuntime, DocumentRuntimeError
from sasvi._generated.datahub.models.comment import Comment
from sasvi._generated.datahub.models.document import Document as PlainDocument
from sasvi._generated.datahub.models.document_field_values import DocumentFieldValues
from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi._generated.datahub.models.entity_type import EntityType
from sasvi._generated.datahub.models.entity_type_field import EntityTypeField
from sasvi._generated.datahub.models.entity_type_type import EntityTypeType
from sasvi._generated.datahub.models.field_value import FieldValue
from sasvi._generated.datahub.models.file import File as AttachmentFile
from sasvi._generated.datahub.models.get_action_history_summary_document_response_200 import (
    GetActionHistorySummaryDocumentResponse200,
)
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi._generated.datahub.models.sheet import Sheet
from sasvi._generated.datahub.types import UNSET, Response
from sasvi._generated.files.models.file_resource import FileResource
from sasvi._generated.folders.models.folder import Folder
from sasvi._generated.sand.models.graph import Graph
from sasvi.admin.service import EntityTypesService
from sasvi.auth import StaticTokenProvider
from sasvi.documents import (
    ChildDocument,
    DocumentCollection,
    MapInsightCellHandle,
    NetworkInsightCellHandle,
    SummaryInsightCellHandle,
    TableInsightCellHandle,
    TextAnalyticsInsightCellHandle,
    TextInsightCellHandle,
    TimelineInsightCellHandle,
)
from sasvi.insights import (
    Insight,
    InsightCell,
    InsightCreate,
    MapCell,
    NetworkCell,
    NetworkLinkSpec,
    SummaryCell,
    SummaryFieldSpec,
    TableCell,
    TableColumn,
    TextAnalyticsCell,
    TextInsightCell,
    TimelineCell,
    TimelineEventSpec,
    TimelineOrder,
)


def _make_sheet(
    *,
    sheet_id: int,
    name: str,
    type_: str = "NOTESHEET",
    tab_order: int = 0,
    cells: list[dict[str, Any]] | None = None,
    **extra: Any,
) -> Sheet:
    payload: dict[str, Any] = {
        "id": sheet_id,
        "name": name,
        "type": type_,
        "tabOrder": tab_order,
        "cells": cells or [],
    }
    payload.update(extra)
    return Sheet.from_dict(payload)


class FakeDatahubAPI:
    def __init__(
        self,
        *,
        sheets: list[Sheet] | None = None,
        etag: str = '"etag-1"',
        field_values: dict[str, Any] | None = None,
        entity_type_mode: EntityTypeType = "MANAGED",
        entity_fields: list[EntityTypeField] | None = None,
        entity_file_categories: list[dict[str, Any]] | None = None,
        child_entity_types: dict[str, EntityType] | None = None,
        forbid_sync_metadata: bool = False,
        document_locked: bool = False,
    ) -> None:
        # When set, any use of the SYNC metadata call fails the test
        # outright. An async path that reaches it is blocking the event loop.
        self.forbid_sync_metadata = forbid_sync_metadata
        self.document_locked = document_locked
        self.sheets = list(sheets or [])
        self.etag = etag
        self.field_values = dict(field_values or {"title": "Before"})
        self.entity_type_mode = entity_type_mode
        self.entity_fields = list(entity_fields or [])
        self.entity_file_categories = list(entity_file_categories or [])
        self.child_entity_types = dict(child_entity_types or {})
        self.comments: list[Comment] = []
        self.attachments: list[AttachmentFile] = []
        # Files filed under a non-attachment category (an image category).
        # Like the service, the attachments listing leaves them out and the files
        # listing has both.
        self.files: list[AttachmentFile] = []
        self.attachment_contents: dict[str, bytes | Any] = {}
        self.child_attachments: dict[tuple[str, str], list[AttachmentFile]] = {}
        self.child_attachment_contents: dict[tuple[str, str], dict[str, bytes | Any]] = {}
        self.deleted = False
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self._client = type(
            "GeneratedClient",
            (),
            {
                "raise_on_unexpected_status": False,
                "get_httpx_client": lambda inner_self: FakeHTTPXClient(self),
                "get_async_httpx_client": lambda inner_self: FakeAsyncHTTPXClient(self),
            },
        )()

    def get_document(self, **kwargs: Any) -> EnrichedDocument:
        self.calls.append(("get_document", kwargs))
        field_values = DocumentFieldValues()
        field_values.additional_properties = dict(self.field_values)
        return EnrichedDocument(
            object_type_name=kwargs["entity_type_name"],
            id=kwargs["document_id"],
            field_values=field_values,
            sheets=list(self.sheets),
        )

    async def get_document_async(self, **kwargs: Any) -> EnrichedDocument:
        self.calls.append(("get_document_async", kwargs))
        return self.get_document(**kwargs)

    def get_sheets(self, **kwargs: Any) -> list[Sheet]:
        self.calls.append(("get_sheets", kwargs))
        return list(self.sheets)

    async def get_sheets_async(self, **kwargs: Any) -> list[Sheet]:
        self.calls.append(("get_sheets_async", kwargs))
        return list(self.sheets)

    def get_sheet(self, **kwargs: Any) -> Sheet | SasError:
        self.calls.append(("get_sheet", kwargs))
        sheet_id = int(kwargs["sheet_id"])
        for sheet in self.sheets:
            if sheet.id == sheet_id:
                return sheet
        return SasError(message="Not found", http_status_code=404)

    async def get_sheet_async(self, **kwargs: Any) -> Sheet | SasError:
        self.calls.append(("get_sheet_async", kwargs))
        return self.get_sheet(**kwargs)

    def create_document_lock(self, **kwargs: Any) -> dict[str, str]:
        self.calls.append(("create_document_lock", kwargs))
        return {"id": "lock-1"}

    async def create_document_lock_async(self, **kwargs: Any) -> dict[str, str]:
        self.calls.append(("create_document_lock_async", kwargs))
        return {"id": "lock-1"}

    def delete_document_lock(self, **kwargs: Any) -> None:
        self.calls.append(("delete_document_lock", kwargs))
        return None

    async def delete_document_lock_async(self, **kwargs: Any) -> None:
        self.calls.append(("delete_document_lock_async", kwargs))
        return None

    def headers_for_document_detailed(self, **kwargs: Any) -> Response[Any]:
        self.calls.append(("headers_for_document_detailed", kwargs))
        return Response(
            status_code=HTTPStatus.OK,
            content=b"",
            headers={"ETag": self.etag},
            parsed=None,
        )

    async def headers_for_document_detailed_async(self, **kwargs: Any) -> Response[Any]:
        self.calls.append(("headers_for_document_detailed_async", kwargs))
        return Response(
            status_code=HTTPStatus.OK,
            content=b"",
            headers={"ETag": self.etag},
            parsed=None,
        )

    def patch_document(self, **kwargs: Any) -> EnrichedDocument:
        self.calls.append(("patch_document", kwargs))
        # C3a-12: the fake must see the precondition the SDK sends, or a
        # regression that drops If-Match passes every test driven through it.
        assert isinstance(kwargs["if_match"], str) and kwargs["if_match"], kwargs.get("if_match")
        for operation in kwargs["body"]:
            self._apply(operation)
        return self.get_document(
            entity_type_name=kwargs["entity_type_name"], document_id=kwargs["document_id"]
        )

    async def patch_document_async(self, **kwargs: Any) -> EnrichedDocument:
        self.calls.append(("patch_document_async", kwargs))
        assert isinstance(kwargs["if_match"], str) and kwargs["if_match"]  # C3a-12
        for operation in kwargs["body"]:
            self._apply(operation)
        return self.get_document(
            entity_type_name=kwargs["entity_type_name"], document_id=kwargs["document_id"]
        )

    def get_record_comments(self, **kwargs: Any) -> Any:
        self.calls.append(("get_record_comments", kwargs))
        return type("CommentCollection", (), {"items": list(self.comments)})()

    def create_document_comment(self, **kwargs: Any) -> None:
        self.calls.append(("create_document_comment", kwargs))
        comment = cast(Comment, kwargs["body"])
        comment.id = len(self.comments) + 1
        self.comments.append(comment)
        return None

    async def get_record_comments_async(self, **kwargs: Any) -> Any:
        self.calls.append(("get_record_comments_async", kwargs))
        return type("CommentCollection", (), {"items": list(self.comments)})()

    async def create_document_comment_async(self, **kwargs: Any) -> None:
        self.calls.append(("create_document_comment_async", kwargs))
        comment = cast(Comment, kwargs["body"])
        comment.id = len(self.comments) + 1
        self.comments.append(comment)
        return None

    async def create_document_attachment_async(self, **kwargs: Any) -> AttachmentFile:
        self.calls.append(("create_document_attachment_async", kwargs))
        attachment = cast(AttachmentFile, kwargs["body"])
        self.attachments.append(attachment)
        return attachment

    async def create_file_and_associate_with_object_async(self, **kwargs: Any) -> AttachmentFile:
        self.calls.append(("create_file_and_associate_with_object_async", kwargs))
        stored = AttachmentFile.from_dict(cast(AttachmentFile, kwargs["body"]).to_dict())
        self.files.append(stored)
        return stored

    async def delete_detached_file_async(self, **kwargs: Any) -> None:
        self.calls.append(("delete_detached_file_async", kwargs))
        file_id = kwargs["file_id"]
        self.attachment_contents.pop(file_id, None)
        for contents in self.child_attachment_contents.values():
            contents.pop(file_id, None)
        return None

    def get_document_attachments(self, **kwargs: Any) -> Any:
        self.calls.append(("get_document_attachments", kwargs))
        return type("AttachmentCollection", (), {"items": list(self.attachments)})()

    async def get_document_attachments_async(self, **kwargs: Any) -> Any:
        self.calls.append(("get_document_attachments_async", kwargs))
        return self.get_document_attachments(**kwargs)

    def get_document_attachment(self, **kwargs: Any) -> AttachmentFile | SasError:
        self.calls.append(("get_document_attachment", kwargs))
        attachment_id = kwargs["attachment_id"]
        for attachment in self.attachments:
            if str(getattr(attachment, "id", "")) == attachment_id:
                return attachment
        return SasError(message="Not found", http_status_code=404)

    async def get_document_attachment_async(self, **kwargs: Any) -> AttachmentFile | SasError:
        self.calls.append(("get_document_attachment_async", kwargs))
        return self.get_document_attachment(**kwargs)

    def get_file_associated_with_object(self, **kwargs: Any) -> bytes | SasError | Any:
        self.calls.append(("get_file_associated_with_object", kwargs))
        file_id = kwargs["file_id"]
        if file_id not in self.attachment_contents:
            return SasError(message="Not found", http_status_code=404)
        return self.attachment_contents[file_id]

    async def get_file_associated_with_object_async(self, **kwargs: Any) -> bytes | SasError | Any:
        self.calls.append(("get_file_associated_with_object_async", kwargs))
        return self.get_file_associated_with_object(**kwargs)

    def create_document_attachment(self, **kwargs: Any) -> AttachmentFile:
        self.calls.append(("create_document_attachment", kwargs))
        attachment = cast(AttachmentFile, kwargs["body"])
        self.attachments.append(attachment)
        return attachment

    def create_file_and_associate_with_object(self, **kwargs: Any) -> AttachmentFile:
        self.calls.append(("create_file_and_associate_with_object", kwargs))
        stored = AttachmentFile.from_dict(cast(AttachmentFile, kwargs["body"]).to_dict())
        self.files.append(stored)
        return stored

    def get_files(self, **kwargs: Any) -> Any:
        self.calls.append(("get_files", kwargs))
        everything = [*self.attachments, *self.files]
        start = kwargs.get("start", 0)
        page = everything[start : start + kwargs.get("limit", 10)]
        return type("FileCollection", (), {"items": page, "count": len(everything)})()

    def get_file_association(self, **kwargs: Any) -> AttachmentFile | SasError:
        self.calls.append(("get_file_association", kwargs))
        for item in [*self.attachments, *self.files]:
            if str(getattr(item, "id", "")) == kwargs["file_id"]:
                return item
        return SasError(message="Not found", http_status_code=404)

    async def get_files_async(self, **kwargs: Any) -> Any:
        self.calls.append(("get_files_async", kwargs))
        return self.get_files(**kwargs)

    async def get_file_association_async(self, **kwargs: Any) -> AttachmentFile | SasError:
        self.calls.append(("get_file_association_async", kwargs))
        return self.get_file_association(**kwargs)

    def delete_document_attachments(self, **kwargs: Any) -> None:
        self.calls.append(("delete_document_attachments", kwargs))
        attachment_id = kwargs["attachment_id"]
        self.attachments = [
            attachment
            for attachment in self.attachments
            if str(getattr(attachment, "id", "")) != attachment_id
        ]
        self.attachment_contents.pop(attachment_id, None)
        return None

    def delete_detached_file(self, **kwargs: Any) -> None:
        self.calls.append(("delete_detached_file", kwargs))
        file_id = kwargs["file_id"]
        self.attachment_contents.pop(file_id, None)
        for contents in self.child_attachment_contents.values():
            contents.pop(file_id, None)
        return None

    def delete_internal_document(self, **kwargs: Any) -> None:
        self.calls.append(("delete_internal_document", kwargs))
        self.deleted = True
        return None

    def update_internal_document(self, **kwargs: Any) -> EnrichedDocument:
        self.calls.append(("update_internal_document", kwargs))
        body = cast(EnrichedDocument, kwargs["body"])
        self.field_values = dict(body.field_values.additional_properties)
        self._apply_child_file_operations()
        return self.get_document(
            entity_type_name=kwargs["entity_type_name"],
            document_id=kwargs["document_id"],
        )

    def _apply_child_file_operations(self) -> None:
        # A child image attach is a CREATE file operation on the child
        # entry; the server stores the file and drops the operation.
        for child_type, children in self.field_values.items():
            if not isinstance(children, list):
                continue
            for child in children:
                if not isinstance(child, dict):
                    continue
                for operation in child.pop("fileOperations", None) or []:
                    assert operation["method"] == "CREATE"
                    attachment = AttachmentFile.from_dict(operation["body"])
                    key = (child_type, str(child["id"]))
                    self.child_attachments.setdefault(key, []).append(attachment)
                    file_id = str(attachment.id)
                    self.child_attachment_contents.setdefault(key, {})[file_id] = (
                        self.attachment_contents.get(file_id, b"")
                    )

    def get_action_history_summary_document(self, **kwargs: Any) -> Any:
        self.calls.append(("get_action_history_summary_document", kwargs))
        return GetActionHistorySummaryDocumentResponse200.from_dict({
            "count": 1,
            "items": [
                {
                    "actionId": "action-1",
                    "action": "Comment added",
                    "actionType": "COMMENT_CREATE",
                    "objectType": kwargs["object_type_name"],
                    "objectId": kwargs["document_id"],
                    "objectVersion": "2",
                    "createdBy": "analyst",
                    "createdAt": "2024-01-01T00:00:00Z",
                    "links": [{"rel": "self", "href": "/x"}],
                    "version": 1,
                }
            ],
        })

    async def get_action_history_summary_document_async(self, **kwargs: Any) -> Any:
        self.calls.append(("get_action_history_summary_document_async", kwargs))
        return self.get_action_history_summary_document(**kwargs)

    def get_document_field_value_history(self, **kwargs: Any) -> Any:
        self.calls.append(("get_document_field_value_history", kwargs))
        return FieldValue.from_dict({
            "fieldName": kwargs["field_name"],
            "raw": f"{kwargs['field_name']}@{kwargs['version']}",
        })

    async def get_document_field_value_history_async(self, **kwargs: Any) -> Any:
        self.calls.append(("get_document_field_value_history_async", kwargs))
        return self.get_document_field_value_history(**kwargs)

    def get_is_document_locked(self, **kwargs: Any) -> bool:
        self.calls.append(("get_is_document_locked", kwargs))
        return self.document_locked

    async def get_is_document_locked_async(self, **kwargs: Any) -> bool:
        self.calls.append(("get_is_document_locked_async", kwargs))
        return self.document_locked

    async def get_stored_object_by_name_async(self, **kwargs: Any) -> EntityType:
        self.calls.append(("get_stored_object_by_name_async", kwargs))
        return self._stored_object_by_name(**kwargs)

    def get_stored_object_by_name(self, **kwargs: Any) -> EntityType:
        # Recorded under its own name so a test can prove which of the
        # two an async code path actually reached. `forbid_sync_metadata` makes
        # reaching this one from an async test a failure rather than a warning.
        if self.forbid_sync_metadata:
            raise AssertionError(
                "get_stored_object_by_name (sync) was called; this path must use "
                "get_stored_object_by_name_async"
            )
        self.calls.append(("get_stored_object_by_name", kwargs))
        return self._stored_object_by_name(**kwargs)

    def _stored_object_by_name(self, **kwargs: Any) -> EntityType:
        name = kwargs["name"]
        if name in self.child_entity_types:
            return self.child_entity_types[name]
        inferred_fields = self.entity_fields or [
            EntityTypeField(name=field_name, data_type="STRING")
            for field_name in self.field_values
            if isinstance(field_name, str)
        ]
        entity = EntityType(name=name, type_=self.entity_type_mode, fields=inferred_fields)
        entity.additional_properties["fileCategories"] = list(self.entity_file_categories)
        return entity

    def get_all_stored_objects(self, **kwargs: Any) -> list[EntityType]:
        self.calls.append(("get_all_stored_objects", kwargs))
        parent_name = cast(str | None, kwargs.get("name"))
        parent = EntityType(
            name=parent_name or "person",
            type_=self.entity_type_mode,
            fields=(
                self.entity_fields
                or [
                    EntityTypeField(name=field_name, data_type="STRING")
                    for field_name in self.field_values
                    if isinstance(field_name, str)
                ]
            ),
        )
        parent.additional_properties["fileCategories"] = list(self.entity_file_categories)
        return [parent, *self.child_entity_types.values()]

    def get_child_document_files(self, **kwargs: Any) -> Any:
        self.calls.append(("get_child_document_files", kwargs))
        key = (kwargs["child_doc_type"], kwargs["child_doc_id"])
        everything = list(self.child_attachments.get(key, []))
        start = kwargs.get("start", 0)
        page = everything[start : start + kwargs.get("limit", 10)]
        return type("AttachmentCollection", (), {"items": page, "count": len(everything)})()

    def get_file_associated_with_child_object(self, **kwargs: Any) -> bytes | SasError | Any:
        self.calls.append(("get_file_associated_with_child_object", kwargs))
        key = (kwargs["child_doc_type"], kwargs["child_doc_id"])
        file_id = kwargs["file_id"]
        contents = self.child_attachment_contents.get(key, {})
        if file_id not in contents:
            return SasError(message="Not found", http_status_code=404)
        return contents[file_id]

    async def get_child_document_files_async(self, **kwargs: Any) -> Any:
        self.calls.append(("get_child_document_files_async", kwargs))
        return self.get_child_document_files(**kwargs)

    async def get_file_associated_with_child_object_async(
        self, **kwargs: Any
    ) -> bytes | SasError | Any:
        self.calls.append(("get_file_associated_with_child_object_async", kwargs))
        return self.get_file_associated_with_child_object(**kwargs)

    def _apply(self, operation: Any) -> None:
        if operation.path.startswith("/fieldValues/"):
            field_name = operation.path.split("/", 2)[-1]
            self.field_values[field_name] = operation.value
            return
        if operation.op == "add":
            value = operation.value
            # New full-array shape: op=add path=/sheets value=[<full list>] —
            # the server assigns real ids to entries with id=-1 and replaces
            # the whole array.
            if isinstance(value, list):
                next_id = (
                    max(
                        (cast(int, s.id) for s in self.sheets if isinstance(s.id, int)),
                        default=0,
                    )
                    + 1
                )
                new_sheets: list[Sheet] = []
                for item in value:
                    normalized = self._normalize_sheet_payload(item)
                    if normalized.get("id") == -1:
                        normalized["id"] = next_id
                        next_id += 1
                    new_sheets.append(Sheet.from_dict(normalized))
                self.sheets = new_sheets
                return
            # Legacy append shape: op=add path=/sheets/- value=<sheet> — still
            # used by some tests.
            self.sheets.append(Sheet.from_dict(self._normalize_sheet_payload(value)))
            return
        index = int(operation.path.rsplit("/", 1)[-1])
        if operation.op == "replace":
            self.sheets[index] = Sheet.from_dict(self._normalize_sheet_payload(operation.value))
            return
        if operation.op == "remove":
            del self.sheets[index]
            return
        raise AssertionError(f"Unexpected patch op: {operation.op}")

    def _normalize_sheet_payload(self, payload: Any) -> dict[str, Any]:
        normalized = dict(payload)
        cells = normalized.get("cells")
        if isinstance(cells, list):
            known_ids = [
                cast(int, cell["id"])
                for cell in cells
                if isinstance(cell, dict)
                and isinstance(cell.get("id"), int)
                and cell.get("id") != -1
            ]
            next_id = max(known_ids, default=0) + 1
            for cell in cells:
                if not isinstance(cell, dict):
                    continue
                # Treat both "missing id" and "id=-1" as "server assigns".
                if "id" not in cell or cell.get("id") == -1:
                    cell["id"] = next_id
                    next_id += 1
        return normalized


class FakeSandAPI:
    def __init__(self, graph: Graph | None = None) -> None:
        self.graph = graph or Graph.from_dict({"vertices": [], "edges": []})
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def graph_search(self, **kwargs: Any) -> Graph:
        self.calls.append(("graph_search", kwargs))
        return self.graph

    async def graph_search_async(self, **kwargs: Any) -> Graph:
        self.calls.append(("graph_search_async", kwargs))
        return self.graph


class FakeAsyncHTTPXClient:
    """Async face of :class:`FakeHTTPXClient`: the same routes, awaited."""

    def __init__(self, api: FakeDatahubAPI) -> None:
        self._sync = FakeHTTPXClient(api)
        self.base_url = self._sync.base_url

    async def request(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:
        content = kwargs.get("content")
        if content is not None and hasattr(content, "__aiter__"):
            # The async upload sends an async body; drain it like the wire would.
            kwargs["content"] = b"".join([chunk async for chunk in content])
        return self._sync.request(method, url, **kwargs)


class FakeHTTPXClient:
    def __init__(self, api: FakeDatahubAPI) -> None:
        self._api = api
        self.base_url = httpx2.URL("https://viya.example.test/svi-datahub")

    def request(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:
        method = method.lower()
        if method == "post" and url == "/links/bulk":
            # The links bulk route goes through the raw client so it can
            # send the media type the service accepts.
            items = kwargs["json"]["items"]
            self._api.calls.append(("bulk_upsert_links", {"items": items}))
            return httpx2.Response(
                200,
                json={
                    "items": [
                        {"id": f"link-{index}", "operation": "CREATE"}
                        for index in range(len(items))
                    ]
                },
            )

        if method == "post" and url == "/admin/asyncJobs":
            # Async jobs go through the raw client because the generated
            # Task model cannot parse a job that carries tasks.
            body = kwargs["json"]
            self._api.calls.append(("create_async_job", body))
            return httpx2.Response(
                201, json={**body, "id": "job-1", "name": body.get("name"), "status": "PENDING"}
            )

        if method == "post" and url == "/files":
            params = kwargs.get("params", {})
            self._api.calls.append(("create_new_file", params))
            disposition = kwargs["headers"]["Content-Disposition"]
            payload = kwargs["content"]
            if not isinstance(payload, bytes):
                # A path or a file object arrives as a chunk iterable.
                payload = b"".join(payload)
            content_type = kwargs["headers"]["Content-Type"]
            file_name = disposition.split("filename=", 1)[-1].strip('"')
            file_id = str(uuid4())
            self._api.attachment_contents[file_id] = payload
            return httpx2.Response(
                201,
                json={
                    "id": file_id,
                    "name": file_name,
                    "contentType": content_type,
                    "size": len(payload),
                    "links": [
                        {"rel": "self", "uri": f"/files/files/{file_id}"},
                        {"rel": "content", "uri": f"/files/files/{file_id}/content"},
                    ],
                },
            )

        if (
            method == "head"
            and "/children/" not in url
            and "/files/" in url
            and not url.endswith("/content")
        ):
            return httpx2.Response(200, headers={"ETag": '"file-etag-1"'})

        if (
            method == "head"
            and "/children/" in url
            and "/files/" in url
            and not url.endswith("/content")
        ):
            return httpx2.Response(200, headers={"ETag": '"file-etag-1"'})

        if (
            method == "put"
            and "/children/" not in url
            and "/documents/" in url
            and url.endswith("/content")
        ):
            file_id = url.strip("/").split("/")[-2]
            self._api.attachment_contents[file_id] = kwargs["content"]
            return httpx2.Response(
                200,
                json={"id": file_id, "contentType": kwargs["headers"]["Content-Type"]},
            )

        if method == "put" and "/children/" in url and url.endswith("/content"):
            parts = url.strip("/").split("/")
            child_type = parts[4]
            child_id = parts[5]
            file_id = parts[-2]
            key = (child_type, child_id)
            self._api.child_attachment_contents.setdefault(key, {})[file_id] = kwargs["content"]
            return httpx2.Response(
                200,
                json={"id": file_id, "contentType": kwargs["headers"]["Content-Type"]},
            )

        if method == "put" and url.startswith("/files/") and url.endswith("/content"):
            file_id = url.strip("/").split("/")[1]
            self._api.attachment_contents[file_id] = kwargs["content"]
            for contents in self._api.child_attachment_contents.values():
                if file_id in contents:
                    contents[file_id] = kwargs["content"]
            return httpx2.Response(
                200,
                json={
                    "id": file_id,
                    "contentType": kwargs["headers"]["Content-Type"],
                    "size": len(kwargs["content"]),
                },
            )

        if method == "put" and "/children/" not in url and "/files/" in url:
            file_id = url.rsplit("/", 1)[-1]
            payload = kwargs["json"]
            attachment = AttachmentFile.from_dict(payload)
            for index, current in enumerate(self._api.attachments):
                if str(getattr(current, "id", "")) == file_id:
                    self._api.attachments[index] = attachment
                    break
            return httpx2.Response(200, json=attachment.to_dict())

        if method == "delete" and "/children/" not in url and "/files/" in url:
            file_id = url.rsplit("/", 1)[-1]
            parts = url.strip("/").split("/")
            child_key = (parts[1], parts[2])
            if child_key in self._api.child_attachments:
                # A child's image is deleted through the documented file
                # route with the child addressed as a document of its own type.
                self._api.child_attachments[child_key] = [
                    item
                    for item in self._api.child_attachments[child_key]
                    if str(getattr(item, "id", "")) != file_id
                ]
                self._api.child_attachment_contents.get(child_key, {}).pop(file_id, None)
                return httpx2.Response(204)
            self._api.attachments = [
                item for item in self._api.attachments if str(getattr(item, "id", "")) != file_id
            ]
            self._api.files = [
                item for item in self._api.files if str(getattr(item, "id", "")) != file_id
            ]
            self._api.attachment_contents.pop(file_id, None)
            return httpx2.Response(204)

        if method == "delete" and "/children/" not in url and "/attachments/" in url:
            attachment_id = url.rsplit("/", 1)[-1]
            self._api.attachments = [
                item
                for item in self._api.attachments
                if str(getattr(item, "id", "")) != attachment_id
            ]
            self._api.attachment_contents.pop(attachment_id, None)
            return httpx2.Response(204)

        if method == "post" and url == "/documents":
            payload = dict(kwargs["json"])
            payload.setdefault("id", "created-1")
            field_values = payload.get("fieldValues", {})
            if isinstance(field_values, dict):
                self._api.field_values = dict(field_values)
            return httpx2.Response(201, json=payload)

        if method == "patch" and url.startswith("/documents/"):
            for operation in kwargs.get("json", []):
                self._api._apply(type("PatchOp", (), operation)())
            parts = url.strip("/").split("/")
            return httpx2.Response(
                200,
                json=self._api.get_document(
                    entity_type_name=parts[1],
                    document_id=parts[2],
                ).to_dict(),
            )

        if method == "post" and "/children/" in url and url.endswith("/files"):
            parts = url.strip("/").split("/")
            child_type = parts[4]
            child_id = parts[5]
            payload = kwargs["json"]
            attachment = AttachmentFile.from_dict(payload)
            key = (child_type, child_id)
            self._api.child_attachments.setdefault(key, []).append(attachment)
            file_id = str(getattr(attachment, "id", ""))
            if file_id:
                self._api.child_attachment_contents.setdefault(key, {})[file_id] = (
                    self._api.attachment_contents.get(
                        file_id,
                        b"",
                    )
                )
            return httpx2.Response(201, json=attachment.to_dict())

        if method == "put" and "/children/" in url and "/files/" in url:
            parts = url.strip("/").split("/")
            child_type = parts[4]
            child_id = parts[5]
            file_id = parts[-1]
            payload = kwargs["json"]
            attachment = AttachmentFile.from_dict(payload)
            key = (child_type, child_id)
            items = self._api.child_attachments.setdefault(key, [])
            for index, current in enumerate(items):
                if str(getattr(current, "id", "")) == file_id:
                    items[index] = attachment
                    break
            return httpx2.Response(200, json=attachment.to_dict())

        if method == "delete" and "/children/" in url and "/files/" in url:
            # The spec defines no DELETE on a child's files item; the service
            # answers 405.
            return httpx2.Response(405)

        # Handle PUT /documents/{entity_type_name}/{document_id} via the
        # fake's update_internal_document so child mutations exercise the
        # If-Match-aware code path without needing a real httpx2 client.
        if method == "put" and url.startswith("/documents/"):
            parts = url.strip("/").split("/")
            if len(parts) == 3:
                entity_type_name = parts[1]
                document_id = parts[2]
                body_payload = kwargs.get("json")
                if isinstance(body_payload, Mapping):
                    body = EnrichedDocument.from_dict(dict(body_payload))
                    updated = self._api.update_internal_document(
                        entity_type_name=entity_type_name,
                        document_id=document_id,
                        body=body,
                    )
                    return httpx2.Response(200, json=updated.to_dict())

        return httpx2.Response(
            404, json={"message": f"Unhandled fake request {method.upper()} {url}"}
        )


class FakeFoldersAPI:
    def __init__(self, api: FakeDatahubAPI) -> None:
        self._api = api

    def get_folder_item(self, **kwargs: Any) -> Folder:
        self._api.calls.append(("get_folder_item", kwargs))
        folder_path = kwargs["path"]
        folder_id = str(uuid4())
        return Folder.from_dict({
            "id": folder_id,
            "name": folder_path.rsplit("/", 1)[-1] or "visual-investigator",
            "links": [{"rel": "self", "uri": f"/folders/folders/{folder_id}"}],
        })

    async def get_folder_item_async(self, **kwargs: Any) -> Folder:
        self._api.calls.append(("get_folder_item_async", kwargs))
        return self.get_folder_item(**kwargs)


class FakeFilesAPI:
    def __init__(self, api: FakeDatahubAPI) -> None:
        self._api = api
        self._client = type(
            "GeneratedClient",
            (),
            {
                "get_httpx_client": lambda inner_self: FakeHTTPXClient(api),
                "get_async_httpx_client": lambda inner_self: FakeAsyncHTTPXClient(api),
            },
        )()

    def headers_for_file_detailed(self, **kwargs: Any) -> Response[Any]:
        self._api.calls.append(("headers_for_file_detailed", kwargs))
        return Response(
            status_code=HTTPStatus.OK,
            content=b"",
            headers={"ETag": '"file-etag-1"'},
            parsed=None,
        )

    def updated_file_content(self, **kwargs: Any) -> FileResource:
        self._api.calls.append(("updated_file_content", kwargs))
        body = kwargs["body"]
        file_id = kwargs["file_id"]
        self._api.attachment_contents[file_id] = body.file.payload
        for contents in self._api.child_attachment_contents.values():
            if file_id in contents:
                contents[file_id] = body.file.payload
        return FileResource.from_dict({
            "id": file_id,
            "name": file_id,
            "contentType": body.file.mime_type,
            "size": len(body.file.payload),
        })

    def delete_file_resource(self, **kwargs: Any) -> None:
        self._api.calls.append(("delete_file_resource", kwargs))
        self._api.attachment_contents.pop(kwargs["file_id"], None)
        for contents in self._api.child_attachment_contents.values():
            contents.pop(kwargs["file_id"], None)
        return None


def test_client_exposes_document_capability_and_nested_insights() -> None:
    client = SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        sync_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
        async_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
    )

    assert client.documents is not None
    assert client.alerts is not None


def test_client_propagates_upload_folder_defaults_to_documents() -> None:
    client = SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        upload_folder_path="/custom-upload-folder",
        upload_folder_uri="/folders/folders/fixed-folder",
        sync_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
        async_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
    )

    assert client.documents._upload_folder_path == "/custom-upload-folder"
    assert client.documents._upload_folder_uri == "/folders/folders/fixed-folder"


def test_document_history_manager_uses_summary_endpoint_and_requires_version() -> None:
    api = FakeDatahubAPI()
    documents = DocumentCollection(datahub_api=cast(Any, api))
    bound = documents.get(entity_type_name="investigation", document_id="1")

    assert bound is not None
    summary = bound.history.actions()
    field_history = bound.history.field("status", version=3)

    assert [item.action_id for item in summary] == ["action-1"]
    assert summary[0].action_type == "COMMENT_CREATE"
    assert field_history is not None
    assert field_history.field_name == "status"
    assert field_history.value == "status@3"
    assert field_history.version == 3
    assert (
        "get_action_history_summary_document",
        {
            "object_type_name": "investigation",
            "document_id": "1",
            "start": 0,
            "limit": 10,
            "sort_by": "createdAt:descending",
            "action_type": UNSET,
        },
    ) in api.calls
    assert (
        "get_document_field_value_history",
        {
            "object_type_name": "investigation",
            "document_id": "1",
            "field_name": "status",
            "version": 3,
        },
    ) in api.calls


def test_insight_models_round_trip_vi_aliases() -> None:
    insight = Insight.model_validate({
        "id": 7,
        "name": "Analyst Notes",
        "type": "NOTESHEET",
        "uxState": {"activeCellId": 8},
        "cells": [{"id": 8, "type": "RICHTEXT", "contents": "<p>Hello</p>"}],
    })

    assert insight.id == 7
    assert insight.ux_state == {"activeCellId": 8}
    assert insight.cells[0].type == "RICHTEXT"
    assert insight.model_dump(by_alias=True)["uxState"] == {"activeCellId": 8}


def test_field_values_are_read_through_fields_not_attributes() -> None:
    """A field name is not an attribute: ``doc.title`` raises and says where the value is."""
    document = client_document(FakeDatahubAPI())

    assert document.fields["title"] == "Before"
    assert document.get_field("title") == "Before"
    assert "title" not in dir(document)
    assert not hasattr(document, "title")
    with pytest.raises(AttributeError, match=r"'title' is a field.*\.fields\['title'\]") as caught:
        _ = document.title
    assert caught.value.name == "title"
    assert caught.value.obj is document
    with pytest.raises(AttributeError, match=r"no attribute 'titel'; read document fields"):
        _ = document.titel
    with pytest.raises(AttributeError) as private:
        _ = document._not_there
    assert str(private.value) == "'Document' object has no attribute '_not_there'"


def test_document_field_updates_are_explicit_and_nested_managers_still_work() -> None:
    api = FakeDatahubAPI(sheets=[_make_sheet(sheet_id=1, name="Notes")])
    document = client_document(api)

    assert document.fields["title"] == "Before"
    assert document.get_field("title") == "Before"

    with pytest.raises(AttributeError, match="not autosavable on Document"):
        document.title = "After"

    document.set_field("title", "After")
    document.comments.create(text="Analyst comment")
    created = document.insights.create(name="Fresh Notes")

    assert api.field_values["title"] == "After"
    assert document.require_field("title") == "After"
    assert len(document.comments.list()) == 1
    assert created.name == "Fresh Notes"
    assert [name for name, _kwargs in api.calls[:2]] == [
        "get_document",
        "get_stored_object_by_name",
    ]
    assert any(name == "create_document_comment" for name, _kwargs in api.calls)


def test_attachments_get_download_and_existing_methods_work() -> None:
    api = FakeDatahubAPI()
    attachment = AttachmentFile.from_dict({
        "id": "11111111-1111-1111-1111-111111111111",
        "name": "report.pdf",
        "location": "/files/11111111-1111-1111-1111-111111111111/content",
    })
    api.attachments = [attachment]
    api.attachment_contents[str(attachment.id)] = b"%PDF-1.7"
    document = client_document(api)

    listed = document.attachments.list()
    found = document.attachments.get(attachment_id=attachment.id)
    content = document.attachments.download(attachment_id=attachment.id)

    assert len(listed) == 1
    assert found is not None
    assert found.name == "report.pdf"
    assert content == b"%PDF-1.7"

    uploaded = document.attachments.upload(
        file=b"notes",
        name="notes.txt",
        content_type="text/plain",
    )
    document.attachments.delete(attachment_id=uploaded.id)

    assert [attachment.name for attachment in api.attachments] == ["report.pdf"]


def test_attachment_delete_retries_legacy_route_when_file_route_is_stale() -> None:
    api = FakeDatahubAPI()
    document = client_document(api)
    uploaded = document.attachments.upload(
        file=b"notes",
        name="notes.txt",
        content_type="text/plain",
    )

    class _RetryingDeleteClient(FakeHTTPXClient):
        def request(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:
            method = method.lower()
            if method == "delete" and url.startswith("/documents/") and "/files/" in url:
                return httpx2.Response(204)
            if method == "delete" and url.startswith("/documents/") and "/attachments/" in url:
                attachment_id = url.rsplit("/", 1)[-1]
                self._api.attachments = [
                    attachment
                    for attachment in self._api.attachments
                    if str(getattr(attachment, "id", "")) != attachment_id
                ]
                self._api.attachment_contents.pop(attachment_id, None)
                return httpx2.Response(204)
            return super().request(method, url, **kwargs)

    api._client = type(
        "GeneratedClient",
        (),
        {
            "raise_on_unexpected_status": False,
            "get_httpx_client": lambda inner_self: _RetryingDeleteClient(api),
        },
    )()

    document.attachments.delete(attachment_id=uploaded.id)

    assert document.attachments.list() == []


def test_attachment_delete_raises_when_server_reports_success_but_attachment_remains() -> None:
    api = FakeDatahubAPI()
    document = client_document(api)
    uploaded = document.attachments.upload(
        file=b"notes",
        name="notes.txt",
        content_type="text/plain",
    )

    class _NoopDeleteClient(FakeHTTPXClient):
        def request(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:
            method = method.lower()
            if method == "delete" and url.startswith("/documents/"):
                return httpx2.Response(204)
            return super().request(method, url, **kwargs)

    api._client = type(
        "GeneratedClient",
        (),
        {
            "raise_on_unexpected_status": False,
            "get_httpx_client": lambda inner_self: _NoopDeleteClient(api),
        },
    )()

    with pytest.raises(DocumentRuntimeError, match="attachment remained visible"):
        document.attachments.delete(attachment_id=uploaded.id)


def test_attachment_helpers_handle_missing_and_invalid_downloads() -> None:
    api = FakeDatahubAPI()
    attachment = AttachmentFile.from_dict({
        "id": "33333333-3333-3333-3333-333333333333",
        "name": "broken.bin",
    })
    api.attachments = [attachment]
    api.attachment_contents[str(attachment.id)] = {"not": "bytes"}
    document = client_document(api)

    assert document.attachments.get(attachment_id="missing") is None

    with pytest.raises(DocumentRuntimeError, match="was not found"):
        document.attachments.download(attachment_id="missing")

    with pytest.raises(DocumentRuntimeError, match="did not return binary content"):
        document.attachments.download(attachment_id=str(attachment.id))


def test_attachment_async_helpers_mirror_sync_behavior() -> None:
    api = FakeDatahubAPI()
    attachment = AttachmentFile.from_dict({
        "id": "44444444-4444-4444-4444-444444444444",
        "name": "evidence.csv",
    })
    api.attachments = [attachment]
    api.attachment_contents[str(attachment.id)] = b"id,value\n1,2\n"
    document = client_document(api)

    listed = asyncio.run(document.attachments.list_async())
    found = asyncio.run(document.attachments.get_async(attachment_id=attachment.id))
    content = asyncio.run(document.attachments.download_async(attachment_id=attachment.id))

    assert len(listed) == 1
    assert found is not None
    assert found.name == "evidence.csv"
    assert content == b"id,value\n1,2\n"


def test_image_helpers_on_document_and_child_document() -> None:
    child_type = EntityType(name="person_address", type_="MANAGED", parent_name="person")
    api = FakeDatahubAPI(
        entity_file_categories=[{"name": "profile-photo", "label": "Profile Photo"}],
        child_entity_types={"person_address": child_type},
    )
    document = client_document(api)

    image = document.images.upload(
        file=b"\x89PNG",
        name="photo.png",
        content_type="image/png",
        category="profile-photo",
    )
    child_runtime = ChildDocumentRuntime(
        datahub_api=cast(Any, api),
        parent_type="person",
        parent_id="parent-1",
        child_type="person_address",
        child_id="child-1",
        snapshot=PlainDocument.from_dict({"id": "child-1", "fieldValues": {}}),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
    )
    child = ChildDocument(child_runtime)
    api.field_values["person_address"] = [{"id": "child-1", "fieldValues": {}}]
    child_image = child.images.upload(
        file=b"\x89PNG",
        name="map.png",
        content_type="image/png",
    )

    assert document.images.get(attachment_id=image.id) is not None
    assert document.images.download(attachment_id=image.id) == b"\x89PNG"
    assert child.images.get(attachment_id=child_image.id) is not None
    assert child.images.download(attachment_id=child_image.id) == b"\x89PNG"


def test_image_helpers_reject_non_image_content() -> None:
    api = FakeDatahubAPI()
    document = client_document(api)

    with pytest.raises(DocumentRuntimeError, match="image content type"):
        document.images.upload(file=b"plain", name="notes.txt", content_type="text/plain")


def test_entity_type_metadata_helpers_and_field_serialization() -> None:
    entity_fields = [
        EntityTypeField(name="active_flg", data_type="BOOLEAN"),
        EntityTypeField(name="score_val", data_type="NUMERIC"),
        EntityTypeField(name="event_dttm", data_type="TIMESTAMP"),
        EntityTypeField(name="tags", data_type="STRING", allow_multiple_selections=True),
        EntityTypeField(name="system_field", data_type="STRING", system_reserved=True),
    ]
    child_type = EntityType(
        name="person_address",
        type_="MANAGED",
        parent_name="person",
        fields=[EntityTypeField(name="move_in_dt", data_type="DATE")],
    )
    child_type.additional_properties["fileCategories"] = [
        {"name": "address-image", "required": True, "allowMultiple": False}
    ]
    api = FakeDatahubAPI(
        entity_fields=entity_fields,
        entity_file_categories=[{"name": "profile-photo", "label": "Profile Photo"}],
        child_entity_types={"person_address": child_type},
    )
    config = EntityTypesService(datahub_api=cast(Any, api))

    entity_type = config.get(name="person")
    fields = config.fields(name="person")
    child_fields = config.child_fields(parent_name="person", child_name="person_address")

    assert entity_type is not None
    assert entity_type.name == "person"
    assert entity_type.mode == "MANAGED"
    assert "EntityType(" in repr(entity_type)
    assert set(fields) == {"active_flg", "score_val", "event_dttm", "tags"}
    assert "EntityFieldCatalog" in repr(fields)
    assert child_fields["move_in_dt"].data_type == "DATE"
    assert entity_type.image_categories["profile-photo"].label == "Profile Photo"
    assert entity_type.image_categories["profile-photo"].required is False
    assert entity_type.image_categories["profile-photo"].allow_multiple is False
    assert entity_type.child_entity_types[0].image_categories["address-image"].name == (
        "address-image"
    )
    assert entity_type.child_entity_types[0].image_categories["address-image"].required is True
    assert (
        entity_type.child_entity_types[0].image_categories["address-image"].allow_multiple is False
    )

    collection = DocumentCollection(datahub_api=cast(Any, api))
    created = collection.create(
        entity_type_name="person",
        field_values={
            "active_flg": 1,
            "score_val": 3.5,
            "event_dttm": datetime(2026, 3, 19, 8, 30, tzinfo=timezone.utc),
            "tags": ("a", "b"),
        },
    )
    created.update_fields(
        active_flg=False,
        event_dttm=datetime(2026, 3, 20, 9, 15, tzinfo=timezone.utc),
    )

    assert created.fields["active_flg"] is False
    assert created.fields["event_dttm"].startswith("2026-03-20T09:15:00")


def test_document_and_child_repr_are_compact_and_readable() -> None:
    api = FakeDatahubAPI(field_values={"title": "Case A", "status": "OPEN", "name": "Case A"})
    document = client_document(api)
    child_runtime = ChildDocumentRuntime(
        datahub_api=cast(Any, api),
        parent_type="person",
        parent_id="parent-1",
        child_type="person_address",
        child_id="child-1",
        snapshot=PlainDocument.from_dict({
            "id": "child-1",
            "fieldValues": {"name": "Home", "city": "Denver"},
        }),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
    )
    child = ChildDocument(child_runtime)

    assert "label='Case A'" in repr(document)
    assert "status='OPEN'" in repr(document)
    assert "child_type='person_address'" in repr(child)


def test_document_and_child_repr_print_no_personal_names() -> None:
    """A traceback or log line that reprs a person carries no name fields."""
    api = FakeDatahubAPI(
        field_values={
            "title": "Case 7",
            "status": "OPEN",
            "name": "Ada Lovelace",
            "first_name": "Ada",
            "last_name": "Lovelace",
        }
    )
    document = client_document(api)
    child = ChildDocument(
        ChildDocumentRuntime(
            datahub_api=cast(Any, api),
            parent_type="person",
            parent_id="parent-1",
            child_type="person_alias",
            child_id="child-1",
            snapshot=PlainDocument.from_dict({
                "id": "child-1",
                "fieldValues": {"title": "Alias", "name": "A. L.", "first_name": "Ada"},
            }),
            files_api=cast(Any, FakeFilesAPI(api)),
            folders_api=cast(Any, FakeFoldersAPI(api)),
        )
    )
    for text in (repr(document), repr(child)):
        assert "Lovelace" not in text
        assert "A. L." not in text
        assert "first_name" not in text
    assert "label='Case 7'" in repr(document)
    assert "status='OPEN'" in repr(document)
    assert "label='Alias'" in repr(child)
    assert document.document_id == "alert-1"
    assert document.document_type == "alerts"


def test_external_documents_raise_clear_mutation_errors() -> None:
    api = FakeDatahubAPI(entity_type_mode="SOURCE")
    document = client_document(api)

    assert document.fetch_entity_type_mode() == "SOURCE"

    with pytest.raises(AttributeError, match="not autosavable on Document"):
        document.title = "After"

    with pytest.raises(DocumentRuntimeError, match="SOURCE entity type"):
        document.update_fields(title="After")

    with pytest.raises(DocumentRuntimeError, match="SOURCE entity type"):
        document.delete()


def test_external_documents_allow_comments_and_attachments() -> None:
    api = FakeDatahubAPI(entity_type_mode="SOURCE")
    document = client_document(api)

    comments = document.comments.create(text="Allowed on source", category="GENERAL")
    attachment = document.attachments.upload(
        file=b"before",
        name="source-note.txt",
        content_type="text/plain",
    )
    downloaded = document.attachments.download(attachment_id=attachment.id)
    document.attachments.delete(attachment_id=attachment.id)

    assert len(comments) == 1
    assert comments[0].detail == "Allowed on source"
    assert downloaded == b"before"
    assert document.attachments.list() == []


def test_external_children_allow_image_lifecycle() -> None:
    api = FakeDatahubAPI(entity_type_mode="SOURCE")
    child_runtime = ChildDocumentRuntime(
        datahub_api=cast(Any, api),
        parent_type="person",
        parent_id="parent-1",
        child_type="person_address",
        child_id="child-1",
        snapshot=PlainDocument.from_dict({
            "id": "child-1",
            "fieldValues": {"name": "Home", "city": "Denver"},
        }),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
        entity_type_mode="SOURCE",
        parent_entity_type_mode="SOURCE",
    )
    child = ChildDocument(child_runtime)
    api.field_values["person_address"] = [{"id": "child-1", "fieldValues": {}}]

    image = child.images.upload(
        file=b"\x89PNG\r\n\x1a\npayload",
        name="source.png",
        content_type="image/png",
    )
    downloaded = child.images.download(attachment_id=image.id)
    child.images.delete(attachment_id=image.id)

    assert downloaded == b"\x89PNG\r\n\x1a\npayload"
    assert child.images.list() == []


def test_bound_insight_object_autosaves_and_cell_mutations() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=11,
                name="Analyst Notes",
                uxState={"expanded": False},
                cells=[{"id": 12, "type": "TEXT", "contents": "<p>before</p>"}],
            )
        ]
    )
    document = client_document(api)
    insight = document.insights.get(insight_id=11)

    assert insight is not None

    with pytest.raises(AttributeError, match="not autosavable on InsightHandle"):
        insight.name = "Renamed Notes"

    insight.update(name="Renamed Notes")
    insight.add_cell(InsightCell(type="TEXT", contents="<p>new</p>"))
    rendered = insight.to_text()
    markdown = insight.to_markdown()

    assert api.sheets[0].name == "Renamed Notes"
    assert len(cast(list[Any], api.sheets[0].cells)) == 2
    assert "<p>before</p>" in rendered
    assert "<p>new</p>" in rendered
    assert markdown.strip() == "# Renamed Notes\n\nbefore\n\nnew"
    assert "<p>" not in markdown


def test_insight_add_cell_appends_below_highest_existing_row() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=13,
                name="Analyst Notes",
                uxState={
                    "cellLayout": [
                        {"row": 0, "position": 0, "width": 960},
                        {"row": 4, "position": 0, "width": 960},
                    ]
                },
                cells=[
                    {
                        "id": 14,
                        "type": "TEXT",
                        "contents": "<p>first</p>",
                        "row": 0,
                        "position": 0,
                    },
                    {
                        "id": 15,
                        "type": "TEXT",
                        "contents": "<p>second</p>",
                        "row": 4,
                        "position": 0,
                    },
                ],
            )
        ]
    )
    document = client_document(api)
    insight = document.insights.get(insight_id=13)

    assert insight is not None

    added = insight.add_cell(InsightCell.text("<p>new</p>"))

    assert added is insight
    payload = api.sheets[0].to_dict()
    assert payload["cells"][2]["row"] == 5
    assert payload["cells"][2]["position"] == 0
    assert payload["cells"][2]["height"] == 0
    assert payload["cells"][2]["width"] == 0
    assert payload["uxState"]["cellLayout"][2]["row"] == 5
    assert payload["uxState"]["cellLayout"][2]["position"] == 0


def test_typed_insight_cells_support_builders_updates_and_round_trip_extras() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=21,
                name="Analyst Notes",
                cells=[
                    {
                        "id": 22,
                        "type": "TEXT",
                        "contents": "<p>before</p>",
                        "metadata": {"theme": "primary"},
                    }
                ],
                uxState={"expanded": False},
            )
        ]
    )
    document = client_document(api)
    insight = document.insights.get(insight_id=21)

    assert insight is not None

    first = insight.cells.get(cell_id=22)
    assert first is not None
    assert isinstance(first, TextInsightCellHandle)
    assert first.payload["metadata"] == {"theme": "primary"}

    with pytest.raises(AttributeError, match="not autosavable on TextInsightCellHandle"):
        first.width = 6
    first.update(width=6)
    text_cell = insight.cells.add_text(contents="<p>second</p>", height=4)
    image_cell = insight.cells.add_image(contents=b"\x89PNG\r\n\x1a\npayload", width=5)
    network_cell = insight.cells.add_network(
        contents={"nodes": [{"id": "n1"}]},
        result={"networkData": {"links": [], "nodes": {"node-1": {"id": "node-1"}}, "numNodes": 1}},
        width=8,
    )
    moved = insight.cells.move(cell_id=text_cell.id or 0, position=0)
    insight.cells.remove(cell_id=image_cell.id or 0)

    payload = api.sheets[0].to_dict()

    assert moved.id == text_cell.id
    assert isinstance(network_cell, NetworkInsightCellHandle)
    assert payload["cells"][0]["contents"] == "<p>second</p>"
    assert payload["cells"][1]["metadata"] == {"theme": "primary"}
    assert payload["cells"][1]["width"] == 6
    assert payload["cells"][2]["type"] == "STATIC"
    assert payload["cells"][2]["visualizationType"] == "Network"
    assert payload["cells"][2]["result"]["networkData"]["numNodes"] == 1
    assert len(payload["cells"]) == 3


def test_insight_cells_update_accepts_replacement_cell_and_preserves_layout() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=211,
                name="Replace Cell",
                cells=[
                    {
                        "id": 212,
                        "type": "TEXT",
                        "contents": "<p>before</p>",
                        "row": 3,
                        "position": 1,
                        "height": 4,
                        "width": 5,
                    }
                ],
            )
        ]
    )
    insight = client_document(api).insights.get(insight_id=211)

    assert insight is not None

    updated = insight.cells.update(
        cell_id=212,
        cell=InsightCell.text("after"),
    )

    assert isinstance(updated, TextInsightCellHandle)
    assert updated.contents == "after"
    assert updated.row == 3
    assert updated.position == 1
    assert updated.height == 4
    assert updated.width == 5

    payload = api.sheets[0].to_dict()
    assert payload["cells"][0]["contents"] == "after"
    assert payload["cells"][0]["row"] == 3
    assert payload["cells"][0]["position"] == 1


def test_sheet_update_writes_snake_case_keys_under_their_wire_names() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(sheet_id=11, name="Findings", tab_order=0),
            _make_sheet(sheet_id=41, name="Canvas", type_="WORKSHEET", tab_order=1),
        ]
    )
    document = client_document(api)

    document.insights.get(insight_id=11).update(tab_order=5, ux_state={"x": 1})
    document.workspaces.get(workspace_id=41).update(json_layout='{"mode":"grid"}')

    insight = api.sheets[0].to_dict()
    assert (insight["tabOrder"], insight["uxState"]) == (5, {"x": 1})
    assert not {"tab_order", "ux_state"} & set(insight)
    workspace = api.sheets[1].to_dict()
    assert workspace["jsonLayout"] == '{"mode":"grid"}'
    assert "json_layout" not in workspace


def test_insight_cell_remove_aliases_remove_cells() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=213,
                name="Delete Cell",
                cells=[
                    {"id": 214, "type": "TEXT", "contents": "<p>first</p>"},
                    {"id": 215, "type": "TEXT", "contents": "<p>second</p>"},
                ],
            )
        ]
    )
    insight = client_document(api).insights.get(insight_id=213)

    assert insight is not None

    first = insight.cells.get(cell_id=214)
    assert first is not None

    first.remove()
    insight.cells.remove(cell_id=215)

    payload = api.sheets[0].to_dict()
    assert payload["cells"] == []


def test_insight_cell_creation_helpers_expose_explicit_layout_parameters() -> None:
    api = FakeDatahubAPI(sheets=[_make_sheet(sheet_id=60, name="Layout Parameters")])
    insight = client_document(api).insights.get(insight_id=60)

    assert insight is not None

    methods = [
        insight.cells.add_text,
        insight.cells.add_image,
        insight.cells.add_table,
        insight.cells.add_table_from_documents,
        insight.cells.add_summary,
        insight.cells.add_summary_from_documents,
        insight.cells.add_map,
        insight.cells.add_map_from_documents,
        insight.cells.add_timeline,
        insight.cells.add_timeline_from_documents,
        insight.cells.add_network,
        insight.cells.add_network_from_documents,
        insight.cells.add_text_analytics,
    ]

    for method in methods:
        signature = inspect.signature(method)
        assert "row" in signature.parameters
        assert "position" in signature.parameters
        assert "height" in signature.parameters
        assert "width" in signature.parameters


def test_insight_cell_builders_expose_explicit_layout_parameters() -> None:
    methods = [
        InsightCell.text,
        InsightCell.image,
        InsightCell.table,
        InsightCell.table_from_documents,
        InsightCell.summary,
        InsightCell.summary_from_documents,
        InsightCell.map,
        InsightCell.map_from_documents,
        InsightCell.timeline,
        InsightCell.timeline_from_documents,
        InsightCell.network,
        InsightCell.network_from_documents,
        InsightCell.text_analytics,
    ]

    for method in methods:
        signature = inspect.signature(method)
        assert "row" in signature.parameters
        assert "position" in signature.parameters
        assert "height" in signature.parameters
        assert "width" in signature.parameters


def test_new_insight_cells_append_below_existing_content_and_accept_explicit_layout() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=61,
                name="Layout Notes",
                cells=[
                    {
                        "id": 62,
                        "type": "TEXT",
                        "contents": "<p>first</p>",
                        "row": 0,
                        "position": 0,
                        "height": 1,
                        "width": 6,
                    },
                    {
                        "id": 63,
                        "type": "TEXT",
                        "contents": "<p>second</p>",
                        "row": 1,
                        "position": 0,
                        "height": 1,
                        "width": 6,
                    },
                ],
            )
        ]
    )
    insight = client_document(api).insights.get(insight_id=61)

    assert insight is not None

    appended = insight.cells.add_text(contents="<p>third</p>")
    explicit = insight.cells.add_image(
        contents="/documents/alerts/alert-1/files/123/content",
        row=1,
        position=1,
        height=4,
        width=5,
    )

    assert appended.id is not None
    assert appended.payload["row"] == 2
    assert appended.payload["position"] == 0
    assert appended.payload["height"] == 0
    assert appended.payload["width"] == 0

    assert explicit.id is not None
    assert explicit.payload["row"] == 1
    assert explicit.payload["position"] == 1
    assert explicit.payload["height"] == 4
    assert explicit.payload["width"] == 5


def test_insight_cell_handles_expose_grid_layout_fields() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=64,
                name="Handle Layout",
                cells=[
                    {
                        "id": 65,
                        "type": "TEXT",
                        "contents": "<p>first</p>",
                        "row": 3,
                        "position": 2,
                        "height": 4,
                        "width": 5,
                        "version": 7,
                    }
                ],
            )
        ]
    )
    insight = client_document(api).insights.get(insight_id=64)

    assert insight is not None

    cell = insight.cells.get(cell_id=65)
    assert cell is not None
    assert isinstance(cell, TextInsightCellHandle)
    assert cell.row == 3
    assert cell.position == 2
    assert cell.height == 4
    assert cell.width == 5
    assert cell.version == 7
    assert repr(cell) == "TextInsightCellHandle(id=65, type='TEXT', row=3, position=2)"


def test_new_table_cells_append_below_existing_layout_and_sync_ux_state() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=66,
                name="Table Layout",
                uxState={
                    "cellLayout": [
                        {"row": 0, "position": 0, "width": 960},
                        {"row": 1, "position": 0, "width": 960},
                    ]
                },
                cells=[
                    {
                        "id": 67,
                        "type": "TEXT",
                        "contents": "<p>first</p>",
                        "row": 0,
                        "position": 0,
                        "height": 1,
                        "width": 6,
                    },
                    {
                        "id": 68,
                        "type": "TEXT",
                        "contents": "<p>second</p>",
                        "row": 1,
                        "position": 0,
                        "height": 1,
                        "width": 6,
                    },
                ],
            )
        ]
    )
    insight = client_document(api).insights.get(insight_id=66)

    assert insight is not None

    table = insight.cells.add_table(
        result={"tableResults": {"hits": {"hitCount": 0}, "results": []}}
    )

    assert table.row == 2
    assert table.position == 0
    payload = api.sheets[0].to_dict()
    assert payload["cells"][2]["row"] == 2
    assert payload["cells"][2]["position"] == 0
    assert payload["uxState"]["cellLayout"][2]["row"] == 2
    assert payload["uxState"]["cellLayout"][2]["position"] == 0


def test_add_image_uploads_local_path_in_background(tmp_path: Any) -> None:
    api = FakeDatahubAPI(sheets=[_make_sheet(sheet_id=69, name="Image Notes")])
    insight = client_document(api).insights.get(insight_id=69)

    assert insight is not None

    image_path = tmp_path / "evidence.png"
    image_path.write_bytes(b"\x89PNG\r\n\x1a\npayload")

    image_cell = insight.cells.add_image(contents=str(image_path), width=5, height=4)

    assert image_cell.id is not None
    payload = api.sheets[0].to_dict()
    created = payload["cells"][0]
    assert created["type"] == "IMAGE"
    assert created["width"] == 5
    assert created["height"] == 4
    assert created["image"].startswith("/svi-datahub/documents/alerts/alert-1/files/")
    assert created["image"].endswith("/content")
    assert created["annotations"]["imageName"] == "evidence.png"
    assert len(api.attachments) == 1
    assert getattr(api.attachments[0], "name", None) == "evidence.png"


def test_add_image_uploads_image_bytes_in_background() -> None:
    api = FakeDatahubAPI(sheets=[_make_sheet(sheet_id=70, name="Image Notes")])
    insight = client_document(api).insights.get(insight_id=70)

    assert insight is not None

    image_cell = insight.cells.add_image(contents=b"\x89PNG\r\n\x1a\npayload", width=6)

    assert image_cell.id is not None
    payload = api.sheets[0].to_dict()
    created = payload["cells"][0]
    assert created["type"] == "IMAGE"
    assert created["width"] == 6
    assert created["image"].startswith("/svi-datahub/documents/alerts/alert-1/files/")
    assert created["image"].endswith("/content")
    assert created["annotations"]["imageName"] == "insight-image.png"
    assert len(api.attachments) == 1
    assert getattr(api.attachments[0], "name", None) == "insight-image.png"
    assert getattr(api.attachments[0], "type_", None) == "image/png"


def test_add_image_rejects_missing_local_path_strings() -> None:
    api = FakeDatahubAPI(sheets=[_make_sheet(sheet_id=71, name="Image Notes")])
    insight = client_document(api).insights.get(insight_id=71)

    assert insight is not None

    with pytest.raises(DocumentRuntimeError, match="Local image path .* was not found"):
        insight.cells.add_image(contents="definitely-missing-image-sdk-test.png", width=6)


def test_add_image_accepts_existing_document_image_locations_without_upload() -> None:
    api = FakeDatahubAPI(sheets=[_make_sheet(sheet_id=72, name="Image Notes")])
    insight = client_document(api).insights.get(insight_id=72)

    assert insight is not None

    image_cell = insight.cells.add_image(
        contents="/documents/alerts/alert-1/files/123/content",
        width=6,
    )

    assert image_cell.id is not None
    payload = api.sheets[0].to_dict()
    created = payload["cells"][0]
    assert created["type"] == "IMAGE"
    assert created["image"] == "/documents/alerts/alert-1/files/123/content"
    assert api.attachments == []


@pytest.mark.parametrize(
    "source",
    [
        "https://cdn.example.test/evidence.png",
        "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4//8/AwAI/AL+Xk08WQAAAABJRU5ErkJggg==",
    ],
)
def test_add_image_accepts_url_like_sources_without_upload(source: str) -> None:
    api = FakeDatahubAPI(sheets=[_make_sheet(sheet_id=73, name="Image Notes")])
    insight = client_document(api).insights.get(insight_id=73)

    assert insight is not None

    image_cell = insight.cells.add_image(contents=source, width=6)

    assert image_cell.id is not None
    payload = api.sheets[0].to_dict()
    created = payload["cells"][0]
    assert created["type"] == "IMAGE"
    assert created["image"] == source
    assert api.attachments == []


def test_insight_cell_builders_preserve_explicit_layout_values() -> None:
    text = InsightCell.text("hello", row=2, position=1, height=3, width=4)
    image = InsightCell.image({"src": "image.png"}, row=1, position=0, height=6, width=7)

    assert text.row == 2
    assert text.position == 1
    assert text.height == 3
    assert text.width == 4
    assert image.row == 1
    assert image.position == 0
    assert image.height == 6
    assert image.width == 7


def test_insight_to_markdown_renders_images_with_embed_and_placeholder() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=31,
                name="Image Notes",
                cells=[
                    {
                        "id": 32,
                        "type": "IMAGE",
                        "contents": {
                            "src": "image.png",
                            "alt": "Evidence diagram",
                            "title": "Capture",
                        },
                    },
                    {
                        "id": 33,
                        "type": "IMAGE",
                        "contents": {"label": "Missing image", "category": "evidence"},
                    },
                    {
                        "id": 34,
                        "type": "IMAGE",
                        "image": "/documents/alerts/alert-1/files/123/content",
                    },
                ],
            )
        ]
    )
    document = client_document(api)
    insight = document.insights.get(insight_id=31)

    assert insight is not None

    markdown = insight.to_markdown()

    assert "[INSIGHT CELL" not in markdown
    assert "![Evidence diagram](image.png)" in markdown
    assert "_Image cell_" in markdown
    assert "- label: Missing image" in markdown
    assert "- category: evidence" in markdown
    assert (
        "![Insight image](https://viya.example.test/svi-datahub/documents/alerts/alert-1/files/123/content)"
        in markdown
    )


def test_insight_to_markdown_can_include_llm_friendly_cell_markers() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=35,
                name="Marker Notes",
                cells=[
                    {"id": 36, "type": "TEXT", "contents": "<p>Hello</p>"},
                    {"id": 37, "type": "TEXT", "contents": "<p>World</p>"},
                ],
            )
        ]
    )
    insight = client_document(api).insights.get(insight_id=35)

    assert insight is not None

    markdown = insight.to_markdown(include_cell_headings=True)

    assert "[INSIGHT CELL 1 START | Text Cell]" in markdown
    assert "[INSIGHT CELL 1 END]" in markdown
    assert "[INSIGHT CELL 2 START | Text Cell]" in markdown
    assert "[INSIGHT CELL 2 END]" in markdown


def test_insight_to_markdown_renders_table_and_summary_cells() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=41,
                name="Structured Notes",
                cells=[
                    {
                        "id": 42,
                        "type": "STATIC",
                        "visualizationType": "Table",
                        "result": {
                            "tableResults": {
                                "hits": {"hitCount": 2},
                                "table": {
                                    "columnHeadings": [
                                        {"field": "_label", "label": "Label", "type": "text"},
                                        {"field": "score", "label": "Score", "type": "integer"},
                                    ],
                                    "data": [
                                        {"id": "row-1", "_label": "Alert A", "score": 10},
                                        {"id": "row-2", "_label": "Alert B", "score": 20},
                                    ],
                                },
                            }
                        },
                    },
                    {
                        "id": 43,
                        "type": "STATIC",
                        "visualizationType": "Summary",
                        "result": {
                            "summary": {
                                "hitCount": 1,
                                "results": [
                                    {
                                        "id": "alert-1",
                                        "label": "Alert A",
                                        "typeLabel": "Alert",
                                        "fields": [
                                            {
                                                "name": "Status",
                                                "fieldName": "status",
                                                "formattedValue": "Open",
                                            },
                                            {
                                                "name": "Score",
                                                "fieldName": "score",
                                                "value": 10,
                                            },
                                        ],
                                    }
                                ],
                            }
                        },
                    },
                ],
            )
        ]
    )
    document = client_document(api)
    insight = document.insights.get(insight_id=41)

    assert insight is not None

    markdown = insight.to_markdown()

    assert "_2 hits • 2 rows_" in markdown
    assert "| Label | Score |" in markdown
    assert "| Alert A | 10 |" in markdown
    assert "- Alert A (Alert): Status: Open; Score: 10" in markdown


def test_insight_to_markdown_renders_mixed_visualization_cells_and_unknown_payloads() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=51,
                name="Mixed Notes",
                cells=[
                    {
                        "id": 52,
                        "type": "STATIC",
                        "visualizationType": "Map",
                        "result": {
                            "tileProvider": "SAS Open Street Map",
                            "initialView": {"viewCoordinates": [[-105.0, 39.7], [-104.9, 39.8]]},
                            "mapResults": {
                                "featureCount": 1,
                                "eventCount": 2,
                                "features": {
                                    "features": [
                                        {
                                            "uuid": "feature-1",
                                            "geometry": {
                                                "type": "Point",
                                                "coordinates": [-105.0, 39.7],
                                            },
                                            "properties": {"eventCount": 2},
                                        }
                                    ]
                                },
                            },
                        },
                    },
                    {
                        "id": 53,
                        "type": "STATIC",
                        "visualizationType": "Timeline",
                        "result": {
                            "timelineResults": {
                                "eventCount": 2,
                                "swimLaneEntries": [
                                    {
                                        "startTimestamp": "2024-01-01T00:00:00Z",
                                        "eventLabel": "Created",
                                        "group": "Case A",
                                    }
                                ],
                            },
                            "timelineViewRange": {
                                "start": "2024-01-01T00:00:00Z",
                                "end": "2024-01-31T23:59:59Z",
                            },
                        },
                    },
                    {
                        "id": 54,
                        "type": "STATIC",
                        "visualizationType": "Network",
                        "result": {
                            "networkData": {
                                "numNodes": 2,
                                "nodes": {
                                    "person-1": {
                                        "id": "person-1",
                                        "label": "Alice",
                                        "typeLabel": "Person",
                                    },
                                    "org-1": {
                                        "id": "org-1",
                                        "label": "Acme",
                                        "typeLabel": "Organisation",
                                    },
                                },
                                "links": [
                                    {
                                        "source": "person-1",
                                        "target": "org-1",
                                        "label": "Works For",
                                    }
                                ],
                            },
                            "zoomLevel": 1,
                        },
                    },
                    {
                        "id": 55,
                        "type": "STATIC",
                        "visualizationType": "TextAnalytics",
                        "result": {
                            "topics": [{"label": "risk", "score": 0.9}],
                            "sentiment": "negative",
                        },
                    },
                    {
                        "id": 56,
                        "type": "STATIC",
                        "contents": {"foo": "bar"},
                    },
                ],
            )
        ]
    )
    document = client_document(api)
    insight = document.insights.get(insight_id=51)

    assert insight is not None

    markdown = insight.to_markdown()

    assert "_1 features • 2 events • SAS Open Street Map • view set_" in markdown
    assert "- Point (2 events) [feature-1] @ 39.7, -105.0" in markdown
    assert "_2 events • 2024-01-01T00:00:00Z -> 2024-01-31T23:59:59Z_" in markdown
    assert "- 2024-01-01T00:00:00Z - Created - Case A" in markdown
    assert "_2 nodes • 1 links • zoom 1_" in markdown
    assert "- Alice (Person)" in markdown
    assert "- Alice -> Acme: Works For" in markdown
    assert "- **sentiment**: negative" in markdown
    assert "- **topics**:" in markdown
    assert "- **label**: risk" in markdown
    assert "_Unsupported insight cell_" in markdown
    assert "```json" in markdown
    assert '"foo": "bar"' in markdown


def test_insight_models_and_handles_parse_all_known_visualization_variants() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=71,
                name="Insight Mix",
                cells=[
                    {"id": 72, "type": "TEXT", "contents": "<p>hello</p>"},
                    {
                        "id": 73,
                        "type": "STATIC",
                        "visualizationType": "Table",
                        "result": {
                            "tableResults": {
                                "hitCount": 1,
                                "table": {
                                    "columnHeadings": [
                                        {"field": "_label", "label": "Label", "type": "text"}
                                    ],
                                    "data": [
                                        {
                                            "id": "4073",
                                            "_label": "JBJA78588222548726",
                                            "selected": False,
                                            "summaryType": "object",
                                            "typeLabel": "Account",
                                        }
                                    ],
                                },
                            }
                        },
                    },
                    {
                        "id": 74,
                        "type": "STATIC",
                        "visualizationType": "Summary",
                        "result": {
                            "summary": {
                                "hitCount": 1,
                                "results": [
                                    {
                                        "id": "4074",
                                        "label": "XLNX99801294394729",
                                        "fields": [
                                            {
                                                "fieldName": "iban",
                                                "formattedValue": "US94UXWK05959121245435",
                                                "type": "text",
                                            }
                                        ],
                                    }
                                ],
                            }
                        },
                    },
                    {
                        "id": 75,
                        "type": "STATIC",
                        "visualizationType": "Map",
                        "result": {
                            "initialView": {"viewCoordinates": [[35.8, -78.65], [35.7, -78.64]]},
                            "mapResults": {
                                "featureCount": 1,
                                "features": {
                                    "type": "FeatureCollection",
                                    "features": [
                                        {
                                            "type": "Feature",
                                            "geometry": {
                                                "type": "Point",
                                                "coordinates": [-78.65, 35.8],
                                            },
                                            "properties": {
                                                "eventCount": 1,
                                                "events": [
                                                    {
                                                        "objectId": "11349",
                                                        "objectType": "location",
                                                    }
                                                ],
                                            },
                                        }
                                    ],
                                },
                            },
                            "tileProvider": "SAS Open Street Map",
                            "zoom": 18,
                        },
                    },
                    {
                        "id": 76,
                        "type": "STATIC",
                        "visualizationType": "Timeline",
                        "result": {
                            "timelineResults": {
                                "eventCount": 1,
                                "swimLaneEntries": [
                                    {
                                        "eventId": "alerts#1#0#0",
                                        "eventCategory": "Alert Created",
                                        "startTimestamp": "2026-02-27T17:26:38.518Z",
                                    }
                                ],
                                "swimLanes": [
                                    {
                                        "id": "alerts#1",
                                        "label": "Alert 1",
                                        "objectId": "1",
                                        "objectType": "alerts",
                                    }
                                ],
                            },
                            "timelineViewRange": {
                                "start": "2026-02-27T17:26:38.516Z",
                                "end": "2026-02-27T17:26:38.518Z",
                            },
                        },
                    },
                    {
                        "id": 77,
                        "type": "STATIC",
                        "visualizationType": "Network",
                        "result": {
                            "networkData": {
                                "links": [
                                    {
                                        "id": "relationship-1",
                                        "source": "alerts~1",
                                        "target": "supplier~S-1",
                                    }
                                ],
                                "nodes": {
                                    "alerts~1": {
                                        "id": "alerts~1",
                                        "type": "alerts",
                                        "x": 1,
                                        "y": 2,
                                    },
                                    "supplier~S-1": {
                                        "id": "supplier~S-1",
                                        "type": "supplier",
                                        "x": 3,
                                        "y": 4,
                                    },
                                },
                                "numNodes": 2,
                            },
                            "zoomLevel": 1,
                        },
                    },
                    {
                        "id": 78,
                        "type": "STATIC",
                        "visualizationType": "TextAnalytics",
                        "result": {"topics": [{"label": "supplier risk"}]},
                    },
                    {
                        "id": 79,
                        "type": "LIVE",
                        "visualizationType": "Map",
                        "documents": [
                            {
                                "type": "location",
                                "id": "11349",
                                "uniqueId": "location#11349",
                            }
                        ],
                        "result": {
                            "mapResults": {
                                "featureCount": 1,
                                "features": {"type": "FeatureCollection", "features": []},
                            },
                            "tileProvider": "ESRI World Imagery",
                            "zoom": 18,
                        },
                    },
                    {
                        "id": 80,
                        "type": "LIVE",
                        "visualizationType": "Network",
                        "documents": [
                            {
                                "type": "alerts",
                                "id": "alert-1",
                                "uniqueId": "alerts#alert-1",
                            }
                        ],
                        "networkData": {
                            "links": [
                                {
                                    "id": "relationship-1",
                                    "source": "alerts~alert-1",
                                    "target": "supplier~S-1",
                                }
                            ],
                            "nodes": {
                                "alerts~alert-1": {
                                    "id": "alerts~alert-1",
                                    "type": "alerts",
                                    "x": 1,
                                    "y": 2,
                                }
                            },
                            "numNodes": 1,
                        },
                    },
                ],
            )
        ]
    )
    document = client_document(api)
    insight_handle = document.insights.get(insight_id=71)

    assert insight_handle is not None

    handles = insight_handle.cells.list()

    assert isinstance(handles[0], TextInsightCellHandle)
    assert isinstance(handles[1], TableInsightCellHandle)
    assert isinstance(handles[2], SummaryInsightCellHandle)
    assert isinstance(handles[3], MapInsightCellHandle)
    assert isinstance(handles[4], TimelineInsightCellHandle)
    assert isinstance(handles[5], NetworkInsightCellHandle)
    assert isinstance(handles[6], TextAnalyticsInsightCellHandle)
    assert isinstance(handles[7], MapInsightCellHandle)
    assert isinstance(handles[8], NetworkInsightCellHandle)
    assert handles[1].table_result is not None
    assert handles[1].table_result.table is not None
    assert handles[1].table_result.table.data[0].id == "4073"
    assert handles[2].summary_result is not None
    assert handles[2].summary_result.results[0].label == "XLNX99801294394729"
    assert handles[3].map_result is not None
    assert handles[3].tile_provider == "SAS Open Street Map"
    assert handles[4].timeline_result is not None
    assert handles[4].timeline_view_range is not None
    assert handles[5].network_data is not None
    assert len(handles[5].nodes) == 2
    assert handles[6].result is not None
    assert handles[7].tile_provider == "ESRI World Imagery"
    assert handles[8].network_data is not None
    assert len(handles[8].links) == 1


def test_insight_create_and_builders_preserve_typed_cells_and_compatibility() -> None:
    insight = InsightCreate(
        name="Typed Builders",
        cells=[
            InsightCell(type="TEXT", contents="<p>legacy</p>"),
            cast(
                Any,
                {
                    "type": "STATIC",
                    "visualizationType": "Table",
                    "result": {"tableResults": {"hits": {"hitCount": 1}}},
                },
            ),
            InsightCell.summary(result={"summary": {"hitCount": 1}}),
            InsightCell.map(result={"mapResults": {"featureCount": 0}}),
            InsightCell.timeline(result={"timelineResults": {"eventCount": 0}}),
            InsightCell.network(result={"networkData": {"links": [], "nodes": {}, "numNodes": 0}}),
            InsightCell.text_analytics(result={"topics": [{"label": "risk"}]}),
        ],
    )

    assert isinstance(insight.cells[0], TextInsightCell)
    assert isinstance(insight.cells[1], TableCell)
    assert isinstance(insight.cells[2], SummaryCell)
    assert isinstance(insight.cells[3], MapCell)
    assert isinstance(insight.cells[4], TimelineCell)
    assert isinstance(insight.cells[5], NetworkCell)
    assert isinstance(insight.cells[6], TextAnalyticsCell)
    assert insight.cells[1].table_result is not None
    assert insight.cells[1].table_result.hits is not None
    assert insight.cells[1].table_result.hits.hit_count == 1


def test_table_from_documents_builds_same_type_table_with_inferred_labels() -> None:
    api = FakeDatahubAPI(
        field_values={
            "title": "Example alert",
            "curr_score_val": 999,
            "alert_status_id.label": "Active",
        },
        entity_fields=[
            EntityTypeField(name="curr_score_val", label="Score", data_type="INTEGER"),
            EntityTypeField(name="alert_status_id", label="Alert status", data_type="STRING"),
        ],
    )
    record = client_document(api)

    cell = InsightCell.table_from_documents(
        documents=[record],
        columns=[
            "_label",
            "curr_score_val",
            "alert_status_id.label",
            TableColumn.integer("_attachments_count", label="Attachments"),
        ],
    )

    assert isinstance(cell, TableCell)
    assert cell.table_result is not None
    assert cell.table_result.table is not None
    assert [heading.field for heading in cell.table_result.table.column_headings] == [
        "_label",
        "curr_score_val",
        "alert_status_id.label",
        "_attachments_count",
    ]
    assert [heading.label for heading in cell.table_result.table.column_headings] == [
        "Label",
        "Score",
        "Alert status",
        "Attachments",
    ]
    assert [heading.type for heading in cell.table_result.table.column_headings] == [
        "text",
        "integer",
        "text",
        "integer",
    ]
    row = cell.table_result.table.data[0].model_dump(by_alias=True)
    assert row["_label"] == "Example alert"
    assert row["curr_score_val"] == 999
    assert row["alert_status_id.label"] == "Active"
    assert row["_attachments_count"] is None
    assert row["summaryType"] == "object"
    assert row["selected"] is False


def test_table_from_documents_mixed_types_only_uses_type_label_and_id() -> None:
    cell = InsightCell.table_from_documents(
        documents=[
            {
                "type": "alerts",
                "id": "alert-1",
                "displayLabel": "Example alert",
                "fieldValues": {"curr_score_val": 999},
            },
            {
                "type": "supplier",
                "id": "supplier-1",
                "displayLabel": "Example supplier",
                "fieldValues": {"curr_score_val": 123},
            },
        ],
        columns=["curr_score_val", "_label"],
    )

    assert isinstance(cell, TableCell)
    assert cell.table_result is not None
    assert cell.table_result.table is not None
    assert [heading.field for heading in cell.table_result.table.column_headings] == [
        "type",
        "label",
        "id",
    ]
    first_row = cell.table_result.table.data[0].model_dump(by_alias=True)
    second_row = cell.table_result.table.data[1].model_dump(by_alias=True)
    assert first_row["type"] == "alerts"
    assert first_row["label"] == "Example alert"
    assert first_row["id"] == "alert-1"
    assert "curr_score_val" not in first_row
    assert second_row["type"] == "supplier"
    assert second_row["label"] == "Example supplier"
    assert second_row["id"] == "supplier-1"


def test_table_from_documents_builds_plain_tables_and_supports_manual_escape_hatch() -> None:
    api = FakeDatahubAPI(field_values={"title": "Example alert"})
    record = client_document(api)

    table_cell = InsightCell.table_from_documents(
        documents=[record],
        columns=["_label"],
    )

    assert isinstance(table_cell, TableCell)
    assert table_cell.type == "STATIC"
    assert table_cell.table_result is not None
    assert table_cell.table_result.table is not None
    assert table_cell.table_result.table.data[0].id == "alert-1"

    manual_cell = InsightCell.table(result={"tableResults": {"hits": {"hitCount": 1}}})
    assert isinstance(manual_cell, TableCell)
    assert manual_cell.table_result is not None
    assert manual_cell.table_result.hits is not None
    assert manual_cell.table_result.hits.hit_count == 1

    with pytest.raises(ValueError, match="Do not combine documents/columns with result"):
        InsightCell.table_from_documents(
            documents=[record],
            columns=["_label"],
            result={"tableResults": {"hits": {"hitCount": 1}}},
        )


def test_add_table_from_documents_builds_bound_cell_payload() -> None:
    api = FakeDatahubAPI(
        sheets=[_make_sheet(sheet_id=71, name="Notebook Insight")],
        field_values={
            "title": "Example alert",
            "curr_score_val": 999,
        },
        entity_fields=[
            EntityTypeField(name="curr_score_val", label="Score", data_type="INTEGER"),
        ],
    )
    record = client_document(api)
    insight = record.insights.get(insight_id=71)

    assert insight is not None

    table_cell = insight.cells.add_table_from_documents(
        documents=[record],
        columns=[
            "_label",
            ("curr_score_val", "Alert score"),
        ],
        width=8,
    )

    assert isinstance(table_cell, TableInsightCellHandle)
    assert table_cell.table_result is not None
    assert table_cell.table_result.table is not None
    assert [heading.label for heading in table_cell.table_result.table.column_headings] == [
        "Label",
        "Alert score",
    ]

    payload = api.sheets[0].to_dict()
    created_table = payload["cells"][0]
    assert created_table["visualizationType"] == "Table"
    assert created_table["width"] == 8
    assert created_table["result"]["tableResults"]["table"]["data"][0]["curr_score_val"] == 999


def test_adding_table_cell_to_insight_materializes_notesheet_cell() -> None:
    api = FakeDatahubAPI(
        sheets=[_make_sheet(sheet_id=72, name="Notebook Insight")],
        field_values={
            "title": "Example alert",
            "curr_score_val": 999,
        },
        entity_fields=[
            EntityTypeField(name="curr_score_val", label="Score", data_type="INTEGER"),
        ],
    )
    record = client_document(api)
    insight = record.insights.get(insight_id=72)

    assert insight is not None

    table_cell = InsightCell.table_from_documents(
        documents=[record],
        columns=["_label", "curr_score_val"],
    )

    created = insight.add_cell(cell=table_cell)

    assert created is insight
    created_cell = insight.cells.list()[0]
    assert isinstance(created_cell, TableInsightCellHandle)
    assert created_cell.table_result is not None
    payload = api.sheets[0].to_dict()
    assert payload["cells"][0]["type"] == "STATIC"
    assert payload["cells"][0]["visualizationType"] == "Table"
    assert (
        payload["cells"][0]["result"]["tableResults"]["table"]["data"][0]["curr_score_val"] == 999
    )


def test_add_cell_unwraps_singleton_tuple_from_trailing_comma_assignment() -> None:
    api = FakeDatahubAPI(
        sheets=[_make_sheet(sheet_id=73, name="Notebook Insight")],
        field_values={
            "title": "Example alert",
            "curr_score_val": 999,
            "actionable_entity_nm": "Example Entity",
        },
        entity_fields=[
            EntityTypeField(name="curr_score_val", label="Score", data_type="INTEGER"),
            EntityTypeField(
                name="actionable_entity_nm",
                label="Actionable Entity",
                data_type="STRING",
            ),
        ],
    )
    record = client_document(api)
    insight = record.insights.get(insight_id=73)

    assert insight is not None

    summary_cell = (
        InsightCell.summary_from_documents(
            documents=[record],
            fields=["actionable_entity_nm", "curr_score_val"],
        ),
    )

    created = insight.add_cell(cell=summary_cell)

    assert created is insight
    created_cell = insight.cells.list()[0]
    assert isinstance(created_cell, SummaryInsightCellHandle)
    assert created_cell.summary_result is not None
    payload = api.sheets[0].to_dict()
    assert payload["cells"][0]["type"] == "STATIC"
    assert payload["cells"][0]["visualizationType"] == "Summary"


def test_add_cell_unwraps_singleton_tuple_map_cell_and_serializes_nested_models() -> None:
    api = FakeDatahubAPI(sheets=[_make_sheet(sheet_id=75, name="Notebook Insight")])
    insight = client_document(api).insights.get(insight_id=75)

    assert insight is not None

    map_cell = (
        InsightCell.map_from_documents(
            documents=[
                {
                    "type": "location",
                    "id": "L-1",
                    "displayLabel": "Raleigh Office",
                    "fieldValues": {"latitude": 35.8024, "longitude": -78.6522},
                }
            ],
            latitude_field="latitude",
            longitude_field="longitude",
            height=8,
            width=10,
        ),
    )

    created = insight.add_cell(cell=map_cell)

    assert created is insight
    created_cell = insight.cells.list()[0]
    assert isinstance(created_cell, MapInsightCellHandle)
    assert created_cell.map_result is not None
    assert created_cell.height == 8
    assert created_cell.width == 10
    payload = api.sheets[0].to_dict()
    assert payload["cells"][0]["type"] == "STATIC"
    assert payload["cells"][0]["visualizationType"] == "Map"
    assert payload["cells"][0]["height"] == 8
    assert payload["cells"][0]["width"] == 10


def test_add_cell_rejects_multiple_cells_in_one_sequence() -> None:
    api = FakeDatahubAPI(sheets=[_make_sheet(sheet_id=74, name="Notebook Insight")])
    insight = client_document(api).insights.get(insight_id=74)

    assert insight is not None

    with pytest.raises(TypeError, match="single insight cell payload"):
        insight.add_cell(
            cell=(
                InsightCell.text("<p>one</p>"),
                InsightCell.text("<p>two</p>"),
            )
        )


def test_summary_from_documents_builds_same_type_entries_and_mixed_type_fallback() -> None:
    api = FakeDatahubAPI(
        field_values={
            "title": "Example alert",
            "curr_score_val": 999,
            "alert_status_id.label": "Active",
        },
        entity_fields=[
            EntityTypeField(name="curr_score_val", label="Score", data_type="INTEGER"),
            EntityTypeField(name="alert_status_id", label="Alert status", data_type="STRING"),
        ],
    )
    record = client_document(api)

    cell = InsightCell.summary_from_documents(
        documents=[record],
        fields=[
            "curr_score_val",
            ("alert_status_id.label", "Status"),
            SummaryFieldSpec.integer("_attachments_count", label="Attachments"),
        ],
    )

    assert isinstance(cell, SummaryCell)
    assert cell.summary_result is not None
    entry = cell.summary_result.results[0]
    assert entry.id == "alert-1"
    assert entry.label == "Example alert"
    assert entry.summary_type == "object"
    assert entry.type == "alerts"
    assert [field.field_name for field in entry.fields] == [
        "curr_score_val",
        "alert_status_id.label",
        "_attachments_count",
    ]
    assert [field.name for field in entry.fields] == ["Score", "Status", "Attachments"]
    assert [field.type for field in entry.fields] == ["integer", "text", "integer"]
    assert [field.datahub_type for field in entry.fields] == ["INTEGER", "STRING", "INTEGER"]
    assert [field.value for field in entry.fields] == [999, "Active", None]

    mixed = InsightCell.summary_from_documents(
        documents=[
            {
                "type": "alerts",
                "id": "alert-1",
                "displayLabel": "Example alert",
                "fieldValues": {"curr_score_val": 999},
            },
            {
                "type": "supplier",
                "id": "supplier-1",
                "displayLabel": "Example supplier",
                "fieldValues": {"curr_score_val": 123},
            },
        ],
        fields=["curr_score_val"],
    )

    assert mixed.summary_result is not None
    assert [field.field_name for field in mixed.summary_result.results[0].fields] == ["type", "id"]
    assert [field.value for field in mixed.summary_result.results[1].fields] == [
        "supplier",
        "supplier-1",
    ]


def test_map_from_documents_builds_features_and_validates_inputs() -> None:
    cell = InsightCell.map_from_documents(
        documents=[
            {
                "type": "location",
                "id": "L-1",
                "displayLabel": "Raleigh Office",
                "fieldValues": {"latitude": 35.8024, "longitude": -78.6522},
            },
            {
                "type": "location",
                "id": "L-2",
                "displayLabel": "Skipped",
                "fieldValues": {"latitude": None, "longitude": -78.60},
            },
        ],
        latitude_field="latitude",
        longitude_field="longitude",
        zoom=18,
    )

    assert isinstance(cell, MapCell)
    assert cell.map_result is not None
    assert cell.map_result.feature_count == 1
    assert cell.map_result.event_count == 1
    assert cell.tile_provider == "SAS Open Street Map"
    assert cell.initial_view is not None
    assert cell.initial_view.view_coordinates[0] == pytest.approx([35.8039, -78.6564])
    assert cell.initial_view.view_coordinates[1] == pytest.approx([35.8009, -78.648])
    assert cell.result is not None
    assert cell.result.zoom == 18

    map_cell = InsightCell.map_from_documents(
        documents=[
            {
                "type": "location",
                "id": "L-1",
                "displayLabel": "Raleigh Office",
                "fieldValues": {"latitude": "35.8024", "longitude": "-78.6522"},
            }
        ],
        latitude_field="latitude",
        longitude_field="longitude",
    )
    assert isinstance(map_cell, MapCell)
    assert map_cell.map_result is not None
    assert map_cell.map_result.features is not None
    assert map_cell.map_result.features.features[0].properties.events[0].object_id == "L-1"

    with pytest.raises(ValueError, match="valid coordinates"):
        InsightCell.map_from_documents(
            documents=[{"type": "location", "id": "L-1", "fieldValues": {"latitude": None}}],
            latitude_field="latitude",
            longitude_field="longitude",
        )

    with pytest.raises(ValueError, match="Do not combine documents with result"):
        InsightCell.map_from_documents(
            documents=[],
            latitude_field="latitude",
            longitude_field="longitude",
            result={"mapResults": {}},
        )


def test_add_map_from_documents_uses_map_layout_defaults_in_ux_state() -> None:
    api = FakeDatahubAPI(sheets=[_make_sheet(sheet_id=76, name="Map Layout")])
    insight = client_document(api).insights.get(insight_id=76)

    assert insight is not None

    created = insight.cells.add_map_from_documents(
        documents=[
            {
                "type": "location",
                "id": "L-1",
                "displayLabel": "Raleigh Office",
                "fieldValues": {"latitude": 35.8024, "longitude": -78.6522},
            }
        ],
        latitude_field="latitude",
        longitude_field="longitude",
    )

    assert isinstance(created, MapInsightCellHandle)
    payload = api.sheets[0].to_dict()
    assert payload["cells"][0]["visualizationType"] == "Map"
    assert payload["uxState"]["cellLayout"][0]["row"] == 0
    assert payload["uxState"]["cellLayout"][0]["position"] == 0
    assert payload["uxState"]["cellLayout"][0]["width"] == 1050
    assert payload["uxState"]["cellLayout"][0]["height"] == 650


def test_timeline_from_documents_builds_entries_and_validates_inputs() -> None:
    cell = InsightCell.timeline_from_documents(
        documents=[
            {
                "type": "alerts",
                "id": "alert-1",
                "displayLabel": "Example alert",
                "fieldValues": {
                    "created_dttm": "2026-02-27T17:26:38.518Z",
                    "updated_dttm": "2026-03-25T20:26:40.572Z",
                    "title": "Example alert",
                },
            }
        ],
        interval="second",
        interval_count=20,
        minimum_cluster_size=10,
        order=TimelineOrder(
            fields=[{"direction": "ascending", "name": "_unique_id"}],
            type="field",
        ),
        padding_factor=3,
        events=[
            "created_dttm",
            TimelineEventSpec.field(
                "updated_dttm",
                label="Updated",
                description_field="title",
            ),
        ],
    )

    assert isinstance(cell, TimelineCell)
    assert cell.timeline_result is not None
    assert cell.timeline_result.event_count == 2
    assert cell.timeline_result.hit_count == 1
    assert cell.timeline_result.interval == "second"
    assert cell.timeline_result.interval_count == 20
    assert cell.timeline_result.minimum_cluster_size == 10
    assert cell.timeline_result.padding_factor == 3
    assert cell.timeline_result.order is not None
    assert cell.timeline_result.order.type == "field"
    assert [entry.event_category for entry in cell.timeline_result.swim_lane_entries] == [
        "Created Dttm",
        "Updated",
    ]
    assert [entry.event_label for entry in cell.timeline_result.swim_lane_entries] == [
        "Created Dttm",
        "Updated",
    ]
    assert cell.timeline_result.swim_lane_entries[1].event_description == "Example alert"
    assert cell.timeline_result.swim_lanes[0].label == "Example alert"
    assert cell.timeline_view_range is not None
    assert cell.timeline_view_range.start == "2026-02-27T17:26:38.518Z"
    assert cell.timeline_view_range.end == "2026-03-25T20:26:40.572Z"

    timeline_cell = InsightCell.timeline_from_documents(
        documents=[
            {
                "type": "alerts",
                "id": "alert-1",
                "displayLabel": "Example alert",
                "fieldValues": {"created_dttm": "2026-02-27T17:26:38.518Z"},
            }
        ],
        events=["created_dttm"],
    )
    assert isinstance(timeline_cell, TimelineCell)
    assert timeline_cell.timeline_result is not None
    assert timeline_cell.timeline_result.swim_lane_entries[0].event_id is not None

    with pytest.raises(ValueError, match="non-null timestamp"):
        InsightCell.timeline_from_documents(
            documents=[{"type": "alerts", "id": "alert-1", "fieldValues": {"created_dttm": None}}],
            events=["created_dttm"],
        )

    with pytest.raises(ValueError, match="Do not combine documents/events with result"):
        InsightCell.timeline_from_documents(
            documents=[],
            events=["created_dttm"],
            result={"timelineResults": {}},
        )


def test_timeline_from_bound_document_uses_alert_entity_label_fallback() -> None:
    api = FakeDatahubAPI(
        sheets=[_make_sheet(sheet_id=82, name="Timeline Labels")],
        field_values={
            "created_dttm": "2026-02-27T17:26:38.518Z",
            "actionable_entity_nm": "Example Entity",
        },
        entity_fields=[
            EntityTypeField(
                name="actionable_entity_nm",
                label="Actionable Entity",
                data_type="STRING",
            ),
            EntityTypeField(name="created_dttm", label="Created", data_type="TIMESTAMP"),
        ],
    )
    record = client_document(api)

    cell = InsightCell.timeline_from_documents(documents=[record], events=["created_dttm"])

    assert cell.timeline_result is not None
    assert cell.timeline_result.swim_lane_entries[0].event_label == "Created"
    assert cell.timeline_result.swim_lanes[0].label == "Example Entity"


def _bound_record_api() -> FakeDatahubAPI:
    return FakeDatahubAPI(
        sheets=[_make_sheet(sheet_id=83, name="Metadata Reads")],
        field_values={
            "score": 5,
            "created_dttm": "2026-02-27T17:26:38.518Z",
            "lat": 35.8,
            "lon": -78.6,
        },
        entity_fields=[EntityTypeField(name="score", label="Score", data_type="INTEGER")],
    )


def _entity_type_reads(api: FakeDatahubAPI) -> int:
    return sum(1 for name, _ in api.calls if name == "get_stored_object_by_name")


def test_table_from_documents_reads_the_entity_type_once_per_document_type() -> None:
    api = _bound_record_api()
    record = client_document(api)
    before = _entity_type_reads(api)

    cell = InsightCell.table_from_documents(documents=[record, record, record], columns=["score"])

    assert _entity_type_reads(api) - before == 1
    assert cell.table_result is not None
    assert cell.table_result.table.column_headings[0].label == "Score"


@pytest.mark.parametrize(
    "build",
    [
        lambda record: InsightCell.summary_from_documents(documents=[record], fields=["score"]),
        lambda record: InsightCell.timeline_from_documents(
            documents=[record], events=["created_dttm"]
        ),
        lambda record: InsightCell.map_from_documents(
            documents=[record], latitude_field="lat", longitude_field="lon"
        ),
        lambda record: InsightCell.network_from_documents(documents=[record]),
    ],
    ids=["summary", "timeline", "map", "network"],
)
def test_builders_read_the_entity_type_once_per_bound_document(build: Any) -> None:
    api = _bound_record_api()
    record = client_document(api)
    before = _entity_type_reads(api)

    build(record)

    assert _entity_type_reads(api) - before == 1


def test_timeline_from_documents_supports_explicit_event_label_override() -> None:
    cell = InsightCell.timeline_from_documents(
        documents=[
            {
                "type": "alerts",
                "id": "alert-1",
                "displayLabel": "Example alert",
                "fieldValues": {"created_dttm": "2026-02-27T17:26:38.518Z"},
            }
        ],
        events=[
            TimelineEventSpec.field(
                "created_dttm",
                label="Created",
                event_label="Alert opened",
            )
        ],
    )

    assert cell.timeline_result is not None
    assert cell.timeline_result.swim_lane_entries[0].event_category == "Created"
    assert cell.timeline_result.swim_lane_entries[0].event_label == "Alert opened"


def test_network_from_documents_builds_nodes_links_and_live_cells() -> None:
    documents = [
        {"type": "alerts", "id": "alert-1", "displayLabel": "Example alert"},
        {"type": "supplier", "id": "supplier-1", "displayLabel": "Example supplier"},
    ]

    no_links = InsightCell.network_from_documents(documents=documents)
    assert isinstance(no_links, NetworkCell)
    assert no_links.network_data is not None
    assert no_links.network_data.num_nodes == 2
    assert no_links.links == []
    assert no_links.nodes["alerts~alert-1"].x == 0
    assert no_links.nodes["supplier~supplier-1"].x == 240

    linked = InsightCell.network_from_documents(
        documents=documents,
        links=[
            ("alert-1", "supplier~supplier-1"),
            NetworkLinkSpec.between("alerts~alert-1", "supplier-1", label="Related"),
        ],
        zoom_level=2,
    )

    assert linked.result is not None
    assert linked.result.zoom_level == 2
    assert [link.id for link in linked.links] == ["link-1", "link-2"]
    assert linked.links[1].label == "Related"
    assert linked.links[1].target == "supplier~supplier-1"

    network_cell = InsightCell.network_from_documents(
        documents=documents,
        links=[("alert-1", "supplier-1")],
    )
    assert isinstance(network_cell, NetworkCell)
    assert network_cell.network_data is not None
    assert network_cell.network_data.links[0].source == "alerts~alert-1"

    with pytest.raises(ValueError, match="manual control"):
        InsightCell.network_from_documents(
            documents=documents,
            result={"networkData": {}},
        )


def test_add_summary_map_timeline_and_network_from_documents_build_bound_cells() -> None:
    api = FakeDatahubAPI(
        sheets=[_make_sheet(sheet_id=81, name="Notebook Insight")],
        field_values={
            "title": "Example alert",
            "curr_score_val": 999,
            "created_dttm": "2026-02-27T17:26:38.518Z",
        },
        entity_fields=[
            EntityTypeField(name="curr_score_val", label="Score", data_type="INTEGER"),
            EntityTypeField(name="created_dttm", label="Created", data_type="TIMESTAMP"),
        ],
    )
    record = client_document(api)
    insight = record.insights.get(insight_id=81)

    assert insight is not None

    summary_cell = insight.cells.add_summary_from_documents(
        documents=[record],
        fields=["curr_score_val"],
    )
    map_cell = insight.cells.add_map_from_documents(
        documents=[
            {
                "type": "location",
                "id": "L-1",
                "displayLabel": "Raleigh Office",
                "fieldValues": {"latitude": 35.8024, "longitude": -78.6522},
            }
        ],
        latitude_field="latitude",
        longitude_field="longitude",
    )
    timeline_cell = insight.cells.add_timeline_from_documents(
        documents=[record],
        events=["created_dttm"],
        interval="second",
        interval_count=20,
    )
    network_cell = insight.cells.add_network_from_documents(
        documents=[
            {"type": "alerts", "id": "alert-1", "displayLabel": "Example alert"},
            {"type": "supplier", "id": "supplier-1", "displayLabel": "Example supplier"},
        ],
        links=[("alert-1", "supplier-1")],
    )

    assert isinstance(summary_cell, SummaryInsightCellHandle)
    assert isinstance(map_cell, MapInsightCellHandle)
    assert isinstance(timeline_cell, TimelineInsightCellHandle)
    assert isinstance(network_cell, NetworkInsightCellHandle)

    payload = api.sheets[0].to_dict()
    created_cells = payload["cells"]
    assert created_cells[0]["visualizationType"] == "Summary"
    assert created_cells[1]["visualizationType"] == "Map"
    assert created_cells[2]["visualizationType"] == "Timeline"
    assert created_cells[3]["visualizationType"] == "Network"
    assert created_cells[2]["result"]["timelineResults"]["interval"] == "second"
    assert created_cells[2]["result"]["timelineResults"]["intervalCount"] == 20
    assert created_cells[2]["result"]["timelineResults"]["swimLanes"][0]["label"] == "Example alert"
    assert created_cells[3]["result"]["networkData"]["links"][0]["target"] == "supplier~supplier-1"


def test_insight_and_workspace_handles_expose_typed_managers_and_raw_views() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=51,
                name="Analyst Notes",
                cells=[{"id": 52, "type": "TEXT", "contents": "<p>hello</p>"}],
            ),
            _make_sheet(
                sheet_id=61,
                name="Workspace",
                type_="WORKSHEET",
                nodes=[
                    {
                        "id": "node-1",
                        "label": "Supplier",
                        "entityTypeName": "supplier",
                        "documentId": "S-1",
                    }
                ],
                relationships=[
                    {
                        "id": "relationship-1",
                        "sourceId": "node-1",
                        "targetId": "node-1",
                        "label": "self",
                    }
                ],
                jsonLayout='{"mode":"force"}',
            ),
        ]
    )
    document = client_document(api)
    insight = document.insights.get(insight_id=51)
    workspace = document.workspaces.get(workspace_id=61)

    assert insight is not None
    assert workspace is not None

    cell = insight.cells.get(cell_id=52)
    node = workspace.nodes.get(node_id="node-1")
    relationship = workspace.relationships.get(relationship_id="relationship-1")

    assert cell is not None
    assert node is not None
    assert relationship is not None
    assert insight.raw is not None
    assert workspace.raw is not None
    assert insight.raw_dict()["id"] == 51
    assert cell.raw_dict()["contents"] == "<p>hello</p>"
    assert node.raw_dict()["label"] == "Supplier"
    assert node.label == "Supplier"
    assert node.to_dict()["label"] == "Supplier"
    assert node.to_dict()["entity_type_name"] == "supplier"
    assert relationship.raw_dict()["label"] == "self"
    assert relationship.to_dict()["source_id"] == "node-1"
    assert relationship.to_dict()["target_id"] == "node-1"
    assert workspace.to_dict()["layout"] == {"mode": "force"}
    assert workspace.to_dict()["nodes"][0]["label"] == "Supplier"
    assert workspace.to_dict()["relationships"][0]["label"] == "self"
    assert "InsightHandle(" in repr(insight)
    assert "WorkspaceHandle(" in repr(workspace)
    assert "WorkspaceNode(" in repr(node)
    assert "WorkspaceRelationship(" in repr(relationship)


def test_workspace_authoring_supports_nodes_relationships_layout_and_duplicate() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=31,
                name="Workspace",
                type_="WORKSHEET",
                nodes=[
                    {
                        "id": "node-1",
                        "userDefinedLabel": "Supplier",
                        "entityTypeName": "supplier",
                        "documentId": "S-1",
                        "position": {"x": 1, "y": 2},
                        "color": "#000000",
                    }
                ],
                relationships=[
                    {
                        "id": "relationship-1",
                        "sourceId": "node-1",
                        "targetId": "node-1",
                        "label": "self",
                    }
                ],
                jsonLayout='{"mode":"force"}',
                theme="analyst",
            )
        ]
    )
    document = client_document(api)
    workspace = document.workspaces.get(workspace_id=31)

    assert workspace is not None
    assert workspace.layout.get() == {"mode": "force"}

    existing = workspace.nodes.get(node_id="node-1")
    assert existing is not None

    with pytest.raises(AttributeError, match="not autosavable on WorkspaceNode"):
        existing.label = "Key Supplier"

    existing.update(
        label="Key Supplier",
        color="#123456",
        node_shape="hexagon",
        border_color="#abcdef",
        border_width=2,
    )
    added = workspace.nodes.add_entity(
        entity_type_name="account",
        document_id="A-1",
        label="Account",
        position=(10, 20),
        shape="circle",
    )
    relationship = workspace.nodes.add_relationship(
        source_id="node-1",
        target_id=added.id or "",
        label="owns",
        color="#999999",
    )
    with pytest.raises(AttributeError, match="not autosavable on WorkspaceRelationship"):
        relationship.visible = False

    relationship.update(visible=False)
    workspace.relationships.remove(relationship_id="relationship-1")
    workspace.layout.set({"mode": "grid", "spacing": 12})
    duplicate = workspace.duplicate(name="Workspace Copy")
    workspace.nodes.remove(node_id=added.id or "")

    workspace_payload = api.sheets[0].to_dict()
    duplicate_payload = api.sheets[1].to_dict()

    assert workspace_payload["nodes"][0]["userDefinedLabel"] == "Key Supplier"
    assert workspace_payload["nodes"][0]["color"] == "#123456"
    assert workspace_payload["nodes"][0]["nodeShape"] == "hexagon"
    assert workspace_payload["nodes"][0]["borderColor"] == "#abcdef"
    assert workspace_payload["nodes"][0]["borderWidth"] == 2
    assert workspace_payload["relationships"] == []
    assert workspace_payload["layout"] == {"mode": "grid", "spacing": 12}
    assert json.loads(cast(str, workspace_payload["jsonLayout"])) == {
        "mode": "grid",
        "spacing": 12,
    }
    assert duplicate.id != workspace.id
    assert duplicate_payload["name"] == "Workspace Copy"
    assert duplicate_payload["theme"] == "analyst"
    assert len(duplicate_payload["nodes"]) == 2
    assert len(duplicate_payload["relationships"]) == 1

    resolved = existing.document
    assert resolved is not None
    assert resolved.document_type == "supplier"
    assert resolved.document_id == "S-1"

    added_from_document = workspace.nodes.add_document(
        resolved,
        label="Supplier Again",
        position=(20, 30),
    )
    assert added_from_document.id is not None
    assert added_from_document.entity_type_name == "supplier"
    assert added_from_document.document_id == "S-1"


def test_workspace_authoring_supports_live_network_cells() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=41,
                name="Workspace",
                type_="WORKSHEET",
                cells=[
                    {
                        "id": 42,
                        "type": "LIVE",
                        "visualizationType": "Network",
                        "documents": [
                            {
                                "type": "alerts",
                                "id": "alert-1",
                                "uniqueId": "alerts#alert-1",
                            }
                        ],
                        "networkData": {
                            "links": [
                                {
                                    "id": "relationship-1",
                                    "source": "alerts~alert-1",
                                    "target": "supplier~S-1",
                                }
                            ],
                            "nodes": {
                                "alerts~alert-1": {
                                    "id": "alerts~alert-1",
                                    "type": "alerts",
                                    "x": 1,
                                    "y": 2,
                                },
                                "supplier~S-1": {
                                    "id": "supplier~S-1",
                                    "type": "supplier",
                                    "x": 3,
                                    "y": 4,
                                },
                            },
                            "numNodes": 2,
                            "options": {"layout": {"charge": -3000}},
                        },
                    }
                ],
            )
        ]
    )
    document = client_document(api)
    workspace = document.workspaces.get(workspace_id=41)

    assert workspace is not None
    assert workspace.layout.get() == {"charge": -3000}
    assert len(workspace.nodes.list()) == 2
    assert len(workspace.relationships.list()) == 1

    alert_node = workspace.nodes.get(node_id="alerts~alert-1")
    assert alert_node is not None
    resolved = alert_node.get_document()
    assert resolved is not None
    assert resolved.document_type == "alerts"
    assert resolved.document_id == "alert-1"

    node = workspace.nodes.add_entity(
        entity_type_name="organisation",
        document_id="O-1",
        position=(10, 20),
        node_shape="circle",
        border_color="rgba(42, 209, 209, 1)",
        border_width=3,
        scale=1.5,
    )
    relationship = workspace.relationships.add(
        source_id="alerts~alert-1",
        target_id=node.id or "",
    )
    assert relationship.source_id == "alerts~alert-1"
    assert relationship.target_id == node.id
    assert relationship.is_custom is False
    added_from_document = workspace.nodes.add_document(
        resolved,
        position=(30, 40),
        color="rgba(255, 230, 153, 1)",
    )
    node.style(color="rgba(255, 230, 153, 1)")
    workspace.layout.set({"charge": -1500, "linkDistance": 120})
    duplicate = workspace.duplicate(name="Workspace Copy")

    payload = api.sheets[0].to_dict()
    duplicate_payload = api.sheets[1].to_dict()

    assert node.id == "organisation~O-1"
    assert node.document_id == "O-1"
    assert node.node_shape == "circle"
    assert node.border_color == "rgba(42, 209, 209, 1)"
    assert node.border_width == 3
    assert relationship.payload["source"] == "alerts~alert-1"
    assert relationship.payload["target"] == "organisation~O-1"
    assert added_from_document.id == "alerts~alert-1"
    assert added_from_document.document_id == "alert-1"
    assert payload["cells"][0]["networkData"]["options"]["layout"] == {
        "charge": -1500,
        "linkDistance": 120,
    }
    assert payload["cells"][0]["networkData"]["nodes"]["organisation~O-1"]["nodeShape"] == "circle"
    assert (
        payload["cells"][0]["networkData"]["nodes"]["organisation~O-1"]["borderColor"]
        == "rgba(42, 209, 209, 1)"
    )
    assert payload["cells"][0]["networkData"]["nodes"]["organisation~O-1"]["borderWidth"] == 3
    assert payload["cells"][0]["networkData"]["nodes"]["organisation~O-1"]["scale"] == 1.5
    assert any(
        document["uniqueId"] == "organisation#O-1" for document in payload["cells"][0]["documents"]
    )
    assert any(
        document["uniqueId"] == "alerts#alert-1" for document in payload["cells"][0]["documents"]
    )
    assert duplicate.id != workspace.id
    assert duplicate_payload["name"] == "Workspace Copy"
    assert duplicate_payload["cells"][0]["id"] != payload["cells"][0]["id"]


def test_workspace_load_falls_back_to_sand_graph_when_network_state_missing() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=51,
                name="Workspace",
                type_="WORKSHEET",
                cells=[
                    {
                        "id": 52,
                        "type": "LIVE",
                        "visualizationType": "Network",
                        "documents": [
                            {"type": "alerts", "id": "alert-1", "uniqueId": "alerts#alert-1"},
                            {"type": "supplier", "id": "S-1", "uniqueId": "supplier#S-1"},
                        ],
                    }
                ],
            )
        ]
    )
    sand_api = FakeSandAPI(
        Graph.from_dict({
            "vertices": [
                {"id": "alert-1", "type": "alerts", "label": "Alert 1"},
                {"id": "S-1", "type": "supplier", "label": "Supplier 1"},
            ],
            "edges": [
                {
                    "id": "edge-1",
                    "type": "social_link",
                    "label": "Related",
                    "endpoints": [
                        {"id": "alert-1", "type": "alerts"},
                        {"id": "S-1", "type": "supplier"},
                    ],
                }
            ],
        })
    )

    document = client_document(api, sand_api=sand_api)
    workspace = document.workspaces.get(workspace_id=51)

    assert workspace is not None
    assert len(workspace.nodes.list()) == 2
    assert len(workspace.relationships.list()) == 1
    assert workspace.nodes.get(node_id="alerts~alert-1") is not None
    assert workspace.relationships.get(relationship_id="edge-1") is not None
    assert sand_api.calls
    assert sand_api.calls[0][0] == "graph_search"
    assert sand_api.calls[0][1]["body"].to_dict()["query"]["objectIds"] == [
        {"type": "alerts", "id": "alert-1"},
        {"type": "supplier", "id": "S-1"},
    ]


def client_document(api: FakeDatahubAPI, *, sand_api: Any | None = None) -> Any:
    from sasvi.admin import EntityEventMetadataProvider
    from sasvi.documents import DocumentCollection

    documents = DocumentCollection(
        datahub_api=cast(Any, api),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
        sand_api=cast(Any, sand_api),
        # What SVIClient injects, so this stands in for a client's document.
        entity_event_metadata=EntityEventMetadataProvider(sand_api=cast(Any, sand_api)),
    )
    document = documents.get(entity_type_name="alerts", document_id="alert-1")
    assert document is not None
    return document


def test_insight_create_sends_the_requested_tab_order(monkeypatch: pytest.MonkeyPatch) -> None:
    """``tab_order`` was accepted by ``InsightsManager.create`` and never sent."""
    from sasvi._document_runtime_sheet_ops import DocumentSheetOperations

    api = FakeDatahubAPI(sheets=[_make_sheet(sheet_id=1, name="Notes")])
    document = client_document(api)
    sent: list[object] = []

    def capture(self: object, *, operation: str, build: object) -> object:
        sent.extend(build([]))  # type: ignore[operator]
        raise RuntimeError("captured")

    monkeypatch.setattr(DocumentSheetOperations, "_write_sheets", capture)
    with pytest.raises(RuntimeError, match="captured"):
        document.insights.create(name="Ordered", tab_order=4)

    (operation,) = sent
    assert operation["value"][-1]["tabOrder"] == 4  # type: ignore[index]

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Relationship-link reads, edits, and audit history (workstream 5.5).

Covers the root ``client.documents.relationships`` service (``get``,
``update`` with ETag/If-Match and the 412 → ``DocumentConflictError`` mapping,
``versions``/``version``/``actions``/``action``/``remove`` and every ``_async``
twin) and the bound ``document.relationships`` manager, which
refuses links that do not touch the bound document.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from http import HTTPStatus
from typing import Any, cast

import httpx2
import pytest

from sasvi._generated.datahub.models.action import Action
from sasvi._generated.datahub.models.document_field_values import DocumentFieldValues
from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi._generated.datahub.models.entity_type import EntityType
from sasvi._generated.datahub.models.get_action_history_summary_link_response_200 import (
    GetActionHistorySummaryLinkResponse200,
)
from sasvi._generated.datahub.models.relationship_link import RelationshipLink
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi._generated.datahub.models.version import Version
from sasvi._generated.datahub.models.version_summary_collection import VersionSummaryCollection
from sasvi._generated.datahub.types import UNSET, Response
from sasvi.documents import (
    ActionRecord,
    ActionSummaryRecord,
    DocumentCollection,
    RelationshipLinkRecord,
    RelationshipLinkUpdate,
    VersionRecord,
    VersionSummaryRecord,
)
from sasvi.documents._relationships import DocumentRelationshipsService
from sasvi.errors import (
    ConflictError,
    DocumentConflictError,
    DocumentNotFoundError,
    DocumentOperationError,
)

_OWN = ("investigation", "inv-1")
_OTHER = ("person", "p-1")


def _link_payload(link_id: str, *, from_ref: tuple[str, str], to_ref: tuple[str, str]) -> dict:
    return {
        "@type": "DocumentLink",
        "id": link_id,
        "relationshipTypeName": "knows",
        "qualifiedTypeName": "investigation__knows",
        "fromObjectTypeName": from_ref[0],
        "fromObjectId": from_ref[1],
        "toObjectTypeName": to_ref[0],
        "toObjectId": to_ref[1],
        "fieldValues": {"role": "owner", "since": "2024"},
        "validFrom": "2024-01-01T00:00:00Z",
        "links": [{"rel": "self", "href": f"/links/{link_id}"}],
    }


class _FakeHttpx:
    def __init__(self) -> None:
        self.base_url = httpx2.URL("https://viya.example.test/svi-datahub")

    def request(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:
        return self._answer(method, url)

    def _answer(self, method: str, url: str) -> httpx2.Response:
        assert (method.lower(), url) == ("get", "/admin/relationships")
        return httpx2.Response(
            200,
            json=[
                {
                    "id": "rel-type-1",
                    "name": "knows",
                    "qualifiedName": "investigation__knows",
                    "fromObjectName": "investigation",
                    "toObjectName": "person",
                }
            ],
        )


class _FakeAsyncHttpx(_FakeHttpx):
    async def request(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:  # type: ignore[override]
        return self._answer(method, url)


class _LinkAPI:
    """Fake Data Hub namespace for the link read/edit/audit operations."""

    def __init__(self, *, etag: str | None = '"link-etag"', update_status: int | None = None):
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.etag = etag
        self.update_status = update_status
        self.links: dict[str, RelationshipLink] = {
            "link-1": RelationshipLink.from_dict(
                _link_payload("link-1", from_ref=_OWN, to_ref=_OTHER)
            ),
            "foreign": RelationshipLink.from_dict(
                _link_payload("foreign", from_ref=("person", "p-9"), to_ref=("person", "p-8"))
            ),
        }
        self.versions = [
            {
                "typeName": "knows",
                "id": "link-1",
                "version": str(number),
                "operation": "update" if number > 1 else "create",
                "createdBy": "analyst",
                "createdAt": "2024-01-01T00:00:00Z",
                "links": [{"rel": "self", "href": "/x"}],
            }
            for number in (3, 2, 1)
        ]
        self.actions = [
            {
                "actionId": f"la-{number}",
                "action": "Link edited",
                "actionType": "RELATIONSHIP_EDIT",
                "objectType": "knows",
                "objectId": "link-1",
                "objectVersion": str(number),
                "createdBy": "analyst",
                "createdAt": "2024-01-02T00:00:00Z",
            }
            for number in (3, 2, 1)
        ]
        self._client = type(
            "GeneratedClient",
            (),
            {
                "raise_on_unexpected_status": False,
                "get_httpx_client": lambda inner_self: _FakeHttpx(),
                "get_async_httpx_client": lambda inner_self: _FakeAsyncHttpx(),
            },
        )()

    # -- documents (for the bound manager) ----------------------------------

    def get_document(self, **kwargs: Any) -> EnrichedDocument:
        self.calls.append(("get_document", kwargs))
        return EnrichedDocument(
            object_type_name=kwargs["entity_type_name"],
            id=kwargs["document_id"],
            field_values=DocumentFieldValues(),
        )

    def get_stored_object_by_name(self, **kwargs: Any) -> EntityType:
        self.calls.append(("get_stored_object_by_name", kwargs))
        return EntityType(name=kwargs["name"], type_="MANAGED", fields=[])

    async def get_stored_object_by_name_async(self, **kwargs: Any) -> EntityType:
        self.calls.append(("get_stored_object_by_name_async", kwargs))
        return EntityType(name=kwargs["name"], type_="MANAGED", fields=[])

    # -- links ---------------------------------------------------------------

    def get_relationship_link(self, **kwargs: Any) -> RelationshipLink | SasError:
        self.calls.append(("get_relationship_link", kwargs))
        link = self.links.get(kwargs["field_id"])
        return link if link is not None else SasError(http_status_code=404, message="missing")

    async def get_relationship_link_async(self, **kwargs: Any) -> RelationshipLink | SasError:
        self.calls.append(("get_relationship_link_async", kwargs))
        return self.get_relationship_link(**kwargs)

    def get_relationship_link_detailed(self, **kwargs: Any) -> Response[Any]:
        self.calls.append(("get_relationship_link_detailed", kwargs))
        link = self.links.get(kwargs["field_id"])
        headers = {"ETag": self.etag} if self.etag is not None else {}
        if link is None:
            return Response(
                status_code=HTTPStatus.NOT_FOUND,
                content=b"",
                headers={},
                parsed=SasError(http_status_code=404, message="missing"),
            )
        return Response(status_code=HTTPStatus.OK, content=b"", headers=headers, parsed=link)

    async def get_relationship_link_detailed_async(self, **kwargs: Any) -> Response[Any]:
        self.calls.append(("get_relationship_link_detailed_async", kwargs))
        return self.get_relationship_link_detailed(**kwargs)

    def update_relationship_link_by_id(self, **kwargs: Any) -> RelationshipLink | SasError:
        self.calls.append(("update_relationship_link_by_id", kwargs))
        if self.update_status is not None:
            return SasError(http_status_code=self.update_status, message="precondition")
        body = cast(RelationshipLink, kwargs["body"])
        self.links[kwargs["field_id"]] = body
        return body

    async def update_relationship_link_by_id_async(
        self, **kwargs: Any
    ) -> RelationshipLink | SasError:
        self.calls.append(("update_relationship_link_by_id_async", kwargs))
        return self.update_relationship_link_by_id(**kwargs)

    def delete_relationship_link(self, **kwargs: Any) -> None | SasError:
        self.calls.append(("delete_relationship_link", kwargs))
        if kwargs["field_id"] not in self.links:
            return SasError(http_status_code=404, message="missing")
        del self.links[kwargs["field_id"]]
        return None

    async def delete_relationship_link_async(self, **kwargs: Any) -> None | SasError:
        self.calls.append(("delete_relationship_link_async", kwargs))
        return self.delete_relationship_link(**kwargs)

    def create_new_internal_relationship_link(self, **kwargs: Any) -> RelationshipLink:
        self.calls.append(("create_new_internal_relationship_link", kwargs))
        body = cast(RelationshipLink, kwargs["body"])
        body.id = "link-new"
        return body

    async def create_new_internal_relationship_link_async(self, **kwargs: Any) -> RelationshipLink:
        self.calls.append(("create_new_internal_relationship_link_async", kwargs))
        return self.create_new_internal_relationship_link(**kwargs)

    # -- history -------------------------------------------------------------

    def get_version_history_summary_link(self, **kwargs: Any) -> VersionSummaryCollection:
        self.calls.append(("get_version_history_summary_link", kwargs))
        start, limit = kwargs["start"], kwargs["limit"]
        return VersionSummaryCollection.from_dict({
            "items": self.versions[start : start + limit],
            "count": len(self.versions),
        })

    async def get_version_history_summary_link_async(
        self, **kwargs: Any
    ) -> VersionSummaryCollection:
        self.calls.append(("get_version_history_summary_link_async", kwargs))
        return self.get_version_history_summary_link(**kwargs)

    def get_version_history_link(self, **kwargs: Any) -> Version | SasError:
        self.calls.append(("get_version_history_link", kwargs))
        if kwargs["version"] == "missing":
            return SasError(http_status_code=404, message="missing")
        return Version.from_dict({
            **self.versions[0],
            "version": kwargs["version"],
            "values": [
                {
                    "name": "role",
                    "value": "owner",
                    "previousVersionValue": "viewer",
                    "valueChanged": True,
                }
            ],
        })

    async def get_version_history_link_async(self, **kwargs: Any) -> Version | SasError:
        self.calls.append(("get_version_history_link_async", kwargs))
        return self.get_version_history_link(**kwargs)

    def get_action_history_summary_link(
        self, **kwargs: Any
    ) -> GetActionHistorySummaryLinkResponse200:
        self.calls.append(("get_action_history_summary_link", kwargs))
        start, limit = kwargs["start"], kwargs["limit"]
        return GetActionHistorySummaryLinkResponse200.from_dict({
            "items": self.actions[start : start + limit],
            "count": len(self.actions),
        })

    async def get_action_history_summary_link_async(
        self, **kwargs: Any
    ) -> GetActionHistorySummaryLinkResponse200:
        self.calls.append(("get_action_history_summary_link_async", kwargs))
        return self.get_action_history_summary_link(**kwargs)

    def get_action_history_link(self, **kwargs: Any) -> Action | SasError:
        self.calls.append(("get_action_history_link", kwargs))
        if kwargs["action_id"] == "missing":
            return SasError(http_status_code=404, message="missing")
        return Action.from_dict({
            **self.actions[0],
            "items": [{"@type": "tableItem", "action": "Changed", "rows": [["role"]]}],
        })

    async def get_action_history_link_async(self, **kwargs: Any) -> Action | SasError:
        self.calls.append(("get_action_history_link_async", kwargs))
        return self.get_action_history_link(**kwargs)


def _calls(api: _LinkAPI, name: str) -> list[dict[str, Any]]:
    return [kwargs for op, kwargs in api.calls if op == name]


def _service(api: _LinkAPI) -> DocumentRelationshipsService:
    return DocumentRelationshipsService(datahub_api=cast(Any, api))


def _bound(api: _LinkAPI) -> Any:
    document = DocumentCollection(datahub_api=cast(Any, api)).get(
        entity_type_name=_OWN[0], document_id=_OWN[1]
    )
    assert document is not None
    return document


# ---------------------------------------------------------------------------
# Root service
# ---------------------------------------------------------------------------


def test_root_get_returns_record_or_none() -> None:
    api = _LinkAPI()
    service = _service(api)

    link = service.get(relationship_link_id="link-1")
    assert isinstance(link, RelationshipLinkRecord)
    assert link.id == "link-1"
    assert link.field_values_dict() == {"role": "owner", "since": "2024"}
    assert link.other_end(*_OWN) == _OTHER
    assert link.other_end(*_OTHER) == _OWN
    assert link.other_end("person", "nope") is None
    call = _calls(api, "get_relationship_link")[0]
    assert call == {"field_id": "link-1", "field_include_display_label": True}

    assert service.get(relationship_link_id="nope") is None


def test_root_update_sends_if_match_and_merges_field_values() -> None:
    api = _LinkAPI()
    service = _service(api)
    valid_to = datetime(2030, 1, 1, tzinfo=timezone.utc)

    updated = service.update(
        relationship_link_id="link-1",
        changes=RelationshipLinkUpdate(field_values={"since": "2025"}, valid_to=valid_to),
    )

    assert isinstance(updated, RelationshipLinkRecord)
    call = _calls(api, "update_relationship_link_by_id")[0]
    assert call["field_id"] == "link-1"
    assert call["if_match"] == '"link-etag"'
    body = cast(RelationshipLink, call["body"]).to_dict()
    assert body["fieldValues"] == {"role": "owner", "since": "2025"}
    assert body["validTo"] == valid_to.isoformat()
    assert body["validFrom"].startswith("2024-01-01")
    assert body["@type"] == "DocumentLink"
    assert "links" not in body
    assert updated.field_values_dict()["since"] == "2025"

    # Loose keyword arguments build the same update.
    service.update(relationship_link_id="link-1", field_values={"role": "viewer"})
    body = cast(RelationshipLink, _calls(api, "update_relationship_link_by_id")[-1]["body"])
    assert body.to_dict()["fieldValues"] == {"role": "viewer", "since": "2025"}

    detailed = _calls(api, "get_relationship_link_detailed")
    assert detailed and detailed[0]["field_include_display_label"] is True


def test_root_update_412_surfaces_as_conflict() -> None:
    """A stale If-Match answers 412 and must raise the conflict class."""
    api = _LinkAPI(update_status=412)
    service = _service(api)

    with pytest.raises(DocumentConflictError) as excinfo:
        service.update(relationship_link_id="link-1", field_values={"role": "x"})
    assert isinstance(excinfo.value, ConflictError)
    assert excinfo.value.status_code == 412


def test_root_update_428_raises_operation_error_with_remediation() -> None:
    api = _LinkAPI(etag=None, update_status=428)
    service = _service(api)

    with pytest.raises(DocumentOperationError) as excinfo:
        service.update(relationship_link_id="link-1", field_values={"role": "x"})
    assert not isinstance(excinfo.value, DocumentConflictError)
    assert excinfo.value.status_code == 428
    assert excinfo.value.remediation


def test_root_update_without_etag_warns_and_sends_no_precondition(
    caplog: pytest.LogCaptureFixture,
) -> None:
    api = _LinkAPI(etag=None)
    service = _service(api)

    with caplog.at_level(logging.WARNING, logger="sasvi.documents._relationships"):
        service.update(relationship_link_id="link-1", valid_from="2024-06-01T00:00:00Z")

    assert _calls(api, "update_relationship_link_by_id")[0]["if_match"] is UNSET
    assert any("without If-Match" in record.getMessage() for record in caplog.records)


def test_root_update_rejects_conflicting_and_empty_inputs() -> None:
    api = _LinkAPI()
    service = _service(api)
    raw = _link_payload("link-1", from_ref=_OWN, to_ref=("person", "p-2"))

    with pytest.raises(DocumentOperationError, match="Use either body"):
        service.update(relationship_link_id="link-1", body=raw, field_values={"role": "x"})
    with pytest.raises(DocumentOperationError, match="Use either body"):
        service.update(
            relationship_link_id="link-1", body=raw, changes=RelationshipLinkUpdate(valid_to="x")
        )
    with pytest.raises(DocumentOperationError, match="either changes or"):
        service.update(
            relationship_link_id="link-1",
            changes=RelationshipLinkUpdate(valid_to="x"),
            valid_from="y",
        )
    with pytest.raises(DocumentOperationError, match="no changes"):
        service.update(relationship_link_id="link-1")
    with pytest.raises(DocumentOperationError, match="no changes"):
        service.update(relationship_link_id="link-1", changes=RelationshipLinkUpdate())
    assert not _calls(api, "update_relationship_link_by_id")

    # body= is sent as-is (still guarded by If-Match).
    updated = service.update(relationship_link_id="link-1", body=raw)
    assert updated.to_object_id == "p-2"
    call = _calls(api, "update_relationship_link_by_id")[0]
    assert call["if_match"] == '"link-etag"'
    assert cast(RelationshipLink, call["body"]).to_dict()["toObjectId"] == "p-2"

    with pytest.raises(DocumentNotFoundError):
        service.update(relationship_link_id="nope", field_values={"role": "x"})


def test_relationship_link_update_dataclass_views() -> None:
    update = RelationshipLinkUpdate(
        field_values={"role": "owner"}, valid_from=datetime(2024, 1, 1, tzinfo=timezone.utc)
    )
    assert update.is_empty() is False
    assert RelationshipLinkUpdate().is_empty() is True
    assert update.to_dict() == {
        "field_values": {"role": "owner"},
        "valid_from": "2024-01-01T00:00:00+00:00",
        "valid_to": None,
    }
    assert update.raw_dict() == {
        "fieldValues": {"role": "owner"},
        "validFrom": "2024-01-01T00:00:00+00:00",
    }


def test_root_versions_version_actions_action_and_remove_are_typed() -> None:
    api = _LinkAPI()
    service = _service(api)

    versions = service.versions(relationship_link_id="link-1", limit=2)
    assert [item.version for item in versions] == ["3", "2"]
    assert isinstance(versions[0], VersionSummaryRecord)
    call = _calls(api, "get_version_history_summary_link")[0]
    assert call == {"field_id": "link-1", "include_display_label": True, "start": 0, "limit": 2}

    everything = service.versions_all(relationship_link_id="link-1", batch_size=2)
    assert [item.version for item in everything] == ["3", "2", "1"]
    with pytest.raises(DocumentOperationError, match="batch_size"):
        service.versions_all(relationship_link_id="link-1", batch_size=0)

    version = service.version(relationship_link_id="link-1", version=2)
    assert isinstance(version, VersionRecord)
    assert _calls(api, "get_version_history_link")[0]["version"] == "2"
    assert version.changed_values[0].previous_value == "viewer"
    assert service.version(relationship_link_id="link-1", version="missing") is None

    with pytest.raises(DocumentOperationError, match="Unknown action type"):
        service.actions(relationship_link_id="link-1", action_type=cast(Any, "RELATIONSHIP_EDIT|x"))
    actions = service.actions(
        relationship_link_id="link-1", limit=2, action_type=["RELATIONSHIP_EDIT"]
    )
    assert isinstance(actions[0], ActionSummaryRecord)
    assert [item.action_id for item in actions] == ["la-3", "la-2"]
    assert _calls(api, "get_action_history_summary_link")[-1]["action_type"] == "RELATIONSHIP_EDIT"

    all_actions = service.actions_all(relationship_link_id="link-1", batch_size=2)
    assert len(all_actions) == 3
    with pytest.raises(DocumentOperationError, match="batch_size"):
        service.actions_all(relationship_link_id="link-1", batch_size=0)

    action = service.action(relationship_link_id="link-1", action_id="la-3")
    assert isinstance(action, ActionRecord)
    assert action.items[0].kind == "tableItem"
    assert _calls(api, "get_action_history_link")[0] == {"action_id": "la-3", "field_id": "link-1"}
    assert service.action(relationship_link_id="link-1", action_id="missing") is None

    assert service.remove(relationship_link_id="link-1") is None
    assert _calls(api, "delete_relationship_link")[0] == {"field_id": "link-1"}
    with pytest.raises(DocumentNotFoundError):
        service.remove(relationship_link_id="link-1")


def test_root_create_returns_record_and_async_twins_exist() -> None:
    api = _LinkAPI()
    service = _service(api)

    created = service.create(from_document=_OWN, to_document=_OTHER)
    assert isinstance(created, RelationshipLinkRecord)
    assert created.id == "link-new"

    async def _run() -> None:
        types = await service.between_async(from_document=_OWN, to_document=_OTHER)
        assert [item.name for item in types] == ["knows"]
        assert await service.for_types_async(from_type="person", to_type="investigation")
        created_async = await service.create_async(
            from_document=_OWN, to_document=_OTHER, field_values={"role": "x"}
        )
        assert isinstance(created_async, RelationshipLinkRecord)
        link = await service.get_async(relationship_link_id="link-1")
        assert link is not None and link.id == "link-1"
        assert await service.get_async(relationship_link_id="nope") is None
        updated = await service.update_async(
            relationship_link_id="link-1", field_values={"since": "2026"}
        )
        assert updated.field_values_dict()["since"] == "2026"
        versions = await service.versions_async(relationship_link_id="link-1")
        assert len(versions) == 3
        assert (
            len(await service.versions_all_async(relationship_link_id="link-1", batch_size=2)) == 3
        )
        version = await service.version_async(relationship_link_id="link-1", version=1)
        assert version is not None and version.version == "1"
        actions = await service.actions_async(relationship_link_id="link-1")
        assert len(actions) == 3
        assert (
            len(await service.actions_all_async(relationship_link_id="link-1", batch_size=2)) == 3
        )
        action = await service.action_async(relationship_link_id="link-1", action_id="la-3")
        assert action is not None
        await service.remove_async(relationship_link_id="link-1")

    asyncio.run(_run())

    names = {op for op, _ in api.calls}
    assert {
        "create_new_internal_relationship_link_async",
        "get_relationship_link_async",
        "get_relationship_link_detailed_async",
        "update_relationship_link_by_id_async",
        "get_version_history_summary_link_async",
        "get_version_history_link_async",
        "get_action_history_summary_link_async",
        "get_action_history_link_async",
        "delete_relationship_link_async",
    } <= names
    assert _calls(api, "update_relationship_link_by_id_async")[0]["if_match"] == '"link-etag"'


# ---------------------------------------------------------------------------
# Bound manager
# ---------------------------------------------------------------------------


def test_bound_manager_rejects_links_of_other_documents() -> None:
    api = _LinkAPI()
    document = _bound(api)

    for call in (
        lambda: document.relationships.get(relationship_link_id="foreign"),
        lambda: document.relationships.update(
            relationship_link_id="foreign", field_values={"role": "x"}
        ),
        lambda: document.relationships.versions(relationship_link_id="foreign"),
        lambda: document.relationships.versions_all(relationship_link_id="foreign"),
        lambda: document.relationships.version(relationship_link_id="foreign", version=1),
        lambda: document.relationships.actions(relationship_link_id="foreign"),
        lambda: document.relationships.actions_all(relationship_link_id="foreign"),
        lambda: document.relationships.action(relationship_link_id="foreign", action_id="la-1"),
        lambda: document.relationships.remove(relationship_link_id="foreign"),
    ):
        with pytest.raises(DocumentOperationError, match="does not belong"):
            call()
    assert not _calls(api, "update_relationship_link_by_id")
    assert not _calls(api, "delete_relationship_link")
    assert "foreign" in api.links


def test_bound_manager_delegates_after_ownership_check() -> None:
    api = _LinkAPI()
    document = _bound(api)

    link = document.relationships.get(relationship_link_id="link-1")
    assert link is not None and link.id == "link-1"
    assert document.relationships.get(relationship_link_id="nope") is None

    updated = document.relationships.update(
        relationship_link_id="link-1", changes=RelationshipLinkUpdate(field_values={"role": "x"})
    )
    assert updated.field_values_dict()["role"] == "x"
    assert _calls(api, "update_relationship_link_by_id")[0]["if_match"] == '"link-etag"'

    assert [v.version for v in document.relationships.versions(relationship_link_id="link-1")] == [
        "3",
        "2",
        "1",
    ]
    assert len(document.relationships.versions_all(relationship_link_id="link-1")) == 3
    version = document.relationships.version(relationship_link_id="link-1", version=2)
    assert isinstance(version, VersionRecord)
    actions = document.relationships.actions(relationship_link_id="link-1")
    assert isinstance(actions[0], ActionSummaryRecord)
    assert len(document.relationships.actions_all(relationship_link_id="link-1")) == 3
    action = document.relationships.action(relationship_link_id="link-1", action_id="la-3")
    assert isinstance(action, ActionRecord)
    assert ".update(...)" in repr(document.relationships)

    document.relationships.remove(relationship_link_id="link-1")
    assert "link-1" not in api.links


def test_bound_manager_async_twins() -> None:
    api = _LinkAPI()
    document = _bound(api)

    async def _run() -> None:
        with pytest.raises(DocumentOperationError, match="does not belong"):
            await document.relationships.get_async(relationship_link_id="foreign")
        with pytest.raises(DocumentOperationError, match="does not belong"):
            await document.relationships.update_async(
                relationship_link_id="foreign", field_values={"role": "x"}
            )
        link = await document.relationships.get_async(relationship_link_id="link-1")
        assert link is not None
        updated = await document.relationships.update_async(
            relationship_link_id="link-1", valid_to="2031-01-01T00:00:00Z"
        )
        assert updated.id == "link-1"
        assert len(await document.relationships.versions_async(relationship_link_id="link-1")) == 3
        assert (
            len(await document.relationships.versions_all_async(relationship_link_id="link-1")) == 3
        )
        assert (
            await document.relationships.version_async(relationship_link_id="link-1", version=1)
            is not None
        )
        assert len(await document.relationships.actions_async(relationship_link_id="link-1")) == 3
        assert (
            len(await document.relationships.actions_all_async(relationship_link_id="link-1")) == 3
        )
        assert (
            await document.relationships.action_async(
                relationship_link_id="link-1", action_id="la-3"
            )
            is not None
        )
        await document.relationships.remove_async(relationship_link_id="link-1")

    asyncio.run(_run())

    assert "link-1" not in api.links
    names = {op for op, _ in api.calls}
    assert {"get_relationship_link_async", "delete_relationship_link_async"} <= names


# ---------------------------------------------------------------------------
# Regressions: body= precondition, bound not-found, and id binding
# ---------------------------------------------------------------------------

_BODY_WARNING = "cannot detect edits"


def test_update_body_without_if_match_warns(caplog: pytest.LogCaptureFixture) -> None:
    api = _LinkAPI()
    service = _service(api)
    stale = _link_payload("link-1", from_ref=_OWN, to_ref=("person", "p-2"))

    with caplog.at_level(logging.WARNING, logger="sasvi.documents._relationships"):
        service.update(relationship_link_id="link-1", body=stale)

    assert _calls(api, "update_relationship_link_by_id")[0]["if_match"] == '"link-etag"'
    assert any(_BODY_WARNING in record.getMessage() for record in caplog.records)


def test_update_if_match_is_sent_instead_of_fresh_etag(
    caplog: pytest.LogCaptureFixture,
) -> None:
    api = _LinkAPI()
    service = _service(api)
    stale = _link_payload("link-1", from_ref=_OWN, to_ref=("person", "p-2"))

    with caplog.at_level(logging.WARNING, logger="sasvi.documents._relationships"):
        service.update(relationship_link_id="link-1", body=stale, if_match='"caller-etag"')
        service.update(
            relationship_link_id="link-1", field_values={"role": "x"}, if_match='"caller-2"'
        )

    sent = [call["if_match"] for call in _calls(api, "update_relationship_link_by_id")]
    assert sent == ['"caller-etag"', '"caller-2"']
    assert not any(_BODY_WARNING in record.getMessage() for record in caplog.records)


def test_update_structured_changes_do_not_warn(caplog: pytest.LogCaptureFixture) -> None:
    api = _LinkAPI()
    with caplog.at_level(logging.WARNING, logger="sasvi.documents._relationships"):
        _service(api).update(relationship_link_id="link-1", field_values={"role": "x"})
    assert not any(_BODY_WARNING in record.getMessage() for record in caplog.records)


def test_update_async_and_bound_manager_forward_if_match(
    caplog: pytest.LogCaptureFixture,
) -> None:
    api = _LinkAPI()
    service = _service(api)
    document = _bound(api)
    body = _link_payload("link-1", from_ref=_OWN, to_ref=("person", "p-2"))

    async def _run() -> None:
        await service.update_async(relationship_link_id="link-1", body=body, if_match='"a"')
        await document.relationships.update_async(
            relationship_link_id="link-1", body=body, if_match='"b"'
        )
        await service.update_async(relationship_link_id="link-1", body=body)

    with caplog.at_level(logging.WARNING, logger="sasvi.documents._relationships"):
        document.relationships.update(relationship_link_id="link-1", body=body, if_match='"c"')
        asyncio.run(_run())

    sync_sent = [call["if_match"] for call in _calls(api, "update_relationship_link_by_id")]
    async_sent = [call["if_match"] for call in _calls(api, "update_relationship_link_by_id_async")]
    assert async_sent == ['"a"', '"b"', '"link-etag"']
    # The async fake delegates to the sync one, so the sync list holds all four.
    assert sync_sent == ['"c"', '"a"', '"b"', '"link-etag"']
    warnings = [r for r in caplog.records if _BODY_WARNING in r.getMessage()]
    assert len(warnings) == 1


def test_bound_manager_missing_link_raises_not_found() -> None:
    api = _LinkAPI()
    document = _bound(api)

    for call in (
        lambda: document.relationships.update(
            relationship_link_id="nope", field_values={"role": "x"}
        ),
        lambda: document.relationships.versions(relationship_link_id="nope"),
        lambda: document.relationships.versions_all(relationship_link_id="nope"),
        lambda: document.relationships.version(relationship_link_id="nope", version=1),
        lambda: document.relationships.actions(relationship_link_id="nope"),
        lambda: document.relationships.actions_all(relationship_link_id="nope"),
        lambda: document.relationships.action(relationship_link_id="nope", action_id="la-1"),
        lambda: document.relationships.remove(relationship_link_id="nope"),
    ):
        with pytest.raises(DocumentNotFoundError, match="was not found") as excinfo:
            call()
        assert excinfo.value.status_code == 404

    # Ownership mismatch stays a plain operation error, not a not-found.
    with pytest.raises(DocumentOperationError, match="does not belong") as mismatch:
        document.relationships.remove(relationship_link_id="foreign")
    assert not isinstance(mismatch.value, DocumentNotFoundError)


def test_bound_manager_missing_link_raises_not_found_async() -> None:
    api = _LinkAPI()
    document = _bound(api)

    async def _run() -> None:
        with pytest.raises(DocumentNotFoundError):
            await document.relationships.remove_async(relationship_link_id="nope")
        with pytest.raises(DocumentNotFoundError):
            await document.relationships.update_async(
                relationship_link_id="nope", field_values={"role": "x"}
            )
        with pytest.raises(DocumentNotFoundError):
            await document.relationships.versions_async(relationship_link_id="nope")
        with pytest.raises(DocumentOperationError, match="does not belong") as mismatch:
            await document.relationships.remove_async(relationship_link_id="foreign")
        assert not isinstance(mismatch.value, DocumentNotFoundError)

    asyncio.run(_run())


class _IdlessDocumentAPI(_LinkAPI):
    def get_document(self, **kwargs: Any) -> EnrichedDocument:
        self.calls.append(("get_document", kwargs))
        return EnrichedDocument(
            object_type_name=kwargs["entity_type_name"], field_values=DocumentFieldValues()
        )

    async def get_document_async(self, **kwargs: Any) -> EnrichedDocument:
        return self.get_document(**kwargs)


def test_get_binds_caller_id_when_payload_has_none() -> None:
    documents = DocumentCollection(datahub_api=cast(Any, _IdlessDocumentAPI()))

    document = documents.get(entity_type_name="investigation", document_id="inv-7")
    assert document is not None
    assert document.document_id == "inv-7"

    async_document = asyncio.run(
        documents.get_async(entity_type_name="investigation", document_id="inv-8")
    )
    assert async_document is not None
    assert async_document.document_id == "inv-8"


def test_bind_without_any_id_raises_instead_of_binding_none() -> None:
    documents = DocumentCollection(datahub_api=cast(Any, _IdlessDocumentAPI()))
    snapshot = EnrichedDocument(object_type_name="investigation")

    with pytest.raises(DocumentOperationError, match="without an id"):
        documents._bind_document("investigation", snapshot)
    with pytest.raises(DocumentOperationError, match="without an id"):
        documents._bind_document("investigation", snapshot, fallback_id="")


class _IdlessEchoAPI(_LinkAPI):
    """Answers creates and updates with an echo that names no link."""

    def create_new_internal_relationship_link(self, **kwargs: Any) -> RelationshipLink:
        self.calls.append(("create_new_internal_relationship_link", kwargs))
        return cast(RelationshipLink, kwargs["body"])

    def update_relationship_link_by_id(self, **kwargs: Any) -> RelationshipLink | SasError:
        self.calls.append(("update_relationship_link_by_id", kwargs))
        body = cast(RelationshipLink, kwargs["body"])
        body.id = UNSET
        return body


def test_a_create_echo_without_an_id_says_the_link_may_exist() -> None:
    from sasvi.errors import MalformedResponseError

    service = _service(_IdlessEchoAPI())
    with pytest.raises(MalformedResponseError, match="may have been applied"):
        service.create(from_document=_OWN, to_document=_OTHER)


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_bound_create_with_a_body_refuses_an_echo_without_an_id(kind: str) -> None:
    """The service path already refused it; ``body=`` bound a record with id None."""
    from sasvi.errors import MalformedResponseError

    document = _bound(_IdlessEchoAPI())
    body = {
        "relationshipTypeName": "knows",
        "fromObjectTypeName": _OWN[0],
        "fromObjectId": _OWN[1],
        "toObjectTypeName": _OTHER[0],
        "toObjectId": _OTHER[1],
    }
    with pytest.raises(MalformedResponseError, match="may have been applied"):
        if kind == "sync":
            document.relationships.create(body=body)
        else:
            asyncio.run(document.relationships.create_async(body=body))


class _SourceLinkAPI(_LinkAPI):
    def get_stored_object_by_name(self, **kwargs: Any) -> EntityType:
        self.calls.append(("get_stored_object_by_name", kwargs))
        return EntityType(name=kwargs["name"], type_="SOURCE", fields=[])

    async def get_stored_object_by_name_async(self, **kwargs: Any) -> EntityType:
        self.calls.append(("get_stored_object_by_name_async", kwargs))
        return EntityType(name=kwargs["name"], type_="SOURCE", fields=[])


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_bound_create_from_a_source_document_is_refused_on_both_paths(kind: str) -> None:
    """``create(other)`` skipped the SOURCE guard that ``body=``, update and remove apply."""
    api = _SourceLinkAPI()
    document = _bound(api)
    with pytest.raises(DocumentOperationError, match="SOURCE entity type"):
        if kind == "sync":
            document.relationships.create(_OTHER)
        else:
            asyncio.run(document.relationships.create_async(_OTHER))
    assert _calls(api, "create_new_internal_relationship_link") == []


# A builder documented as immutable must not change when the caller later
# edits the mapping it was built from. The search and alert builders already copy it.


def test_relationship_builders_keep_their_own_copy_of_field_values() -> None:
    from sasvi.documents._relationships import RelationshipCreateInput

    values = {"role": "owner"}
    update = RelationshipLinkUpdate(field_values=values)
    create = RelationshipCreateInput(from_document=_OWN, to_document=_OTHER, field_values=values)
    values["role"] = "CHANGED"

    assert update.raw_dict() == {"fieldValues": {"role": "owner"}}
    assert update.to_dict()["field_values"] == {"role": "owner"}
    assert create.to_dict()["field_values"] == {"role": "owner"}


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_an_update_sends_the_values_the_builder_was_given(kind: str) -> None:
    api = _LinkAPI()
    values = {"role": "owner"}
    changes = RelationshipLinkUpdate(field_values=values)
    values["role"] = "LEAKED"
    service = _service(api)
    if kind == "sync":
        service.update(relationship_link_id="link-1", changes=changes)
    else:
        asyncio.run(service.update_async(relationship_link_id="link-1", changes=changes))
    sent = [kwargs for name, kwargs in api.calls if name.startswith("update_relationship_link")]
    assert sent[-1]["body"].to_dict()["fieldValues"]["role"] == "owner"


def test_an_update_echo_without_an_id_keeps_the_updated_id() -> None:
    service = _service(_IdlessEchoAPI())
    updated = service.update(relationship_link_id="link-1", field_values={"role": "x"})
    assert updated.id == "link-1"


def test_async_relationship_edits_read_metadata_without_blocking() -> None:
    """The async guard awaits the metadata read; the sync read must not run."""
    api = _LinkAPI()
    document = _bound(api)
    object.__setattr__(document._runtime, "entity_type_mode", None)
    before = len(api.calls)
    asyncio.run(document._runtime.assert_mutable_async("update"))
    assert [name for name, _ in api.calls[before:]] == ["get_stored_object_by_name_async"]

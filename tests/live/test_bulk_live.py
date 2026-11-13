# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Live coverage for the bulk document and link upsert endpoints.

This module exists because ``POST /documents/bulk`` shipped with no live
coverage at all, and the offline suite mocks its transport with a 201. The real
service answers **200** while the Data Hub spec documents only 201, so the
generated parser raised ``UnexpectedStatus`` on every successful bulk upsert
(patch ``P-35``). A mocked transport cannot catch a wrong-status defect; only a
real tenant can.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

import pytest

from sasvi.documents import raise_on_errors
from sasvi.errors import BulkOperationError, BulkRequestError, NotFoundError
from tests import shared_loop

from . import residual
from .support import create_field_values

if TYPE_CHECKING:
    from sasvi._entity_metadata import EntityFieldInfo

pytestmark = [pytest.mark.live]


def _entity_fields(
    client: Any,
    cache: dict[str, dict[str, EntityFieldInfo]],
    entity_name: str,
) -> dict[str, EntityFieldInfo]:
    """Server-truth field infos for `entity_name`, memoized per session."""
    if entity_name not in cache:
        cache[entity_name] = residual.field_info_map(
            client.admin.entity_types.fields(name=entity_name)
        )
    return cache[entity_name]


def _register_cleanup(cleanup: Any, client: Any, entity_type_name: str, document_id: str) -> None:
    def _delete() -> None:
        current = client.documents.get(
            entity_type_name=entity_type_name,
            document_id=document_id,
        )
        if current is not None:
            current.delete()

    cleanup.add(f"delete:{entity_type_name}:{document_id}", _delete)


@pytest.mark.live_data
@pytest.mark.smoke
def test_live_bulk_upsert_documents_creates_and_updates(
    manifest_entity: str,
    live_client: Any,
    fixture_map: Any,
    cleanup_registry: Any,
    entity_field_infos: dict[str, dict[str, EntityFieldInfo]],
    sdt_token: Callable[..., str],
) -> None:
    """P-35 regression: a successful bulk upsert returns rows, not UnexpectedStatus."""
    entity = fixture_map.entities[manifest_entity]
    field_infos = _entity_fields(live_client, entity_field_infos, entity.name)

    rows = [
        {
            "objectTypeName": entity.name,
            "fieldValues": create_field_values(
                field_infos, seed=sdt_token(f"bulk-{index}"), client=live_client
            ),
        }
        for index in range(2)
    ]

    # The regression itself: before P-35 this raised UnexpectedStatus(200) even
    # though the server had already created both documents.
    results = live_client.documents.bulk_upsert(rows)
    # Own every created document before asserting anything, or a failed
    # assertion leaves the documents the server did create behind.
    for result in results:
        if result.id:
            _register_cleanup(cleanup_registry, live_client, entity.name, result.id)

    assert len(results) == 2
    raise_on_errors(results)
    for result in results:
        assert result.succeeded
        assert result.id
        assert result.operation == "CREATE"
        assert result.entity_type == entity.name

    # Every created document must be readable back by the id the bulk row
    # reported -- the ids are the whole reason a caller reads the result rows.
    for result in results:
        assert (
            live_client.documents.get(entity_type_name=entity.name, document_id=result.id)
            is not None
        )

    # A bulk UPDATE is a read-modify-write, and the server is strict about it:
    #   - the row needs a top-level "id"; the primary key inside fieldValues is
    #     not enough (without the top-level id the server treats the row as an
    #     insert and rejects the populated auto-generated key, DH5118)
    #   - fieldValues must carry the server's own audit fields back
    #     (created_at_dttm, last_updated_at_dttm, version, the primary key);
    #     dropping them fails with '"null" is not a valid timestamp value'
    #     (DH6916)
    # Sending only the fields a caller wants to change does not work, so this
    # test reads each document back and mutates its own field values.
    update_rows = []
    for result in results:
        document = live_client.documents.get(entity_type_name=entity.name, document_id=result.id)
        assert document is not None
        field_values = dict(document.fields)
        field_values.update(
            create_field_values(field_infos, seed=sdt_token("bulk-upd"), client=live_client)
        )
        update_rows.append({
            "objectTypeName": entity.name,
            "id": result.id,
            "fieldValues": field_values,
        })

    updated = live_client.documents.bulk_upsert(update_rows)

    assert len(updated) == 2
    raise_on_errors(updated)
    assert {row.id for row in updated} == {row.id for row in results}
    assert all(row.operation == "UPDATE" for row in updated)


@pytest.mark.live_data
def test_live_bulk_upsert_chunking_splits_and_aggregates(
    manifest_entity: str,
    live_client: Any,
    fixture_map: Any,
    cleanup_registry: Any,
    entity_field_infos: dict[str, dict[str, EntityFieldInfo]],
    sdt_token: Callable[..., str],
) -> None:
    """Bulk chunking against the real service: every chunk's rows come back."""
    entity = fixture_map.entities[manifest_entity]
    field_infos = _entity_fields(live_client, entity_field_infos, entity.name)

    rows = [
        {
            "objectTypeName": entity.name,
            "fieldValues": create_field_values(
                field_infos, seed=sdt_token(f"bulk-chunk-{index}"), client=live_client
            ),
        }
        for index in range(3)
    ]

    results = live_client.documents.bulk_upsert(rows, chunk_size=2)
    for result in results:  # Own before asserting
        if result.id:
            _register_cleanup(cleanup_registry, live_client, entity.name, result.id)

    assert len(results) == 3
    raise_on_errors(results)
    assert all(result.id for result in results)


@pytest.mark.live_data
def test_live_bulk_upsert_async_chunks_like_the_sync_call(
    manifest_entity: str,
    live_client: Any,
    fixture_map: Any,
    cleanup_registry: Any,
    entity_field_infos: dict[str, dict[str, EntityFieldInfo]],
    sdt_token: Callable[..., str],
) -> None:
    """The async twin sends the same chunks and answers one row per input."""
    entity = fixture_map.entities[manifest_entity]
    field_infos = _entity_fields(live_client, entity_field_infos, entity.name)

    rows = [
        {
            "objectTypeName": entity.name,
            "fieldValues": create_field_values(
                field_infos, seed=sdt_token(f"bulk-async-{index}"), client=live_client
            ),
        }
        for index in range(3)
    ]

    results = shared_loop.run(live_client.documents.bulk_upsert_async(rows, chunk_size=2))
    for result in results:  # Own before asserting
        if result.id:
            _register_cleanup(cleanup_registry, live_client, entity.name, result.id)

    assert len(results) == 3
    raise_on_errors(results)
    assert all(result.id and result.operation == "CREATE" for result in results)


@pytest.mark.live_data
def test_live_bulk_upsert_surfaces_per_item_errors(live_client: Any) -> None:
    """A partial failure arrives as an error row on a 200, not as an exception.

    Uses an unknown entity type so the server writes nothing: the point is that
    the 200 response carries per-item errors, and that the SDK reaches them
    instead of dying in the status-code parser. It is ``live_data`` because it
    sends a ``POST /documents/bulk``; a read-only session issues no writes,
    even ones the server rejects.
    """
    results = live_client.documents.bulk_upsert([
        {"objectTypeName": "sdt_no_such_entity", "fieldValues": {}}
    ])

    assert len(results) == 1
    assert not results[0].succeeded
    assert results[0].error is not None

    with pytest.raises(BulkOperationError) as excinfo:
        raise_on_errors(results)
    assert len(excinfo.value.failures) == 1


@pytest.mark.live_data
def test_live_bulk_request_failure_keeps_the_first_chunk(
    manifest_entity: str,
    live_client: Any,
    fixture_map: Any,
    cleanup_registry: Any,
    entity_field_infos: dict[str, dict[str, EntityFieldInfo]],
    sdt_token: Callable[..., str],
) -> None:
    """A rejected chunk must not discard the rows already written.

    The third row names an entity type that does not exist, which the service
    rejects at the request level. The rows from the first chunk must still be
    recoverable from the exception, and cleanable.
    """
    entity = fixture_map.entities[manifest_entity]
    field_infos = _entity_fields(live_client, entity_field_infos, entity.name)

    rows: list[dict[str, Any]] = [
        {
            "objectTypeName": entity.name,
            "fieldValues": create_field_values(
                field_infos, seed=sdt_token(f"bulk-partial-{index}"), client=live_client
            ),
        }
        for index in range(2)
    ]
    rows.append({"objectTypeName": "sdt_does_not_exist", "fieldValues": {}})

    try:
        results = live_client.documents.bulk_upsert(rows, chunk_size=2)
    except BulkRequestError as exc:
        assert len(exc.completed) == 2
        assert exc.input_offset == 2
        for result in exc.completed:
            if result.id:
                _register_cleanup(cleanup_registry, live_client, entity.name, result.id)
        return

    # Some tenants answer with a per-row error instead of rejecting the request.
    # That is also correct; record which behavior this tenant has.
    assert len(results) == 3
    for result in results[:2]:
        assert result.succeeded
        _register_cleanup(cleanup_registry, live_client, entity.name, result.id)
    assert not results[2].succeeded


def _bulk_create(
    client: Any,
    cleanup: Any,
    field_infos: dict[str, EntityFieldInfo],
    entity_name: str,
    seeds: list[str],
) -> list[str]:
    """Bulk-create one document per seed, own each, and return the ids in order."""
    results = client.documents.bulk_upsert([
        {
            "objectTypeName": entity_name,
            "fieldValues": create_field_values(field_infos, seed=seed, client=client),
        }
        for seed in seeds
    ])
    for result in results:  # Own before asserting
        if result.id:
            _register_cleanup(cleanup, client, entity_name, result.id)
    raise_on_errors(results)
    return [str(result.id) for result in results]


@pytest.mark.live_data
def test_live_bulk_upsert_links_creates_and_reads_back(
    manifest_link: str,
    live_client: Any,
    fixture_map: Any,
    cleanup_registry: Any,
    entity_field_infos: dict[str, dict[str, EntityFieldInfo]],
    sdt_token: Callable[..., str],
) -> None:
    """Bulk link creates in the documented shape land and read back.

    ``POST /links/bulk`` had no live coverage, and the service rejects a whole
    request as malformed (DH9032) when an item lacks ``"@type"``. The items here
    deliberately omit it: the SDK must add it.
    """
    spec = fixture_map.relationships[manifest_link].spec
    assert spec.to_entity is not None
    from_entity = fixture_map.entities[spec.from_entity].name
    to_entity = fixture_map.entities[spec.to_entity].name
    from_ids = _bulk_create(
        live_client,
        cleanup_registry,
        _entity_fields(live_client, entity_field_infos, from_entity),
        from_entity,
        [sdt_token(f"bulk-link-from-{index}") for index in range(2)],
    )
    to_ids = _bulk_create(
        live_client,
        cleanup_registry,
        _entity_fields(live_client, entity_field_infos, to_entity),
        to_entity,
        [sdt_token(f"bulk-link-to-{index}") for index in range(2)],
    )
    links = [
        {
            "relationshipTypeName": spec.relationship_name,
            "fromObjectTypeName": from_entity,
            "fromObjectId": from_id,
            "toObjectTypeName": to_entity,
            "toObjectId": to_id,
        }
        for from_id, to_id in zip(from_ids, to_ids, strict=True)
    ]

    results = live_client.documents.bulk_upsert_links(links, chunk_size=1)
    for result in results:  # Own every link before asserting
        if result.id:
            link_id = str(result.id)

            def _delete_link(link_id: str = link_id) -> None:
                try:
                    live_client.documents.relationships.remove(relationship_link_id=link_id)
                except NotFoundError:
                    return

            cleanup_registry.add(f"delete-link:{manifest_link}:{link_id}", _delete_link)

    assert len(results) == 2
    raise_on_errors(results)
    for result, from_id, to_id in zip(results, from_ids, to_ids, strict=True):
        assert result.operation == "CREATE"
        assert result.relationship_type_name == spec.relationship_name
        assert (result.from_id, result.to_id) == (from_id, to_id)
        stored = live_client.documents.relationships.get(relationship_link_id=str(result.id))
        assert stored is not None
        assert stored.relationship_type_name == spec.relationship_name
        assert {stored.from_object_id, stored.to_object_id} == {from_id, to_id}

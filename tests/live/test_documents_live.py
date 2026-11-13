# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Live document lifecycle tests, parametrized over the manifest entities.

Every test fans out over the ``sdt_`` entities declared in
``tests/live_fixtures/manifest.yaml`` (collection-time, zero network) and runs
against documents created fresh through the ``managed_document`` fixture, which
registers LIFO deletion on ``cleanup_registry``. Relationship, child, and
insight/workspace lifecycles live in their own modules.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import pytest

from sasvi.errors import DocumentOperationError
from tests import shared_loop

from . import residual
from .support import create_update_values, document_lock, image_category_or_skip

if TYPE_CHECKING:
    from pathlib import Path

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


@pytest.mark.live_data
@pytest.mark.smoke
def test_live_document_crud_cycle(
    manifest_entity: str,
    live_client: Any,
    fixture_map: Any,
    managed_document: Any,
    entity_field_infos: dict[str, dict[str, EntityFieldInfo]],
    sdt_token: Any,
) -> None:
    entity = fixture_map.entities[manifest_entity]
    document = managed_document

    # Read-back: handle identity via both dict views.
    loaded = live_client.documents.get(
        entity_type_name=entity.name,
        document_id=document.document_id,
    )
    assert loaded is not None
    assert loaded.document_id == document.document_id
    assert loaded.to_dict()["document_id"] == document.document_id
    assert loaded.raw_dict()["id"] == document.document_id
    assert loaded.checkout_state()["checkout_status"] in {
        "checked_out_by_me",
        "not_checked_out_by_me",
    }
    assert loaded.fetch_entity_type_mode() in {"MANAGED", "SOURCE"}

    listed = live_client.documents.list(entity_type_name=entity.name, limit=100)
    assert any(item.document_id == document.document_id for item in listed)

    # Update via update_fields, then via set_field — both must round-trip.
    field_infos = _entity_fields(live_client, entity_field_infos, entity.name)
    update_values = create_update_values(field_infos, seed=sdt_token(), client=live_client)
    assert update_values
    document.update_fields(**update_values)
    document.refresh()
    for name, value in update_values.items():
        assert document.fields.get(name) == value

    set_values = create_update_values(field_infos, seed=sdt_token(), client=live_client)
    for name, value in set_values.items():
        document.set_field(name, value)
    document.refresh()
    for name, value in set_values.items():
        assert document.fields[name] == value

    # History reflects the writes.
    actions = document.history.actions(limit=5)
    assert actions
    assert len(document.history.versions(limit=5)) >= 1

    # Comments.
    comment_text = f"Live test comment {sdt_token('sdt-comment')}"
    before_count = len(document.comments.list())
    created_comments = document.comments.create(text=comment_text)
    assert created_comments
    latest_comments = document.comments.list()
    assert len(latest_comments) == before_count + 1
    assert any(comment_text in str(getattr(comment, "detail", "")) for comment in latest_comments)
    # Pagination protocol: limit=1 returns exactly one record now that at
    # least one comment exists (folded from the former round-trip test, which
    # repeated the block above for a second document create).
    assert len(document.comments.list(limit=1)) == 1

    # Conditions and configured event items.
    configured_conditions = document.conditions.list()
    assert isinstance(configured_conditions, list)
    for condition in configured_conditions[:1]:
        assert condition.to_dict()["condition_id"]
    location_items = document.location_items()
    time_items = document.time_items()
    time_location_items = document.time_location_items()
    assert isinstance(location_items, list)
    assert isinstance(time_items, list)
    assert isinstance(time_location_items, list)
    for item in (location_items + time_items + time_location_items)[:1]:
        assert item.to_dict()["kind"]

    async def async_event_items() -> tuple[list[Any], list[Any], list[Any]]:
        return (
            await document.location_items_async(),
            await document.time_items_async(),
            await document.time_location_items_async(),
        )

    # The async readers answer what the sync readers answered.
    async_items = shared_loop.run(async_event_items())
    assert [[item.to_dict() for item in items] for items in async_items] == [
        [item.to_dict() for item in items]
        for items in (location_items, time_items, time_location_items)
    ]
    if configured_conditions:
        evaluated = document.conditions.evaluate()
        assert evaluated
        assert all(item.requested_object_id == document.document_id for item in evaluated)

    # Locks: checkout round-trip (the context manager releases on exit).
    with document_lock(document):
        assert document.checkout_state()["checkout_status"] == "checked_out_by_me"
    assert document.checkout_state()["checkout_status"] == "not_checked_out_by_me"


@pytest.mark.live_data
def test_live_document_release_lock(manifest_entity: str, managed_document: Any) -> None:
    """A lock taken through the raw API is cleared by ``release_lock()``."""
    document = managed_document
    runtime = cast(Any, document._runtime)
    assert document.release_lock() is False

    runtime.datahub_api.create_document_lock(type_=runtime.document_type, id=runtime.document_id)
    try:
        assert document.checkout_state()["is_checked_out_by_me"] is True
        assert document.release_lock() is True
        assert document.checkout_state()["is_checked_out_by_me"] is False
    finally:
        runtime.datahub_api.delete_document_lock(
            type_=runtime.document_type, id=runtime.document_id
        )


@pytest.mark.live_data
@pytest.mark.smoke
def test_live_document_attachments(
    manifest_entity: str,
    managed_document: Any,
    cleanup_registry: Any,
) -> None:
    document = managed_document
    payload = b"hello live suite"
    attachment = document.attachments.upload(
        file=payload,
        name="live-suite.txt",
        content_type="text/plain",
    )
    attachment_id = str(attachment.id)

    def _delete_attachment() -> None:
        if document.attachments.get(attachment_id=attachment_id) is not None:
            document.attachments.delete(attachment_id=attachment_id)

    cleanup_registry.add(f"delete-attachment:{manifest_entity}:{attachment_id}", _delete_attachment)

    listed = document.attachments.list()
    fetched = document.attachments.get(attachment_id=attachment_id)
    # Without a category the file is filed as "Attachment", on the
    # upload and on every read-back.
    assert attachment.category == "Attachment"
    assert [item.category for item in listed if str(item.id) == attachment_id] == ["Attachment"]
    assert fetched is not None
    assert fetched.category == "Attachment"
    assert document.attachments.download(attachment_id=attachment_id) == payload
    document.attachments.delete(attachment_id=attachment_id)
    assert document.attachments.get(attachment_id=attachment_id) is None
    assert not any(
        str(getattr(item, "id", "")) == attachment_id for item in document.attachments.list()
    )
    assert document.history.actions(action_type=["FILE_UPLOAD", "FILE_DELETE"]) is not None


@pytest.mark.live_data
def test_live_document_attachment_keeps_its_category(
    manifest_entity: str,
    live_client: Any,
    live_tier: int,
    fixture_map: Any,
    managed_document: Any,
    cleanup_registry: Any,
) -> None:
    """A non-image attachment uploaded with a category keeps it on every read-back."""
    entity = fixture_map.entities[manifest_entity]
    # The manifest declares the type's file categories; the image tests use the same one.
    category = image_category_or_skip(live_client, entity.name, tier=live_tier)
    document = managed_document
    payload = b"live suite evidence"
    attachment = document.attachments.upload(
        file=payload,
        name="live-evidence.txt",
        content_type="text/plain",
        category=category,
    )
    attachment_id = str(attachment.id)

    def _delete_attachment() -> None:
        if document.attachments.get(attachment_id=attachment_id) is not None:
            document.attachments.delete(attachment_id=attachment_id)

    cleanup_registry.add(f"delete-attachment:{manifest_entity}:{attachment_id}", _delete_attachment)

    # The attachments route stored every file as "Attachment" whatever was asked.
    assert attachment.category == category
    listed = document.attachments.list()
    assert [item.category for item in listed if str(item.id) == attachment_id] == [category]
    fetched = document.attachments.get(attachment_id=attachment_id)
    assert fetched is not None
    assert fetched.category == category
    assert document.attachments.download(attachment_id=attachment_id) == payload
    # A text file is not an image, whatever its category.
    assert all(str(item.id) != attachment_id for item in document.images.list())
    document.attachments.delete(attachment_id=attachment_id)
    assert document.attachments.get(attachment_id=attachment_id) is None
    assert all(str(item.id) != attachment_id for item in document.attachments.list())


@pytest.mark.live_data
def test_live_document_attachment_streams(
    manifest_entity: str,
    managed_document: Any,
    cleanup_registry: Any,
    tmp_path: Path,
) -> None:
    """A streamed upload from disk comes back byte for byte through both stream reads."""
    document = managed_document
    source = tmp_path / "live-stream.bin"
    # Three chunks and a bit, so the body crosses the 256 KiB chunk boundary.
    payload = bytes(range(256)) * 3100
    source.write_bytes(payload)
    with source.open("rb") as handle:
        attachment = document.attachments.upload(file=handle, name="live-stream.bin")
    attachment_id = str(attachment.id)

    def _delete_attachment() -> None:
        if document.attachments.get(attachment_id=attachment_id) is not None:
            document.attachments.delete(attachment_id=attachment_id)

    cleanup_registry.add(f"delete-attachment:{manifest_entity}:{attachment_id}", _delete_attachment)

    assert attachment.size == len(payload)
    assert b"".join(document.attachments.iter_bytes(attachment_id=attachment_id)) == payload
    target = document.attachments.download_to(tmp_path / "back.bin", attachment_id=attachment_id)
    assert target.read_bytes() == payload
    document.attachments.delete(attachment_id=attachment_id)


@pytest.mark.live_data
def test_live_document_images(
    manifest_entity: str,
    live_client: Any,
    live_tier: int,
    fixture_map: Any,
    managed_document: Any,
    cleanup_registry: Any,
) -> None:
    entity = fixture_map.entities[manifest_entity]
    # Fails at tier 3 when the tenant prerequisite is missing.
    category = image_category_or_skip(live_client, entity.name, tier=live_tier)

    document = managed_document
    png_bytes = b"\x89PNG\r\n\x1a\nlive-suite"
    uploaded = document.images.upload(
        file=png_bytes,
        name="live-image.png",
        content_type="image/png",
        category=category,
    )
    image_id = str(uploaded.id)

    def _delete_image() -> None:
        if document.images.get(attachment_id=image_id) is not None:
            document.images.delete(attachment_id=image_id)

    cleanup_registry.add(f"delete-image:{manifest_entity}:{image_id}", _delete_image)

    # The image was stored as category "Attachment" whatever was asked,
    # so VI's image gallery never showed it. The category must survive the
    # upload and every read-back.
    assert uploaded.category == category
    image_listed = document.images.list()
    image_fetched = document.images.get(attachment_id=image_id)
    assert [item.category for item in image_listed if str(item.id) == image_id] == [category]
    assert image_fetched is not None
    assert image_fetched.category == category
    assert all(str(item.id) != image_id for item in document.attachments.list())
    assert document.images.download(attachment_id=image_id) == png_bytes
    document.images.delete(attachment_id=image_id)
    assert document.images.get(attachment_id=image_id) is None
    assert not any(str(getattr(item, "id", "")) == image_id for item in document.images.list())
    assert document.history.actions(limit=5) is not None


@pytest.mark.live_data
def test_live_document_images_async(
    manifest_entity: str,
    live_client: Any,
    live_tier: int,
    fixture_map: Any,
    managed_document: Any,
    cleanup_registry: Any,
) -> None:
    """The native async image calls give the sync round trip on the real tenant."""
    entity = fixture_map.entities[manifest_entity]
    category = image_category_or_skip(live_client, entity.name, tier=live_tier)
    document = managed_document
    png_bytes = b"\x89PNG\r\n\x1a\nlive-suite-async"
    image_ids: list[str] = []

    def _delete_image() -> None:
        for image_id in image_ids:
            if document.images.get(attachment_id=image_id) is not None:
                document.images.delete(attachment_id=image_id)

    cleanup_registry.add(f"delete-image-async:{manifest_entity}", _delete_image)

    async def round_trip() -> tuple[Any, ...]:
        uploaded = await document.images.upload_async(
            file=png_bytes, name="live-image-async.png", content_type="image/png", category=category
        )
        image_ids.append(str(uploaded.id))
        listed = await document.images.list_async()
        fetched = await document.images.get_async(attachment_id=uploaded.id)
        content = await document.images.download_async(attachment_id=uploaded.id)
        await document.images.delete_async(attachment_id=uploaded.id)
        gone = await document.images.get_async(attachment_id=uploaded.id)
        return uploaded, listed, fetched, content, gone

    # One loop for the session: the client's async connections belong to it.
    uploaded, listed, fetched, content, gone = shared_loop.run(round_trip())

    image_id = str(uploaded.id)
    assert uploaded.category == category
    assert [item.category for item in listed if str(item.id) == image_id] == [category]
    assert fetched is not None and fetched.category == category
    assert content == png_bytes
    assert gone is None


@pytest.mark.live_data
def test_live_document_attachments_async(
    manifest_entity: str,
    managed_document: Any,
    cleanup_registry: Any,
    tmp_path: Path,
) -> None:
    """A streamed async upload, the comment write and the ETag-guarded delete, natively async."""
    document = managed_document
    source = tmp_path / "live-stream-async.bin"
    # Crosses the 256 KiB chunk boundary, so the async body is streamed in pieces.
    payload = bytes(range(256)) * 1100
    source.write_bytes(payload)
    attachment_ids: list[str] = []

    def _delete_attachment() -> None:
        for attachment_id in attachment_ids:
            if document.attachments.get(attachment_id=attachment_id) is not None:
                document.attachments.delete(attachment_id=attachment_id)

    cleanup_registry.add(f"delete-attachment-async:{manifest_entity}", _delete_attachment)

    async def round_trip() -> tuple[Any, ...]:
        attachment = await document.attachments.upload_async(file=source, name="live-async.bin")
        attachment_ids.append(str(attachment.id))
        content = await document.attachments.download_async(attachment_id=attachment.id)
        await document.attachments.delete_async(attachment_id=attachment.id)
        gone = await document.attachments.get_async(attachment_id=attachment.id)
        comments = await document.comments.create_async(text="live suite async comment")
        return attachment, content, gone, comments

    attachment, content, gone, comments = shared_loop.run(round_trip())

    assert attachment.size == len(payload)
    assert content == payload
    assert gone is None
    assert any(comment.detail == "live suite async comment" for comment in comments)


@pytest.mark.live_data
def test_live_document_history(
    manifest_entity: str,
    live_client: Any,
    fixture_map: Any,
    managed_document: Any,
    entity_field_infos: dict[str, dict[str, EntityFieldInfo]],
    sdt_token: Any,
) -> None:
    """Typed history: versions/version/field after an update, actions/action, items."""
    entity = fixture_map.entities[manifest_entity]
    document = managed_document
    field_infos = _entity_fields(live_client, entity_field_infos, entity.name)
    update_values = create_update_values(field_infos, seed=sdt_token(), client=live_client)
    assert update_values
    # "history grew" needs the count before the update; ``>= 1`` after
    # it held for a document that was only ever created.
    versions_before = len(document.history.versions_all(batch_size=5))
    actions_before = len(document.history.actions_all(batch_size=5))
    document.update_fields(**update_values)

    versions = document.history.versions(limit=10)
    assert versions, "an updated managed document must have version history"
    assert len(document.history.versions_all(batch_size=5)) > versions_before
    assert len(document.history.actions_all(batch_size=5)) > actions_before
    assert all(item.version_number is not None for item in versions)
    assert versions == document.history.versions_all(batch_size=5)[: len(versions)]
    newest = versions[0]
    assert newest.id == document.document_id
    assert newest.to_dict().get("links") is None

    version = document.history.version(version=cast(str, newest.version))
    assert version is not None
    assert version.version == newest.version
    assert isinstance(version.values, list)
    changed = {item.name for item in version.changed_values}
    field_name, expected = next(iter(update_values.items()))
    if changed:
        assert field_name in changed or version.value_of(field_name) is not None
    field_record = document.history.field(field_name, version=cast(int, newest.version_number))
    if field_record is not None:
        assert field_record.field_name == field_name
        assert field_record.version == newest.version_number
        assert field_record.value == expected

    items = document.history.version_items(version=cast(str, newest.version))
    assert isinstance(items, list)

    actions = document.history.actions(limit=5)
    assert actions, "a created and updated document must have action history"
    assert all(item.action_type for item in actions)
    edits = document.history.actions(action_type=["DOCUMENT_CREATE", "DOCUMENT_EDIT"], limit=5)
    assert {item.action_type for item in edits} <= {"DOCUMENT_CREATE", "DOCUMENT_EDIT"}
    everything = document.history.actions_all(batch_size=2)
    assert len(everything) >= len(actions)
    action = document.history.action(action_id=cast(str, actions[0].action_id))
    assert action is not None
    assert action.action_id == actions[0].action_id
    assert isinstance(action.items, list)
    assert document.history.action(action_id="00000000-0000-0000-0000-000000000000") is None


@pytest.mark.live_data
def test_live_document_comment_categories(
    manifest_entity: str,
    managed_document: Any,
    sdt_token: Any,
) -> None:
    document = managed_document
    text = f"live-category-{sdt_token('sdt-comment')}"
    created = document.comments.create(text=text, category="GENERAL")
    comment = next(item for item in created if item.detail == text)
    assert comment.id is not None

    updated = document.comments.update_category(comment_id=comment.id, category="PROGRESS")
    assert updated.id == comment.id
    assert updated.category == "PROGRESS"
    assert updated.detail == text

    categories = {item.category: item.count for item in document.comments.categories()}
    assert categories.get("PROGRESS", 0) >= 1
    refreshed = next(item for item in document.comments.list() if item.id == comment.id)
    assert refreshed.category == "PROGRESS"


@pytest.mark.live_data
def test_live_document_filtered_list_and_get_many(
    manifest_entity: str,
    live_client: Any,
    fixture_map: Any,
    managed_document: Any,
    secondary_managed_document: Any,
    entity_field_infos: dict[str, dict[str, EntityFieldInfo]],
) -> None:
    entity = fixture_map.entities[manifest_entity]
    first, second = managed_document, secondary_managed_document
    field_infos = _entity_fields(live_client, entity_field_infos, entity.name)
    string_field = next(
        (
            name
            for name, info in field_infos.items()
            if info.data_type == "STRING"
            and isinstance(first.fields.get(name), str)
            and first.fields.get(name)
        ),
        None,
    )
    if string_field is None:
        pytest.skip(f"{entity.name}: no populated STRING field to filter on")

    filtered = live_client.documents.list(
        entity_type_name=entity.name,
        where={string_field: first.fields[string_field]},
        limit=10,
    )
    assert any(item.document_id == first.document_id for item in filtered)
    assert all(item.fields.get(string_field) == first.fields[string_field] for item in filtered)
    everything = live_client.documents.list_all(
        entity_type_name=entity.name,
        where={string_field: first.fields[string_field]},
        batch_size=5,
        max_items=20,
    )
    assert any(item.document_id == first.document_id for item in everything)

    # The walk follows the server's reported total instead of stopping at
    # the first short page. A tenant that clamps `limit` returns fewer rows than
    # asked for on every page, which used to end the walk after one batch -- so
    # paging one row at a time must reach the same set as paging five at a time.
    one_at_a_time = live_client.documents.list_all(
        entity_type_name=entity.name,
        where={string_field: first.fields[string_field]},
        batch_size=1,
        max_items=20,
    )
    assert [item.document_id for item in one_at_a_time] == [item.document_id for item in everything]

    missing_id = "00000000-0000-0000-0000-000000000000"
    many = live_client.documents.get_many(
        entity_type_name=entity.name,
        document_ids=[second.document_id, first.document_id, missing_id],
    )
    assert [item.document_id for item in many] == [second.document_id, first.document_id]


@pytest.mark.live_data
def test_live_document_insight_copy(
    manifest_entity: str,
    managed_document: Any,
    secondary_managed_document: Any,
    sdt_token: Any,
) -> None:
    from sasvi.insights import InsightCell

    source, target = managed_document, secondary_managed_document
    name = f"sdt-copy-{sdt_token('sdt-insight')}"
    created = source.insights.create(name=name, cells=[InsightCell.text("<p>copy me</p>")])
    assert created.id is not None

    copied = target.insights.copy_from(source, insight_ids=[created.id])
    assert len(copied) == 1
    assert copied[0].id != created.id
    assert copied[0].name == name
    assert any(item.id == copied[0].id for item in target.insights.list())
    with pytest.raises(DocumentOperationError):
        target.insights.copy_from(target, insight_ids=[copied[0].id])


# live-waiver: ChildHistoryManager.version / version_async / version_items / version_items_async
# and versions_all: the manifest fixtures create each child once, so there is no child version
# beyond the create to fetch, and versions() (exercised in test_relationships_live) covers the
# parent-version walk.
# live-waiver: WorkspacesManager.copy_from / copy_from_async share the sheet-copy path with
# InsightsManager.copy_from (exercised above); the only difference is the WORKSHEET type filter.
# live-waiver: Document.clear_fields, Document.clear_fields_async, ChildDocument.clear_fields,
# ChildDocument.clear_fields_async -- send {name: None} through the same PATCH that
# update_fields sends in the CRUD cycle above; the manifest does not say which
# fields are nullable, so a blind clear could hit a required field. Pinned offline
# in tests/test_capabilities.py.
# live-waiver: Document.apply_update, Document.apply_update_async -- replay the
# operations prepare_update returns, the same PATCH update_fields sends above;
# the preview/apply split is pinned offline in tests/test_import_cycle_cuts.py.
# live-waiver: DocumentCollection.bulk_upsert_links, bulk_upsert_links_async -- links need
# two documents of types joined by a relationship type; the manifest's relationship is
# exercised through DocumentRelationshipsManager.create in test_relationships_live, which
# sends the same link body one at a time. Chunking is pinned in tests/test_bulk_operations.py
# and, for the async twin, tests/test_bulk_operations_async.py.
# live-waiver: DocumentCollection.submit_async_job, submit_async_job_async -- submits a
# LOAD_DOCUMENT job against a tenant data store; nothing in the sdt_ namespace is loadable
# from a store the suite owns. Pinned offline in tests/test_bulk_operations.py and
# tests/test_bulk_operations_async.py.


@pytest.mark.live_data
def test_live_document_list_contains_a_created_document(
    manifest_entity: str,
    live_client: Any,
    fixture_map: Any,
    managed_document: Any,
) -> None:
    """A listing of the manifest entity names the document this test created.

    The read-only listing it replaces looped over ``documents[:1]`` and passed
    on an empty tenant.
    """
    # The suite's documents are LIFO-deleted per test, so a read-only
    # listing proves nothing on a blank tenant; list what was just created.
    entity = fixture_map.entities[manifest_entity]
    documents = live_client.documents.list_all(entity_type_name=entity.name, batch_size=50)
    assert isinstance(documents, list)
    assert any(item.document_id == managed_document.document_id for item in documents)
    loaded = live_client.documents.get(
        entity_type_name=entity.name, document_id=managed_document.document_id
    )
    assert loaded is not None
    assert loaded.document_id == managed_document.document_id

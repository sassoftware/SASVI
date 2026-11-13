# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Relationship-link and child-document lifecycles over the manifest namespace.

Migrated from the relationship/child halves of the legacy investigation-driven
``test_documents_live.py`` and the retired probe-driven dynamic suite. The
checked-in manifest guarantees the link/child capabilities (styled ``sdt_employment``, symmetric
``sdt_knows``, ``sdt_person``/``sdt_note`` child), so the old probe flags
(``child_delete_supported``, ``child_image_upload_supported``) are gone and
tests parametrize over manifest ids at collection time.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

import pytest

from sasvi import ChildImageCreateInput
from sasvi.documents import RelationshipLinkUpdate
from sasvi.errors import DocumentConflictError, DocumentOperationError
from tests import shared_loop
from tests._lock_free_put import _put_internal_document_with_if_match

from .residual import field_info_map
from .support import (
    CleanupRegistry,
    create_field_values,
    create_managed_document,
    create_update_values,
    image_category_or_skip,
)

pytestmark = [pytest.mark.live, pytest.mark.live_data]


def _listed_link_ids(document, *, relationship_name: str | None = None) -> set[str]:
    return {
        str(link.id)
        for link in document.relationships.list(relationship_name=relationship_name)
        if link.id is not None
    }


def test_live_link_relationship_lifecycle(
    live_client,
    fixture_map,
    manifest_link: str,
    linked_documents,
) -> None:
    spec = fixture_map.relationships[manifest_link].spec
    from_doc, to_doc, link = linked_documents
    assert from_doc.document_type == spec.from_entity
    assert to_doc.document_type == spec.to_entity
    # Two fresh, distinct endpoint documents — even for the symmetric
    # self-relationship, which links two different sdt_person docs.
    assert (from_doc.document_type, from_doc.document_id) != (
        to_doc.document_type,
        to_doc.document_id,
    )
    link_id = getattr(link, "id", None)
    assert link_id is not None
    link_id = str(link_id)

    # Forward traversal (filtered by the relationship type name).
    forward = from_doc.relationships.list(relationship_name=spec.relationship_name)
    fetched = next((item for item in forward if str(item.id) == link_id), None)
    assert fetched is not None
    assert fetched.to_dict()["id"] == link_id
    assert fetched.relationship_type_name == spec.relationship_name
    assert {fetched.from_object_id, fetched.to_object_id} == {
        from_doc.document_id,
        to_doc.document_id,
    }

    # Reverse traversal: the link is visible from the to-side document too.
    # For sdt_knows (symmetric: true, from == to == sdt_person) this proves
    # the symmetric reverse direction resolves to the same link.
    reverse = to_doc.relationships.list()
    reverse_match = next((item for item in reverse if str(item.id) == link_id), None)
    assert reverse_match is not None
    assert {reverse_match.from_object_id, reverse_match.to_object_id} == {
        from_doc.document_id,
        to_doc.document_id,
    }

    # Id-addressed reads on both surfaces.
    by_id = from_doc.relationships.get(relationship_link_id=link_id)
    assert by_id is not None and by_id.id == link_id
    assert by_id.other_end(from_doc.document_type, from_doc.document_id) == (
        to_doc.document_type,
        to_doc.document_id,
    )
    root = live_client.documents.relationships.get(relationship_link_id=link_id)
    assert root is not None and root.id == link_id
    assert live_client.documents.relationships.get(relationship_link_id=f"{link_id}-nope") is None

    # Edit: manifest relationships declare no business fields and no validity
    # window, so the round-trip is observed on the link's system fields: the
    # PUT (guarded by the link's ETag as If-Match) bumps the stored version and
    # touches last_updated_at, while validFrom stays unset because the server
    # silently drops validity bounds on types without a window (live-verified
    # 2026-09-13 on a blank tenant).
    before_version = int(fetched.field_values_dict()["version"])
    updated = from_doc.relationships.update(
        relationship_link_id=link_id,
        changes=RelationshipLinkUpdate(valid_from=datetime(2024, 1, 1, tzinfo=timezone.utc)),
    )
    assert updated.id == link_id
    assert int(updated.field_values_dict()["version"]) == before_version + 1
    assert updated.valid_from is None
    reread = live_client.documents.relationships.get(relationship_link_id=link_id)
    assert reread is not None
    assert int(reread.field_values_dict()["version"]) == before_version + 1
    with pytest.raises(DocumentOperationError):
        to_doc.relationships.update(relationship_link_id=link_id)

    # Audit: versions and actions after the edit.
    versions = from_doc.relationships.versions(relationship_link_id=link_id)
    assert versions
    assert (
        versions
        == live_client.documents.relationships.versions_all(
            relationship_link_id=link_id, batch_size=5
        )[: len(versions)]
    )
    version = from_doc.relationships.version(
        relationship_link_id=link_id, version=str(versions[0].version)
    )
    assert version is not None
    assert version.version == versions[0].version
    actions = from_doc.relationships.actions(relationship_link_id=link_id)
    assert actions
    assert (
        actions
        == live_client.documents.relationships.actions_all(
            relationship_link_id=link_id, batch_size=5
        )[: len(actions)]
    )
    action = from_doc.relationships.action(
        relationship_link_id=link_id, action_id=str(actions[0].action_id)
    )
    assert action is not None
    assert action.action_id == actions[0].action_id

    from_doc.relationships.remove(relationship_link_id=link_id)
    assert link_id not in _listed_link_ids(from_doc, relationship_name=spec.relationship_name)
    assert link_id not in _listed_link_ids(to_doc)
    assert live_client.documents.relationships.get(relationship_link_id=link_id) is None
    with pytest.raises(DocumentOperationError):
        live_client.documents.relationships.remove(relationship_link_id=link_id)


# live-waiver: DocumentRelationshipsService.update(body=...) is the raw escape hatch of the
# typed update exercised above; it sends the caller's payload unchanged through the same
# ETag-guarded PUT.


def test_live_child_lifecycle(
    live_client,
    fixture_map,
    manifest_child: str,
    child_document,
    sdt_token: Callable[..., str],
) -> None:
    child_fixture = fixture_map.children[manifest_child]
    child_name = child_fixture.child.name
    assert child_document.child_type == child_name
    assert child_document.parent_type == child_fixture.parent

    parent = live_client.documents.get(
        entity_type_name=child_document.parent_type,
        document_id=child_document.parent_id,
    )
    assert parent is not None

    child_types = parent.children.types()
    assert child_name in child_types
    all_children = parent.children.list_all()
    assert child_name in all_children
    assert any(created.child_id == child_document.child_id for created in all_children[child_name])

    fetched_child = parent.children.of(child_name).get(child_id=child_document.child_id)
    assert fetched_child is not None
    assert fetched_child.child_id == child_document.child_id
    assert fetched_child.to_dict()["child_id"] == child_document.child_id
    assert child_document.raw_dict()["id"] == child_document.child_id

    child_field_infos = field_info_map(
        live_client.admin.entity_types.child_fields(
            parent_name=child_fixture.parent,
            child_name=child_name,
        )
    )
    child_update = create_update_values(
        child_field_infos,
        seed=sdt_token("sdt-child-update"),
        client=live_client,
    )
    assert child_update
    child_document.update_fields(**child_update)
    child_document.refresh()
    for name, value in child_update.items():
        assert child_document.fields[name] == value

    try:
        child_versions = child_document.history.versions()
    except DocumentOperationError as exc:
        if "history" in str(exc).lower() and "not available" in str(exc).lower():
            pytest.skip(f"tenant does not expose child history: {exc}")
        raise
    assert isinstance(child_versions, list)
    for entry in child_versions[:1]:
        assert entry.id == child_document.child_id
        assert entry.parent_version is not None

    child_document.delete()
    assert parent.children.of(child_name).get(child_id=child_document.child_id) is None


def test_live_child_lifecycle_async(
    live_client,
    fixture_map,
    manifest_child: str,
    cleanup_registry: CleanupRegistry,
    sdt_token: Callable[..., str],
) -> None:
    """The async child twins run the same lifecycle as the sync test above."""
    child_fixture = fixture_map.children[manifest_child]
    child_name = child_fixture.child.name
    parent = create_managed_document(
        live_client,
        entity_type_name=child_fixture.parent,
        field_infos=field_info_map(
            live_client.admin.entity_types.fields(name=child_fixture.parent)
        ),
        cleanup=cleanup_registry,
        seed=sdt_token(),
    )
    child_field_infos = field_info_map(
        live_client.admin.entity_types.child_fields(
            parent_name=child_fixture.parent,
            child_name=child_name,
        )
    )
    values = create_field_values(
        child_field_infos, seed=sdt_token("sdt-child-async"), client=live_client
    )
    update = create_update_values(
        child_field_infos, seed=sdt_token("sdt-child-async-update"), client=live_client
    )
    assert update
    collection = parent.children.of(child_name)

    async def lifecycle() -> None:
        created = await collection.create_async(field_values=values)

        async def _delete_child() -> None:
            current = await collection.get_async(child_id=created.child_id)
            if current is not None:
                await current.delete_async()

        cleanup_registry.add(
            f"delete-child:{manifest_child}:{created.child_id}",
            lambda: shared_loop.run(_delete_child()),
        )
        for name, value in values.items():
            assert created.fields[name] == value

        assert child_name in await parent.children.types_async()
        grouped = await parent.children.list_all_async()
        assert any(child.child_id == created.child_id for child in grouped[child_name])
        page = await collection.list_async(limit=100)
        assert any(child.child_id == created.child_id for child in page)
        fetched = await collection.get_async(child_id=created.child_id)
        assert fetched is not None
        assert await fetched.fetch_entity_type_mode_async() == "MANAGED"

        await fetched.update_fields_async(**update)
        await created.refresh_async()
        for name, value in update.items():
            assert created.fields[name] == value

        await collection.delete_async(child_id=created.child_id)
        assert await collection.get_async(child_id=created.child_id) is None

    shared_loop.run(lifecycle())


def test_live_child_images(
    live_client,
    live_tier: int,
    fixture_map,
    manifest_child: str,
    cleanup_registry: CleanupRegistry,
    sdt_token: Callable[..., str],
) -> None:
    child_fixture = fixture_map.children[manifest_child]
    child_name = child_fixture.child.name
    # Fails at tier 3 when the tenant prerequisite is missing.
    category = image_category_or_skip(live_client, child_name, tier=live_tier)

    parent = create_managed_document(
        live_client,
        entity_type_name=child_fixture.parent,
        field_infos=field_info_map(
            live_client.admin.entity_types.fields(name=child_fixture.parent)
        ),
        cleanup=cleanup_registry,
        seed=sdt_token(),
    )
    child_field_infos = field_info_map(
        live_client.admin.entity_types.child_fields(
            parent_name=child_fixture.parent,
            child_name=child_name,
        )
    )

    # Create the child with an image attached in the same call.
    create_png = b"\x89PNG\r\n\x1a\nchild-create-live-suite"
    child_values = create_field_values(
        child_field_infos,
        seed=sdt_token("sdt-child-image"),
        client=live_client,
    )
    created = parent.children.of(child_name).create(
        field_values=child_values,
        images=[
            ChildImageCreateInput(
                file=create_png,
                name="child-created-image.png",
                content_type="image/png",
                category=category,
                description="created with child",
                display_order=0,
            )
        ],
    )

    def _delete_child() -> None:
        current = parent.children.of(child_name).get(child_id=created.child_id)
        if current is not None:
            current.delete()

    cleanup_registry.add(f"delete-child:{manifest_child}:{created.child_id}", _delete_child)

    created.refresh()
    for name, value in child_values.items():
        assert created.fields[name] == value
    images = created.images.list()
    assert images
    first_image = images[0]
    # The read-back category is the one the image was created with.
    assert first_image.category == category
    assert created.images.get(attachment_id=first_image.id) is not None
    assert created.images.download(attachment_id=first_image.id) == create_png

    # Image lifecycle on the existing child: upload, list, get, download.
    lifecycle_png = b"\x89PNG\r\n\x1a\nchild-live-suite"
    uploaded = created.images.upload(
        file=lifecycle_png,
        name="child-live-image.png",
        content_type="image/png",
        category=category,
    )
    image_id = str(uploaded.id)
    # The category must survive the upload and every read-back.
    assert uploaded.category == category
    listed = created.images.list()
    assert [item.category for item in listed if str(item.id) == image_id] == [category]
    fetched = created.images.get(attachment_id=image_id)
    assert fetched is not None
    assert fetched.category == category
    assert created.images.download(attachment_id=image_id) == lifecycle_png

    # The async create uploads through the async Files client and patches the
    # parent under the same lock.
    async_png = b"\x89PNG\r\n\x1a\nchild-create-async-live-suite"
    async_values = create_field_values(
        child_field_infos,
        seed=sdt_token("sdt-child-image-async"),
        client=live_client,
    )
    async_created = shared_loop.run(
        parent.children.of(child_name).create_async(
            field_values=async_values,
            images=[
                ChildImageCreateInput(
                    file=async_png,
                    name="child-created-async.png",
                    content_type="image/png",
                    category=category,
                )
            ],
        )
    )

    def _delete_async_child() -> None:
        current = parent.children.of(child_name).get(child_id=async_created.child_id)
        if current is not None:
            current.delete()

    cleanup_registry.add(
        f"delete-child:{manifest_child}:{async_created.child_id}", _delete_async_child
    )
    (async_image,) = async_created.images.list()
    assert async_image.category == category
    assert async_created.images.download(attachment_id=async_image.id) == async_png


def test_live_child_image_delete(
    live_client,
    live_tier: int,
    fixture_map,
    manifest_child: str,
    cleanup_registry: CleanupRegistry,
    sdt_token: Callable[..., str],
) -> None:
    """A child image is deleted and stays gone on a fresh read.

    The delete went to a child files route the spec does not define and the
    service answered 405, so no child image could ever be removed.
    """
    child_fixture = fixture_map.children[manifest_child]
    child_name = child_fixture.child.name
    category = image_category_or_skip(live_client, child_name, tier=live_tier)

    parent = create_managed_document(
        live_client,
        entity_type_name=child_fixture.parent,
        field_infos=field_info_map(
            live_client.admin.entity_types.fields(name=child_fixture.parent)
        ),
        cleanup=cleanup_registry,
        seed=sdt_token(),
    )
    child_field_infos = field_info_map(
        live_client.admin.entity_types.child_fields(
            parent_name=child_fixture.parent,
            child_name=child_name,
        )
    )
    child = parent.children.of(child_name).create(
        field_values=create_field_values(
            child_field_infos, seed=sdt_token("sdt-child-imgdel"), client=live_client
        ),
    )
    uploaded = child.images.upload(
        file=b"\x89PNG\r\n\x1a\nchild-delete-live-suite",
        name="child-delete-image.png",
        content_type="image/png",
        category=category,
    )
    image_id = str(uploaded.id)
    # The category must survive the upload.
    assert uploaded.category == category
    fetched = child.images.get(attachment_id=image_id)
    assert fetched is not None
    assert fetched.category == category

    child.images.delete(attachment_id=image_id)

    reread = live_client.documents.get(
        entity_type_name=child_fixture.parent, document_id=parent.document_id
    )
    assert reread is not None
    fresh_child = reread.children.of(child_name).get(child_id=child.child_id)
    assert fresh_child is not None
    assert all(str(item.id) != image_id for item in fresh_child.images.list())
    assert fresh_child.images.get(attachment_id=image_id) is None


def test_live_child_image_round_trip_async(
    live_client,
    live_tier: int,
    fixture_map,
    manifest_child: str,
    cleanup_registry: CleanupRegistry,
    sdt_token: Callable[..., str],
) -> None:
    """The child image calls are natively async and keep the sync round trip."""
    child_fixture = fixture_map.children[manifest_child]
    child_name = child_fixture.child.name
    category = image_category_or_skip(live_client, child_name, tier=live_tier)

    parent = create_managed_document(
        live_client,
        entity_type_name=child_fixture.parent,
        field_infos=field_info_map(
            live_client.admin.entity_types.fields(name=child_fixture.parent)
        ),
        cleanup=cleanup_registry,
        seed=sdt_token(),
    )
    child_field_infos = field_info_map(
        live_client.admin.entity_types.child_fields(
            parent_name=child_fixture.parent,
            child_name=child_name,
        )
    )
    child = parent.children.of(child_name).create(
        field_values=create_field_values(
            child_field_infos, seed=sdt_token("sdt-child-imgasync"), client=live_client
        ),
    )
    png = b"\x89PNG\r\n\x1a\nchild-async-live-suite"

    async def round_trip() -> tuple[object, ...]:
        uploaded = await child.images.upload_async(
            file=png, name="child-async-image.png", content_type="image/png", category=category
        )
        listed = await child.images.list_async()
        fetched = await child.images.get_async(attachment_id=uploaded.id)
        content = await child.images.download_async(attachment_id=uploaded.id)
        await child.images.delete_async(attachment_id=uploaded.id)
        gone = await child.images.get_async(attachment_id=uploaded.id)
        return uploaded, listed, fetched, content, gone

    # One loop for the session: the client's async connections belong to it.
    uploaded, listed, fetched, content, gone = shared_loop.run(round_trip())

    image_id = str(getattr(uploaded, "id", ""))
    assert getattr(uploaded, "category", None) == category
    assert image_id in {str(item.id) for item in listed}  # type: ignore[attr-defined]
    assert fetched is not None
    assert content == png
    assert gone is None


def test_live_child_writes_on_a_parent_with_a_workspace(
    live_client,
    fixture_map,
    manifest_child: str,
    child_document,
    sdt_token: Callable[..., str],
) -> None:
    """A saved workspace on the parent must not break child writes.

    Child writes PUT the whole parent, sheets included. The generated model read
    the stored cell type ``Live`` as ``LIVE`` and the Data Hub rejected the PUT
    with 400 DH9032, so every child create, update and delete on a parent with a
    workspace failed until the workspace was deleted in the UI.
    """
    child_fixture = fixture_map.children[manifest_child]
    child_name = child_fixture.child.name
    parent_type = child_document.parent_type
    parent_id = child_document.parent_id

    parent = live_client.documents.get(entity_type_name=parent_type, document_id=parent_id)
    assert parent is not None
    workspace = parent.workspaces.create(name=sdt_token("sdt-ws-child"))
    workspace.nodes.add_entity(
        entity_type_name=parent_type, document_id=parent_id, position={"x": 100, "y": 100}
    )

    child_field_infos = field_info_map(
        live_client.admin.entity_types.child_fields(
            parent_name=child_fixture.parent,
            child_name=child_name,
        )
    )
    fresh = live_client.documents.get(entity_type_name=parent_type, document_id=parent_id)
    assert fresh is not None
    created = fresh.children.of(child_name).create(
        field_values=create_field_values(
            child_field_infos, seed=sdt_token("sdt-ws-child-new"), client=live_client
        )
    )
    child_update = create_update_values(
        child_field_infos, seed=sdt_token("sdt-ws-child-upd"), client=live_client
    )
    assert child_update
    child_document.update_fields(**child_update)
    created.delete()

    # The workspace and its node survive the child writes.
    after = live_client.documents.get(entity_type_name=parent_type, document_id=parent_id)
    assert after is not None
    assert workspace.id is not None
    kept = after.workspaces.get(workspace_id=workspace.id)
    assert kept is not None
    assert [node.id for node in kept.nodes.list()] == [f"{parent_type}~{parent_id}"]
    assert after.children.of(child_name).get(child_id=created.child_id) is None


def test_live_child_update_keeps_a_concurrent_parent_edit(
    live_client,
    fixture_map,
    manifest_child: str,
    child_document,
    sdt_token,
) -> None:
    """A parent field edited during a child write must survive it.

    The SDK reads the parent under its lock, so an edit committed while the
    write is in flight is either included or refused. Before the fix the child
    write shipped a body read before the lock with a precondition read after
    it, which on an If-Match-only tenant silently reverted the other edit.

    This also records which precondition the tenant actually enforces: if the
    concurrent edit is refused instead of merged, the server checked the body's
    version, and that is worth recording as a tenant behaviour.
    """
    child_fixture = fixture_map.children[manifest_child]
    child_name = child_fixture.child.name
    parent_type = child_document.parent_type
    parent_id = child_document.parent_id

    parent_field_infos = field_info_map(live_client.admin.entity_types.fields(name=parent_type))
    parent_update = create_update_values(
        parent_field_infos,
        seed=sdt_token("sdt-parent-race"),
        client=live_client,
    )
    if not parent_update:
        pytest.skip(f"no writable parent field on {parent_type} to race with")
    field_name, field_value = next(iter(parent_update.items()))

    # A second handle stands in for the other writer, committing between the
    # moment this handle was bound and the child write below.
    other_writer = live_client.documents.get(entity_type_name=parent_type, document_id=parent_id)
    assert other_writer is not None
    other_writer.update_fields(**{field_name: field_value})

    child_field_infos = field_info_map(
        live_client.admin.entity_types.child_fields(
            parent_name=child_fixture.parent,
            child_name=child_name,
        )
    )
    child_update = create_update_values(
        child_field_infos,
        seed=sdt_token("sdt-child-race"),
        client=live_client,
    )
    assert child_update
    try:
        child_document.update_fields(**child_update)
    except DocumentConflictError:
        # The tenant enforces the body version: the write was refused rather
        # than silently applied over the other edit, which is also correct.
        refreshed_parent = live_client.documents.get(
            entity_type_name=parent_type, document_id=parent_id
        )
        assert refreshed_parent is not None
        assert refreshed_parent.get_field(field_name) == field_value
        return

    refreshed_parent = live_client.documents.get(
        entity_type_name=parent_type, document_id=parent_id
    )
    assert refreshed_parent is not None
    assert refreshed_parent.get_field(field_name) == field_value
    child_document.refresh()
    for name, value in child_update.items():
        assert child_document.fields[name] == value


def test_live_child_write_with_a_stale_precondition_conflicts(
    live_client,
    child_document,
) -> None:
    """A stale precondition must answer 412 as a typed conflict.

    Drives the PUT helper directly with the version the parent carried before
    another writer moved it on, which is the one case optimistic concurrency
    exists for.

    The lock is held for the write. Live-verified 2026-09-16: this tenant checks
    the lock *before* the precondition and answers 403 ("The user does not have
    a lock on the object") to an unlocked PUT, so a test that skips the lock
    never reaches the 412/428 branch it means to exercise.
    """
    datahub = live_client.api.datahub
    parent_type = child_document.parent_type
    parent_id = child_document.parent_id
    parent = live_client.documents.get(entity_type_name=parent_type, document_id=parent_id)
    assert parent is not None
    stale_body = parent.raw
    stale_version = str(parent.raw.field_values.to_dict().get("version"))

    # Actually move the document on. `refresh()` only re-reads it, so the
    # snapshot stayed current and the "stale" precondition matched, which is
    # why this passed a PUT it was meant to refuse (live-verified 2026-09-16).
    mover = live_client.documents.get(entity_type_name=parent_type, document_id=parent_id)
    assert mover is not None
    mover.set_field("bio", f"moved-on-{parent_id[:8]}")
    moved = live_client.documents.get(entity_type_name=parent_type, document_id=parent_id)
    assert str(moved.raw.field_values.to_dict().get("version")) != stale_version

    datahub.create_document_lock(type_=parent_type, id=parent_id)
    try:
        with pytest.raises(DocumentOperationError) as raised:
            _put_internal_document_with_if_match(
                datahub_api=datahub,
                entity_type_name=parent_type,
                document_id=parent_id,
                body=stale_body,
                if_match=stale_version,
            )
    finally:
        datahub.delete_document_lock(type_=parent_type, id=parent_id)

    # The other writer's edit must survive the refused write.
    after = live_client.documents.get(entity_type_name=parent_type, document_id=parent_id)
    assert after.get_field("bio") == f"moved-on-{parent_id[:8]}"

    # Which precondition the tenant enforces is still an open question:
    # 412 means it checked the If-Match header, 428 that it wanted a version in
    # the body. Both are typed errors with their status; only 412 is a conflict.
    assert raised.value.status_code in {412, 428}
    if raised.value.status_code == 412:
        assert isinstance(raised.value, DocumentConflictError)

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime as dt
import os
import time
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass
from dataclasses import field as dc_field
from pathlib import Path
from typing import Any, cast
from uuid import uuid4

import pytest

from sasvi import SVIClient, UserRef
from sasvi._entity_metadata import EntityFieldInfo
from sasvi._generated.datahub.models.relationship_link_field_values import (
    RelationshipLinkFieldValues,
)
from sasvi.admin import AlertDispositionRequirements
from sasvi.alerts import ObjectRef
from sasvi.auth import UsernamePasswordTokenProvider
from sasvi.config import verify_ssl_from_env
from sasvi.documents import ChildDocument, Document
from sasvi.errors import NetworkError, NotFoundError, SVIError, TLSError, ensure_datahub_success
from tests.live_fixtures.tiering import TIER_CONFIG
from tools import _live_env

#: Statuses that mean "not there" or "not yours": the only failures a probe may
#: read as a capability the tenant lacks.
_ABSENCE_STATUSES = frozenset({403, 404})


def is_absence(exc: BaseException) -> bool:
    """Return whether a probe failure means the capability is absent or forbidden.

    Discovery helpers caught every exception and skipped, so a parse
    error or a read timeout looked like a tenant without the feature and a
    broken run ended green with named skips. Anything else must fail.
    """
    if isinstance(exc, NotFoundError):
        return True
    return isinstance(exc, SVIError) and exc.status_code in _ABSENCE_STATUSES


def load_repo_env(path: Path | None = None) -> None:
    # This copy read ``./.env`` relative to the current directory with
    # its own parser, so a pytest run started from a subdirectory saw no
    # tenant while ``tools.live_run`` in the same shell did, and an ``export``
    # line or an inline comment was read differently by the two. One loader.
    _live_env._load_dotenv(path)


def _env(name: str, *aliases: str) -> str | None:
    for candidate in (name, *aliases):
        value = os.environ.get(candidate)
        if value:
            return value
    return None


@dataclass(frozen=True, slots=True)
class LiveSettings:
    base_url: str
    username: str
    # repr=False so `pytest --showlocals` / any traceback frame does not print
    # the tenant password in cleartext (rule 4).
    password: str = dc_field(repr=False)
    verify_ssl: bool | str
    timeout: float


class CleanupRegistry:
    def __init__(self) -> None:
        self._callbacks: list[tuple[str, Callable[[], Any]]] = []

    def add(self, label: str, callback: Callable[[], Any]) -> None:
        self._callbacks.append((label, callback))

    def discard(self, label: str) -> None:
        """Drop a registered cleanup, for a test that already did it itself."""
        self._callbacks = [item for item in self._callbacks if item[0] != label]

    def run(self) -> None:
        errors: list[str] = []
        for label, callback in reversed(self._callbacks):
            try:
                callback()
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{label}: {type(exc).__name__}: {exc}")
        if errors:
            raise AssertionError("Cleanup failures:\n" + "\n".join(errors))


def live_settings_from_env() -> LiveSettings:
    load_repo_env()
    base_url = _env("SASVI_BASE_URL", "VIYA_URL")
    username = _env("SASVI_USERNAME")
    password = _env("SASVI_PASSWORD")
    if not base_url or not username or not password:
        missing = [
            name
            for name, value in (
                ("SASVI_BASE_URL", base_url),
                ("SASVI_USERNAME", username),
                ("SASVI_PASSWORD", password),
            )
            if not value
        ]
        raise RuntimeError(f"Missing live test env vars: {', '.join(missing)}")
    return LiveSettings(
        base_url=base_url,
        username=username,
        password=password,
        # A private parser here rejected the CA bundle path the SDK accepts.
        verify_ssl=verify_ssl_from_env("SASVI_VERIFY_SSL", True),
        timeout=float(_env("SASVI_TIMEOUT") or "30"),
    )


def _warm_client(client: SVIClient, *, attempts: int = 3, delay_seconds: float = 2.0) -> None:
    """Make the first tenant call, retrying a transient network failure.

    The retry caught ``httpx2.TimeoutException`` and ``httpx2.ReadError``,
    but the SDK maps every transport failure to a ``sasvi.errors`` type before
    it leaves the client, so the clause never matched and the session-scoped
    client failed on the first blip. ``TLSError`` is not a ``NetworkError`` and
    is never retried (rule 3).
    """
    for attempt in range(attempts):
        try:
            client.admin.entity_types.list()
            return
        except NetworkError:
            if attempt == attempts - 1:
                raise
            time.sleep(delay_seconds)


def build_live_client(settings: LiveSettings) -> SVIClient:
    # The live harness authenticates with the password grant, which is the
    # only flow a headless run can complete. The other providers and the
    # policy objects below have no tenant-observable behaviour of their own.
    #
    # live-waiver: AuthorizationCodeTokenProvider -- needs an interactive
    # browser redirect and a human at the keyboard; covered offline in
    # tests/test_auth_helpers.py against a fake SASLogon.
    # live-waiver: ClientCredentialsTokenProvider -- needs a registered
    # confidential client with a secret, which the shared test tenant does not
    # have; the grant exchange is covered offline.
    # live-waiver: StaticTokenProvider -- wraps a token the caller already
    # holds and makes no request of its own, so a tenant cannot distinguish it
    # from the password grant used here.
    # live-waiver: configure_logging -- sets up handlers in this process and
    # sends nothing to a tenant.
    # live-waiver: RetryPolicy, HTTPLogPolicy -- computed views over SVIConfig
    # (config.py) with no request of their own; the retry and redaction
    # behaviour they describe is exercised by every live call.
    provider = UsernamePasswordTokenProvider(
        username=settings.username,
        password=settings.password,
        verify_ssl=settings.verify_ssl,
        timeout=settings.timeout,
    )
    client = SVIClient(
        base_url=settings.base_url,
        verify_ssl=settings.verify_ssl,
        timeout=settings.timeout,
        auth=provider,
    )
    # On a certificate failure the harness rebuilt the client with
    # verify_ssl=False and resent the password grant with no opt-in, only a
    # WARNING. The branch was dead (the SDK raises TLSError, not
    # httpx2.ConnectError), so it promised a downgrade it never performed and
    # would have performed one silently had a raw httpx2 error ever escaped.
    # The only way to talk to a self-signed tenant is the explicit knob.
    try:
        _warm_client(client)
    except TLSError as exc:
        client.close()
        exc.add_note(
            "The live harness never disables TLS verification on its own. For a "
            "tenant behind a private CA, set SASVI_VERIFY_SSL to its CA bundle path. "
            "Only for a throwaway self-signed development tenant, set "
            "SASVI_VERIFY_SSL=0 explicitly."
        )
        raise
    except NetworkError:
        client.close()
        raise
    return client


#: Skip reason for a tenant whose fixture type has no image category.
IMAGE_CATEGORY_MISSING = "residual-missing: image-category"


def image_category_or_skip(client: SVIClient, type_name: str, *, tier: int) -> str:
    """The first image category of an entity type, or a tier-aware exit.

    The image tests skipped silently whenever the type declared no
    category, so the image managers were counted as live-covered without a
    tenant ever running them. The category is a tenant prerequisite: a tier-3
    session fails without it, a lower tier skips with the named reason.
    The manifest declares one per image-test type (``file_categories``)
    and ``tools.live_provision apply`` writes it.
    """
    entity_type = client.admin.entity_types.get(name=type_name)
    categories = {} if entity_type is None else getattr(entity_type, "image_categories", {})
    if isinstance(categories, dict) and categories:
        return sorted(categories)[0]
    message = (
        f"{IMAGE_CATEGORY_MISSING} ({type_name!r} declares no image category; run "
        "`python -m tools.live_provision apply`, which writes the manifest's file_categories)"
    )
    if tier >= TIER_CONFIG:
        pytest.fail(message, pytrace=False)
    pytest.skip(message)


def unique_token(prefix: str = "sdk-live") -> str:
    return f"{prefix}-{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:8]}"


def _field_max_length(field_info: EntityFieldInfo) -> int | None:
    for key in ("maxLength", "max_length", "length", "size"):
        value = field_info.additional_properties.get(key)
        if isinstance(value, int) and value > 0:
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
    return None


def _truncate_string(value: str, *, field_info: EntityFieldInfo) -> str:
    max_length = _field_max_length(field_info)
    if max_length is not None:
        return value[:max_length]
    return value


def _reference_list_code(
    client: SVIClient | None,
    *,
    list_name: str | None,
) -> str | None:
    if client is None or not list_name:
        return None
    reference_list = client.admin.reference_lists.get(name=list_name)
    if reference_list is None:
        return None
    items = reference_list.items.list()
    if not items:
        return None
    return str(items[0].code)


def sample_field_value(
    field_info: EntityFieldInfo,
    *,
    seed: str,
    client: SVIClient | None = None,
) -> Any:
    data_type = field_info.data_type or "STRING"
    constrained_code = _reference_list_code(
        client,
        list_name=field_info.constraining_list_name,
    )
    if constrained_code is not None:
        if field_info.allow_multiple_selections:
            return [constrained_code]
        return constrained_code
    if data_type == "DATE":
        return dt.date(2000, 1, 1)
    if data_type in {"TIMESTAMP", "TIMESTAMP_WITH_TIME_ZONE"}:
        return dt.datetime(2000, 1, 1, 12, 0, tzinfo=dt.timezone.utc)
    if data_type == "BOOLEAN":
        return True
    if data_type in {"INTEGER", "LONG", "SMALLINT"}:
        return 1
    if data_type in {"FLOAT", "DOUBLE", "NUMERIC"}:
        return 1.5
    if data_type == "JSON":
        return {"seed": seed, "field": field_info.name}
    if field_info.allow_multiple_selections:
        return [_truncate_string(seed, field_info=field_info)]
    return _truncate_string(f"{seed}-{field_info.name}", field_info=field_info)


def create_field_values(
    field_infos: dict[str, EntityFieldInfo],
    *,
    seed: str,
    include_required_only: bool = False,
    client: SVIClient | None = None,
) -> dict[str, Any]:
    selected = [
        info
        for info in field_infos.values()
        if info.writable and (info.required or not include_required_only)
    ]
    if not selected:
        return {}
    values = {
        info.name: sample_field_value(info, seed=seed, client=client)
        for info in selected
        if info.required
    }
    if not values:
        primary = selected[: min(2, len(selected))]
        values = {info.name: sample_field_value(info, seed=seed, client=client) for info in primary}
    return values


def create_update_values(
    field_infos: dict[str, EntityFieldInfo],
    *,
    seed: str,
    client: SVIClient | None = None,
) -> dict[str, Any]:
    selected = [info for info in field_infos.values() if info.writable]
    if not selected:
        return {}
    info = selected[0]
    return {info.name: sample_field_value(info, seed=seed, client=client)}


def create_disposition_document_fields(
    requirements: AlertDispositionRequirements,
    *,
    username: str,
    seed: str,
) -> dict[str, Any]:
    values: dict[str, Any] = {}
    for field in requirements.document_field_requirements():
        default_value = field.default_value
        if default_value not in (None, "", [], {}):
            values[field.name] = default_value
            continue
        if field.constraining_list_name:
            options = field.reference_options(field_values=values)
            if options:
                if field.allow_multiple_selections:
                    values[field.name] = [options[0].code]
                else:
                    values[field.name] = options[0].code
                continue
        data_type = (field.data_type or "STRING").upper()
        if data_type == "USER_GROUP":
            user_value: Any = UserRef(username)
            if field.allow_multiple_selections:
                user_value = [user_value]
            values[field.name] = user_value
            continue
        if data_type == "BOOLEAN":
            values[field.name] = True
            continue
        if data_type in {"INTEGER", "LONG", "SMALLINT"}:
            values[field.name] = 1
            continue
        if data_type in {"FLOAT", "DOUBLE", "NUMERIC"}:
            values[field.name] = 1.5
            continue
        text_value = f"{seed}-{field.name}"
        if field.allow_multiple_selections:
            values[field.name] = [text_value]
        else:
            values[field.name] = text_value
    return values


def create_managed_document(
    client: SVIClient,
    *,
    entity_type_name: str,
    field_infos: dict[str, EntityFieldInfo],
    cleanup: CleanupRegistry,
    seed: str,
) -> Document:
    document = client.documents.create(
        entity_type_name=entity_type_name,
        field_values=create_field_values(field_infos, seed=seed, client=client),
    )

    def _delete_document() -> None:
        current = client.documents.get(
            entity_type_name=entity_type_name,
            document_id=document.document_id,
        )
        if current is not None:
            current.delete()

    cleanup.add(f"delete:{entity_type_name}:{document.document_id}", _delete_document)
    return document


def create_child_document(
    parent: Document,
    *,
    child_type_name: str,
    field_infos: dict[str, EntityFieldInfo],
    seed: str,
) -> ChildDocument:
    return parent.children.of(child_type_name).create(
        field_values=create_field_values(
            field_infos,
            seed=seed,
            client=getattr(getattr(parent, "_runtime", None), "client", None),
        ),
    )


def create_relationship_values(
    field_infos: dict[str, EntityFieldInfo],
    *,
    seed: str,
    client: SVIClient,
) -> RelationshipLinkFieldValues:
    values = RelationshipLinkFieldValues()
    values.additional_properties.update(
        create_field_values(field_infos, seed=seed, include_required_only=True, client=client)
    )
    return values


def discover_existing_document(
    client: SVIClient,
    *,
    entity_type_name: str,
    limit: int = 20,
) -> Document | None:
    documents = client.documents.list(entity_type_name=entity_type_name, limit=limit)
    if not documents:
        return None
    documents.sort(key=lambda document: document.document_id)
    return documents[0]


def object_ref(document: Document) -> ObjectRef:
    return ObjectRef.from_document(document)


@contextmanager
def document_lock(document: Document):
    runtime = cast(Any, getattr(document, "_runtime", None))
    if runtime is None:
        raise RuntimeError("Document does not expose a runtime for live-test locking")
    ensure_datahub_success(
        runtime.datahub_api.create_document_lock(
            type_=runtime.document_type,
            id=runtime.document_id,
        )
    )
    try:
        yield document
    finally:
        runtime.datahub_api.delete_document_lock(
            type_=runtime.document_type,
            id=runtime.document_id,
        )


def eventually(
    predicate: Callable[[], bool],
    *,
    timeout_seconds: float = 30.0,
    interval_seconds: float = 1.0,
) -> None:
    deadline = time.monotonic() + timeout_seconds
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            if predicate():
                return
        except Exception as exc:  # noqa: BLE001
            last_error = exc
        time.sleep(interval_seconds)
    if last_error is not None:
        raise last_error
    raise AssertionError("Condition was not satisfied before the timeout expired")

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Live synonym and phonetic search through ``modes=`` (tier 3).

Each test reads the tenant's SAND settings and the ``sdt_person`` field
features first and skips with a ``residual-missing:`` reason when one is off.
The tests never change a tenant-wide setting or a type configuration: both
need a reindex and affect every user. They write one ``sdt_person`` record
and, for synonyms, one unique synonym entry, and remove both in cleanup. The
synonym test reindexes ``sdt_person`` after its add, the same scoped reindex
the reindex recipe test runs, because a synonym reaches only data indexed
after it.

Turning on the two ``*DefaultSearchEnabled`` settings these tests need broke
prompted disposition requests in the alert service on the 2026-10-20 tenant.
Turn them off again after a run.
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from sasvi.admin import Synonym
from sasvi.search import F, Q

from . import residual
from .support import eventually

pytestmark = [pytest.mark.live, pytest.mark.live_config]

#: Bounded wait for a new record, or a new synonym, to reach search.
MODES_TIMEOUT_SECONDS = 180.0

#: The SAND settings each mode needs, observed live on 2026-10-20: with only
#: the first of a pair on, synonym-mode queries returned no synonym matches.
_MODE_SETTINGS = {
    "synonym": ("synonymSearchEnabled", "synonymDefaultSearchEnabled"),
    "phonetic": ("phoneticSearchEnabled", "phoneticDefaultSearchEnabled"),
}


def _setting_enabled(client, name: str) -> bool:
    response = client.custom.request("GET", f"/svi-sand/admin/settings/{name}")
    if response.status_code != 200:
        return False
    value = response.json().get("value")
    return value is True or str(value).lower() == "true"


def _field_with_feature(client, type_name: str, feature: str) -> str | None:
    record = client.admin.search_types.get(name=type_name)
    if record is None:
        return None
    raw = record.raw_dict()
    fields = raw.get("fields") if isinstance(raw, dict) else None
    if not isinstance(fields, dict):
        return None
    for name, spec in fields.items():
        if not isinstance(spec, dict) or spec.get("type") != "text":
            continue
        features = (spec.get("options") or {}).get("features") or []
        if feature in features:
            return str(name)
    return None


def _mode_prerequisites_or_skip(client, type_name: str, mode: str) -> str:
    """Return the text field that carries ``mode``, or skip when anything is off.

    Read-only: the test never changes a tenant-wide setting or a type's
    configuration, because both need a reindex and affect every user.
    """
    for setting in _MODE_SETTINGS[mode]:
        if not _setting_enabled(client, setting):
            pytest.skip(residual.skip_reason(f"SAND setting {setting} is off"))
    field_name = _field_with_feature(client, type_name, mode)
    if field_name is None:
        pytest.skip(residual.skip_reason(f"no {type_name} text field has the {mode} feature"))
    return field_name


def _modes_record(client, entity_name: str, cleanup_registry, sdt_token, *, field_name, text):
    """Create one ``sdt_person`` whose ``field_name`` holds ``text`` (LIFO-cleaned)."""
    document = client.documents.create(
        entity_type_name=entity_name,
        field_values={"full_name": sdt_token("sdt-modes"), field_name: text},
    )

    def _delete_document() -> None:
        current = client.documents.get(
            entity_type_name=entity_name, document_id=document.document_id
        )
        if current is not None:
            current.delete()

    cleanup_registry.add(f"delete:{entity_name}:{document.document_id}", _delete_document)
    return document


def test_live_search_synonym_mode_matches_a_synonym(
    live_client, fixture_map, cleanup_registry, sdt_token
) -> None:
    """``modes=["synonym"]`` finds a record through the tenant's synonym list."""
    type_name = fixture_map.entities[residual.PREFERRED_ACTIONABLE_ENTITY].name
    field_name = _mode_prerequisites_or_skip(live_client, type_name, "synonym")
    suffix = uuid4().hex[:10]
    indexed, other = f"sdtsyna{suffix}", f"sdtsynb{suffix}"
    _modes_record(
        live_client,
        type_name,
        cleanup_registry,
        sdt_token,
        field_name=field_name,
        text=f"{indexed} probe",
    )
    search = live_client.search.types(type_name)
    eventually(lambda: search.text(indexed).count() >= 1, timeout_seconds=MODES_TIMEOUT_SECONDS)

    synonym = Synonym.expansion([indexed, other])
    live_client.admin.synonyms.add(synonym)
    cleanup_registry.add(
        f"synonym:{synonym.terms}", lambda: live_client.admin.synonyms.remove(synonym)
    )
    # A synonym reaches only data indexed after it. Live on 2026-10-20, a record indexed before
    # the add never matched, even after it was saved again. A scoped reindex fixed it.
    indexing = live_client.admin.indexing
    indexing.ensure_index(type_name=type_name, searchable=False)
    indexing.start_for(entities=[type_name], name="sdk live synonym reindex")
    indexing.make_searchable(type_name=type_name)
    eventually(
        lambda: search.text(other, modes=["synonym"]).count() >= 1,
        timeout_seconds=MODES_TIMEOUT_SECONDS,
        interval_seconds=5.0,
    )
    assert search.text(other).count() == 0
    assert search.text(other, modes=["standard", "synonym"]).count() >= 1


def test_live_search_phonetic_mode_matches_a_sound_alike(
    live_client, fixture_map, cleanup_registry, sdt_token
) -> None:
    """``modes=["phonetic"]`` finds "smith" when the query says "smyth"."""
    type_name = fixture_map.entities[residual.PREFERRED_ACTIONABLE_ENTITY].name
    field_name = _mode_prerequisites_or_skip(live_client, type_name, "phonetic")
    scope = f"sdtphon{uuid4().hex[:10]}"
    _modes_record(
        live_client,
        type_name,
        cleanup_registry,
        sdt_token,
        field_name=field_name,
        text=f"{scope} smith",
    )
    # The unique token scopes every count to this record, because other
    # records may hold "smith" too.
    search = live_client.search.types(type_name).filter(F.query(Q.text(scope)))
    eventually(lambda: search.text("smith").count() >= 1, timeout_seconds=MODES_TIMEOUT_SECONDS)
    assert search.text("smyth").count() == 0
    assert search.text("smyth", modes=["phonetic"]).count() >= 1
    assert search.text("smyth", modes=["standard", "phonetic"]).count() >= 1

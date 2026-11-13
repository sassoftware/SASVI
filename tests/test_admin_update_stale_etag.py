# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A stale ETag stops an alert-plane update in the SDK, because the service will not.

The SDK sent ``If-Match`` on the eight alert-plane PUTs and relied on the service
to answer 412. The tier-3 live run on 2026-09-18 showed it does not: the tenant
sends an ``ETag`` on ``GET /logicExpressions/{id}`` and then accepts a PUT whose
``If-Match`` names an older one. The header protected nothing, so two admins
still overwrote each other. When the caller passes an ETag, the SDK now reads
the current one and refuses the write itself when they differ.
"""

from __future__ import annotations

import logging

import pytest

from sasvi.errors import AdminConflictError, ConflictError
from tests.test_admin_update_if_match import _IDS, MODES, SERVICES, _client, _run, _Tenant


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(("service", "id_kw", "path"), SERVICES, ids=_IDS)
def test_an_update_with_a_stale_etag_is_refused_before_the_put(
    service: str, id_kw: str, path: str, mode: str
) -> None:
    """The tenant ignores the header, so a PUT here would have overwritten the edit."""
    tenant = _Tenant(path, etag='"v2"')

    with pytest.raises(AdminConflictError) as caught:
        _run(
            _client(tenant),
            service,
            mode,
            "update",
            **{id_kw: "x1"},
            body={"id": "x1"},
            if_match='"v1"',
        )

    assert isinstance(caught.value, ConflictError)
    assert "'x1'" in str(caught.value)
    assert tenant.puts == [], "a stale write must never reach the service"
    assert len(tenant.gets) == 1


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(("service", "id_kw", "path"), SERVICES, ids=_IDS)
def test_an_update_with_the_current_etag_goes_out_with_it(
    service: str, id_kw: str, path: str, mode: str
) -> None:
    tenant = _Tenant(path, etag='"v2"')

    _run(
        _client(tenant),
        service,
        mode,
        "update",
        **{id_kw: "x1"},
        body={"id": "x1"},
        if_match='"v2"',
    )

    assert [request.method for request in tenant.requests] == ["GET", "PUT"]
    assert tenant.puts[0].headers["If-Match"] == '"v2"'


@pytest.mark.parametrize("mode", MODES)
def test_a_weak_and_a_strong_form_of_one_etag_are_the_same_version(mode: str) -> None:
    service, id_kw, path = SERVICES[0]
    tenant = _Tenant(path, etag='W/"v2"')

    _run(
        _client(tenant),
        service,
        mode,
        "update",
        **{id_kw: "x1"},
        body={"id": "x1"},
        if_match='"v2"',
    )

    assert len(tenant.puts) == 1


@pytest.mark.parametrize("mode", MODES)
def test_an_etag_that_cannot_be_checked_is_sent_and_said(
    mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    service, id_kw, path = SERVICES[0]
    tenant = _Tenant(path, etag=None)

    with caplog.at_level(logging.WARNING, logger="sasvi.admin._base"):
        _run(
            _client(tenant),
            service,
            mode,
            "update",
            **{id_kw: "x1"},
            body={"id": "x1"},
            if_match='"v1"',
        )

    assert tenant.puts[0].headers["If-Match"] == '"v1"'
    assert "cannot be checked" in caplog.text


@pytest.mark.parametrize("mode", MODES)
def test_force_still_skips_every_check(mode: str) -> None:
    service, id_kw, path = SERVICES[0]
    tenant = _Tenant(path, etag='"v2"')

    _run(
        _client(tenant),
        service,
        mode,
        "update",
        **{id_kw: "x1"},
        body={"id": "x1"},
        if_match='"v1"',
        force=True,
    )

    assert [request.method for request in tenant.requests] == ["PUT"]

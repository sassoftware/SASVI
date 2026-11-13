# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Reference-list reads cost what they look like they cost.

``ReferenceListsService.list()`` built each record with only a name, so
``label``, ``description``, ``archived``, ``max_code_length`` and ``to_dict()``
each triggered a detail GET through ``_ensure_snapshot()``. ``sasvi refs list``
renders a LABEL column, so listing 100 reference lists made 101 requests -- and
the listing response already carried every label. No test could see it, because
the repository had no request-count budget anywhere.
"""

from __future__ import annotations

import httpx2
import pytest

import sasvi
from sasvi.auth import StaticTokenProvider

_LIST_SIZE = 25


def _tenant(requests: list[str]) -> httpx2.MockTransport:
    """Serve a reference-list listing, and detail reads that record themselves."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(f"{request.method} {request.url.path}")
        name = request.url.params.get("name")
        if name:
            return httpx2.Response(
                200,
                json={
                    "id": 1,
                    "name": name,
                    "label": f"Label for {name}",
                    "description": "from the detail read",
                    "archived": False,
                    "maxCodeLength": 32,
                    "alphabeticalSort": True,
                    "items": [
                        {"code": "A", "label": "Alpha", "archived": False, "displayIndex": 0}
                    ],
                },
            )
        return httpx2.Response(
            200,
            json={
                "count": _LIST_SIZE,
                "start": 0,
                "limit": 100,
                "items": [
                    {
                        "id": index,
                        "name": f"list-{index}",
                        "label": f"Label {index}",
                        "maxCodeLength": 16,
                        "archived": False,
                    }
                    for index in range(_LIST_SIZE)
                ],
            },
        )

    return httpx2.MockTransport(handler)


@pytest.fixture
def client_and_requests() -> tuple[sasvi.SVIClient, list[str]]:
    requests: list[str] = []
    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": _tenant(requests)},
    )
    return sasvi.SVIClient(config=config, auth=StaticTokenProvider("t")), requests


def test_listing_labels_costs_one_request(
    client_and_requests: tuple[sasvi.SVIClient, list[str]],
) -> None:
    """Reading a field the listing already returned must not re-fetch it."""
    client, requests = client_and_requests
    with client:
        records = client.admin.reference_lists.list()
        labels = [record.label for record in records]
        archived = [record.archived for record in records]
        lengths = [record.max_code_length for record in records]

    assert labels == [f"Label {index}" for index in range(_LIST_SIZE)]
    assert archived == [False] * _LIST_SIZE
    assert lengths == [16] * _LIST_SIZE
    # One listing page, and nothing else. This was 1 + N.
    assert len(requests) == 1, requests


def test_serializing_a_listing_costs_no_requests(
    client_and_requests: tuple[sasvi.SVIClient, list[str]],
) -> None:
    """``--json`` over a listing must not fetch a record per row."""
    client, requests = client_and_requests
    with client:
        records = client.admin.reference_lists.list()
        requests.clear()
        payloads = [record.to_dict() for record in records]

    assert requests == []
    first = payloads[0]
    assert first["name"] == "list-0"
    assert first["label"] == "Label 0"
    # Not loaded is None, not invented.
    assert first["description"] is None
    assert first["items"] is None


def test_a_refreshed_record_serializes_in_full(
    client_and_requests: tuple[sasvi.SVIClient, list[str]],
) -> None:
    """The full picture is still one explicit call away."""
    client, requests = client_and_requests
    with client:
        records = client.admin.reference_lists.list()
        requests.clear()
        payload = records[0].refresh().to_dict()

    assert len(requests) == 1
    assert payload["description"] == "from the detail read"
    assert payload["alphabetical_sort"] is True
    assert payload["items"] is not None
    assert payload["items"][0]["code"] == "A"


def test_a_fetched_record_still_serializes_in_full(
    client_and_requests: tuple[sasvi.SVIClient, list[str]],
) -> None:
    """``get()`` seeds a full snapshot, so ``sasvi refs show`` is unchanged."""
    client, requests = client_and_requests
    with client:
        record = client.admin.reference_lists.get(name="list-0")
        assert record is not None
        requests.clear()
        payload = record.to_dict()

    assert requests == []
    assert payload["description"] == "from the detail read"
    assert payload["items"] is not None
    assert payload["items"][0]["code"] == "A"


def test_an_unseeded_record_still_fetches_what_it_needs(
    client_and_requests: tuple[sasvi.SVIClient, list[str]],
) -> None:
    """A field the listing does not carry is still read from the service."""
    client, requests = client_and_requests
    with client:
        records = client.admin.reference_lists.list()
        requests.clear()
        description = records[0].description

    assert description == "from the detail read"
    assert len(requests) == 1

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for ``client.admin.transport`` (svi-transport exportAll/importAll)."""

from __future__ import annotations

import asyncio
import io
import json
import zipfile
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig, TransportArchive, TransportImportResult
from sasvi.admin import ConfigDomain, ConfigurationBundle, SandConfigurationPackage
from sasvi.auth import StaticTokenProvider
from sasvi.errors import (
    AdminNotFoundError,
    AdminOperationError,
    AuthConfigurationError,
    ConfigurationImportError,
)

BASE = "https://viya.example.test"
EXPORT_URL = f"{BASE}/svi-transport/v1/solution/exportAll"
IMPORT_URL = f"{BASE}/svi-transport/v1/solution/importAll"
JOB_URL = f"{BASE}/svi-feature/jobs/job-1"


def _zip(entries: dict[str, str | bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            # A fixed timestamp: `writestr(name, ...)` stamps the current time,
            # so two archives built across a clock tick differed and a test
            # comparing the sent bytes with a fresh copy failed now and then.
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    return buffer.getvalue()


def _transport_bytes() -> bytes:
    return _zip({
        "manifest.properties": "#\n# Fri Sep 11 09:31:35 UTC 2026\n#\n"
        ".system.version.number=11.1\n",
        "svi-datahub/documents/person.json": "{}",
        "svi-datahub/documents/case.json": "{}",
        "svi-datahub/workflow/workflows/case_workflow.json": "{}",
        "svi-sand/person.json": "{}",
    })


class _Recorder:
    """Path-routing MockTransport handler that records every request."""

    def __init__(self, routes: dict[tuple[str, str], Callable[[httpx2.Request], httpx2.Response]]):
        self.routes = routes
        self.requests: list[httpx2.Request] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        route = self.routes.get((request.method, str(request.url)))
        if route is None:
            return httpx2.Response(
                599, json={"message": f"unrouted {request.method} {request.url}"}
            )
        return route(request)


def _client(recorder: _Recorder) -> SVIClient:
    transport = httpx2.MockTransport(recorder)
    config = SVIConfig(
        base_url=BASE,
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    return SVIClient(config=config, auth=StaticTokenProvider("token"))


def _job_responses(*statuses: str, extra: dict[str, Any] | None = None):
    remaining = list(statuses)

    def route(_request: httpx2.Request) -> httpx2.Response:
        status = remaining.pop(0) if len(remaining) > 1 else remaining[0]
        return httpx2.Response(200, json={"id": "job-1", "status": status, **(extra or {})})

    return route


@pytest.fixture
def fake_clock(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """Replace the module's time/asyncio sleeps with a deterministic fake clock."""
    clock = SimpleNamespace(now=0.0, sleeps=[])

    def sleep(seconds: float) -> None:
        clock.sleeps.append(seconds)
        clock.now += seconds

    async def async_sleep(seconds: float) -> None:
        sleep(seconds)

    monkeypatch.setattr(
        "sasvi.admin._transport.time", SimpleNamespace(monotonic=lambda: clock.now, sleep=sleep)
    )
    monkeypatch.setattr("sasvi.admin._transport.asyncio", SimpleNamespace(sleep=async_sleep))
    monkeypatch.setattr("sasvi.admin._transport._jittered", lambda delay: delay)
    return clock


# --- TransportArchive --------------------------------------------------------


def test_transport_archive_summarizes_entries_and_version(tmp_path) -> None:
    archive = TransportArchive(_transport_bytes())

    assert archive.system_version == "11.1"
    assert archive.entry_count == 5
    assert archive.services == {"svi-datahub": 3, "svi-sand": 1}
    assert archive.summary() == {
        ".": 1,
        "svi-datahub/documents": 2,
        "svi-datahub/workflow/workflows": 1,
        "svi-sand": 1,
    }
    assert archive.manifest == {".system.version.number": "11.1"}
    summary = archive.to_dict()
    assert summary["format"] == "sas-transport"
    assert summary["byte_size"] == archive.byte_size
    assert summary["sha256"] == archive.sha256
    assert "entries=5" in repr(archive)

    target = tmp_path / "full.zip"
    archive.save_zip(target)
    with pytest.raises(FileExistsError):
        archive.save_zip(target)
    archive.save_zip(target, overwrite=True)
    loaded = TransportArchive.from_zip(target)
    assert loaded == archive
    assert hash(loaded) == hash(archive)
    assert loaded.raw_bytes() == archive.raw_bytes()
    assert TransportArchive.from_zip(io.BytesIO(archive.raw_bytes())) == archive
    assert archive != "not an archive"


def test_transport_archive_rejects_invalid_sources() -> None:
    with pytest.raises(AdminOperationError, match="not a valid ZIP"):
        TransportArchive(b"<html>login</html>")
    with pytest.raises(AdminOperationError, match="missing manifest.properties"):
        TransportArchive(_zip({"svi-sand/person.json": "{}"}))

    bundle = ConfigurationBundle(sand=SandConfigurationPackage({"metadata": {"version": 1}}))
    with pytest.raises(
        AdminOperationError, match=r"SDK configuration bundle.*config\.import_bundle"
    ):
        TransportArchive(bundle.to_zip_bytes())


def test_transport_archive_refuses_oversized_manifest() -> None:
    """A crafted manifest entry is not decompressed without bound."""
    bomb = _zip({"manifest.properties": b"#" * (64 * 1024 + 1)})
    with pytest.raises(AdminOperationError, match="exceeds"):
        TransportArchive(bomb)


def test_transport_archive_without_version_reports_none() -> None:
    archive = TransportArchive(_zip({"manifest.properties": "# no keys\n!comment\nbare-line\n"}))
    assert archive.system_version is None
    assert archive.manifest == {}


# --- export_all --------------------------------------------------------------


def test_export_all_posts_and_validates_archive() -> None:
    recorder = _Recorder({
        ("POST", EXPORT_URL): lambda _r: httpx2.Response(
            200, content=_transport_bytes(), headers={"Content-Type": "application/zip;version=1"}
        )
    })
    client = _client(recorder)

    archive = client.admin.transport.export_all(timeout=42)

    assert archive.entry_count == 5
    (request,) = recorder.requests
    assert request.headers["Accept"] == "application/zip"
    assert request.headers["Authorization"] == "Bearer token"
    assert request.extensions["timeout"]["read"] == 42.0


def test_export_all_async_posts_and_validates_archive() -> None:
    recorder = _Recorder({
        ("POST", EXPORT_URL): lambda _r: httpx2.Response(200, content=_transport_bytes())
    })
    client = _client(recorder)

    archive = asyncio.run(client.admin.transport.export_all_async())

    assert archive.system_version == "11.1"
    assert recorder.requests[0].extensions["timeout"]["read"] == 300.0


def test_export_all_maps_http_errors() -> None:
    recorder = _Recorder({
        ("POST", EXPORT_URL): lambda _r: httpx2.Response(
            404, json={"message": "No such service", "details": ["svi-transport"], "errorCode": 7}
        )
    })
    client = _client(recorder)

    with pytest.raises(AdminNotFoundError) as excinfo:
        client.admin.transport.export_all()
    assert "No such service" in str(excinfo.value)
    assert excinfo.value.details == ("svi-transport",)
    assert excinfo.value.error_code == "7"


def test_export_all_rejects_non_archive_body_and_plain_text_errors() -> None:
    recorder = _Recorder({("POST", EXPORT_URL): lambda _r: httpx2.Response(200, content=b"nope")})
    with pytest.raises(AdminOperationError, match="not a valid ZIP"):
        _client(recorder).admin.transport.export_all()

    recorder = _Recorder({("POST", EXPORT_URL): lambda _r: httpx2.Response(403, text="Forbidden")})
    with pytest.raises(AdminOperationError, match="Forbidden") as excinfo:
        _client(recorder).admin.transport.export_all()
    assert excinfo.value.status_code == 403


@pytest.mark.parametrize("bad", [0, -1, float("nan"), float("inf"), None, True, "30"])
def test_timeouts_must_be_positive_numbers(bad: Any) -> None:
    recorder = _Recorder({})
    client = _client(recorder)
    with pytest.raises(ValueError, match="positive number"):
        client.admin.transport.export_all(timeout=bad)
    with pytest.raises(ValueError, match="positive number"):
        client.admin.transport.import_all(_transport_bytes(), poll_interval=bad)
    assert recorder.requests == []


# --- import_all: synchronous (200) ----------------------------------------


def test_import_all_sends_raw_zip_and_returns_success(tmp_path) -> None:
    body = {
        "version": 1,
        "componentServiceResponses": {"svi-datahub": {"messages": []}},
        "numberComponentServicesInvoked": 2,
        "numberComponentServicesSuccessful": 2,
        "translatedMessages": [],
        "warnings": ["icon reused"],
    }
    recorder = _Recorder({("POST", IMPORT_URL): lambda _r: httpx2.Response(200, json=body)})
    client = _client(recorder)
    path = tmp_path / "full.zip"
    path.write_bytes(_transport_bytes())

    result = client.admin.transport.import_all(path)

    assert result.success is True
    assert result.pending is False
    assert result.warnings == ("icon reused",)
    assert result.component_responses == {"svi-datahub": {"messages": []}}
    assert result.to_dict()["components_invoked"] == 2
    assert result.raw_dict()["response"] == body
    assert "ok" in repr(result)
    (request,) = recorder.requests
    assert request.content == _transport_bytes()
    assert request.headers["Content-Type"] == "application/zip"
    # The generated importAll, with patch P-61's Accept header.
    assert request.headers["Accept"] == "application/json"
    assert request.extensions["timeout"]["read"] == 600.0


def test_import_all_validates_archive_before_sending() -> None:
    recorder = _Recorder({})
    with pytest.raises(AdminOperationError, match="not a valid ZIP"):
        _client(recorder).admin.transport.import_all(b"not a zip")
    assert recorder.requests == []


def test_import_all_partial_failure_raises_with_every_message() -> None:
    body = {
        "numberComponentServicesInvoked": 3,
        "numberComponentServicesSuccessful": 1,
        "translatedMessages": ["svi-datahub: bad entity", "svi-sand: bad type"],
        "componentServiceResponses": {"svi-datahub": ["bad entity"], "svi-sand": ["bad type"]},
    }
    recorder = _Recorder({("POST", IMPORT_URL): lambda _r: httpx2.Response(200, json=body)})

    with pytest.raises(ConfigurationImportError, match="2 of 3") as excinfo:
        _client(recorder).admin.transport.import_all(TransportArchive(_transport_bytes()))

    assert excinfo.value.details == ("svi-datahub: bad entity", "svi-sand: bad type")
    result = excinfo.value.result
    assert isinstance(result, TransportImportResult)
    assert result.success is False
    assert result.failed_components == 2
    assert set(result.component_responses) == {"svi-datahub", "svi-sand"}


def test_import_all_translated_messages_without_counts_fail() -> None:
    body = {"translatedMessages": ["boom"]}
    recorder = _Recorder({("POST", IMPORT_URL): lambda _r: httpx2.Response(200, json=body)})
    with pytest.raises(ConfigurationImportError, match="reported import errors"):
        _client(recorder).admin.transport.import_all(_transport_bytes())


@pytest.mark.parametrize(
    "make_response",
    [
        lambda: httpx2.Response(
            200, content=b"<html>Sign in</html>", headers={"Content-Type": "text/html"}
        ),
        lambda: httpx2.Response(200, json=["not", "an", "object"]),
    ],
)
def test_import_all_200_non_object_body_is_not_success(
    make_response: Callable[[], httpx2.Response],
) -> None:
    """A proxy or sign-in page answering 200 is an unknown outcome, not a success."""
    recorder = _Recorder({("POST", IMPORT_URL): lambda _r: make_response()})
    with pytest.raises(ConfigurationImportError, match="not a JSON import result") as exc:
        _client(recorder).admin.transport.import_all(_transport_bytes())
    assert exc.value.status_code == 200
    assert exc.value.result.success is False
    # The generated parser refuses the page, and its media type still
    # reaches the message.
    expected_type = make_response().headers.get("Content-Type", "")
    assert repr(expected_type) in str(exc.value)

    with pytest.raises(ConfigurationImportError, match="not a JSON import result"):
        asyncio.run(_client(recorder).admin.transport.import_all_async(_transport_bytes()))


def test_import_all_200_without_counts_is_not_success() -> None:
    """Success needs both provider counts; an empty JSON object has neither."""
    recorder = _Recorder({("POST", IMPORT_URL): lambda _r: httpx2.Response(200, json={})})
    with pytest.raises(ConfigurationImportError, match="did not report") as exc:
        _client(recorder).admin.transport.import_all(_transport_bytes())
    assert exc.value.result.success is False

    partial = TransportImportResult(status_code=200, components_invoked=2)
    assert partial.success is False
    assert TransportImportResult(status_code=200).success is False

    with pytest.raises(ConfigurationImportError, match="did not report"):
        asyncio.run(_client(recorder).admin.transport.import_all_async(_transport_bytes()))


@pytest.mark.parametrize("status", [400, 500])
def test_import_all_maps_error_responses(status: int) -> None:
    body = {"message": "Invalid ZIP", "details": ["entry x"], "httpStatusCode": status}
    recorder = _Recorder({("POST", IMPORT_URL): lambda _r: httpx2.Response(status, json=body)})
    with pytest.raises(AdminOperationError, match="transport import failed with HTTP") as exc:
        _client(recorder).admin.transport.import_all(_transport_bytes())
    assert exc.value.status_code == status
    assert exc.value.details == ("entry x",)


# --- import_all: queued job (202) -------------------------------------------


def _accepted(location: str) -> Callable[[httpx2.Request], httpx2.Response]:
    return lambda _r: httpx2.Response(202, headers={"Location": location})


def test_import_all_no_wait_returns_pending_job() -> None:
    recorder = _Recorder({("POST", IMPORT_URL): _accepted("/svi-feature/jobs/job-1")})

    result = _client(recorder).admin.transport.import_all(_transport_bytes(), wait=False)

    assert result.accepted is True
    assert result.pending is True
    assert result.success is False
    assert result.job_url == JOB_URL  # relative Location resolved against the service origin
    assert "pending" in repr(result)
    assert len(recorder.requests) == 1


def test_import_all_polls_job_until_completed(fake_clock: SimpleNamespace) -> None:
    recorder = _Recorder({
        ("POST", IMPORT_URL): _accepted(JOB_URL),
        ("GET", JOB_URL): _job_responses("pending", "running", "completed"),
    })

    result = _client(recorder).admin.transport.import_all(_transport_bytes(), poll_interval=5)

    assert result.success is True
    assert result.job_status == "completed"
    assert result.job["status"] == "completed"
    assert fake_clock.sleeps == [5, 5]
    polls = [r for r in recorder.requests if r.method == "GET"]
    assert len(polls) == 3
    assert polls[0].headers["Authorization"] == "Bearer token"
    assert "job.monitor.job" in polls[0].headers["Accept"]


def test_import_all_async_polls_job_until_completed(fake_clock: SimpleNamespace) -> None:
    recorder = _Recorder({
        ("POST", IMPORT_URL): _accepted(JOB_URL),
        ("GET", JOB_URL): _job_responses("RUNNING", "COMPLETED"),
    })

    result = asyncio.run(
        _client(recorder).admin.transport.import_all_async(_transport_bytes(), poll_interval=1)
    )

    assert result.success is True
    assert fake_clock.sleeps == [1]


def test_import_all_async_no_wait_and_http_error() -> None:
    recorder = _Recorder({("POST", IMPORT_URL): _accepted(JOB_URL)})
    client = _client(recorder)
    result = asyncio.run(client.admin.transport.import_all_async(_transport_bytes(), wait=False))
    assert result.pending is True

    recorder = _Recorder({("POST", IMPORT_URL): lambda _r: httpx2.Response(400, json={})})
    with pytest.raises(AdminOperationError, match="HTTP 400"):
        asyncio.run(_client(recorder).admin.transport.import_all_async(_transport_bytes()))


@pytest.mark.parametrize("status", ["failed", "cancelled", "reverted", "invalid"])
def test_import_all_failed_job_raises_with_task_messages(
    fake_clock: SimpleNamespace, status: str
) -> None:
    job = {
        "message": "Import failed",
        "tasks": [
            {"name": "datahub", "status": "failed", "message": "entity clash"},
            {"name": "sand", "status": "completed", "message": "fine"},
            {
                "name": "alerts",
                "status": "running",
                "tasks": [{"name": "queues", "status": "failed", "message": "queue missing"}],
            },
        ],
    }
    recorder = _Recorder({
        ("POST", IMPORT_URL): _accepted(JOB_URL),
        ("GET", JOB_URL): _job_responses(status, extra=job),
    })

    with pytest.raises(ConfigurationImportError, match=f"job {status}: Import failed") as exc:
        _client(recorder).admin.transport.import_all(_transport_bytes())

    assert exc.value.details == (
        "datahub (failed): entity clash",
        "queues (failed): queue missing",
    )
    assert exc.value.result.job_status == status
    assert exc.value.result.success is False


def test_import_all_unknown_job_status_fails_loudly(fake_clock: SimpleNamespace) -> None:
    recorder = _Recorder({
        ("POST", IMPORT_URL): _accepted(JOB_URL),
        ("GET", JOB_URL): _job_responses("paused"),
    })
    with pytest.raises(ConfigurationImportError, match="unrecognised status 'paused'"):
        _client(recorder).admin.transport.import_all(_transport_bytes())

    recorder = _Recorder({
        ("POST", IMPORT_URL): _accepted(JOB_URL),
        ("GET", JOB_URL): lambda _r: httpx2.Response(200, content=b"not json"),
    })
    with pytest.raises(ConfigurationImportError, match="unrecognised status"):
        _client(recorder).admin.transport.import_all(_transport_bytes())


def test_import_all_job_status_http_error_names_job_and_keeps_result(
    fake_clock: SimpleNamespace,
) -> None:
    """A rejected status poll says the job may still run and where to check it."""
    recorder = _Recorder({
        ("POST", IMPORT_URL): _accepted(JOB_URL),
        ("GET", JOB_URL): lambda _r: httpx2.Response(
            404, json={"message": "gone", "details": ["job purged"]}
        ),
    })
    with pytest.raises(ConfigurationImportError, match="may still be running") as exc:
        _client(recorder).admin.transport.import_all(_transport_bytes())

    assert JOB_URL in str(exc.value)
    assert exc.value.status_code == 404
    assert exc.value.details == ("job purged",)
    assert exc.value.result.job_url == JOB_URL
    assert exc.value.result.accepted is True
    assert isinstance(exc.value.__cause__, AdminNotFoundError)
    assert "import job status failed with HTTP 404: gone" in str(exc.value.__cause__)
    assert [r.method for r in recorder.requests] == ["POST", "GET"]


def test_import_all_async_job_status_http_error_names_job(fake_clock: SimpleNamespace) -> None:
    """Async parity."""
    recorder = _Recorder({
        ("POST", IMPORT_URL): _accepted(JOB_URL),
        ("GET", JOB_URL): lambda _r: httpx2.Response(503, json={"message": "down"}),
    })
    with pytest.raises(ConfigurationImportError, match="may still be running") as exc:
        asyncio.run(_client(recorder).admin.transport.import_all_async(_transport_bytes()))

    assert exc.value.result.job_url == JOB_URL
    assert exc.value.status_code == 503
    assert isinstance(exc.value.__cause__, AdminOperationError)


def test_import_all_stops_at_deadline_with_job_url(fake_clock: SimpleNamespace) -> None:
    """A job that never finishes is abandoned at the deadline, not polled forever."""
    recorder = _Recorder({
        ("POST", IMPORT_URL): _accepted(JOB_URL),
        ("GET", JOB_URL): _job_responses("running"),
    })

    with pytest.raises(ConfigurationImportError, match="did not finish within 10s") as exc:
        _client(recorder).admin.transport.import_all(
            _transport_bytes(), timeout=10, poll_interval=4
        )

    assert exc.value.result.job_url == JOB_URL
    assert exc.value.result.pending is True
    assert fake_clock.sleeps == [4, 4, 2]  # last sleep clipped to the remaining budget
    assert fake_clock.now == 10


def test_import_all_poll_cap_bounds_requests(monkeypatch: pytest.MonkeyPatch) -> None:
    """Even a clock that never advances cannot poll past the hard cap."""
    monkeypatch.setattr(
        "sasvi.admin._transport.time", SimpleNamespace(monotonic=lambda: 0.0, sleep=lambda _s: None)
    )
    recorder = _Recorder({
        ("POST", IMPORT_URL): _accepted(JOB_URL),
        ("GET", JOB_URL): _job_responses("running"),
    })

    with pytest.raises(ConfigurationImportError, match="did not finish"):
        _client(recorder).admin.transport.import_all(_transport_bytes(), timeout=3, poll_interval=1)

    assert len([r for r in recorder.requests if r.method == "GET"]) == 4  # ceil(3/1) + 1


def test_import_all_async_stops_at_deadline(fake_clock: SimpleNamespace) -> None:
    recorder = _Recorder({
        ("POST", IMPORT_URL): _accepted(JOB_URL),
        ("GET", JOB_URL): _job_responses("pending"),
    })
    with pytest.raises(ConfigurationImportError, match="did not finish"):
        asyncio.run(
            _client(recorder).admin.transport.import_all_async(
                _transport_bytes(), timeout=2, poll_interval=1
            )
        )


def test_import_all_refuses_cross_origin_job_location(fake_clock: SimpleNamespace) -> None:
    """The bearer token is never sent to a Location on another origin."""
    for location in (
        "https://attacker.example/steal",
        "http://viya.example.test/svi-feature/jobs/1",
        "https://viya.example.test:8443/svi-feature/jobs/1",
    ):
        recorder = _Recorder({("POST", IMPORT_URL): _accepted(location)})
        with pytest.raises(AuthConfigurationError, match="different origin"):
            _client(recorder).admin.transport.import_all(_transport_bytes())
        assert [r.method for r in recorder.requests] == ["POST"]


def test_import_all_202_without_location_raises() -> None:
    recorder = _Recorder({("POST", IMPORT_URL): lambda _r: httpx2.Response(202)})
    with pytest.raises(ConfigurationImportError, match="no job Location") as exc:
        _client(recorder).admin.transport.import_all(_transport_bytes())
    assert exc.value.result.accepted is True


# --- wiring ------------------------------------------------------------------


def test_transport_preview_captures_without_sending() -> None:
    recorder = _Recorder({})
    client = _client(recorder)

    with client.preview_next() as preview:
        client.admin.transport.export_all()

    assert preview.captured is not None
    assert preview.captured.method == "POST"
    assert preview.captured.url.endswith("/svi-transport/v1/solution/exportAll")
    assert recorder.requests == []


def test_config_domain_without_transport_api_raises_cleanly() -> None:
    domain = ConfigDomain(datahub_api=None, sand_api=None, alerts_api=None, workflows_api=None)
    assert "transport" in domain.managers()
    assert repr(domain.transport) == "TransportService()"
    with pytest.raises(AdminOperationError, match="not configured"):
        domain.transport.export_all()


def test_import_result_json_round_trip() -> None:
    result = TransportImportResult(status_code=200, components_invoked=1, components_successful=1)
    assert json.loads(json.dumps(result.to_dict()))["success"] is True
    assert result.failed_components == 0


# --- Unresolved outcomes and impossible counts ------------------------


def _unknown(recorder: _Recorder) -> ConfigurationImportError:
    with pytest.raises(ConfigurationImportError) as excinfo:
        _client(recorder).admin.transport.import_all(_transport_bytes())
    with pytest.raises(ConfigurationImportError) as async_excinfo:
        asyncio.run(_client(recorder).admin.transport.import_all_async(_transport_bytes()))
    assert async_excinfo.value.outcome_unknown == excinfo.value.outcome_unknown
    return excinfo.value


@pytest.mark.parametrize(
    "routes",
    [
        pytest.param(
            {("POST", IMPORT_URL): lambda _r: httpx2.Response(200, text="<html>sign in</html>")},
            id="200-html",
        ),
        pytest.param(
            {("POST", IMPORT_URL): lambda _r: httpx2.Response(202)}, id="202-without-location"
        ),
        pytest.param(
            {
                ("POST", IMPORT_URL): _accepted(JOB_URL),
                ("GET", JOB_URL): lambda _r: httpx2.Response(403, json={"message": "denied"}),
            },
            id="poll-denied",
        ),
        pytest.param(
            {
                ("POST", IMPORT_URL): _accepted(JOB_URL),
                ("GET", JOB_URL): lambda _r: httpx2.Response(200, text="not json"),
            },
            id="poll-unreadable",
        ),
        pytest.param(
            {
                ("POST", IMPORT_URL): _accepted(JOB_URL),
                ("GET", JOB_URL): _job_responses("mystery"),
            },
            id="poll-unknown-status",
        ),
    ],
)
def test_an_unresolved_import_reports_an_unknown_outcome(
    routes: dict[tuple[str, str], Callable[[httpx2.Request], httpx2.Response]],
    fake_clock: SimpleNamespace,
) -> None:
    assert _unknown(_Recorder(routes)).outcome_unknown is True


def test_a_failed_job_is_still_a_known_failure(fake_clock: SimpleNamespace) -> None:
    error = _unknown(
        _Recorder({
            ("POST", IMPORT_URL): _accepted(JOB_URL),
            ("GET", JOB_URL): _job_responses("failed"),
        })
    )
    assert error.outcome_unknown is False


@pytest.mark.parametrize(("invoked", "successful"), [(-1, -1), (1, 2), (2, -1)])
def test_impossible_provider_counts_are_not_a_success(invoked: int, successful: int) -> None:
    body = {
        "numberComponentServicesInvoked": invoked,
        "numberComponentServicesSuccessful": successful,
    }
    error = _unknown(_Recorder({("POST", IMPORT_URL): lambda _r: httpx2.Response(200, json=body)}))
    assert error.outcome_unknown is True
    assert "cannot describe a real import" in str(error)

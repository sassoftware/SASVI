# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Download the pinned OpenAPI specs and check them against the lock.

The spec files are not committed. ``SERVICE_SPECS`` pins each one by public
URL and SHA-256; this module fetches a file and accepts it only when its bytes
hash to the pinned value. A download whose hash differs is kept aside under
``build/spec_refresh/`` for review and never replaces the local copy.
"""

from __future__ import annotations

import hashlib
import os
import ssl
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from ._specs import ROOT, SERVICE_SPECS, ServiceSpec

REFRESH_DIR = ROOT / "build" / "spec_refresh"
FETCH_TIMEOUT_SECONDS = 60.0
FETCH_ATTEMPTS = 3
RUNBOOK = "website/docs/Contributing/Api-Version-Updates.md"
FETCH_HINT = "run `python -m tools.generate_sdk --fetch` to download the pinned specs"

#: Takes a URL, returns the response body. Tests swap in a fake.
Opener = Callable[[str], bytes]


class SpecLockError(RuntimeError):
    """A local spec file is missing or does not match the lock."""


@dataclass(frozen=True)
class LocalStatus:
    """State of one service's local spec file relative to the lock."""

    service: ServiceSpec
    state: str  # "ok" | "missing" | "mismatch"
    actual_sha256: str | None = None


def sha256_bytes(data: bytes) -> str:
    """Return the hex SHA-256 of ``data``."""

    return hashlib.sha256(data).hexdigest()


def verify_local(service: ServiceSpec) -> LocalStatus:
    """Compare the local spec file of ``service`` with its pinned hash."""

    if not service.source.is_file():
        return LocalStatus(service, "missing")
    actual = sha256_bytes(service.source.read_bytes())
    if actual != service.sha256:
        return LocalStatus(service, "mismatch", actual)
    return LocalStatus(service, "ok", actual)


def require_verified(service: ServiceSpec) -> None:
    """Raise :class:`SpecLockError` unless the local spec matches the lock."""

    status = verify_local(service)
    if status.state == "missing":
        raise SpecLockError(f"{service.key}: spec file {service.source} is missing; {FETCH_HINT}")
    if status.state == "mismatch":
        raise SpecLockError(
            f"{service.key}: {service.source.name} has SHA-256 {status.actual_sha256}, "
            f"but the lock pins {service.sha256}. Delete the file and {FETCH_HINT}, "
            f"or follow {RUNBOOK} if the spec is meant to change."
        )


def _default_opener(url: str) -> bytes:
    # Default TLS context (certificate and hostname verification on).
    context = ssl.create_default_context()
    request = urllib.request.Request(url, headers={"User-Agent": "sasvi-generate-sdk"})
    with urllib.request.urlopen(  # noqa: S310 - URLs are the fixed https pins
        request, timeout=FETCH_TIMEOUT_SECONDS, context=context
    ) as response:
        data: bytes = response.read()
        return data


def _download(url: str, opener: Opener, sleep: Callable[[float], None]) -> bytes:
    if not url.startswith("https://"):
        raise SpecLockError(f"refusing to fetch a spec over a non-https URL: {url}")
    last_error: Exception | None = None
    for attempt in range(FETCH_ATTEMPTS):
        try:
            return opener(url)
        except urllib.error.HTTPError as exc:
            # A 4xx/5xx is an answer, not a dropped connection: do not retry it.
            raise SpecLockError(f"GET {url} failed: HTTP {exc.code}") from exc
        except ssl.SSLError as exc:
            # TLS failures are never retried.
            raise SpecLockError(f"GET {url} failed TLS verification: {exc}") from exc
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            last_error = exc
            if attempt + 1 < FETCH_ATTEMPTS:
                sleep(2.0**attempt)
    raise SpecLockError(f"GET {url} failed after {FETCH_ATTEMPTS} attempts: {last_error}")


def published_sha256(
    url: str,
    *,
    opener: Opener = _default_opener,
    sleep: Callable[[float], None] = time.sleep,
) -> str:
    """Return the hex SHA-256 of the spec that ``url`` serves now.

    Raises:
        SpecLockError: When the spec cannot be downloaded.
    """

    return sha256_bytes(_download(url, opener, sleep))


def _write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def fetch(
    service_keys: list[str],
    *,
    opener: Opener = _default_opener,
    refresh_dir: Path = REFRESH_DIR,
    sleep: Callable[[float], None] = time.sleep,
    force: bool = False,
) -> list[str]:
    """Download every selected spec that is missing or stale locally.

    Args:
        service_keys: Keys of ``SERVICE_SPECS`` to fetch.
        opener: Function that returns the body for a URL.
        refresh_dir: Where downloads that do not match the lock are kept.
        sleep: Backoff function between retries.
        force: Download even when the local file already matches the lock,
            to find out whether the published copy has changed.

    Returns:
        One problem message per service that could not be brought in line
        with the lock. An empty list means every selected spec is verified.
    """

    problems: list[str] = []
    for key in service_keys:
        service = SERVICE_SPECS[key]
        if not force and verify_local(service).state == "ok":
            print(f"{key}: {service.source.name} matches the lock")
            continue
        try:
            data = _download(service.url, opener, sleep)
        except SpecLockError as exc:
            problems.append(f"{key}: {exc}")
            continue
        actual = sha256_bytes(data)
        if actual != service.sha256:
            kept = refresh_dir / service.source.name
            _write_atomic(kept, data)
            shown = kept.relative_to(ROOT) if kept.is_relative_to(ROOT) else kept
            problems.append(
                f"{key}: {service.url} now serves SHA-256 {actual}, but the lock pins "
                f"{service.sha256}. The download is kept at {shown}; "
                f"follow {RUNBOOK} to review it (tools.spec_diff) and update the lock."
            )
            continue
        if verify_local(service).state != "ok":
            _write_atomic(service.source, data)
        print(f"{key}: downloaded {service.source.name} (SHA-256 verified)")
    return problems


def render_spec_table() -> str:
    """Return a markdown table of the lock and each local file's state."""

    lines = [
        "| Service | Version | File | Local | SHA-256 | URL |",
        "|---|---|---|---|---|---|",
    ]
    for key in sorted(SERVICE_SPECS):
        service = SERVICE_SPECS[key]
        state = verify_local(service).state
        lines.append(
            f"| {key} | {service.spec_version} | `{service.source.name}` | {state} | "
            f"`{service.sha256}` | {service.url} |"
        )
    return "\n".join(lines) + "\n"

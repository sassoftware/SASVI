# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`sasvi doctor` and `sasvi whoami` commands (`sasvi version` lives in `version.py`).

The "doctor" command runs a sequence of named checks and renders a table
with PASS / FAIL / SKIP for each row. The process exits non-zero if any
check fails. Each check is a small function so it can be tested in
isolation.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any
from urllib.parse import urlparse

from sasvi import SVIClient, __version__
from sasvi.config import normalize_base_url
from sasvi.custom import CustomEndpointClient
from sasvi.errors import (
    AuthConfigurationError,
    MalformedResponseError,
    SVIConfigurationError,
    SVIError,
    TLSError,
    TransientError,
)
from sasvi.settings import ResolvedSettings, SettingSource

from .. import client as client_mod
from ..context import CLIContext
from ..errors import CLIAbort, http_status_abort
from ..output import Column, render_dict, render_records, success


class CheckStatus(StrEnum):
    """Outcome of a single diagnostic check."""

    PASS = "PASS"
    FAIL = "FAIL"
    SKIP = "SKIP"


@dataclass
class CheckResult:
    """Result of one diagnostic check: its name, status, and detail message."""

    name: str
    status: CheckStatus
    detail: str

    def to_dict(self) -> dict[str, str]:
        """Return the check result as a JSON-serializable dict."""
        return {"name": self.name, "status": self.status.value, "detail": self.detail}


def run_doctor(ctx: CLIContext) -> None:
    """Run the diagnostic suite and render the results."""
    # Run build_client's bootstrap so a cached-login-only setup
    # (no SASVI_ACCESS_TOKEN in the env) is diagnosed the same way `sasvi whoami`
    # runs it — otherwise base-URL/TLS/connection checks FAIL against a
    # self-signed cached login that actually works. The result is kept on `ctx`
    # so `build_client` reuses it and the `source` row can say where each
    # setting came from.
    results = _collect_checks(ctx)
    failed = sum(1 for r in results if r.status is CheckStatus.FAIL)
    columns = (
        Column("CHECK", "name"),
        Column("STATUS", "status.value"),
        Column("DETAIL", "detail"),
    )
    render_records(results, columns, ctx, title="sasvi doctor")
    if failed:
        raise CLIAbort(
            f"{failed} check(s) failed.",
            exit_code=1,
            hint="Fix the failing items above and re-run `sasvi doctor`.",
        )
    if not (ctx.is_quiet or ctx.is_json):
        success("All checks passed.", ctx)


def run_whoami(ctx: CLIContext) -> None:
    """Call the Viya identities endpoint and render the current identity."""
    with client_mod.build_client(ctx=ctx) as client:
        response = client.custom.get(_CURRENT_USER_PATH)
    # A 401 or a 404 here exited 1 "could not retrieve", and any other
    # status left as `httpx2.HTTPStatusError` and exited 70. The status decides.
    if response.status_code >= 400:
        raise http_status_abort(
            f"GET {_CURRENT_USER_PATH} -> HTTP {response.status_code}",
            status=response.status_code,
            hint=_WHOAMI_HINTS.get(response.status_code),
        )
    try:
        payload = response.json()
    except ValueError:
        payload = None
    if not isinstance(payload, dict):
        raise CLIAbort(
            "The tenant answered the identity request with something other than a JSON object.",
            exit_code=1,
            hint="Run `sasvi doctor` to verify the connection.",
            status=response.status_code,
        )
    render_dict(payload, ctx, title="whoami")


_CURRENT_USER_PATH = "/identities/users/@currentUser"
_WHOAMI_HINTS = {
    404: (
        "The /identities/users/@currentUser endpoint may not be exposed. "
        "Run `sasvi doctor` to verify the connection."
    ),
}


# --- doctor checks -----------------------------------------------------------


def _collect_checks(ctx: CLIContext) -> list[CheckResult]:
    results: list[CheckResult] = []
    try:
        settings = client_mod.bootstrap_environment(ctx)
    except SVIConfigurationError as exc:
        # A missing --env-file or a bad profile: nothing below can run.
        results.append(CheckResult("settings", CheckStatus.FAIL, str(exc)))
        return results

    base_url_result = _check_base_url(settings)
    results.append(base_url_result)
    base_url = base_url_result.detail if base_url_result.status is CheckStatus.PASS else None

    auth_result = _check_auth_env(settings)
    results.append(auth_result)

    results.append(_check_tls(base_url, ctx))

    if base_url is None or auth_result.status is CheckStatus.FAIL:
        results.append(CheckResult("auth-acquire", CheckStatus.SKIP, "missing base URL or auth"))
        results.append(CheckResult("connection", CheckStatus.SKIP, "auth not configured"))
        results.append(CheckResult("identity", CheckStatus.SKIP, "no client"))
    else:
        try:
            client_cm = client_mod.build_client(ctx=ctx, verbose=False, announce=False)
        except Exception as exc:  # noqa: BLE001 - represented as a row, not a crash
            results.append(CheckResult("auth-acquire", CheckStatus.FAIL, str(exc)))
            results.append(CheckResult("connection", CheckStatus.SKIP, "client build failed"))
            results.append(CheckResult("identity", CheckStatus.SKIP, "no client"))
        else:
            with client_cm as client:
                results.append(
                    CheckResult(
                        "source",
                        CheckStatus.PASS,
                        client_mod.describe_connection(client, settings),
                    )
                )
                results.append(_check_token(client))
                results.append(_check_connection(client))
                results.append(_check_identity(client))
    results.append(CheckResult("compat", CheckStatus.PASS, f"sdk {__version__}"))
    results.append(_check_spec_manifest())
    return results


def _check_spec_manifest() -> CheckResult:
    """Report which API spec versions this install was generated from.

    The check is offline. It reads the manifest committed into the generated
    tree, so operators can answer "which API versions does this SDK target?"
    without a tenant connection.
    """
    # Read through `sasvi.compatibility()` and `sasvi.generator_version()`,
    # so a change to the generated tree's layout cannot break this row.
    try:
        from sasvi import compatibility, generator_version

        services = compatibility().services
        generator = generator_version()
    except Exception as exc:  # noqa: BLE001 - represented as a row, not a crash
        return CheckResult(
            "spec-manifest",
            CheckStatus.FAIL,
            f"manifest unavailable: {exc}",
        )
    summary = ", ".join(f"{entry.service} v{entry.major}" for entry in services)
    return CheckResult(
        "spec-manifest",
        CheckStatus.PASS,
        f"{summary} (generator {generator})",
    )


def _check_base_url(settings: ResolvedSettings) -> CheckResult:
    raw = (settings.get("SASVI_BASE_URL") or "").strip()
    if not raw:
        return CheckResult("env-base-url", CheckStatus.FAIL, "SASVI_BASE_URL is not set")
    # Judge the URL exactly as SVIClient will. A bare host is valid for
    # the client (normalized to https://), so a stricter local parse made
    # doctor FAIL a configuration that connects fine, and a looser one could
    # PASS a URL the client then refuses (userinfo, off-loopback http://).
    try:
        normalized = normalize_base_url(raw)
    except ValueError as exc:
        return CheckResult("env-base-url", CheckStatus.FAIL, f"not a valid URL: {exc}")
    if not normalized or not urlparse(normalized).netloc:
        return CheckResult("env-base-url", CheckStatus.FAIL, f"not a valid URL: {raw!r}")
    return CheckResult("env-base-url", CheckStatus.PASS, normalized)


def _check_auth_env(settings: ResolvedSettings) -> CheckResult:
    modes: list[str] = []
    # This row checked the cache's expiry and not its origin, so it said
    # PASS "cached login" for a login the client refuses two rows later. It
    # reads the one resolution `build_client` and `sasvi auth status` read.
    decision = settings.login_cache
    token_source = settings.source_of("SASVI_ACCESS_TOKEN")
    if settings.get("SASVI_ACCESS_TOKEN") and token_source is not SettingSource.LOGIN_CACHE:
        modes.append("static token")
    if settings.get("SASVI_USERNAME") and settings.get("SASVI_PASSWORD"):
        modes.append("password grant")
    if settings.get("SASVI_CLIENT_ID") and settings.get("SASVI_CLIENT_SECRET"):
        modes.append("client credentials")
    if decision.used:
        modes.append("cached login")
    if not modes:
        detail = (
            "no auth resolvable (set SASVI_ACCESS_TOKEN, SASVI_USERNAME+SASVI_PASSWORD, "
            "SASVI_CLIENT_ID+SASVI_CLIENT_SECRET, or run `sasvi auth login`)"
        )
        note = client_mod.cache_note(decision)
        if note:
            detail = f"{detail}; {note}"
        return CheckResult("env-auth", CheckStatus.FAIL, detail)
    return CheckResult("env-auth", CheckStatus.PASS, ", ".join(modes))


class _ProbeOnlyAuth:
    """Stand-in auth for the client whose configuration the TLS probe borrows.

    ``SVIClient.from_env`` refuses to build without auth, and the probe has to
    run before auth works. The probe sends no token, so asking this provider
    for one is a bug and raises.
    """

    def get_token(self) -> str:
        """Refuse: the TLS probe is unauthenticated."""
        raise AuthConfigurationError("The sasvi doctor TLS probe sends no token.")

    async def get_token_async(self) -> str:
        """Refuse: the TLS probe is unauthenticated."""
        raise AuthConfigurationError("The sasvi doctor TLS probe sends no token.")


def _check_tls(base_url: str | None, ctx: CLIContext) -> CheckResult:
    if not base_url:
        return CheckResult("tls", CheckStatus.SKIP, "no base URL")
    # The probe called `httpx2.head(base_url, verify=...)`. It read
    # SASVI_VERIFY_SSL and nothing else, so a CA bundle, a proxy or any other
    # HTTPX argument of the SDK client did not apply, and this row could
    # disagree with what the SDK then did. The probe now borrows the
    # configuration `build_client` resolves and sends through the hardened
    # transport, with no token and no retry, so a TLS failure shows at once.
    try:
        with client_mod.build_client(
            ctx=ctx, verbose=False, announce=False, auth=_ProbeOnlyAuth(), max_retries=0
        ) as client:
            probe = CustomEndpointClient(config=client.runtime_config)
            try:
                # HEAD on the bare base URL: short, cheap, needs no auth.
                response = probe.request("HEAD", "/", follow_redirects=False)
            finally:
                probe.close()
    except TLSError as exc:
        return CheckResult("tls", CheckStatus.FAIL, f"TLS error: {exc}")
    except TransientError as exc:
        return CheckResult("tls", CheckStatus.FAIL, f"connect error: {exc}")
    except SVIError as exc:
        return CheckResult("tls", CheckStatus.FAIL, str(exc))
    if response.status_code >= 500:
        return CheckResult("tls", CheckStatus.FAIL, f"server returned {response.status_code}")
    return CheckResult("tls", CheckStatus.PASS, f"reachable ({response.status_code})")


def _check_token(client: SVIClient) -> CheckResult:
    auth = getattr(client, "auth", None)
    if auth is None:
        return CheckResult("auth-acquire", CheckStatus.FAIL, "no token provider on client")
    try:
        token = auth.get_token()
    except Exception as exc:  # noqa: BLE001 - represented as a row
        return CheckResult("auth-acquire", CheckStatus.FAIL, str(exc))
    if not token:
        return CheckResult("auth-acquire", CheckStatus.FAIL, "empty token")
    return CheckResult("auth-acquire", CheckStatus.PASS, f"token acquired (len={len(token)})")


def _check_connection(client: SVIClient) -> CheckResult:
    try:
        client.verify_connection()
    except Exception as exc:  # noqa: BLE001 - represented as a row
        return CheckResult("connection", CheckStatus.FAIL, str(exc))
    return CheckResult("connection", CheckStatus.PASS, "metadata reachable")


def _check_identity(client: SVIClient) -> CheckResult:
    try:
        payload = _fetch_current_user(client)
    except Exception as exc:  # noqa: BLE001 - represented as a row
        return CheckResult("identity", CheckStatus.FAIL, str(exc))
    if payload is None:
        return CheckResult("identity", CheckStatus.SKIP, "identity endpoint unavailable")
    name = payload.get("name") or payload.get("id") or payload.get("username") or "(no name field)"
    return CheckResult("identity", CheckStatus.PASS, str(name))


def _fetch_current_user(client: SVIClient) -> dict[str, Any] | None:
    """Call the Viya identities endpoint via the custom client.

    Returns ``None`` when the endpoint is not exposed (404) so the caller can
    either render a degraded message or skip cleanly.

    Raises:
        CLIAbort: When the endpoint rejects the credential (401). The doctor
            renders it as a failed row.
    """
    try:
        response = client.custom.get(_CURRENT_USER_PATH)
    except (TransientError, TLSError, MalformedResponseError):
        # Transport failures are typed SDK errors now.
        return None
    if response.status_code == 404:
        return None
    # A 401 was reported as SKIP "identity endpoint unavailable" and
    # the doctor passed. A 401 is a rejected credential, not a missing route.
    if response.status_code == 401:
        raise CLIAbort(
            f"credential rejected by {_CURRENT_USER_PATH} (HTTP 401)", exit_code=2, status=401
        )
    response.raise_for_status()
    try:
        payload = response.json()
    except ValueError:
        return None
    if isinstance(payload, dict):
        return payload
    return None

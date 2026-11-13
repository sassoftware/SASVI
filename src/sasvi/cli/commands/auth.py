# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`sasvi auth` sub-commands for interactive login, logout, and status.

`sasvi auth login` runs the SAS Logon PKCE authorization-code flow using
:class:`sasvi.auth.AuthorizationCodeTokenProvider`, then persists the access
token to ``$XDG_CONFIG_HOME/sasvi/token.json`` (``token-<profile>.json`` for a
profile). The refresh token is never written, so the cached login lasts one
access-token lifetime.

Subsequent CLI invocations pick the cached token up through
:func:`sasvi.settings.resolve_settings`, so commands like `sasvi refs list` work
without setting environment variables.
"""

from __future__ import annotations

import getpass
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, cast

import typer

from sasvi.auth import AuthorizationCodeTokenProvider
from sasvi.config import normalize_base_url, verify_ssl_from_env
from sasvi.errors import AuthConfigurationError, is_tls_failure
from sasvi.settings import ResolvedSettings, SettingSource

from .. import client as client_mod
from .. import token_store
from ..context import CLIContext, cli_context
from ..errors import CLIAbort, install_error_boundary
from ..output import info, render_dict, stderr, stdout, success

app = typer.Typer(no_args_is_help=True, help="Authenticate against a Viya tenant.")


@app.command("login")
def login(
    ctx: typer.Context,
    base_url: str | None = typer.Option(
        None,
        "--base-url",
        help="Viya base URL. Defaults to SASVI_BASE_URL.",
    ),
    client_id: str | None = typer.Option(
        None,
        "--client-id",
        help=(
            "OAuth client id used for the authorization request. Defaults to the "
            "profile's client_id, else sas.cli."
        ),
    ),
    prompt_client_secret: bool = typer.Option(
        False,
        "--prompt-client-secret",
        help=(
            "Ask for the OAuth client secret without echoing it. Without this flag "
            "the secret is read from SASVI_LOGIN_CLIENT_SECRET, if set."
        ),
    ),
    no_browser: bool = typer.Option(
        False,
        "--no-browser",
        help="Do not attempt to open the authorization URL in a browser.",
    ),
    code_stdin: bool = typer.Option(
        False,
        "--code-stdin",
        help=(
            "Read the authorization code, or the callback URL, from standard input "
            "instead of a hidden prompt. For a session without a terminal."
        ),
    ),
    verify_ssl: bool | None = typer.Option(
        None,
        "--verify-ssl/--no-verify-ssl",
        help=(
            "Verify the SAS Logon TLS certificate against the default trust store. "
            "Defaults to SASVI_VERIFY_SSL (true), which may also name a CA bundle "
            "file. Use --no-verify-ssl only for throwaway dev tenants."
        ),
    ),
) -> None:
    """Run the PKCE authorization-code flow and cache the resulting token."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_login_impl, lambda: cli_ctx)(
        cli_ctx,
        base_url=base_url,
        client_id=client_id,
        prompt_client_secret=prompt_client_secret,
        no_browser=no_browser,
        code_stdin=code_stdin,
        verify_ssl=verify_ssl,
    )


def _login_client_secret(settings: ResolvedSettings, *, prompt: bool) -> str | None:
    """Return the OAuth client secret for ``sasvi auth login``, never from argv.

    Args:
        settings: The resolved settings, which may carry ``SASVI_LOGIN_CLIENT_SECRET``.
        prompt: Ask for it without echoing.

    Returns:
        The secret, or ``None`` for a public client.

    Raises:
        CLIAbort: When a prompt was asked for and there is no terminal.
    """
    if not prompt:
        return settings.get("SASVI_LOGIN_CLIENT_SECRET") or None
    if not sys.stdin.isatty():
        raise CLIAbort(
            "No terminal to read the client secret from.",
            exit_code=2,
            hint="Set SASVI_LOGIN_CLIENT_SECRET instead of --prompt-client-secret.",
        )
    return getpass.getpass("Client secret: ").strip() or None


@app.command("logout")
def logout(ctx: typer.Context) -> None:
    """Remove the cached login token from disk."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_logout_impl, lambda: cli_ctx)(cli_ctx)


@app.command("status")
def status(ctx: typer.Context) -> None:
    """Report which auth mode would be used by the next command."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_status_impl, lambda: cli_ctx)(cli_ctx)


# --- implementations ---------------------------------------------------------


def _login_impl(
    ctx: CLIContext,
    *,
    base_url: str | None,
    client_id: str | None,
    prompt_client_secret: bool,
    no_browser: bool,
    code_stdin: bool,
    verify_ssl: bool | None,
) -> None:
    settings = client_mod.bootstrap_environment(ctx)
    resolved = base_url or _not_cached(settings, "SASVI_BASE_URL")
    profile = settings.profile
    client_id = client_id or (profile.client_id if profile else None) or "sas.cli"
    if not resolved:
        raise CLIAbort(
            "No base URL was provided.",
            exit_code=2,
            hint=(
                "Pass --base-url, set SASVI_BASE_URL (or run inside a directory with a "
                ".env file), or select a profile that has a base_url."
            ),
        )
    try:
        normalized = cast(str, normalize_base_url(resolved))
    except Exception as exc:  # noqa: BLE001 - normalize_base_url raises ValueError-like
        raise CLIAbort(f"Invalid base URL: {exc}", exit_code=2) from exc

    resolved_verify_ssl = _resolve_verify_ssl(verify_ssl, settings)
    # --client-secret and --code put both secrets on the command line,
    # where `ps`, shell history and CI logs keep them. The secret now comes from
    # the environment or a hidden prompt, and the code from a hidden prompt or
    # standard input. A pre-acquired --code could not work anyway: it was issued
    # against another run's PKCE challenge.
    client_secret = _login_client_secret(settings, prompt=prompt_client_secret)

    def _prompt_for_code(url: str) -> str:
        """Single source of truth for the URL and code prompt."""
        # With --json or --quiet the URL was never shown, so the user was
        # asked for a code they could not get. It goes to stderr, which keeps
        # stdout clean for machine-readable output.
        if ctx.is_quiet or ctx.is_json:
            stderr().print(f"Authorization URL: {url}", soft_wrap=True, highlight=False)
        else:
            stdout().print(
                f"\nAuthorization URL:\n  [cyan]{url}[/cyan]\n"
                "After signing in, paste the authorization code below.\n"
            )
        if code_stdin:
            line = sys.stdin.readline().strip()
            if not line:
                raise CLIAbort("No authorization code arrived on standard input.", exit_code=2)
            return line
        # Replacing the SDK prompt also dropped its terminal check, so a
        # piped or redirected stdin made getpass fall back to a visible read, or
        # block a CI job until it was killed.
        if not sys.stdin.isatty():
            raise CLIAbort(
                "No terminal to read the authorization code from.",
                exit_code=2,
                hint="Run `sasvi auth login --code-stdin`, open the authorization URL it "
                "prints, sign in, and write the code or the callback URL to its standard "
                "input.",
            )
        # The code is bearer-equivalent until exchanged; getpass keeps
        # it out of terminal scrollback and session recordings.
        return getpass.getpass("Authorization code: ").strip()

    provider = AuthorizationCodeTokenProvider(
        client_id=client_id,
        client_secret=client_secret,
        base_url=normalized,
        open_browser=not no_browser,
        verify_ssl=resolved_verify_ssl,
        prompt_for_code=_prompt_for_code,
    )
    info(f"Opening authorization URL for {normalized} …", ctx)

    try:
        access_token = provider.authorize()
    except (AuthConfigurationError, CLIAbort):
        raise
    except Exception as exc:  # noqa: BLE001 - re-wrap as CLIAbort
        raise CLIAbort(
            f"Authorization failed: {exc}",
            exit_code=_login_failure_exit_code(exc),
            hint=_login_failure_hint(exc, verify_ssl=resolved_verify_ssl),
        ) from exc

    expires_at = _provider_expiry(provider)
    cached = token_store.CachedToken(
        access_token=access_token,
        expires_at=expires_at,
        base_url=normalized,
        client_id=client_id,
        obtained_at=time.time(),
        verify_ssl=resolved_verify_ssl,
    )
    path = token_store.save(cached, _token_path(ctx))
    success(f"Saved token to {path}.", ctx)
    if ctx.is_json:
        render_dict(
            {
                "status": "ok",
                "path": str(path),
                "base_url": normalized,
                "expires_at": expires_at,
                "verify_ssl": resolved_verify_ssl,
            },
            ctx,
        )


def _token_path(ctx: CLIContext) -> Path:
    """Return the login-cache file of the selected profile, or the default one."""
    return token_store.token_path_for(client_mod.selected_profile(ctx))


def _not_cached(settings: ResolvedSettings, key: str) -> str | None:
    """Return a setting unless only the login cache supplies it."""
    if settings.source_of(key) is SettingSource.LOGIN_CACHE:
        return None
    return settings.get(key)


def _logout_impl(ctx: CLIContext) -> None:
    path = _token_path(ctx)
    removed = token_store.delete(path)
    if removed:
        success(f"Removed the cached login at {path}.", ctx)
        if ctx.is_json:
            render_dict({"status": "ok", "removed": True, "path": str(path)}, ctx)
        return
    info(f"No cached login to remove at {path}.", ctx)
    if ctx.is_json:
        render_dict({"status": "ok", "removed": False, "path": str(path)}, ctx)


def _status_impl(ctx: CLIContext) -> None:
    # Ask the same question `build_client` asks, so this never says "cached
    # login" for a command that will skip the cache (an origin mismatch) or
    # name a password grant that a client-credential pair would pre-empt.
    settings = client_mod.bootstrap_environment(ctx)
    decision = settings.login_cache
    cached = token_store.load(decision.path) if decision.path is not None else None
    cached_info: dict[str, Any] | None = None
    if cached is not None:
        configured = _not_cached(settings, "SASVI_BASE_URL")
        cached_info = {
            "base_url": cached.base_url,
            "client_id": cached.client_id,
            "expires_at": cached.expires_at,
            "expires_at_iso": datetime.fromtimestamp(
                cached.expires_at, tz=timezone.utc
            ).isoformat(),
            "expired": cached.is_expired(),
            "usable_for_base_url": (
                configured is None or token_store.same_base_url(configured, cached.base_url)
            ),
            "verify_ssl": cached.verify_ssl,
        }

    env_status = {
        "SASVI_BASE_URL": _not_cached(settings, "SASVI_BASE_URL"),
        "SASVI_ACCESS_TOKEN": _redact(_not_cached(settings, "SASVI_ACCESS_TOKEN")),
        "SASVI_USERNAME": settings.get("SASVI_USERNAME"),
        "SASVI_PASSWORD": _redact(settings.get("SASVI_PASSWORD")),
        "SASVI_CLIENT_ID": settings.get("SASVI_CLIENT_ID"),
        "SASVI_CLIENT_SECRET": _redact(settings.get("SASVI_CLIENT_SECRET")),
    }
    profile = settings.profile
    payload = {
        "effective_mode": client_mod.effective_credential_mode(settings),
        "cached_token": cached_info,
        "env": env_status,
        "env_file": str(settings.env_file) if settings.env_file else None,
        "profile": profile.name if profile else None,
        "profile_auth": profile.auth if profile else None,
        "token_file": str(decision.path) if decision.path else None,
        "base_url_source": (
            client_mod.source_label(settings, "SASVI_BASE_URL")
            if settings.get("SASVI_BASE_URL")
            else None
        ),
        "cache_note": client_mod.cache_note(decision),
        "warnings": list(settings.warnings),
    }
    render_dict(payload, ctx, title="auth status")


def _redact(value: str | None) -> str | None:
    if not value:
        # Treat empty strings the same as missing values — an unset env var
        # and an explicitly-blank one are equally unusable for auth.
        return None
    # The first four and last two characters were shown, six of nine for a
    # short password, in output that gets pasted into tickets.
    return "<set>"


def _resolve_verify_ssl(flag: bool | None, settings: ResolvedSettings) -> bool | str:
    """Resolve TLS verification: explicit CLI flag wins, then SASVI_VERIFY_SSL, else True.

    A TLS setting that only the login cache supplies does not count: a new login
    makes its own trust decision.
    """
    if flag is not None:
        return flag
    configured = _not_cached(settings, "SASVI_VERIFY_SSL")
    # This read any value but a false word as `true`, so a CA bundle path
    # (or a typo) was dropped in silence. It now parses exactly as from_env does.
    environ = {} if configured is None else {"SASVI_VERIFY_SSL": configured}
    return verify_ssl_from_env("SASVI_VERIFY_SSL", True, environ=environ)


def _is_tls_error(exc: BaseException) -> bool:
    # A typed TLSError or an ssl.SSLError anywhere in the chain
    # is a TLS failure. HTTPX hides the ssl.SSLError behind __context__, so
    # the outermost exception alone can miss it.
    if is_tls_failure(exc):
        return True
    text = str(exc).lower()
    return (
        "ssl" in text
        or "certificate" in text
        or "tls" in text
        or exc.__class__.__name__ in {"SSLError", "SSLCertVerificationError"}
    )


def _login_failure_exit_code(exc: BaseException) -> int:
    return 3 if _is_tls_error(exc) else 1


def _login_failure_hint(exc: BaseException, *, verify_ssl: bool | str) -> str:
    if _is_tls_error(exc):
        if isinstance(verify_ssl, str):
            return (
                f"TLS verification failed against the CA bundle {verify_ssl}. Check that "
                "it holds the CA that issued the SAS Logon certificate."
            )
        if verify_ssl:
            return (
                "TLS verification failed. If a private CA issued the tenant's certificate, "
                "set SASVI_VERIFY_SSL to the path of its CA bundle (PEM). Only for a "
                "throwaway dev tenant, re-run with --no-verify-ssl."
            )
        return (
            "TLS error reached the token endpoint even with verification off. "
            "the SAS Logon URL may be unreachable from this host."
        )
    return "Retry `sasvi auth login` and ensure you paste the full authorization code."


def _provider_expiry(provider: AuthorizationCodeTokenProvider) -> float:
    """Return the absolute Unix expiry the provider reports for its token."""
    # This read `provider._expires_at`, a monotonic clock value, with a
    # getattr default and a 3570 s fallback. A rename in the SDK would have
    # cached a wrong expiry. `token_state()` is public, and no expiry is an error.
    expires_at = provider.token_state().expires_at
    if expires_at is None:
        raise CLIAbort(
            "The login returned a token, but the provider reports no expiry for it.",
            exit_code=1,
            hint="Retry `sasvi auth login`. If it repeats, report it with `sasvi version --json`.",
        )
    return expires_at.timestamp()

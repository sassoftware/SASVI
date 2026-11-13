# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Single client-construction path shared by every CLI command.

Sequence:
1. Resolve the settings once per invocation with
   :func:`sasvi.settings.resolve_settings`: the process environment, then the
   ``.env`` file (``--env-file``, else ``./.env`` when present), then the
   selected profile (``--profile``, ``SASVI_PROFILE``, or the default that
   ``sasvi profile use`` set), then the ``sasvi auth login`` cache.
2. Apply ``--verbose`` as ``log_http``/``log_level`` overrides so the SDK emits
   its redacted HTTP records. :func:`install_verbose_logging` prints them.
3. Build the client with ``SVIClient.from_env(settings=...)``.

Nothing is written to ``os.environ`` except by :func:`maybe_inject_cached_token`,
whose documented job that is.
"""

from __future__ import annotations

import logging
import os
import sys
import threading
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

from sasvi.auth import TokenProvider
from sasvi.errors import AuthConfigurationError
from sasvi.profiles import active_profile_name, validate_profile_name
from sasvi.settings import LoginCacheDecision, ResolvedSettings, SettingSource, resolve_settings

from . import token_store
from .context import CLIContext

if TYPE_CHECKING:
    from sasvi import SVIClient

logger = logging.getLogger("sasvi")


class _VerboseStderrHandler(logging.StreamHandler[Any]):
    """Write ``sasvi`` log records to whatever ``sys.stderr`` is right now.

    The stream is looked up per record, as ``logging.lastResort`` does, so the
    handler keeps working when a test runner or a host swaps ``sys.stderr``.
    """

    sasvi_cli_verbose = True

    def __init__(self) -> None:
        """Create the handler at DEBUG without binding a stream."""
        logging.Handler.__init__(self, logging.DEBUG)
        self.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))

    @property
    def stream(self) -> Any:
        """Return the current ``sys.stderr``."""
        return sys.stderr

    @stream.setter
    def stream(self, _value: Any) -> None:
        """Ignore the stream ``StreamHandler`` tries to bind."""


def install_verbose_logging() -> None:
    """Print the SDK's log records on stderr for ``--verbose``.

    Attaches one handler to the ``sasvi`` logger and sets the logger to DEBUG.
    A second call changes nothing. The records come from ``sasvi._logging``,
    which drops the query string, the headers and both bodies unless the user
    opts into them through the ``SASVI_LOG_HTTP_*`` variables, and redacts
    credentials in what it does print. stdout is never written to, so
    ``--json`` output stays parseable.
    """
    # `--verbose` only set SASVI_LOG_HTTP and SASVI_LOG_LEVEL. With no
    # handler on the logger the trace went nowhere, and `-v` printed nothing
    # while the docs and the CLI's own error hints told users to run it.
    if not any(getattr(handler, "sasvi_cli_verbose", False) for handler in logger.handlers):
        logger.addHandler(_VerboseStderrHandler())
    if logger.level == logging.NOTSET or logger.level > logging.DEBUG:
        logger.setLevel(logging.DEBUG)


def _login_cache_path(path: Path | None, profile: str | None) -> Path:
    """Return the cache file to read: ``path``, else the selected profile's file.

    The login cache is per profile (``token-<profile>.json``), so the helpers
    pick the profile the ``sasvi`` command would: ``profile``, else
    ``SASVI_PROFILE``, else the default set with ``sasvi profile use``.
    """
    if path is not None:
        return path
    name = active_profile_name(profile)
    return token_store.token_path_for(validate_profile_name(name) if name else None)


def maybe_inject_cached_token(
    path: Path | None = None, *, base_url: str | None = None, profile: str | None = None
) -> bool:
    """Set ``SASVI_ACCESS_TOKEN`` from the on-disk cache if it isn't already set.

    Public contract (re-exported as :func:`sasvi.cli.maybe_inject_cached_token`;
    consumed by external MCP servers to reuse the ``sasvi auth login`` cache):

    The injection is one-shot. The token is copied into the environment once
    and never renewed, which suits a CLI command. A process that outlives the
    access token should pass :func:`cached_token_provider` as ``auth=`` instead.

    - If ``SASVI_ACCESS_TOKEN`` is already set, the environment is left
      untouched and ``False`` is returned.
    - If the cache is missing or the cached token is expired, ``False`` is
      returned and nothing is set.
    - Otherwise, *when the effective base URL is the one the token was issued
      against*, ``SASVI_ACCESS_TOKEN`` is populated from the cache, as is
      ``SASVI_BASE_URL`` if it is unset, and ``True`` is returned.
    - ``SASVI_VERIFY_SSL`` is additionally populated (``"true"``, ``"false"`` or a CA bundle path)
      from the login-time trust decision persisted in the cache; a preset
      ``SASVI_VERIFY_SSL`` always wins.
    - If a preset ``SASVI_BASE_URL`` points to a *different* host than the
      cache, nothing is injected and ``False`` is returned (with a WARNING). The
      cached bearer token is scoped to the origin it was issued against, so
      injecting it for another host would send that credential cross-origin.

    - Pass ``base_url=`` when the client will be built with an explicit base
      URL rather than ``SASVI_BASE_URL``. The token is injected only when that
      URL is the cached origin.

    Args:
        path: Override for the token-cache file (defaults to the
            ``sasvi auth login`` location, see
            :func:`sasvi.cli.token_store.default_token_path`).
        base_url: The base URL the client will use, when it is not
            ``SASVI_BASE_URL``.
        profile: The profile whose login to read when ``path`` is not given.
            Defaults to the profile the ``sasvi`` command selects.

    Returns:
        ``True`` if the env var was populated from the cache.

    Raises:
        ProfileFileError: When the profile has to be read from a profiles
            file that is not valid.
    """
    # A login made with `sasvi --profile x auth login` goes to token-x.json,
    # but this read only token.json and reported no cached login.
    return inject_cached_token(_login_cache_path(path, profile), base_url=base_url).used


CacheDecision = LoginCacheDecision
"""The CLI's name for :class:`sasvi.settings.LoginCacheDecision`."""


def inject_cached_token(
    path: Path | None = None, *, base_url: str | None = None
) -> LoginCacheDecision:
    """Copy the login cache into ``os.environ`` when the resolver would use it.

    The decision is :func:`sasvi.settings.resolve_settings` with
    ``use_login_cache=True``, so it applies the same origin check as every
    other reader of the cache.

    Args:
        path: Override for the token-cache file.
        base_url: An explicit base URL the client will use instead of
            ``SASVI_BASE_URL``.

    Returns:
        The decision that was applied.
    """
    resolved = resolve_settings(use_login_cache=True, login_cache_path=path, base_url=base_url)
    decision = resolved.login_cache
    for key in decision.supplied_keys:
        value = resolved.get(key)
        if value is not None:
            os.environ[key] = value
    return decision


_EXPIRED_MESSAGE = "cached login expired; run sasvi auth login"


class _CachedLoginTokenProvider:
    """Serve the ``sasvi auth login`` access token, re-reading the file on expiry."""

    # `maybe_inject_cached_token` copies the token into os.environ once.
    # A long-running MCP server built on it kept a static token, failed with
    # "Authentication is not configured" at expiry, and stayed broken until a
    # restart even after a new `sasvi auth login` had rewritten the cache.

    def __init__(self, path: Path | None, base_url: str) -> None:
        self._path = path
        self._bound_base_url = base_url
        self._cached: token_store.CachedToken | None = None
        self._lock = threading.Lock()

    def __repr__(self) -> str:
        """Return a representation that never includes the token."""
        return (
            f"{type(self).__name__}(path={str(self._path or token_store.default_token_path())!r}, "
            f"base_url={self._bound_base_url!r})"
        )

    def invalidate(self) -> None:
        """Drop the held token so the next call reads the cache file again."""
        with self._lock:
            self._cached = None

    def _current(self) -> str:
        with self._lock:
            held = self._cached
            if held is not None and not held.is_expired():
                return held.access_token
            self._cached = None
            loaded = token_store.load(self._path)
            if loaded is None or loaded.is_expired():
                raise AuthConfigurationError(_EXPIRED_MESSAGE)
            expected = self._bound_base_url
            if not token_store.same_base_url(expected, loaded.base_url):
                # The token goes only to the origin it was issued for, here as
                # well. The message names the two origins and never the token.
                raise AuthConfigurationError(
                    f"The cached login was issued for {loaded.base_url}, not for {expected}. "
                    "Run sasvi auth login for the target host."
                )
            self._cached = loaded
            return loaded.access_token

    def get_token(self) -> str:
        """Return the cached access token, re-reading the file when it expired.

        Returns:
            The access token from the login cache.

        Raises:
            AuthConfigurationError: If the file holds no unexpired token, or
                the token was issued for another origin than the one this
                provider serves.
        """
        return self._current()

    async def get_token_async(self) -> str:
        """Return the cached access token for async request flows.

        The read is one small local file, so it runs inline under the same lock
        as :meth:`get_token`.

        Returns:
            The access token from the login cache.

        Raises:
            AuthConfigurationError: Under the same conditions as
                :meth:`get_token`.
        """
        return self._current()


def cached_token_provider(
    path: Path | None = None, *, base_url: str | None = None, profile: str | None = None
) -> TokenProvider:
    """Return a token provider backed by the ``sasvi auth login`` cache file.

    Use it as ``SVIClient(auth=cached_token_provider(), ...)`` in a process that
    outlives one access token, such as an MCP server. The provider holds the
    token it read and reads the file again once that token has expired, or
    after a 401, so a fresh ``sasvi auth login`` in another terminal takes effect
    without a restart. It never uses a refresh token; the cache holds none.

    The provider hands out a token only when it was issued for the provider's
    origin: ``base_url`` when given, else ``SASVI_BASE_URL`` as it is when the
    provider is created. Pass the base URL of the client the provider serves.

    Args:
        path: Override for the token-cache file. Defaults to the login cache
            of the selected profile (see ``profile``).
        base_url: The base URL of the client this provider will serve.
        profile: The profile whose login to read when ``path`` is not given.
            Defaults to the profile the ``sasvi`` command selects:
            ``SASVI_PROFILE``, else the default set with ``sasvi profile use``,
            else the default cache file.

    Returns:
        A thread-safe :class:`sasvi.auth.TokenProvider`. Its ``get_token`` raises
        :class:`sasvi.errors.AuthConfigurationError` with
        ``"cached login expired; run sasvi auth login"`` when the file holds no
        unexpired token.

    Raises:
        AuthConfigurationError: When neither ``base_url`` nor ``SASVI_BASE_URL``
            names the origin to serve.
        ProfileFileError: When the profile has to be read from a profiles
            file that is not valid.
    """
    # With neither set, the provider bound itself to the origin of the
    # first token it served, which is the cached tenant, not the client's. A
    # client for b.example built with this provider then sent a.example's token
    # to b.example. The origin must now be known before any token is read.
    resolved = base_url or os.environ.get("SASVI_BASE_URL")
    if not resolved:
        raise AuthConfigurationError(
            "cached_token_provider() needs the base URL of the client it serves: "
            "pass base_url=... or set SASVI_BASE_URL."
        )
    return _CachedLoginTokenProvider(_login_cache_path(path, profile), resolved)


def cached_login_matches_env(cached_base_url: str, *, base_url: str | None = None) -> bool:
    """Return ``True`` when the effective ``SASVI_BASE_URL`` is the cached one.

    The persisted ``verify_ssl`` is a trust decision scoped to the tenant it
    was made for at ``sasvi auth login`` time. If the environment presets
    ``SASVI_BASE_URL`` to a *different* host, injecting a weakened TLS setting
    would silently disable certificate verification for an origin the user
    never accepted, so on any mismatch, or an unparseable preset URL, the
    injection is skipped and strict verification applies.

    The two values are compared in canonical form, and this is the one check
    behind the injection, :func:`cached_token_provider` and
    ``sasvi auth status``, so the status cannot report a login the client refuses.

    Args:
        cached_base_url: The base URL stored in the login cache.
        base_url: An explicit base URL the client will use. It takes the place
            of ``SASVI_BASE_URL`` in the comparison.

    Returns:
        ``True`` when no base URL is set, or the effective one is the cached one.
    """
    # A cached ``verify_ssl=false`` was injected for a host the user never accepted, and
    # ``sasvi auth status`` compared the URLs its own way and reported a login the client refused.
    # An explicit base_url override was never compared, so the cached token
    # (and a cached verify_ssl=false) went to whatever host the override named.
    effective = base_url or os.environ.get("SASVI_BASE_URL")
    if not effective:
        return True
    return token_store.same_base_url(effective, cached_base_url)


_SETTINGS_KEY = "settings"


def selected_profile(ctx: CLIContext | None) -> str | None:
    """Return the profile this invocation selects: ``--profile``, ``SASVI_PROFILE``, or the default.

    Args:
        ctx: The invocation, or ``None``.

    Returns:
        The validated profile name, or ``None``.

    Raises:
        SVIConfigurationError: When the name is not valid.
        sasvi.profiles.ProfileFileError: When the default must be read from a
            profiles file that is not valid.
    """
    name = active_profile_name(ctx.profile if ctx is not None else None)
    return validate_profile_name(name) if name is not None else None


def bootstrap_environment(
    ctx: CLIContext | None = None,
    *,
    token_path: Path | None = None,
    base_url: str | None = None,
) -> ResolvedSettings:
    """Resolve this invocation's settings, once.

    A second call in the same invocation returns the first result, so the
    connection line, ``sasvi auth status`` and the client all describe the same
    resolution.

    Args:
        ctx: The invocation. Supplies ``env_file`` and ``profile`` and
            remembers the result.
        token_path: Override for the token-cache file (mainly for tests).
        base_url: An explicit base URL the client will use, compared against
            the cached login's origin before the token is used.

    Returns:
        The resolved settings and their sources.

    Raises:
        SVIConfigurationError: When ``--env-file`` does not exist, or the
            profile is not defined or not valid.
    """
    if ctx is not None:
        remembered = ctx.extra.get(_SETTINGS_KEY)
        if isinstance(remembered, ResolvedSettings):
            return remembered
    env_file = ctx.env_file if ctx is not None else None
    if env_file is None and (Path.cwd() / ".env").is_file():
        env_file = Path.cwd() / ".env"
    settings = resolve_settings(
        env_file=env_file,
        use_login_cache=True,
        profile=selected_profile(ctx),
        base_url=base_url,
        login_cache_path=token_path,
    )
    if ctx is not None:
        ctx.extra[_SETTINGS_KEY] = settings
    return settings


def source_label(settings: ResolvedSettings, key: str) -> str:
    """Name where the effective value of ``key`` came from, for people.

    Args:
        settings: The resolved settings.
        key: An ``SASVI_*`` variable name.

    Returns:
        ``login cache``, ``.env (<path>)``, ``profile <name>``, ``override`` or
        ``environment``.
    """
    source = settings.source_of(key)
    if source is SettingSource.LOGIN_CACHE:
        return "login cache"
    if source is SettingSource.ENV_FILE:
        return f".env ({settings.env_file})"
    if source is SettingSource.PROFILE and settings.profile is not None:
        return f"profile {settings.profile.name}"
    if source is SettingSource.OVERRIDE:
        return "override"
    return "environment"


_MODE_LABELS = {
    "token": "env: SASVI_ACCESS_TOKEN",
    "login": "cached login",
    "client-credentials": "env: SASVI_CLIENT_ID + SASVI_CLIENT_SECRET",
    "password": "env: SASVI_USERNAME + SASVI_PASSWORD",
}


def effective_credential_mode(settings: ResolvedSettings) -> str:
    """Name the credential ``SVIClient.from_env`` will pick, without building it.

    It reads :attr:`sasvi.settings.ResolvedSettings.credential_mode`, which
    follows the order of ``from_env``: an access token, then client
    credentials, then username and password. A token the login cache supplies
    is the cached login. ``tests/cli/test_client_bootstrap.py`` compares this
    with the provider ``build_client`` really builds.

    Args:
        settings: The resolved settings.

    Returns:
        A label for ``sasvi auth status``.
    """
    mode = settings.credential_mode
    return _MODE_LABELS[mode] if mode is not None else "unconfigured"


_CACHE_NOTES = {
    "origin-mismatch": "login cache skipped: it was issued for another host than SASVI_BASE_URL",
    "expired": "login cache expired",
    "unreadable": "login cache unreadable or corrupt; run `sasvi auth login` to rewrite it",
}


def cache_note(cache: LoginCacheDecision) -> str | None:
    """Return a sentence for a cache that was not used and the user may expect.

    Args:
        cache: What the login cache contributed.

    Returns:
        The sentence, or ``None`` when there is nothing to say.
    """
    return _CACHE_NOTES.get(cache.reason)


def _display_url(url: str | None) -> str:
    """Return ``url`` as scheme, host, port and path: no userinfo, query or fragment.

    The CLI cannot import ``sasvi._logging.safe_url`` (see ``test_public_surface``).
    """
    parts = urlsplit(url or "")
    if not parts.netloc:
        return str(url)
    host = parts.hostname or ""
    port = f":{parts.port}" if parts.port is not None else ""
    return f"{parts.scheme}://{host}{port}{parts.path}"


def describe_connection(client: SVIClient, settings: ResolvedSettings) -> str:
    """Render the one-line answer to "which tenant, with what?".

    The line names the tenant and where it and the credential came from: an
    environment variable, a ``.env`` file or the login cache. It carries the
    host and path only (no userinfo, query or fragment) and the name of the
    variable or file, never a value.

    Args:
        client: The client that was built.
        settings: The resolved settings that fed it.

    Returns:
        The line, without a trailing newline.
    """
    # The CLI reads a .env and the login cache that from_env does not, and
    # nothing said which of them picked the tenant. From a checkout with a .env the
    # CLI wrote to that tenant while the user believed it was using their login.
    # The providers are imported here so the CLI's help path never loads the SDK.
    from sasvi.auth import (
        ClientCredentialsTokenProvider,
        StaticTokenProvider,
        UsernamePasswordTokenProvider,
    )

    auth = client.auth
    if isinstance(auth, StaticTokenProvider):
        source = source_label(settings, "SASVI_ACCESS_TOKEN")
        credential = (
            "login cache (sasvi auth login)"
            if source == "login cache"
            else (f"SASVI_ACCESS_TOKEN from {source}")
        )
    elif isinstance(auth, ClientCredentialsTokenProvider):
        credential = (
            "SASVI_CLIENT_ID/SASVI_CLIENT_SECRET from "
            f"{source_label(settings, 'SASVI_CLIENT_SECRET')}"
        )
    elif isinstance(auth, UsernamePasswordTokenProvider):
        credential = (
            f"SASVI_USERNAME/SASVI_PASSWORD from {source_label(settings, 'SASVI_PASSWORD')}"
        )
    else:
        credential = type(auth).__name__
    parts = [
        f"sasvi: {_display_url(client.runtime_config.base_url)}",
        f"auth: {credential}",
        f"base URL from: {source_label(settings, 'SASVI_BASE_URL')}",
    ]
    if settings.profile is not None:
        parts.append(f"profile: {settings.profile.name}")
    # A CA bundle path is verification with another trust store, not "OFF".
    tls = client.runtime_config.verify_ssl
    if tls is False:
        parts.append("TLS verification OFF")
    elif isinstance(tls, str):
        parts.append(f"TLS CA bundle: {tls}")
    elif tls is not True:
        parts.append("TLS: custom SSL context")
    note = cache_note(settings.login_cache)
    if note:
        parts.append(note)
    return "  |  ".join(parts)


def _announce(client: SVIClient, settings: ResolvedSettings, ctx: CLIContext) -> None:
    """Print the connection line on stderr, once.

    Human mode gets the whole line. JSON and quiet mode get one warning line
    when TLS verification is off, and nothing otherwise. The resolver's
    warnings (an ignored setting, a profile whose ``auth`` does not match the
    credential in use) are printed in every mode.
    """
    if ctx.extra.get("connection_line_shown"):
        return
    ctx.extra["connection_line_shown"] = True
    from rich.text import Text

    from .output import stderr

    for warning in settings.warnings:
        stderr().print(f"sasvi: warning: {warning}", soft_wrap=True, highlight=False)

    if ctx.is_json or ctx.is_quiet:
        # Verification turned off by SASVI_VERIFY_SSL=false was announced
        # only in human mode, so a script or CI job running with --json or
        # --quiet sent credentials over unverified TLS without one line saying so.
        if client.runtime_config.verify_ssl is False:
            stderr().print(
                "sasvi: warning: TLS verification OFF (SASVI_VERIFY_SSL=false or --no-verify-ssl).",
                soft_wrap=True,
                highlight=False,
            )
        return
    stderr().print(Text(describe_connection(client, settings), style="dim"), soft_wrap=True)


def _override_base_url(overrides: Mapping[str, Any]) -> str | None:
    """Return the base URL an override names, from ``base_url=`` or ``config=``."""
    explicit = overrides.get("base_url")
    if explicit:
        return str(explicit)
    config = overrides.get("config")
    configured = getattr(config, "base_url", None) if config is not None else None
    return str(configured) if configured else None


def build_client(
    *,
    ctx: CLIContext | None = None,
    env_file: Path | None = None,
    verbose: bool | None = None,
    token_path: Path | None = None,
    announce: bool = True,
    **overrides: Any,
) -> SVIClient:
    """Construct an :class:`SVIClient` for a CLI command.

    Args:
        ctx: The invocation. Supplies ``env_file`` and ``verbose`` (unless
            ``verbose`` is passed), and lets the connection line honor
            ``--json`` and ``--quiet``. Every command passes it.
        env_file: The ``.env`` path when there is no ``ctx``; defaults to ``./.env``.
        verbose: When true, enables SDK HTTP logging. Defaults to ``ctx.verbose``.
        token_path: Override for the token-cache file path (mainly for tests).
        announce: Print the connection line on stderr. Needs ``ctx``.
        **overrides: Forwarded to :meth:`SVIClient.from_env`.
    """
    if ctx is None and env_file is not None:
        ctx = CLIContext(env_file=env_file)
        announce = False
    settings = bootstrap_environment(
        ctx, token_path=token_path, base_url=_override_base_url(overrides)
    )
    if verbose is None:
        verbose = ctx.verbose if ctx else False
    if verbose and "config" not in overrides:
        # A SASVI_LOG_* setting from any layer still wins, as it did when
        # --verbose wrote these with os.environ.setdefault.
        if "SASVI_LOG_HTTP" not in settings.values:
            overrides.setdefault("log_http", True)
        if "SASVI_LOG_LEVEL" not in settings.values:
            overrides.setdefault("log_level", "DEBUG")
    # Imported here so that `sasvi --help`, `sasvi version` and shell
    # completion, which never build a client, do not load the SDK.
    from sasvi import SVIClient

    client = SVIClient.from_env(settings=settings, **overrides)
    if ctx is not None and announce:
        _announce(client, settings, ctx)
    return client

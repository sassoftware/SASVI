# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Resolve the ``SASVI_*`` connection settings and say where each came from.

:func:`resolve_settings` is the one place that decides which tenant, which TLS
setting and which credential a client gets. :meth:`sasvi.SVIClient.from_env`
calls it, and so does every ``sasvi`` command, so the two cannot disagree.

Precedence, highest first:

1. explicit overrides (keyword arguments, command-line options);
2. the process environment;
3. the keys of a ``.env`` file, when one is named;
4. a named profile from ``profiles.toml`` (see :mod:`sasvi.profiles`);
5. the ``sasvi auth login`` cache, when asked for. It supplies the credential
   (and the base URL and TLS setting when nothing above sets them), and only
   for the origin the login was made for.

The SDK reads a ``.env`` file, a profile or the login cache only when the
caller asks for it. With no options the result is the ``SASVI_*`` part of the
process environment, which is what ``from_env`` has always read. Nothing here
writes to ``os.environ``.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from . import _token_store
from ._typing import PythonObject
from .errors import SVIConfigurationError
from .profiles import Profile, get_profile, profiles_path

logger = logging.getLogger(__name__)


class SettingSource(StrEnum):
    """Where an effective setting came from."""

    OVERRIDE = "override"
    ENVIRONMENT = "environment"
    ENV_FILE = "env-file"
    PROFILE = "profile"
    LOGIN_CACHE = "login-cache"


SECRET_SETTINGS = frozenset({
    "SASVI_ACCESS_TOKEN",
    "SASVI_PASSWORD",
    "SASVI_CLIENT_SECRET",
    "SASVI_LOGIN_CLIENT_SECRET",
})
"""Settings whose value is a credential. :meth:`ResolvedSettings.redacted` hides them."""

# The process-level escape hatch for plaintext http. `normalize_base_url` reads
# it from os.environ wherever a URL is checked, so a value from a file would
# reach some checks and not others. It is honored from the environment only.
_PROCESS_ONLY = frozenset({"SASVI_ALLOW_INSECURE"})


@dataclass(frozen=True)
class LoginCacheDecision:
    """What the ``sasvi auth login`` cache contributed, and why.

    Args:
        reason: One of ``used``; ``not-requested`` (the caller did not ask for
            the cache); ``token-preset`` (a higher layer sets
            ``SASVI_ACCESS_TOKEN``); ``no-cache``; ``unreadable`` (the file
            exists but does not load); ``expired``; or ``origin-mismatch``
            (the base URL in use is not the one the login was made for).
        supplied_keys: The ``SASVI_*`` settings the cache supplied.
        cached_base_url: The origin of the cached login, for ``used`` and
            ``origin-mismatch``.
        path: The cache file that was consulted, or ``None`` when none was.
    """

    reason: str
    supplied_keys: frozenset[str] = frozenset()
    cached_base_url: str | None = None
    path: Path | None = None

    @property
    def used(self) -> bool:
        """Whether the cached login supplies the credential."""
        return self.reason == "used"


_NOT_REQUESTED = LoginCacheDecision("not-requested")


@dataclass(frozen=True)
class ResolvedSettings:
    """The effective ``SASVI_*`` settings and the source of each.

    Args:
        values: Setting name to value. It holds credentials, so it is left out
            of ``repr``; use :meth:`redacted` to show it.
        sources: Setting name to the layer that supplied it.
        env_file: The ``.env`` file that was read, or ``None``.
        profile: The profile that was applied, or ``None``.
        login_cache: What the login cache contributed.
        warnings: Sentences about settings that were ignored or do not match
            the profile, already logged at WARNING.
    """

    values: Mapping[str, str] = field(repr=False)
    sources: Mapping[str, SettingSource]
    env_file: Path | None = None
    profile: Profile | None = None
    login_cache: LoginCacheDecision = _NOT_REQUESTED
    warnings: tuple[str, ...] = ()

    def get(self, key: str, default: str | None = None) -> str | None:
        """Return the effective value of one setting.

        Args:
            key: A ``SASVI_*`` name.
            default: Returned when no layer sets it.

        Returns:
            The value, or ``default``.
        """
        return self.values.get(key, default)

    def source_of(self, key: str) -> SettingSource | None:
        """Return the layer that supplied a setting.

        Args:
            key: A ``SASVI_*`` name.

        Returns:
            The source, or ``None`` when no layer sets it.
        """
        return self.sources.get(key)

    @property
    def credential_mode(self) -> str | None:
        """The credential ``from_env`` builds from these settings, or ``None``.

        The order is the one ``from_env`` uses: an access token (``token``, or
        ``login`` when the login cache supplied it), then ``client-credentials``,
        then ``password``.
        """
        if self.values.get("SASVI_ACCESS_TOKEN"):
            if self.sources.get("SASVI_ACCESS_TOKEN") is SettingSource.LOGIN_CACHE:
                return "login"
            return "token"
        if self.values.get("SASVI_CLIENT_ID") and self.values.get("SASVI_CLIENT_SECRET"):
            return "client-credentials"
        if self.values.get("SASVI_USERNAME") and self.values.get("SASVI_PASSWORD"):
            return "password"
        return None

    def redacted(self) -> dict[str, str]:
        """Return the values with every credential replaced by ``<set>``.

        Returns:
            A copy that is safe to print.
        """
        return {
            key: ("<set>" if key in SECRET_SETTINGS and value else value)
            for key, value in sorted(self.values.items())
        }

    def to_dict(self) -> PythonObject:
        """Return a printable summary: redacted values, sources, file, profile and cache.

        Returns:
            A JSON-serializable mapping that holds no credential.
        """
        return {
            "values": self.redacted(),
            "sources": {key: str(source) for key, source in sorted(self.sources.items())},
            "env_file": str(self.env_file) if self.env_file else None,
            "profile": self.profile.name if self.profile else None,
            "login_cache": self.login_cache.reason,
            "credential_mode": self.credential_mode,
            "warnings": list(self.warnings),
        }


def read_env_file(path: str | os.PathLike[str]) -> dict[str, str]:
    """Parse a ``.env`` file without touching the environment.

    The accepted grammar is one ``KEY=value`` per line. A leading ``export``
    is dropped, blank lines and lines starting with ``#`` are skipped, a value
    may be wrapped in single or double quotes, and an unquoted value ends at
    the first `` #``. When a key repeats, the first one wins.

    Args:
        path: The file to read.

    Returns:
        Every key the file sets, with its value.

    Raises:
        SVIConfigurationError: When the path is not a readable regular file.
    """
    target = Path(path)
    if not target.is_file():
        # A mistyped path must not fall through to another tenant.
        raise SVIConfigurationError(f"env file {target} does not exist or is not a regular file.")
    try:
        text = target.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise SVIConfigurationError(f"env file {target} cannot be read: {exc}") from exc
    values: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        # `export KEY=value` set a variable named `export KEY`, and an
        # unquoted `value # comment` kept the comment in the value.
        if line.startswith("export ") or line.startswith("export\t"):
            line = line[len("export ") :].lstrip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not key or key in values:
            continue
        parsed = value.strip()
        if len(parsed) >= 2 and parsed[0] == parsed[-1] and parsed[0] in {'"', "'"}:
            parsed = parsed[1:-1]
        else:
            parsed = _strip_inline_comment(parsed)
        values[key] = parsed
    return values


def _strip_inline_comment(value: str) -> str:
    """Return an unquoted ``.env`` value without a trailing `` # comment``."""
    for index, char in enumerate(value):
        if char == "#" and (index == 0 or value[index - 1] in " \t"):
            return value[:index].rstrip()
    return value


def _sasvi_only(mapping: Mapping[str, str]) -> dict[str, str]:
    return {key: value for key, value in mapping.items() if key.startswith("SASVI_")}


def _cache_path(explicit: Path | None, profile: str | None, merged: Mapping[str, str]) -> Path:
    if explicit is not None:
        return explicit
    # SASVI_TOKEN_FILE from any layer names the cache, as it does in os.environ.
    named = merged.get("SASVI_TOKEN_FILE")
    if named:
        base = Path(named).expanduser()
        return base if profile is None else base.with_name(f"token-{profile}.json")
    return _token_store.token_path_for(profile)


def _plan_login_cache(
    path: Path, merged: Mapping[str, str], base_url: str | None
) -> tuple[LoginCacheDecision, _token_store.CachedToken | None]:
    # A cached token is only ever offered to the origin it was issued for.
    if merged.get("SASVI_ACCESS_TOKEN"):
        return LoginCacheDecision("token-preset", path=path), None
    cached = _token_store.load(path)
    if cached is None:
        # A file that exists but did not load is not "no cache".
        reason = "unreadable" if path.is_file() else "no-cache"
        return LoginCacheDecision(reason, path=path), None
    if cached.is_expired():
        return LoginCacheDecision("expired", path=path), None
    # The base URL in use, an explicit one first, must be the
    # cached origin. A preset URL for another host never receives the token,
    # and never the cached TLS decision either.
    effective = base_url or merged.get("SASVI_BASE_URL")
    if effective and not _token_store.same_base_url(effective, cached.base_url):
        return (
            LoginCacheDecision("origin-mismatch", cached_base_url=cached.base_url, path=path),
            None,
        )
    keys = {"SASVI_ACCESS_TOKEN"}
    if not merged.get("SASVI_BASE_URL"):
        keys.add("SASVI_BASE_URL")
    if not merged.get("SASVI_VERIFY_SSL"):
        keys.add("SASVI_VERIFY_SSL")
    return (
        LoginCacheDecision("used", frozenset(keys), cached_base_url=cached.base_url, path=path),
        cached,
    )


def _cached_values(cached: _token_store.CachedToken, keys: frozenset[str]) -> dict[str, str]:
    values = {"SASVI_ACCESS_TOKEN": cached.access_token}
    if "SASVI_BASE_URL" in keys:
        values["SASVI_BASE_URL"] = cached.base_url
    if "SASVI_VERIFY_SSL" in keys:
        # "true", "false" or the CA bundle path: the forms from_env accepts.
        if isinstance(cached.verify_ssl, str):
            values["SASVI_VERIFY_SSL"] = cached.verify_ssl
        else:
            values["SASVI_VERIFY_SSL"] = "true" if cached.verify_ssl else "false"
    return values


def _safe_origin(url: str | None) -> str:
    try:
        return _token_store.canonical_base_url(url or "")
    except ValueError:
        return "(unparseable URL)"


def resolve_settings(
    *,
    env_file: str | os.PathLike[str] | None = None,
    use_login_cache: bool = False,
    profile: str | None = None,
    environ: Mapping[str, str] | None = None,
    overrides: Mapping[str, str] | None = None,
    base_url: str | None = None,
    login_cache_path: str | os.PathLike[str] | None = None,
    profiles_file: str | os.PathLike[str] | None = None,
) -> ResolvedSettings:
    """Resolve the effective ``SASVI_*`` settings and their sources.

    See the module docstring for the precedence. With no arguments the result
    is the ``SASVI_*`` part of ``os.environ``.

    Args:
        env_file: A ``.env`` file whose keys sit below the process environment.
        use_login_cache: Read the ``sasvi auth login`` cache. It supplies
            ``SASVI_ACCESS_TOKEN`` when no layer above sets one and the base URL
            in use is the cached origin, plus ``SASVI_BASE_URL`` and
            ``SASVI_VERIFY_SSL`` when no layer above sets them.
        profile: A profile name from ``profiles.toml``. The SDK does not read
            ``SASVI_PROFILE`` or the file's default on its own; see
            :func:`sasvi.profiles.active_profile_name`.
        environ: The process environment to read; defaults to ``os.environ``.
        overrides: ``SASVI_*`` values that win over every layer.
        base_url: The base URL the client will use when it is passed in code
            rather than as ``SASVI_BASE_URL``. The login cache is used only when
            it is the cached origin.
        login_cache_path: The cache file; defaults to the profile's cache, or
            the default one without a profile.
        profiles_file: The profiles file; defaults to
            :func:`sasvi.profiles.profiles_path`.

    Returns:
        The settings, their sources, and what the profile and cache contributed.

    Raises:
        SVIConfigurationError: When the ``.env`` file is missing or unreadable.
        sasvi.profiles.ProfileNotFoundError: When the profile is not defined.
        sasvi.profiles.ProfileFileError: When the profiles file is not valid.
    """
    env = os.environ if environ is None else environ
    warnings: list[str] = []
    layers: list[tuple[SettingSource, dict[str, str]]] = []
    if overrides:
        layers.append((SettingSource.OVERRIDE, _sasvi_only(dict(overrides))))
    layers.append((SettingSource.ENVIRONMENT, _sasvi_only(env)))
    env_file_path: Path | None = None
    if env_file is not None:
        env_file_path = Path(env_file)
        layers.append((SettingSource.ENV_FILE, _sasvi_only(read_env_file(env_file_path))))
    applied_profile: Profile | None = None
    if profile is not None:
        lookup = dict(env)
        for _source, values in reversed(layers):
            lookup.update(values)
        target = Path(profiles_file) if profiles_file is not None else profiles_path(lookup)
        applied_profile = get_profile(profile, target)
        layers.append((SettingSource.PROFILE, applied_profile.settings()))

    merged: dict[str, str] = {}
    sources: dict[str, SettingSource] = {}
    for source, values in layers:
        for key, value in values.items():
            if key in merged:
                continue
            if key in _PROCESS_ONLY and source is not SettingSource.ENVIRONMENT:
                message = (
                    f"{key} from the {source} is ignored: it is honored only from the "
                    "process environment."
                )
                warnings.append(message)
                continue
            merged[key] = value
            sources[key] = source

    decision = _NOT_REQUESTED
    if use_login_cache:
        cache_path = _cache_path(
            Path(login_cache_path) if login_cache_path is not None else None,
            applied_profile.name if applied_profile else None,
            merged,
        )
        decision, cached = _plan_login_cache(cache_path, merged, base_url)
        if decision.reason == "origin-mismatch":
            # Logged, not added to `warnings`: the decision itself says so, and
            # the CLI renders it as the cache note.
            logger.warning(
                "Cached login token not used: the base URL (%s) is not the base URL the "
                "cached login was made for (%s). Run `sasvi auth login` for the target host "
                "or unset SASVI_BASE_URL.",
                _safe_origin(base_url or merged.get("SASVI_BASE_URL")),
                decision.cached_base_url,
            )
        if cached is not None:
            for key, value in _cached_values(cached, decision.supplied_keys).items():
                merged[key] = value
                sources[key] = SettingSource.LOGIN_CACHE

    resolved = ResolvedSettings(
        values=merged,
        sources=sources,
        env_file=env_file_path,
        profile=applied_profile,
        login_cache=decision,
        warnings=(),
    )
    if applied_profile is not None and applied_profile.auth is not None:
        mode = resolved.credential_mode
        if mode is not None and mode != applied_profile.auth:
            warnings.append(
                f"Profile {applied_profile.name!r} expects auth={applied_profile.auth}, "
                f"but the credential in use is {mode}."
            )
    for message in warnings:
        logger.warning("%s", message)
    return ResolvedSettings(
        values=merged,
        sources=sources,
        env_file=env_file_path,
        profile=applied_profile,
        login_cache=decision,
        warnings=tuple(warnings),
    )


__all__ = [
    "SECRET_SETTINGS",
    "LoginCacheDecision",
    "ResolvedSettings",
    "SettingSource",
    "read_env_file",
    "resolve_settings",
]

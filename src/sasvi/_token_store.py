# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Persistent cache for tokens obtained via ``sasvi auth login``.

Tokens are written to ``$XDG_CONFIG_HOME/sasvi/token.json`` (default
``~/.config/sasvi/token.json``) with mode ``0600``. A login made for a named
profile goes to ``token-<profile>.json`` next to it. The store is intentionally
plain JSON: callers wrap it with their own file-locking if needed.

The CLI re-exports this module as ``sasvi.cli.token_store``. It lives in the SDK
because :func:`sasvi.settings.resolve_settings` reads the cache when asked to,
and the SDK must not import the CLI.
"""

from __future__ import annotations

import json
import logging
import math
import os
import stat
import time
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from ._fsutil import write_private_text
from .config import normalize_base_url
from .errors import InvalidBaseURLError

# The logger keeps the name it had in the CLI, so log filters keep matching.
logger = logging.getLogger("sasvi.cli.token_store")


def default_token_path() -> Path:
    """Return the path used by the CLI to cache tokens.

    Precedence:
    1. ``SASVI_TOKEN_FILE`` env var (absolute or ``~``-relative path).
    2. ``$XDG_CONFIG_HOME/sasvi/token.json``.
    3. ``~/.config/sasvi/token.json``.
    """
    override = os.environ.get("SASVI_TOKEN_FILE")
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "sasvi" / "token.json"


def token_path_for(profile: str | None) -> Path:
    """Return the login-cache file for a named profile, or the default one.

    A profile's login lives next to the default cache file, as
    ``token-<profile>.json``, so two tenants never share one cached token.
    The profile name is validated by :mod:`sasvi.profiles` before it gets here.

    Args:
        profile: The profile name, or ``None`` for the default cache.

    Returns:
        The cache file path.
    """
    default = default_token_path()
    if profile is None:
        return default
    return default.with_name(f"token-{profile}.json")


_DEFAULT_PORTS = {"https": 443, "http": 80}


def canonical_base_url(base_url: str) -> str:
    """Return the form of a base URL the token cache stores and compares.

    The scheme and host are lowercased, the scheme's default port is dropped,
    and a trailing slash is stripped. :func:`sasvi.config.normalize_base_url`
    runs first, so a URL with userinfo, another scheme, or plaintext ``http``
    to a remote host is refused.

    Args:
        base_url: A Viya base URL or bare host.

    Returns:
        The canonical base URL.

    Raises:
        InvalidBaseURLError: If the value is empty, is not a usable base URL,
            or has a port that is not a number.
    """
    # `normalize_base_url` keeps a trailing slash, the host's case and
    # an explicit `:443`, so a login saved for `https://tenant/` was refused
    # for `https://tenant` and reported as a "different host".
    normalized = normalize_base_url(base_url)
    if not normalized:
        raise InvalidBaseURLError("base_url is empty.")
    parsed = urlsplit(normalized)
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()
    if not host:
        raise InvalidBaseURLError(f"base_url={base_url!r} has no host.")
    try:
        port = parsed.port
    except ValueError as exc:
        raise InvalidBaseURLError(f"base_url={base_url!r} has an invalid port.") from exc
    if ":" in host:
        host = f"[{host}]"
    netloc = host if port is None or port == _DEFAULT_PORTS.get(scheme) else f"{host}:{port}"
    canonical = f"{scheme}://{netloc}{parsed.path.rstrip('/')}"
    if parsed.query:
        canonical += "?" + parsed.query
    return canonical


def same_base_url(left: str, right: str) -> bool:
    """Return ``True`` when two base URLs are the same after canonicalization.

    A value that cannot be canonicalized never matches, so the comparison
    fails closed.

    Args:
        left: One base URL.
        right: The other base URL.
    """
    try:
        return canonical_base_url(left) == canonical_base_url(right)
    except ValueError:
        return False


@dataclass
class CachedToken:
    """Persisted authorization-code flow state.

    The cache holds the access token only, so a cached login lasts one
    access-token lifetime. Run ``sasvi auth login`` again when it expires.

    Args:
        access_token: Bearer token to send as ``SASVI_ACCESS_TOKEN``.
        expires_at: Absolute Unix timestamp at which the token expires.
        base_url: The Viya base URL the token was issued against.
        client_id: OAuth client id used during login.
        obtained_at: Absolute Unix timestamp at which the token was issued.
        verify_ssl: The TLS verification setting used at login: ``True``,
            ``False``, or a CA bundle path. Persisted so the trust decision
            travels with the cached token.
    """

    # Token material must never surface in repr()/logs/tracebacks; this
    # is the house redaction treatment applied to every secret-bearing field
    # (cf. field(repr=False) on the auth token providers). Persistence via
    # asdict()/to-dict is unaffected — only __repr__ is redacted.
    access_token: str = field(repr=False)
    expires_at: float
    base_url: str
    client_id: str
    obtained_at: float
    # The cache carried the refresh token, which no CLI code path read
    # back. A credential that outlives the access token by days sat on disk
    # for no benefit, so the field is gone and `load` ignores the old key.
    verify_ssl: bool | str = True

    def is_expired(self, *, leeway_seconds: float = 30.0) -> bool:
        """Return ``True`` when the token is at or past expiry within a leeway.

        Args:
            leeway_seconds: Seconds before the true expiry at which the token is
                treated as expired, to avoid using a token about to lapse.
        """
        return time.time() >= (self.expires_at - leeway_seconds)


def save(token: CachedToken, path: Path | None = None) -> Path:
    """Persist a token to disk with ``0600`` permissions.

    The parent directory is created with ``0700`` permissions when newly made,
    and best-effort ``chmod 0700`` is applied even if it pre-existed. This
    prevents other local users on a shared host from reading the cache. The
    base URL is written in its canonical form (see :func:`canonical_base_url`).

    Args:
        token: The token to persist.
        path: The cache file; defaults to :func:`default_token_path`.

    Returns:
        The file that was written.

    Raises:
        InvalidBaseURLError: If ``token.base_url`` is not a usable base URL.
    """
    target = path or default_token_path()
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    # Best-effort harden the parent dir even when it already existed.
    try:
        os.chmod(target.parent, 0o700)
    except OSError as exc:
        # Never fail the save over a hardening chmod, but leave a
        # trace so operators can diagnose why the directory stayed loose.
        logger.debug("Best-effort chmod 0700 on %s failed: %s", target.parent, exc)
    # Store the canonical form, so the file never carries a spelling
    # that a later comparison has to see through.
    payload = json.dumps(
        asdict(replace(token, base_url=canonical_base_url(token.base_url))), indent=2
    )
    # Created mode 0600 from the start — important on systems
    # where the user's umask is permissive.
    write_private_text(target, payload)
    # This fix-up ran in a `finally`, so a save that write_private_text
    # refused because the path was a symlink still chmodded the file behind the
    # link. It now runs only after a successful write, and never through a link.
    if not target.is_symlink():
        try:
            os.chmod(target, stat.S_IRUSR | stat.S_IWUSR)
        except OSError as exc:
            logger.debug("Best-effort chmod 0600 on %s failed: %s", target, exc)
    return target


def load(path: Path | None = None) -> CachedToken | None:
    """Load a cached token if one exists; otherwise return ``None``.

    A ``refresh_token`` key written by an older release is ignored, and the
    next ``save`` drops it from the file.

    Args:
        path: The cache file; defaults to :func:`default_token_path`.

    Returns:
        The cached token, or ``None`` when the file is absent or unusable.
    """
    target = path or default_token_path()
    if not target.is_file():
        return None
    # A corrupt or unreadable file was treated as "no cache" with no
    # log line, so the user who had just logged in saw "unconfigured" and the
    # hint to log in again, which rewrote the file and hid the cause.
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("Login cache %s is unreadable (%s); ignoring it", target, exc)
        return None
    if not isinstance(raw, dict):
        logger.warning("Login cache %s is unreadable (not a JSON object); ignoring it", target)
        return None
    try:
        expires_at = float(raw["expires_at"])
        obtained_at = float(raw["obtained_at"])
        # NaN and Infinity parse as floats. A NaN expiry never compared as
        # expired, so the token was injected, and `auth status` then crashed
        # formatting the date. A cache with either is treated as unusable.
        if not (math.isfinite(expires_at) and math.isfinite(obtained_at)):
            raise ValueError("expires_at or obtained_at is not finite")
        # A finite timestamp outside the platform's time_t range passed
        # the check above, never compared as expired, and crashed `auth status`
        # with OverflowError. What the date formatter cannot represent is unusable.
        for stamp in (expires_at, obtained_at):
            datetime.fromtimestamp(stamp, tz=timezone.utc)
        return CachedToken(
            access_token=str(raw["access_token"]),
            expires_at=expires_at,
            base_url=str(raw["base_url"]),
            client_id=str(raw["client_id"]),
            obtained_at=obtained_at,
            # Optional for caches written before the field existed; the
            # default is strict verification (fail-closed).
            verify_ssl=_cached_verify_ssl(raw.get("verify_ssl", True)),
        )
    except (KeyError, TypeError, ValueError, OverflowError, OSError) as exc:
        logger.warning("Login cache %s is unreadable (%s); ignoring it", target, exc)
        return None


def _cached_verify_ssl(value: object) -> bool | str:
    """Read a persisted TLS setting: a bool, a CA bundle path, else ``True``."""
    # `bool(value)` turned a stored CA bundle path into `True`, and so
    # into the default trust store. Anything unrecognised stays fail-closed.
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip():
        return value
    return True


def delete(path: Path | None = None) -> bool:
    """Remove the cached token file.

    Args:
        path: The cache file; defaults to :func:`default_token_path`.

    Returns:
        ``True`` if a file was removed.
    """
    target = path or default_token_path()
    try:
        target.unlink()
        return True
    except FileNotFoundError:
        return False

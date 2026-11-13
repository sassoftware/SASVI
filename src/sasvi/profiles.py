# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Named connection profiles kept in ``profiles.toml``.

A profile names a tenant and how to reach it, so a user with several tenants
can switch between them with ``sasvi --profile NAME`` or
``SVIClient.from_env(profile=NAME)`` instead of editing variables.

The file lives at ``$XDG_CONFIG_HOME/sasvi/profiles.toml`` (default
``~/.config/sasvi/profiles.toml``); ``SASVI_PROFILES_FILE`` names another one.
It looks like this::

    default = "prod"

    [profiles.prod]
    base_url = "https://viya.example.com"
    verify_ssl = true          # or false, or the path of a CA bundle
    client_id = "sas.cli"
    auth = "login"             # login, client-credentials, password or token

A profile holds no secret. The file is plain text that tends to end up in
backups and dotfile repositories, so a key that looks like a credential
(``password``, ``secret``, ``token`` and the like) makes the whole file
unreadable with :class:`ProfileFileError`. Secrets stay in the environment, a
``.env`` file, or the login cache that ``sasvi auth login`` writes.

The file is written ``0600`` in a ``0700`` directory, and a symbolic link at its
path is refused rather than written through.
"""

from __future__ import annotations

import json
import logging
import os
import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, cast

from ._fsutil import SymlinkRefused, write_private_text
from .config import normalize_base_url
from .errors import SVIConfigurationError

logger = logging.getLogger(__name__)

AuthMode = Literal["login", "client-credentials", "password", "token"]
"""The credential a profile expects: see :attr:`Profile.auth`."""

AUTH_MODES: tuple[AuthMode, ...] = ("login", "client-credentials", "password", "token")
"""Every accepted value of :attr:`Profile.auth`."""

PROFILE_KEYS: tuple[str, ...] = ("base_url", "verify_ssl", "client_id", "auth")
"""The keys a profile table may hold."""

_PROFILE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
# Matched against a key with separators removed, so `client_secret`, `clientSecret`
# and `CLIENT-SECRET` all hit `secret`.
_SECRET_WORDS = (
    "password",
    "passwd",
    "secret",
    "token",
    "apikey",
    "privatekey",
    "credential",
    "bearer",
    "cookie",
)


class ProfileFileError(SVIConfigurationError):
    """The profiles file cannot be read, holds a forbidden key, or cannot be written.

    Args:
        message: What is wrong, naming the file and the key, never a value.
        path: The profiles file.
    """

    def __init__(self, message: str, *, path: Path | None = None) -> None:
        """Store the message and the file it is about."""
        super().__init__(message)
        self.path = path


class ProfileNotFoundError(SVIConfigurationError):
    """A profile was asked for by name and the profiles file does not define it.

    Args:
        name: The profile name that was asked for.
        path: The profiles file that was read.
    """

    def __init__(self, name: str, *, path: Path) -> None:
        """Store the name and the file, and build the message."""
        super().__init__(
            f"Profile {name!r} is not defined in {path}. "
            "Run `sasvi profile list` to see the defined profiles."
        )
        self.name = name
        self.path = path


@dataclass(frozen=True)
class Profile:
    """One named profile.

    Args:
        name: The profile name.
        base_url: The tenant base URL, normalized as the client normalizes it.
        verify_ssl: ``True``, ``False``, or the path of a CA bundle file or
            certificate directory. ``None`` leaves TLS verification to the
            environment, which defaults to on.
        client_id: The OAuth client id: the one ``sasvi auth login`` uses, and
            ``SASVI_CLIENT_ID`` for a client-credentials or password grant.
        auth: The credential the profile expects. It does not change the order
            in which credentials are chosen; a mismatch is reported in
            :attr:`sasvi.settings.ResolvedSettings.warnings`.
    """

    name: str
    base_url: str | None = None
    verify_ssl: bool | str | None = None
    client_id: str | None = None
    auth: AuthMode | None = None

    def to_dict(self) -> dict[str, str | bool]:
        """Return the profile's fields, leaving out unset ones, plus its name.

        Returns:
            The name under ``name``, and each set field under its own key.
        """
        payload: dict[str, str | bool] = {"name": self.name}
        for key in PROFILE_KEYS:
            value = getattr(self, key)
            if value is not None:
                payload[key] = value
        return payload

    def settings(self) -> dict[str, str]:
        """Return the ``SASVI_*`` settings this profile supplies.

        Returns:
            ``SASVI_BASE_URL``, ``SASVI_VERIFY_SSL`` and ``SASVI_CLIENT_ID`` for
            the fields that are set, as the strings the environment would hold.
        """
        values: dict[str, str] = {}
        if self.base_url is not None:
            values["SASVI_BASE_URL"] = self.base_url
        if self.verify_ssl is not None:
            if isinstance(self.verify_ssl, bool):
                values["SASVI_VERIFY_SSL"] = "true" if self.verify_ssl else "false"
            else:
                values["SASVI_VERIFY_SSL"] = self.verify_ssl
        if self.client_id is not None:
            values["SASVI_CLIENT_ID"] = self.client_id
        return values


@dataclass(frozen=True)
class ProfileFile:
    """The parsed profiles file.

    Args:
        path: The file that was read.
        profiles: Every defined profile, by name.
        default: The profile ``sasvi profile use`` selected, or ``None``.
    """

    path: Path
    profiles: Mapping[str, Profile]
    default: str | None = None


def profiles_path(environ: Mapping[str, str] | None = None) -> Path:
    """Return the path of the profiles file.

    Precedence: ``SASVI_PROFILES_FILE``, then
    ``$XDG_CONFIG_HOME/sasvi/profiles.toml``, then
    ``~/.config/sasvi/profiles.toml``.

    Args:
        environ: The environment to read; defaults to ``os.environ``.

    Returns:
        The path. The file need not exist.
    """
    env = os.environ if environ is None else environ
    override = env.get("SASVI_PROFILES_FILE")
    if override:
        return Path(override).expanduser()
    xdg = env.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "sasvi" / "profiles.toml"


def validate_profile_name(name: str) -> str:
    """Check that a profile name is safe as a TOML key and a file-name part.

    Args:
        name: The name to check.

    Returns:
        The name, unchanged.

    Raises:
        SVIConfigurationError: When the name is empty, longer than 64
            characters, or has a character other than letters, digits,
            ``_``, ``.`` and ``-`` (or starts with one of the last three).
    """
    # The name becomes part of the login-cache file name (token-<name>.json),
    # so a separator or `..` in it would place a credential file elsewhere.
    if not isinstance(name, str) or not _PROFILE_NAME.match(name):
        raise SVIConfigurationError(
            f"Invalid profile name {name!r}: use 1-64 letters, digits, '_', '.' or '-', "
            "starting with a letter or digit."
        )
    return name


def _looks_secret(key: str) -> bool:
    folded = re.sub(r"[^a-z]", "", key.lower())
    return any(word in folded for word in _SECRET_WORDS) or folded.endswith("key")


def _refuse_secret_keys(table: Mapping[str, Any], where: str, path: Path) -> None:
    for key in table:
        if _looks_secret(str(key)):
            raise ProfileFileError(
                f"{path}: {where} has the key {key!r}, which looks like a credential. "
                "Profiles hold no secrets: remove it and put the credential in the "
                "environment or a .env file, or run `sasvi auth login`.",
                path=path,
            )


def _parse_verify_ssl(value: Any, where: str, path: Path) -> bool | str:
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip():
        return value.strip()
    raise ProfileFileError(
        f"{path}: {where}.verify_ssl must be true, false or the path of a CA bundle.",
        path=path,
    )


def _parse_profile(name: str, table: Any, path: Path) -> Profile:
    where = f"profile {name!r}"
    try:
        validate_profile_name(name)
    except SVIConfigurationError as exc:
        raise ProfileFileError(f"{path}: {exc}", path=path) from exc
    if not isinstance(table, Mapping):
        raise ProfileFileError(f"{path}: {where} must be a table.", path=path)
    _refuse_secret_keys(table, where, path)
    unknown = sorted(str(key) for key in table if key not in PROFILE_KEYS)
    if unknown:
        raise ProfileFileError(
            f"{path}: {where} has unknown key(s) {', '.join(unknown)}; "
            f"a profile takes {', '.join(PROFILE_KEYS)}.",
            path=path,
        )
    base_url = table.get("base_url")
    if base_url is not None:
        if not isinstance(base_url, str):
            raise ProfileFileError(f"{path}: {where}.base_url must be a string.", path=path)
        try:
            base_url = normalize_base_url(base_url)
        except ValueError as exc:
            raise ProfileFileError(f"{path}: {where}.base_url: {exc}", path=path) from exc
    verify_ssl = table.get("verify_ssl")
    if verify_ssl is not None:
        verify_ssl = _parse_verify_ssl(verify_ssl, where, path)
    client_id = table.get("client_id")
    if client_id is not None and (not isinstance(client_id, str) or not client_id.strip()):
        raise ProfileFileError(f"{path}: {where}.client_id must be a non-empty string.", path=path)
    auth = table.get("auth")
    if auth is not None and auth not in AUTH_MODES:
        raise ProfileFileError(
            f"{path}: {where}.auth must be one of {', '.join(AUTH_MODES)}.", path=path
        )
    return Profile(
        name=name,
        base_url=base_url or None,
        verify_ssl=verify_ssl,
        client_id=client_id.strip() if isinstance(client_id, str) else None,
        auth=cast("AuthMode | None", auth),
    )


def load_profiles(path: Path | None = None) -> ProfileFile:
    """Read and validate the profiles file.

    A missing file is an empty one. Any problem (bad TOML, an unknown or
    secret-looking key, a base URL the client would refuse) raises, naming the
    file and the key but never a value.

    Args:
        path: The file to read; defaults to :func:`profiles_path`.

    Returns:
        The parsed file.

    Raises:
        ProfileFileError: When the file cannot be read or is not valid.
    """
    target = path or profiles_path()
    try:
        text = target.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ProfileFile(path=target, profiles={}, default=None)
    except OSError as exc:
        raise ProfileFileError(f"{target}: cannot read the profiles file ({exc}).") from exc
    try:
        document = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ProfileFileError(f"{target}: not valid TOML ({exc}).", path=target) from exc
    _refuse_secret_keys(document, "the top level", target)
    unknown = sorted(str(key) for key in document if key not in ("default", "profiles"))
    if unknown:
        raise ProfileFileError(
            f"{target}: unknown top-level key(s) {', '.join(unknown)}; "
            "expected 'default' and [profiles.<name>] tables.",
            path=target,
        )
    tables = document.get("profiles", {})
    if not isinstance(tables, Mapping):
        raise ProfileFileError(f"{target}: 'profiles' must be a table.", path=target)
    profiles = {name: _parse_profile(name, table, target) for name, table in tables.items()}
    default = document.get("default")
    if default is not None and not isinstance(default, str):
        raise ProfileFileError(f"{target}: 'default' must be a profile name.", path=target)
    return ProfileFile(path=target, profiles=profiles, default=default or None)


def get_profile(name: str, path: Path | None = None) -> Profile:
    """Return one profile by name.

    Args:
        name: The profile name.
        path: The profiles file; defaults to :func:`profiles_path`.

    Returns:
        The profile.

    Raises:
        ProfileNotFoundError: When the file does not define it.
        ProfileFileError: When the file is not valid.
    """
    validate_profile_name(name)
    loaded = load_profiles(path)
    profile = loaded.profiles.get(name)
    if profile is None:
        raise ProfileNotFoundError(name, path=loaded.path)
    return profile


def active_profile_name(
    explicit: str | None = None,
    *,
    environ: Mapping[str, str] | None = None,
    path: Path | None = None,
) -> str | None:
    """Return the profile the CLI selects: the explicit one, ``SASVI_PROFILE``, or the default.

    The SDK never calls this on its own. ``SVIClient.from_env`` uses a profile
    only when it is named; pass ``profile=active_profile_name()`` to select one
    the way the ``sasvi`` command does.

    Args:
        explicit: A name given on the command line or in code.
        environ: The environment to read ``SASVI_PROFILE`` from; defaults to
            ``os.environ``.
        path: The profiles file; defaults to :func:`profiles_path`.

    Returns:
        The profile name, or ``None`` when none is selected.

    Raises:
        ProfileFileError: When the default has to be read from a file that is not valid.
    """
    if explicit:
        return explicit
    env = os.environ if environ is None else environ
    from_env = (env.get("SASVI_PROFILE") or "").strip()
    if from_env:
        return from_env
    target = path or profiles_path(env)
    if not target.exists():
        return None
    return load_profiles(target).default


def _toml_string(value: str) -> str:
    # A JSON string with ASCII escapes is a valid TOML basic string: TOML accepts
    # \" \\ \b \f \n \r \t and \uXXXX, which is everything json.dumps emits.
    return json.dumps(value, ensure_ascii=True)


def _toml_value(value: bool | str) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return _toml_string(value)


def render_profiles(profiles: Mapping[str, Profile], default: str | None) -> str:
    """Render profiles as the TOML text :func:`save_profiles` writes.

    Args:
        profiles: The profiles, by name.
        default: The default profile name, or ``None``.

    Returns:
        The file content.
    """
    lines = ["# sasvi connection profiles. No secrets here: see `sasvi profile --help`.", ""]
    if default is not None:
        lines += [f"default = {_toml_string(default)}", ""]
    for name in sorted(profiles):
        profile = profiles[name]
        lines.append(f"[profiles.{_toml_string(name)}]")
        for key in PROFILE_KEYS:
            value = getattr(profile, key)
            if value is not None:
                lines.append(f"{key} = {_toml_value(value)}")
        lines.append("")
    return "\n".join(lines)


def save_profiles(
    profiles: Mapping[str, Profile], *, default: str | None, path: Path | None = None
) -> Path:
    """Write the whole profiles file, ``0600`` in a ``0700`` directory.

    Args:
        profiles: Every profile to keep, by name.
        default: The default profile name, or ``None``.
        path: The file; defaults to :func:`profiles_path`.

    Returns:
        The file that was written.

    Raises:
        ProfileFileError: When the path is a symbolic link, or the default names
            no profile.
        OSError: When the file cannot be written.
    """
    target = path or profiles_path()
    if default is not None and default not in profiles:
        raise ProfileFileError(f"The default profile {default!r} is not defined.", path=target)
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not target.parent.is_symlink():
        try:
            os.chmod(target.parent, 0o700)
        except OSError as exc:
            logger.debug("Best-effort chmod 0700 on %s failed: %s", target.parent, exc)
    try:
        write_private_text(target, render_profiles(profiles, default))
    except SymlinkRefused as exc:
        raise ProfileFileError(
            f"{target} is a symbolic link; refusing to write the profiles file through it.",
            path=target,
        ) from exc
    return target


def set_profile(profile: Profile, *, path: Path | None = None) -> Path:
    """Add a profile, or replace the one with its name.

    The profile is validated as :func:`load_profiles` would read it back.

    Args:
        profile: The profile to store.
        path: The profiles file; defaults to :func:`profiles_path`.

    Returns:
        The file that was written.

    Raises:
        ProfileFileError: When the existing file is not valid, the profile
            would not read back, or the path is a symbolic link.
        SVIConfigurationError: When the profile name is not valid.
    """
    validate_profile_name(profile.name)
    loaded = load_profiles(path)
    table = {key: value for key, value in profile.to_dict().items() if key != "name"}
    checked = _parse_profile(profile.name, table, loaded.path)
    profiles = dict(loaded.profiles)
    profiles[profile.name] = checked
    return save_profiles(profiles, default=loaded.default, path=loaded.path)


def delete_profile(name: str, *, path: Path | None = None) -> bool:
    """Remove a profile. A default that named it is cleared.

    Args:
        name: The profile name.
        path: The profiles file; defaults to :func:`profiles_path`.

    Returns:
        ``True`` when a profile was removed, ``False`` when there was none.

    Raises:
        ProfileFileError: When the file is not valid or the path is a symbolic link.
    """
    validate_profile_name(name)
    loaded = load_profiles(path)
    if name not in loaded.profiles:
        return False
    profiles = {key: value for key, value in loaded.profiles.items() if key != name}
    default = None if loaded.default == name else loaded.default
    save_profiles(profiles, default=default, path=loaded.path)
    return True


def set_default_profile(name: str | None, *, path: Path | None = None) -> Path:
    """Make a profile the default, or clear the default with ``None``.

    Args:
        name: The profile name, or ``None``.
        path: The profiles file; defaults to :func:`profiles_path`.

    Returns:
        The file that was written.

    Raises:
        ProfileNotFoundError: When the file does not define the profile.
        ProfileFileError: When the file is not valid or the path is a symbolic link.
    """
    loaded = load_profiles(path)
    if name is not None:
        validate_profile_name(name)
        if name not in loaded.profiles:
            raise ProfileNotFoundError(name, path=loaded.path)
    return save_profiles(loaded.profiles, default=name, path=loaded.path)


__all__ = [
    "AUTH_MODES",
    "PROFILE_KEYS",
    "AuthMode",
    "Profile",
    "ProfileFile",
    "ProfileFileError",
    "ProfileNotFoundError",
    "active_profile_name",
    "delete_profile",
    "get_profile",
    "load_profiles",
    "profiles_path",
    "render_profiles",
    "save_profiles",
    "set_default_profile",
    "set_profile",
    "validate_profile_name",
]

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Shared fixtures for CLI tests.

Every test runs with:
- A clean ``SASVI_*`` environment slate so the host shell can't leak credentials in.
- The token cache redirected to a tmp path so tests never touch the real
  ``~/.config/sasvi/token.json``.
- A fresh :class:`typer.testing.CliRunner`.

The ``cli_transport`` fixture drives a command through the real SDK: it makes
``sasvi.cli.client.build_client`` build a real ``SVIClient`` whose HTTPX clients
sit on ``httpx2.MockTransport``, and records every request.
"""

from __future__ import annotations

import json as _json
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any

import httpx2
import pytest

if TYPE_CHECKING:
    from typer.testing import CliRunner

_SASVI_ENV_VARS = (
    "SASVI_BASE_URL",
    "SASVI_ACCESS_TOKEN",
    "SASVI_USERNAME",
    "SASVI_PASSWORD",
    "SASVI_CLIENT_ID",
    "SASVI_CLIENT_SECRET",
    "SASVI_TOKEN_URL",
    "SASVI_SCOPES",
    "SASVI_TIMEOUT",
    "SASVI_VERIFY_SSL",
    "SASVI_LOG_LEVEL",
    "SASVI_LOG_HTTP",
    "SASVI_LOG_HTTP_LEVEL",
    "SASVI_LOG_HTTP_RESPONSE_BODY",
    "SASVI_LOG_HTTP_BODY_LIMIT",
    "SASVI_PROFILE",
    "SASVI_TOKEN_FILE",
    "SASVI_LOGIN_CLIENT_SECRET",
)


@pytest.fixture(autouse=True)
def _clean_sasvi_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    for name in _SASVI_ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    # Force a wide terminal so Rich tables don't truncate column content in
    # assertions that look for cell values in result.output.
    monkeypatch.setenv("COLUMNS", "200")
    yield
    # `maybe_inject_cached_token` writes SASVI_* variables, which monkeypatch
    # does not see. Drop them so they cannot leak into the next test.
    import os

    for name in _SASVI_ENV_VARS:
        if name not in ("SASVI_BASE_URL", "SASVI_ACCESS_TOKEN"):
            os.environ.pop(name, None)


@pytest.fixture(autouse=True)
def _reset_sasvi_logger() -> Iterator[None]:
    """Undo what ``--verbose`` does to the process-wide ``sasvi`` logger."""
    import logging

    logger = logging.getLogger("sasvi")
    handlers, level = list(logger.handlers), logger.level
    yield
    logger.handlers[:] = handlers
    logger.setLevel(level)


@pytest.fixture(autouse=True)
def _redirect_token_store(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[Path]:
    token_path = tmp_path / "token.json"
    from sasvi import _token_store
    from sasvi.cli import token_store

    # The CLI module re-exports the SDK's; both names must point at the tmp file.
    monkeypatch.setattr(_token_store, "default_token_path", lambda: token_path)
    monkeypatch.setattr(token_store, "default_token_path", lambda: token_path)
    yield token_path


@pytest.fixture(autouse=True)
def _redirect_profiles_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Path]:
    """Keep every test away from the real ``~/.config/sasvi/profiles.toml``."""
    path = tmp_path / "profiles.toml"
    monkeypatch.setenv("SASVI_PROFILES_FILE", str(path))
    yield path


@pytest.fixture(autouse=True)
def _no_cwd_dotenv(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    monkeypatch.chdir(tmp_path)
    yield


#: Every command whose ``--json`` document a test validated in this session.
VALIDATED_COMMANDS: set[str] = set()


@pytest.fixture(autouse=True)
def _validate_json_envelopes(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Validate every ``--json`` document a command writes against its shipped model.

    Each CLI test that runs a command in JSON mode therefore also checks the
    command's output contract (``sasvi.cli.schemas``) with a pydantic
    ``TypeAdapter``. A command with no registered schema fails here.
    """
    import contextlib
    import io
    import sys

    from sasvi.cli import output
    from sasvi.cli.schemas import ERROR_COMMAND
    from sasvi.cli.schemas.models import envelope_adapter

    real_emit = output.emit_json
    real_error = output.render_error

    def _emit(payload: Any, ctx: Any = None) -> None:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            real_emit(payload, ctx)
        text = buffer.getvalue()
        if ctx is not None:
            # A direct call without a context (a unit test of the encoder) names
            # no command; every command passes its context.
            command = getattr(ctx, "command", None) or "unknown"
            envelope_adapter(command).validate_json(text)
            VALIDATED_COMMANDS.add(command)
        sys.stdout.write(text)

    def _error(message: str, hint: str | None, ctx: Any, **kwargs: Any) -> None:
        if not getattr(ctx, "is_json", False):
            real_error(message, hint, ctx, **kwargs)
            return
        buffer = io.StringIO()
        with contextlib.redirect_stderr(buffer):
            real_error(message, hint, ctx, **kwargs)
        text = buffer.getvalue()
        envelope_adapter(ERROR_COMMAND).validate_json(text)
        VALIDATED_COMMANDS.add(ERROR_COMMAND)
        sys.stderr.write(text)

    monkeypatch.setattr(output, "emit_json", _emit)
    monkeypatch.setattr(output, "render_error", _error)
    from sasvi.cli import errors as cli_errors

    monkeypatch.setattr(cli_errors, "render_error", _error)
    yield


def cli_json(text: str) -> Any:
    """Return the ``data`` of a ``--json`` document, checking its envelope."""
    document = _json.loads(text)
    assert set(document) == {"schema", "data"}, document
    assert str(document["schema"]).startswith("sasvi."), document
    return document["data"]


def cli_error(text: str) -> dict[str, Any]:
    """Return the ``error`` member of a ``--json`` error document on stderr."""
    document = _json.loads(text)
    assert document["schema"] == "sasvi.error/1", document
    return document["error"]  # type: ignore[no-any-return]


@pytest.fixture
def cli_runner() -> CliRunner:
    from typer.testing import CliRunner

    return CliRunner()


@pytest.fixture
def sasvi_app() -> object:
    from sasvi.cli.app import app

    return app


@pytest.fixture
def configured_env(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """Set a minimal valid env so ``SVIClient.from_env()`` is constructable."""

    values = {
        "SASVI_BASE_URL": "https://viya.example.com",
        "SASVI_ACCESS_TOKEN": "test-token-aaaaaaaaaaaaaaaaaaaaaaa",
        "SASVI_VERIFY_SSL": "false",
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    return values


CLI_TRANSPORT_BASE_URL = "https://viya.example.test"
CLI_TRANSPORT_TOKEN = "cli-transport-token-0123456789abcdef"

_Handler = Callable[[httpx2.Request], httpx2.Response]


class CliTransport:
    """Route table and request recorder behind the ``cli_transport`` fixture.

    Routes match on the HTTP method and the END of the request path, first
    registered first. A request that matches no route gets a 404 with a
    SAS-style error body, so a command that calls an unexpected endpoint fails
    loudly instead of reading an empty success.
    """

    def __init__(self) -> None:
        self.requests: list[httpx2.Request] = []
        self.handler: _Handler | None = None
        self._routes: list[tuple[str, str, _Handler]] = []

    def route(
        self,
        method: str,
        path_suffix: str,
        *,
        status: int = 200,
        json: Any = None,
        headers: dict[str, str] | None = None,
        handler: _Handler | None = None,
    ) -> None:
        """Answer ``method`` requests whose path ends with ``path_suffix``."""

        def _respond(_request: httpx2.Request) -> httpx2.Response:
            if json is None:
                return httpx2.Response(status, headers=headers)
            return httpx2.Response(status, json=json, headers=headers)

        self._routes.append((method.upper(), path_suffix, handler or _respond))

    def fail_all(self, status: int, message: str = "mock failure") -> None:
        """Answer every request with a SAS-style error body and ``status``."""
        self.handler = lambda _request: httpx2.Response(status, json=error_body(status, message))

    @property
    def calls(self) -> list[tuple[str, str]]:
        """Return ``(method, path)`` for every recorded request."""
        return [(request.method, request.url.path) for request in self.requests]

    def json_bodies(self) -> list[Any]:
        """Return the decoded JSON body of every request that carried one."""
        return [_json.loads(request.content) for request in self.requests if request.content]

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        if self.handler is not None:
            return self.handler(request)
        for method, suffix, respond in self._routes:
            if request.method == method and request.url.path.endswith(suffix):
                return respond(request)
        return httpx2.Response(404, json=error_body(404, f"no mock route for {request.url.path}"))


def error_body(status: int, message: str = "mock failure") -> dict[str, Any]:
    """Return the SAS error envelope a Viya service sends with ``status``."""
    return {"httpStatusCode": status, "errorCode": 0, "message": message, "details": []}


@pytest.fixture
def cli_transport(monkeypatch: pytest.MonkeyPatch) -> CliTransport:
    """Run CLI commands through a real ``SVIClient`` over ``httpx2.MockTransport``.

    ``build_client`` keeps its own bootstrap (``.env``, token cache,
    ``from_env``); only the HTTPX transport is swapped, and the environment
    carries a static token and a base URL that resolves nowhere.
    """
    from sasvi.cli import client as cli_client

    recorder = CliTransport()
    monkeypatch.setenv("SASVI_BASE_URL", CLI_TRANSPORT_BASE_URL)
    monkeypatch.setenv("SASVI_ACCESS_TOKEN", CLI_TRANSPORT_TOKEN)
    real_build_client = cli_client.build_client

    def _build_client(**kwargs: Any) -> Any:
        kwargs.setdefault("sync_httpx_args", {"transport": httpx2.MockTransport(recorder)})
        kwargs.setdefault("async_httpx_args", {"transport": httpx2.MockTransport(recorder)})
        return real_build_client(**kwargs)

    monkeypatch.setattr(cli_client, "build_client", _build_client)
    return recorder

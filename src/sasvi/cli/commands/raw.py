# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`sasvi raw` commands for direct HTTP calls to custom or unmodeled Viya endpoints."""

from __future__ import annotations

import json

import typer
from rich.text import Text

from sasvi.errors import AuthConfigurationError, InvalidBaseURLError
from sasvi.redaction import redact_headers, redact_text

from .. import client as client_mod
from ..context import CLIContext, cli_context
from ..errors import CLIAbort, http_status_abort, install_error_boundary
from ..output import render_dict, stdout

app = typer.Typer(no_args_is_help=True, help="Make raw authenticated HTTP calls.")

_TARGET_HINT = (
    "Pass a path relative to SASVI_BASE_URL, such as /svi-datahub/admin/lists, or an http(s) URL "
    "on that host without a user name or password in it. To call another host, point "
    "SASVI_BASE_URL at it."
)


def _parse_kv_list(items: list[str], *, label: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for item in items:
        if "=" not in item:
            raise CLIAbort(
                f"{label} entries must use the form key=value (got {item!r})",
                exit_code=2,
            )
        key, _, value = item.partition("=")
        result[key.strip()] = value
    return result


def _load_data(data: str | None) -> object | None:
    if data is None:
        return None
    if data.startswith("@"):
        try:
            with open(data[1:], encoding="utf-8") as fh:
                raw_body = fh.read()
        except OSError as exc:
            raise CLIAbort(f"could not read --data file: {exc}", exit_code=2) from exc
    else:
        raw_body = data
    stripped = raw_body.lstrip()
    if stripped.startswith(("{", "[")):
        try:
            parsed: object = json.loads(raw_body)
        except json.JSONDecodeError:
            return raw_body
        return parsed
    return raw_body


@app.command("request")
def request_cmd(
    ctx: typer.Context,
    path: str = typer.Argument(..., help="Absolute URL or path relative to SASVI_BASE_URL."),
    method: str = typer.Option("GET", "-X", "--method", help="HTTP method."),
    data: str | None = typer.Option(
        None,
        "-d",
        "--data",
        help="Request body. Prefix @ for a file path. JSON content is auto-parsed.",
    ),
    header: list[str] = typer.Option(
        [], "-H", "--header", help="Extra request headers (key=value), repeatable."
    ),
    query: list[str] = typer.Option(
        # No "-q" short flag — it means --quiet globally, so reusing
        # it here for --query was a confusing collision.
        [],
        "--query",
        help="Query parameters (key=value), repeatable.",
    ),
    show_headers: bool = typer.Option(
        False, "-i", "--include", help="Include response headers in the output."
    ),
    unsafe_show_secrets: bool = typer.Option(
        False,
        "--unsafe-show-secrets",
        help=(
            "Print response headers and error bodies without redacting credentials. "
            "The output can then hold a token or a session cookie."
        ),
    ),
) -> None:
    """Issue an authenticated HTTP request (curl-style)."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_request_impl, lambda: cli_ctx)(
        cli_ctx,
        path=path,
        method=method,
        data=data,
        headers=header,
        queries=query,
        show_headers=show_headers,
        unsafe_show_secrets=unsafe_show_secrets,
    )


def _request_impl(
    ctx: CLIContext,
    *,
    path: str,
    method: str,
    data: str | None,
    headers: list[str],
    queries: list[str],
    show_headers: bool,
    unsafe_show_secrets: bool = False,
) -> None:
    parsed_headers = _parse_kv_list(headers, label="--header")
    parsed_queries = _parse_kv_list(queries, label="--query")
    body = _load_data(data)
    method_upper = method.upper()
    json_body = body if isinstance(body, dict | list) else None
    text_body = body if isinstance(body, str) else None

    with client_mod.build_client(ctx=ctx) as client:
        try:
            response = client.custom.request(
                method_upper,
                path,
                headers=parsed_headers or None,
                params=parsed_queries or None,
                json=json_body,
                content=text_body,
            )
        # The SDK refuses a URL with embedded credentials, a scheme
        # other than http(s), and any origin but SASVI_BASE_URL. The first two
        # exited as internal or generic errors, and the third told the user to
        # run `sasvi auth login`, which cannot make the URL acceptable.
        except InvalidBaseURLError as exc:
            raise CLIAbort(str(exc), exit_code=2, hint=_TARGET_HINT) from exc
        except AuthConfigurationError as exc:
            if "origin" not in str(exc):
                raise
            raise CLIAbort(
                f"sasvi raw only sends your credential to the SASVI_BASE_URL origin. {exc}",
                exit_code=2,
                hint=_TARGET_HINT,
            ) from exc
    # The SDK does not follow redirects, and a 3xx was printed as a
    # success with an empty body (`{"status_code": 302, "body": ""}` under
    # --json), so a script that grepped the body saw nothing and no error.
    if 300 <= response.status_code < 400:
        location = response.headers.get("location")
        raise CLIAbort(
            f"{method_upper} {path} -> HTTP {response.status_code}"
            + (f" (redirect to {location})" if location else "")
            + "; redirects are not followed.",
            exit_code=1,
            status=response.status_code,
            hint="Request the Location target directly if it is on the SASVI_BASE_URL origin.",
        )
    # Error bodies and `-i` headers were printed as received, including an
    # echoed bearer token or a Set-Cookie, into terminals, CI logs and pastes.
    # They get the SDK's log redaction unless the user asks for the raw bytes.
    content_type = response.headers.get("content-type", "")
    if response.status_code >= 400:
        max_chars = 4000
        snippet = response.text
        if not unsafe_show_secrets:
            snippet = redact_text(snippet, content_type=content_type or "text/plain")
        hint: str | None = None
        if len(snippet) > max_chars and not (ctx.verbose or ctx.debug):
            snippet = snippet[:max_chars] + "\n... (truncated; re-run with -v for the full body)"
            hint = "Pass --verbose or --debug to see the full response body."
        # Every HTTP failure exited 1 here, so a script could not
        # tell a 401 from a 404. The exit code follows the status.
        raise http_status_abort(
            f"{method_upper} {path} -> HTTP {response.status_code}: {snippet}",
            status=response.status_code,
            hint=hint,
        )

    response_headers = dict(response.headers)
    if not unsafe_show_secrets:
        response_headers = redact_headers(response_headers)
    if "json" in content_type:
        try:
            payload = response.json()
        except ValueError:
            payload = response.text
    else:
        payload = response.text

    if show_headers:
        render_dict(
            {
                "method": method_upper,
                "path": path,
                "status_code": response.status_code,
                "headers": response_headers,
                "body": payload,
            },
            ctx,
            title=f"{method_upper} {path}",
        )
        return

    if isinstance(payload, dict):
        render_dict(payload, ctx, title=path)
    elif isinstance(payload, list):
        render_dict({"items": payload}, ctx, title=path)
    else:
        if ctx.is_json:
            render_dict({"status_code": response.status_code, "body": payload}, ctx)
        elif ctx.is_quiet:
            print(payload)
        else:
            # The body was printed as Rich markup, so `ok [draft]` lost
            # its tag and `hello [/red] world` exited 70 in human and --quiet
            # mode. --quiet gets the bytes through print; human mode gets a
            # Text, which Rich shows as it is.
            stdout().print(Text(str(payload)), soft_wrap=True)


@app.command("get")
def get_cmd(
    ctx: typer.Context,
    path: str = typer.Argument(..., help="Absolute URL or path relative to SASVI_BASE_URL."),
) -> None:
    """Issue an authenticated GET request and print the response body.

    Convenience alias for ``sasvi raw request -X GET PATH``.
    """
    cli_ctx = cli_context(ctx)
    install_error_boundary(_request_impl, lambda: cli_ctx)(
        cli_ctx,
        path=path,
        method="GET",
        data=None,
        headers=[],
        queries=[],
        show_headers=False,
    )

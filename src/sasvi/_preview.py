# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Request preview infrastructure for handwritten SDK methods.

Every handwritten method that wraps a generated openapi-python-client
endpoint can expose a "preview", a :class:`RequestPreview` capturing the
exact wire request the SDK would fire (method, URL, query string,
headers, body) plus a copy-paste curl renderer.

This module is **domain-agnostic by design**. Adding a preview method to
any handwritten method anywhere in the SDK is a 5-line wrapper around
:func:`build_preview`:

    from sasvi._preview import build_preview
    from sasvi._generated.<service>.api.<group> import <op_module>

    def my_method_preview(self, **kwargs) -> RequestPreview:
        return build_preview(
            op_module=<op_module>,
            client=self.<service>_api._client,
            body=self._build_body(**kwargs),
            **op_query_kwargs,
        )

The factory works for any generated endpoint because every generated
endpoint file exposes a stable ``_get_kwargs(client=..., body=..., **kw)``
function. That's the canonical "what would httpx2 send?" contract from
the openapi-python-client generator.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol
from urllib.parse import urlencode

from ._typing import JsonObject
from .errors import SVIError

__all__ = ["OpModule", "RequestPreview", "build_preview"]


# ---------------------------------------------------------------------------
# OpModule protocol
# ---------------------------------------------------------------------------


class OpModule(Protocol):
    """Structural contract of a generated openapi-python-client endpoint module.

    Every endpoint module produced by the openapi-python-client generator
    exposes a module-level ``_get_kwargs(...)`` function that returns the
    httpx2 request kwargs (``method``, ``url``, ``params``, ``headers``,
    ``json``) the endpoint would fire, plus the module ``__name__`` used
    for diagnostics. :func:`build_preview` uses nothing else the module
    exposes, and nothing domain-specific, so any generated endpoint module
    satisfies this protocol.

    This is the typed seam that lets preview builders accept a generated
    op-module without importing generated internals directly; obtain the
    concrete module through the ``sasvi.api`` accessor
    (:func:`sasvi.api.op_module`) rather than reaching into
    ``sasvi._generated``.

    Attributes:
        __name__: Fully-qualified module name, used only for error text.
        _get_kwargs: Returns the httpx2 request kwargs the endpoint would
            send for the given call arguments.
    """

    __name__: str
    _get_kwargs: Callable[..., dict[str, Any]]


# ---------------------------------------------------------------------------
# RequestPreview
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RequestPreview:
    """The exact wire request a handwritten method would fire.

    Captures everything needed to reproduce the call outside the SDK: method,
    full URL (with query string), headers and body, plus the typed request
    model for in-Python inspection. Render to a copy-paste curl command via
    :meth:`to_curl`.

    Attributes:
        method: Uppercase HTTP method (e.g. ``"POST"``).
        base_url: Service base URL the SDK is configured against.
        path: Endpoint path relative to ``base_url`` (e.g. ``"/searches"``).
        query_params: Query-string parameters (already URL-decoded).
        headers: HTTP headers including SAS-specific media types. Excludes
            ``Authorization``, which is added at curl-render time.
        body_dict: JSON body as a plain Python dict, or ``None`` when the
            request has no body or its body is not a JSON object. Use
            ``body_json`` for any JSON body.
        body_model: The typed generated request model (e.g.
            :class:`SearchRequest`) for in-Python inspection. ``None`` for
            bodyless requests.
        body_json: The JSON body in any shape (object, array, scalar), or
            ``None`` when the body is absent or not JSON.
        body_content: The raw bytes of a body that is not JSON, or ``None``.
    """

    method: str
    base_url: str
    path: str
    query_params: dict[str, Any] = field(default_factory=dict)
    headers: dict[str, str] = field(default_factory=dict)
    body_dict: dict[str, Any] | None = None
    body_model: Any = None
    body_json: Any = None
    body_content: bytes | None = None

    def __post_init__(self) -> None:
        """Keep every view of the request consistent with the URL it renders."""
        # body_dict is the original, dict-only field. A preview built
        # with only it still renders its body.
        if self.body_json is None and self.body_dict is not None:
            object.__setattr__(self, "body_json", self.body_dict)
        # ``url`` prefixed the slash and dropped ``None`` parameters,
        # while ``to_dict()`` reported the path and query verbatim, so a JSON
        # snapshot listed parameters the request would not carry.
        if not self.path.startswith("/"):
            object.__setattr__(self, "path", f"/{self.path}")
        object.__setattr__(self, "query_params", _drop_absent(self.query_params))

    # -- Derived properties -------------------------------------------------

    @property
    def url(self) -> str:
        """Full URL: ``base_url`` + ``path`` + URL-encoded query string."""
        root = self.base_url.rstrip("/")
        suffix = self.path if self.path.startswith("/") else f"/{self.path}"
        url = f"{root}{suffix}"
        if not self.query_params:
            return url
        return f"{url}?{urlencode(_stringify_query(self.query_params), doseq=True)}"

    # -- Renderers ----------------------------------------------------------

    def to_curl(
        self,
        *,
        include_auth: bool = False,
        token: str | None = None,
        multiline: bool = True,
    ) -> str:
        """Render the request as a runnable curl command.

        Args:
            include_auth: When ``True``, the ``Authorization`` header is
                included in the curl output. When ``False`` (default) the
                output uses ``Bearer $SASVI_ACCESS_TOKEN`` as a placeholder
                so users can export the variable in their shell instead of
                pasting tokens into logs / chats / tickets.
            token: An explicit bearer token literal. When supplied, the
                ``Authorization`` header is included with this exact value
                and ``include_auth`` is ignored.
            multiline: When ``True`` (default) the curl command is split
                across multiple lines for readability; ``False`` produces a
                single-line form.

        Returns:
            A runnable curl command string. JSON bodies are emitted via a
            heredoc to avoid shell-quoting pitfalls.

        Raises:
            SVIError: When ``include_auth`` is ``True`` and no ``token`` is
                given; the preview has no access to the auth provider.
        """
        return _render_curl(
            self,
            include_auth=include_auth,
            token=token,
            multiline=multiline,
        )

    def to_httpx(
        self,
        *,
        async_: bool = False,
        token: str | None = None,
        env_var: str = "SASVI_ACCESS_TOKEN",
        include_imports: bool = True,
    ) -> str:
        """Render the request as runnable Python httpx2 code.

        Args:
            async_: When ``True``, emit an ``async def`` wrapper using
                ``httpx2.AsyncClient``. When ``False`` (default), emit a
                sync ``httpx2.<method>(...)`` call.
            token: An explicit bearer token literal. When supplied, the
                ``Authorization`` header substitutes this exact value
                (Python-escaped). When omitted, the output reads the
                bearer from ``os.environ[env_var]`` so secrets never
                land in the snippet.
            env_var: Name of the environment variable that holds the
                bearer. Defaults to ``"SASVI_ACCESS_TOKEN"``, the same
                placeholder :meth:`to_curl` uses.
            include_imports: When ``True`` (default) emit the ``import``
                statements and ``response.raise_for_status()`` /
                ``response.json()`` boilerplate so the snippet is
                paste-and-run. ``False`` returns only the inline
                ``httpx2.<method>(...)`` call for use inside an existing
                script.

        Returns:
            A runnable Python httpx2 snippet string. The renderer writes the
            JSON body and the header dicts as Python literals, so no shell
            quoting is involved.
        """
        return _render_httpx(
            self,
            async_=async_,
            token=token,
            env_var=env_var,
            include_imports=include_imports,
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the request preview."""
        return {
            "method": self.method,
            "url": self.url,
            "base_url": self.base_url,
            "path": self.path,
            "query_params": dict(self.query_params),
            "headers": dict(self.headers),
            "body": self.body_json if self.body_json is not None else _content_text(self),
        }

    def __repr__(self) -> str:
        """Return a one-line summary of the previewed request."""
        size = _body_size(self)
        body_part = f", body={size}B" if size else ""
        return f"RequestPreview({self.method} {self.path}{body_part})"


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------


def build_preview(
    *,
    op_module: OpModule,
    client: Any,
    **op_kwargs: Any,
) -> RequestPreview:
    """Build a :class:`RequestPreview` from any generated endpoint module.

    Calls ``op_module._get_kwargs(**op_kwargs)``, which every
    openapi-python-client endpoint file exposes, and packages the result into
    a :class:`RequestPreview`.

    Args:
        op_module: A generated endpoint module satisfying
            :class:`OpModule` (e.g. the module returned by
            ``sasvi.api.op_module("search")``).
        client: The generated ``Client`` / ``AuthenticatedClient`` the
            handwritten method is configured against. Used to resolve the
            service base URL.
        **op_kwargs: Forwarded to ``op_module._get_kwargs(...)``. Should
            mirror what the live executor passes (body + query kwargs).

    Returns:
        A :class:`RequestPreview` describing the request that would fire.

    Raises:
        SVIError: When ``op_module`` exposes no ``_get_kwargs``, or the
            client's base URL cannot be resolved.
    """
    get_kwargs = getattr(op_module, "_get_kwargs", None)
    if get_kwargs is None:
        name = getattr(op_module, "__name__", type(op_module).__name__)
        raise SVIError(
            f"Module {name!r} does not expose _get_kwargs; "
            "RequestPreview requires an openapi-python-client endpoint module."
        )
    kwargs = get_kwargs(**op_kwargs)

    base_url = _resolve_base_url(client)
    method = str(kwargs.get("method", "GET")).upper()
    path = str(kwargs.get("url", ""))
    raw_params = kwargs.get("params") or {}
    headers = kwargs.get("headers") or {}
    body_json = kwargs.get("json")
    content = kwargs.get("content")

    # A JSON array body (a JSON Patch document) was reported as no body.
    return RequestPreview(
        method=method,
        base_url=base_url,
        path=path,
        query_params=dict(raw_params),
        headers=dict(headers),
        body_dict=dict(body_json) if isinstance(body_json, dict) else None,
        body_model=op_kwargs.get("body"),
        body_json=body_json,
        body_content=bytes(content) if isinstance(content, bytes | bytearray) else None,
    )


# ---------------------------------------------------------------------------
# Internals
# ---------------------------------------------------------------------------


def _resolve_base_url(client: Any) -> str:
    """Return the configured base URL for a generated ``Client``.

    The openapi-python-client ``Client`` / ``AuthenticatedClient``
    dataclasses store the value at ``_base_url`` with an explicit
    ``alias="base_url"``; try both so we survive a generator rename.
    """
    for attr in ("_base_url", "base_url"):
        value = getattr(client, attr, None)
        if isinstance(value, str) and value:
            return value
    raise SVIError(
        "Cannot resolve base URL from the generated client; expected a "
        "'_base_url' or 'base_url' string attribute."
    )


def _query_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _drop_absent(params: Mapping[str, Any]) -> dict[str, Any]:
    """Return ``params`` without the ``None`` values the URL would not carry."""
    out: dict[str, Any] = {}
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, list | tuple):
            out[key] = [item for item in value if item is not None]
        else:
            out[key] = value
    return out


def _stringify_query(params: dict[str, Any]) -> dict[str, str | list[str]]:
    """Best-effort serialize query params for ``urlencode(..., doseq=True)``.

    Booleans → ``"true"`` / ``"false"``; ``None`` values are dropped; a list
    or tuple becomes a repeated parameter; everything else uses ``str()``.
    """
    # A list was rendered as one value, "[1, 2]", not as a=1&a=2.
    out: dict[str, str | list[str]] = {}
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, list | tuple):
            out[key] = [_query_value(item) for item in value if item is not None]
        else:
            out[key] = _query_value(value)
    return out


def _content_text(preview: RequestPreview) -> str | None:
    if preview.body_content is None:
        return None
    return preview.body_content.decode("utf-8", errors="replace")


def _body_size(preview: RequestPreview) -> int:
    import json

    if preview.body_json is not None:
        return len(json.dumps(preview.body_json))
    return len(preview.body_content or b"")


def _maybe_resolve_auth_header(*, include_auth: bool, token: str | None) -> str | None:
    """Return the literal ``Authorization`` header value, or ``None``.

    Args:
        include_auth: When ``True`` and ``token`` is not supplied, the
            caller asked for a live token, but this module is sync-only
            and domain-agnostic. It does not reach into the auth provider;
            that is the caller's job. So it honors an explicit ``token=``
            and otherwise raises with a hint.
        token: An explicit bearer literal supplied by the caller.
    """
    if token is not None:
        return f"Bearer {token}"
    if include_auth:
        raise SVIError(
            "include_auth=True requires materializing the bearer token, "
            "but RequestPreview does not have access to the auth provider. "
            "Pass token=<bearer> explicitly, or leave include_auth=False to "
            "emit a Bearer $SASVI_ACCESS_TOKEN placeholder."
        )
    return None


def _render_curl(
    preview: RequestPreview,
    *,
    include_auth: bool,
    token: str | None,
    multiline: bool,
) -> str:
    """Render a curl command from a :class:`RequestPreview`."""
    import json
    import shlex

    auth_value = _maybe_resolve_auth_header(include_auth=include_auth, token=token)
    placeholder_auth = auth_value is None
    effective_auth = auth_value or "Bearer $SASVI_ACCESS_TOKEN"

    # The placeholder auth carries a shell variable
    # ($SASVI_ACCESS_TOKEN) that must stay unquoted-for-expansion. shlex.quote
    # single-quotes it, so the shell would send the literal string
    # "$SASVI_ACCESS_TOKEN" and every request would 401. Render the placeholder
    # header with double quotes (the value is a known-safe constant) so the
    # variable expands; a materialized real token is still shlex-quoted.
    if placeholder_auth:
        auth_line = f'-H "Authorization: {effective_auth}"'
    else:
        auth_line = f"-H {shlex.quote(f'Authorization: {effective_auth}')}"

    # Deterministic header order: explicit Authorization first, then
    # alphabetical for everything else (so test assertions are stable).
    header_lines = [auth_line]
    header_lines.extend(
        f"-H {shlex.quote(f'{name}: {value}')}" for name, value in sorted(preview.headers.items())
    )

    if not multiline:
        # Single-line form.
        bits = [
            "curl",
            "-X",
            preview.method,
            shlex.quote(preview.url),
            *header_lines,
        ]
        body_text = _curl_body(preview, json)
        if body_text is not None:
            bits.extend(["--data-raw", shlex.quote(body_text)])
        return " ".join(bits)

    # Multi-line form: `curl -X POST <url>` on line one; one flag per line.
    head = f"curl -X {preview.method} {shlex.quote(preview.url)}"
    lines = [head, *(f"  {line}" for line in header_lines)]
    body_text = _curl_body(preview, json)
    if body_text is not None:
        # Heredoc-quoted body — no shell escaping needed inside it.
        marker = "JSON" if preview.body_json is not None else "BODY"
        lines.append("  --data @-" if marker == "JSON" else "  --data-binary @-")
        return " \\\n".join(lines) + f" <<'{marker}'\n{body_text}\n{marker}"
    return " \\\n".join(lines)


def _curl_body(preview: RequestPreview, json: Any) -> str | None:
    if preview.body_json is not None:
        return str(json.dumps(preview.body_json, indent=2))
    return _content_text(preview)


def _render_httpx(
    preview: RequestPreview,
    *,
    async_: bool,
    token: str | None,
    env_var: str,
    include_imports: bool,
) -> str:
    """Render a :class:`RequestPreview` as runnable Python httpx2 code.

    Sync default form:

        import os
        import httpx2

        response = httpx2.post(
            "https://...",
            params={...},     # omitted if empty
            headers={...},
            json={...},       # omitted if no body
        )
        response.raise_for_status()
        data = response.json()

    Async form (``async_=True``) wraps the call in an ``async def`` plus
    ``async with httpx2.AsyncClient() as client:`` and uses ``await
    client.post(...)``.
    """
    import json

    verb = preview.method.lower()
    needs_os_import = token is None  # only the env-var path imports os

    # Build the Authorization header expression.
    if token is not None:
        # json.dumps produces a Python-safe double-quoted string literal,
        # handling quotes, backslashes, control chars correctly.
        auth_repr = json.dumps(f"Bearer {token}")
    else:
        # Single-quote the env-var key inside the double-quoted f-string so
        # the rendered snippet stays valid on Python < 3.12 (pre-PEP 701).
        env_var_lit = "'" + env_var.replace("'", "\\'") + "'"
        auth_repr = f'f"Bearer {{os.environ[{env_var_lit}]}}"'

    # Compose the headers dict, with Authorization first for readability,
    # then alphabetical (matches the curl renderer's ordering).
    header_pairs: list[tuple[str, str]] = [("Authorization", auth_repr)]
    for name in sorted(preview.headers):
        header_pairs.append((name, json.dumps(preview.headers[name])))

    indent = "    "
    inner_indent = indent if not async_ else indent * 3

    # Build the kwargs block.
    kwarg_lines: list[str] = []
    if preview.query_params:
        params_repr = _format_python_dict(dict(preview.query_params), inner_indent)
        kwarg_lines.append(f"{inner_indent}params={params_repr},")
    headers_repr = _format_python_dict_from_pairs(header_pairs, inner_indent)
    kwarg_lines.append(f"{inner_indent}headers={headers_repr},")
    if preview.body_json is not None:
        body_repr = _python_literal(preview.body_json, inner_indent)
        kwarg_lines.append(f"{inner_indent}json={body_repr},")
    elif preview.body_content is not None:
        kwarg_lines.append(f"{inner_indent}content={preview.body_content!r},")

    url_lit = json.dumps(preview.url)
    imports: list[str] = []
    if include_imports:
        if needs_os_import:
            imports.append("import os")
        imports.append("import httpx2")

    if async_:
        body = [
            "async def fetch():",
            f"{indent}async with httpx2.AsyncClient() as client:",
            f"{indent * 2}response = await client.{verb}(",
            f"{indent * 3}{url_lit},",
            *kwarg_lines,
            f"{indent * 2})",
        ]
        if include_imports:
            body.extend([
                f"{indent * 2}response.raise_for_status()",
                f"{indent * 2}return response.json()",
            ])
        snippet = "\n".join(body)
    else:
        body = [
            f"response = httpx2.{verb}(",
            f"{indent}{url_lit},",
            *kwarg_lines,
            ")",
        ]
        if include_imports:
            body.extend([
                "response.raise_for_status()",
                "data = response.json()",
            ])
        snippet = "\n".join(body)

    if include_imports and imports:
        return "\n".join(imports) + "\n\n" + snippet
    return snippet


def _format_python_dict(d: dict[str, Any], indent: str) -> str:
    """Format a dict as a multi-line Python literal at the given indent."""
    return _python_literal(d, indent)


def _python_literal(value: Any, indent: str) -> str:
    """Format a JSON value as a multi-line Python literal at the given indent.

    Strings and keys are written the way JSON writes them, which is also valid
    Python, and ``true``/``false``/``null`` become ``True``/``False``/``None``.

    Args:
        value: A JSON-compatible value.
        indent: Indent of the line the literal starts on.

    Returns:
        The literal; continuation lines are indented under ``indent``.
    """
    import json

    # Values were written with json.dumps, so a boolean or null came out
    # as true/false/null, which compiles and then raises NameError when run.
    inner = indent + "    "
    if isinstance(value, Mapping):
        if not value:
            return "{}"
        items = [
            f"{inner}{json.dumps(str(key))}: {_python_literal(item, inner)},"
            for key, item in value.items()
        ]
        return "{\n" + "\n".join(items) + f"\n{indent}}}"
    if isinstance(value, list | tuple):
        if not value:
            return "[]"
        items = [f"{inner}{_python_literal(item, inner)}," for item in value]
        return "[\n" + "\n".join(items) + f"\n{indent}]"
    if value is None:
        return "None"
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, int | float):
        return repr(value)
    return json.dumps(value if isinstance(value, str) else str(value))


def _format_python_dict_from_pairs(pairs: list[tuple[str, str]], indent: str) -> str:
    """Format a header/auth dict where the *values* are already Python expressions."""
    import json

    if not pairs:
        return "{}"
    inner = indent + "    "
    lines = ["{"]
    for key, value_expr in pairs:
        lines.append(f"{inner}{json.dumps(key)}: {value_expr},")
    lines.append(f"{indent}}}")
    return "\n".join(lines)

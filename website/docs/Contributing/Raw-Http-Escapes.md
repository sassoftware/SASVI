# Raw HTTP escape sites

Every place the handwritten layer sends a request outside the generated
bindings, why it does, and what would let it stop. Maintained under F-241;
`tests/test_raw_http_inventory.py` fails if a new site appears without an entry.

**All of them reuse the hardened transport.** Each goes through
`generated_client.get_httpx_client()` or `.get_async_httpx_client()`, which
return the `RetryingClient` / `RetryingAsyncClient` built by
`build_generated_client`: bearer auth, `verify_ssl`, the configured timeout,
the retry policy, the F-93 request deadline, the F-147 response budget and
`sasvi._logging` redaction. None of them opens its own client. A new escape site
that does is the finding.

Since F-281 the same test parses every handwritten module with `ast` and fails
on a module that builds or subclasses `httpx2.Client` / `httpx2.AsyncClient`
(aliased imports included), calls `httpx2.get()` and its siblings on the bare
module, or imports `requests`, `urllib.request`, `urllib3`, `aiohttp` or
`http.client`. One module is exempt, with the reason recorded in the test's
`_ALLOWED`: `_runtime.py`, which builds the hardened clients. Since F-304 the
`sasvi doctor` TLS probe is no longer exempt. It sends its unauthenticated HEAD
through `CustomEndpointClient`, built from the configuration `build_client`
resolves, with `max_retries=0`.

| Site | Why it escapes | Removal condition |
| --- | --- | --- |
| `auth.py` | SASLogon token grants are a different service with its own body encoding; the error body can echo `client_secret`, `password` or a fresh token, so only the status is surfaced (F-157) | None. This is auth bootstrap, not a modelled operation |
| `_streaming.py` | Reads the hardened client's `max_response_bytes`, so a generated stream is counted against the same cap a buffered body is. It sends nothing | A public response-cap accessor on the raw facade |
| `_document_runtime_attachments.py` | Reads the Data Hub client's `base_url` so `document_file_location` can return a content path that carries the service prefix. It sends nothing. The ETag HEAD and both DELETE routes no longer escape: they use the generated `headersForFileAssociation`, `deleteFile` and `deleteDocumentAttachments`, with the `If-Match` the generator declares (F-575) | A public base-URL accessor on the raw facade |
| `admin/_transport.py` | `wait_for_import` polls the job URL the import returns in `Location`; a server-given URL matches no spec operation, so the poll is origin-checked and sent by hand. Export and import no longer escape: they use the generated `export_all` (`.stream()` for `to_path=`, F-572) and `import_all_from_zip` under `_call_timeout` (F-573) | Upstream spec models the import job status as an operation |
| `documents/insights.py` | Reads the client's `base_url` so rendered Markdown can carry absolute links. It sends nothing | A public base-URL accessor on the raw facade |

## What is left, and what moved

The table has five rows, and none of them sends a request a spec operation could
carry: two read a base URL or the response cap and send nothing, the token grants
belong to a different service, and the import job poll follows a URL the server
returns.

Everything else moved onto generated operations, and the reasons it once stayed
raw are gone:

- **A per-call timeout:** `_runtime._call_timeout` (F-520) sets one for every
  generated call in its block, streams included (F-572).
- **A missing request header:** the generator declares the `If-Match` a spec
  omits (F-307, F-554, F-575) and adds the `Accept` header a call sends
  (`add_default_accept_header`, P-55 to P-61, P-65 to P-68).
- **A request media type the service rejects:** patched or normalized to the one
  it accepts (F-576, F-577).
- **A reply the binding cannot model:** an undocumented status, a union, a bare
  list or a single object. `_generated_reply.generated_reply` hands back the
  status, body and headers whatever the parser did, so the handwritten layer keeps
  its own status sets and errors (F-571, F-578, F-579).
- **A streamed body:** the custom endpoint template adds `stream()` (F-572).

The spec defects behind those moves are tracked in
[Upstream spec issues](./Upstream-Spec-Issues.md).

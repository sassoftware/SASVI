# Authentication model

All auth providers implement the same token-provider shape: synchronous and asynchronous token
access for the HTTP clients that `SVIClient` creates.

## Provider flows

```mermaid
sequenceDiagram
    autonumber
    participant App as Your code
    participant P as TokenProvider
    participant L as SAS Logon
    participant V as Viya service

    Note over App,V: AuthorizationCodeTokenProvider (PKCE)
    App->>P: get_token()
    P->>L: GET /oauth/authorize?code_challenge=...
    L-->>App: redirect to browser
    App-->>L: user signs in, returns code
    P->>L: POST /oauth/token (code + verifier)
    L-->>P: access_token + refresh_token
    P-->>App: access_token
    App->>V: Authorization: Bearer ...
    V-->>App: response

    Note over App,V: ClientCredentialsTokenProvider
    App->>P: get_token()
    P->>L: POST /oauth/token (client credentials)
    L-->>P: access_token
    P-->>App: access_token
    App->>V: Authorization: Bearer ...

    Note over App,V: StaticTokenProvider
    App->>P: get_token()
    P-->>App: cached token (no I/O)
    App->>V: Authorization: Bearer ...

    Note over App,V: Token expired mid-flight
    App->>V: Authorization: Bearer stale
    V-->>App: 401 Unauthorized
    Note right of P: BearerTokenAuth calls<br/>provider.invalidate()
    App->>P: get_token()
    P->>L: refresh
    L-->>P: new access_token
    P-->>App: new access_token
    App->>V: Authorization: Bearer new
    V-->>App: response
```

The SDK retries a 401 once, but only when the auth provider exposes `invalidate()`.
It calls `invalidate()`, re-fetches the token, and replays the request. You don't
manage token freshness in application code. `StaticTokenProvider` has no
`invalidate()`, so the SDK does not retry a 401 against a static token.

## Resolution strategy

When you pass `auth=` explicitly, `SVIClient` uses that provider.

When you call `SVIClient.from_env()`, the SDK resolves auth in this order:

1. static access token
2. client credentials
3. username and password

Why the order matters:

- the most explicit credential wins
- automation-friendly flows are preferred over interactive ones
- the same environment block can support scripts, notebooks, and smoke tests

## Provider lifecycles

- `StaticTokenProvider` returns the same token every time
- `ClientCredentialsTokenProvider` exchanges client credentials for a token and refreshes in memory
- `UsernamePasswordTokenProvider` uses the password grant and refresh token when available
- `AuthorizationCodeTokenProvider` runs the PKCE browser flow and then refreshes in memory

## Base URL binding

OAuth-capable providers can inherit `base_url`, TLS verification, and HTTPX options from the
client configuration. That keeps the SAS Logon calls aligned with the service clients.

## Practical guidance

- use static tokens when another system owns authentication
- use client credentials for service-to-service workloads
- use username/password only in controlled development environments
- use authorization code with PKCE for interactive user sessions

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Contains all the data models used in inputs/outputs"""

# This file is rewritten by tools/generate_sdk (write_lazy_models_init). A model
# is imported the first time it is named, not when the package is.

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .client import Client
    from .client_collection import ClientCollection
    from .client_in import ClientIn
    from .client_secret_in import ClientSecretIn
    from .error_response import ErrorResponse
    from .grant_authorization_code_body import GrantAuthorizationCodeBody
    from .grant_authorization_code_response_200 import GrantAuthorizationCodeResponse200
    from .grant_client_credentials_body import GrantClientCredentialsBody
    from .grant_client_credentials_response_200 import GrantClientCredentialsResponse200
    from .grant_password_body import GrantPasswordBody
    from .grant_password_response_200 import GrantPasswordResponse200
    from .link import Link
    from .links import Links

_LAZY: dict[str, str] = {
    "Client": "client",
    "ClientCollection": "client_collection",
    "ClientIn": "client_in",
    "ClientSecretIn": "client_secret_in",
    "ErrorResponse": "error_response",
    "GrantAuthorizationCodeBody": "grant_authorization_code_body",
    "GrantAuthorizationCodeResponse200": "grant_authorization_code_response_200",
    "GrantClientCredentialsBody": "grant_client_credentials_body",
    "GrantClientCredentialsResponse200": "grant_client_credentials_response_200",
    "GrantPasswordBody": "grant_password_body",
    "GrantPasswordResponse200": "grant_password_response_200",
    "Link": "link",
    "Links": "links",
}

__all__ = (
    "Client",
    "ClientCollection",
    "ClientIn",
    "ClientSecretIn",
    "ErrorResponse",
    "GrantAuthorizationCodeBody",
    "GrantAuthorizationCodeResponse200",
    "GrantClientCredentialsBody",
    "GrantClientCredentialsResponse200",
    "GrantPasswordBody",
    "GrantPasswordResponse200",
    "Link",
    "Links",
)


def __getattr__(name: str) -> Any:
    try:
        submodule = _LAZY[name]
    except KeyError:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from None
    value = getattr(importlib.import_module(f".{submodule}", __name__), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted({*globals(), *__all__})

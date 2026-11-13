# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The admin error scope, below ``sasvi.admin`` and ``sasvi.documents``."""
# ``admin_scoped`` lived in ``sasvi.admin._base``. The relationship-type reader uses it and
# the documents layer uses that reader, so the documents layer imported ``sasvi.admin`` inside a
# function to stay out of an import cycle. The proxy needs only ``sasvi.errors``, so it sits here
# and ``sasvi.admin._base`` re-exports it.

from __future__ import annotations

import functools
import inspect
from typing import Any, TypeVar, cast

from ._errors_build import error_family as _error_family

__all__ = ["FacadeT", "_AdminScopedAPI", "admin_scoped"]

# The admin proxy is transparent, so `admin_scoped` returns what it was given.
FacadeT = TypeVar("FacadeT")


class _AdminScopedAPI:
    """Raw-facade proxy that scopes error translation to the admin family.

    Admin managers reach datahub, alerts, sand and workflows, so an
    undocumented status from any of them must still raise ``Admin*`` errors.
    The family follows the manager, not whichever raw service the request
    happens to hit, so it is bound here rather than at each call site.

    Args:
        api: Raw facade the admin service calls through.
    """

    __slots__ = ("_admin_api",)

    def __init__(self, api: Any) -> None:
        """Wrap ``api`` so every call runs inside the admin error family."""
        self._admin_api = api

    def __repr__(self) -> str:
        """Return a representation naming the wrapped facade."""
        return f"_AdminScopedAPI({self._admin_api!r})"

    def __getattr__(self, name: str) -> Any:
        target = getattr(self._admin_api, name)
        if not callable(target):
            return target
        if inspect.iscoroutinefunction(target):

            @functools.wraps(target)
            async def call_async(*args: Any, **kwargs: Any) -> Any:
                with _error_family("admin"):
                    return await target(*args, **kwargs)

            return call_async

        @functools.wraps(target)
        def call(*args: Any, **kwargs: Any) -> Any:
            with _error_family("admin"):
                return target(*args, **kwargs)

        return call


def admin_scoped(api: FacadeT) -> FacadeT:
    """Return ``api`` wrapped so its failures raise admin-family errors.

    The proxy forwards every attribute, so it stands in for the facade it wraps;
    the annotation says so rather than erasing the caller's type to ``Any``.

    Args:
        api: Raw facade, or an already-wrapped one.

    Returns:
        The scoped proxy; an already-scoped facade is returned unchanged.
    """
    # A raw facade reported an admin failure as a document-family error.
    if isinstance(api, _AdminScopedAPI) or api is None:
        return api
    return cast(FacadeT, _AdminScopedAPI(api))

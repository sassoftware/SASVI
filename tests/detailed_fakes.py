# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Give a monkeypatched facade the ``*_detailed`` reads the admin layer now uses.

The alert-plane ``get`` and ``update`` read through ``get_<x>_detailed``
to keep the ``ETag``. Older tests patch ``get_<x>`` on a real facade instance,
so the detailed twin would fall through to the transport. ``mirror_detailed``
wraps every patched ``get_<x>`` into a response-shaped ``get_<x>_detailed``.
"""

from __future__ import annotations

import inspect
from types import SimpleNamespace
from typing import Any


def _response(parsed: Any, etag: str | None) -> SimpleNamespace:
    headers = {"ETag": etag} if etag is not None else {}
    return SimpleNamespace(parsed=parsed, headers=headers, status_code=200)


def mirror_detailed(api: Any, *, etag: str | None = None, absent: tuple[str, ...] = ()) -> None:
    """Add ``get_<x>_detailed`` and its async twin for each patched ``get_<x>``.

    Args:
        api: Facade instance whose ``get_*`` attributes a test replaced.
        etag: ``ETag`` header the detailed responses carry, or ``None`` for none.
        absent: Unpatched ``get_<x>`` names that also need a detailed twin. It
            answers an empty 200, so an ``update`` under test goes out unguarded.
    """
    for name in absent:
        setattr(api, name, lambda **kwargs: None)
    patched = {
        name: target
        for name, target in vars(api).items()
        if name.startswith("get_") and "_detailed" not in name and callable(target)
    }
    for name, target in patched.items():
        if name.endswith("_async") or inspect.iscoroutinefunction(target):
            continue

        def detailed(_target: Any = target, **kwargs: Any) -> SimpleNamespace:
            return _response(_target(**kwargs), etag)

        async def detailed_async(_name: str = name, _target: Any = target, **kwargs: Any) -> Any:
            async_target = patched.get(f"{_name}_async")
            parsed = await async_target(**kwargs) if async_target else _target(**kwargs)
            return _response(parsed, etag)

        setattr(api, f"{name}_detailed", detailed)
        setattr(api, f"{name}_detailed_async", detailed_async)

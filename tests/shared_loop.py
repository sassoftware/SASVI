# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""One event loop for tests that make several async calls on one client.

An async client is bound to the first event loop it is used on, so a
test that calls ``asyncio.run()`` twice on one client now gets
``EventLoopChangedError`` on the second call. ``run`` drives every coroutine on
the same loop instead.

Because the loop is shared, a task one call leaves pending would run
inside the next ``run()`` of any later test. ``run`` cancels such tasks and
fails the test that leaked them.
"""

from __future__ import annotations

import asyncio
import atexit
from collections.abc import Coroutine
from typing import Any, TypeVar

T = TypeVar("T")

_loop: asyncio.AbstractEventLoop | None = None


class LeakedTaskError(AssertionError):
    """A coroutine returned while a task it scheduled was still pending."""


def run(coroutine: Coroutine[Any, Any, T]) -> T:
    """Run ``coroutine`` to completion on the loop shared by the test session.

    Args:
        coroutine: The coroutine to run.

    Returns:
        Whatever the coroutine returns.

    Raises:
        LeakedTaskError: The coroutine finished with a task still pending on the
            shared loop. The task is cancelled and drained first, so it cannot
            resume inside a later call.
    """
    global _loop
    if _loop is None or _loop.is_closed():
        _loop = asyncio.new_event_loop()
        atexit.register(_loop.close)
    try:
        return _loop.run_until_complete(coroutine)
    finally:
        _drain_leaked_tasks(_loop)


def _drain_leaked_tasks(loop: asyncio.AbstractEventLoop) -> None:
    # A task left pending here belongs to the test that just ran, but it
    # would execute during the next ``run()``, so a fire-and-forget request on a
    # fake surfaced as a failure in an unrelated test. Cancel it before it gets
    # a step, then blame the leaking test. The loop's own housekeeping is not a
    # leak: an async generator dropped mid-iteration (httpx2's ``aiter_bytes()``
    # when the SDK raises on a chunk) is finalised by a queued ``aclose()`` task,
    # which is run to completion and not reported.
    leaked: list[asyncio.Task[Any]] = []
    housekeeping: list[asyncio.Task[Any]] = []

    def classify() -> None:
        for task in asyncio.all_tasks(loop):
            if task.done() or task in leaked or task in housekeeping:
                continue
            if _is_generator_finaliser(task):
                housekeeping.append(task)
            else:
                task.cancel()
                leaked.append(task)

    classify()
    # One tick, so a finaliser the loop queued while the coroutine was
    # finishing becomes a task and is drained now rather than in a later call.
    loop.run_until_complete(asyncio.sleep(0))
    classify()
    if leaked or housekeeping:
        loop.run_until_complete(asyncio.gather(*leaked, *housekeeping, return_exceptions=True))
    if leaked:
        names = sorted(task.get_name() + " " + repr(task.get_coro()) for task in leaked)
        raise LeakedTaskError(
            "The coroutine returned with a task still pending on the shared loop; "
            "await or cancel it before returning: " + ", ".join(names)
        )


def _is_generator_finaliser(task: asyncio.Task[Any]) -> bool:
    return type(task.get_coro()).__name__ in {"async_generator_athrow", "async_generator_asend"}

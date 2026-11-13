# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A task leaked by one ``shared_loop.run`` call never runs inside a later one."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

import pytest

from tests import shared_loop


def test_a_leaked_task_fails_the_leaking_call_and_never_runs_later() -> None:
    log: list[str] = []

    async def first() -> str:
        async def background() -> None:
            await asyncio.sleep(0)
            log.append("background ran during a later run() call")

        asyncio.ensure_future(background())
        return "first done"

    async def second() -> str:
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        return "second done"

    with pytest.raises(shared_loop.LeakedTaskError, match="background"):
        shared_loop.run(first())
    assert shared_loop.run(second()) == "second done"
    assert log == []
    assert shared_loop._loop is not None
    assert not asyncio.all_tasks(shared_loop._loop)


def test_a_call_that_awaits_its_tasks_passes() -> None:
    async def tidy() -> str:
        task = asyncio.ensure_future(asyncio.sleep(0))
        await task
        return "done"

    assert shared_loop.run(tidy()) == "done"


def test_an_abandoned_async_generator_is_finalised_without_blame() -> None:
    """The loop closes a dropped async generator with a queued task; that is housekeeping."""

    async def chunks() -> AsyncIterator[int]:
        yield 1
        yield 2

    async def abandon() -> int:
        async for item in chunks():
            return item
        return 0

    assert shared_loop.run(abandon()) == 1
    assert shared_loop._loop is not None
    assert not asyncio.all_tasks(shared_loop._loop)

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The TLS-cause walk exists once.

`sasvi.errors.is_tls_failure` and `sasvi._runtime._has_tls_cause`
each walked the exception chain with their own cycle guard and depth cap, so a
fix to one guard could miss the other. The transport now asks the public helper.
"""

from __future__ import annotations

import ast
import inspect
import ssl

import pytest

from sasvi import _runtime, errors

WALKERS = [errors.is_tls_failure, _runtime._has_tls_cause]


def _chain(length: int, root: BaseException) -> BaseException:
    current = root
    for index in range(length):
        outer = RuntimeError(f"wrapper {index}")
        outer.__context__ = current
        current = outer
    return current


@pytest.mark.parametrize("walker", WALKERS, ids=lambda walker: walker.__name__)
def test_the_walk_follows_cause_and_context_and_stops(walker) -> None:  # type: ignore[no-untyped-def]
    assert walker(_chain(3, ssl.SSLError("handshake")))
    caused = RuntimeError("outer")
    caused.__cause__ = ssl.SSLError("verify")
    assert walker(caused)
    assert not walker(_chain(3, OSError("refused")))
    # Link 49 is inside the 50-link cap and link 50 is outside it.
    assert walker(_chain(49, ssl.SSLError("deep")))
    assert not walker(_chain(50, ssl.SSLError("too deep")))

    first, second = RuntimeError("a"), RuntimeError("b")
    first.__context__, second.__context__ = second, first
    assert not walker(first)


def test_the_transport_has_no_chain_walk_of_its_own() -> None:
    tree = ast.parse(inspect.getsource(_runtime))
    walked = [
        node.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute) and node.attr in {"__cause__", "__context__"}
    ]
    assert walked == []
    assert not hasattr(_runtime, "_TLS_CAUSE_CHAIN_DEPTH_CAP")

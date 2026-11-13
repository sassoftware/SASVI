# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Async naming consistency (API-1).

The SDK unifies every async coroutine on the ``_async`` suffix. The historical
``a``-prefix twins (``acount``, ``asummary``, ``aget_token``, ``aclose`` …) were
renamed to ``count_async``, ``summary_async``, ``get_token_async``,
``close_async`` and friends so users learn a single rule.

These tests introspect the public classes and assert the rename actually landed:
no renamed old name survives as an attribute, and every renamed method exists
under its new ``_async`` name. Both facts are derived from a single ``RENAMES``
table so the test stays honest as the surface evolves.
"""

from __future__ import annotations

import inspect

import pytest

from sasvi import SVIClient
from sasvi.auth import (
    AuthorizationCodeTokenProvider,
    ClientCredentialsTokenProvider,
    StaticTokenProvider,
    TokenProvider,
    UsernamePasswordTokenProvider,
)
from sasvi.custom import CustomEndpointClient
from sasvi.search._pattern import (
    PatternNodeScope,
    SearchPattern,
)
from sasvi.search._search import Search
from sasvi.search.results import PathResults, SearchResults

# class -> {old a-prefix name: new _async name} that were renamed on it.
RENAMES: dict[type, dict[str, str]] = {
    SVIClient: {
        "averify_connection": "verify_connection_async",
        "aclose": "close_async",
    },
    CustomEndpointClient: {
        "arequest": "request_async",
        "aget": "get_async",
        "apost": "post_async",
        "aput": "put_async",
        "apatch": "patch_async",
        "adelete": "delete_async",
        "aclose": "close_async",
    },
    Search: {
        "asummary": "summary_async",
        "atable": "table_async",
        "aiter": "iter_async",
        "aexecute": "execute_async",
        "acount": "count_async",
        "afacets": "facets_async",
        "aaround_graph": "around_graph_async",
        "aexpand_graph": "expand_graph_async",
        "apaths_from": "paths_from_async",
        "aconnect_to": "connect_to_async",
        "aexplain_match": "explain_match_async",
    },
    SearchPattern: {
        "afind_paths": "find_paths_async",
        "acount": "count_async",
    },
    PatternNodeScope: {
        "afind_paths": "find_paths_async",
        "acount": "count_async",
    },
    SearchResults: {
        "anext_page": "next_page_async",
        "aiter_all": "iter_all_async",
    },
    PathResults: {
        "anext_page": "next_page_async",
        "aiter_all": "iter_all_async",
    },
    TokenProvider: {"aget_token": "get_token_async"},
    StaticTokenProvider: {"aget_token": "get_token_async"},
    ClientCredentialsTokenProvider: {"aget_token": "get_token_async"},
    UsernamePasswordTokenProvider: {"aget_token": "get_token_async"},
    AuthorizationCodeTokenProvider: {"aget_token": "get_token_async"},
}

# Every distinct old name that was retired anywhere.
ALL_OLD_NAMES = {old for mapping in RENAMES.values() for old in mapping}

# Classes to sweep for surviving a-prefix twins: everyone that was renamed.
NEGATIVE_CHECK_CLASSES = [*RENAMES]


def _rename_params() -> list[tuple[type, str, str]]:
    return [(cls, old, new) for cls, mapping in RENAMES.items() for old, new in mapping.items()]


@pytest.mark.parametrize(
    "cls, old, new",
    _rename_params(),
    ids=[f"{cls.__name__}.{old}->{new}" for cls, old, new in _rename_params()],
)
def test_renamed_method_moved_to_async_suffix(cls: type, old: str, new: str) -> None:
    # The old a-prefix twin must be gone entirely.
    assert not hasattr(cls, old), f"{cls.__name__}.{old} should have been renamed to {new}"
    # The new _async coroutine must exist and be a coroutine function.
    member = getattr(cls, new, None)
    assert member is not None, f"{cls.__name__}.{new} is missing"
    unwrapped = inspect.unwrap(member)
    assert inspect.iscoroutinefunction(unwrapped) or inspect.isasyncgenfunction(unwrapped), (
        f"{cls.__name__}.{new} is not an async callable"
    )


@pytest.mark.parametrize("cls", NEGATIVE_CHECK_CLASSES, ids=lambda c: c.__name__)
def test_no_a_prefix_twin_survives(cls: type) -> None:
    """No public coroutine on these classes uses a retired a-prefix name."""
    leftover = [name for name in ALL_OLD_NAMES if hasattr(cls, name)]
    assert not leftover, f"{cls.__name__} still exposes retired a-prefix names: {leftover}"


def _async_sweep_classes() -> list[type]:
    """Public service/handle classes to sweep for the _async == coroutine rule."""
    from sasvi.admin._implementation import ConfigDomain
    from sasvi.alerts._alert import Alert
    from sasvi.alerts._services import AlertsService
    from sasvi.documents._children import ChildDocument
    from sasvi.documents._document import Document, DocumentCollection
    from sasvi.reference_lists.service import ReferenceListRecord, ReferenceListsService
    from sasvi.workflows.service import (
        WorkflowInstance,
        WorkflowsService,
        WorkflowTask,
    )

    return [
        SVIClient,
        CustomEndpointClient,
        Search,
        SearchResults,
        PathResults,
        DocumentCollection,
        Document,
        ChildDocument,
        AlertsService,
        Alert,
        WorkflowsService,
        WorkflowInstance,
        WorkflowTask,
        ReferenceListsService,
        ReferenceListRecord,
        ConfigDomain,
    ]


@pytest.mark.parametrize("cls", _async_sweep_classes(), ids=lambda c: c.__name__)
def test_every_async_suffixed_method_is_a_coroutine(cls: type) -> None:
    """Every public ``*_async`` attr must be a coroutine.

    Derived by sweeping the surface rather than a hand table, so a new sync
    method wrongly given the ``_async`` suffix (as ``import_package_async`` was)
    is caught. The suffix is reserved for Python coroutines/async-generators;
    server-side async *jobs* use a different name (e.g. ``import_package_job``).
    """
    offenders: list[str] = []
    for name in dir(cls):
        if not name.endswith("_async") or name.startswith("__"):
            continue
        member = inspect.getattr_static(cls, name, None)
        if not callable(member):
            continue
        unwrapped = inspect.unwrap(member)
        if not (inspect.iscoroutinefunction(unwrapped) or inspect.isasyncgenfunction(unwrapped)):
            offenders.append(name)
    assert not offenders, (
        f"{cls.__name__} has _async-suffixed methods that are not coroutines: {offenders}"
    )

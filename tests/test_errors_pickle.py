# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Every SDK error survives a pickle round trip.

A worker process (multiprocessing, a ProcessPoolExecutor, celery) hands its
exception back to the parent by pickling it. An error whose ``__init__`` needs
keyword-only arguments cannot be rebuilt from ``args`` alone, so the parent saw
``TypeError`` or ``BrokenProcessPool`` instead of the SDK failure, and the
structured fields the error exists to carry were lost.
"""

from __future__ import annotations

import inspect
import pickle

import pytest

import sasvi._preview_runtime as preview_runtime
from sasvi import errors
from sasvi._preview import RequestPreview
from sasvi.errors import IncompleteListingError, SVIError


def _error_classes() -> list[type[SVIError]]:
    found: dict[str, type[SVIError]] = {}
    for module in (errors, preview_runtime):
        for name, value in vars(module).items():
            if inspect.isclass(value) and issubclass(value, SVIError):
                found[f"{value.__module__}.{name}"] = value
    return [found[key] for key in sorted(found)]


def _build(cls: type[SVIError]) -> SVIError:
    if cls is IncompleteListingError:
        return IncompleteListingError(
            "listing stopped",
            reason="page_cap",
            label="queues",
            partial=[{"id": 1}, {"id": 2}],
            pages_fetched=3,
            next_start=200,
            server_total=512,
        )
    if cls is preview_runtime.PreviewIncompleteError:
        return preview_runtime.PreviewIncompleteError(
            "boom", captured=RequestPreview(method="GET", base_url="https://h", path="/x")
        )
    return cls("boom")


def test_the_sweep_sees_the_error_hierarchy() -> None:
    assert len(_error_classes()) >= 40


@pytest.mark.parametrize("cls", _error_classes(), ids=lambda cls: cls.__name__)
def test_error_round_trips_through_pickle(cls: type[SVIError]) -> None:
    original = _build(cls)

    restored = pickle.loads(pickle.dumps(original))

    assert type(restored) is cls
    assert restored.args == original.args
    assert vars(restored) == vars(original)


def test_incomplete_listing_keeps_what_it_collected() -> None:
    restored = pickle.loads(pickle.dumps(_build(IncompleteListingError)))

    assert restored.reason == "page_cap"
    assert restored.label == "queues"
    assert restored.partial == ({"id": 1}, {"id": 2})
    assert restored.next_start == 200
    assert restored.server_total == 512

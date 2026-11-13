# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""What typed admin dispatch promises a type checker.

The admin services used to reach the generated operations by string,
`self._call("update_queue", ...)`, and mypy saw nothing through it: a probe with
a wrong keyword, a missing required argument and a misspelled operation drew
zero complaints. They now annotate `_api: <Facade>API` and pass the bound
method to `_invoke`, whose `ParamSpec` carries the operation's own signature.
The queue, strategy and domain services moved first and the rest in a second
pass; the probes at the end cover one service on each facade that pass typed.

Nothing here runs: it is checked, not executed. `warn_unused_ignores` fails the
gate on any `type: ignore` below whose error stops being reported, which is
what happens if `_api` widens back to `Any` or `_invoke` loses its `ParamSpec`.
"""

from __future__ import annotations

from typing import assert_type

from sasvi._generated.alerts.types import UNSET
from sasvi.admin._base import _given
from sasvi.admin._catalog import SearchTypesService
from sasvi.admin._data_stores import DataStoresService
from sasvi.admin._dispositions import AlertDispositionsService
from sasvi.admin._domains import DomainsService
from sasvi.admin._indexing import IndexingService
from sasvi.admin._queues import QueuesService
from sasvi.admin._shapes import ShapesService
from sasvi.admin._strategies import StrategiesService
from sasvi.api import AlertsAPI, DatahubAPI, SandAPI


def check_the_three_services_name_their_facade(
    queues: QueuesService, strategies: StrategiesService, domains: DomainsService
) -> None:
    """`_api` is the alerts facade, not `Any`."""
    assert_type(queues._api, AlertsAPI)
    assert_type(strategies._api, AlertsAPI)
    assert_type(domains._api, AlertsAPI)


def check_a_correct_call_is_accepted(queues: QueuesService, limit: int | None) -> None:
    """The shapes the services use type-check."""
    queues._invoke(queues._api.get_queues, limit=_given(limit, UNSET))
    queues._invoke_or_none(queues._api.get_queue, queue_id="q")


async def check_a_correct_async_call_is_accepted(queues: QueuesService) -> None:
    """The async helpers take the generated `_async` twin."""
    await queues._invoke_async(queues._api.get_queues_async, limit=5)
    await queues._invoke_or_none_async(queues._api.get_queue_async, queue_id="q")


def check_a_wrong_keyword_is_a_type_error(queues: QueuesService) -> None:
    """`update_queue` takes no `if_none_match` (it takes `if_match`)."""
    queues._invoke(queues._api.update_queue, queue_id="q", if_none_match="x")  # type: ignore[call-arg]


def check_a_missing_required_argument_is_a_type_error(domains: DomainsService) -> None:
    """`get_domain` requires `domain_id`."""
    domains._invoke_or_none(domains._api.get_domain)  # type: ignore[call-arg]


def check_a_misspelled_operation_is_a_type_error(strategies: StrategiesService) -> None:
    """The facade has no `get_all_stratgies`."""
    strategies._invoke(strategies._api.get_all_stratgies)  # type: ignore[attr-defined]


def check_a_wrong_argument_type_is_a_type_error(queues: QueuesService) -> None:
    """`limit` is an `int`."""
    queues._invoke(queues._api.get_queues, limit="ten")  # type: ignore[arg-type]


async def check_the_async_helper_checks_keywords_too(queues: QueuesService) -> None:
    """A wrong keyword on the twin fails the same way."""
    await queues._invoke_async(queues._api.delete_queue_async, queue="q")  # type: ignore[call-arg]


async def check_the_async_helper_refuses_a_sync_operation(queues: QueuesService) -> None:
    """Passing the sync method to the async helper would await a non-awaitable."""
    await queues._invoke_async(queues._api.delete_queue, queue_id="q")  # type: ignore[arg-type]


def check_the_typed_services_name_their_facade(
    data_stores: DataStoresService,
    dispositions: AlertDispositionsService,
    search_types: SearchTypesService,
    indexing: IndexingService,
) -> None:
    """Each facade the second pass typed is the facade, not `Any`."""
    assert_type(data_stores._api, DatahubAPI)
    assert_type(dispositions._api, AlertsAPI)
    assert_type(search_types._api, SandAPI)
    assert_type(indexing._datahub._api, DatahubAPI)
    assert_type(indexing._sand._api, SandAPI)


def check_a_datahub_operation_typo_is_a_type_error(data_stores: DataStoresService) -> None:
    """The Data Hub facade has no `get_tabel_names`."""
    data_stores._invoke(data_stores._api.get_tabel_names, data_store_id=1)  # type: ignore[attr-defined]


def check_an_alerts_keyword_typo_is_a_type_error(dispositions: AlertDispositionsService) -> None:
    """`get_alert_disposition_request` takes `disposition_id`, not `disposition`."""
    dispositions._invoke(dispositions._api.get_alert_disposition_request, disposition="d")  # type: ignore[call-arg]


async def check_a_sand_async_twin_checks_keywords(search_types: SearchTypesService) -> None:
    """`get_index_name_async` requires `type_`."""
    await search_types._invoke_async(search_types._api.get_index_name_async)  # type: ignore[call-arg]


def check_an_indexing_holder_checks_its_facade(indexing: IndexingService) -> None:
    """The SAND holder has no Data Hub operation."""
    indexing._sand._invoke(indexing._sand._api.create_async_job, new="true")  # type: ignore[attr-defined]


def check_the_shape_helper_checks_the_detailed_twin(shapes: ShapesService) -> None:
    """`_detailed_call` carries the `*_detailed` operation's signature."""
    shapes._detailed_call(shapes._sand_api.get_shape_detailed, shape="s")  # type: ignore[call-arg]

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The test_capabilities fakes reject a keyword the generated facade lacks.

Every fake took ``**kwargs`` and ignored what it did not read, so a service
that renamed ``if_match``, dropped ``filter_`` or added a bogus parameter
stayed green. The fakes now check the keys against the ``sasvi.api`` facade
method they stand in for, and the collection fakes report a server ``count``
so ``list_all`` exercises its server-total branch.
"""

from __future__ import annotations

from typing import Any, cast

import pytest

from sasvi.workflows import WorkflowsService
from tests.test_capabilities import (
    FakeAlertDocumentsAPI,
    FakeAlertsAPI,
    FakeSandAPI,
    FakeWorkflowsAPI,
)


def test_a_bogus_keyword_is_a_type_error_naming_the_fake_and_the_key() -> None:
    api = FakeAlertsAPI()
    with pytest.raises(TypeError, match=r"FakeAlertsAPI.get_alert\(\).*totally_bogus_param"):
        api.get_alert(alert_id="alert-1", totally_bogus_param=1)
    with pytest.raises(TypeError, match=r"\['nonsense'\].*AlertsAPI.get_alerts\(\)"):
        api.get_alerts(filter_="eq(x,'y')", sort_by="asc", nonsense=True)
    assert api.calls == [], "a rejected call is not recorded"


def test_a_facade_keyword_passes_and_is_recorded() -> None:
    api = FakeAlertsAPI()
    alert = api.get_alert(alert_id="alert-1")
    assert alert.alert_id == "alert-1"
    assert api.calls == [("get_alert", {"alert_id": "alert-1"})]


def test_the_check_covers_the_workflow_sand_and_document_fakes() -> None:
    workflows = FakeWorkflowsAPI()
    with pytest.raises(TypeError, match="update_complete_workflow_task.*bogus"):
        workflows.update_complete_workflow_task(task_id="t", body=None, bogus=2)
    with pytest.raises(TypeError, match="suspend_workflow_processes_selected.*bogus"):
        workflows.suspend_workflow_processes_selected(body=None, bogus=2)
    with pytest.raises(TypeError, match=r"FakeSandAPI.search\(\).*\['timeout'\]"):
        FakeSandAPI().search(body=None, timeout=3)
    with pytest.raises(TypeError, match=r"patch_document\(\).*if_none_match"):
        FakeAlertDocumentsAPI().patch_document(
            entity_type_name="alerts", document_id="a", body=[], if_none_match="1"
        )


def test_an_unknown_operation_is_still_an_attribute_error() -> None:
    with pytest.raises(AttributeError):
        FakeAlertsAPI().get_alert_bogus_route(alert_id="alert-1")  # type: ignore[attr-defined]


def test_the_collection_fakes_report_a_server_count() -> None:
    assert FakeAlertsAPI().get_alerts(start=0, limit=3).additional_properties["count"] == 3
    api = FakeWorkflowsAPI()
    api.definitions = [api.definition] * 3
    assert api.get_workflows(start=0, limit=10).count == 3


def test_the_server_count_keeps_a_listing_walking_past_a_clamped_page() -> None:
    """The paginator reads the fake's count, so the server-total branch runs."""

    class ClampingWorkflowsAPI(FakeWorkflowsAPI):
        report_count = True

        def get_workflows(self, **kwargs: Any) -> Any:
            # A server that returns at most two rows per page whatever ``limit`` says.
            page = super().get_workflows(**{**kwargs, "limit": min(kwargs.get("limit", 2), 2)})
            if not self.report_count:
                page.count = None  # the stub keeps count on its class
            return page

    api = ClampingWorkflowsAPI()
    api.definitions = [api.definition] * 3
    service = WorkflowsService(workflows_api=cast(Any, api))

    definitions = service.definitions.list_all(batch_size=10)

    assert len(definitions) == 3
    starts = [kwargs["start"] for name, kwargs in api.calls if name == "get_workflows"]
    assert starts == [0, 2], "page two was fetched because the count said a row remained"

    # Control: the same server without a count ends the walk on the first short page.
    control = ClampingWorkflowsAPI()
    control.report_count = False
    control.definitions = [control.definition] * 3
    short = WorkflowsService(workflows_api=cast(Any, control)).definitions.list_all(batch_size=10)
    assert len(short) == 2

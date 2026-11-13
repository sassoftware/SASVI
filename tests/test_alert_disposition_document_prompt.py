# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A document-creating disposition reports ``document_fields`` as missing.

The request template the service returns lists the prompted document fields
with blank values. The check "the mapping is non-empty" was therefore true
before the caller passed anything, so ``DispositionPromptRequiredError.missing``
never named ``document_fields`` and the blank template was sent. The recipe
promises that ``exc.missing`` names every input the disposition still needs.
"""

from __future__ import annotations

from typing import Any, cast

import pytest

from sasvi.alerts import Alert, AlertsService
from sasvi.errors import DispositionPromptRequiredError
from tests.test_capabilities import FakeAlertDocumentsAPI, FakeAlertsAPI


def _alert() -> tuple[FakeAlertsAPI, Alert]:
    api = FakeAlertsAPI()
    service = AlertsService(
        alerts_api=cast(Any, api), datahub_api=cast(Any, FakeAlertDocumentsAPI())
    )
    alert = service.get(alert_id="alert-1")
    assert alert is not None
    return api, alert


def _posts(api: FakeAlertsAPI) -> int:
    return len([name for name, _ in api.calls if name == "create_perform_dispositions"])


def test_the_blank_template_does_not_satisfy_the_document_prompt() -> None:
    api, alert = _alert()

    with pytest.raises(DispositionPromptRequiredError) as caught:
        alert.disposition(disposition_id="disp-2")

    assert caught.value.missing == (
        "note",
        "reason_code",
        "document_fields",
        "scenario_fired_event_dispositions",
    )
    assert _posts(api) == 0


def test_the_callers_document_fields_satisfy_the_prompt() -> None:
    api, alert = _alert()

    with pytest.raises(DispositionPromptRequiredError) as caught:
        alert.disposition(
            disposition_id="disp-2",
            note="n",
            reason_code="r",
            document_fields={"investigation_name": "Case 1"},
        )

    assert caught.value.missing == ("scenario_fired_event_dispositions",)
    assert _posts(api) == 0


def test_an_explicit_body_carrying_document_fields_satisfies_the_prompt() -> None:
    api, alert = _alert()
    body = {
        "dispositionId": "disp-2",
        "promptForDocument": True,
        "documentFields": {"investigation_name": "Case 1"},
    }

    alert.disposition(disposition_id="disp-2", body=body)

    assert _posts(api) == 1


def test_an_explicit_body_without_document_fields_is_still_missing_them() -> None:
    api, alert = _alert()

    with pytest.raises(DispositionPromptRequiredError) as caught:
        alert.disposition(
            disposition_id="disp-2", body={"dispositionId": "disp-2", "promptForDocument": True}
        )

    assert "document_fields" in caught.value.missing
    assert _posts(api) == 0


def _prompting_for_sfe_reasons(api: FakeAlertsAPI) -> None:
    """Make every disposition request ask for a reason on each scenario event."""
    original = api.get_alert_disposition_request

    def _request(**kwargs: Any) -> Any:
        request = original(**kwargs)
        request.prompt_for_sfe_reason_flag = True
        return request

    api.get_alert_disposition_request = _request  # type: ignore[method-assign]


def test_a_scenario_event_without_a_reason_is_refused_before_anything_is_sent() -> None:
    """A domain that prompts for scenario-event reasons rejects an entry without one.

    The Alerts service creates the prompted document before it validates the
    reason, so the refused call used to leave an investigation behind.
    """
    from sasvi.alerts import AlertScenarioDispositionInput

    api, alert = _alert()
    _prompting_for_sfe_reasons(api)

    with pytest.raises(DispositionPromptRequiredError) as caught:
        alert.disposition(
            disposition_id="disp-2",
            note="n",
            reason_code="r",
            document_fields={"investigation_name": "Case 1"},
            scenario_fired_event_dispositions=[
                AlertScenarioDispositionInput(
                    scenario_fired_event="sfe-1", resolution_code="INDETERMINATE"
                )
            ],
        )

    assert caught.value.missing == ("scenario_fired_event_dispositions.reason_code",)
    assert "no reason_code for scenario fired events sfe-1" in str(caught.value)
    assert _posts(api) == 0


def test_a_scenario_event_reason_satisfies_the_prompt() -> None:
    from sasvi.alerts import AlertScenarioDispositionInput

    api, alert = _alert()
    _prompting_for_sfe_reasons(api)

    alert.disposition(
        disposition_id="disp-2",
        note="n",
        reason_code="r",
        document_fields={"investigation_name": "Case 1"},
        scenario_fired_event_dispositions=[
            AlertScenarioDispositionInput(
                scenario_fired_event="sfe-1", resolution_code="INDETERMINATE", reason_code="r"
            )
        ],
    )

    assert _posts(api) == 1


def test_the_scenario_event_reason_is_named_on_the_first_call() -> None:
    """With no scenario-event entries yet, the reason is named too, so one retry is enough."""
    api, alert = _alert()
    _prompting_for_sfe_reasons(api)

    with pytest.raises(DispositionPromptRequiredError) as caught:
        alert.disposition(
            disposition_id="disp-2",
            note="n",
            reason_code="r",
            document_fields={"investigation_name": "Case 1"},
        )

    assert caught.value.missing == (
        "scenario_fired_event_dispositions",
        "scenario_fired_event_dispositions.reason_code",
    )
    assert _posts(api) == 0

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""What `Document` promises a type checker, and what `Alert` must honor.

`Alert` inherits from `Document`, so every `isinstance(x, Document)` consumer in
the SDK accepts one. `Alert.raw` used to widen the inherited return type to
`AlertRep | EnrichedDocument` behind a `type: ignore[override]`, which made the
base annotation a lie: a function typed against `Document` could read
`document.raw.object_type_name`, type-check cleanly, and raise `AttributeError`
when handed an alert backed by an `AlertRep`.

Nothing here runs: it is checked, not executed. The `assert_type` calls fail the
gate if a return type changes shape, and `warn_unused_ignores` makes a stale
`type: ignore` fail too, so a silent regression to `Any` cannot hide here.
"""

from __future__ import annotations

from typing import assert_type

from sasvi._generated.alerts.models.alert_rep import AlertRep
from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi.alerts import Alert
from sasvi.documents import Document


def check_raw_is_the_same_model_for_both(document: Document, alert: Alert) -> None:
    """`raw` says `EnrichedDocument` on the base and on the subclass alike."""
    assert_type(document.raw, EnrichedDocument)
    assert_type(alert.raw, EnrichedDocument)


def read_document_raw(document: Document) -> str | None:
    """A consumer typed against the base class.

    Passing an `Alert` here is legal, because `Alert` is a `Document`. This
    body used to type-check and then raise at runtime for any alert
    carrying an `AlertRep`, because `raw` was not the model the annotation
    promised.

    Args:
        document: Any bound document, including an alert.

    Returns:
        The document's entity-type name, when the payload carries one.
    """
    object_type_name = document.raw.object_type_name
    return None if isinstance(object_type_name, str) else None


def check_the_base_consumer_accepts_an_alert(alert: Alert) -> None:
    """The substitution the inherited contract is supposed to guarantee."""
    assert_type(read_document_raw(alert), str | None)


def check_the_alert_payload_has_its_own_accessor(alert: Alert) -> None:
    """The Alerts-service payload is reachable, and optional by type."""
    assert_type(alert.alert_raw, AlertRep | None)


def check_the_alert_payload_is_not_promised_on_the_base(document: Document) -> None:
    """`alert_raw` is alert-only, and the type checker says so.

    `Document` declares no `__getattr__` a type checker can see, so an unknown
    attribute, a typo or a field name, is an error rather than `Any`. The
    ignore below must stay used: if a visible `__getattr__` comes back,
    `warn_unused_ignores` fails the gate.

    Args:
        document: Any bound document.
    """
    assert_type(document.raw, EnrichedDocument)
    document.alert_raw  # type: ignore[attr-defined]  # noqa: B018
    document.title  # type: ignore[attr-defined]  # noqa: B018

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""What `client.api.*` promises a type checker, asserted in the gate.

The 2,079 raw facade proxies had no annotations, and mypy skipped `sasvi.api`
entirely, so `client.api.workflows.get_workflows(limit="ten")` type-checked
cleanly and failed on the wire. The proxies now carry the generated operation's
own types, and this module holds mypy to them.

Nothing here runs: it is checked, not executed. The `assert_type` calls fail the
gate if a return type changes shape, and each `type: ignore` fails it if the
error it silences stops being reported, because `warn_unused_ignores` is on.
That second half is the important one — it is what makes a silent regression
back to `Any` a gate failure rather than a quiet loss of coverage.
"""

from __future__ import annotations

from typing import assert_type

from sasvi import SVIClient
from sasvi._generated.workflows.models.error_2 import Error2
from sasvi._generated.workflows.models.workflow_rep_resource_collection import (
    WorkflowRepResourceCollection,
)
from sasvi._generated.workflows.types import Response


def check_return_types(client: SVIClient) -> None:
    """The sync, async and detailed forms each say what they return."""
    assert_type(
        client.api.workflows.get_workflows(limit=5),
        Error2 | WorkflowRepResourceCollection | None,
    )
    assert_type(
        client.api.workflows.get_workflows_detailed(limit=5),
        Response[Error2 | WorkflowRepResourceCollection],
    )


async def check_async_return_types(client: SVIClient) -> None:
    """An `_async` proxy is awaitable and yields the same payload type."""
    assert_type(
        await client.api.workflows.get_workflows_async(limit=5),
        Error2 | WorkflowRepResourceCollection | None,
    )
    assert_type(
        await client.api.workflows.get_workflows_detailed_async(limit=5),
        Response[Error2 | WorkflowRepResourceCollection],
    )


def check_arguments_are_checked(client: SVIClient) -> None:
    """A wrong argument type and an unknown operation are both errors now."""
    client.api.workflows.get_workflows(limit="ten")  # type: ignore[arg-type]
    client.api.workflows.get_workflows(no_such_parameter=1)  # type: ignore[call-arg]
    client.api.workflows.no_such_operation()  # type: ignore[attr-defined]


def check_models_are_not_any(client: SVIClient) -> None:
    """A returned model is the generated class, not `Any`.

    `follow_imports = "skip"` on the generated package used to make every model
    `Any`, which would have made the assertions above pass while checking
    nothing.
    """
    page = client.api.workflows.get_workflows(limit=5)
    if isinstance(page, WorkflowRepResourceCollection):
        assert_type(page, WorkflowRepResourceCollection)
        missing = page.no_such_attribute  # type: ignore[attr-defined]
        del missing

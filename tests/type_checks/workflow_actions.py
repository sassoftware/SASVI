# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""What `WorkflowTask.complete(action=)` promises a type checker.

`action` was annotated `object`. A type checker accepted any value, including
ones the method refuses at runtime, and gave no hint of the shapes that work.
The signature now names them: a curated action, a generated `ActionRep`, a raw
mapping, or the action's display name.

Nothing here runs: it is checked, not executed. Each accepted call fails the
gate if the signature narrows, and `warn_unused_ignores` fails the gate on the
`type: ignore` below if the annotation widens back to `object`.
"""

from __future__ import annotations

from typing import assert_type

from sasvi._generated.workflows.models.action_rep import ActionRep
from sasvi.workflows.service import WorkflowTask, WorkflowTaskAction


def check_every_documented_action_shape_is_accepted(task: WorkflowTask, rep: ActionRep) -> None:
    """The four shapes the docstring names all type-check."""
    assert_type(task.action("Approve"), WorkflowTaskAction)
    assert_type(task.complete(action=task.action("Approve")), WorkflowTask)
    assert_type(task.complete(action="Approve"), WorkflowTask)
    assert_type(task.complete(action=rep), WorkflowTask)
    assert_type(task.complete(action={"id": "approve", "name": "Approve"}), WorkflowTask)


async def check_the_async_twin_matches(task: WorkflowTask, rep: ActionRep) -> None:
    """`complete_async` takes the same shapes."""
    assert_type(await task.complete_async(action="Approve"), WorkflowTask)
    assert_type(await task.complete_async(action=task.actions[0]), WorkflowTask)
    assert_type(await task.complete_async(action=rep), WorkflowTask)


def check_an_unsendable_action_is_a_type_error(task: WorkflowTask) -> None:
    """A value the method refuses at runtime no longer type-checks."""
    task.complete(action=42)  # type: ignore[arg-type]

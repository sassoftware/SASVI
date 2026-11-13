# Workflows

This page is for the practitioner who needs workflow definitions, workflow instances, and bound
workflow tasks. All snippets below assume `svi` is an authenticated `SVIClient`.

## Workflow instance states

```mermaid
stateDiagram-v2
    [*] --> RUNNING: workflows.start(workflow_name=... | definition_id=...)
    RUNNING --> SUSPENDED: workflows.suspend(...) / instance.suspend()
    SUSPENDED --> RUNNING: workflows.resume(...) / instance.resume()
    RUNNING --> COMPLETE: all tasks complete
    RUNNING --> CANCELED: workflows.cancel(...) / cancel_many(...)
    SUSPENDED --> CANCELED
    COMPLETE --> [*]
    CANCELED --> [*]
```

Inspect the current phase via `instance.state`. The type is
`Literal["RUNNING", "SUSPENDED", "COMPLETE", "CANCELED"]`. The convenience
properties `instance.is_active`, `instance.is_completed`, `instance.is_canceled`
and `instance.is_suspended` do the comparison for you.

## Before this example

Workflow names, instance ids, task ids, and user ids are deployment-specific. Use
[Discover Your Environment](./discover-your-environment.md) to find:

- a real workflow definition name
- a real workflow instance id or task id
- a real entity type and document id for workflow starts
- a real user id when you assign work

## Workflow definitions

`svi.workflows.definitions` is the definition catalog. `svi.admin.workflows` is the same service
mounted under the configuration domain, so use whichever reads better in your script. Definitions
are authored in the VI designer. The API has no create operation, so the SDK only lists, looks up,
updates, reads revisions of and deletes the ones that already exist.

```python
for definition in svi.workflows.definitions.list(limit=5):
    print(definition.name, definition.entity_name, definition.enabled, definition.workflow_version)

# Narrow the listing with a raw filter expression.
for definition in svi.workflows.definitions.list_all(filter="eq(entityName,'investigation')"):
    print(definition.id, definition.name)
```

Look one up by id or by exact machine name; both return `None` when nothing matches:

```python
definition = svi.workflows.definitions.get_by_name(name="investigation_workflow")
if definition is not None:
    same = svi.workflows.definitions.get(definition_id=definition.id, include_xml_model=True)
    print(same.xml_model[:80] if same and same.xml_model else "no model requested")
    print(definition.entity_defined_variable_names, [v.name for v in definition.variables])
```

### Revisions

Every edit that changes the model creates a new revision. Revisions share the workflow `name`
and each carries its own `id`, which is why `revisions()` is keyed by name rather than by
definition id:

```python
revisions = svi.workflows.definitions.revisions(name="investigation_workflow")
for revision in revisions:
    print(revision.id, revision.workflow_version, revision.updated_at)

oldest = svi.workflows.definitions.revision(revision_id=revisions[-1].id)
```

`revisions_all(name=...)` pages exhaustively; `filter=` accepts a raw expression that is
combined with the name through `and(...)`.

### Update and delete

`update(changes=...)` fetches the current definition, merges a `WorkflowDefinitionUpdate` onto it
and sends the result with `PUT`. Unset fields keep their current values. The server cuts a new
version unless the only things that changed are `label`, `description`, `enabled` or
`use_for_auto_start`.

```python
from sasvi import WorkflowDefinitionUpdate, WorkflowVariableDefinition

updated = svi.workflows.definitions.update(
    definition_id=definition.id,
    changes=WorkflowDefinitionUpdate(
        label="Investigation review",
        enabled=True,
        variables=[
            WorkflowVariableDefinition(name="WF_OWNER", type="USER_GROUP", label="Owner"),
        ],
    ),
)
print(updated.workflow_version)
```

The SDK sends `If-Unmodified-Since` derived from the fetched `last_updated_at`, so an edit made
between your read and your write fails with `WorkflowStateError` (HTTP 412) instead of being
overwritten.

Pass `if_unmodified_since=` to supply your own precondition. It accepts a `datetime` (naive means
UTC), an ISO-8601 string, an RFC 2822 or HTTP-date string (`GMT` or a numeric offset such as
`+0200`), or an epoch number. Numbers below `10**11` are read as seconds, larger ones as
milliseconds. A value the SDK cannot read raises `WorkflowOperationError` before any request,
rather than falling back to the derived precondition. The header goes out as an HTTP-date because
the service rejects the integer form its own spec documents. Pass `body=` to send a `WorkflowRep`
(or camelCase dict) as is, without the fetch.

Two server rules shape what the SDK sends. First, the body may not echo `name`, `entityName`,
`entityId`, `entityLabel`, `workflowVersion` or the audit fields, even unchanged (HTTP 400), so
`update` sends the spec's minimal shape plus your changes. Second, any body carrying `xml_model`,
`graphical_model` or `variables` creates a new version, even when identical, so leave them unset
unless you mean to version.

Only the latest version accepts updates. `get` on an older revision id answers HTTP 400, so read
it with `revision(revision_id=...)` instead.

```python
svi.workflows.definitions.delete(definition_id="stale-definition-id")
```

`delete` raises `WorkflowNotFoundError` when the id is unknown.

## List workflow instances

`svi.workflows` is runtime-focused and lists process instances:

```python
instances = svi.workflows.list(limit=10)
for instance in instances:
    print(instance.id, instance.workflow_name, instance.state)
```

You can switch between active, all, and completed views:

```python
completed = svi.workflows.list(filter="completed", limit=10)
```

## Start a workflow instance

Start by definition name or by definition id. Exactly one is required. The SDK resolves the
definition, checks that the target document's entity type matches it, and builds the context
payload for you:

```python
instance = svi.workflows.start(
    workflow_name="investigation_workflow",
    document_id="4",
)
print(instance.id, instance.state)

pinned = svi.workflows.start(
    definition_id=definition.id,
    document_ref=("investigation", "4"),
    variables={"WF_OWNER": "reviewer"},
)
```

A bound definition can start itself:

```python
definition = svi.workflows.definitions.get_by_name(name="investigation_workflow")
if definition is not None:
    instance = definition.start(document_id="4")
```

Or start from a bound document:

```python
document = svi.documents.get(entity_type_name="investigation", document_id="4")
if document is not None:
    instance = svi.workflows.start(workflow_name="investigation_workflow", document_ref=document)
```

`body=` remains the escape hatch for raw workflow context payloads; it cannot be combined with
`document_ref`, `document_id` or `variables`. An unknown name or id raises
`WorkflowNotFoundError`.

## Inspect tasks for one instance

```python
instance = svi.workflows.get(instance_id="process-123")
if instance is not None:
    for task in instance.current_tasks():
        print(task.id, task.name, task.assignee)
```

`current_tasks()` pages through the service until every current task of the instance is listed,
so a process whose parallel branches or group assignments fan out past one page comes back in
full. The tasks it returns carry the client's configured username, so `task.claim()` without an
`assignee` works on them as it does on a task from `svi.workflows.tasks.get(...)`.

## Work with tasks directly

Use the nested task namespace when you want global task operations:

```python
tasks = svi.workflows.tasks.list(limit=10, include_only_workable_tasks=False)
for task in tasks:
    print(task.id, task.name, task.assignee)
```

Claim and complete a task:

```python
task = svi.workflows.tasks.get(task_id="12345")
if task is not None:
    task.claim()
    task.complete(action={"action": "approve"})
```

Complete a task and then patch fields on the underlying entity in the same call:

```python
from sasvi import UserRef

task = svi.workflows.tasks.get(task_id="12345")
if task is not None:
    task.complete(
        action=task.actions[0],
        document_field_values={
            "manager_review_owner": UserRef("reviewer-id"),
            "manager_review_summary": "<p>This is a manager summary</p>",
        },
    )
```

The SDK serializes `UserRef(...)`, `GroupRef(...)`, `{"id": ..., "type": ...}`, or `(id, type)`
tuples for VI chooser fields that expect user/group JSON payloads.

Completing a task cannot be undone, so `complete()` checks everything it can first. It builds
the action body, looks up the target document, reads the entity type, and validates the field
names before it sends the completion. An unknown field, a SOURCE entity type, or a missing
document raises with the task still open, and you can fix the call and try again.

The document write runs after the completion. If that write fails, `complete()` raises
`WorkflowDocumentUpdateError`. Its `task_completed` attribute is `True`, and `task_id`,
`document_type` and `document_id` name the task and the document. Do not call `complete()`
again, because the task is gone and the call returns 404. Retry the document update:

```python
from sasvi.errors import WorkflowDocumentUpdateError

fields = {"manager_review_summary": "<p>This is a manager summary</p>"}
try:
    task.complete(action=task.actions[0], document_field_values=fields)
except WorkflowDocumentUpdateError as exc:
    document = svi.documents.get(
        entity_type_name=exc.document_type, document_id=exc.document_id
    )
    document.update(fields)
```

Assign the task when your workflow hands work to a named user:

```python
task = svi.workflows.tasks.get(task_id="12345")
if task is not None:
    task.assign("reviewer")
    print(task.assignee)
```

Release your own claim, or release another user's claim when you have workflow administrator rights:

```python
task = svi.workflows.tasks.get(task_id="12345")
if task is not None:
    task.release()
    task.release(administrator=True)
```

### Claim and release in batches

`claim_many` and `release_many` send the task ids to the selection endpoints in chunks of 100
(the endpoints' cap), in the order given. They return nothing, because the service reports no
per-task outcome. A failing chunk raises, and earlier chunks stay applied; the error message names
the failing chunk and how many ids went through before it. Unlike `task.claim()`, `claim_many`
never guesses an assignee.

```python
task_ids = [task.id for task in svi.workflows.tasks.list(limit=200)]
svi.workflows.tasks.claim_many(task_ids=task_ids, assignee="reviewer")
svi.workflows.tasks.release_many(task_ids=task_ids, administrator=True)
```

`client_application="mobile"` changes the `VI-Client-Application` header the claim carries;
the default is `"desktop"`.

## Suspend, resume, cancel

Single instances, through the service or the bound instance (which refreshes itself):

```python
svi.workflows.suspend(instance_id="process-123")
svi.workflows.resume(instance_id="process-123")

instance = svi.workflows.get(instance_id="process-123")
if instance is not None:
    print(instance.suspend().is_suspended)  # True
    print(instance.resume().is_suspended)   # False
    instance.cancel()
```

Batches go through the selection endpoints in chunks of 100, order preserved. Every id is
validated before the first request, an empty list sends nothing, and duplicates are sent as
given:

```python
active = [instance.id for instance in svi.workflows.list_all(filter="active")]
svi.workflows.suspend_many(instance_ids=active)
svi.workflows.resume_many(instance_ids=active)
svi.workflows.cancel_many(instance_ids=active[:10])  # irreversible
```

A missing process raises `WorkflowNotFoundError`. A process that cannot change state, such as one
you resume that is not suspended, raises `WorkflowStateError`. Any other refusal, HTTP 403 for
example, raises `WorkflowOperationError` with `status_code` and the response body in `details`.
When a batch fails part-way, the message says how many ids earlier chunks already applied, and
those are not rolled back.

## View instance history

```python
instance = svi.workflows.get(instance_id="process-123")
if instance is not None:
    history = instance.history(limit=25)
    for entry in history:
        print(entry.task_name, entry.action, entry.completed_at)
```

## Not wrapped on purpose

The Workflows API also has operations that act on every process at once, or on every process of an
entity type, with no scoping the SDK can check. They stay raw-only on `svi.api.workflows`:

- `DELETE /processes` (cancel every process in the tenant)
- `PUT /processes/suspended` and `PUT /processes/resumed` (every process)
- the `/processes/entityName/{name}` and `/processes/entityInstanceId/{id}` suspend, resume
  and delete families
- `DELETE /workflows/entityName/{name}` and `DELETE /workflows/name/{name}` (delete every
  definition for an entity type or name)

If you need one of these, call `svi.api.workflows.<operation>()` directly and scope it yourself.

The `/settings/administrators*` operations, which SAS marks internal, are not exposed at all:
neither the handwritten layer nor `svi.api.workflows` has a binding for them.

## Go further

- Need query-side discovery first: [Search guide](./search.md)
- Need the client layer explained: [SVIClient and API layers](./SVIClient-and-API-Layers.md)
- Exact methods: [Workflows API reference](../api/generated/sasvi/workflows/index.md)
- Mental model: [Client model](../concepts/client-model.md)

## Original SAS API docs

- [Visual Investigator Workflow API](https://developer.sas.com/rest-apis/workflows)

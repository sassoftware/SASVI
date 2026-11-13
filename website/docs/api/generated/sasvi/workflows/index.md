---
sidebar_label: workflows
title: sasvi.workflows
---

Public surface for the SAS Visual Investigator workflows feature layer.

Handwritten service layer for SAS Visual Investigator workflows.

Wraps the generated Workflows API with curated handles for workflow
definitions, runtime process instances, tasks, and their actions. Workflow
processes model a review lifecycle over an entity document: a definition is
started against a target document, which produces an instance whose tasks
users claim, act on, and complete until the process reaches a terminal state.

### WorkflowListFilter

### WorkflowDocumentRef Objects

```python
@dataclass(frozen=True, slots=True)
class WorkflowDocumentRef()
```

Reference to a workflow target document by type and id.

### entity\_type\_name

### document\_id

#### from\_document

```python
@classmethod
def from_document(
        cls,
        document: Document | DocumentHandleProtocol) -> WorkflowDocumentRef
```

Build a workflow document reference from a bound document.

**Arguments**:

- `document` - Bound document to reference.
  

**Returns**:

  Workflow document reference using the document type and id.

#### to\_dict

```python
def to_dict() -> dict[str, str]
```

Return the workflow payload shape used for lightweight document refs.

### WorkflowVariableDefinition Objects

```python
@dataclass(frozen=True, slots=True)
class WorkflowVariableDefinition()
```

One user-defined process variable declared on a workflow definition.

**Arguments**:

- `name` - Machine name the workflow model references.
- `type` - Declared data type; one of `sasvi.types.WorkflowVariableType`.
- `label` - Optional human-readable label.
- `default_value` - Optional default applied when a process starts without
  an explicit value.
- `id` - Optional identifier of an existing variable; omit for new ones.
- `is_entity` - Whether the variable is bound to a field on the target
  entity document.
  

**Raises**:

- `WorkflowOperationError` - When ``name`` or ``type`` is empty.

### name

### type

### label

### default\_value

### id

### is\_entity

#### to\_dict

```python
def to_dict() -> JsonObject
```

Return the constructor-shaped snapshot of the variable definition.

#### raw\_dict

```python
def raw_dict() -> JsonObject
```

Return the ``VariableRep`` wire shape, omitting unset fields.

### WorkflowDefinitionUpdate Objects

```python
@dataclass(frozen=True, slots=True)
class WorkflowDefinitionUpdate()
```

Partial patch applied to a fetched workflow definition before ``PUT``.

Every field defaults to ``None``, which means &quot;keep the current value&quot;.
Changing anything other than ``label``, ``description``, ``enabled`` or
``use_for_auto_start`` makes the server create a new definition version.

**Arguments**:

- `label` - New display label.
- `description` - New descriptive text.
- `enabled` - Whether the definition may start new processes.
- `use_for_auto_start` - Whether the definition is eligible for automatic
  starts.
- `start_on_new_entity_instance` - Whether a process starts automatically
  when a new entity document is created.
- `xml_model` - Replacement BPMN XML model.
- `graphical_model` - Replacement graphical model payload.
- `variables` - Replacement set of user-defined process variables; replaces
  ``userDefinedProcessVariables`` wholesale.

### label

### description

### enabled

### use\_for\_auto\_start

### start\_on\_new\_entity\_instance

### xml\_model

### graphical\_model

### variables

#### is\_empty

```python
def is_empty() -> bool
```

Return whether no field was set, in which case there is nothing to send.

#### to\_dict

```python
def to_dict() -> JsonObject
```

Return the constructor-shaped snapshot of the update.

#### raw\_dict

```python
def raw_dict() -> JsonObject
```

Return the camelCase ``workflowRep`` fields this update overrides.

### WorkflowVariable Objects

```python
@dataclass
class WorkflowVariable(RawBackedHandle)
```

Curated workflow variable wrapper.

#### id

```python
@property
def id() -> str | None
```

The workflow variable&#x27;s unique identifier.

#### name

```python
@property
def name() -> str | None
```

The variable&#x27;s machine name as referenced by the workflow definition.

#### label

```python
@property
def label() -> str | None
```

The variable&#x27;s human-readable display label.

#### type

```python
@property
def type() -> str | None
```

The variable&#x27;s declared data type (e.g. ``"STRING"``, ``"USER_GROUP"``).

#### is\_entity

```python
@property
def is_entity() -> bool
```

Whether the variable is bound to a field on the target entity document.

#### default\_value

```python
@property
def default_value() -> object | None
```

The variable&#x27;s default value applied when a process starts without one.

#### to\_dict

```python
def to_dict() -> JsonObject
```

Return a JSON-serializable snapshot of the workflow variable.

### WorkflowTaskActionVariable Objects

```python
@dataclass
class WorkflowTaskActionVariable(RawBackedHandle)
```

Curated workflow action variable wrapper.

### source

#### id

```python
@property
def id() -> str | None
```

The action variable&#x27;s unique identifier.

#### name

```python
@property
def name() -> str | None
```

The variable&#x27;s machine name used when supplying override values.

#### label

```python
@property
def label() -> str | None
```

The variable&#x27;s human-readable prompt label shown to the acting user.

#### type

```python
@property
def type() -> str | None
```

The variable&#x27;s declared data type (e.g. ``"STRING"``, ``"USER_GROUP"``).

#### value

```python
@property
def value() -> object | None
```

The value currently carried on the action payload for this variable.

#### default\_value

```python
@property
def default_value() -> object | None
```

The variable&#x27;s default value applied when no explicit value is supplied.

#### constraining\_list\_name

```python
@property
def constraining_list_name() -> str | None
```

Name of the reference list that constrains this variable&#x27;s allowed values.

#### verify\_value\_is\_set

```python
@property
def verify_value_is_set() -> bool
```

Whether the workflow requires a non-empty value before the action runs.

#### allow\_multiple\_selections

```python
@property
def allow_multiple_selections() -> bool
```

Whether the variable accepts multiple values from its constraining list.

#### set\_to\_null

```python
@property
def set_to_null() -> bool
```

Whether completing the action deliberately clears this variable&#x27;s value.

#### required

```python
@property
def required() -> bool
```

Whether the caller must supply a value before completing the action.

True when the workflow verifies the value is set, or when neither a
value nor a default is present and the variable is not being nulled.

#### to\_dict

```python
def to_dict() -> JsonObject
```

Return a JSON-serializable snapshot of the action variable.

### WorkflowTaskAction Objects

```python
@dataclass
class WorkflowTaskAction(RawBackedHandle)
```

Curated workflow task action wrapper.

#### id

```python
@property
def id() -> str | None
```

The action&#x27;s unique identifier.

#### name

```python
@property
def name() -> str | None
```

The action&#x27;s display name (e.g. ``"Approve"``, ``"Reject"``).

#### disabled

```python
@property
def disabled() -> bool
```

Whether the action is currently disabled and cannot be taken.

#### entity\_field\_variables

```python
@property
def entity_field_variables() -> list[WorkflowTaskActionVariable]
```

Action variables that write back to fields on the target entity document.

#### process\_variables

```python
@property
def process_variables() -> list[WorkflowTaskActionVariable]
```

Action variables scoped to the workflow process rather than the document.

#### variables

```python
@property
def variables() -> list[WorkflowTaskActionVariable]
```

All action variables, both entity-field and process-scoped.

#### required\_inputs

```python
@property
def required_inputs() -> list[WorkflowTaskActionVariable]
```

Action variables that require a value before the action can complete.

#### required\_action\_variables

```python
@property
def required_action_variables() -> list[WorkflowTaskActionVariable]
```

Action variables missing values in the action payload itself.

#### page\_prompt\_names

```python
@property
def page_prompt_names() -> list[str]
```

Names of the prompt pages the UI presents when taking this action.

#### to\_dict

```python
def to_dict() -> JsonObject
```

Return a JSON-serializable snapshot of the task action.

### WorkflowDefinition Objects

```python
@dataclass
class WorkflowDefinition(RawBackedHandle)
```

Curated workflow definition wrapper.

Definitions returned by ``client.workflows.definitions`` are bound to the
API and can `start` processes and `refresh` themselves. A
definition built directly from a payload (``WorkflowDefinition(raw)``) is a
read-only view.

#### id

```python
@property
def id() -> str | None
```

The workflow definition&#x27;s unique identifier.

#### name

```python
@property
def name() -> str | None
```

The definition&#x27;s machine name used to start processes.

#### label

```python
@property
def label() -> str | None
```

The definition&#x27;s human-readable display label.

#### description

```python
@property
def description() -> str | None
```

The definition&#x27;s descriptive text, if configured.

#### entity\_name

```python
@property
def entity_name() -> str | None
```

Machine name of the entity type this workflow runs against.

#### entity\_label

```python
@property
def entity_label() -> str | None
```

Display label of the entity type this workflow runs against.

#### version

```python
@property
def version() -> int | None
```

The definition&#x27;s version number.

#### enabled

```python
@property
def enabled() -> bool
```

Whether the definition is enabled and available to start new processes.

#### created\_at

```python
@property
def created_at() -> str | None
```

ISO-8601 timestamp of when the definition was created.

#### updated\_at

```python
@property
def updated_at() -> str | None
```

ISO-8601 timestamp of the definition&#x27;s most recent update.

#### solution\_name

```python
@property
def solution_name() -> str | None
```

Machine name of the VI solution that owns this workflow definition.

#### solution\_label

```python
@property
def solution_label() -> str | None
```

Display label of the VI solution that owns this workflow definition.

#### workflow\_version

```python
@property
def workflow_version() -> int | None
```

Version of the workflow model; bumps whenever the model itself changes.

#### entity\_id

```python
@property
def entity_id() -> int | None
```

Numeric identifier of the entity type this workflow runs against.

#### use\_for\_auto\_start

```python
@property
def use_for_auto_start() -> bool
```

Whether the definition is eligible for automatic starts.

#### start\_on\_new\_entity\_instance

```python
@property
def start_on_new_entity_instance() -> bool
```

Whether a process starts automatically when a new entity document is created.

#### created\_by

```python
@property
def created_by() -> str | None
```

User id who created the definition.

#### updated\_by

```python
@property
def updated_by() -> str | None
```

User id who most recently updated the definition.

#### xml\_model

```python
@property
def xml_model() -> str | None
```

The BPMN XML model; only present when fetched with ``include_xml_model=True``.

#### entity\_defined\_variable\_names

```python
@property
def entity_defined_variable_names() -> builtins.list[str]
```

Names of the process variables the target entity type contributes.

#### variables

```python
@property
def variables() -> builtins.list[WorkflowVariable]
```

User-defined process variables declared by this workflow definition.

#### to\_dict

```python
def to_dict() -> JsonObject
```

Return a JSON-serializable snapshot of the workflow definition.

The XML model is deliberately left out; read it from `xml_model`
or `raw_dict` when the definition was fetched with it.

#### start

```python
def start(*,
          document_ref: Document | WorkflowDocumentRef | tuple[str, str]
          | None = None,
          document_id: str | None = None,
          variables: Mapping[str, Any] | WorkflowInstanceContextRepVariables
          | None = None,
          body: Any | None = None) -> WorkflowInstance
```

Start a workflow process from this definition by id.

**Arguments**:

- `document_ref` - Bound document, ``WorkflowDocumentRef``, or
  ``(entity_type_name, document_id)`` tuple for the workflow
  target.
- `document_id` - Workflow target id; the entity type comes from this
  definition.
- `variables` - Optional workflow instance variables for the started
  process.
- `body` - Advanced escape hatch for raw workflow context payloads.
  

**Returns**:

  The created workflow instance wrapper.
  

**Raises**:

- `WorkflowOperationError` - When the definition is unbound or has no
  id; when ``body`` is combined with the structured arguments;
  when both ``document_ref`` and ``document_id`` are given; when
  the target&#x27;s entity type does not match this definition; when
  ``document_id`` is used but the definition declares no entity
  type; or when no target is provided at all.
- `WorkflowNotFoundError` - When the definition no longer exists.
- `WorkflowStateError` - When the service rejects the start because of
  the target&#x27;s current state.

#### start\_async

```python
async def start_async(*,
                      document_ref: Document | WorkflowDocumentRef
                      | tuple[str, str] | None = None,
                      document_id: str | None = None,
                      variables: Mapping[str, Any]
                      | WorkflowInstanceContextRepVariables | None = None,
                      body: Any | None = None) -> WorkflowInstance
```

Asynchronously start a workflow process from this definition by id.

**Arguments**:

- `document_ref` - Bound document, ``WorkflowDocumentRef``, or
  ``(entity_type_name, document_id)`` tuple for the workflow
  target.
- `document_id` - Workflow target id; the entity type comes from this
  definition.
- `variables` - Optional workflow instance variables for the started
  process.
- `body` - Advanced escape hatch for raw workflow context payloads.
  

**Returns**:

  The created workflow instance wrapper.
  

**Raises**:

- `WorkflowOperationError` - When the definition is unbound or has no
  id; when ``body`` is combined with the structured arguments;
  when both ``document_ref`` and ``document_id`` are given; when
  the target&#x27;s entity type does not match this definition; when
  ``document_id`` is used but the definition declares no entity
  type; or when no target is provided at all.
- `WorkflowNotFoundError` - When the definition no longer exists.
- `WorkflowStateError` - When the service rejects the start because of
  the target&#x27;s current state.

#### refresh

```python
def refresh() -> WorkflowDefinition
```

Reload the definition from the workflow service.

The XML model is requested again when the current snapshot carries one.

**Returns**:

  This definition, updated in place.
  

**Raises**:

- `WorkflowOperationError` - When the definition is unbound or has no id.
- `WorkflowNotFoundError` - When the definition no longer exists.

#### refresh\_async

```python
async def refresh_async() -> WorkflowDefinition
```

Asynchronously reload the definition from the workflow service.

The XML model is requested again when the current snapshot carries one.

**Returns**:

  This definition, updated in place.
  

**Raises**:

- `WorkflowOperationError` - When the definition is unbound or has no id.
- `WorkflowNotFoundError` - When the definition no longer exists.

### WorkflowDefinitionsService Objects

```python
class WorkflowDefinitionsService()
```

Workflow definition catalog: listing, lookup, revisions, update and delete.

Mounted as ``client.workflows.definitions`` and, for the configuration
view, as ``client.admin.workflows``. Both are stateless views over the
same API. Definitions are authored in the VI designer; this service edits
and versions existing ones but the API offers no create operation.

**Arguments**:

- `workflows_api` - Generated Workflows API namespace used for definition
  operations.
- `documents` - Optional bound document collection handed to started
  instances so their tasks can update documents.

#### list

```python
def list(*,
         start: int = 0,
         limit: int = 20,
         filter: str | None = None) -> builtins.list[WorkflowDefinition]
```

List workflow definitions available in the tenant.

**Arguments**:

- `start` - Zero-based page offset.
- `limit` - Maximum number of definitions to return.
- `filter` - Optional raw workflow-service filter expression, for
  example ``eq(entityName,'investigation')``.
  

**Returns**:

  Bound workflow definition wrappers.

#### list\_async

```python
async def list_async(
        *,
        start: int = 0,
        limit: int = 20,
        filter: str | None = None) -> builtins.list[WorkflowDefinition]
```

Asynchronously list workflow definitions available in the tenant.

**Arguments**:

- `start` - Zero-based page offset.
- `limit` - Maximum number of definitions to return.
- `filter` - Optional raw workflow-service filter expression, for
  example ``eq(entityName,'investigation')``.
  

**Returns**:

  Bound workflow definition wrappers.

#### list\_all

```python
def list_all(*,
             batch_size: int = 100,
             filter: str | None = None) -> builtins.list[WorkflowDefinition]
```

List all workflow definitions by paging until the service is exhausted.

**Arguments**:

- `batch_size` - Page size used for each generated API request.
- `filter` - Optional raw workflow-service filter expression.
  

**Returns**:

  Bound workflow definition wrappers.
  

**Raises**:

- `WorkflowOperationError` - When ``batch_size`` is not greater than 0.

#### list\_all\_async

```python
async def list_all_async(
        *,
        batch_size: int = 100,
        filter: str | None = None) -> builtins.list[WorkflowDefinition]
```

Asynchronously list all workflow definitions by paging exhaustively.

**Arguments**:

- `batch_size` - Page size used for each generated API request.
- `filter` - Optional raw workflow-service filter expression.
  

**Returns**:

  Bound workflow definition wrappers.
  

**Raises**:

- `WorkflowOperationError` - When ``batch_size`` is not greater than 0.

#### get

```python
def get(*,
        definition_id: str,
        include_xml_model: bool = False) -> WorkflowDefinition | None
```

Fetch one workflow definition by id.

**Arguments**:

- `definition_id` - Workflow definition identifier.
- `include_xml_model` - Whether to include the BPMN XML model in the
  response (exposed as `WorkflowDefinition.xml_model`).
  

**Returns**:

  The bound definition, or ``None`` when it does not exist.

#### get\_async

```python
async def get_async(
        *,
        definition_id: str,
        include_xml_model: bool = False) -> WorkflowDefinition | None
```

Asynchronously fetch one workflow definition by id.

**Arguments**:

- `definition_id` - Workflow definition identifier.
- `include_xml_model` - Whether to include the BPMN XML model in the
  response (exposed as `WorkflowDefinition.xml_model`).
  

**Returns**:

  The bound definition, or ``None`` when it does not exist.

#### get\_by\_name

```python
def get_by_name(*, name: str) -> WorkflowDefinition | None
```

Fetch the current workflow definition with an exact machine name.

**Arguments**:

- `name` - Workflow definition machine name (``definition.name``).
  

**Returns**:

  The bound definition, or ``None`` when no definition has that name.
  

**Raises**:

- `WorkflowOperationError` - When ``name`` is empty.

#### get\_by\_name\_async

```python
async def get_by_name_async(*, name: str) -> WorkflowDefinition | None
```

Asynchronously fetch the current workflow definition with an exact name.

**Arguments**:

- `name` - Workflow definition machine name (``definition.name``).
  

**Returns**:

  The bound definition, or ``None`` when no definition has that name.
  

**Raises**:

- `WorkflowOperationError` - When ``name`` is empty.

#### update

```python
def update(*,
           definition_id: str,
           changes: WorkflowDefinitionUpdate | None = None,
           if_unmodified_since: datetime | str | int | None = None,
           body: Any | None = None) -> WorkflowDefinition
```

Update a workflow definition with a partial patch or a raw body.

With ``changes`` the current definition is fetched, the patch laid
over its identity and version-neutral fields, and the result sent with
``PUT``. The server creates a new definition version (new ``id``, higher
``workflow_version``) whenever ``xml_model``, ``graphical_model`` or
``variables`` are given, even when identical; label, description,
enabled and use-for-auto-start changes keep the version. When
``if_unmodified_since`` is omitted it is derived from the fetched
``last_updated_at`` so a concurrent edit fails with a conflict instead
of being overwritten. Only the latest version can be updated.

**Arguments**:

- `definition_id` - Workflow definition identifier.
- `changes` - Partial update merged onto the fetched definition.
- `if_unmodified_since` - Explicit ``If-Unmodified-Since`` precondition,
  normally the ``last_updated_at`` you read; a ``datetime``, an
  ISO-8601 or RFC 2822/HTTP-date string, or an epoch number
  (below ``10**11`` it is seconds, otherwise milliseconds). Sent
  as an HTTP-date (second precision) because the service rejects
  the spec&#x27;s integer form. Overrides the derived value.
- `body` - Advanced escape hatch: a full ``WorkflowRep`` or camelCase
  dict sent as is, without fetching the current definition.
  

**Returns**:

  The bound definition returned by the service.
  

**Raises**:

- `WorkflowOperationError` - When both or neither of ``changes`` and
  ``body`` are given, when ``if_unmodified_since`` cannot be read
  as a timestamp, when ``changes`` is empty, when ``body`` is
  not a ``WorkflowRep`` or dict, or when the service answers 428
  because no precondition was sent with ``body``.
- `WorkflowNotFoundError` - When the definition does not exist.
- `WorkflowStateError` - When the precondition failed (HTTP 412) because
  the definition changed since it was read.

#### update\_async

```python
async def update_async(*,
                       definition_id: str,
                       changes: WorkflowDefinitionUpdate | None = None,
                       if_unmodified_since: datetime | str | int | None = None,
                       body: Any | None = None) -> WorkflowDefinition
```

Asynchronously update a workflow definition with a patch or a raw body.

See `update` for the versioning and precondition semantics.

**Arguments**:

- `definition_id` - Workflow definition identifier.
- `changes` - Partial update merged onto the fetched definition.
- `if_unmodified_since` - Explicit ``If-Unmodified-Since`` precondition,
  normally the ``last_updated_at`` you read; a ``datetime``, an
  ISO-8601 or RFC 2822/HTTP-date string, or an epoch number
  (below ``10**11`` it is seconds, otherwise milliseconds). Sent
  as an HTTP-date (second precision) because the service rejects
  the spec&#x27;s integer form. Overrides the derived value.
- `body` - Advanced escape hatch: a full ``WorkflowRep`` or camelCase
  dict sent as is, without fetching the current definition.
  

**Returns**:

  The bound definition returned by the service.
  

**Raises**:

- `WorkflowOperationError` - When both or neither of ``changes`` and
  ``body`` are given, when ``if_unmodified_since`` cannot be read
  as a timestamp, when ``changes`` is empty, when ``body`` is
  not a ``WorkflowRep`` or dict, or when the service answers 428
  because no precondition was sent with ``body``.
- `WorkflowNotFoundError` - When the definition does not exist.
- `WorkflowStateError` - When the precondition failed (HTTP 412) because
  the definition changed since it was read.

#### delete

```python
def delete(*, definition_id: str) -> None
```

Delete a workflow definition by id.

**Arguments**:

- `definition_id` - Workflow definition identifier.
  

**Raises**:

- `WorkflowNotFoundError` - When the definition does not exist.
- `WorkflowStateError` - When the service refuses because processes
  still depend on the definition.
- `WorkflowOperationError` - When the service rejects the delete for any
  other reason.

#### delete\_async

```python
async def delete_async(*, definition_id: str) -> None
```

Asynchronously delete a workflow definition by id.

**Arguments**:

- `definition_id` - Workflow definition identifier.
  

**Raises**:

- `WorkflowNotFoundError` - When the definition does not exist.
- `WorkflowStateError` - When the service refuses because processes
  still depend on the definition.
- `WorkflowOperationError` - When the service rejects the delete for any
  other reason.

#### revisions

```python
def revisions(*,
              name: str | None = None,
              start: int = 0,
              limit: int = 20,
              sort_by: str = "workflowVersion:descending",
              filter: str | None = None) -> builtins.list[WorkflowDefinition]
```

List stored revisions of workflow definitions.

Revisions are keyed by ``name`` rather than by definition id: every
revision of one workflow shares the name and carries its own id, so an
id would select a single revision rather than the family.

**Arguments**:

- `name` - Restrict to revisions of the workflow with this machine name.
- `start` - Zero-based page offset.
- `limit` - Maximum number of revisions to return.
- `sort_by` - Server sort expression.
- `filter` - Optional raw filter expression combined with ``name``
  through ``and(...)``.
  

**Returns**:

  Bound workflow definition wrappers, one per revision.

#### revisions\_async

```python
async def revisions_async(
        *,
        name: str | None = None,
        start: int = 0,
        limit: int = 20,
        sort_by: str = "workflowVersion:descending",
        filter: str | None = None) -> builtins.list[WorkflowDefinition]
```

Asynchronously list stored revisions of workflow definitions.

See `revisions` for why revisions are keyed by ``name``.

**Arguments**:

- `name` - Restrict to revisions of the workflow with this machine name.
- `start` - Zero-based page offset.
- `limit` - Maximum number of revisions to return.
- `sort_by` - Server sort expression.
- `filter` - Optional raw filter expression combined with ``name``
  through ``and(...)``.
  

**Returns**:

  Bound workflow definition wrappers, one per revision.

#### revisions\_all

```python
def revisions_all(
        *,
        name: str | None = None,
        batch_size: int = 100,
        sort_by: str = "workflowVersion:descending",
        filter: str | None = None) -> builtins.list[WorkflowDefinition]
```

List every stored revision by paging until the service is exhausted.

**Arguments**:

- `name` - Restrict to revisions of the workflow with this machine name.
- `batch_size` - Page size used for each generated API request.
- `sort_by` - Server sort expression.
- `filter` - Optional raw filter expression combined with ``name``.
  

**Returns**:

  Bound workflow definition wrappers, one per revision.
  

**Raises**:

- `WorkflowOperationError` - When ``batch_size`` is not greater than 0.

#### revisions\_all\_async

```python
async def revisions_all_async(
        *,
        name: str | None = None,
        batch_size: int = 100,
        sort_by: str = "workflowVersion:descending",
        filter: str | None = None) -> builtins.list[WorkflowDefinition]
```

Asynchronously list every stored revision, paging exhaustively.

**Arguments**:

- `name` - Restrict to revisions of the workflow with this machine name.
- `batch_size` - Page size used for each generated API request.
- `sort_by` - Server sort expression.
- `filter` - Optional raw filter expression combined with ``name``.
  

**Returns**:

  Bound workflow definition wrappers, one per revision.
  

**Raises**:

- `WorkflowOperationError` - When ``batch_size`` is not greater than 0.

#### revision

```python
def revision(*,
             revision_id: str,
             include_xml_model: bool = False) -> WorkflowDefinition | None
```

Fetch one stored workflow revision by its id.

**Arguments**:

- `revision_id` - Identifier of the revision (each revision has its own
  definition id; see `revisions`).
- `include_xml_model` - Whether to include the BPMN XML model.
  

**Returns**:

  The bound revision, or ``None`` when it does not exist.

#### revision\_async

```python
async def revision_async(
        *,
        revision_id: str,
        include_xml_model: bool = False) -> WorkflowDefinition | None
```

Asynchronously fetch one stored workflow revision by its id.

**Arguments**:

- `revision_id` - Identifier of the revision (each revision has its own
  definition id; see `revisions`).
- `include_xml_model` - Whether to include the BPMN XML model.
  

**Returns**:

  The bound revision, or ``None`` when it does not exist.

### WorkflowHistoryEntry Objects

```python
@dataclass
class WorkflowHistoryEntry(RawBackedHandle)
```

Normalized view of one workflow history record.

#### id

```python
@property
def id() -> str | None
```

The history record&#x27;s unique identifier.

#### process\_instance\_id

```python
@property
def process_instance_id() -> str | None
```

Identifier of the workflow process instance this record belongs to.

#### task\_name

```python
@property
def task_name() -> str | None
```

Name of the task that was acted on in this history record.

#### action

```python
@property
def action() -> str | None
```

Name of the action taken (e.g. ``"Approve"``) that produced this record.

#### started\_at

```python
@property
def started_at() -> str | None
```

ISO-8601 timestamp of when the task became active.

#### completed\_at

```python
@property
def completed_at() -> str | None
```

ISO-8601 timestamp of when the task was completed.

#### assignee

```python
@property
def assignee() -> str | None
```

User id who was assigned the task at the time it was acted on.

#### entity\_instance\_id

```python
@property
def entity_instance_id() -> str | None
```

Identifier of the target entity document this process runs against.

#### workflow\_name

```python
@property
def workflow_name() -> str | None
```

Name of the workflow definition this history record belongs to.

#### to\_dict

```python
def to_dict() -> JsonObject
```

Return a JSON-serializable snapshot of the history entry.

### WorkflowTask Objects

```python
class WorkflowTask(RawBackedHandle)
```

Bound workflow task with convenience methods for common task actions.

**Arguments**:

- `workflows_api` - Generated Workflows API namespace used for task actions.
- `raw` - Generated workflow-task payload.
- `documents` - Optional bound document collection used for document updates.
- `current_username` - Optional username used when auto-resolving task claims.

#### id

```python
@property
def id() -> str | None
```

The task&#x27;s unique identifier.

#### name

```python
@property
def name() -> str | None
```

The task&#x27;s display name within the workflow process.

#### assignee

```python
@property
def assignee() -> str | None
```

User id the task is currently claimed by, or ``None`` when unassigned.

#### description

```python
@property
def description() -> str | None
```

The task&#x27;s descriptive text, if configured.

#### process\_instance\_id

```python
@property
def process_instance_id() -> str | None
```

Identifier of the workflow process instance that owns this task.

#### workflow\_instance\_id

```python
@property
def workflow_instance_id() -> str | None
```

Alias for `process_instance_id` in workflow-instance terms.

#### entity\_instance\_id

```python
@property
def entity_instance_id() -> str | None
```

Identifier of the target entity document the task acts on.

#### entity\_name

```python
@property
def entity_name() -> str | None
```

Machine name of the entity type the task&#x27;s target document belongs to.

#### workflow\_name

```python
@property
def workflow_name() -> str | None
```

Name of the workflow definition this task belongs to.

#### actions

```python
@property
def actions() -> list[WorkflowTaskAction]
```

The actions available to complete this task (e.g. approve, reject).

#### action

```python
def action(name: str) -> WorkflowTaskAction
```

Look up one workflow task action by its display name.

**Arguments**:

- `name` - Action name (e.g. ``"Approve"``, ``"Reject"``).
  

**Returns**:

  The matching ``WorkflowTaskAction``.
  

**Raises**:

- `WorkflowOperationError` - When no action with this name exists.

#### to\_dict

```python
def to_dict() -> JsonObject
```

Return a JSON-serializable snapshot of the task.

#### refresh

```python
def refresh() -> WorkflowTask
```

Reload the task from the workflow service.

**Raises**:

- `WorkflowOperationError` - When the task has no id.
- `WorkflowNotFoundError` - When the task no longer exists on the server.

#### refresh\_async

```python
async def refresh_async() -> WorkflowTask
```

Asynchronously reload the task from the workflow service.

**Raises**:

- `WorkflowOperationError` - When the task has no id.
- `WorkflowNotFoundError` - When the task no longer exists on the server.

#### claim

```python
def claim(*, assignee: str | None = None) -> WorkflowTask
```

Claim the task and refresh the snapshot.

**Arguments**:

- `assignee` - Optional explicit user id to claim the task for. When
  omitted, the SDK falls back to the task assignee or configured
  username when available.
  

**Raises**:

- `WorkflowOperationError` - When the task has no id, or when no assignee
  can be resolved (no argument, task assignee, or configured
  username).

#### claim\_async

```python
async def claim_async(*, assignee: str | None = None) -> WorkflowTask
```

Asynchronously claim the task and refresh the snapshot.

**Arguments**:

- `assignee` - Optional explicit user id to claim the task for. When
  omitted, the SDK falls back to the task assignee or configured
  username when available.
  

**Raises**:

- `WorkflowOperationError` - When the task has no id, or when no assignee
  can be resolved (no argument, task assignee, or configured
  username).

#### assign

```python
def assign(assignee: str) -> WorkflowTask
```

Assign the task to a specific user id.

**Arguments**:

- `assignee` - Target user identifier expected by the workflow service.
  

**Returns**:

  The updated bound task.
  

**Raises**:

- `WorkflowOperationError` - When the task has no id.

#### assign\_async

```python
async def assign_async(assignee: str) -> WorkflowTask
```

Asynchronously assign the task to a specific user id.

**Arguments**:

- `assignee` - Target user identifier expected by the workflow service.
  

**Returns**:

  The updated bound task.
  

**Raises**:

- `WorkflowOperationError` - When the task has no id.

#### release

```python
def release(*, administrator: bool = False) -> WorkflowTask
```

Release the task claim and refresh the snapshot.

**Arguments**:

- `administrator` - When ``True``, use the administrator release endpoint
  that can release another user&#x27;s claim.
  

**Raises**:

- `WorkflowOperationError` - When the task has no id.

#### release\_async

```python
async def release_async(*, administrator: bool = False) -> WorkflowTask
```

Asynchronously release the task claim and refresh the snapshot.

**Arguments**:

- `administrator` - When ``True``, use the administrator release endpoint
  that can release another user&#x27;s claim.
  

**Raises**:

- `WorkflowOperationError` - When the task has no id.

#### complete

```python
def complete(
        *,
        action: WorkflowTaskAction | ActionRep | Mapping[str, JsonValue] | str,
        document_field_values: Mapping[str, Any] | None = None,
        prompt_field_values: Mapping[str, Any] | None = None,
        entity_field_values: Mapping[str, Any] | None = None,
        process_variable_values: Mapping[str, Any] | None = None
) -> WorkflowTask
```

Complete the task using one of its advertised workflow actions.

**Arguments**:

- `action` - The action to take: a ``WorkflowTaskAction`` from
  ``task.actions``, the action&#x27;s display name (looked up with
  `action`), a generated ``ActionRep``, or a raw mapping.
- `document_field_values` - Optional updates written to the underlying
  entity document after the workflow action completes. The field
  names are validated before the completion is sent.
- `prompt_field_values` - Backward-compatible alias for
  ``document_field_values``.
- `entity_field_values` - Optional action `entityFieldVariables`
  overrides keyed by variable name or id.
- `process_variable_values` - Optional action `processVariables`
  overrides keyed by variable name or id.
  

**Returns**:

  The refreshed bound task when still retrievable. When the completed
  task is gone from the server, or its body cannot be read, the
  snapshot from before the completion is returned and a WARNING is
  logged on the ``sasvi.workflows.service`` logger.
  

**Raises**:

- `WorkflowOperationError` - When the task has no id; when ``action``
  names no action on this task, or is not a shape that can be
  sent; when both ``document_field_values`` and
  ``prompt_field_values`` are supplied; when document field updates
  are requested without a bound document collection; when the task
  lacks the entity name or instance id needed to locate the target;
  or when the target document cannot be found. All of these are raised before the
  completion is sent, so the task is still open.
- `DocumentRuntimeError` - When a field is unknown or not writable, or
  the entity type is SOURCE. Raised before the completion is sent.
- `WorkflowDocumentUpdateError` - When the task completed and the
  document update then failed. Do not retry ``complete()``, retry
  the document update.
- `WorkflowOperationError` - When the completion was accepted but reading
  the task back failed for a reason other than the task being
  gone, for example a 5xx or 403. The task is complete; do not
  retry ``complete()``.

#### complete\_async

```python
async def complete_async(
        *,
        action: WorkflowTaskAction | ActionRep | Mapping[str, JsonValue] | str,
        document_field_values: Mapping[str, Any] | None = None,
        prompt_field_values: Mapping[str, Any] | None = None,
        entity_field_values: Mapping[str, Any] | None = None,
        process_variable_values: Mapping[str, Any] | None = None
) -> WorkflowTask
```

Asynchronously complete the task using one of its advertised actions.

**Arguments**:

- `action` - The action to take: a ``WorkflowTaskAction`` from
  ``task.actions``, the action&#x27;s display name (looked up with
  `action`), a generated ``ActionRep``, or a raw mapping.
- `document_field_values` - Optional updates written to the underlying
  entity document after the workflow action completes. The field
  names are validated before the completion is sent.
- `prompt_field_values` - Backward-compatible alias for
  ``document_field_values``.
- `entity_field_values` - Optional action `entityFieldVariables`
  overrides keyed by variable name or id.
- `process_variable_values` - Optional action `processVariables`
  overrides keyed by variable name or id.
  

**Returns**:

  The refreshed bound task when still retrievable. When the completed
  task is gone from the server, or its body cannot be read, the
  snapshot from before the completion is returned and a WARNING is
  logged on the ``sasvi.workflows.service`` logger.
  

**Raises**:

- `WorkflowOperationError` - When the task has no id; when ``action``
  names no action on this task, or is not a shape that can be
  sent; when both ``document_field_values`` and
  ``prompt_field_values`` are supplied; when document field updates
  are requested without a bound document collection; when the task
  lacks the entity name or instance id needed to locate the target;
  or when the target document cannot be found. All of these are raised before the
  completion is sent, so the task is still open.
- `DocumentRuntimeError` - When a field is unknown or not writable, or
  the entity type is SOURCE. Raised before the completion is sent.
- `WorkflowDocumentUpdateError` - When the task completed and the
  document update then failed. Do not retry ``complete()``, retry
  the document update.
- `WorkflowOperationError` - When the completion was accepted but reading
  the task back failed for a reason other than the task being
  gone, for example a 5xx or 403. The task is complete; do not
  retry ``complete()``.

### WorkflowTasksService Objects

```python
class WorkflowTasksService()
```

Runtime task service under `client.workflows.tasks`.

**Arguments**:

- `workflows_api` - Generated Workflows API namespace used for task operations.
- `documents` - Optional bound document collection used for task completion helpers.
- `current_username` - Optional username used when auto-resolving task claims.

#### list

```python
def list(*,
         start: int = 0,
         limit: int = 20,
         include_only_workable_tasks: bool = True,
         filter: str | None = None) -> builtins.list[WorkflowTask]
```

List runtime tasks with optional raw filter expression.

**Arguments**:

- `start` - Zero-based page offset.
- `limit` - Maximum number of tasks to return.
- `include_only_workable_tasks` - Whether to omit non-workable tasks.
- `filter` - Optional raw workflow-service filter expression.
  

**Returns**:

  Bound workflow task wrappers.

#### list\_async

```python
async def list_async(*,
                     start: int = 0,
                     limit: int = 20,
                     include_only_workable_tasks: bool = True,
                     filter: str | None = None) -> builtins.list[WorkflowTask]
```

Asynchronously list runtime tasks with optional filter expression.

**Arguments**:

- `start` - Zero-based page offset.
- `limit` - Maximum number of tasks to return.
- `include_only_workable_tasks` - Whether to omit non-workable tasks.
- `filter` - Optional raw workflow-service filter expression.
  

**Returns**:

  Bound workflow task wrappers.

#### list\_all

```python
def list_all(*,
             batch_size: int = 100,
             include_only_workable_tasks: bool = True,
             filter: str | None = None) -> builtins.list[WorkflowTask]
```

List all runtime tasks by paging until the service is exhausted.

**Arguments**:

- `batch_size` - Page size used for each generated API request.
- `include_only_workable_tasks` - Whether to omit non-workable tasks.
- `filter` - Optional generated Workflows filter expression.
  

**Returns**:

  Bound workflow task wrappers.
  

**Raises**:

- `WorkflowOperationError` - When ``batch_size`` is not greater than 0.

#### list\_all\_async

```python
async def list_all_async(
        *,
        batch_size: int = 100,
        include_only_workable_tasks: bool = True,
        filter: str | None = None) -> builtins.list[WorkflowTask]
```

Asynchronously list all runtime tasks, paging exhaustively.

**Arguments**:

- `batch_size` - Page size used for each generated API request.
- `include_only_workable_tasks` - Whether to omit non-workable tasks.
- `filter` - Optional generated Workflows filter expression.
  

**Returns**:

  Bound workflow task wrappers.
  

**Raises**:

- `WorkflowOperationError` - When ``batch_size`` is not greater than 0.

#### get

```python
def get(*, task_id: str) -> WorkflowTask | None
```

Fetch one workflow task by id.

**Arguments**:

- `task_id` - Workflow task identifier.
  

**Returns**:

  The bound task, or ``None`` when it does not exist.

#### get\_async

```python
async def get_async(*, task_id: str) -> WorkflowTask | None
```

Asynchronously fetch one workflow task by id.

**Arguments**:

- `task_id` - Workflow task identifier.
  

**Returns**:

  The bound task, or ``None`` when it does not exist.

#### claim\_many

```python
def claim_many(
        *,
        task_ids: Sequence[str],
        assignee: str,
        client_application: WorkflowClientApplication = "desktop") -> None
```

Claim several tasks for one user in batches of 100.

The ids are validated up front, then sent in order in chunks of at most
100 per request (the selection endpoint&#x27;s cap). An empty list issues no
request. The endpoint reports no per-item outcome, so this returns
nothing. Unlike ``WorkflowTask.claim``, no assignee is resolved
automatically.

**Arguments**:

- `task_ids` - Workflow task identifiers.
- `assignee` - User id to claim the tasks for.
- `client_application` - ``VI-Client-Application`` header value
  (``"desktop"`` or ``"mobile"``).
  

**Raises**:

- `WorkflowOperationError` - When ``assignee`` is empty or any id is not
  a non-empty ``str`` (no request is sent), or when the service
  rejects a chunk for a reason other than not-found or state.
- `WorkflowNotFoundError` - When a task in a chunk does not exist.
- `WorkflowStateError` - When a task in a chunk cannot be claimed.

#### claim\_many\_async

```python
async def claim_many_async(
        *,
        task_ids: Sequence[str],
        assignee: str,
        client_application: WorkflowClientApplication = "desktop") -> None
```

Asynchronously claim several tasks for one user in batches of 100.

See `claim_many` for the chunking contract.

**Arguments**:

- `task_ids` - Workflow task identifiers.
- `assignee` - User id to claim the tasks for.
- `client_application` - ``VI-Client-Application`` header value
  (``"desktop"`` or ``"mobile"``).
  

**Raises**:

- `WorkflowOperationError` - When ``assignee`` is empty or any id is not
  a non-empty ``str`` (no request is sent), or when the service
  rejects a chunk for a reason other than not-found or state.
- `WorkflowNotFoundError` - When a task in a chunk does not exist.
- `WorkflowStateError` - When a task in a chunk cannot be claimed.

#### release\_many

```python
def release_many(*,
                 task_ids: Sequence[str],
                 administrator: bool = False) -> None
```

Release the claims on several tasks in batches of 100.

See `claim_many` for the chunking contract.

**Arguments**:

- `task_ids` - Workflow task identifiers.
- `administrator` - When ``True``, use the administrator release
  endpoint that can release other users&#x27; claims.
  

**Raises**:

- `WorkflowOperationError` - When any id is not a non-empty ``str`` (no
  request is sent), or when the service rejects a chunk for a
  reason other than not-found or state.
- `WorkflowNotFoundError` - When a task in a chunk does not exist.
- `WorkflowStateError` - When a task in a chunk cannot be released.

#### release\_many\_async

```python
async def release_many_async(*,
                             task_ids: Sequence[str],
                             administrator: bool = False) -> None
```

Asynchronously release the claims on several tasks in batches of 100.

See `claim_many` for the chunking contract.

**Arguments**:

- `task_ids` - Workflow task identifiers.
- `administrator` - When ``True``, use the administrator release
  endpoint that can release other users&#x27; claims.
  

**Raises**:

- `WorkflowOperationError` - When any id is not a non-empty ``str`` (no
  request is sent), or when the service rejects a chunk for a
  reason other than not-found or state.
- `WorkflowNotFoundError` - When a task in a chunk does not exist.
- `WorkflowStateError` - When a task in a chunk cannot be released.

### WorkflowInstance Objects

```python
class WorkflowInstance(RawBackedHandle)
```

Curated runtime workflow instance wrapper.

**Arguments**:

- `workflows_api` - Generated Workflows API namespace used for instance operations.
- `raw` - Generated or normalized workflow-instance payload.
- `documents` - Optional bound document collection used for hydration helpers.
- `current_username` - Optional username handed to the instance&#x27;s tasks for
  auto-resolving claims.

#### id

```python
@property
def id() -> str | None
```

The workflow process instance&#x27;s unique identifier.

#### workflow\_name

```python
@property
def workflow_name() -> str | None
```

Name of the workflow definition this instance was started from.

#### workflow\_definition\_id

```python
@property
def workflow_definition_id() -> str | None
```

Identifier of the workflow definition this instance was started from.

#### workflow\_version

```python
@property
def workflow_version() -> int | None
```

Version of the workflow definition this instance is running.

#### entity\_name

```python
@property
def entity_name() -> str | None
```

Machine name of the entity type the target document belongs to.

#### entity\_instance\_id

```python
@property
def entity_instance_id() -> str | None
```

Identifier of the target entity document this process runs against.

#### entity\_instance\_label

```python
@property
def entity_instance_label() -> str | None
```

Human-readable label of the target entity document.

#### started\_at

```python
@property
def started_at() -> str | None
```

ISO-8601 timestamp of when the process instance started.

#### completed\_at

```python
@property
def completed_at() -> str | None
```

ISO-8601 timestamp of when the process instance completed, if it has.

#### started\_by

```python
@property
def started_by() -> str | None
```

User id who started the process instance.

#### state

```python
@property
def state() -> str | None
```

The instance&#x27;s current state code (e.g. ``"RUNNING"``, ``"COMPLETE"``).

#### complete\_reason

```python
@property
def complete_reason() -> str | None
```

Reason the process reached its terminal state, if recorded.

#### is\_suspended

```python
@property
def is_suspended() -> bool
```

Whether the process instance is currently suspended.

#### is\_active

```python
@property
def is_active() -> bool
```

Whether the instance is still running (state is running or suspended).

#### is\_completed

```python
@property
def is_completed() -> bool
```

Whether the instance has reached the completed terminal state.

#### is\_canceled

```python
@property
def is_canceled() -> bool
```

Whether the instance was canceled before completing.

#### to\_dict

```python
def to_dict() -> JsonObject
```

Return a JSON-serializable snapshot of the workflow instance.

#### refresh

```python
def refresh() -> WorkflowInstance
```

Reload the workflow instance from the workflow service.

**Raises**:

- `WorkflowOperationError` - When the instance has no id.
- `WorkflowNotFoundError` - When the process no longer exists on the
  server.

#### refresh\_async

```python
async def refresh_async() -> WorkflowInstance
```

Asynchronously reload the workflow instance from the workflow service.

**Raises**:

- `WorkflowOperationError` - When the instance has no id.
- `WorkflowNotFoundError` - When the process no longer exists on the
  server.

#### current\_tasks

```python
def current_tasks(
        *,
        include_only_workable_tasks: bool = False
) -> builtins.list[WorkflowTask]
```

List every current task that belongs to this workflow instance.

Pages through the service until it is exhausted, so a process whose
parallel branches or group assignments fan out past one page is
listed in full.

**Arguments**:

- `include_only_workable_tasks` - Whether to omit non-workable tasks.
  

**Returns**:

  Bound workflow task wrappers for this instance.
  

**Raises**:

- `IncompleteListingError` - When the listing stops advancing or hits
  the page cap before the service is exhausted.

#### current\_tasks\_async

```python
async def current_tasks_async(
        *,
        include_only_workable_tasks: bool = False
) -> builtins.list[WorkflowTask]
```

Asynchronously list every current task that belongs to this instance.

See `current_tasks`: the listing pages until the service is
exhausted.

**Arguments**:

- `include_only_workable_tasks` - Whether to omit non-workable tasks.
  

**Returns**:

  Bound workflow task wrappers for this instance.
  

**Raises**:

- `IncompleteListingError` - When the listing stops advancing or hits
  the page cap before the service is exhausted.

#### history

```python
def history(*,
            start: int = 0,
            limit: int = 50) -> builtins.list[WorkflowHistoryEntry]
```

List workflow-history entries for this instance.

**Arguments**:

- `start` - Zero-based page offset.
- `limit` - Maximum number of history entries to return.
  

**Returns**:

  Normalized workflow history entries.

#### history\_async

```python
async def history_async(
        *,
        start: int = 0,
        limit: int = 50) -> builtins.list[WorkflowHistoryEntry]
```

Asynchronously list workflow-history entries for this instance.

**Arguments**:

- `start` - Zero-based page offset.
- `limit` - Maximum number of history entries to return.
  

**Returns**:

  Normalized workflow history entries.

#### cancel

```python
def cancel() -> None
```

Cancel this workflow instance.

**Raises**:

- `WorkflowOperationError` - When the instance has no id, or when the
  service rejects the request for a reason other than
  not-found or state.
- `WorkflowNotFoundError` - When the process no longer exists.
- `WorkflowStateError` - When the process cannot be canceled in its
  current state.

#### cancel\_async

```python
async def cancel_async() -> None
```

Asynchronously cancel this workflow instance.

**Raises**:

- `WorkflowOperationError` - When the instance has no id, or when the
  service rejects the request for a reason other than
  not-found or state.
- `WorkflowNotFoundError` - When the process no longer exists.
- `WorkflowStateError` - When the process cannot be canceled in its
  current state.

#### suspend

```python
def suspend() -> WorkflowInstance
```

Suspend this workflow instance and refresh the snapshot.

**Returns**:

  This instance, refreshed; ``is_suspended`` reflects the new state.
  

**Raises**:

- `WorkflowOperationError` - When the instance has no id.
- `WorkflowNotFoundError` - When the process no longer exists.
- `WorkflowStateError` - When the process cannot be suspended in its
  current state.

#### suspend\_async

```python
async def suspend_async() -> WorkflowInstance
```

Asynchronously suspend this workflow instance and refresh the snapshot.

**Returns**:

  This instance, refreshed; ``is_suspended`` reflects the new state.
  

**Raises**:

- `WorkflowOperationError` - When the instance has no id.
- `WorkflowNotFoundError` - When the process no longer exists.
- `WorkflowStateError` - When the process cannot be suspended in its
  current state.

#### resume

```python
def resume() -> WorkflowInstance
```

Resume this suspended workflow instance and refresh the snapshot.

**Returns**:

  This instance, refreshed; ``is_suspended`` reflects the new state.
  

**Raises**:

- `WorkflowOperationError` - When the instance has no id.
- `WorkflowNotFoundError` - When the process no longer exists.
- `WorkflowStateError` - When the process is not suspended.

#### resume\_async

```python
async def resume_async() -> WorkflowInstance
```

Asynchronously resume this suspended workflow instance and refresh it.

**Returns**:

  This instance, refreshed; ``is_suspended`` reflects the new state.
  

**Raises**:

- `WorkflowOperationError` - When the instance has no id.
- `WorkflowNotFoundError` - When the process no longer exists.
- `WorkflowStateError` - When the process is not suspended.

### WorkflowsService Objects

```python
class WorkflowsService()
```

Runtime service for workflow instances and workflow tasks.

**Arguments**:

- `workflows_api` - Generated Workflows API namespace used for runtime operations.
- `documents` - Optional bound document collection used for hydration helpers.
- `current_username` - Optional username used when auto-resolving task claims.

### definitions

#### list

```python
def list(*,
         start: int = 0,
         limit: int = 20,
         filter: WorkflowListFilter = "active"
         ) -> builtins.list[WorkflowInstance]
```

List workflow instances for one runtime view.

**Arguments**:

- `start` - Zero-based page offset.
- `limit` - Maximum number of instances to return.
- `filter` - ``"active"``, ``"all"``, or ``"completed"``.
  

**Returns**:

  Bound workflow instance wrappers.
  

**Raises**:

- `WorkflowOperationError` - When ``filter`` is not one of ``"active"``,
  ``"all"``, or ``"completed"``.

#### list\_async

```python
async def list_async(*,
                     start: int = 0,
                     limit: int = 20,
                     filter: WorkflowListFilter = "active"
                     ) -> builtins.list[WorkflowInstance]
```

Asynchronously list workflow instances for one runtime view.

**Arguments**:

- `start` - Zero-based page offset.
- `limit` - Maximum number of instances to return.
- `filter` - ``"active"``, ``"all"``, or ``"completed"``.
  

**Returns**:

  Bound workflow instance wrappers.
  

**Raises**:

- `WorkflowOperationError` - When ``filter`` is not one of ``"active"``,
  ``"all"``, or ``"completed"``.

#### list\_all

```python
def list_all(
        *,
        batch_size: int = 100,
        filter: WorkflowListFilter = "active"
) -> builtins.list[WorkflowInstance]
```

List all workflow instances for one runtime view.

**Arguments**:

- `batch_size` - Page size used for each generated API request.
- `filter` - Runtime view to page through: active, all, or completed.
  

**Returns**:

  Bound workflow instance wrappers.
  

**Raises**:

- `WorkflowOperationError` - When ``batch_size`` is not greater than 0.

#### list\_all\_async

```python
async def list_all_async(*,
                         batch_size: int = 100,
                         filter: WorkflowListFilter = "active"
                         ) -> builtins.list[WorkflowInstance]
```

Asynchronously list all workflow instances for one runtime view.

**Arguments**:

- `batch_size` - Page size used for each generated API request.
- `filter` - Runtime view to page through: active, all, or completed.
  

**Returns**:

  Bound workflow instance wrappers.
  

**Raises**:

- `WorkflowOperationError` - When ``batch_size`` is not greater than 0.

#### get

```python
def get(*, instance_id: str) -> WorkflowInstance | None
```

Fetch one workflow instance by process id.

**Arguments**:

- `instance_id` - Workflow process instance identifier.
  

**Returns**:

  The bound workflow instance, or ``None`` when it does not exist.

#### get\_async

```python
async def get_async(*, instance_id: str) -> WorkflowInstance | None
```

Asynchronously fetch one workflow instance by process id.

**Arguments**:

- `instance_id` - Workflow process instance identifier.
  

**Returns**:

  The bound workflow instance, or ``None`` when it does not exist.

#### cancel

```python
def cancel(*, instance_id: str) -> None
```

Cancel one workflow instance by process id.

**Arguments**:

- `instance_id` - Workflow process instance identifier.
  

**Raises**:

- `WorkflowNotFoundError` - When the process does not exist.
- `WorkflowStateError` - When the process cannot be canceled in its
  current state.
- `WorkflowOperationError` - When the service rejects the request for
  any other reason.

#### cancel\_async

```python
async def cancel_async(*, instance_id: str) -> None
```

Asynchronously cancel one workflow instance by process id.

**Arguments**:

- `instance_id` - Workflow process instance identifier.
  

**Raises**:

- `WorkflowNotFoundError` - When the process does not exist.
- `WorkflowStateError` - When the process cannot be canceled in its
  current state.
- `WorkflowOperationError` - When the service rejects the request for
  any other reason.

#### suspend

```python
def suspend(*, instance_id: str) -> None
```

Suspend one workflow instance by process id.

**Arguments**:

- `instance_id` - Workflow process instance identifier.
  

**Raises**:

- `WorkflowNotFoundError` - When the process does not exist.
- `WorkflowStateError` - When the process cannot be suspended in its
  current state.
- `WorkflowOperationError` - When the service rejects the request for
  any other reason.

#### suspend\_async

```python
async def suspend_async(*, instance_id: str) -> None
```

Asynchronously suspend one workflow instance by process id.

**Arguments**:

- `instance_id` - Workflow process instance identifier.
  

**Raises**:

- `WorkflowNotFoundError` - When the process does not exist.
- `WorkflowStateError` - When the process cannot be suspended in its
  current state.
- `WorkflowOperationError` - When the service rejects the request for
  any other reason.

#### resume

```python
def resume(*, instance_id: str) -> None
```

Resume one suspended workflow instance by process id.

**Arguments**:

- `instance_id` - Workflow process instance identifier.
  

**Raises**:

- `WorkflowNotFoundError` - When the process does not exist.
- `WorkflowStateError` - When the process is not suspended.
- `WorkflowOperationError` - When the service rejects the request for
  any other reason.

#### resume\_async

```python
async def resume_async(*, instance_id: str) -> None
```

Asynchronously resume one suspended workflow instance by process id.

**Arguments**:

- `instance_id` - Workflow process instance identifier.
  

**Raises**:

- `WorkflowNotFoundError` - When the process does not exist.
- `WorkflowStateError` - When the process is not suspended.
- `WorkflowOperationError` - When the service rejects the request for
  any other reason.

#### suspend\_many

```python
def suspend_many(*, instance_ids: Sequence[str]) -> None
```

Suspend several workflow instances in batches of 100.

The ids are validated up front, then sent in order in chunks of at most
100 per request (the selection endpoint&#x27;s cap). Duplicates are sent as
given. An empty list issues no request. The endpoint reports no
per-item outcome, so this returns nothing; a failing chunk raises and
earlier chunks stay applied.

**Arguments**:

- `instance_ids` - Workflow process instance identifiers.
  

**Raises**:

- `WorkflowOperationError` - When any id is not a non-empty ``str`` (no
  request is sent), or when the service rejects a chunk for a
  reason other than not-found or state.
- `WorkflowNotFoundError` - When a process in a chunk does not exist.
- `WorkflowStateError` - When a process in a chunk cannot be suspended.

#### suspend\_many\_async

```python
async def suspend_many_async(*, instance_ids: Sequence[str]) -> None
```

Asynchronously suspend several workflow instances in batches of 100.

See `suspend_many` for the chunking contract.

**Arguments**:

- `instance_ids` - Workflow process instance identifiers.
  

**Raises**:

- `WorkflowOperationError` - When any id is not a non-empty ``str`` (no
  request is sent), or when the service rejects a chunk for a
  reason other than not-found or state.
- `WorkflowNotFoundError` - When a process in a chunk does not exist.
- `WorkflowStateError` - When a process in a chunk cannot be suspended.

#### resume\_many

```python
def resume_many(*, instance_ids: Sequence[str]) -> None
```

Resume several suspended workflow instances in batches of 100.

See `suspend_many` for the chunking contract.

**Arguments**:

- `instance_ids` - Workflow process instance identifiers.
  

**Raises**:

- `WorkflowOperationError` - When any id is not a non-empty ``str`` (no
  request is sent), or when the service rejects a chunk for a
  reason other than not-found or state.
- `WorkflowNotFoundError` - When a process in a chunk does not exist.
- `WorkflowStateError` - When a process in a chunk is not suspended.

#### resume\_many\_async

```python
async def resume_many_async(*, instance_ids: Sequence[str]) -> None
```

Asynchronously resume several suspended instances in batches of 100.

See `suspend_many` for the chunking contract.

**Arguments**:

- `instance_ids` - Workflow process instance identifiers.
  

**Raises**:

- `WorkflowOperationError` - When any id is not a non-empty ``str`` (no
  request is sent), or when the service rejects a chunk for a
  reason other than not-found or state.
- `WorkflowNotFoundError` - When a process in a chunk does not exist.
- `WorkflowStateError` - When a process in a chunk is not suspended.

#### cancel\_many

```python
def cancel_many(*, instance_ids: Sequence[str]) -> None
```

Cancel several workflow instances in batches of 100.

See `suspend_many` for the chunking contract. Cancellation is
irreversible.

**Arguments**:

- `instance_ids` - Workflow process instance identifiers.
  

**Raises**:

- `WorkflowOperationError` - When any id is not a non-empty ``str`` (no
  request is sent), or when the service rejects a chunk for a
  reason other than not-found or state.
- `WorkflowNotFoundError` - When a process in a chunk does not exist.
- `WorkflowStateError` - When a process in a chunk cannot be canceled.

#### cancel\_many\_async

```python
async def cancel_many_async(*, instance_ids: Sequence[str]) -> None
```

Asynchronously cancel several workflow instances in batches of 100.

See `suspend_many` for the chunking contract. Cancellation is
irreversible.

**Arguments**:

- `instance_ids` - Workflow process instance identifiers.
  

**Raises**:

- `WorkflowOperationError` - When any id is not a non-empty ``str`` (no
  request is sent), or when the service rejects a chunk for a
  reason other than not-found or state.
- `WorkflowNotFoundError` - When a process in a chunk does not exist.
- `WorkflowStateError` - When a process in a chunk cannot be canceled.

#### start

```python
def start(*,
          workflow_name: str | None = None,
          definition_id: str | None = None,
          document_ref: Document | WorkflowDocumentRef | tuple[str, str]
          | None = None,
          document_id: str | None = None,
          variables: Mapping[str, Any] | WorkflowInstanceContextRepVariables
          | None = None,
          body: Any | None = None) -> WorkflowInstance
```

Start a workflow process by definition name or definition id.

**Arguments**:

- `workflow_name` - Workflow definition name; resolves the current
  definition with that name.
- `definition_id` - Workflow definition identifier; starts that exact
  definition (a specific revision when the id is a revision id).
- `document_ref` - Bound document, ``WorkflowDocumentRef``, or
  ``(entity_type_name, document_id)`` tuple for the workflow
  target.
- `document_id` - Workflow target id when the workflow definition already
  implies the entity type.
- `variables` - Optional workflow instance variables for the started
  process.
- `body` - Advanced escape hatch for raw workflow context payloads.
  

**Returns**:

  The created workflow instance wrapper.
  

**Raises**:

- `WorkflowOperationError` - When neither or both of ``workflow_name``
  and ``definition_id`` are given; when ``body`` is combined with
  any of ``document_ref``/``document_id``/``variables``; when
  both ``document_ref`` and ``document_id`` are given; when the
  resolved document&#x27;s entity type does not match the workflow
  definition; when ``document_id`` is used but the definition
  declares no entity type; or when none of ``document_ref``,
  ``document_id``, or ``body`` is provided.
- `WorkflowNotFoundError` - When the workflow definition cannot be found.
- `WorkflowStateError` - When the service rejects the start because of
  the target&#x27;s current state.

#### start\_async

```python
async def start_async(*,
                      workflow_name: str | None = None,
                      definition_id: str | None = None,
                      document_ref: Document | WorkflowDocumentRef
                      | tuple[str, str] | None = None,
                      document_id: str | None = None,
                      variables: Mapping[str, Any]
                      | WorkflowInstanceContextRepVariables | None = None,
                      body: Any | None = None) -> WorkflowInstance
```

Asynchronously start a workflow process by definition name or id.

See `start` for full argument semantics. This async sibling shares
the same normalization logic; only the API calls are awaited.

**Arguments**:

- `workflow_name` - Workflow definition name; resolves the current
  definition with that name.
- `definition_id` - Workflow definition identifier; starts that exact
  definition (a specific revision when the id is a revision id).
- `document_ref` - Bound document, ``WorkflowDocumentRef``, or
  ``(entity_type_name, document_id)`` tuple for the workflow
  target.
- `document_id` - Workflow target id when the workflow definition already
  implies the entity type.
- `variables` - Optional workflow instance variables for the started
  process.
- `body` - Advanced escape hatch for raw workflow context payloads.
  

**Returns**:

  The created workflow instance wrapper.
  

**Raises**:

- `WorkflowOperationError` - When neither or both of ``workflow_name``
  and ``definition_id`` are given; when ``body`` is combined with
  any of ``document_ref``/``document_id``/``variables``; when
  both ``document_ref`` and ``document_id`` are given; when the
  resolved document&#x27;s entity type does not match the workflow
  definition; when ``document_id`` is used but the definition
  declares no entity type; or when none of ``document_ref``,
  ``document_id``, or ``body`` is provided.
- `WorkflowNotFoundError` - When the workflow definition cannot be found.
- `WorkflowStateError` - When the service rejects the start because of
  the target&#x27;s current state.

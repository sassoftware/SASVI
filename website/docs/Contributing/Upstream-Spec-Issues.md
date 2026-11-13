---
sidebar_position: 4
---

# Upstream spec issues

> **The authoritative post-generation patch inventory is
> `python -m tools.generate_sdk --list-patches`**. It is rendered live from
> the registry in `tools/generate_sdk/_patches.py` and cannot drift from the
> code. This document is the curated *upstream discussion*: which workarounds
> exist because of API/spec defects, what the upstream fix would look like,
> and which could be deleted if SAS API teams fixed the source specs.

## Purpose

This report analyzes every patch or normalization step that the SDK applies to the committed
OpenAPI definitions before generation, during generation configuration, and after generation.

The goal is to make it easy to discuss with the corresponding SAS API teams:

- which issues are true API or OpenAPI contract defects
- which issues are generator limitations or SDK packaging decisions
- which changes could be eliminated upstream
- what the upstream fix would need to look like

Primary implementation source: `tools/generate_sdk/` (normalization in
`_normalize.py`, post-generation patches in `_patches.py`).

## Executive summary

The SDK generation pipeline is not a pure "generate from spec and commit the result" workflow.
It performs a deterministic normalization pass over the source OpenAPI documents, configures
content-type overrides for the generator, and then applies a small set of hardcoded
post-generation file patches for known model and parsing defects.

The patch surface falls into three groups:

1. `API/spec defects that should ideally be fixed upstream`
   Examples: missing or ambiguous media types, duplicate or weak `operationId`s, missing enum
   values, inaccurate response shapes, missing security metadata, and inconsistent collection vs
   singleton response schemas.

2. `Generator limitations or generation-stability workarounds`
   Examples: stripping `title` and examples, hoisting shared schemas, ensuring `array.items`
   exists, and schema renames to avoid codegen naming collisions.

3. `SDK-owned synthesis that is unlikely to move upstream`
   Examples: generating `_operation_index.py`, generating the raw facade modules under
   `src/sasvi/api`, and formatting the output with `ruff`.

For API-team discussion, the most important upstream candidates are:

- content types and vendor media types
- response schema accuracy
- enum completeness
- operation ID quality
- bearer auth and server metadata in the source specs
- any endpoint that returns multiple shapes under the same media type

## Ordered patch inventory

The numbered stages below describe the pipeline order. For the
**post-generation** patches (stages 18 to 23), the live registry
(`python -m tools.generate_sdk --list-patches`) is authoritative. It carries
the per-patch ids, exact target files, and upstream notes.

| Order | Stage | Patch / synthesis | Category | Upstream candidate |
| --- | --- | --- | --- | --- |
| 1 | Pre-generation spec normalization | Remove `x-sas-internal` operations and tags | API/spec | Yes |
| 2 | Pre-generation spec normalization | Strip `x-sas-internal` keys recursively | API/spec hygiene | Partial |
| 3 | Pre-generation spec normalization | Strip `example` and `examples` recursively | Generator stability | Usually no |
| 4 | Pre-generation spec normalization | Strip schema `title` values | Generator stability | Usually no |
| 5 | Pre-generation spec normalization | Remove `date` / `date-time` formats from header parameters | API/spec | Yes |
| 6 | Pre-generation spec normalization | Remove request-body media types with no schema | API/spec | Yes |
| 7 | Pre-generation spec normalization | Hoist shared `fieldValues` object schemas | Generator stability / spec quality | Yes |
| 8 | Pre-generation spec normalization | Add `items: {}` to arrays that omit `items` | API/spec | Yes |
| 9 | Pre-generation spec normalization | Rewrite `/admin/lists` JSON response to `oneOf` list-or-singleton | API/spec | Yes |
| 9b | Pre-generation spec normalization | Add the two scenario keys `scenarioRep` omits | API/spec | Yes |
| 9c | Pre-generation spec normalization | Type the queue-metrics response items | API/spec | Yes |
| 10 | Pre-generation spec normalization | Remove generic `application/json` variants for SAND when vendor types exist | API/spec | Yes |
| 11 | Pre-generation spec normalization | Remove non-JSON vendor variants when JSON is already available | API/spec | Yes |
| 11b | Pre-generation spec normalization | Collapse duplicate binary request media types | API/spec | Yes |
| 12 | Pre-generation spec normalization | Rename specific schemas to avoid collisions | Generator limitation / spec naming quality | Partial |
| 13 | Pre-generation spec normalization | Normalize weak or duplicate `operationId`s | API/spec | Yes |
| 14 | Pre-generation spec normalization | Inject bearer auth security metadata | API/spec | Yes |
| 15 | Pre-generation spec normalization | Replace `servers` with SDK-relative base paths | API/spec / packaging | Partial |
| 16 | Generator config | Apply content-type overrides | API/spec | Yes |
| 17 | Generator config | Run `ruff` import-sort and formatting hooks | SDK-owned | No |
| 18 | Post-generation patch | Make selected enum checks case-insensitive | API/spec/runtime mismatch | Partial |
| 19 | Post-generation patch | Extend missing enum values | API/spec | Yes |
| 20 | Post-generation patch | Relax `ExtendedScenarioFiredEventRep.value` parsing | API/spec | Yes |
| 21 | Post-generation patch | Fix SAND `SearchResponse.visualizations` parsing | API/spec | Yes |
| 22 | Post-generation patch | Add default SAND `Accept` headers | API/spec | Yes |
| 23 | Post-generation patch | Accept undocumented success status codes | API/spec | Yes |
| 24 | Post-generation synthesis | Generate `_operation_index.py` | SDK-owned | No |
| 25 | Post-generation synthesis | Generate raw facade modules in `src/sasvi/api/*.py` | SDK-owned | No |

## Detailed analysis

## 1. Remove `x-sas-internal` operations and tags

Implementation:
- `remove_internal_operations(...)`

What it does:
- removes any operation with `x-sas-internal: true`
- removes any operation whose tag is marked `x-sas-internal: true`, and drops the tag
- prunes empty paths afterward

History: only the operation-level flag used to be honoured, so the eight operations under
the Workflows `Settings` tag (which carries the flag at tag level only) were generated and shipped
in `client.api.workflows`. They are gone now.

The SDK now pins the developer.sas.com copies. SAS strips internal operations,
parameters and schemas from those before publishing, with one exception: the Workflow spec drops
its top-level `tags` list, and with it the `x-sas-internal` flag on `Settings`, but keeps the eight
operations under that tag. `KNOWN_INTERNAL_TAGS` in `tools/generate_sdk/_normalize.py` pins the tag,
so the generator still removes them:

- `POST /settings/administrators` (`createAdministratorSetting`),
  `GET /settings/administrators` (`getAdministratorSettings`),
  `HEAD /settings/administrators` (`headersForAdministratorSettings`),
  `DELETE /settings/administrators` (`deleteAdministratorSettings`),
  `GET /settings/administrators/{settingId}` (`getAdministratorSetting`),
  `HEAD /settings/administrators/{settingId}` (`headersForAdministratorSetting`),
  `PUT /settings/administrators/{settingId}` (`updateAdministratorSetting`),
  `DELETE /settings/administrators/{settingId}` (`deleteAdministratorSetting`)

The fuller exports pinned before also flagged the Data Hub `/access` operations and Workflow
`POST /` (`createWorkflow`). The published copies leave those out entirely.

Why the patch exists:
- internal SAS operations should not be part of the public SDK surface

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- remove the `Settings` operations from the published Workflow spec, as is already done for every
  operation-level internal flag, or keep the tag's `x-sas-internal` flag when publishing

Priority:
- `Medium`

## 2. Strip `x-sas-internal` keys recursively

Implementation:
- `deep_strip_key(..., "x-sas-internal")`

What it does:
- removes the marker everywhere after internal operations are filtered out

Why the patch exists:
- keeps the normalized spec clean and avoids carrying generator-irrelevant metadata through the
  output

Can this be fixed upstream?
- `Partial`

What the upstream fix would need:
- not strictly required
- could be avoided if external specs were already prefiltered and free of internal-only extensions

Priority:
- `Low`

## 3. Strip `example` and `examples`

Implementation:
- `deep_strip_key(..., "example")`
- `deep_strip_key(..., "examples")`

What it does:
- removes all example payloads before generation

Why the patch exists:
- examples often add churn and can trigger generator instability without affecting runtime models

Can this be fixed upstream?
- `Usually no`

What the upstream fix would need:
- only relevant if example payloads are currently malformed and causing generator issues
- otherwise this is an SDK generation policy choice

Priority:
- `Low`

## 4. Strip schema `title`

Implementation:
- `strip_schema_titles(...)`

What it does:
- removes `title` from path schemas and component schemas

Why the patch exists:
- `openapi-python-client` can use titles in ways that create noisy or unstable naming behavior

Can this be fixed upstream?
- `Usually no`

What the upstream fix would need:
- this is mostly a generator-stability choice
- alternatively the code generator would need better title-handling semantics

Priority:
- `Low`

## 5. Remove `date` and `date-time` formats from header parameters

Implementation:
- `normalize_header_parameter_formats(...)`

What it does:
- for header parameters only, removes `format: date` and `format: date-time` from string schemas

Why the patch exists:
- header values are transmitted as strings, and generated typed date/datetime coercion around
  headers is often brittle or incorrect

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- model these header parameters as plain strings unless the API contract truly requires structured
  RFC date handling and generator support is known-good

Priority:
- `Medium`

## 6. Remove request-body media types with no schema

Implementation:
- `remove_body_media_types_without_schema(...)`

What it does:
- drops request-body content entries where the media type exists but has no schema

Why the patch exists:
- generator cannot safely create request code for content entries that do not declare a schema

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- for every request content type, either:
  - provide a valid schema, or
  - remove the content type from the OpenAPI document

Priority:
- `High`

## 7. Hoist shared `fieldValues` object schemas

Implementation:
- `hoist_shared_field_value_schemas(...)`

What it does:
- turns inline `document.fieldValues` into `#/components/schemas/DocumentFieldValues`
- turns inline `relationshipLink.fieldValues` into
  `#/components/schemas/RelationshipLinkFieldValues`

Why the patch exists:
- large inline anonymous objects produce unstable or hard-to-reuse generated model names
- shared objects are cleaner as named components

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- define these objects once in `components.schemas`
- reference them instead of repeating inline `additionalProperties` objects

Priority:
- `Medium`

## 8. Add `items: {}` to arrays that omit `items`

Implementation:
- `ensure_array_items(...)`

What it does:
- walks the spec and inserts `items: {}` on arrays with no `items` and no `prefixItems`

Why the patch exists:
- array schemas without `items` are incomplete in OpenAPI 3.x and cause codegen ambiguity

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- all array schemas should define `items`
- even if the element type is unconstrained, that should be expressed explicitly

Priority:
- `High`

## 9. Normalize `/admin/lists` JSON response to `oneOf`

Implementation:
- `normalize_reference_list_list_response(...)`

What it does:
- on Data Hub `GET /admin/lists`, if `application/json` and
  `application/vnd.sas.collection` disagree, rewrites the JSON media type to:
  - `oneOf(referenceList, referenceListSummaryCollection)`

Why the patch exists:
- the endpoint can apparently return either a single reference list or a collection depending on
  usage, but the JSON media type alone does not describe both shapes correctly

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- ideally the endpoint should return one stable shape per route
- if dual-shape behavior is intentional, the spec should declare it explicitly with `oneOf`
- if vendor and JSON media types differ semantically, that difference must be described clearly

Priority:
- `High`

## 9b. Add the scenario keys `scenarioRep` omits

Implementation:
- `extend_scenario_rep(...)`

What it does:
- on Alerts, adds `scenarioDescription` and `strategyId` to the published `scenarioRep` schema
- when `scenarioCollectionRep.items` refers to `alertRep` and the spec has no `scenarioRep`,
  restores the v6 `scenarioRep` schema and points the items at it
- fails generation when `scenarioCollectionRep.items` is any other shape, or when `scenarioRep`
  declares either key itself, so the rewrite is deleted once upstream adds them

Why the patch exists:
- `GET /strategies/{strategyId}/scenarios` answers with scenarios, but older Alerts specs typed
  `scenarioCollectionRep.items` as `alertRep`, so every scenario parsed into an alert with every
  field unset. Alerts v6 fixed this; Alerts v9 (Viya 2026.10) reintroduced it and dropped
  `scenarioRep` from the spec
- the v6 `scenarioRep` declares `scenarioId`, `scenarioName`, `version`, `links` and the
  audit fields, but not `scenarioDescription` or `strategyId`, which a live tenant sends
  (2026-09-30). Without them, `ScenarioRecord.scenario_description` and `.strategy_id` read as
  `None`

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- `scenarioDescription` and `strategyId` in `scenarioRep`
- a note that an unknown strategy answers `200` with an empty collection, not `404`

Priority:
- `Low`

## 9c. Type the queue-metrics response items

Implementation:
- `type_queue_metrics_items(...)`

What it does:
- on Alerts, adds a `queueMetricsRep` schema and makes it the item type of the
  `getQueueMetricsByStrategy` response
- fails generation when the response is no longer an array of bare objects

Why the patch exists:
- `GET /strategies/{strategyId}/queues/metrics` declares `type: array` of `type: object` with no
  properties, so the generated item model has no field
- a live tenant sends `id`, `name`, `active_alerts`, `num_serviceable`, `high_count`, `med_count`,
  `low_count`, `none_count`, `unscored_count`, `median_score`, `median_age` and `oldest`, with both
  ages in hours (2026-09-30)

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- an item schema with those properties and their units
- the format of the required `today` query parameter. The description gives one example, and a
  live tenant accepts `YYYY-MM-DD`, `YYYY-MM-DDT00:00:00Z` and `YYYY-MM-DDT00:00:00.000Z`
- a note that an unknown strategy answers `200` with `[]`, although the spec documents `404`

Priority:
- `Medium`

## 10. Remove generic `application/json` variants for SAND when vendor types exist

Implementation:
- `remove_generic_json_variants_for_sand(...)`

What it does:
- for SAND requests and responses, drops `application/json` whenever a
  `application/vnd.sas.*` media type is present

Why the patch exists:
- the SAND APIs appear to require or prefer vendor media types for correct behavior
- leaving both variants in place encourages generated code to choose generic JSON headers that are
  less precise or incorrect

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- publish only the vendor media types when they are the true contract
- do not also publish interchangeable `application/json` entries unless the server truly accepts
  and returns them with identical semantics

Priority:
- `High`

## 11. Remove non-JSON vendor variants when JSON is already available

Implementation:
- `remove_non_json_vendor_variants_when_json_available(...)`

What it does:
- removes vendor media types such as `application/vnd.sas.collection` when the same request or
  response already declares `application/json`
- only removes vendor media types that are not JSON-based

Why the patch exists:
- these non-JSON vendor types often behave as JSON payloads in practice but confuse codegen and
  content-type selection

Current concrete media-type overrides generated from the normalized specs:

### Alerts

- `application/vnd.sas.collection/json -> application/json`
- `application/vnd.sas.investigate.action.type/json -> application/json`
- `application/vnd.sas.investigation.triage.alert/json -> application/json`
- `application/vnd.sas.investigation.triage.report.details.user.date.query/json -> application/json`
- `application/xml -> text/plain`
- `application/zip -> application/octet-stream`

### Data Hub

- `*/* -> application/octet-stream`
- `application/json-patch -> application/json`
- `application/vnd.sas.collection -> application/json`
- `application/vnd.sas.investigation.data.document.filter.request -> application/json`
- `application/vnd.sas.investigation.data.document.id.request -> application/json`

### Files

- `*/* -> application/octet-stream`

### Transport

- `application/vnd.sas.zip -> application/octet-stream`
- `application/zip -> application/octet-stream`

Why the patch exists:
- the published content types are not always generator-friendly or protocol-accurate for JSON
  transport

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- publish JSON media types as `application/json` or `application/*+json`
- avoid custom vendor types without `+json` when the payload is actually JSON
- publish `application/json-patch+json` instead of `application/json-patch`
- use concrete binary content types where possible instead of `*/*`

Priority:
- `High`

## 11b. Collapse duplicate binary request media types

Implementation:
- `collapse_duplicate_binary_request_variants(...)`

What it does:
- when a request body offers several media types that all normalize to binary
  (`application/octet-stream`), keeps one and drops the rest
- prefers a registered, non-vendor type (`application/zip` over `application/vnd.sas.zip`)

Why the patch exists:
- Transport `POST /v1/solution/importAll` accepts the same ZIP as `application/zip` and
  `application/vnd.sas.zip`. Both become `File`, so the generator emitted two identical
  `isinstance(body, File)` branches; the last one silently won, and the `Unset` import was
  dropped.

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- publish one binary media type per request body, or document which one the server prefers

Upstream documentation gap (not patched):
- the public developer.sas.com page for `importAllFromZip` does not say that the body is the raw
  ZIP bytes (not multipart, not JSON), and it shows no working request sample

Priority:
- `Low`

## 12. Rename specific schemas to avoid collisions

Implementation:
- `rename_schema(...)`

Current renames:

- `typeConfigurationFacetType -> typeConfigurationFacetTypeFacet`
- `visualizationResponseTypeFacetsGroupFacetType -> visualizationResponseTypeFacetsGroupFacetTypeResults`
- `visualizationResponseTypeTimebarInterval -> visualizationResponseTypeTimebarBucket`

Why the patch exists:
- the generator is vulnerable to confusing or colliding names when similar schemas map to the same
  Python identifier space

Can this be fixed upstream?
- `Partial`

What the upstream fix would need:
- ensure component schema names are unique, descriptive, and stable enough not to collide after
  Python name normalization
- some of this is also a generator limitation, not only a spec problem

Priority:
- `Medium`

## 13. Normalize weak or duplicate `operationId`s

Implementation:
- `normalize_operation_ids(...)`

What it does:
- replaces duplicate `operationId`s
- replaces weak IDs such as `root` and `headersForRoot`
- uses a deterministic path- and tag-based naming algorithm

Why the patch exists:
- generated method names must be unique and stable

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- every operation in every published spec should have a unique, descriptive `operationId`
- root endpoints should still use meaningful names, not generic placeholders

Priority:
- `High`

## 14. Inject bearer auth security metadata

Implementation:
- `inject_bearer_auth(...)`
- skipped only for `saslogon`

What it does:
- adds:
  - `components.securitySchemes.bearerAuth`
  - top-level `security: [{"bearerAuth": []}]`

Why the patch exists:
- the SDK expects bearer-auth service specs to advertise that contract
- some source specs do not declare it sufficiently for code generation

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- publish correct security schemes and operation/global security requirements directly in the
  service specs

Priority:
- `High`

## 15. Replace `servers` with SDK-relative base paths

Implementation:
- `extract_server_path(...)`
- final rewrite in `normalize_spec_document(...)`

What it does:
- replaces the spec `servers` array with one relative path server per service:
  - alerts: `/svi-alert`
  - datahub: `/svi-datahub`
  - sand: `/svi-sand`
  - workflows: `/svi-datahub/workflows`
  - files: `/files`
  - folders: `/folders`
  - saslogon: `/SASLogon`
  - transport: `/svi-transport`

Why the patch exists:
- the SDK wants service-relative paths that can be joined to a caller-provided base URL
- published `servers` entries are often absolute, environment-specific, or not useful for SDK
  composition

Can this be fixed upstream?
- `Partial`

What the upstream fix would need:
- ideally the specs would already publish environment-agnostic relative base paths
- however some of this is an SDK packaging decision because the client composes multiple services
  under one configurable Viya base URL

Priority:
- `Medium`

## 16. Apply content-type overrides in generator config

Implementation:
- `collect_media_type_overrides(...)`
- written into generated `openapi-python-client.json`

What it does:
- tells `openapi-python-client` to map problematic source content types onto generator-friendly
  content types such as `application/json`, `application/octet-stream`, or `text/plain`

Why the patch exists:
- even after normalization, some source media types are still unsuitable for direct codegen

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- publish correct content types in the source spec so these overrides become unnecessary

Priority:
- `High`

## 17. Run `ruff` import-sort and formatting hooks

Implementation:
- generator config `post_hooks`

What it does:
- runs:
  - `ruff check . --fix-only --extend-select=I`
  - `ruff format .`

Why the patch exists:
- keeps generated output deterministic and readable

Can this be fixed upstream?
- `No`

What the upstream fix would need:
- not an API issue

Priority:
- `None`

## 18. Make selected enum checks case-insensitive

Implementation:
- `add_case_insensitive_enum_check(...)`

Patched generated files:

- `models/sheet_cell_type.py`
- `models/participant_rep_type.py`

What it does:
- changes the generated enum-check helper to accept mixed-case input by normalizing to uppercase

Why the patch exists:
- runtime payloads do not always match the exact enum casing declared by the spec

Can this be fixed upstream?
- `Partial`

What the upstream fix would need:
- best fix: API responses should consistently emit enum values exactly as declared in the spec
- alternative fix: widen the schema if the backend is truly case-insensitive and mixed-case values
  are expected
- OpenAPI itself does not have a standard "case-insensitive enum" construct, so exact-value
  consistency is preferred

Priority:
- `Medium`

## 19. Extend missing enum values

Implementation:
- `add_enum_value(...)`

Current enum extensions:

- `models/data_field_data_type.py`: add `USER_GROUP`
- `models/type_category.py`: add `transactionRelationship`

Why the patch exists:
- these values are used by the runtime or returned by the platform, but are absent from the source
  enum definitions

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- add the missing enum literals to the corresponding OpenAPI schema definitions

Priority:
- `High`

## 20. Relax `ExtendedScenarioFiredEventRep.value` parsing

Implementation:
- `patch_extended_scenario_fired_event_value(...)`

Patched generated files:
- `models/extended_scenario_fired_event_rep.py` (P-07)
- `models/scenario_fired_event_rep.py` (P-41, same defect: `GET /alerts/{id}/scorecard` returns
  scalar `value`s inside `entityScenarios[].scenarios[]`, live-verified 2026-09-12)
- `models/scenario_fired_event_flat_rep.py` (P-42, same defect on
  `GET /scenarioFiredEvents/{id}`)

What it does:
- changes parsing so `value` may be:
  - `UNSET`
  - a dict parsed into the generated `...Value` model
  - any other raw value passed through as-is

Why the patch exists:
- the source schema models `value` too narrowly as an object
- real payloads apparently sometimes use a scalar or otherwise non-dict value

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- redefine the schema for `value` to match the real payload shape
- likely `oneOf` or an unconstrained JSON value, depending on the backend contract

Priority:
- `High`

## 21. Fix SAND `SearchResponse.visualizations` parsing

Implementation:
- `patch_sand_search_response_visualizations(...)`

Patched generated file:
- `models/search_response.py`

What it does:
- accepts either:
  - an iterable list of visualizations, or
  - a mapping whose values should be iterated

Why the patch exists:
- the generated model expects one shape, but runtime payloads can behave like a map

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- correct the response schema so `visualizations` matches the actual server payload
- if the field is polymorphic, declare that with `oneOf`

Priority:
- `High`

## 22. Add default SAND `Accept` headers

Implementation:
- `add_default_accept_header(...)`

Patched generated request modules:

- `api/search/search.py` -> `Accept: application/vnd.sas.sand.search.response+json`
- `api/network/graph_search.py` -> `Accept: application/vnd.sas.sand.graph+json`
- `api/network/graph_traversal.py` -> `Accept: application/vnd.sas.sand.graph+json`
- `api/network/paths_search.py` -> `Accept: application/vnd.sas.collection+json`
- `api/network/related_objects_search.py` -> `Accept: application/vnd.sas.collection+json`
- `api/search/highlight.py` -> `Accept: application/vnd.sas.sand.highlighting+json`
- `api/index/create_indices.py` -> `Accept: application/json`
- `api/index/create_index.py` -> `Accept: application/json`
- `api/administration/admin_operation.py` -> `Accept: application/json`
- `api/configuration/create_synonyms.py` -> `Accept: application/json`
- `api/configuration/delete_synonyms.py` -> `Accept: application/json`

The last five operations declare no request header and no request body, so the
patch adds the headers dict as well when the generated module builds none.

The same helper sets the `Accept` header on two svi-transport operations:

- `api/export/export_all.py` -> `Accept: application/zip`
- `api/import_/import_all_from_zip.py` -> `Accept: application/json`

Why the patch exists:
- the SAND service requires precise vendor `Accept` headers for correct response shapes
- the raw generator does not reliably install these headers by default

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- the source SAND OpenAPI documents should clearly describe vendor response media types and allow
  the generator to infer the correct default `Accept` header without manual patching

Priority:
- `High`

## 23. Accept undocumented success status codes

Implementation:
- `add_success_status_case(...)`

Patched generated file:
- `api/documents/bulk_upload_internal_documents.py` -> also parse `200`

Not patched: the SAND index and synonym writes. `POST /admin/indices` and
`POST /admin/indices/{type}` document only `200` where SAND also answers `201`,
and the synonym `POST` and `DELETE` document only `201` and `204` where SAND
answers `200`, `201` or `204`. Their callers read the reply's status and body
through `sasvi._generated_reply.generated_reply` and keep their own status sets,
so no parser change is needed.

What it does:
- adds a success branch for a status code the service really returns but the
  spec never declared, parsing it into the same model as the documented code

Why the patch exists:
- Data Hub `POST /documents/bulk` documents only `201`, but the running service
  answers `200` with a `bulkOperationResultCollection` body
- the generated parser therefore fell through to
  `raise UnexpectedStatus(200, ...)` on every **successful** bulk upsert, after
  the server had already written the documents
- the sibling endpoint `POST /links/bulk` documents `200` and was never
  affected, so the two bulk endpoints disagree with each other in the same spec

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- document the status code `POST /documents/bulk` actually returns
- and make the two bulk endpoints agree: today one spec declares `200` for
  `/links/bulk` and `201` for `/documents/bulk` while the service returns `200`
  for both

Priority:
- `High`. An undocumented **success** status is worse than an undocumented
  error status. It turns a completed write into a client-side exception, so the
  caller cannot tell a successful bulk load from a failed one, and cannot
  recover the ids the server assigned.

## 24. Generate `_operation_index.py`

Implementation:
- `write_operation_index(...)`

What it does:
- creates a machine-readable index of generated operation modules and which callable to use:
  - `sync`
  - `sync_detailed`
  - `asyncio`
  - `asyncio_detailed`

Why the patch exists:
- the SDK uses this as an internal indirection layer to synthesize stable raw service facades

Can this be fixed upstream?
- `No`

What the upstream fix would need:
- not an API issue
- this is SDK infrastructure

Priority:
- `None`

## 25. Generate raw facade modules

Implementation:
- `render_facade_module(...)`
- `write_service_facade(...)`

What it does:
- generates concrete raw facade classes such as:
  - `AlertsAPI`
  - `DatahubAPI`
  - `SandAPI`
  - `WorkflowsAPI`
- syncs them into `src/sasvi/api/*.py`

Why the patch exists:
- the SDK wants one stable `client.api.<service>` namespace instead of exposing raw operation
  modules directly

Can this be fixed upstream?
- `No`

What the upstream fix would need:
- not an API issue
- this is SDK packaging

Priority:
- `None`

## 26. Declare missing `If-Match` headers

Implementation:
- `declare_if_match_on_alert_updates(...)` (`ALERT_UPDATES_MISSING_IF_MATCH`)
- `declare_if_match_on_document_put(...)` (`DATAHUB_UPDATES_MISSING_IF_MATCH`)
- `declare_if_match_on_file_deletes(...)` (`DATAHUB_DELETES_MISSING_IF_MATCH`)

What it does:
- adds an optional string `If-Match` header parameter to each listed operation before
  generation, so the generated function takes `if_match=`
- the Data Hub file deletes are `deleteFile` (`DELETE /documents/{objectTypeName}/{objectId}/files/{fileId}`)
  and `deleteDocumentAttachments` (`DELETE /documents/{entityTypeName}/{documentId}/attachments/{attachmentId}`)

Why the patch exists:
- the services honour `If-Match` on these operations and answer `412` when the ETag is stale,
  but the specs do not declare the header, so the generated operations could not send it
- the SDK sends it on every alert-plane update, on the locked document PUT, and on every
  attachment or image delete, which fails closed on a `412`

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- declare `If-Match` (and the `412` response) on every operation that honours it
- each entry fails the build once upstream declares the header, so it is removed then

Priority:
- `High`. Without the header a caller of the published spec cannot make these writes conditional.

## 27. Fix the Files raw upload (`createNewFile`)

Implementation:
- `fix_raw_upload_operation(...)` (spec normalization, `FILES_RAW_UPLOAD`)
- `keep_declared_content_type(...)` (patch P-62)
- `strip_path_fragment(...)` (patch P-63)

What it does:
- types the `*/*` request body of `POST /files#rawUpload` as `{type: string, format: binary}`,
  so the generated body is a `File`
- declares an optional `Content-Length` header parameter
- turns the body's `headers["Content-Type"] = "*/*"` into a default, so the `Content-Type` header
  parameter reaches the wire
- writes the request path as `/files`, without the `#rawUpload` fragment

Why the patch exists:
- the spec types the body as the `file` schema, a plain string, while the generated code reads
  `body.payload`, so the operation could not upload anything
- it declares `Content-Type` both as a header parameter and through the `*/*` body; the generator
  sets one and then the other, so every file would be stored as `*/*`
- a streamed body without a length is sent chunked; the SDK sends the length of the caller's file
- the fragment only tells this upload from the multipart one on the same path, and would otherwise
  show on every request URL

Can this be fixed upstream?
- `Yes`, except the fragment, which is how OpenAPI lists two request shapes under one path

What the upstream fix would need:
- type the raw upload body as binary
- describe the file's media type through the request body alone, not also as a header parameter

Priority:
- `High`. As published, the raw upload cannot send a file with its media type.

## 28. Send the request media types the services accept

Implementation:
- `replace_content_type_literal(...)` (patch P-64) on `api/relationship_links/bulk_upsert_links.py`
- `type_suppressed_scenario_create_body(...)` (spec normalization, alerts)
- `add_default_accept_header(...)` (patches P-65 and P-66), `Accept: application/json`

What it does:
- `POST /links/bulk` sends `application/vnd.sas.collection+json` instead of the declared
  `application/vnd.sas.collection`
- `POST /suppressedScenarios` takes a `suppressedScenarioCollectionRep` sent as
  `application/vnd.sas.collection+json;version=2`, instead of a single `suppressedScenarioRep` in
  `application/json` or the triage vendor type

Why the patch exists:
- the service answers 415 to every media type the spec declares for these two requests
  (live-verified: bulk links 2026-09-12, suppressed scenarios 2026-09-13); the SDK sent them by
  hand until the generated operations could carry the accepted type

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- declare `application/vnd.sas.collection+json` for `POST /links/bulk`, as `POST /documents/bulk`
  already does
- declare the version-2 collection body for `POST /suppressedScenarios`

Priority:
- `High`. Neither request can succeed as the spec describes it.

## 29. Replies the bindings cannot read

Implementation:
- not patched: the handwritten layer reads these replies through
  `sasvi._generated_reply.generated_reply`, which returns the status, body and headers whether
  the generated parser succeeded or raised
- `add_default_accept_header(...)` (patches P-67 and P-68) on `api/async_jobs/create_async_job.py`
  and `api/documents/patch_document.py`
- `MalformedResponse` keeps the refused body's `Content-Type` and `ETag` (patch P-47)

Affected operations:
- `POST /admin/asyncJobs`: the documented `task` puts its name inside `parameters`, but the
  schema requires a top-level `name`, so the 201 echo of a job with tasks fails to parse
- `POST /documents`: the 201 is `enrichedDocument` or `documentAndLink`
- `GET /admin/relationships` (Data Hub) and `GET /admin/config/types` (SAND): the reply is a bare
  list or a single object depending on the tenant, while the spec declares one shape

Can this be fixed upstream?
- `Yes`

What the upstream fix would need:
- make `task.name` optional, or document it at the top level as the schema requires
- declare the list-or-object replies as `oneOf`, or return one shape

Priority:
- `Medium`. The requests work; generated parsers that trust the spec fail on valid replies.

## Open upstream asks (not patched)

Spec gaps the SDK works around in the handwritten layer rather than in the generator. Each is
worth raising with the API owners; none changes generated code.

### Unpublished job status and cancel endpoints

The datahub spec publishes `POST /admin/asyncJobs` (job submission) and nothing else. On a live
tenant, job status is served by `GET /SASVisualInvestigator/jobMonitor/jobs` and cancel by
`DELETE /svi-indexer/jobs/{id}`; neither has a published OpenAPI document (checked
`openapi_definitions/SOURCES.md` and the developer.sas.com Visual Investigator list). The SDK
follows the "documented endpoints only" rule, so `client.admin.indexing` can start a job but
`IndexingJob` has no `refresh()` and there is no `sasvi jobs` CLI group.

What the upstream fix would need:
- publish the job monitor (status) and indexer (cancel) APIs, or add status/cancel operations to
  the datahub `asyncJobs` resource

Priority:
- `High`

### `PUT /workflows/{id}` wants an HTTP-date, not the int64 the spec declares

`If-Unmodified-Since` on `updateWorkflow` is typed `integer/int64`, but the service rejects that
form (`"1778537384754" is not a valid date for the header "If-Unmodified-Since"`, live-verified
2026-09-13) and accepts an RFC 7231 HTTP-date, compared at second precision. The SDK floors
`lastUpdatedAt` to the second and sends the date string.

What the upstream fix would need:
- type the header as an HTTP-date string, or accept epoch milliseconds as documented

Priority:
- `High` (the documented form can never establish a precondition)

### `PUT /workflows/{id}` rejects its own `GET` representation

The request body is documented as "the representation of the workflow definition", but sending
the fetched `workflowRep` back unchanged answers 400 84033 (name and entity details cannot be
modified) or 84047 (audit details cannot be modified). Live-verified 2026-09-13: `name`,
`entityName`, `entityId`, `entityLabel`, `workflowVersion`, `createdAt`, `createdBy`,
`lastUpdatedAt` and `lastUpdatedBy` must be absent, and `graphicalModel`,
`entityDefinedProcessVariables`, `xmlModel` or `userDefinedProcessVariables` create a new version
even when identical. Only the latest version accepts `PUT` or `GET /workflows/{id}` (an older
revision id answers 400 84002; `GET /workflows/revisions/{id}` reads it). The SDK sends the
spec example's minimal shape plus the caller's changes.

What the upstream fix would need:
- document the writable subset (or make the endpoint ignore read-only fields), and document the
  "any model field versions" rule and the latest-version restriction

Priority:
- `Medium`

### `PUT /logicExpressions/{id}` requires the audit fields to be echoed

The update answers 400 `The field "modifiedTimeStamp" is required` when the body carries only
the writable fields (live-verified 2026-09-13). `LogicExpressionsService.update` therefore
fetches the expression and lays the typed fields over it.

What the upstream fix would need:
- drop the audit-field requirement, or document it on the request schema

Priority:
- `Low`

### `POST /suppressedScenarios` accepts neither documented request media type

The spec offers `application/json` and
`application/vnd.sas.investigation.triage.suppressed.scenario+json` for a single-item body;
both answer 415. The service's remediation names the only accepted type,
`application/vnd.sas.collection+json;version=2`, with the item wrapped in an `items`
collection, and it answers 200 with a collection (live-verified 2026-09-13). The generated
binding cannot send that shape, so `SuppressedScenariosService.create` posts the collection
through the generated client's httpx2 client and returns the first item.

What the upstream fix would need:
- document the collection request/response media type and shape (or accept the single-item
  body the spec describes)

Priority:
- `Medium` (the documented operation cannot succeed as specified)

### Alert history actions expose their key only in the `self` link

`GET /alerts/{id}/history/actions` items carry no `alertActionSk` (or any key field); the
surrogate key that `GET /alerts/{id}/history/actions/{alertActionSk}` needs appears only as the
last segment of the item's `self` link (live-verified 2026-09-13). The SDK parses the link.

What the upstream fix would need:
- add the key to the item representation

Priority:
- `Low`

### `POST /documents/{entityTypeName}` request media types lack `+json`

The datahub spec's `requestBody` for `getFilteredDocumentCollection` declares
`application/vnd.sas.investigation.data.document.filter.request` and
`...document.id.request` (no suffix), while the operation's own description tables and the
service want the `+json` forms; the suffix-less types answer 400 `The media type "..." is
invalid` (live-verified 2026-09-13). Generator patches P-44/P-45 rewrite the two literals.

What the upstream fix would need:
- declare the `+json` request media types in `requestBody.content`

Priority:
- `Medium` (every filtered or batch document read is affected)

### Relationship-link validity bounds are silently dropped without a validity window

`PUT /links/{id}` accepts `validFrom`/`validTo` on a relationship type that defines no validity
window, increments the link version, and stores neither bound (live-verified 2026-09-13). A 400
or a documented "ignored unless configured" note would let clients tell the two apart.

What the upstream fix would need:
- reject or document the ignored fields

Priority:
- `Low`

### `PUT /logicExpressions/{id}` documents 412/428 without a precondition header

The alerts spec lists `412 Precondition Failed` and `428 Precondition Required` responses for the
logic-expression update, but declares no `If-Match` / `If-Unmodified-Since` parameter, so the
generated `update` cannot send one. `LogicExpressionsService.update` surfaces both statuses as
`AdminOperationError` with the server text.

What the upstream fix would need:
- declare the precondition header the service checks, or drop the 412/428 responses

Priority:
- `Medium`

### `JobParameters` and `TaskParameters` typed as string maps while the examples send arrays and booleans

Both datahub schemas are `additionalProperties: string`, yet the published examples send
`filters` as an array of objects and `indexAssociatedObjects` as a boolean. A client that trusts
the schema (like `submit_async_job`, which JSON-stringifies non-strings) sends the wrong wire
shape; `IndexingRequest.to_payload()` therefore builds the `Job` from the example shape directly.

What the upstream fix would need:
- type `parameters` as a free-form object (`additionalProperties: {}`), or model the
  `SEARCH_INDEX_LOADER` parameters explicitly

Priority:
- `Medium`

### `PATCH /links/{id}` binding needs generator patches (codegen bug)

The datahub spec declares the link PATCH body as a JSON Patch array, with the media type
`application/json-patch`, and its `If-Match` header as an integer. The generated
`patch_relationship_link` module tested the body with
`isinstance(body, list[JsonPatchAddOperation | JsonPatchCopyOperation | ...])`, an `isinstance`
against a parameterized generic that raises `TypeError` at call time. Patches P-49 and P-50
rewrite that check and send `application/json-patch+json`, so the raw binding now sends its body.
It still types `if_match: int` even though the ETag the service returns is a quoted string, so a
type checker rejects the real ETag. The SDK exposes no `patch()` for links:
`client.documents.relationships.update` and the bound `document.relationships.update` do a
read-modify-write through `PUT /links/{id}` with the ETag from `GET /links/@item` as `If-Match`
instead.

What the upstream fix would need:
- declare the JSON Patch body with a named schema the generator can discriminate on (as the
  document PATCH does), and type `If-Match` as a string

Priority:
- `Low`. The PUT covers every edit the PATCH would; this is a generator-visible spec wart, not a
  missing capability.

### `GET /alerts/{alertId}/history/actions` is typed as one object but returns a collection

The alerts spec declares the 200 body of `getBaseSummarizedHistoryActions` as a single
`detailedHistoryAction` (and, for the `application/vnd.sas.collection/json` variant, a single
`summarizedHistoryAction`), while the published example and the live service both return a
`vnd.sas.collection` whose `items` carry `actionType`, `action`, `objectType`, `objectId`,
`objectVersion`, `createdBy`, `createdAt` and an optional `items` list of detail blocks. The
schema's own field names (`type.name`, `user`, `timestamp`, `details`) only appear on the by-key
`GET /alerts/{alertId}/history/actions/{alertActionSk}` response, and the `alertActionSk` surrogate
key that endpoint takes is not shown in any example. The generated operation therefore parses the
collection into one `DetailedHistoryAction` whose `additional_properties["items"]` holds the rows;
`AlertAuditManager.actions()` unwraps that and `AlertHistoryAction` reads the camelCase item keys
first and the schema's names second, taking the surrogate key from
`alertActionSk | alert_action_sk | actionSk | id`.

What the upstream fix would need:
- declare the 200 body as a collection schema (`allOf` of `collection` plus `items` of the action
  item schema), and add the surrogate key to the item schema and example

Priority:
- `Medium`. The SDK wrapper hides the mismatch, but any client generated from the spec parses the
  wrong shape.

### Alert history rows and action types use different field names than the spec (live)

On VI 11.1 (checked 2026-09-12) the items of `GET /alerts/{alertId}/history/actions` and of
`GET /alerts/{alertId}/history/actionTypes` carry `actionType` and `localizedMessage` (plus
`version`), not the `action` / `name` / `label` fields the spec and examples declare, and the
`actionTypes` endpoint answers `500` unless `Accept: application/vnd.sas.collection+json` is sent.
`AlertHistoryAction.action`, `AlertHistoryActionType.name` and `.label` read both spellings.

What the upstream fix would need:
- document the live field names (or emit the declared ones), and return `406` rather than `500`
  for an unsupported `Accept`

Priority:
- `Low`. Read-only, and the SDK reads both spellings.

### Workflow definition operations answer `404` with a non-JSON body (live)

`GET /workflows/{workflowId}`, `GET /revisions/{workflowId}`, `PUT /workflows/{workflowId}` and
`DELETE /workflows/{workflowId}` document a JSON `error2` on `404`, but when the client sends no
vendor `Accept` header the live service returns a non-JSON body, and the generated
`Error2.from_dict(response.json())` raised `JSONDecodeError`. Patches P-37..P-40 route those
operations through the same tolerant `_parse_error_response` the process operations already use
(P-21..P-27).

Patch P-46 now covers the general case across every service: an error body that cannot be read as its documented model is rebuilt with the real status, a status outside `HTTPStatus` no longer crashes `_build_response`, and anything still unreadable raises the generated `UnexpectedStatus` or `MalformedResponse` so the facade can translate it. P-37..P-40 stay because they also recover the service's XML error shape.

What the upstream fix would need:
- return the documented JSON error body regardless of `Accept`, or declare the actual media type

Priority:
- `Medium`. A missing definition id crashed instead of returning `None`.

### Workflow process variables use type `DURATION` (live)

VI 11.1 emits `type: DURATION` on user-defined process variables; the spec's `variableRep.type`
enum omits it, so parsing any definition that has such a variable raised `TypeError`. Patch P-36
adds the value; `sasvi.types.WorkflowVariableType` lists it.

What the upstream fix would need:
- add `DURATION` to the `variableRep.type` enum

Priority:
- `High`. Listing definitions failed outright on an affected tenant.

### Strategy scenarios carry no active or enabled state

`GET /strategies/{strategyId}/scenarios` returns `scenarioId`, `scenarioName`, `strategyId` and
`version` for each scenario, and nothing else. All 62 scenario rows on a live tenant had exactly
those four keys (2026-10-02). The alerts spec documents no other operation that reads a scenario's
state, so a client cannot tell an active scenario from a retired one. `ScenarioRecord` therefore
has no active flag. Any key a later release adds is reachable through `ScenarioRecord.raw_dict()`.

What the upstream fix would need:
- a status or active flag on the scenario item, or a documented operation that returns one
- the scenario description, which the spec's other scenario representations carry and this
  listing omits

Priority:
- `Low`. Nothing parses wrongly. A client that wants to show only active scenarios cannot.

### `POST /queues` types its collection media type as a single `queueRep`

The alerts spec declares three request media types for `POST /queues`
(`application/vnd.sas.investigation.triage.queue+json`, `application/json` and
`application/vnd.sas.collection+json`) and gives all three the `queueRep` schema. The generator
emits one `isinstance` branch per media type on the same body type, so the last one won and a
single queue went out labelled `application/vnd.sas.collection+json`. Patch P-51 keeps the
`application/json` branch, the type the sibling `PUT /queues/{id}` sends and the tier-3 live run
proved on this plane. Whether the service would have accepted the collection label for a single
object is not verified: queues are not API-creatable on the test tenant.

What the upstream fix would need:
- type the `application/vnd.sas.collection+json` variant as `queueCollectionRep` (as `/domains`
  does) or drop it

Priority:
- `Medium`

### Two report queries declare a media type that is not one

`POST /reports/dispositionHistory/users` and `POST /reports/dispositionHierarchy/users` declare
`application/vnd.sas.investigation.triage.report.details.user.date.query/json` beside
`application/json`. The subtype ends in `/json` where `+json` is meant, so the literal is not a
valid media type, and as the last generated branch it beat the valid one. Patches P-52 and P-53
keep the `application/json` branch. Section 11 above already maps the typo to `application/json`
for response parsing; the request side needed the post-generation patch because the normalizer
leaves request media types in place.

What the upstream fix would need:
- publish `application/vnd.sas.investigation.triage.report.details.user.date.query+json`

Priority:
- `Low`

### `POST /alertDispositions` answers 201 and requires fields the spec leaves optional (live)

The spec documents only a 200 response for `POST /alertDispositions`. The service answers 201
with the created disposition, so the generated parser raised on every successful create. Patch
P-54 accepts the 201. The service also refuses a create without `alertDispositionResolutionCode`
("The field ... is required", 400) and a `PUT /alertDispositions/{id}` without
`modifiedTimeStamp`, which it compares as a version (a stale value is refused with a plain
400, not a 409 or 412). The schema marks neither field required. The SDK refuses a typed create
without a resolution code before sending. A typed update reads the disposition and copies its
audit fields into the body; when the stamp is refused, the SDK reads the record again and reports
a moved stamp as `AdminConflictError`.

What the upstream fix would need:
- document the 201 response
- mark `alertDispositionResolutionCode` required on create, list its allowed values, and document
  `modifiedTimeStamp` as the version a PUT must carry, and answer a stale one with 409 or 412

Priority:
- `Medium`

### Child file links advertise routes the service does not serve (live)

A child document's file record carries `update` (PUT), `delete` (DELETE) and `addFile` (POST)
links on `/documents/{type}/{id}/children/{childType}/{childId}/files[/{fileId}]`. The Data Hub
spec defines only GET and HEAD on those routes, and the service answers 405 to the advertised
writes (and 404 to HEAD and GET on the item). The SDK follows the documented routes instead: it
attaches a child image with a `CREATE` file operation in the parent write, and deletes one with
`DELETE /documents/{childType}/{childId}/files/{fileId}`, which addresses the child as a document
of its own type. Both were verified live. The `fileOperations` field that the attach uses is not
in the spec either.

What the upstream fix would need:
- drop the child-route `update`, `delete` and `addFile` links, or serve them and add them to the
  spec
- document `fileOperations` on child entries, and that the document file routes accept a child
  type and id

Priority:
- `Medium`

### SAND `queryTypeText` omits `modes` (live)

A text query's `modes` array (`standard`, `synonym`, `phonetic`) decides whether SAND expands
synonyms or matches sound-alikes. The SAND spec's `queryTypeText` schema lists only `type`,
`language` and `text`; `modes` appears only in the highlighting examples. The VI user interface
sends `"modes": ["standard", "synonym"]` for its synonym search, and a live tenant
(2026-10-20) honours the array, echoes it in `query.modes`, and answers 400 to an unknown
value (95014) or an empty array (95053). `Q.text`, `Q.safe_text` and `Search.text` send it
through a `modes=` argument, and the handwritten `TextQueryExpr` renders it. The generated
`QueryTypeText` model carries it only as an additional property.

What the upstream fix would need:
- add `modes` to `queryTypeText`: an array of the enum `standard`, `synonym`, `phonetic`, with
  the default (`standard`) and the 400 error codes documented
- document that a synonym or phonetic mode needs the matching `*SearchEnabled` and
  `*DefaultSearchEnabled` settings and field features, and that without `standard` only the
  fields that have that feature are searched

Priority:
- `Medium`

### SAND graph operations answer `206`, which the spec does not declare (live)

`POST /graphs` answers 206 when SAND builds the graph but cancels part of the work. On a
SAS Viya Stable 2026.10 tenant (2026-11-13), a text seed that matched 446 records came back as
206 with every vertex and an `errors` list holding error 95232, "The graph metrics calculation
was cancelled because there were too many objects to process." The spec lists only 200 and 400
for `/graphs` and `/traversals`, and the `graph` schema has no `errors` property, so the
generated client raised `MalformedResponseError`. The normalizer now copies the 200 response to
206 on both operations and adds `errors` to `graph`. `GraphResult.errors` returns the list.

What the upstream fix would need:
- declare 206 on `/graphs` and `/traversals`, with the `graph` body and what each partial
  outcome means
- add `errors` (an array of `error2`) to the `graph` schema

Priority:
- `Medium`

### SAND refuses a selection that holds a query or a filter (live)

The `selection` schema documents query-based and facet-based selection: `include.query`,
`exclude.query` and `filter`. On SAS Viya Stable 2026.10 (2026-11-13), `/searches` and `/graphs`
answer every request whose selection holds any of the three with 400, error 95014 ("The request
is invalid."), even `include.query` set to `*:*`. A selection of `objectIds` or `compoundValues`
works. The SDK still sends what `SelectionSpec` builds; the search guide and the search
notebook select by id.

What the upstream fix would need:
- either accept query and filter selections as documented, or remove them from the spec
- return a message that names the rejected member instead of a bare 95014

Priority:
- `Medium`

## Categorization by likely owner

## A. Strong API-team candidates

These are the items most worth escalating to the API/OpenAPI owners:

- missing or weak `operationId`s
- missing bearer auth declarations
- media types that are wrong, ambiguous, or not JSON-safe
- request content entries without schemas
- array schemas without `items`
- response fields whose actual shape differs from the schema
- missing enum values
- endpoints that return multiple shapes under one content type
- inconsistent enum casing at runtime
- undocumented success status codes (a response code the service returns on the
  happy path that the spec never declares)

## B. Mostly generator or SDK concerns

These are less useful to raise as API defects:

- stripping `example`, `examples`, and `title`
- formatting generated output with `ruff`
- generating `_operation_index.py`
- generating raw facade modules

## C. Shared responsibility items

These have both spec-quality and generator-stability aspects:

- hoisting shared inline schemas
- schema renames to avoid Python naming collisions
- relative `servers` replacement

## Priority recommendations for API teams

If the API teams only have bandwidth for a small set of changes, this is the order I would
recommend:

1. `Fix content types`
   - use `application/json`, `application/*+json`, `application/json-patch+json`, and concrete
     binary types accurately
   - remove duplicate or misleading generic JSON alternatives where vendor types are required

2. `Fix response and request schema accuracy`
   - arrays must declare `items`
   - request bodies must declare schemas
   - polymorphic fields such as `value` and `visualizations` must match real payloads

3. `Fix operation metadata quality`
   - unique and descriptive `operationId`s
   - proper `securitySchemes` and `security`
   - better `servers` metadata where possible

4. `Fix enum completeness and runtime consistency`
   - add missing enum values
   - make server-emitted enum values match the spec exactly

5. `Fix inconsistent shape endpoints`
   - especially endpoints such as Data Hub reference list reads that can behave like singleton or
     collection responses under the same media type

## Bottom line

The SDK is compensating for a mix of:

- genuine OpenAPI contract defects
- places where runtime payloads do not match the published schema
- generator limitations around naming and content-type handling
- SDK-owned convenience synthesis

The strongest upstream wins are in media types, schema accuracy, enum completeness, security
metadata, and operation identity quality. If those improve in the source specs, a meaningful
fraction of the current normalization and post-generation patching can be removed.

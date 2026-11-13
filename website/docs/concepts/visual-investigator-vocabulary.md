# Visual Investigator vocabulary

This page is for the advanced user who is new to Visual Investigator terms that the SDK reuses.

## Data Hub

Data Hub is the VI service area that stores entity metadata, reference lists, and other
configuration records. In this SDK, `svi.admin` often builds on top of Data Hub concepts.

## SAND

SAND is Search and Discovery. In this SDK, `svi.search` is the handwritten layer over the SAND
search APIs for text search, filtering, graph traversal, and result hydration.

## Entity type vs document

An entity type is the configured schema, such as a customer-like or alert-like record type in your
deployment. A document is one stored instance of that type.

- `svi.admin.entity_types` works with the schema
- `svi.documents.get(...)` works with one stored record

## Alerting event vs scenario-fired event

An alerting event is the server-side event that creates or contributes to an alert workflow. A
scenario-fired event is the scenario-specific evidence attached to an alert.

In this SDK:

- `svi.alerts.create(...)` returns the created alerting event
- `alert.scenario_fired_events` lets you inspect or rate the scenario-specific items on an alert

## Compound values

Compound values are SAND search values that package object identity and match context in a search-
friendly form. You will see them in search results and in advanced `Q.compound(...)` flows.

## Search types

Search types are configured search definitions in VI. They shape search experiences and can be
listed from `svi.admin.search_types`.

## Insights

Insights are analyst-facing sheets attached to a document or alert. In this SDK, `document.insights`
returns bound insight handles, and `insight.cells` manages the sheet contents.

## Workspaces

Workspaces are investigation graphs attached to a document or alert. In this SDK,
`document.workspaces` returns bound workspace handles, and the handle exposes `nodes`,
`relationships`, and `layout`.

## Why this page exists

The task guides assume these VI terms once you are past the beginner stage. If a guide asks for a
domain id, search type, insight, workspace, or compound value and the term is unfamiliar, come back
here first.

## Related pages

- Need to discover real values in your own deployment: [Discover your environment](../Guides/discover-your-environment.md)
- Need the zero-to-working path: [Before you start](../before-you-start.md)
- Need the SDK object model: [Client model](./client-model.md)

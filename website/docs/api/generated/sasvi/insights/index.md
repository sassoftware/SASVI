---
sidebar_label: insights
title: sasvi.insights
---

Public surface for the insights feature layer.

Re-exports the insight sheet model, its typed cells (table, network, map,
timeline, summary, text, image, and visualization), and the per-cell result
payloads so callers can import them from ``sasvi.insights`` without reaching into
private submodules. Insights are read and written through a bound document&#x27;s
``document.insights`` manager; there is no standalone insights service.

Typed models for insight sheets and their cells.

Pydantic models mirroring the Visual Investigator insight (notesheet) payloads:
the sheet itself, its typed cells (text, image, and the static visualization
cells for table, summary, map, timeline, network, and text-analytics), and the
per-cell result payloads returned when a live visualization is rendered.

### CellDocumentRef Objects

```python
class CellDocumentRef(BaseVIEntity)
```

Reference to a document backing an insight cell&#x27;s visualization query.

### type

### id

### unique\_id

### FilterModel Objects

```python
class FilterModel(BaseVIEntity)
```

Facet filter applied to a visualization cell&#x27;s document query.

### all\_facets

### object\_types

### VisualizationOptions Objects

```python
class VisualizationOptions(BaseVIEntity)
```

Free-form rendering options for a visualization cell (schema varies by type).

### TableHitType Objects

```python
class TableHitType(BaseVIEntity)
```

Per-object-type hit tally within a table cell&#x27;s hit summary.

### hit\_count

### selected

### type

### type\_label

### TableHits Objects

```python
class TableHits(BaseVIEntity)
```

Aggregate hit counts for a table cell, broken down per object type.

### hit\_count

### hits\_per\_type

### type

### TableColumnHeading Objects

```python
class TableColumnHeading(BaseVIEntity)
```

Column heading in a rendered insight table grid.

### field

### label

### type

### TableColumn Objects

```python
class TableColumn(BaseVIEntity)
```

Column specification for insight table cells.

### field

### label

### type

#### field\_spec

```python
@classmethod
def field_spec(cls,
               field: str,
               *,
               label: str | None = None,
               type: str | None = None) -> TableColumn
```

Build a column spec from an explicit field/label/type triple.

**Arguments**:

- `field` - VI field name displayed by the column.
- `label` - Optional display label override.
- `type` - Optional visualization-specific column type.
  

**Returns**:

  A table-column specification.

#### text

```python
@classmethod
def text(cls, field: str, *, label: str | None = None) -> TableColumn
```

Build a text column spec for one field.

**Arguments**:

- `field` - VI field name displayed by the column.
- `label` - Optional display label override.
  

**Returns**:

  A text table-column specification.

#### integer

```python
@classmethod
def integer(cls, field: str, *, label: str | None = None) -> TableColumn
```

Build an integer column spec for one field.

**Arguments**:

- `field` - VI field name displayed by the column.
- `label` - Optional display label override.
  

**Returns**:

  An integer table-column specification.

### SummaryFieldSpec Objects

```python
class SummaryFieldSpec(BaseVIEntity)
```

Field specification for insight summary cells.

### field\_name

### label

### type

#### field\_spec

```python
@classmethod
def field_spec(cls,
               field_name: str,
               *,
               label: str | None = None,
               type: str | None = None) -> SummaryFieldSpec
```

Build a summary field spec from an explicit field/label/type triple.

**Arguments**:

- `field_name` - VI field name summarized by the cell.
- `label` - Optional display label override.
- `type` - Optional visualization-specific field type.
  

**Returns**:

  A summary-field specification.

#### text

```python
@classmethod
def text(cls,
         field_name: str,
         *,
         label: str | None = None) -> SummaryFieldSpec
```

Build a text summary-field spec.

**Arguments**:

- `field_name` - VI field name summarized by the cell.
- `label` - Optional display label override.
  

**Returns**:

  A text summary-field specification.

#### integer

```python
@classmethod
def integer(cls,
            field_name: str,
            *,
            label: str | None = None) -> SummaryFieldSpec
```

Build an integer summary-field spec.

**Arguments**:

- `field_name` - VI field name summarized by the cell.
- `label` - Optional display label override.
  

**Returns**:

  An integer summary-field specification.

### TimelineEventSpec Objects

```python
class TimelineEventSpec(BaseVIEntity)
```

Event specification for insight timeline cells.

### timestamp\_field

### label

### event\_label

### description\_field

### type

#### field

```python
@classmethod
def field(cls,
          timestamp_field: str,
          *,
          label: str | None = None,
          event_label: str | None = None,
          description_field: str | None = None,
          type: str | None = None) -> TimelineEventSpec
```

Build one timeline event spec from timestamp and optional description fields.

**Arguments**:

- `timestamp_field` - VI timestamp field used for the event.
- `label` - Optional display label override.
- `event_label` - Optional rendered event label.
- `description_field` - Optional VI field used as the event description.
- `type` - Optional visualization-specific event type.
  

**Returns**:

  A timeline-event specification.

### NetworkLinkSpec Objects

```python
class NetworkLinkSpec(BaseVIEntity)
```

Relationship/link specification for insight network cells.

### source

### target

### id

### label

### subtype

### type

### width

### style

#### between

```python
@classmethod
def between(cls,
            source: str,
            target: str,
            *,
            id: str | None = None,
            label: str | None = None,
            subtype: str | None = None,
            type: str | None = None,
            width: int | float | None = None,
            style: Mapping[str, Any] | None = None) -> NetworkLinkSpec
```

Build one network-link specification between two node ids.

**Arguments**:

- `source` - Source node identifier.
- `target` - Target node identifier.
- `id` - Optional explicit relationship identifier.
- `label` - Optional display label.
- `subtype` - Optional relationship subtype.
- `type` - Optional relationship type.
- `width` - Optional rendered line width.
- `style` - Optional raw style payload.
  

**Returns**:

  A network-link specification.

### TableRow Objects

```python
class TableRow(BaseVIEntity)
```

One row of a rendered insight table grid.

### id

### selected

### summary\_type

### type\_label

### TableGrid Objects

```python
class TableGrid(BaseVIEntity)
```

Rendered table grid -- column headings plus row data -- for a table cell.

### column\_headings

### data

### hit\_count

### limit

### start

### type

### TableResult Objects

```python
class TableResult(BaseVIEntity)
```

Result payload for a table cell: hit summary plus the rendered grid.

### hits

### table

### TableVisualizationResult Objects

```python
class TableVisualizationResult(BaseVIEntity)
```

Wrapper holding a table cell&#x27;s rendered table results.

### table\_results

### SummaryField Objects

```python
class SummaryField(BaseVIEntity)
```

One field/value pair shown in a summary cell entry.

### datahub\_type

### field\_name

### formatted\_value

### name

### type

### value

### SummaryEntry Objects

```python
class SummaryEntry(BaseVIEntity)
```

One summarized object -- its fields and metadata -- in a summary cell.

### attachments\_count

### fields

### highlighting

### id

### label

### selected

### summary\_type

### type

### type\_label

### SummaryResult Objects

```python
class SummaryResult(BaseVIEntity)
```

Result payload for a summary cell: the summarized entries and hit counts.

### hit\_count

### limit

### results

### start

### type

### SummaryVisualizationResult Objects

```python
class SummaryVisualizationResult(BaseVIEntity)
```

Wrapper holding a summary cell&#x27;s summary result.

### summary

### MapEvent Objects

```python
class MapEvent(BaseVIEntity)
```

One geolocated event contributing to a map feature.

### object\_id

### object\_type

### selected

### uuid

### MapFeatureProperties Objects

```python
class MapFeatureProperties(BaseVIEntity)
```

Aggregated event properties attached to a map feature.

### event\_count

### events

### selected\_event\_count

### MapGeometry Objects

```python
class MapGeometry(BaseVIEntity)
```

GeoJSON-style geometry (type plus coordinates) for a map feature.

### coordinates

### type

### MapFeature Objects

```python
class MapFeature(BaseVIEntity)
```

One GeoJSON feature (geometry plus properties) rendered on a map cell.

### geometry

### properties

### type

### uuid

### FeatureCollection Objects

```python
class FeatureCollection(BaseVIEntity)
```

GeoJSON feature collection rendered by a map cell.

### features

### type

### MapResult Objects

```python
class MapResult(BaseVIEntity)
```

Result payload for a map cell: features plus event/feature counts and view.

### approx\_global\_feature\_count

### event\_count

### feature\_count

### features

### hit\_count

### max\_events

### max\_features

### service\_mode

### type

### view

### MapInitialView Objects

```python
class MapInitialView(BaseVIEntity)
```

Initial map viewport coordinates for a map cell.

### view\_coordinates

### MapVisualizationResult Objects

```python
class MapVisualizationResult(BaseVIEntity)
```

Wrapper holding a map cell&#x27;s rendered map results and view state.

### initial\_view

### map\_results

### tile\_provider

### zoom

### TimelineOrderField Objects

```python
class TimelineOrderField(BaseVIEntity)
```

One sort field (name plus direction) in a timeline ordering.

### direction

### name

### TimelineOrder Objects

```python
class TimelineOrder(BaseVIEntity)
```

Sort ordering applied to timeline entries.

### fields

### type

### TimelineEntry Objects

```python
class TimelineEntry(BaseVIEntity)
```

One event entry rendered in a timeline swim lane.

### end\_timestamp

### entry\_type

### event\_category

### event\_description

### event\_id

### event\_label

### group

### start\_timestamp

### TimelineSwimLane Objects

```python
class TimelineSwimLane(BaseVIEntity)
```

One swim lane (grouping object) in a timeline cell.

### attachments\_count

### description

### id

### label

### object\_id

### object\_type

### object\_type\_label

### selected

### TimelineResult Objects

```python
class TimelineResult(BaseVIEntity)
```

Result payload for a timeline cell: entries, swim lanes, and time bounds.

### event\_count

### global\_max\_time

### global\_min\_time

### hit\_count

### interval

### interval\_count

### limit

### max\_time

### min\_time

### minimum\_cluster\_size

### order

### padding\_factor

### start

### swim\_lane\_entries

### swim\_lanes

### type

### TimelineViewRange Objects

```python
class TimelineViewRange(BaseVIEntity)
```

Visible start/end time window for a timeline cell.

### end

### start

### TimelineVisualizationResult Objects

```python
class TimelineVisualizationResult(BaseVIEntity)
```

Wrapper holding a timeline cell&#x27;s results and view range.

### timeline\_results

### timeline\_view\_range

### InsightNetworkNode Objects

```python
class InsightNetworkNode(BaseVIEntity)
```

One node in a network cell&#x27;s graph, with style and layout position.

### adjacent

### default\_border\_color

### default\_border\_width

### default\_label

### default\_node\_color

### default\_node\_shape

### default\_scale

### entity\_type\_name

### document\_id

### id

### label

### sand\_id

### selected

### style

### type

### type\_label

### valid\_from

### x

### y

### InsightNetworkLink Objects

```python
class InsightNetworkLink(BaseVIEntity)
```

One link (edge) in a network cell&#x27;s graph, with style.

### color

### dash\_type

### default\_arrow\_type

### default\_color

### default\_dash\_type

### default\_width

### endpoint\_type

### id

### label

### relationship\_type\_id

### source

### style

### subtype

### target

### type

### type\_label

### visible

### width

### InsightNetworkData Objects

```python
class InsightNetworkData(BaseVIEntity)
```

Graph payload for a network cell: nodes keyed by id plus links.

### links

### nodes

### num\_nodes

### options

### retain\_initial\_positions

### unauthorized\_nodes\_and\_links

### NetworkVisualizationResult Objects

```python
class NetworkVisualizationResult(BaseVIEntity)
```

Wrapper holding a network cell&#x27;s graph data and zoom level.

### network\_data

### zoom\_level

### TextAnalyticsResult Objects

```python
class TextAnalyticsResult(BaseVIEntity)
```

Result payload for a text-analytics cell (schema varies by configuration).

### InsightCell Objects

```python
class InsightCell(BaseVIEntity)
```

Base model for one insight cell payload.

### id

### row

### position

### type

### height

### width

### version

### contents

### last\_modified

#### from\_vi\_dict

```python
@classmethod
def from_vi_dict(cls,
                 payload: Mapping[str, Any] | BaseVIEntity) -> InsightCell
```

Parse a raw insight-cell payload into the correct typed cell model.

**Arguments**:

- `payload` - Raw or handwritten insight-cell payload.
  

**Returns**:

  The correctly typed insight-cell model.

#### text

```python
@classmethod
def text(cls,
         contents: str,
         *,
         row: int | None = None,
         position: int | None = None,
         height: int | None = None,
         width: int | None = None,
         **extra: Any) -> TextInsightCell
```

Build a text cell.

**Arguments**:

- `contents` - Plain text or HTML-like content shown in the cell.
- `row` - Optional grid row index.
- `position` - Optional position within the row.
- `height` - Optional cell height.
- `width` - Optional cell width.
- `**extra` - Additional raw cell properties.

#### image

```python
@classmethod
def image(cls,
          contents: Any,
          *,
          row: int | None = None,
          position: int | None = None,
          height: int | None = None,
          width: int | None = None,
          **extra: Any) -> ImageInsightCell
```

Build an image cell from an existing image payload or URL-like contents.

**Arguments**:

- `contents` - Existing image payload, URL-like string, or image-cell contents.
- `row` - Optional grid row index.
- `position` - Optional position within the row.
- `height` - Optional cell height.
- `width` - Optional cell width.
- `**extra` - Additional raw cell properties.

#### table

```python
@classmethod
def table(cls,
          *,
          result: Mapping[str, Any] | BaseVIEntity | None = None,
          row: int | None = None,
          position: int | None = None,
          height: int | None = None,
          width: int | None = None,
          **extra: Any) -> TableCell
```

Build a table cell from an explicit result payload.

**Arguments**:

- `result` - Explicit table visualization result payload.
- `row` - Optional grid row index.
- `position` - Optional position within the row.
- `height` - Optional cell height.
- `width` - Optional cell width.
- `**extra` - Additional raw cell properties.
  

**Returns**:

  A table cell model.
  
  Use `table_from_documents` when you want the SDK to derive rows and
  columns from bound documents.

#### table\_from\_documents

```python
@classmethod
def table_from_documents(cls,
                         *,
                         documents: Iterable[Any],
                         columns: Iterable[str | tuple[str, str]
                                           | TableColumn],
                         result: Mapping[str, Any] | BaseVIEntity
                         | None = None,
                         row: int | None = None,
                         position: int | None = None,
                         height: int | None = None,
                         width: int | None = None,
                         **extra: Any) -> TableCell
```

Build a table cell from bound documents and column specs.

**Arguments**:

- `documents` - Bound documents or document-like payloads to render. A bound
  ``Document`` costs one synchronous entity-type read per distinct
  document type when the cell is built; a mapping payload costs none.
- `columns` - Field names, ``(field, label)`` tuples, or ``TableColumn``
  specs that describe the table columns. When the documents span
  more than one type, ``columns`` is ignored and the table shows
  each document&#x27;s type, label and id.
- `result` - Must remain ``None`` when using derived-document mode.
- `row` - Optional grid row index.
- `position` - Optional position within the row.
- `height` - Optional cell height.
- `width` - Optional cell width.
- `**extra` - Additional raw cell properties.
  

**Returns**:

  A table cell model.
  

**Raises**:

- `InsightInputError` - If ``result`` is given, a document is neither a
  bound handle nor a mapping, or a column tuple is not
  ``(field, label)``.

#### summary

```python
@classmethod
def summary(cls,
            *,
            result: Mapping[str, Any] | BaseVIEntity | None = None,
            row: int | None = None,
            position: int | None = None,
            height: int | None = None,
            width: int | None = None,
            **extra: Any) -> SummaryCell
```

Build a summary cell from an explicit result payload.

**Arguments**:

- `result` - Explicit summary visualization result payload.
- `row` - Optional grid row index.
- `position` - Optional position within the row.
- `height` - Optional cell height.
- `width` - Optional cell width.
- `**extra` - Additional raw cell properties.
  

**Returns**:

  A summary cell model.

#### summary\_from\_documents

```python
@classmethod
def summary_from_documents(cls,
                           *,
                           documents: Iterable[Any],
                           fields: Iterable[str | tuple[str, str]
                                            | SummaryFieldSpec],
                           result: Mapping[str, Any] | BaseVIEntity
                           | None = None,
                           row: int | None = None,
                           position: int | None = None,
                           height: int | None = None,
                           width: int | None = None,
                           **extra: Any) -> SummaryCell
```

Build a summary cell from bound documents and summary field specs.

**Arguments**:

- `documents` - Bound documents or document-like payloads. A bound
  ``Document`` costs one synchronous entity-type read per distinct
  document type when the cell is built; a mapping payload costs none.
- `fields` - Summary-field specs or shorthand field references. When the
  documents span more than one type, ``fields`` is ignored and each
  entry shows the document&#x27;s type and id.
- `result` - Must remain ``None`` when using derived-document mode.
- `row` - Optional grid row index.
- `position` - Optional position within the row.
- `height` - Optional cell height.
- `width` - Optional cell width.
- `**extra` - Additional raw cell properties.
  

**Returns**:

  A summary cell model.
  

**Raises**:

- `InsightInputError` - If ``result`` is given, a document is neither a
  bound handle nor a mapping, or a field tuple is not
  ``(field_name, label)``.

#### map

```python
@classmethod
def map(cls,
        *,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any) -> MapCell
```

Build a map cell from an explicit result payload.

**Arguments**:

- `result` - Explicit map visualization result payload.
- `row` - Optional grid row index.
- `position` - Optional position within the row.
- `height` - Optional cell height.
- `width` - Optional cell width.
- `**extra` - Additional raw cell properties.
  

**Returns**:

  A map cell model.

#### map\_from\_documents

```python
@classmethod
def map_from_documents(cls,
                       *,
                       documents: Iterable[Any],
                       latitude_field: str,
                       longitude_field: str,
                       label_field: str = "_label",
                       tile_provider: str = "SAS Open Street Map",
                       initial_view: MapInitialView
                       | BaseVIEntity
                       | Mapping[str, Any]
                       | Sequence[Sequence[float]]
                       | None = None,
                       zoom: int | float | None = None,
                       result: Mapping[str, Any] | BaseVIEntity | None = None,
                       row: int | None = None,
                       position: int | None = None,
                       height: int | None = None,
                       width: int | None = None,
                       **extra: Any) -> MapCell
```

Build a map cell from documents with latitude/longitude fields.

**Arguments**:

- `documents` - Bound documents or document-like payloads. A bound
  ``Document`` costs one synchronous entity-type read per distinct
  document type when the cell is built; a mapping payload costs none.
- `latitude_field` - VI field containing latitude values.
- `longitude_field` - VI field containing longitude values.
- `label_field` - VI field used for point labels.
- `tile_provider` - Map tile provider name.
- `initial_view` - Optional initial map view payload or bounds.
- `zoom` - Optional initial zoom level.
- `result` - Must remain ``None`` when using derived-document mode.
- `row` - Optional grid row index.
- `position` - Optional position within the row.
- `height` - Optional cell height.
- `width` - Optional cell width.
- `**extra` - Additional raw cell properties.
  

**Returns**:

  A static map cell model.
  

**Raises**:

- `InsightInputError` - If ``result`` is given, a document is neither a
  bound handle nor a mapping, or no document has readable
  coordinates.

#### timeline

```python
@classmethod
def timeline(cls,
             *,
             result: Mapping[str, Any] | BaseVIEntity | None = None,
             row: int | None = None,
             position: int | None = None,
             height: int | None = None,
             width: int | None = None,
             **extra: Any) -> TimelineCell
```

Build a timeline cell from an explicit result payload.

**Arguments**:

- `result` - Explicit timeline visualization result payload.
- `row` - Optional grid row index.
- `position` - Optional position within the row.
- `height` - Optional cell height.
- `width` - Optional cell width.
- `**extra` - Additional raw cell properties.
  

**Returns**:

  A timeline cell model.

#### timeline\_from\_documents

```python
@classmethod
def timeline_from_documents(cls,
                            *,
                            documents: Iterable[Any],
                            events: Iterable[str | tuple[str, str]
                                             | TimelineEventSpec],
                            interval: str | None = None,
                            interval_count: int | None = None,
                            minimum_cluster_size: int | None = None,
                            order: TimelineOrder | BaseVIEntity
                            | Mapping[str, Any] | None = None,
                            padding_factor: int | float | None = None,
                            result: Mapping[str, Any] | BaseVIEntity
                            | None = None,
                            row: int | None = None,
                            position: int | None = None,
                            height: int | None = None,
                            width: int | None = None,
                            **extra: Any) -> TimelineCell
```

Build a timeline cell from documents and event specifications.

**Arguments**:

- `documents` - Bound documents or document-like payloads. A bound
  ``Document`` costs one synchronous entity-type read per distinct
  document type when the cell is built; a mapping payload costs none.
- `events` - Timeline event specs or shorthand field references. A numeric
  timestamp value is read as epoch milliseconds.
- `interval` - Optional interval bucket name.
- `interval_count` - Optional interval bucket count.
- `minimum_cluster_size` - Optional minimum cluster size.
- `order` - Optional timeline ordering payload.
- `padding_factor` - Optional padding factor for the view range.
- `result` - Must remain ``None`` when using derived-document mode.
- `row` - Optional grid row index.
- `position` - Optional position within the row.
- `height` - Optional cell height.
- `width` - Optional cell width.
- `**extra` - Additional raw cell properties.
  

**Returns**:

  A static timeline cell model.
  

**Raises**:

- `InsightInputError` - If ``result`` is given, a document is neither a
  bound handle nor a mapping, an event tuple is not
  ``(timestamp_field, label)``, or no document has a readable
  timestamp.

#### network

```python
@classmethod
def network(cls,
            contents: Any = None,
            *,
            result: Mapping[str, Any] | BaseVIEntity | None = None,
            row: int | None = None,
            position: int | None = None,
            height: int | None = None,
            width: int | None = None,
            **extra: Any) -> NetworkCell
```

Build a network cell from explicit network payload pieces.

**Arguments**:

- `contents` - Optional freeform network contents payload.
- `result` - Explicit network visualization result payload.
- `row` - Optional grid row index.
- `position` - Optional position within the row.
- `height` - Optional cell height.
- `width` - Optional cell width.
- `**extra` - Additional raw cell properties.
  

**Returns**:

  A network cell model.

#### network\_from\_documents

```python
@classmethod
def network_from_documents(cls,
                           *,
                           documents: Iterable[Any],
                           links: Iterable[tuple[str, str] | NetworkLinkSpec
                                           | Mapping[str, Any]] | None = None,
                           zoom_level: int | float = 1,
                           result: Mapping[str, Any] | BaseVIEntity
                           | None = None,
                           row: int | None = None,
                           position: int | None = None,
                           height: int | None = None,
                           width: int | None = None,
                           **extra: Any) -> NetworkCell
```

Build a network cell from bound documents and optional link specs.

**Arguments**:

- `documents` - Bound documents or document-like payloads. A bound
  ``Document`` costs one synchronous entity-type read per distinct
  document type when the cell is built; a mapping payload costs none.
- `links` - Optional explicit network-link specs.
- `zoom_level` - Initial zoom level for the network.
- `result` - Must remain ``None`` when using derived-document mode.
- `row` - Optional grid row index.
- `position` - Optional position within the row.
- `height` - Optional cell height.
- `width` - Optional cell width.
- `**extra` - Additional raw cell properties.
  

**Returns**:

  A static network cell model.
  

**Raises**:

- `InsightInputError` - If ``result`` is given, a document is neither a
  bound handle nor a mapping, a document has no type or id, a
  link tuple is not ``(source, target)``, or a link endpoint
  matches no document or more than one.

#### text\_analytics

```python
@classmethod
def text_analytics(cls,
                   *,
                   result: Mapping[str, Any] | BaseVIEntity | None = None,
                   row: int | None = None,
                   position: int | None = None,
                   height: int | None = None,
                   width: int | None = None,
                   **extra: Any) -> TextAnalyticsCell
```

Build a text-analytics cell from an explicit result payload.

**Arguments**:

- `result` - Explicit text-analytics result payload.
- `row` - Optional grid row index.
- `position` - Optional position within the row.
- `height` - Optional cell height.
- `width` - Optional cell width.
- `**extra` - Additional raw cell properties.
  

**Returns**:

  A text-analytics cell model.

### TextInsightCell Objects

```python
class TextInsightCell(InsightCell)
```

Free-text insight cell holding Markdown/HTML contents.

### type

### contents

### ImageInsightCell Objects

```python
class ImageInsightCell(InsightCell)
```

Image insight cell holding an embedded or referenced image.

### type

### contents

### image\_url

### image\_location

### annotations

### VisualizationInsightCell Objects

```python
class VisualizationInsightCell(InsightCell)
```

Static visualization cell bound to a document query and facet filter.

### type

### visualization\_type

### documents

### filter\_model

### results\_per\_page

### visualization\_options

### zoom\_level

### result

### TableCell Objects

```python
class TableCell(VisualizationInsightCell)
```

Static visualization cell rendering results as a table.

### visualization\_type

### result

#### table\_result

```python
@property
def table_result() -> TableResult | None
```

The rendered table result, or ``None`` if the cell has no result.

### SummaryCell Objects

```python
class SummaryCell(VisualizationInsightCell)
```

Static visualization cell rendering results as a per-object summary.

### visualization\_type

### result

#### summary\_result

```python
@property
def summary_result() -> SummaryResult | None
```

The rendered summary result, or ``None`` if the cell has no result.

### MapCell Objects

```python
class MapCell(VisualizationInsightCell)
```

Static visualization cell rendering geolocated results on a map.

### visualization\_type

### result

#### map\_result

```python
@property
def map_result() -> MapResult | None
```

The rendered map result, or ``None`` if the cell has no result.

#### tile\_provider

```python
@property
def tile_provider() -> str | None
```

The map tile-provider identifier, or ``None`` if the cell has no result.

#### initial\_view

```python
@property
def initial_view() -> MapInitialView | None
```

The initial map viewport, or ``None`` if the cell has no result.

### TimelineCell Objects

```python
class TimelineCell(VisualizationInsightCell)
```

Static visualization cell rendering results on a timeline.

### visualization\_type

### result

#### timeline\_result

```python
@property
def timeline_result() -> TimelineResult | None
```

The rendered timeline result, or ``None`` if the cell has no result.

#### timeline\_view\_range

```python
@property
def timeline_view_range() -> TimelineViewRange | None
```

The visible timeline time window, or ``None`` if the cell has no result.

### NetworkCell Objects

```python
class NetworkCell(VisualizationInsightCell)
```

Static visualization cell rendering results as a node-link graph.

### visualization\_type

### result

#### network\_data

```python
@property
def network_data() -> InsightNetworkData | None
```

The rendered network graph data, or ``None`` if the cell has no result.

#### nodes

```python
@property
def nodes() -> dict[str, InsightNetworkNode]
```

The network nodes keyed by node id (empty if the cell has no graph data).

#### links

```python
@property
def links() -> list[InsightNetworkLink]
```

The network links/edges (empty if the cell has no graph data).

### TextAnalyticsCell Objects

```python
class TextAnalyticsCell(VisualizationInsightCell)
```

Static visualization cell rendering text-analytics results.

### visualization\_type

### result

### InsightTypedCell

### parse\_insight\_cell

```python
def parse_insight_cell(
        payload: Mapping[str, Any] | BaseVIEntity) -> InsightTypedCell
```

Parse a raw insight-cell payload into the matching typed cell model.

**Arguments**:

- `payload` - Raw or handwritten insight-cell payload.
  

**Returns**:

  The correctly typed insight-cell model.
  

**Raises**:

- `pydantic.ValidationError` - If the payload does not fit the typed cell model.

### normalize\_insight\_cell\_payload

```python
def normalize_insight_cell_payload(
        cell: Mapping[str, Any] | BaseVIEntity) -> JsonObject
```

Normalize a typed or raw cell payload into a VI-style dictionary.

**Arguments**:

- `cell` - Raw or handwritten insight-cell payload.
  

**Returns**:

  A VI-style dictionary payload for the cell.

### materialize\_notesheet\_cell\_payload

```python
def materialize_notesheet_cell_payload(
        cell: Mapping[str, Any] | BaseVIEntity) -> JsonObject
```

Normalize one notesheet cell payload into the supported static cell shape.

Thin wrapper around `normalize_insight_cell_payload`; the two produce
identical output for every supported cell shape and are kept as distinct
names for call-site readability.

**Arguments**:

- `cell` - Raw or handwritten insight-cell payload.
  

**Returns**:

  A notesheet-compatible static cell payload.

### InsightCreate Objects

```python
class InsightCreate(BaseVIEntity)
```

Payload model for creating an insight sheet.

### name

### cells

### ux\_state

### tab\_order

### version

### type

### InsightUpdate Objects

```python
class InsightUpdate(BaseVIEntity)
```

Payload model for updating an existing insight sheet.

### name

### cells

### ux\_state

### tab\_order

### version

### Insight Objects

```python
class Insight(InsightCreate)
```

A persisted insight sheet: an ``InsightCreate`` with server id and modified time.

### id

### last\_modified

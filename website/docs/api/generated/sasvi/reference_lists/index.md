---
sidebar_label: reference_lists
title: sasvi.reference_lists
---

Public surface for the reference-lists feature layer.

Re-exports the reference-list and item record types, the validation
issue/result types, and the `ReferenceListsService` handle so callers
can import them from ``sasvi.reference_lists`` without reaching into private
submodules.

Handwritten service and bound records for reference lists.

Lists, fetches, creates, and mutates Data Hub reference lists and their items,
exposing autosaving bound records plus value-validation helpers. Validation
misses raise `sasvi.errors.ReferenceListValidationError`; malformed item
inputs raise `sasvi.errors.AdminOperationError`; a stale-snapshot write
conflict (``If-Match`` precondition failure) raises
`sasvi.errors.ReferenceListConcurrentModificationError`; and Data Hub call
failures surface via ``ensure_datahub_success`` as
`sasvi.errors.DocumentOperationError`.

### ReferenceListValidationIssue Objects

```python
@dataclass(frozen=True, slots=True)
class ReferenceListValidationIssue()
```

One reference-list validation miss or duplicate input value.

### value

### count

#### to\_dict

```python
def to_dict() -> JsonObject
```

Return a JSON-serializable snapshot of the validation issue.

### ReferenceListValidationResult Objects

```python
@dataclass(frozen=True, slots=True)
class ReferenceListValidationResult()
```

Result of validating values against a reference-list lookup.

Use ``bool(result)`` for a quick pass/fail check, ``result.missing_values``
and ``result.duplicate_values`` for compact lists, and
``result.raise_for_invalid()`` to abort early when any input was invalid.

### valid

### checked\_count

### missing

### duplicates

#### missing\_values

```python
@property
def missing_values() -> list[object]
```

Convenience accessor: list of values that were not found.

#### duplicate\_values

```python
@property
def duplicate_values() -> list[object]
```

Convenience accessor: list of values that occurred more than once.

#### raise\_for\_invalid

```python
def raise_for_invalid() -> None
```

Raise `ReferenceListValidationError` when validation failed.

Pattern matching ``raise_for_status()``: use to abort an ingestion
pipeline immediately on bad input.

#### to\_dict

```python
def to_dict() -> JsonObject
```

Return a JSON-serializable snapshot of the validation result.

### ReferenceListItemInput Objects

```python
@dataclass(frozen=True, slots=True)
class ReferenceListItemInput()
```

Handwritten input model for normal reference-list items.

### code

### label

### description

### archived

### localized\_labels

### additional\_properties

#### to\_dict

```python
def to_dict() -> JsonObject
```

Return a JSON-serializable constructor snapshot.

#### raw\_dict

```python
def raw_dict() -> JsonObject
```

Return the Data Hub item payload.

### ReferenceListItemRecord Objects

```python
class ReferenceListItemRecord(RawBackedHandle)
```

Read-only view of one reference-list item.

**Arguments**:

- `raw` - Generated reference-list item payload.

#### id

```python
@property
def id() -> int | None
```

The item&#x27;s server-assigned id, or ``None`` if it is unsaved.

#### code

```python
@property
def code() -> str | None
```

The item&#x27;s code -- its stored lookup value -- or ``None`` if unset.

#### label

```python
@property
def label() -> str | None
```

The item label.

**Returns**:

  The item label, or ``None`` when the item is unlabeled.

#### description

```python
@property
def description() -> str | None
```

The item description.

**Returns**:

  The item description, or ``None`` when absent.

#### archived

```python
@property
def archived() -> bool
```

Whether the item is archived.

**Returns**:

  ``True`` when the item is archived.

#### display\_index

```python
@property
def display_index() -> int | None
```

The item&#x27;s display-order index, or ``None`` if unset.

#### to\_dict

```python
def to_dict() -> JsonObject
```

Return a JSON-serializable snapshot of the item.

### ReferenceListItemsManager Objects

```python
class ReferenceListItemsManager()
```

Mutable helper for the items inside one bound reference list.

**Arguments**:

- `owner` - Bound reference-list record that owns the items.

#### list

```python
def list() -> list[ReferenceListItemRecord]
```

Return the current items as bound records.

#### list\_async

```python
async def list_async() -> builtins.list[ReferenceListItemRecord]
```

Asynchronously return the current items as bound records.

#### replace

```python
def replace(items: builtins.list[str
                                 | ReferenceListItem
                                 | ReferenceListItemRecord
                                 | ReferenceListItemInput
                                 | Mapping[str, Any]],
            *,
            locale: str | None = None) -> ReferenceListRecord
```

Replace the full item collection on the parent reference list.

**Arguments**:

- `items` - Replacement item payloads or records.
- `locale` - Locale that labels and descriptions are written for. By default
  it is the one the server showed, read off the list&#x27;s texts.
  

**Returns**:

  The updated parent reference-list record.
  

**Raises**:

- `AdminOperationError` - If a label or description is written without
  ``locale`` and the list reads the same in several locales.
  Nothing is sent.

#### replace\_async

```python
async def replace_async(items: builtins.list[str
                                             | ReferenceListItem
                                             | ReferenceListItemRecord
                                             | ReferenceListItemInput
                                             | Mapping[str, Any]],
                        *,
                        locale: str | None = None) -> ReferenceListRecord
```

Asynchronously replace the full item collection.

**Arguments**:

- `items` - Replacement item payloads or records.
- `locale` - Locale that labels and descriptions are written for. By default
  it is the one the server showed, read off the list&#x27;s texts.
  

**Returns**:

  The updated parent reference-list record.
  

**Raises**:

- `AdminOperationError` - If a label or description is written without
  ``locale`` and the list reads the same in several locales.
  Nothing is sent.

#### append

```python
def append(item: (str
                  | ReferenceListItem
                  | ReferenceListItemRecord
                  | ReferenceListItemInput
                  | Mapping[str, Any]),
           *,
           locale: str | None = None) -> ReferenceListRecord
```

Append one item and persist the updated reference list.

When an archived item carries the same code (the server archives a
removed item rather than deleting it), that item is revived in place,
keeping its id and display index, instead of a second entry being added.

**Arguments**:

- `item` - Item payload or record to append.
- `locale` - Locale that labels and descriptions are written for. By default
  it is the one the server showed, read off the list&#x27;s texts.
  

**Returns**:

  The updated parent reference-list record.
  

**Raises**:

- `AdminOperationError` - If a label or description is written without
  ``locale`` and the list reads the same in several locales.
  Nothing is sent.

#### append\_async

```python
async def append_async(item: (str
                              | ReferenceListItem
                              | ReferenceListItemRecord
                              | ReferenceListItemInput
                              | Mapping[str, Any]),
                       *,
                       locale: str | None = None) -> ReferenceListRecord
```

Asynchronously append one item and persist the updated reference list.

See `append` for how an archived item with the same code is revived.

**Arguments**:

- `item` - Item payload or record to append.
- `locale` - Locale that labels and descriptions are written for. By default
  it is the one the server showed, read off the list&#x27;s texts.
  

**Returns**:

  The updated parent reference-list record.
  

**Raises**:

- `AdminOperationError` - If a label or description is written without
  ``locale`` and the list reads the same in several locales.
  Nothing is sent.

#### upsert

```python
def upsert(item: (str
                  | ReferenceListItem
                  | ReferenceListItemRecord
                  | ReferenceListItemInput
                  | Mapping[str, Any]),
           *,
           locale: str | None = None) -> ReferenceListRecord
```

Replace an existing item by code or append it when missing.

The replacement takes the existing item&#x27;s place in the list and keeps
its id, display index, label and description unless the input carries
its own. An archived
item with that code is revived the same way.

**Arguments**:

- `item` - Item payload or record to upsert.
- `locale` - Locale that labels and descriptions are written for. By default
  it is the one the server showed, read off the list&#x27;s texts.
  

**Returns**:

  The updated parent reference-list record.
  

**Raises**:

- `AdminOperationError` - If a label or description is written without
  ``locale`` and the list reads the same in several locales.
  Nothing is sent.

#### upsert\_async

```python
async def upsert_async(item: (str
                              | ReferenceListItem
                              | ReferenceListItemRecord
                              | ReferenceListItemInput
                              | Mapping[str, Any]),
                       *,
                       locale: str | None = None) -> ReferenceListRecord
```

Asynchronously replace an existing item by code or append it when missing.

See `upsert` for what the replacement keeps from the existing item.

**Arguments**:

- `item` - Item payload or record to upsert.
- `locale` - Locale that labels and descriptions are written for. By default
  it is the one the server showed, read off the list&#x27;s texts.
  

**Returns**:

  The updated parent reference-list record.
  

**Raises**:

- `AdminOperationError` - If a label or description is written without
  ``locale`` and the list reads the same in several locales.
  Nothing is sent.

#### remove

```python
def remove(*, code: str) -> ReferenceListRecord
```

Remove the item with the given code and persist the updated list.

The item is left out of the list the SDK writes back. The server keeps
it and marks it ``archived`` rather than deleting it, so it still
appears in `list` with ``archived=True``; ``to_lookup`` and
``validate_values`` leave archived items out by default, and
`append` or `upsert` of the same code revives it.

**Arguments**:

- `code` - Reference-list item code to remove.
  

**Returns**:

  The updated parent reference-list record.

#### remove\_async

```python
async def remove_async(*, code: str) -> ReferenceListRecord
```

Asynchronously remove the item with the given code and persist the list.

See `remove`: the server archives the item rather than deleting it.

**Arguments**:

- `code` - Reference-list item code to remove.
  

**Returns**:

  The updated parent reference-list record.

### ReferenceListRecord Objects

```python
class ReferenceListRecord(RawBackedHandle)
```

Mutable bound reference-list record.

**Arguments**:

- `datahub_api` - Generated Data Hub API namespace used for list operations.
- `name` - Reference-list name.
- `raw` - Optional generated reference-list snapshot.

### items

#### name

```python
@property
def name() -> str
```

The reference-list name -- its stable tenant-unique identifier.

#### label

```python
@property
def label() -> str | None
```

The list label.

**Returns**:

  The list label, or ``None`` when unlabeled.

#### description

```python
@property
def description() -> str | None
```

The list description.

**Returns**:

  The list description, or ``None`` when absent.

#### archived

```python
@property
def archived() -> bool
```

Whether the list is archived.

**Returns**:

  ``True`` when the list is archived.

#### max\_code\_length

```python
@property
def max_code_length() -> int | None
```

The maximum allowed code length.

**Returns**:

  The configured maximum code length, or ``None`` when unspecified.

#### alphabetical\_sort

```python
@property
def alphabetical_sort() -> bool
```

Whether the list sorts alphabetically.

**Returns**:

  ``True`` when alphabetical sorting is enabled.

#### refresh

```python
def refresh() -> ReferenceListRecord
```

Reload the reference-list snapshot from the service.

#### refresh\_async

```python
async def refresh_async() -> ReferenceListRecord
```

Asynchronously reload the reference-list snapshot from the service.

#### update\_metadata

```python
def update_metadata(*,
                    locale: str | None = None,
                    **changes: Any) -> ReferenceListRecord
```

Update editable reference-list metadata fields.

**Arguments**:

- `locale` - Locale a label or description is written for. By default it is
  the one the server showed, read off the list&#x27;s texts.
- `**changes` - Editable metadata fields such as ``label`` or ``description``.
  A label or description keeps its other locales. ``None`` removes
  it.
  ``alphabetical_sort=True`` also clears the items&#x27; display order,
  which the server requires.
  

**Returns**:

  The updated bound reference-list record.
  

**Raises**:

- `AdminOperationError` - If a label or description is written without
  ``locale`` and the list reads the same in several locales.
  Nothing is sent.

#### update\_metadata\_async

```python
async def update_metadata_async(*,
                                locale: str | None = None,
                                **changes: Any) -> ReferenceListRecord
```

Asynchronously update editable reference-list metadata fields.

**Arguments**:

- `locale` - Locale a label or description is written for. By default it is
  the one the server showed, read off the list&#x27;s texts.
- `**changes` - Editable metadata fields such as ``label`` or ``description``.
  A label or description keeps its other locales. ``None`` removes
  it.
  ``alphabetical_sort=True`` also clears the items&#x27; display order,
  which the server requires.
  

**Returns**:

  The updated bound reference-list record.
  

**Raises**:

- `AdminOperationError` - If a label or description is written without
  ``locale`` and the list reads the same in several locales.
  Nothing is sent.

#### item

```python
def item(code: str) -> ReferenceListItemRecord | None
```

Return one item by code.

Archived items are returned too: check ``item.archived`` when a code
retired with ``items.remove`` must not count as present.

**Arguments**:

- `code` - Reference-list item code.
  

**Returns**:

  The matching item record, or ``None`` when not found.
  

**Raises**:

- `ReferenceListNotFoundError` - When the record has not loaded its items
  and the list no longer exists.

#### item\_async

```python
async def item_async(code: str) -> ReferenceListItemRecord | None
```

Asynchronously return one item by code.

Reads the items the record already holds. A record that has not loaded
its items (one from a listing, or after a write) awaits one read of
the list first, exactly as `item` reads it synchronously.
Archived items are returned too.

**Arguments**:

- `code` - Reference-list item code.
  

**Returns**:

  The matching item record, or ``None`` when not found.
  

**Raises**:

- `ReferenceListNotFoundError` - When the record has not loaded its items
  and the list no longer exists.

#### to\_lookup

```python
def to_lookup(*,
              by: str = "code",
              include_archived: bool = False) -> dict[str, str]
```

Return a simple code/label lookup for the reference list.

**Arguments**:

- `by` - Lookup direction. ``"code"`` returns ``{code: label}``; ``"label"``
  returns ``{label: code}``.
- `include_archived` - Whether archived items are part of the lookup.
  They are left out by default, because a code retired with
  ``items.remove`` stays on the server as archived.
  

**Returns**:

  A dictionary useful for validation and import workflows.
  

**Raises**:

- `ReferenceListValidationError` - When ``by`` is not ``"code"`` or
  ``"label"``.
- `AdminOperationError` - When two items share the ``by`` value, so the
  lookup would be ambiguous.

#### to\_lookup\_async

```python
async def to_lookup_async(*,
                          by: str = "code",
                          include_archived: bool = False) -> dict[str, str]
```

Asynchronously return a simple code/label lookup for the reference list.

A record that has not loaded its items awaits one read of the list
first, exactly as `to_lookup` reads it synchronously.

**Arguments**:

- `by` - Lookup direction. ``"code"`` returns ``{code: label}``; ``"label"``
  returns ``{label: code}``.
- `include_archived` - Whether archived items are part of the lookup.
  They are left out by default, because a code retired with
  ``items.remove`` stays on the server as archived.
  

**Returns**:

  A dictionary useful for validation and import workflows.
  

**Raises**:

- `ReferenceListValidationError` - When ``by`` is not ``"code"`` or
  ``"label"``. Nothing is sent.
- `AdminOperationError` - When two items share the ``by`` value, so the
  lookup would be ambiguous.

#### validate\_values

```python
def validate_values(
        values: Sequence[Any],
        *,
        by: str = "code",
        case_sensitive: bool = True,
        include_archived: bool = False) -> ReferenceListValidationResult
```

Validate incoming values against reference-list item codes or labels.

**Arguments**:

- `values` - Incoming codes or labels to validate.
- `by` - Validate against ``"code"`` or ``"label"`` values.
- `case_sensitive` - Whether comparisons preserve case.
- `include_archived` - Whether an archived item&#x27;s value counts as valid.
  It does not by default, because a code retired with
  ``items.remove`` stays on the server as archived.
  

**Returns**:

  A structured validation result containing missing and duplicate inputs.
  

**Raises**:

- `ReferenceListValidationError` - When ``by`` is not ``"code"`` or
  ``"label"``.
- `AdminOperationError` - When two items share the ``by`` value (labels
  are not unique on the server), so no lookup can be built.

#### validate\_values\_async

```python
async def validate_values_async(
        values: Sequence[Any],
        *,
        by: str = "code",
        case_sensitive: bool = True,
        include_archived: bool = False) -> ReferenceListValidationResult
```

Asynchronously validate values against reference-list item codes or labels.

A record that has not loaded its items awaits one read of the list
first, exactly as `validate_values` reads it synchronously. The
check itself is local.

**Arguments**:

- `values` - Incoming codes or labels to validate.
- `by` - Validate against ``"code"`` or ``"label"`` values.
- `case_sensitive` - Whether comparisons preserve case.
- `include_archived` - Whether an archived item&#x27;s value counts as valid.
  It does not by default, because a code retired with
  ``items.remove`` stays on the server as archived.
  

**Returns**:

  A structured validation result containing missing and duplicate inputs.
  

**Raises**:

- `ReferenceListValidationError` - When ``by`` is not ``"code"`` or
  ``"label"``. Nothing is sent.
- `AdminOperationError` - When two items share the ``by`` value (labels
  are not unique on the server), so no lookup can be built.

#### to\_dict

```python
def to_dict() -> JsonObject
```

Return a JSON-serializable snapshot of what this record has loaded.

Serializing sends no requests. Fields the record has not loaded are
``None`` rather than fabricated, and ``items`` is ``None`` rather than an
empty list. Call
`refresh` (or `refresh_async`) first for the full picture.

**Returns**:

  The loaded reference-list state.

### ReferenceListsService Objects

```python
class ReferenceListsService()
```

Service for listing, fetching, and creating reference lists.

**Arguments**:

- `datahub_api` - Generated Data Hub API namespace used for list operations.

#### list

```python
def list(*,
         page_size: int = 1000,
         max_items: int | None = None) -> list[ReferenceListRecord]
```

List available reference lists as bound records.

**Arguments**:

- `page_size` - Number of summaries to request per page.
- `max_items` - Optional maximum number of records to return.
  

**Returns**:

  Bound reference-list records visible to the current user.
  

**Raises**:

- `ReferenceListValidationError` - When ``page_size`` or ``max_items`` is
  not positive.
- `IncompleteListingError` - When the listing cannot be finished because
  the server stopped advancing or the page cap was reached. The
  offset to resume from is on the error.

#### list\_async

```python
async def list_async(
        *,
        page_size: int = 1000,
        max_items: int | None = None) -> builtins.list[ReferenceListRecord]
```

Asynchronously list available reference lists as bound records.

**Arguments**:

- `page_size` - Number of summaries to request per page.
- `max_items` - Optional maximum number of records to return.
  

**Returns**:

  Bound reference-list records visible to the current user.
  

**Raises**:

- `ReferenceListValidationError` - When ``page_size`` or ``max_items`` is
  not positive.
- `IncompleteListingError` - When the listing cannot be finished because
  the server stopped advancing or the page cap was reached. The
  offset to resume from is on the error.

#### list\_all

```python
def list_all(
        *,
        page_size: int = 1000,
        max_items: int | None = None) -> builtins.list[ReferenceListRecord]
```

Alias for `list` with explicit paging controls.

**Arguments**:

- `page_size` - Number of reference lists to request per page.
- `max_items` - Optional maximum number of records to return.

#### list\_all\_async

```python
async def list_all_async(
        *,
        page_size: int = 1000,
        max_items: int | None = None) -> builtins.list[ReferenceListRecord]
```

Async alias for `list_async` with explicit paging controls.

**Arguments**:

- `page_size` - Number of reference lists to request per page.
- `max_items` - Optional maximum number of records to return.

#### get

```python
def get(*, name: str) -> ReferenceListRecord | None
```

Fetch a reference list by name.

**Arguments**:

- `name` - Reference-list name.
  

**Returns**:

  The bound reference-list record, or ``None`` when not found.

#### get\_async

```python
async def get_async(*, name: str) -> ReferenceListRecord | None
```

Asynchronously fetch a reference list by name.

**Arguments**:

- `name` - Reference-list name.
  

**Returns**:

  The bound reference-list record, or ``None`` when not found.

#### create

```python
def create(*,
           name: str,
           archived: bool = False,
           max_code_length: int = 50,
           alphabetical_sort: bool = True,
           label: str | None = None,
           description: str | None = None,
           items: Sequence[str
                           | ReferenceListItem
                           | ReferenceListItemRecord
                           | ReferenceListItemInput
                           | Mapping[str, Any]]
           | None = None,
           locale: str | None = _DEFAULT_LOCALE) -> ReferenceListRecord
```

Create a reference list.

**Arguments**:

- `name` - Reference-list name.
- `archived` - Whether the list starts archived.
- `max_code_length` - Maximum allowed item-code length.
- `alphabetical_sort` - Whether the list should sort alphabetically.
- `label` - Optional display label.
- `description` - Optional description text.
- `items` - Optional initial item payloads. A code string gets the label
  the server makes from it.
- `locale` - Locale the labels and descriptions are written for. The tenant
  must support it. With ``None`` they are sent without a locale, and
  the server ignores them.
  

**Returns**:

  The created bound reference-list record.

#### create\_async

```python
async def create_async(
        *,
        name: str,
        archived: bool = False,
        max_code_length: int = 50,
        alphabetical_sort: bool = True,
        label: str | None = None,
        description: str | None = None,
        items: Sequence[str
                        | ReferenceListItem
                        | ReferenceListItemRecord
                        | ReferenceListItemInput
                        | Mapping[str, Any]]
    | None = None,
        locale: str | None = _DEFAULT_LOCALE) -> ReferenceListRecord
```

Asynchronously create a reference list.

**Arguments**:

- `name` - Reference-list name.
- `archived` - Whether the list starts archived.
- `max_code_length` - Maximum allowed item-code length.
- `alphabetical_sort` - Whether the list should sort alphabetically.
- `label` - Optional display label.
- `description` - Optional description text.
- `items` - Optional initial item payloads. A code string gets the label
  the server makes from it.
- `locale` - Locale the labels and descriptions are written for. The tenant
  must support it. With ``None`` they are sent without a locale, and
  the server ignores them.
  

**Returns**:

  The created bound reference-list record.

#### create\_from\_values

```python
def create_from_values(
        name: str,
        values: Sequence[str],
        *,
        label: str | None = None,
        description: str | None = None,
        code_strategy: str = "upper_slug",
        max_code_length: int = 50,
        alphabetical_sort: bool = True,
        archived: bool = False,
        locale: str | None = _DEFAULT_LOCALE) -> ReferenceListRecord
```

Create a reference list from display values.

**Arguments**:

- `name` - Reference-list name.
- `values` - Display labels to create as items.
- `label` - Optional list label. Defaults to ``name`` for localized labels.
- `description` - Optional description text.
- `code_strategy` - Strategy used to generate item codes: ``"label"``,
  ``"lower"``, ``"numeric"``, or ``"upper_slug"``.
- `max_code_length` - Maximum allowed item-code length.
- `alphabetical_sort` - Whether the list should sort alphabetically.
- `archived` - Whether the list starts archived.
- `locale` - Locale the labels and the description are written for. The
  tenant must support it. With ``None`` they are sent without a
  locale, and the server ignores them.
  

**Returns**:

  The created bound reference-list record.
  

**Raises**:

- `ReferenceListValidationError` - When ``code_strategy`` is unknown.
  Nothing is sent.
- `AdminOperationError` - When a generated code is empty, too long or
  not unique. Nothing is sent.
- `DocumentOperationError` - When the server rejects the list.

#### create\_from\_values\_async

```python
async def create_from_values_async(
        name: str,
        values: Sequence[str],
        *,
        label: str | None = None,
        description: str | None = None,
        code_strategy: str = "upper_slug",
        max_code_length: int = 50,
        alphabetical_sort: bool = True,
        archived: bool = False,
        locale: str | None = _DEFAULT_LOCALE) -> ReferenceListRecord
```

Asynchronously create a reference list from display values.

**Arguments**:

- `name` - Reference-list name.
- `values` - Display labels to create as items.
- `label` - Optional list label. Defaults to ``name`` for localized labels.
- `description` - Optional description text.
- `code_strategy` - Strategy used to generate item codes: ``"label"``,
  ``"lower"``, ``"numeric"``, or ``"upper_slug"``.
- `max_code_length` - Maximum allowed item-code length.
- `alphabetical_sort` - Whether the list should sort alphabetically.
- `archived` - Whether the list starts archived.
- `locale` - Locale the labels and the description are written for. The
  tenant must support it. With ``None`` they are sent without a
  locale, and the server ignores them.
  

**Returns**:

  The created bound reference-list record.
  

**Raises**:

- `ReferenceListValidationError` - When ``code_strategy`` is unknown.
  Nothing is sent.
- `AdminOperationError` - When a generated code is empty, too long or
  not unique. Nothing is sent.
- `DocumentOperationError` - When the server rejects the list.

#### create\_from\_mapping

```python
def create_from_mapping(
        name: str,
        items: Mapping[str, str],
        *,
        label: str | None = None,
        description: str | None = None,
        max_code_length: int = 50,
        alphabetical_sort: bool = True,
        archived: bool = False,
        locale: str | None = _DEFAULT_LOCALE) -> ReferenceListRecord
```

Create a reference list from ``{code: label}`` items.

**Arguments**:

- `name` - Reference-list name.
- `items` - Mapping of item codes to display labels. Insertion order is
  kept with ``alphabetical_sort=False``.
- `label` - Optional list label. Defaults to ``name`` for localized labels.
- `description` - Optional description text.
- `max_code_length` - Maximum allowed item-code length.
- `alphabetical_sort` - Whether the list should sort alphabetically.
- `archived` - Whether the list starts archived.
- `locale` - Locale the labels and the description are written for. The
  tenant must support it. With ``None`` they are sent without a
  locale, and the server ignores them.
  

**Returns**:

  The created bound reference-list record.
  

**Raises**:

- `AdminOperationError` - When a code is longer than
  ``max_code_length``. Nothing is sent.
- `DocumentOperationError` - When the server rejects the list.

#### create\_from\_mapping\_async

```python
async def create_from_mapping_async(
        name: str,
        items: Mapping[str, str],
        *,
        label: str | None = None,
        description: str | None = None,
        max_code_length: int = 50,
        alphabetical_sort: bool = True,
        archived: bool = False,
        locale: str | None = _DEFAULT_LOCALE) -> ReferenceListRecord
```

Asynchronously create a reference list from ``{code: label}`` items.

**Arguments**:

- `name` - Reference-list name.
- `items` - Mapping of item codes to display labels. Insertion order is
  kept with ``alphabetical_sort=False``.
- `label` - Optional list label. Defaults to ``name`` for localized labels.
- `description` - Optional description text.
- `max_code_length` - Maximum allowed item-code length.
- `alphabetical_sort` - Whether the list should sort alphabetically.
- `archived` - Whether the list starts archived.
- `locale` - Locale the labels and the description are written for. The
  tenant must support it. With ``None`` they are sent without a
  locale, and the server ignores them.
  

**Returns**:

  The created bound reference-list record.
  

**Raises**:

- `AdminOperationError` - When a code is longer than
  ``max_code_length``. Nothing is sent.
- `DocumentOperationError` - When the server rejects the list.

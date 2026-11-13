# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Compare two OpenAPI spec files and report what changed.

Usage::

    python -m tools.spec_diff OLD.yml NEW.yml

This is the first step of the API version-update workflow (see
``website/docs/Contributing/Api-Version-Updates.md``): before committing a new spec
snapshot, diff it against the committed one to see which operations, schemas,
enum values, and required fields changed. It also reports a changed
``operationId`` as ``RENAMED client.api.<svc>.<old> -> <new>``, because the raw
method name comes from the id, and a changed tag as a module move. The tool is
a report, not a gate: it always exits 0, for a breaking change too.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openapi_python_client.strings import snake_case

from .generate_sdk import load_yaml
from .generate_sdk._normalize import HTTP_METHODS, normalize_operation_ids, resolve_ref
from .generate_sdk._specs import SERVICE_SPECS

_HTTP_METHODS = {"delete", "get", "head", "options", "patch", "post", "put", "trace"}


@dataclass
class OperationChange:
    key: str
    operation_id: str
    parameters_added: list[str] = field(default_factory=list)
    parameters_removed: list[str] = field(default_factory=list)
    parameters_newly_required: list[str] = field(default_factory=list)
    request_content_types_added: list[str] = field(default_factory=list)
    request_content_types_removed: list[str] = field(default_factory=list)
    responses_added: list[str] = field(default_factory=list)
    responses_removed: list[str] = field(default_factory=list)
    #: Any other change to the request or response schemas, as ``location: old -> new``.
    schema_changes: list[str] = field(default_factory=list)

    @property
    def has_changes(self) -> bool:
        return any(
            getattr(self, name)
            for name in (
                "parameters_added",
                "parameters_removed",
                "parameters_newly_required",
                "request_content_types_added",
                "request_content_types_removed",
                "responses_added",
                "responses_removed",
                "schema_changes",
            )
        )


@dataclass(frozen=True)
class OperationRename:
    """One operation whose ``operationId`` differs between the two specs.

    ``old_method`` and ``new_method`` are the names the generator gives the
    raw method. They are equal when the id changed in a way the generator's
    normalization absorbs (``getThings`` to ``get_things``).
    """

    key: str
    service: str
    old_operation_id: str
    new_operation_id: str
    old_method: str
    new_method: str

    @property
    def is_breaking(self) -> bool:
        return self.old_method != self.new_method


@dataclass(frozen=True)
class TagMove:
    """One operation whose first tag, and so its generated module, changed."""

    key: str
    old_tag: str
    new_tag: str
    old_module: str
    new_module: str


@dataclass
class SpecDiff:
    operations_added: list[tuple[str, str]] = field(default_factory=list)
    operations_removed: list[tuple[str, str]] = field(default_factory=list)
    operations_changed: list[OperationChange] = field(default_factory=list)
    operations_renamed: list[OperationRename] = field(default_factory=list)
    operations_retagged: list[TagMove] = field(default_factory=list)
    schemas_added: list[str] = field(default_factory=list)
    schemas_removed: list[str] = field(default_factory=list)
    enum_changes: list[tuple[str, list[str], list[str]]] = field(default_factory=list)
    newly_required_fields: list[tuple[str, list[str]]] = field(default_factory=list)
    #: Shared component schemas with any change the sections above do not
    #: classify, as ``(schema name, [location: old -> new, ...])``.
    schemas_changed: list[tuple[str, list[str]]] = field(default_factory=list)

    @property
    def has_breaking_renames(self) -> bool:
        return any(rename.is_breaking for rename in self.operations_renamed)

    @property
    def is_empty(self) -> bool:
        return not any(
            getattr(self, name)
            for name in (
                "operations_added",
                "operations_removed",
                "operations_changed",
                "operations_renamed",
                "operations_retagged",
                "schemas_added",
                "schemas_removed",
                "enum_changes",
                "newly_required_fields",
                "schemas_changed",
            )
        )


# The sections above compare schema names, enum lists and
# required sets only, so a property whose type moved from string to integer, a
# property that disappeared, a `$ref` repointed at another schema, a changed
# array `items`, a new `nullable`, or a swapped response schema all read as
# "No differences found", and the runbook told the maintainer to skip
# regeneration on that report. This deep comparison catches everything else
# and reports it as a plain `location: old -> new` line.
_PROSE_KEYS = frozenset({"description", "summary", "example", "examples", "title"})


def _render_value(value: Any) -> str:
    if isinstance(value, dict | list):
        return json.dumps(value, sort_keys=True, separators=(",", ":"))[:120]
    return repr(value)


def _schema_changes(old: Any, new: Any, location: str, changes: list[str]) -> None:
    """Append every difference between two spec nodes, skipping what other sections report.

    ``enum`` lists are the enum section's; a *new* ``required`` name is the
    newly-required section's, so only names dropped from ``required`` are
    reported here. Prose keys never change generated code and are ignored.

    Args:
        old: The committed node.
        new: The candidate node.
        location: Human-readable path of the node.
        changes: Accumulator of ``location: old -> new`` lines.
    """
    if isinstance(old, dict) and isinstance(new, dict):
        for key in sorted(set(old) | set(new), key=str):
            if key in _PROSE_KEYS or key == "enum":
                continue
            child = f"{location}/{key}"
            if key == "required":
                old_names = set(map(str, old.get("required") or []))
                new_names = set(map(str, new.get("required") or []))
                dropped = sorted(old_names - new_names)
                if dropped:
                    changes.append(f"{child}: no longer required: {', '.join(dropped)}")
                continue
            if key not in old:
                changes.append(f"{child}: added {_render_value(new[key])}")
            elif key not in new:
                changes.append(f"{child}: removed {_render_value(old[key])}")
            else:
                _schema_changes(old[key], new[key], child, changes)
        return
    if isinstance(old, list) and isinstance(new, list):
        if len(old) != len(new):
            changes.append(f"{location}: {_render_value(old)} -> {_render_value(new)}")
            return
        for index, (old_item, new_item) in enumerate(zip(old, new, strict=True)):
            _schema_changes(old_item, new_item, f"{location}[{index}]", changes)
        return
    if old != new or type(old) is not type(new):
        changes.append(f"{location}: {_render_value(old)} -> {_render_value(new)}")


def _operation_schema_changes(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    """Deep-compare an operation's request and response schemas.

    Args:
        old: The committed, resolved operation.
        new: The candidate, resolved operation.

    Returns:
        ``location: old -> new`` lines for shared request media types and
        shared response codes. Added or removed media types and codes are the
        operation-change section's.
    """
    changes: list[str] = []
    old_content = _request_body_content(old)
    new_content = _request_body_content(new)
    for media_type in sorted(set(old_content) & set(new_content)):
        _schema_changes(
            old_content[media_type], new_content[media_type], f"body '{media_type}'", changes
        )
    old_responses = _responses(old)
    new_responses = _responses(new)
    for code in sorted(set(old_responses) & set(new_responses)):
        _schema_changes(old_responses[code], new_responses[code], f"response {code}", changes)
    return changes


def _request_body_content(operation: dict[str, Any]) -> dict[str, Any]:
    request_body = operation.get("requestBody")
    if not isinstance(request_body, dict):
        return {}
    content = request_body.get("content")
    return content if isinstance(content, dict) else {}


def _responses(operation: dict[str, Any]) -> dict[str, Any]:
    responses = operation.get("responses")
    if not isinstance(responses, dict):
        return {}
    return {str(code): body for code, body in responses.items()}


def _resolved_operation(
    spec: dict[str, Any], path_item: dict[str, Any], operation: dict[str, Any]
) -> dict[str, Any]:
    """Return an operation with path-item params merged and $refs resolved.

    Previously spec_diff inspected only operation-level,
    literal (non-``$ref``) parameters and request bodies, so path-item-level
    params and ``$ref``'d bodies were invisible and "No differences found" was
    not authoritative.
    """
    merged = dict(operation)
    # Merge path-item-level parameters (operation-level overrides by in+name).
    path_params = path_item.get("parameters")
    op_params = operation.get("parameters")
    combined: list[Any] = []
    seen: set[tuple[str, str]] = set()
    for source in (op_params, path_params):
        if not isinstance(source, list):
            continue
        for param in source:
            resolved = resolve_ref(spec, param)
            if isinstance(resolved, dict) and "name" in resolved:
                identity = (str(resolved.get("in", "?")), str(resolved["name"]))
                if identity in seen:
                    continue
                seen.add(identity)
                combined.append(resolved)
    if combined:
        merged["parameters"] = combined
    # Resolve a $ref'd request body so its content types are visible.
    request_body = operation.get("requestBody")
    if request_body is not None:
        merged["requestBody"] = resolve_ref(spec, request_body)
    return merged


def _operations_by_key(spec: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for path_name, path_item in spec.get("paths", {}).items():
        if not isinstance(path_item, dict):
            continue
        for method, operation in path_item.items():
            if method in HTTP_METHODS and isinstance(operation, dict):
                key = f"{method.upper()} {path_name}"
                result[key] = _resolved_operation(spec, path_item, operation)
    return result


def _operation_id(operation: dict[str, Any]) -> str:
    return str(operation.get("operationId") or "<no operationId>")


def _first_tag(operation: dict[str, Any]) -> str:
    tags = operation.get("tags")
    if isinstance(tags, list) and tags:
        return str(tags[0])
    return ""


def _tag_module(tag: str) -> str:
    # The generator files an untagged operation under ``api/default/``.
    return snake_case(tag) if tag else "default"


def _generated_method_names(spec: dict[str, Any]) -> dict[str, str]:
    """Return the raw method name the generator gives each operation.

    The generator replaces a missing, weak or duplicated ``operationId`` with
    one built from the first tag and the path (``normalize_operation_ids``),
    and ``openapi-python-client`` snake-cases the result. Running the same two
    steps here means a rename is reported under the name a caller types, and a
    tag change that renames an id-less operation is caught as well.

    Args:
        spec: The OpenAPI document. It is not modified.

    Returns:
        The method name for each ``METHOD path`` key.
    """
    normalized = copy.deepcopy(spec)
    paths = normalized.get("paths")
    if not isinstance(paths, dict):
        return {}
    normalized["paths"] = {name: item for name, item in paths.items() if isinstance(item, dict)}
    normalize_operation_ids(normalized)
    return {
        key: snake_case(_operation_id(operation))
        for key, operation in _operations_by_key(normalized).items()
    }


def resolve_service_key(*specs: dict[str, Any], file_names: tuple[str, ...] = ()) -> str:
    """Name the ``client.api.<svc>`` namespace a spec generates into.

    Args:
        *specs: The documents being compared. The ``info.title`` of each is
            matched against the service registry.
        file_names: The spec file names, matched against the registered source
            file names when no title matches.

    Returns:
        The registry key, or the placeholder ``<svc>`` for an unregistered spec.
    """
    for spec in specs:
        info = spec.get("info")
        title = info.get("title") if isinstance(info, dict) else None
        for service in SERVICE_SPECS.values():
            if title == service.spec_title:
                return service.key
    for file_name in file_names:
        for service in SERVICE_SPECS.values():
            if file_name == service.source.name:
                return service.key
    return "<svc>"


def _parameter_names(operation: dict[str, Any]) -> dict[str, dict[str, Any]]:
    parameters = operation.get("parameters")
    if not isinstance(parameters, list):
        return {}
    named: dict[str, dict[str, Any]] = {}
    for parameter in parameters:
        if isinstance(parameter, dict) and "name" in parameter:
            location = parameter.get("in", "?")
            named[f"{location} '{parameter['name']}'"] = parameter
    return named


def _request_content_types(operation: dict[str, Any]) -> set[str]:
    request_body = operation.get("requestBody")
    if not isinstance(request_body, dict):
        return set()
    content = request_body.get("content")
    if not isinstance(content, dict):
        return set()
    return set(content)


def _response_codes(operation: dict[str, Any]) -> set[str]:
    responses = operation.get("responses")
    if not isinstance(responses, dict):
        return set()
    return {str(code) for code in responses}


def _diff_one_operation(key: str, old: dict[str, Any], new: dict[str, Any]) -> OperationChange:
    change = OperationChange(key=key, operation_id=_operation_id(new))

    old_parameters = _parameter_names(old)
    new_parameters = _parameter_names(new)
    change.parameters_added = sorted(set(new_parameters) - set(old_parameters))
    change.parameters_removed = sorted(set(old_parameters) - set(new_parameters))
    for name in sorted(set(old_parameters) & set(new_parameters)):
        was_required = bool(old_parameters[name].get("required"))
        is_required = bool(new_parameters[name].get("required"))
        if is_required and not was_required:
            change.parameters_newly_required.append(name)

    old_content = _request_content_types(old)
    new_content = _request_content_types(new)
    change.request_content_types_added = sorted(new_content - old_content)
    change.request_content_types_removed = sorted(old_content - new_content)

    old_responses = _response_codes(old)
    new_responses = _response_codes(new)
    change.responses_added = sorted(new_responses - old_responses)
    change.responses_removed = sorted(old_responses - new_responses)
    change.schema_changes = _operation_schema_changes(old, new)
    return change


def _schemas(spec: dict[str, Any]) -> dict[str, Any]:
    components = spec.get("components")
    if not isinstance(components, dict):
        return {}
    schemas = components.get("schemas")
    return schemas if isinstance(schemas, dict) else {}


def _enum_values(schema: Any) -> list[str] | None:
    if isinstance(schema, dict) and isinstance(schema.get("enum"), list):
        return [str(value) for value in schema["enum"]]
    return None


def _required_fields(schema: Any) -> set[str]:
    if isinstance(schema, dict) and isinstance(schema.get("required"), list):
        return {str(name) for name in schema["required"]}
    return set()


def _collect_below(
    node: Any,
    prefix: str,
    enums: dict[str, list[str]],
    required: dict[str, set[str]],
) -> None:
    """Record ``enum`` lists and ``required`` arrays found *strictly below* a node.

    Enum/required changes routinely hide inside nested
    object properties, array items, ``allOf``/``oneOf`` branches, and inline
    parameter/request-body schemas. Walking only top-level component enums made
    those invisible, so an inline enum value change read as "No differences
    found" and a maintainer could wrongly skip regeneration.

    The node's own top-level ``enum``/``required`` are deliberately skipped so
    this can pair with the separate top-level component comparison without
    double-reporting. The loaded spec is a finite JSON tree (``$ref`` is a plain
    string, not a cycle), so ordinary recursion always terminates.

    Args:
        node: The dict or list to walk the descendants of.
        prefix: A human-readable location prefix for keys recorded here.
        enums: Accumulator mapping a location string to its enum values.
        required: Accumulator mapping a location string to its required names.
    """
    if isinstance(node, dict):
        items: Any = node.items()
    elif isinstance(node, list):
        items = enumerate(node)
    else:
        return
    for key, value in items:
        child = f"{prefix}[{key}]" if isinstance(node, list) else f"{prefix}/{key}"
        if isinstance(value, dict):
            enum = value.get("enum")
            if isinstance(enum, list):
                enums[child] = [str(item) for item in enum]
            req = value.get("required")
            if isinstance(req, list):
                required[child] = {str(name) for name in req}
            elif _is_object_schema(value):
                # An object with no required list was not recorded, so
                # its first required field had no old location to compare
                # with and the report read "No differences found".
                required[child] = set()
        _collect_below(value, child, enums, required)


def _is_object_schema(node: dict[str, Any]) -> bool:
    """Return whether a node is an object schema that could carry ``required``."""
    return node.get("type") == "object" or isinstance(node.get("properties"), dict)


def _collect_operation_nested(
    key: str,
    operation: dict[str, Any],
    enums: dict[str, list[str]],
    required: dict[str, set[str]],
) -> None:
    """Record inline enums/required inside an operation's params and body.

    Parameters are keyed by their ``in``+``name`` (not list index) so adding or
    reordering a parameter never masquerades as an enum change on a sibling.
    The operation is assumed already ``$ref``-resolved by ``_resolved_operation``.

    Args:
        key: The ``METHOD path`` operation key, used as a location prefix.
        operation: The resolved operation object to inspect.
        enums: Accumulator mapping a location string to its enum values.
        required: Accumulator mapping a location string to its required names.
    """
    for param_name, param in _parameter_names(operation).items():
        _collect_below(param, f"{key} param {param_name}", enums, required)
    request_body = operation.get("requestBody")
    if isinstance(request_body, dict):
        content = request_body.get("content")
        if isinstance(content, dict):
            for content_type, media in content.items():
                if isinstance(media, dict):
                    _collect_below(media, f"{key} body '{content_type}'", enums, required)


def _collect_spec_nested(
    operations: dict[str, dict[str, Any]],
    schemas: dict[str, Any],
) -> tuple[dict[str, list[str]], dict[str, set[str]]]:
    """Collect every nested/inline enum and required set across a spec.

    Args:
        operations: The spec's resolved operations, keyed by ``METHOD path``.
        schemas: The spec's ``components.schemas`` mapping.

    Returns:
        A pair ``(enums, required)`` mapping location strings to enum values and
        to required-field name sets respectively.
    """
    enums: dict[str, list[str]] = {}
    required: dict[str, set[str]] = {}
    for name, schema in schemas.items():
        _collect_below(schema, f"schema '{name}'", enums, required)
    for key, operation in operations.items():
        _collect_operation_nested(key, operation, enums, required)
    return enums, required


def diff_specs(
    old_spec: dict[str, Any], new_spec: dict[str, Any], *, service: str | None = None
) -> SpecDiff:
    """Compute the structural diff between two OpenAPI documents.

    Args:
        old_spec: The committed document.
        new_spec: The candidate document.
        service: The ``client.api.<svc>`` namespace to name in a rename. It is
            looked up from the spec titles when omitted.

    Returns:
        The diff, including renamed and retagged operations.
    """

    diff = SpecDiff()
    service_key = service or resolve_service_key(old_spec, new_spec)

    old_operations = _operations_by_key(old_spec)
    new_operations = _operations_by_key(new_spec)
    for key in sorted(set(new_operations) - set(old_operations)):
        diff.operations_added.append((key, _operation_id(new_operations[key])))
    for key in sorted(set(old_operations) - set(new_operations)):
        diff.operations_removed.append((key, _operation_id(old_operations[key])))
    for key in sorted(set(old_operations) & set(new_operations)):
        change = _diff_one_operation(key, old_operations[key], new_operations[key])
        if change.has_changes:
            diff.operations_changed.append(change)

    # Operations are keyed by method and path, so a changed
    # `operationId` (which renames `client.api.<svc>.<method>`) or a changed
    # tag (which moves the generated module) read as "No differences found"
    # and the rename reached callers through a regeneration nobody flagged.
    old_methods = _generated_method_names(old_spec)
    new_methods = _generated_method_names(new_spec)
    for key in sorted(set(old_operations) & set(new_operations)):
        old_operation = old_operations[key]
        new_operation = new_operations[key]
        old_method = old_methods.get(key, "")
        new_method = new_methods.get(key, "")
        if (
            old_operation.get("operationId") != new_operation.get("operationId")
            or old_method != new_method
        ):
            diff.operations_renamed.append(
                OperationRename(
                    key=key,
                    service=service_key,
                    old_operation_id=_operation_id(old_operation),
                    new_operation_id=_operation_id(new_operation),
                    old_method=old_method,
                    new_method=new_method,
                )
            )
        old_tag = _first_tag(old_operation)
        new_tag = _first_tag(new_operation)
        if old_tag != new_tag:
            diff.operations_retagged.append(
                TagMove(
                    key=key,
                    old_tag=old_tag,
                    new_tag=new_tag,
                    old_module=_tag_module(old_tag),
                    new_module=_tag_module(new_tag),
                )
            )

    old_schemas = _schemas(old_spec)
    new_schemas = _schemas(new_spec)
    diff.schemas_added = sorted(set(new_schemas) - set(old_schemas))
    diff.schemas_removed = sorted(set(old_schemas) - set(new_schemas))

    for name in sorted(set(old_schemas) & set(new_schemas)):
        old_enum = _enum_values(old_schemas[name])
        new_enum = _enum_values(new_schemas[name])
        if old_enum is not None and new_enum is not None and set(old_enum) != set(new_enum):
            diff.enum_changes.append((
                name,
                sorted(set(new_enum) - set(old_enum)),
                sorted(set(old_enum) - set(new_enum)),
            ))

        newly_required = sorted(
            _required_fields(new_schemas[name]) - _required_fields(old_schemas[name])
        )
        if newly_required:
            diff.newly_required_fields.append((name, newly_required))

        other_changes: list[str] = []
        _schema_changes(old_schemas[name], new_schemas[name], f"schema '{name}'", other_changes)
        if other_changes:
            diff.schemas_changed.append((name, other_changes))

    # Surface nested/inline enum and required changes
    # that the top-level component pass above cannot see (nested properties,
    # array items, and inline parameter/request-body enums).
    old_enums, old_required = _collect_spec_nested(old_operations, old_schemas)
    new_enums, new_required = _collect_spec_nested(new_operations, new_schemas)
    for location in sorted(set(old_enums) & set(new_enums)):
        old_values = old_enums[location]
        new_values = new_enums[location]
        if set(old_values) != set(new_values):
            diff.enum_changes.append((
                location,
                sorted(set(new_values) - set(old_values)),
                sorted(set(old_values) - set(new_values)),
            ))
    for location in sorted(set(old_required) & set(new_required)):
        newly = sorted(new_required[location] - old_required[location])
        if newly:
            diff.newly_required_fields.append((location, newly))

    return diff


def _spec_label(spec: dict[str, Any]) -> str:
    info = spec.get("info")
    if not isinstance(info, dict):
        return "<no info>"
    return f"{info.get('title', '<no title>')} {info.get('version', '<no version>')}"


def render_diff(diff: SpecDiff, *, old_label: str, new_label: str) -> str:
    """Render a SpecDiff as a grouped plain-text report."""

    lines: list[str] = [f"Title/version: {old_label} -> {new_label}", ""]
    if diff.is_empty:
        lines.append("No differences found.")
        return "\n".join(lines) + "\n"

    lines.append(f"Operations added ({len(diff.operations_added)}):")
    lines.extend(f"  + {key}  (operationId: {op_id})" for key, op_id in diff.operations_added)
    lines.append(f"Operations removed ({len(diff.operations_removed)}):")
    lines.extend(f"  - {key}  (operationId: {op_id})" for key, op_id in diff.operations_removed)
    lines.append(f"Operations changed ({len(diff.operations_changed)}):")
    for change in diff.operations_changed:
        lines.append(f"  ~ {change.key}  (operationId: {change.operation_id})")
        if change.parameters_added:
            lines.append(f"      parameters added: {', '.join(change.parameters_added)}")
        if change.parameters_removed:
            lines.append(f"      parameters removed: {', '.join(change.parameters_removed)}")
        if change.parameters_newly_required:
            lines.append(
                f"      parameters newly required: {', '.join(change.parameters_newly_required)}"
            )
        if change.request_content_types_added:
            lines.append(
                "      request content types: "
                + ", ".join(f"+ {item}" for item in change.request_content_types_added)
            )
        if change.request_content_types_removed:
            lines.append(
                "      request content types: "
                + ", ".join(f"- {item}" for item in change.request_content_types_removed)
            )
        if change.responses_added:
            lines.append(f"      responses: + {', '.join(change.responses_added)}")
        if change.responses_removed:
            lines.append(f"      responses: - {', '.join(change.responses_removed)}")
        for line in change.schema_changes:
            lines.append(f"      schema: {line}")

    breaking = [rename for rename in diff.operations_renamed if rename.is_breaking]
    absorbed = [rename for rename in diff.operations_renamed if not rename.is_breaking]
    lines.append(f"Raw methods renamed, BREAKING ({len(breaking)}):")
    lines.extend(
        f"  ! RENAMED client.api.{rename.service}.{rename.old_method} -> {rename.new_method}"
        f"  ({rename.key}, operationId: {rename.old_operation_id} -> {rename.new_operation_id})"
        for rename in breaking
    )
    lines.append(f"operationId changed, raw method name unchanged ({len(absorbed)}):")
    lines.extend(
        f"  ~ {rename.key}  (operationId: {rename.old_operation_id} -> "
        f"{rename.new_operation_id}, still client.api.{rename.service}.{rename.new_method})"
        for rename in absorbed
    )
    lines.append(f"Tag changes, informational ({len(diff.operations_retagged)}):")
    lines.extend(
        f"  ~ {move.key}  moves api/{move.old_module}/ -> api/{move.new_module}/"
        f"  (tag: {move.old_tag or '<none>'} -> {move.new_tag or '<none>'})"
        for move in diff.operations_retagged
    )

    lines.append(f"Schemas added ({len(diff.schemas_added)}):")
    lines.extend(f"  + {name}" for name in diff.schemas_added)
    lines.append(f"Schemas removed ({len(diff.schemas_removed)}):")
    lines.extend(f"  - {name}" for name in diff.schemas_removed)

    lines.append(f"Enum value changes ({len(diff.enum_changes)}):")
    for name, added, removed in diff.enum_changes:
        parts = [f"+ {value}" for value in added] + [f"- {value}" for value in removed]
        lines.append(f"  ~ {name}: {', '.join(parts)}")

    lines.append(f"Newly required schema fields ({len(diff.newly_required_fields)}):")
    for name, fields in diff.newly_required_fields:
        rendered = ", ".join(f"'{field_name}'" for field_name in fields)
        lines.append(f"  ~ {name}: {rendered} now required")

    lines.append(f"Schemas with other changes ({len(diff.schemas_changed)}):")
    for name, changes in diff.schemas_changed:
        lines.append(f"  ~ {name}")
        lines.extend(f"      {line}" for line in changes)

    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Report structural differences between two OpenAPI spec files."
    )
    parser.add_argument("old_spec", type=Path, help="The committed (old) spec file.")
    parser.add_argument("new_spec", type=Path, help="The candidate (new) spec file.")
    args = parser.parse_args(argv)

    old_spec = load_yaml(args.old_spec)
    new_spec = load_yaml(args.new_spec)
    print(f"Comparing {args.old_spec.name} -> {args.new_spec.name}")
    sys.stdout.write(
        render_diff(
            diff_specs(
                old_spec,
                new_spec,
                service=resolve_service_key(
                    old_spec,
                    new_spec,
                    file_names=(args.old_spec.name, args.new_spec.name),
                ),
            ),
            old_label=_spec_label(old_spec),
            new_label=_spec_label(new_spec),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

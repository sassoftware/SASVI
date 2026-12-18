# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Spec normalization: deterministic rewrites applied to the raw OpenAPI
documents BEFORE the generator runs (operation ids, media types, auth
metadata, schema fixes). Operates on the spec dict only.
"""

from __future__ import annotations

import copy
from collections.abc import Iterable
from dataclasses import dataclass, replace
from typing import Any
from urllib.parse import urlparse

from ._specs import ServiceSpec

HTTP_METHODS = {"delete", "get", "head", "options", "patch", "post", "put", "trace"}
WEAK_OPERATION_IDS = {"root", "headersForRoot"}
SUPPORTED_CONTENT_TYPES = {
    "application/json",
    "application/octet-stream",
    "application/x-www-form-urlencoded",
    "multipart/form-data",
}


def deep_strip_key(value: Any, key_to_strip: str, *, keys_are_property_names: bool = False) -> Any:
    # Only strip ``key_to_strip`` where it is an
    # annotation, never where it is a schema PROPERTY NAME (a key under a
    # ``properties`` mapping). Otherwise a spec with a field literally named
    # ``example``/``examples`` would silently lose that property.
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key, item in value.items():
            if key == key_to_strip and not keys_are_property_names:
                continue
            out[key] = deep_strip_key(
                item,
                key_to_strip,
                keys_are_property_names=(key == "properties"),
            )
        return out
    if isinstance(value, list):
        return [deep_strip_key(item, key_to_strip) for item in value]
    return value


def iter_operations(spec: dict[str, Any]) -> Iterable[tuple[str, str, dict[str, Any]]]:
    for path_name, path_item in spec.get("paths", {}).items():
        for method, operation in path_item.items():
            if method in HTTP_METHODS and isinstance(operation, dict):
                yield path_name, method, operation


def slugify(value: str) -> str:
    cleaned = []
    previous_underscore = False
    for character in value:
        if character.isalnum():
            cleaned.append(character.lower())
            previous_underscore = False
            continue
        if previous_underscore:
            continue
        cleaned.append("_")
        previous_underscore = True

    normalized = "".join(cleaned).strip("_")
    while "__" in normalized:
        normalized = normalized.replace("__", "_")
    return normalized or "value"


def build_operation_id(tags: list[str], method: str, path_name: str) -> str:
    parts = [slugify(tags[0]) if tags else "default", method.lower()]
    if path_name == "/":
        parts.append("root")
    else:
        for segment in path_name.strip("/").split("/"):
            if segment.startswith("{") and segment.endswith("}"):
                parts.append("by")
                parts.append(slugify(segment[1:-1]))
            else:
                parts.append(slugify(segment))
    return "_".join(part for part in parts if part)


def resolve_ref(spec: dict[str, Any], value: Any) -> Any:
    # Guard against a self-referential $ref chain, which
    # would otherwise loop forever.
    seen: set[str] = set()
    while isinstance(value, dict) and "$ref" in value:
        ref = value["$ref"]
        if ref in seen:
            raise ValueError(f"Cyclic $ref detected while resolving: {ref}")
        seen.add(ref)
        current: Any = spec
        for part in ref.lstrip("#/").split("/"):
            current = current[part]
        value = current
    return value


def supported_content_type(content_type: str) -> bool:
    base = content_type.split(";", 1)[0].strip().lower()
    return base in SUPPORTED_CONTENT_TYPES or base.startswith("text/") or base.endswith("+json")


def schema_kind(spec: dict[str, Any], schema: Any) -> str:
    schema = resolve_ref(spec, schema)
    if not isinstance(schema, dict):
        return "unknown"
    schema_type = schema.get("type")
    if schema_type == "string" and schema.get("format") == "binary":
        return "binary"
    if schema_type:
        return str(schema_type)
    for composite in ("allOf", "oneOf", "anyOf"):
        if composite in schema:
            return "composite"
    return "unknown"


def normalized_content_type(spec: dict[str, Any], content_type: str, schema: Any) -> str | None:
    base = content_type.split(";", 1)[0].strip().lower()
    if supported_content_type(content_type):
        return None
    if base in {"application/json-patch"}:
        return "application/json"
    if base in {"application/zip", "application/x-zip-compressed"}:
        return "application/octet-stream"
    if base == "*/*":
        return "application/octet-stream"

    kind = schema_kind(spec, schema)
    if kind == "binary":
        return "application/octet-stream"
    if base == "application/xml":
        return "text/plain"
    if base.startswith("application/vnd.sas.") or base.startswith("application/vnd.sas"):
        return "application/json"
    if "json" in base or kind in {"array", "object", "composite", "unknown"}:
        return "application/json"
    if kind == "string":
        return "text/plain"
    return "application/json"


def collect_media_type_overrides(spec: dict[str, Any]) -> dict[str, str]:
    overrides: dict[str, str] = {}
    for _, _, operation in iter_operations(spec):
        request_body = resolve_ref(spec, operation.get("requestBody"))
        if isinstance(request_body, dict):
            for content_type, media_type in request_body.get("content", {}).items():
                override = normalized_content_type(spec, content_type, media_type.get("schema"))
                if override:
                    overrides[content_type] = override
        for response in operation.get("responses", {}).values():
            resolved_response = resolve_ref(spec, response)
            if not isinstance(resolved_response, dict):
                continue
            for content_type, media_type in (resolved_response.get("content") or {}).items():
                override = normalized_content_type(spec, content_type, media_type.get("schema"))
                if override:
                    overrides[content_type] = override
    return dict(sorted(overrides.items()))


def extract_server_path(spec: dict[str, Any], fallback: str) -> str:
    if fallback:
        return fallback
    servers = spec.get("servers") or []
    for server in servers:
        url = server.get("url")
        if not isinstance(url, str):
            continue
        parsed = urlparse(url)
        if parsed.path:
            return parsed.path.rstrip("/") or "/"
        if url.startswith("/"):
            return url.rstrip("/") or "/"
    return fallback


# The developer.sas.com copy of the Workflow spec drops the top-level
# `tags` list, and with it the x-sas-internal flag on "Settings". Until
# November 2026 it still held the eight operations under that tag. The pin
# keeps them out of the public raw facade if they return. Keyed by spec title.
KNOWN_INTERNAL_TAGS: dict[str, frozenset[str]] = {
    "Visual Investigator Workflow": frozenset({"Settings"}),
}


def remove_internal_operations(spec: dict[str, Any]) -> int:
    removed = 0
    normalized_paths: dict[str, Any] = {}
    used_tags: set[str] = set()
    # A tag flagged x-sas-internal is SAS declaring the whole group
    # non-public, but only operation-level flags used to be honoured, so every
    # operation under such a tag (Workflows "Settings") shipped in the public
    # raw facade. Internal endpoints must never reach client.api.*.
    internal_tags = {
        tag.get("name")
        for tag in spec.get("tags", []) or []
        if isinstance(tag, dict) and tag.get("x-sas-internal") is True
    }
    internal_tags |= KNOWN_INTERNAL_TAGS.get(spec.get("info", {}).get("title", ""), frozenset())

    for path_name, path_item in spec.get("paths", {}).items():
        retained_path_item = {
            key: value for key, value in path_item.items() if key not in HTTP_METHODS
        }
        for method, operation in path_item.items():
            if method not in HTTP_METHODS:
                continue
            if isinstance(operation, dict) and (
                operation.get("x-sas-internal") is True
                or any(tag in internal_tags for tag in operation.get("tags", []) or [])
            ):
                removed += 1
                continue
            retained_path_item[method] = operation
            for tag in operation.get("tags", []):
                used_tags.add(tag)

        if any(method in retained_path_item for method in HTTP_METHODS):
            normalized_paths[path_name] = retained_path_item

    spec["paths"] = normalized_paths

    if "tags" in spec:
        spec["tags"] = [
            tag
            for tag in spec["tags"]
            if tag.get("x-sas-internal") is not True and tag.get("name") in used_tags
        ]

    return removed


# A flagged schema that a public operation still needs. Each entry is
# ``schema name -> reason`` and keeps the schema in the public models. Empty on
# purpose: add a name only with the reason the public operation cannot lose it.
_INTERNAL_SCHEMA_ALLOWLIST: dict[str, str] = {}

_COMPONENT_REF_PREFIX = "#/components/"


@dataclass(frozen=True)
class InternalRemovals:
    """What normalization dropped because the spec flags it ``x-sas-internal``.

    ``schemas`` counts every orphaned internal component, which includes the
    ``components.examples`` entry that documents an internal schema.
    """

    operations: int = 0
    parameters: int = 0
    properties: int = 0
    schemas: int = 0


def _is_internal(node: Any) -> bool:
    return isinstance(node, dict) and node.get("x-sas-internal") is True


def _component_refs(node: Any) -> set[tuple[str, str]]:
    """Return every ``(section, name)`` component that ``node`` refers to."""
    found: set[tuple[str, str]] = set()

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            ref = value.get("$ref")
            if isinstance(ref, str) and ref.startswith(_COMPONENT_REF_PREFIX):
                section, _, name = ref[len(_COMPONENT_REF_PREFIX) :].partition("/")
                if name:
                    found.add((section, name))
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(node)
    return found


def _drop_internal_parameters(spec: dict[str, Any]) -> int:
    components = spec.get("components")
    declared = components.get("parameters") if isinstance(components, dict) else None
    declared = declared if isinstance(declared, dict) else {}
    internal_refs = {
        f"{_COMPONENT_REF_PREFIX}parameters/{name}"
        for name, parameter in declared.items()
        if _is_internal(parameter)
    }

    def keep(parameter: Any) -> bool:
        if _is_internal(parameter):
            return False
        return not (isinstance(parameter, dict) and parameter.get("$ref") in internal_refs)

    removed = 0
    for path_item in (spec.get("paths") or {}).values():
        if not isinstance(path_item, dict):
            continue
        holders = [path_item]
        holders.extend(
            operation
            for method, operation in path_item.items()
            if method in HTTP_METHODS and isinstance(operation, dict)
        )
        for holder in holders:
            parameters = holder.get("parameters")
            if not isinstance(parameters, list):
                continue
            retained = [parameter for parameter in parameters if keep(parameter)]
            removed += len(parameters) - len(retained)
            holder["parameters"] = retained
    for ref in internal_refs:
        del declared[ref.rsplit("/", 1)[1]]
    return removed


def _drop_internal_properties(node: Any) -> int:
    removed = 0
    if isinstance(node, dict):
        properties = node.get("properties")
        if isinstance(properties, dict):
            for name in [name for name, schema in properties.items() if _is_internal(schema)]:
                del properties[name]
                removed += 1
                required = node.get("required")
                if isinstance(required, list) and name in required:
                    required.remove(name)
                    if not required:
                        del node["required"]
        for child in node.values():
            removed += _drop_internal_properties(child)
    elif isinstance(node, list):
        for child in node:
            removed += _drop_internal_properties(child)
    return removed


def _first_referrer(
    spec: dict[str, Any], target: tuple[str, str], *, skip: set[tuple[str, str]]
) -> str | None:
    """Name one place that refers to ``target``, ignoring the components in ``skip``."""
    for path_name, path_item in (spec.get("paths") or {}).items():
        if target in _component_refs(path_item):
            return f"path {path_name}"
    for section, entries in (spec.get("components") or {}).items():
        if not isinstance(entries, dict):
            continue
        for name, entry in entries.items():
            if (section, name) in skip or (section, name) == target:
                continue
            if target in _component_refs(entry):
                return f"components.{section}.{name}"
    roots = {key: value for key, value in spec.items() if key not in ("components", "paths")}
    return "the document root" if target in _component_refs(roots) else None


def _drop_orphaned_internal_components(spec: dict[str, Any]) -> int:
    components = spec.get("components")
    if not isinstance(components, dict):
        return 0
    flagged = {
        (section, name)
        for section, entries in components.items()
        if isinstance(entries, dict)
        for name, entry in entries.items()
        if _is_internal(entry)
    }
    if not flagged:
        return 0

    # Reachability starts at everything outside ``components`` (the retained
    # paths above all) and follows $ref to a fixpoint. An internal schema that
    # only another orphaned internal schema refers to is never reached.
    roots = {key: value for key, value in spec.items() if key != "components"}
    reachable: set[tuple[str, str]] = set()
    frontier = _component_refs(roots)
    while frontier:
        reachable |= frontier
        found: set[tuple[str, str]] = set()
        for section, name in frontier:
            entry = (components.get(section) or {}).get(name)
            found |= _component_refs(entry)
        frontier = found - reachable

    allowed = {
        (section, name)
        for section, name in flagged & reachable
        if section == "schemas" and name in _INTERNAL_SCHEMA_ALLOWLIST
    }
    # An internal schema reached only through another internal schema is named
    # by that one's error, so referrers that are themselves refused are skipped.
    refused = (flagged & reachable) - allowed
    for section, name in sorted(refused):
        referrer = _first_referrer(spec, (section, name), skip=refused)
        if referrer is None:
            continue
        raise ValueError(
            f"components.{section}.{name} is x-sas-internal but {referrer} still refers "
            "to it. The SDK does not wrap internal surface. Drop the referrer, or add the "
            "schema to _INTERNAL_SCHEMA_ALLOWLIST with the reason it has to stay public."
        )
    if refused:
        raise ValueError(f"x-sas-internal components are still referenced: {sorted(refused)}")
    for section, name in allowed:
        components[section][name].pop("x-sas-internal")

    removed = 0
    for section, name in sorted(flagged - reachable):
        del components[section][name]
        removed += 1

    # A public but unused component can still point at what was just removed.
    for section, name in sorted(flagged - reachable):
        for other_section, entries in components.items():
            if not isinstance(entries, dict):
                continue
            for other_name, entry in entries.items():
                if (section, name) in _component_refs(entry):
                    raise ValueError(
                        f"components.{section}.{name} is x-sas-internal and was removed, "
                        f"but components.{other_section}.{other_name} refers to it."
                    )
    return removed


def _surviving_internal_nodes(node: Any, path: str = "#") -> list[str]:
    found: list[str] = []
    if isinstance(node, dict):
        if _is_internal(node):
            found.append(path)
        for key, child in node.items():
            found.extend(_surviving_internal_nodes(child, f"{path}/{key}"))
    elif isinstance(node, list):
        for index, child in enumerate(node):
            found.extend(_surviving_internal_nodes(child, f"{path}/{index}"))
    return found


def remove_internal_parameters_and_schemas(spec: dict[str, Any]) -> InternalRemovals:
    """Drop every ``x-sas-internal`` node that is not an operation or a tag.

    Only operations and tags were dropped. The flag was then deleted
    everywhere else, so an internal parameter (``optimizeAuthorizations`` on
    ``GET /folders``) and an internal schema (``entityLevelRules`` in datahub)
    became public SDK names.

    Run it after :func:`remove_internal_operations`, which is what orphans the
    schemas of internal operations, and before the flag is stripped.

    Args:
        spec: The spec to change in place.

    Returns:
        How many parameters, properties and components were removed.
        ``operations`` is left at 0 for the caller to fill in.

    Raises:
        ValueError: When a public operation or component still refers to an
            internal component that is not allowlisted, or when a flagged node
            of a kind this function does not handle survives.
    """
    parameters = _drop_internal_parameters(spec)
    properties = _drop_internal_properties(spec)
    schemas = _drop_orphaned_internal_components(spec)
    survivors = _surviving_internal_nodes(spec)
    if survivors:
        raise ValueError(
            "x-sas-internal nodes survived normalization, and the SDK does not wrap "
            f"internal surface: {', '.join(survivors)}"
        )
    return InternalRemovals(parameters=parameters, properties=properties, schemas=schemas)


def normalize_operation_ids(spec: dict[str, Any]) -> None:
    operation_ids = [
        operation.get("operationId")
        for _, _, operation in iter_operations(spec)
        if isinstance(operation.get("operationId"), str)
    ]
    duplicates = {
        operation_id for operation_id in operation_ids if operation_ids.count(operation_id) > 1
    }
    used: set[str] = set()

    for path_name, method, operation in iter_operations(spec):
        current = operation.get("operationId")
        if (
            isinstance(current, str)
            and current not in duplicates
            and current not in WEAK_OPERATION_IDS
            and current not in used
        ):
            used.add(current)
            continue

        candidate = build_operation_id(operation.get("tags", []), method, path_name)
        suffix = 2
        while candidate in used:
            base_candidate = build_operation_id(operation.get("tags", []), method, path_name)
            candidate = f"{base_candidate}_{suffix}"
            suffix += 1
        operation["operationId"] = candidate
        used.add(candidate)


def inject_bearer_auth(spec: dict[str, Any]) -> None:
    components = spec.setdefault("components", {})
    security_schemes = components.setdefault("securitySchemes", {})
    security_schemes["bearerAuth"] = {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
    }
    spec["security"] = [{"bearerAuth": []}]


def strip_schema_titles(spec: dict[str, Any]) -> None:
    if "paths" in spec:
        spec["paths"] = deep_strip_key(spec["paths"], "title")
    components = spec.get("components")
    if isinstance(components, dict) and "schemas" in components:
        components["schemas"] = deep_strip_key(components["schemas"], "title")


def normalize_header_parameter_formats(spec: dict[str, Any]) -> None:
    def maybe_fix_parameter(parameter: dict[str, Any]) -> None:
        if parameter.get("in") != "header":
            return
        schema = parameter.get("schema")
        if not isinstance(schema, dict):
            return
        if schema.get("type") == "string" and schema.get("format") in {"date", "date-time"}:
            schema.pop("format", None)

    for path_item in spec.get("paths", {}).values():
        if isinstance(path_item, dict):
            for parameter in path_item.get("parameters", []):
                if isinstance(parameter, dict):
                    maybe_fix_parameter(parameter)
            for method, operation in path_item.items():
                if method not in HTTP_METHODS or not isinstance(operation, dict):
                    continue
                for parameter in operation.get("parameters", []):
                    if isinstance(parameter, dict):
                        maybe_fix_parameter(parameter)

    components = spec.get("components", {})
    if isinstance(components, dict):
        for parameter in components.get("parameters", {}).values():
            if isinstance(parameter, dict):
                maybe_fix_parameter(parameter)


def remove_body_media_types_without_schema(spec: dict[str, Any]) -> None:
    for _, _, operation in iter_operations(spec):
        request_body = resolve_ref(spec, operation.get("requestBody"))
        if not isinstance(request_body, dict):
            continue
        content = request_body.get("content")
        if not isinstance(content, dict):
            continue

        invalid_content_types = [
            content_type
            for content_type, media_type in content.items()
            if not isinstance(media_type, dict) or media_type.get("schema") is None
        ]
        for content_type in invalid_content_types:
            content.pop(content_type, None)


def hoist_shared_field_value_schemas(spec: dict[str, Any]) -> None:
    components = spec.setdefault("components", {})
    schemas = components.setdefault("schemas", {})
    if not isinstance(schemas, dict):
        return

    document_schema = schemas.get("document")
    if isinstance(document_schema, dict):
        document_properties = document_schema.setdefault("properties", {})
        field_values = document_properties.get("fieldValues")
        if isinstance(field_values, dict):
            schemas["DocumentFieldValues"] = {
                "type": "object",
                "description": field_values.get("description"),
                "additionalProperties": field_values.get("additionalProperties", True),
            }
            document_properties["fieldValues"] = {
                "$ref": "#/components/schemas/DocumentFieldValues"
            }

    relationship_link_schema = schemas.get("relationshipLink")
    if isinstance(relationship_link_schema, dict):
        relationship_properties = relationship_link_schema.setdefault("properties", {})
        field_values = relationship_properties.get("fieldValues")
        if isinstance(field_values, dict):
            schemas["RelationshipLinkFieldValues"] = {
                "type": "object",
                "description": field_values.get("description"),
                "additionalProperties": field_values.get("additionalProperties", True),
            }
            relationship_properties["fieldValues"] = {
                "$ref": "#/components/schemas/RelationshipLinkFieldValues"
            }


def ensure_array_items(spec: dict[str, Any]) -> None:
    def walk(value: Any) -> None:
        if isinstance(value, dict):
            if (
                value.get("type") == "array"
                and "items" not in value
                and not value.get("prefixItems")
            ):
                value["items"] = {}
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(spec)


def normalize_reference_list_list_response(spec: dict[str, Any]) -> None:
    path_item = spec.get("paths", {}).get("/admin/lists")
    if not isinstance(path_item, dict):
        return

    operation = path_item.get("get")
    if not isinstance(operation, dict):
        return

    parameters = operation.setdefault("parameters", [])
    if isinstance(parameters, list):
        existing_names = {
            parameter.get("name")
            for parameter in parameters
            if isinstance(parameter, dict) and parameter.get("in") == "query"
        }
        for name, description in {
            "start": "The zero-based index of the first item to return.",
            "limit": "The maximum number of items to return.",
        }.items():
            if name not in existing_names:
                parameters.append({
                    "name": name,
                    "in": "query",
                    "schema": {"type": "integer"},
                    "description": description,
                    "required": False,
                })

    response_200 = resolve_ref(spec, operation.get("responses", {}).get("200"))
    if not isinstance(response_200, dict):
        return

    content = response_200.get("content")
    if not isinstance(content, dict):
        return

    json_media = content.get("application/json")
    collection_media = content.get("application/vnd.sas.collection")
    if not isinstance(json_media, dict) or not isinstance(collection_media, dict):
        return

    json_schema = json_media.get("schema")
    collection_schema = collection_media.get("schema")
    if not isinstance(json_schema, dict) or not isinstance(collection_schema, dict):
        return

    if json_schema == collection_schema:
        return

    json_media["schema"] = {
        "oneOf": [
            copy.deepcopy(json_schema),
            copy.deepcopy(collection_schema),
        ]
    }


# The eight alert-service PUTs below answer 412 and 428 in the spec but
# declare no `If-Match` header, so the generated operations could not send one
# and every SDK `update` on the alert configuration plane was a blind
# full-replace PUT: two admins editing one queue overwrote each other silently.
# Keyed by the source operationId, with the path beside it because the logic
# expression PUT is named plain `update`. Delete an entry when upstream declares
# the header itself: `declare_if_match_on_alert_updates` refuses to run then.
ALERT_UPDATES_MISSING_IF_MATCH: dict[str, str] = {
    "updateQueue": "/queues/{queueId}",
    "updateDomain": "/domains/{domainId}",
    "updateAlertDispositions": "/alertDispositions/{dispositionId}",
    "update": "/logicExpressions/{logicExpressionId}",
    "updateTriageDefinitions": "/triageDefinitions/{triageDefinitionId}",
    "updateRoutingRules": "/routingRules/{routingRuleId}",
    "updateEnrichmentFields": "/enrichmentFields/{enrichmentFieldId}",
    "updateScenarioTags": "/scenarioTags/{scenarioTagId}",
}


def _declare_if_match(
    spec: dict[str, Any],
    missing: dict[str, str],
    *,
    service: str,
    table: str,
    method: str = "put",
) -> int:
    """Append an optional string ``If-Match`` header to each listed operation.

    Args:
        spec: The spec, edited in place.
        missing: Source operationId to path, for the operations that lack the header.
        service: Service name for the error text.
        table: Name of the constant that lists the operations, for the error text.
        method: HTTP method of every listed operation, lower case.

    Returns:
        The number of operations that gained the header.

    Raises:
        ValueError: When a listed operation is missing from the spec, or
            already declares ``If-Match``.
    """
    paths = spec.get("paths", {})
    for operation_id, path_name in missing.items():
        path_item = paths.get(path_name)
        operation = path_item.get(method) if isinstance(path_item, dict) else None
        if not isinstance(operation, dict) or operation.get("operationId") != operation_id:
            raise ValueError(
                f"Cannot declare If-Match: the {service} spec has no {method.upper()} "
                f"{path_name} with operationId {operation_id!r}"
            )
        declared = [
            resolve_ref(spec, parameter)
            for parameter in [*path_item.get("parameters", []), *operation.get("parameters", [])]
        ]
        if any(
            isinstance(parameter, dict)
            and parameter.get("in") == "header"
            and str(parameter.get("name", "")).lower() == "if-match"
            for parameter in declared
        ):
            raise ValueError(
                f"{operation_id} ({method.upper()} {path_name}) already declares If-Match; "
                f"delete its entry from {table}"
            )
        action = "delete" if method == "delete" else "update"
        operation.setdefault("parameters", []).append({
            "name": "If-Match",
            "in": "header",
            "required": False,
            "description": f"Specifies the entity tag value of the item to {action}.",
            "schema": {"type": "string"},
        })
    return len(missing)


def declare_if_match_on_alert_updates(spec: dict[str, Any]) -> int:
    """Declare an optional ``If-Match`` header on the alert PUTs that lack one.

    The parameter has the shape ``updateStrategy`` already declares. Run this
    before :func:`normalize_operation_ids`, which may rename an operation.

    Args:
        spec: The alerts spec, edited in place.

    Returns:
        The number of operations that gained the header.

    Raises:
        ValueError: When a listed operation is missing from the spec, or
            already declares ``If-Match`` (upstream fixed it, so the entry in
            ``ALERT_UPDATES_MISSING_IF_MATCH`` must go).
    """
    return _declare_if_match(
        spec,
        ALERT_UPDATES_MISSING_IF_MATCH,
        service="alerts",
        table="ALERT_UPDATES_MISSING_IF_MATCH",
    )


# The Data Hub document PUT answers 412 and 428 in the spec but declares
# no `If-Match` header, so the generated operation could not carry the
# precondition every locked document write needs. The SDK sent that PUT
# by hand through the hardened client instead, outside the generated layer.
# Delete the entry when upstream declares the header itself.
DATAHUB_UPDATES_MISSING_IF_MATCH: dict[str, str] = {
    "updateInternalDocument": "/documents/{entityTypeName}/{documentId}",
}


def declare_if_match_on_document_put(spec: dict[str, Any]) -> int:
    """Declare an optional ``If-Match`` header on the Data Hub document PUT.

    Run this before :func:`normalize_operation_ids`, which may rename an
    operation.

    Args:
        spec: The Data Hub spec, edited in place.

    Returns:
        The number of operations that gained the header.

    Raises:
        ValueError: When the operation is missing from the spec, or already
            declares ``If-Match`` (upstream fixed it, so the entry in
            ``DATAHUB_UPDATES_MISSING_IF_MATCH`` must go).
    """
    return _declare_if_match(
        spec,
        DATAHUB_UPDATES_MISSING_IF_MATCH,
        service="datahub",
        table="DATAHUB_UPDATES_MISSING_IF_MATCH",
    )


# The two Data Hub routes that delete a file associated with a
# document declare no `If-Match` header. The attachment delete sends one
# and treats a 412 as a conflict, so it went around the generated
# operations by hand. Delete an entry when upstream declares the header itself.
DATAHUB_DELETES_MISSING_IF_MATCH: dict[str, str] = {
    "deleteFile": "/documents/{objectTypeName}/{objectId}/files/{fileId}",
    "deleteDocumentAttachments": (
        "/documents/{entityTypeName}/{documentId}/attachments/{attachmentId}"
    ),
}


def declare_if_match_on_file_deletes(spec: dict[str, Any]) -> int:
    """Declare an optional ``If-Match`` header on the Data Hub file deletes.

    Run this before :func:`normalize_operation_ids`, which may rename an
    operation.

    Args:
        spec: The Data Hub spec, edited in place.

    Returns:
        The number of operations that gained the header.

    Raises:
        ValueError: When an operation is missing from the spec, or already
            declares ``If-Match`` (upstream fixed it, so its entry in
            ``DATAHUB_DELETES_MISSING_IF_MATCH`` must go).
    """
    return _declare_if_match(
        spec,
        DATAHUB_DELETES_MISSING_IF_MATCH,
        service="datahub",
        table="DATAHUB_DELETES_MISSING_IF_MATCH",
        method="delete",
    )


# The Files raw upload (`createNewFile`, POST /files) types its `*/*`
# body as the `file` schema, a plain string, while the generated code sends
# `body.payload`, so the body was unusable. Nor can it carry a Content-Length,
# and httpx2 sends an iterable body chunked unless the length is given; the SDK
# streams the caller's file with its length. So the attachment upload
# went around the generated operation by hand.
FILES_RAW_UPLOAD = ("createNewFile", "/files#rawUpload")


def fix_raw_upload_operation(spec: dict[str, Any]) -> int:
    """Type the raw upload's body as binary and declare a ``Content-Length`` header.

    Args:
        spec: The Files spec, edited in place.

    Returns:
        The number of operations changed.

    Raises:
        ValueError: When the operation is missing, its body is already binary,
            or it already declares ``Content-Length`` (upstream fixed it, so
            this step must go).
    """
    operation_id, path_name = FILES_RAW_UPLOAD
    path_item = spec.get("paths", {}).get(path_name)
    operation = path_item.get("post") if isinstance(path_item, dict) else None
    if not isinstance(operation, dict) or operation.get("operationId") != operation_id:
        raise ValueError(
            f"Cannot fix the raw upload: the files spec has no POST {path_name} "
            f"with operationId {operation_id!r}"
        )
    content = operation.get("requestBody", {}).get("content", {})
    if set(content) != {"*/*"}:
        raise ValueError(f"{operation_id} body media types changed: {sorted(content)}")
    binary = {"type": "string", "format": "binary"}
    if resolve_ref(spec, content["*/*"].get("schema", {})) == binary:
        raise ValueError(f"{operation_id} already types its body as binary; drop this step")
    content["*/*"]["schema"] = binary
    content["*/*"].pop("examples", None)
    parameters = operation.setdefault("parameters", [])
    if any(
        isinstance(parameter, dict)
        and parameter.get("in") == "header"
        and str(parameter.get("name", "")).lower() == "content-length"
        for parameter in (resolve_ref(spec, item) for item in parameters)
    ):
        raise ValueError(f"{operation_id} already declares Content-Length; drop this step")
    parameters.append({
        "name": "Content-Length",
        "in": "header",
        "required": False,
        "description": "Length of the body in bytes, for a body sent as a stream.",
        "schema": {"type": "string"},
    })
    return 1


# POST /suppressedScenarios declares two request media types for a
# single `suppressedScenarioRep`, and the service answers 415 to both
# (live-verified 2026-09-13). It takes a collection of reps as
# `application/vnd.sas.collection+json;version=2`, so the create went around the
# generated operation by hand.
SUPPRESSED_SCENARIO_CREATE = ("createSuppressedScenarios", "/suppressedScenarios")
SUPPRESSED_SCENARIO_CREATE_MEDIA_TYPE = "application/vnd.sas.collection+json;version=2"


def type_suppressed_scenario_create_body(spec: dict[str, Any]) -> int:
    """Declare the collection body the suppressed-scenario create actually takes.

    Args:
        spec: The alerts spec, edited in place.

    Returns:
        The number of operations changed.

    Raises:
        ValueError: When the operation is missing, or its request body is no
            longer the two single-rep media types (upstream changed it, so this
            step must be reviewed).
    """
    operation_id, path_name = SUPPRESSED_SCENARIO_CREATE
    path_item = spec.get("paths", {}).get(path_name)
    operation = path_item.get("post") if isinstance(path_item, dict) else None
    if not isinstance(operation, dict) or operation.get("operationId") != operation_id:
        raise ValueError(
            f"Cannot retype the suppressed-scenario create: the alerts spec has no POST "
            f"{path_name} with operationId {operation_id!r}"
        )
    content = operation.get("requestBody", {}).get("content", {})
    expected = {
        "application/json",
        "application/vnd.sas.investigation.triage.suppressed.scenario+json",
    }
    if set(content) != expected:
        raise ValueError(
            f"{operation_id} request media types changed to {sorted(content)}; review this step"
        )
    operation["requestBody"]["content"] = {
        SUPPRESSED_SCENARIO_CREATE_MEDIA_TYPE: {
            "schema": {"$ref": "#/components/schemas/suppressedScenarioCollectionRep"}
        }
    }
    return 1


# `scenarioCollectionRep.items` was declared as `alertRep`, so every
# scenario of a strategy parsed into an `AlertRep` with every field unset. The
# alerts v6 spec typed it as `scenarioRep`, but that schema omits two keys a
# tenant sends (live-verified 2026-09-30). Without them, `ScenarioRecord`'s
# description and strategy id would read as None. Only those two are added.
#
# The alerts v9 spec (Viya 2026.10) is back to `alertRep` and no longer declares
# `scenarioRep` at all. `GET /strategies/{strategyId}/scenarios` still answers
# with scenarios, so the SDK restores the v6 schema and points the collection at
# it again.
SCENARIO_REP_SCHEMA: dict[str, Any] = {
    "type": "object",
    "description": "A scenario representation.",
    "properties": {
        "links": {"type": "array", "items": {"$ref": "#/components/schemas/link"}},
        "version": {"type": "integer"},
        "scenarioId": {"type": "string", "maxLength": 36},
        "scenarioName": {"type": "string", "maxLength": 255},
        "creationTimeStamp": {"type": "string"},
        "modifiedTimeStamp": {"type": "string"},
        "createdBy": {"type": "string", "maxLength": 255},
        "modifiedBy": {"type": "string", "maxLength": 255},
    },
}

SCENARIO_REP_MISSING_PROPERTIES: dict[str, Any] = {
    "scenarioDescription": {"type": "string"},
    "strategyId": {"type": "string"},
}

# The queue-metrics response is `array` of bare `object`, so the generated
# item model declared no field at all. Keys and units are live-verified
# 2026-09-30; both ages are in hours.
QUEUE_METRICS_REP_SCHEMA: dict[str, Any] = {
    "type": "object",
    "description": "Today's alert counts and ages for one queue of a strategy.",
    "properties": {
        "id": {"type": "string"},
        "name": {"type": "string"},
        "active_alerts": {"type": "integer"},
        "num_serviceable": {"type": "integer"},
        "high_count": {"type": "integer"},
        "med_count": {"type": "integer"},
        "low_count": {"type": "integer"},
        "none_count": {"type": "integer"},
        "unscored_count": {"type": "integer"},
        "median_score": {"type": "number", "nullable": True},
        "median_age": {"type": "number", "nullable": True},
        "oldest": {"type": "number", "nullable": True},
    },
}

_QUEUE_METRICS_PATH = "/strategies/{strategyId}/queues/metrics"


def _add_schema(spec: dict[str, Any], name: str, schema: dict[str, Any]) -> None:
    """Add one component schema, refusing to replace one upstream now ships.

    Args:
        spec: The spec, edited in place.
        name: Component schema name.
        schema: The schema to add; copied.

    Raises:
        ValueError: When the spec already declares ``name``.
    """
    schemas = spec.setdefault("components", {}).setdefault("schemas", {})
    if name in schemas:
        raise ValueError(
            f"The alerts spec already declares the schema {name!r}; "
            "delete the SDK's own copy from tools/generate_sdk/_normalize.py"
        )
    schemas[name] = copy.deepcopy(schema)


def extend_scenario_rep(spec: dict[str, Any]) -> None:
    """Add the scenario keys a tenant sends that ``scenarioRep`` does not declare.

    Args:
        spec: The alerts spec, edited in place.

    When the spec types the items as ``alertRep`` and has no ``scenarioRep``
    (alerts v9), the v6 ``scenarioRep`` is restored and the items point at it.

    Raises:
        ValueError: When ``scenarioCollectionRep.items`` is typed as anything
            else, or ``scenarioRep`` already declares one of the added
            properties (upstream fixed it, so this rewrite must go).
    """
    schemas = spec.get("components", {}).get("schemas", {})
    collection = schemas.get("scenarioCollectionRep")
    parts = collection.get("allOf", []) if isinstance(collection, dict) else []
    items_owners = [
        part["properties"]["items"]
        for part in parts
        if isinstance(part, dict) and "items" in part.get("properties", {})
    ]
    scenario_ref = {"$ref": "#/components/schemas/scenarioRep"}
    if (
        len(items_owners) == 1
        and items_owners[0].get("items") == {"$ref": "#/components/schemas/alertRep"}
        and "scenarioRep" not in schemas
    ):
        schemas["scenarioRep"] = copy.deepcopy(SCENARIO_REP_SCHEMA)
        items_owners[0]["items"] = dict(scenario_ref)
    if len(items_owners) != 1 or items_owners[0].get("items") != scenario_ref:
        raise ValueError(
            "Cannot extend scenarios: the alerts spec's scenarioCollectionRep.items "
            "is not an array of scenarioRep"
        )
    properties = schemas["scenarioRep"].setdefault("properties", {})
    already = sorted(set(SCENARIO_REP_MISSING_PROPERTIES) & set(properties))
    if already:
        raise ValueError(
            f"scenarioRep already declares {already}; drop them from "
            "SCENARIO_REP_MISSING_PROPERTIES in tools/generate_sdk/_normalize.py"
        )
    properties.update(copy.deepcopy(SCENARIO_REP_MISSING_PROPERTIES))


def type_queue_metrics_items(spec: dict[str, Any]) -> None:
    """Give the queue-metrics response a typed item schema.

    Args:
        spec: The alerts spec, edited in place.

    Raises:
        ValueError: When the operation is missing, or its JSON response is no
            longer an array of bare objects (upstream typed it, so this rewrite
            must go).
    """
    operation = spec.get("paths", {}).get(_QUEUE_METRICS_PATH, {}).get("get")
    if not isinstance(operation, dict) or operation.get("operationId") != (
        "getQueueMetricsByStrategy"
    ):
        raise ValueError(
            f"Cannot type queue metrics: the alerts spec has no GET {_QUEUE_METRICS_PATH} "
            "with operationId 'getQueueMetricsByStrategy'"
        )
    content = operation.get("responses", {}).get("200", {}).get("content", {})
    bare = {"type": "array", "items": {"type": "object"}}
    typed = [media for media in content.values() if media.get("schema") == bare]
    if "application/json" not in content or len(typed) != len(content):
        raise ValueError(
            "getQueueMetricsByStrategy no longer answers an array of bare objects; "
            "delete type_queue_metrics_items"
        )
    _add_schema(spec, "queueMetricsRep", QUEUE_METRICS_REP_SCHEMA)
    for media in typed:
        media["schema"] = {
            "type": "array",
            "items": {"$ref": "#/components/schemas/queueMetricsRep"},
        }


GRAPH_PARTIAL_PATHS = ("/graphs", "/traversals")

# SAND event field prescriptions are tokenized text such as "{last_seen_at}",
# which SAND fills in from record fields when it extracts an event. The spec
# says so in each description, and its own examples use tokens, but types the
# three timestamps as `format: date-time`. The generated model parsed them with
# `datetime.fromisoformat`, so any type configuration with events failed to
# load, and `admin.search_types.update` refused to send one. Delete an entry
# when upstream drops the format.
SAND_EVENT_FIELD_TOKENIZED_TIMESTAMPS: tuple[str, ...] = (
    "pointTimestamp",
    "intervalStartTimestamp",
    "intervalEndTimestamp",
)


def untype_tokenized_event_timestamps(spec: dict[str, Any]) -> None:
    """Type SAND's tokenized event timestamps as plain strings.

    Args:
        spec: The SAND spec, edited in place.

    Raises:
        ValueError: When ``typeConfigurationEventFields`` or one of the listed
            properties is missing, or a property is no longer a ``date-time``
            string (upstream fixed it, so its entry in
            ``SAND_EVENT_FIELD_TOKENIZED_TIMESTAMPS`` must go).
    """
    schema = spec.get("components", {}).get("schemas", {}).get("typeConfigurationEventFields")
    if not isinstance(schema, dict):
        raise ValueError("sand: schema typeConfigurationEventFields is missing")
    properties = schema.get("properties", {})
    for name in SAND_EVENT_FIELD_TOKENIZED_TIMESTAMPS:
        prop = properties.get(name)
        if not isinstance(prop, dict):
            raise ValueError(f"sand: typeConfigurationEventFields.{name} is missing")
        if prop.get("type") != "string" or prop.get("format") != "date-time":
            raise ValueError(
                f"sand: typeConfigurationEventFields.{name} is no longer a date-time string; "
                "remove it from SAND_EVENT_FIELD_TOKENIZED_TIMESTAMPS"
            )
        del prop["format"]


def accept_partial_graph_responses(spec: dict[str, Any]) -> None:
    """Declare the 206 that SAND's graph operations answer with a usable graph.

    SAND answers ``POST /graphs`` with 206 when it builds the graph but cancels
    part of the work, such as the metrics calculation on a large graph (error
    95232). The body is the full ``graph`` plus an ``errors`` list that says what
    was cancelled. The spec documents only 200 and 400, so the generated client
    rejected the 206. This copies the 200 response to 206 on both graph
    operations and adds ``errors`` to the ``graph`` schema.
    """
    paths = spec.get("paths", {})
    for path_name in GRAPH_PARTIAL_PATHS:
        operation = paths.get(path_name, {}).get("post")
        if not isinstance(operation, dict):
            continue
        responses = operation.get("responses", {})
        if "200" in responses and "206" not in responses:
            partial = copy.deepcopy(responses["200"])
            partial["description"] = (
                "The graph was built, but SAND cancelled part of the work. `errors` says what."
            )
            responses["206"] = partial
    graph = spec.get("components", {}).get("schemas", {}).get("graph")
    if isinstance(graph, dict):
        graph.setdefault("properties", {}).setdefault(
            "errors",
            {
                "description": "Work SAND cancelled while it built the graph.",
                "type": "array",
                "items": {"$ref": "#/components/schemas/error2"},
            },
        )


def remove_generic_json_variants_for_sand(spec: dict[str, Any]) -> None:
    for path_item in spec.get("paths", {}).values():
        if not isinstance(path_item, dict):
            continue
        for operation in path_item.values():
            if not isinstance(operation, dict):
                continue
            request_body = resolve_ref(spec, operation.get("requestBody"))
            if isinstance(request_body, dict):
                request_content = request_body.get("content")
                if isinstance(request_content, dict):
                    has_vendor = any(
                        content_type != "application/json"
                        and content_type.startswith("application/vnd.sas.")
                        for content_type in request_content
                    )
                    if has_vendor:
                        request_content.pop("application/json", None)
            for response in operation.get("responses", {}).values():
                resolved_response = resolve_ref(spec, response)
                if not isinstance(resolved_response, dict):
                    continue
                response_content = resolved_response.get("content")
                if not isinstance(response_content, dict):
                    continue
                has_vendor = any(
                    content_type != "application/json"
                    and content_type.startswith("application/vnd.sas.")
                    for content_type in response_content
                )
                if has_vendor:
                    response_content.pop("application/json", None)


def remove_non_json_vendor_variants_when_json_available(spec: dict[str, Any]) -> None:
    def should_drop(content_type: str) -> bool:
        base = content_type.split(";", 1)[0].strip().lower()
        return base.startswith("application/vnd.sas.") and "json" not in base

    for _, _, operation in iter_operations(spec):
        request_body = resolve_ref(spec, operation.get("requestBody"))
        if isinstance(request_body, dict):
            request_content = request_body.get("content")
            if isinstance(request_content, dict) and "application/json" in request_content:
                for content_type in list(request_content):
                    if should_drop(content_type):
                        request_content.pop(content_type, None)
        for response in operation.get("responses", {}).values():
            resolved_response = resolve_ref(spec, response)
            if not isinstance(resolved_response, dict):
                continue
            response_content = resolved_response.get("content")
            if not isinstance(response_content, dict) or "application/json" not in response_content:
                continue
            for content_type in list(response_content):
                if should_drop(content_type):
                    response_content.pop(content_type, None)


def collapse_duplicate_binary_request_variants(spec: dict[str, Any]) -> None:
    """Keep one media type when a request body offers several binary encodings.

    The transport spec accepts the same ZIP as ``application/zip`` and
    ``application/vnd.sas.zip``. Both normalize to ``File``, so the generator
    emits two identical ``isinstance(body, File)`` branches where the last one
    silently wins and drops the ``Unset`` import. Prefer a non-vendor type so
    the wire header is the registered one.
    """
    for _, _, operation in iter_operations(spec):
        request_body = resolve_ref(spec, operation.get("requestBody"))
        if not isinstance(request_body, dict):
            continue
        content = request_body.get("content")
        if not isinstance(content, dict):
            continue
        binary = [
            content_type
            for content_type, media_type in content.items()
            if isinstance(media_type, dict)
            and (
                normalized_content_type(spec, content_type, media_type.get("schema"))
                == "application/octet-stream"
                or content_type.split(";", 1)[0].strip().lower() == "application/octet-stream"
            )
        ]
        if len(binary) < 2:
            continue
        keep = next((ct for ct in binary if "vnd." not in ct.lower()), binary[0])
        for content_type in binary:
            if content_type != keep:
                content.pop(content_type, None)


def rename_schema(spec: dict[str, Any], old_name: str, new_name: str) -> None:
    schemas = spec.get("components", {}).get("schemas", {})
    if not isinstance(schemas, dict) or old_name not in schemas or old_name == new_name:
        return

    schemas[new_name] = schemas.pop(old_name)
    old_ref = f"#/components/schemas/{old_name}"
    new_ref = f"#/components/schemas/{new_name}"

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            if value.get("$ref") == old_ref:
                value["$ref"] = new_ref
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(spec)


def normalize_spec_document(
    source_spec: dict[str, Any], service: ServiceSpec
) -> tuple[dict[str, Any], int]:
    """Normalize one service spec and count the internal operations removed.

    Args:
        source_spec: The spec as loaded from ``openapi_definitions``.
        service: The service the spec belongs to.

    Returns:
        The normalized spec and the number of internal operations removed.
    """
    normalized, removals = normalize_spec_with_removals(source_spec, service)
    return normalized, removals.operations


def normalize_spec_with_removals(
    source_spec: dict[str, Any], service: ServiceSpec
) -> tuple[dict[str, Any], InternalRemovals]:
    """Normalize one service spec and report everything internal that was removed.

    Args:
        source_spec: The spec as loaded from ``openapi_definitions``.
        service: The service the spec belongs to.

    Returns:
        The normalized spec and the removal counts.
    """
    normalized = copy.deepcopy(source_spec)
    removed_internal_operations = remove_internal_operations(normalized)
    # Before the strip below deletes the flag from everything that is left.
    removals = replace(
        remove_internal_parameters_and_schemas(normalized),
        operations=removed_internal_operations,
    )
    normalized = deep_strip_key(normalized, "x-sas-internal")
    normalized = deep_strip_key(normalized, "examples")
    normalized = deep_strip_key(normalized, "example")
    strip_schema_titles(normalized)
    normalize_header_parameter_formats(normalized)
    remove_body_media_types_without_schema(normalized)
    hoist_shared_field_value_schemas(normalized)
    ensure_array_items(normalized)
    normalize_reference_list_list_response(normalized)
    if service.key == "sand":
        remove_generic_json_variants_for_sand(normalized)
        accept_partial_graph_responses(normalized)
        untype_tokenized_event_timestamps(normalized)
    if service.key == "files":
        fix_raw_upload_operation(normalized)
    if service.key == "datahub":
        declare_if_match_on_document_put(normalized)
        declare_if_match_on_file_deletes(normalized)
    if service.key == "alerts":
        declare_if_match_on_alert_updates(normalized)
        type_suppressed_scenario_create_body(normalized)
        extend_scenario_rep(normalized)
        type_queue_metrics_items(normalized)
    remove_non_json_vendor_variants_when_json_available(normalized)
    collapse_duplicate_binary_request_variants(normalized)
    rename_schema(normalized, "typeConfigurationFacetType", "typeConfigurationFacetTypeFacet")
    rename_schema(
        normalized,
        "visualizationResponseTypeFacetsGroupFacetType",
        "visualizationResponseTypeFacetsGroupFacetTypeResults",
    )
    rename_schema(
        normalized,
        "visualizationResponseTypeTimebarInterval",
        "visualizationResponseTypeTimebarBucket",
    )
    normalize_operation_ids(normalized)
    if service.inject_bearer_auth:
        inject_bearer_auth(normalized)
    normalized["servers"] = [
        {
            "url": extract_server_path(normalized, service.default_path),
            "description": f"Relative base path for the {service.key} service.",
        }
    ]
    return normalized, removals

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from pathlib import Path

import pytest

from tools.generate_sdk import (
    SERVICE_SPECS,
    ServiceSpec,
    collapse_duplicate_binary_request_variants,
    collect_media_type_overrides,
    iter_operations,
    load_yaml,
    normalize_spec_document,
)


@pytest.mark.specs
def test_normalization_injects_bearer_auth_and_removes_internal_operations() -> None:
    service = SERVICE_SPECS["workflows"]
    normalized, removed_internal_operations = normalize_spec_document(
        load_yaml(service.source), service
    )

    # The 8 operations under the internal "Settings" tag. The published
    # spec lost the tag's flag, so the tag is pinned.
    assert removed_internal_operations == 8
    assert normalized["security"] == [{"bearerAuth": []}]
    assert normalized["components"]["securitySchemes"]["bearerAuth"]["scheme"] == "bearer"
    assert all(
        operation.get("x-sas-internal") is None for _, _, operation in iter_operations(normalized)
    )
    assert all(
        "Settings" not in operation.get("tags", [])
        for _, _, operation in iter_operations(normalized)
    )
    assert all(tag.get("name") != "Settings" for tag in normalized.get("tags", []))
    assert normalized["servers"][0]["url"] == "/svi-datahub/workflows"


def test_remove_internal_operations_drops_operations_under_internal_tag() -> None:
    """An internal tag hides its operations even without an operation-level flag."""
    from tools.generate_sdk import remove_internal_operations

    spec = {
        "tags": [
            {"name": "Public"},
            {"name": "Hidden", "x-sas-internal": True},
        ],
        "paths": {
            "/public": {
                "get": {"tags": ["Public"], "operationId": "listPublic"},
            },
            "/hidden": {
                "get": {"tags": ["Hidden"], "operationId": "listHidden"},
                "post": {"tags": ["Hidden"], "operationId": "createHidden"},
            },
            "/flagged": {
                "get": {"tags": ["Public"], "operationId": "flagged", "x-sas-internal": True},
            },
        },
    }

    removed = remove_internal_operations(spec)

    assert removed == 3
    assert list(spec["paths"]) == ["/public"]
    assert [tag["name"] for tag in spec["tags"]] == ["Public"]


def test_normalization_rewrites_weak_and_duplicate_operation_ids() -> None:
    service = ServiceSpec(
        key="demo",
        source=Path("demo.yml"),
        package_dir=Path("demo"),
        default_path="/demo",
        spec_title="Demo",
        spec_version="1",
    )
    source_spec = {
        "openapi": "3.0.3",
        "info": {"title": "Demo", "version": "1"},
        "paths": {
            "/": {
                "get": {
                    "tags": ["Root"],
                    "operationId": "root",
                    "responses": {"200": {"description": "ok"}},
                }
            },
            "/items": {
                "get": {
                    "tags": ["Items"],
                    "operationId": "list",
                    "responses": {"200": {"description": "ok"}},
                },
                "post": {
                    "tags": ["Items"],
                    "operationId": "list",
                    "responses": {"200": {"description": "ok"}},
                },
            },
        },
        "components": {},
    }

    normalized, _ = normalize_spec_document(source_spec, service)
    ids = {
        (path_name, method): operation["operationId"]
        for path_name, method, operation in iter_operations(normalized)
    }

    assert ids[("/", "get")] == "root_get_root"
    assert ids[("/items", "get")] == "items_get_items"
    assert ids[("/items", "post")] == "items_post_items"


@pytest.mark.specs
def test_media_type_overrides_cover_vendor_json_and_binary_content() -> None:
    alerts_overrides = collect_media_type_overrides(
        normalize_spec_document(load_yaml(SERVICE_SPECS["alerts"].source), SERVICE_SPECS["alerts"])[
            0
        ]
    )
    datahub_overrides = collect_media_type_overrides(
        normalize_spec_document(
            load_yaml(SERVICE_SPECS["datahub"].source), SERVICE_SPECS["datahub"]
        )[0]
    )

    assert alerts_overrides["application/zip"] == "application/octet-stream"
    assert "application/vnd.sas.error" not in datahub_overrides
    assert datahub_overrides["application/json-patch"] == "application/json"
    assert datahub_overrides["*/*"] == "application/octet-stream"


@pytest.mark.specs
def test_reference_list_endpoint_accepts_single_or_collection_json() -> None:
    normalized, _ = normalize_spec_document(
        load_yaml(SERVICE_SPECS["datahub"].source), SERVICE_SPECS["datahub"]
    )

    schema = normalized["paths"]["/admin/lists"]["get"]["responses"]["200"]["content"][
        "application/json"
    ]["schema"]

    assert "oneOf" in schema
    assert schema["oneOf"] == [
        {"$ref": "#/components/schemas/referenceList"},
        {"$ref": "#/components/schemas/referenceListSummaryCollection"},
    ]

    parameters = normalized["paths"]["/admin/lists"]["get"]["parameters"]
    query_names = {parameter["name"] for parameter in parameters if parameter.get("in") == "query"}

    assert {"name", "start", "limit"}.issubset(query_names)


@pytest.mark.specs
def test_sand_normalization_prefers_vendor_media_types() -> None:
    normalized, _ = normalize_spec_document(
        load_yaml(SERVICE_SPECS["sand"].source), SERVICE_SPECS["sand"]
    )

    search_request_content = normalized["paths"]["/searches"]["post"]["requestBody"]["content"]
    search_response_content = normalized["paths"]["/searches"]["post"]["responses"]["200"][
        "content"
    ]

    assert "application/vnd.sas.sand.search.request+json" in search_request_content
    assert "application/json" not in search_request_content
    assert "application/vnd.sas.sand.search.response+json" in search_response_content
    assert "application/json" not in search_response_content


def test_duplicate_binary_request_variants_collapse_to_registered_type() -> None:
    binary = {"schema": {"type": "string", "format": "binary"}}
    spec = {
        "paths": {
            "/zip": {
                "post": {
                    "requestBody": {
                        "content": {
                            "application/vnd.sas.zip": dict(binary),
                            "application/zip": dict(binary),
                        }
                    }
                }
            },
            "/single": {
                "post": {"requestBody": {"content": {"application/vnd.sas.zip": dict(binary)}}}
            },
            "/json": {
                "post": {
                    "requestBody": {
                        "content": {
                            "application/json": {"schema": {"type": "object"}},
                            "application/octet-stream": dict(binary),
                        }
                    }
                }
            },
        }
    }

    collapse_duplicate_binary_request_variants(spec)

    paths = spec["paths"]
    assert list(paths["/zip"]["post"]["requestBody"]["content"]) == ["application/zip"]
    assert list(paths["/single"]["post"]["requestBody"]["content"]) == ["application/vnd.sas.zip"]
    assert set(paths["/json"]["post"]["requestBody"]["content"]) == {
        "application/json",
        "application/octet-stream",
    }


@pytest.mark.specs
def test_transport_spec_normalizes_to_public_binary_operations() -> None:
    service = SERVICE_SPECS["transport"]
    normalized, removed = normalize_spec_document(load_yaml(service.source), service)

    # The published spec carries only the two public operations.
    assert removed == 0
    operations = {(path, method) for path, method, _ in iter_operations(normalized)}
    assert operations == {("/v1/solution/importAll", "post"), ("/v1/solution/exportAll", "post")}
    body = normalized["paths"]["/v1/solution/importAll"]["post"]["requestBody"]["content"]
    assert list(body) == ["application/zip"]
    assert normalized["servers"][0]["url"] == "/svi-transport"


@pytest.mark.specs
def test_sand_graph_operations_declare_the_partial_206() -> None:
    """SAND answers 206 with a full graph when it cancels the metrics step."""
    normalized, _ = normalize_spec_document(
        load_yaml(SERVICE_SPECS["sand"].source), SERVICE_SPECS["sand"]
    )

    for path_name in ("/graphs", "/traversals"):
        responses = normalized["paths"][path_name]["post"]["responses"]
        assert responses["206"]["content"] == responses["200"]["content"]
    errors = normalized["components"]["schemas"]["graph"]["properties"]["errors"]
    assert errors["items"] == {"$ref": "#/components/schemas/error2"}

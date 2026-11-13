# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Curated record wrappers for SAS Visual Investigator admin/config payloads.

Provides a generic ``GenericAdminRecord`` fallback plus lightweight typed
subclasses that normalize the varying id/name/label key conventions across the
datahub, SAND, and alerts configuration endpoints.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, cast

from .._typing import JsonObject
from ..handles import RawBackedHandle, raw_get, raw_str, raw_to_python


class GenericAdminRecord(RawBackedHandle):
    """Fallback curated wrapper for config/admin payloads without handwritten records yet.

    Args:
        raw: Generated payload for the admin/configuration record.
    """

    _record_label: str = "AdminRecord"
    _hidden_raw_keys = frozenset({"links"})
    _id_candidates: tuple[str, ...] = ("id",)
    _name_candidates: tuple[str, ...] = ("name",)
    _label_candidates: tuple[str, ...] = ("label",)
    _description_candidates: tuple[str, ...] = ("description",)

    def __init__(self, raw: Any) -> None:
        """Bind the record to a generated admin/config payload.

        Args:
            raw: Generated payload for the admin/configuration record.
        """
        object.__setattr__(self, "_raw", raw)

    # Set by the services whose `get` reads the header, so `update` can
    # send it back as If-Match.
    _etag: str | None = None

    @property
    def etag(self) -> str | None:
        """The ``ETag`` the server sent with this record, when ``get`` read it.

        Pass it as ``if_match=`` to the service's ``update`` so an edit made by
        someone else since this read fails with ``AdminConflictError``. ``None``
        for records that came from a listing, a create or an update, and for
        services whose ``get`` does not read the header.
        """
        return self._etag

    @property
    def id(self) -> str | int | None:
        """The record's identifier, resolved across known id key conventions."""
        return cast(str | int | None, raw_get(self.raw, *self._id_candidates))

    @property
    def name(self) -> str | None:
        """The record's programmatic name."""
        return raw_str(self.raw, *self._name_candidates)

    @property
    def label(self) -> str | None:
        """The record's human-readable display label."""
        return raw_str(self.raw, *self._label_candidates)

    @property
    def description(self) -> str | None:
        """The record's descriptive text."""
        return raw_str(self.raw, *self._description_candidates)

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"id={self.id!r}"]
        if self.name is not None:
            parts.append(f"name={self.name!r}")
        if self.label not in {None, self.name}:
            parts.append(f"label={self.label!r}")
        return f"{self._record_label}({', '.join(parts)})"

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the fallback admin record."""
        payload = self._curated_raw_dict()
        return cast(JsonObject, payload if isinstance(payload, dict) else {"value": payload})


class SearchTypeRecord(GenericAdminRecord):
    """Curated record for one SAND search-type configuration."""

    _record_label = "SearchType"
    _id_candidates = ("name", "id")
    _label_candidates = ("label", "name")

    @property
    def config(self) -> JsonObject:
        """The search type's configuration payload as a plain dict."""
        config = raw_get(self.raw, "config", default={})
        if not isinstance(config, Mapping):
            return {}
        return cast(JsonObject, raw_to_python(config))

    @property
    def events(self) -> list[JsonObject]:
        """The event definitions declared in the search type's configuration."""
        events = self.config.get("events", [])
        if not isinstance(events, list):
            return []
        return [cast(JsonObject, item) for item in events if isinstance(item, dict)]

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot including config and events."""
        payload = super().to_dict()
        payload["config"] = self.config
        payload["events"] = self.events
        return payload


class IconRecord(GenericAdminRecord):
    """Curated record for one icon's metadata."""

    _record_label = "Icon"
    _id_candidates = ("id", "name")
    _name_candidates = ("name", "object_type_name", "objectTypeName")
    _label_candidates = ("label", "name")


class IconDecorationRecord(GenericAdminRecord):
    """Curated record for one object type's icon decoration metadata."""

    _record_label = "IconDecoration"
    _id_candidates = ("object_type_name", "objectTypeName", "id")
    _name_candidates = ("object_type_name", "objectTypeName", "name")
    _label_candidates = ("label", "name", "object_type_name", "objectTypeName")


class DataStoreRecord(GenericAdminRecord):
    """Curated record for one configured data store."""

    _record_label = "DataStore"
    _id_candidates = ("id", "data_store_id", "dataStoreId", "name")
    _name_candidates = ("name", "data_store_name", "dataStoreName")
    _label_candidates = ("label", "name", "data_store_name", "dataStoreName")


class TransactionTypeRecord(GenericAdminRecord):
    """Curated record for one configured transaction type."""

    _record_label = "TransactionType"
    _id_candidates = ("id", "transaction_type_id", "transactionTypeId", "name")
    _name_candidates = ("name", "transaction_type_name", "transactionTypeName")
    _label_candidates = ("label", "name", "transaction_type_name", "transactionTypeName")


class ScenarioTagRecord(GenericAdminRecord):
    """Curated record for one scenario tag."""

    _record_label = "ScenarioTag"
    _id_candidates = ("scenario_tag_id", "scenarioTagId", "id")
    _name_candidates = ("scenario_tag_name", "scenarioTagName", "name")
    _label_candidates = ("label", "scenario_tag_name", "scenarioTagName", "name")


class TriageDefinitionRecord(GenericAdminRecord):
    """Curated record for one alert triage definition."""

    _record_label = "TriageDefinition"
    _id_candidates = ("triage_definition_id", "triageDefinitionId", "id")
    _name_candidates = ("triage_definition_name", "triageDefinitionName", "name")
    _label_candidates = ("label", "triage_definition_name", "triageDefinitionName", "name")


class RoutingRuleRecord(GenericAdminRecord):
    """Curated record for one alert routing rule."""

    _record_label = "RoutingRule"
    _id_candidates = ("routing_rule_id", "routingRuleId", "id")
    _name_candidates = ("routing_rule_name", "routingRuleName", "name")
    _label_candidates = ("label", "routing_rule_name", "routingRuleName", "name")


class EnrichmentFieldRecord(GenericAdminRecord):
    """Curated record for one alert enrichment field."""

    _record_label = "EnrichmentField"
    _id_candidates = ("enrichment_field_id", "enrichmentFieldId", "id")
    _name_candidates = ("enrichment_field_name", "enrichmentFieldName", "name")
    _label_candidates = ("label", "enrichment_field_name", "enrichmentFieldName", "name")

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Timeline / map event items (SVI "date items" and "location items").

These live in the SAND search-type config (`config.events[]`), NOT in the
datahub storedObject. Each event extracts a what/when/where datapoint per
record for the Time Line, Time Bar, and Map visualizations. The `kind`
(time / location / time_location) is *derived* from which sources are set —
exactly how `sasvi.admin` and the SAND server classify them, so there is one
canonical array, not separate time/location arrays.

Field references follow the SAND conventions from the OpenAPI examples:
  - timestamps are tokenized text: `{field_name}`
  - latitude / longitude / geoJson are bare field specifiers: `field_name`
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, model_validator

EventKind = Literal["time", "location", "time_location"]


class EventItemSpec(BaseModel):
    """One timeline/map event extracted from an entity's records."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str | None = None
    """Server-assigned event id (present on read; omit on create)."""
    root: str = "/"
    """Path context; '/' = top-level fields. A child/array path (e.g.
    'addresses') yields at most one event per array entry."""
    category: str | None = None
    """Short, unique-per-entity event category (groups events in the UI)."""
    label: str | None = None
    description: str | None = None

    # Time sources (set point OR an interval start/end).
    point_timestamp: str | None = None
    interval_start_timestamp: str | None = None
    interval_end_timestamp: str | None = None

    # Location sources (set lat+lon OR geo_json).
    latitude: str | None = None
    longitude: str | None = None
    geo_json: str | None = None

    required_fields: tuple[str, ...] = ()
    """Event is only extracted when all of these fields have values."""

    @property
    def has_time(self) -> bool:
        return bool(
            self.point_timestamp or self.interval_start_timestamp or self.interval_end_timestamp
        )

    @property
    def has_location(self) -> bool:
        return bool(self.geo_json or (self.latitude and self.longitude))

    @property
    def kind(self) -> EventKind:
        if self.has_time and self.has_location:
            return "time_location"
        return "location" if self.has_location else "time"

    @model_validator(mode="after")
    def _carries_something(self) -> EventItemSpec:
        if not (self.has_time or self.has_location):
            raise ValueError(
                "An event item needs a time source (point/interval timestamp) "
                "and/or a location source (latitude+longitude or geo_json)."
            )
        if self.has_location and not self.geo_json and not (self.latitude and self.longitude):
            raise ValueError("A location item needs both latitude and longitude (or geo_json).")
        return self


# camelCase wire keys for the `fields` block, in the order the OpenAPI uses.
_WIRE_FIELD_KEYS: tuple[tuple[str, str], ...] = (
    ("category", "category"),
    ("label", "label"),
    ("description", "description"),
    ("point_timestamp", "pointTimestamp"),
    ("interval_start_timestamp", "intervalStartTimestamp"),
    ("interval_end_timestamp", "intervalEndTimestamp"),
    ("longitude", "longitude"),
    ("latitude", "latitude"),
    ("geo_json", "geoJson"),
)


def event_to_wire(spec: EventItemSpec) -> dict[str, Any]:
    """Render an EventItemSpec as a SAND `config.events[]` entry."""
    fields: dict[str, Any] = {}
    for attr, wire_key in _WIRE_FIELD_KEYS:
        value = getattr(spec, attr)
        if value:
            fields[wire_key] = value
    entry: dict[str, Any] = {"fields": fields}
    if spec.id:
        entry["id"] = spec.id
    if spec.root and spec.root != "/":
        entry["root"] = spec.root
    if spec.required_fields:
        entry["requiredFields"] = list(spec.required_fields)
    return entry


def event_from_wire(entry: dict[str, Any]) -> EventItemSpec | None:
    """Parse one SAND `config.events[]` entry; None if it carries no event."""
    fields = entry.get("fields")
    if not isinstance(fields, dict):
        fields = {}

    def pick(*keys: str) -> str | None:
        for key in keys:
            value = fields.get(key)
            if value:
                return str(value)
        return None

    raw_required = entry.get("requiredFields") or entry.get("required_fields") or []
    required = tuple(str(x) for x in raw_required if isinstance(x, str))

    try:
        return EventItemSpec(
            id=entry.get("id"),
            root=str(entry.get("root") or "/"),
            category=pick("category"),
            label=pick("label"),
            description=pick("description"),
            point_timestamp=pick("pointTimestamp", "point_timestamp"),
            interval_start_timestamp=pick("intervalStartTimestamp", "interval_start_timestamp"),
            interval_end_timestamp=pick("intervalEndTimestamp", "interval_end_timestamp"),
            latitude=pick("latitude"),
            longitude=pick("longitude"),
            geo_json=pick("geoJson", "geo_json"),
            required_fields=required,
        )
    except ValueError:
        # Entry carried neither a time nor a location source — not an event item.
        return None


__all__ = ["EventItemSpec", "EventKind", "event_from_wire", "event_to_wire"]

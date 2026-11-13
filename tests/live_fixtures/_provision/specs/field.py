# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Field-level spec.

The canonical (in-memory + YAML) representation of one data field on an entity,
child entity, or relationship. The Pydantic field names match what a user
would write in a YAML manifest. `payloads.py` maps these to the SVI wire
schema (`constrainingListName`, `indexedForSearch`, …).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RevealPrincipal(BaseModel):
    """A user or group authorized to reveal a masked field's value.

    Wire shape is `userGroupChooserSelection`: ``{"id": <name>, "type": ...}``.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str
    """The user or group account name."""
    type: Literal["user", "group"] = "group"


FieldKind = Literal[
    "string",
    "text",
    "enum",
    "ref",
    "user_ref",
    "boolean",
    "date",
    "datetime",
    "integer",
    "number",
    "object_json",
    "list_json",
]


class FieldSpec(BaseModel):
    """One data field on an entity, child entity, or relationship."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    kind: FieldKind
    required: bool
    label: str | None = None
    """Display label. Defaults to a titleized form of `name`."""
    description: str | None = None
    """Free-text help shown beside the field. Wire as `localizedDescriptions`."""
    indexed_for_search: bool = True
    reference_list_name: str | None = None
    """Wire as `constrainingListName`. Only meaningful for kind=enum."""
    user_selection_strategy: str | None = None
    """e.g. "USERS", "USERS_AND_GROUPS". Only meaningful for kind=user_ref."""
    allow_multiple_selections: bool | None = None
    unique: bool = False
    """Enforce a UNIQUE constraint on the column.
    NOTE: not honored by current VI servers for business fields — only the
    primary key is unique. Kept for forward/manifest compat."""
    precision: int | None = None
    """Total significant digits. Only meaningful for kind=integer/number."""
    scale: int | None = None
    """Decimal places. Only meaningful for kind=number."""
    masked: bool = False
    """Hide the value from users who lack the reveal grant. Requires a non-empty
    `authorized_to_reveal_masked` (the server rejects a masked field otherwise).
    Cannot be combined with a primary-key / system-reserved / join field."""
    authorized_to_reveal_masked: tuple[RevealPrincipal, ...] = ()
    """Users/groups allowed to reveal this field when `masked` is True."""
    facet: bool = False
    """Expose the field as a faceted (drill-down) search filter.
    NOTE: not honored as a stored-field property by current VI servers —
    faceting is applied at query time. Kept for forward/manifest compat."""
    vi_name: str | None = None
    """Underlying storage/column name. Defaults to `name`."""

    @model_validator(mode="after")
    def _masking_needs_reveal_list(self) -> FieldSpec:
        if self.masked and not self.authorized_to_reveal_masked:
            raise ValueError(
                "A masked field needs at least one entry in "
                "`authorized_to_reveal_masked` (users/groups allowed to reveal "
                "it); the server rejects a masked field with an empty list."
            )
        return self

    @property
    def resolved_label(self) -> str:
        return self.label or _titleize(self.name)

    @property
    def storage_name(self) -> str:
        return self.vi_name or self.name


def _titleize(name: str) -> str:
    return " ".join(part.upper() if part == "id" else part.capitalize() for part in name.split("_"))


def make_field(
    name: str,
    kind: FieldKind,
    required: bool,
    *,
    indexed: bool = True,
    label: str | None = None,
    description: str | None = None,
    reference_list_name: str | None = None,
    user_selection_strategy: str | None = None,
    allow_multiple_selections: bool | None = None,
    unique: bool = False,
    precision: int | None = None,
    scale: int | None = None,
    masked: bool = False,
    authorized_to_reveal_masked: tuple[RevealPrincipal, ...] = (),
    facet: bool = False,
    vi_name: str | None = None,
) -> FieldSpec:
    """Ergonomic field constructor; mirrors veritas's `make_field` signature."""
    return FieldSpec(
        name=name,
        kind=kind,
        required=required,
        label=label,
        description=description,
        indexed_for_search=indexed,
        reference_list_name=reference_list_name,
        user_selection_strategy=user_selection_strategy,
        allow_multiple_selections=allow_multiple_selections,
        unique=unique,
        precision=precision,
        scale=scale,
        masked=masked,
        authorized_to_reveal_masked=authorized_to_reveal_masked,
        facet=facet,
        vi_name=vi_name,
    )


__all__ = ["FieldKind", "FieldSpec", "RevealPrincipal", "make_field"]


# silence "Field imported but unused" if linters insist on it
_ = Field

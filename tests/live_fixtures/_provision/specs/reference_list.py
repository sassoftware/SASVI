# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Reference-list specs.

These map 1:1 to svi-sdk's reference_lists service; we lift the dataclass into
a Pydantic model so it can live in the same manifest as the rest.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ReferenceListItem(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    code: str
    label: str
    description: str | None = None


class ReferenceListSpec(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    label: str
    description: str = ""
    items: tuple[ReferenceListItem, ...] = ()
    alphabetical_sort: bool = False
    max_code_length: int = 64
    archived: bool = False
    solution: str | None = None
    """VI solution this list belongs to. None = the tenant default solution;
    on an existing object it means "keep its current solution"."""


__all__ = ["ReferenceListItem", "ReferenceListSpec"]

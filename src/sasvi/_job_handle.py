# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The async-job handle, below ``sasvi.documents`` and ``sasvi.admin``."""
# ``JobHandle`` lived in ``sasvi.documents._bulk``. ``sasvi.admin._indexing`` subclasses it,
# so importing ``sasvi.admin`` ran ``sasvi/documents/__init__.py`` and with it every documents
# module. The class needs only ``sasvi.handles``, so it sits here and ``sasvi.documents``
# re-exports it.

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from .handles import RawBackedHandle, raw_get, raw_str

if TYPE_CHECKING:
    from ._generated.datahub.models.job import Job

__all__ = ["JobHandle"]


class JobHandle(RawBackedHandle):
    """Handle for a submitted async job.

    The datahub spec marks the submission endpoint at ``/admin/asyncJobs`` as
    create-only; status polling is documented as living on the SAS Visual
    Investigator service rather than the data hub itself. This wrapper exposes
    the fields the server returns on submission but does not yet provide a
    ``refresh()``. That is a follow-up once the job-monitor service is wrapped.
    """

    def __init__(self, raw: Job | Mapping[str, Any]) -> None:
        """Wrap the ``Job`` payload returned on async-job submission.

        Args:
            raw: The generated ``Job`` model or a mapping with the same fields.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a readable representation with id, status, and name."""
        return f"JobHandle(id={self.id!r}, status={self.status!r}, name={self.name!r})"

    @property
    def id(self) -> str | None:
        """Server-assigned identifier of the async job."""
        return raw_str(self.raw, "id")

    @property
    def name(self) -> str | None:
        """Human-readable name given to the job."""
        return raw_str(self.raw, "name")

    @property
    def description(self) -> str | None:
        """Free-text description of the job."""
        return raw_str(self.raw, "description")

    @property
    def status(self) -> str | None:
        """Current lifecycle status of the job as reported at submission."""
        return raw_str(self.raw, "status")

    @property
    def message(self) -> str | None:
        """Status or error message returned with the job."""
        return raw_str(self.raw, "message")

    @property
    def started_by(self) -> str | None:
        """User who submitted the job."""
        return raw_str(self.raw, "started_by", "startedBy")

    @property
    def started_at(self) -> object | None:
        """Timestamp when the job started."""
        return raw_get(self.raw, "started_at", "startedAt")

    @property
    def ended_at(self) -> object | None:
        """Timestamp when the job ended, when reported."""
        return raw_get(self.raw, "ended_at", "endedAt")

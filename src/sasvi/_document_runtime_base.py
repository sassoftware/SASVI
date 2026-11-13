# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Shared module-level helpers for the split document runtime.

Holds what both :class:`DocumentRuntime` (its attachment operations, in
``_document_runtime_attachments``) and :class:`ChildDocumentRuntime` (in
``_document_runtime_children``) rely on: the attachment-id type alias. Neither
runtime imports the other through this one, so keeping it here leaves the two
free of an import cycle.
"""

from __future__ import annotations

import logging
from typing import TypeAlias
from uuid import UUID

logger = logging.getLogger(__name__)

AttachmentId: TypeAlias = str | UUID

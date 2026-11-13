# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""What `sasvi.types.<service>` promises a type checker, asserted in the gate.

Each service module re-exports its generated wire types and its generated
models. `datahub` defines `File` twice: the upload payload in `types` and the
attachment metadata in `models`. The module keeps `File` for the payload and
exports the model as `FileModel`, and a type checker has to see the same thing
the runtime does. Nothing here runs: mypy checks it.
"""

from __future__ import annotations

from typing import assert_type

from sasvi._generated.alerts.models.queue_rep import QueueRep as GeneratedQueueRep
from sasvi._generated.datahub.models.file import File as GeneratedFileModel
from sasvi._generated.datahub.types import File as GeneratedUploadFile
from sasvi._generated.datahub.types import Unset
from sasvi.types.alerts import QueueRep
from sasvi.types.datahub import UNSET, File, FileModel


def check_datahub_file_names() -> None:
    """`File` is the upload payload and `FileModel` is the metadata model."""
    assert_type(File, type[GeneratedUploadFile])
    assert_type(FileModel, type[GeneratedFileModel])
    assert_type(UNSET, Unset)


def check_a_forwarded_model_keeps_its_type() -> None:
    """A model named through `sasvi.types` is the generated class, not `Any`."""
    assert_type(QueueRep, type[GeneratedQueueRep])

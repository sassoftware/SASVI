# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
# Generated ``datahub`` wire types and models; a model is imported on first use.
#
# The generated model ``File`` (attachment metadata) shares its name with the
# upload payload ``File``. Here ``File`` is the upload payload and the model is
# ``FileModel``.
# (A comment, not a docstring: the API reference folds this module into the
# `sasvi.types` page, whose docstring already says this.)

from __future__ import annotations

from typing import TYPE_CHECKING

from .._generated.datahub import models as _models
from .._generated.datahub import types as _types
from .._generated.datahub.types import *  # noqa: F403
from ._forward import _forward

if TYPE_CHECKING:
    # The models' `File` must not replace the wire type's: ignore the star import's
    # clash, name the model `FileModel` and bind `File` to the wire type again, so
    # a type checker sees what `_forward` does at runtime.
    from .._generated.datahub.models import *  # type: ignore[assignment]  # noqa: F403
    from .._generated.datahub.models import File as FileModel  # noqa: F401
    from .._generated.datahub.types import File  # noqa: F401, F811

__all__, __getattr__, __dir__ = _forward(globals(), "datahub", _models, _types.__all__)

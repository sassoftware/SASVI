# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
# Generated ``alerts`` wire types and models; a model is imported on first use.
# (A comment, not a docstring: the API reference folds this module into the
# `sasvi.types` page, whose docstring already says this.)

from __future__ import annotations

from typing import TYPE_CHECKING

from .._generated.alerts import models as _models
from .._generated.alerts import types as _types
from .._generated.alerts.types import *  # noqa: F403
from ._forward import _forward

if TYPE_CHECKING:
    from .._generated.alerts.models import *  # noqa: F403

__all__, __getattr__, __dir__ = _forward(globals(), "alerts", _models, _types.__all__)

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The builders handwritten services use to turn a response into a typed error.

Handwritten code imports from here. ``tests/test_errors_build_imports.py`` fails
when a handwritten module imports an underscore name from ``sasvi.errors``.
"""
# Three underscore-private helpers in ``sasvi.errors`` had 24 importers across packages, so a
# private name was the internal API and nothing said which private names were safe to depend on.
# This module is that statement. It defines nothing. The implementations stay in ``sasvi.errors``,
# where the generated ``sasvi.api`` facades import ``_translate_generated_error`` by its original
# name.

from __future__ import annotations

from .errors import _error_family as error_family
from .errors import _http_status_error as http_status_error
from .errors import _malformed_success_error as malformed_success_error
from .errors import _translate_generated_error as translate_generated_error

__all__ = [
    "error_family",
    "http_status_error",
    "malformed_success_error",
    "translate_generated_error",
]

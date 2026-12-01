# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Skip marks for tests that need git, which a container or an sdist may lack."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parent.parent
HAS_GIT = shutil.which("git") is not None
IS_CHECKOUT = HAS_GIT and (_ROOT / ".git").exists()

#: The test runs git in a repository of its own.
needs_git = pytest.mark.skipif(not HAS_GIT, reason="git is not installed")
#: The test lists the files git tracks here.
needs_checkout = pytest.mark.skipif(not IS_CHECKOUT, reason="not a git checkout")

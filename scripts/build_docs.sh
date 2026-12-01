#!/usr/bin/env bash
# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
# Regenerate the auto-generated API reference and build the Docusaurus site.
#
# Prereqs:
#   uv sync --frozen
#   (cd website && npm ci)

set -euo pipefail

cd "$(dirname "$0")/.."

# The interpreter `uv sync` made, so the script works without activating it.
# Checked before anything is deleted.
python="${PYTHON:-.venv/bin/python}"
if ! "$python" -c "import pydoc_markdown" 2>/dev/null; then
  echo "$python cannot import pydoc_markdown; run 'uv sync --frozen' first." >&2
  exit 1
fi

echo "==> Regenerating website/docs/api/generated/ from src/sasvi/ docstrings"
rm -rf website/docs/api/generated
# Through the wrapper, which fixes pydoc-markdown's code-span escaping.
"$python" -m tools.render_api_reference

# pydoc-markdown writes one page per module, named after the module that defines
# each symbol. Most of those modules are private (sasvi.documents._managers), so
# publishing them would advertise import paths callers must not use. Fold each
# package's module pages into one index.md, which is also what turns __init__.md
# into the index.md that Docusaurus's directory routing serves.
"$python" -m tools.merge_api_reference website/docs/api/generated

echo "==> Building Docusaurus site"
cd website
npm run build

echo "==> Done. Output at website/build/"

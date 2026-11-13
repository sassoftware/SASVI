# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Vendored copy of the svi_admin_mcp provisioning core.

Specs + admin wire layer + planner/executor/discovery, TEST-ONLY: this package
never ships in the published ``sasvi`` distribution because it drives internal
SVI endpoints (via ``client.custom``) that are not public API.

Source: svi-mcp repo, ``packages/svi-admin-mcp/src/svi_admin_mcp/``,
commit ``VENDOR_COMMIT``.

Sync procedure (do NOT hand-edit vendored modules; harness-side fixes belong
in ``tests/live_fixtures/*.py``, e.g. ``scoping.normalize_observed``):

1. ``cp`` the module list (planner/executor/manifest_io/discovery, specs/*,
   admin/{constants,payloads,_wire,entities,relationships,reference_lists,
   permissions,events,solutions}) from the source tree.
2. ``grep -rl 'svi_admin_mcp' . | xargs sed -i '' \
   's/svi_admin_mcp/tests.live_fixtures._provision/g'``
3. ``.venv/bin/python -m ruff format tests/live_fixtures/_provision``
4. Update ``VENDOR_COMMIT`` below.
"""

VENDOR_SOURCE = "svi-mcp/packages/svi-admin-mcp/src/svi_admin_mcp"
VENDOR_COMMIT = "0f9ce5a085f3bd8c4c7deba066214a602e27786f"

# Local patches to re-apply after any vendor sync (each marked with a
# "VENDOR-PATCH(svi-sdk)" comment at the change site; upstream candidates):
# - admin/entities.py replace_entity: carry `version` from the fetched payload
#   into the PUT body (newer VI builds 428/DH1220 without it).
# - admin/payloads.py relationship_payload: self-referencing relationships
#   disambiguate the to-side bridge FK (name `<pk>_to`, distinct label) and
#   point the ^RELATION^ join condition at it — the server otherwise rejects
#   the duplicate column (DH9000) / duplicate label (DH3706). Also required
#   for `symmetric`, which the server only allows when from == to (DH4140).
# - admin/permissions.py replace_for_entity: DELETE the existing rule set
#   before POSTing the replacement (newer VI builds treat the access POST as
#   create-only and 400 with `rules.already.exist`).
# - admin/payloads.py + admin/entities.py + executor.py: child entity creates
#   embed the parent linkage — the parent-FK column plus a DIRECT_CHILD
#   relationship inside `relationshipsTo`. The storedObjects POST silently
#   ignores a bare `parentName` (the child reads back top-level, no
#   DIRECT_CHILD relationship registers, and every data-plane child create
#   500s DH9000), and POST /admin/relationships refuses DIRECT_CHILD
#   (DH6123). Child updates go through `replace_child_entity`, which
#   preserves the linkage instead of silently detaching the child.
# - specs/entity.py + admin/payloads.py + admin/_wire.py: `file_categories`
#   on both entity specs, sent as `fileCategories: [{name, displayName,
#   required, allowMultiple}]` and read back from it. The server rejects a
#   category without `displayName` (DH5203).
VENDOR_PATCHES = (
    "admin/entities.py: replace_entity carries `version` on PUT",
    "admin/payloads.py: relationship_payload disambiguates self-relationship bridge FK",
    "admin/permissions.py: replace_for_entity clears rules before POST",
    "admin/payloads.py+entities.py+executor.py: child create embeds parent FK "
    "+ DIRECT_CHILD relationshipsTo; child update preserves the linkage",
    "specs/entity.py+admin/payloads.py+admin/_wire.py: file_categories "
    "(image categories) written and read back as fileCategories",
)

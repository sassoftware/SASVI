# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations


def test_capability_shims_preserve_selected_import_contracts() -> None:
    from sasvi._document_runtime import ChildDocumentRuntime, DocumentRuntime, DocumentRuntimeError
    from sasvi.admin.service import ConfigDomain, EntityTypesService
    from sasvi.alerts._inputs import ObjectRef
    from sasvi.alerts._services import AlertsService, _build_alert_filter_clauses
    from sasvi.documents.insights import SheetHandle, _SheetHandle
    from sasvi.documents.service import DocumentCollection, WorkspaceHandle
    from sasvi.search import Search, SearchVisualization
    from sasvi.search._responses import _normalize_path_collection
    from sasvi.types import files, folders, transport

    assert DocumentRuntime.__name__ == "DocumentRuntime"
    assert ChildDocumentRuntime.__name__ == "ChildDocumentRuntime"
    assert DocumentRuntimeError.__name__ == "DocumentOperationError"
    assert ConfigDomain.__name__ == "ConfigDomain"
    assert EntityTypesService.__name__ == "EntityTypesService"
    assert AlertsService.__name__ == "AlertsService"
    assert ObjectRef.__name__ == "ObjectRef"
    assert callable(_build_alert_filter_clauses)
    assert DocumentCollection.__name__ == "DocumentCollection"
    assert WorkspaceHandle.__name__ == "WorkspaceHandle"
    assert SheetHandle.__name__ == "SheetHandle"
    assert _SheetHandle is SheetHandle
    assert Search.__name__ == "Search"
    assert SearchVisualization.__name__ == "SearchVisualization"
    assert callable(_normalize_path_collection)
    assert files.__name__ == "sasvi.types.files"
    assert folders.__name__ == "sasvi.types.folders"
    assert transport.__name__ == "sasvi.types.transport"


def test_every_documented_types_submodule_is_an_attribute_after_import() -> None:
    """``sasvi.types.files`` was reachable only after another import loaded it."""
    import json
    import subprocess
    import sys

    script = (
        "import json, sasvi.types as t\n"
        "names = ['alerts', 'datahub', 'files', 'folders', 'sand', 'transport', 'workflows']\n"
        "print(json.dumps({n: hasattr(t, n) and n in t.__all__ for n in names}))\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, timeout=120, check=False
    )
    assert result.returncode == 0, result.stderr[-2000:]
    assert json.loads(result.stdout) == dict.fromkeys(
        ["alerts", "datahub", "files", "folders", "sand", "transport", "workflows"], True
    )

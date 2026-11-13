# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Public API for the sasvi SDK: client, auth providers, config, and errors.

Import :class:`SVIClient` to talk to a SAS Visual Investigator tenant, pair it
with a token provider from :mod:`sasvi.auth`, and tune transport behavior through
:class:`sasvi.config.SVIConfig`. Typed failures live in :mod:`sasvi.errors`.
"""

from __future__ import annotations

import importlib
import logging
from typing import TYPE_CHECKING, Any

from ._version import __version__

if TYPE_CHECKING:
    from . import errors
    from ._client import (
        SVIClient,
    )
    from ._compatibility import (
        CompatibilityInfo,
        ServiceApi,
        ViyaCadence,
        compatibility,
        generator_version,
    )
    from ._logging import (
        configure_logging,
    )
    from .admin import (
        AlertsConfigurationPackage,
        ConfigDomain,
        ConfigurationBundle,
        ConfigurationImportResult,
        IndexingJob,
        IndexingRequest,
        SandConfigurationPackage,
        TransportArchive,
        TransportImportResult,
    )
    from .alerts import (
        Alert,
        AlertDispositionResult,
        AlertHistoryAction,
        AlertingEvent,
        AlertScenarioDispositionInput,
        AlertScorecard,
        AlertVersionSummary,
        ContributingObjectInput,
        ObjectRef,
        ScenarioFiredEvent,
        ScenarioFiredEventDetail,
        ScenarioFiredEventInput,
    )
    from .auth import (
        AuthorizationCodeTokenProvider,
        ClientCredentialsTokenProvider,
        StaticTokenProvider,
        UsernamePasswordTokenProvider,
    )
    from .config import (
        HTTPLogPolicy,
        RetryPolicy,
        SVIConfig,
    )
    from .custom import (
        CustomEndpointClient,
    )
    from .documents import (
        ChildDocument,
        ChildImageCreateInput,
        Document,
        InsightCellHandle,
        InsightHandle,
        RelationshipCreateInput,
        WorkspaceHandle,
        WorkspaceNode,
        WorkspaceRelationship,
    )
    from .entities import (
        BaseVIEntity,
    )
    from .reference_lists import (
        ReferenceListItemInput,
        ReferenceListRecord,
        ReferenceListValidationIssue,
        ReferenceListValidationResult,
    )
    from .values import (
        GroupRef,
        UserRef,
    )
    from .workflows import (
        WorkflowDefinitionUpdate,
        WorkflowDocumentRef,
        WorkflowListFilter,
        WorkflowTask,
        WorkflowVariableDefinition,
    )

logging.getLogger(__name__).addHandler(logging.NullHandler())

# This module imported the client, every domain and the admin layer, so
# `import sasvi`, `sasvi --help` and shell completion each paid for about 350
# modules before doing anything. A public name is now imported from the module
# below the first time it is read (PEP 562). `__all__` stays a literal list so
# tools that read it statically still see every name.
_LAZY: dict[str, str] = {
    "Alert": "sasvi.alerts",
    "AlertDispositionResult": "sasvi.alerts",
    "AlertHistoryAction": "sasvi.alerts",
    "AlertScenarioDispositionInput": "sasvi.alerts",
    "AlertScorecard": "sasvi.alerts",
    "AlertVersionSummary": "sasvi.alerts",
    "AlertingEvent": "sasvi.alerts",
    "AlertsConfigurationPackage": "sasvi.admin",
    "AuthorizationCodeTokenProvider": "sasvi.auth",
    "BaseVIEntity": "sasvi.entities",
    "ChildDocument": "sasvi.documents",
    "ChildImageCreateInput": "sasvi.documents",
    "ClientCredentialsTokenProvider": "sasvi.auth",
    "CompatibilityInfo": "sasvi._compatibility",
    "ConfigDomain": "sasvi.admin",
    "ConfigurationBundle": "sasvi.admin",
    "ConfigurationImportResult": "sasvi.admin",
    "ContributingObjectInput": "sasvi.alerts",
    "CustomEndpointClient": "sasvi.custom",
    "Document": "sasvi.documents",
    "GroupRef": "sasvi.values",
    "HTTPLogPolicy": "sasvi.config",
    "IndexingJob": "sasvi.admin",
    "IndexingRequest": "sasvi.admin",
    "InsightCellHandle": "sasvi.documents",
    "InsightHandle": "sasvi.documents",
    "ObjectRef": "sasvi.alerts",
    "ReferenceListItemInput": "sasvi.reference_lists",
    "ReferenceListRecord": "sasvi.reference_lists",
    "ReferenceListValidationIssue": "sasvi.reference_lists",
    "ReferenceListValidationResult": "sasvi.reference_lists",
    "RelationshipCreateInput": "sasvi.documents",
    "RetryPolicy": "sasvi.config",
    "SVIClient": "sasvi._client",
    "SVIConfig": "sasvi.config",
    "SandConfigurationPackage": "sasvi.admin",
    "ScenarioFiredEvent": "sasvi.alerts",
    "ScenarioFiredEventDetail": "sasvi.alerts",
    "ScenarioFiredEventInput": "sasvi.alerts",
    "ServiceApi": "sasvi._compatibility",
    "StaticTokenProvider": "sasvi.auth",
    "TransportArchive": "sasvi.admin",
    "TransportImportResult": "sasvi.admin",
    "UserRef": "sasvi.values",
    "UsernamePasswordTokenProvider": "sasvi.auth",
    "ViyaCadence": "sasvi._compatibility",
    "WorkflowDefinitionUpdate": "sasvi.workflows",
    "WorkflowDocumentRef": "sasvi.workflows",
    "WorkflowListFilter": "sasvi.workflows",
    "WorkflowTask": "sasvi.workflows",
    "WorkflowVariableDefinition": "sasvi.workflows",
    "WorkspaceHandle": "sasvi.documents",
    "WorkspaceNode": "sasvi.documents",
    "WorkspaceRelationship": "sasvi.documents",
    "compatibility": "sasvi._compatibility",
    "configure_logging": "sasvi._logging",
    "errors": "sasvi.errors",
    "generator_version": "sasvi._compatibility",
}

# `import sasvi; sasvi.auth.StaticTokenProvider(...)` worked while this module
# imported everything, so the public submodules still resolve as attributes.
_SUBMODULES = frozenset({
    "admin",
    "alerts",
    "api",
    "auth",
    "config",
    "custom",
    "documents",
    "entities",
    "handles",
    "insights",
    "profiles",
    "redaction",
    "reference_lists",
    "search",
    "settings",
    "types",
    "values",
    "workflows",
})

__all__ = [
    "Alert",
    "AlertDispositionResult",
    "AlertHistoryAction",
    "AlertScorecard",
    "AlertVersionSummary",
    "AlertScenarioDispositionInput",
    "AlertingEvent",
    "AuthorizationCodeTokenProvider",
    "BaseVIEntity",
    "ClientCredentialsTokenProvider",
    "CompatibilityInfo",
    "ContributingObjectInput",
    "ChildDocument",
    "ChildImageCreateInput",
    "AlertsConfigurationPackage",
    "ConfigDomain",
    "ConfigurationBundle",
    "ConfigurationImportResult",
    "CustomEndpointClient",
    "Document",
    "GroupRef",
    "HTTPLogPolicy",
    "InsightCellHandle",
    "IndexingJob",
    "IndexingRequest",
    "InsightHandle",
    "ObjectRef",
    "RelationshipCreateInput",
    "RetryPolicy",
    "ReferenceListRecord",
    "ReferenceListItemInput",
    "ReferenceListValidationIssue",
    "ReferenceListValidationResult",
    "ScenarioFiredEvent",
    "ScenarioFiredEventDetail",
    "ScenarioFiredEventInput",
    "SandConfigurationPackage",
    "ServiceApi",
    "TransportArchive",
    "TransportImportResult",
    "SVIClient",
    "SVIConfig",
    "StaticTokenProvider",
    "UserRef",
    "UsernamePasswordTokenProvider",
    "ViyaCadence",
    "WorkflowDefinitionUpdate",
    "WorkflowDocumentRef",
    "WorkflowListFilter",
    "WorkflowTask",
    "WorkflowVariableDefinition",
    "WorkspaceHandle",
    "WorkspaceNode",
    "WorkspaceRelationship",
    "__version__",
    "compatibility",
    "generator_version",
    "configure_logging",
    "errors",
]


def __getattr__(name: str) -> Any:
    """Import a public name the first time it is read, and keep it.

    Args:
        name: The attribute being read.

    Returns:
        The public object of that name.

    Raises:
        AttributeError: When ``name`` is not a public name of this package.
    """
    if name in _SUBMODULES:
        return importlib.import_module(f"{__name__}.{name}")
    try:
        module_name = _LAZY[name]
    except KeyError:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from None
    module = importlib.import_module(module_name)
    # `errors` is the submodule itself; every other name is an attribute of one.
    value = module if module_name == f"{__name__}.{name}" else getattr(module, name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """List the public names, loaded or not."""
    return sorted({*globals(), *__all__})

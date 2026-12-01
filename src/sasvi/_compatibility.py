# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""What this ``sasvi`` release was built and verified against.

Everything here is known when the package is built: nothing calls a server. The service API
majors come from the generator manifest, and the Viya cadences are recorded per release. See
``website/docs/concepts/compatibility-and-viya-cadence.md`` for the full matrix across releases.
"""

from __future__ import annotations

import datetime
import platform
from dataclasses import dataclass
from typing import Literal

from ._version import __version__


@dataclass(frozen=True, slots=True)
class ServiceApi:
    """One SAS REST service API this release was generated from.

    Attributes:
        service: Short service key, for example ``"alerts"`` or ``"sand"``.
        major: API major version of the OpenAPI spec, for example ``"6"``.
        spec_file: File name of the pinned OpenAPI spec the clients were generated from.
    """

    service: str
    major: str
    spec_file: str


@dataclass(frozen=True, slots=True)
class ViyaCadence:
    """A SAS Viya cadence this release was built or verified against.

    Attributes:
        track: ``"Stable"`` (monthly) or ``"LTS"`` (every six months).
        version: Cadence version in ``yyyy.mm`` form, for example ``"2026.03"``.
        live_verified_on: Date the live test suite passed on a tenant running this
            cadence, or ``None`` when the release was built against it but not
            live-verified.
    """

    track: Literal["Stable", "LTS"]
    version: str
    live_verified_on: datetime.date | None


# Update together with the matrix in website/docs/concepts/compatibility-and-viya-cadence.md and the
# README compatibility table; tests/test_compatibility_docs.py fails when they disagree.
_VIYA_CADENCES: tuple[ViyaCadence, ...] = (
    ViyaCadence("Stable", "2026.10", datetime.date(2026, 11, 30)),
)


@dataclass(frozen=True, slots=True)
class CompatibilityInfo:
    """Compatibility facts for the installed ``sasvi`` release.

    A SAS Viya cadence that is not listed was not verified with this release. That does not
    mean the release fails on it: newer cadences usually keep the same service API majors.

    Attributes:
        sdk_version: The installed ``sasvi`` version.
        running_python: Version of the Python interpreter running this code. It is not a
            requirement of the release.
        services: Service API majors the SDK was generated from, sorted by service key.
        viya_cadences: SAS Viya cadences this release was built or verified against.
    """

    sdk_version: str
    running_python: str
    services: tuple[ServiceApi, ...]
    viya_cadences: tuple[ViyaCadence, ...]

    def to_dict(self) -> dict[str, object]:
        """Return the facts as a JSON-serializable dict.

        Returns:
            A dict with plain strings, lists and ``None``; dates are ISO 8601 strings.
        """
        return {
            "sdk_version": self.sdk_version,
            "running_python": self.running_python,
            "services": [
                {"service": s.service, "major": s.major, "spec_file": s.spec_file}
                for s in self.services
            ],
            "viya_cadences": [
                {
                    "track": c.track,
                    "version": c.version,
                    "live_verified_on": (
                        c.live_verified_on.isoformat() if c.live_verified_on else None
                    ),
                }
                for c in self.viya_cadences
            ],
        }


def compatibility() -> CompatibilityInfo:
    """Report what this ``sasvi`` release was built and verified against.

    Makes no network calls, so it works without a tenant. Include the output (or
    ``sasvi version --json``) in bug reports.

    Returns:
        The SDK version, the running Python version, the service API majors the SDK was
        generated from, and the SAS Viya cadences recorded for this release.
    """
    from ._generated import _manifest

    services = tuple(
        ServiceApi(service=key, major=entry["spec_version"], spec_file=entry["spec_file"])
        for key, entry in sorted(_manifest.SPEC_MANIFEST.items())
    )
    return CompatibilityInfo(
        sdk_version=__version__,
        running_python=platform.python_version(),
        services=services,
        viya_cadences=_VIYA_CADENCES,
    )


def generator_version() -> str:
    """Return the version of the OpenAPI client generator this release was built with.

    Makes no network calls. ``sasvi doctor`` prints it next to the service API majors.

    Returns:
        The generator version recorded in the generated tree, for example ``"0.29.1"``.
    """
    # `sasvi doctor` imported `sasvi._generated._manifest` for this one value.
    from ._generated import _manifest

    return _manifest.GENERATOR_VERSION

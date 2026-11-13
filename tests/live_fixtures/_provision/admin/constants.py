# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Module-level constants for the SVI admin wire format.

These values control the JSON shape sent to the private admin endpoints. They
match veritas's defaults so byte-for-byte parity is preserved in tests; expose
them as constants here so a downstream caller can override them at import-edit
time without touching payload-builder bodies.
"""

from __future__ import annotations

DATA_STORE_NAME = "DEFAULT_STORE"
SOLUTION_NAME = "sas_visual_investigator_default"
SOLUTION_LABEL = "SAS Visual Investigator"
DEFAULT_ACCESS_GROUP = "sviusrs"
DEFAULT_ACCESS_GROUP_LABEL = "Visual Investigator Users"

DEFAULT_TEXT_LENGTH = 255
LONG_TEXT_LENGTH = 4000
JSON_TEXT_LENGTH = 4000
REFERENCE_DATA_LENGTH = 64

APP_NAME_HEADER = {"SAS-Application-Name": "SAS Visual Investigator"}
SAND_HEADERS = {
    "SAS-Application-Name": "SAS Visual Investigator",
    "Accept": "application/vnd.sas.sand.type+json;version=2",
    "Content-Type": "application/vnd.sas.sand.type+json;version=2",
}

__all__ = [
    "APP_NAME_HEADER",
    "DATA_STORE_NAME",
    "DEFAULT_ACCESS_GROUP",
    "DEFAULT_ACCESS_GROUP_LABEL",
    "DEFAULT_TEXT_LENGTH",
    "JSON_TEXT_LENGTH",
    "LONG_TEXT_LENGTH",
    "REFERENCE_DATA_LENGTH",
    "SAND_HEADERS",
    "SOLUTION_LABEL",
    "SOLUTION_NAME",
]

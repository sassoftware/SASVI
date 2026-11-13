# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

DataStoreConnectionType = Literal[
    "db2", "internal_postgres", "MySQL", "oracle", "postgres", "SQL Server", "teradata"
]

DATA_STORE_CONNECTION_TYPE_VALUES: set[DataStoreConnectionType] = {
    "db2",
    "internal_postgres",
    "MySQL",
    "oracle",
    "postgres",
    "SQL Server",
    "teradata",
}


def check_data_store_connection_type(value: str) -> DataStoreConnectionType:
    if value in DATA_STORE_CONNECTION_TYPE_VALUES:
        return value
    return cast(DataStoreConnectionType, unknown_enum("DataStoreConnectionType", value))

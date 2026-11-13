# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

DataStoreType = Literal["RELATIONAL"]

DATA_STORE_TYPE_VALUES: set[DataStoreType] = {
    "RELATIONAL",
}


def check_data_store_type(value: str) -> DataStoreType:
    if value in DATA_STORE_TYPE_VALUES:
        return value
    return cast(DataStoreType, unknown_enum("DataStoreType", value))

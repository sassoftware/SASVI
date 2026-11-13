# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

OPERATION_INDEX = {'export_all': {'callable': 'sync', 'module': 'api.export.export_all'},
 'export_all_async': {'callable': 'asyncio', 'module': 'api.export.export_all'},
 'export_all_detailed': {'callable': 'sync_detailed',
                         'module': 'api.export.export_all'},
 'export_all_detailed_async': {'callable': 'asyncio_detailed',
                               'module': 'api.export.export_all'},
 'import_all_from_zip': {'callable': 'sync',
                         'module': 'api.import_.import_all_from_zip'},
 'import_all_from_zip_async': {'callable': 'asyncio',
                               'module': 'api.import_.import_all_from_zip'},
 'import_all_from_zip_detailed': {'callable': 'sync_detailed',
                                  'module': 'api.import_.import_all_from_zip'},
 'import_all_from_zip_detailed_async': {'callable': 'asyncio_detailed',
                                        'module': 'api.import_.import_all_from_zip'}}

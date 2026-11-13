# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Example on how to use the SVIClient in SAS Studio."""

import os

from sasvi import SVIClient
from sasvi.auth import StaticTokenProvider

SAS.submit("%let bearerToken = %sysget(SAS_CLIENT_TOKEN);")
bearerToken = SAS.symget("bearerToken")
SAS.submit("%let viyaHost = %sysfunc(getoption(SERVICESBASEURL));")
viyaHost = SAS.symget("viyaHost")

# This set the opt-out before reading SERVICESBASEURL, so an https
# deployment still disabled the plaintext guard. Some deployments report the
# in-cluster services address as http://; only then is the opt-out needed.
if viyaHost.startswith("http://"):
    os.environ["SASVI_ALLOW_INSECURE"] = "true"

svi = SVIClient(base_url=viyaHost, auth=StaticTokenProvider(token=bearerToken))

svi.verify_connection()

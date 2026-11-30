# OpenAPI specs: the lock

The SDK's generated clients are built from SAS's published OpenAPI specs. This
repository does not ship those files. It pins each one by its public download
URL and SHA-256, and the generator refuses any file whose bytes differ.

Get the files with:

```bash
.venv/bin/python -m tools.generate_sdk --fetch
```

The command downloads every missing spec into this directory, checks each
against the table below, and keeps nothing that does not match. No SAS account
is needed: developer.sas.com serves the specs publicly. If a proxy blocks the
download, the manual steps are in the API version-update runbook
(`website/docs/Contributing/Api-Version-Updates.md`).

The source of truth is `SERVICE_SPECS` in `tools/generate_sdk/_specs.py`;
`tests/test_manifest.py` fails when this table drifts from it. Never hand-edit
a spec file. Fixes belong in `tools/generate_sdk/` (normalization or the patch
registry).

| Service | File | Version | URL | SHA-256 |
|---|---|---|---|---|
| alerts | `svi-alert-v9-openapi.yml` | 9 | <https://developer.sas.com/api/apis/svi-alert-v9/specifications/openapi.yml> | `937eb5dbfb834ae2150b9f22f00385202a08f7251219be029b2d5ff1d91e675d` |
| datahub | `svi-datahub-v11-openapi.yml` | 11 | <https://developer.sas.com/api/apis/svi-datahub-v11/specifications/openapi.yml> | `aae615a0895026a732b7c6711fc33d27b1d5d94918a6b6b3ae5fda7be2cdc870` |
| files | `files-v9-openapi.yml` | 9 | <https://developer.sas.com/api/apis/files-v9/specifications/openapi.yml> | `b75d3283a161af3b11ca0ded3d4fc9ef2009b43319f7312d854b8d0d4a67ffc9` |
| folders | `folders-v7-openapi.yml` | 7 | <https://developer.sas.com/api/apis/folders-v7/specifications/openapi.yml> | `a60915e2ad7d85532ccdd31a0d53f8518cc884d10926e52306e87d99a828c688` |
| sand | `svi-sand-v11-openapi.yml` | 11 | <https://developer.sas.com/api/apis/svi-sand-v11/specifications/openapi.yml> | `c834045df3ec5b6d5362d4632bc10845d1397706ffc17fdf6799948c02949d38` |
| saslogon | `SASLogon-v1-openapi.yml` | 1 | <https://developer.sas.com/api/apis/SASLogon-v1/specifications/openapi.yml> | `27551f8e48fd72c24fb543834677537c18f33cc2d6b750eb10c4c40c79f069b2` |
| transport | `svi-transport-v1-openapi.yml` | 1 | <https://developer.sas.com/api/apis/svi-transport-v1/specifications/openapi.yml> | `b6594fe970e5304643f19c3ba64db510507b8e1214cb299bcd03cafd223140ac` |
| workflows | `workflows-v4-openapi.yml` | 4 | <https://developer.sas.com/api/apis/workflows-v4/specifications/openapi.yml> | `4d49130ebb28c2b4b11ef1480245029ba54b31c834c11abab78190af93514ffa` |

The alerts, datahub and workflows pins were taken on 2026-11-30, when
developer.sas.com listed Stable 2026.11 as the newest release. The other five were
taken on 2026-11-12 for Stable 2026.10 and had not changed on 2026-11-30.
developer.sas.com serves one copy per
major version and updates it in place, so a pin can stop matching without
anyone here changing anything. `--fetch` then fails, keeps the new download
under `build/spec_refresh/`, and the refresh runbook takes over.

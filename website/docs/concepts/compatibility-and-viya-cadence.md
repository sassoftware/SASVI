# Compatibility and Viya cadence

This page explains how `sasvi` package releases relate to SAS Viya Stable and Long-Term Support
(LTS) cadences.

## What SAS Viya cadence means

SAS Viya ships on two release tracks:

- `Stable yyyy.mm` releases ship monthly
- `LTS yyyy.mm` releases ship every 6 months
- each `LTS yyyy.mm` release is based on the Stable release of the same `yyyy.mm`

Official SAS support and cadence references:

- [SAS Viya Platform support policy](https://support.sas.com/en/technical-support/services-policies/sas-viya-platform.html)
- [General support terms](https://support.sas.com/en/technical-support/services-policies/general-support.html)

## How `sasvi` compatibility is defined

`sasvi` compatibility is keyed by the set of OpenAPI specs this repository pins, not by the
shape of the Python package version.

- the service specs pinned (by URL and SHA-256) in `openapi_definitions/SOURCES.md` are the compatibility baseline
- one Python package release can span multiple Viya monthly cadences if SAS publishes monthly
  OpenAPI files with no effective SDK or user-visible API delta
- the Python package version is an SDK release label today; it is not cadence-shaped and should
  not be read as a Viya `yyyy.mm` identifier

The service API majors each release was generated from are listed in the
[matrix below](#full-compatibility-matrix).

## Find your SAS Viya version

To pick the matching row, you need the cadence your deployment runs, such as `Stable 2026.10`
or `LTS 2025.09`.

- **SAS code.** Run this in SAS Studio or any SAS compute session:

  ```sas
  %put &=SYSVIYAVERSION;
  ```

  The log shows the cadence and version, for example `SYSVIYAVERSION=Stable 2026.10`.
  `SYSVIYARELEASE` holds the release build stamp if SAS Technical Support asks for it.
- **SAS Environment Manager.** The About box of a SAS Viya application shows the cadence
  and version.
- **Your SAS administrator** can read it from the deployment assets the environment was
  deployed or updated with.

The service API versions in the matrix are not something you need to look up: they are fixed
by the SAS Viya version.

### Check what your `sasvi` install was built against

`sasvi.compatibility()` reports the installed release's facts without contacting a server:

```python
import sasvi

info = sasvi.compatibility()
print(info.sdk_version)  # 0.3.0
print([(c.track, c.version) for c in info.viya_cadences])  # [('Stable', '2026.12')]
print([(s.service, s.major) for s in info.services])  # [('alerts', '6'), ...]
```

From the command line, `sasvi version` prints the same facts, and `sasvi --json version` emits them
as JSON. Include that output when you report a bug.

A cadence that isn't listed wasn't verified with this release. That doesn't mean the release fails
on it. Newer cadences usually keep the same service API majors.

## Full compatibility matrix

<table>
  <thead>
    <tr>
      <th rowspan="2">sasvi-version</th>
      <th rowspan="2">Viya Stable</th>
      <th rowspan="2">Viya LTS</th>
      <th colspan="8">REST Endpoint Version</th>
      <th rowspan="2">Notes</th>
    </tr>
    <tr>
      <th>Alerts</th>
      <th>Datahub</th>
      <th>SAND</th>
      <th>Workflows</th>
      <th>Files</th>
      <th>Folders</th>
      <th>SASLogon</th>
      <th>Transport</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td align="center"><code>0.3.0</code></td>
      <td align="center">2026.12</td>
      <td align="center">None yet</td>
      <td align="center">v9</td>
      <td align="center">v12</td>
      <td align="center">v11</td>
      <td align="center">v4</td>
      <td align="center">v9</td>
      <td align="center">v7</td>
      <td align="center">v1</td>
      <td align="center">v1</td>
      <td align="center">Built from the 0.2.2 specs and the Data Hub v12 spec served on 2026-12-21; live-verified on Stable 2026.12 (2026-12-21)</td>
    </tr>
    <tr>
      <td align="center"><code>0.2.2</code></td>
      <td align="center">2026.11</td>
      <td align="center">None yet</td>
      <td align="center">v9</td>
      <td align="center">v11</td>
      <td align="center">v11</td>
      <td align="center">v4</td>
      <td align="center">v9</td>
      <td align="center">v7</td>
      <td align="center">v1</td>
      <td align="center">v1</td>
      <td align="center">Built from the specs served on 2026-11-30 and the Files v9 spec served on 2026-12-17; live-verified on Stable 2026.11 (2026-12-21)</td>
    </tr>
    <tr>
      <td align="center"><code>0.2.1</code></td>
      <td align="center">2026.10</td>
      <td align="center">None yet</td>
      <td align="center">v9</td>
      <td align="center">v11</td>
      <td align="center">v11</td>
      <td align="center">v4</td>
      <td align="center">v9</td>
      <td align="center">v7</td>
      <td align="center">v1</td>
      <td align="center">v1</td>
      <td align="center">Built from the specs served on 2026-11-30; live-verified on Stable 2026.10 (2026-12-02)</td>
    </tr>
    <tr>
      <td align="center"><code>0.2.0</code></td>
      <td align="center">2026.10</td>
      <td align="center">None yet</td>
      <td align="center">v9</td>
      <td align="center">v11</td>
      <td align="center">v11</td>
      <td align="center">v4</td>
      <td align="center">v9</td>
      <td align="center">v7</td>
      <td align="center">v1</td>
      <td align="center">v1</td>
      <td align="center">Built from the specs served on 2026-11-30; live-verified on Stable 2026.10 (2026-11-30)</td>
    </tr>
    <tr>
      <td align="center"><code>0.1.0</code></td>
      <td align="center">2026.10</td>
      <td align="center">None yet</td>
      <td align="center">v9</td>
      <td align="center">v11</td>
      <td align="center">v11</td>
      <td align="center">v4</td>
      <td align="center">v9</td>
      <td align="center">v7</td>
      <td align="center">v1</td>
      <td align="center">v1</td>
      <td align="center">Initial Release; built against and live-verified on Stable 2026.10 (2026-11-12)</td>
    </tr>
  </tbody>
</table>

## How to interpret no-change months

A new Viya monthly cadence does not automatically require a new `sasvi` package release.

If SAS publishes new monthly OpenAPI files and the generated surface or handwritten SDK behavior
does not materially change:

- keep the current `sasvi` package version
- append the new `Stable yyyy.mm` cadence to the existing compatibility row
- append the matching `LTS yyyy.mm` cadence when that month becomes an LTS baseline
- record in the notes that the monthly refresh produced no SDK-relevant delta

This keeps the compatibility matrix aligned with real user impact instead of forcing package
version churn for every monthly cadence.

## Limits and current policy

This page documents compatibility. It does not define package versioning policy.

- unsupported or unverified Viya cadences should never be implied from missing rows
- historical cadence coverage before this matrix was added must not be inferred without evidence
- when older SDK release records become available, extend the matrix with explicit Stable and LTS
  cadence values instead of replacing existing rows

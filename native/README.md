# Native Home Assistant candidate

This candidate renders and schedules inside Home Assistant. It uses the
Liturgical Calendar integration for automatic selection and has no engine URL,
API token, container or external database. The existing integration and server
remain available for rollback.

## Parallel staging

The staging domain is `virtual_carillon_native`. Copy
`custom_components/virtual_carillon_native` from this directory into the HA
configuration's `custom_components` directory. Loading a new custom
integration normally requires an HA restart. Schedule that separately when
appropriate for the running household. The existing `virtual_carillon`
domain is unchanged.

Add **Virtual Carillon Native** in Settings → Devices & services. Choose the
Liturgical Calendar sensor for automatic hymns. Manual playback and category
selection work without it. In the integration options, set the distance and
1–10 tune passes, then configure media players and routines. Scheduling starts
disabled. Use a test speaker and leave the old schedule in control until the
native schedule has been reviewed. Both domains can play independently.

Use the media browser or the `virtual_carillon_native.play`,
`virtual_carillon_native.select_hymn` and `virtual_carillon_native.stop`
actions. Audio is rendered on first use and cached under
`.storage/virtual_carillon_native/audio`. Speakers must reach the HA URL.
The cache is capped at 256 MiB. A single render runs at a time in an executor.

## Candidate HACS package

From the repository root run

```sh
python3 scripts/build-native-release.py /tmp/virtual_carillon.zip
```

The archive contains the canonical `virtual_carillon` integration files at its
root, matching the existing HACS zip layout. It is a release candidate and
replaces the server-backed integration if installed. The release workflow builds the native package for tags beginning with
`v0.2.` and the legacy app for other tags. The native workflow verifies the
manifest version, main branch, isolated HA smoke tests and migration before
publishing. Review the candidate before creating a release tag.

The generated canonical integration migrates version 1 entries to version 2,
retaining existing entry data and normalizing saved schedules. If no schedule
was saved in HA, it starts disabled. A schedule stored only on the old server
must be exported and recreated in HA. Back up HA and export the server's
schedule before installing. Keep the previous HACS release and server running
until playback and schedule migration have been verified. Restore the HA
backup or recreate the legacy entry if rolling back. Disable any server-side
scheduler before enabling the native schedule.

## Capabilities and limits

The bundled catalog contains 99 existing assets, including 69 hymns, and
preserves the engine's 1–10 pass arrangements. Five stereo bell banks are
sampled at 16 kHz. The generated banks occupy roughly 129 MiB before packaging.
The native mixer uses HA's audioop when available and a bounded Python fallback
otherwise. Audio is peak-limited; it can sound different from the server's
mastering and 44.1 kHz output. Listen on the intended speakers before release.

Calendar selection follows the primary celebration returned by HA. It scores
feast, saint, category, season and office tags, and avoids recently selected
hymns where possible. Automatic selection requires a working calendar sensor.
The standalone LitCal client, native OS audio outputs, Bluetooth management,
custom server recordings and server HTTP/CLI endpoints remain in the legacy
development tree. They are not provided by this HA integration.

Schedule claims are persisted in HA storage before playback. A claimed slot
is not retried after a restart, preventing duplicate playback. Failed slots
are recorded in the same store. Schedule options are stored in the config
entry. Calendar outages skip automatic routines and log an error.

## Verification and regeneration

Run the portable tests from the repository root

```sh
python3 -m unittest discover -s native/tests -v
```

With Home Assistant installed in the active Python environment, run the
isolated in-process integration smoke test

```sh
python3 native/tests/ha_smoke.py
```

The smoke test uses a temporary configuration and suppresses HTTP socket
binding. It exercises the real HA loader, config flow and media resolver.

To regenerate the catalog and bell banks from the existing TypeScript engine

```sh
NATIVE_SAMPLE_DIR=/tmp/carillon-native-samples node --import tsx scripts/export-native.ts
python3 scripts/pack-native-bells.py /tmp/carillon-native-samples
```

The raw samples are temporary and need approximately 218 MiB. Review the
catalog, audio and package size after regeneration. Catalog and bank content
are included in the runtime cache fingerprint.

## Local measurements

The isolated macOS ARM64 benchmark using Python 3.14 and HA's audioop rendered
Joannes Postquam Senuit in 0.14 seconds for one pass and 1.46 seconds for ten
passes. Peak process RSS was approximately 58 MiB. Warm cache lookups were
below the displayed millisecond precision. These numbers include a standalone
process and do not establish performance on the HA host.

Run `python3 native/tests/benchmark.py` in the HA Python environment to
measure another host. Review CPU load, memory and speaker playback on the
intended HA hardware before publishing. The tests compare the generated
arrangement lengths and event counts against the TypeScript engine for all
ten pass counts.

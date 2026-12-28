# Development

## Integration

The Home Assistant source is in `native/custom_components/virtual_carillon_native`.
The development domain allows isolated testing. The release builder converts
it to the `virtual_carillon` domain and packages the HACS ZIP.

- `config_flow.py` contains setup and playback options.
- `coordinator.py` loads the catalog, selects hymns.
- Home Assistant automations handle timed playback using the optional blueprints.
- `media_source.py` exposes the library and serves rendered audio to players.
- `render.py` mixes the bundled bell samples into WAV files.
- `selection.py` matches catalog tags to calendar information.

The catalog and five sample banks are in the integration’s `data` directory.
Audio is rendered in an executor and cached in Home Assistant storage. The
cache is limited to 256 MiB; older files are removed as needed.

New schedules are created in Home Assistant. The integration does not run a
built-in scheduler.

## Checks

From the repository root:

```sh
python3 -m unittest discover -s native/tests -v
python3 scripts/build-native-release.py /tmp/virtual_carillon.zip
python3 -m zipfile -t /tmp/virtual_carillon.zip
```

With the Home Assistant version used by CI installed, test the packaged
integration with the same smoke test as the CI workflow:

```sh
mkdir -p /tmp/carillon-test/virtual_carillon
python3 -m zipfile -e /tmp/virtual_carillon.zip /tmp/carillon-test/virtual_carillon
CARILLON_TEST_DOMAIN=virtual_carillon \
CARILLON_TEST_COMPONENT=/tmp/carillon-test/virtual_carillon \
python3 native/tests/ha_smoke.py
```

The smoke test uses a temporary Home Assistant configuration. The CI workflow
also runs the portable tests and checks the release archive.

## Catalog and samples

The TypeScript source and export scripts generate the catalog and bell banks.
Install Node.js 24 or later and the pnpm version declared in `package.json`,
then run:

```sh
pnpm install --frozen-lockfile
NATIVE_SAMPLE_DIR=/tmp/carillon-samples node --import tsx scripts/export-native.ts
python3 scripts/pack-native-bells.py /tmp/carillon-samples
```

Review the generated catalog, sample banks, package size and playback after
changing the source. See [Repertoire sources](repertoire-sources.md) for
historical tune references.

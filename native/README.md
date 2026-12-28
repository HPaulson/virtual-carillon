# Native Home Assistant integration

The integration renders audio and selects hymns inside Home Assistant.
Home Assistant automations control timing, conditions and speaker targets.

For installation and everyday use, see the [setup guide](../docs/home-assistant.md)
and [automation examples](../docs/automations.md).

## Development

The source uses the `virtual_carillon_native` domain for isolated testing.
The release builder packages it as `virtual_carillon`.

From the repository root run

```sh
python3 -m unittest discover -s native/tests -v
python3 scripts/build-native-release.py /tmp/virtual_carillon.zip
python3 -m zipfile -t /tmp/virtual_carillon.zip
```

With Home Assistant 2026.12.3 installed in Python 3.14, test the package

```sh
mkdir -p /tmp/carillon-test/virtual_carillon
python3 -m zipfile -e /tmp/virtual_carillon.zip /tmp/carillon-test/virtual_carillon
CARILLON_TEST_DOMAIN=virtual_carillon \
CARILLON_TEST_COMPONENT=/tmp/carillon-test/virtual_carillon \
python3 native/tests/ha_smoke.py
```

The smoke test uses a temporary HA configuration without binding a network
socket. It validates the configuration flow, media resolver and blueprints.
Set `CARILLON_TEST_MIGRATION=1` to test loading a version 1 entry.

The TypeScript catalog and export scripts generate the bundled bell banks.
See [development](../docs/development.md) for regeneration instructions.

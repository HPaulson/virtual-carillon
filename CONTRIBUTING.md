# Contributing

Open an issue for a substantial change to playback, scheduling or the
repertoire. For a bug, include the integration version, steps to reproduce,
relevant Home Assistant logs and the affected player. Remove private URLs,
tokens and personal information from logs.

Work on a branch and open a pull request to `main`. Run the checks in the
[development guide](docs/development.md) and update the relevant user guide
and translations when behavior changes.

For a new hymn, provide the historical edition and page, identify the tune
and any refrain, and verify the rights to distribute the material. Keep
liturgical tags specific to the source and add tests for changed selection
behavior.

Do not commit credentials, private recordings, runtime data, generated
playback files or local Home Assistant configuration.

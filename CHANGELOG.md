# Changelog

## 0.2.0-rc.1

- Added a parallel HA integration with local scheduling, calendar selection and WAV rendering.
- Added a canonical HACS package builder and migration checks.
- Native releases use the `v0.2.` tag series after staging and speaker review.

## 0.1.0-beta.4

- Fixed README branding for published repository and HACS package views.
- Avoided duplicate CI runs after changes land on `main`.

## 0.1.0-beta.2

Follow-up beta release containing the polish and cleanup that missed the initial beta.

- Updated the Virtual Carillon logo and Home Assistant app branding.
- Reorganized the engine, Home Assistant integration, and documentation for clearer ownership and maintenance.
- Cleaned up and expanded project documentation and contributor guidance.
- Applied minor code-quality, build, CI, and release-process improvements.

## 0.1.0-beta.1

First public beta release.

- Generated bells, Westminster Chimes, Angelus signals, Office signals, and carillon hymn arrangements.
- Command-line playback, library browsing, local-output discovery, imported recordings, and an HTTP API.
- LitCal-aware Automatic hymn selection with seasonal, feast, category, saint, and canonical-hour preferences.
- Home Assistant integration with media browsing, actions, status sensor, speaker targets, and saved schedules.
- Home Assistant app images for `amd64` and `aarch64`, plus Docker Compose deployment.

## 0.2.0-rc.1 repertoire and scheduling

- Add saint-specific historical chants and a calendar coverage audit.
- Support up to ten instrumental passes and written stanza variants.

- Add four historical hymn tunes, including COR JESU with its refrain.

- Add optional Home Assistant Liturgical Calendar context for hymn selection.
- Add configurable instrumental hymn passes with contrasting accompaniment.
- Reduce repeated scheduled selections across a seven-day window.
- Add repertoire coverage reporting.

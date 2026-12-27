# Repertoire coverage and roadmap

## Measuring coverage

The [US 2026 audit](calendar-repertoire-us-2026.md) measures the best available
metadata match for each primary daytime celebration. It uses the HA calendar's
precedence and excludes vigil Masses. It counts exact feast and saint matches
separately from thematic, seasonal and general matches. It does not measure
musical quality or guarantee which asset the scoring algorithm will select.

Regenerate from the workspace with

```bash
node --import tsx scripts/calendar-repertoire-audit.ts ../ha-liturgical-calendar/tests/fixtures/us-2026.json.gz > docs/calendar-repertoire-us-2026.md
```

Repeat against other years and calendars before claiming coverage for them.
Optional memorials are excluded when the calendar selects another celebration.
For near-complete coverage, aim first for a suitable thematic choice every day,
then add exact feast and saint associations in priority order. Exact coverage
for every saint requires many distinct source-reviewed tunes and cannot be
inferred from a generic saints tag.

## Long performances

The HA setting and audio endpoint accept 1–10 passes. Written stanza variants
are used in order when present. Other assets repeat the tune with accompaniment
variation. A count beyond the available written variants cycles them. The default
remains one pass. Long renders increase memory, disk use and playback time.
Check schedule spacing and listen to the result before using long settings.

## Contributions

A useful contribution is a ranked list of familiar hymns for local celebrations,
including the preferred tune name and any regional variants. Historical score
scans with edition, date and page numbers, or exact notes supplied by you,
make transcription and review easier. Identify which stanzas and refrains
should be included. Avoid sending modern copyrighted arrangements without
permission to use them. Listening feedback on tempo, bell balance, phrasing
and recognizability is especially useful.

## HACS-only direction

The Liturgical Calendar integration already provides the selected day through
`liturgical_calendar.get_day`. Virtual Carillon can rely on that service for
calendar context. The current HACS integration still calls the server for
status, catalog browsing, hymn selection, schedule claims and completion,
and audio rendering.

A HACS-only implementation would move the catalog and selection rules into
Python, persist schedules and repeat history in HA storage, and use HA
services for speaker playback and local time tracking. Audio could be
pre-rendered and bundled, generated in Python in an executor, or cached from
an optional renderer. Bundled audio reduces runtime CPU and dependencies at
the cost of larger releases and fewer live arrangement options. Python
synthesis preserves flexibility and needs performance and memory testing.

Migrate in stages. First define a portable catalog and selection contract
with parity tests. Then add HA-native scheduling and storage, followed by
an audio backend with cache and speaker compatibility tests. Keep the
standalone server available for rollback during migration. Retire its supported
runtime after HA staging and listening checks pass. See the
[release plan](refactor-release-plan.md) for the proposed retirement path.

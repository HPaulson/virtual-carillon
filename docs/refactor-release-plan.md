# Virtual Carillon HACS-only release plan

**Status** Draft for review. This plan proposes a release path. The native
backend and migration have not been implemented.

## Goal

A Home Assistant user can install Virtual Carillon through HACS, select a
Liturgical Calendar entry and speakers, and run the existing routines without
a separate Node application, URL or API token. Preserve the current carillon
sound, selection behavior, schedules and long instrumental performances as
closely as practical. Keep the standalone server available during migration
and for independent playback and API users.

## Starting point

The HA integration currently proxies catalog, selection, schedule claims,
completion and WAV rendering to the server. The Liturgical Calendar
integration provides `liturgical_calendar.get_day`. The engine also supports
standalone calendar fetching. The HA schedule runner already dispatches
speaker calls and waits for player state in sequences.

The local catalog has 69 assets. The US 2026 fixture audit finds exact feast or
saint metadata for 29 of 365 primary daytime celebrations. All dates have at
least a category or season match in that audit. These are availability counts,
not a measure of musical suitability or actual selection. Most long
performances repeat a tune with accompaniment variation. Some have written
stanza variants.

## Proposed architecture

| Component                       | Responsibility                                                                          |
| ------------------------------- | --------------------------------------------------------------------------------------- |
| Liturgical Calendar             | Calendar retrieval, date allocation, primary celebration and alternatives               |
| Virtual Carillon HA integration | Catalog, selection, routines, playback history, media browsing and speaker dispatch     |
| Audio renderer                  | Assemble notes from prepared bell samples, mix in bounded chunks, cache completed audio |
| Development tools               | Offline sample generation, catalog validation and audio comparisons                     |

Use HA's selected calendar as the authority when configured. Preserve the
primary celebration returned by HA. Optional memorial selection must be an
explicit user choice. Retain the existing server behavior during the migration window.
For the native backend without a calendar entry, allow manual playback and
plain schedules. Explain how to configure a calendar for automatic selection.
A failed selected-calendar lookup must not silently use another calendar.

Generate reusable bell samples offline with the existing synthesizer. Bundle
a small, versioned sample bank and portable scores. Assemble notes, dynamics,
distance treatments and final cadences on demand. Use bounded memory,
background executor work and a limited render queue. Validate that sample
rates, transposition and tail handling preserve the sound. Keep the current
server renderer as the comparison reference. Benchmark the sample bank size
before choosing how many distance profiles to bundle or derive.

Store settings and bounded playback history in HA storage. Put generated
audio in a dedicated, size-limited cache with versioned keys and eviction.
Serve audio through HA media source and an appropriately authenticated or
signed HTTP route that target speakers can reach. Verify URL handling on
real speakers. Avoid putting large WAVs in HA's settings store.

## Delivery milestones

### 1. Baseline and portable catalog

- Freeze representative server outputs and selection fixtures for seasons,
  feast keys, saints, optional memorials and canonical hours.
- Export a versioned, portable catalog from the current definitions. Include
  melody events, tempo, meter, phrase boundaries, written stanzas, arrangement
  hints, exact associations and source references.
- Have the Node engine consume or validate the same catalog. Keep one
  authoritative authoring path and check generated artifacts in CI.
- Add schema validation and tests for pitch range, timing, stanzas, identifiers
  and source records. Preserve existing asset IDs.
- Measure current audio duration, file size, render time and sound on a small
  representative set.

**Exit** Both runtimes can load the same catalog and reproduce the fixture
melodies. Every bundled addition has a documented source and rights review.

### 2. Native selection and calendar adapter

- Port matching and rotation to Python with the existing scoring and tie-break
  rules. Use the HA calendar response and normalize stable event keys.
- Compare selection explanations and candidate rankings against Node fixtures.
  Test local dates, transfers, primary versus optional celebrations, missing
  keys, unavailable calendars and stale responses.
- Preserve fixed selections, hour preferences, repeat protection and
  diagnostics. Define a clear policy for intentional selection differences.
- Keep the server backend selectable during the migration window.

**Exit** Parity tests pass or document reviewed differences. Automatic
selection works with the chosen HA calendar without server HTTP calls.

### 3. Native routines and migration

- Move schedule claims and completion into HA storage. Reuse the current
  schedule runner's speaker sequencing and volume handling.
- Persist routine IDs, times, weekdays, exclusions, volume, targets, selection
  options and recent plays. Define a migration from server-owned schedules
  with an export/import path for offline or unreachable servers.
- Add idempotent slot claims, restart recovery, per-player sequencing,
  time-zone and daylight-saving tests, cancellation and failure reporting.
- Prevent duplicate claims when switching backends. Keep the old server
  schedule intact until the user verifies the imported schedules.

**Exit** Test routines survive reload and restart and play once per intended
slot. Migration preview shows what will be copied and how to roll back.

### 4. Local audio backend

- Build the sample bank and renderer behind a backend interface. Support
  bell signals, Westminster, hymns, distance profiles, 1–10 passes and written
  stanza variants. Preserve acoustic tails and phrase boundaries.
- Mix to a temporary file in bounded chunks. Write completed cache entries
  atomically, deduplicate identical in-flight renders and cap concurrency.
  Keep filesystem and CPU-heavy work off the HA event loop.
- Benchmark CPU, peak memory, time to first playback and cache size on the
  actual HA host. Test cancellation, disk full, corrupt cache and concurrent
  requests. Consider streaming delivery only if speaker compatibility permits.
- Compare representative WAVs and listening impressions against the server.
  Tune sample quality, balance, decay and distance profiles.

**Exit** Ten-pass rendering and concurrent requests stay within reviewed
resource budgets while HA remains responsive. Real speakers play the result
and listening review accepts the sound.

### 5. Repertoire expansion

- Audit primary daytime celebrations for US 2026 and 2028, then additional
  supported calendars and years. Report exact, thematic, seasonal and general
  matches separately. Audit optional memorials separately.
- Prioritize frequently encountered saints, Marian titles, angels, apostles,
  martyrs, doctors, pastors and local patrons. Review actual selections as
  well as available tags.
- Target suitable thematic coverage every day and pursue near-100% exact
  coverage for named celebrations where a suitable documented tune exists.
  Track exceptions explicitly. Agree on the exact-coverage target after the
  initial source inventory.
- Record edition, date, page, tune, attribution and transcription review.
  Use historical public-domain scores or material supplied with permission.
  Keep modern arrangements and translations out unless separately cleared.
- Add written stanza variants and refrains where supported by the source.
  Mark repeated tunes clearly. Review phrasing and cadences for long renders.

**Exit** Publish coverage reports and an exception list. New tunes pass
notation tests and source review. A listening sample covers representative
feasts, long hymns and all audio profiles.

### 6. HA staging and release

- Stage the HACS-only path alongside the working server. Test installation,
  upgrades, calendar unavailability, media browsing, manual playback, scheduled
  playback, speaker compatibility and rollback.
- Run Node and Python checks, HA integration tests, release metadata checks,
  resource benchmarks and a fresh-install test without the server.
- Update README, HA setup, API documentation, migration guide, troubleshooting,
  source ledger, changelog and release notes. State which standalone features
  remain available only with the server.
- Release the native backend as opt-in first. After successful staging and
  feedback, make it the default for new installs. Existing installs retain
  their selected backend until migration is confirmed. Announce the server
  retirement and a defined migration window.
- Publish a versioned HACS release and retain the prior release and server
  rollback instructions. After the migration window, remove server setup,
  deployment artifacts and runtime dependencies from the supported release.
  Archive the last server release and its migration tools.

**Exit** A fresh HACS-only install completes a scheduled calendar-driven
hymn without a server. Existing users can migrate and revert. Release artifacts
and documented checks match the published version.

## Proposed performance gates

Measure a cold and warm render of a short hymn and a ten-pass hymn, plus
simultaneous requests, while recording HA event-loop delays and peak memory.
Set numerical budgets from the host baseline during milestone 1 and review
them before enabling native rendering by default. Require bounded cache
storage and no duplicate rendering for identical requests. Record hardware,
sample rate, profile and runtime with every result.

## Review decisions

1. Is the migration window long enough for existing server users? The target
   is HACS-only with no supported server backend.
2. Which distance profiles and bell sounds must match the current server
   before release?
3. Which local calendar and speaker models are the first staging targets?
4. Is near-100% exact coverage the eventual goal for primary US celebrations,
   with optional memorials and other calendars tracked separately?
5. Which familiar local hymn tunes and verses should lead the first batch?

## Risks and rollback

Python synthesis may consume CPU or contend for the interpreter even in an
executor. If the benchmark fails, use more pre-rendered audio or retain the
current server during the migration window while refining the renderer. Sample quality and speaker URL
handling require listening and device tests. Calendar keys can change across
years, so retain fixtures and report unmatched keys. Migration must preserve
the old configuration and prevent both backends from firing the same routine.

## Server retirement

The intended end state has no server URL, token, container, Node runtime or
server-owned database in the normal installation. Replace server-backed
features before removing them. Inventory public API and CLI features and
record which are migrated, retained as development tools or discontinued.

Keep the last working server release and an export of schedules and settings
available for rollback. Do not delete the running application or its data as
part of a HACS upgrade. After a successful native migration, the owner can
retire the deployment separately.

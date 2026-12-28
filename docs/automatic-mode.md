# Hymn selection

The `virtual_carillon.select_hymn` action chooses and plays a hymn. Without
filters it uses the configured Liturgical Calendar Today sensor. The calendar
returns the primary celebration and any other events for the requested date.

## Calendar selection

```yaml
action: virtual_carillon.select_hymn
target:
  entity_id: media_player.kitchen
data:
  strategy: random
```

Selection scores the catalog's feast, saint, category, season and Office
tags against the calendar context. The primary celebration drives the main
selection. A hymn's tags and the available repertoire affect the result.
Use `date: "2026-03-25"` to evaluate a specific date.

If the calendar is unavailable, calendar-based selection reports an error.
Set `skip_if_unavailable: true` to log a warning and skip that playback in an
automation. The [calendar hymn blueprint](automations.md#import-a-blueprint)
uses this option.

## Devotional selection

A category can be selected without a calendar.

```yaml
action: virtual_carillon.select_hymn
target:
  entity_id: media_player.kitchen
data:
  strategy: random
  category_ids: [marian]
```

Other categories include `eucharistic`, `praise` and `passion`. Add
`canonical_hours: [vespers]` to express an Office preference. This affects
selection and does not schedule playback. Feast, season and rank filters
require calendar context.

Use `strategy: fixed` with `fixed_asset_id` for a particular hymn, or use
`virtual_carillon.play` with its asset ID.

## Variation

Random selection chooses among the highest-scoring candidates. Sequential
selection uses a stable ordering of tied candidates. Recent selections are
avoided where suitable alternatives exist. Selection history for direct
actions is kept in memory and resets when the integration reloads. A
`seed` can make a random choice reproducible for the same request and
candidate pool.

See [Home Assistant automations](automations.md) for scheduling examples.

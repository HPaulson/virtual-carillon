# Actions

## Play an asset

Use `virtual_carillon.play` with one or more media players and an asset ID.
Browse Virtual Carillon in the media browser to explore the library.

```yaml
action: virtual_carillon.play
target:
  entity_id: media_player.kitchen
data:
  asset: test-bell
```

## Stop playback

```yaml
action: virtual_carillon.stop
target:
  entity_id: media_player.kitchen
```

## Select a hymn

`virtual_carillon.select_hymn` selects and plays a hymn on the target
players. For example, to choose from Marian hymns:

```yaml
action: virtual_carillon.select_hymn
target:
  entity_id: media_player.kitchen
data:
  strategy: random
  category_ids:
    - marian
```

Optional fields include:

- `strategy` accepts `random`, `fixed` or `sequential`.
- `fixed_asset_id` selects a specific hymn ID.
- `category_ids`, `feast_ids`, `seasons` and `offices` narrow the selection.
- `rank` checks the celebration’s rank. `date` evaluates a date in
  `YYYY-MM-DD` form instead of today.
- `canonical_hours` favors matching Hours of the Liturgy themes.
- `skip_if_unavailable: true` logs a warning and skips playback if the
  required calendar is unavailable.
- `seed` makes a random choice reproducible. `recent_exclusion` controls
  recent-hymn avoidance for unseeded selection.

Calendar-dependent filters require a working Liturgical Calendar sensor.
If no hymn matches, the action reports an error.

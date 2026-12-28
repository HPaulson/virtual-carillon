# Home Assistant setup and playback

Virtual Carillon renders its bell and hymn library inside Home Assistant.
Speakers retrieve the generated audio from Home Assistant. Make sure the
speakers can reach its configured URL.

## Install

1. Open **Settings → Marketplace → Add from link** and enter
   `https://github.com/HPaulson/ha-virtual-carillon`.
2. Install Virtual Carillon and restart Home Assistant when prompted.
3. Open **Settings → Devices & services → Add integration** and select
   **Virtual Carillon**.
4. Select a Liturgical Calendar Today sensor for automatic selection,
   or leave it blank for manual playback.

For a manual installation, extract `virtual_carillon.zip` from the
[releases page](https://github.com/HPaulson/ha-virtual-carillon/releases) into
`/config/custom_components/virtual_carillon/` and restart Home Assistant.

## Configure

Open **Settings → Devices & services → Virtual Carillon → Configure**.

### Liturgical Calendar Today sensor

Choose the Today sensor for the calendar you want to follow. For example,
a US calendar may have the entity ID
`sensor.liturgical_calendar_us_today`. Entity IDs can be renamed. The picker
shows the calendar name and its current entity ID.

The Today sensor identifies the primary celebration. Season, color, rank and
reading sensors do not identify the calendar for this purpose. If no choices
appear, add or enable an entry in Liturgical Calendar and reopen Configure.
If you have renamed or removed a sensor, select the current Today sensor.
Manual playback and category-only selection work without a calendar.

### Hymn length

A pass is one traversal of the instrumental tune. Five passes play the tune
five times, with accompaniment variations and written stanza variants where
available. The count does not guarantee five distinct written verses. Bells
and signals are unaffected.

Approximate durations at the half-mile distance

| Hymn | 1 pass | 5 passes | 10 passes |
| --- | --- | --- | --- |
| Holy God, We Praise Thy Name | 1:04 | 4:25 | 8:36 |
| Stephani Victoria | 0:32 | 2:07 | 4:12 |

The settings picker uses *Holy God, We Praise Thy Name* as its reference.
Actual duration varies by hymn. Choose one pass for a short selection or
five to ten for a longer performance.

### Playback distance

Choose **Near**, **Church Grounds**, **Quarter Mile**, **Half Mile** or
**One Mile** to change the bell sound. Play the test bell at a comfortable
speaker volume to compare profiles.

```yaml
action: virtual_carillon.play
target:
  entity_id: media_player.kitchen
data:
  asset: test-bell
```

## Browse and play

Open **Media → Virtual Carillon** to browse bells, signals and hymns.
Use the asset ID in `virtual_carillon.play` to play it from an automation.

```yaml
action: virtual_carillon.play
target:
  entity_id: media_player.kitchen
data:
  asset: salve-regina
```

Stop playback on the target player with

```yaml
action: virtual_carillon.stop
target:
  entity_id: media_player.kitchen
```

## Select a hymn

`virtual_carillon.select_hymn` chooses and plays a hymn. Calendar selection
uses the configured Today sensor. If the calendar is unavailable, selection
requires it and the action reports an error. Set `skip_if_unavailable: true`
to log a warning and skip playback instead. Category-only selection can
run without a calendar.

```yaml
action: virtual_carillon.select_hymn
target:
  entity_id: media_player.kitchen
data:
  strategy: random
  category_ids:
    - marian
```

Use `strategy: sequential` to cycle through matching hymns while the
integration is running. For a fixed selection use `strategy: fixed` and
`fixed_asset_id: salve-regina`. The action fields also support feast IDs,
seasons, rank, Office preferences and an optional date. Office preferences
influence selection and do not set the playback time.

See [Hymn selection](automatic-mode.md) for selection behavior and
[Home Assistant automations](automations.md) for scheduling examples.

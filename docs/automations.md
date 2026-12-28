# Home Assistant automations

Home Assistant automations control when and where Virtual Carillon plays.
Use time, presence, sun or other triggers with conditions and the normal
Virtual Carillon actions. Change the example entity IDs to your own.

The integration has no built-in scheduler. Recreate any previously saved
routines as HA automations using the examples below.

## Import a blueprint

Installing the integration does not automatically import blueprints. In
**Settings → Automations & scenes → Blueprints**, choose **Import blueprint**.
Paste one of these GitHub file URLs and import it

- [Westminster](https://github.com/HPaulson/ha-virtual-carillon/blob/main/blueprints/automation/virtual_carillon/westminster.yaml)
- [Angelus](https://github.com/HPaulson/ha-virtual-carillon/blob/main/blueprints/automation/virtual_carillon/angelus.yaml)
- [Calendar hymn](https://github.com/HPaulson/ha-virtual-carillon/blob/main/blueprints/automation/virtual_carillon/calendar_hymn.yaml)

Create an automation from the imported blueprint and select your speakers.

- **Westminster** offers 15-minute, 30-minute and hourly chimes, days and a
  daily time window. The hourly asset includes the appropriate strike count.
  Set an overnight window by choosing a start later than the end.
- **Angelus** plays at two chosen times, initially noon and 18:00, on the selected days.
- **Calendar hymn** plays at the chosen time and on the selected days.
  Configure the Liturgical Calendar Today sensor first. An optional Office
  preference influences selection without changing the trigger time.
  If the calendar is unavailable, playback is skipped and a warning is logged.

Each blueprint offers optional speaker volume. Leave it off for speakers that
cannot set volume. If enabled, every selected speaker needs to support
`media_player.volume_set`.

## Westminster on weekdays

This example rings hourly from 08:00 through the evening on weekdays. Home
Assistant evaluates the clock in its configured time zone.

```yaml
alias: Westminster on weekdays
triggers:
  - trigger: time_pattern
    minutes: "0"
    seconds: "0"
conditions:
  - condition: time
    after: "08:00:00"
    before: "20:00:00"
    weekday: [mon, tue, wed, thu, fri]
actions:
  - action: virtual_carillon.play
    target:
      entity_id: media_player.kitchen
    data:
      asset: "{{ 'westminster-hour-' ~ (now().hour % 12 or 12) }}"
mode: single
```

For quarter hours, use a `/15` minute trigger and map minutes 15, 30 and 45
to `westminster-quarter`, `westminster-half` and
`westminster-three-quarter`. The Westminster blueprint already handles this.

## Angelus at noon

```yaml
alias: Angelus at noon
triggers:
  - trigger: time
    at: "12:00:00"
actions:
  - action: virtual_carillon.play
    target:
      entity_id: media_player.kitchen
    data:
      asset: angelus
```

Add another time trigger for the evening prayer.

## A hymn for the day

```yaml
alias: Morning calendar hymn
triggers:
  - trigger: time
    at: "08:00:00"
actions:
  - action: virtual_carillon.select_hymn
    target:
      entity_id: media_player.kitchen
    data:
      strategy: random
      canonical_hours: [lauds]
```

For a Marian hymn regardless of the calendar, replace the data with

```yaml
strategy: random
category_ids: [marian]
```

For a fixed hymn, use `virtual_carillon.play` with
`asset: holy-god-we-praise-thy-name`.

## Volume, conditions and overlap

To set a supported speaker's volume before playback, add this action before
the carillon action

```yaml
- action: media_player.volume_set
  target:
    entity_id: media_player.kitchen
  data:
    volume_level: 0.35
```

Add conditions for quiet hours or presence in the automation editor.
Playback requests can return before the audio finishes. Automation mode
`single` alone does not prevent a later automation from interrupting a
playing hymn. For coordinated playback, use a shared HA script with waits
appropriate to your speakers and chosen hymn length. Queue behavior varies
by media player. Test on your own speakers before enabling overlapping routines.

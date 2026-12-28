# Virtual Carillon

<p align="center">
  <img src="custom_components/virtual_carillon/brand/logo@2x.png" alt="Virtual Carillon" width="480">
</p>

Virtual Carillon brings Catholic church bells and instrumental hymn arrangements
to your Home Assistant speakers. Browse the repertoire in the Media browser,
play a favorite hymn, or use Home Assistant automations to ring the bells and
select music for the day's celebration.

## Repertoire

The library includes Westminster chimes, the Angelus, liturgical signals and
69 hymns. Open **Media → Virtual Carillon** to browse the collection.

- **Westminster Chimes** includes quarter, half, three-quarter and hourly
  sequences, with separate hour-strike counts.
- **Holy God, We Praise Thy Name** and **Salve Regina** offer familiar praise
  and Marian tunes.
- **To Jesus’ Heart All Burning** is available for Sacred Heart devotions.
- **Stephani Victoria** and **Joannes Postquam Senuit** are selections for
  Saints Stephen and John.

Hymn length controls how many times the instrumental tune plays, from one to
ten passes. Arrangements use written stanza variants where available and vary
the accompaniment across passes.

## Install

1. Open **Settings → Marketplace → Add from link** and enter
   `https://github.com/HPaulson/ha-virtual-carillon`.
2. Install **Virtual Carillon** and restart Home Assistant when prompted.
3. Open **Settings → Devices & services → Add integration** and select
   **Virtual Carillon**.
4. For calendar-based selection, choose your **Liturgical Calendar Today**
   sensor. You can leave it empty for manual playback.

Your speakers must be able to reach Home Assistant to retrieve the generated
audio. For automatic hymn selection, install and configure
[Liturgical Calendar](https://github.com/HPaulson/ha-liturgical-calendar).

## Settings

Open **Settings → Devices & services → Virtual Carillon → Configure**.

- **Liturgical Calendar Today sensor** identifies the calendar and its primary
  celebration. Choose the Today sensor for your region, such as
  `sensor.liturgical_calendar_us_today` if that is its entity ID.
- **Hymn length** sets the number of instrumental tune passes. At the half-mile
  distance, five passes of *Holy God, We Praise Thy Name* take about 4:25.
  Duration varies by hymn.
- **Playback distance** changes the bell sound, from near to one mile.

## Automations

Use Home Assistant time triggers, conditions and speaker targets to schedule
playback. Optional blueprints cover
[Westminster](blueprints/automation/virtual_carillon/westminster.yaml),
[Angelus](blueprints/automation/virtual_carillon/angelus.yaml) and
[calendar hymns](blueprints/automation/virtual_carillon/calendar_hymn.yaml).
See the [automation guide](docs/automations.md) for import steps and examples.

This automation plays the test bell when someone arrives home. Replace the
entity IDs with your own.

```yaml
alias: Ring the carillon on arrival
triggers:
  - trigger: state
    entity_id: person.example
    to: home
actions:
  - action: virtual_carillon.play
    target:
      entity_id: media_player.kitchen
    data:
      asset: test-bell
```

To choose a hymn for the day's celebration, call
`virtual_carillon.select_hymn` with a speaker target and `strategy: random`.
For a devotional selection, add a category such as `marian`.

See [setup and playback](docs/home-assistant.md), the [action reference](docs/actions.md)
and [repertoire sources](docs/repertoire-sources.md) for details.

## License

[MIT License](LICENSE)

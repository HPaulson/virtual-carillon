# Virtual Carillon

<p align="center">
  <img src="custom_components/virtual_carillon/brand/logo@2x.png" alt="Virtual Carillon" width="480">
</p>

Virtual Carillon turns your Home Assistant speakers into a Catholic church
carillon. Ring Westminster chimes, schedule the Angelus, or play a hymn for
the day's celebration.

## Repertoire

The library includes bells, sequences and 69 hymns. Browse the collection in
**Media → Virtual Carillon**. Hymns can be browsed together or by season.

A few selections from the library

- **Westminster Chimes** for quarter hours, half hours or the hour.
- **Angelus** for the midday or evening prayer.
- **Salve Regina** and **Holy God, We Praise Thy Name** for Marian and praise routines.
- **To Jesus’ Heart All Burning** for a devotion to the Sacred Heart.
- **Stephani Victoria** and **Joannes Postquam Senuit** for Saints Stephen and John.

Hymn performances can use 1–10 instrumental tune passes. Written stanza
variants are used where available, with accompaniment variations across passes.

## Install

You need Home Assistant and a working media player that can reach the Home
Assistant URL. Automatic feast-day selection also needs a configured
[Liturgical Calendar](https://github.com/HPaulson/ha-liturgical-calendar)
Today sensor.

1. In HACS, open **Custom repositories** and add
   `https://github.com/HPaulson/ha-virtual-carillon` as an **Integration**.
2. Download **Virtual Carillon** and restart Home Assistant when prompted.
3. Open **Settings → Devices & services → Add integration** and select
   **Virtual Carillon**.
4. Select your Liturgical Calendar Today sensor if you want automatic hymns.
   Open **Configure** to set up speakers and schedules.

For a manual installation, download `virtual_carillon.zip` from the
[releases page](https://github.com/HPaulson/ha-virtual-carillon/releases),
extract its contents into `/config/custom_components/virtual_carillon/`, and
restart Home Assistant.

## Schedule in Home Assistant

Open **Settings → Devices & services → Virtual Carillon → Configure**.

- **Settings** sets the calendar sensor, hymn tune passes and playback
  distance. Turn on **Enable schedules** when your routines are ready.
- **Westminster Chimes** sets a 15-minute, 30-minute or hourly cadence, days,
  optional time window, volume and speakers. At the hour, the sequence includes
  the correct number of strikes.
- **Manual** plays a specific bell, signal or hymn. Use it for the Angelus or
  a favorite hymn at a fixed time.
- **Category** chooses from a hymn category such as Marian or Eucharistic.
  Use it for variety within a devotion.
- **Automatic** chooses a hymn using the selected calendar's celebration and
  season. An optional Liturgy of the Hours preference influences selection.

For each routine, choose times, days, speakers and optional volume or time
limits. Choose **Save all** to save your changes. Automatic selection requires
an available calendar sensor. The Hours preference does not set the playback time.

### Starting points

| Routine        | Example settings                           |
| -------------- | ------------------------------------------ |
| Hourly chimes  | Westminster, every hour, 08:00–20:00       |
| Angelus        | Manual, `angelus`, 12:00 and 18:00         |
| Morning hymn   | Category, Marian, 08:00                    |
| Feast-day hymn | Automatic, your Liturgical Calendar sensor |

## Play from an automation

Browse the library in **Media → Virtual Carillon**, or call
`virtual_carillon.play` with an asset ID and a media player. This example
plays the test bell when someone arrives home. Replace the entity IDs with
your own.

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

## More information

- [Home Assistant setup and options](docs/native-home-assistant.md)
- [Repertoire sources](docs/repertoire-sources.md)
- [Contributing](CONTRIBUTING.md)

## License

[MIT License](LICENSE)

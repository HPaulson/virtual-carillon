# Home Assistant guide

## Install and set up

1. In HACS, add `https://github.com/HPaulson/ha-virtual-carillon` as a custom
   **Integration** repository if it is not already listed.
2. Download **Virtual Carillon** and restart Home Assistant when prompted.
3. Open **Settings → Devices & services → Add integration** and select
   **Virtual Carillon**.
4. Select a Liturgical Calendar sensor if you want automatic hymn selection.
   You can leave it blank for manual playback.

The integration needs a media player that can reach your Home Assistant URL.
For a manual installation, extract the contents of `virtual_carillon.zip`
from the [latest release](https://github.com/HPaulson/ha-virtual-carillon/releases/latest)
into `config/custom_components/virtual_carillon/`, then restart Home Assistant.

## Browse and play

Open **Media → Media browser → Virtual Carillon**. Browse all assets, bells,
sequences or hymns. Hymns can also be browsed by season. Select **Automatic
hymn** to choose a hymn using the configured calendar when the item is played.

For playback from an automation or script, use
[`virtual_carillon.play`](actions.md#play-an-asset). The status sensor reports
whether the integration is online and exposes the asset and hymn counts,
calendar sensor, playback distance and hymn passes.

## Settings

Open **Settings → Devices & services → Virtual Carillon → Configure**.

- **Settings** controls the master **Enable schedules** switch, calendar
  sensor, hymn tune passes (1–10) and playback distance.
- **Playback distance** selects the bell sample profile: Near, Church Grounds,
  Quarter Mile, Half Mile or One Mile.
- **Hymn tune passes** controls how many times a hymn tune is performed.
  Written variants are used when available, and accompaniment can change
  between passes. Longer settings take more time and disk space to render.

Choose **Save all** to apply changes. Schedules start disabled.

## Westminster Chimes

In **Configure → Westminster Chimes**, enable Westminster and select media
players. Choose every 15 minutes, every 30 minutes or hourly, the days to run,
an optional earliest and latest time, and an optional volume percentage.
At the hour, the sequence includes the corresponding number of strikes.
Enable the master schedule switch under **Settings**, then choose **Save all**.

## Routines

Choose **Schedule: Add** in Configure. Select a mode:

- **Manual** plays a specific bell, sequence or hymn.
- **Category** selects a hymn from the categories you choose.
- **Automatic** selects a hymn using the configured liturgical calendar.
  The optional Liturgy of the Hours preference influences selection.

For each routine, enter an optional name, enable it, enter times as
comma-separated `HH:MM` values, choose days and media players, and optionally
set a time window and volume. Use **Schedule: Edit** or **Schedule: Remove**
to change an existing routine. Choose **Save all** when finished.

Times use Home Assistant’s local time zone. The Hours preference affects the
hymn choice; the times field controls when it plays.

## Troubleshooting

- If a player cannot open audio, check that it can reach the Home Assistant
  URL. Audio is rendered on demand, so the first play can take longer.
- If an Automatic routine does not play, check the selected Liturgical
  Calendar sensor and the Home Assistant logs. A calendar day is required for
  automatic selection.
- If a schedule does not run, check both the master switch and the routine’s
  enabled switch, days, time window and selected players.
- Scheduled slots are recorded before playback to avoid duplicate starts
  after a restart. A failed slot is not automatically retried.

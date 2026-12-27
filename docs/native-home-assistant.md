# Virtual Carillon for Home Assistant

The integration runs inside Home Assistant. It renders audio and manages
schedules locally.

## Install

1. In HACS, add `https://github.com/HPaulson/ha-virtual-carillon` as a custom
   **Integration** repository if it is not already listed.
2. Download Virtual Carillon in HACS.
3. Restart Home Assistant when HACS requests it.
4. Open **Settings → Devices & services → Add integration** and select
   **Virtual Carillon**. Select a Liturgical Calendar sensor for automatic
   hymn selection. Manual playback works without one.

The integration needs a working Home Assistant media player. Speakers must
be able to reach the Home Assistant URL to retrieve rendered audio.

For manual installation, download `virtual_carillon.zip` from the
[releases page](https://github.com/HPaulson/ha-virtual-carillon/releases), extract
its contents into `/config/custom_components/virtual_carillon/`, and restart
Home Assistant.

## Playback and schedules

Open **Media → Media browser → Virtual Carillon** to browse assets, or call
`virtual_carillon.play` with an asset ID and a media player target.

```yaml
action: virtual_carillon.play
target:
  entity_id: media_player.kitchen
data:
  asset: test-bell
```

In **Settings → Devices & services → Virtual Carillon → Configure**, open
**Settings** to choose the calendar sensor, playback distance and number of
hymn tune passes. Schedules start disabled. Configure Westminster for its
cadence, days, time window, volume and speakers. Add Manual, Category or
Automatic routines with their times, days and speakers, then choose **Save all**.

Automatic routines use the selected calendar sensor. If it is unavailable,
automatic selection cannot run. The Liturgy of the Hours preference influences
hymn selection and does not set the routine time.

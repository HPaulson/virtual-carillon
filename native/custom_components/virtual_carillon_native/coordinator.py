"""Local catalog, rendering and liturgical hymn selection."""
from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
from pathlib import Path
import secrets
from urllib.parse import quote

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import MEDIA_SOURCE_PREFIX
from . import render, selection

_LOGGER = logging.getLogger(__name__)


class CalendarUnavailableError(HomeAssistantError):
    """The configured calendar cannot supply a celebration."""


class CarillonCoordinator(DataUpdateCoordinator):
    def __init__(self, hass: HomeAssistant, entry_id: str, options: dict):
        self.verses = options.get("verses", 1)
        self.calendar_sensor = options.get("calendar_sensor")
        self.litcal_calendar = options.get("litcal_calendar", "general")
        self.distance_profile = options.get("distance_profile", "half-mile")
        self.cache = Path(hass.config.path(".storage", "virtual_carillon_native", "audio"))
        self.token = secrets.token_urlsafe(32)
        self._render_lock = asyncio.Lock()
        self._renders = {}
        self._calendar_cache = None
        self._played = []
        super().__init__(hass, logger=_LOGGER, name="Virtual Carillon Native",
                         update_interval=timedelta(seconds=30))

    async def async_initialize(self):
        await self.async_config_entry_first_refresh()

    async def async_calendar_context(self, day: str):
        if not self.calendar_sensor:
            return None
        state = self.hass.states.get(self.calendar_sensor)
        if state is None or state.state in ("unknown", "unavailable"):
            self._calendar_cache = None
            return None
        if self._calendar_cache and self._calendar_cache[0] == day:
            return self._calendar_cache[1]
        try:
            response = await self.hass.services.async_call(
                "liturgical_calendar", "get_day",
                {"entity_id": self.calendar_sensor, "date": day},
                blocking=True, return_response=True,
            )
            raw = response["day"]
            if not raw or not raw.get("event_key"):
                raise ValueError("Calendar returned no primary celebration")
            self._calendar_cache = (day, {**raw, "date": day})
            return self._calendar_cache[1]
        except Exception as err:
            _LOGGER.warning("Unable to read liturgical calendar for %s: %s", day, err)
            return None

    async def _async_update_data(self):
        catalog = self.data.get("catalog") if self.data else None
        if catalog is None:
            catalog = await self.hass.async_add_executor_job(render.load_catalog)
        today = dt_util.now().date().isoformat()
        day = await self.async_calendar_context(today)
        return {"catalog": catalog,
                "assets": [a for a in catalog["assets"] if a["type"] != "hymn"],
                "hymns": [a for a in catalog["assets"] if a["type"] == "hymn"],
                "liturgical_day": day}

    async def async_prepare(self, asset: str) -> Path:
        if not any(a["id"] == asset for a in self.data["catalog"]["assets"]):
            raise ValueError("Unknown Virtual Carillon asset")
        key = render.cache_key(asset, self.distance_profile, self.verses, self.data["catalog"]["fingerprint"])
        task = self._renders.get(key)
        if task is None:
            async def run():
                async with self._render_lock:
                    return await self.hass.async_add_executor_job(
                        render.render, self.cache, self.data["catalog"], asset,
                        self.distance_profile, self.verses)
            task = self.hass.async_create_task(run())
            self._renders[key] = task
            task.add_done_callback(lambda done: self._renders.pop(key, None))
        return await asyncio.shield(task)

    async def async_choose(self, options: dict | None = None, date_value: str | None = None, played=()):
        options = options or {}
        day_string = date_value or dt_util.now().date().isoformat()
        needs_calendar = not options.get("fixed_asset_id") and (not options.get("category_ids") or any(
            options.get(k) for k in ("feast_ids", "seasons", "rank")))
        day = await self.async_calendar_context(day_string) if needs_calendar else None
        if needs_calendar and day is None:
            raise CalendarUnavailableError("Select a working Liturgical Calendar Today sensor in settings")
        if not self._played or self._played[0] != day_string:
            self._played = [day_string]
        asset = selection.select(self.data["catalog"], day, options, [*self._played[1:], *played])
        if asset:
            self._played = [day_string, asset, *self._played[1:]][:1 + max(1, min(100, options.get("recent_exclusion", 3)))]
        return asset

    async def async_play(self, asset: str, media_players: list[str], *, refresh=True,
                         enqueue=None, volume=None):
        if not media_players:
            return
        if volume is not None:
            await self.hass.services.async_call("media_player", "volume_set",
                {"entity_id": media_players, "volume_level": max(0, min(100, float(volume))) / 100},
                blocking=True)
        data = {"entity_id": media_players,
                "media_content_id": f"{MEDIA_SOURCE_PREFIX}{quote(asset, safe='')}",
                "media_content_type": "audio/wav"}
        if enqueue is not None:
            data["enqueue"] = enqueue
        await self.hass.services.async_call("media_player", "play_media", data, blocking=True)

    async def async_stop(self, media_players: list[str]):
        await self.hass.services.async_call("media_player", "media_stop",
                                            {"entity_id": media_players}, blocking=True)

    async def async_select_hymn(self, media_players: list[str], date_value=None, **options):
        asset = await self.async_choose(options, date_value)
        if not asset:
            raise ValueError("No matching hymn")
        await self.async_play(asset, media_players)

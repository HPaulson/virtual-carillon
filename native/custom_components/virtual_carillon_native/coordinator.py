"""Local catalog, rendering and scheduling for the parallel integration."""
from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
from pathlib import Path
import secrets
from urllib.parse import quote

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import MEDIA_SOURCE_PREFIX
from . import render, selection
from .scheduling import matches, westminster_asset

_LOGGER = logging.getLogger(__name__)


class CarillonCoordinator(DataUpdateCoordinator):
    def __init__(self, hass: HomeAssistant, entry_id: str, options: dict):
        self.verses = options.get("verses", 1)
        self.calendar_sensor = options.get("calendar_sensor")
        self.litcal_calendar = options.get("litcal_calendar", "general")
        self.distance_profile = options.get("distance_profile", "half-mile")
        self.schedule = options.get("schedule", {})
        self.cache = Path(hass.config.path(".storage", "virtual_carillon_native", "audio"))
        self.store = Store(hass, 1, f"virtual_carillon_native.{entry_id}")
        self.history = {}
        self.token = secrets.token_urlsafe(32)
        self._render_lock = asyncio.Lock()
        self._renders = {}
        self._calendar_cache = None
        self._played = []
        super().__init__(hass, logger=_LOGGER, name="Virtual Carillon Native",
                         update_interval=timedelta(seconds=30))

    async def async_initialize(self):
        self.history = await self.store.async_load() or {}
        await self.async_config_entry_first_refresh()

    async def async_calendar_context(self, day: str):
        if not self.calendar_sensor:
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
            raise ValueError("Select a working Liturgical Calendar sensor in Native settings")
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

    async def async_claim_schedule(self, now):
        config = self.schedule
        if not config.get("enabled"):
            return {}
        slot = now.strftime("%Y-%m-%dT%H:%M%z")
        if slot in self.history:
            return {}
        actions, diagnostics = [], []
        westminster = config.get("westminster", {})
        asset = westminster_asset(westminster, now)
        if asset and westminster.get("mediaPlayers"):
            actions.append({"asset": asset, "mediaPlayers": westminster["mediaPlayers"],
                            "volume": westminster.get("volume")})
        def duration(asset):
            item = next((a for a in self.data["catalog"]["assets"] if a["id"] == asset), None)
            if not item:
                return 0
            return item["playbackSeconds"].get(str(self.verses if item["type"] == "hymn" else 1), 0)

        for action in actions:
            action["durationSeconds"] = duration(action["asset"])
        pending = 0
        reserved = []
        for routine in config.get("routines", []):
            if not routine.get("enabled", True) or not matches(routine.get("trigger", {}), now):
                continue
            for action in routine.get("actions", []):
                if action.get("type") == "delay":
                    seconds = max(0, min(86400, float(action.get("seconds", 0))))
                    if actions:
                        actions[-1]["waitAfterSeconds"] = actions[-1].get("waitAfterSeconds", 0) + seconds
                    else:
                        pending += seconds
                    continue
                if not action.get("mediaPlayers"):
                    continue
                asset = action.get("asset")
                if action.get("type") == "select_hymn":
                    options = {snake: action[camel] for snake, camel in (
                        ("strategy", "strategy"), ("fixed_asset_id", "fixedAssetId"),
                        ("category_ids", "categoryIds"), ("feast_ids", "feastIds"),
                        ("seasons", "seasons"), ("rank", "rank"), ("offices", "offices"),
                        ("canonical_hours", "canonicalHours"), ("seed", "seed"),
                        ("recent_exclusion", "recentExclusion")) if camel in action}
                    try:
                        asset = await self.async_choose(options, now.date().isoformat(), reserved)
                    except ValueError as err:
                        diagnostics.append({"level": "error", "message": str(err)})
                        continue
                if not asset:
                    continue
                reserved.append(asset)
                actions.append({"asset": asset, "mediaPlayers": action["mediaPlayers"],
                                "volume": action.get("volume"), "waitBeforeSeconds": pending,
                                "durationSeconds": duration(asset)})
                pending = 0
        if not actions:
            return {"diagnostics": diagnostics}
        self.history[slot] = "claimed"
        self.history = dict(list(self.history.items())[-500:])
        await self.store.async_save(self.history)
        return {"claimed": True, "slotKey": slot, "actions": actions, "diagnostics": diagnostics}

    async def async_complete_schedule(self, slot_key, status, message=None):
        self.history[slot_key] = status
        await self.store.async_save(self.history)

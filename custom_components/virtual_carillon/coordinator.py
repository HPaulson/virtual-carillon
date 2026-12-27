from __future__ import annotations

import logging
from datetime import timedelta
from urllib.parse import quote
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import MEDIA_SOURCE_PREFIX
from homeassistant.util import dt as dt_util

_LOGGER = logging.getLogger(__name__)
class CarillonCoordinator(DataUpdateCoordinator):
    def __init__(self, hass: HomeAssistant, url: str, token: str = "", *, litcal_calendar: str = "general", distance_profile: str = "half-mile", calendar_sensor: str | None = None, verses: int = 1):
        self.url = url.rstrip("/")
        self.headers = {"Authorization": f"Bearer {token}"} if token else {}
        self.verses = verses
        self.calendar_sensor = calendar_sensor
        self._calendar_cache = None
        self.litcal_calendar = litcal_calendar
        self.distance_profile = distance_profile
        super().__init__(hass, logger=_LOGGER, name="Virtual Carillon", update_interval=timedelta(seconds=30))

    async def async_calendar_context(self, day: str):
        """Return a minimal HA calendar day, or None when the selected source fails."""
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
            def event(value):
                return {key: value[key] for key in
                        ("event_key", "name", "grade", "grade_label", "season", "common") if key in value}
            context = {**event(raw), "date": day,
                       "other_events": [event(item) for item in raw.get("other_events", [])]}
            self._calendar_cache = (day, context)
            return context
        except Exception as err:
            _LOGGER.warning("Unable to read selected liturgical calendar for %s: %s", day, err)
            return None

    async def _async_update_data(self):
        from homeassistant.helpers.aiohttp_client import async_get_clientsession
        try:
            async with async_get_clientsession(self.hass).get(f"{self.url}/api/status", headers=self.headers, timeout=5) as response:
                if response.status != 200:
                    raise UpdateFailed(f"Engine returned HTTP {response.status}")
                status = await response.json()
            async with async_get_clientsession(self.hass).get(f"{self.url}/api/assets", headers=self.headers, timeout=5) as response:
                if response.status == 200:
                    status["assets"] = (await response.json()).get("assets", [])
            async with async_get_clientsession(self.hass).get(f"{self.url}/api/hymns", headers=self.headers, timeout=5) as response:
                if response.status == 200:
                    status["hymns"] = (await response.json()).get("hymns", [])
            today = dt_util.now().date().isoformat()
            if self.calendar_sensor:
                status["liturgical_day"] = await self.async_calendar_context(today)
            else:
                async with async_get_clientsession(self.hass).get(
                    f"{self.url}/api/liturgical/{today}",
                    params={"calendar": self.litcal_calendar},
                    headers=self.headers,
                    timeout=5,
                ) as response:
                    if response.status == 200:
                        status["liturgical_day"] = (await response.json()).get("day")
                    else:
                        _LOGGER.warning("Unable to refresh today’s LitCal day (HTTP %s)", response.status)
            return status
        except Exception as err:
            raise UpdateFailed(f"Unable to reach Virtual Carillon: {err}") from err

    async def async_play(
        self,
        asset: str,
        media_players: list[str],
        *,
        refresh: bool = True,
        enqueue: str | None = None,
        volume: float | None = None,
    ):
        media_id = f"{MEDIA_SOURCE_PREFIX}{quote(asset, safe='')}"
        _LOGGER.info(
            "Playing asset=%s on %s (volume=%s, enqueue=%s)",
            asset,
            media_players,
            volume,
            enqueue,
        )
        if volume is not None:
            await self.hass.services.async_call(
                "media_player",
                "volume_set",
                {
                    "entity_id": media_players,
                    "volume_level": max(0, min(100, float(volume))) / 100,
                },
                blocking=True,
            )
        data = {
            "entity_id": media_players,
            "media_content_id": media_id,
            "media_content_type": "audio/wav",
        }
        if enqueue is not None:
            data["enqueue"] = enqueue
        await self.hass.services.async_call(
            "media_player",
            "play_media",
            data,
            blocking=True,
        )
        if refresh:
            await self.async_request_refresh()

    async def async_update_schedule(self, schedule: dict):
        from homeassistant.helpers.aiohttp_client import async_get_clientsession
        async with async_get_clientsession(self.hass).put(
            f"{self.url}/api/schedule",
            headers={**self.headers, "Content-Type": "application/json"},
            json=schedule,
            timeout=10,
        ) as response:
            if response.status >= 300:
                raise RuntimeError(await response.text())
            return await response.json()

    async def async_claim_schedule(self, at):
        from homeassistant.helpers.aiohttp_client import async_get_clientsession
        try:
            async with async_get_clientsession(self.hass).post(
                f"{self.url}/api/schedule/claim",
                headers={**self.headers, "Content-Type": "application/json"},
                json={"at": at.isoformat(), **(
                    {"homeAssistantDay": await self.async_calendar_context(at.date().isoformat())}
                    if self.calendar_sensor else {}
                )},
                timeout=10,
            ) as response:
                if response.status >= 300:
                    detail = await response.text()
                    raise RuntimeError(
                        f"engine returned HTTP {response.status}: {detail or 'no detail returned'}"
                    )
                result = await response.json()
        except Exception as err:
            raise RuntimeError(f"Unable to claim the schedule at {at.isoformat()}: {err}") from err
        if result.get("due"):
            _LOGGER.info(
                "Schedule due at %s: slot=%s claimed=%s",
                at.isoformat(),
                result.get("slotKey"),
                result.get("claimed"),
            )
        return result

    async def async_complete_schedule(self, slot_key: str, status: str, message: str | None = None):
        from homeassistant.helpers.aiohttp_client import async_get_clientsession
        async with async_get_clientsession(self.hass).post(
            f"{self.url}/api/schedule/complete",
            headers={**self.headers, "Content-Type": "application/json"},
            json={"slotKey": slot_key, "status": status, "message": message},
            timeout=10,
        ) as response:
            if response.status >= 300:
                raise RuntimeError(await response.text())
        _LOGGER.info(
            "Schedule complete: slot=%s status=%s%s",
            slot_key,
            status,
            f" message={message}" if message else "",
        )

    async def async_stop(self, media_players: list[str]):
        await self.hass.services.async_call(
            "media_player",
            "media_stop",
            {"entity_id": media_players},
            blocking=True,
        )

    async def async_select_hymn(
        self,
        media_players: list[str],
        strategy: str = "random",
        fixed_asset_id: str | None = None,
        category_ids: list[str] | None = None,
        feast_ids: list[str] | None = None,
        offices: list[str] | None = None,
        seasons: list[str] | None = None,
        rank: str | None = None,
        canonical_hours: list[str] | None = None,
        seed: str | int | None = None,
        recent_exclusion: int | None = None,
        date_value: str | None = None,
    ):
        from homeassistant.helpers.aiohttp_client import async_get_clientsession
        payload = {"strategy": strategy, "useLitCal": True, "calendar": self.litcal_calendar}
        selected_date = date_value or dt_util.now().date().isoformat()
        if self.calendar_sensor:
            payload["date"] = selected_date
            payload["homeAssistantDay"] = await self.async_calendar_context(selected_date)
            if payload["homeAssistantDay"] is None:
                raise RuntimeError("Selected liturgical calendar is unavailable")
        if date_value is not None:
            payload["date"] = date_value
        if fixed_asset_id:
            payload["fixedAssetId"] = fixed_asset_id
        if category_ids is not None:
            payload["categoryIds"] = category_ids
        if feast_ids is not None:
            payload["feastIds"] = feast_ids
        if offices is not None:
            payload["offices"] = offices
        if seasons is not None:
            payload["seasons"] = seasons
        if rank:
            payload["rank"] = rank
        if canonical_hours is not None:
            payload["canonicalHours"] = canonical_hours
        if seed is not None:
            payload["seed"] = seed
        if recent_exclusion is not None:
            payload["recentExclusion"] = recent_exclusion
        try:
            async with async_get_clientsession(self.hass).post(
                f"{self.url}/api/hymns/select",
                headers=self.headers,
                json=payload,
                timeout=10,
            ) as response:
                if response.status >= 300:
                    detail = await response.text()
                    raise RuntimeError(
                        f"engine returned HTTP {response.status}: {detail or 'no detail returned'}"
                    )
                result = await response.json()
        except Exception as err:
            message = f"Could not select a hymn for {selected_date}: {err}"
            _LOGGER.error("Virtual Carillon %s", message)
            raise RuntimeError(message) from err
        asset = ((result.get("selection") or {}).get("asset") or {}).get("id")
        if not asset:
            day = result.get("day") or {}
            selected_date = day.get("date") or selected_date
            message = (
                f"could not select a hymn for {selected_date}. "
                "Check that the engine can reach LitCal and that the hymn library has eligible hymns."
            )
            _LOGGER.error("Virtual Carillon %s", message)
            raise RuntimeError(message)
        selection = result.get("selection") or {}
        _LOGGER.info(
            "Virtual Carillon selected hymn=%s matched_by=%s date=%s",
            asset,
            selection.get("matchedBy", "unknown"),
            (result.get("day") or {}).get("date", date_value or "today"),
        )
        await self.async_play(asset, media_players)

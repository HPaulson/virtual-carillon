"""Run an isolated Home Assistant smoke test with HA installed in the interpreter."""
import asyncio
from datetime import datetime
import os
from types import MappingProxyType
from pathlib import Path
import tempfile
from unittest.mock import patch

from homeassistant import auth, bootstrap, loader
from homeassistant.components.http import HomeAssistantHTTP
from homeassistant.components.media_source import async_resolve_media
from homeassistant.config_entries import ConfigEntries, ConfigEntry
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.setup import async_setup_component

DOMAIN = os.environ.get("CARILLON_TEST_DOMAIN", "virtual_carillon_native")
SOURCE = Path(os.environ.get("CARILLON_TEST_COMPONENT",
    str(Path(__file__).resolve().parents[1] / "custom_components" / DOMAIN)))


async def main():
    with tempfile.TemporaryDirectory(prefix="carillon-ha-") as directory:
        config = Path(directory)
        (config / "custom_components").mkdir()
        (config / "custom_components" / DOMAIN).symlink_to(SOURCE, target_is_directory=True)
        hass = HomeAssistant(directory)
        loader.async_setup(hass)
        hass.config_entries = ConfigEntries(hass, {})
        await bootstrap.async_load_base_functionality(hass)
        hass.auth = await auth.auth_manager_from_config(hass, [], [])
        try:
            assert await async_setup_component(hass, DOMAIN, {})
            if os.environ.get("CARILLON_TEST_MIGRATION"):
                entry = ConfigEntry(
                    version=1, minor_version=1, domain=DOMAIN, source="user",
                    discovery_keys=MappingProxyType({}), subentries_data=[],
                    title="Legacy", unique_id="http://example.invalid",
                    data={"url": "http://example.invalid"},
                    options={"schedule": {"enabled": False, "routines": []}},
                )
                await hass.config_entries.async_add(entry)
                assert entry.version == 2, entry.version
                assert entry.data["url"] == "http://example.invalid"
                assert entry.options["schedule"]["enabled"] is False
            else:
                flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
                assert flow["type"] == "form", flow
                result = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
                assert result["type"] == "create_entry", result
                entry = result["result"]
            await hass.async_block_till_done()
            assert DOMAIN in hass.data
            coordinator = next(iter(hass.data[DOMAIN].values()))
            assert len(coordinator.data["hymns"]) > 50
            resolved = await async_resolve_media(hass, f"media-source://{DOMAIN}/asset/test-bell", "media_player.test")
            assert resolved.url.startswith(f"/api/{DOMAIN}/audio/"), resolved
            assert "?token=" in resolved.url
            options = await hass.config_entries.options.async_init(entry.entry_id)
            assert options["type"] == "menu", options
            async def get_day(call):
                return {"day": {"event_key": "Annunciation", "name": "Annunciation of the Lord",
                                "grade": 6, "season": "LENT", "other_events": []}}

            hass.services.async_register("liturgical_calendar", "get_day", get_day,
                                         supports_response=SupportsResponse.ONLY)
            coordinator.calendar_sensor = "sensor.test_calendar"
            selected = await coordinator.async_choose({"strategy": "sequential"}, "2026-03-25")
            assert selected, "Calendar selection failed"
            coordinator.schedule = {
                "enabled": True, "routines": [{
                    "enabled": True, "trigger": {"time": "12:00", "weekdays": ["wed"]},
                    "actions": [{"type": "select_hymn", "mediaPlayers": ["media_player.test"]}]
                }]}
            at = datetime(2026, 3, 25, 12, 0)
            claim = await coordinator.async_claim_schedule(at)
            assert claim["claimed"] and claim["actions"][0]["durationSeconds"] > 0, claim
            assert not (await coordinator.async_claim_schedule(at)).get("claimed")
            await coordinator.async_complete_schedule(claim["slotKey"], "completed")
            print(f"HA smoke passed with {len(coordinator.data['hymns'])} hymns")
        finally:
            await hass.async_stop(force=True)


async def no_bind(self):
    """Keep the smoke test entirely in process."""


if __name__ == "__main__":
    with patch.object(HomeAssistantHTTP, "async_bind", no_bind):
        asyncio.run(main())

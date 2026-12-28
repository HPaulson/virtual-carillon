"""Run an isolated Home Assistant smoke test with HA installed in the interpreter."""
import asyncio
from datetime import datetime, timezone
import importlib
import os
from types import MappingProxyType, SimpleNamespace
from pathlib import Path
import tempfile
from unittest.mock import patch

from homeassistant import auth, bootstrap, loader
from homeassistant.components.http import HomeAssistantHTTP
from homeassistant.components.blueprint.models import Blueprint, BlueprintInputs
from homeassistant.components.blueprint.schemas import BLUEPRINT_SCHEMA
from homeassistant.components.automation.config import async_validate_config_item
from homeassistant.components.media_source import async_resolve_media
from homeassistant.config_entries import ConfigEntries, ConfigEntry
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.helpers.template import Template
from homeassistant.setup import async_setup_component
from homeassistant.util.yaml import load_yaml

DOMAIN = os.environ.get("CARILLON_TEST_DOMAIN", "virtual_carillon_native")
SOURCE = Path(os.environ.get("CARILLON_TEST_COMPONENT",
    str(Path(__file__).resolve().parents[1] / "custom_components" / DOMAIN)))


async def check_blueprints(hass):
    """Validate blueprint inputs and the substituted HA automation schemas."""
    folder = Path(__file__).resolve().parents[2] / "blueprints/automation/virtual_carillon"
    for path in sorted(folder.glob("*.yaml")):
        blueprint = Blueprint(load_yaml(str(path)), schema=BLUEPRINT_SCHEMA, expected_domain="automation")
        config = {"use_blueprint": {"path": str(path.name),
                                   "input": {"players": ["media_player.test"]}}}
        inputs = BlueprintInputs(blueprint, config)
        inputs.validate()
        expanded = inputs.async_substitute()
        assert await async_validate_config_item(hass, "automation", expanded), path
        if path.stem == "westminster":
            asset = expanded["actions"][-1]["data"]["asset"]
            template = Template(asset, hass)
            for hour in range(24):
                for minute in (0, 15, 30, 45):
                    at = datetime(2026, 12, 28, hour, minute, tzinfo=timezone.utc)
                    with patch("homeassistant.util.dt.now", return_value=at):
                        rendered = template.async_render()
                    expected = (f"westminster-hour-{hour % 12 or 12}" if minute == 0 else
                                {15: "westminster-quarter", 30: "westminster-half",
                                 45: "westminster-three-quarter"}[minute])
                    assert rendered == expected, (at, rendered, expected)
    assert len(list(folder.glob("*.yaml"))) == 3


def check_today_choices(hass):
    """Only enabled Today entities should be offered, including renamed ones."""
    flow = importlib.import_module(f"custom_components.{DOMAIN}.config_flow")
    entry = SimpleNamespace(entry_id="us", title="US", disabled_by=None)
    def entity(entity_id, unique_id, disabled=False):
        return SimpleNamespace(entity_id=entity_id, unique_id=unique_id, disabled=disabled,
                               domain="sensor", platform="liturgical_calendar")
    entities = [entity("sensor.renamed", "us_today"), entity("sensor.season", "us_season"),
                entity("sensor.disabled", "us_today", True)]
    with patch.object(hass.config_entries, "async_entries", return_value=[entry]), \
         patch.object(flow.er, "async_get", return_value=object()), \
         patch.object(flow.er, "async_entries_for_config_entry", return_value=entities):
        assert flow._today_choices(hass) == [
            {"value": "sensor.renamed", "label": "US Today (sensor.renamed)"}
        ]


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
            check_today_choices(hass)
            coordinator = next(iter(hass.data[DOMAIN].values()))
            assert len(coordinator.data["hymns"]) > 50
            resolved = await async_resolve_media(hass, f"media-source://{DOMAIN}/asset/test-bell", "media_player.test")
            assert resolved.url.startswith(f"/api/{DOMAIN}/audio/"), resolved
            assert "?token=" in resolved.url
            async def get_day(call):
                return {"day": {"event_key": "Annunciation", "name": "Annunciation of the Lord",
                                "grade": 6, "season": "LENT", "other_events": []}}

            hass.services.async_register("liturgical_calendar", "get_day", get_day,
                                         supports_response=SupportsResponse.ONLY)
            hass.states.async_set("sensor.test_calendar", "Annunciation")
            coordinator.calendar_sensor = "sensor.test_calendar"
            selected = await coordinator.async_choose({"strategy": "sequential"}, "2026-03-25")
            assert selected, "Calendar selection failed"
            options = await hass.config_entries.options.async_init(entry.entry_id)
            assert options["type"] == "form" and options["step_id"] == "settings", options
            result = await hass.config_entries.options.async_configure(
                options["flow_id"], {"verses": "5", "distance_profile": "half-mile"}
            )
            assert result["type"] == "create_entry", result
            assert entry.options["verses"] == 5
            await hass.async_block_till_done()
            await check_blueprints(hass)
            coordinator.calendar_sensor = "sensor.missing"
            await hass.services.async_call(
                DOMAIN, "select_hymn",
                {"entity_id": "media_player.test", "skip_if_unavailable": True},
                blocking=True,
            )
            assert entry.entry_id not in hass.data.get(f"{DOMAIN}_schedule_runners", {})
            print(f"HA smoke passed with {len(coordinator.data['hymns'])} hymns")
        finally:
            await hass.async_stop(force=True)


async def no_bind(self):
    """Keep the smoke test entirely in process."""


if __name__ == "__main__":
    with patch.object(HomeAssistantHTTP, "async_bind", no_bind):
        asyncio.run(main())

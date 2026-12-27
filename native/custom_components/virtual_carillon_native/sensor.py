from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import CarillonCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    async_add_entities([CarillonStatusSensor(hass.data[DOMAIN][entry.entry_id], entry.entry_id)])


class CarillonStatusSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_name = "Status"
    _attr_icon = "mdi:bell"

    def __init__(self, coordinator: CarillonCoordinator, entry_id: str):
        self.coordinator = coordinator
        self._attr_unique_id = f"{entry_id}_status"
        self._attr_device_info = {"identifiers": {(DOMAIN, entry_id)}, "name": "Virtual Carillon Native", "manufacturer": "Open Source"}
        coordinator.async_add_listener(self.async_write_ha_state)

    @property
    def native_value(self): return "online" if self.coordinator.last_update_success else "offline"
    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        return {
            "distance_profile": self.coordinator.distance_profile,
            "verses": self.coordinator.verses,
            "calendar_sensor": self.coordinator.calendar_sensor,
            "calendar_event_key": (data.get("liturgical_day") or {}).get("event_key"),
            "asset_count": len(data.get("assets", [])),
            "hymn_count": len(data.get("hymns", [])),
        }



def _compact_assets(assets: object) -> list[dict[str, object]]:
    if not isinstance(assets, list):
        return []
    return [
        {key: asset[key] for key in ("id", "name", "type") if key in asset}
        for asset in assets
        if isinstance(asset, dict) and asset.get("id")
    ]

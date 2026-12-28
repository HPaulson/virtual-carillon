from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er, selector

from .const import (
    CONF_CALENDAR_SENSOR, CONF_DISTANCE_PROFILE, CONF_VERSES,
    DEFAULT_DISTANCE_PROFILE, DOMAIN, DISTANCE_PROFILES,
)


def _today_choices(hass):
    """Return actual Today entities, including entities renamed in HA."""
    registry = er.async_get(hass)
    choices = []
    for entry in hass.config_entries.async_entries("liturgical_calendar"):
        if entry.disabled_by is not None:
            continue
        for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
            if (entity.platform == "liturgical_calendar"
                    and entity.domain == "sensor"
                    and entity.unique_id == f"{entry.entry_id}_today"
                    and not entity.disabled):
                choices.append({"value": entity.entity_id,
                                "label": f"{entry.title} Today ({entity.entity_id})"})
    return sorted(choices, key=lambda item: item["label"].casefold())


def _calendar_field(hass, current=None):
    choices = _today_choices(hass)
    values = {choice["value"] for choice in choices}
    field = vol.Optional(CONF_CALENDAR_SENSOR,
                         description={"suggested_value": current if current in values else None})
    return {field: selector.SelectSelector(selector.SelectSelectorConfig(
        options=choices, mode=selector.SelectSelectorMode.DROPDOWN
    ))} if choices else {}, values


def _length_selector(hass, entry):
    """Label passes with a reference duration from the bundled catalog."""
    coordinator = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    catalog = (coordinator.data or {}).get("catalog", {}) if coordinator else {}
    hymn = next((asset for asset in catalog.get("assets", [])
                 if asset["id"] == "holy-god-we-praise-thy-name"), {})
    durations = hymn.get("playbackSeconds", {})
    choices = []
    for count in range(1, 11):
        seconds = round(durations.get(str(count), 0))
        label = f"{count} pass" if count == 1 else f"{count} passes"
        if seconds:
            label += f" (about {seconds // 60}:{seconds % 60:02d})"
        choices.append({"value": str(count), "label": label})
    return selector.SelectSelector(selector.SelectSelectorConfig(
        options=choices, mode=selector.SelectSelectorMode.DROPDOWN
    ))


def _settings_fields(hass, entry, calendar, verses, distance):
    calendar_fields, _ = _calendar_field(hass, calendar)
    return {
        **calendar_fields,
        vol.Required(CONF_VERSES, default=str(verses)): _length_selector(hass, entry),
        vol.Required(CONF_DISTANCE_PROFILE, default=distance): selector.SelectSelector(
            selector.SelectSelectorConfig(options=[
                {"value": value, "label": value.replace("-", " ").title()}
                for value in DISTANCE_PROFILES
            ])
        ),
    }


class VirtualCarillonConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 2

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        return VirtualCarillonOptionsFlow()

    async def async_step_user(self, user_input=None):
        fields, valid = _calendar_field(self.hass)
        errors = {}
        if user_input is not None:
            if user_input.get(CONF_CALENDAR_SENSOR) and user_input[CONF_CALENDAR_SENSOR] not in valid:
                errors[CONF_CALENDAR_SENSOR] = "invalid_calendar"
            else:
                await self.async_set_unique_id("native")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="Virtual Carillon Native", data=user_input)
        return self.async_show_form(step_id="user", data_schema=vol.Schema(fields), errors=errors)


class VirtualCarillonOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        return await self.async_step_settings(user_input)

    async def async_step_settings(self, user_input=None):
        current = {**self.config_entry.data, **self.config_entry.options}
        _, valid = _calendar_field(self.hass, current.get(CONF_CALENDAR_SENSOR))
        errors = {}
        if user_input is not None:
            calendar = user_input.get(CONF_CALENDAR_SENSOR, current.get(CONF_CALENDAR_SENSOR) if not valid else None)
            if user_input.get(CONF_CALENDAR_SENSOR) and calendar not in valid:
                errors[CONF_CALENDAR_SENSOR] = "invalid_calendar"
            else:
                options = {**self.config_entry.options, **user_input,
                           CONF_CALENDAR_SENSOR: calendar,
                           CONF_VERSES: int(user_input[CONF_VERSES])}
                return self.async_create_entry(title="", data=options)
        return self.async_show_form(
            step_id="settings", errors=errors,
            data_schema=vol.Schema(_settings_fields(
                self.hass, self.config_entry, current.get(CONF_CALENDAR_SENSOR),
                current.get(CONF_VERSES, 1),
                current.get(CONF_DISTANCE_PROFILE, DEFAULT_DISTANCE_PROFILE),
            )),
        )

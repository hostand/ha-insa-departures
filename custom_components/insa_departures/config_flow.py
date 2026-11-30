"""Config flow: search a stop by name, pick it; options: filters and refresh."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import selector

from .api import InsaApi, InsaError
from .const import (
    CONF_DIRECTION,
    CONF_LINES,
    CONF_MAX_DEPARTURES,
    CONF_SCAN_SECONDS,
    CONF_STOP_ID,
    CONF_STOP_NAME,
    CONF_WALK_MINUTES,
    DEFAULT_MAX_DEPARTURES,
    DEFAULT_SCAN_SECONDS,
    DEFAULT_WALK_MINUTES,
    DOMAIN,
)


class InsaConfigFlow(ConfigFlow, domain=DOMAIN):
    """One entry per stop."""

    VERSION = 1

    def __init__(self) -> None:
        self._found: dict[str, str] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the stop name and look it up."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                stops = await InsaApi(async_get_clientsession(self.hass)).search_stops(user_input["query"])
            except InsaError:
                errors["base"] = "cannot_connect"
            else:
                if not stops:
                    errors["base"] = "no_stops"
                else:
                    self._found = {s.id: s.name for s in stops}
                    return await self.async_step_pick()
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required("query"): str}), errors=errors
        )

    async def async_step_pick(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose one of the stops found."""
        if user_input is not None:
            stop_id = user_input[CONF_STOP_ID]
            await self.async_set_unique_id(stop_id)
            self._abort_if_unique_id_configured()
            name = self._found[stop_id]
            return self.async_create_entry(title=name, data={CONF_STOP_ID: stop_id, CONF_STOP_NAME: name})
        options = [selector.SelectOptionDict(value=k, label=v) for k, v in self._found.items()]
        return self.async_show_form(
            step_id="pick",
            data_schema=vol.Schema(
                {vol.Required(CONF_STOP_ID): selector.SelectSelector(selector.SelectSelectorConfig(options=options, mode=selector.SelectSelectorMode.LIST))}
            ),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return InsaOptionsFlow()


class InsaOptionsFlow(OptionsFlow):
    """Filters (lines, direction), how many departures, walking time and refresh interval."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        o = self.config_entry.options
        num = lambda lo, hi, unit=None: selector.NumberSelector(  # noqa: E731
            selector.NumberSelectorConfig(min=lo, max=hi, step=1, mode=selector.NumberSelectorMode.BOX, unit_of_measurement=unit)
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_LINES, description={"suggested_value": o.get(CONF_LINES, "")}): str,
                    vol.Optional(CONF_DIRECTION, description={"suggested_value": o.get(CONF_DIRECTION, "")}): str,
                    vol.Required(CONF_MAX_DEPARTURES, default=o.get(CONF_MAX_DEPARTURES, DEFAULT_MAX_DEPARTURES)): num(1, 30),
                    vol.Required(CONF_WALK_MINUTES, default=o.get(CONF_WALK_MINUTES, DEFAULT_WALK_MINUTES)): num(0, 60, "min"),
                    vol.Required(CONF_SCAN_SECONDS, default=o.get(CONF_SCAN_SECONDS, DEFAULT_SCAN_SECONDS)): num(60, 900, "s"),
                }
            ),
        )

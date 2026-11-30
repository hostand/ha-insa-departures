"""Polls the departure board of one stop."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import Departure, InsaApi, InsaError
from .const import (
    CONF_DIRECTION,
    CONF_LINES,
    CONF_MAX_DEPARTURES,
    CONF_SCAN_SECONDS,
    CONF_STOP_ID,
    CONF_WALK_MINUTES,
    DEFAULT_MAX_DEPARTURES,
    DEFAULT_SCAN_SECONDS,
    DEFAULT_WALK_MINUTES,
    DOMAIN,
    WINDOW_MINUTES,
)

_LOGGER = logging.getLogger(__name__)


class InsaCoordinator(DataUpdateCoordinator[list[Departure]]):
    """Next departures of the configured stop, after the line / direction filters."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.api = InsaApi(async_get_clientsession(hass))
        opts = {**entry.data, **entry.options}
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.data[CONF_STOP_ID]}",
            update_interval=timedelta(seconds=int(opts.get(CONF_SCAN_SECONDS, DEFAULT_SCAN_SECONDS))),
        )

    def _opt(self, key, default=None):
        return {**self.entry.data, **self.entry.options}.get(key, default)

    async def _async_update_data(self) -> list[Departure]:
        max_n = int(self._opt(CONF_MAX_DEPARTURES, DEFAULT_MAX_DEPARTURES))
        walk = int(self._opt(CONF_WALK_MINUTES, DEFAULT_WALK_MINUTES))
        lines = {x.strip().lower() for x in str(self._opt(CONF_LINES, "") or "").split(",") if x.strip()}
        direction = str(self._opt(CONF_DIRECTION, "") or "").strip().lower()
        now = dt_util.now()
        try:
            # ask for more than needed: the filters below may drop some
            deps = await self.api.departures(self._opt(CONF_STOP_ID), now, WINDOW_MINUTES, max(max_n * 4, 30))
        except InsaError as err:
            raise UpdateFailed(f"INSA: {err}") from err
        limit = now + timedelta(minutes=walk)
        out = [
            d
            for d in deps
            if d.expected >= limit
            and (not lines or d.line.lower() in lines or d.name.lower() in lines)
            and (not direction or direction in d.direction.lower())
        ]
        return out[:max_n]

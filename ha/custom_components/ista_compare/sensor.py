"""One sensor: your heating as a % of ista's average comparable user. Reads the core ista_ecotrend coordinator's data, no network."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntryState

from .calc import compute

_LOGGER = logging.getLogger(__name__)
SCAN_INTERVAL = timedelta(hours=1)
ATTRS = ("monthly", "you_12m", "avg_12m", "latest_month", "latest_you_kwh", "latest_avg_kwh")


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    async_add_entities([IstaHeatingVsAverage(hass)], True)  # update now, not an hour after start


class IstaHeatingVsAverage(SensorEntity):
    _attr_should_poll = True
    _attr_name = "ista heating vs average"
    _attr_unique_id = "ista_compare_heating_vs_average"
    _attr_native_unit_of_measurement = "%"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:scale-balance"

    def __init__(self, hass) -> None:
        self.hass = hass
        self._warned = False

    async def async_update(self) -> None:
        # re-resolved every time: the core entry may reload or load after us
        entries = [e for e in self.hass.config_entries.async_entries("ista_ecotrend") if e.state is ConfigEntryState.LOADED]
        coord = getattr(entries[0], "runtime_data", None) if entries else None
        data = getattr(coord, "data", None)
        units = list(data.values()) if isinstance(data, dict) else []
        if not units:
            self._attr_available = False
            if not self._warned:
                _LOGGER.warning("ista_compare: no data from the ista_ecotrend integration (not loaded yet, or its internals changed)")
                self._warned = True
            return
        # shortcut: only the first consumption unit, extend if the account ever has several flats
        res = compute(units[0])
        self._warned = False
        self._attr_available = True
        self._attr_native_value = res["pct_of_avg"]
        self._attr_extra_state_attributes = {k: res[k] for k in ATTRS}

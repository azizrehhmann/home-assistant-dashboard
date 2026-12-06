"""Rabot Energy account (unofficial): electricity cost, Abschlag and settlement sensors."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import RabotCoordinator

RabotConfigEntry = ConfigEntry[RabotCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: RabotConfigEntry) -> bool:
    entry.runtime_data = RabotCoordinator(hass, entry)
    await entry.runtime_data.async_config_entry_first_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.SENSOR])
    return True


async def async_unload_entry(hass: HomeAssistant, entry: RabotConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, [Platform.SENSOR])

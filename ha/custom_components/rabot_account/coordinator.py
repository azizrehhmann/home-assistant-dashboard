from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import ApiError, AuthError, RabotApi
from .calc import compute
from .const import CONF_CONTRACT_ID, CONF_CONTRACT_NUMBER, DOMAIN

_LOGGER = logging.getLogger(__name__)


class RabotCoordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=timedelta(hours=6))
        self.api = RabotApi(async_get_clientsession(hass), entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD])

    async def _async_update_data(self) -> dict:
        d = self.config_entry.data
        try:
            metering = await self.api.metering(d[CONF_CONTRACT_ID])
            billing = await self.api.billing(d[CONF_CONTRACT_NUMBER])
        except AuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except ApiError as err:
            raise UpdateFailed(str(err)) from err
        if billing.get("isInvoicingServiceUnavailable"):
            raise UpdateFailed("Rabot invoicing service unavailable")  # better unavailable than wrong money values
        return compute(metering, billing, dt_util.now().date())

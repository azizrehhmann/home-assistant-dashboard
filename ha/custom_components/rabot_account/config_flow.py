from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import ApiError, AuthError, RabotApi
from .const import CONF_CONTRACT_ID, CONF_CONTRACT_NUMBER, DOMAIN

_LOGGER = logging.getLogger(__name__)

PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
SCHEMA = vol.Schema({vol.Required(CONF_EMAIL): TextSelector(TextSelectorConfig(type=TextSelectorType.EMAIL)), vol.Required(CONF_PASSWORD): PASSWORD})


class RabotConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._creds: dict[str, str] = {}
        self._contracts: dict[str, dict] = {}

    async def _contracts_for(self, email: str, password: str) -> tuple[dict[str, dict], str | None]:
        try:
            api = RabotApi(async_get_clientsession(self.hass), email, password)
            contracts = await api.contracts()
        except AuthError:
            return {}, "invalid_auth"
        except ApiError as err:
            _LOGGER.warning("Rabot login/contract check failed: %s", err)
            return {}, "cannot_connect"
        return ({c["id"]: c for c in contracts}, None) if contracts else ({}, "no_contract")

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input:
            self._contracts, err = await self._contracts_for(user_input[CONF_EMAIL], user_input[CONF_PASSWORD])
            if not err:
                self._creds = user_input
                if len(self._contracts) == 1:
                    return await self._create(next(iter(self._contracts)))
                return await self.async_step_contract()
            errors["base"] = err
        return self.async_show_form(step_id="user", data_schema=SCHEMA, errors=errors)

    async def async_step_contract(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input:
            return await self._create(user_input[CONF_CONTRACT_ID])
        options = {i: f"{c['contractNumber']} ({c.get('tariffType', '')})" for i, c in self._contracts.items()}
        return self.async_show_form(step_id="contract", data_schema=vol.Schema({vol.Required(CONF_CONTRACT_ID): vol.In(options)}))

    async def _create(self, contract_id: str) -> ConfigFlowResult:
        c = self._contracts[contract_id]
        await self.async_set_unique_id(contract_id)
        self._abort_if_unique_id_configured()
        # contract number only goes into entry data (never into entity ids); the title is generic
        return self.async_create_entry(
            title="Rabot Energy",
            data={**self._creds, CONF_CONTRACT_ID: contract_id, CONF_CONTRACT_NUMBER: c["contractNumber"], "tariff_type": c.get("tariffType")},
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input:
            _, err = await self._contracts_for(entry.data[CONF_EMAIL], user_input[CONF_PASSWORD])
            if not err:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_PASSWORD: user_input[CONF_PASSWORD]})
            errors["base"] = err
        return self.async_show_form(step_id="reauth_confirm", data_schema=vol.Schema({vol.Required(CONF_PASSWORD): PASSWORD}), errors=errors)

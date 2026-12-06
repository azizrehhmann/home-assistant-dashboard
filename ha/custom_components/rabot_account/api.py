"""Unofficial Rabot customer API (reverse-engineered from the web portal; may change without notice)."""
from __future__ import annotations

import asyncio

import aiohttp

LOGIN_URL = "https://kundenportal.rabot.energy/api/login"
BASE = "https://api.rabot-charge.de/api/prosumer"
TIMEOUT = aiohttp.ClientTimeout(total=30)


class ApiError(Exception):
    """Network or unexpected response."""


class AuthError(ApiError):
    """Bad credentials or session that cannot be renewed."""


class RabotApi:
    def __init__(self, session: aiohttp.ClientSession, email: str, password: str) -> None:
        self._session, self._email, self._password = session, email, password
        self._token: str | None = None

    async def _send(self, method: str, url: str, **kw):
        try:
            async with self._session.request(method, url, timeout=TIMEOUT, **kw) as r:
                if r.status in (401, 403):
                    raise AuthError(f"HTTP {r.status}")
                if r.status >= 400:
                    raise ApiError(f"HTTP {r.status}")
                return await r.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise ApiError(str(err)) from err

    async def login(self) -> None:
        # the portal's own client wraps the body in {"data": ...} and asks for text/plain
        data = await self._send("POST", LOGIN_URL, json={"data": {"login": self._email, "password": self._password}},
                                headers={"Accept": "text/plain"})
        if not data.get("success") or not data.get("sessionToken"):
            raise AuthError("login refused")
        self._token = data["sessionToken"]

    async def _get(self, path: str):
        for attempt in (0, 1):
            if not self._token:
                await self.login()
            try:
                return await self._send("GET", BASE + path, headers={"Authorization": f"Bearer {self._token}", "Accept": "application/json"})
            except AuthError:
                self._token = None  # expired session: log in again once, then give up
                if attempt:
                    raise

    async def contracts(self) -> list[dict]:
        return (await self._get("/v2/contract/list?contractStatus=active")).get("contracts", [])

    async def metering(self, contract_id: str) -> dict:
        return await self._get(f"/contract/{contract_id}/metering/history")

    async def billing(self, contract_number: str) -> dict:
        return await self._get(f"/v2/contract/{contract_number}/billing/history?includeCostBreakdown=true&includeInvoiceEvents=false")

"""Einrichtung: ein Klick, keine Eingaben – die App ist auf demselben Gerät.

Die Einstellungen (Standby, Infos unter der Uhr) stehen auf der Seite „HA-Droid“ in der Seitenleiste.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components import onboarding
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import DOMAIN
from .services import CONF_ASK


class PocketConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="HA-Droid", data={CONF_ASK: True})
        return self.async_show_form(step_id="user")

    async def async_step_zeroconf(self, discovery_info: Any) -> ConfigFlowResult:
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        # Neue Installation: gleich dabei, ohne Nachfrage. Später (z. B. bewusst entfernt) nur noch als Vorschlag.
        if not onboarding.async_is_onboarded(self.hass):
            return self.async_create_entry(title="HA-Droid", data={CONF_ASK: True})   # danach einmal fragen: services.py
        return await self.async_step_user()

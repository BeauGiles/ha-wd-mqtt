"""Config flow for Weather Display MQTT."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_NAME

from .const import (
    CONF_PREFIX,
    CONF_TEMPERATURE_UNIT,
    DEFAULT_NAME,
    DEFAULT_PREFIX,
    DOMAIN,
)


class WeatherDisplayConfigFlow(ConfigFlow, domain=DOMAIN):
    """Ask for the topic prefix, device name and temperature unit."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the only step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            prefix = user_input[CONF_PREFIX].strip().strip("/")
            if not prefix or "+" in prefix or "#" in prefix:
                errors[CONF_PREFIX] = "invalid_prefix"
            else:
                await self.async_set_unique_id(prefix)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input[CONF_NAME],
                    data={**user_input, CONF_PREFIX: prefix},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PREFIX, default=DEFAULT_PREFIX): str,
                    vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
                    vol.Required(CONF_TEMPERATURE_UNIT, default="°C"): vol.In(
                        ["°C", "°F"]
                    ),
                }
            ),
            errors=errors,
        )

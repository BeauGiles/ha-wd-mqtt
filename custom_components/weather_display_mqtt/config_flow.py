"""Config flow for Weather Display MQTT."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_NAME

from .const import (
    CONF_PREFIX,
    CONF_STATION_ID,
    CONF_TEMPERATURE_UNIT,
    DEFAULT_NAME,
    DEFAULT_PREFIX,
    DOMAIN,
)


def _clean(user_input: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """Tidy the form values and report anything invalid."""
    prefix = user_input[CONF_PREFIX].strip().strip("/")
    station = user_input.get(CONF_STATION_ID, "").strip().upper()
    errors: dict[str, str] = {}
    if not prefix or "+" in prefix or "#" in prefix:
        errors[CONF_PREFIX] = "invalid_prefix"
    if station and not (station.isascii() and station.isalnum()):
        errors[CONF_STATION_ID] = "invalid_station_id"
    return {**user_input, CONF_PREFIX: prefix, CONF_STATION_ID: station}, errors


def _title(data: Mapping[str, Any]) -> str:
    return " ".join(filter(None, (data[CONF_NAME], data[CONF_STATION_ID])))


def _schema(values: Mapping[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_PREFIX, default=values.get(CONF_PREFIX, DEFAULT_PREFIX)
            ): str,
            vol.Required(CONF_NAME, default=values.get(CONF_NAME, DEFAULT_NAME)): str,
            # A suggestion, not a default, so the field can be cleared.
            vol.Optional(
                CONF_STATION_ID,
                description={"suggested_value": values.get(CONF_STATION_ID, "")},
            ): str,
            vol.Required(
                CONF_TEMPERATURE_UNIT,
                default=values.get(CONF_TEMPERATURE_UNIT, "°C"),
            ): vol.In(["°C", "°F"]),
        }
    )


class WeatherDisplayConfigFlow(ConfigFlow, domain=DOMAIN):
    """Ask for the prefix, name, station ID and temperature unit."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Set up a new station."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data, errors = _clean(user_input)
            if not errors:
                await self.async_set_unique_id(data[CONF_PREFIX])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=_title(data), data=data)

        return self.async_show_form(
            step_id="user", data_schema=_schema(user_input or {}), errors=errors
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change an existing station."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data, errors = _clean(user_input)
            if not errors:
                prefix = data[CONF_PREFIX]
                other = self.hass.config_entries.async_entry_for_domain_unique_id(
                    DOMAIN, prefix
                )
                if other and other.entry_id != entry.entry_id:
                    return self.async_abort(reason="already_configured")
                return self.async_update_reload_and_abort(
                    entry, unique_id=prefix, title=_title(data), data=data
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_schema(user_input or entry.data),
            errors=errors,
        )

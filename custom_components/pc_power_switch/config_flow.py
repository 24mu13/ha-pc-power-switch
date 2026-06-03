"""Config flow for PC Power Switch."""

from __future__ import annotations

import ipaddress
import re
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.const import CONF_HOST, CONF_MAC, CONF_NAME
from homeassistant.core import callback

from .const import (
    CONF_BROADCAST_ADDRESS,
    CONF_KNOWN_HOSTS_PATH,
    CONF_POLL_INTERVAL,
    CONF_SSH_KEY_PATH,
    CONF_SSH_PORT,
    CONF_SSH_USER,
    CONF_STRICT_HOST_KEY_CHECKING,
    CONF_SUSPEND_COMMAND,
    DEFAULT_NAME,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_SSH_PORT,
    DEFAULT_SUSPEND_COMMAND,
    DOMAIN,
)

MAC_RE = re.compile(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$")


def _is_valid_host(host: str) -> bool:
    """Validate host value as IP or hostname."""
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return bool(host and len(host) <= 255)


class PcPowerSwitchConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for PC Power Switch."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            mac = user_input[CONF_MAC].strip()

            if not _is_valid_host(host):
                errors[CONF_HOST] = "cannot_connect"
            elif not MAC_RE.match(mac):
                errors[CONF_MAC] = "invalid_mac"
            else:
                await self.async_set_unique_id(host)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=user_input[CONF_NAME], data=user_input)

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_MAC): str,
                vol.Optional(CONF_BROADCAST_ADDRESS, default=""): str,
                vol.Required(CONF_SSH_USER): str,
                vol.Required(CONF_SSH_PORT, default=DEFAULT_SSH_PORT): int,
                vol.Required(CONF_SSH_KEY_PATH, default="/config/.ssh/id_ed25519"): str,
                vol.Required(CONF_KNOWN_HOSTS_PATH, default="/config/.ssh/known_hosts"): str,
                vol.Required(CONF_SUSPEND_COMMAND, default=DEFAULT_SUSPEND_COMMAND): str,
                vol.Required(CONF_POLL_INTERVAL, default=DEFAULT_POLL_INTERVAL): vol.All(
                    int, vol.Range(min=5, max=300)
                ),
                vol.Required(CONF_STRICT_HOST_KEY_CHECKING, default=True): bool,
            }
        )

        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Get the options flow for this handler."""
        return PcPowerSwitchOptionsFlow(config_entry)


class PcPowerSwitchOptionsFlow(OptionsFlow):
    """Handle options flow."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self.config_entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        """Manage options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current_poll = self.config_entry.options.get(
            CONF_POLL_INTERVAL,
            self.config_entry.data.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL),
        )
        current_strict = self.config_entry.options.get(
            CONF_STRICT_HOST_KEY_CHECKING,
            self.config_entry.data.get(CONF_STRICT_HOST_KEY_CHECKING, True),
        )

        schema = vol.Schema(
            {
                vol.Required(CONF_POLL_INTERVAL, default=current_poll): vol.All(
                    int, vol.Range(min=5, max=300)
                ),
                vol.Required(CONF_STRICT_HOST_KEY_CHECKING, default=current_strict): bool,
            }
        )

        return self.async_show_form(step_id="init", data_schema=schema)

"""Data coordinator for PC Power Switch."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any

import asyncssh
from icmplib import ping
from wakeonlan import send_magic_packet

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_MAC, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_BROADCAST_ADDRESS,
    CONF_KNOWN_HOSTS_PATH,
    CONF_POLL_INTERVAL,
    CONF_SSH_KEY_PATH,
    CONF_SSH_PORT,
    CONF_SSH_USER,
    CONF_STRICT_HOST_KEY_CHECKING,
    CONF_SUSPEND_COMMAND,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


class PcPowerCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator for PC online/offline state and actions."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry

        poll_interval = entry.options.get(CONF_POLL_INTERVAL, entry.data[CONF_POLL_INTERVAL])

        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(seconds=poll_interval),
        )

    @property
    def host(self) -> str:
        return self.entry.data[CONF_HOST]

    @property
    def mac(self) -> str:
        return self.entry.data[CONF_MAC]

    @property
    def name(self) -> str:
        return self.entry.data[CONF_NAME]

    @property
    def broadcast_address(self) -> str | None:
        value = self.entry.data.get(CONF_BROADCAST_ADDRESS, "").strip()
        return value or None

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch latest online/offline state via ICMP."""

        def _ping_host() -> bool:
            result = ping(self.host, count=1, timeout=1, privileged=False)
            return result.is_alive

        try:
            online = await self.hass.async_add_executor_job(_ping_host)
            return {"online": online}
        except Exception as err:
            raise UpdateFailed(f"Failed to ping host {self.host}: {err}") from err

    async def async_wake(self) -> None:
        """Send a magic packet to wake the host."""

        def _send_packet() -> None:
            if self.broadcast_address:
                send_magic_packet(self.mac, ip_address=self.broadcast_address)
            else:
                send_magic_packet(self.mac)

        await self.hass.async_add_executor_job(_send_packet)
        await asyncio.sleep(2)
        await self.async_request_refresh()

    async def async_suspend(self) -> None:
        """Run remote suspend command over SSH."""
        user = self.entry.data[CONF_SSH_USER]
        port = self.entry.data[CONF_SSH_PORT]
        key_path = self.entry.data[CONF_SSH_KEY_PATH]
        known_hosts_path = self.entry.data[CONF_KNOWN_HOSTS_PATH]
        command = self.entry.data[CONF_SUSPEND_COMMAND]
        strict_host_key_checking = self.entry.options.get(
            CONF_STRICT_HOST_KEY_CHECKING,
            self.entry.data[CONF_STRICT_HOST_KEY_CHECKING],
        )

        known_hosts: str | None
        if strict_host_key_checking:
            known_hosts = known_hosts_path
        else:
            known_hosts = None

        try:
            async with asyncssh.connect(
                self.host,
                username=user,
                port=port,
                client_keys=[key_path],
                known_hosts=known_hosts,
            ) as conn:
                result = await conn.run(command, check=False)
                if result.exit_status != 0:
                    raise UpdateFailed(
                        f"Suspend command failed with exit status {result.exit_status}: {result.stderr.strip()}"
                    )
        except (OSError, asyncssh.Error) as err:
            raise UpdateFailed(f"SSH suspend failed for host {self.host}: {err}") from err

        await asyncio.sleep(2)
        await self.async_request_refresh()

"""Switch platform for PC Power Switch."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DATA_COORDINATOR, DOMAIN
from .coordinator import PcPowerCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up switch entities from config entry."""
    coordinator: PcPowerCoordinator = hass.data[DOMAIN][entry.entry_id][DATA_COORDINATOR]
    async_add_entities([PcPowerSwitchEntity(coordinator, entry)])


class PcPowerSwitchEntity(CoordinatorEntity[PcPowerCoordinator], SwitchEntity):
    """Single switch that controls power state of a remote PC."""

    _attr_icon = "mdi:desktop-tower"

    def __init__(self, coordinator: PcPowerCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_name = entry.data[CONF_NAME]
        self._attr_unique_id = f"{entry.entry_id}_pc_power"

    @property
    def is_on(self) -> bool:
        """Return true when the host is online."""
        return bool(self.coordinator.data and self.coordinator.data.get("online"))

    @property
    def available(self) -> bool:
        """Return entity availability."""
        return self.coordinator.last_update_success

    @property
    def device_info(self) -> DeviceInfo:
        """Return info for the parent device."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._entry.data[CONF_NAME],
            manufacturer="Custom",
            model="Linux PC",
        )

    async def async_turn_on(self, **kwargs) -> None:
        """Wake the remote PC."""
        await self.coordinator.async_wake()

    async def async_turn_off(self, **kwargs) -> None:
        """Suspend the remote PC."""
        await self.coordinator.async_suspend()

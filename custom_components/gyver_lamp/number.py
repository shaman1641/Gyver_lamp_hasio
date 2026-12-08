"""Number platform for Gyver Lamp MQTT - speed and scale controls."""
import logging
from typing import Any

from homeassistant.components import mqtt
from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.device_registry import DeviceInfo

from .const import DOMAIN, EFFECT_LIST

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Gyver Lamp number entities."""
    chip_id = entry.data["command_topic"].split("/")[-2]
    
    speed = GyverLampSpeed(
        hass,
        entry.data["name"],
        entry.data["command_topic"],
        entry.data["state_topic"],
        entry.entry_id,
        chip_id,
    )
    
    scale = GyverLampScale(
        hass,
        entry.data["name"],
        entry.data["command_topic"],
        entry.data["state_topic"],
        entry.entry_id,
        chip_id,
    )
    
    async_add_entities([speed, scale])


class GyverLampSpeed(NumberEntity):
    """Speed control for Gyver Lamp (1-255), инвертировано в UI."""

    _attr_has_entity_name = True
    _attr_name = "Скорость"
    _attr_native_min_value = 1
    _attr_native_max_value = 255
    _attr_native_step = 1
    _attr_native_value = 252  # 256 - 4 = 252 (инвертированное начальное значение)
    _attr_mode = NumberMode.SLIDER
    _attr_should_poll = False

    def __init__(
        self,
        hass: HomeAssistant,
        name: str,
        command_topic: str,
        state_topic: str,
        entry_id: str,
        chip_id: str,
    ) -> None:
        """Initialize the speed control."""
        self.hass = hass
        self._command_topic = command_topic
        self._state_topic = state_topic
        self._attr_unique_id = f"gyver_lamp_{chip_id}_speed"

    async def async_added_to_hass(self) -> None:
        """Run when entity about to be added to hass."""
        await super().async_added_to_hass()
        await mqtt.async_subscribe(
            self.hass, self._state_topic, self._on_mqtt_message
        )

    @callback
    def _on_mqtt_message(self, msg: mqtt.models.ReceiveMessage) -> None:
        """Handle incoming MQTT messages."""
        payload = msg.payload
        
        if not payload.startswith("CURR "):
            return

        parts = payload.split()
        if len(parts) < 10:
            return

        try:
            speed = int(parts[3])
            # ИНВЕРСИЯ: отображаем обратное значение
            self._attr_native_value = 256 - speed
            self.async_write_ha_state()
        except (IndexError, ValueError) as err:
            _LOGGER.warning("Failed to parse speed: %s", err)

    async def async_set_native_value(self, value: float) -> None:
        """Set the speed value."""
        # ИНВЕРСИЯ: инвертируем перед отправкой
        speed = int(256 - value)
        speed = max(1, min(255, speed))
        await mqtt.async_publish(
            self.hass, self._command_topic, f"SPD{speed}"
        )
        self._attr_native_value = int(value)
        self.async_write_ha_state()

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        chip_id = self._attr_unique_id.replace("gyver_lamp_", "").replace("_speed", "")
        return DeviceInfo(
            identifiers={(DOMAIN, f"gyver_lamp_{chip_id}")},
            name=self._command_topic.split("/")[-2],
            manufacturer="AlexGyver",
            model="LED Matrix Lamp",
        )
class GyverLampScale(NumberEntity):
    """Scale control for Gyver Lamp (1-100)."""

    _attr_has_entity_name = True
    _attr_name = "Масштаб"
    _attr_native_min_value = 1
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_value = 50
    _attr_mode = NumberMode.SLIDER
    _attr_should_poll = False

    def __init__(
        self,
        hass: HomeAssistant,
        name: str,
        command_topic: str,
        state_topic: str,
        entry_id: str,
        chip_id: str,
    ) -> None:
        """Initialize the scale control."""
        self.hass = hass
        self._command_topic = command_topic
        self._state_topic = state_topic
        self._attr_unique_id = f"gyver_lamp_{chip_id}_scale"

    async def async_added_to_hass(self) -> None:
        """Run when entity about to be added to hass."""
        await super().async_added_to_hass()
        await mqtt.async_subscribe(
            self.hass, self._state_topic, self._on_mqtt_message
        )

    @callback
    def _on_mqtt_message(self, msg: mqtt.models.ReceiveMessage) -> None:
        """Handle incoming MQTT messages."""
        payload = msg.payload
        
        if not payload.startswith("CURR "):
            return

        parts = payload.split()
        if len(parts) < 10:
            return

        try:
            scale = int(parts[4])
            self._attr_native_value = scale
            self.async_write_ha_state()
        except (IndexError, ValueError) as err:
            _LOGGER.warning("Failed to parse scale: %s", err)

    async def async_set_native_value(self, value: float) -> None:
        """Set the scale value."""
        scale = int(value)
        scale = max(1, min(100, scale))
        await mqtt.async_publish(
            self.hass, self._command_topic, f"SCA{scale}"
        )
        self._attr_native_value = scale
        self.async_write_ha_state()

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        chip_id = self._attr_unique_id.replace("gyver_lamp_", "").replace("_scale", "")
        return DeviceInfo(
            identifiers={(DOMAIN, f"gyver_lamp_{chip_id}")},
            name=self._command_topic.split("/")[-2],
            manufacturer="AlexGyver",
            model="LED Matrix Lamp",
        )

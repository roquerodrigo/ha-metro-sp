"""Plataforma de sensor do metro_sp."""

from typing import TYPE_CHECKING

from homeassistant.core import callback

from .line_sensor import MetroSPLineSensor

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from ..models import MetroSPConfigEntry

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 -- parte da assinatura que o Home Assistant chama
    entry: MetroSPConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Cria um sensor por linha, inclusive para linhas que surgirem depois."""
    coordinator = entry.runtime_data.coordinator
    known_line_codes: set[int] = set()

    @callback
    def _async_add_new_line_sensors() -> None:
        new_line_codes = set(coordinator.data) - known_line_codes
        if not new_line_codes:
            return
        known_line_codes.update(new_line_codes)
        async_add_entities(
            MetroSPLineSensor(coordinator, code) for code in sorted(new_line_codes)
        )

    _async_add_new_line_sensors()
    entry.async_on_unload(coordinator.async_add_listener(_async_add_new_line_sensors))

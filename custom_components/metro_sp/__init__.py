"""Integração Metrô SP para o Home Assistant."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from homeassistant.const import Platform
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.loader import async_get_loaded_integration

from .api import MetroSPApiClient
from .card import MetroSPCardRegistration
from .coordinator import MetroSPDataUpdateCoordinator
from .data import MetroSPData

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import MetroSPConfigEntry

PLATFORMS: list[Platform] = [Platform.SENSOR]

_LEGACY_UNIQUE_ID_PATTERN = re.compile(r"^sensor\.metro_sp_linha_(\d+)_.+_operacao$")


async def _async_migrate_legacy_unique_ids(
    hass: HomeAssistant,
    entry: MetroSPConfigEntry,
) -> None:
    """
    Reescreve os unique ids legados para o formato com escopo da entry.

    O formato legado embutia o entity_id e o slug da cor da linha; uma cor
    renomeada na origem mudava o unique id e deixava a entidade órfã.
    """

    def _migrate(registry_entry: er.RegistryEntry) -> dict[str, str] | None:
        match = _LEGACY_UNIQUE_ID_PATTERN.match(registry_entry.unique_id)
        if match is None:
            return None
        return {"new_unique_id": f"{entry.entry_id}_{match.group(1)}_operation"}

    await er.async_migrate_entries(hass, entry.entry_id, _migrate)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MetroSPConfigEntry,
) -> bool:
    """Configura o Metrô SP a partir de uma config entry."""
    integration = async_get_loaded_integration(hass, entry.domain)

    await MetroSPCardRegistration(hass).async_register(str(integration.version))

    coordinator = MetroSPDataUpdateCoordinator(hass=hass)
    entry.runtime_data = MetroSPData(
        client=MetroSPApiClient(session=async_get_clientsession(hass)),
        integration=integration,
        coordinator=coordinator,
    )

    await coordinator.async_config_entry_first_refresh()

    await _async_migrate_legacy_unique_ids(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: MetroSPConfigEntry,
) -> bool:
    """Trata o unload de uma entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(
    hass: HomeAssistant,
    entry: MetroSPConfigEntry,  # noqa: ARG001 -- parte da assinatura que o Home Assistant chama
) -> None:
    """Desfaz o registro do card."""
    await MetroSPCardRegistration(hass).async_remove()

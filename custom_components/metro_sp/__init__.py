"""Integração Metrô SP para o Home Assistant."""

from typing import TYPE_CHECKING

from homeassistant.const import Platform
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.loader import async_get_loaded_integration

from .api import MetroSPApiClient
from .card import MetroSPCardRegistration
from .coordinators import MetroSPLinesCoordinator
from .migrations import async_migrate_legacy_unique_ids
from .models import MetroSPData

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import MetroSPConfigEntry

PLATFORMS: tuple[Platform, ...] = (Platform.SENSOR,)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MetroSPConfigEntry,
) -> bool:
    """Configura o Metrô SP a partir de uma config entry."""
    integration = async_get_loaded_integration(hass, entry.domain)
    await MetroSPCardRegistration(hass).async_register(str(integration.version))

    coordinator = MetroSPLinesCoordinator(
        hass=hass,
        config_entry=entry,
        client=MetroSPApiClient(async_get_clientsession(hass)),
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = MetroSPData(coordinator=coordinator)

    await async_migrate_legacy_unique_ids(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: MetroSPConfigEntry,
) -> bool:
    """Descarrega uma config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(
    hass: HomeAssistant,
    entry: MetroSPConfigEntry,  # noqa: ARG001 -- parte da assinatura que o Home Assistant chama
) -> None:
    """Remove o card dos recursos de dashboard."""
    await MetroSPCardRegistration(hass).async_remove()

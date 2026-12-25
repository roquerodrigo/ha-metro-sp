"""Migração dos unique ids que embutiam o entity_id."""

import re
from typing import TYPE_CHECKING

from homeassistant.helpers import entity_registry as er

from ..const import LOGGER

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from ..models import MetroSPConfigEntry

_LEGACY_UNIQUE_ID_PATTERN = re.compile(r"^sensor\.metro_sp_linha_(\d+)_.+_operacao$")


async def async_migrate_legacy_unique_ids(
    hass: HomeAssistant,
    entry: MetroSPConfigEntry,
) -> None:
    """
    Reescreve os unique ids legados para o formato com escopo da entry.

    O formato legado embutia o entity_id e o slug da cor da linha; uma cor
    renomeada na origem mudava o unique id e deixava a entidade órfã. Por isso uma
    linha pode ter mais de um id legado: só o primeiro é reescrito, e os demais
    ficam como estão, porque dois registros não podem ter o mesmo unique id.
    """
    registry = er.async_get(hass)

    def _migrate(registry_entry: er.RegistryEntry) -> dict[str, str] | None:
        match = _LEGACY_UNIQUE_ID_PATTERN.match(registry_entry.unique_id)
        if match is None:
            return None
        unique_id = f"{entry.entry_id}_{match.group(1)}_operation"
        if registry.async_get_entity_id(
            registry_entry.domain, registry_entry.platform, unique_id
        ):
            LOGGER.debug("Kept the legacy unique id of %s", registry_entry.entity_id)
            return None
        return {"new_unique_id": unique_id}

    await er.async_migrate_entries(hass, entry.entry_id, _migrate)

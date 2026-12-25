"""Migração dos unique ids que embutiam o entity_id."""

import re
from typing import TYPE_CHECKING

from homeassistant.helpers import entity_registry as er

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
    renomeada na origem mudava o unique id e deixava a entidade órfã.
    """

    def _migrate(registry_entry: er.RegistryEntry) -> dict[str, str] | None:
        match = _LEGACY_UNIQUE_ID_PATTERN.match(registry_entry.unique_id)
        if match is None:
            return None
        return {"new_unique_id": f"{entry.entry_id}_{match.group(1)}_operation"}

    await er.async_migrate_entries(hass, entry.entry_id, _migrate)

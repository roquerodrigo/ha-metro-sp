"""Diagnósticos do metro_sp."""

from dataclasses import asdict
from typing import TYPE_CHECKING

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntryState

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import MetroSPConfigEntry, MetroSPDiagnosticsPayload

# A API não tem autenticação e a entry não guarda nada; a primeira chave
# sensível que surgir entra aqui.
TO_REDACT: frozenset[str] = frozenset()


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,  # noqa: ARG001 -- parte da assinatura que o Home Assistant chama
    entry: MetroSPConfigEntry,
) -> MetroSPDiagnosticsPayload:
    """Devolve os diagnósticos sem o título da entry, que o usuário pode editar."""
    # O runtime_data não existe numa entry que falhou ao carregar.
    is_loaded = entry.state is ConfigEntryState.LOADED
    return {
        "entry": {
            "version": entry.version,
            "domain": entry.domain,
            "data": async_redact_data(entry.data, TO_REDACT),
            "options": async_redact_data(entry.options, TO_REDACT),
        },
        "coordinator_data": {
            code: asdict(line)
            for code, line in entry.runtime_data.coordinator.data.items()
        }
        if is_loaded
        else None,
    }

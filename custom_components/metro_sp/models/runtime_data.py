"""Dados de execução guardados na config entry."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

    from ..coordinators import MetroSPLinesCoordinator


@dataclass(frozen=True, slots=True)
class MetroSPData:
    """O que uma entry carregada do Metrô SP guarda."""

    coordinator: MetroSPLinesCoordinator


type MetroSPConfigEntry = ConfigEntry[MetroSPData]

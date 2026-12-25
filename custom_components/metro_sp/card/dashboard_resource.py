"""Recurso de dashboard do Lovelace."""

from typing import TypedDict


class MetroSPDashboardResource(TypedDict):
    """Recurso de dashboard como armazenado pela coleção de recursos do Lovelace."""

    id: str
    url: str

"""Linha da rede metroferroviária."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MetroSPLine:
    """Situação de uma linha, no texto que a API publica."""

    code: int
    color_name: str | None
    color_hex: str | None
    status_code: str | None
    status_label: str | None
    status_color: str | None
    description: str | None

"""Atributos de estado do sensor de uma linha."""

from typing import TypedDict


class MetroSPLineAttributes(TypedDict):
    """Atributos de estado do sensor de uma linha."""

    status_code: str | None
    status_color: str | None
    color_name: str | None
    color_hex: str | None
    line_code: int
    description: str | None

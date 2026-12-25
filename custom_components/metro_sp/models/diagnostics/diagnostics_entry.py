"""Seção da entry no arquivo de diagnóstico."""

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from ..json_types import JsonObject


class MetroSPDiagnosticsEntry(TypedDict):
    """Seção da entry no arquivo de diagnóstico."""

    version: int
    domain: str
    data: JsonObject
    options: JsonObject

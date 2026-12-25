"""Conteúdo do arquivo de diagnóstico."""

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ..json_types import JsonObject
    from .diagnostics_entry import MetroSPDiagnosticsEntry


class MetroSPDiagnosticsPayload(TypedDict):
    """Conteúdo do arquivo de diagnóstico."""

    entry: MetroSPDiagnosticsEntry
    coordinator_data: Mapping[int, JsonObject] | None

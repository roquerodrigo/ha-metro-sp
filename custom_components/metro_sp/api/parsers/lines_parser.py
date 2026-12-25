"""Parser da resposta de /lines."""

from collections.abc import Mapping
from typing import TYPE_CHECKING

from ...const import LOGGER
from ...models import MetroSPLine
from ..exceptions import MetroSPApiClientError

if TYPE_CHECKING:
    from ...models import JsonObject, JsonValue


def parse_lines(payload: JsonValue) -> list[MetroSPLine]:
    """
    Devolve as linhas de uma resposta da API.

    Um defeito em uma linha não derruba as outras: um campo ausente ou de outro
    tipo vira ``None``, e um item sem código é ignorado. Uma lista vazia é uma
    resposta válida, em que a API deixou de listar todas as linhas.
    """
    items = payload.get("Data") if isinstance(payload, Mapping) else None
    if not isinstance(items, list):
        msg = "Failed to parse lines: no list of lines"
        raise MetroSPApiClientError(msg)
    mistyped_fields: set[str] = set()
    lines = [
        line
        for item in items
        if (line := _parse_line(item, mistyped_fields)) is not None
    ]
    if items and not lines:
        msg = "Failed to parse lines: no line has a numeric Code"
        raise MetroSPApiClientError(msg)
    if skipped := len(items) - len(lines):
        LOGGER.debug("Skipped %d lines without a numeric Code", skipped)
    if mistyped_fields:
        LOGGER.debug("Ignored fields that are not text: %s", sorted(mistyped_fields))
    return lines


def _parse_line(item: JsonValue, mistyped_fields: set[str]) -> MetroSPLine | None:
    if not isinstance(item, Mapping):
        return None
    code = item.get("Code")
    if not isinstance(code, int) or isinstance(code, bool):
        return None
    color_name = _text(item, "ColorName", mistyped_fields)
    return MetroSPLine(
        code=code,
        # A CPTM envia o nome em maiúsculas (DIAMANTE); o Metrô, não (Azul).
        color_name=None if color_name is None else color_name.title(),
        color_hex=_text(item, "ColorHex", mistyped_fields),
        status_code=_text(item, "StatusCode", mistyped_fields),
        status_label=_text(item, "StatusLabel", mistyped_fields),
        status_color=_text(item, "StatusColor", mistyped_fields),
        description=_text(item, "Description", mistyped_fields),
    )


def _text(item: JsonObject, key: str, mistyped_fields: set[str]) -> str | None:
    """Devolve um texto do item; a API usa vazio e nulo para "sem valor"."""
    value = item.get(key)
    if not isinstance(value, str | None):
        mistyped_fields.add(key)
        return None
    return value or None

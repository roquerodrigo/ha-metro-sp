"""Sensor da situação de uma linha."""

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.util import slugify

from ..const import DOMAIN, STATIC_URL_PREFIX
from ..entities import MetroSPEntity

if TYPE_CHECKING:
    from ..coordinators import MetroSPLinesCoordinator
    from ..models import MetroSPLine, MetroSPLineAttributes

_DEFAULT_OPERATOR = "Metrô SP / CPTM"

_LINE_OPERATORS: dict[int, str] = {
    1: "Metrô SP",
    2: "Metrô SP",
    3: "Metrô SP",
    4: "ViaQuatro",
    5: "ViaMobilidade",
    6: "Linha Uni",
    7: "TIC Trens",
    8: "ViaMobilidade",
    9: "ViaMobilidade",
    10: "CPTM",
    11: "Trivia Trens",
    12: "Trivia Trens",
    13: "Trivia Trens",
    15: "Metrô SP",
    17: "ViaMobilidade",
}


class MetroSPLineSensor(MetroSPEntity, SensorEntity):
    """Situação de uma única linha do Metrô SP / CPTM."""

    _attr_translation_key = "operation"
    _attr_icon = "mdi:subway"

    def __init__(self, coordinator: MetroSPLinesCoordinator, line_code: int) -> None:
        """Inicializa o sensor de uma linha presente na última consulta."""
        super().__init__(coordinator)
        self._line_code = line_code
        # O entity_id precisa ser definido no __init__ — o HA o lê como
        # suggested_object_id antes de a entidade ser registrada.
        color_slug = slugify(self._line.color_name)
        parts = ("metro_sp_linha", str(line_code), color_slug, "operacao")
        self.entity_id = f"sensor.{'_'.join(filter(None, parts))}"

    @property
    def unique_id(self) -> str:
        """Devolve o unique id derivado da entry e do código da linha."""
        return f"{self.coordinator.config_entry.entry_id}_{self._line_code}_operation"

    @property
    def device_info(self) -> DeviceInfo:
        """Devolve o device da linha; o manufacturer é a operadora dela."""
        entry_id = self.coordinator.config_entry.entry_id
        color_name = self._line.color_name
        name = f"Linha {self._line_code}"
        return DeviceInfo(
            identifiers={(DOMAIN, f"{entry_id}_{self._line_code}")},
            name=name if color_name is None else f"{name} - {color_name}",
            manufacturer=_LINE_OPERATORS.get(self._line_code, _DEFAULT_OPERATOR),
        )

    @property
    def available(self) -> bool:
        """Fica indisponível enquanto a API de origem deixa de listar esta linha."""
        return super().available and self._line_code in self.coordinator.data

    @property
    def entity_picture(self) -> str:
        """Devolve a imagem estática local desta linha."""
        return f"{STATIC_URL_PREFIX}/linha_{self._line_code}.png"

    @property
    def native_value(self) -> str | None:
        """Devolve a situação no texto que a API publica."""
        return self._line.status_label

    @property
    def extra_state_attributes(self) -> MetroSPLineAttributes:
        """
        Devolve os atributos extras de estado.

        ``description`` carrega o texto de ocorrência da origem (ou a situação
        como fallback) — fica fora do estado para que o limite de 255 caracteres
        do HA não derrube o valor para ``unknown``.
        """
        line = self._line
        return {
            "status_code": line.status_code,
            "status_color": line.status_color,
            "color_name": line.color_name,
            "color_hex": line.color_hex,
            "line_code": line.code,
            "description": line.description or line.status_label,
        }

    @property
    def _line(self) -> MetroSPLine:
        """Devolve a linha; só é lida enquanto ``available`` garante que ela existe."""
        return self.coordinator.data[self._line_code]

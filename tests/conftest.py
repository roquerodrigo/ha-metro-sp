from typing import TYPE_CHECKING

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.metro_sp.const import DOMAIN

if TYPE_CHECKING:
    from collections.abc import Callable, Generator

LINES_URL = "https://fde-proximotrem-prd-hhbqdtdzdyhtgxhr.a01.azurefd.net/api/v1/lines"
LINE_1 = {
    "Code": 1,
    "ColorName": "Azul",
    "ColorHex": "#0455A1",
    "Line": "1",
    "StatusCode": "OperacaoNormal",
    "StatusLabel": "Operação Normal",
    "StatusColor": "verde",
    "Description": "Linha operando normalmente.",
}
LINE_8 = {
    "Code": 8,
    "ColorName": "DIAMANTE",
    "ColorHex": "#97A098",
    "Line": "8",
    "StatusCode": "VelocidadeReduzida",
    "StatusLabel": "Velocidade Reduzida",
    "StatusColor": "amarelo",
    "Description": None,
}


@pytest.fixture(autouse=True)
def fail_on_deprecated_usage(caplog) -> Generator:
    yield
    assert not [
        record.getMessage()
        for phase in ("setup", "call")
        for record in caplog.get_records(phase)
        if record.name == "homeassistant.helpers.frame"
    ]


@pytest.fixture
def answer(aioclient_mock) -> Callable:
    """Define o que a API responde daqui em diante; começa com duas linhas."""

    def _answer(**response) -> None:
        aioclient_mock.clear_requests()
        aioclient_mock.get(LINES_URL, **response)

    _answer(json={"Data": [LINE_1, LINE_8]})
    return _answer


@pytest.fixture
def config_entry(hass) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="Metrô SP", data={})
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
async def loaded_entry(hass, config_entry, answer) -> MockConfigEntry:
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry


@pytest.fixture
def poll(hass, freezer, loaded_entry) -> Callable:
    """Consulta a API de novo, com o relógio adiantado."""

    async def _poll(seconds: float = 60) -> None:
        freezer.tick(seconds)
        await loaded_entry.runtime_data.coordinator.async_refresh()
        await hass.async_block_till_done()

    return _poll

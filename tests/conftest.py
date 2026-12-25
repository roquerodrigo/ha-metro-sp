from __future__ import annotations

import copy
from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, patch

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

SAMPLE_LINES = [
    {
        "Code": 1,
        "ColorName": "Azul",
        "ColorHex": "#0455A1",
        "Line": "1",
        "StatusCode": "OperacaoNormal",
        "StatusLabel": "Operação Normal",
        "StatusColor": "#00FF00",
        "Description": "Linha operando normalmente.",
    },
    {
        "Code": 3,
        "ColorName": "Vermelha",
        "ColorHex": "#EE372F",
        "Line": "3",
        "StatusCode": "VelocidadeReduzida",
        "StatusLabel": "Velocidade Reduzida",
        "StatusColor": "#FFFF00",
        "Description": "",
    },
]


@pytest.fixture
def sample_lines() -> list[dict]:
    return copy.deepcopy(SAMPLE_LINES)


@pytest.fixture
def sample_data(sample_lines: list[dict]) -> dict[int, dict]:
    return {line["Code"]: line for line in sample_lines}


@pytest.fixture
def mock_api_client(sample_lines: list[dict]) -> Generator:
    with patch("custom_components.metro_sp.MetroSPApiClient") as mock_class:
        instance = mock_class.return_value
        instance.async_get_lines = AsyncMock(return_value=sample_lines)
        yield instance


@pytest.fixture
async def setup_integration(hass, mock_api_client):
    from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, UrlManager

    # O metro_sp registra o card Lovelace como recurso de dashboard e recorre
    # ao add_extra_js_url quando o storage do Lovelace não está disponível. O
    # componente frontend completo não pode ser configurado neste harness
    # mínimo, então só é criado o store em que o add_extra_js_url escreve (o
    # frontend faz o mesmo no setup).
    hass.data.setdefault(DATA_EXTRA_MODULE_URL, UrlManager(lambda *_: None, []))

    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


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

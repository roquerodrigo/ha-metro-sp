"""
Contrato com as instalações existentes.

Nada aqui pode mudar sem uma migração: são identificadores guardados nos registros
do Home Assistant, atributos lidos por automações e URLs guardadas nos dashboards.
"""

from http import HTTPStatus

import pytest
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry

SENSOR_1 = "sensor.metro_sp_linha_1_azul_operacao"
SENSOR_8 = "sensor.metro_sp_linha_8_diamante_operacao"


@pytest.fixture
async def existing_entry(hass, answer):
    """Entry criada por uma versão anterior, com o recurso do card já guardado."""
    assert await async_setup_component(hass, "lovelace", {})
    resources = hass.data[LOVELACE_DATA].resources
    await resources.async_load()
    await resources.async_create_item(
        {"res_type": "module", "url": "/metro_sp/metro-card.js?v=2.5.0"}
    )
    entry = MockConfigEntry(
        domain="metro_sp", title="Metrô SP", data={}, unique_id="metro_sp", version=1
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_the_entry_still_loads(existing_entry):
    assert existing_entry.state is ConfigEntryState.LOADED
    assert existing_entry.version == 1
    assert existing_entry.unique_id == "metro_sp"
    assert existing_entry.data == {}


async def test_entities_keep_their_identity(hass, existing_entry):
    entities = er.async_entries_for_config_entry(
        er.async_get(hass), existing_entry.entry_id
    )
    assert {
        (entity.entity_id, entity.unique_id, entity.translation_key)
        for entity in entities
    } == {
        (SENSOR_1, f"{existing_entry.entry_id}_1_operation", "operation"),
        (SENSOR_8, f"{existing_entry.entry_id}_8_operation", "operation"),
    }


async def test_devices_keep_their_identity(hass, existing_entry):
    devices = dr.async_entries_for_config_entry(
        dr.async_get(hass), existing_entry.entry_id
    )
    entry_id = existing_entry.entry_id
    assert {
        (*device.identifiers, device.name, device.manufacturer) for device in devices
    } == {
        (("metro_sp", f"{entry_id}_1"), "Linha 1 - Azul", "Metrô SP"),
        (("metro_sp", f"{entry_id}_8"), "Linha 8 - Diamante", "ViaMobilidade"),
    }


@pytest.mark.parametrize(
    ("entity_id", "value", "attributes"),
    [
        (
            SENSOR_1,
            "Operação Normal",
            {
                "attribution": "Dados fornecidos pelo Metrô SP / CPTM",
                "color_hex": "#0455A1",
                "color_name": "Azul",
                "description": "Linha operando normalmente.",
                "entity_picture": "/metro_sp/linha_1.png",
                "friendly_name": "Linha 1 - Azul Operation",
                "line_code": 1,
                "status_code": "OperacaoNormal",
                "status_color": "verde",
            },
        ),
        (
            SENSOR_8,
            "Velocidade Reduzida",
            {
                "attribution": "Dados fornecidos pelo Metrô SP / CPTM",
                "color_hex": "#97A098",
                "color_name": "Diamante",
                "description": "Velocidade Reduzida",
                "entity_picture": "/metro_sp/linha_8.png",
                "friendly_name": "Linha 8 - Diamante Operation",
                "line_code": 8,
                "status_code": "VelocidadeReduzida",
                "status_color": "amarelo",
            },
        ),
    ],
)
async def test_state_and_attributes(hass, existing_entry, entity_id, value, attributes):
    state = hass.states.get(entity_id)
    assert state.state == value
    # O ícone é apresentação: quem o fornece é o frontend, não o contrato.
    assert {k: v for k, v in state.attributes.items() if k != "icon"} == attributes


async def test_the_stored_card_resource_is_reused(hass, existing_entry):
    [resource] = hass.data[LOVELACE_DATA].resources.async_items()
    assert resource["type"] == "module"
    assert resource["url"].startswith("/metro_sp/metro-card.js?v=")


@pytest.mark.parametrize("name", ["metro-card.js", "linha_1.png", "linha_17.png"])
async def test_static_files_keep_their_urls(hass_client_no_auth, existing_entry, name):
    client = await hass_client_no_auth()
    response = await client.get(f"/metro_sp/{name}")
    assert response.status == HTTPStatus.OK

import logging
import re
from pathlib import Path

import pytest
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.helpers import device_registry as dr

from custom_components.metro_sp.sensor import line_sensor

from ..conftest import LINE_1, LINE_8

SENSOR_1 = "sensor.metro_sp_linha_1_azul_operacao"
SENSOR_8 = "sensor.metro_sp_linha_8_diamante_operacao"


async def test_a_line_that_disappears_and_returns(hass, poll, answer):
    answer(json={"Data": [LINE_1]})
    await poll()
    assert hass.states.get(SENSOR_8).state == STATE_UNAVAILABLE
    assert hass.states.get(SENSOR_1).state == "Operação Normal"

    answer(json={"Data": [LINE_1, LINE_8]})
    await poll()
    assert hass.states.get(SENSOR_8).state == "Velocidade Reduzida"


async def test_every_line_disappears_from_an_empty_list(
    hass, loaded_entry, poll, answer
):
    answer(json={"Data": []})
    await poll()
    assert loaded_entry.runtime_data.coordinator.last_update_success
    assert hass.states.get(SENSOR_1).state == STATE_UNAVAILABLE
    assert hass.states.get(SENSOR_8).state == STATE_UNAVAILABLE


async def test_a_new_line_is_added_without_a_reload(hass, poll, answer):
    new_line = {**LINE_1, "Code": 4, "ColorName": "Amarela"}
    answer(json={"Data": [LINE_1, LINE_8, new_line]})
    await poll()
    assert hass.states.get("sensor.metro_sp_linha_4_amarela_operacao") is not None
    assert len(hass.states.async_all("sensor")) == 3


async def test_a_known_line_is_added_only_once(hass, poll, answer, caplog):
    answer(json={"Data": [LINE_1, {**LINE_8, "StatusLabel": "Operação Normal"}]})
    await poll()
    assert hass.states.get(SENSOR_8).state == "Operação Normal"
    assert not [r for r in caplog.records if r.levelno >= logging.ERROR]


async def test_unload_stops_waiting_for_new_lines(hass, loaded_entry):
    coordinator = loaded_entry.runtime_data.coordinator
    assert coordinator._listeners
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert not coordinator._listeners


async def test_lines_missing_from_the_first_refresh_are_added_later(
    hass, config_entry, answer
):
    answer(json={"Data": []})
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    assert not hass.states.async_all("sensor")

    answer(json={"Data": [LINE_1]})
    await config_entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(SENSOR_1).state == "Operação Normal"


async def test_a_line_without_status_is_unknown(hass, poll, answer):
    answer(json={"Data": [{**LINE_1, "StatusLabel": None, "Description": None}]})
    await poll()
    state = hass.states.get(SENSOR_1)
    assert state.state == STATE_UNKNOWN
    assert state.attributes["description"] is None


async def test_a_line_without_color(hass, config_entry, answer):
    answer(json={"Data": [{**LINE_1, "ColorName": None}]})
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.metro_sp_linha_1_operacao") is not None
    [device] = dr.async_entries_for_config_entry(
        dr.async_get(hass), config_entry.entry_id
    )
    assert device.name == "Linha 1"


async def test_a_description_longer_than_a_state_is_kept(hass, poll, answer):
    description = "x" * 600
    answer(json={"Data": [{**LINE_1, "Description": description}]})
    await poll()
    assert hass.states.get(SENSOR_1).attributes["description"] == description


@pytest.mark.parametrize(
    ("code", "operator"),
    [
        (4, "ViaQuatro"),
        (10, "CPTM"),
        (11, "Trivia Trens"),
        (99, "Metrô SP / CPTM"),
    ],
)
async def test_the_manufacturer_is_the_operator(
    hass, config_entry, answer, code, operator
):
    answer(json={"Data": [{**LINE_1, "Code": code}]})
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    [device] = dr.async_entries_for_config_entry(
        dr.async_get(hass), config_entry.entry_id
    )
    assert device.manufacturer == operator


def test_every_known_line_has_a_picture():
    www = Path(line_sensor.__file__).parent.parent / "www"
    pictures = {int(re.sub(r"\D", "", path.stem)) for path in www.glob("linha_*.png")}
    assert pictures == set(line_sensor._LINE_OPERATORS)

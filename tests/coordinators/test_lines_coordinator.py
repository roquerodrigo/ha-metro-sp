import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.metro_sp.api import MetroSPApiClient
from custom_components.metro_sp.coordinators import MetroSPLinesCoordinator

from ..conftest import LINE_1, LINE_8

SENSOR_1 = "sensor.metro_sp_linha_1_azul_operacao"
FAILURES = pytest.mark.parametrize(
    "failure",
    [
        {"exc": TimeoutError()},
        {"status": 503},
        {"json": {"Message": "Internal error"}},
        {"json": {"Data": [{"Line": "1"}]}},
    ],
)


@FAILURES
async def test_a_short_outage_keeps_the_last_lines(hass, poll, answer, failure):
    answer(**failure)
    await poll()
    assert hass.states.get(SENSOR_1).state == "Operação Normal"
    await poll(299)
    assert hass.states.get(SENSOR_1).state == "Operação Normal"


@FAILURES
async def test_a_long_outage_ends_on_the_next_successful_poll(
    hass, poll, answer, failure
):
    answer(**failure)
    await poll()
    await poll(300)
    assert hass.states.get(SENSOR_1).state == STATE_UNAVAILABLE

    answer(json={"Data": [LINE_1, LINE_8]})
    await poll()
    assert hass.states.get(SENSOR_1).state == "Operação Normal"

    answer(**failure)
    await poll()
    assert hass.states.get(SENSOR_1).state == "Operação Normal"


async def test_a_long_outage_is_reported_translated(loaded_entry, poll, answer):
    answer(exc=TimeoutError())
    await poll()
    await poll(300)
    error = loaded_entry.runtime_data.coordinator.last_exception
    assert error.translation_domain == "metro_sp"
    assert error.translation_key == "update_failed"
    assert error.translation_placeholders == {
        "error": "Failed to fetch /lines: no answer in 10 s"
    }


async def test_the_coordinator_belongs_to_the_entry_it_receives(hass, config_entry):
    client = MetroSPApiClient(async_get_clientsession(hass))
    coordinator = MetroSPLinesCoordinator(hass, config_entry, client)
    assert coordinator.config_entry is config_entry


async def test_the_api_is_polled_every_minute(
    hass, freezer, loaded_entry, aioclient_mock
):
    before = aioclient_mock.call_count
    for seconds, calls in ((58, 0), (3, 1)):
        freezer.tick(seconds)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        assert aioclient_mock.call_count == before + calls


@FAILURES
async def test_setup_recovers_from_a_failed_first_refresh(
    hass, config_entry, answer, failure
):
    answer(**failure)
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY

    answer(json={"Data": [LINE_1]})
    await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(SENSOR_1).state == "Operação Normal"

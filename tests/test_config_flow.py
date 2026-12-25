import aiohttp
import pytest
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.const import EVENT_HOMEASSISTANT_CLOSE
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.metro_sp.const import DOMAIN

from .conftest import LINE_1


async def _start(hass):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )


async def _confirm(hass, flow):
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    await hass.async_block_till_done()
    return result


async def test_confirming_creates_the_entry(hass, answer):
    flow = await _start(hass)
    assert flow["type"] is FlowResultType.FORM
    assert flow["step_id"] == "user"
    result = await _confirm(hass, flow)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Metrô SP"
    assert result["data"] == {}
    assert result["result"].state is ConfigEntryState.LOADED


@pytest.mark.parametrize(
    ("failure", "error"),
    [
        ({"exc": TimeoutError()}, "connection"),
        ({"exc": aiohttp.ServerDisconnectedError()}, "connection"),
        ({"status": 503}, "connection"),
        ({"json": {"Message": "Internal error"}}, "unknown"),
    ],
)
async def test_the_flow_recovers_from_an_error(hass, answer, failure, error):
    flow = await _start(hass)
    answer(**failure)
    result = await _confirm(hass, flow)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}

    answer(json={"Data": [LINE_1]})
    result = await _confirm(hass, flow)
    assert result["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.parametrize("unique_id", [None, "metro_sp"])
async def test_only_one_entry_is_allowed(hass, config_entry, unique_id):
    hass.config_entries.async_update_entry(config_entry, unique_id=unique_id)
    result = await _start(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_validation_leaves_no_session_behind(hass, answer):
    """Uma sessão própria ficaria aberta até o Home Assistant encerrar."""
    async_get_clientsession(hass)
    open_sessions = hass.bus.async_listeners()[EVENT_HOMEASSISTANT_CLOSE]
    flow = await _start(hass)
    answer(exc=TimeoutError())
    await _confirm(hass, flow)
    assert hass.bus.async_listeners()[EVENT_HOMEASSISTANT_CLOSE] == open_sessions

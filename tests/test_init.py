from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE


async def test_unload(hass, loaded_entry):
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert loaded_entry.state is ConfigEntryState.NOT_LOADED
    states = hass.states.async_all("sensor")
    assert {state.state for state in states} == {STATE_UNAVAILABLE}


async def test_reload(hass, loaded_entry):
    assert await hass.config_entries.async_reload(loaded_entry.entry_id)
    await hass.async_block_till_done()
    assert loaded_entry.state is ConfigEntryState.LOADED
    states = hass.states.async_all("sensor")
    assert {state.state for state in states} == {
        "Operação Normal",
        "Velocidade Reduzida",
    }

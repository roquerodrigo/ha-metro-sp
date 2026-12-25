import json

from custom_components.metro_sp.diagnostics import async_get_config_entry_diagnostics


async def test_diagnostics_hold_the_lines_and_no_title(hass, loaded_entry):
    hass.config_entries.async_update_entry(loaded_entry, title="Jane Doe")
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["entry"] == {
        "version": 1,
        "domain": "metro_sp",
        "data": {},
        "options": {},
    }
    assert diagnostics["coordinator_data"].keys() == {1, 8}
    assert diagnostics["coordinator_data"][8] == {
        "code": 8,
        "color_name": "Diamante",
        "color_hex": "#97A098",
        "status_code": "VelocidadeReduzida",
        "status_label": "Velocidade Reduzida",
        "status_color": "amarelo",
        "description": None,
    }
    assert "Jane Doe" not in json.dumps(diagnostics)


async def test_diagnostics_of_an_entry_that_failed_to_load(hass, config_entry, answer):
    answer(status=503)
    await hass.config_entries.async_setup(config_entry.entry_id)
    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)
    assert diagnostics["coordinator_data"] is None

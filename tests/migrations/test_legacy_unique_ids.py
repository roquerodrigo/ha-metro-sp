import pytest
from homeassistant.helpers import entity_registry as er


@pytest.mark.parametrize(
    ("stored", "suffix"),
    [
        ("sensor.metro_sp_linha_1_azul_operacao", "_1_operation"),
        ("sensor.metro_sp_linha_1_nome_antigo_operacao", "_1_operation"),
    ],
)
async def test_a_legacy_unique_id_is_rewritten(
    hass, config_entry, answer, stored, suffix
):
    registry = er.async_get(hass)
    legacy = registry.async_get_or_create(
        "sensor",
        "metro_sp",
        stored,
        config_entry=config_entry,
        suggested_object_id="linha_favorita",
    )

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    migrated = registry.async_get(legacy.entity_id)
    assert migrated.unique_id == f"{config_entry.entry_id}{suffix}"
    assert hass.states.get(legacy.entity_id).state == "Operação Normal"


@pytest.mark.parametrize("already_migrated", [False, True])
async def test_only_one_entity_of_a_line_is_rewritten(
    hass, config_entry, answer, already_migrated
):
    current = f"{config_entry.entry_id}_1_operation"
    stored = [
        "sensor.metro_sp_linha_1_azul_operacao",
        "sensor.metro_sp_linha_1_nome_antigo_operacao",
    ]
    if already_migrated:
        stored.append(current)
    registry = er.async_get(hass)
    entities = [
        registry.async_get_or_create(
            "sensor", "metro_sp", unique_id, config_entry=config_entry
        )
        for unique_id in stored
    ]

    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    after = [registry.async_get(entity.entity_id).unique_id for entity in entities]
    assert after == (stored if already_migrated else [current, stored[1]])


async def test_a_current_unique_id_is_left_alone(hass, loaded_entry):
    registry = er.async_get(hass)
    before = {entity.id: entity.unique_id for entity in registry.entities.values()}
    await hass.config_entries.async_reload(loaded_entry.entry_id)
    assert {e.id: e.unique_id for e in registry.entities.values()} == before

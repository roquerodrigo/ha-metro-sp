import json
from pathlib import Path

import pytest
from homeassistant.helpers import entity_registry as er

TRANSLATIONS_DIR = (
    Path(__file__).parent.parent / "custom_components" / "metro_sp" / "translations"
)


def _flatten_keys(data, prefix=""):
    keys = set()
    if isinstance(data, dict):
        for k, v in data.items():
            full = f"{prefix}.{k}" if prefix else k
            if isinstance(v, dict):
                keys |= _flatten_keys(v, full)
            else:
                keys.add(full)
    return keys


def _translation_files():
    return sorted(TRANSLATIONS_DIR.glob("*.json"))


def _key_sets():
    return {
        f.stem: _flatten_keys(json.loads(f.read_text(encoding="utf-8")))
        for f in _translation_files()
    }


def test_translations_directory_has_at_least_two_locales():
    assert len(_translation_files()) >= 2


def test_en_locale_exists():
    assert (TRANSLATIONS_DIR / "en.json").exists()


@pytest.mark.parametrize("locale", [f.stem for f in _translation_files()])
def test_translation_locale_matches_en_keys(locale):
    sets = _key_sets()
    reference = sets["en"]
    other = sets[locale]
    missing = reference - other
    extra = other - reference
    assert not missing, f"{locale}.json is missing keys: {sorted(missing)}"
    assert not extra, f"{locale}.json has unexpected keys: {sorted(extra)}"


async def test_entity_translation_keys_and_authored_names_agree(hass, loaded_entry):
    """
    Toda chave que uma entidade pede existe no en.json, e vice-versa.

    As chaves vêm do registro porque o Home Assistant transforma o
    `_attr_translation_key` em property: lido da classe, ele é um descriptor.
    """
    requested = {
        (entity.domain, entity.translation_key)
        for entity in er.async_entries_for_config_entry(
            er.async_get(hass), loaded_entry.entry_id
        )
    }
    english = json.loads((TRANSLATIONS_DIR / "en.json").read_text(encoding="utf-8"))
    assert requested == {
        (platform, key) for platform, keys in english["entity"].items() for key in keys
    }


def test_no_empty_translation_values():
    for path in _translation_files():
        data = json.loads(path.read_text(encoding="utf-8"))
        for key in _flatten_keys(data):
            value = data
            for part in key.split("."):
                value = value[part]
            assert value, f"{path.name} has empty value for {key}"

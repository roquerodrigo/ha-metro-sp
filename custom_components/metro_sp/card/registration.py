"""Registro do card Lovelace embutido no frontend."""

import hashlib
from pathlib import Path
from typing import TYPE_CHECKING, cast

from homeassistant.components.frontend import (
    DATA_EXTRA_MODULE_URL,
    add_extra_js_url,
    remove_extra_js_url,
)
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.components.lovelace.resources import ResourceStorageCollection

from ..const import DOMAIN, STATIC_URL_PREFIX

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .dashboard_resource import MetroSPDashboardResource

_STATIC_PATH_REGISTERED_KEY = f"{DOMAIN}_static_path_registered"
_CARD_FILE_NAME = "metro-card.js"
_CARD_URL = f"{STATIC_URL_PREFIX}/{_CARD_FILE_NAME}"
_WWW_DIR = Path(__file__).parent.parent / "www"


class MetroSPCardRegistration:
    """
    Serve o card embutido e o mantém registrado nos dashboards.

    O card é um recurso de dashboard do Lovelace, e não um módulo extra do
    frontend: módulos extras só entram nas páginas servidas depois do setup desta
    integração, e um dashboard aberto durante a inicialização do Home Assistant
    ficaria sem o card. Recursos persistem em storage e são buscados a cada
    carregamento do dashboard. O add_extra_js_url() é o fallback para recursos em
    modo YAML, que não podem ser gerenciados por código.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Inicializa o registro."""
        self._hass = hass

    async def async_register(self, version: str) -> None:
        """
        Serve os arquivos do card e garante que os dashboards os carreguem.

        A URL carrega a versão da integração e o conteúdo do card: os arquivos
        são servidos com cabeçalhos de cache, e só uma URL nova faz o navegador
        buscar um card que mudou sem que a versão mudasse.
        """
        await self._async_register_static_path()
        fingerprint = await self._hass.async_add_executor_job(_card_fingerprint)
        url = f"{_CARD_URL}?v={version}-{fingerprint}"
        if (resources := self._storage_resources()) is None:
            self._register_extra_module(url)
        else:
            await self._async_ensure_resource(resources, url)

    async def async_remove(self) -> None:
        """Remove o recurso de dashboard do card."""
        if (resources := self._storage_resources()) is None:
            return
        for item in await _async_card_resources(resources):
            await resources.async_delete_item(item["id"])

    async def _async_register_static_path(self) -> None:
        if self._hass.data.get(_STATIC_PATH_REGISTERED_KEY):
            return
        await self._hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL_PREFIX, str(_WWW_DIR), cache_headers=True)]
        )
        self._hass.data[_STATIC_PATH_REGISTERED_KEY] = True

    def _register_extra_module(self, url: str) -> None:
        registered = {
            module
            for module in self._hass.data[DATA_EXTRA_MODULE_URL].urls
            if _is_card_url(module)
        }
        for stale in registered - {url}:
            remove_extra_js_url(self._hass, stale)
        if url not in registered:
            add_extra_js_url(self._hass, url)

    def _storage_resources(self) -> ResourceStorageCollection | None:
        if (lovelace := self._hass.data.get(LOVELACE_DATA)) is None:
            return None
        resources = lovelace.resources
        if not isinstance(resources, ResourceStorageCollection):
            return None
        return resources

    async def _async_ensure_resource(
        self, resources: ResourceStorageCollection, url: str
    ) -> None:
        card_resources = await _async_card_resources(resources)
        if not card_resources:
            await resources.async_create_item({"res_type": "module", "url": url})
        elif card_resources[0]["url"] != url:
            await resources.async_update_item(card_resources[0]["id"], {"url": url})


def _card_fingerprint() -> str:
    return hashlib.sha256((_WWW_DIR / _CARD_FILE_NAME).read_bytes()).hexdigest()[:8]


def _is_card_url(url: str) -> bool:
    """Diz se a URL aponta para o card, em qualquer versão."""
    return url.partition("?")[0] == _CARD_URL


async def _async_card_resources(
    resources: ResourceStorageCollection,
) -> list[MetroSPDashboardResource]:
    """Devolve os recursos guardados que apontam para o card, em qualquer versão."""
    # Único método público que carrega a coleção do disco uma só vez.
    await resources.async_get_info()
    items = [cast("MetroSPDashboardResource", item) for item in resources.async_items()]
    return [item for item in items if _is_card_url(item["url"])]

"""Config flow do Metrô SP."""

from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import MetroSPApiClient
from .const import DOMAIN, LOGGER
from .exceptions import (
    MetroSPApiClientCommunicationError,
    MetroSPApiClientError,
)

if TYPE_CHECKING:
    from .data import JsonObject


class MetroSPFlowHandler(ConfigFlow, domain=DOMAIN):
    """Config flow do Metrô SP."""

    VERSION = 1

    async def async_step_user(
        self,
        user_input: JsonObject | None = None,
    ) -> ConfigFlowResult:
        """Confirma que a API responde; ela é pública e não pede credenciais."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await self._async_validate()
            if not errors:
                return self.async_create_entry(title="Metrô SP", data={})
        return self.async_show_form(step_id="user", errors=errors)

    async def _async_validate(self) -> dict[str, str]:
        """Consulta a API uma vez e devolve os erros do formulário."""
        client = MetroSPApiClient(async_get_clientsession(self.hass))
        try:
            await client.async_get_lines()
        except MetroSPApiClientCommunicationError as exception:
            LOGGER.debug("API unreachable: %s", exception)
            return {"base": "connection"}
        except MetroSPApiClientError:
            LOGGER.exception("Failed to validate the API")
            return {"base": "unknown"}
        return {}

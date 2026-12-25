"""Cliente HTTP da API do Metrô SP."""

import asyncio
from http import HTTPStatus
from typing import TYPE_CHECKING

import aiohttp

from .exceptions import (
    MetroSPApiClientCommunicationError,
    MetroSPApiClientError,
)
from .parsers import parse_lines

if TYPE_CHECKING:
    from ..models import JsonValue, MetroSPLine

API_BASE_URL = "https://fde-proximotrem-prd-hhbqdtdzdyhtgxhr.a01.azurefd.net/api/v1"
REQUEST_TIMEOUT_SECONDS = 10


class MetroSPApiClient:
    """Cliente da API do Metrô SP, que é pública e não pede credenciais."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        """Inicializa o cliente sem conectar."""
        self._session = session

    async def async_get_lines(self) -> list[MetroSPLine]:
        """Devolve a situação de todas as linhas."""
        return parse_lines(await self._async_get("/lines"))

    async def _async_get(self, path: str) -> JsonValue:
        """
        Devolve o corpo JSON de uma requisição.

        Os erros citam o caminho, nunca a URL completa, e são levantados com
        ``from None``: o aiohttp cita a requisição nas mensagens dele.
        """
        try:
            async with (
                asyncio.timeout(REQUEST_TIMEOUT_SECONDS),
                self._session.get(f"{API_BASE_URL}{path}") as response,
            ):
                if response.status >= HTTPStatus.BAD_REQUEST:
                    msg = f"Failed to fetch {path}: HTTP {response.status}"
                    raise MetroSPApiClientCommunicationError(msg)
                body: JsonValue = await response.json()
                return body
        except TimeoutError:
            msg = f"Failed to fetch {path}: no answer in {REQUEST_TIMEOUT_SECONDS} s"
            raise MetroSPApiClientCommunicationError(msg) from None
        except aiohttp.ContentTypeError, ValueError:
            msg = f"Failed to fetch {path}: the answer is not JSON"
            raise MetroSPApiClientError(msg) from None
        except aiohttp.ClientError as exception:
            msg = f"Failed to fetch {path}: {type(exception).__name__}"
            raise MetroSPApiClientCommunicationError(msg) from None

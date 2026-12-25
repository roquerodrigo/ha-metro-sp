import asyncio
import traceback

import aiohttp
import pytest
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.metro_sp.api import (
    MetroSPApiClient,
    MetroSPApiClientCommunicationError,
    MetroSPApiClientError,
)
from custom_components.metro_sp.api import client as client_module

from ..conftest import LINES_URL


@pytest.fixture
def client(hass, aioclient_mock) -> MetroSPApiClient:
    return MetroSPApiClient(async_get_clientsession(hass))


async def test_get_lines(client, answer):
    assert [line.code for line in await client.async_get_lines()] == [1, 8]


@pytest.mark.parametrize(
    ("failure", "error", "message"),
    [
        (
            {"exc": TimeoutError()},
            MetroSPApiClientCommunicationError,
            "Failed to fetch /lines: no answer in 10 s",
        ),
        (
            {"exc": aiohttp.ServerDisconnectedError()},
            MetroSPApiClientCommunicationError,
            "Failed to fetch /lines: ServerDisconnectedError",
        ),
        (
            {"status": 503},
            MetroSPApiClientCommunicationError,
            "Failed to fetch /lines: HTTP 503",
        ),
        (
            {"status": 404},
            MetroSPApiClientCommunicationError,
            "Failed to fetch /lines: HTTP 404",
        ),
        (
            {"text": "<html>"},
            MetroSPApiClientError,
            "Failed to fetch /lines: the answer is not JSON",
        ),
        (
            {"json": {"Message": "Internal error"}},
            MetroSPApiClientError,
            "Failed to parse lines: no list of lines",
        ),
    ],
)
async def test_failures(client, answer, failure, error, message):
    answer(**failure)
    with pytest.raises(MetroSPApiClientError) as raised:
        await client.async_get_lines()
    assert type(raised.value) is error
    assert str(raised.value) == message


async def test_a_request_that_never_answers(client, answer, monkeypatch):
    async def _never(method, url, data):
        await asyncio.Event().wait()

    monkeypatch.setattr(client_module, "REQUEST_TIMEOUT_SECONDS", 0.01)
    answer(side_effect=_never)
    with pytest.raises(MetroSPApiClientCommunicationError, match="no answer"):
        async with asyncio.timeout(1):
            await client.async_get_lines()


async def test_the_traceback_does_not_quote_the_url(client, answer):
    answer(exc=aiohttp.ClientError(f"GET {LINES_URL}"))
    with pytest.raises(MetroSPApiClientCommunicationError) as raised:
        await client.async_get_lines()
    assert LINES_URL not in "".join(traceback.format_exception(raised.value))

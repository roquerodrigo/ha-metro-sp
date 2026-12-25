"""Coordinator que consulta a situação das linhas."""

from datetime import timedelta
from typing import TYPE_CHECKING

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from ..api import MetroSPApiClientError
from ..const import DOMAIN, LOGGER

if TYPE_CHECKING:
    from datetime import datetime

    from homeassistant.core import HomeAssistant

    from ..api import MetroSPApiClient
    from ..models import MetroSPConfigEntry, MetroSPLine

UPDATE_INTERVAL = timedelta(minutes=1)
FAILURE_GRACE_PERIOD = timedelta(minutes=5)


class MetroSPLinesCoordinator(DataUpdateCoordinator["dict[int, MetroSPLine]"]):
    """Consulta as linhas, indexadas pelo código, e tolera falhas curtas."""

    config_entry: MetroSPConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: MetroSPConfigEntry,
        client: MetroSPApiClient,
    ) -> None:
        """Inicializa o coordinator."""
        super().__init__(
            hass=hass,
            logger=LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
            always_update=False,
        )
        self._client = client
        self._first_failure_at: datetime | None = None

    async def _async_update_data(self) -> dict[int, MetroSPLine]:
        """Busca as linhas, tolerando falhas menores que o período de tolerância."""
        try:
            lines = await self._client.async_get_lines()
        except MetroSPApiClientError as exception:
            return self._last_known_or_raise(exception)
        self._first_failure_at = None
        LOGGER.debug("Fetched %d lines", len(lines))
        return {line.code: line for line in lines}

    def _last_known_or_raise(
        self, exception: MetroSPApiClientError
    ) -> dict[int, MetroSPLine]:
        """
        Devolve as últimas linhas conhecidas enquanto a falha é curta.

        Uma consulta que falha costuma ser passageira, e levantar o erro na hora
        deixaria todas as entidades indisponíveis até a consulta seguinte. Antes
        da primeira consulta bem-sucedida não há o que devolver.
        """
        now = dt_util.utcnow()
        if self._first_failure_at is None:
            self._first_failure_at = now
        last_known: dict[int, MetroSPLine] | None = self.data
        if (
            last_known is not None
            and now - self._first_failure_at < FAILURE_GRACE_PERIOD
        ):
            LOGGER.debug("Serving the last known lines: %s", exception)
            return last_known
        raise UpdateFailed(
            translation_domain=DOMAIN,
            translation_key="update_failed",
            translation_placeholders={"error": str(exception)},
        ) from exception

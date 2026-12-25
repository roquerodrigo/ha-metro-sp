"""Entidade base do metro_sp."""

from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..const import ATTRIBUTION
from ..coordinators import MetroSPLinesCoordinator


class MetroSPEntity(CoordinatorEntity[MetroSPLinesCoordinator]):
    """Entidade base do Metrô SP. O device_info por linha vem das subclasses."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

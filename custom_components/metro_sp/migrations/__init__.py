"""Migrações do que versões anteriores guardaram no Home Assistant."""

from .legacy_unique_ids import async_migrate_legacy_unique_ids

__all__ = ["async_migrate_legacy_unique_ids"]

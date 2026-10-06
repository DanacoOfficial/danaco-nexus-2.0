"""Decyzje o piaskownicy wynikające z ustawień: czy działa i czy proces dostaje sieć hosta."""

from __future__ import annotations

import logging

from nexus_agent.config import Settings
from nexus_agent.sandbox import bwrap_runtime

logger = logging.getLogger(__name__)


def host_network_enabled(settings: Settings) -> bool:
    """Czy proces w piaskownicy dostaje sieć hosta — wyjście awaryjne izolacji sieci.

    Domyślnie piaskownica nie ma sieci hosta, a internet idzie przez pośrednika. Sieć hosta
    włącza wyłącznie wartość ``host`` — literówka nie może otworzyć pętli zwrotnej serwera.
    """
    return settings.sandbox_network.strip().lower() == "host"


def sandbox_active(settings: Settings) -> bool:
    """Czy proces ma wystartować w piaskownicy (ustawienie i sprawność ``bwrap``)."""
    if not settings.sandbox_enabled:
        return False
    if not bwrap_runtime.available():
        logger.warning(
            "Piaskownica agenta wyłączona: bwrap nie działa. Agent i terminal Kod kont klientów "
            "odmawiają pracy, właściciel instalacji pracuje bez piaskownicy i widzi pliki serwera \
— "
            "zainstaluj bubblewrap i sprawdź sysctl kernel.apparmor_restrict_unprivileged_userns \
(= 0)."
        )
        return False
    return True

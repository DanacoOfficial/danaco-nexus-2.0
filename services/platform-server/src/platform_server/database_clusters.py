# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/database_clusters.py
# Responsibility:   Implements database_clusters.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Klastry PostgreSQL Nexusa i role baz składników wyliczone z rejestru (konwencja 5.1.1)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .errors import BladBlokady
from .registry import SRODOWISKA
from .secrets_manifest import KATALOG_GNIAZD

SHARED_SERVICES_COMPONENT = "platforma"
PODKATALOG_KLASTRA = {"produkcja": "production", "przedsionki": "staging", "ci": "ci"}


@dataclass(frozen=True)
class Cluster:
    name: str
    port: int
    environments: tuple[str, ...]
    account_environment: str

    @property
    def socket_dir(self) -> str:
        return f"{KATALOG_GNIAZD}/{PODKATALOG_KLASTRA[self.name]}"

    def socket(self) -> str:
        return f"{self.socket_dir}/.s.PGSQL.{self.port}"


CLUSTERS = {
    "produkcja": Cluster("produkcja", 5436, ("produkcja",), "produkcja"),
    "przedsionki": Cluster("przedsionki", 5434, ("test", "przedsionek"), "test"),
}


@dataclass(frozen=True)
class ComponentDatabase:
    component: str
    environment: str
    account: str
    database: str
    app_role: str
    migrator_role: str | None


def cluster_account(registry: list[dict[str, Any]], cluster: Cluster) -> str:
    """Funkcja zwraca konto systemowe procesu klastra i jedynego superużytkownika z prawem
    logowania."""
    for component in registry:
        if component["id"] == SHARED_SERVICES_COMPONENT:
            return str(component["srodowiska"][cluster.account_environment]["konto"])
    raise BladBlokady(f"rejestr bez składnika {SHARED_SERVICES_COMPONENT}")


def cluster_databases(registry: list[dict[str, Any]], cluster: Cluster) -> list[ComponentDatabase]:
    """Bazy podstawowe składników dla środowisk klastra; wpisy bez bazy są pomijane."""
    result = []
    for component in registry:
        for environment in cluster.environments:
            settings = component["srodowiska"].get(environment)
            if not settings or not settings.get("baza"):
                continue
            result.append(
                ComponentDatabase(
                    component["id"],
                    environment,
                    settings["konto"],
                    settings["baza"],
                    settings["rola_app"],
                    settings["rola_migrator"],
                )
            )
            for extra in settings.get("bazy_dodatkowe", []):
                result.append(
                    ComponentDatabase(
                        component["id"],
                        environment,
                        settings["konto"],
                        extra["baza"],
                        extra["rola_app"],
                        None,
                    )
                )
    return result


def environment_cluster(environment: str) -> Cluster:
    for cluster in CLUSTERS.values():
        if environment in cluster.environments:
            return cluster
    raise BladBlokady(f"nieznane środowisko {environment}; dozwolone: {', '.join(SRODOWISKA)}")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl

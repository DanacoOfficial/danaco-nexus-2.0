# ADR-0012: Środowisko kontenerów na hoście deweloperskim — bezrootowy podman

- Status: przyjęta
- Data: 2026-09-29

## Kontekst i problem

Host deweloperski (`danaco-nexus`) nie ma środowiska kontenerów, a jest serwerem produkcyjnym (poczta,
brama HTTPS, API). Testcontainers i `docker compose` wymagają API Dockera.

## Porównanie wariantów

| Kryterium | Docker Engine (rootful) | Podman bezrootowy |
|---|---|---|
| Demon z uprawnieniami roota | tak | nie |
| Zmiany reguł iptables/nftables hosta (łańcuch FORWARD) | tak | nie (sieć w przestrzeni użytkownika — pasta) |
| API zgodne z Dockerem dla Testcontainers | tak | tak (`podman.socket`) |
| Compose | `docker compose` | `podman-compose` / `docker compose` przez gniazdo |
| Ryzyko dla usług produkcyjnych hosta | średnie | niskie |

## Wynik decyzji

Podman 5.7 bezrootowy z `podman.socket` użytkownika. Testcontainers: `DOCKER_HOST=unix:///run/user/<uid>/podman/podman.sock`,
`TESTCONTAINERS_RYUK_DISABLED=true` (Ryuk wymaga uprzywilejowanego gniazda; kontenery sprzątane przez `--rm`
i hook zakończenia testów). Pliki Compose są zgodne ze specyfikacją Compose — działają identycznie z Docker Engine
w CI i na serwerach docelowych.

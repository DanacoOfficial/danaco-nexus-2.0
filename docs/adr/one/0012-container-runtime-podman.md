<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0012-container-runtime-podman.md -->
<!-- Responsibility:   Documents 0012-container-runtime-podman.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0012: Środowisko kontenerów na hoście deweloperskim — bezrootowy podman

- Status: przyjęta
- Data: 2026-09-29

## Kontekst i problem

Host deweloperski (Nexus 1.0) nie ma środowiska kontenerów, a jest serwerem produkcyjnym (poczta,
serwer Caddy, API). Testcontainers i `docker compose` wymagają API Dockera.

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

## Uzupełnienie (29.09.2026): AppArmor na Ubuntu 26.04

Profil `usr.bin.pasta` (pakiet `passt`) nie pozwalał procesowi `pasta` odebrać sygnału od procesu z profilem `podman`,
przez co usuwanie kontenerów kończyło się błędem „rootless netns: kill network process: permission denied”
(dziennik jądra: `apparmor="DENIED" operation="signal" profile="pasta" peer="podman"`). Poprawka: profil dołącza
`local/usr.bin.pasta` (konwencja Ubuntu), a tam jedna reguła `signal (receive) set=(term, kill) peer=podman,`.
Kopia oryginału: `/var/backups/usr.bin.pasta.przed-signal`. Po aktualizacji pakietu `passt` należy sprawdzić,
czy linia `include if exists <local/usr.bin.pasta>` pozostała w profilu.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# platforma/apps/services/templates/valkey-events

## Cel
Szablony instancji szyny zdarzeń Nexusa 2.0 (Valkey Streams): konfiguracja z AOF `everysec`, `noeviction`, samym gniazdem uniksowym i plikiem ACL oraz jednostka systemd (`solutions/04-r04.md`, rozdział „Instancje i środowiska”). Leżą osobno od szablonów usług wspólnych i `valkey-ecosystem/`, bo szyna ma inne ustawienia trwałości niż Valkey pamięci podręcznej.

## Kto korzysta
`apps/services/render.py konfiguracja` z plikami wartości `apps/server/values-valkey-events-production.env` (jednostka `danaco-nexus-2-valkey-events`) i `apps/server/values-valkey-events-staging.env` (jednostka `danaco-nexus-2-valkey-events-staging` dla środowisk `test` i `przedsionek`), instalator serwera, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `valkey-events.conf.template` | konfiguracja instancji: `port 0`, gniazdo 0770, `aclfile`, `appendonly yes`, `appendfsync everysec`, `maxmemory-policy noeviction` | danaco-official | tak |
| `valkey-events.service.template` | jednostka: konto i grupa gniazd klastra, limity z rejestru, utwardzenie (`RestrictAddressFamilies=AF_UNIX`) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.

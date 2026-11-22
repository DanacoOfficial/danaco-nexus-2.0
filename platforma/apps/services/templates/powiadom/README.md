<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# platforma/apps/services/templates/powiadom

## Cel
Szablon jednostki `danaco-nexus-2-powiadom@.service`: powiadomienie e-mail o awarii jednostki Nexusa 2.0. Każda jednostka 2.0 (składniki z `components.json`, klastry PostgreSQL CI i przedsionków, Qdrant i Valkey przedsionków, szyna zdarzeń, przyjmowanie wydań) ma `OnFailure=danaco-nexus-2-powiadom@%n.service`. Jednostka Nexusa 1.0 `danaco-powiadom@.service` pozostaje osobna.

Symbole `@NAZWA@` wypełnia `python -m services.render jednostki --szablony apps/services/templates/powiadom --wartosci <plik>`; wymagane jest `MOUNT_ROOT` (np. z `apps/server/values-units-staging.env`).

Program `/usr/local/sbin/danaco-nexus-2-powiadom` (root, 0750) nie jest częścią repozytorium i należy go zainstalować na serwerze przed włączeniem jednostek 2.0. Wywołanie: `danaco-nexus-2-powiadom <nazwa jednostki>`; program wysyła e-mail do właściciela z nazwą jednostki, stanem z `systemctl status` i końcem dziennika `journalctl -u <jednostka>`, a kończy się kodem różnym od zera, gdy wysyłka się nie uda.

## Kto korzysta
`apps/services/render.py`, instalator serwera, testy w `tests/test_notify_unit.py`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `danaco-nexus-2-powiadom@.service.template` | jednostka powiadomienia o awarii jednostek Nexusa 2.0 | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.

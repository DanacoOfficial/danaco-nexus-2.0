<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/cloud-api/tests/support/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# services/cloud-api/tests/support

## Cel
Pomocniki testów usługi: prawdziwe instancje PostgreSQL, Valkey i clamd oraz lokalni wystawcy tokenów i Nextcloud.

## Kto korzysta
Testy w `apps/api/tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `postgres.py` | klaster PostgreSQL na gnieździe uniksowym z zatrzymaniem i wznowieniem | danaco-official | tak |
| `valkey_instance.py` | instancja Valkey z AOF i `noeviction` | danaco-official | tak |
| `clamd_instance.py` | prywatny demon ClamAV z jedną sygnaturą testową | danaco-official | tak |
| `http_servers.py` | wystawca JWKS i Nextcloud (`status.php`, WebDAV) na pętli zwrotnej | danaco-official | tak |
| `tokens.py` | klucz ES256, JWKS i tokeny dostępu | danaco-official | tak |
| `events.py` | koperta wzorcowa i odczyt strumienia `cloud` | danaco-official | tak |
| `extra_routes.py` | trasy wyłącznie testowe dla przypadków kontraktu wspólnego | danaco-official | tak |
| `process.py` | środowisko podprocesu z ustawieniami pomiaru pokrycia | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik dopisuje się do wykazu.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

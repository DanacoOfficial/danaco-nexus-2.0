# apps/api/tests/support

## Cel
Pomocniki testów usługi: prawdziwe instancje PostgreSQL, Valkey i clamd oraz lokalni wystawcy tokenów i Nextcloud.

## Kto korzysta
Testy w `apps/api/tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `cloud.02` | tak |
| `postgres.py` | klaster PostgreSQL na gnieździe uniksowym z zatrzymaniem i wznowieniem | krok `cloud.02` | tak |
| `valkey_instance.py` | instancja Valkey z AOF i `noeviction` | krok `cloud.02` | tak |
| `clamd_instance.py` | prywatny demon ClamAV z jedną sygnaturą testową | krok `cloud.02` | tak |
| `http_servers.py` | wystawca JWKS i Nextcloud (`status.php`, WebDAV) na pętli zwrotnej | krok `cloud.02` | tak |
| `tokens.py` | klucz ES256, JWKS i tokeny dostępu | krok `cloud.02` | tak |
| `events.py` | koperta wzorcowa i odczyt strumienia `cloud` | krok `cloud.02` | tak |
| `extra_routes.py` | trasy wyłącznie testowe dla przypadków kontraktu wspólnego | krok `cloud.02` | tak |
| `process.py` | środowisko podprocesu z ustawieniami pomiaru pokrycia | krok `cloud.02` | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik dopisuje się do wykazu.

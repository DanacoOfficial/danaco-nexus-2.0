# apps/api/tests/support

## Cel
Pomocniki testów usługi: prawdziwe instancje PostgreSQL, Valkey i clamd oraz lokalni wystawcy tokenów i Nextcloud.

## Kto korzysta
Testy w `apps/api/tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Szkielet usługi” | tak |
| `postgres.py` | klaster PostgreSQL na gnieździe uniksowym z zatrzymaniem i wznowieniem | krok „Szkielet usługi” | tak |
| `valkey_instance.py` | instancja Valkey z AOF i `noeviction` | krok „Szkielet usługi” | tak |
| `clamd_instance.py` | prywatny demon ClamAV z jedną sygnaturą testową | krok „Szkielet usługi” | tak |
| `http_servers.py` | wystawca JWKS i Nextcloud (`status.php`, WebDAV) na pętli zwrotnej | krok „Szkielet usługi” | tak |
| `tokens.py` | klucz ES256, JWKS i tokeny dostępu | krok „Szkielet usługi” | tak |
| `events.py` | koperta wzorcowa i odczyt strumienia `cloud` | krok „Szkielet usługi” | tak |
| `extra_routes.py` | trasy wyłącznie testowe dla przypadków kontraktu wspólnego | krok „Szkielet usługi” | tak |
| `process.py` | środowisko podprocesu z ustawieniami pomiaru pokrycia | krok „Szkielet usługi” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik dopisuje się do wykazu.

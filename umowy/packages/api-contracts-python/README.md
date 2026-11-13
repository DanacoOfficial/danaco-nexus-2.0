# nexus-api-contracts (Python)

## Cel
Biblioteka kontraktów wspólnych dla usług Python: `X-Request-Id`, problem+json (RFC 9457), weryfikacja tokenów i zakresów, token usługi `client_credentials`, lista `x-nexus-clients`, koperta zdarzeń, `Idempotency-Key`, `authenticate()` (ciasteczko sesji albo token klienta natywnego, dokument klientów mobilnych i desktop, rozdział „Tryb tokenowy BFF”) wraz z zestawem zgodności trybu tokenowego, nagłówki wycofania, wzorcowa migracja `event_outbox` i `processed_events` oraz zestaw testów kontraktowych (`architektura-nexus.md`, załącznik „Konwencje API”, sekcja „Test kontraktowy wspólny”). Bez logiki składników.

## Kto korzysta
Backendy aplikacji Nexus 2.0 w Pythonie; potok wydań `nexus-releases` (kontrole jakości).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | opis pakietu, dołączenie plików z `contracts/` przy budowie | krok kontraktów wspólnych platformy | tak |
| `src/nexus_api_contracts/` | kod biblioteki; `auth.py` (uwierzytelnienie żądania BFF) i `native_token_suite.py` (test zgodności trybu tokenowego) od kroku pakietów kontraktowych klientów natywnych | kroki kontraktów wspólnych platformy oraz pakietów kontraktowych klientów natywnych | tak |
| `tests/` | testy jednostkowe biblioteki | krok kontraktów wspólnych platformy | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

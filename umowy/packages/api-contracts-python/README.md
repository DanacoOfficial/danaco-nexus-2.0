# nexus-api-contracts (Python)

## Cel
Biblioteka kontraktów wspólnych dla usług Python: `X-Request-Id`, problem+json (RFC 9457), weryfikacja tokenów i zakresów, token usługi `client_credentials`, lista `x-nexus-clients`, koperta zdarzeń, `Idempotency-Key`, nagłówki wycofania, wzorcowa migracja `event_outbox` i `processed_events` oraz zestaw testów kontraktowych (`architektura-nexus.md` zał. A.1.7). Bez logiki składników.

## Kto korzysta
Backendy 25 repozytoriów Nexus 2.0 w Pythonie; potok `nexus-platform` (kontrole bramki).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | opis pakietu, dołączenie plików z `contracts/` przy budowie | krok `platforma.K01` | tak |
| `src/nexus_api_contracts/` | kod biblioteki | krok `platforma.K01` | tak |
| `tests/` | testy jednostkowe biblioteki | krok `platforma.K01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

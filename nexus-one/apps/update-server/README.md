<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-one/apps/update-server

## Cel
Serwer aktualizacji przeglądarki Nexus One w Go: protokół Omaha 4.0 i katalog wydań.

- `POST /service/update2/json`: protokół Omaha 4.0 (JSON z prefiksem `)]}'`) z kanałem z atrybutu `ap` (`stable`, `beta`, `dev`), kohortą `nx1:<kubełek>` jako stałym kubełkiem rolloutu 0–99, `targetversionprefix` i `rollback_allowed` oraz potokami `diff_zucc` / `diff_puff` z pakietem pełnym jako rezerwą.
- Odpowiedzi na żądania z `cup2key` są podpisane (nagłówek `X-Cup-Server-Proof`); algorytm odtwarza weryfikację `components/client_update_protocol/cup.cc`. Klucz publiczny i jego wersja trafiają do budowy przeglądarki.
- Katalog wydań (`CATALOG_PATH`) jest przeładowywany bez restartu; błędny plik nie zastępuje poprawnego. Zmiany katalogu: `update-server catalog publish` i `update-server catalog rollout` (walidacja i zapis atomowy).
- `GET /health/live`, `GET /health/ready`, `GET /metrics` (Prometheus).

Uruchomienie z korzenia repozytorium:

```bash
go test -coverpkg=./apps/update-server/internal/... ./apps/update-server/...
CATALOG_PATH=catalog.json CUP_PRIVATE_KEY_PATH=cup.pem CUP_KEY_VERSION=1 go run ./apps/update-server/cmd/update-server
```

Wdrożenie na platformie Nexus 2.0 opisuje `architektura-one.md` (kroki „Serwer aktualizacji na platformie” i „Potok wszystkich artefaktów do produkcji publicznej”).

## Kto korzysta
Przeglądarka Nexus One (klient aktualizacji), potok wydań, autorzy aplikacji.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `cmd/update-server/` | program i polecenia `catalog publish`, `catalog rollout` | danaco-official | tak |
| `internal/catalog/` | katalog wydań: odczyt, walidacja, publikacja | danaco-official | tak |
| `internal/cup/` | podpis odpowiedzi CUP | danaco-official | tak |
| `internal/omaha/` | protokół Omaha 4.0 | danaco-official | tak |
| `internal/server/` | serwer HTTP, kontrole stanu i metryki | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.

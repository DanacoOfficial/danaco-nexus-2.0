<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/one-update-server/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# one-update-server

## Cel

Serwer aktualizacji przeglądarki Nexus One w Go: protokół Omaha 4.0 i katalog wydań.

- `POST /service/update2/json`: protokół Omaha 4.0 (JSON z prefiksem `)]}'`) z kanałem z atrybutu `ap` (`stable`, `beta`, `dev`), kohortą `nx1:<kubełek>` jako stałym kubełkiem rolloutu 0–99, `targetversionprefix` i `rollback_allowed` oraz potokami `diff_zucc` / `diff_puff` z pakietem pełnym jako rezerwą.
- Odpowiedzi na żądania z `cup2key` są podpisane (nagłówek `X-Cup-Server-Proof`); algorytm odtwarza weryfikację `components/client_update_protocol/cup.cc`. Klucz publiczny i jego wersja trafiają do budowy przeglądarki.
- Katalog wydań (`CATALOG_PATH`) jest przeładowywany bez restartu; błędny plik nie zastępuje poprawnego. Zmiany katalogu: `update-server catalog publish` i `update-server catalog rollout` (walidacja i zapis atomowy).
- `GET /health/live`, `GET /health/ready`, `GET /metrics` (Prometheus).

## Wymagania

Go 1.26. Brak zależności zewnętrznych poza biblioteką standardową.

## Szybki start

Z katalogu `services/one-update-server`:

```bash
go vet ./... && go test -count=1 ./...
CATALOG_PATH=catalog.json CUP_PRIVATE_KEY_PATH=cup.pem CUP_KEY_VERSION=1 go run ./cmd/update-server
```

Plik wykonywalny: `deploy/one/build-update-server.sh <katalog wyjściowy>`.

## Zmienne środowiska

| Zmienna | Znaczenie | Domyślnie |
|---|---|---|
| `PORT` | port nasłuchu (pętla zwrotna) | `8080` |
| `CATALOG_PATH` | plik katalogu wydań (JSON) | wymagana |
| `CATALOG_RELOAD_SECONDS` | interwał przeładowania katalogu | wartość wbudowana |
| `CUP_PRIVATE_KEY_PATH` | plik klucza prywatnego CUP | wymagana |
| `CUP_KEY_VERSION` | wersja klucza CUP (liczba całkowita) | wymagana |

## Układ katalogu

| Plik/katalog | Rola |
|---|---|
| `go.mod` | moduł `github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server` |
| `cmd/update-server/` | program i polecenia `catalog publish`, `catalog rollout` |
| `internal/catalog/` | katalog wydań: odczyt, walidacja, publikacja |
| `internal/cup/` | podpis odpowiedzi CUP |
| `internal/omaha/` | protokół Omaha 4.0 |
| `internal/server/` | serwer HTTP, kontrole stanu i metryki |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

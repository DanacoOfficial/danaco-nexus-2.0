# Nexus Infra

Infrastruktura platformy Nexus One. Repozytorium obejmuje:

- serwer aktualizacji przeglądarki;
- środowisko lokalne (Compose);
- wdrożenie w Kubernetes (Helm), zasoby chmurowe (Terraform);
- brzeg HTTP (Nginx) i monitoring.

| Katalog | Zawartość |
|---|---|
| `update-server/` | serwer Omaha 4 dla `//chrome/updater` i `//components/update_client`: kanały, rollout, łatki różnicowe, rollback, podpis CUP-ECDSA (ADR-0007) |

## Serwer aktualizacji

```bash
cd update-server
go test -coverpkg=./internal/... ./...
CATALOG_PATH=catalog.json CUP_PRIVATE_KEY_PATH=cup.pem CUP_KEY_VERSION=1 go run ./cmd/update-server
```

- `POST /service/update2/json` to protokół Omaha 4.0 (JSON z prefiksem `)]}'`). Obsługuje:
  - kanał z atrybutu `ap` (`stable`, `beta`, `dev`);
  - kohortę `nx1:<kubełek>` jako stały kubełek rolloutu 0–99;
  - `targetversionprefix` i `rollback_allowed`;
  - potoki `diff_zucc` / `diff_puff` z pakietem pełnym jako rezerwą.
- Odpowiedzi na żądania z `cup2key` są podpisane (nagłówek `X-Cup-Server-Proof`). Algorytm odtwarza weryfikację
  `components/client_update_protocol/cup.cc`. Klucz publiczny (SubjectPublicKeyInfo) i jego wersja trafiają do
  budowy przeglądarki.
- Katalog wydań (`CATALOG_PATH`) publikuje CI po podpisaniu pakietów. Serwer przeładowuje go bez restartu, a błędny
  plik nie zastępuje poprawnego.
- `GET /health/live`, `GET /health/ready`, `GET /metrics` (Prometheus).

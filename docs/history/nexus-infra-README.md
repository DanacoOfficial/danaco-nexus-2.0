# Nexus Infra

Infrastruktura platformy Nexus One. Repozytorium obejmuje:

- serwer aktualizacji przeglądarki;
- środowisko lokalne (Compose);
- wdrożenie w Kubernetes (Helm);
- brzeg HTTP (Nginx).

| Katalog | Zawartość |
|---|---|
| `update-server/` | serwer Omaha 4 dla `//chrome/updater` i `//components/update_client`: kanały, rollout, łatki różnicowe, rollback, podpis CUP-ECDSA (ADR-0007) |
| `compose/` | pełne środowisko lokalne: PostgreSQL (baza i rola na usługę), Redis, MinIO z SSE, ClamAV, Mailpit, usługi Nexus, serwer aktualizacji, brzeg Nginx |
| `nginx/` | brzeg HTTP: trasowanie `/api/<usługa>/`, limity zapytań, SSE bez buforowania, strumienie uploadu, nagłówki bezpieczeństwa, blokada API wewnętrznego |
| `helm/nexus-platform/` | wykres Kubernetes, szczegóły w tabeli niżej |

Wykres `helm/nexus-platform/` obejmuje:

| Obszar | Zasoby |
|---|---|
| Usługi | Deployment, Service, HPA, PDB, Ingress z TLS dla każdej usługi |
| Zadania | CronJob konserwacji: Cloud, Assistant, usuwanie kont RODO |
| Skanowanie | ClamAV |
| Sieć | NetworkPolicy |
| Pody | bez roota, system plików tylko do odczytu |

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
  plik nie zastępuje poprawnego. Zmiany katalogu wykonuje to samo polecenie (walidacja i zapis atomowy):

  ```bash
  update-server catalog publish --catalog catalog.json --app <appId> --channel beta --version 154.0.1 \
    --platform linux --arch x64 --url https://<pakiety>/nexus-one.crx3 --file nexus-one.crx3 \
    --run-path installer --rollout 10
  update-server catalog rollout --catalog catalog.json --app <appId> --channel beta --version 154.0.1 \
    --platform linux --arch x64 --rollout 100
  ```
- `GET /health/live`, `GET /health/ready`, `GET /metrics` (Prometheus).

## Środowisko lokalne

```bash
cd compose
cp .env.example .env    # uzupełnij sekrety, klucz CUP i ścieżkę katalogu wydań
podman compose up --build
```

Brzeg: `http://localhost:8080/api/{account,cloud,assistant}/…`, `http://localhost:8080/service/update2/json`.
Poczta testowa (Mailpit): `http://localhost:8025`.

## Kubernetes

```bash
helm lint helm/nexus-platform
helm upgrade --install nexus helm/nexus-platform -n nexus --create-namespace -f <wartości środowiska>
```

Wykres nie zawiera sekretów. Każda usługa czyta istniejący Secret (`existingSecret`) z menedżera sekretów:

- `DATABASE_URL`, `REDIS_URL`;
- `NEXUS_DATA_ENCRYPTION_KEYS`;
- klucze S3, dostawców AI i Stripe;
- `cup.pem` serwera aktualizacji.

Walidacja bez klastra: `podman run --rm -v $PWD/helm:/charts:ro docker.io/alpine/helm:3.19.0 lint /charts/nexus-platform`.

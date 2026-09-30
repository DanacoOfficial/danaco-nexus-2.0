# Nexus Cloud

Usługa plików ekosystemu Nexus One. Obejmuje foldery, upload wieloczęściowy wznawialny, pobieranie z zakresami
bajtów, wersje, kosz, linki udostępniania, kopie zapasowe profilu przeglądarki i awatary kont (API wewnętrzne
dla Nexus Account).

## Architektura

- NestJS 12 na Fastify; baza PostgreSQL przez Drizzle (migracje w `service/drizzle`, uruchamiane przy starcie).
- Magazyn zgodny z S3 (MinIO, AWS S3). Każdy zapis ma wymuszone szyfrowanie SSE-S3 AES-256 (ADR-0024).
- Treść każdego pliku jest skanowana przez ClamAV (`zINSTREAM`) w tym samym przebiegu strumienia, który liczy
  SHA-256. Plik zainfekowany albo bez werdyktu skanera jest odrzucany.
- Uwierzytelnianie:
  - tokeny dostępu Nexus Account weryfikowane kluczami JWKS: `aud = nexus`, zakres `cloud`;
  - tokeny usługowe: `aud = nexus-internal`.
- Limity miejsca, rozmiaru pliku i przechowywania wersji pochodzą z `GET /v1/plans` Nexus Account, z pamięcią
  podręczną 10 minut.
- Zadanie konserwacyjne `node dist/maintenance.js` (CronJob) sprząta trzy rzeczy:
  - przeterminowane uploady;
  - elementy kosza po `TRASH_RETENTION_DAYS`;
  - wersje historyczne po okresie z planu.

## API (skrót)

| Trasa                                                                 | Opis                                                           |
| --------------------------------------------------------------------- | -------------------------------------------------------------- |
| `GET /v1/nodes?parentId=`                                             | zawartość folderu (bez `parentId` — katalog główny)            |
| `POST /v1/folders`, `PATCH /v1/nodes/:id`                             | nowy folder; zmiana nazwy lub przeniesienie (z kontrolą cykli) |
| `DELETE /v1/nodes/:id`                                                | przeniesienie do kosza z poddrzewem                            |
| `GET /v1/trash`, `POST /v1/trash/:id/restore`, `DELETE /v1/trash/:id` | kosz                                                           |
| `POST /v1/uploads`                                                    | nowy upload; `targetNodeId` dodaje nową wersję pliku           |
| `PUT /v1/uploads/:id/parts/:n`                                        | część uploadu (`application/octet-stream`)                     |
| `GET /v1/uploads/:id`                                                 | stan części (wznowienie)                                       |
| `POST /v1/uploads/:id/complete`                                       | zakończenie uploadu                                            |
| `GET /v1/nodes/:id/content`                                           | pobranie pliku (`Range`, `?versionId=`)                        |
| `GET /v1/nodes/:id/versions`, `POST …/versions/:versionId/restore`    | wersje                                                         |
| `POST /v1/shares`, `GET /v1/public/shares/:token[/content]`           | linki (hasło w nagłówku `X-Share-Password`)                    |
| `POST /v1/backups`, `POST /v1/backups/:uploadId/commit`               | kopie profilu przeglądarki (5 ostatnich na profil)             |

Pełny kontrakt OpenAPI 3.1 leży w `packages/api-client/openapi.json`. Typowany klient to `@nexus/cloud-api-client`.

## Praca lokalna

```bash
pnpm install
pnpm build && pnpm lint && pnpm typecheck
pnpm test          # Testcontainers: PostgreSQL, MinIO (SSE z kluczem KMS), ClamAV; próg pokrycia 95%
node service/dist/openapi.js packages/api-client/openapi.json
```

Testy wymagają środowiska kontenerów zgodnego z Docker API; na hostach z bezrootowym podmanem ustaw
`DOCKER_HOST` na gniazdo użytkownika i `TESTCONTAINERS_RYUK_DISABLED=true` (ADR-0012).

## Konfiguracja

Zmienne środowiskowe (walidowane przy starcie, `service/src/config/config.ts`):

| Grupa                   | Zmienne                                                                                                    |
| ----------------------- | ---------------------------------------------------------------------------------------------------------- |
| Usługa                  | `NEXUS_REGION`, `PUBLIC_URL`, `LOG_LEVEL`, `OTEL_EXPORTER_OTLP_ENDPOINT`                                   |
| Baza                    | `DATABASE_URL`                                                                                             |
| Nexus Account           | `ACCOUNT_ISSUER`, `ACCOUNT_JWKS_URL`, `ACCOUNT_INTERNAL_URL`                                               |
| Magazyn S3              | `S3_ENDPOINT`, `S3_REGION`, `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `S3_FORCE_PATH_STYLE` |
| ClamAV                  | `CLAMAV_HOST`, `CLAMAV_PORT`                                                                               |
| Upload i przechowywanie | `UPLOAD_PART_SIZE`, `UPLOAD_TTL_HOURS`, `TRASH_RETENTION_DAYS`                                             |

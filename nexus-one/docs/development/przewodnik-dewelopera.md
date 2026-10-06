# Nexus One — przewodnik dewelopera

Dokument opisuje pracę z kodem wszystkich komponentów. Decyzje stoją w `docs/adr/`, stan prac w `PROGRESS.md`,
blokady zewnętrzne w `BLOCKERS.md`.

## Komponenty

Wszystkie komponenty są katalogami jednego repozytorium `https://github.com/DanacoGroup/nexus-one` (ADR-0052);
CI każdego komponentu: `.github/workflows/<katalog>.yml`.

| Katalog | Zawartość | Stos |
|---|---|---|
| `nexus-one-browser/` | nakładka na Chromium: łatki, nadpisania, kod `//nexus`, testy E2E | C++, TypeScript + Lit, GN |
| `nexus-account/` | konta, uwierzytelnianie, rodziny, organizacje, serwer Sync, portal | NestJS, React |
| `nexus-cloud/` | pliki, wersje, kosz, udostępnianie, kopie profilu | NestJS, S3, ClamAV |
| `nexus-copilot/` | brama modeli asystenta (`assistant`, ADR-0009) | NestJS |
| `nexus-design-system/` | tokeny, komponenty, motywy, znak | Lit, React |
| `nexus-infra/` | serwer aktualizacji, Compose, Helm, Terraform, Nginx | Go, Helm, Terraform |

## Środowisko

```bash
export PATH=/danaco/nexus-one1/depot_tools:$PATH DEPOT_TOOLS_METRICS=0
. /etc/profile.d/51-danaco-cache.sh
export DOCKER_HOST=unix:///run/user/$(id -u)/podman/podman.sock TESTCONTAINERS_RYUK_DISABLED=true
```

Kontenery testów uruchamia bezrootowy podman przez gniazdo zgodne z Docker API (ADR-0012).

## Przeglądarka

### Model nakładki (ADR-0001)

Drzewo Chromium (`chromium/src`) nie jest wersjonowane w repozytorium projektu. Nakładka ma trzy warstwy:

1. **Kod `//nexus`** — katalog `nexus-one-browser/nexus` dowiązany jako `chromium/src/nexus`: strony WebUI,
   panele, usługi profilu, zasoby i napisy (`nexus/app/nexus_strings.grd`).
2. **Łatki** — `patches/NNNN-opis.patch` w kolejności z `patches/series`. Łatka zawiera wyłącznie wywołania
   kodu `//nexus`, rejestracje i zmiany, których nie da się zrobić z zewnątrz.
3. **Nadpisania** — `overrides/src/…` kopiowane 1:1 na drzewo (ikony, `BRANDING`, tożsamość pakietów Linux).

`scripts/apply-patches.sh` przywraca czyste drzewo, nakłada serię, kopiuje nadpisania i uruchamia
`scripts/rebrand-strings.py` (nazwa produktu w napisach, ADR-0031).

### Nowa łatka

1. Zmień pliki w `chromium/src`.
2. Wygeneruj łatkę względem stanu po całej serii. Nie używaj `git diff` na drzewie roboczym, bo zawiera ono
   zmiany wszystkich łatek. Wzorzec:

   ```bash
   export GIT_INDEX_FILE=$(mktemp)
   git -C chromium/src read-tree HEAD
   for p in $(grep -v '^#' nexus-one-browser/patches/series); do
     git -C chromium/src apply --cached nexus-one-browser/patches/$p
   done
   git -C chromium/src diff -- <pliki> > nexus-one-browser/patches/NNNN-opis.patch
   ```

3. Sprawdź, że cała seria z nową łatką nakłada się na czyste drzewo (`git apply --cached` w pętli).
4. Dopisz łatkę do `patches/series` i do tabeli w `nexus-one-browser/README.md`.

### Strony WebUI (ADR-0002, ADR-0026)

- Strona: Lit + Mojo, `TopChromeWebUIController` dla paneli bocznych, `I18nMixinLit` i `loadTimeData`.
- Strona nie ma dostępu do sieci. Wywołania usług Nexus wykonuje handler C++ w procesie przeglądarki z tokenem
  konta (`PrimaryAccountAccessTokenFetcher`, własny `OAuthConsumerId` z zakresem usługi).
- Nazwa strony trafia do wariantów `WebUIName` w `tools/metrics/histograms/metadata/page/histograms.xml`.
- Zasoby stron dostają zakres identyfikatorów w `tools/gritsettings/resource_ids.spec` (kolejność rosnąca).
  Napisy Nexus mają zakres 200 identyfikatorów.
- Szablony przechodzą ESLint WebUI: bez getterów i zmiennych lokalnych w szablonie, obsługa zdarzeń nazwana
  `on<Kontekst><Zdarzenie>_`.

### Napisy i tłumaczenia (ADR-0035)

Nowy napis: wpis w `nexus/app/nexus_strings.grd` (angielski), tłumaczenie w
`nexus/app/translations/nexus_strings_pl.json`, potem `scripts/update-translations.py <chromium/src>`.

### Budowa

```bash
NEXUS_JOBS=24 nexus-one-browser/scripts/build.sh linux_x64_dev chrome
```

Na serwerze produkcyjnym budowa idzie w tle: `nohup nice -n 19 ionice -c3 … > logs/<nazwa>.log 2>&1 &`.
Warianty są w `nexus/build/args/`. Budowy oficjalne wymagają klucza CUP (B11), który potok wydań przekazuje
zmienną `NEXUS_GN_ARGS`.

### Testy E2E

`nexus-one-browser/test/e2e` (Playwright przez CDP na zbudowanej binarce). Tabela testów jest w README
nakładki. Harness uruchamia usługi z katalogów `dist`, więc przed testem zbuduj usługi (`pnpm build`).

## Usługi (Account, Cloud, Assistant)

```bash
pnpm install && pnpm build && pnpm lint && pnpm typecheck && pnpm test
```

- Testy działają na prawdziwych zależnościach w kontenerach (PostgreSQL, Redis, Mailpit, MinIO z KMS, ClamAV).
- Próg pokrycia: 95% linii i gałęzi, egzekwowany w konfiguracji Vitest.
- Kontrakt OpenAPI: `node service/dist/openapi.js packages/api-client/openapi.json`. Klient API generuje się
  z kontraktu.

## Infrastruktura

- Serwer aktualizacji: `cd nexus-infra/update-server && go test -coverpkg=./internal/... ./...`.
- Katalog wydań: `update-server catalog publish|rollout` (runbook, sekcja 4).
- Helm: `helm lint` w kontenerze `alpine/helm`. Nginx: `nginx -t` w kontenerze `nginx:1.29-alpine`.

## Bezpieczeństwo i wydajność

- `scripts/security-scan.sh` — gitleaks, osv-scanner, govulncheck, semgrep, hadolint, checkov, trivy.
- `node scripts/dast/run-zap.mjs <account|assistant>` — DAST uwierzytelniony według kontraktu OpenAPI.
- `node scripts/load/run-account-load.mjs` — NF-7 (k6). Mierz na hoście bez innego obciążenia.

## Zasady

- Każda istotna decyzja: ADR w formacie MADR i wiersz w `DECISIONS.md`.
- Conventional Commits. Commit po każdej zamkniętej bramce.
- W kodzie produkcyjnym nie ma atrap ani `TODO`. Test doubles są tylko w testach.
- Identyfikatory w kodzie po angielsku, dokumentacja po polsku.

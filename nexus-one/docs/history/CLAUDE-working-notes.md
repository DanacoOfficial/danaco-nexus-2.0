# Nexus One — obszar roboczy

Ekosystem Nexus One: przeglądarka na Chromium, usługi konta, synchronizacji, chmury i asystenta AI,
design system i infrastruktura. Zlecenie: pełna realizacja produkcyjna (bez MVP), praca ciągła.

## Zasady stałe

- Po wznowieniu pracy najpierw czytaj `PROGRESS.md`, potem `BLOCKERS.md`.
- Każda istotna decyzja — ADR w `docs/adr/` (format MADR) i wiersz w `DECISIONS.md`.
- Brak atrap w kodzie produkcyjnym, brak `TODO`/`FIXME`. Test doubles tylko w testach.
- Nie deklaruj wyniku bez uruchomienia polecenia, które go potwierdza.
- Pokrycie testami ≥ 95% linii i gałęzi kodu własnego, egzekwowane w konfiguracji testów od pierwszego commitu.
- Conventional Commits. Commit po każdej zamkniętej bramce fazy.
- Pracujesz sam — bez podagentów i workflow.
- Host to serwer produkcyjny: długie procesy w tle przez `nohup nice -n 19 ionice -c3 … > logs/<nazwa>.log 2>&1 &`,
  kompilacja Chromium z `-j 24`. Log czytaj przez `tail`, nigdy całego.
- Kod w językach: identyfikatory po angielsku (konwencja Chromium i ekosystemu TS); dokumentacja po polsku.
- Identyfikator techniczny asystenta AI w kodzie: `assistant` (ADR-0009); „Nexus Copilot” to wyłącznie nazwa marketingowa.

## Układ

Jedno repozytorium git całego projektu (ADR-0052), zdalne: `https://github.com/DanacoGroup/nexus-one`
(push przez `git -c credential.helper= -c 'credential.helper=!gh auth git-credential' push`). CI: `.github/workflows/`
(potok na komponent, uruchamiany zmianami w jego katalogu).

| Katalog | Rola | Git |
|---|---|---|
| `docs/` | research, architektura, ADR, bezpieczeństwo, wydajność (dokumenty przekrojowe) | to repozytorium |
| `nexus-one-browser/` | nakładka na Chromium: łatki, nadpisania, cele GN, WebUI, pakowanie, klient updatera | to repozytorium |
| `nexus-account/` | NestJS: konta, auth, MFA, passkeys, sesje, subskrypcje, serwer Sync | to repozytorium |
| `nexus-cloud/` | NestJS: pliki, kopie, wersje, udostępnianie | to repozytorium |
| `nexus-copilot/` | NestJS: brama modeli, adaptery, streaming | to repozytorium |
| `nexus-design-system/` | tokeny, komponenty Lit/React, motywy, branding | to repozytorium |
| `nexus-infra/` | Compose, Helm, Terraform, Nginx, serwer aktualizacji, monitoring | to repozytorium |
| `chromium/` | drzewo Chromium (`gclient`), poza gitem | — |
| `depot_tools/` | narzędzia Chromium, poza gitem | — |
| `logs/` | logi procesów w tle, poza gitem | — |

## Środowisko

```bash
export PATH=/danaco/nexus-one1/depot_tools:$PATH DEPOT_TOOLS_METRICS=0
. /etc/profile.d/51-danaco-cache.sh   # zmienne pamięci podręcznych Danaco
# Kontenery: bezrootowy podman z gniazdem zgodnym z Docker API (ADR-0012)
export DOCKER_HOST=unix:///run/user/$(id -u)/podman/podman.sock TESTCONTAINERS_RYUK_DISABLED=true
# pnpm: wspólny magazyn /danaco/programy/zasoby/pnpm/store jest tylko do odczytu dla konta (ADR-0017)
export PNPM_CONFIG_STORE_DIR=/danaco/cache/konta/admin/pnpm-store
```

Pułapka: `pkill -f <wzorzec>` zabija także własną powłokę, jeśli wzorzec występuje w poleceniu — używaj `pgrep -f '[x]yz'`.

## Polecenia per repozytorium

Polecenia uruchamia się w katalogu komponentu (sekcje poniżej).

### nexus-one-browser
- Synchronizacja drzewa: `CHROMIUM_ROOT=/danaco/nexus-one1/chromium nexus-one-browser/scripts/sync.sh`
- Nałożenie nakładki: `nexus-one-browser/scripts/apply-patches.sh`
- Budowa: `NEXUS_JOBS=24 nexus-one-browser/scripts/build.sh linux_x64_dev chrome` (warianty w `nexus/build/args/`)
- Tłumaczenia stron Nexus: edycja `nexus/app/translations/nexus_strings_<język>.json`, potem
  `python3 nexus-one-browser/scripts/update-translations.py chromium/src` (generuje `.xtb`, ADR-0035)
- Testy przeglądarkowe: `cd nexus-one-browser/test/e2e && node <test>.mjs <chrome> …` (sync-two-profiles,
  assistant-panel, assistant-local, nexus-scheme, workspaces, newtab, search-choice, family-policy; pomiary: perf-metrics)
- Nowa łatka: `git -C chromium/src diff -- <pliki> > nexus-one-browser/patches/NNNN-opis.patch` + wpis w `patches/series`
- Bramka F5 (dwa profile): `cd nexus-one-browser/test/e2e && pnpm install && node sync-two-profiles.mjs <chrome> <nexus-account/service>`
  (wymaga zbudowanego `dist` usługi Account i podmana)
- WebUI z Mojo nie ma dostępu do sieci — wywołania usług Nexus wykonuje handler C++ w procesie przeglądarki (ADR-0026)

### nexus-design-system
- `pnpm install && pnpm build && pnpm test && pnpm lint && pnpm typecheck`
- Assety marki (znak, assety platform, makieta kierunków; ADR-0019): `pnpm --filter @nexus/brand build`

### nexus-account
- Usługa: `pnpm --filter @nexus/account-service test` (Testcontainers na podmanie — zmienne ze „Środowisko”)
- Portal: `pnpm --filter @nexus/account-portal test`; E2E: zbuduj usługę i portal, potem `cd portal && npx playwright test`
  (`. /etc/profile.d/51-danaco-cache.sh` — przeglądarki Playwright w `/danaco/cache/playwright`)
- Kontrakt OpenAPI: `cd service && pnpm build && node dist/openapi.js ../packages/api-client/openapi.json`

### nexus-cloud, nexus-copilot
- `pnpm install && pnpm build && pnpm lint && pnpm typecheck && pnpm test` (Testcontainers; Cloud: MinIO z KMS i ClamAV)
- Kontrakt: `node service/dist/openapi.js packages/api-client/openapi.json`

### nexus-infra
- Serwer aktualizacji: `cd update-server && go test -coverpkg=./internal/... ./...` (`GOPATH`/`GOCACHE` w `/danaco/cache/konta/admin`)
- Helm bez klastra: `podman run --rm -v $PWD/helm:/charts:ro docker.io/alpine/helm:3.19.0 lint /charts/nexus-platform`
- Nginx: `nginx -t` w kontenerze `nginx:1.29-alpine` z `--add-host` dla upstreamów (`account`, `cloud`, `assistant`,
  `update-server`); `nginx/nexus.conf` montowany do `/etc/nginx/conf.d/`, `nginx/security-headers.conf` do
  `/etc/nginx/snippets/`

### Bramki dokumentacji
- F1: `scripts/verify-research-paths.sh`; F2: `scripts/verify-mermaid.sh`
- F10: `. /etc/profile.d/51-danaco-cache.sh && scripts/security-scan.sh` (w tle; wyniki `logs/security/`, ustalenia `docs/security/przeglad-f10.md`)

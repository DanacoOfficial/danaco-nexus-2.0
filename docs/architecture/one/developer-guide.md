<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/developer-guide.md -->
<!-- Responsibility:   Documents developer-guide.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Nexus One — przewodnik dewelopera

Dokument opisuje pracę z kodem repozytorium `nexus-one/kod` (Nexus 2.0). Decyzje stoją w `docs/adr/one/`, blokady zewnętrzne
w `docs/architecture/one/external-blockers.md`, architektura i plan w `dokumentacja/architektura-one.md` i `plan-wykonawczy-one.md`.

## Komponenty

| Katalog | Zawartość | Stos |
|---|---|---|
| `apps/one-browser/` | nakładka na Chromium: łatki, nadpisania, kod `//nexus`, testy E2E | C++, TypeScript + Lit, GN |
| `services/one-sync-server/` | serwer protokołu Chromium Sync | NestJS |
| `services/one-update-server/` | serwer aktualizacji Omaha 4 | Go |

## Środowisko

```bash
export PATH=$DEPOT_TOOLS_DIR:$PATH DEPOT_TOOLS_METRICS=0
export DOCKER_HOST=unix:///run/user/$(id -u)/podman/podman.sock TESTCONTAINERS_RYUK_DISABLED=true
```

Kontenery testów uruchamia bezrootowy podman przez gniazdo zgodne z Docker API (ADR-0012).

## Przeglądarka

### Model nakładki (ADR-0001)

Drzewo Chromium (`chromium/src`) nie jest wersjonowane w repozytorium projektu. Nakładka ma trzy warstwy:

1. **Kod `//nexus`** — katalog `apps/one-browser/nexus` dowiązany jako `chromium/src/nexus`: strony WebUI,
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
   for p in $(grep -v '^#' apps/one-browser/patches/series); do
     git -C chromium/src apply --cached apps/one-browser/patches/$p
   done
   git -C chromium/src diff -- <pliki> > apps/one-browser/patches/NNNN-opis.patch
   ```

3. Sprawdź, że cała seria z nową łatką nakłada się na czyste drzewo (`git apply --cached` w pętli).
4. Dopisz łatkę do `patches/series` i do tabeli w `apps/one-browser/README.md`.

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
DANACO_NEXUS_2_JOBS=24 apps/one-browser/scripts/build.sh linux_x64_dev chrome
```

Na serwerze produkcyjnym budowa idzie w tle: `nohup nice -n 19 ionice -c3 … > logs/<nazwa>.log 2>&1 &`.
Warianty są w `nexus/build/args/`. Budowy oficjalne wymagają klucza CUP (blokada „Klucz CUP serwera aktualizacji”), który potok wydań przekazuje
zmienną `DANACO_NEXUS_2_GN_ARGS`.

### Testy E2E

`tests/e2e/one` (Playwright przez CDP na zbudowanej binarce). Tabela testów jest w README
nakładki. Harness uruchamia usługi z katalogów `dist`, więc przed testem zbuduj usługi (`pnpm build`).

## Serwer Sync i serwer aktualizacji

```bash
pnpm install --frozen-lockfile && pnpm lint && pnpm test
go vet ./... && go test -coverpkg=./services/one-update-server/internal/... ./services/one-update-server/...
```

- Serwer Sync: `services/one-sync-server` (opis w `services/one-sync-server/README.md`).
- Serwer aktualizacji i katalog wydań: `services/one-update-server/README.md` (`update-server catalog publish|rollout`).
- Kontrola jakości: lokalnie `pnpm lint`, `pnpm test` oraz `go vet ./... && go test ./...`.

## Bezpieczeństwo

- `tools/one-security-scan.sh` — gitleaks, osv-scanner, govulncheck, semgrep.

## Zasady

- Każda istotna decyzja: ADR w formacie MADR w `docs/adr/one/`.
- Conventional Commits. Commit po każdej zamkniętej kontroli.
- W kodzie produkcyjnym nie ma atrap ani `TODO`. Test doubles są tylko w testach.
- Identyfikatory w kodzie po angielsku, dokumentacja po polsku.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

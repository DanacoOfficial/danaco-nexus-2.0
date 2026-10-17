# Architektura — Nexus One (`one`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy okien O1–O3, kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `architektura-one.md` (para: `plan-wykonawczy-one.md`) |
| Składnik | `one` — Nexus One, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-one/kod` (repozytorium wewnętrzne aplikacji `nexus-one`; w `DanacoGroup/danaco-nexus-2.0` jako `nexus-one/` przez git subtree) |
| Pozycja w tabeli składników | `n = 8` (`architektura-nexus.md` rozdz. 0.3); wartości — rozdz. 0 |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów, kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), punkty rozszerzeń Premium (zał. A.8) i regułę „Free bez AI” (łączniki narzędzi agenta `one_*` są w `nexus-agent`). Transport zdarzeń, licznik przestrzeni i kontrakt aplikacji Free opisuje `solutions/04-r04.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość dla `one` |
|---|---|
| Identyfikator kodu, pozycja `n` | `one`, 8 |
| Repozytorium | `nexus-one/kod` |
| Porty | produkcja 9280 (HTTP) / 9281 (wewnętrzny); przedsionek składnika 9285 / 9286; przedsionek ekosystemu 9287 / 9288; procesy dodatkowe — rozdz. 0.1 |
| Konta, bazy, Valkey | `nexus-one`, `nexus-one-test`, `nexus-one-przedsionek`; bazy `nexus_one`, `nexus_one_test`, `nexus_one_przedsionek`; role `nexus_one_app`, `nexus_one_migrator`; klucze Valkey `one:*` |
| Hosty (wariant poddomen) | `one.danaco-nexus.pl`, `one.test.danaco-nexus.pl`, `one.przedsionek.danaco-nexus.pl` |
| Tokeny | `aud` = `nexus-one`; zakres aplikacji `nexus.one` (= `nexus.one.read` + `nexus.one.write`, zał. A.3), zakresy wąskie `nexus.one.sync` (protokół Sync) i `nexus.one.policy` (zasady profilu); zakres wewnętrzny `nexus.one.internal` z listą `x-nexus-clients`; klienci `nexus-one-desktop`, `nexus-one-android`, `nexus-one-service` |
| Zdarzenia | wydawca `one.*` (strumień `nexus:events:one`); grupa odbiorcza `one.events`; lejek `one.premium_extension.viewed` / `.activated` (`POST /api/one/v1/premium-extension-events`) |

Architektura i plan są parą (`plan-wykonawczy-one.md`); numeracja rozdziałów pochodzi z opracowania źródłowego. Kroki planu mają identyfikatory `one.01` …; kroki innych planów zapisuje się `<składnik>.<numer>`, kroki rozwiązań przekrojowych — `r04.R01`, `r04.K01`, `r07.01` … (`architektura-nexus.md` rozdz. 0.5).

### 0.1 Porty składnika

| Przesunięcie | Produkcja | Przedsionek składnika (`-przedsionek`) | Przedsionek ekosystemu (`-test`) | Proces i rola |
|---|---|---|---|---|
| `+0` | 9280 | 9285 | 9287 | serwer Sync i API `/api/one/v1/*` (`danaco-nexus-one-sync`), `/health/*` |
| `+1` | 9281 | 9286 | 9288 | serwer Sync — port wewnętrzny: `/api/one/v1/internal/*`, `/metrics` |
| `+2` | 9282 | z puli 9460–9499 | z puli 9460–9499 | serwer aktualizacji (Omaha `service/update2/json`, `repo/`), `/health/*` |
| `+3` | 9283 | z puli 9460–9499 | z puli 9460–9499 | serwer aktualizacji — port wewnętrzny: `/api/one/v1/internal/*`, `/metrics` |

Przesunięcia `+0` i `+1` mają w przedsionkach stałe porty `+5`/`+6` (składnik) i `+7`/`+8` (ekosystem); procesy dodatkowe przedsionków dostają porty z puli 9460–9499 przydzielane w rejestrze składników `nexus-platform/uslugi/skladniki.json` (rozstrzygnięcie 11).

### 0.2 Uzgodnienia z innymi dokumentami

| Sprawa | Ustalenie obowiązujące |
|---|---|
| Kanał dostępu Nexus Password do danych Sync | kontrakt REST `/api/one/v1/sync/*` (D-09, rozdz. 3.2) — zgodny z rozstrzygnięciami nr 6 i 9; wywołuje go BFF Nexus Password (serwer–serwer) i klienci natywni, bez CORS |
| Odbiorca i zakresy | jeden odbiorca `nexus-one` (rozstrzygnięcie nr 9); protokół Sync wymaga `nexus.one.sync`, zasady profilu — `nexus.one.policy`, pozostałe trasy — `nexus.one.read` / `nexus.one.write` (`architektura-tozsamosc.md` A.4.5, `architektura-nexus.md` zał. A.3); token z samym `nexus.password.*` dostaje 403; przeglądarki wydane przed `one.13` korzystają z okna przejściowego D-03 (`aud` `nexus-one-sync`, zakresy `nexus.sync`, `nexus.browser_policy` ≥ 180 dni, metryka `nexus_one_legacy_scope_total`, zamknięcie w `one.27`) |
| Usunięcie konta i eksport | konsument `identity.account.deleted` i `identity.account.export_requested` w grupie `one.events`, potwierdzenie `receipts` i część eksportu w `nexus-identity` (rozstrzygnięcia nr 4 i 5, rozdz. 3.7) |
| Port serwera Sync | zakres 8930–8999 zajęty i nieprzydzielany; docelowo blok 9280–9289 (rozdz. 0.1); 8960/8970 zwalniane w `one.01` i `one.04` |
| Zdarzenie resetu Sync | `one.sync.reset` (nazwa nadawcy) |
| Indeks historii Nexus One w Nexus Search | decyzja właściciela (S-1); do decyzji obowiązuje wariant lokalny: krok `one.29` i rozdz. 3.8 są warunkowe (wykonywane tylko przy odpowiedzi „tak”), suma planu bez `one.29` |

## 1. Cel i miejsce w ekosystemie

Nexus One to przeglądarka ekosystemu Nexus (Chromium 154 z nakładką Danaco) i jedyna aplikacja Free, która jest jednocześnie **nośnikiem całego ekosystemu** na komputerze i telefonie: strona startowa i panel boczny prowadzą do aplikacji Nexus Home, logowanie przeglądarki to logowanie kontem Nexus Home.

Co dostaje użytkownik Free po założeniu konta Nexus Home:

| Funkcja | Stan wyjściowy (źródło) | W Nexus 2.0 |
|---|---|---|
| Przeglądarka na Linux, Windows (macOS i Android jako kolejne kroki) | `linux_x64_dev`, `linux_x64_perf` zbudowane; `win_x64_dev` — `gn gen` przechodzi (`BLOCKERS.md` B1); instalator Windows linii 2 w `nexus-one-2/dist/windows/NexusOne2-154.0.8037.1004-win-x64.exe` | bez zmian funkcji, pakiety podpisane, aktualizacje z serwera aktualizacji `nexus-one` |
| Logowanie kontem Nexus | OIDC z PKCE do Nexusa (ADR-0050, łatki 0015–0017, `nexus/browser/signin/`) | logowanie kontem Nexus Home (`nexus-identity`), te same mechanizmy, tokeny z odbiorcą na API (rozdz. 3.5) |
| Synchronizacja zakładek, haseł, ustawień, grup kart, listy czytelniczej, otwartych kart | serwer Chromium Sync w `nexus-account` (ADR-0005, ADR-0022), tryb Sync na tokenach Nexusa (`nexus-account/service/src/nexus-sync/`) | serwer Sync w `nexus-one/sync-server`, uwierzytelniany wyłącznie tokenami Nexus Home |
| Szyfrowanie end-to-end frazą synchronizacji | ADR-0014 (obowiązkowa fraza dla danych wrażliwych), `SENSITIVE_TYPES` w `sync.service.ts:31-38`; fraza ≥ 12 znaków (`signin_app.ts:104`) | bez zmian; dodatkowo ocena siły zxcvbn ≥ 3 (wymaganie KS8); typy haseł i passkeys dostępne dla Nexus Password przez kontrakt REST `/api/one/v1/sync/*` na tej samej ścieżce zapisu (`SyncService.commitEntity`) |
| Strona nowej karty i panel boczny | `chrome://nexus-newtab` (łatka 0008, ADR-0034, ADR-0047), `chrome://nexus-sidebar.top-chrome` (łatka 0011, ADR-0038) | strona startowa ekosystemu: przełącznik aplikacji Nexus Home, pole Nexus Search z wynikami lokalnymi (historia, zakładki) i z indeksu użytkownika, licznik powiadomień, karty Calendar i Cloud, notatki |
| Notatki w panelu bocznym | pliki Markdown w folderze `Nexus/Notatki` w chmurze (`nexus_sidebar_page_handler.cc:69-75`, `ListNotes`/`ReadNote`/`SaveNote`) | klient API notatek `nexus-calendar` (`/api/calendar/v1/notes*`, kontrakt `architektura-calendar.md` rozdz. 10.2) |
| Powiadomienia | brak; Web Push wyłączony razem z GCM (łatka 0013, ADR-0041) | licznik i powiadomienia systemowe z centrum powiadomień Nexus Home (r07) przez SSE |
| Workspaces | zapisane grupy kart, typ Sync `SAVED_TAB_GROUP` (ADR-0033, łatka 0007) | bez zmian |
| Zapis pobrań i kopia profilu w chmurze | ADR-0040, `nexus/browser/cloud/profile_backup.cc` | zapis w Nexus Cloud przez poświadczenia WebDAV urządzenia (`cloud.15`); kopia profilu w folderze `Kopie zapasowe/Nexus One/` z limitami `architektura-cloud.md` rozdz. 0.6 (rozdz. 8.4) |
| Historia przeglądania w Nexus Search | brak; historia nie synchronizuje się przy obowiązkowej frazie (`history_data_type_controller.cc:109-112`, ADR-0014) | warunkowo (decyzja S-1), **tylko po włączeniu zgody** „Historia w Nexus Search” (domyślnie wyłączona): przeglądarka wysyła adres bez zapytania i fragmentu, tytuł i czas wizyty do indeksu historii `nexus-one`, skąd pobiera je indeksator Nexus Search (rozdz. 3.8, `architektura-search.md` D-04 wariant A) |
| Ochrona przed złośliwymi stronami | otwarte listy zagrożeń (ADR-0044) | listy dystrybuowane przez serwer aktualizacji `nexus-one` |
| Profile prywatne, firmowe i rodzinne | zasady z konta (ADR-0037, łatka 0010, `nexus/browser/policy/`) | zasady z `GET /api/one/v1/profile-policy` (dane rodzin i organizacji z `nexus-identity`) |
| Asystent, „Zapytaj Nexus”, tryb lokalny z Ollamą | łatka 0005, ADR-0028, ADR-0030, ADR-0047 | **brak w Free**; asystent i „Zapytaj Nexus” to punkty rozszerzeń Premium (rozdz. 7); tryb lokalny z Ollamą wygaszony (decyzja D-04) |

Miejsce w ekosystemie: aplikacja Free (warstwa 2) na fundamencie (`nexus-identity`, `nexus-billing`, `nexus-design`, `nexus-platform`, `nexus-home`); magazyn prawdy haseł i passkeys dla Nexus Password (typy Sync, kontrakt REST); źródło zdarzeń `one.device.registered`, `one.device.removed` dla `home.notifier` (r07) i `one.sync.reset`, `one.sync.keys_changed` dla Nexus Password; klient API Nexus Calendar (notatki, najbliższe wydarzenia), Nexus Cloud (WebDAV urządzenia), `nexus-billing` (stan przestrzeni), Nexus Search (podpowiedzi), centrum powiadomień Nexus Home (licznik, strumień SSE). Nexus One zasila indeks Nexus Search **wyłącznie historią i wyłącznie po zgodzie użytkownika** (`one.history.changed`, `search-documents` — rozdz. 3.8); zakładki i lista czytelnicza są przeszukiwane tylko lokalnie (zaszyfrowane frazą).

### 1.1 Rozstrzygnięcie: linia 1 i linia 2

| Element | Linia 1 `nexus-one-1` (przejęta 06.10.2026 do `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/nexus-one`) | Linia 2 (kod Nexus One linii 2, `zrodla-z-nexus-1-0.md`) | Rozstrzygnięcie |
|---|---|---|---|
| Kod przeglądarki, łatki, WebUI | 18 łatek (`nexus-one-browser/patches/series`, 2514 wierszy), `//nexus` (C++ + Lit + Mojo), Chromium 154.0.8037.57 | 19 łatek innego kształtu (`010-build-hooks.patch` … `190-omnibox-ask.patch`), osobne WebUI (`webui/src/pages`) | **linia 1 wiążąca**; łatki linii 2 nie przechodzą |
| Serwer Sync | NestJS, tryb Sync (`dist/sync-main.js`), tabele `sync_accounts`, `sync_entities`, tokeny Nexusa przez JWKS | NestJS z własnymi kontami (`apps/api`, schemat `account.*`, `sync.entities`, `sync.stores`) | **linia 1**; dane produkcyjne linii 2 migrowane albo odtwarzane (migracja z Nexusa 1.0 — poza planem 2.0) |
| Serwer aktualizacji | Go (`nexus-infra/update-server`, Omaha 4, CUP ECDSA P-256 v1) | Node (`node:http` + zod, ADR-0029 linii 2), klucz CUP v2 | **linia 1 (Go)**; funkcja scalania list zagrożeń z linii 2 (ADR-0044 linii 2) przepisana do Go |
| Pakiety Linux | potok `release-linux.yml` (deb/rpm z `//chrome/installer/linux`, ADR-0039, łatka 0012) | `dist/*.deb`, `*.rpm`, `*.tar.xz` 154.0.8037.57/1002/1003/1004, `dist/repo` (apt `dists/stable`, `pool/main`, `rpm/repodata`, `nexus-one.asc`, `nexus-one.repo`), `nexus-infra/deploy/publish-packages.sh` | potok z linii 1; **z linii 2 przechodzi**: schemat numeracji `MAJOR.MINOR.BUILD.(1000+n)`, układ repozytorium apt/rpm i skrypt `publish-packages.sh` (po przepięciu na klucz OpenPGP linii 1, ADR-0045) |
| Windows | `win_x64_dev`, tożsamość Danaco Group\Nexus One, łatka 0018 (ADR-0051), budowa przerwana 01.10 | budowa krzyżowa (ADR-0039 linii 2), instalator `NexusOne2-…-win-x64.exe`, `publish-windows.sh` (CRX3 + `releases.json`), `UpdaterSetup.exe` (ADR-0050 linii 2, „proponowana”) | tożsamość instalacji z linii 1 (0018); **z linii 2 przechodzi**: procedura budowy krzyżowej, pakowanie CRX3 instalatora i podejście `UpdaterSetup.exe` — przepięte na katalog serwera Go (`update-server catalog publish`) |
| Usługi na serwerze | `nexus-one-sync-przedsionek` (127.0.0.1:8970, aktywna); produkcja `nexus-one-sync` niezałożona | `nexus-one2@przedsionek`, `nexus-one2@produkcja` (Docker Compose: PostgreSQL 18, Valkey, `account-api`, `account-sync`, `update-server`; Sync produkcji na 127.0.0.1:8991 według audytu 06), `nexus-one2-zagrozenia@*.timer` | po przełączeniu wszystkie wygaszane; zostają wyłącznie jednostki `danaco-nexus-one-*` z rejestru składników `nexus-platform` |
| Repozytorium | zdalne `DanacoGroup/nexus-one` (ADR-0052; dziś zarchiwizowane — `architektura-nexus.md` rozstrzygnięcie 28), `main` fb7b82f | to samo zdalne, kopia robocza z 2026-10-01 | `nexus-one/kod` (repozytorium wewnętrzne aplikacji `nexus-one`) **jest** repozytorium docelowym (przebudowa krokami scalanymi lokalnie, historia zachowana); kod linii 2 (`zrodla-z-nexus-1-0.md`) nie jest składnikiem 2.0 i pozostaje poza zakresem planu |

### 1.2 Rozstrzygnięcie: los komponentów linii 1

| Komponent | Los | Dokąd | Warunek wygaszenia |
|---|---|---|---|
| `nexus-one-browser` | przechodzi | `nexus-one/browser` | — |
| `nexus-account` — tryb Sync (`src/sync`, `src/nexus-sync`, `drizzle-sync`, `sync-main.ts`) | przechodzi | `nexus-one/sync-server` | — |
| `nexus-account` — konta, logowanie, MFA, passkeys, OAuth, SSO, rodziny, subskrypcje, RODO, portal (`src/auth`, `oauth`, `organizations`, `families`, `subscriptions`, `privacy`, `sessions`, `tokens`, `me`, `browser`, `portal/`, `packages/api-client`) | **wygaszane** — własne konta Nexus One przestają istnieć; kod i testy są specyfikacją zachowania dla `nexus-identity` (`architektura-tozsamosc.md`, warunek W4 tamtego planu) i `nexus-billing` | w `nexus-one` po `one.02` nie ma tych modułów; specyfikacja pozostaje pod znacznikiem git `nexus-account-specyfikacja` (`one.01`) | `tozsamosc.21` („wygaszenie `nexus-mail-accounts` i funkcji kont `nexus-account`”) potwierdza odpowiedniki z testami |
| `nexus-infra/update-server` | przechodzi | `nexus-one/update-server` (docelowo możliwe przeniesienie do `nexus-platform` przy `r09.09` — D-16) | — |
| `nexus-infra/sync` (`wydanie.sh`, `renderuj.sh`, `szablony/`) | przechodzi po dostosowaniu do `nexus-platform` | `nexus-one/deploy` | — |
| `nexus-infra/compose`, `helm`, `terraform`, `nginx` | **wygaszane** (od ADR-0042 tylko referencyjne) | — | krok `one.01` |
| `nexus-cloud` | **wygaszany** (ADR-0042); wzorce tus, wersji i ClamAV ocenione przez `architektura-cloud.md` (1.2.2: ClamAV jako `files_antivirus`, reszta odrzucona) | — | krok `one.01` |
| `nexus-copilot` | **wygaszany** (ADR-0042); pośrednik modeli nie przechodzi — Agent Nexus (`architektura-agent-nexus.md`) zastępuje go w całości; kryterium `agent-nexus.19` (`rg -l 'nexus_assistant_url\|v1/assistant'` w `nexus-one` = 0) spełniają `one.01` i `one.13` | — | krok `one.01` |
| `nexus-design-system` (`packages/tokens`, `lit`, `react`, `styles`, `brand`, `apps/storybook`, `apps/gallery`) | **wkład do `nexus-design`** (`architektura-design.md`): tokeny W3C, komponenty Lit (jedyne użyteczne w WebUI Chromium), znak „satelita” (ADR-0046) | `nexus-design` | `design.17` usuwa `nexus-one/nexus-design-system` po migracji WebUI (`design.16`) |
| `docs/` (ADR 0001–0052, research, runbook) | przechodzi; ADR zastąpione decyzjami Nexus 2.0 dostają status „zastąpiona” | `nexus-one/docs` | — |

## 2. Repozytorium `nexus-one` i moduły

Repozytorium: `nexus-one/kod` (repozytorium wewnętrzne aplikacji `nexus-one`, z historią dawnego repozytorium `nexus-one`). Przebudowa w miejscu krokami scalanymi lokalnie (`git mv`), bez nowego repozytorium — historia wszystkich komponentów jest już w nim scalona (ADR-0052).

```
nexus-one/
├── apps/browser/                      # z nexus-one-browser/ (ADR-0001: nakładka, nie fork)
│   ├── CHROMIUM_VERSION, CHROMIUM_REVISION
│   ├── nexus/                    # //nexus: app/ (napisy, tłumaczenia), browser/ (signin, policy, cloud, weather,
│   │                             #   notifications, premium, ui/webui/{newtab,sidebar,signin,workspaces}, resources/),
│   │                             #   build/ (args, config.gni), common/, installer/linux, test/ (sync-vectors)
│   ├── overrides/src/            # nadpisane pliki (branding, ikony)
│   ├── patches/                  # series + łatki 0001–0018 (+ zmiany w krokach planu)
│   ├── scripts/                  # sync.sh, apply-patches.sh, build.sh, rebrand-strings.py, update-translations.py,
│   │                             #   import-design-tokens.sh, import-brand-assets.sh, verify-linux-package.sh
│   └── test/e2e/                 # harness.mjs + testy przeglądarkowe (*.mjs)
├── extensions/premium.json         # deklaracja punktów rozszerzeń Premium (format architektura-nexus.md zał. A.8); w artefakcie meta/premium-extensions.json
├── apps/sync-server/                  # z nexus-account/service — wyłącznie tryb Sync (NestJS 12, Fastify, Drizzle, PostgreSQL)
│   ├── src/
│   │   ├── main.ts               # z sync-main.ts
│   │   ├── protocol/             # z src/sync/protocol.ts (podzbiór sync.proto, specificsInfo, DataTypeId)
│   │   ├── sync/                 # z src/sync/sync.service.ts, sync.controller.ts (protokół wyłącznie dla przeglądarki)
│   │   ├── sync-rest/            # nowe: kontrakt REST dla Nexus Password /api/one/v1/sync/{keys,credentials,...}
│   │   │                         #   na publicznej metodzie SyncService.commitForTypes (opakowanie commitEntity)
│   │   ├── history-index/        # nowe: zgoda, przyjmowanie wpisów historii, search-documents (rozdz. 3.8)
│   │   ├── auth/                 # z src/nexus-sync/nexus-token.guard.ts (JWKS Nexus Home, odbiorca nexus-one,
│   │   │                         #   przejściowo nexus-one-sync; macierz zakres × trasa, świeże MFA: acr=urn:nexus:acr:mfa)
│   │   ├── token-bridge/         # z src/nexus-sync/gaia-bridge.controller.ts (warstwa zgodności tokenów, ADR-0050)
│   │   ├── api/                  # nowe: /api/one/v1/* (urządzenia, stan i reset Sync, kanały, pobrania, zasady profilu,
│   │   │                         #   premium-extension-events)
│   │   ├── events/               # nowe: event_outbox i przekaźnik (@nexus/events, `solutions/04-r04.md` rozdz. 5.11), typy one.*,
│   │   │                         #   konsument grupy one.events
│   │   ├── account-lifecycle/    # nowe: konsument identity.account.deleted (grupa one.events), część eksportu (`solutions/04-r04.md` rozdz. 7)
│   │   ├── common/               # wydzielone z src/common (problem.ts, crypto.ts FieldCipher, logger), rate-limit
│   │   └── health/               # z sync-health.controller.ts, przepisane na /health/live, /health/ready (rozstrzygnięcie 10)
│   ├── drizzle/                  # z drizzle-sync/ + nowe migracje
│   └── test/                     # z test/sync.test.ts, nexus-sync.test.ts, sync-client.ts + nowe
├── apps/update-server/                # z nexus-infra/update-server (Go): cmd/update-server, internal/{catalog,cup,omaha,server}
│   ├── internal/threats/         # nowe: scalanie list zagrożeń (przepisane z linii 2, ADR-0044)
│   └── internal/health/          # nowe: /health/live, /health/ready na porcie usługi, Caddy ich nie wystawia (rozstrzygnięcie 10)
├── tools/packaging/
│   ├── linux/                    # publish-packages.sh (z linii 2), klucz publiczny repozytorium (ADR-0045)
│   ├── windows/                  # publish-windows.sh (z linii 2, przepięty na `update-server catalog publish`), UpdaterSetup
│   └── android/                  # F15 (one.26): podpis AAB/APK, assetlinks
├── deploy/                       # z nexus-infra/sync: wydanie.sh, renderuj.sh, szablony jednostek danaco-nexus-one-*
└── docs/                         # adr/, architecture/, contracts/ (sync-password.md), operations/runbook.md, security/, user/
```

| Moduł | Technologia | Uzasadnienie z istniejącego kodu |
|---|---|---|
| `browser` | C++ (Chromium 154), TypeScript + Lit + Mojo w WebUI, GN/siso | ADR-0001, ADR-0002; WebUI bez dostępu do sieci, wywołania usług w procesie przeglądarki (ADR-0026) |
| `sync-server` | Node ≥ 24, NestJS 12 + Fastify, Drizzle, zod 4, `jose` (JWKS), pino | działający tryb Sync na przedsionku (`nexus-one-sync-przedsionek`); serwer przechowuje `specifics` jako nieprzezroczyste bajty (ADR-0022), więc nie wymaga zmian schematu przy kolejnych wersjach Chromium; przepisanie do Pythona/FastAPI odrzucone — brak zysku, ryzyko regresji protokołu; wariant TypeScript szkieletu usługi `solutions/04-r04.md` rozdz. 15.3 (S1–S15) |
| `update-server` | Go (biblioteka standardowa `net/http`), katalog JSON z walidacją | `internal/catalog/catalog.go` (aplikacje, kanały, rollout, pakiety pełne i różnicowe), `internal/cup` (CUP-ECDSA), testy `go test -coverpkg=./internal/...` |
| `packaging` | bash, `dpkg-scanpackages`, `gpg`, `crx3_build_action` z drzewa Chromium | skrypty linii 2 działające na produkcji linii 2 (`dist/repo`) |
| `extensions/premium.json` | JSON (format `architektura-nexus.md` zał. A.8, plik w korzeniu repozytorium) | wymaganie kontraktu aplikacji Free (`solutions/04-r04.md` rozdz. 15); z deklaracji generowany rejestr C++ punktów i test E2E warstwy 4 |

Jeden proces serwera (`sync-server`) obsługuje protokół Sync, kontrakt REST dla Nexus Password, indeks historii i `/api/one/v1/*` (D-17): wszystkie części dzielą bazę, blokadę wiersza konta (`lockAccount`), outbox i strażnika tokenów, a protokół i kontrakt REST — jedną ścieżkę zapisu (`commitEntity`); osobny proces podwoiłby połączenia z bazą bez rozdzielenia odpowiedzialności.

## 3. Interfejsy

### 3.1 Protokół Chromium Sync (serwer `sync-server`)

| Metoda | Trasa (po zdjęciu prefiksu przez Caddy) | Opis | Uwierzytelnienie |
|---|---|---|---|
| `POST` | `/v1/sync/command` | protokół Chromium Sync (`ClientToServerMessage` protobuf: `COMMIT`, `GET_UPDATES`, `CLEAR_SERVER_DATA`); semantyka `LoopbackServer` z wykrywaniem konfliktów, partie 500 encji (ADR-0022); **wyłącznie klient przeglądarki Nexus One** | access token Nexus Home (`Authorization: Bearer` albo `OAuth`); macierz niżej |
| `POST` | `/oauth2/v4/token` | warstwa zgodności tokenów Chromium: odświeżenie przez `/oauth/token` `nexus-identity`, łączenie równoległych odświeżeń (60 s, klucz SHA-256 tokenu, tylko pamięć), 503 przy braku odpowiedzi dostawcy (ADR-0050 pkt 5) | refresh token Nexus Home klienta `nexus-one-desktop`/`nexus-one-android` |
| `GET` | `/oauth2/v1/userinfo` | profil OIDC dla silnika tokenów Chromium | access token |
| `POST` | `/o/oauth2/revoke` | wylogowanie przeglądarki → `/oauth/revoke` (RFC 7009) w `nexus-identity` | refresh token |

Kontrola zdrowia nie jest wystawiana na porcie publicznym: `GET /health/live` i `GET /health/ready?rodzaj=lekka|ciezka` działają na porcie usługi; Caddy nie wystawia `/health/*` (rozstrzygnięcie 10, rozdz. 3.3, 9).

Macierz odbiorców i zakresów na `/v1/sync/command` (zmiana strażnika `NexusTokenGuard` według `architektura-tozsamosc.md` A.7.3, dziś stałe `SYNC_AUDIENCE = 'nexus-one-sync'`, `SYNC_SCOPE = 'nexus.sync'` w `nexus-sync/nexus-token.guard.ts:16-17`):

| Odbiorca (`aud`) | Zakres | `GET_UPDATES` | `COMMIT` | `CLEAR_SERVER_DATA` | Klient |
|---|---|---|---|---|---|
| `nexus-one` (przejściowo `nexus-one-sync` — D-03) | `nexus.one.sync` (przejściowo `nexus.sync` — D-03) | wszystkie typy | wszystkie typy; reguły E2E bez zmian (`SENSITIVE_TYPES`, zakaz zejścia z `CUSTOM_PASSPHRASE`, `sync.service.ts:326-344`) | wyłącznie z tokenem świeżego uwierzytelnienia: `acr` = `urn:nexus:acr:mfa` i `auth_time` ≤ 300 s (oświadczenia access tokenu według `architektura-tozsamosc.md`, tabela tokenów; `acr` = `mfa` wtedy, gdy `amr` zawiera `mfa`); inaczej 401 `fresh_mfa_required` (KS5) | Nexus One desktop i Android |
| `nexus-one` | tylko `nexus.password.write` albo `nexus.password.read` | 403 `brak-uprawnien` | 403 | 403 (KS2, KS5) | — (Nexus Password używa kontraktu REST, rozdz. 3.2) |
| inny niż `nexus-one` albo brak | — | 401 | 401 | 401 | — |

Reguły wspólne protokołu i kontraktu REST (nowe w kroku `one.08`):

| Reguła | Realizacja |
|---|---|
| odrzucanie słabego wyprowadzenia klucza (KS6) | zapis encji `NIGORI` (protokół `COMMIT` i `PUT /api/one/v1/sync/keys`) z `custom_passphrase_key_derivation_method` = `PBKDF2_HMAC_SHA1_1003` (`nigori_specifics.proto:234-256`) → protokół: błąd `COMMIT` dla encji; REST: 422 `kdf_not_allowed`; dopuszczalne wyłącznie `SCRYPT_8192_8_11`; przed wdrożeniem zapytanie o istniejące węzły PBKDF2 na przedsionku (wynik w raporcie kroku `one.08`) |
| konto usunięte (`solutions/04-r04.md` rozdz. 7.1 wym. 5) | dziś `lockAccount` zakłada konto przy pierwszym żądaniu (`sync.service.ts:124-131`); po usunięciu wpis w `sync_account_tombstones` powoduje 401 `konto-nieaktywne` zamiast ponownego założenia — przeglądarka z tokenem ważnym jeszcze ≤ 15 min nie odtworzy danych |
| zdarzenia po zmianach kluczy | `CLEAR_SERVER_DATA` i `POST /api/one/v1/sync/reset` publikują `one.sync.reset`, a zapis węzła `NIGORI` (protokół albo `PUT /sync/keys`) — `one.sync.keys_changed` (KS7); oba w tej samej transakcji co zmiana (`event_outbox`) |
| jedna ścieżka zapisu | trasy REST wywołują publiczną metodę `SyncService.commitForTypes(userId, entities, allowedTypes)`, która w tej samej transakcji i pod tą samą blokadą wiersza konta (`lockAccount`) wywołuje prywatne dziś `commitEntity` (`sync.service.ts:307`); reguły `SENSITIVE_TYPES` (w. 326) i wykrywanie konfliktów są wspólne dla obu kanałów |

Adresy publiczne Sync wkompilowane w wydane przeglądarki: `https://one.danaco-nexus.pl/nexus-one/sync/` (produkcja), `https://test.danaco-nexus.pl/nexus-one/sync/` (przedsionek ekosystemu); przeglądarka bierze je z argumentów GN `nexus_account_url`, `nexus_sync_url` (`browser/nexus/build/config.gni`) i przełączników `--google-apis-url`, `--sync-url`. Trasa `/nexus-one/sync/*` na hoście `one.danaco-nexus.pl` zostaje w obu wariantach adresów (rozstrzygnięcie 18; rejestr `architektura-platforma.md` część E 5.3).

Typy danych synchronizowane (numer pola w `EntitySpecifics` — `components/sync/protocol/entity_specifics.proto` Chromium 154):

| Typ Chromium | Numer pola | Treść | Szyfrowanie | Konsument poza przeglądarką |
|---|---|---|---|---|
| `BOOKMARKS` | 32904 | zakładki | kluczem frazy (tryb „szyfruj wszystko”) | — |
| `PASSWORDS` | 45873 | hasła (`PasswordSpecifics.encrypted` = `EncryptedData` z `PasswordSpecificsData`) | **zawsze** kluczem frazy; serwer odrzuca niezaszyfrowane (`SENSITIVE_TYPES`) | **Nexus Password (`architektura-password.md`)** — kontrakt REST `/api/one/v1/sync/credentials?type=passwords`, odbiorca `nexus-one`, zakresy `nexus.password.*` |
| `WEBAUTHN_CREDENTIAL` | 895275 | passkeys: `sync_id`, `credential_id`, `rp_id`, `user_id`, `user_name`, `user_display_name`; klucz prywatny w `oneof encrypted_data` | treść encji kluczem frazy; klucz prywatny dodatkowo kluczem „domeny bezpieczeństwa” (pola 9/12/19 `webauthn_credential_specifics.proto:188-200`) | **Nexus Password (`architektura-password.md`)** — `/api/one/v1/sync/credentials?type=passkeys`; wykaz i usuwanie (`architektura-password.md` 11) |
| `PREFERENCES` | 37702 | ustawienia synchronizowalne | kluczem frazy | — |
| `PRIORITY_PREFERENCE` | 163425 | ustawienia priorytetowe | kluczem frazy | — |
| `SAVED_TAB_GROUP` | 1004874 | Workspaces (ADR-0033) | kluczem frazy | — |
| `READING_LIST` | 411028 | lista czytelnicza | kluczem frazy | — |
| `SESSION` | 50119 | otwarte karty na innych urządzeniach | kluczem frazy | — |
| `THEME`, `EXTENSION`, `SEARCH_ENGINE` | 41210, 48119, 88610 | motyw, rozszerzenia, wyszukiwarki | kluczem frazy | — |
| `DEVICE_INFO` | 154522 | urządzenia profilu (nazwa, typ, `cache_guid`, ostatnia aktywność) | **nieszyfrowane** (polityka Chromium) | API `/api/one/v1/devices`, część eksportu `devices.json` |
| `NIGORI` | 47745 | pęk kluczy zaszyfrowany kluczem z frazy, parametry wyprowadzenia (scrypt, sól) | — | Nexus Password: `GET`/`PUT /api/one/v1/sync/keys` |
| `AUTOFILL`, `AUTOFILL_PROFILE`, `CONTACT_INFO`, `WIFI_CONFIGURATION` | 31729, 63951, 1034378, 662827 | dane formularzy | zawsze kluczem frazy (`SENSITIVE_TYPES`) | — |
| `HISTORY` | 963985 | historia | **nie synchronizuje się**: Chromium zatrzymuje typ przy „szyfruj wszystko” (`history_data_type_controller.cc:109-112`), a ADR-0014 wymusza frazę | brak przez Sync; indeks historii dla Nexus Search osobnym kanałem i tylko po zgodzie (rozdz. 3.8, D-06) |

### 3.2 Kontrakt danych haseł i passkeys dla Nexus Password (`architektura-password.md`)

Rozstrzygnięcie (D-09, wspólne z `architektura-password.md` 3.1): **Nexus Password korzysta z kontraktu REST `nexus-one`** `/api/one/v1/sync/{keys,credentials,credentials:commit,status}` z odbiorcą `nexus-one` i zakresami `nexus.password.write`, `nexus.password.read`. Natywny protokół `POST /v1/sync/command` pozostaje wyłącznie kanałem przeglądarki Nexus One. Uzasadnienie wyboru (z `architektura-password.md` 3.1 i `struktura-ekosystemu.md`): typy ograniczone samą trasą (inne typy nieosiągalne konstrukcyjnie, bez filtra w rdzeniu protokołu przenoszonym bez zmian w kroku `one.02`); klienci webowy i mobilni (r09) implementują JSON i dekodowanie samych `specifics`, a nie pełny `ClientToServerMessage` ze znacznikami postępu i `store_birthday`; zgodność z `architektura-nexus.md` rozdz. 4 i zał. A (prefiks, `problem+json`, kursor). Wariant odrzucony: protokół natywny z odbiorcą `nexus-password` — filtr typów w `GetUpdates` i `Commit`, implementacja protokołu w trzech klientach. Drugiej ścieżki zapisu nie ma: obie trasy kończą w tej samej metodzie `commitEntity` pod tą samą blokadą konta (rozdz. 3.1). Kontrakt wywołuje BFF Nexus Password (klient `nexus-password-web`, token z `resource=nexus-one`, RFC 8707) i klienci natywni r09; przeglądarka użytkownika nie wywołuje `nexus-one` bezpośrednio, więc trasy nie mają CORS (KS10).

Magazynem prawdy haseł i passkeys jest serwer Sync. Serwer nie zna treści (ADR-0014); odszyfrowanie i szyfrowanie wykonuje klient Nexus Password po podaniu frazy synchronizacji. Trasy zwracają i przyjmują `specifics` **bajt w bajt** jak w `sync_entities.specifics` (base64 serializacji `EntitySpecifics`).

Trasy kontraktu (dokument `docs/contracts/sync-password.md` w `nexus-one`, wersjonowany; zmiana wymaga PR z akceptacją `architektura-password.md`; schemat w `meta/openapi.json`):

| Metoda | Trasa | Treść | Zakres | Błędy swoiste |
|---|---|---|---|---|
| `GET` | `/api/one/v1/sync/keys` | węzeł `NIGORI`: `{entity_id, version, passphrase_type, keybag, kdf_method, kdf_salt}` (`keybag` = base64 `EncryptedData`) | `nexus.password.write`, `nexus.password.read` | 409 `passphrase_required`, gdy konto nie ma `CUSTOM_PASSPHRASE` |
| `PUT` | `/api/one/v1/sync/keys` | nowy węzeł `NIGORI` przy zmianie frazy (`{specifics}`), `If-Match: "<version>"`; nowy `keybag` musi zawierać wszystkie poprzednie klucze (`architektura-password.md` 8.3) | `nexus.password.write` + `acr=urn:nexus:acr:mfa`, `auth_time` ≤ 300 s | 412 przy niezgodnej wersji; 422 `kdf_not_allowed` (PBKDF2); 422 `passphrase_downgrade` przy `KEYSTORE_PASSPHRASE`/`IMPLICIT_PASSPHRASE` (reguła `sync.service.ts:344`); 401 `fresh_mfa_required` |
| `GET` | `/api/one/v1/sync/credentials?type=passwords\|passkeys&since=<version>&cursor=&limit=` | `{items: [{entity_id, type, version, client_tag_hash, deleted, mtime, specifics}], next_cursor, max_version}`; `limit` ≤ 200, kursor podpisany (`solutions/04-r04.md` S4) | `nexus.password.write`, `nexus.password.read` | 422 dla innego `type` |
| `POST` | `/api/one/v1/sync/credentials:commit` | `{entities: [{entity_id?, type, base_version, client_tag_hash, deleted, specifics}]}` (≤ 100); zapis atomowy całej partii; odpowiedź `{results: [{entity_id, version}]}` | `nexus.password.write` | 409 `conflict` z `conflicts: [{entity_id, current}]` i bez zapisu żadnej encji; 422 `ciphertext_required` (hasło bez `encrypted`, `SENSITIVE_TYPES`); 422 `type_not_allowed` (`specifics` innego typu niż hasło lub passkey) |
| `GET` | `/api/one/v1/sync/status` | liczby encji na typ, `version`, `passphrase_type`, rozmiar w bajtach, data ostatniego zapisu | `nexus.one.read`, `nexus.password.read` (oraz zakresy zapisu) | — |
| `POST` | `/api/one/v1/sync/reset` | rozdz. 3.3 | `nexus.one.write` + świeże MFA | **403** dla każdego tokenu z samym `nexus.password*` (KS5) |

Macierz zakres × trasa dla odbiorcy `nexus-one` (KS2, KS3): token z samym `nexus.password.write` albo `nexus.password.read` ma dostęp wyłącznie do pięciu tras powyżej (bez `reset`); każda inna trasa `/api/one/v1/*` → 403 `brak-uprawnien`; `nexus.password.read` + `PUT /sync/keys` albo `POST /sync/credentials:commit` → 403.

CORS (KS10): żadna trasa `nexus-one` nie wysyła nagłówków CORS; preflight z dowolnego źródła → brak `Access-Control-Allow-Origin`.

Kształt danych (typy Chromium 154):

| Element | Kształt | Źródło |
|---|---|---|
| `EncryptedData` | `{ key_name, blob }`; `blob` = Nigori: AES-128-CBC + HMAC-SHA256 (`components/sync/model/crypto/nigori.cc`), klucz z frazy przez scrypt `N=8192, r=8, p=11` z solą z `NigoriSpecifics` (`custom_passphrase_key_derivation_salt`); PBKDF2 tylko do odczytu historycznego — w Nexus One nie występuje, serwer odrzuca nowe (KS6) | Chromium 154 |
| `NIGORI` | `passphrase_type` = `CUSTOM_PASSPHRASE`, `encryption_keybag`, `custom_passphrase_key_derivation_method`, `custom_passphrase_key_derivation_salt`; zapis przez `PUT /sync/keys` wyłącznie przy zmianie frazy (rotacja pęku kluczy, `architektura-password.md` 8.3) | jw. |
| hasło | `PasswordSpecifics.encrypted` → `PasswordSpecificsData` (`signon_realm` 2, `origin` 3, `username_value` 6, `password_value` 8, `date_created` 11, `display_name` 15, `date_last_used` 18, `date_password_modified_windows_epoch_micros` 20, `notes` 22); `client_tag_hash` wyliczany jak w Chromium (`PasswordSyncBridge`), inaczej powstają duplikaty — pomiar w `password.02` | jw. |
| passkey | metadane po odszyfrowaniu encji (`rp_id` 3, `user_id` 4, `user_name` 7, `user_display_name` 8); klucz prywatny w `encrypted_data` zaszyfrowany kluczem domeny bezpieczeństwa (w Chromium: uwierzytelniacz enklawy Google, `device/fido/enclave/constants.cc`) | jw. |
| konflikt | 409 `conflict` z bieżącą encją; scalanie wyłącznie u klienta (`solutions/04-r04.md` rozdz. 4.2); ta sama logika co `CommitResponse` `CONFLICT` protokołu (`sync.service.ts:360`) | rozdz. 3.1 |
| powiadomienie o zmianie | brak push (ADR-0041); klient odpytuje `GET /sync/credentials?since=` co 60 s przy odblokowanym sejfie i przy powrocie karty (`architektura-password.md` 5.1) | `architektura-password.md` |
| reset i zmiana kluczy | `one.sync.reset` (konsument `architektura-password.md` `password.events`: unieważnienie kopert odzyskiwania), `one.sync.keys_changed` (KS7) | rozdz. 3.4 |

Passkeys: Nexus One nie ma serwera domeny bezpieczeństwa, więc etap 1 `architektura-password.md` (wariant 3 z `architektura-password.md` 11) obejmuje wykaz i usuwanie encji `WEBAUTHN_CREDENTIAL`; test „czy Chromium 154 tworzy synchronizowane passkeys bez domeny bezpieczeństwa” (KS12) wykonuje `one.08`, wynik zapisany w ADR `nexus-one` i przekazany do `architektura-password.md` 11; wariant 2 `architektura-password.md` (łatka z lokalnym uwierzytelniaczem) — poza tym planem (S-2).

Wymagania KS1–KS12 a kroki planu `plan-wykonawczy-one.md`:

| KS | Treść (skrót `architektura-password.md` 10.2) | Krok | Test akceptacyjny w kryterium kroku |
|---|---|---|---|
| KS1 | serwer Sync na platformie i w kanale `wewnetrzna`, przedsionek ekosystemu na tej wersji | `one.04` (jednostki), `one.09` (pierwsze wydanie Sync) | `/health/ready` 200 na 9287 (przedsionek ekosystemu); wpis w kanale `wewnetrzna` |
| KS2 | odbiorca `nexus-one`, zakresy `nexus.password*`, tylko trasy `/sync/*`; `/v1/sync/command` wymaga `nexus-one` i `nexus.one.sync` | `one.08` | token `nexus.password.write` → `GET /api/one/v1/devices` 403, `POST /v1/sync/command` 401 (inny `aud`) i 403 (`aud=nexus-one`, sam `nexus.password.write`), `GET /sync/credentials` 200 |
| KS3 | `nexus.password.read`: odczyt 200, zapis 403 | `one.08` (`/sync/*`), `one.07` (`/sync/status`) | test macierzy zakres × trasa |
| KS4 | `PUT /sync/keys` z `If-Match`, świeżym MFA, zakazem zejścia z `CUSTOM_PASSPHRASE` | `one.08` | zmiana frazy przez API → profil Nexus One w stanie „wymagana fraza”, po podaniu nowej hasła dostępne (`one-web-sync.mjs` `architektura-password.md`); `KEYSTORE` → 422; bez MFA → 401 |
| KS5 | `CLEAR_SERVER_DATA` i `POST /sync/reset` ze świeżym MFA; `nexus.password*` → 403 | `one.08` (protokół), `one.07` (`/sync/reset`) | reset bez MFA → 401; z `nexus.password.write` → 403; z MFA i `nexus.one.write` → 204 i `one.sync.reset` |
| KS6 | odrzucenie Nigori z PBKDF2 (protokół i `PUT /sync/keys`) | `one.08` | `COMMIT` Nigori z PBKDF2 → błąd encji; `PUT` → 422 |
| KS7 | `one.sync.keys_changed` po zapisie `NIGORI`; `one.sync.reset` | `one.05` (typy i outbox), `one.08` (publikacja) | zapis Nigori → `one.sync.keys_changed` w `nexus:events:one` ≤ 2 s; koperta zgodna ze schematem `solutions/04-r04.md` rozdz. 5.4 |
| KS8 | siła frazy w `chrome://nexus-signin`: ≥ 12 znaków i zxcvbn ≥ 3 | `one.14` | `signin-passphrase.mjs` |
| KS9 | `SENSITIVE_TYPES` i test „tylko szyfrogramy w bazie” po wydzieleniu; zapis niezaszyfrowany przez API → 422 | `one.02` (przeniesiony test), `one.08` (REST) | test na poziomie bazy dla obu kanałów |
| KS10 | brak CORS — kontrakt wywołuje BFF Nexus Password i klienci natywni | `one.08` | preflight z dowolnego źródła, także `password.danaco-nexus.pl` → brak `Access-Control-Allow-Origin` |
| KS11 | wektory `nexus-password/test-vectors` w CI `nexus-one` przy aktualizacji Chromium | `one.14` (zadanie CI), `one.23` (pierwszy przebieg przy wydaniu głównym) | `password-vectors.yml` czerwony przy rozbieżności wektora |
| KS12 | test passkeys bez domeny bezpieczeństwa zapisany w ADR | `one.08` | ADR w `docs/adr/` z wynikiem testu na `linux_x64_perf` |

Nakład KS po stronie Nexus One jest zawarty w `one.08` i `one.14`.

### 3.3 API `/api/one/v1/`

Prefiks według rozstrzygnięcia 6; JSON, błędy RFC 9457 z `request_id`, stronicowanie kursorem, UUIDv7 dla nowych bytów; szkielet usługi według `solutions/04-r04.md` rozdz. 15.3, OpenAPI 3.1 w artefakcie (`meta/openapi.json`). Uwierzytelnienie wyłącznie tokenem Nexus Home z odbiorcą `nexus-one` (rozdz. 3.5); trasy kontraktu Nexus Password (`/api/one/v1/sync/{keys,credentials,credentials:commit}`) — rozdz. 3.2, trasy indeksu historii (`/api/one/v1/history-index*`, `/api/one/v1/internal/search-documents*`) — rozdz. 3.8.

| Metoda | Trasa | Opis | Zakres |
|---|---|---|---|
| `GET` | `/api/one/v1/devices` | urządzenia przeglądarki konta: z encji `DEVICE_INFO` (`cache_guid`, `client_name`, `device_type`, `os`, `last_updated_timestamp`, wersja Chromium) połączonych z urządzeniem `nexus-identity` przez `device_links` | `nexus.one.read` |
| `DELETE` | `/api/one/v1/devices/{device_id}` | cofnięcie urządzenia: wywołanie API urządzeń `nexus-identity` (unieważnienie rodziny refresh tokenów, `tozsamosc.18`) i oznaczenie encji `DEVICE_INFO` jako usuniętej; 404 dla cudzego urządzenia | `nexus.one.write` |
| `GET` | `/api/one/v1/sync/status` | stan Sync konta: liczba encji na typ, `version`, `store_birthday`, `passphrase_type`, rozmiar danych w bajtach, data ostatniego `COMMIT` (ekran Nexus Home i `GET /api/password/v1/status` `architektura-password.md`) | `nexus.one.read`, `nexus.password.read` (KS3) |
| `POST` | `/api/one/v1/sync/reset` | odpowiednik `CLEAR_SERVER_DATA` (zapomniana fraza): kasuje encje (`SyncService.clear`, `sync.service.ts:533`), zmienia `store_birthday`, publikuje `one.sync.reset`; wymaga nagłówka `Nexus-Confirm: reset-sync` (brak → 428) **i** tokenu świeżego uwierzytelnienia (`acr=urn:nexus:acr:mfa`, `auth_time` ≤ 300 s; brak → 401 `fresh_mfa_required` z `max_age=0` w treści błędu); token z samym `nexus.password*` → 403 (KS5); konto bez MFA dostaje w przepływie Nexus Home krok włączenia MFA (`tozsamosc.12`) | `nexus.one.write` |
| `GET` | `/api/one/v1/channels` | kanały aktualizacji (`stable`, `beta`, `dev` — `catalog.KnownChannels`) z bieżącą wersją i odsetkiem rolloutu na platformę i architekturę (z katalogu serwera aktualizacji) | publiczne |
| `GET` | `/api/one/v1/downloads?platform=linux-deb\|linux-rpm\|linux-tar\|win-x64\|android` | adres, rozmiar, SHA-256 i wersja pakietu instalacyjnego z kanału `stable` — dla strony „Pobierz Nexus One” w Nexus Home i witrynie (`/pobierz`, `witryna.10`) | publiczne |
| `GET` | `/api/one/v1/profile-policy` | zasady profilu (rodzaj profilu, listy dozwolonych/zablokowanych stron, wymuszone rozszerzenia CWS, zasady organizacji, limity kopii profilu `profile_backup: {max_archive_bytes, max_copies_per_device_profile}` z katalogu cech `nexus-billing` — rozdz. 8.4) — kształt odpowiedzi z obecnego `GET /api/nexus-one/zasady-profilu` (`nexus-ai/backend/nexus/api/modules/nexus_one.py:112`); dane rodzin i organizacji z API `nexus-identity` (`tozsamosc.15`) | `nexus.one.policy` |
| `POST` | `/api/one/v1/premium-extension-events` | zdarzenie lejka punktu `teaser` (`architektura-nexus.md` zał. A.8): `{"extension_id","kind":"viewed"\|"activated","surface":"browser","session_id"}` → `one.premium_extension.<kind>`; `extension_id` spoza `extensions/premium.json` → 422 `walidacja` | `nexus.one.write` |

Kontrola stanu na porcie usługi każdego procesu (serwer Sync 9280, serwer aktualizacji 9282; Caddy nie wystawia `/health/*`) i trasy na porcie wewnętrznym (9281, 9283; bez Caddy):

| Metoda | Trasa | Opis | Uwierzytelnienie |
|---|---|---|---|
| `GET` | `/health/live` | proces żyje (rozstrzygnięcie 10, `architektura-platforma.md` część E 6.3) | brak (Caddy nie wystawia) |
| `GET` | `/health/ready?rodzaj=lekka\|ciezka` | `{skladnik: "one", wersja, kontrole: [{nazwa, ok, ostrzezenie, szczegoly}]}`, 503 gdy którakolwiek `ok=false`; kontrole lekkie: PostgreSQL (`SELECT 1`), Valkey szyny (`PING`), wiek pamięci JWKS (< 1 h); ciężkie dodatkowo: wiek najstarszego wpisu `event_outbox` z `published_at IS NULL` (> 30 min → `ok=false`), opóźnienie grupy `one.events` (> 300 s ostrzeżenie, > 1800 s `ok=false`), wpisy w `nexus:events:dead:one.events` (> 0 ostrzeżenie) — `solutions/04-r04.md` S7; serwer aktualizacji: poprawność wczytanego katalogu (`catalog.Load`), dostępność klucza CUP, wiek listy zagrożeń (> 48 h ostrzeżenie) | brak (Caddy nie wystawia) |
| `GET` | `/api/one/v1/internal/queues` | kontrakt kolejek `architektura-platforma.md` część E: oczekujące usunięcia i części eksportu | token usługi `nexus-platform-service` (port wewnętrzny) |

Kontrola zdrowia: `/health/live`, `/health/ready` na porcie usługi każdego procesu (9280, 9282), bez wystawienia przez Caddy; `/metrics` na portach wewnętrznych (rozstrzygnięcie wiążące nr 10). Dawne trasy zdrowia linii 1 (`sync-health.controller.ts`) nie przechodzą.

Punkty dziś w Nexus AI, które **nie** przechodzą do `nexus-one` (przeglądarka staje się ich klientem):

| Dziś (`nexus-ai/backend/nexus/api/modules/nexus_one.py`) | W Nexus 2.0 | Opisuje |
|---|---|---|
| `GET /api/nexus-one/uprawnienia` (`:46`) | oświadczenia tokenu `nexus_plan`, `nexus_active`, `nexus_tier` + `GET /api/billing/v1/entitlements/me` `nexus-billing` (`architektura-platnosci.md` część U 2.6.1; adapter do czasu wydania Nexus One z `one.13`) | `platnosci.U09`, `platnosci.U10`, `platnosci.U14` |
| `POST /api/nexus-one/chmura/dostep` (`:75`) | `POST /api/cloud/v1/devices/{device_id}/webdav-credentials` | `cloud.15` |
| `GET /api/nexus-one/kalendarz/nastepne` (`:153`) | `GET /api/calendar/v1/upcoming` | `calendar.03` |
| `GET /api/nexus-one/zasady-profilu` (`:112`) | `GET /api/one/v1/profile-policy` (tabela wyżej) | rozdz. 3.3 |
| `POST /api/conversations/…`, `GET /api/runs/{id}/events` (asystent, ADR-0049) | API Agenta Nexus `/api/agent/v1`, tylko Premium (rozdz. 7) | `agent-nexus.06`, `agent-nexus.17` |

### 3.4 Zdarzenia (`architektura-nexus.md` zał. A.5, A.6; `solutions/04-r04.md` rozdz. 5)

Koperta `architektura-nexus.md` zał. A.5 (`nexus-platform/contracts/zdarzenia/envelope.schema.json`): `id` (UUIDv7), `type`, `data_version`, `source` = `nexus-one/sync-server` (rozstrzygnięcie 1), `subject` (`sub` konta), `time` (RFC 3339 UTC z `Z`), `request_id` (z `X-Request-Id` albo `null`), opcjonalnie `data.object_id` i `traceparent`, `data`. Strumień nadawcy `nexus:events:one`; publikacja przez tabelę `event_outbox` (DDL `architektura-nexus.md` zał. A.5) zapisywaną w tej samej transakcji co zmiana danych i przekaźnik `OutboxRelay` z `@nexus/events` (`solutions/04-r04.md` rozdz. 5.11) w procesie `sync-server`. Zdarzenia nie niosą treści (adresów stron, tytułów, haseł, zakładek, nazw urządzeń) — lista pól zakazanych `forbidden-fields.json` sprawdzana przez `nexus-contract check-events` (`r04.R06`).

Publikowane (wpisy do `contracts/zdarzenia/registry.json`, schemat wpisu `solutions/04-r04.md` rozdz. 5.10, PR do `nexus-platform` — `r04.R02`):

| `type` | `data.object_id` (`object_id_required`) | `data` (v1) | Konsumenci (grupy) | Uwagi |
|---|---|---|---|---|
| `one.device.registered` | `device_link_id` (tak) | `device_type` (`desktop`, `phone`, `tablet`), `os_family` (`linux`, `windows`, `mac`, `android`) | `home.notifier` | nazwa urządzenia nadana przez użytkownika nie trafia do zdarzenia (`notifier` pobiera ją z `GET /api/one/v1/devices`) |
| `one.device.removed` | `device_link_id` (tak) | `reason` (`revoked_by_user`, `revoked_by_identity`, `expired`) | `home.notifier` | — |
| `one.sync.reset` | — (nie) | `initiated_by` (`browser`, `home`), `store_birthday` | `password.events` (`architektura-password.md` 5.3), `home.notifier` | grupa `password.events` (`architektura-password.md` 5.3) |
| `one.sync.keys_changed` | — (nie) | `passphrase_type`, `kdf_method` (`scrypt_8192_8_11`), `client_kind` (`browser`, `password_web`, `mobile` — z `client_id` tokenu), `first_time` (bool) | KS7 |
| `one.history.changed` | — (nie) | `operation` (`upsert`, `delete`, `purge`), `entry_ids` (UUIDv7, ≤ 500; puste przy `purge`) | warunkowo (S-1, rozdz. 3.8); wariant A `architektura-search.md` D-04 |
| `one.premium_extension.viewed` / `.activated` | — (nie) | `extension_id`, `plan`, `surface` (`browser`), `session_id`; w `activated` także `target` (`offer`, `service`) | `billing.funnel` | rozstrzygnięcie 16, `architektura-platnosci.md` część U |

Przykład koperty:

```json
{
  "id": "0192f4d1-2b3c-7d4e-8f50-61a2b3c4d5e6",
  "type": "one.sync.keys_changed",
  "data_version": 1,
  "source": "nexus-one/sync-server",
  "subject": "3b9d6f0e-1f7c-4c55-a0d2-9c1e7b5a4f21",
  "time": "2026-10-03T18:52:07.114Z",
  "request_id": "6c1d0f3a-4b5e-4c7d-9e8f-0a1b2c3d4e5f",
  "data": { "passphrase_type": "CUSTOM_PASSPHRASE", "kdf_method": "scrypt_8192_8_11", "client_kind": "password_web", "first_time": false }
}
```

Przykład wpisu rejestru:

```json
{
  "type": "one.sync.keys_changed",
  "owner": "one",
  "source": "nexus-one/sync-server",
  "data_version": 1,
  "data_schema": "contracts/zdarzenia/one.sync.keys_changed.v1.json",
  "object_id_required": false,
  "consumers": ["password.events"],
  "status": "active",
  "defined_in": "`architektura-one.md` 3.4"
}
```

Nie powstają (`solutions/04-r04.md` rozdz. 5.10): `one.credentials.changed` (Nexus Password odpytuje `GET /sync/credentials?since=`, `architektura-password.md` 5.3), `one.release.published` (wydania klientów ogłasza `platform.release.promoted` z `component = "one"`, `platforma.W16`), `one.sync_data.changed`. Potwierdzenia usunięcia i części eksportu nie są zdarzeniami — to wywołania HTTP `receipts` i `PUT …/parts/one` (rozstrzygnięcia 4 i 5).

Konsumowane (grupa `one.events`; jedna grupa w procesie `sync-server`, idempotencja przez `processed_events`):

| Zdarzenie | Strumień | Reakcja `nexus-one` |
|---|---|---|
| `identity.account.deleted` | `nexus:events:identity` | usunięcie danych konta funkcją `delete_user_data` (rozdz. 3.7), idempotentnie po `deletion_id`; potwierdzenie `receipts` |
| `identity.device.revoked` | `nexus:events:identity` | `device_links.revoked_at` dla urządzenia z `oidc_device_id`; publikacja `one.device.removed` (`revoked_by_identity`) |
| `identity.account.export_requested` | `nexus:events:identity` | budowa części `one` i `PUT /api/identity/v1/internal/exports/{id}/parts/one` (rozdz. 3.7) |

Grupa `one.events` nie konsumuje innych typów: `identity.account.created` (konto Sync zakładane leniwie przy pierwszym żądaniu, `lockAccount`), `identity.account.updated` (serwer nie przechowuje profilu), `identity.credentials.changed` (zmiana hasła konta nie zmienia frazy Sync; unieważnienie sesji obsługuje strażnik tokenu przez `identity:cofniete:<sid>`, `solutions/04-r04.md` S1), `identity.session.revoked` (jw.), `platform.release.promoted` (katalog Omahy publikuje `update-server catalog publish` wywołane przez promocję — `platforma.W16`; serwer aktualizacji w Go nie korzysta z bibliotek szyny). Migracja danych Sync nie wymaga reakcji serwera (plan, rozdz. 3, M1–M2).

Zdarzenia płatności: Nexus One nie konsumuje `billing.*`; plan czyta z oświadczeń tokenu (`nexus_plan`, `nexus_active`) odświeżanych co 15 min i po każdej odpowiedzi 402.

### 3.5 Zakresy OIDC i odbiorcy

Odbiorcy i zakresy według rozstrzygnięcia 9 i `architektura-nexus.md` zał. A.3: odbiorca `nexus-<id>` na API, zakresy `nexus.<id>` (= `.read` + `.write`), zakresy wąskie `nexus.<id>.<czynność>`, zakres wewnętrzny `nexus.<id>.internal`. Klienci przeglądarki: `nexus-one-desktop`, `nexus-one-android` (`architektura-tozsamosc.md` A.4.5). Okres przejściowy (D-03): `aud` `nexus-one-sync` oraz `nexus.sync` ≡ `nexus.one.sync`, `nexus.browser_policy` ≡ `nexus.one.policy`, `nexus.assistant` ≡ `nexus.agent` przyjmowane ≥ 180 dni, zamknięcie w `one.27`; `nexus-api` nie jest przyjmowany przez żadną nową trasę Nexus One.

Zakresy i odbiorcy Nexus One:

| Zakres | Odbiorca | Znaczenie | Klient |
|---|---|---|---|
| `nexus.one.sync` | `nexus-one` | protokół Sync `/v1/sync/command` | `nexus-one-desktop`, `nexus-one-android` |
| `nexus.one.policy` | `nexus-one` | `GET /api/one/v1/profile-policy` | `nexus-one-desktop`, `nexus-one-android` |
| `nexus.one.write` | `nexus-one` | zapis w `/api/one/v1/*` (urządzenia, reset Sync, indeks historii, zdarzenia lejka) | przeglądarka, Nexus Home (ekrany urządzeń i resetu) |
| `nexus.one.read` | `nexus-one` | odczyt `/devices`, `/sync/status` | Nexus Home |
| `nexus.password.write`, `nexus.password.read` | `nexus-one` (trasy `/api/one/v1/sync/{keys,credentials,credentials:commit,status}`) i `nexus-password` (API `architektura-password.md`) | kontrakt REST haseł i passkeys (rozdz. 3.2); na `/v1/sync/command` → 403 | `nexus-password-web`, klienci natywni r09 (`architektura-password.md` 5.4) |
| `nexus.one.internal` | `nexus-one` | `GET /api/one/v1/internal/search-documents*` | `nexus-search-service` (indeksator `architektura-search.md`) |
| `nexus.calendar.write`, `nexus.cloud.write`, `nexus.search.read`, `nexus.home.read` | `nexus-calendar`, `nexus-cloud`, `nexus-search`, `nexus-home`, `nexus-billing` | notatki i `/upcoming`, WebDAV urządzenia, podpowiedzi wyszukiwania, licznik i strumień powiadomień, stan przestrzeni `GET /api/billing/v1/entitlements/me/usage` (trasy `GET /api/billing/v1/entitlements/me*` przyjmują `nexus.home.read` — `architektura-platnosci.md` część P) | przeglądarka (żądanie logowania Free) |
| `nexus.agent` | `nexus-agent` | punkty rozszerzeń Premium | przeglądarka — **nie** w żądaniu logowania; autoryzacja przyrostowa tylko przy `nexus_plan=premium` (rozdz. 7) |
| `nexus.agents`, `nexus.agents.browser` | `nexus-agents` | agent sterujący przeglądarką (F16, `architektura-agents.md` rozdz. 6); `nexus.agents.browser` w tokenie powiązanym z kluczem urządzenia (`cnf.jkt`) | przeglądarka — tylko Premium, po parowaniu urządzenia |

Żądanie logowania przeglądarki (Free): `openid profile email offline_access nexus.one nexus.one.sync nexus.one.policy nexus.cloud nexus.calendar nexus.search.read nexus.home.read`. Tokeny dla kolejnych odbiorców przeglądarka uzyskuje odświeżeniem z parametrem `resource` (dzisiejszy mechanizm, `integracja-nexus.md` rozdz. 7). Konsumenci tokenów w łatce 0015 (lista zamknięta, ADR-0050 pkt 7):

| Konsument | Odbiorca | Plan |
|---|---|---|
| `sync`, `gaia_account_tracker`, `force_signin_verifier` | `nexus-one` | Free |
| `nexus_policy` (zasady profilu, urządzenia, zdarzenia lejka, indeks historii po zgodzie) | `nexus-one` | Free |
| `nexus_entitlements` (stan przestrzeni przed kopią profilu) | `nexus-billing` | Free |
| `nexus_cloud_webdav` (dziś `nexus_cloud`) | `nexus-cloud` | Free |
| `nexus_calendar` | `nexus-calendar` | Free |
| `nexus_search` | `nexus-search` | Free |
| `nexus_notifications` | `nexus-home` | Free |
| `nexus_agent` (dziś `nexus_assistant`) | `nexus-agent` | tylko Premium |
| `nexus_agents_browser` | `nexus-agents` | tylko Premium, F16 |

### 3.6 Przeglądarka jako klient aplikacji Free

WebUI nie ma dostępu do sieci (ADR-0026); wszystkie wywołania wykonuje proces przeglądarki, a WebUI dostaje dane przez Mojo.

| Funkcja | API aplikacji | Odbiorca / zakres | Zachowanie |
|---|---|---|---|
| notatki panelu bocznego | `/api/calendar/v1/notes*` (`architektura-calendar.md` rozdz. 10.2; `calendar.07`, wydanie na produkcję po `calendar.15`) | `nexus-calendar` / `nexus.calendar.write` | `ListNotes` → `GET /notes?limit=200` (z kursorem); `ReadNote(id)` → `GET /notes/{note_id}`; `SaveNote(null, …)` → `POST /notes` z `Idempotency-Key` (UUID); `SaveNote(id, …)` → `PUT /notes/{note_id}` z `If-Match`; nowa metoda Mojo `DeleteNote(id)` → `DELETE /notes/{note_id}`; `412` → panel pokazuje konflikt i zachowuje treść w formularzu; limit treści 4 MiB bez zmian (`kMaxBodyBytes`); stałe `kRootFolder`, `kNotesFolder`, `kNoteExtension` usunięte |
| karta „Następne” | `GET /api/calendar/v1/upcoming?limit=3` (`calendar.03`) | `nexus-calendar` / `nexus.calendar.write` (`.read` wystarcza) | do 3 wydarzeń i `remaining_today`; brak sieci → karta ukryta |
| panel „Chmura”, zapis pobrań | `POST /api/cloud/v1/devices/{device_id}/webdav-credentials` (`cloud.15`) + WebDAV `https://cloud.danaco-nexus.pl/remote.php/dav/files/<uid>/` (adres według `architektura-cloud.md`, tabela protokołów Cloud) | `nexus-cloud` / `nexus.cloud.write` | hasło aplikacji na urządzenie; cofnięcie urządzenia → WebDAV 401 ≤ 60 s (kryterium `cloud.15`) i ponowne pobranie poświadczeń; `Nexus/Pobrane`; odpowiedź WebDAV 507 → komunikat „Brak miejsca na koncie” z odnośnikiem `/home/storage` (`solutions/04-r04.md` rozdz. 6.3, D15) |
| stan przestrzeni (przed kopią profilu) | `GET /api/billing/v1/entitlements/me/usage` → `metrics["storage.bytes"]` `{used, limit}` (`architektura-platnosci.md` część U 2.6.1; magazyn licznika w `nexus-billing` — D6 `solutions/04-r04.md`) | `nexus-billing` / `nexus.home.read` (`architektura-platnosci.md` część P, trasy `/me*`) | stan wyliczany jak w `architektura-cloud.md`: stany `ok`, `warning`, `exceeded` (`solutions/04-r04.md` rozdz. 6.1) i wolne miejsce `limit − used`; rozdz. 8.4 |
| pole wyszukiwania nowej karty | `<nexus-search-box>` z `@nexus/search-ui` (Lit, `search.13`) + `GET /api/search/v1/suggest` | `nexus-search` / `nexus.search.read` | wyniki lokalne historii (`history::HistoryService::QueryHistory`) i zakładek (`bookmarks::BookmarkModel`) z procesu przeglądarki łączone po stronie klienta z podpowiedziami indeksu użytkownika; dzięki temu pole działa bez zgody na indeks historii — zakładki i lista czytelnicza nigdy nie opuszczają urządzenia, a historia tylko po zgodzie (rozdz. 3.8; przy włączonej zgodzie trafienia lokalne i z indeksu deduplikowane po adresie) |
| wyszukiwarka omniboksu | strona wyników `{app_base_url[search]}/?q={searchTerms}` (`architektura-search.md` 10.6.2) | — | pozycja „Nexus Search” na liście wyszukiwarek (łatka 0009, ADR-0036; ekran wyboru wyszukiwarki) |
| indeks historii (po zgodzie) | `PUT /api/one/v1/history-index/consent`, `POST`/`DELETE /api/one/v1/history-index/entries` (rozdz. 3.8) | `nexus-one` / `nexus.one.write` | usługa `NexusHistoryIndexUploader` w procesie przeglądarki (obserwator `history::HistoryServiceObserver`); bez zgody żadne żądanie do `/history-index/entries` |
| licznik powiadomień | `GET /api/home/v1/notifications/unread-count` (`solutions/07-r07.md`) | `nexus-home` / `nexus.home.read` | wartość odświeżana zdarzeniami strumienia SSE, a bez strumienia co 60 s; plakietka na nowej karcie i w panelu bocznym |
| powiadomienia systemowe | `GET /api/home/v1/notifications/stream` (SSE, `solutions/07-r07.md`) | `nexus-home` / `nexus.home.read` | proces przeglądarki utrzymuje strumień, gdy profil jest zalogowany (wznowienie z `Last-Event-ID`, odstęp 1–30 s); nowe powiadomienie → `NotificationDisplayService` (typ `TRANSIENT`, `tag` = `group_key`), kliknięcie otwiera `url` w nowej karcie; nie pokazuje, gdy aktywna karta należy do aplikacji powiadomienia |

Web Push (wymaganie `solutions/07-r07.md`, wiersz Nexus One: „powiadomienia systemowe przeglądarki z Web Push Nexus Home”) **nie działa w Nexus One**: Push API Chromium wymaga GCM, który łatka 0013 wyłącza (ADR-0041: „Push API zwraca błąd rejestracji”), a ADR-0010 zabrania połączeń z usługami Google. Strumień SSE daje to samo na komputerze (push przeglądarki desktop i tak działa tylko przy uruchomionej przeglądarce). Wymagania do `solutions/07-r07.md`: (1) wiersz katalogu dla `one.device.registered`; (2) połączenie SSE z nagłówkiem `X-Nexus-Client: nexus-one-desktop` nie jest traktowane jako „aktywna karta aplikacji” przy pomijaniu push dla innych urządzeń; (3) powłoka Nexus Home otwarta w Nexus One obsługuje błąd `PushManager.subscribe` bez komunikatu dla użytkownika. Własna usługa push zamiast GCM — sprawa S-6.

### 3.7 Cykl życia konta: usuwanie i eksport (rozstrzygnięcia 4 i 5)

Koordynatorem usunięcia jest `nexus-identity` (`architektura-tozsamosc.md` A.8, krok `tozsamosc.16`): publikuje `identity.account.deleted`, a `nexus-one` konsumuje je w grupie `one.events` i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/one` (rozstrzygnięcie nr 4). Koordynatorem eksportu jest także `nexus-identity` (rozstrzygnięcie nr 5).

| Element | Realizacja w `nexus-one` |
|---|---|
| usuwanie | konsument `identity.account.deleted` (grupa `one.events`, strumień `nexus:events:identity`) (`subject` = `sub`, `data.deletion_id`): w jednej transakcji `SyncService.deleteAccount(sub)` (`sync_entities`, `sync_accounts`, `sync.service.ts:81`), `device_links`, `history_index_entries`, `history_index_consent` (tabela `processed_events` zostaje — nie zawiera danych użytkownika), wpis `sync_account_tombstones`, wpis `account_lifecycle_runs` (`kind = deletion`, `run_id = deletion_id`, `counts`); potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/one` po zatwierdzeniu transakcji (pomiar na przedsionku: konto z 50 000 encji poniżej 10 s — kryterium kroku `one.06`); gdy blokada wiersza konta jest zajęta dłużej niż 5 s — ponowienie w `account_lifecycle_runs` (`status = pending`), potwierdzenie po zakończeniu; konto nieznane → to samo potwierdzenie `deleted` (`architektura-nexus.md` zał. A.7); powtórzenie z tym samym `deletion_id` → bez drugiego skutku; niedostępny PostgreSQL → brak `XACK`, zdarzenie wraca do grupy |
| po usunięciu | Sync (`/v1/sync/command`), kontrakt REST, indeks historii i `/api/one/v1/*` z tokenem tego `sub` → 401 `konto-nieaktywne` (`solutions/04-r04.md` rozdz. 7.1 wym. 5; wpis `sync_account_tombstones` blokuje ponowne założenie konta przez `lockAccount`); trasy `search-documents` dla tego `sub` → 404 (indeksator usuwa wpisy) |
| eksport | grupa `one.events` na `nexus:events:identity`: `identity.account.export_requested` `{export_id, deadline}` → część `one` jako ZIP: `README.txt` (jak wyeksportować zakładki z `chrome://bookmarks` i hasła z Nexus Password — serwer nie zna klucza frazy), `devices.json` (z nieszyfrowanych encji `DEVICE_INFO` i `device_links`), `sync-summary.json` (liczby encji na typ, daty), `history.json` (wyłącznie gdy zgoda na indeks historii jest włączona — wpisy `history_index_entries`: `url`, `title`, `last_visit_at`, `visit_count`); `PUT /api/identity/v1/internal/exports/{id}/parts/one` z `Content-Type: application/zip` i `Repr-Digest: sha-256=:<base64>:` (RFC 9530), token usługi klienta `nexus-one-service` z `aud = nexus-identity`; 201 przy przyjęciu, 200 przy powtórzeniu z tym samym skrótem; konto bez danych Sync → część pusta (ZIP z samym `README.txt`, zał. A.7); wpis `account_lifecycle_runs` (`kind = export`) |
| zawartość części | bez `bookmarks.html`: zakładki są zaszyfrowane frazą i serwer nie może ich odczytać |
| okres przejściowy | dzisiejsza trasa `POST /wewnetrzne/konta/<sub>/usun` (`nexus-sync/internal.controller.ts`, sekret `X-Nexus-One-Sekret`) obsługuje kolejkę `nexus_one_usuniecia_sync` Nexus AI (krok `one.27` usunięty z planu); wykonuje tę samą funkcję `delete_user_data` i zapisuje `account_lifecycle_runs` |

### 3.8 Indeks historii dla Nexus Search (wariant warunkowy — decyzja właściciela S-1)

Zasada: historia przeglądania nie synchronizuje się przez Sync (fraza obowiązkowa, rozdz. 3.1). Do indeksu Nexus Search trafia wyłącznie po włączeniu przez użytkownika ustawienia „Historia w Nexus Search” (domyślnie wyłączone, zgoda na konto, przełącznik na stronie konta i synchronizacji `chrome://nexus-signin` oraz w Nexus Home), osobnym kanałem REST. Zakładki i lista czytelnicza nie trafiają do indeksu nigdy. Przy decyzji „tylko lokalnie” `one.29` i ten rozdział wypadają (−4 osd, `architektura-search.md` −0,5 osd).

| Element | Realizacja |
|---|---|
| przeglądarka | usługa profilu `NexusHistoryIndexUploader` (nowy katalog `browser/nexus/browser/search/`) jako `history::HistoryServiceObserver`: `OnURLVisited` (`history_service_observer.h:41`) dodaje wpis do kolejki, `OnHistoryDeletions` (w. 72) wysyła usunięcia (wszystko, zakres czasu albo lista adresów); partie co 60 s albo po 500 wpisach; tylko profil zalogowany, nie gość i nie okno prywatne (`Profile::IsOffTheRecord`), tylko schematy `http`/`https`; adres obcinany do schematu, hosta i ścieżki (`GURL::ReplaceComponents` z wyczyszczeniem `query`, `ref`, `username`, `password`, `gurl.h:174`); hosty z pętli zwrotnej i adresów prywatnych (RFC 1918) pomijane |
| zgoda | `PUT /api/one/v1/history-index/consent` `{"enabled": true\|false}`; wyłączenie: w jednej transakcji usunięcie wszystkich wpisów konta i `one.history.changed` `operation = purge`; indeksator usuwa źródło `one` w ≤ 60 s (`architektura-search.md` 10.4) |
| przyjmowanie | `POST /api/one/v1/history-index/entries` `{entries: [{url, title, visit_time}]}` (≤ 500, `Idempotency-Key`), upsert po (`user_id`, `url_hash` = SHA-256 adresu po obcięciu); przy wyłączonej zgodzie 409 `consent_required`; adres z zapytaniem albo fragmentem → 422 (obcięcie musi nastąpić w przeglądarce); `title` ≤ 300 znaków; publikacja `one.history.changed` `upsert` z `entry_ids` |
| usuwanie | `DELETE /api/one/v1/history-index/entries` `{all: true}` albo `{from, to}` albo `{urls: [...]}` → `one.history.changed` `delete` (albo `purge` dla `all`) |
| retencja i limit | wpisy starsze niż 90 dni od `last_visit_at` usuwane zadaniem nocnym (zdarzenie `delete`); limit wpisów na konto z katalogu cech `one.history_index.max_entries` (propozycja Free: 20 000), nadmiar — najstarsze usuwane |
| dla indeksatora | `GET /api/one/v1/internal/search-documents/{entry_id}?user_id=<uuid>` i `GET /api/one/v1/internal/search-documents?user_id=&cursor=&limit=` (≤ 500) w formacie `SearchDocument` `architektura-search.md` 3.3.2: źródło `one`, rodzaj `history_entry`, `title`, `external_url` (adres po obcięciu), `facets.visited_at`, `sensitivity = normal`, bez `deep_link`; `user_id` obowiązkowe, cudzy albo nieistniejący wpis → 404; zakres `nexus.one.internal` (token usługi `nexus-search-service`, `aud = nexus-one`); test kontraktowy `nexus-search-contract test --base-url` z pakietu `search-contract` (`search.08`) |

## 4. Model danych

Magazyn prawdy: PostgreSQL klastra platformy, baza `nexus_one`, rola `nexus_one_app` (rejestr składników `architektura-platforma.md` część E 5.3; D-11); przedsionek ekosystemu: baza `nexus_one_test` w klastrze 5434, przedsionek repozytorium: `nexus_one_przedsionek` w klastrze 5434 (rozstrzygnięcie 12). Dziś: `nexus_one_sync` (produkcja, pusta — usługa niezałożona) i `nexus_one_sync_test` (przedsionek).

| Tabela | Klucz | Kolumny | Źródło |
|---|---|---|---|
| `sync_accounts` | `user_id` (UUID = `sub` Nexus Home) | `store_birthday`, `version` (monotoniczna, blokada wiersza serializuje operacje konta), `keystore_key_encrypted` (16 B klucza Keystore w kopercie AES-256-GCM), `created_at` | `drizzle-sync/0000_nexus_one_sync.sql` |
| `sync_entities` | (`user_id`, `id`) — `id` = `<numer_pola>_<id>` | `data_type_id`, `version`, `parent_id`, `name`, `server_tag`, `client_tag_hash`, `originator_cache_guid`, `originator_client_item_id`, `ctime`, `mtime`, `deleted`, `folder`, `permanent`, `encrypted`, `specifics` (bytea, nieprzezroczyste), `unique_position`, `collaboration`; indeks (`user_id`, `data_type_id`, `version`) | jw. |
| `sync_account_tombstones` | `user_id` | `deletion_id`, `deleted_at` — blokada ponownego założenia konta po usunięciu | nowa |
| `device_links` | `id` (UUIDv7) | `user_id`, `cache_guid`, `oidc_device_id`, `first_seen_at`, `revoked_at`; `UNIQUE (user_id, cache_guid)` — łączenie `DEVICE_INFO` z urządzeniem `nexus-identity` | nowa |
| `event_outbox` | `id` (uuid = `envelope.id`) | `stream` (`nexus:events:one`), `envelope` (jsonb, koperta zał. A.5), `created_at`, `published_at`, `attempts`, `last_error`; indeks `event_outbox_pending (created_at) WHERE published_at IS NULL`; wpisy opublikowane usuwane po 7 dniach | DDL `architektura-nexus.md` zał. A.5 |
| `processed_events` | (`group_name`, `event_id`) | `processed_at` — idempotencja grupy `one.events` (wstawienie w tej samej transakcji co skutek), czyszczenie po 8 dniach | `solutions/04-r04.md` rozdz. 5.6 |
| `account_lifecycle_runs` | (`kind`, `run_id`) — `kind` ∈ {`deletion`, `export`}, `run_id` = `deletion_id` albo `export_id` | `user_id`, `status` (`pending`, `done`, `failed`), `counts` (jsonb), `size_bytes`, `sha256`, `attempts`, `last_error`, `receipt_sent_at`, `completed_at` | nowa |
| `history_index_consent` | `user_id` | `enabled`, `changed_at`, `changed_by_client` (`client_id` tokenu) | nowa (rozdz. 3.8) |
| `history_index_entries` | `id` (UUIDv7) | `user_id`, `url_hash` (bytea, SHA-256), `url` (schemat, host, ścieżka), `title`, `first_visit_at`, `last_visit_at`, `visit_count`, `updated_at`; `UNIQUE (user_id, url_hash)`; indeks (`user_id`, `last_visit_at`) | nowa (rozdz. 3.8) |

Dane `history_index_entries` są jawne dla serwera (adresy bez zapytania i tytuły) — dlatego wyłącznie po zgodzie, z retencją 90 dni i usuwaniem całości przy wycofaniu zgody.

Klucze i szyfrowanie:

| Klucz | Gdzie | Rola |
|---|---|---|
| fraza synchronizacji użytkownika → klucz Nigori (scrypt `8192/8/11`, sól w `NigoriSpecifics`) | wyłącznie urządzenia użytkownika i klient Nexus Password | szyfruje wszystkie typy (tryb `CUSTOM_PASSPHRASE`, ADR-0014); utrata frazy = reset Sync (ze świeżym MFA) |
| klucz Keystore konta (16 B) | `sync_accounts.keystore_key_encrypted` | wydawany na żądanie bootstrapu Nigori (ADR-0022); nie chroni danych wrażliwych |
| `NEXUS_DATA_ENCRYPTION_KEYS` (koperta AES-256-GCM, `FieldCipher` z `src/common/crypto.ts`) | sekret jednostki przez `LoadCredential` (`platforma.E16`), dziś plik środowiska | szyfruje klucze Keystore w bazie; musi przejść razem z danymi (migracja z Nexusa 1.0 — poza planem 2.0) |
| sekret `X-Nexus-One-Sekret` | `/etc/danaco/nexus-one/sync-sekret` (dziś), potem `LoadCredential` | ścieżka ręczna `/wewnetrzne/*` (wygaszenie — krok `one.27` usunięty z planu) |
| klucz HMAC kursorów API (`solutions/04-r04.md` S4) | `LoadCredential` | podpis kursorów `/api/one/v1/*` |

Serwer aktualizacji (`update-server`):

| Dane | Format | Miejsce |
|---|---|---|
| katalog wydań | JSON: `apps[]{appId, channels{stable\|beta\|dev: []Release}}`, `Release{version, platform, arch, rollout 0–100, full{url, size, sha256}, diffs[]{format zucc\|puff, fromVersion, fromSha256, resultSha256}, runPath, runArguments}` (`internal/catalog/catalog.go`); walidacja przed podmianą, przeładowanie bez restartu | katalog danych składnika na platformie (`CATALOG_PATH`) |
| klucz prywatny CUP (ECDSA P-256, wersja 1) | PEM | dziś `~/.sekrety/nexus-one` konta admin (ADR-0045) → `LoadCredential` jednostki (`CUP_PRIVATE_KEY_PATH`, `CUP_KEY_VERSION=1`); publiczny w `browser/nexus/build/config.gni` |
| pakiety | deb, rpm, tar.xz, CRX3 instalatora Windows, AAB/APK | magazyn pakietów obsługiwany pod `…/nexus-one/update/repo/` (układ `dists/stable`, `pool/main`, `rpm/repodata`, `windows/` z linii 2) |
| klucz OpenPGP repozytorium (RSA 4096) | odcisk `7C4451FF…999B16F0` (`BLOCKERS.md` B12) | publiczny w `browser/nexus/installer/linux/nexus-one-archive-keyring.asc`, prywatny w sekretach kanału wydań (`platforma.W07`) |
| lista zagrożeń | scalone URLhaus + Phishing.Database (ADR-0044) | plik w magazynie pakietów, odświeżany dobowo timerem `danaco-nexus-one-threats.timer` |
| identyfikatory aplikacji updatera | GUID przeglądarki i updatera (łatka 0004, ADR-0027; Windows — łatka 0018) | w katalogu jako `appId` |

## 5. Zależności

Zapis kroków według `architektura-nexus.md` rozdz. 0.5; kolumna „Wymagane w kroku” podaje kroki planu `plan-wykonawczy-one.md`.

| Składnik | Kierunek | Interfejs | Wymagane w kroku `architektura-one.md` | Charakter |
|---|---|---|---|---|
| `tozsamosc` (`nexus-identity`) | korzysta z | OIDC (`/oauth/authorize`, `/oauth/token`, `/oauth/userinfo`, `/oauth/revoke`, JWKS); serwery zasobów `nexus-one`, klienci `nexus-one-desktop`, `nexus-one-android`, `nexus-one-service`, `nexus-search-service` (`tozsamosc.05`); pakiet weryfikacji tokenów (`tozsamosc.07`); identity na przedsionku ekosystemu (`tozsamosc.08`); MFA, `acr`, `amr` (`tozsamosc.12`); organizacje i rodziny (`tozsamosc.15`); procedura usunięcia i eksportu z `deletion_consumers`, `receipts` i częściami eksportu (`tozsamosc.16`); tokeny natywne, lista urządzeń, `identity.device.revoked` (`tozsamosc.18`); wygaszenie kont `nexus-account` (`tozsamosc.21`) | 2, 3, 6, 7, 8, 13, 26 | twarda |
| `platnosci` (`nexus-billing`, plan uprawnień `architektura-platnosci.md` część U) | korzysta z | katalog cech (`platnosci.U01`: `one.profile_backup.*`, `one.history_index.max_entries`), magazyn licznika i `GET /api/billing/v1/entitlements/me/usage` (`platnosci.U05`, `platnosci.U06`; D6 `solutions/04-r04.md`), oświadczenia `nexus_plan`, `nexus_active`, `nexus_tier` (`platnosci.U09`), migracja oświadczeń bez zrywania Nexus One i zakresy przejściowe (`platnosci.U10`), kontrola jakości „Free bez AI” (`platnosci.U13`); grupa `billing.funnel` konsumuje `one.premium_extension.*` | 3, 18, 21, 29 | twarda |
| `design` (`nexus-design`) | korzysta z / dostarcza dla | tokeny z wyjściem Chromium (`design.02`), `@nexus/design-lit` wariant `webui` (`design.07`), `@nexus/design-shell` Lit ze slotem (`design.10`), migracja WebUI Nexus One (`design.16`, wykonywana w repozytorium `nexus-one`); Nexus One oddaje `nexus-design-system` (`design.17`) | 15, 21 | twarda |
| `home` (`nexus-home`) | korzysta z / dostarcza dla | rejestr aplikacji dla przełącznika (`home.07`), centrum powiadomień — API i SSE (`r07.04`); Nexus One dostarcza `/api/one/v1/devices`, `/downloads`, `/channels`, `/sync/reset`, `/history-index/consent` | 6, 15, 20 / — | twarda / miękka |
| `platforma` (`nexus-platform`) | korzysta z | trasa serwera Caddy `/nexus-one/*` (`platforma.E01`), konto poza `danaco-nexus` (`platforma.E05`), rejestr składników i portów (`platforma.E10`), klaster 5434 (`platforma.E12`), Valkey z ACL (`platforma.E13`), Caddy per składnik (`platforma.E15`), sekrety `LoadCredential` (`platforma.E16`), `doctor` i kontrakt gotowości `/api/one/v1/internal/*` (`platforma.E17`), przeniesienie stosu Nexus One z Dockera (`platforma.E24`); repozytorium `DanacoGroup/danaco-nexus-2.0` (`platforma.W02`), wspólna kontrola jakości na serwerze (`platforma.W04`), konto budowy `nexus-build` (`platforma.W05`), szablon repozytorium (`platforma.W06`), rejestr artefaktów (`platforma.W07`), przedsionek repozytorium (`platforma.W08`), produkcja wewnętrzna (`platforma.W09`), budowa główna (`platforma.W10`), przedsionek ekosystemu (`platforma.W11`), promocja publiczna (`platforma.W12`), kanały klientów Omahy (`platforma.W16`) | 1, 3, 4, 5, 9, 10, 24 | twarda |
| szyna i kontrakt (`solutions/04-r04.md`) | korzysta z | schematy koperty i rejestru (`r04.R01`), rejestr typów (`r04.R02`), instancja Valkey szyny i ACL (`r04.R03`), biblioteka `@nexus/events` (`r04.R05`), `check-events` (`r04.R06`), specyfikacja licznika (`r04.R09`), zestawy usuwania i eksportu (`r04.R10`, `r04.R11`); schemat `extensions/premium.json` (`r04.K01`), wymagania slotu (`r04.K02`), `check-extensions` (`r04.K03`), generator E2E warstwy 4 (`r04.K04`), strażnik wyjścia HTTP (`r04.K05`), `conformance/service` (`r04.K07`), szablon kontroli jakości (`r04.K08`) | 1, 3, 5, 6, 7, 18, 21 | twarda |
| `calendar` (`nexus-calendar`) | korzysta z | `/upcoming` (`calendar.03`), API notatek (`calendar.07`), pakiet `calendar-api-contract` i test kontraktowy w `nexus-one` (`calendar.12`), narzędzie migracji `notes-from-nextcloud` (`calendar.13`), API notatek na produkcji wewnętrznej — warunek wydania kroku `one.16` na produkcję (`calendar.15`) | 16, 17 | twarda |
| `cloud` (`nexus-cloud`) | korzysta z | poświadczenia WebDAV urządzenia (`cloud.15`), WebDAV i odpowiedź 507 | 17, 18 | twarda |
| `search` (`nexus-search`) | korzysta z / dostarcza dla | `<nexus-search-box>` Lit i `/suggest` (`search.13`), pakiet `search-contract` (`search.08`); Nexus One dostarcza pozycję „Nexus Search” na liście wyszukiwarek dla `search.14` i źródło `one` (trasy `search-documents`, `one.history.changed`) dla `search.09` | 19, 29 / — | miękka |
| `password` (`nexus-password`) | dostarcza dla / korzysta z | kontrakt REST `/api/one/v1/sync/*` (KS1–KS12), `one.sync.reset`, `one.sync.keys_changed`; korzysta z wektorów `test-vectors/` (`password.02`), klienta `packages/sync-client` (`password.03`) i zestawu testów kontraktu (`password.04`) jako narzędzi testu | 8, 9, 14 | twarda dla `architektura-password.md`; miękka dla `architektura-one.md` |
| `notifier` (r07, `solutions/07-r07.md`) | dostarcza dla / korzysta z | `one.device.registered`, `one.device.removed`, `one.sync.reset` (katalog `r07.09`); API `unread-count` i SSE (`r07.04`) | 5 / 20 | miękka |
| `agent-nexus` (`architektura-agent-nexus.md`) | korzysta z (tylko Premium) | OIDC `aud=nexus-agent` (`agent-nexus.05`), API przebiegów (`agent-nexus.06`), rejestracje działań i panel (`agent-nexus.15`), panel Nexus One (`agent-nexus.17`, wykonywany na budowie przeglądarki z `one.13`) | 21 | miękka (Free działa bez niego) |
| `agents` (`architektura-agents.md`) | dostarcza dla | wymaganie F16 (rozdz. 7.3); kanał przeglądarki (`agents.10`), integracja w `nexus-one` (`agents.11`, wykonywana w tym repozytorium) | po 21 | miękka |
| r09 (`solutions/09-r09.md`) | dostarcza dla | Nexus One jako klient Chromium desktop i Android; serwer aktualizacji jako wspólna usługa (`r09.09`, D-16); podpisywanie (`r09.08`) | 10, 26 | miękka |
| `design` (`architektura-design.md`, powłoka Lit) | dostarcza dla | wymagania nawigacji z rozdz. 7.4 | 15 | twarda |

## 6. Tabela przejścia kodu

### 6.1 Przechodzi (ścieżka źródłowa → miejsce docelowe)

| Źródło | Cel | Uwagi |
|---|---|---|
| `nexus-one-1/nexus-one-browser/` (całość) | `nexus-one/apps/browser/` | łatki 0001–0018 bez zmian w kroku `one.01` |
| `nexus-one-1/nexus-account/service/src/sync/{protocol,sync.service,sync.controller}.ts` | `nexus-one/apps/sync-server/src/{protocol,sync}/` | rdzeń protokołu |
| `nexus-one-1/nexus-account/service/src/nexus-sync/*.ts` | `nexus-one/apps/sync-server/src/{auth,token-bridge,health}/`, `main.ts` | `config.ts`, `nexus-token.guard.ts`, `gaia-bridge.controller.ts`, `sync-bootstrap.ts`, `memory-rate-limiter.ts`; `sync-health.controller.ts` przepisany na `/health/live`, `/health/ready` (rozstrzygnięcie 10) |
| `nexus-one-1/nexus-account/service/src/nexus-sync/internal.controller.ts` | `nexus-one/apps/sync-server/src/api/internal.controller.ts` | zastąpiony protokołem usunięcia, rozstrzygnięcie 4 (krok `one.27` usunięty z planu) |
| `nexus-one-1/nexus-account/service/src/{common,database,rate-limit,config}` (część używana przez Sync) | `nexus-one/apps/sync-server/src/common/` | wydzielenie zależności `SyncService` |
| `nexus-one-1/nexus-account/service/drizzle-sync/` | `nexus-one/apps/sync-server/drizzle/` | migracja 0000 bez zmian |
| `nexus-one-1/nexus-account/service/test/{sync,nexus-sync}.test.ts`, `sync-client.ts`, `database.ts`, `containers.test.ts` | `nexus-one/apps/sync-server/test/` | Testcontainers na podmanie; `sync-client.ts` także jako klient testu wydania (krok `one.09`) |
| `nexus-one-1/nexus-infra/update-server/` | `nexus-one/apps/update-server/` | moduł Go `apps/update-server` w `nexus-one/kod` |
| `nexus-one-1/nexus-infra/sync/{wydanie.sh,renderuj.sh,szablony/}` | `nexus-one/deploy/` | jednostki przemianowane na `danaco-nexus-one-*`; wartości (konta, porty) z rejestru `nexus-platform` |
| `nexus-one-1/docs/` | `nexus-one/docs/` | ADR zastąpione decyzjami Nexus 2.0 oznaczone |
| `nexus-one-1/.github/workflows/{nexus-infra,security,release-linux}.yml` | kontrola jakości na serwerze (`repozytorium/wydania/budowa/kontrola-kroku.sh`, profile `go`, `chromium`) | przepływy GitHub Actions wygasają; ich kontrole przechodzą do wspólnej kontroli jakości (`platforma.W04`) |
| `nexus-one-2/nexus-infra/deploy/publish-packages.sh` | `nexus-one/tools/packaging/linux/publish-packages.sh` | klucz OpenPGP linii 1, adresy `…/nexus-one/update/repo` |
| `nexus-one-2/nexus-infra/deploy/publish-windows.sh` | `nexus-one/tools/packaging/windows/publish-windows.sh` | zamiast `releases.json` — `update-server catalog publish`; GUID z łatki 0018 linii 1 |
| `nexus-one-2/docs/adr/0039-windows-cross-build-and-test-machine.md`, `0050-windows-auto-update.md` | `nexus-one/docs/adr/` jako wejście do nowej decyzji o `UpdaterSetup.exe` | maszyna testowa: `danaco-srodowisko windows` (zasady serwera) |
| `nexus-one-2/dist/repo/` (układ katalogów) | wzorzec magazynu pakietów `update-server` | pakiety linii 2 nie przechodzą (inna tożsamość, klucz OpenPGP linii 2) |
| logika scalania list zagrożeń linii 2 (ADR-0044 linii 2, Node) | `nexus-one/apps/update-server/internal/threats/` (Go) | przepisanie |

### 6.2 Wydzielić

| Co | Z czego | Jak |
|---|---|---|
| tryb Sync | `nexus-account` (wspólny proces kont i Sync, dwa punkty wejścia `main.ts`/`sync-main.ts`) | usunąć moduły kont; `SyncService` zależy dziś od `DatabaseModule`, `FIELD_CIPHER`, `RateLimiter`, `DomainError`, `invalidToken` z `tokens/token.service.ts` — przenieść tylko te |
| zasady profilu | `nexus-ai/backend/nexus/api/modules/nexus_one.py:112` | do `GET /api/one/v1/profile-policy` (dane z `nexus-identity`) |
| tokeny i kolory | `nexus-design-system/packages/tokens`, `lit`, `brand` | do `nexus-design` (`architektura-design.md`); w `nexus-one` zostaje tylko import |

### 6.3 Zbudować od nowa

| Co | Krok |
|---|---|
| `/api/one/v1/*` (urządzenia, stan i reset Sync ze świeżym MFA, kanały, pobrania, zasady profilu, zdarzenia lejka) | `one.07` |
| `event_outbox` i koperta (`architektura-nexus.md` zał. A.5), typy `one.*`, przekaźnik, grupa `one.events` | `one.05` |
| konsument `identity.account.deleted` (grupa `one.events`) potwierdzenie `receipts`, część eksportu po `identity.account.export_requested`, tombstone kont | `one.06` |
| kontrakt REST dla Nexus Password (`/sync/keys` z `PUT`, `/sync/credentials`, `:commit`), metoda `SyncService.commitForTypes`, macierz zakres × trasa, blokady resetu ze świeżym MFA, odrzucanie PBKDF2, `one.sync.reset`, `one.sync.keys_changed` | `one.08` |
| ocena siły frazy w `chrome://nexus-signin`, cel `nexus_sync_vectors_unittests`, workflow `password-vectors.yml` | `one.14` |
| przełącznik aplikacji Nexus Home na nowej karcie i w panelu bocznym | `one.15` |
| klient API notatek `nexus-calendar` w procesie przeglądarki (zmiana łatki 0011 i `nexus_sidebar_page_handler.cc`), metoda `DeleteNote` | `one.16` |
| klient poświadczeń WebDAV `nexus-cloud`, karta „Następne” na `/upcoming` | `one.17` |
| limity kopii profilu i kontrola licznika przestrzeni | `one.18` |
| pozycja „Nexus Search” (łatka 0009), `<nexus-search-box>` z wynikami lokalnymi | `one.19` |
| klient centrum powiadomień (licznik, SSE, `NotificationDisplayService`) | `one.20` |
| deklaracja `extensions/premium.json`, rejestr C++ punktów, slot `@nexus/design-lit`, kontrola planu, `premium-extension-events`, autoryzacja przyrostowa | `one.21` |
| indeks historii za zgodą: `NexusHistoryIndexUploader`, `/history-index/*`, `search-documents`, `one.history.changed` | `one.29` |
| budowa i pakowanie Windows (instalator, `UpdaterSetup.exe`, CRX3 w katalogu Go) | `one.12` |
| scalanie list zagrożeń w Go, timer, test E2E serwera aktualizacji z przeglądarką (`update-check.mjs`) | `one.10` |
| Android (F15) | `one.26` |

### 6.4 Wygasić

| Co | Kiedy | Kontrola |
|---|---|---|
| `nexus-cloud`, `nexus-copilot`, `nexus-infra/{compose,helm,terraform,nginx}`, workflowy `nexus-cloud.yml`, `nexus-copilot.yml`, `nexus-design-system.yml` | krok `one.01` | `git ls-tree -d HEAD` bez tych katalogów |
| moduły kont `nexus-account` (auth, MFA, passkeys, OAuth, SSO, rodziny, subskrypcje, RODO, portal, `packages/api-client`) — własne konta Nexus One | krok `one.02` | `grep -r "@nexus/account" nexus-one` → 0; znacznik `nexus-account-specyfikacja` istnieje |
| dawne trasy zdrowia linii 1 (`sync-health.controller.ts`, `internal/v1/live`, `healthz`, `readyz`) | `one.03`, `one.10` | `rg -n "internal/v1/live\|healthz\|readyz" sync-server/src update-server` → 0 |
| tryb lokalny asystenta z Ollamą (ADR-0030) i test `assistant-local.mjs`; konsument `nexus_assistant` (→ `nexus_agent`), adres `nexus_assistant_url` (`assistant.nexus-one.danaco.pl`) | krok `one.13` | brak połączeń z `127.0.0.1:11434`; `rg -l 'nexus_assistant_url\|v1/assistant' browser` → 0 |
| adres `nexus_cloud_url` (`cloud.nexus-one.danaco.pl`) i konsument `nexus_cloud` | krok `one.17` | `grep -r "nexus-one.danaco.pl" browser/` → 0 |
| notatki jako pliki `Nexus/Notatki/*.md` | krok `one.16` | `grep -rn "kNotesFolder" browser/nexus` → 0 |
| `POST /wewnetrzne/konta/<sub>/usun`, sekret `X-Nexus-One-Sekret`, kolejka `nexus_one_usuniecia_sync` w Nexus AI | `one.27` — krok usunięty z planu (Nexus 2.0 bez migracji z 1.0) | `curl` na trasę → 404; tabela w `nexus-ai` pusta |
| jednostka `nexus-one-sync-przedsionek` (port 8970), konto systemowe `nexus-one-sync` | `one.04` (zastąpione `danaco-nexus-one-sync-test` na 9287, konto `nexus-one-test`) | `systemctl list-units 'nexus-one-sync*'` → brak; `ss -ltn 'sport = :8970'` → brak nasłuchu |
| stos linii 2: `nexus-one2@przedsionek`, `nexus-one2@produkcja`, `nexus-one2-zagrozenia@*.timer`, trasy Caddy `nexus-one2/*`, `/etc/danaco/nexus-one2/` | `one.27` — krok usunięty z planu (Nexus 2.0 bez migracji z 1.0) | `systemctl list-units 'nexus-one2*'` → brak; `curl -I https://api.danaco-nexus.pl/nexus-one2/update/repo/` → 301 na `…/nexus-one/update/repo/` albo 410 |
| zakresy przejściowe `nexus.sync`, `nexus.browser_policy`, `nexus.assistant`; odbiorcy `nexus-api` i `nexus-one-sync` dla klientów Nexus One | krok `one.27` (usunięty z planu) | metryka `nexus_one_legacy_scope_total` = 0 przez 14 dni; wpis klienta w `nexus-identity` bez tych zakresów |
| `nexus-design-system` w `nexus-one` | `design.17` | `import-design-tokens.sh` czyta z `nexus-design` |

## 7. Punkty rozszerzeń Premium

### 7.1 Deklaracja `extensions/premium.json` (format `architektura-nexus.md` zał. A.8)

Zasada Free: punkty są wkompilowane, ale w profilu bez `nexus_plan=premium` nie wykonują żadnego wywołania sieciowego do usług Premium, a konsumenci tokenów `nexus_agent` i `nexus_agents_browser` nie dostają tokenu (lista z ADR-0050 pkt 7). Przeglądarka czyta plan z oświadczeń tokenu ID / `userinfo` (`nexus_plan`, `nexus_active`) i odświeża go co 15 min oraz po każdej odpowiedzi 402. Treść (pytanie, tekst strony) nie przechodzi przez punkt — `data` zawiera wyłącznie identyfikatory typu `integer`; tekst wpisany przez użytkownika (`user_input: true`) renderuje panel dostawcy, nie przeglądarka.

| `id` | `place` (`view`, `placement`, `anchor`, `route`) | `trigger` | `action` | `data` | `user_input` | `required_scopes` | `free_behavior` | `premium_provider` |
|---|---|---|---|---|---|---|---|---|
| `one.newtab.ask` | `newtab`, `search_results`, `search-box.mode-ask`, `/nexus-newtab` | `premium-one-newtab-ask` | `ask` | — | tak | `nexus.agent` | `hidden` | `agent` |
| `one.sidebar.agent` | `sidebar`, `side_panel`, `toolbar.agent-button`, `/nexus-sidebar` | `premium-one-sidebar-agent` | `agent` | `tab_id` (`integer`) | tak | `nexus.agent` | `teaser` | `agent` |
| `one.page.ask` | `page`, `context_menu`, `context-menu.selection`, `/test/page` | `premium-one-page-ask` | `ask` | `tab_id` (`integer`, wymagane), `frame_id` (`integer`) | tak | `nexus.agent` | `hidden` | `agent` |
| `one.page.selection_bar` | `page`, `toolbar`, `selection-bar`, `/test/page` | `premium-one-page-selection-bar` | `selection_bar` | `tab_id` (`integer`, wymagane), `frame_id` (`integer`) | nie | `nexus.agent` | `hidden` | `agent` |
| `one.page.translate` | `page`, `toolbar`, `translate-bubble`, `/test/page` | `premium-one-page-translate` | `translate` | `tab_id` (`integer`, wymagane), `frame_id` (`integer`) | nie | `nexus.agent` | `hidden` | `agent` |
| `one.browser.actor` | `page`, `toolbar`, `toolbar.actor-button`, `/test/page` | `premium-one-browser-actor` | `actor` | `tab_id` (`integer`, wymagane) | tak | `nexus.agent`, `nexus.agents` | `hidden` | `agents` |
| `one.page.summarize` | `reader`, `toolbar`, `reader.toolbar`, `/test/article` | `premium-one-page-summarize` | `summarize` | `tab_id` (`integer`, wymagane) | nie | `nexus.agent` | `hidden` | `agent` |
| `one.search.answer` | `serp`, `search_results`, `side-panel.answer`, `/test/serp` | `premium-one-search-answer` | `answer` | `tab_id` (`integer`, wymagane) | nie | `nexus.agent` | `hidden` | `agent` |

Wspólne pola: `place.surface = "browser"`, `status: "planned"`, `funnel` = `one.premium_extension.viewed` / `.activated`. `route` dla powierzchni `browser` wskazuje stronę WebUI (`/nexus-newtab` = `chrome://nexus-newtab/`) albo stronę testową harnessu E2E (`browser/test/e2e/strony/`). `title_key` = `premium.<id>` w `nexus_strings.grd`. Deklaracja ma 8 punktów; katalog punktów aplikacji Free — `solutions/04-r04.md` rozdz. 15.

Fragment deklaracji:

```json
{
  "schema_version": 1,
  "app": "one",
  "extensions": [
    {
      "id": "one.sidebar.agent",
      "app": "one",
      "place": {
        "surface": "browser",
        "view": "sidebar",
        "anchor": "toolbar.agent-button",
        "placement": "side_panel",
        "route": "/nexus-sidebar",
        "trigger": "premium-one-sidebar-agent"
      },
      "action": "agent",
      "title_key": "premium.one.sidebar.agent",
      "data": [
        {
          "name": "tab_id",
          "type": "integer",
          "required": false
        }
      ],
      "user_input": true,
      "required_scopes": [
        "nexus.agent"
      ],
      "free_behavior": "teaser",
      "funnel": {
        "viewed": "one.premium_extension.viewed",
        "activated": "one.premium_extension.activated"
      },
      "premium_provider": "agent",
      "status": "planned"
    }
  ]
}
```

### 7.2 Mechanizm w przeglądarce

| Element | Realizacja |
|---|---|
| punkty w WebUI (`newtab`, `sidebar`) | komponent `nx-extension-slot` z `@nexus/design-shell` (Lit, wariant `webui`, `design.10`) z identyfikatorem punktu i `data` w kotwicy; slot dostaje oświadczenia planu przez Mojo z procesu przeglądarki (bez sieci) |
| punkty w interfejsie Views i menu (`page.*`, `reader.*`, `serp.*`, `browser.actor`) | rejestr C++ `NexusPremiumExtensionRegistry` w `nexus/browser/premium/`, generowany akcją GN z `extensions/premium.json` (nagłówek z identyfikatorami, kotwicami i `free_behavior`); pozycje menu i przyciski dodawane wyłącznie, gdy rejestr zwraca stan Premium |
| Free, `hidden` | brak elementu, brak zdarzenia lejka |
| Free, `teaser` (`one.sidebar.agent`) | zaślepka z banerem „Usługa Premium” (komponent `nexus-design`) z `data-testid = premium-one-sidebar-agent`; wyświetlenie raz na sesję → `POST /api/one/v1/premium-extension-events` `kind: "viewed"`; użycie → `kind: "activated"` i nowa karta `{home}/premium?from=one.sidebar.agent`; „Nie teraz” zamyka zaślepkę bez zdarzenia |
| Premium | autoryzacja przyrostowa `nexus.agent` (i `nexus.agents` dla `one.browser.actor`); proces przeglądarki pobiera scalony rejestr `registry/extensions.json` z produkcji publicznej Nexus Home (`architektura-nexus.md` zał. A.8) i dopiero wtedy poznaje adres panelu dostawcy (`panel_url`, rozdz. 7.3); w Free rejestr nie jest pobierany, a budowa przeglądarki nie zawiera adresów usług Premium (warstwy 1–2 `free-no-ai`) |
| treść strony dla dostawcy | panel dostawcy (strona webowa w panelu bocznym) prosi proces przeglądarki przez interfejs Mojo `nexus.mojom.PagePremiumBridge` o kontekst karty `tab_id` (adres, tytuł, tekst ≤ 60 000 znaków) — tylko po działaniu użytkownika („Dołącz stronę”), tylko dla źródła panelu z rejestru i tylko z ważnym `nexus.agent` |
| kontrola jakości | `nexus-contract check-extensions` (warstwa 3 i 6, `r04.K03`; dla Lit — znacznik slotu `@nexus/design-lit`; dla C++ — test `premium_manifest_unittest`: każdy `extensions[].id` ma wpis w rejestrze C++ i odwrotnie); warstwy 1–2 — zadanie `free-no-ai` (`platnosci.U13`, kontrola 6 `platforma.W04`); warstwa 4 — `premium-free-guard.mjs` generowany z deklaracji dla `surface: browser` (generator `r04.K04` obsługuje `web` — rozszerzenie o `browser` wykonuje `one.21`, PR do `nexus-platform`); warstwa 5 — strażnik wyjścia HTTP w testach `sync-server` (`NEXUS_PREMIUM_EGRESS_GUARD=fail`, `r04.K05`) |

### 7.3 Wymagania dla usług Premium (agent sterujący przeglądarką F16 i dostawcy punktów)

Przekazywane do `architektura-agents.md` (rozdz. 6) i `architektura-agent-nexus.md` jako wymaganie wejściowe; uzgodnione z kontraktem `architektura-agents.md` (kanał `wss://…/api/agents/v1/browser/channel`, zakres `nexus.agents.browser`, token z `cnf.jkt`):

| Wymaganie | Źródło |
|---|---|
| każda czynność widoczna dla użytkownika i możliwa do przerwania; potwierdzenie przed płatnością, wysłaniem formularza z danymi osobowymi, pobraniem i uruchomieniem programu | `nexus-one-1/docs/architecture/funkcje-rozszerzone.md` (zasady bezpieczeństwa agenta), ADR-0049; `architektura-agents.md` 6.5 |
| agent nie ma dostępu do haseł, passkeys i danych płatniczych (konsumenci `nexus_agent`, `nexus_agents_browser` nie dostają tokenów Sync; strony `chrome://` i menedżer haseł wyłączone z akcji; obserwacje bez wartości pól `password` i `cc-*`) | ADR-0014, ADR-0050 pkt 7, `architektura-agents.md` zagrożenie 49 |
| dziennik czynności w panelu `one.sidebar.agent` i w historii Agenta Nexus | `funkcje-rozszerzone.md`, `architektura-agents.md` zagrożenie 48 |
| wykonanie czynności w procesie przeglądarki (framework `chrome/browser/actor` Chromium 154), decyzja po stronie `nexus-agents`/Agenta Nexus; adres kanału przypięty w `config.gni` (`architektura-agents.md` zagrożenie 44) | ADR-0049, `architektura-agents.md` |
| klucz urządzenia Nexus One rejestrowany przy parowaniu i token z `cnf.jkt` (`architektura-agents.md` U10, U11) — łatka w `nexus-one` w ramach `agents.11` | `architektura-agents.md` rozdz. 6.7 |
| dla powierzchni `browser` dostawca dostarcza **stronę panelu** (pole `panel_url` w rejestracji `extensions.json` usługi, `architektura-nexus.md` zał. A.8), a nie moduł JS (`/agent/ext/<point>.js` z `agent-nexus.15`): WebUI Chromium nie ładuje skryptów z sieci (CSP, ADR-0026) | ADR-0026; wymaganie do `solutions/04-r04.md` rozdz. 15 i `architektura-agent-nexus.md` |
| polecenia głosowe bez usług Google — z usługi `audio` (`architektura-audio.md`) | `funkcje-rozszerzone.md` gr. 3 |
| wzorzec `required_scopes` dopuszcza `nexus.agents.browser`; deklaracja podaje `nexus.agent`, `nexus.agents`, a `nexus.agents.browser` nadaje wyłącznie token powiązany z urządzeniem (`cnf.jkt`) | `architektura-nexus.md` zał. A.8 |

### 7.4 Wymagania dla powłoki `nexus-design` — nawigacja z Nexus One

Wynik linii 1 istotny dla powłoki i nawigacji ekosystemu:

| Wymaganie | Uzasadnienie z kodu linii 1 |
|---|---|
| komponenty powłoki (przełącznik aplikacji, menu konta, znak aplikacji, plakietka powiadomień) muszą istnieć w **Lit** (nie tylko React) i działać bez dostępu do sieci w czasie renderowania | WebUI Chromium to Lit + Mojo (ADR-0002); strony WebUI z Mojo nie mają sieci (ADR-0026) — dane podaje proces przeglądarki |
| rejestr aplikacji dla przełącznika jako statyczny JSON w pakiecie `nexus-design` (nazwa, adres, ikona SVG, kolejność), wkompilowany w budowę i odświeżany przez proces przeglądarki z publicznego adresu (`GET /apps` Nexus Home, `home.07`) | budżet FCP nowej karty 300 ms (NF-2, ADR-0034; zmierzone 40–44 ms bez sieci przy otwarciu) |
| ikony aplikacji jako SVG z jednym kolorem z tokenu, dodatkowo wektor `.icon` dla paska narzędzi (Views) | `nexus/browser/ui/vector_icons/nexus_satellite.icon` |
| tokeny z wyjściem `chromium` (nagłówek C++ dla miksera kolorów ramy) | `browser/scripts/import-design-tokens.sh` → `nexus/browser/ui/color/nexus_theme_tokens.h` (ADR-0047) |
| adresy aplikacji stabilne (poddomeny albo ścieżki — rozstrzygnięcie 18) i otwierane w zwykłej karcie; schemat `nexus://` zarezerwowany dla stron wewnętrznych przeglądarki | ADR-0029 |
| lokalizacja napisów powłoki w GRIT (`nexus_strings.grd`) — pakiet `nexus-design` dostarcza teksty w JSON przetwarzalnym przez `update-translations.py` | ADR-0035 |
| dostępność: przełącznik obsługiwany klawiaturą i czytnikiem ekranu, audyt axe WebUI 0 naruszeń | test `test/e2e/a11y-webui.mjs` |
| panel boczny zostaje natywnym WebUI (notatki, chmura, przełącznik); powłoka Nexus Home w trybie osadzonym (`?widok=panel`, `solutions/09-r09.md`) może być dodatkową pozycją panelu jako zwykła treść webowa — bez Mojo i bez tokenów przeglądarki | ADR-0026, ADR-0038 |

## 8. Bezpieczeństwo i limity Free

### 8.1 Uwierzytelnienie i dane

| Zasada | Realizacja |
|---|---|
| serwer Sync uwierzytelniany **wyłącznie** tokenami Nexus Home | `NexusTokenGuard`: ES256, `typ: at+jwt`, `iss` = wystawca `nexus-identity`, odbiorcy i zakresy z macierzy rozdz. 3.1, `sub` UUID (`nexus-token.guard.ts`); brak tabel kont, haseł i sesji w `nexus-one`; własne konta linii 1 (`nexus-account`) i linii 2 (`account-api`, schemat `account.*`) wygaszone |
| tokeny Nexus Home nie trafiają do Google | lista konsumentów w łatce 0015 (ADR-0050 pkt 7, rozdz. 3.5), `google_api_key = ""` (`args/common.gni`, ADR-0010), GCM wyłączony (łatka 0013, ADR-0041) |
| dane wrażliwe tylko szyfrogramy | `SENSITIVE_TYPES` + wymóg `CUSTOM_PASSPHRASE` (ADR-0014, ADR-0022); test integracyjny na poziomie bazy dla obu kanałów zapisu — protokół i kontrakt REST (KS9) |
| siła frazy | ≥ 12 znaków (`signin_app.ts:104`, dziś) i ocena zxcvbn ≥ 3 liczona w procesie przeglądarki przez `password_manager::IsWeak` (`components/password_manager/core/browser/ui/weak_check_utility.cc`: `kLowSeverityScore = 2`, słabe = wynik ≤ 2) — kompensuje niski koszt scrypt `N=2^13` (`architektura-password.md` 8.3) |
| reset Sync i zmiana kluczy | `CLEAR_SERVER_DATA`, `POST /sync/reset` i `PUT /sync/keys` tylko ze świeżym uwierzytelnieniem (`acr=urn:nexus:acr:mfa`, `auth_time` ≤ 300 s); reset nigdy dla `nexus.password*` (KS4, KS5) |
| cofnięcie urządzenia | po wygaśnięciu access tokenu (≤ 15 min); refresh token rotowany z wykrywaniem ponownego użycia |
| konto usunięte | tombstone blokuje ponowne założenie konta Sync tokenem ważnym jeszcze po usunięciu; odpowiedź 401 `konto-nieaktywne` (`solutions/04-r04.md` rozdz. 7.1 wym. 5) |
| zdarzenia bez treści | rozdz. 3.4 |
| historia przeglądania | opuszcza urządzenie wyłącznie po włączeniu zgody (domyślnie wyłączona); adres obcinany w przeglądarce do schematu, hosta i ścieżki, serwer odrzuca adres z zapytaniem lub fragmentem (422); pomijane okna prywatne, profil gościa, adresy prywatne; retencja 90 dni; wycofanie zgody usuwa wszystko w jednej transakcji i z indeksu w ≤ 60 s (rozdz. 3.8); zakładki i lista czytelnicza nie opuszczają urządzenia nigdy |
| izolacja konta systemowego | konto `nexus-one` (`architektura-platforma.md` część E 5.3) **poza** grupą `danaco-nexus`; gniazdo PostgreSQL przez katalog gniazd wspólnych (audyt 06 [WYSOKI] „Konto obcej usługi `nexus-one` w grupie `danaco-nexus`”, `platforma.E05`) |
| kolizja portów | porty Nexus One wyłącznie z rejestru składników (rozdz. 9); kontrola `doctor` `port bez właściciela` (audyt 06 [KRYTYCZNY] „Strona diagnostyki … pod adresem Sync”, `platforma.E01`) |
| potwierdzenie usunięcia danych | potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/one` do `nexus-identity` (rozstrzygnięcie nr 4), konto nieznane → `deleted`, nigdy 404 — zamiast „dowolne 404 = sukces” (audyt 06 [WYSOKI] i [ŚREDNI] dot. `nexus_one_sync.py:41-46`, `:122-127`) |
| CORS | brak na wszystkich trasach: `/api/one/v1/sync/*` wywołuje BFF Nexus Password (serwer–serwer) i klienci natywni (KS10) |
| ograniczenie częstości i rozmiaru | `MemoryRateLimiter` na `/v1/sync/command`, `/api/one/v1/sync/*` i `/history-index/entries` (proces jednoinstancyjny); `request_body` 16 MB w Caddy; partia `credentials:commit` ≤ 100 encji, `history-index/entries` ≤ 500 wpisów |

### 8.2 Podpisywanie i łańcuch dostaw

| Element | Mechanizm | Stan |
|---|---|---|
| odpowiedzi serwera aktualizacji | CUP-ECDSA P-256, klucz v1, publiczny w `config.gni`; oficjalne budowy wymagają klucza (ADR-0027, ADR-0045) | gotowe; walidacja BR-8 z budową oficjalną otwarta (`BLOCKERS.md` B11) |
| pakiety Windows w updaterze | CRX3 podpisany kluczem wydań; SHA-256 w katalogu | do zbudowania (krok `one.12`) |
| pliki wykonywalne Windows | Authenticode z certyfikatem EV | **blokada zewnętrzna** B3 |
| repozytorium apt/rpm | OpenPGP RSA 4096 (`InRelease`, `Release.gpg`, `repo_gpgcheck=1`) | klucz linii 1 gotowy (B12); hosting — krok `one.10` |
| macOS | Developer ID + notaryzacja | blokada B2/B4 |
| Android | klucz podpisu aplikacji, Play App Signing, `assetlinks.json` dla `nexus-one-android` | F15 (krok `one.26`), blokada B13 |
| artefakty serwerów | podpis `cosign sign-blob` przy przyjęciu do rejestru (`platforma.W07`) | `platforma` |
| CI | `security.yml` (semgrep z regułami F10, gitleaks), Trivy dla obrazów, `osv-scanner`, `govulncheck` (`scripts/security-scan.sh`); wspólna kontrola jakości `nexus-wydania kontrola` (`architektura-platforma.md` część W) | istnieje / `platforma` |
| zgodność Nigori z Nexus Password | `nexus_sync_vectors_unittests` na wektorach `nexus-password/test-vectors` przy każdej zmianie `CHROMIUM_VERSION` (KS11) | krok `one.14` |

### 8.3 Łatki bezpieczeństwa Chromium i rytm aktualizacji upstream

| Zdarzenie upstream | Rytm | Reakcja Nexus One | Termin od publikacji upstream |
|---|---|---|---|
| nowe wydanie główne Chromium Stable | co 4 tygodnie | przeniesienie łatek (`sync.sh` z nową wersją w `CHROMIUM_VERSION`, `apply-patches.sh`, poprawa konfliktów), pełny zestaw testów, wektory `architektura-password.md`, kanał `dev` → `beta` → `stable` | ≤ 10 dni do `stable` |
| wydanie poprawkowe bezpieczeństwa (ten sam główny numer) | zwykle co tydzień | budowa bez zmian łatek, testy dymne i E2E podstawowe, publikacja na `stable` z rolloutem 10 % → 100 % w 24 h | ≤ 72 h; dla błędów oznaczonych jako wykorzystywane („exploit in the wild”) ≤ 48 h |
| zmiana protokołu Sync, `EntitySpecifics` lub Nigori | nieregularnie | test zgodności `sync-two-profiles.mjs` i wektorów `architektura-password.md` na nowej wersji przed publikacją; serwer bez zmian, dopóki nie zmienia się kontrakt `SyncEntity` (ADR-0022) | w ramach wydania głównego |

Numeracja wersji: `MAJOR.MINOR.BUILD` z Chromium, czwarta część `1000 + n` (n — kolejne wydanie Nexus One na tej samej wersji Chromium) — przyjęte z linii 2 (`dist/nexus-one-154.0.8037.1002…1004`), pozwala wydać poprawkę nakładki bez nowej wersji upstream.

### 8.4 Limity Free

Nexus One nie ma limitów płatnych: przeglądarka, Sync i aktualizacje są w Free bez ograniczeń funkcji. Wartości limitów pochodzą z katalogu cech `nexus-billing` (`platnosci.U01`) i trafiają do przeglądarki przez `GET /api/one/v1/profile-policy` (zasady profilu — „konfiguracja polityki przeglądarki” w rozumieniu `architektura-cloud.md` rozdz. 0.6), nie z kodu:

| Cecha (propozycja nazw dla `features.yaml`) | Wartość Free | Egzekwowanie |
|---|---|---|
| `one.sync.max_bytes` — rozmiar danych Sync na konto | 200 MB (propozycja) | `COMMIT` ponad limit → odpowiedź z błędem `THROTTLED`; REST → 429 `limit-planu` (D15 `solutions/04-r04.md`); dane Sync nie liczą się do miejsca planu (`solutions/04-r04.md` rozdz. 10: „Nexus One — nieliczony”) |
| `one.devices.max` | wspólne z `home.devices` (`architektura-platnosci.md` część U: „`one.devices` liczone w `home.devices`”) | `nexus-identity` przy logowaniu urządzenia |
| `one.profile_backup.max_archive_bytes` — rozmiar jednego archiwum `.nxbackup` | **5 MB** (`architektura-cloud.md` rozdz. 0.6) | przeglądarka nie wysyła większego archiwum i pokazuje komunikat w panelu; archiwum zawiera tylko `manifest.json`, `bookmarks.html`, `settings.json`, `extensions.json` (ADR-0040) — typowo kilkadziesiąt do kilkuset KB; bezpiecznik rozpakowania 256 MiB bez zmian (`profile_backup.cc:64`) |
| `one.profile_backup.max_copies_per_device_profile` | **3** (`architektura-cloud.md` rozdz. 0.6) | po udanym zapisie nowej kopii przeglądarka usuwa najstarsze kopie tej pary urządzenie–profil ponad limit (WebDAV `DELETE` w `Kopie zapasowe/Nexus One/`) |
| `one.history_index.max_entries` | 20 000 (propozycja) | serwer usuwa najstarsze wpisy ponad limit (rozdz. 3.8) |
| stan przestrzeni przed kopią | — | przed wysyłką `GET /api/billing/v1/entitlements/me/usage` (D6 `solutions/04-r04.md`): stan `exceeded` → **kopia automatyczna wstrzymana**, ręczna możliwa po potwierdzeniu w panelu (`architektura-cloud.md` rozdz. 0.6); wolne miejsce (`limit − used`) mniejsze niż archiwum → brak wysyłki; odpowiedź WebDAV 507 → komunikat z odnośnikiem `/home/storage` (pkt 4) |

Uzasadnienie (D-15): kopia profilu zostaje w Free i liczy się do jednego licznika (składowa `cloud`, `architektura-cloud.md` rozdz. 0.6). Wartości są wartościami `architektura-cloud.md` — właściciela przestrzeni. Kopia jest szyfrowana kluczem z frazy synchronizacji (ADR-0040: „utrata frazy synchronizacji oznacza utratę dostępu do kopii”), więc **nie** odtwarza zakładek po utracie frazy; służy odtworzeniu profilu na nowym urządzeniu albo po usunięciu danych lokalnych, także przy wyłączonej synchronizacji części typów (ADR-0040, „Konsekwencje”). Typowe zajęcie: kilkadziesiąt–kilkaset KB × 3 na parę urządzenie–profil; górną granicę dla wielu urządzeń wyznacza jeden licznik i wstrzymanie kopii w stanie `exceeded`. Zapis pobrań (`Nexus/Pobrane`) podlega zwykłym limitom Nexus Cloud.

## 9. Dane do runbooka

Porty według rejestru `nexus-platform/uslugi/skladniki.json` i rozstrzygnięcia wiążącego nr 11 (n = 8, blok 9280–9289, tabela 0.1): serwer Sync i API `+0` (9280), port wewnętrzny Sync `+1` (9281, `/api/one/v1/internal/*`, `/metrics`), serwer aktualizacji `+2` (9282, Omaha, `repo/`), port wewnętrzny serwera aktualizacji `+3` (9283); przedsionek składnika 9285/9286, przedsionek ekosystemu 9287/9288, serwer aktualizacji przedsionków z puli 9460–9499. Wpis `one` w rejestrze `architektura-platforma.md` część E 5.3: jednostki `danaco-nexus-one-sync` i `danaco-nexus-one-update`, bez jednostki kont (konta wygaszone, rozdz. 1.2).

| Pozycja | Produkcja | Przedsionek ekosystemu | Przedsionek repozytorium |
|---|---|---|---|
| Serwer Sync i API | `danaco-nexus-one-sync.service`, 127.0.0.1:9280 (Sync, `/api/one/v1`, `/health/*`), 9281 (`/api/one/v1/internal/*`, `/metrics`) | `danaco-nexus-one-sync-test.service`, 9287 / 9288 | `danaco-nexus-one-sync-przedsionek.service`, 9285 / 9286 |
| Serwer aktualizacji | `danaco-nexus-one-update.service`, 9282 (Omaha `service/update2/json`, `repo/`, `/health/*`), 9283 (`/api/one/v1/internal/*`, `/metrics`) | `danaco-nexus-one-update-test.service`, dwa porty z puli 9460–9499 | `danaco-nexus-one-update-przedsionek.service`, dwa porty z puli 9460–9499 |
| Porty zajęte dziś (do zwolnienia) | 8960/8961 — martwy import Caddy `danaco-nexus-one` (`platforma.E01`: `respond 404`); 8991 — Sync linii 2 produkcji w Dockerze (krok `one.27` usunięty z planu) | **8970 — aktywna `nexus-one-sync-przedsionek`** (zajęty do kroku `one.04`; po przełączeniu wolny) | — |
| Publikacja zdarzeń | w procesie serwera Sync (`OutboxRelay` nad `event_outbox`, odpytywanie co 1 s), strumień `nexus:events:one` | jw. (instancja szyny przedsionka) | jw. |
| Konsument | grupa `one.events` w procesie serwera Sync (`nexus:events:identity`) | jw. | jw. |
| Konsument usunięcia konta | grupa `one.events` w procesie serwera Sync (strumień `nexus:events:identity`), potwierdzenie `receipts` | jw. | jw. |
| Zadania nocne | `danaco-nexus-one-history-retention.timer` (wpisy indeksu historii starsze niż 90 dni, rozdz. 3.8; warunkowo — S-1) | `danaco-nexus-one-history-retention-test.timer` | — |
| Timer list zagrożeń | `danaco-nexus-one-threats.timer` (dobowo) | `danaco-nexus-one-threats-test.timer` | — |
| Konto systemowe | `nexus-one` (bez grupy `danaco-nexus`) | `nexus-one-test` | `nexus-one-przedsionek` |
| Baza | PostgreSQL 5436, `nexus_one`, rola `nexus_one_app` | PostgreSQL 5434, `nexus_one_test` | PostgreSQL 5434, `nexus_one_przedsionek` |
| Valkey | szyna zdarzeń (`solutions/04-r04.md` rozdz. 5.2), użytkownik ACL `nexus_one` generowany z rejestru (`r04.R03`): `XADD nexus:events:one`, odczyt i grupa `one.events` na `nexus:events:identity` | instancja przedsionka | użytkownik `nexus_one_przedsionek` z prefiksem `repo:one:*` (`architektura-platforma.md` część E 5.4) |
| Konfiguracja i sekrety | zmienne `NEXUS_ISSUER`, `SYNC_POLL_INTERVAL_SECONDS=120`, `CATALOG_PATH`, `CUP_KEY_VERSION`; sekrety przez `LoadCredential` (`platforma.E16`): `NEXUS_DATA_ENCRYPTION_KEYS`, klucz CUP, hasło bazy, klucz kursorów | `*-test` | `*-przedsionek` |
| Adresy publiczne | `https://one.danaco-nexus.pl/nexus-one/sync/`, `…/nexus-one/update/` (`service/update2/json`, `repo/`), `/api/one/v1/*` (host według rozstrzygnięcia 18) | `https://test.danaco-nexus.pl/nexus-one/sync/`, `…/nexus-one/update/` | `one.przedsionek.danaco-nexus.pl` (`platforma.W08`) |
| Sondy | `GET /health/live`, `GET /health/ready?rodzaj=lekka\|ciezka` (rozstrzygnięcie 10, `architektura-platforma.md` część E 6.3; serwer Sync 9280, serwer aktualizacji 9282; `doctor` i strona stanu r15 czytają `rodzaj=lekka`), `/metrics` (9281, 9283) | 9287 i port z puli / 9288 i port z puli | 9285 i port z puli / 9286 i port z puli |
| Zimny start | 1. PostgreSQL i szyna Valkey aktywne; 2. migracje Drizzle (faza `expand` przy wydaniu); 3. start `danaco-nexus-one-sync`; 4. `curl -fsS '127.0.0.1:9280/health/ready?rodzaj=lekka'`; 5. start `danaco-nexus-one-update`, `curl -fsS '127.0.0.1:9282/health/ready?rodzaj=lekka'`; 6. Caddy przeładowany; 7. `nexus-events pending --group one.events` = 0 po ≤ 5 min; 8. `curl -fsS '127.0.0.1:9280/health/ready?rodzaj=ciezka'` (wiek outboksu, opóźnienie grupy) | jw. z portami przedsionka ekosystemu (9287, 9288 i pula) | jw. z portami przedsionka składnika (9285, 9286 i pula) |
| Zależności zewnętrzne | JWKS i `/oauth/*` `nexus-identity` (przez pętlę zwrotną); źródła list zagrożeń (URLhaus, Phishing.Database); Chrome Web Store (rozszerzenia, ADR-0008); Open-Meteo (pogoda na nowej karcie, ADR-0048) | jw. | jw. |
| Budowa przeglądarki | konto `danaco-nexus-build` na serwerze (`platforma.W05`), drzewo Chromium poza gitem (`CHROMIUM_ROOT`), `depot_tools`, kompilacja `-j 24` z `nice -n 19 ionice -c3` (`CLAUDE.md` linii 1), MSVC + Windows SDK w `/danaco-nexus/danaco-programs/kod/msvc`, maszyna testowa `danaco-srodowisko windows` | — | — |
| Rotacja sekretów | klucz CUP: nowa wersja = nowe wydanie przeglądarki (ADR-0045); `NEXUS_DATA_ENCRYPTION_KEYS`: dopisanie nowego klucza na początek listy (FieldCipher czyta wszystkie); klucz OpenPGP: nowy `nexus-one-archive-keyring` w pakiecie przed zmianą podpisu | — | — |
| Cofnięcie | wydanie poprzedniej wersji serwera przez kanał rejestru (`platforma.W12`, `rollback_floor`); przeglądarka: `catalog rollout --rollout 0` dla wadliwej wersji (Omaha nie obniża wersji zainstalowanej) | — | — |

---


## Rejestr decyzji i sprawy do decyzji właściciela

| Nr | Decyzja przyjęta w zadaniu | Uzasadnienie | Odwracalna |
|---|---|---|---|
| D-01 | Linia 1 wiążąca; z linii 2 tylko `dist/` (układ repozytorium, numeracja), `publish-packages.sh`, `publish-windows.sh`, procedura budowy Windows i `UpdaterSetup.exe` | polecenie właściciela; linia 1 ma nowsze ADR (do 0052) | tak |
| D-02 | Repozytorium docelowe `nexus-one` = istniejące repozytorium `nexus-one` (dziś `nexus-one/kod`), przebudowane w miejscu | historia komponentów już scalona (ADR-0052); nowe repozytorium gubiłoby ją | tak |
| D-03 | Zakresy `nexus.one.sync` (protokół Sync) i `nexus.one.policy` (zasady profilu) zastępują `nexus.sync` i `nexus.browser_policy`; pozostałe trasy `nexus.one.read`/`.write`; odbiorca `nexus-one` (rozstrzygnięcie nr 9), `nexus-one-sync` i stare zakresy przyjmowane przejściowo ≥ 180 dni, zamknięcie w `one.27` | `architektura-tozsamosc.md` A.4.5, `architektura-nexus.md` zał. A.3 | tak |
| D-04 | Tryb lokalny asystenta z Ollamą (ADR-0030) wygaszony | zasada „Free bez AI”; tryb działa bez konta, więc nie da się go ograniczyć planem | tak |
| D-05 | Serwer Sync zostaje w TypeScript/NestJS | działa na przedsionku; protokół i testy zgodności gotowe | tak |
| D-06 | Warunkowo (decyzja S-1): historia trafia do indeksu Nexus Search wyłącznie po zgodzie użytkownika (domyślnie wyłączona), osobnym kanałem `/api/one/v1/history-index/*`, z `one.history.changed` i `search-documents` (wariant A `architektura-search.md` D-04, `one.29`); zakładki i lista czytelnicza tylko lokalnie | Sync zostaje E2E (ADR-0014), bo to osobny kanał za zgodą (ADR-0010: „tylko za zgodą”) | tak (S-1) |
| D-07 | Numeracja wersji `MAJOR.MINOR.BUILD.(1000+n)` | z linii 2; wydania poprawek nakładki bez nowego Chromium | tak |
| D-08 | Usunięcie danych konta: konsument `identity.account.deleted` (grupa `one.events`) z potwierdzeniem `receipts`; eksport po `identity.account.export_requested` przez `PUT /api/identity/v1/internal/exports/{id}/parts/one` | rozstrzygnięcia 4 i 5 (koordynator `nexus-identity`, `architektura-tozsamosc.md` A.8); naprawa audytu 06 („404 = sukces”, porzucanie po 40 próbach) | tak |
| D-09 | Nexus Password (BFF i klienci natywni) korzysta z kontraktu REST `/api/one/v1/sync/{keys,credentials,credentials:commit,status}` z odbiorcą `nexus-one`, bez CORS; natywny protokół wyłącznie dla Nexus One; obie ścieżki kończą w `commitEntity` pod tą samą blokadą konta | typy ograniczone trasą, prostszy klient web i mobilny, rozstrzygnięcia 6 i 9; wspólne z `architektura-password.md` 3.1 | tak |
| D-10 | Zdarzenie resetu `one.sync.reset`; dodatkowo `one.sync.keys_changed` (KS7) | nazwa nadawcy w rejestrze `solutions/04-r04.md` rozdz. 5.10 | tak |
| D-11 | Baza `nexus_one` (rejestr `architektura-platforma.md` część E), przedsionki `nexus_one_test`, `nexus_one_przedsionek` | jedna konwencja rejestru składników | tak |
| D-12 | Porty wyłącznie z rejestru składników (n = 8); 8970 zwalniany w `one.04` | usuwa kolizje W5 i klasę błędu z audytu 06 (diagnostyka na porcie Sync) | tak |
| D-13 | Kontrola zdrowia według `architektura-platforma.md` część E 6.3 — `/health/live`, `/health/ready?rodzaj=lekka\|ciezka` na porcie usługi (serwer Sync +0, serwer aktualizacji +2), Caddy nie wystawia `/health/*` | rozstrzygnięcie 10; jeden klient (`doctor`, strona stanu r15, test dymny potoku) | tak |
| D-14 | Powiadomienia w Nexus One przez SSE centrum powiadomień, nie Web Push | Push API wymaga GCM wyłączonego łatką 0013 (ADR-0041) | tak (S-6) |
| D-15 | Kopia profilu zostaje w Free z wartościami `architektura-cloud.md` rozdz. 0.6 — archiwum ≤ 5 MB, ≤ 3 kopie na parę urządzenie–profil, wstrzymanie kopii automatycznej w stanie `exceeded` albo przy wolnym miejscu mniejszym niż archiwum; wartości z katalogu cech przez `profile-policy` | właściciel przestrzeni (`architektura-cloud.md`) ustala wartości; kopia służy odtworzeniu profilu na nowym urządzeniu (jest szyfrowana frazą, więc nie zastępuje frazy — ADR-0040) | tak (S-7) |
| D-16 | Serwer aktualizacji zostaje w `nexus-one/update-server` do kroku `r09.09`; gdy r09 uczyni go usługą wspólną, kod przechodzi do `nexus-platform` z historią (`git filter-repo`), a `nexus-one` zostaje wydawcą katalogu | `update-server` dziś obsługuje wyłącznie przeglądarkę; usługą wspólną może stać się dopiero z decyzją r09 | tak |
| D-17 | Protokół Sync i `/api/one/v1/*` w jednym procesie `sync-server` | wspólna baza, blokada wiersza konta, outbox i strażnik; osobny proces bez zysku | tak |
| D-18 | Koperta i tabela `event_outbox` według rozstrzygnięć 1–2, grupa konsumentów `one.events` | jedna nazwa tabeli we wszystkich repozytoriach dla kontroli `doctor` | tak |
| D-19 | Punkty rozszerzeń w `extensions/premium.json` (format zał. A.8), lejek `one.premium_extension.viewed`/`.activated` przez `POST /api/one/v1/premium-extension-events` | rozstrzygnięcie 16 | tak |
| D-21 | Numeracja kroków `one.01`–`one.28` bez zmian, warunkowy `one.29` na końcu tabeli | odwołania innych dokumentów zachowują ważność | tak |

| Nr | Sprawa do decyzji właściciela | Warianty | Rekomendacja |
|---|---|---|---|
| S-1 | Historia przeglądarki w Nexus Search | (a) wyłącznie lokalnie — bez `one.29` (−4 osd), `architektura-search.md` bez źródła `one`; (b) indeks serwerowy wyłącznie za zgodą, domyślnie wyłączoną (`architektura-search.md` D-04 wariant A) — adresy bez zapytania i tytuły jawne na serwerze tylko u użytkowników ze zgodą, retencja 90 dni | (b) — pełny zakres wyszukiwania r06 przy zachowaniu E2E Sync; pytanie do właściciela: „Czy historia przeglądania Nexus One może trafiać na serwer do Nexus Search za osobną, domyślnie wyłączoną zgodą użytkownika?” |
| S-2 | Passkeys w Nexus Password | (a) etap 1 `architektura-password.md`: wykaz i usuwanie; (b) wariant 2 `architektura-password.md`: łatka Nexus One z lokalnym uwierzytelniaczem (wysoki nakład, osobny plan); (c) własna usługa enklawy | (a) teraz, (b) po ADR `architektura-password.md` |
| S-3 | Kolejność platform | desktop Linux + Windows (110 osd) → Android (25) → macOS (8) | jak w wariancie; macOS i Android po usunięciu blokad B2/B4/B13 |
| S-4 | Licencje Widevine i kodeków | bez zmian / zakup | bez zmian do decyzji biznesowej |
| S-6 | Powiadomienia przy zamkniętej przeglądarce | (a) brak — SSE przy uruchomionej przeglądarce; (b) własna usługa push Nexus zamiast GCM (łatka `gcm_driver`, serwer push — nowy składnik) | (a); (b) dopiero przy wymaganiu produktowym |
| S-7 | Kopia profilu w Free | (a) z limitami `architektura-cloud.md` (D-15); (b) wyłączona w Free | (a) |

## Załącznik 1. Kontrakt wspólny — wiersze dotyczące Nexus One (`solutions/04-r04.md` i kontrakt aplikacji Free)

**Magazyn prawdy (`solutions/04-r04.md` rozdz. 3.1)**

| Aplikacja (repozytorium) | Byty | Magazyn prawdy | Protokół dostępu klientów | Magazyn pomocniczy (PostgreSQL 5436, baza aplikacji) | Fakty z kodu |
|---|---|---|---|---|---|
| Nexus One (`nexus-one`) | zakładki, hasła, passkeys, lista czytelnicza, karty, urządzenia, ustawienia przeglądarki | serwer Chromium Sync: PostgreSQL `nexus_one` (`sync_accounts`, `sync_entities`) | protokół Chromium Sync (`/v1/sync/command`); REST `/api/one/v1/sync/*` dla Nexus Password (rozdz. 3.2) | `device_links`, `account_lifecycle_runs`, `history_index_consent` i `history_index_entries` (warunkowo, S-1), `event_outbox`, `processed_events` | `schema.ts`, `sync.service.ts` |

**Klienci offline i konflikty (`solutions/04-r04.md` rozdz. 4.2)**

| Typ danych | Zapis offline | Wykrycie konfliktu | Rozstrzygnięcie | Ziarnistość scalania |
|---|---|---|---|---|
| zakładki, hasła, karty, ustawienia | tak (Chromium) | `version` encji → `CONFLICT` (`sync.service.ts:360`) | reguły klienta Chromium; kontrakt REST — 409 i scalanie u klienta | encja |

**Rejestr typów zdarzeń (`solutions/04-r04.md` rozdz. 5.10)** — typy nadawcy `nexus-one/sync-server`, ładunki i konsumenci: tabela w rozdz. 3.4 (jedno źródło).

**Zachowanie przy przekroczeniu przestrzeni (`solutions/04-r04.md` rozdz. 6.4)**

| Aplikacja | `warning` | `exceeded` | Kod i komunikat | Skąd aplikacja zna stan |
|---|---|---|---|---|
| Nexus One | — | Sync bez zmian (nieliczony); kopia profilu do Cloud wstrzymana przy `exceeded` albo braku miejsca na archiwum, ręczna po potwierdzeniu | 507 WebDAV → komunikat z odnośnikiem `/home/storage` | `GET /api/billing/v1/entitlements/me/usage` przed wysyłką |

**Usuwanie konta — zakres danych (`solutions/04-r04.md` rozdz. 7.2)**

| Dzisiejszy krok w `usun_dane_konta` | Odbiorca (`deletion_consumers`) | Co usuwa w Nexus 2.0 |
|---|---|---|
| „Sync Nexus One” (`nexus_one_sync.zglos_usuniecie`) | `one` | `sync_entities`, `sync_accounts`, `device_links`, `history_index_entries`, `history_index_consent`; wpis `sync_account_tombstones` (rozdz. 3.7) |

**Wpływ `solutions/04-r04.md` na aplikację (rozdz. 10)**

| Aplikacja | Magazyn prawdy | Publikuje | Konsumuje (grupa `one.events`) | Licznik przestrzeni | Offline | Usuwanie / eksport | Kroki w planie aplikacji |
|---|---|---|---|---|---|---|---|
| One | Chromium Sync (`nexus_one`) | `one.*` (rozdz. 3.4) | `identity.account.deleted`, `identity.device.revoked`, `identity.account.export_requested` | nieliczony (kopia profilu w składowej `cloud`) | Chromium | konsument `identity.account.deleted`; część eksportu `README.txt`, `devices.json`, `sync-summary.json`, `history.json` | `one.05`, `one.06` |

**Wpływ kontraktu aplikacji Free (`solutions/04-r04.md` rozdz. 15)**

| Aplikacja | Backend | Punkty rozszerzeń | Szyna: publikacja / konsumpcja | Licznik przestrzeni | Cykl życia konta | Kontrole jakości | Krok w planie aplikacji |
|---|---|---|---|---|---|---|---|
| One | NestJS (serwer Sync) — TypeScript; WebUI: slot Lit | 8 (`browser`) | tak / tak | nieliczony; kopia profilu w Cloud | konsument `identity.account.deleted` + część eksportu | wszystkie; E2E warstwy 4 dla WebUI przez Playwright na Chromium Nexus One | `one.21` |

## Załącznik 2. Runbook Nexus One — elementy swoiste (r15, `solutions/15-r15.md`)

Sekcje „Cofnięcie wydania” i „Odtworzenie z kopii” mają treść wspólnego wzoru runbooka r15 (kopie wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela).

| Sekcja | Treść |
|---|---|
| Usługi | `danaco-nexus-one-sync.service` (serwer Sync i API `/api/one/v1`, przekaźnik outboksu co 1 s, konsument cyklu życia konta), `danaco-nexus-one-update.service` (serwer aktualizacji Go), `danaco-nexus-one-threats.timer` (listy zagrożeń dobowo); konto `nexus-one` poza grupą `danaco-nexus`; brak jednostki `-account` (konta `nexus-account` wygaszane, rozdz. 1.2) |
| Porty | według tabeli 0.1: `+0` 9280 (przedsionki 9285, 9287) — serwer Sync i API `/api/one/v1/*`, `/health/*`; `+1` 9281 (9286, 9288) — port wewnętrzny Sync: `/api/one/v1/internal/*`, `/metrics`; `+2` 9282 — serwer aktualizacji (Omaha `service/update2/json`, `repo/`), `/health/*`; `+3` 9283 — port wewnętrzny serwera aktualizacji; serwer aktualizacji przedsionków — pula 9460–9499; nasłuch wyłącznie `127.0.0.1`; Caddy kieruje ruch tylko na porty `+0` i `+2` |
| Magazyny | PostgreSQL `nexus_one` (rola `nexus_one_app`): `sync_accounts`, `sync_entities` (prawda; dane wrażliwe wyłącznie szyfrogramy), outbox, `device_links`; katalog wydań (`CATALOG_PATH`) i magazyn pakietów pod `/repo/` |
| Zimny start | PostgreSQL i Valkey szyny → migracje Drizzle (faza `expand`, krok wydania) → `danaco-nexus-one-sync` (`9280/health/ready`) → `danaco-nexus-one-update` → Caddy → `nexus-events pending --group one.events` = 0 po ≤ 5 min |
| Rotacja sekretów | `NEXUS_DATA_ENCRYPTION_KEYS` — dopisanie nowego klucza na początek listy (`FieldCipher` czyta wszystkie), stary usuwany po przeszyfrowaniu; klucz CUP — tylko z nowym wydaniem przeglądarki (ADR-0045); klucz OpenPGP repozytorium — nowy `nexus-one-archive-keyring` w pakiecie przed zmianą podpisu; sekret `X-Nexus-One-Sekret` wygasa z trasą `/wewnetrzne/*` w `one.27` — do tego czasu wyłącznie rotacja awaryjna (`platforma.E01`) |
| Swoiste awarie | klienci nie dostają aktualizacji (walidacja katalogu, podpis CUP); błąd tokenu Sync po rotacji kluczy OIDC (klucz `next` w JWKS 24 h przed podpisem — `tozsamosc.05`); zapomniana fraza → `POST /api/one/v1/sync/reset` ze świeżym MFA i `Nexus-Confirm: reset-sync` (zgłoszenie kategorii `bezpieczeństwo`) |
| Cofnięcie | serwery — wspólny wzór runbooka r15; przeglądarka u klientów nie cofa się — `update-server catalog rollout --rollout 0` dla wadliwej wersji i wydanie `n+1` (Omaha nie obniża wersji) |

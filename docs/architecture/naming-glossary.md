<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/naming-glossary.md -->
<!-- Responsibility:   Documents naming-glossary.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Słownik nazw w kodzie (rozstrzygnięcie wiążące 26)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

Data: 2026-10-05. Podstawa: `architektura-nexus.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”, rozstrzygnięcia „Układ projektu i katalogów”, „Adres środowiska testerów”, „Zasoby systemowe Nexus 2.0” i „Nazwy w kodzie i układ wnętrza repozytoriów (05.10.2026, standard katalogów)”, załączniki „Konwencja środowisk” i „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”; standard katalogów właściciela z 03.10.2026. Liczba pozycji: 678.

Zasady stosowania:

- Nazwy w kodzie są angielskie, małymi literami, z myślnikami; w Pythonie, w kolumnach baz i w polach JSON z podkreśleniami; stałe i zmienne środowiska wielkimi literami. To samo pojęcie ma tę samą nazwę wszędzie (`data/`, `logs/`, `config/`, `app/`), zbiory są w liczbie mnogiej. Dokumentacja, interfejs, komunikaty i opisy PR zostają po polsku.
- Kolumna „Nazwa w kodzie” zastępuje polski człon wszędzie, gdzie występuje: w ścieżkach, nazwach jednostek, kont, baz, kluczy i przyrostkach (na przykład `<id>-migracje-przedsionek` — `<id>-migrations-staging`). Nazwy złożone tłumaczy się człon po członie według tej tabeli.
- Pierwszeństwo mają decyzje już podjęte: `contracts/`, `migrations/`, `events/`, `expectations/`, `redirects/`, `help/`, `decisions/`, `tools/`, `repository-template/` (załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”); `staging` zamiast „przedsionek”, `previews` dla podglądów PR, `releases/` i `registries/` zamiast „rejestr”, `environments/<środowisko>/<aplikacja>/{app,config,data}`, `pipeline/{runs,locks,reports}`, `build/{state,logs,worktrees}` (rozstrzygnięcie „Układ projektu i katalogów”); host `beta.danaco-nexus.pl` i `<id>.beta.danaco-nexus.pl` dla środowiska testerów, `<id>.staging.danaco-nexus.pl` dla przedsionków składników (rozstrzygnięcie „Adres środowiska testerów”); `config/observability/`, `tests/visual/screens/`, `<katalog konfiguracji serwera>/caddy/staging-password` (rozstrzygnięcie „Nazwy w kodzie i układ wnętrza repozytoriów (05.10.2026, standard katalogów)”, punkt o nazwach katalogów i plików).
- Identyfikator środowiska testerów w katalogach, jednostkach, kontach i bazach pozostaje `test` (rozstrzygnięcie „Układ projektu i katalogów”: `environments/test`); `beta` jest wyłącznie członem hosta (rozstrzygnięcie „Adres środowiska testerów”).
- Rejestr wydań składników leży w `releases/apps/` (rozstrzygnięcie „Układ projektu i katalogów”); poza tym katalogiem pojęcie „składnik” w kodzie to `component` (`components.json`, `--component`, pole `component`).
- Poza słownikiem zostają: nazwy stanu wyjściowego obecnego systemu Nexus AI (na przykład `backend/nexus/platnosci/uslugi.py`, `/danaco/nexus/nexus-ai/...`, tabele monolitu `platnosci_*`, `poczta_skrzynki*`), które opisują stary kod; ścieżki publicznych adresów stron widoczne dla klienta (na przykład `/zaloguj`, `/cennik`, `/help`) — to tekst dla ludzi, a parametry zapytań i trasy API podlegają słownikowi; nazwy narzędzi wspólnych serwera spoza repozytoriów Nexus 2.0 (program `danaco-quality-check` z plikiem `.quality-check.toml` i jego kluczami, `danaco-powiadom@`, `<katalog konfiguracji Caddy>/witryny/`).
- Polska nazwa z dokumentacji, której brak w tabeli, dostaje angielski termin branżowy, a wykonawca zapisuje parę „polska → angielska” w `<korzeń projektu>/build/workspace/dzienniki/propozycje-nazw.md` (rozstrzygnięcie 26 pkt 2).

Tabela jest posortowana według rodzaju, potem alfabetycznie według polskiej nazwy.

| Polska nazwa w dokumentacji | Nazwa w kodzie | Rodzaj | Przykład użycia (plik dokumentacji) |
|---|---|---|---|
| `nexus_<id>_przedsionek` | `nexus_<id>_staging` | baza PostgreSQL | `nexus_<id>_przedsionek` — `docs/architecture/platform.md` |
| `--cykliczny` | `--periodic` | flaga CLI | `--cykliczny` — `docs/adr/0012-observability.md` |
| `--cytat` | `--quote` | flaga CLI | `nexus-wydania akceptacja website <wersja> --cytat "<decyzja właściciela>"` — `docs/architecture/platform.md` |
| `--do` | `--to` | flaga CLI | `wewnetrzna cofnij --do` — `docs/architecture/platform.md` |
| `--ekosystem` | `--ecosystem` | flaga CLI | `doctor --ekosystem` — `docs/adr/0012-observability.md` |
| `--faza` | `--phase` | flaga CLI | `nexus-wydania migruj <id> --srodowisko produkcja --faza data` — `docs/architecture/platform.md` |
| `--kontrola` | `--check` | flaga CLI | `nexus-doctor --kontrola sekrety` — plan wykonawczy `platform` (poza repozytorium) |
| `--lokalnie` | `--local` | flaga CLI | `--lokalnie` — `docs/architecture/platform.md` |
| `--monolit` | `--monolith` | flaga CLI | `uslugi przelacz … --monolit` — `docs/architecture/platform.md` |
| `--pelna` | `--full` | flaga CLI | `danaco-quality-check --pelna` — `docs/architecture/platform.md` |
| `--pilne` | `--urgent` | flaga CLI | `--pilne` — `docs/architecture/platform.md` |
| `--podglad` | `--preview` | flaga CLI | `--podglad` — `docs/architecture/platform.md` |
| `--profil` | `--profile` | flaga CLI | `nexus-wydania kontrola --profil premium` — plan wykonawczy `agent-nexus` (poza repozytorium) |
| `--raport` | `--report` | flaga CLI | `--raport` — `docs/architecture/agent-nexus.md` |
| `--rejestr` | `--registry` | flaga CLI | `nexus-events acl --rejestr` — `docs/architecture/chat.md` |
| `--skladnik` | `--component` | flaga CLI | `doctor --skladnik` — `docs/architecture/platform.md` |
| `--srodowisko` | `--environment` | flaga CLI | `uslugi przelacz --srodowisko przedsionek` — `docs/architecture/platform.md` |
| `--teraz` | `--now` | flaga CLI | `--teraz` — `docs/architecture/platform.md` |
| `--warstwa` | `--layer` | flaga CLI | `nexus-contract check-extensions --warstwa zaleznosci` — `docs/adr/0004-shared-data-and-sync.md` |
| `--wersja` | `--version` | flaga CLI | `nexus-platform uslugi przelacz <id> --srodowisko <srod> --wersja <w>` — `docs/architecture/overview.md` |
| `--wewnetrzny` | `--internal` | flaga CLI | `nexus-platform uslugi port <id> --srodowisko <srod> --wewnetrzny` — `docs/architecture/platform.md` |
| `--wszystkie` | `--all` | flaga CLI | `nexus-wydania przyjmij --wszystkie` — `docs/architecture/platform.md` |
| `--wyjscie` | `--output` | flaga CLI | `nexus-platform caddy renderuj --srodowisko <srod> [--zamek <plik>] [--skladnik <id>] --wyjscie <katalog>` — `docs/architecture/platform.md` |
| `--wykonaj` | `--execute` | flaga CLI | `nexus-wydania sprzataj --wykonaj` — `docs/architecture/overview.md` |
| `--zamek` | `--lock` | flaga CLI | `uslugi przelacz --zamek` — `docs/architecture/platform.md` |
| `(nexus-home-logowanie)` | `(nexus-home-login)` | fragment Caddy | `(nexus-home-logowanie)` — `docs/architecture/platform.md` |
| `nexus-naglowki` | `nexus-headers` | fragment Caddy | `import nexus-naglowki` — `docs/architecture/home.md` |
| `koszt_przebiegu` | `run_cost` | funkcja | `koszt_przebiegu` — `docs/architecture/agents.md` |
| `maskuj_adres` | `mask_address` | funkcja | `maskuj_adres` — `docs/adr/0012-observability.md` |
| `_odzyskaj_zawieszone()` | `_recover_stalled()` | funkcja | `_odzyskaj_zawieszone()` — `docs/adr/0007-notifications.md` |
| `plik_dobowy()` | `daily_file()` | funkcja | `plik_dobowy()` — `docs/adr/0012-observability.md` |
| `podpisz_ladunek` | `sign_payload` | funkcja | `podpisz_ladunek` — plan wykonawczy `billing` (poza repozytorium) |
| `_polacz_smtp` | `_connect_smtp` | funkcja | `_polacz_smtp` — `docs/adr/0007-notifications.md` |
| `_przerwa()` | `_backoff()` | funkcja | `_przerwa()` — `docs/adr/0007-notifications.md` |
| `slad_bez_adresow()` | `trace_without_addresses()` | funkcja | `slad_bez_adresow()` — `docs/adr/0012-observability.md` |
| `sprawdz_przed_zleceniem` | `check_before_order` | funkcja | `kredyty.sprawdz_przed_zleceniem` — `docs/architecture/agents.md` |
| `sprawdz_zmienne()` | `check_variables()` | funkcja | `sprawdz_zmienne()` — `docs/adr/0007-notifications.md` |
| `usun_dane_konta` | `delete_account_data` | funkcja | `usun_dane_konta` — `docs/architecture/home.md` |
| `wymagaj_tokenu` | `require_token` | funkcja | `wymagaj_tokenu` — `docs/architecture/identity.md` |
| `aktualizacja/<id>` | `lock-update/<id>` | gałąź i znacznik git | `aktualizacja/<id>` — `docs/adr/0011-repository-and-release-pipeline.md` |
| `WYDANIE-*` | `release-*` | gałąź i znacznik git | `WYDANIE-*` — `docs/architecture/website.md` |
| `wydanie-<wersja>` | `release-<version>` | gałąź i znacznik git | `wydanie-<wersja>` — `docs/architecture/platform.md` |
| `danaco-nexus-gniazda-ci` | `danaco-nexus-sockets-ci` | grupa systemowa | `danaco-nexus-gniazda-ci` — `docs/architecture/platform.md` |
| `danaco-nexus-gniazda-produkcja` | `danaco-nexus-sockets-production` | grupa systemowa | `danaco-nexus-gniazda-produkcja` — `docs/architecture/platform.md` |
| `danaco-nexus-gniazda-przedsionki` | `danaco-nexus-sockets-staging` | grupa systemowa | `danaco-nexus-gniazda-przedsionki` — `docs/architecture/platform.md` |
| `nexus-przyjecia` | `nexus-intake` | grupa systemowa | `nexus-przyjecia` — `docs/architecture/platform.md` |
| `nexus-rejestr-odczyt` | `nexus-releases-read` | grupa systemowa | `nexus-rejestr-odczyt` — `docs/architecture/platform.md` |
| `goscie.danaco-nexus.local` | `guests.danaco-nexus.local` | host | `goscie.danaco-nexus.local` — `docs/architecture/billing.md` |
| `<id>.przedsionek.danaco-nexus.pl` | `<id>.staging.danaco-nexus.pl` | host | `<id>.przedsionek.danaco-nexus.pl` — `docs/architecture/platform.md` |
| `<id>.test.danaco-nexus.pl` | `<id>.beta.danaco-nexus.pl` | host | `<id>.test.danaco-nexus.pl` — `docs/architecture/platform.md` |
| `pr-<n>.<id>.przedsionek` | `pr-<n>.<id>.staging.danaco-nexus.pl` | host | `pr-<n>.<id>.przedsionek…` — `docs/architecture/platform.md` |
| `test.danaco-nexus.pl` | `beta.danaco-nexus.pl` | host | `test.danaco-nexus.pl` — plan wykonawczy `overview` (poza repozytorium) |
| `ekosystem-poprzednie` | `ecosystem-previous` | identyfikator kanału | `ekosystem-poprzednie` — plan wykonawczy `platform` (poza repozytorium) |
| `produkcja-poprzednie` | `production-previous` | identyfikator kanału | `produkcja-poprzednie/1…5` — plan wykonawczy `mail` (poza repozytorium) |
| `publiczna-poprzednie` | `public-previous` | identyfikator kanału | `publiczna-poprzednie` — plan wykonawczy `calendar` (poza repozytorium) |
| `wewnetrzna` | `internal` | identyfikator kanału | `wewnetrzna` — `docs/architecture/platform.md` |
| `wewnetrzna-poprzednie` | `internal-previous` | identyfikator kanału | `wewnetrzna-poprzednie/N` — `docs/architecture/platform.md` |
| `platforma` | `platform` | identyfikator składnika | `platforma` — `docs/architecture/platform.md` |
| `platnosci` | `billing` | identyfikator składnika | `platnosci` — `docs/architecture/overview.md` |
| `tozsamosc` | `identity` | identyfikator składnika | `tozsamosc` — `docs/adr/0013-security-and-gdpr.md` |
| `witryna` | `website` | identyfikator składnika | `witryna` — `docs/adr/0013-security-and-gdpr.md` |
| `produkcja` | `production` | identyfikator środowiska | `produkcja` — `docs/architecture/platform.md` |
| `przedsionek` | `staging` | identyfikator środowiska | `przedsionek` — `docs/architecture/platform.md` |
| `przedsionki` | `staging` | identyfikator środowiska | `<gniazdo lokalne>/{produkcja,przedsionki,ci}/` — `docs/architecture/platform.md` |
| `test` | `test` (host: beta) | identyfikator środowiska | `test` — `docs/architecture/platform.md` |
| `danaco-nexus-<id>-migracje.service` | `danaco-nexus-<id>-migrations.service` | jednostka systemd | `<id>-migracje` — `docs/architecture/overview.md` |
| `danaco-nexus-<id>-przedsionek.target` | `danaco-nexus-<id>-staging.target` | jednostka systemd | `danaco-nexus-<id>-przedsionek.target` — `docs/architecture/platform.md` |
| `danaco-nexus-<id>-retencja` | `danaco-nexus-<id>-retention` | jednostka systemd | `danaco-nexus-<id>-retencja` — `docs/adr/0013-security-and-gdpr.md` |
| `danaco-nexus-<id>[-<rola>]-przedsionek.service` | `danaco-nexus-<id>[-<role>]-staging.service` | jednostka systemd | `danaco-nexus-<id>[-<rola>]-przedsionek.service` — `docs/architecture/overview.md` |
| `danaco-nexus-qdrant-przedsionki` | `danaco-nexus-qdrant-staging` | jednostka systemd | `danaco-nexus-qdrant-przedsionki` — `docs/architecture/platform.md` |
| `danaco-nexus-agents-kontrola` | `danaco-nexus-agents-check` | jednostka systemd | `danaco-nexus-agents-kontrola` — plan wykonawczy `agents` (poza repozytorium) |
| `danaco-nexus-billing-raport-marzy` | `danaco-nexus-billing-margin-report` | jednostka systemd | `billing-raport-marzy` — plan wykonawczy `billing` (poza repozytorium) |
| `danaco-nexus-mail-stalwart-logi` | `danaco-nexus-mail-stalwart-logs` | jednostka systemd | `mail-stalwart-logi/.timer` — `docs/architecture/platform.md` |
| `danaco-nexus-obs-raport` | `danaco-nexus-obs-report` | jednostka systemd | `obs-raport` — `docs/adr/0012-observability.md` |
| `danaco-nexus-platform-doctor-ostrzezenia` | `danaco-nexus-platform-doctor-warnings` | jednostka systemd | `platform-doctor-ostrzezenia` — `docs/architecture/platform.md` |
| `danaco-nexus-platform-przedsionek-sprzatanie` | `danaco-nexus-platform-staging-cleanup` | jednostka systemd | `platform-przedsionek-sprzatanie` — `docs/architecture/platform.md` |
| `danaco-nexus-platform-skany` | `danaco-nexus-platform-scans` | jednostka systemd | `danaco-nexus-platform-skany` — `docs/adr/0013-security-and-gdpr.md` |
| `danaco-nexus-postgres-ci-sprzatanie` | `danaco-nexus-postgres-ci-cleanup` | jednostka systemd | `postgres-ci-sprzatanie` — `docs/architecture/platform.md` |
| `danaco-nexus-postgres-przedsionki` | `danaco-nexus-postgres-staging` | jednostka systemd | `danaco-nexus-postgres-przedsionki` — `docs/architecture/platform.md` |
| `danaco-nexus-potok-cofnij@` | `danaco-nexus-pipeline-rollback@` | jednostka systemd | `systemctl start potok-cofnij@<id>` — `docs/architecture/platform.md` |
| `danaco-nexus-produkcja.target` | `danaco-nexus-production.target` | jednostka systemd | `danaco-nexus-produkcja.target` — `docs/architecture/platform.md` |
| `danaco-nexus-rejestr-przyjecie` | `danaco-nexus-releases-intake` | jednostka systemd | `rejestr-przyjecie` — `docs/architecture/platform.md` |
| `danaco-nexus-rejestr-sprzataj` | `danaco-nexus-releases-prune` | jednostka systemd | `rejestr-sprzataj` — `docs/architecture/platform.md` |
| `danaco-nexus-runnery.slice` | `danaco-nexus-runners.slice` | jednostka systemd | `danaco-nexus-runnery.slice` — `docs/architecture/platform.md` |
| `danaco-nexus-valkey-events-przedsionki` | `danaco-nexus-valkey-events-staging` | jednostka systemd | `danaco-nexus-valkey-events-przedsionki` — `docs/adr/0004-shared-data-and-sync.md` |
| `danaco-nexus-valkey-przedsionki` | `danaco-nexus-valkey-staging` | jednostka systemd | `danaco-nexus-valkey-przedsionki` — `docs/architecture/platform.md` |
| `danaco-nexus-website-seo-agregaty` | `danaco-nexus-website-seo-aggregates` | jednostka systemd | `danaco-nexus-website-seo-agregaty` — `docs/architecture/website.md` |
| `danaco-nexus-website-seo-zgloszenie` | `danaco-nexus-website-seo-submit` | jednostka systemd | `website-seo-zgloszenie` — `docs/architecture/website.md` |
| `nexus:preferencje` | `nexus:preferences` | kanał Valkey | `nexus:preferencje` — `docs/architecture/home.md` |
| `nexus:preferencje-zmiana` | `nexus:preferences-changed` | kanał Valkey | `nexus:preferencje-zmiana` — `docs/architecture/home.md` |
| `blokady/` | `locks/` | katalog na serwerze | `/danaco/nexus/potok/robocze/blokady/przedsionek/<id>.blokada` — `docs/architecture/platform.md` |
| `potok/robocze/blokady/` | `pipeline/locks/` | katalog na serwerze | `/danaco/nexus/potok/robocze/blokady/przedsionek/<id>.blokada` — `docs/architecture/platform.md` |
| `runnery/` | `runners/` | katalog na serwerze | `/danaco/nexus/runnery/wydania-sekrety/` — `docs/architecture/platform.md` |
| `wydania-sekrety/` | `release-secrets/` | katalog na serwerze | `/danaco/nexus/runnery/wydania-sekrety/` — `docs/architecture/platform.md` |
| `budowa/` | `build/` | katalog nexus-platform | `budowa/` — `docs/architecture/platform.md` |
| `dane-testowe/` | `packages/test-data/` | katalog nexus-platform | `dane-testowe/` — `docs/architecture/platform.md` |
| `doctor/` | `apps/doctor/` | katalog nexus-platform | `doctor/ — pakiet nexus_platform.doctor` — `docs/architecture/platform.md` |
| `nexus_wydania/kontrola/` | `nexus_releases/gate/` | katalog nexus-platform | `nexus_wydania/kontrola/` — `docs/architecture/platform.md` |
| `obserwowalnosc/` | `config/observability/` | katalog nexus-platform | `obserwowalnosc/` — `docs/architecture/platform.md` |
| `obserwowalnosc/powiadom/` | `config/observability/notify/` | katalog nexus-platform | `nexus-platform/obserwowalnosc/powiadom/` — `docs/adr/0012-observability.md` |
| `operator/` | `apps/operator/` | katalog nexus-platform | `operator/api/` — `docs/architecture/platform.md` |
| `pakiety/` | `packages/` | katalog nexus-platform | `rejestr/pakiety/wydane.jsonl` — `docs/architecture/platform.md` |
| `panel/` | `apps/operator-panel/` | katalog nexus-platform | `nexus-platform: uslugi/, serwer/, potok/, panel/, szablon-repozytorium/, pakiety/, obserwowalnosc/` — `docs/architecture/overview.md` |
| `potok/` | `apps/pipeline/` | katalog nexus-platform | `potok/` — `docs/architecture/platform.md` |
| `serwer/` | `apps/server/` | katalog nexus-platform | `serwer/sekrety.py` — `docs/architecture/billing.md` |
| `serwer/caddy/` | `apps/server/caddy/` | katalog nexus-platform | `serwer/caddy/` — `docs/architecture/platform.md` |
| `serwer/dokumenty/` | `apps/server/docs/` | katalog nexus-platform | `serwer/dokumenty/` — `docs/architecture/platform.md` |
| `serwer/potok/` | `apps/server/pipeline/` | katalog nexus-platform | `serwer/potok/` — `docs/architecture/platform.md` |
| `szablon-repozytorium/` | `packages/repository-template/` | katalog nexus-platform | `szablon-repozytorium/` — `docs/architecture/overview.md` |
| `uslugi/` | `apps/services/` | katalog nexus-platform | `nexus-platform/uslugi/skladniki.json` — `docs/architecture/platform.md` |
| `uslugi/szablony/` | `apps/services/templates/` | katalog nexus-platform | `uslugi/szablony/` — `docs/architecture/platform.md` |
| `wydania/` | `releases/` | katalog nexus-platform | `wydania/zbuduj.sh` — `docs/architecture/website.md` |
| `akceptacje/` | `approvals/` | katalog rejestru wydań | `rejestr/skladniki/website/akceptacje/<wersja>.json` — `docs/architecture/platform.md` |
| `dziennik/` | `log/` | katalog rejestru wydań | `rejestr/dziennik/zdarzenia.jsonl` — `docs/architecture/platform.md` |
| `ekosystem/` | `ecosystem/` | katalog rejestru wydań | `rejestr/ekosystem/kanaly/produkcja` — `docs/architecture/platform.md` |
| `gotowe/` | `ready/` | katalog rejestru wydań | `przyjecia/gotowe/` — `docs/architecture/platform.md` |
| `kanaly/` | `channels/` | katalog rejestru wydań | `rejestr/ekosystem/kanaly/produkcja` — `docs/architecture/platform.md` |
| `klucze/` | `keys/` | katalog rejestru wydań | `rejestr/klucze/` — `docs/architecture/platform.md` |
| `pakiety/python/` | `registries/python/` | katalog rejestru wydań | `/danaco/nexus/rejestr/pakiety/python/simple/` — `docs/architecture/overview.md` |
| `pliki/` | `files/` | katalog rejestru wydań | `pliki/` — `docs/architecture/platform.md` |
| `poprzednie` | `previous` | katalog rejestru wydań | `poprzednie` — `docs/architecture/website.md` |
| `przyjecia/` | `incoming/` | katalog rejestru wydań | `przyjecia/gotowe/` — `docs/architecture/platform.md` |
| `rejestr/` | `releases/` | katalog rejestru wydań | `rejestr/ekosystem/kanaly/produkcja` — `docs/architecture/platform.md` |
| `rejestr/npm/` | `registries/npm/` | katalog rejestru wydań | `/danaco/nexus/rejestr/npm/` — `docs/architecture/platform.md` |
| `rejestr/pakiety/` | `registries/` | katalog rejestru wydań | `rejestr/pakiety/wydane.jsonl` — `docs/architecture/platform.md` |
| `rejestr/skladniki/` | `releases/apps/` | katalog rejestru wydań | `rejestr/skladniki/website/akceptacje/<wersja>.json` — `docs/architecture/platform.md` |
| `robocze/` | `work/` | katalog rejestru wydań | `robocze/` — plan wykonawczy `platform` (poza repozytorium) |
| `skladniki/` | `apps/` (w releases/) | katalog rejestru wydań | `rejestr/skladniki/website/akceptacje/<wersja>.json` — `docs/architecture/platform.md` |
| `wersje/` | `versions/` | katalog rejestru wydań | `rejestr/ekosystem/wersje/<we>.tmp/` — `docs/architecture/platform.md` |
| `biezaca` | `app` | katalog środowiska | `biezaca` — `docs/architecture/platform.md` |
| `dane/` | `data/` | katalog środowiska | `biezaca, konfiguracja/, sekrety/, dane/, uzytkownicy/, logi/` — `docs/architecture/overview.md` |
| `dzienniki/` | `logs/` | katalog środowiska | `dzienniki/` — `docs/architecture/overview.md` |
| `konfiguracja/` | `config/` | katalog środowiska | `konfiguracja/` — `docs/architecture/overview.md` |
| `logi/` | `logs/` | katalog środowiska | `logi/` — `docs/architecture/overview.md` |
| `oidc-klucze/` | `oidc-keys/` | katalog środowiska | `oidc-klucze/` — `docs/architecture/platform.md` |
| `sekrety/` | `secrets/` | katalog środowiska | `sekrety/` — `docs/architecture/mail.md` |
| `srodowiska/` | `environments/` | katalog środowiska | `aplikacja/srodowiska/<srod>/<id>/biezaca` — `docs/adr/0011-repository-and-release-pipeline.md` |
| `strona-produkcja` | `site-production` | katalog środowiska | `strona-produkcja/` — `docs/architecture/website.md` |
| `strona-przedsionek` | `site-staging` | katalog środowiska | `strona-przedsionek/` — `docs/architecture/website.md` |
| `wspolne/` | `shared/` | katalog środowiska | `wspolne/<produkcja\\|przedsionki>/valkey/users.acl` — `docs/architecture/platform.md` |
| `zewnetrzni/` | `external-providers/` | katalog środowiska | `<srod>/identity/sekrety/zewnetrzni/*` — plan wykonawczy `identity` (poza repozytorium) |
| `awatary/` | `avatars/` | katalog w repozytorium | `<środowisko>/home/dane/awatary/` — `docs/architecture/home.md` |
| `dane/` (src/dane) | `data/` | katalog w repozytorium | `src/dane/cennik.json` — `docs/architecture/website.md` |
| `decyzje/` | `decisions/` | katalog w repozytorium | `nexus-platform/docs/decyzje/` — plan wykonawczy `overview` (poza repozytorium) |
| `dokumenty/` | `documents/` | katalog w repozytorium | `serwer/dokumenty/` — `docs/architecture/platform.md` |
| `e2e/` (E2E przekrojowe) | `tests/e2e/` (`repozytorium/testy-e2e`) | katalog w repozytorium | `e2e/` — `docs/architecture/overview.md` |
| `eksport/` | `export/` | katalog w repozytorium | `eksport/<export_id>/home.json` — `docs/architecture/home.md` |
| `izolacja/` | `isolation/` | katalog w repozytorium | `izolacja` — `docs/adr/0013-security-and-gdpr.md` |
| `kody-odpowiedzi/` | `response-codes/` | katalog w repozytorium | `kody-odpowiedzi` — plan wykonawczy `memory` (poza repozytorium) |
| `kontrakty/` | `contracts/` | katalog w repozytorium | `nexus-platform/kontrakty` — plan wykonawczy `overview` (poza repozytorium) |
| `migracje/` | `migrations/` | katalog w repozytorium | `nexus-platform/migracje` — `docs/architecture/platform.md` |
| `narzedzia/` | `tools/` | katalog w repozytorium | `narzedzia/zasoby.sh` — `docs/architecture/design.md` |
| `narzedzia/kontrola/` | `tools/checks/` | katalog w repozytorium | `narzedzia/kontrola/` — `docs/architecture/website.md` |
| `observability/` | `config/observability/` | katalog w repozytorium | `observability` — `docs/adr/0012-observability.md` |
| `oczekiwania/` | `expectations/` | katalog w repozytorium | `nexus-wydania ekosystem oczekiwania` — `docs/architecture/platform.md` |
| `pliki/pobieranie/` | `files/downloads/` | katalog w repozytorium | `pliki/pobieranie/` — `docs/architecture/platform.md` |
| `pomoc/` | `help/` | katalog w repozytorium | `nexus-<id>/docs/pomoc/NN-adres.md` — `docs/adr/0015-support-and-operations.md` |
| `prywatnosc/` | `privacy/` | katalog w repozytorium | `prywatnosc` — plan wykonawczy `audio` (poza repozytorium) |
| `przekierowania/` | `redirects/` | katalog w repozytorium | `contracts/przekierowania/konto.json` — plan wykonawczy `home` (poza repozytorium) |
| `runbooki/` | `runbooks/` | katalog w repozytorium | `nexus-platform/docs/runbooki/` — `docs/adr/0015-support-and-operations.md` |
| `screens/` | `tests/visual/screens/` | katalog w repozytorium | `apps/home-login/src/screens/` — `docs/architecture/home.md` |
| `testy-kontraktowe/` | `tests/contract/` | katalog w repozytorium | `testy-kontraktowe/prywatnosc` — plan wykonawczy `agents` (poza repozytorium) |
| `testy/` | `tests/` | katalog w repozytorium | `testy/test_rejestr.py` — `docs/architecture/overview.md` |
| `tworczy/` | `creative/` | katalog w repozytorium | `tworczy/zadania.py` — `docs/architecture/studio.md` |
| `udostepnianie/` | `sharing/` | katalog w repozytorium | `udostepnianie/<id>/` — `docs/architecture/home.md` |
| `ustawienia/` | `settings/` | katalog w repozytorium | `ustawienia/index.tsx` — `docs/architecture/home.md` |
| `wejscia/` | `inputs/` | katalog w repozytorium | `wejscia/cennik.json` — `docs/architecture/website.md` |
| `wstrzykniecia/` | `injection/` | katalog w repozytorium | `nexus-platform/testy-kontraktowe/wstrzykniecia/` — plan wykonawczy `agent-nexus` (poza repozytorium) |
| `zasady/` (docs/zasady) | `guidelines/` | katalog w repozytorium | `nexus-design/apps/docs/zasady/*.mdx` — `docs/architecture/design.md` |
| `zdarzenia/` | `events/` | katalog w repozytorium | `nexus-platform/contracts/zdarzenia/registry.json` — `docs/adr/0004-shared-data-and-sync.md` |
| `zgodnosc/` | `compliance/` | katalog w repozytorium | `nexus-home/docs/zgodnosc/dpia/klony-glosu.md` — `docs/architecture/audio.md` |
| `identity:cofniete:<sid>` | `identity:revoked:<sid>` | klucz Valkey | `identity:cofniete:<sid>` — `docs/adr/0001-single-sign-on-and-identity.md` |
| `identity:uprawnienia:<sub>` | `identity:entitlements:<sub>` | klucz Valkey | `identity:uprawnienia:<sub>` — `docs/architecture/identity.md` |
| `memory:cofnieta-zgoda:<grant_id>` | `memory:revoked-consent:<grant_id>` | klucz Valkey | `memory:cofnieta-zgoda:<grant_id>` — `docs/adr/0005-agent-memory-across-apps.md` |
| `przedsionek:<id>:*` | `staging:<id>:*` | klucz Valkey | `przedsionek:<id>:*` — `docs/architecture/overview.md` |
| `blad-wewnetrzny` | `internal-error` | kod błędu RFC 9457 | `blad-wewnetrzny` — `docs/architecture/overview.md` |
| `brak-kredytow` | `insufficient-credits` | kod błędu RFC 9457 | `brak-kredytow` — `docs/architecture/billing.md` |
| `brak-uprawnien` | `forbidden` | kod błędu RFC 9457 | `brak-uprawnien` — `docs/architecture/workspace.md` |
| `klucz-idempotencji-uzyty` | `idempotency-key-reused` | kod błędu RFC 9457 | `klucz-idempotencji-uzyty` — `docs/architecture/billing.md` |
| `konflikt` | `conflict` | kod błędu RFC 9457 | `konflikt` — `docs/architecture/billing.md` |
| `konto-nieaktywne` | `account-inactive` | kod błędu RFC 9457 | `konto-nieaktywne` — `docs/architecture/billing.md` |
| `limit-planu` | `plan-limit-exceeded` | kod błędu RFC 9457 | `limit-planu` — `docs/architecture/cloud.md` |
| `nie-znaleziono` | `not-found` | kod błędu RFC 9457 | `nie-znaleziono` — `docs/architecture/cloud.md` |
| `nieprawidlowe-zadanie` | `bad-request` | kod błędu RFC 9457 | `nieprawidlowe-zadanie` — `docs/architecture/overview.md` |
| `/problemy/<typ>` | `/problems/<type>` | kod błędu RFC 9457 | `/problemy/<typ>` — `docs/architecture/website.md` |
| `typ-nieobslugiwany` | `unsupported-media-type` | kod błędu RFC 9457 | `typ-nieobslugiwany` — `docs/architecture/overview.md` |
| `usluga-niedostepna` | `service-unavailable` | kod błędu RFC 9457 | `usluga-niedostepna` — `docs/architecture/cloud.md` |
| `walidacja` | `validation-failed` | kod błędu RFC 9457 | `walidacja` — `docs/architecture/memory.md` |
| `warunek-niespelniony` | `precondition-failed` | kod błędu RFC 9457 | `warunek-niespelniony` — `docs/architecture/cloud.md` |
| `wersja-wycofana` | `api-version-retired` | kod błędu RFC 9457 | `410 wersja-wycofana` — `docs/architecture/overview.md` |
| `wymagana-zgoda` | `consent-required` | kod błędu RFC 9457 | `wymagana-zgoda` — `docs/architecture/memory.md` |
| `wymagane-logowanie` | `authentication-required` | kod błędu RFC 9457 | `wymagane-logowanie` — `docs/architecture/home.md` |
| `wymagany-premium` | `premium-required` | kod błędu RFC 9457 | `wymagany-premium` — `docs/architecture/billing.md` |
| `za-duze` | `payload-too-large` | kod błędu RFC 9457 | `za-duze` — `docs/architecture/cloud.md` |
| `zbyt-wiele-zadan` | `too-many-requests` | kod błędu RFC 9457 | `zbyt-wiele-zadan` — `docs/architecture/billing.md` |
| `zlosliwe-oprogramowanie` | `malware-detected` | kod błędu RFC 9457 | `zlosliwe-oprogramowanie` — `docs/architecture/overview.md` |
| `przedsionek_memory_*` | `staging_memory_*` | kolekcja Qdrant | `przedsionek_memory_*` — `docs/architecture/overview.md` |
| `kontrola` | `check` | kolumna | `doctor_results: srodowisko, skladnik, kontrola, ok, ostrzezenie, szczegoly` — `docs/architecture/platform.md` |
| `od` (doctor_state) | `since` | kolumna | `doctor_state: srodowisko, skladnik, kontrola, ok, od` — `docs/architecture/platform.md` |
| `ostrzezenie` | `warning` | kolumna | `{skladnik, wersja, kontrole: [{nazwa, ok, ostrzezenie, szczegoly}]}` — `docs/architecture/chat.md` |
| `powod` | `justification` | kolumna | `powod` — `docs/architecture/platform.md` |
| `skladnik` | `component` | kolumna | `doctor_results: srodowisko, skladnik, kontrola, ok, ostrzezenie, szczegoly` — `docs/architecture/platform.md` |
| `srodowisko` | `environment` | kolumna | `srodowisko` — `docs/architecture/platform.md` |
| `szczegoly` | `details` | kolumna | `szczegoly` — `docs/architecture/overview.md` |
| `DokumentPrawny` | `LegalDocument` | komponent interfejsu | `src/components/DokumentPrawny.astro` — `docs/architecture/website.md` |
| `Gradienty` | `Gradients` | komponent interfejsu | `src/components/{Okruszki,DokumentPrawny,ListaPortalu,PozycjaPortalu,KartaWpisu,LukHero,Gradienty,Ikony}.astro` — `docs/architecture/website.md` |
| `KartaWpisu` | `PostCard` | komponent interfejsu | `src/components/{Okruszki,DokumentPrawny,ListaPortalu,PozycjaPortalu,KartaWpisu,LukHero,Gradienty,Ikony}.astro` — `docs/architecture/website.md` |
| `Okruszki` | `Breadcrumbs` | komponent interfejsu | `src/components/{Okruszki,DokumentPrawny,ListaPortalu,PozycjaPortalu,KartaWpisu,LukHero,Gradienty,Ikony}.astro` — `docs/architecture/website.md` |
| `nexus-<id>-przedsionek` | `nexus-<id>-staging` | konto systemowe | `nexus-<id>-przedsionek` — `docs/architecture/platform.md` |
| `nexus-potok` | `nexus-pipeline` | konto systemowe | `nexus-potok` — `docs/architecture/platform.md` |
| `nexus-wydania` (konto) | `nexus-releases` | konto systemowe | `nexus-wydania` — `docs/architecture/platform.md` |
| `dym-<id>@przedsionek.danaco-nexus.pl` | `smoke-<id>@staging.danaco-nexus.pl` | konto testowe | `dym-<id>@przedsionek.danaco-nexus.pl` — `docs/architecture/platform.md` |
| `nexus-potok-dym` | `nexus-pipeline-smoke` | konto testowe | `nexus-potok-dym` — `docs/adr/0011-repository-and-release-pipeline.md` |
| `lejek` | `funnel` | moduł | `lejek_konta_testowe` — `docs/adr/0014-pricing-and-funnel.md` |
| `nexus_platform.doctor.kontrole` | `nexus_platform.doctor.checks` | moduł | `nexus_platform.doctor.kontrole` — `docs/architecture/platform.md` |
| `nexus_wydania.artefakt` | `nexus_releases.artifact` | moduł | `nexus_wydania/artefakt.py` — `docs/architecture/platform.md` |
| `nexus_wydania.bledy` | `nexus_releases.errors` | moduł | `"podsumowanie":{"ok","ostrzezenia","bledy"}` — `docs/architecture/platform.md` |
| `nexus_wydania.blokada` | `nexus_releases.lock` | moduł | `nexus_wydania.blokada` — plan wykonawczy `platform` (poza repozytorium) |
| `nexus_wydania.dowiazania` | `nexus_releases.symlinks` | moduł | `nexus_wydania.dowiazania` — `docs/architecture/platform.md` |
| `nexus_wydania.dym` | `nexus_releases.smoke` | moduł | `nexus_wydania.dym` — `docs/architecture/platform.md` |
| `nexus_wydania.kanaly` | `nexus_releases.channels` | moduł | `nexus_wydania/kanaly.py (cofnij)` — `docs/architecture/platform.md` |
| `nexus_wydania.magazyn` | `nexus_releases.storage` | moduł | `npm/ — magazyn Verdaccio (rejestr pakietów)` — `docs/architecture/platform.md` |
| `nexus_wydania.obserwacja` | `nexus_releases.observation` | moduł | `nexus_wydania.dym, obserwacja` — `docs/architecture/platform.md` |
| `nexus_wydania.promocja` | `nexus_releases.promotion` | moduł | `nexus_wydania/promocja.py` — `docs/architecture/platform.md` |
| `nexus_wydania.rejestr` | `nexus_releases.registry` | moduł | `nexus_wydania/rejestr.py` — `docs/architecture/platform.md` |
| `nexus_wydania.sprzataj` | `nexus_releases.prune` | moduł | `nexus_wydania (sprzataj, wersje)` — `docs/architecture/platform.md` |
| `nexus_wydania.wersja` | `nexus_releases.version` | moduł | `nexus_wydania.wersja` — `docs/architecture/platform.md` |
| `nexus_wydania.wersje` | `nexus_releases.versions` | moduł | `pakiet nexus_wydania: dowiazania, kanaly, wersja, blokada, wersje, sprzataj` — plan wykonawczy `platform` (poza repozytorium) |
| `martwe-zdarzenia` | `dead-letter-events` | nazwa kolejki | `martwe-zdarzenia` — `docs/architecture/chat.md` |
| `05-witryna-spojnosc` | `05-website-consistency` | nazwa kontroli | `05-witryna-spojnosc/PLAN.md` — `docs/architecture/website.md` |
| `ceny-zgodne` | `prices-consistent` | nazwa kontroli | `ceny-zgodne` — `docs/architecture/website.md` |
| `kontrola-obserwowalnosci` | `observability-gate` | nazwa kontroli | `kontrola-obserwowalnosci` — `docs/adr/0012-observability.md` |
| `rejestr-zgodny` | `registry-consistent` | nazwa kontroli | `rejestr-zgodny` — `docs/architecture/website.md` |
| `website-cennik-zgodny` | `website-pricing-consistent` | nazwa kontroli | `website-cennik-zgodny` — `docs/architecture/platform.md` |
| `nexus_wydania` | `nexus_releases` | pakiet Python | `nexus_wydania` — `docs/architecture/platform.md` |
| `{kolejka}` | `{queue}` | parametr trasy | `…/queues/{kolejka}/items` — `docs/architecture/home.md` |
| `{skladnik}` | `{component}` | parametr trasy | `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` — `docs/architecture/overview.md` |
| `interakcja` | `interaction` | parametr zapytania | `/zaloguj?interakcja=<id>` — `docs/architecture/home.md` |
| `po` | `after` | parametr zapytania | `/api/billing/v1/internal/queues/{kolejka}/items?stan=&po=` — `docs/architecture/billing.md` |
| `rodzaj` | `kind` | parametr zapytania | `/health/ready?rodzaj=lekka` — `docs/architecture/platform.md` |
| `stan` | `state` | parametr zapytania | `/api/billing/v1/internal/queues/{kolejka}/items?stan=&po=` — `docs/architecture/billing.md` |
| `00-nexus-wspolne.caddy` | `00-nexus-shared.caddy` | plik | `00-nexus-wspolne.caddy` — `docs/architecture/platform.md` |
| `adresy.<srodowisko>.json` | `urls.<environment>.json` | plik | `adresy.<srodowisko>.json` — `docs/architecture/website.md` |
| `adresy.js` | `urls.js` | plik | `adresy.js` — `docs/architecture/website.md` |
| `agenci.py` | `agents.py` | plik | `api/modules/agenci.py` — `docs/architecture/agents.md` |
| `agent-i-pamiec.md` | `agent-and-memory.md` | plik | `nexus-home/docs/zgodnosc/dpia/{agent-i-pamiec,klony-glosu,sterowanie-przegladarka}.md` — `docs/adr/0013-security-and-gdpr.md` |
| `agregaty_dziennika.py` | `log_aggregates.py` | plik | `agregaty_dziennika.py` — `docs/architecture/platform.md` |
| `alarm_przydzialu.py` | `quota_alarm.py` | plik | `alarm_przydzialu.py` — `docs/architecture/billing.md` |
| `antywirus.sh` | `antivirus.sh` | plik | `checks/antywirus.sh` — `docs/architecture/cloud.md` |
| `aplikacja-api.service.szablon` | `app-api.service.template` | plik | `uslugi/szablony/aplikacja-api.service.szablon` — `docs/architecture/platform.md` |
| `aplikacja-migracje.service.szablon` | `app-migrations.service.template` | plik | `aplikacja-migracje.service.szablon` — `docs/architecture/platform.md` |
| `aplikacja-worker.service.szablon` | `app-worker.service.template` | plik | `aplikacja-worker.service.szablon` — `docs/architecture/platform.md` |
| `artefakt.py` | `artifact.py` | plik | `nexus_wydania/artefakt.py` — `docs/architecture/platform.md` |
| `ATRYBUCJA.md` | `attribution.md` | plik | `ATRYBUCJA.md` — `docs/architecture/audio.md` |
| `badania.spec.ts` | `research.spec.ts` | plik | `badania.spec.ts` — plan wykonawczy `ai` (poza repozytorium) |
| `billing-cennik.json` | `billing-pricing.json` | plik | `contracts/oczekiwania/billing-cennik.json` — `docs/architecture/website.md` |
| `.blokada` | `.lock` | plik | `/danaco/nexus/potok/robocze/blokady/przedsionek/<id>.blokada` — `docs/architecture/platform.md` |
| `buduj.sh` | `build.sh` | plik | `clients/extension/buduj.sh` — `docs/adr/0009-mobile-and-desktop-clients.md` |
| `cennik.js` | `pricing.js` | plik | `src/lib/cennik.js` — `docs/architecture/website.md` |
| `cennik.json` | `pricing.json` | plik | `cennik.json` — `docs/architecture/billing.md` |
| `cennik.schema.json` | `pricing.schema.json` | plik | `cennik.schema.json` — `docs/architecture/website.md` |
| `ceny.mjs` | `prices.mjs` | plik | `narzedzia/kontrola/ceny.mjs` — `docs/architecture/website.md` |
| `chmura-sso-sekret` | `cloud-sso-secret` | plik | `<katalog konfiguracji serwera>/caddy/chmura-sso-sekret*` — `docs/architecture/cloud.md` |
| `czat.spec.ts` | `chat.spec.ts` | plik | `czat.spec.ts` — plan wykonawczy `ai` (poza repozytorium) |
| `dokumenty.jsonl` | `documents.jsonl` | plik | `dokumenty.jsonl` — `docs/architecture/memory.md` |
| `dopiski.py` | `follow_ups.py` | plik | `dopiski.py` — `docs/architecture/memory.md` |
| `dowiazania.py` | `symlinks.py` | plik | `nexus-platform/potok/nexus_wydania/dowiazania.py` — `docs/architecture/platform.md` |
| `drzewo.ts` | `tree.ts` | plik | `drzewo.ts` — `docs/architecture/workspace.md` |
| `dym-izolacji.py` | `isolation-smoke.py` | plik | `dym-izolacji.py` — `docs/architecture/platform.md` |
| `dym-konto-free.env` | `smoke-account-free.env` | plik | `<srod>/home/sekrety/dym-konto-free.env` — `docs/architecture/platform.md` |
| `dym-konto-premium.env` | `smoke-account-premium.env` | plik | `dym-konto-premium.env` — `docs/architecture/platform.md` |
| `dym-konto.env` | `smoke-account.env` | plik | `dym-konto.env` — `docs/architecture/platform.md` |
| `dym.py` | `smoke.py` | plik | `nexus_wydania/dym.py` — `docs/architecture/platform.md` |
| `dziennik-decyzji.md` | `decision-log.md` | plik | `dziennik-decyzji.md` — `docs/adr/0014-pricing-and-funnel.md` |
| `dziennik-dostepu.csv` | `access-log.csv` | plik | `dziennik-dostepu.csv` — `docs/architecture/memory.md` |
| `dzwiek.py` | `sound.py` | plik | `dzwiek.py` — `docs/architecture/audio.md` |
| `e2e-raport.json` | `e2e-report.json` | plik | `e2e-raport.json` — `docs/architecture/platform.md` |
| `edycja.spec.ts` | `editing.spec.ts` | plik | `e2e/edycja.spec.ts` — plan wykonawczy `studio` (poza repozytorium) |
| `ekosystem.yml` | `ecosystem.yml` | plik | `ekosystem.yml` — `docs/architecture/platform.md` |
| `ekrany.yml` | `screens.yml` | plik | `ekrany.yml` — plan wykonawczy `platform` (poza repozytorium) |
| `eksport-tresci.sh` | `export-content.sh` | plik | `narzedzia/eksport-tresci.sh` — `docs/architecture/website.md` |
| `eksport.spec.ts` | `export.spec.ts` | plik | `eksport.spec.ts` — `docs/architecture/audio.md` |
| `fakty.py` | `facts.py` | plik | `fakty.py` — `docs/architecture/billing.md` |
| `formaty_poczty.py` | `mail_formats.py` | plik | `formaty_poczty.py` — `docs/adr/0007-notifications.md` |
| `formularz.mjs` | `form.mjs` | plik | `formularz.mjs` — `docs/architecture/website.md` |
| `free-bez-ai.json` | `free-without-ai.json` | plik | `free-bez-ai.json` — `docs/architecture/platform.md` |
| `free-bez-ai.spec.ts` | `free-without-ai.spec.ts` | plik | `free-bez-ai.spec.ts` — `docs/architecture/ai.md` |
| `funkcje-rozszerzone.md` | `extended-features.md` | plik | `nexus-one-1/docs/architecture/funkcje-rozszerzone.md` — `docs/architecture/agents.md` |
| `generowanie.spec.ts` | `generation.spec.ts` | plik | `e2e/generowanie.spec.ts` — plan wykonawczy `studio` (poza repozytorium) |
| `generuj.py` | `generate.py` | plik | `nexus-platform/obserwowalnosc/generuj.py` — `docs/adr/0012-observability.md` |
| `github-odczyt.token` | `github-read.token` | plik | `/danaco/nexus/potok/sekrety/github-odczyt.token` — `docs/architecture/platform.md` |
| `github-zapis.token` | `github-write.token` | plik | `/danaco/nexus/potok/sekrety/github-zapis.token` — `docs/architecture/platform.md` |
| `glos.spec.ts` | `voice.spec.ts` | plik | `glos.spec.ts` — plan wykonawczy `ai` (poza repozytorium) |
| `grupy.py` | `groups.py` | plik | `platnosci/grupy.py` — `docs/architecture/workspace.md` |
| `gsc_konto_uslugi.py` | `gsc_service_account.py` | plik | `gsc_konto_uslugi.py` — `docs/architecture/website.md` |
| `historia.json` | `history.json` | plik | `historia.json` — `docs/adr/0015-support-and-operations.md` |
| `home-rejestracja.json` | `home-registration.json` | plik | `home-rejestracja.json` — plan wykonawczy `website` (poza repozytorium) |
| `ikony.mjs` | `icons.mjs` | plik | `narzedzia/ikony.mjs` — `docs/architecture/website.md` |
| `INCYDENTY.md` | `incidents.md` | plik | `docs/eksploatacja/INCYDENTY.md` — `docs/adr/0015-support-and-operations.md` |
| `instaluj.py` | `install.py` | plik | `serwer/instaluj.py` — `docs/architecture/platform.md` |
| `instancje.json` | `instances.json` | plik | `instancje.json` — `docs/architecture/builder.md` |
| `integracja-nexus.md` | `nexus-integration.md` | plik | `integracja-nexus.md` — `docs/architecture/agent-nexus.md` |
| `integralnosc_wydania.py` | `release_integrity.py` | plik | `integralnosc_wydania.py` — `docs/architecture/platform.md` |
| `inwentarz-po.json` | `inventory-after.json` | plik | `inwentarz-po.json` — `docs/architecture/website.md` |
| `inwentarz-przed.json` | `inventory-before.json` | plik | `kontrola/<znacznik>/porownanie/inwentarz-przed.json` — `docs/architecture/website.md` |
| `IZOLACJA-KONT.md` | `account-isolation.md` | plik | `docs/zgodnosc/IZOLACJA-KONT.md` — `docs/adr/0013-security-and-gdpr.md` |
| `izolacja-wyjatki.yaml` | `isolation-exceptions.yaml` | plik | `izolacja-wyjatki.yaml` — `docs/adr/0013-security-and-gdpr.md` |
| `kalendarz.py` | `calendar.py` | plik | `api/modules/kalendarz.py` — `docs/architecture/ai.md` |
| `kanaly.js` | `channels.js` | plik | `kanaly.js` — `docs/architecture/website.md` |
| `kanaly.py` | `channels.py` | plik | `nexus_wydania/kanaly.py` — `docs/architecture/platform.md` |
| `klawiatura.mjs` | `keyboard.mjs` | plik | `narzedzia/kontrola/klawiatura.mjs` — `docs/architecture/website.md` |
| `klienci.py` | `clients.py` | plik | `oidc/klienci.py` — `docs/architecture/billing.md` |
| `klony-glosu.md` | `voice-cloning.md` | plik | `nexus-home/docs/zgodnosc/dpia/klony-glosu.md` — `docs/architecture/audio.md` |
| `klucz-uslugi.pem` | `service-key.pem` | plik | `klucz-uslugi.pem` — `docs/adr/0015-support-and-operations.md` |
| `klucze.py` | `keys.py` | plik | `oidc/klucze.py` — `docs/adr/0001-single-sign-on-and-identity.md` |
| `kolejka_poczty.py` | `mail_queue.py` | plik | `portal/kolejka_poczty.py` — `docs/adr/0007-notifications.md` |
| `konfiguracja.py` | `config.py` | plik | `platnosci/konfiguracja.py` — `docs/architecture/billing.md` |
| `konta-potoku.json` | `pipeline-accounts.json` | plik | `konta-potoku.json` — `docs/architecture/platform.md` |
| `konta.py` | `accounts.py` | plik | `usuwanie_konta.py` — `docs/architecture/billing.md` |
| `kontakt.js` | `contact.js` | plik | `src/skrypty/kontakt.js` — `docs/architecture/website.md` |
| `konto.json` | `account.json` | plik | `contracts/przekierowania/konto.json` — plan wykonawczy `home` (poza repozytorium) |
| `kontrast.mjs` | `contrast.mjs` | plik | `kontrast.mjs` — `docs/architecture/website.md` |
| `kontrola.yml` | `gate.yml` | plik | `kontrola.yml` — `docs/architecture/platform.md` |
| `korespondencja.py` | `correspondence.py` | plik | `korespondencja.py` — `docs/adr/0007-notifications.md` |
| `kredyty.py` | `credits.py` | plik | `kredyty.py` — `docs/adr/0003-billing-and-payments.md` |
| `.licencja.txt` | `.license.txt` | plik | `.licencja.txt` — plan wykonawczy `studio` (poza repozytorium) |
| `liczba_testow.py` | `test_count.py` | plik | `nexus_wydania/kontrola/liczba_testow.py` — `docs/architecture/platform.md` |
| `main-z-pr.yml` | `main-without-pr.yml` | plik | `main-z-pr.yml` (dawny przepływ szablonu, usuwany przez `repository check --fix`) — `docs/architecture/platform.md` |
| `mapa-pokrycia.csv` | `coverage-map.csv` | plik | `mapa-pokrycia.csv` — `docs/architecture/platform.md` |
| `mapa-witryny.json` | `sitemap.json` | plik | `mapa-witryny.json` — `docs/architecture/website.md` |
| `marza.py` | `margin.py` | plik | `lejek/marza.py` — `docs/architecture/billing.md` |
| `materialy.py` | `materials.py` | plik | `portal/materialy.py` — `docs/adr/0015-support-and-operations.md` |
| `metryki.txt` | `metrics.txt` | plik | `observability/metryki.txt` — plan wykonawczy `agent-nexus` (poza repozytorium) |
| `model_krotki.py` | `quick_model.py` | plik | `model_krotki.py` — `docs/architecture/agent-nexus.md` |
| `modele.schema.json` | `models.schema.json` | plik | `schemas/modele.schema.json` — `docs/architecture/agent-nexus.md` |
| `modele.yaml` | `models.yaml` | plik | `modele.yaml` — `docs/architecture/agent-nexus.md` |
| `montaz.py` | `editing.py` | plik | `montaz.py` — `docs/architecture/video.md` |
| `Montaz.tsx` | `Editor.tsx` | plik | `Montaz.tsx` — `docs/architecture/video.md` |
| `motyw.js` | `theme.js` | plik | `/motyw.js` — `docs/architecture/website.md` |
| `Naglowek.test.tsx` | `Header.test.tsx` | plik | `ustawienia/__tests__/Naglowek.test.tsx` — `docs/architecture/home.md` |
| `nagraj.mjs` | `record.mjs` | plik | `nagraj.mjs` — `docs/architecture/video.md` |
| `narzedzia-agenta.json` | `agent-tools.json` | plik | `narzedzia-agenta.json` — `docs/architecture/website.md` |
| `Nawigacja.astro` | `navigation.astro` | plik | `src/components/Nawigacja.astro` — `docs/architecture/website.md` |
| `nexus-migracja.caddy` | `nexus-migration.caddy` | plik | `nexus-migracja.caddy` — `docs/architecture/platform.md` |
| `NN-adres.md` | `NN-<slug>.md` | plik | `docs/pomoc/NN-adres.md` — `docs/adr/0015-support-and-operations.md` |
| `obrazy.py` | `images.py` | plik | `tools/obrazy.py` — `docs/architecture/studio.md` |
| `obserwacja.json` | `observation.json` | plik | `obserwacja.json` — `docs/architecture/platform.md` |
| `obserwacja.toml` | `observation.toml` | plik | `obserwacja.toml` — `docs/architecture/platform.md` |
| `ODDZIELENIE-PRZEDSIONKA.md` | `staging-separation.md` | plik | `ODDZIELENIE-PRZEDSIONKA.md` — plan wykonawczy `platform` (poza repozytorium) |
| `ODDZIELENIE-SRODOWISK.md` | `environment-separation.md` | plik | `ODDZIELENIE-SRODOWISK.md` — `docs/architecture/platform.md` |
| `oddzielenie_etapow.py` | `stage_separation.py` | plik | `oddzielenie_etapow.py` — `docs/architecture/platform.md` |
| `odnosniki.mjs` | `links.mjs` | plik | `narzedzia/kontrola/odnosniki.mjs` — `docs/architecture/website.md` |
| `oidc-klient.pem` | `oidc-client.pem` | plik | `<srod>/<id>/sekrety/oidc-klient.pem` — `docs/architecture/identity.md` |
| `one-sync-sekret` | `one-sync-secret` | plik | `<srod>/identity/sekrety/one-sync-sekret` — `docs/architecture/platform.md` |
| `operacje.jsonl` | `operations.jsonl` | plik | `operacje.jsonl` — `docs/architecture/platform.md` |
| `osadzanie.py` | `embedding.py` | plik | `api/modules/osadzanie.py` — `docs/architecture/ai.md` |
| `PANEL-OPERATORA.md` | `operator-panel.md` | plik | `serwer/dokumenty/PANEL-OPERATORA.md` — plan wykonawczy `platform` (poza repozytorium) |
| `piaskownica.py` | `sandbox.py` | plik | `test_git_piaskownica.py` — plan wykonawczy `workspace` (poza repozytorium) |
| `plany.py` | `plans.py` | plik | `plany.py` — `docs/adr/0014-pricing-and-funnel.md` |
| `pobieranie.json` | `downloads.json` | plik | `wejscia/pobieranie.json` — `docs/architecture/website.md` |
| `pobierz-moduly.mjs` | `fetch-modules.mjs` | plik | `scripts/pobierz-moduly.mjs` — `docs/adr/0009-mobile-and-desktop-clients.md` |
| `pobierz-nexus-design.sh` | `fetch-nexus-design.sh` | plik | `nexus-one/tools/pobierz-nexus-design.sh` — plan wykonawczy `design` (poza repozytorium) |
| `pobierz-tresci.sh` | `fetch-content.sh` | plik | `narzedzia/pobierz-tresci.sh` — `docs/architecture/website.md` |
| `pobierz-wejscia.sh` | `fetch-inputs.sh` | plik | `pobierz-wejscia.sh --zastepczy` — `docs/architecture/website.md` |
| `pochodzenie.py` | `provenance.py` | plik | `pochodzenie.py` — `docs/architecture/agent-nexus.md` |
| `poczta.py` | `mail.py` | plik | `api/modules/poczta.py` — `docs/architecture/ai.md` |
| `podpis.py` | `signature.py` | plik | `podpis.py` — `docs/adr/0003-billing-and-payments.md` |
| `podpisz.sh` | `sign.sh` | plik | `podpisz.sh` — `docs/adr/0009-mobile-and-desktop-clients.md` |
| `podsumowanie.json` | `summary.json` | plik | `podsumowanie.json` — `docs/architecture/website.md` |
| `podswietlanie.ts` | `highlighting.ts` | plik | `podswietlanie.ts` — `docs/architecture/workspace.md` |
| `polaczenie.ts` | `connection.ts` | plik | `polaczenie.ts` — `docs/architecture/workspace.md` |
| `porty.yaml` | `ports.yaml` | plik | `porty.yaml` — plan wykonawczy `builder` (poza repozytorium) |
| `proxy_sieci.py` | `network_proxy.py` | plik | `proxy_sieci.py` — `docs/architecture/agent-nexus.md` |
| `Potwierdzenie.tsx` | `Confirmation.tsx` | plik | `Potwierdzenie.tsx` — `docs/architecture/workspace.md` |
| `powiadom@.service.szablon` | `notify@.service.template` | plik | `powiadom@.service.szablon` — `docs/architecture/platform.md` |
| `POWIADOMIENIA.md` | `notifications.md` | plik | `POWIADOMIENIA.md` — `docs/architecture/platform.md` |
| `powiadomienia.py` | `notifications.py` | plik | `powiadomienia.py` — `docs/adr/0003-billing-and-payments.md` |
| `preferencje.json` | `preferences.json` | plik | `preferencje.json` — `docs/architecture/memory.md` |
| `premium-informacja.spec.ts` | `premium-info.spec.ts` | plik | `premium-informacja.spec.ts` — `docs/adr/0013-security-and-gdpr.md` |
| `problemy.json` | `problems.json` | plik | `problemy.json` — `docs/architecture/overview.md` |
| `produkcja.blokada` | `production.lock` | plik | `…/blokady/produkcja.blokada` — `docs/architecture/platform.md` |
| `produkty.js` | `products.js` | plik | `produkty.js` — `docs/architecture/website.md` |
| `produkty.json` | `products.json` | plik | `produkty.json` — `docs/architecture/website.md` |
| `produkty.schema.json` | `products.schema.json` | plik | `produkty.schema.json` — `docs/architecture/website.md` |
| `programy.lock.json` | `programs.lock.json` | plik | `programy.lock.json` — `docs/architecture/platform.md` |
| `programy.py` | `programs.py` | plik | `tools/programy.py` — `docs/architecture/builder.md` |
| `projekty.json` | `projects.json` | plik | `projekty.json` — `docs/architecture/memory.md` |
| `promocja.py` | `promotion.py` | plik | `nexus_wydania/promocja.py` — `docs/architecture/platform.md` |
| `protokol.ts` | `protocol.ts` | plik | `protokol.ts` — `docs/architecture/workspace.md` |
| `przedsionek-haslo` | `staging-password` | plik | `<katalog konfiguracji serwera>/caddy/przedsionek-haslo` — `docs/architecture/overview.md` |
| `przedsionek-izolacja.sh` | `staging-isolation.sh` | plik | `checks/przedsionek-izolacja.sh` — `docs/architecture/cloud.md` |
| `przedsionek-zaloz.sh` | `staging-create.sh` | plik | `przedsionek-zaloz.sh` — `docs/architecture/platform.md` |
| `przedsionek.sh` | `staging.sh` | plik | `przedsionek.sh` — `docs/architecture/cloud.md` |
| `przegladarka.py` | `browser.py` | plik | `tworczy/przegladarka.py` — `docs/architecture/agents.md` |
| `przegladarka_na_zywo.py` | `live_browser.py` | plik | `api/modules/przegladarka_na_zywo.py` — `docs/architecture/agents.md` |
| `przelew.mjs` | `overflow.mjs` | plik | `przelew.mjs` — `docs/architecture/website.md` |
| `przenies-tresc-prawna.mjs` | `migrate-legal-content.mjs` | plik | `narzedzia/przenies-tresc-prawna.mjs` — `docs/architecture/website.md` |
| `pseudonimizacja-klucz` | `pseudonymization-key` | plik | `pseudonimizacja-klucz` — `docs/adr/0013-security-and-gdpr.md` |
| `publikacja.py` | `publishing.py` | plik | `publikacja.py` — `docs/architecture/builder.md` |
| `raport-kontroli.json` | `gate-report.json` | plik | `raport-kontroli.json` — `docs/architecture/platform.md` |
| `rejestr-aplikacji.json` | `app-registry.json` | plik | `wejscia/rejestr-aplikacji.json` — `docs/architecture/website.md` |
| `rejestr-aplikacji.przyklad.json` | `app-registry.example.json` | plik | `nexus-platform/contracts/rejestr-aplikacji.przyklad.json` — `docs/architecture/platform.md` |
| `rejestr-aplikacji.schema.json` | `app-registry.schema.json` | plik | `nexus-platform/contracts/rejestr-aplikacji.schema.json` — `docs/architecture/overview.md` |
| `rejestr-czynnosci.yaml` | `processing-activities.yaml` | plik | `rejestr-czynnosci.yaml` — `docs/architecture/video.md` |
| `rejestr-repozytoriow.toml` | `repositories.toml` | plik | `rejestr-repozytoriow.toml` — `docs/architecture/platform.md` |
| `rejestr.key` | `release-signing.key` | plik | `/danaco/nexus/potok/sekrety/rejestr.key` — `docs/architecture/platform.md` |
| `rejestr.pub` | `release-signing.pub` | plik | `cosign verify-blob --key rejestr/klucze/rejestr.pub` — `docs/architecture/platform.md` |
| `rejestr.py` | `registry.py` | plik | `sprawdz-rejestr.py` — `docs/adr/0013-security-and-gdpr.md` |
| `renderuj.py` | `render.py` | plik | `renderuj.py --sprawdz` — plan wykonawczy `platform` (poza repozytorium) |
| `renderuj.sh` | `render.sh` | plik | `renderuj.sh` — `docs/architecture/one.md` |
| `rendery.json` | `renders.json` | plik | `rendery.json` — `docs/architecture/studio.md` |
| `repozytorium.py` | `repository.py` | plik | `portal/repozytorium.py` — `docs/adr/0015-support-and-operations.md` |
| `rola_bazy.py` | `db_role.py` | plik | `kontrole/rola_bazy.py` — `docs/architecture/platform.md` |
| `roszczenia.py` | `claims.py` | plik | `oidc/roszczenia.py` — `docs/architecture/billing.md` |
| `ROTACJA-SEKRETOW.md` | `secret-rotation.md` | plik | `ROTACJA-SEKRETOW.md` — `docs/architecture/platform.md` |
| `rozszerzenia.schema.json` | `extensions.schema.json` | plik | `rozszerzenia.schema.json` — `docs/architecture/platform.md` |
| `runbook-zwroty.md` | `runbook-refunds.md` | plik | `docs/runbook-zwroty.md` — `docs/adr/0003-billing-and-payments.md` |
| `runbook.szablon.md` | `runbook.template.md` | plik | `docs/runbook.szablon.md` — `docs/adr/0015-support-and-operations.md` |
| `Samouczek.tsx` | `Tutorial.tsx` | plik | `Samouczek.tsx` — `docs/architecture/workspace.md` |
| `schemat.json` | `schema.json` | plik | `schemat.json` — `docs/adr/0013-security-and-gdpr.md` |
| `sekrety.json` | `secrets.json` | plik | `nexus-billing/deploy/sekrety.json` — `docs/architecture/billing.md` |
| `sekrety.py` | `secrets.py` | plik | `serwer/sekrety.py` — `docs/architecture/billing.md` |
| `skladniki.json` | `components.json` | plik | `nexus-platform/uslugi/skladniki.json` — `docs/architecture/platform.md` |
| `skladniki.toml` | `components.toml` | plik | `observability/skladniki.toml` — `docs/architecture/workspace.md` |
| `skrzynki.py` | `mailboxes.py` | plik | `skrzynki.py` — `docs/architecture/ai.md` |
| `sprawdz-asvs.py` | `check-asvs.py` | plik | `sprawdz-asvs.py` — plan wykonawczy `password` (poza repozytorium) |
| `sprawdz-free-bez-ai.mjs` | `check-free-without-ai.mjs` | plik | `scripts/sprawdz-free-bez-ai.mjs` — `docs/adr/0009-mobile-and-desktop-clients.md` |
| `sprawdz-licencje-modeli.py` | `check-model-licenses.py` | plik | `sprawdz-licencje-modeli.py` — plan wykonawczy `studio` (poza repozytorium) |
| `sprawdz-rejestr.py` | `check-registry.py` | plik | `sprawdz-rejestr.py` — `docs/adr/0013-security-and-gdpr.md` |
| `sprzedawca.json` | `seller.json` | plik | `sprzedawca.json` — `docs/architecture/website.md` |
| `srodowisko.target.szablon` | `environment.target.template` | plik | `srodowisko.target.szablon` — `docs/architecture/platform.md` |
| `stan.json` | `status.json` | plik | `stan.json` — `docs/adr/0015-support-and-operations.md` |
| `stany.py` | `states.py` | plik | `stany.py` — `docs/architecture/billing.md` |
| `sterowanie-przegladarka.md` | `browser-control.md` | plik | `nexus-home/docs/zgodnosc/dpia/{agent-i-pamiec,klony-glosu,sterowanie-przegladarka}.md` — `docs/adr/0013-security-and-gdpr.md` |
| `Stopka.astro` | `footer.astro` | plik | `src/components/Stopka.astro` — `docs/architecture/website.md` |
| `stopka.mjs` | `footer.mjs` | plik | `narzedzia/kontrola/stopka.mjs` — `docs/architecture/website.md` |
| `stripe-klucz` | `stripe-key` | plik | `stripe-klucz` — `docs/architecture/platform.md` |
| `strony.py` | `sites.py` | plik | `tools/strony.py` — `docs/architecture/builder.md` |
| `sumy_programow.py` | `program_checksums.py` | plik | `kontrole/sumy_programow.py` — `docs/architecture/platform.md` |
| `szyna-zdarzen.md` | `event-bus.md` | plik | `szyna-zdarzen.md` — `docs/adr/0015-support-and-operations.md` |
| `test_lejek.py` | `test_funnel.py` | plik | `test_lejek.py` — `docs/adr/0003-billing-and-payments.md` |
| `test_platnosci.py` | `test_billing.py` | plik | `test_platnosci.py` — plan wykonawczy `billing` (poza repozytorium) |
| `test_rejestr.py` | `test_registry.py` | plik | `testy/test_rejestr.py` — `docs/architecture/overview.md` |
| `test_usuwanie_konta.py` | `test_account_deletion.py` | plik | `test_usuwanie_konta.py` — `docs/architecture/home.md` |
| `tlumacz.py` | `translator.py` | plik | `tools/tlumacz.py` — `docs/architecture/ai.md` |
| `tlumacz.spec.ts` | `translator.spec.ts` | plik | `tlumacz.spec.ts` — plan wykonawczy `ai` (poza repozytorium) |
| `tlumaczenie.py` | `translation.py` | plik | `tworczy/tlumaczenie.py` — `docs/architecture/agent-nexus.md` |
| `transkrypcja_proces.py` | `transcription_worker.py` | plik | `transkrypcja_proces.py` — `docs/architecture/audio.md` |
| `trasy-zarezerwowane.json` | `reserved-routes.json` | plik | `trasy-zarezerwowane.json` — `docs/architecture/website.md` |
| `trasy.json` | `routes.json` | plik | `trasy.json` — `docs/architecture/identity.md` |
| `trasy.mjs` | `routes.mjs` | plik | `narzedzia/kontrola/trasy.mjs` — `docs/architecture/website.md` |
| `tresc-prawna.json` | `legal-content.json` | plik | `tresc-prawna.json` — `docs/adr/0013-security-and-gdpr.md` |
| `tresc.py` | `content.py` | plik | `portal/tresc.py` — `docs/adr/0015-support-and-operations.md` |
| `tresci.js` | `content.js` | plik | `tresci.js` — `docs/architecture/website.md` |
| `tresci.json` | `content.json` | plik | `tresci.json` — `docs/adr/0015-support-and-operations.md` |
| `uczestnicy.yaml` | `participants.yaml` | plik | `uczestnicy.yaml` — `docs/architecture/builder.md` |
| `Uklad.astro` | `layout.astro` | plik | `Uklad.astro` — plan wykonawczy `website` (poza repozytorium) |
| `uprawnienia.py` | `entitlements.py` | plik | `platnosci/uprawnienia.py` — `docs/architecture/billing.md` |
| `usuniecie-konta.spec.ts` | `account-deletion.spec.ts` | plik | `repozytorium/testy-e2e/usuniecie-konta.spec.ts` — `docs/architecture/agents.md` |
| `usuwanie_konta.py` | `account_deletion.py` | plik | `usuwanie_konta.py` — `docs/architecture/billing.md` |
| `usuwanie_sync.py` | `sync_deletion.py` | plik | `kontrole/usuwanie_sync.py` — `docs/architecture/identity.md` |
| `valkey-haslo` | `valkey-password` | plik | `<srod>/<id>/sekrety/valkey-haslo` — `docs/architecture/platform.md` |
| `vulture_wyjatki.py` | `vulture_allowlist.py` | plik | `vulture <pakiet> vulture_wyjatki.py --min-confidence 80` — `docs/architecture/platform.md` |
| `wersje-narzedzi.toml` | `config/tool-versions.toml` | plik | `wersje-narzedzi.toml` — `docs/adr/0011-repository-and-release-pipeline.md` |
| `wezwania.mjs` | `cta.mjs` | plik | `narzedzia/kontrola/wezwania.mjs` — `docs/architecture/website.md` |
| `wiadomosci.json` | `messages.json` | plik | `wiadomosci.json` — `docs/adr/0007-notifications.md` |
| `widoki.py` | `views.py` | plik | `lejek/widoki.py` — `docs/architecture/billing.md` |
| `wycinanie.py` | `cutout.py` | plik | `api/modules/wycinanie.py` — `docs/architecture/ai.md` |
| `wycofane-nazwy.txt` | `retired-names.txt` | plik | `nexus-platform/contracts/wycofane-nazwy.txt` — `docs/architecture/overview.md` |
| `wydane.jsonl` | `published.jsonl` | plik | `wydane.jsonl` — `docs/architecture/platform.md` |
| `wydanie.sh` | `release.sh` | plik | `wydanie.sh` — `docs/architecture/one.md` |
| `wydanie.yml` | `release.yml` | plik | `wydanie.yml` — `docs/adr/0011-repository-and-release-pipeline.md` |
| `wyjatki.yaml` | `exceptions.yaml` | plik | `izolacja-wyjatki.yaml` — `docs/adr/0013-security-and-gdpr.md` |
| `WYLACZONE.toml` | `disabled.toml` | plik | `repozytorium/testy-e2e/WYLACZONE.toml` — plan wykonawczy `platform` (poza repozytorium) |
| `zagrozenia.md` | `threat-model.md` | plik | `docs/bezpieczenstwo/zagrozenia.md` — `docs/adr/0013-security-and-gdpr.md` |
| `zainstaluj.py` | `install.py` | plik | `uslugi/zainstaluj.py` — `docs/architecture/platform.md` |
| `zaproszenie-i-dostep.spec.ts` | `invitation-and-access.spec.ts` | plik | `e2e/zaproszenie-i-dostep.spec.ts` — plan wykonawczy `workspace` (poza repozytorium) |
| `zasada-oceny.md` | `evaluation-rule.md` | plik | `docs/lejek/zasada-oceny.md` — `docs/adr/0014-pricing-and-funnel.md` |
| `zasady.py` | `policies.py` | plik | `oidc/zasady.py` — `docs/architecture/identity.md` |
| `zasoby.json` | `assets.json` | plik | `zasoby.json` — `docs/architecture/studio.md` |
| `zasoby.py` | `assets.py` | plik | `tools/zasoby.py` — `docs/architecture/builder.md` |
| `zaznaczanie.py` | `selection.py` | plik | `tools/zaznaczanie.py` — `docs/architecture/ai.md` |
| `zaznaczenia.py` | `selections.py` | plik | `zaznaczenia.py` — `docs/architecture/memory.md` |
| `zbuduj.sh` | `build.sh` | plik | `zbuduj.sh` — `docs/architecture/platform.md` |
| `zdarzenia.jsonl` | `events.jsonl` | plik | `rejestr/dziennik/zdarzenia.jsonl` — `docs/architecture/platform.md` |
| `ZESTAWIENIE.md` | `comparison.md` | plik | `ZESTAWIENIE.md` — `docs/architecture/website.md` |
| `zgodnosc_blokady.py` | `lockfile_consistency.py` | plik | `zgodnosc_blokady.py` — `docs/architecture/platform.md` |
| `zgody.json` | `consents.json` | plik | `zgody.json` — `docs/architecture/memory.md` |
| `ZIMNY-START.md` | `cold-start.md` | plik | `ZIMNY-START.md` — `docs/architecture/platform.md` |
| `zimny-start.md` | `cold-start.md` | plik | `zimny-start.md` — `docs/adr/0015-support-and-operations.md` |
| `zrzuty.mjs` | `screenshots.mjs` | plik | `narzedzia/porownanie/zrzuty.mjs` — `docs/architecture/website.md` |
| `zz-nexus-hosty-wspolne.caddy` | `zz-nexus-shared-hosts.caddy` | plik | `zz-nexus-hosty-wspolne.caddy` — `docs/architecture/platform.md` |
| `caddy renderuj` | `caddy render` | podpolecenie nexus-platform | `nexus-platform caddy renderuj` — `docs/architecture/platform.md` |
| `caddy wdroz` | `caddy deploy` | podpolecenie nexus-platform | `nexus-platform caddy wdroz --srodowisko <srod>` — `docs/architecture/platform.md` |
| `podglad haslo` | `preview password` | podpolecenie nexus-platform | `nexus-platform podglad haslo` — `docs/architecture/platform.md` |
| `pomoc-kontrola` | `help-check` | podpolecenie nexus-platform | `nexus-platform pomoc-kontrola docs/pomoc` — `docs/adr/0015-support-and-operations.md` |
| `runbook-kontrola` | `runbook-check` | podpolecenie nexus-platform | `nexus-platform runbook-kontrola` — `docs/adr/0015-support-and-operations.md` |
| `serwer sekrety rotuj` | `server secrets rotate` | podpolecenie nexus-platform | `nexus-platform serwer sekrety rotuj <id> valkey-haslo --srodowisko <srod>` — `docs/architecture/platform.md` |
| `serwer sekrety sprawdz` | `server secrets check` | podpolecenie nexus-platform | `serwer/sekrety.py: zaloz\\|rotuj\\|sprawdz <id> <nazwa>` — `docs/architecture/platform.md` |
| `serwer sekrety zaloz` | `server secrets create` | podpolecenie nexus-platform | `nexus-platform serwer sekrety zaloz\|rotuj` — `docs/adr/0013-security-and-gdpr.md` |
| `uslugi migruj` | `services migrate` | podpolecenie nexus-platform | `nexus-platform uslugi migruj` — `docs/architecture/platform.md` |
| `uslugi port` | `services port` | podpolecenie nexus-platform | `nexus-platform uslugi port <id> --srodowisko <srod> --wewnetrzny` — `docs/architecture/platform.md` |
| `uslugi przelacz` | `services switch` | podpolecenie nexus-platform | `nexus-platform uslugi przelacz` — `docs/architecture/platform.md` |
| `uslugi renderuj` | `services render` | podpolecenie nexus-platform | `nexus-platform uslugi renderuj` — `docs/adr/0015-support-and-operations.md` |
| `uslugi zainstaluj` | `services install` | podpolecenie nexus-platform | `nexus-platform uslugi zainstaluj` — plan wykonawczy `agents` (poza repozytorium) |
| `akceptacja` | `approve` | podpolecenie nexus-releases | `nexus-wydania akceptacja website` — `docs/architecture/platform.md` |
| `artefakt zbuduj` | `artifact build` | podpolecenie nexus-releases | `nexus-wydania artefakt zbuduj` — `docs/adr/0011-repository-and-release-pipeline.md` |
| `cofnij` | `rollback` | podpolecenie nexus-releases | `nexus-wydania ekosystem cofnij --skladnik website` — `docs/architecture/website.md` |
| `ekosystem aktualizuj` | `ecosystem update` | podpolecenie nexus-releases | `nexus-wydania ekosystem aktualizuj` — plan wykonawczy `studio` (poza repozytorium) |
| `ekosystem cofnij` | `ecosystem rollback` | podpolecenie nexus-releases | `nexus-wydania ekosystem cofnij` — `docs/architecture/platform.md` |
| `ekosystem oczekiwania` | `ecosystem expectations` | podpolecenie nexus-releases | `nexus-wydania ekosystem oczekiwania` — `docs/architecture/platform.md` |
| `ekosystem promuj` | `ecosystem promote` | podpolecenie nexus-releases | `nexus-wydania ekosystem promuj` — `docs/architecture/platform.md` |
| `ekosystem przedsionek` | `ecosystem stage` | podpolecenie nexus-releases | `nexus-wydania ekosystem przedsionek` — plan wykonawczy `chat` (poza repozytorium) |
| `ekosystem rejestr aplikacje` | `ecosystem registry apps` | podpolecenie nexus-releases | `nexus-wydania ekosystem rejestr aplikacje` — `docs/architecture/platform.md` |
| `ekosystem rejestr rozszerzenia` | `ecosystem registry extensions` | podpolecenie nexus-releases | `nexus-wydania ekosystem rejestr rozszerzenia` — `docs/architecture/platform.md` |
| `ekosystem sprawdz` | `ecosystem check` | podpolecenie nexus-releases | `nexus-wydania ekosystem sprawdz` — `docs/architecture/platform.md` |
| `ekosystem test` | `ecosystem test` | podpolecenie nexus-releases | `nexus-wydania ekosystem test` — `docs/architecture/platform.md` |
| `ekosystem zloz` | `ecosystem assemble` | podpolecenie nexus-releases | `nexus-wydania ekosystem zloz` — `docs/architecture/platform.md` |
| `ekrany pokaz` | `screens show` | podpolecenie nexus-releases | `nexus-wydania ekrany pokaz` — plan wykonawczy `platform` (poza repozytorium) |
| `kontrola` (podpolecenie) | `gate` | podpolecenie nexus-releases | `nexus-wydania kontrola --profil premium` — plan wykonawczy `agent-nexus` (poza repozytorium) |
| `kontrola bezpieczenstwo-kontrakty` | `gate security-contracts` | podpolecenie nexus-releases | `nexus-wydania kontrola bezpieczenstwo-kontrakty` — `docs/adr/0013-security-and-gdpr.md` |
| `kontrola free-bez-ai` | `gate free-without-ai` | podpolecenie nexus-releases | `nexus-wydania kontrola free-bez-ai` — `docs/architecture/platform.md` |
| `migruj` | `migrate` | podpolecenie nexus-releases | `nexus-wydania migruj <id> --srodowisko produkcja --faza data` — `docs/architecture/platform.md` |
| `pakiet aktualizuj` | `package update` | podpolecenie nexus-releases | `nexus-wydania pakiet aktualizuj <nazwa> <wersja>` — `docs/architecture/platform.md` |
| `pakiet indeksuj` | `package index` | podpolecenie nexus-releases | `nexus-wydania pakiet indeksuj` — `docs/architecture/platform.md` |
| `pakiet proba` | `package trial` | podpolecenie nexus-releases | `nexus-wydania pakiet proba <id>` — `docs/architecture/platform.md` |
| `pakiet sprawdz-wersje` | `package check-versions` | podpolecenie nexus-releases | `nexus-wydania pakiet sprawdz-wersje` — `docs/architecture/platform.md` |
| `podglad` | `preview` | podpolecenie nexus-releases | `wydania/{uklad,zbuduj,wypchnij,cofnij,wersje,sprzataj,podglad,kontrola}.sh` — `docs/architecture/website.md` |
| `promuj` | `promote` | podpolecenie nexus-releases | `nexus-wydania promuj` — `docs/architecture/platform.md` |
| `przedsionek` (podpolecenie) | `stage` | podpolecenie nexus-releases | `nexus-wydania przedsionek` — `docs/architecture/platform.md` |
| `przyjmij` | `accept` | podpolecenie nexus-releases | `nexus-wydania przyjmij` — `docs/architecture/platform.md` |
| `repozytorium aktualizuj-szablon` | `repository update-template` | podpolecenie nexus-releases | `nexus-wydania repozytorium aktualizuj-szablon` — `docs/architecture/platform.md` |
| `repozytorium rozmiar` | `repository size` | podpolecenie nexus-releases | `nexus-wydania repozytorium rozmiar` — `docs/architecture/overview.md` |
| `repozytorium sprawdz` | `repository check` | podpolecenie nexus-releases | `nexus-wydania repozytorium sprawdz` — `docs/architecture/platform.md` |
| `repozytorium zaloz` | `repository create` | podpolecenie nexus-releases | `nexus-wydania repozytorium zaloz` — plan wykonawczy `cloud` (poza repozytorium) |
| `sprzataj` | `prune` | podpolecenie nexus-releases | `nexus-wydania sprzataj` — `docs/adr/0015-support-and-operations.md` |
| `wersje` (podpolecenie) | `versions` | podpolecenie nexus-releases | `nexus-wydania wersje <id>` — `docs/architecture/overview.md` |
| `wewnetrzna cofnij` | `internal rollback` | podpolecenie nexus-releases | `nexus-wydania wewnetrzna cofnij <id> [N]` — `docs/architecture/platform.md` |
| `adres` (pomoc) | `slug` | pole JSON | `adres` — plan wykonawczy `website` (poza repozytorium) |
| `bez_hasla_przedsionka` | `no_staging_password` | pole JSON | `{sciezka, cel, limit_tresci, websocket, bez_hasla_przedsionka}` — `docs/architecture/platform.md` |
| `bledy` | `errors` | pole JSON | `"podsumowanie":{"ok","ostrzezenia","bledy"}` — `docs/architecture/platform.md` |
| `cel` | `target` | pole JSON | `cel: plik` — plan wykonawczy `website` (poza repozytorium) |
| `czas_ms` | `duration_ms` | pole JSON | `{"skladnik","usluga","wersja","srodowisko","tryb","start","czas_ms","kontrole":[…]}` — `docs/architecture/platform.md` |
| `dane_trwale` | `persistent_data` | pole JSON | `dane_trwale` — `docs/architecture/platform.md` |
| `decyzja_wlasciciela` | `owner_decision` | pole JSON | `decyzja_wlasciciela` — `docs/architecture/platform.md` |
| `domyslna` | `default` | pole JSON | `domyslna` — `docs/architecture/website.md` |
| `hosty` | `hosts` | pole JSON | `hosty` — `docs/architecture/platform.md` |
| `id_kodu` | `code_id` | pole JSON | `id_kodu` — `docs/architecture/platform.md` |
| `kategorie_danych` | `data_categories` | pole JSON | `kategorie_danych` — `docs/adr/0013-security-and-gdpr.md` |
| `kategorie_osob` | `data_subject_categories` | pole JSON | `kategorie_osob` — `docs/adr/0013-security-and-gdpr.md` |
| `kolejka` | `queue` | pole JSON | `[{"kolejka": "stripe-webhooks", "oczekujace", "w_toku", "nieudane", "najstarszy_s"}]` — `docs/architecture/billing.md` |
| `kolejki` | `queues` | pole JSON | `"kolejki": [nazwy]` — `docs/architecture/platform.md` |
| `kolejnosc` | `order` | pole JSON | `"kontrole":[{"nazwa","ok","ostrzezenie","rodzaj","kolejnosc","czas_ms","szczegoly","proces"}]` — `docs/architecture/platform.md` |
| `komunikat` | `message` | pole JSON | `{"kod":"wymagana_usluga_nexus","zakup_url","komunikat"}` — `docs/architecture/billing.md` |
| `konta` | `accounts` | pole JSON | `"porty": {...}, "konta": {...}, "postgres": {...}` — `docs/architecture/platform.md` |
| `kontrole` | `checks` | pole JSON | `kontrole/` — `docs/adr/0012-observability.md` |
| `limit_tresci` | `body_limit` | pole JSON | `{sciezka, cel, limit_tresci, websocket, bez_hasla_przedsionka}` — `docs/architecture/platform.md` |
| `limity` | `limits` | pole JSON | `limity` — `docs/adr/0014-pricing-and-funnel.md` |
| `najstarszy_s` | `oldest_s` | pole JSON | `[{"kolejka", "oczekujace", "w_toku", "nieudane", "najstarszy_s"}]` — `docs/architecture/platform.md` |
| `nieudane` | `failed` | pole JSON | `[{"kolejka", "oczekujace", "w_toku", "nieudane", "najstarszy_s"}]` — `docs/architecture/platform.md` |
| `obowiazuje_od` | `effective_from` | pole JSON | `obowiazuje_od` — `docs/adr/0013-security-and-gdpr.md` |
| `oczekujace` | `pending` | pole JSON | `oczekujace` — `docs/architecture/calendar.md` |
| `odrzuc` | `deny` | pole JSON | `odrzuc` — `docs/architecture/platform.md` |
| `osierocone` | `orphaned` | pole JSON | `; osierocone ` — `docs/adr/0003-billing-and-payments.md` |
| `ostrzezenia` | `warnings` | pole JSON | `"podsumowanie":{"ok","ostrzezenia","bledy"}` — `docs/architecture/platform.md` |
| `pierwsza_linia` | `first_line` | pole JSON | `pierwsza_linia` — `docs/adr/0015-support-and-operations.md` |
| `podsumowanie` | `summary` | pole JSON | `"podsumowanie":{"ok","ostrzezenia","bledy"}` — `docs/architecture/platform.md` |
| `pominiete` | `skipped` | pole JSON | `pominiete` — `docs/architecture/billing.md` |
| `pomoc_co_zrobic` | `help_action` | pole JSON | `pomoc_co_zrobic` — `docs/adr/0015-support-and-operations.md` |
| `pomoc_tytul` | `help_title` | pole JSON | `pomoc_tytul` — `docs/adr/0015-support-and-operations.md` |
| `port_dodatkowy` | `extra_port` | pole JSON | `"role": [{"nazwa", "typ", "port_dodatkowy", "limity"}]` — `docs/architecture/platform.md` |
| `porty` | `ports` | pole JSON | `"porty": {...}, "konta": {...}, "postgres": {...}` — `docs/architecture/platform.md` |
| `powiazane` | `related` | pole JSON | `powiazane` — `docs/adr/0015-support-and-operations.md` |
| `poziom` | `level` | pole JSON | `poziom` — `docs/architecture/platform.md` |
| `proces` | `process` | pole JSON | `"kontrole":[{"nazwa","ok","ostrzezenie","rodzaj","kolejnosc","czas_ms","szczegoly","proces"}]` — `docs/architecture/platform.md` |
| `przekazanie_poza_eog` | `transfer_outside_eea` | pole JSON | `przekazanie_poza_eog` — `docs/adr/0013-security-and-gdpr.md` |
| `repozytorium` | `repository` | pole JSON | `nexus-wydania repozytorium sprawdz` — `docs/architecture/platform.md` |
| `role` | `roles` | pole JSON | `role` — `docs/architecture/workspace.md` |
| `sha256_mapy_pokrycia` | `coverage_map_sha256` | pole JSON | `sha256_mapy_pokrycia` — `docs/architecture/platform.md` |
| `sha256_zestawienia` | `comparison_sha256` | pole JSON | `sha256_zestawienia` — `docs/architecture/platform.md` |
| `trasy` | `routes` | pole JSON | `"caddy": {"hosty", "trasy", "odrzuc", "domyslna", "pliki", "trasy_zarezerwowane"}` — `docs/architecture/platform.md` |
| `trasy_zarezerwowane` | `reserved_routes` | pole JSON | `trasy_zarezerwowane` — `docs/architecture/platform.md` |
| `tresc_md` | `body_md` | pole JSON | `tresc_md` — `docs/adr/0015-support-and-operations.md` |
| `typ` | `type` | pole JSON | `"role": [{"nazwa", "typ": "api\|worker\|timer\|oneshot", "port_dodatkowy"}]` — `docs/architecture/platform.md` |
| `usluga` | `service` | pole JSON | `{"skladnik","usluga","wersja","srodowisko","tryb","start","czas_ms",…}` — `docs/architecture/platform.md` |
| `w_toku` | `in_progress` | pole JSON | `w_toku` — plan wykonawczy `overview` (poza repozytorium) |
| `wersja` | `version` | pole JSON | `{"skladnik","usluga","wersja","srodowisko","tryb",…}` — `docs/architecture/platform.md` |
| `zapisal` | `recorded_by` | pole JSON | `zapisal` — `docs/architecture/platform.md` |
| `zrodla_migracji` | `migration_sources` | pole JSON | `zrodla_migracji` — `docs/architecture/platform.md` |
| `component = "tozsamosc"` | `component = "identity"` | pole TOML | `component = "tozsamosc" (nexus-release.toml)` — `docs/architecture/platform.md` |
| `nexus-platform podglad` | `nexus-platform preview` | polecenie CLI | `nexus-platform podglad haslo` — `docs/architecture/platform.md` |
| `nexus-platform serwer` | `nexus-platform server` | polecenie CLI | `nexus-platform serwer/sekrety.py` — `docs/architecture/overview.md` |
| `nexus-platform uslugi` | `nexus-platform services` | polecenie CLI | `nexus-platform uslugi migruj` — `docs/architecture/platform.md` |
| `nexus-wydania` | `nexus-releases` | polecenie CLI | `nexus-wydania` — `docs/architecture/platform.md` |
| `-kontrola` | `-check` | przyrostek nazwy | `nexus-doctor --kontrola sekrety` — plan wykonawczy `platform` (poza repozytorium) |
| `-migracje` | `-migrations` | przyrostek nazwy | `-migracje` — `docs/architecture/calendar.md` |
| `-poprzednie` | `-previous` | przyrostek nazwy | `*-poprzednie/1…5` — `docs/architecture/platform.md` |
| `_przedsionek` | `_staging` | przyrostek nazwy | `nexus_<id>_przedsionek` — `docs/architecture/platform.md` |
| `-przedsionek` (jednostka) | `-staging` | przyrostek nazwy | `-przedsionek` — `docs/architecture/platform.md` |
| `-retencja` | `-retention` | przyrostek nazwy | `danaco-nexus-<id>-retencja` — `docs/adr/0013-security-and-gdpr.md` |
| `.szablon` | `.template` | przyrostek nazwy | `danaco-nexus-chmura-cron.{service,timer}.szablon` — `docs/architecture/cloud.md` |
| `nexus_<id>_przedsionek_app` | `nexus_<id>_staging_app` | rola PostgreSQL | `nexus_<id>_przedsionek_app` — `docs/architecture/overview.md` |
| `nexus_<id>_przedsionek_migrator` | `nexus_<id>_staging_migrator` | rola PostgreSQL | `nexus_<id>_przedsionek_migrator` — `docs/architecture/overview.md` |
| `danaco-nexus-rejestr-usun` | `danaco-nexus-releases-remove` | skrypt w /usr/local/sbin | `danaco-nexus-rejestr-usun` — `docs/architecture/platform.md` |
| `danaco-nexus-rejestr-utrwal` | `danaco-nexus-releases-seal` | skrypt w /usr/local/sbin | `danaco-nexus-rejestr-utrwal` — `docs/architecture/platform.md` |
| `danaco-nexus-runner-zarejestruj` | `danaco-nexus-runner-register` | skrypt w /usr/local/sbin | `danaco-nexus-runner-zarejestruj` — `docs/architecture/platform.md` |
| `ADRES_EMAIL` | `EMAIL_ADDRESS` | stała w kodzie | `ADRES_EMAIL` — `docs/adr/0012-observability.md` |
| `BEZCZYNNOSC` | `IDLE_TIMEOUT` | stała w kodzie | `BEZCZYNNOSC` — `docs/architecture/identity.md` |
| `BEZPIECZNY_GIT` | `SAFE_GIT` | stała w kodzie | `BEZPIECZNY_GIT` — `docs/architecture/workspace.md` |
| `DOZWOLONE_PROGRAMY` | `ALLOWED_PROGRAMS` | stała w kodzie | `DOZWOLONE_PROGRAMY` — `docs/architecture/workspace.md` |
| `ELEMENTY_W_WYNIKU` | `ITEMS_PER_RESULT` | stała w kodzie | `ELEMENTY_W_WYNIKU` — `docs/architecture/agents.md` |
| `ETC_DOZWOLONE` | `ALLOWED_ETC_PATHS` | stała w kodzie | `ETC_DOZWOLONE` — `docs/adr/0013-security-and-gdpr.md` |
| `INLINE_ZABRONIONE` | `INLINE_FORBIDDEN` | stała w kodzie | `INLINE_ZABRONIONE` — `docs/architecture/cloud.md` |
| `KATALOG_KONT` | `ACCOUNTS_DIR` | stała w kodzie | `KATALOG_KONT` — `docs/architecture/cloud.md` |
| `KATALOGI_CIEZKIE` | `HEAVY_DIRS` | stała w kodzie | `KATALOGI_CIEZKIE` — `docs/architecture/agent-nexus.md` |
| `KOLEKCJA_BADAN` | `RESEARCH_COLLECTION` | stała w kodzie | `KOLEKCJA_BADAN` — `docs/architecture/ai.md` |
| `KOSZT_NARZEDZI` | `TOOL_COSTS` | stała w kodzie | `KOSZT_NARZEDZI` — `docs/architecture/billing.md` |
| `KREDYTY_ZA_ZLOTOWKE` | `CREDITS_PER_PLN` | stała w kodzie | `KREDYTY_ZA_ZLOTOWKE = 30` — `docs/adr/0003-billing-and-payments.md` |
| `LIMIT_AGENTOW` | `AGENT_LIMIT` | stała w kodzie | `LIMIT_AGENTOW` — `docs/architecture/agents.md` |
| `LIMIT_OPISOW_MCP` | `MCP_DESCRIPTION_LIMIT` | stała w kodzie | `LIMIT_OPISOW_MCP = 16_000` — `docs/architecture/agent-nexus.md` |
| `NARZEDZIA_ZAPISU_WIEDZY` | `KNOWLEDGE_WRITE_TOOLS` | stała w kodzie | `NARZEDZIA_ZAPISU_WIEDZY` — `docs/architecture/memory.md` |
| `NAZWY_PRESETOW` | `PRESET_NAMES` | stała w kodzie | `NAZWY_PRESETOW` — `docs/architecture/builder.md` |
| `ODMOWA_WIEDZY` | `KNOWLEDGE_REFUSAL` | stała w kodzie | `ODMOWA_WIEDZY` — `docs/architecture/memory.md` |
| `POLA` | `FIELDS` | stała w kodzie | `POLA` — `docs/architecture/home.md` |
| `POSTEP` | `PROGRESS` | stała w kodzie | `POSTEP` — `docs/architecture/agent-nexus.md` |
| `PROFIL_KOD` | `CODE_PROFILE` | stała w kodzie | `PROFIL_KOD` — `docs/architecture/workspace.md` |
| `PROG_ZLECENIA` | `TASK_THRESHOLD` | stała w kodzie | `PROG_ZLECENIA` — `docs/architecture/agents.md` |
| `PROMPT_ZMIANY_KONTA` | `ACCOUNT_SWITCH_PROMPT` | stała w kodzie | `PROMPT_ZMIANY_KONTA` — `docs/architecture/agent-nexus.md` |
| `SEKRETY_NAZWY` | `SECRET_NAMES` | stała w kodzie | `SEKRETY_NAZWY` — `docs/architecture/agent-nexus.md` |
| `SRODOWISKA_CIEZKIE` | `HEAVY_ENVIRONMENTS` | stała w kodzie | `SRODOWISKA_CIEZKIE` — `docs/architecture/agent-nexus.md` |
| `TRYBY` | `MODES` | stała w kodzie | `TRYBY` — `docs/architecture/agents.md` |
| `TTL_DOSTEPU` | `ACCESS_TTL` | stała w kodzie | `TTL_DOSTEPU` — `docs/architecture/billing.md` |
| `TTL_KODU` | `CODE_TTL` | stała w kodzie | `TTL_KODU` — `docs/adr/0001-single-sign-on-and-identity.md` |
| `TTL_ODSWIEZANIA` | `REFRESH_TTL` | stała w kodzie | `TTL_ODSWIEZANIA` — `docs/adr/0001-single-sign-on-and-identity.md` |
| `ZIP_MAX_BAJTOW` | `ZIP_MAX_BYTES` | stała w kodzie | `ZIP_MAX_BAJTOW` — `docs/architecture/cloud.md` |
| `ZIP_MAX_POZYCJI` | `ZIP_MAX_ENTRIES` | stała w kodzie | `ZIP_MAX_POZYCJI` — `docs/architecture/cloud.md` |
| `ZMIENNE_DOZWOLONE` | `ALLOWED_ENV_VARS` | stała w kodzie | `ZMIENNE_DOZWOLONE` — `docs/architecture/agent-nexus.md` |
| `ZRODLO_NEXUS_ONE` | `NEXUS_ONE_SOURCE` | stała w kodzie | `ZRODLO_NEXUS_ONE` — `docs/architecture/agent-nexus.md` |
| `lektor-lekkie` | `voiceover-light` | środowisko Pythona | `python-lektor-lekkie` — `docs/architecture/agent-nexus.md` |
| `lektor-omnivoice` | `voiceover-omnivoice` | środowisko Pythona | `lektor-omnivoice` — `docs/architecture/agent-nexus.md` |
| `python-lektor-*` | `python-voiceover-*` | środowisko Pythona | `python-lektor-*` — `docs/architecture/agent-nexus.md` |
| `python-mowa` | `python-speech` | środowisko Pythona | `python-mowa` — `docs/architecture/agent-nexus.md` |
| `blad` | `error` | wartość wyliczeniowa | `blad` — `docs/architecture/mail.md` |
| `ciezka` | `heavy` | wartość wyliczeniowa | `/health/ready?rodzaj=ciezka` — `docs/adr/0004-shared-data-and-sync.md` |
| `cofniecie` | `rollback` | wartość wyliczeniowa | `cofniecie` — `docs/architecture/platform.md` |
| `lekka` | `light` | wartość wyliczeniowa | `/health/ready?rodzaj=lekka` — `docs/architecture/platform.md` |
| `oczekuje_na_uzytkownika` | `waiting_on_user` | wartość wyliczeniowa | `oczekuje_na_uzytkownika` — `docs/adr/0015-support-and-operations.md` |
| `prace_serwisowe` | `maintenance` | wartość wyliczeniowa | `prace_serwisowe` — `docs/adr/0015-support-and-operations.md` |
| `w_trakcie` | `in_progress` | wartość wyliczeniowa | `w_trakcie` — `docs/adr/0015-support-and-operations.md` |
| `wspolny:<nazwa>` | `shared:<name>` | wartość wyliczeniowa | `wspolny:<nazwa>` — `docs/architecture/platform.md` |
| `kasa_otwarta` | `checkout_opened` | zdarzenie lejka | `kasa_otwarta` — `docs/adr/0014-pricing-and-funnel.md` |
| `plany_obejrzane` | `plans_viewed` | zdarzenie lejka | `plany_obejrzane` — `docs/adr/0014-pricing-and-funnel.md` |
| `platnosc_udana` | `payment_succeeded` | zdarzenie lejka | `platnosc_udana` — `docs/adr/0014-pricing-and-funnel.md` |
| `DANACO_NEXUS_2_BILLING_ENVIRONMENT=przedsionek` | `DANACO_NEXUS_2_BILLING_ENVIRONMENT=staging` | zmienna środowiska | `DANACO_NEXUS_2_BILLING_ENVIRONMENT=przedsionek` — plan wykonawczy `billing` (poza repozytorium) |
| `NEXUS_FULL_GATE_INTERVAL_H` | `DANACO_NEXUS_2_FULL_GATE_INTERVAL_H` | zmienna środowiska | `DANACO_NEXUS_2_FULL_GATE_INTERVAL_H` — `docs/architecture/platform.md` |
| `NEXUS_CREDITS_PER_1K_INPUT` | `DANACO_NEXUS_2_CREDITS_PER_1K_INPUT` | zmienna środowiska | `DANACO_NEXUS_2_CREDITS_PER_1K_INPUT` — `docs/adr/0014-pricing-and-funnel.md` |
| `NEXUS_REMOTE_CREDITS` | `DANACO_NEXUS_2_REMOTE_CREDITS` | zmienna środowiska | `DANACO_NEXUS_2_REMOTE_CREDITS=1` — `docs/adr/0003-billing-and-payments.md` |
| `NEXUS_MIN_OBSERWACJA_MIN` | `DANACO_NEXUS_2_MIN_OBSERVATION_MIN` | zmienna środowiska | `DANACO_NEXUS_2_MIN_OBSERWACJA_MIN` — plan wykonawczy `one` (poza repozytorium) |
| `NEXUS_OIDC_WYSTAWCA` | `DANACO_NEXUS_2_OIDC_ISSUER` | zmienna środowiska | `NEXUS_OIDC_WYSTAWCA` — `docs/architecture/identity.md` |
| `NEXUS_SANDBOX_NETWORK` | `DANACO_NEXUS_2_SANDBOX_NETWORK` | zmienna środowiska | `DANACO_NEXUS_2_SANDBOX_NETWORK=host` — `docs/architecture/agent-nexus.md` |
| `NEXUS_BILLING_PRICES` | `DANACO_NEXUS_2_BILLING_PRICES` | zmienna środowiska | `DANACO_NEXUS_2_BILLING_PRICES` — `docs/architecture/billing.md` |
| `NEXUS_BILLING_AMOUNTS` | `DANACO_NEXUS_2_BILLING_AMOUNTS` | zmienna środowiska | `DANACO_NEXUS_2_BILLING_AMOUNTS` — `docs/architecture/billing.md` |
| `NEXUS_DOWNLOADS_FROM_RELEASE` | `DANACO_NEXUS_2_DOWNLOADS_FROM_RELEASE` | zmienna środowiska | `DANACO_NEXUS_2_DOWNLOADS_FROM_RELEASE` — `docs/architecture/platform.md` |
| `NEXUS_PROXY_PORTS` | `DANACO_NEXUS_2_PROXY_PORTS` | zmienna środowiska | `DANACO_NEXUS_2_PROXY_PORTS` — `docs/architecture/agent-nexus.md` |
| `NEXUS_PROMOTION_WAIT_S` | `DANACO_NEXUS_2_PROMOTION_WAIT_S` | zmienna środowiska | `DANACO_NEXUS_2_PROMOTION_WAIT_S` — `docs/architecture/platform.md` |
| `NEXUS_RUN_CREDIT_CAP` | `DANACO_NEXUS_2_RUN_CREDIT_CAP` | zmienna środowiska | `DANACO_NEXUS_2_RUN_CREDIT_CAP` — `docs/architecture/billing.md` |
| `NEXUS_REJESTR_DIR` | `DANACO_NEXUS_2_RELEASES_DIR` | zmienna środowiska | `NEXUS_REJESTR_DIR` — plan wykonawczy `platform` (poza repozytorium) |
| `NEXUS_MAILBOXES_PER_ACCOUNT` | `DANACO_NEXUS_2_MAILBOXES_PER_ACCOUNT` | zmienna środowiska | `DANACO_NEXUS_2_MAILBOXES_PER_ACCOUNT` — plan wykonawczy `mail` (poza repozytorium) |
| `DANACO_NEXUS_2_SRODOWISKA_DIR` | `DANACO_NEXUS_2_ENVIRONMENTS_DIR` | zmienna środowiska | `DANACO_NEXUS_2_SRODOWISKA_DIR` — `docs/architecture/platform.md` |
| `DANACO_NEXUS_2_SRODOWISKO` | `DANACO_NEXUS_2_ENVIRONMENT` | zmienna środowiska | `DANACO_NEXUS_2_SRODOWISKO` — `docs/adr/0004-shared-data-and-sync.md` |
| `NEXUS_SITES_GRACE_DAYS` | `DANACO_NEXUS_2_SITES_GRACE_DAYS` | zmienna środowiska | `DANACO_NEXUS_2_SITES_GRACE_DAYS` — `docs/architecture/builder.md` |
| `NEXUS_SITES_LIMITS` | `DANACO_NEXUS_2_SITES_LIMITS` | zmienna środowiska | `DANACO_NEXUS_2_SITES_LIMITS` — `docs/architecture/builder.md` |
| `NEXUS_CREATIVE_SITE_MAX_MB` | `DANACO_NEXUS_2_CREATIVE_SITE_MAX_MB` | zmienna środowiska | `DANACO_NEXUS_2_CREATIVE_SITE_MAX_MB` — `docs/architecture/builder.md` |
| `DANACO_NEXUS_2_WERSJA` | `DANACO_NEXUS_2_VERSION` | zmienna środowiska | `Environment=DANACO_NEXUS_2_WERSJA=<w>` — `docs/architecture/platform.md` |
| `NEXUS_REQUIRE_SANDBOX` | `DANACO_NEXUS_2_REQUIRE_SANDBOX` | zmienna środowiska | `DANACO_NEXUS_2_REQUIRE_SANDBOX=1` — plan wykonawczy `agent-nexus` (poza repozytorium) |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

# Słownik nazw w kodzie (rozstrzygnięcie wiążące 26)

Data: 2026-10-05. Podstawa: `architektura-nexus.md` rozdz. 0.4, rozstrzygnięcia 23–26, zał. A.12 i A.13; standard katalogów właściciela z 03.10.2026. Liczba pozycji: 753.

Zasady stosowania:

- Nazwy w kodzie są angielskie, małymi literami, z myślnikami; w Pythonie, w kolumnach baz i w polach JSON z podkreśleniami; stałe i zmienne środowiska wielkimi literami. To samo pojęcie ma tę samą nazwę wszędzie (`data/`, `logs/`, `config/`, `app/`), zbiory są w liczbie mnogiej. Dokumentacja, interfejs, komunikaty i opisy PR zostają po polsku.
- Kolumna „Nazwa w kodzie” zastępuje polski człon wszędzie, gdzie występuje: w ścieżkach, nazwach jednostek, kont, baz, kluczy i przyrostkach (np. `danaco-nexus-<id>-migracje-przedsionek.service` → `danaco-nexus-<id>-migrations-staging.service`). Nazwy złożone tłumaczy się człon po członie według tej tabeli.
- Pierwszeństwo mają decyzje już podjęte: `contracts/`, `migrations/`, `events/`, `expectations/`, `redirects/`, `help/`, `decisions/`, `tools/`, `repository-template/` (zał. A.13); `staging` zamiast „przedsionek”, `previews` dla podglądów PR, `releases/` i `registries/` zamiast „rejestr”, `environments/<środowisko>/<aplikacja>/{app,config,data}`, `pipeline/{runs,locks,reports}`, `build/{state,logs,worktrees}` (rozstrzygnięcie 23); host `beta.danaco-nexus.pl` i `<id>.beta.danaco-nexus.pl` dla środowiska testerów, `<id>.staging.danaco-nexus.pl` dla przedsionków składników (rozstrzygnięcie 24); `config/observability/`, `tests/visual/screens/`, `/etc/danaco/caddy/staging-password` (rozstrzygnięcie 26 pkt 5).
- Identyfikator środowiska testerów w katalogach, jednostkach, kontach i bazach pozostaje `test` (rozstrzygnięcie 23: `environments/test`); `beta` jest wyłącznie członem hosta (rozstrzygnięcie 24).
- Rejestr wydań składników leży w `releases/apps/` (rozstrzygnięcie 23); poza tym katalogiem pojęcie „składnik” w kodzie to `component` (`components.json`, `--component`, pole `component`).
- Poza słownikiem zostają: nazwy stanu wyjściowego obecnego systemu Nexus AI (np. `backend/nexus/platnosci/uslugi.py`, `/danaco/nexus/nexus-ai/...`, tabele monolitu `platnosci_*`, `poczta_skrzynki*`), które opisują stary kod; ścieżki publicznych adresów stron widoczne dla klienta (np. `/zaloguj`, `/cennik`, `/pomoc`) — to tekst dla ludzi, a parametry zapytań i trasy API podlegają słownikowi; nazwy narzędzi wspólnych serwera spoza repozytoriów Nexus 2.0 (program `bramka` z plikiem `.bramka.toml` i jego kluczami, `danaco-powiadom@`, `/etc/caddy/witryny/`).
- Polska nazwa z dokumentacji, której brak w tabeli, dostaje angielski termin branżowy, a wykonawca zapisuje parę „polska → angielska” w `/danaco-projects/danaco-nexus-2.0/materialy/budowa/dzienniki/propozycje-nazw.md` (rozstrzygnięcie 26 pkt 2).

Tabela jest posortowana według rodzaju, potem alfabetycznie według polskiej nazwy.

| Polska nazwa w dokumentacji | Nazwa w kodzie | Rodzaj | Przykład użycia (plik dokumentacji) |
|---|---|---|---|
| `nexus_<id>_przedsionek` | `nexus_<id>_staging` | baza PostgreSQL | `nexus_<id>_przedsionek` — `architektura-platforma.md` |
| `--cykliczny` | `--periodic` | flaga CLI | `--cykliczny` — `solutions/12-r12.md` |
| `--cytat` | `--quote` | flaga CLI | `nexus-wydania akceptacja website <wersja> --cytat "<decyzja właściciela>"` — `architektura-platforma.md` |
| `--do` | `--to` | flaga CLI | `wewnetrzna cofnij --do` — `architektura-platforma.md` |
| `--ekosystem` | `--ecosystem` | flaga CLI | `doctor --ekosystem` — `solutions/12-r12.md` |
| `--faza` | `--phase` | flaga CLI | `nexus-wydania migruj <id> --srodowisko produkcja --faza data` — `architektura-platforma.md` |
| `--kontrola` | `--check` | flaga CLI | `nexus-doctor --kontrola sekrety` — `plan-wykonawczy-platforma.md` |
| `--lokalnie` | `--local` | flaga CLI | `--lokalnie` — `architektura-platforma.md` |
| `--monolit` | `--monolith` | flaga CLI | `uslugi przelacz … --monolit` — `architektura-platforma.md` |
| `--odwrotnie` | `--reverse` | flaga CLI | `tozsamosc --odwrotnie` — `plan-wykonawczy-migracja.md` |
| `--pelna` | `--full` | flaga CLI | `bramka --pelna` — `architektura-platforma.md` |
| `--pilne` | `--urgent` | flaga CLI | `--pilne` — `architektura-platforma.md` |
| `--podglad` | `--preview` | flaga CLI | `--podglad` — `architektura-platforma.md` |
| `--potwierdz` | `--confirm` | flaga CLI | `--potwierdz <skrót>` — `solutions/10-r10.md` |
| `--proba` | `--dry-run` | flaga CLI | `--proba` — `architektura-migracja.md` |
| `--profil` | `--profile` | flaga CLI | `nexus-wydania bramka --profil premium` — `plan-wykonawczy-agent-nexus.md` |
| `--raport` | `--report` | flaga CLI | `--raport` — `architektura-agent-nexus.md` |
| `--rejestr` | `--registry` | flaga CLI | `nexus-events acl --rejestr` — `architektura-chat.md` |
| `--skladnik` | `--component` | flaga CLI | `doctor --skladnik` — `architektura-platforma.md` |
| `--sprawdz` | `--check` | flaga CLI | `--sprawdz` — `architektura-migracja.md` |
| `--sprawdz-schemat` | `--check-schema` | flaga CLI | `nexus-migracje nexus-one --sprawdz-schemat` — `plan-wykonawczy-migracja.md` |
| `--sprawdz-warunki` | `--check-conditions` | flaga CLI | `nexus-migracje okno <O> --sprawdz-warunki` — `solutions/10-r10.md` |
| `--srodowisko` | `--environment` | flaga CLI | `uslugi przelacz --srodowisko przedsionek` — `architektura-platforma.md` |
| `--teraz` | `--now` | flaga CLI | `--teraz` — `architektura-platforma.md` |
| `--warstwa` | `--layer` | flaga CLI | `nexus-contract check-extensions --warstwa zaleznosci` — `solutions/04-r04.md` |
| `--wersja` | `--version` | flaga CLI | `nexus-platform uslugi przelacz <id> --srodowisko <srod> --wersja <w>` — `architektura-nexus.md` |
| `--wewnetrzny` | `--internal` | flaga CLI | `nexus-platform uslugi port <id> --srodowisko <srod> --wewnetrzny` — `architektura-platforma.md` |
| `--wszystkie` | `--all` | flaga CLI | `nexus-wydania przyjmij --wszystkie` — `architektura-platforma.md` |
| `--wyjscie` | `--output` | flaga CLI | `nexus-platform caddy renderuj --srodowisko <srod> [--zamek <plik>] [--skladnik <id>] --wyjscie <katalog>` — `architektura-platforma.md` |
| `--wykonaj` | `--execute` | flaga CLI | `nexus-wydania sprzataj --wykonaj` — `architektura-nexus.md` |
| `--zamek` | `--lock` | flaga CLI | `uslugi przelacz --zamek` — `architektura-platforma.md` |
| `(nexus-home-logowanie)` | `(nexus-home-login)` | fragment Caddy | `(nexus-home-logowanie)` — `architektura-platforma.md` |
| `nexus-naglowki` | `nexus-headers` | fragment Caddy | `import nexus-naglowki` — `architektura-home.md` |
| `koszt_przebiegu` | `run_cost` | funkcja | `koszt_przebiegu` — `architektura-agents.md` |
| `maskuj_adres` | `mask_address` | funkcja | `maskuj_adres` — `solutions/12-r12.md` |
| `_odzyskaj_zawieszone()` | `_recover_stalled()` | funkcja | `_odzyskaj_zawieszone()` — `solutions/07-r07.md` |
| `plik_dobowy()` | `daily_file()` | funkcja | `plik_dobowy()` — `solutions/12-r12.md` |
| `podpisz_ladunek` | `sign_payload` | funkcja | `podpisz_ladunek` — `plan-wykonawczy-platnosci.md` |
| `_polacz_smtp` | `_connect_smtp` | funkcja | `_polacz_smtp` — `solutions/07-r07.md` |
| `_przerwa()` | `_backoff()` | funkcja | `_przerwa()` — `solutions/07-r07.md` |
| `slad_bez_adresow()` | `trace_without_addresses()` | funkcja | `slad_bez_adresow()` — `solutions/12-r12.md` |
| `sprawdz_przed_zleceniem` | `check_before_order` | funkcja | `kredyty.sprawdz_przed_zleceniem` — `architektura-agents.md` |
| `sprawdz_zmienne()` | `check_variables()` | funkcja | `sprawdz_zmienne()` — `solutions/07-r07.md` |
| `usun_dane_konta` | `delete_account_data` | funkcja | `usun_dane_konta` — `architektura-home.md` |
| `wymagaj_tokenu` | `require_token` | funkcja | `wymagaj_tokenu` — `architektura-tozsamosc.md` |
| `aktualizacja/<id>` | `lock-update/<id>` | gałąź i znacznik git | `aktualizacja/<id>` — `solutions/11-r11.md` |
| `WYDANIE-*` | `release-*` | gałąź i znacznik git | `WYDANIE-*` — `architektura-witryna.md` |
| `wydanie-<wersja>` | `release-<version>` | gałąź i znacznik git | `wydanie-<wersja>` — `architektura-platforma.md` |
| `danaco-nexus-gniazda-ci` | `danaco-nexus-sockets-ci` | grupa systemowa | `danaco-nexus-gniazda-ci` — `architektura-platforma.md` |
| `danaco-nexus-gniazda-produkcja` | `danaco-nexus-sockets-production` | grupa systemowa | `danaco-nexus-gniazda-produkcja` — `architektura-platforma.md` |
| `danaco-nexus-gniazda-przedsionki` | `danaco-nexus-sockets-staging` | grupa systemowa | `danaco-nexus-gniazda-przedsionki` — `architektura-platforma.md` |
| `nexus-przyjecia` | `nexus-intake` | grupa systemowa | `nexus-przyjecia` — `architektura-platforma.md` |
| `nexus-rejestr-odczyt` | `nexus-releases-read` | grupa systemowa | `nexus-rejestr-odczyt` — `architektura-platforma.md` |
| `goscie.danaco-nexus.local` | `guests.danaco-nexus.local` | host | `goscie.danaco-nexus.local` — `architektura-platnosci.md` |
| `<id>.przedsionek.danaco-nexus.pl` | `<id>.staging.danaco-nexus.pl` | host | `<id>.przedsionek.danaco-nexus.pl` — `architektura-platforma.md` |
| `<id>.test.danaco-nexus.pl` | `<id>.beta.danaco-nexus.pl` | host | `<id>.test.danaco-nexus.pl` — `architektura-platforma.md` |
| `pr-<n>.<id>.przedsionek` | `pr-<n>.<id>.staging.danaco-nexus.pl` | host | `pr-<n>.<id>.przedsionek…` — `architektura-platforma.md` |
| `test.danaco-nexus.pl` | `beta.danaco-nexus.pl` | host | `test.danaco-nexus.pl` — `plan-wykonawczy-nexus.md` |
| `ekosystem-poprzednie` | `ecosystem-previous` | identyfikator kanału | `ekosystem-poprzednie` — `plan-wykonawczy-platforma.md` |
| `produkcja-poprzednie` | `production-previous` | identyfikator kanału | `produkcja-poprzednie/1…5` — `plan-wykonawczy-mail.md` |
| `publiczna-poprzednie` | `public-previous` | identyfikator kanału | `publiczna-poprzednie` — `plan-wykonawczy-calendar.md` |
| `wewnetrzna` | `internal` | identyfikator kanału | `wewnetrzna` — `architektura-platforma.md` |
| `wewnetrzna-poprzednie` | `internal-previous` | identyfikator kanału | `wewnetrzna-poprzednie/N` — `architektura-platforma.md` |
| `migracja` | `migration` | identyfikator składnika | `danaco-nexus-platform-migracja@<krok>.service` — `architektura-migracja.md` |
| `platforma` | `platform` | identyfikator składnika | `platforma` — `architektura-platforma.md` |
| `platnosci` | `billing` | identyfikator składnika | `platnosci` — `architektura-nexus.md` |
| `tozsamosc` | `identity` | identyfikator składnika | `tozsamosc` — `solutions/13-r13.md` |
| `witryna` | `website` | identyfikator składnika | `witryna` — `solutions/13-r13.md` |
| `produkcja` | `production` | identyfikator środowiska | `produkcja` — `architektura-platforma.md` |
| `przedsionek` | `staging` | identyfikator środowiska | `przedsionek` — `architektura-platforma.md` |
| `przedsionki` | `staging` | identyfikator środowiska | `/run/danaco-nexus-gniazda/{produkcja,przedsionki,ci}/` — `architektura-platforma.md` |
| `test` | `test` (host: beta) | identyfikator środowiska | `test` — `architektura-platforma.md` |
| `danaco-nexus-<id>-migracje.service` | `danaco-nexus-<id>-migrations.service` | jednostka systemd | `danaco-nexus-<id>-migracje.service` — `architektura-nexus.md` |
| `danaco-nexus-<id>-przedsionek.target` | `danaco-nexus-<id>-staging.target` | jednostka systemd | `danaco-nexus-<id>-przedsionek.target` — `architektura-platforma.md` |
| `danaco-nexus-<id>-retencja` | `danaco-nexus-<id>-retention` | jednostka systemd | `danaco-nexus-<id>-retencja` — `solutions/13-r13.md` |
| `danaco-nexus-<id>[-<rola>]-przedsionek.service` | `danaco-nexus-<id>[-<role>]-staging.service` | jednostka systemd | `danaco-nexus-<id>[-<rola>]-przedsionek.service` — `architektura-nexus.md` |
| `danaco-nexus-qdrant-przedsionki` | `danaco-nexus-qdrant-staging` | jednostka systemd | `danaco-nexus-qdrant-przedsionki` — `architektura-platforma.md` |
| `danaco-nexus-agents-kontrola` | `danaco-nexus-agents-check` | jednostka systemd | `danaco-nexus-agents-kontrola` — `plan-wykonawczy-agents.md` |
| `danaco-nexus-billing-raport-marzy` | `danaco-nexus-billing-margin-report` | jednostka systemd | `danaco-nexus-billing-raport-marzy.timer` — `plan-wykonawczy-platnosci.md` |
| `danaco-nexus-mail-stalwart-logi` | `danaco-nexus-mail-stalwart-logs` | jednostka systemd | `danaco-nexus-mail-stalwart-logi.service/.timer` — `architektura-platforma.md` |
| `danaco-nexus-obs-raport` | `danaco-nexus-obs-report` | jednostka systemd | `danaco-nexus-obs-raport.timer` — `solutions/12-r12.md` |
| `danaco-nexus-platform-doctor-ostrzezenia` | `danaco-nexus-platform-doctor-warnings` | jednostka systemd | `danaco-nexus-platform-doctor-ostrzezenia.timer` — `architektura-platforma.md` |
| `danaco-nexus-platform-migracja@<krok>.service` | `danaco-nexus-platform-migration@<step>.service` | jednostka systemd | `danaco-nexus-platform-migracja@<krok>.service` — `architektura-migracja.md` |
| `danaco-nexus-platform-przedsionek-sprzatanie` | `danaco-nexus-platform-staging-cleanup` | jednostka systemd | `danaco-nexus-platform-przedsionek-sprzatanie.timer` — `architektura-platforma.md` |
| `danaco-nexus-platform-skany` | `danaco-nexus-platform-scans` | jednostka systemd | `danaco-nexus-platform-skany` — `solutions/13-r13.md` |
| `danaco-nexus-postgres-ci-sprzatanie` | `danaco-nexus-postgres-ci-cleanup` | jednostka systemd | `danaco-nexus-postgres-ci-sprzatanie.timer` — `architektura-platforma.md` |
| `danaco-nexus-postgres-przedsionki` | `danaco-nexus-postgres-staging` | jednostka systemd | `danaco-nexus-postgres-przedsionki` — `architektura-platforma.md` |
| `danaco-nexus-potok-cofnij@` | `danaco-nexus-pipeline-rollback@` | jednostka systemd | `systemctl start danaco-nexus-potok-cofnij@<id>.service` — `architektura-platforma.md` |
| `danaco-nexus-produkcja.target` | `danaco-nexus-production.target` | jednostka systemd | `danaco-nexus-produkcja.target` — `architektura-platforma.md` |
| `danaco-nexus-rejestr-przyjecie` | `danaco-nexus-releases-intake` | jednostka systemd | `danaco-nexus-rejestr-przyjecie.path` — `architektura-platforma.md` |
| `danaco-nexus-rejestr-sprzataj` | `danaco-nexus-releases-prune` | jednostka systemd | `danaco-nexus-rejestr-sprzataj.timer` — `architektura-platforma.md` |
| `danaco-nexus-runnery.slice` | `danaco-nexus-runners.slice` | jednostka systemd | `danaco-nexus-runnery.slice` — `architektura-platforma.md` |
| `danaco-nexus-valkey-events-przedsionki` | `danaco-nexus-valkey-events-staging` | jednostka systemd | `danaco-nexus-valkey-events-przedsionki` — `solutions/04-r04.md` |
| `danaco-nexus-valkey-przedsionki` | `danaco-nexus-valkey-staging` | jednostka systemd | `danaco-nexus-valkey-przedsionki` — `architektura-platforma.md` |
| `danaco-nexus-website-seo-agregaty` | `danaco-nexus-website-seo-aggregates` | jednostka systemd | `danaco-nexus-website-seo-agregaty` — `architektura-witryna.md` |
| `danaco-nexus-website-seo-zgloszenie` | `danaco-nexus-website-seo-submit` | jednostka systemd | `danaco-nexus-website-seo-zgloszenie.service` — `architektura-witryna.md` |
| `nexus:preferencje` | `nexus:preferences` | kanał Valkey | `nexus:preferencje` — `architektura-home.md` |
| `nexus:preferencje-zmiana` | `nexus:preferences-changed` | kanał Valkey | `nexus:preferencje-zmiana` — `architektura-home.md` |
| `blokady/` | `locks/` | katalog na serwerze | `/danaco/nexus/potok/robocze/blokady/przedsionek/<id>.blokada` — `architektura-platforma.md` |
| `potok/robocze/blokady/` | `pipeline/locks/` | katalog na serwerze | `/danaco/nexus/potok/robocze/blokady/przedsionek/<id>.blokada` — `architektura-platforma.md` |
| `/run/danaco-nexus-gniazda/` | `/run/danaco-nexus-sockets/` | katalog na serwerze | `/run/danaco-nexus-gniazda/ci/` — `architektura-platforma.md` |
| `runnery/` | `runners/` | katalog na serwerze | `/danaco/nexus/runnery/wydania-sekrety/` — `architektura-platforma.md` |
| `wydania-sekrety/` | `release-secrets/` | katalog na serwerze | `/danaco/nexus/runnery/wydania-sekrety/` — `architektura-platforma.md` |
| `budowa/` | `build/` | katalog nexus-platform | `budowa/` — `architektura-platforma.md` |
| `dane-testowe/` | `packages/test-data/` | katalog nexus-platform | `dane-testowe/` — `architektura-platforma.md` |
| `dns/` | `apps/dns/` | katalog nexus-platform | `nexus-platform/dns/` — `architektura-migracja.md` |
| `doctor/` | `apps/doctor/` | katalog nexus-platform | `doctor/ — pakiet nexus_platform.doctor` — `architektura-platforma.md` |
| `nexus_wydania/bramka/` | `nexus_releases/gate/` | katalog nexus-platform | `nexus_wydania/bramka/` — `architektura-platforma.md` |
| `obserwowalnosc/` | `config/observability/` | katalog nexus-platform | `obserwowalnosc/` — `architektura-platforma.md` |
| `obserwowalnosc/powiadom/` | `config/observability/notify/` | katalog nexus-platform | `nexus-platform/obserwowalnosc/powiadom/` — `solutions/12-r12.md` |
| `operator/` | `apps/operator/` | katalog nexus-platform | `operator/api/` — `architektura-platforma.md` |
| `pakiety/` | `packages/` | katalog nexus-platform | `rejestr/pakiety/wydane.jsonl` — `architektura-platforma.md` |
| `panel/` | `apps/operator-panel/` | katalog nexus-platform | `nexus-platform: uslugi/, serwer/, potok/, panel/, szablon-repozytorium/, pakiety/, obserwowalnosc/` — `architektura-nexus.md` |
| `potok/` | `apps/pipeline/` | katalog nexus-platform | `potok/` — `architektura-platforma.md` |
| `serwer/` | `apps/server/` | katalog nexus-platform | `serwer/sekrety.py` — `architektura-platnosci.md` |
| `serwer/caddy/` | `apps/server/caddy/` | katalog nexus-platform | `serwer/caddy/` — `architektura-platforma.md` |
| `serwer/dokumenty/` | `apps/server/docs/` | katalog nexus-platform | `serwer/dokumenty/` — `architektura-platforma.md` |
| `serwer/potok/` | `apps/server/pipeline/` | katalog nexus-platform | `serwer/potok/` — `architektura-platforma.md` |
| `szablon-repozytorium/` | `packages/repository-template/` | katalog nexus-platform | `szablon-repozytorium/` — `architektura-nexus.md` |
| `uslugi/` | `apps/services/` | katalog nexus-platform | `nexus-platform/uslugi/skladniki.json` — `architektura-platforma.md` |
| `uslugi/szablony/` | `apps/services/templates/` | katalog nexus-platform | `uslugi/szablony/` — `architektura-platforma.md` |
| `wydania/` | `releases/` | katalog nexus-platform | `wydania/zbuduj.sh` — `architektura-witryna.md` |
| `akceptacje/` | `approvals/` | katalog rejestru wydań | `rejestr/skladniki/website/akceptacje/<wersja>.json` — `architektura-platforma.md` |
| `dziennik/` | `log/` | katalog rejestru wydań | `rejestr/dziennik/zdarzenia.jsonl` — `architektura-platforma.md` |
| `ekosystem/` | `ecosystem/` | katalog rejestru wydań | `rejestr/ekosystem/kanaly/produkcja` — `architektura-platforma.md` |
| `gotowe/` | `ready/` | katalog rejestru wydań | `przyjecia/gotowe/` — `architektura-platforma.md` |
| `kanaly/` | `channels/` | katalog rejestru wydań | `rejestr/ekosystem/kanaly/produkcja` — `architektura-platforma.md` |
| `klucze/` | `keys/` | katalog rejestru wydań | `rejestr/klucze/` — `architektura-platforma.md` |
| `pakiety/python/` | `registries/python/` | katalog rejestru wydań | `/danaco/nexus/rejestr/pakiety/python/simple/` — `architektura-nexus.md` |
| `pliki/` | `files/` | katalog rejestru wydań | `pliki/` — `architektura-platforma.md` |
| `poprzednie` | `previous` | katalog rejestru wydań | `poprzednie` — `architektura-witryna.md` |
| `przyjecia/` | `incoming/` | katalog rejestru wydań | `przyjecia/gotowe/` — `architektura-platforma.md` |
| `rejestr/` | `releases/` | katalog rejestru wydań | `rejestr/ekosystem/kanaly/produkcja` — `architektura-platforma.md` |
| `rejestr/npm/` | `registries/npm/` | katalog rejestru wydań | `/danaco/nexus/rejestr/npm/` — `architektura-platforma.md` |
| `rejestr/pakiety/` | `registries/` | katalog rejestru wydań | `rejestr/pakiety/wydane.jsonl` — `architektura-platforma.md` |
| `rejestr/skladniki/` | `releases/apps/` | katalog rejestru wydań | `rejestr/skladniki/website/akceptacje/<wersja>.json` — `architektura-platforma.md` |
| `robocze/` | `work/` | katalog rejestru wydań | `robocze/` — `plan-wykonawczy-platforma.md` |
| `skladniki/` | `apps/` (w releases/) | katalog rejestru wydań | `rejestr/skladniki/website/akceptacje/<wersja>.json` — `architektura-platforma.md` |
| `wersje/` | `versions/` | katalog rejestru wydań | `rejestr/ekosystem/wersje/<we>.tmp/` — `architektura-platforma.md` |
| `biezaca` | `app` | katalog środowiska | `biezaca` — `architektura-platforma.md` |
| `dane/` | `data/` | katalog środowiska | `biezaca, konfiguracja/, sekrety/, dane/, uzytkownicy/, logi/` — `architektura-nexus.md` |
| `dzienniki/` | `logs/` | katalog środowiska | `dzienniki/` — `architektura-nexus.md` |
| `konfiguracja/` | `config/` | katalog środowiska | `konfiguracja/` — `architektura-nexus.md` |
| `logi/` | `logs/` | katalog środowiska | `logi/` — `architektura-nexus.md` |
| `oidc-klucze/` | `oidc-keys/` | katalog środowiska | `oidc-klucze/` — `architektura-platforma.md` |
| `sekrety/` | `secrets/` | katalog środowiska | `sekrety/` — `architektura-mail.md` |
| `srodowiska/` | `environments/` | katalog środowiska | `aplikacja/srodowiska/<srod>/<id>/biezaca` — `solutions/11-r11.md` |
| `strona-produkcja` | `site-production` | katalog środowiska | `strona-produkcja/` — `architektura-witryna.md` |
| `strona-przedsionek` | `site-staging` | katalog środowiska | `strona-przedsionek/` — `architektura-witryna.md` |
| `uzytkownicy/` | `user-data/` | katalog środowiska | `uzytkownicy/pliki` — `solutions/10-r10.md` |
| `wspolne/` | `shared/` | katalog środowiska | `wspolne/<produkcja\\|przedsionki>/valkey/users.acl` — `architektura-platforma.md` |
| `zewnetrzni/` | `external-providers/` | katalog środowiska | `<srod>/identity/sekrety/zewnetrzni/*` — `plan-wykonawczy-tozsamosc.md` |
| `awatary/` | `avatars/` | katalog w repozytorium | `<środowisko>/home/dane/awatary/` — `architektura-home.md` |
| `dane/` (src/dane) | `data/` | katalog w repozytorium | `src/dane/cennik.json` — `architektura-witryna.md` |
| `decyzje/` | `decisions/` | katalog w repozytorium | `nexus-platform/docs/decyzje/` — `plan-wykonawczy-nexus.md` |
| `dokumenty/` | `documents/` | katalog w repozytorium | `serwer/dokumenty/` — `architektura-platforma.md` |
| `e2e/` (E2E przekrojowe) | `tests/e2e/` (`repozytorium/testy-e2e`) | katalog w repozytorium | `e2e/` — `architektura-nexus.md` |
| `eksport/` | `export/` | katalog w repozytorium | `eksport/<export_id>/home.json` — `architektura-home.md` |
| `izolacja/` | `isolation/` | katalog w repozytorium | `izolacja` — `solutions/13-r13.md` |
| `kody-odpowiedzi/` | `response-codes/` | katalog w repozytorium | `kody-odpowiedzi` — `plan-wykonawczy-memory.md` |
| `kontrakty/` | `contracts/` | katalog w repozytorium | `nexus-platform/kontrakty` — `plan-wykonawczy-nexus.md` |
| `mapy/` | `maps/` | katalog w repozytorium | `mapy/plany.json` — `architektura-migracja.md` |
| `migracje/` | `migrations/` | katalog w repozytorium | `nexus-platform/migracje` — `architektura-platforma.md` |
| `narzedzia/` | `tools/` | katalog w repozytorium | `narzedzia/zasoby.sh` — `architektura-design.md` |
| `narzedzia/kontrola/` | `tools/checks/` | katalog w repozytorium | `narzedzia/kontrola/` — `architektura-witryna.md` |
| `observability/` | `config/observability/` | katalog w repozytorium | `observability` — `solutions/12-r12.md` |
| `oczekiwania/` | `expectations/` | katalog w repozytorium | `nexus-wydania ekosystem oczekiwania` — `architektura-platforma.md` |
| `pliki/pobieranie/` | `files/downloads/` | katalog w repozytorium | `pliki/pobieranie/` — `architektura-platforma.md` |
| `pomoc/` | `help/` | katalog w repozytorium | `nexus-<id>/docs/pomoc/NN-adres.md` — `solutions/15-r15.md` |
| `prywatnosc/` | `privacy/` | katalog w repozytorium | `prywatnosc` — `plan-wykonawczy-audio.md` |
| `przekierowania/` | `redirects/` | katalog w repozytorium | `contracts/przekierowania/konto.json` — `plan-wykonawczy-home.md` |
| `runbooki/` | `runbooks/` | katalog w repozytorium | `nexus-platform/docs/runbooki/` — `solutions/15-r15.md` |
| `screens/` | `tests/visual/screens/` | katalog w repozytorium | `apps/home-login/src/screens/` — `architektura-home.md` |
| `skrypty/` | `tools/` | katalog w repozytorium | `migrations/nexus_migrations/skrypty/*.py` — `architektura-migracja.md` |
| `testy-kontraktowe/` | `tests/contract/` | katalog w repozytorium | `testy-kontraktowe/prywatnosc` — `plan-wykonawczy-agents.md` |
| `testy/` | `tests/` | katalog w repozytorium | `testy/test_rejestr.py` — `architektura-nexus.md` |
| `tworczy/` | `creative/` | katalog w repozytorium | `tworczy/zadania.py` — `architektura-studio.md` |
| `udostepnianie/` | `sharing/` | katalog w repozytorium | `udostepnianie/<id>/` — `architektura-home.md` |
| `ustawienia/` | `settings/` | katalog w repozytorium | `ustawienia/index.tsx` — `architektura-home.md` |
| `wejscia/` | `inputs/` | katalog w repozytorium | `wejscia/cennik.json` — `architektura-witryna.md` |
| `wstrzykniecia/` | `injection/` | katalog w repozytorium | `nexus-platform/testy-kontraktowe/wstrzykniecia/` — `plan-wykonawczy-agent-nexus.md` |
| `zasady/` (docs/zasady) | `guidelines/` | katalog w repozytorium | `nexus-design/apps/docs/zasady/*.mdx` — `architektura-design.md` |
| `zdarzenia/` | `events/` | katalog w repozytorium | `nexus-platform/contracts/zdarzenia/registry.json` — `solutions/04-r04.md` |
| `zgodnosc/` | `compliance/` | katalog w repozytorium | `nexus-home/docs/zgodnosc/dpia/klony-glosu.md` — `architektura-audio.md` |
| `identity:cofniete:<sid>` | `identity:revoked:<sid>` | klucz Valkey | `identity:cofniete:<sid>` — `solutions/01-r01.md` |
| `identity:uprawnienia:<sub>` | `identity:entitlements:<sub>` | klucz Valkey | `identity:uprawnienia:<sub>` — `architektura-tozsamosc.md` |
| `memory:cofnieta-zgoda:<grant_id>` | `memory:revoked-consent:<grant_id>` | klucz Valkey | `memory:cofnieta-zgoda:<grant_id>` — `solutions/05-r05.md` |
| `przedsionek:<id>:*` | `staging:<id>:*` | klucz Valkey | `przedsionek:<id>:*` — `architektura-nexus.md` |
| `blad-wewnetrzny` | `internal-error` | kod błędu RFC 9457 | `blad-wewnetrzny` — `architektura-nexus.md` |
| `brak-kredytow` | `insufficient-credits` | kod błędu RFC 9457 | `brak-kredytow` — `architektura-platnosci.md` |
| `brak-uprawnien` | `forbidden` | kod błędu RFC 9457 | `brak-uprawnien` — `architektura-workspace.md` |
| `klucz-idempotencji-uzyty` | `idempotency-key-reused` | kod błędu RFC 9457 | `klucz-idempotencji-uzyty` — `architektura-platnosci.md` |
| `konflikt` | `conflict` | kod błędu RFC 9457 | `konflikt` — `architektura-platnosci.md` |
| `konto-nieaktywne` | `account-inactive` | kod błędu RFC 9457 | `konto-nieaktywne` — `architektura-platnosci.md` |
| `limit-planu` | `plan-limit-exceeded` | kod błędu RFC 9457 | `limit-planu` — `architektura-cloud.md` |
| `nie-znaleziono` | `not-found` | kod błędu RFC 9457 | `nie-znaleziono` — `architektura-cloud.md` |
| `nieprawidlowe-zadanie` | `bad-request` | kod błędu RFC 9457 | `nieprawidlowe-zadanie` — `architektura-nexus.md` |
| `/problemy/<typ>` | `/problems/<type>` | kod błędu RFC 9457 | `/problemy/<typ>` — `architektura-witryna.md` |
| `typ-nieobslugiwany` | `unsupported-media-type` | kod błędu RFC 9457 | `typ-nieobslugiwany` — `architektura-nexus.md` |
| `usluga-niedostepna` | `service-unavailable` | kod błędu RFC 9457 | `usluga-niedostepna` — `architektura-cloud.md` |
| `walidacja` | `validation-failed` | kod błędu RFC 9457 | `walidacja` — `architektura-memory.md` |
| `warunek-niespelniony` | `precondition-failed` | kod błędu RFC 9457 | `warunek-niespelniony` — `architektura-cloud.md` |
| `wersja-wycofana` | `api-version-retired` | kod błędu RFC 9457 | `410 wersja-wycofana` — `architektura-nexus.md` |
| `wymagana-zgoda` | `consent-required` | kod błędu RFC 9457 | `wymagana-zgoda` — `architektura-memory.md` |
| `wymagane-logowanie` | `authentication-required` | kod błędu RFC 9457 | `wymagane-logowanie` — `architektura-home.md` |
| `wymagany-premium` | `premium-required` | kod błędu RFC 9457 | `wymagany-premium` — `architektura-platnosci.md` |
| `za-duze` | `payload-too-large` | kod błędu RFC 9457 | `za-duze` — `architektura-cloud.md` |
| `zbyt-wiele-zadan` | `too-many-requests` | kod błędu RFC 9457 | `zbyt-wiele-zadan` — `architektura-platnosci.md` |
| `zlosliwe-oprogramowanie` | `malware-detected` | kod błędu RFC 9457 | `zlosliwe-oprogramowanie` — `architektura-nexus.md` |
| `przedsionek_memory_*` | `staging_memory_*` | kolekcja Qdrant | `przedsionek_memory_*` — `architektura-nexus.md` |
| `id_celu` | `target_id` | kolumna | `id_celu` — `architektura-migracja.md` |
| `id_zrodla` | `source_id` | kolumna | `id_zrodla` — `architektura-migracja.md` |
| `koniec_at` | `end_at` | kolumna | `koniec_at` — `architektura-migracja.md` |
| `kontrola` | `check` | kolumna | `doctor_results: srodowisko, skladnik, kontrola, ok, ostrzezenie, szczegoly` — `architektura-platforma.md` |
| `kroki_powiazane` | `related_steps` | kolumna | `kroki_powiazane` — `architektura-migracja.md` |
| `od` (doctor_state) | `since` | kolumna | `doctor_state: srodowisko, skladnik, kontrola, ok, od` — `architektura-platforma.md` |
| `okno` (kolumna) | `window` | kolumna | `okno` — `architektura-migracja.md` |
| `ostrzezenie` | `warning` | kolumna | `{skladnik, wersja, kontrole: [{nazwa, ok, ostrzezenie, szczegoly}]}` — `architektura-chat.md` |
| `plan_do` | `planned_to` | kolumna | `plan_do` — `architektura-migracja.md` |
| `plan_od` | `planned_from` | kolumna | `plan_od` — `architektura-migracja.md` |
| `powod` | `justification` | kolumna | `powod` — `architektura-platforma.md` |
| `przebieg_id` | `run_id` | kolumna | `przebieg_id` — `architektura-migracja.md` |
| `raport` | `report` | kolumna | `raport` — `architektura-migracja.md` |
| `rozpoczety_at` | `started_at` | kolumna | `rozpoczety_at` — `architektura-migracja.md` |
| `skladnik` | `component` | kolumna | `doctor_results: srodowisko, skladnik, kontrola, ok, ostrzezenie, szczegoly` — `architektura-platforma.md` |
| `skrot_planu` | `plan_hash` | kolumna | `skrot_planu` — `architektura-migracja.md` |
| `skrypt` | `script` | kolumna | `skrypt` — `architektura-migracja.md` |
| `srodowisko` | `environment` | kolumna | `srodowisko` — `architektura-platforma.md` |
| `szczegoly` | `details` | kolumna | `szczegoly` — `architektura-nexus.md` |
| `tryb` | `mode` | kolumna | `przebiegi: skrypt, tryb (proba/wykonaj), skrot_planu, okno` — `architektura-migracja.md` |
| `usunac_po` | `delete_after` | kolumna | `usunac_po` — `architektura-migracja.md` |
| `utworzone_at` | `created_at` | kolumna | `utworzone_at` — `architektura-migracja.md` |
| `wersja_artefaktu` | `artifact_version` | kolumna | `wersja_artefaktu` — `architektura-migracja.md` |
| `wynik` | `result` | kolumna | `wynik` — `architektura-migracja.md` |
| `zakonczony_at` | `finished_at` | kolumna | `zakonczony_at` — `architektura-migracja.md` |
| `zatwierdzony_at` | `approved_at` | kolumna | `zatwierdzony_at` — `architektura-migracja.md` |
| `zatwierdzony_przez` | `approved_by` | kolumna | `zatwierdzony_przez` — `architektura-migracja.md` |
| `DokumentPrawny` | `LegalDocument` | komponent interfejsu | `src/components/DokumentPrawny.astro` — `architektura-witryna.md` |
| `Gradienty` | `Gradients` | komponent interfejsu | `src/components/{Okruszki,DokumentPrawny,ListaPortalu,PozycjaPortalu,KartaWpisu,Brama,LukHero,Gradienty,Ikony}.astro` — `architektura-witryna.md` |
| `KartaWpisu` | `PostCard` | komponent interfejsu | `src/components/{Okruszki,DokumentPrawny,ListaPortalu,PozycjaPortalu,KartaWpisu,Brama,LukHero,Gradienty,Ikony}.astro` — `architektura-witryna.md` |
| `Okruszki` | `Breadcrumbs` | komponent interfejsu | `src/components/{Okruszki,DokumentPrawny,ListaPortalu,PozycjaPortalu,KartaWpisu,Brama,LukHero,Gradienty,Ikony}.astro` — `architektura-witryna.md` |
| `nexus-<id>-przedsionek` | `nexus-<id>-staging` | konto systemowe | `nexus-<id>-przedsionek` — `architektura-platforma.md` |
| `nexus-potok` | `nexus-pipeline` | konto systemowe | `nexus-potok` — `architektura-platforma.md` |
| `nexus-wydania` (konto) | `nexus-releases` | konto systemowe | `nexus-wydania` — `architektura-platforma.md` |
| `dym-<id>@przedsionek.danaco-nexus.pl` | `smoke-<id>@staging.danaco-nexus.pl` | konto testowe | `dym-<id>@przedsionek.danaco-nexus.pl` — `architektura-platforma.md` |
| `nexus-potok-dym` | `nexus-pipeline-smoke` | konto testowe | `nexus-potok-dym` — `solutions/11-r11.md` |
| `lejek` | `funnel` | moduł | `lejek_konta_testowe` — `solutions/14-r14.md` |
| `nexus_platform.doctor.kontrole` | `nexus_platform.doctor.checks` | moduł | `nexus_platform.doctor.kontrole` — `architektura-platforma.md` |
| `nexus_wydania.artefakt` | `nexus_releases.artifact` | moduł | `nexus_wydania/artefakt.py` — `architektura-platforma.md` |
| `nexus_wydania.bledy` | `nexus_releases.errors` | moduł | `"podsumowanie":{"ok","ostrzezenia","bledy"}` — `architektura-platforma.md` |
| `nexus_wydania.blokada` | `nexus_releases.lock` | moduł | `nexus_wydania.blokada` — `plan-wykonawczy-platforma.md` |
| `nexus_wydania.dowiazania` | `nexus_releases.symlinks` | moduł | `nexus_wydania.dowiazania` — `architektura-platforma.md` |
| `nexus_wydania.dym` | `nexus_releases.smoke` | moduł | `nexus_wydania.dym` — `architektura-platforma.md` |
| `nexus_wydania.kanaly` | `nexus_releases.channels` | moduł | `nexus_wydania/kanaly.py (cofnij)` — `architektura-platforma.md` |
| `nexus_wydania.magazyn` | `nexus_releases.storage` | moduł | `npm/ — magazyn Verdaccio (rejestr pakietów)` — `architektura-platforma.md` |
| `nexus_wydania.obserwacja` | `nexus_releases.observation` | moduł | `nexus_wydania.dym, obserwacja` — `architektura-platforma.md` |
| `nexus_wydania.promocja` | `nexus_releases.promotion` | moduł | `nexus_wydania/promocja.py` — `architektura-platforma.md` |
| `nexus_wydania.rejestr` | `nexus_releases.registry` | moduł | `nexus_wydania/rejestr.py` — `architektura-platforma.md` |
| `nexus_wydania.sprzataj` | `nexus_releases.prune` | moduł | `nexus_wydania (sprzataj, wersje)` — `architektura-platforma.md` |
| `nexus_wydania.wersja` | `nexus_releases.version` | moduł | `nexus_wydania.wersja` — `architektura-platforma.md` |
| `nexus_wydania.wersje` | `nexus_releases.versions` | moduł | `pakiet nexus_wydania: dowiazania, kanaly, wersja, blokada, wersje, sprzataj` — `plan-wykonawczy-platforma.md` |
| `martwe-zdarzenia` | `dead-letter-events` | nazwa kolejki | `martwe-zdarzenia` — `architektura-chat.md` |
| `05-witryna-spojnosc` | `05-website-consistency` | nazwa kontroli | `05-witryna-spojnosc/PLAN.md` — `architektura-witryna.md` |
| `ceny-zgodne` | `prices-consistent` | nazwa kontroli | `ceny-zgodne` — `architektura-witryna.md` |
| `obserwowalnosc-bramka` | `observability-gate` | nazwa kontroli | `obserwowalnosc-bramka` — `solutions/12-r12.md` |
| `rejestr-zgodny` | `registry-consistent` | nazwa kontroli | `rejestr-zgodny` — `architektura-witryna.md` |
| `website-cennik-zgodny` | `website-pricing-consistent` | nazwa kontroli | `website-cennik-zgodny` — `architektura-platforma.md` |
| `nexus_migracje` | `nexus_migrations` | pakiet Python | `nexus_migracje` — `architektura-migracja.md` |
| `nexus_wydania` | `nexus_releases` | pakiet Python | `nexus_wydania` — `architektura-platforma.md` |
| `{kolejka}` | `{queue}` | parametr trasy | `…/queues/{kolejka}/items` — `architektura-home.md` |
| `{skladnik}` | `{component}` | parametr trasy | `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` — `architektura-nexus.md` |
| `interakcja` | `interaction` | parametr zapytania | `/zaloguj?interakcja=<id>` — `architektura-home.md` |
| `po` | `after` | parametr zapytania | `/api/billing/v1/internal/queues/{kolejka}/items?stan=&po=` — `architektura-platnosci.md` |
| `rodzaj` | `kind` | parametr zapytania | `/health/ready?rodzaj=lekka` — `architektura-platforma.md` |
| `stan` | `state` | parametr zapytania | `/api/billing/v1/internal/queues/{kolejka}/items?stan=&po=` — `architektura-platnosci.md` |
| `00-nexus-wspolne.caddy` | `00-nexus-shared.caddy` | plik | `00-nexus-wspolne.caddy` — `architektura-platforma.md` |
| `adresy-witryny.json` | `site-urls.json` | plik | `adresy-witryny.json` — `architektura-migracja.md` |
| `adresy.<srodowisko>.json` | `urls.<environment>.json` | plik | `adresy.<srodowisko>.json` — `architektura-witryna.md` |
| `adresy.js` | `urls.js` | plik | `adresy.js` — `architektura-witryna.md` |
| `agenci.py` | `agents.py` | plik | `api/modules/agenci.py` — `architektura-agents.md` |
| `agent-i-pamiec.md` | `agent-and-memory.md` | plik | `nexus-home/docs/zgodnosc/dpia/{agent-i-pamiec,klony-glosu,sterowanie-przegladarka}.md` — `solutions/13-r13.md` |
| `agregaty_dziennika.py` | `log_aggregates.py` | plik | `agregaty_dziennika.py` — `architektura-platforma.md` |
| `akceptacja.json` | `approval.json` | plik | `akceptacja.json` — `plan-wykonawczy-migracja.md` |
| `alarm_przydzialu.py` | `quota_alarm.py` | plik | `alarm_przydzialu.py` — `architektura-platnosci.md` |
| `antywirus.sh` | `antivirus.sh` | plik | `checks/antywirus.sh` — `architektura-cloud.md` |
| `aplikacja-api.service.szablon` | `app-api.service.template` | plik | `uslugi/szablony/aplikacja-api.service.szablon` — `architektura-platforma.md` |
| `aplikacja-migracje.service.szablon` | `app-migrations.service.template` | plik | `aplikacja-migracje.service.szablon` — `architektura-platforma.md` |
| `aplikacja-worker.service.szablon` | `app-worker.service.template` | plik | `aplikacja-worker.service.szablon` — `architektura-platforma.md` |
| `artefakt.py` | `artifact.py` | plik | `nexus_wydania/artefakt.py` — `architektura-platforma.md` |
| `ATRYBUCJA.md` | `attribution.md` | plik | `ATRYBUCJA.md` — `architektura-audio.md` |
| `badania.spec.ts` | `research.spec.ts` | plik | `badania.spec.ts` — `plan-wykonawczy-ai.md` |
| `billing-cennik.json` | `billing-pricing.json` | plik | `contracts/oczekiwania/billing-cennik.json` — `architektura-witryna.md` |
| `.blokada` | `.lock` | plik | `/danaco/nexus/potok/robocze/blokady/przedsionek/<id>.blokada` — `architektura-platforma.md` |
| `bramka-raport.json` | `gate-report.json` | plik | `bramka-raport.json` — `architektura-platforma.md` |
| `bramka.yml` | `gate.yml` | plik | `bramka.yml` — `architektura-platforma.md` |
| `buduj.sh` | `build.sh` | plik | `clients/extension/buduj.sh` — `solutions/09-r09.md` |
| `cele.py` | `targets.py` | plik | `migrations/nexus_migrations/cele.py` — `architektura-migracja.md` |
| `cennik.js` | `pricing.js` | plik | `src/lib/cennik.js` — `architektura-witryna.md` |
| `cennik.json` | `pricing.json` | plik | `cennik.json` — `architektura-platnosci.md` |
| `cennik.schema.json` | `pricing.schema.json` | plik | `cennik.schema.json` — `architektura-witryna.md` |
| `ceny.mjs` | `prices.mjs` | plik | `narzedzia/kontrola/ceny.mjs` — `architektura-witryna.md` |
| `chmura-sso-sekret` | `cloud-sso-secret` | plik | `/etc/danaco/caddy/chmura-sso-sekret*` — `architektura-cloud.md` |
| `czat.spec.ts` | `chat.spec.ts` | plik | `czat.spec.ts` — `plan-wykonawczy-ai.md` |
| `dokumenty.jsonl` | `documents.jsonl` | plik | `dokumenty.jsonl` — `architektura-memory.md` |
| `dopiski.py` | `follow_ups.py` | plik | `dopiski.py` — `architektura-memory.md` |
| `dowiazania.py` | `symlinks.py` | plik | `nexus-platform/potok/nexus_wydania/dowiazania.py` — `architektura-platforma.md` |
| `drzewo.ts` | `tree.ts` | plik | `drzewo.ts` — `architektura-workspace.md` |
| `dym-izolacji.py` | `isolation-smoke.py` | plik | `dym-izolacji.py` — `architektura-platforma.md` |
| `dym-konto-free.env` | `smoke-account-free.env` | plik | `<srod>/home/sekrety/dym-konto-free.env` — `architektura-platforma.md` |
| `dym-konto-premium.env` | `smoke-account-premium.env` | plik | `dym-konto-premium.env` — `architektura-platforma.md` |
| `dym-konto.env` | `smoke-account.env` | plik | `dym-konto.env` — `architektura-platforma.md` |
| `dym.py` | `smoke.py` | plik | `nexus_wydania/dym.py` — `architektura-platforma.md` |
| `dziennik-decyzji.md` | `decision-log.md` | plik | `dziennik-decyzji.md` — `solutions/14-r14.md` |
| `dziennik-dostepu.csv` | `access-log.csv` | plik | `dziennik-dostepu.csv` — `architektura-memory.md` |
| `dzwiek.py` | `sound.py` | plik | `dzwiek.py` — `architektura-audio.md` |
| `e2e-raport.json` | `e2e-report.json` | plik | `e2e-raport.json` — `architektura-platforma.md` |
| `edycja.spec.ts` | `editing.spec.ts` | plik | `e2e/edycja.spec.ts` — `plan-wykonawczy-studio.md` |
| `ekosystem.yml` | `ecosystem.yml` | plik | `ekosystem.yml` — `architektura-platforma.md` |
| `ekrany.yml` | `screens.yml` | plik | `ekrany.yml` — `plan-wykonawczy-platforma.md` |
| `eksport-tresci.sh` | `export-content.sh` | plik | `narzedzia/eksport-tresci.sh` — `architektura-witryna.md` |
| `eksport.spec.ts` | `export.spec.ts` | plik | `eksport.spec.ts` — `architektura-audio.md` |
| `fakty.py` | `facts.py` | plik | `fakty.py` — `architektura-platnosci.md` |
| `formaty_poczty.py` | `mail_formats.py` | plik | `formaty_poczty.py` — `solutions/07-r07.md` |
| `formularz.mjs` | `form.mjs` | plik | `formularz.mjs` — `architektura-witryna.md` |
| `free-bez-ai.json` | `free-without-ai.json` | plik | `free-bez-ai.json` — `architektura-platforma.md` |
| `free-bez-ai.spec.ts` | `free-without-ai.spec.ts` | plik | `free-bez-ai.spec.ts` — `architektura-ai.md` |
| `funkcje-rozszerzone.md` | `extended-features.md` | plik | `nexus-one-1/docs/architecture/funkcje-rozszerzone.md` — `architektura-agents.md` |
| `generowanie.spec.ts` | `generation.spec.ts` | plik | `e2e/generowanie.spec.ts` — `plan-wykonawczy-studio.md` |
| `generuj.py` | `generate.py` | plik | `nexus-platform/obserwowalnosc/generuj.py` — `solutions/12-r12.md` |
| `github-odczyt.token` | `github-read.token` | plik | `/danaco/nexus/potok/sekrety/github-odczyt.token` — `architektura-platforma.md` |
| `github-zapis.token` | `github-write.token` | plik | `/danaco/nexus/potok/sekrety/github-zapis.token` — `architektura-platforma.md` |
| `glos.spec.ts` | `voice.spec.ts` | plik | `glos.spec.ts` — `plan-wykonawczy-ai.md` |
| `grupy.py` | `groups.py` | plik | `platnosci/grupy.py` — `architektura-workspace.md` |
| `gsc_konto_uslugi.py` | `gsc_service_account.py` | plik | `gsc_konto_uslugi.py` — `architektura-witryna.md` |
| `historia.json` | `history.json` | plik | `historia.json` — `solutions/15-r15.md` |
| `home-rejestracja.json` | `home-registration.json` | plik | `home-rejestracja.json` — `plan-wykonawczy-witryna.md` |
| `ikony.mjs` | `icons.mjs` | plik | `narzedzia/ikony.mjs` — `architektura-witryna.md` |
| `INCYDENTY.md` | `incidents.md` | plik | `docs/eksploatacja/INCYDENTY.md` — `solutions/15-r15.md` |
| `instaluj.py` | `install.py` | plik | `serwer/instaluj.py` — `architektura-platforma.md` |
| `instancje.json` | `instances.json` | plik | `instancje.json` — `architektura-builder.md` |
| `integracja-nexus.md` | `nexus-integration.md` | plik | `integracja-nexus.md` — `architektura-agent-nexus.md` |
| `integralnosc_wydania.py` | `release_integrity.py` | plik | `integralnosc_wydania.py` — `architektura-platforma.md` |
| `inwentarz-po.json` | `inventory-after.json` | plik | `inwentarz-po.json` — `architektura-witryna.md` |
| `inwentarz-przed.json` | `inventory-before.json` | plik | `kontrola/<znacznik>/porownanie/inwentarz-przed.json` — `architektura-witryna.md` |
| `IZOLACJA-KONT.md` | `account-isolation.md` | plik | `docs/zgodnosc/IZOLACJA-KONT.md` — `solutions/13-r13.md` |
| `izolacja-wyjatki.yaml` | `isolation-exceptions.yaml` | plik | `izolacja-wyjatki.yaml` — `solutions/13-r13.md` |
| `kalendarz.py` | `calendar.py` | plik | `api/modules/kalendarz.py` — `architektura-ai.md` |
| `kanaly.js` | `channels.js` | plik | `kanaly.js` — `architektura-witryna.md` |
| `kanaly.py` | `channels.py` | plik | `nexus_wydania/kanaly.py` — `architektura-platforma.md` |
| `klawiatura.mjs` | `keyboard.mjs` | plik | `narzedzia/kontrola/klawiatura.mjs` — `architektura-witryna.md` |
| `klienci.py` | `clients.py` | plik | `oidc/klienci.py` — `architektura-platnosci.md` |
| `klony-glosu.md` | `voice-cloning.md` | plik | `nexus-home/docs/zgodnosc/dpia/klony-glosu.md` — `architektura-audio.md` |
| `klucz-uslugi.pem` | `service-key.pem` | plik | `klucz-uslugi.pem` — `solutions/15-r15.md` |
| `klucze.py` | `keys.py` | plik | `oidc/klucze.py` — `solutions/01-r01.md` |
| `kolejka_poczty.py` | `mail_queue.py` | plik | `portal/kolejka_poczty.py` — `solutions/07-r07.md` |
| `konfiguracja.py` | `config.py` | plik | `platnosci/konfiguracja.py` — `architektura-platnosci.md` |
| `konta-potoku.json` | `pipeline-accounts.json` | plik | `konta-potoku.json` — `architektura-platforma.md` |
| `konta.py` | `accounts.py` | plik | `usuwanie_konta.py` — `architektura-platnosci.md` |
| `kontakt.js` | `contact.js` | plik | `src/skrypty/kontakt.js` — `architektura-witryna.md` |
| `konto.json` | `account.json` | plik | `contracts/przekierowania/konto.json` — `plan-wykonawczy-home.md` |
| `kontrast.mjs` | `contrast.mjs` | plik | `kontrast.mjs` — `architektura-witryna.md` |
| `korespondencja.py` | `correspondence.py` | plik | `korespondencja.py` — `solutions/07-r07.md` |
| `kredyty.py` | `credits.py` | plik | `kredyty.py` — `solutions/03-r03.md` |
| `.licencja.txt` | `.license.txt` | plik | `.licencja.txt` — `plan-wykonawczy-studio.md` |
| `liczba_testow.py` | `test_count.py` | plik | `nexus_wydania/bramka/liczba_testow.py` — `architektura-platforma.md` |
| `main-z-pr.yml` | `main-without-pr.yml` | plik | `main-z-pr.yml` (dawny przepływ szablonu, usuwany przez `repository check --fix`) — `architektura-platforma.md` |
| `mapa-pokrycia.csv` | `coverage-map.csv` | plik | `mapa-pokrycia.csv` — `architektura-platforma.md` |
| `mapa-witryny.json` | `sitemap.json` | plik | `mapa-witryny.json` — `architektura-witryna.md` |
| `marza.py` | `margin.py` | plik | `lejek/marza.py` — `architektura-platnosci.md` |
| `materialy.py` | `materials.py` | plik | `portal/materialy.py` — `solutions/15-r15.md` |
| `metryki.txt` | `metrics.txt` | plik | `observability/metryki.txt` — `plan-wykonawczy-agent-nexus.md` |
| `migracje.env` | `migrations.env` | plik | `/etc/danaco/nexus-platform/migracje.env` — `architektura-migracja.md` |
| `model_krotki.py` | `quick_model.py` | plik | `model_krotki.py` — `architektura-agent-nexus.md` |
| `modele.schema.json` | `models.schema.json` | plik | `schemas/modele.schema.json` — `architektura-agent-nexus.md` |
| `modele.yaml` | `models.yaml` | plik | `modele.yaml` — `architektura-agent-nexus.md` |
| `moduly-adresy.json` | `module-urls.json` | plik | `moduly-adresy.json` — `architektura-migracja.md` |
| `montaz.py` | `editing.py` | plik | `montaz.py` — `architektura-video.md` |
| `Montaz.tsx` | `Editor.tsx` | plik | `Montaz.tsx` — `architektura-video.md` |
| `motyw.js` | `theme.js` | plik | `/motyw.js` — `architektura-witryna.md` |
| `Naglowek.test.tsx` | `Header.test.tsx` | plik | `ustawienia/__tests__/Naglowek.test.tsx` — `architektura-home.md` |
| `nagraj.mjs` | `record.mjs` | plik | `nagraj.mjs` — `architektura-video.md` |
| `narzedzia-agenta.json` | `agent-tools.json` | plik | `narzedzia-agenta.json` — `architektura-witryna.md` |
| `narzedzia.py` | `tools.py` | plik | `migrations/nexus_migrations/narzedzia.py` — `architektura-migracja.md` |
| `Nawigacja.astro` | `Navigation.astro` | plik | `src/components/Nawigacja.astro` — `architektura-witryna.md` |
| `nexus-migracja.caddy` | `nexus-migration.caddy` | plik | `nexus-migracja.caddy` — `architektura-platforma.md` |
| `NN-adres.md` | `NN-<slug>.md` | plik | `docs/pomoc/NN-adres.md` — `solutions/15-r15.md` |
| `obrazy.py` | `images.py` | plik | `tools/obrazy.py` — `architektura-studio.md` |
| `obserwacja.json` | `observation.json` | plik | `obserwacja.json` — `architektura-platforma.md` |
| `obserwacja.toml` | `observation.toml` | plik | `obserwacja.toml` — `architektura-platforma.md` |
| `ODDZIELENIE-PRZEDSIONKA.md` | `staging-separation.md` | plik | `ODDZIELENIE-PRZEDSIONKA.md` — `plan-wykonawczy-platforma.md` |
| `ODDZIELENIE-SRODOWISK.md` | `environment-separation.md` | plik | `ODDZIELENIE-SRODOWISK.md` — `architektura-platforma.md` |
| `oddzielenie_etapow.py` | `stage_separation.py` | plik | `oddzielenie_etapow.py` — `architektura-platforma.md` |
| `odnosniki.mjs` | `links.mjs` | plik | `narzedzia/kontrola/odnosniki.mjs` — `architektura-witryna.md` |
| `oidc-klient.pem` | `oidc-client.pem` | plik | `<srod>/<id>/sekrety/oidc-klient.pem` — `architektura-tozsamosc.md` |
| `one-sync-sekret` | `one-sync-secret` | plik | `<srod>/identity/sekrety/one-sync-sekret` — `architektura-platforma.md` |
| `operacje.jsonl` | `operations.jsonl` | plik | `operacje.jsonl` — `architektura-platforma.md` |
| `osadzanie.py` | `embedding.py` | plik | `api/modules/osadzanie.py` — `architektura-ai.md` |
| `PANEL-OPERATORA.md` | `operator-panel.md` | plik | `serwer/dokumenty/PANEL-OPERATORA.md` — `plan-wykonawczy-platforma.md` |
| `piaskownica.py` | `sandbox.py` | plik | `test_git_piaskownica.py` — `plan-wykonawczy-workspace.md` |
| `plany.json` | `plans.json` | plik | `mapy/plany.json` — `architektura-migracja.md` |
| `plany.py` | `plans.py` | plik | `plany.py` — `solutions/14-r14.md` |
| `pobieranie.json` | `downloads.json` | plik | `wejscia/pobieranie.json` — `architektura-witryna.md` |
| `pobierz-moduly.mjs` | `fetch-modules.mjs` | plik | `scripts/pobierz-moduly.mjs` — `solutions/09-r09.md` |
| `pobierz-nexus-design.sh` | `fetch-nexus-design.sh` | plik | `nexus-one/tools/pobierz-nexus-design.sh` — `plan-wykonawczy-design.md` |
| `pobierz-tresci.sh` | `fetch-content.sh` | plik | `narzedzia/pobierz-tresci.sh` — `architektura-witryna.md` |
| `pobierz-wejscia.sh` | `fetch-inputs.sh` | plik | `pobierz-wejscia.sh --zastepczy` — `architektura-witryna.md` |
| `pochodzenie.py` | `provenance.py` | plik | `pochodzenie.py` — `architektura-agent-nexus.md` |
| `poczta.py` | `mail.py` | plik | `api/modules/poczta.py` — `architektura-ai.md` |
| `podpis.py` | `signature.py` | plik | `podpis.py` — `solutions/03-r03.md` |
| `podpisz.sh` | `sign.sh` | plik | `podpisz.sh` — `solutions/09-r09.md` |
| `podsumowanie.json` | `summary.json` | plik | `podsumowanie.json` — `architektura-witryna.md` |
| `podswietlanie.ts` | `highlighting.ts` | plik | `podswietlanie.ts` — `architektura-workspace.md` |
| `polaczenie.ts` | `connection.ts` | plik | `polaczenie.ts` — `architektura-workspace.md` |
| `porty.yaml` | `ports.yaml` | plik | `porty.yaml` — `plan-wykonawczy-builder.md` |
| `posrednik_sieci.py` | `network_proxy.py` | plik | `posrednik_sieci.py` — `architektura-agent-nexus.md` |
| `Potwierdzenie.tsx` | `Confirmation.tsx` | plik | `Potwierdzenie.tsx` — `architektura-workspace.md` |
| `powiadom@.service.szablon` | `notify@.service.template` | plik | `powiadom@.service.szablon` — `architektura-platforma.md` |
| `POWIADOMIENIA.md` | `notifications.md` | plik | `POWIADOMIENIA.md` — `architektura-platforma.md` |
| `powiadomienia.py` | `notifications.py` | plik | `powiadomienia.py` — `solutions/03-r03.md` |
| `preferencje.json` | `preferences.json` | plik | `preferencje.json` — `architektura-memory.md` |
| `premium-informacja.spec.ts` | `premium-info.spec.ts` | plik | `premium-informacja.spec.ts` — `solutions/13-r13.md` |
| `problemy.json` | `problems.json` | plik | `problemy.json` — `architektura-nexus.md` |
| `produkcja.blokada` | `production.lock` | plik | `…/blokady/produkcja.blokada` — `architektura-platforma.md` |
| `produkty.js` | `products.js` | plik | `produkty.js` — `architektura-witryna.md` |
| `produkty.json` | `products.json` | plik | `produkty.json` — `architektura-witryna.md` |
| `produkty.schema.json` | `products.schema.json` | plik | `produkty.schema.json` — `architektura-witryna.md` |
| `programy.lock.json` | `programs.lock.json` | plik | `programy.lock.json` — `architektura-platforma.md` |
| `programy.py` | `programs.py` | plik | `tools/programy.py` — `architektura-builder.md` |
| `projekty.json` | `projects.json` | plik | `projekty.json` — `architektura-memory.md` |
| `promocja.py` | `promotion.py` | plik | `nexus_wydania/promocja.py` — `architektura-platforma.md` |
| `protokol.ts` | `protocol.ts` | plik | `protokol.ts` — `architektura-workspace.md` |
| `przedsionek-haslo` | `staging-password` | plik | `/etc/danaco/caddy/przedsionek-haslo` — `architektura-nexus.md` |
| `przedsionek-izolacja.sh` | `staging-isolation.sh` | plik | `checks/przedsionek-izolacja.sh` — `architektura-cloud.md` |
| `przedsionek-zaloz.sh` | `staging-create.sh` | plik | `przedsionek-zaloz.sh` — `architektura-platforma.md` |
| `przedsionek.sh` | `staging.sh` | plik | `przedsionek.sh` — `architektura-cloud.md` |
| `przegladarka.py` | `browser.py` | plik | `tworczy/przegladarka.py` — `architektura-agents.md` |
| `przegladarka_na_zywo.py` | `live_browser.py` | plik | `api/modules/przegladarka_na_zywo.py` — `architektura-agents.md` |
| `przekierowania-migracji.caddy` | `migration-redirects.caddy` | plik | `caddy/przekierowania-migracji.caddy` — `architektura-migracja.md` |
| `przekierowania.json` | `redirects.json` | plik | `migrations/mapy/przekierowania.json` — `architektura-migracja.md` |
| `przekierowania.py` | `redirects.py` | plik | `nexus_migrations/skrypty/przekierowania.py` — `architektura-migracja.md` |
| `przelew.mjs` | `overflow.mjs` | plik | `przelew.mjs` — `architektura-witryna.md` |
| `przenies-tresc-prawna.mjs` | `migrate-legal-content.mjs` | plik | `narzedzia/przenies-tresc-prawna.mjs` — `architektura-witryna.md` |
| `przenies.py` | `migrate.py` | plik | `przenies.py` — `architektura-migracja.md` |
| `pseudonimizacja-klucz` | `pseudonymization-key` | plik | `pseudonimizacja-klucz` — `solutions/13-r13.md` |
| `publikacja.py` | `publishing.py` | plik | `publikacja.py` — `architektura-builder.md` |
| `raport-inwentarz.json` | `inventory-report.json` | plik | `nexus-migracje syntetyczne --wg raport-inwentarz.json` — `plan-wykonawczy-migracja.md` |
| `raport.py` | `report.py` | plik | `migrations/nexus_migrations/raport.py` — `architektura-migracja.md` |
| `rejestr-aplikacji.json` | `app-registry.json` | plik | `wejscia/rejestr-aplikacji.json` — `architektura-witryna.md` |
| `rejestr-aplikacji.przyklad.json` | `app-registry.example.json` | plik | `nexus-platform/contracts/rejestr-aplikacji.przyklad.json` — `architektura-platforma.md` |
| `rejestr-aplikacji.schema.json` | `app-registry.schema.json` | plik | `nexus-platform/contracts/rejestr-aplikacji.schema.json` — `architektura-nexus.md` |
| `rejestr-czynnosci.yaml` | `processing-activities.yaml` | plik | `rejestr-czynnosci.yaml` — `architektura-video.md` |
| `rejestr-repozytoriow.toml` | `repositories.toml` | plik | `rejestr-repozytoriow.toml` — `architektura-platforma.md` |
| `rejestr.key` | `release-signing.key` | plik | `/danaco/nexus/potok/sekrety/rejestr.key` — `architektura-platforma.md` |
| `rejestr.pub` | `release-signing.pub` | plik | `cosign verify-blob --key rejestr/klucze/rejestr.pub` — `architektura-platforma.md` |
| `rejestr.py` | `registry.py` | plik | `sprawdz-rejestr.py` — `solutions/13-r13.md` |
| `renderuj.py` | `render.py` | plik | `renderuj.py --sprawdz` — `plan-wykonawczy-platforma.md` |
| `renderuj.sh` | `render.sh` | plik | `renderuj.sh` — `architektura-one.md` |
| `rendery.json` | `renders.json` | plik | `rendery.json` — `architektura-studio.md` |
| `repozytorium.py` | `repository.py` | plik | `portal/repozytorium.py` — `solutions/15-r15.md` |
| `rola_bazy.py` | `db_role.py` | plik | `kontrole/rola_bazy.py` — `architektura-platforma.md` |
| `roszczenia.py` | `claims.py` | plik | `oidc/roszczenia.py` — `architektura-platnosci.md` |
| `ROTACJA-SEKRETOW.md` | `secret-rotation.md` | plik | `ROTACJA-SEKRETOW.md` — `architektura-platforma.md` |
| `rozszerzenia.schema.json` | `extensions.schema.json` | plik | `rozszerzenia.schema.json` — `architektura-platforma.md` |
| `runbook-zwroty.md` | `runbook-refunds.md` | plik | `docs/runbook-zwroty.md` — `solutions/03-r03.md` |
| `runbook.szablon.md` | `runbook.template.md` | plik | `docs/runbook.szablon.md` — `solutions/15-r15.md` |
| `Samouczek.tsx` | `Tutorial.tsx` | plik | `Samouczek.tsx` — `architektura-workspace.md` |
| `schemat.json` | `schema.json` | plik | `schemat.json` — `solutions/13-r13.md` |
| `sekrety.json` | `secrets.json` | plik | `nexus-billing/deploy/sekrety.json` — `architektura-platnosci.md` |
| `sekrety.py` | `secrets.py` | plik | `serwer/sekrety.py` — `architektura-platnosci.md` |
| `skladniki.json` | `components.json` | plik | `nexus-platform/uslugi/skladniki.json` — `architektura-platforma.md` |
| `skladniki.toml` | `components.toml` | plik | `observability/skladniki.toml` — `architektura-workspace.md` |
| `skrzynki.py` | `mailboxes.py` | plik | `skrzynki.py` — `architektura-ai.md` |
| `sprawdz-asvs.py` | `check-asvs.py` | plik | `sprawdz-asvs.py` — `plan-wykonawczy-password.md` |
| `sprawdz-free-bez-ai.mjs` | `check-free-without-ai.mjs` | plik | `scripts/sprawdz-free-bez-ai.mjs` — `solutions/09-r09.md` |
| `sprawdz-licencje-modeli.py` | `check-model-licenses.py` | plik | `sprawdz-licencje-modeli.py` — `plan-wykonawczy-studio.md` |
| `sprawdz-rejestr.py` | `check-registry.py` | plik | `sprawdz-rejestr.py` — `solutions/13-r13.md` |
| `sprawdz.py` | `verify.py` | plik | `sprawdz.py` — `plan-wykonawczy-migracja.md` |
| `sprzedawca.json` | `seller.json` | plik | `sprzedawca.json` — `architektura-witryna.md` |
| `srodowisko.target.szablon` | `environment.target.template` | plik | `srodowisko.target.szablon` — `architektura-platforma.md` |
| `stan.json` | `status.json` | plik | `stan.json` — `solutions/15-r15.md` |
| `stany.py` | `states.py` | plik | `stany.py` — `architektura-platnosci.md` |
| `sterowanie-przegladarka.md` | `browser-control.md` | plik | `nexus-home/docs/zgodnosc/dpia/{agent-i-pamiec,klony-glosu,sterowanie-przegladarka}.md` — `solutions/13-r13.md` |
| `Stopka.astro` | `Footer.astro` | plik | `src/components/Stopka.astro` — `architektura-witryna.md` |
| `stopka.mjs` | `footer.mjs` | plik | `narzedzia/kontrola/stopka.mjs` — `architektura-witryna.md` |
| `stripe-klucz` | `stripe-key` | plik | `stripe-klucz` — `architektura-platforma.md` |
| `strony.py` | `sites.py` | plik | `tools/strony.py` — `architektura-builder.md` |
| `sudoers.d/danaco-nexus-potok` | `sudoers.d/danaco-nexus-pipeline` | plik | `sudoers.d/danaco-nexus-potok` — `architektura-platforma.md` |
| `sumy_programow.py` | `program_checksums.py` | plik | `kontrole/sumy_programow.py` — `architektura-platforma.md` |
| `szyna-zdarzen.md` | `event-bus.md` | plik | `szyna-zdarzen.md` — `solutions/15-r15.md` |
| `test_lejek.py` | `test_funnel.py` | plik | `test_lejek.py` — `solutions/03-r03.md` |
| `test_platnosci.py` | `test_billing.py` | plik | `test_platnosci.py` — `plan-wykonawczy-platnosci.md` |
| `test_rejestr.py` | `test_registry.py` | plik | `testy/test_rejestr.py` — `architektura-nexus.md` |
| `test_usuwanie_konta.py` | `test_account_deletion.py` | plik | `test_usuwanie_konta.py` — `architektura-home.md` |
| `tlumacz.py` | `translator.py` | plik | `tools/tlumacz.py` — `architektura-ai.md` |
| `tlumacz.spec.ts` | `translator.spec.ts` | plik | `tlumacz.spec.ts` — `plan-wykonawczy-ai.md` |
| `tlumaczenie.py` | `translation.py` | plik | `tworczy/tlumaczenie.py` — `architektura-agent-nexus.md` |
| `tozsamosc-usuniecia.json` | `identity-deletions.json` | plik | `mapy/tozsamosc-usuniecia.json` — `architektura-migracja.md` |
| `transkrypcja_proces.py` | `transcription_worker.py` | plik | `transkrypcja_proces.py` — `architektura-audio.md` |
| `trasy-zarezerwowane.json` | `reserved-routes.json` | plik | `trasy-zarezerwowane.json` — `architektura-witryna.md` |
| `trasy.json` | `routes.json` | plik | `trasy.json` — `architektura-tozsamosc.md` |
| `trasy.mjs` | `routes.mjs` | plik | `narzedzia/kontrola/trasy.mjs` — `architektura-witryna.md` |
| `tresc-prawna.json` | `legal-content.json` | plik | `tresc-prawna.json` — `solutions/13-r13.md` |
| `tresc.py` | `content.py` | plik | `portal/tresc.py` — `solutions/15-r15.md` |
| `tresci.js` | `content.js` | plik | `tresci.js` — `architektura-witryna.md` |
| `tresci.json` | `content.json` | plik | `tresci.json` — `solutions/15-r15.md` |
| `uczestnicy.yaml` | `participants.yaml` | plik | `uczestnicy.yaml` — `architektura-builder.md` |
| `Uklad.astro` | `Layout.astro` | plik | `Uklad.astro` — `plan-wykonawczy-witryna.md` |
| `uprawnienia.py` | `entitlements.py` | plik | `platnosci/uprawnienia.py` — `architektura-platnosci.md` |
| `ustaw-dns.py` | `set-dns.py` | plik | `ustaw-dns.py` — `plan-wykonawczy-migracja.md` |
| `ustawienia-home.json` | `home-settings.json` | plik | `ustawienia-home.json` — `architektura-migracja.md` |
| `usuniecie-konta.spec.ts` | `account-deletion.spec.ts` | plik | `repozytorium/testy-e2e/usuniecie-konta.spec.ts` — `architektura-agents.md` |
| `usuwanie_konta.py` | `account_deletion.py` | plik | `usuwanie_konta.py` — `architektura-platnosci.md` |
| `usuwanie_sync.py` | `sync_deletion.py` | plik | `kontrole/usuwanie_sync.py` — `architektura-tozsamosc.md` |
| `valkey-haslo` | `valkey-password` | plik | `<srod>/<id>/sekrety/valkey-haslo` — `architektura-platforma.md` |
| `vulture_wyjatki.py` | `vulture_allowlist.py` | plik | `vulture <pakiet> vulture_wyjatki.py --min-confidence 80` — `architektura-platforma.md` |
| `wartosci-ns341156.env` | `values-ns341156.env` | plik | `serwer/wartosci-ns341156.env` — `architektura-platforma.md` |
| `wersje-narzedzi.toml` | `config/tool-versions.toml` | plik | `wersje-narzedzi.toml` — `solutions/11-r11.md` |
| `wezwania.mjs` | `cta.mjs` | plik | `narzedzia/kontrola/wezwania.mjs` — `architektura-witryna.md` |
| `wiadomosci.json` | `messages.json` | plik | `wiadomosci.json` — `solutions/07-r07.md` |
| `widoki.py` | `views.py` | plik | `lejek/widoki.py` — `architektura-platnosci.md` |
| `wycinanie.py` | `cutout.py` | plik | `api/modules/wycinanie.py` — `architektura-ai.md` |
| `wycofane-nazwy.txt` | `retired-names.txt` | plik | `nexus-platform/contracts/wycofane-nazwy.txt` — `architektura-nexus.md` |
| `wydane.jsonl` | `published.jsonl` | plik | `wydane.jsonl` — `architektura-platforma.md` |
| `wydanie.sh` | `release.sh` | plik | `wydanie.sh` — `architektura-one.md` |
| `wydanie.yml` | `release.yml` | plik | `wydanie.yml` — `solutions/11-r11.md` |
| `wyjatki.yaml` | `exceptions.yaml` | plik | `izolacja-wyjatki.yaml` — `solutions/13-r13.md` |
| `WYLACZONE.toml` | `disabled.toml` | plik | `repozytorium/testy-e2e/WYLACZONE.toml` — `plan-wykonawczy-platforma.md` |
| `zagrozenia.md` | `threat-model.md` | plik | `docs/bezpieczenstwo/zagrozenia.md` — `solutions/13-r13.md` |
| `zainstaluj.py` | `install.py` | plik | `uslugi/zainstaluj.py` — `architektura-platforma.md` |
| `zaproszenie-i-dostep.spec.ts` | `invitation-and-access.spec.ts` | plik | `e2e/zaproszenie-i-dostep.spec.ts` — `plan-wykonawczy-workspace.md` |
| `zasada-oceny.md` | `evaluation-rule.md` | plik | `docs/lejek/zasada-oceny.md` — `solutions/14-r14.md` |
| `zasady.py` | `policies.py` | plik | `oidc/zasady.py` — `architektura-tozsamosc.md` |
| `zasoby.json` | `assets.json` | plik | `zasoby.json` — `architektura-studio.md` |
| `zasoby.py` | `assets.py` | plik | `tools/zasoby.py` — `architektura-builder.md` |
| `zaznaczanie.py` | `selection.py` | plik | `tools/zaznaczanie.py` — `architektura-ai.md` |
| `zaznaczenia.py` | `selections.py` | plik | `zaznaczenia.py` — `architektura-memory.md` |
| `zbuduj.sh` | `build.sh` | plik | `zbuduj.sh` — `architektura-platforma.md` |
| `zdarzenia.jsonl` | `events.jsonl` | plik | `rejestr/dziennik/zdarzenia.jsonl` — `architektura-platforma.md` |
| `zdarzenia.py` | `events.py` | plik | `migrations/nexus_migrations/zdarzenia.py` — `architektura-migracja.md` |
| `ZESTAWIENIE.md` | `comparison.md` | plik | `ZESTAWIENIE.md` — `architektura-witryna.md` |
| `zgodnosc_blokady.py` | `lockfile_consistency.py` | plik | `zgodnosc_blokady.py` — `architektura-platforma.md` |
| `zgody.json` | `consents.json` | plik | `zgody.json` — `architektura-memory.md` |
| `ZIMNY-START.md` | `cold-start.md` | plik | `ZIMNY-START.md` — `architektura-platforma.md` |
| `zimny-start.md` | `cold-start.md` | plik | `zimny-start.md` — `solutions/15-r15.md` |
| `zrodla.py` | `sources.py` | plik | `migrations/nexus_migrations/zrodla.py` — `architektura-migracja.md` |
| `zrzuty.mjs` | `screenshots.mjs` | plik | `narzedzia/porownanie/zrzuty.mjs` — `architektura-witryna.md` |
| `zz-nexus-hosty-wspolne.caddy` | `zz-nexus-shared-hosts.caddy` | plik | `zz-nexus-hosty-wspolne.caddy` — `architektura-platforma.md` |
| `inwentarz` | `inventory` | podpolecenie nexus-migrations | `nexus-migracje inwentarz` — `architektura-migracja.md` |
| `klienci-oidc` | `oidc-clients` | podpolecenie nexus-migrations | `nexus-migracje klienci-oidc --proba` — `plan-wykonawczy-migracja.md` |
| `okno` | `window` | podpolecenie nexus-migrations | `nexus-migracje okno <O> --sprawdz-warunki` — `solutions/10-r10.md` |
| `przekierowania generuj` | `redirects generate` | podpolecenie nexus-migrations | `nexus-migracje przekierowania generuj` — `architektura-migracja.md` |
| `przekierowania sprawdz` | `redirects check` | podpolecenie nexus-migrations | `nexus-migracje przekierowania sprawdz` — `architektura-witryna.md` |
| `syntetyczne` | `synthetic` | podpolecenie nexus-migrations | `nexus-migracje syntetyczne --wg raport-inwentarz.json` — `plan-wykonawczy-migracja.md` |
| `uzgodnij` | `reconcile` | podpolecenie nexus-migrations | `nexus-migracje uzgodnij` — `plan-wykonawczy-nexus.md` |
| `caddy renderuj` | `caddy render` | podpolecenie nexus-platform | `nexus-platform caddy renderuj` — `architektura-platforma.md` |
| `caddy wdroz` | `caddy deploy` | podpolecenie nexus-platform | `nexus-platform caddy wdroz --srodowisko <srod>` — `architektura-platforma.md` |
| `podglad haslo` | `preview password` | podpolecenie nexus-platform | `nexus-platform podglad haslo` — `architektura-platforma.md` |
| `pomoc-kontrola` | `help-check` | podpolecenie nexus-platform | `nexus-platform pomoc-kontrola docs/pomoc` — `solutions/15-r15.md` |
| `runbook-kontrola` | `runbook-check` | podpolecenie nexus-platform | `nexus-platform runbook-kontrola` — `solutions/15-r15.md` |
| `serwer sekrety rotuj` | `server secrets rotate` | podpolecenie nexus-platform | `nexus-platform serwer sekrety rotuj <id> valkey-haslo --srodowisko <srod>` — `architektura-platforma.md` |
| `serwer sekrety sprawdz` | `server secrets check` | podpolecenie nexus-platform | `serwer/sekrety.py: zaloz\\|rotuj\\|sprawdz <id> <nazwa>` — `architektura-platforma.md` |
| `serwer sekrety zaloz` | `server secrets create` | podpolecenie nexus-platform | `nexus-platform serwer sekrety zaloz\|rotuj` — `solutions/13-r13.md` |
| `uslugi migruj` | `services migrate` | podpolecenie nexus-platform | `nexus-platform uslugi migruj` — `architektura-platforma.md` |
| `uslugi port` | `services port` | podpolecenie nexus-platform | `nexus-platform uslugi port <id> --srodowisko <srod> --wewnetrzny` — `architektura-platforma.md` |
| `uslugi przelacz` | `services switch` | podpolecenie nexus-platform | `nexus-platform uslugi przelacz` — `architektura-platforma.md` |
| `uslugi renderuj` | `services render` | podpolecenie nexus-platform | `nexus-platform uslugi renderuj` — `solutions/15-r15.md` |
| `uslugi zainstaluj` | `services install` | podpolecenie nexus-platform | `nexus-platform uslugi zainstaluj` — `plan-wykonawczy-agents.md` |
| `akceptacja` | `approve` | podpolecenie nexus-releases | `nexus-wydania akceptacja website` — `architektura-platforma.md` |
| `artefakt zbuduj` | `artifact build` | podpolecenie nexus-releases | `nexus-wydania artefakt zbuduj` — `solutions/11-r11.md` |
| `bramka` (podpolecenie) | `gate` | podpolecenie nexus-releases | `nexus-wydania bramka --profil premium` — `plan-wykonawczy-agent-nexus.md` |
| `bramka bezpieczenstwo-kontrakty` | `gate security-contracts` | podpolecenie nexus-releases | `nexus-wydania bramka bezpieczenstwo-kontrakty` — `solutions/13-r13.md` |
| `bramka free-bez-ai` | `gate free-without-ai` | podpolecenie nexus-releases | `nexus-wydania bramka free-bez-ai` — `architektura-platforma.md` |
| `cofnij` | `rollback` | podpolecenie nexus-releases | `nexus-wydania ekosystem cofnij --skladnik website` — `architektura-witryna.md` |
| `ekosystem aktualizuj` | `ecosystem update` | podpolecenie nexus-releases | `nexus-wydania ekosystem aktualizuj` — `plan-wykonawczy-studio.md` |
| `ekosystem cofnij` | `ecosystem rollback` | podpolecenie nexus-releases | `nexus-wydania ekosystem cofnij` — `architektura-platforma.md` |
| `ekosystem oczekiwania` | `ecosystem expectations` | podpolecenie nexus-releases | `nexus-wydania ekosystem oczekiwania` — `architektura-platforma.md` |
| `ekosystem promuj` | `ecosystem promote` | podpolecenie nexus-releases | `nexus-wydania ekosystem promuj` — `architektura-platforma.md` |
| `ekosystem przedsionek` | `ecosystem stage` | podpolecenie nexus-releases | `nexus-wydania ekosystem przedsionek` — `plan-wykonawczy-chat.md` |
| `ekosystem rejestr aplikacje` | `ecosystem registry apps` | podpolecenie nexus-releases | `nexus-wydania ekosystem rejestr aplikacje` — `architektura-platforma.md` |
| `ekosystem rejestr rozszerzenia` | `ecosystem registry extensions` | podpolecenie nexus-releases | `nexus-wydania ekosystem rejestr rozszerzenia` — `architektura-platforma.md` |
| `ekosystem sprawdz` | `ecosystem check` | podpolecenie nexus-releases | `nexus-wydania ekosystem sprawdz` — `architektura-platforma.md` |
| `ekosystem test` | `ecosystem test` | podpolecenie nexus-releases | `nexus-wydania ekosystem test` — `architektura-platforma.md` |
| `ekosystem zloz` | `ecosystem assemble` | podpolecenie nexus-releases | `nexus-wydania ekosystem zloz` — `architektura-platforma.md` |
| `ekrany pokaz` | `screens show` | podpolecenie nexus-releases | `nexus-wydania ekrany pokaz` — `plan-wykonawczy-platforma.md` |
| `migruj` | `migrate` | podpolecenie nexus-releases | `nexus-wydania migruj <id> --srodowisko produkcja --faza data` — `architektura-platforma.md` |
| `pakiet aktualizuj` | `package update` | podpolecenie nexus-releases | `nexus-wydania pakiet aktualizuj <nazwa> <wersja>` — `architektura-platforma.md` |
| `pakiet indeksuj` | `package index` | podpolecenie nexus-releases | `nexus-wydania pakiet indeksuj` — `architektura-platforma.md` |
| `pakiet proba` | `package trial` | podpolecenie nexus-releases | `nexus-wydania pakiet proba <id>` — `architektura-platforma.md` |
| `pakiet sprawdz-wersje` | `package check-versions` | podpolecenie nexus-releases | `nexus-wydania pakiet sprawdz-wersje` — `architektura-platforma.md` |
| `podglad` | `preview` | podpolecenie nexus-releases | `wydania/{uklad,zbuduj,wypchnij,cofnij,wersje,sprzataj,podglad,kontrola}.sh` — `architektura-witryna.md` |
| `promuj` | `promote` | podpolecenie nexus-releases | `nexus-wydania promuj` — `architektura-platforma.md` |
| `przedsionek` (podpolecenie) | `stage` | podpolecenie nexus-releases | `nexus-wydania przedsionek` — `architektura-platforma.md` |
| `przyjmij` | `accept` | podpolecenie nexus-releases | `nexus-wydania przyjmij` — `architektura-platforma.md` |
| `repozytorium aktualizuj-szablon` | `repository update-template` | podpolecenie nexus-releases | `nexus-wydania repozytorium aktualizuj-szablon` — `architektura-platforma.md` |
| `repozytorium rozmiar` | `repository size` | podpolecenie nexus-releases | `nexus-wydania repozytorium rozmiar` — `architektura-nexus.md` |
| `repozytorium sprawdz` | `repository check` | podpolecenie nexus-releases | `nexus-wydania repozytorium sprawdz` — `architektura-platforma.md` |
| `repozytorium zaloz` | `repository create` | podpolecenie nexus-releases | `nexus-wydania repozytorium zaloz` — `plan-wykonawczy-cloud.md` |
| `sprzataj` | `prune` | podpolecenie nexus-releases | `nexus-wydania sprzataj` — `solutions/15-r15.md` |
| `wersje` (podpolecenie) | `versions` | podpolecenie nexus-releases | `nexus-wydania wersje <id>` — `architektura-nexus.md` |
| `wewnetrzna cofnij` | `internal rollback` | podpolecenie nexus-releases | `nexus-wydania wewnetrzna cofnij <id> [N]` — `architektura-platforma.md` |
| `adres` (pomoc) | `slug` | pole JSON | `adres` — `plan-wykonawczy-witryna.md` |
| `bez_hasla_przedsionka` | `no_staging_password` | pole JSON | `{sciezka, cel, limit_tresci, websocket, bez_hasla_przedsionka}` — `architektura-platforma.md` |
| `bledy` | `errors` | pole JSON | `"podsumowanie":{"ok","ostrzezenia","bledy"}` — `architektura-platforma.md` |
| `cel` | `target` | pole JSON | `cel: plik` — `plan-wykonawczy-witryna.md` |
| `czas_ms` | `duration_ms` | pole JSON | `{"skladnik","usluga","wersja","srodowisko","tryb","start","czas_ms","kontrole":[…]}` — `architektura-platforma.md` |
| `dane_trwale` | `persistent_data` | pole JSON | `dane_trwale` — `architektura-platforma.md` |
| `decyzja_wlasciciela` | `owner_decision` | pole JSON | `decyzja_wlasciciela` — `architektura-platforma.md` |
| `domyslna` | `default` | pole JSON | `domyslna` — `architektura-witryna.md` |
| `hosty` | `hosts` | pole JSON | `hosty` — `architektura-platforma.md` |
| `id_kodu` | `code_id` | pole JSON | `id_kodu` — `architektura-platforma.md` |
| `kategorie_danych` | `data_categories` | pole JSON | `kategorie_danych` — `solutions/13-r13.md` |
| `kategorie_osob` | `data_subject_categories` | pole JSON | `kategorie_osob` — `solutions/13-r13.md` |
| `kolejka` | `queue` | pole JSON | `[{"kolejka": "stripe-webhooks", "oczekujace", "w_toku", "nieudane", "najstarszy_s"}]` — `architektura-platnosci.md` |
| `kolejki` | `queues` | pole JSON | `"kolejki": [nazwy]` — `architektura-platforma.md` |
| `kolejnosc` | `order` | pole JSON | `"kontrole":[{"nazwa","ok","ostrzezenie","rodzaj","kolejnosc","czas_ms","szczegoly","proces"}]` — `architektura-platforma.md` |
| `komunikat` | `message` | pole JSON | `{"kod":"wymagana_usluga_nexus","zakup_url","komunikat"}` — `architektura-platnosci.md` |
| `konta` | `accounts` | pole JSON | `"porty": {...}, "konta": {...}, "postgres": {...}` — `architektura-platforma.md` |
| `kontrole` | `checks` | pole JSON | `kontrole/` — `solutions/12-r12.md` |
| `limit_tresci` | `body_limit` | pole JSON | `{sciezka, cel, limit_tresci, websocket, bez_hasla_przedsionka}` — `architektura-platforma.md` |
| `limity` | `limits` | pole JSON | `limity` — `solutions/14-r14.md` |
| `najstarszy_s` | `oldest_s` | pole JSON | `[{"kolejka", "oczekujace", "w_toku", "nieudane", "najstarszy_s"}]` — `architektura-platforma.md` |
| `nazwa` | `name` | pole JSON | `nazwa` — `architektura-migracja.md` |
| `nieudane` | `failed` | pole JSON | `[{"kolejka", "oczekujace", "w_toku", "nieudane", "najstarszy_s"}]` — `architektura-platforma.md` |
| `obowiazuje_od` | `effective_from` | pole JSON | `obowiazuje_od` — `solutions/13-r13.md` |
| `oczekujace` | `pending` | pole JSON | `oczekujace` — `architektura-calendar.md` |
| `odrzuc` | `deny` | pole JSON | `odrzuc` — `architektura-platforma.md` |
| `osierocone` | `orphaned` | pole JSON | `; osierocone ` — `solutions/03-r03.md` |
| `ostrzezenia` | `warnings` | pole JSON | `"podsumowanie":{"ok","ostrzezenia","bledy"}` — `architektura-platforma.md` |
| `pierwsza_linia` | `first_line` | pole JSON | `pierwsza_linia` — `solutions/15-r15.md` |
| `podsumowanie` | `summary` | pole JSON | `"podsumowanie":{"ok","ostrzezenia","bledy"}` — `architektura-platforma.md` |
| `pominiete` | `skipped` | pole JSON | `pominiete` — `architektura-platnosci.md` |
| `pomoc_co_zrobic` | `help_action` | pole JSON | `pomoc_co_zrobic` — `solutions/15-r15.md` |
| `pomoc_tytul` | `help_title` | pole JSON | `pomoc_tytul` — `solutions/15-r15.md` |
| `port_dodatkowy` | `extra_port` | pole JSON | `"role": [{"nazwa", "typ", "port_dodatkowy", "limity"}]` — `architektura-platforma.md` |
| `porty` | `ports` | pole JSON | `"porty": {...}, "konta": {...}, "postgres": {...}` — `architektura-platforma.md` |
| `powiazane` | `related` | pole JSON | `powiazane` — `solutions/15-r15.md` |
| `poziom` | `level` | pole JSON | `poziom` — `architektura-platforma.md` |
| `proces` | `process` | pole JSON | `"kontrole":[{"nazwa","ok","ostrzezenie","rodzaj","kolejnosc","czas_ms","szczegoly","proces"}]` — `architektura-platforma.md` |
| `przekazanie_poza_eog` | `transfer_outside_eea` | pole JSON | `przekazanie_poza_eog` — `solutions/13-r13.md` |
| `repozytorium` | `repository` | pole JSON | `nexus-wydania repozytorium sprawdz` — `architektura-platforma.md` |
| `role` | `roles` | pole JSON | `role` — `architektura-workspace.md` |
| `rozbieznosci` | `discrepancies` | pole JSON | `rozbieznosci` — `architektura-migracja.md` |
| `sciezka` | `path` | pole JSON | `sciezka` — `architektura-migracja.md` |
| `sha256_mapy_pokrycia` | `coverage_map_sha256` | pole JSON | `sha256_mapy_pokrycia` — `architektura-platforma.md` |
| `sha256_zestawienia` | `comparison_sha256` | pole JSON | `sha256_zestawienia` — `architektura-platforma.md` |
| `sumy` | `checksums` | pole JSON | `sumy` — `architektura-migracja.md` |
| `trasy` | `routes` | pole JSON | `"caddy": {"hosty", "trasy", "odrzuc", "domyslna", "pliki", "trasy_zarezerwowane"}` — `architektura-platforma.md` |
| `trasy_zarezerwowane` | `reserved_routes` | pole JSON | `trasy_zarezerwowane` — `architektura-platforma.md` |
| `tresc_md` | `body_md` | pole JSON | `tresc_md` — `solutions/15-r15.md` |
| `typ` | `type` | pole JSON | `"role": [{"nazwa", "typ": "api\|worker\|timer\|oneshot", "port_dodatkowy"}]` — `architektura-platforma.md` |
| `usluga` | `service` | pole JSON | `{"skladnik","usluga","wersja","srodowisko","tryb","start","czas_ms",…}` — `architektura-platforma.md` |
| `w_toku` | `in_progress` | pole JSON | `w_toku` — `plan-wykonawczy-nexus.md` |
| `wersja` | `version` | pole JSON | `{"skladnik","usluga","wersja","srodowisko","tryb",…}` — `architektura-platforma.md` |
| `zapisal` | `recorded_by` | pole JSON | `zapisal` — `architektura-platforma.md` |
| `zgodnosc_licznosci_procent` | `count_match_percent` | pole JSON | `zgodnosc_licznosci_procent = 100` — `architektura-migracja.md` |
| `zrodla_migracji` | `migration_sources` | pole JSON | `zrodla_migracji` — `architektura-platforma.md` |
| `zrodlo` | `source` | pole JSON | `zrodlo` — `architektura-migracja.md` |
| `component = "tozsamosc"` | `component = "identity"` | pole TOML | `component = "tozsamosc" (nexus-release.toml)` — `architektura-platforma.md` |
| `nexus-migracje` | `nexus-migrations` | polecenie CLI | `nexus-migracje` — `architektura-migracja.md` |
| `nexus-platform podglad` | `nexus-platform preview` | polecenie CLI | `nexus-platform podglad haslo` — `architektura-platforma.md` |
| `nexus-platform serwer` | `nexus-platform server` | polecenie CLI | `nexus-platform serwer/sekrety.py` — `architektura-nexus.md` |
| `nexus-platform uslugi` | `nexus-platform services` | polecenie CLI | `nexus-platform uslugi migruj` — `architektura-platforma.md` |
| `nexus-wydania` | `nexus-releases` | polecenie CLI | `nexus-wydania` — `architektura-platforma.md` |
| `-kontrola` | `-check` | przyrostek nazwy | `nexus-doctor --kontrola sekrety` — `plan-wykonawczy-platforma.md` |
| `-migracje` | `-migrations` | przyrostek nazwy | `-migracje` — `architektura-calendar.md` |
| `-poprzednie` | `-previous` | przyrostek nazwy | `*-poprzednie/1…5` — `architektura-platforma.md` |
| `_przedsionek` | `_staging` | przyrostek nazwy | `nexus_<id>_przedsionek` — `architektura-platforma.md` |
| `-przedsionek` (jednostka) | `-staging` | przyrostek nazwy | `-przedsionek` — `architektura-platforma.md` |
| `-retencja` | `-retention` | przyrostek nazwy | `danaco-nexus-<id>-retencja` — `solutions/13-r13.md` |
| `.szablon` | `.template` | przyrostek nazwy | `danaco-nexus-chmura-cron.{service,timer}.szablon` — `architektura-cloud.md` |
| `nexus_<id>_przedsionek_app` | `nexus_<id>_staging_app` | rola PostgreSQL | `nexus_<id>_przedsionek_app` — `architektura-nexus.md` |
| `nexus_<id>_przedsionek_migrator` | `nexus_<id>_staging_migrator` | rola PostgreSQL | `nexus_<id>_przedsionek_migrator` — `architektura-nexus.md` |
| `danaco-nexus-rejestr-usun` | `danaco-nexus-releases-remove` | skrypt w /usr/local/sbin | `danaco-nexus-rejestr-usun` — `architektura-platforma.md` |
| `danaco-nexus-rejestr-utrwal` | `danaco-nexus-releases-seal` | skrypt w /usr/local/sbin | `danaco-nexus-rejestr-utrwal` — `architektura-platforma.md` |
| `danaco-nexus-runner-zarejestruj` | `danaco-nexus-runner-register` | skrypt w /usr/local/sbin | `danaco-nexus-runner-zarejestruj` — `architektura-platforma.md` |
| `ADRES_EMAIL` | `EMAIL_ADDRESS` | stała w kodzie | `ADRES_EMAIL` — `solutions/12-r12.md` |
| `BEZCZYNNOSC` | `IDLE_TIMEOUT` | stała w kodzie | `BEZCZYNNOSC` — `architektura-tozsamosc.md` |
| `BEZPIECZNY_GIT` | `SAFE_GIT` | stała w kodzie | `BEZPIECZNY_GIT` — `architektura-workspace.md` |
| `DOZWOLONE_PROGRAMY` | `ALLOWED_PROGRAMS` | stała w kodzie | `DOZWOLONE_PROGRAMY` — `architektura-workspace.md` |
| `ELEMENTY_W_WYNIKU` | `ITEMS_PER_RESULT` | stała w kodzie | `ELEMENTY_W_WYNIKU` — `architektura-agents.md` |
| `ETC_DOZWOLONE` | `ALLOWED_ETC_PATHS` | stała w kodzie | `ETC_DOZWOLONE` — `solutions/13-r13.md` |
| `INLINE_ZABRONIONE` | `INLINE_FORBIDDEN` | stała w kodzie | `INLINE_ZABRONIONE` — `architektura-cloud.md` |
| `KATALOG_KONT` | `ACCOUNTS_DIR` | stała w kodzie | `KATALOG_KONT` — `architektura-cloud.md` |
| `KATALOGI_CIEZKIE` | `HEAVY_DIRS` | stała w kodzie | `KATALOGI_CIEZKIE` — `architektura-agent-nexus.md` |
| `KOLEKCJA_BADAN` | `RESEARCH_COLLECTION` | stała w kodzie | `KOLEKCJA_BADAN` — `architektura-ai.md` |
| `KOSZT_NARZEDZI` | `TOOL_COSTS` | stała w kodzie | `KOSZT_NARZEDZI` — `architektura-platnosci.md` |
| `KREDYTY_ZA_ZLOTOWKE` | `CREDITS_PER_PLN` | stała w kodzie | `KREDYTY_ZA_ZLOTOWKE = 30` — `solutions/03-r03.md` |
| `LIMIT_AGENTOW` | `AGENT_LIMIT` | stała w kodzie | `LIMIT_AGENTOW` — `architektura-agents.md` |
| `LIMIT_OPISOW_MCP` | `MCP_DESCRIPTION_LIMIT` | stała w kodzie | `LIMIT_OPISOW_MCP = 16_000` — `architektura-agent-nexus.md` |
| `NARZEDZIA_ZAPISU_WIEDZY` | `KNOWLEDGE_WRITE_TOOLS` | stała w kodzie | `NARZEDZIA_ZAPISU_WIEDZY` — `architektura-memory.md` |
| `NAZWY_PRESETOW` | `PRESET_NAMES` | stała w kodzie | `NAZWY_PRESETOW` — `architektura-builder.md` |
| `ODMOWA_WIEDZY` | `KNOWLEDGE_REFUSAL` | stała w kodzie | `ODMOWA_WIEDZY` — `architektura-memory.md` |
| `POLA` | `FIELDS` | stała w kodzie | `POLA` — `architektura-home.md` |
| `POSTEP` | `PROGRESS` | stała w kodzie | `POSTEP` — `architektura-agent-nexus.md` |
| `PROFIL_KOD` | `CODE_PROFILE` | stała w kodzie | `PROFIL_KOD` — `architektura-workspace.md` |
| `PROG_ZLECENIA` | `TASK_THRESHOLD` | stała w kodzie | `PROG_ZLECENIA` — `architektura-agents.md` |
| `PROMPT_ZMIANY_KONTA` | `ACCOUNT_SWITCH_PROMPT` | stała w kodzie | `PROMPT_ZMIANY_KONTA` — `architektura-agent-nexus.md` |
| `SEKRETY_NAZWY` | `SECRET_NAMES` | stała w kodzie | `SEKRETY_NAZWY` — `architektura-agent-nexus.md` |
| `SRODOWISKA_CIEZKIE` | `HEAVY_ENVIRONMENTS` | stała w kodzie | `SRODOWISKA_CIEZKIE` — `architektura-agent-nexus.md` |
| `TRYBY` | `MODES` | stała w kodzie | `TRYBY` — `architektura-agents.md` |
| `TTL_DOSTEPU` | `ACCESS_TTL` | stała w kodzie | `TTL_DOSTEPU` — `architektura-platnosci.md` |
| `TTL_KODU` | `CODE_TTL` | stała w kodzie | `TTL_KODU` — `solutions/01-r01.md` |
| `TTL_ODSWIEZANIA` | `REFRESH_TTL` | stała w kodzie | `TTL_ODSWIEZANIA` — `solutions/01-r01.md` |
| `ZIP_MAX_BAJTOW` | `ZIP_MAX_BYTES` | stała w kodzie | `ZIP_MAX_BAJTOW` — `architektura-cloud.md` |
| `ZIP_MAX_POZYCJI` | `ZIP_MAX_ENTRIES` | stała w kodzie | `ZIP_MAX_POZYCJI` — `architektura-cloud.md` |
| `ZMIENNE_DOZWOLONE` | `ALLOWED_ENV_VARS` | stała w kodzie | `ZMIENNE_DOZWOLONE` — `architektura-agent-nexus.md` |
| `ZRODLO_NEXUS_ONE` | `NEXUS_ONE_SOURCE` | stała w kodzie | `ZRODLO_NEXUS_ONE` — `architektura-agent-nexus.md` |
| `lektor-lekkie` | `voiceover-light` | środowisko Pythona | `python-lektor-lekkie` — `architektura-agent-nexus.md` |
| `lektor-omnivoice` | `voiceover-omnivoice` | środowisko Pythona | `lektor-omnivoice` — `architektura-agent-nexus.md` |
| `python-lektor-*` | `python-voiceover-*` | środowisko Pythona | `python-lektor-*` — `architektura-agent-nexus.md` |
| `python-mowa` | `python-speech` | środowisko Pythona | `python-mowa` — `architektura-agent-nexus.md` |
| `mapowania` | `mappings` | tabela | `mapowania` — `plan-wykonawczy-migracja.md` |
| `okna` | `windows` | tabela | `okna` — `architektura-migracja.md` |
| `przebiegi` | `runs` | tabela | `przebiegi` — `solutions/10-r10.md` |
| `punkty_cofniecia` | `restore_points` | tabela | `punkty_cofniecia` — `solutions/10-r10.md` |
| `blad` | `error` | wartość wyliczeniowa | `blad` — `architektura-mail.md` |
| `ciezka` | `heavy` | wartość wyliczeniowa | `/health/ready?rodzaj=ciezka` — `solutions/04-r04.md` |
| `cofniecie` | `rollback` | wartość wyliczeniowa | `cofniecie` — `architektura-platforma.md` |
| `lekka` | `light` | wartość wyliczeniowa | `/health/ready?rodzaj=lekka` — `architektura-platforma.md` |
| `nad_limitem` | `over_limit` | wartość wyliczeniowa | `nad_limitem` — `architektura-migracja.md` |
| `niezgodny` | `mismatch` | wartość wyliczeniowa | `niezgodny` — `architektura-migracja.md` |
| `oczekuje_na_uzytkownika` | `waiting_on_user` | wartość wyliczeniowa | `oczekuje_na_uzytkownika` — `solutions/15-r15.md` |
| `prace_serwisowe` | `maintenance` | wartość wyliczeniowa | `prace_serwisowe` — `solutions/15-r15.md` |
| `proba` | `dry_run` | wartość wyliczeniowa | `proba` — `architektura-migracja.md` |
| `w_trakcie` | `in_progress` | wartość wyliczeniowa | `w_trakcie` — `solutions/15-r15.md` |
| `wspolny:<nazwa>` | `shared:<name>` | wartość wyliczeniowa | `wspolny:<nazwa>` — `architektura-platforma.md` |
| `wykonaj` | `execute` | wartość wyliczeniowa | `wykonaj` — `architektura-migracja.md` |
| `zgodny` | `match` | wartość wyliczeniowa | `zgodny` — `architektura-migracja.md` |
| `kasa_otwarta` | `checkout_opened` | zdarzenie lejka | `kasa_otwarta` — `solutions/14-r14.md` |
| `plany_obejrzane` | `plans_viewed` | zdarzenie lejka | `plany_obejrzane` — `solutions/14-r14.md` |
| `platnosc_udana` | `payment_succeeded` | zdarzenie lejka | `platnosc_udana` — `solutions/14-r14.md` |
| `NEXUS_BILLING_ENVIRONMENT=przedsionek` | `NEXUS_BILLING_ENVIRONMENT=staging` | zmienna środowiska | `NEXUS_BILLING_ENVIRONMENT=przedsionek` — `plan-wykonawczy-platnosci.md` |
| `NEXUS_BRAMKA_PELNA_CO_H` | `NEXUS_FULL_GATE_INTERVAL_H` | zmienna środowiska | `NEXUS_BRAMKA_PELNA_CO_H` — `architektura-platforma.md` |
| `NEXUS_KREDYT_1K_WEJSCIE` | `NEXUS_CREDITS_PER_1K_INPUT` | zmienna środowiska | `NEXUS_KREDYT_1K_WEJSCIE` — `solutions/14-r14.md` |
| `NEXUS_KREDYTY_ZDALNE` | `NEXUS_REMOTE_CREDITS` | zmienna środowiska | `NEXUS_KREDYTY_ZDALNE=1` — `solutions/03-r03.md` |
| `NEXUS_MIN_OBSERWACJA_MIN` | `NEXUS_MIN_OBSERVATION_MIN` | zmienna środowiska | `NEXUS_MIN_OBSERWACJA_MIN` — `plan-wykonawczy-one.md` |
| `NEXUS_OIDC_WYSTAWCA` | `NEXUS_OIDC_ISSUER` | zmienna środowiska | `NEXUS_OIDC_WYSTAWCA` — `architektura-tozsamosc.md` |
| `NEXUS_PIASKOWNICA_SIEC` | `NEXUS_SANDBOX_NETWORK` | zmienna środowiska | `NEXUS_PIASKOWNICA_SIEC=host` — `architektura-agent-nexus.md` |
| `NEXUS_PLATNOSCI_CENY` | `NEXUS_BILLING_PRICES` | zmienna środowiska | `NEXUS_PLATNOSCI_CENY` — `architektura-platnosci.md` |
| `NEXUS_PLATNOSCI_KWOTY` | `NEXUS_BILLING_AMOUNTS` | zmienna środowiska | `NEXUS_PLATNOSCI_KWOTY` — `architektura-platnosci.md` |
| `NEXUS_POBIERANIE_Z_WYDANIA` | `NEXUS_DOWNLOADS_FROM_RELEASE` | zmienna środowiska | `NEXUS_POBIERANIE_Z_WYDANIA` — `architektura-platforma.md` |
| `NEXUS_POSREDNIK_PORTY` | `NEXUS_PROXY_PORTS` | zmienna środowiska | `NEXUS_POSREDNIK_PORTY` — `architektura-agent-nexus.md` |
| `NEXUS_PROMOCJA_CZEKAJ_S` | `NEXUS_PROMOTION_WAIT_S` | zmienna środowiska | `NEXUS_PROMOCJA_CZEKAJ_S` — `architektura-platforma.md` |
| `NEXUS_PULAP_PRZEBIEGU` | `NEXUS_RUN_CREDIT_CAP` | zmienna środowiska | `NEXUS_PULAP_PRZEBIEGU` — `architektura-platnosci.md` |
| `NEXUS_REJESTR_DIR` | `NEXUS_RELEASES_DIR` | zmienna środowiska | `NEXUS_REJESTR_DIR` — `plan-wykonawczy-platforma.md` |
| `NEXUS_SKRZYNKI_KONTA` | `NEXUS_MAILBOXES_PER_ACCOUNT` | zmienna środowiska | `NEXUS_SKRZYNKI_KONTA` — `plan-wykonawczy-mail.md` |
| `NEXUS_SRODOWISKA_DIR` | `NEXUS_ENVIRONMENTS_DIR` | zmienna środowiska | `NEXUS_SRODOWISKA_DIR` — `architektura-platforma.md` |
| `NEXUS_SRODOWISKO` | `NEXUS_ENVIRONMENT` | zmienna środowiska | `NEXUS_SRODOWISKO` — `solutions/04-r04.md` |
| `NEXUS_STRONY_KARENCJA_DNI` | `NEXUS_SITES_GRACE_DAYS` | zmienna środowiska | `NEXUS_STRONY_KARENCJA_DNI` — `architektura-builder.md` |
| `NEXUS_STRONY_LIMITY` | `NEXUS_SITES_LIMITS` | zmienna środowiska | `NEXUS_STRONY_LIMITY` — `architektura-builder.md` |
| `NEXUS_TWORCZY_SITE_MAX_MB` | `NEXUS_CREATIVE_SITE_MAX_MB` | zmienna środowiska | `NEXUS_TWORCZY_SITE_MAX_MB` — `architektura-builder.md` |
| `NEXUS_WERSJA` | `NEXUS_VERSION` | zmienna środowiska | `Environment=NEXUS_WERSJA=<w>` — `architektura-platforma.md` |
| `NEXUS_WYMAGAJ_PIASKOWNICY` | `NEXUS_REQUIRE_SANDBOX` | zmienna środowiska | `NEXUS_WYMAGAJ_PIASKOWNICY=1` — `plan-wykonawczy-agent-nexus.md` |

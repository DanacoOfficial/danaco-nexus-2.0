<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0013-security-and-gdpr.md -->
<!-- Responsibility:   Documents 0013-security-and-gdpr.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Bezpieczeństwo i RODO ekosystemu Nexus

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Temat | Bezpieczeństwo i RODO całego ekosystemu |
| Klasa dokumentu | rozwiązanie przekrojowe portfolio Nexus |
| Zlecenie | `docs/architecture/product-vision.md` (właściciel, 2026-10-03) |
| Podstawa | `docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”, rozdziały „Cykl życia konta”, „Kontrakty wspólne”, „Bezpieczeństwo i RODO”, podrozdziały załącznika „Kontrakty wspólne — treść pełna” od „Katalog typów błędów (RFC 9457)” do „Usunięcie konta i eksport danych”, załącznik „Mapa błędów audytu 06 na składniki i kroki”; `docs/architecture/platform.md` (rozdziały „Konwencje (wiążące dla 26 składników)”, „Sekrety: miejsca i rotacja”, „Wspólna kontrola jakości”); `docs/architecture/identity.md` (A.8); `docs/architecture/agent-nexus.md`; plan wykonawczy `overview` (poza repozytorium) (kamienie „wejście Premium do produkcji wewnętrznej” i „sprzedaż Premium”, kryterium „Bezpieczeństwo”) |
| Stan kodu źródłowego | kod Nexusa AI 1.0 `main` `1166b63a`; `materialy/audyt/06-audyt-2026-10-03/` (`AUDYT.md`, `PLAN-NAPRAWY.md`) — tylko odczyt |
| Data | 2026-10-04 |
| Hierarchia przy sprzeczności | `docs/architecture/product-vision.md` — rozstrzygnięcia wiążące 2026-10-04 — `docs/architecture/overview.md` — ten dokument — pliki składników |

## Spis treści

0. Ustalenia wiążące zastosowane w tym dokumencie
1. Cel, zakres i stan wyjściowy
2. Decyzje projektowe
3. Granice zaufania
4. Model zagrożeń STRIDE
5. OWASP ASVS 5.0 poziom 2
6. Izolacja kont (404 zamiast 403)
7. Piaskownica agenta i izolacja kodu obcego
8. `audit_log` działań nieodwracalnych
9. Retencja danych
10. Usunięcie konta we wszystkich aplikacjach — jedna procedura
11. Eksport danych
12. Obowiązek informacyjny o dostawcy modelu
13. Rejestr czynności przetwarzania i dokumenty prawne
14. Skany w CI i na przedsionkach
15. Sekrety
16. Klony głosu, licencje modeli, oznaczanie treści AI
17. Naprawy z audytu 06
18. Wpływ na aplikacje i usługi
19. Kroki wdrożenia, nakład i kolejność
20. Ryzyka i blokady zewnętrzne
21. Sprawy do decyzji właściciela
22. Rejestr decyzji
23. Zmiany wymagane w innych dokumentach

---

## 0. Ustalenia wiążące zastosowane w tym dokumencie

Dokument stosuje rozstrzygnięcia wiążące z 2026-10-04 i kontrakty `docs/architecture/overview.md`, załącznika „Kontrakty wspólne — treść pełna”; nazwy wycofane wymienia wyłącznie `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu”.

| Sprawa | Wersja obowiązująca w tym dokumencie |
|---|---|
| Usunięcie konta u odbiorcy | zdarzenie `identity.account.deleted` z szyny zdarzeń (rozstrzygnięcie „Wspólne dane i synchronizacja”; grupa `<id>.events`) = żądanie usunięcia; odbiorca usuwa i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` z `result=deleted` (rozstrzygnięcie „Usunięcie konta”, `docs/architecture/overview.md`, podrozdział „Usunięcie konta i eksport danych”) |
| Koniec procedury | `identity.account.purged`; wykonanie u odbiorcy widać w `deletion_receipts`, wpisie `audit_log` `account.purged` i metryce `nexus_<id>_account_purges_total` |
| Zatrzymanie przebiegów | `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` i `POST /api/agents/v1/internal/accounts/{sub}/stop-runs` |
| Eksport | `POST /api/identity/v1/me/exports` — `identity.account.export_requested` — `PUT /api/identity/v1/internal/exports/{export_id}/parts/{skladnik}` (`Repr-Digest`, termin 72 h) — `identity.account.export_ready`; Nexus Home jest ekranem (rozstrzygnięcie „Eksport danych”) |
| Trasy | `/api/<id>/v1/…`, `/api/<id>/v1/internal/…` (port `+1`), `/health/live`, `/health/ready` (rozstrzygnięcia „Prefiks tras” i „Kontrola stanu i metryki”) |
| Zakresy | usługi: `nexus.<id>.internal` + lista `x-nexus-clients`; delegowane: `nexus.<id>.<czynność>` (rozstrzygnięcie „Tokeny”) |
| Kody błędów | problem+json RFC 9457 z podrozdziału „Katalog typów błędów (RFC 9457)”: `nie-znaleziono` 404, `wymagana-zgoda` 403, `brak-uprawnien` 403 (`reason`: `scope`, `csrf`, `client_not_allowed`, `operator_role`), `wymagane-logowanie` 401 (`reason=reauthentication`), `konto-nieaktywne` 401, `wymagany-premium` 402 |
| Świeże uwierzytelnienie | `auth_time` ≤ 600 s (`docs/architecture/overview.md`, rozdział „Ustalenia”) |
| Działania nieodwracalne agenta | `agent.interactions` z `kind='approval'`, trasa `POST /api/agent/v1/runs/{run_id}/interactions/{interaction_id}`; wpisy `audit_log` `interaction.approved` / `interaction.rejected` |
| Biblioteki wspólne | kody i problem+json w `nexus-api-contracts` / `@nexus/api-contracts`; funkcje bezpieczeństwa w pakiecie `nexus-security` / `@nexus/security` z `nexus-platform` (decyzja „Funkcje bezpieczeństwa w osobnym pakiecie `nexus-security`”) |
| Numeracja audytu 06 | numer 1–62 z tabeli werdyktów `PLAN-NAPRAWY.md` (mapa `docs/architecture/overview.md`, załącznik „Mapa błędów audytu 06 na składniki i kroki”) |
| Porty, konta, bazy | `9200 + 10·n`; konta `nexus-<id>[-test\|-przedsionek]`; role `nexus_<id>_app`, `_migrator`, `_maintenance` (rozstrzygnięcia „Porty” i „Środowiska”) |

---

## 1. Cel, zakres i stan wyjściowy

### 1.1 Cel

Jeden model bezpieczeństwa i ochrony danych dla 26 składników, egzekwowany maszynowo: w kontroli jakości każdego repozytorium, w budowie głównej, w kontrolach `nexus-doctor` i w E2E przedsionka ekosystemu. Ten dokument nie buduje funkcji składników — wyznacza wymagania i kryteria ukończenia ich kroków, a sam wnosi wyłącznie część wspólną (biblioteka, szablon skanów, magazyn `audit_log`, testy kontraktowe, dokumenty prawne, rejestr czynności).

### 1.2 Zakres

| Obszar | Rozdział | Właściciel wykonania |
|---|---|---|
| model zagrożeń STRIDE, ASVS L2 | „Model zagrożeń STRIDE”, „OWASP ASVS 5.0 poziom 2” | każdy składnik (plik `docs/bezpieczenstwo/*` w repozytorium) |
| izolacja kont | „Izolacja kont (404 zamiast 403)” | biblioteka `nexus-security` (`platforma`), test kontraktowy w kontroli jakości każdego API |
| piaskownica agenta (bwrap, jednostki przejściowe) | „Piaskownica agenta i izolacja kodu obcego” | `agent-nexus` (kod), `workspace` (użycie biblioteki), `builder` (instancje) |
| `audit_log` | „`audit_log` działań nieodwracalnych” | każdy składnik (wpis lokalny), `platforma` (magazyn centralny) |
| retencja, usunięcie konta, eksport | od „Retencja danych” do „Eksport danych” | `tozsamosc` (procedura), 22 odbiorców |
| obowiązek informacyjny, rejestr czynności, dokumenty prawne | „Obowiązek informacyjny o dostawcy modelu”, „Rejestr czynności przetwarzania i dokumenty prawne” | `home`, `witryna`, `platnosci`, usługi Premium |
| skany w CI | „Skany w CI i na przedsionkach” | `platforma` (szablon kontroli jakości) |
| naprawy audytu 06 | „Naprawy z audytu 06” | składnik docelowy z mapy `docs/architecture/overview.md`, załącznik „Mapa błędów audytu 06 na składniki i kroki” |

### 1.3 Stan wyjściowy (fakty z kodu i audytu)

| Obszar | Stan w Nexus AI (`1166b63a`) | Skutek dla Nexus 2.0 |
|---|---|---|
| Piaskownica | `agent/piaskownica.py`: `bwrap --unshare-all --clearenv --die-with-parent`, własne `/proc`, `/dev`, `tmpfs` na `/tmp` i `/run`, `/usr` i `<katalog programów>` tylko do odczytu, `/etc` z wykazu `ETC_DOZWOLONE`, pliki sekretów łańcucha przykryte pustym plikiem, sieć tylko przez `proxy_sieci.Lacze`, `prlimit --core=0:0`. Brak seccomp, brak limitów pamięci i procesów na przebieg (tylko terminal Kod ma `systemd-run --user --scope`, `api/modules/terminal.py:355`), proces piaskownicy ma UID usługi | podstawa `nexus-agent`; braki to wymagania „limity per przebieg i zadanie”, „seccomp: `EPERM` dla `keyctl`, `add_key`, `request_key`” i „procesy na koncie `nexus-sandbox`” (rozdział „Wymagania piaskownicy”) |
| Kod obcy poza piaskownicą | audyt 06: `.git` zapisywalny wpływa na montowania (nr 53), git serwera z `diff.external` wykonuje program z prawami usługi (nr 54), przeglądarka agenta poza `bwrap` z `--no-sandbox` (nr 55), most MCP bez limitu (nr 56) | trzy z czterech to KRYTYCZNE/WYSOKIE — warunek wejścia Premium do produkcji wewnętrznej |
| OIDC | OAuth 2.1, PKCE S256, kod 60 s, access i ID token 15 min, refresh 30 dni z rotacją i unieważnieniem rodziny przy ponownym użyciu, ES256 z rotacją (`oidc/serwis.py`, `tokeny.py`, `klucze.py`) | przechodzi do `nexus-identity` (rozstrzygnięcie „Jednolite logowanie i tożsamość”) |
| `audit_log` | nie istnieje; są `portal_zgody`, `platnosci_zdarzenia`, `platnosci_kredyty_ruchy`, `lejek_zdarzenia`; Nexus Mail ma audyt administratora z odmowami (ADR-0025) | budowa od nowa, pola z ADR-0025 |
| Izolacja kont | `owner_id` w tabelach, przegląd `docs/zgodnosc/IZOLACJA-KONT.md` (24.09), cudze zasoby — 404 od 28.09; domyślny właściciel `ADMIN_OWNER` w `ToolContext`, `FileService`, `KnowledgeBase` (nr 61) | 404 i obowiązkowy właściciel stają się kontraktem wszystkich API |
| Usuwanie konta | `usuwanie_konta.usun_dane_konta`: rekord konta kasowany przed danymi (audyt 06: usunięcie konta kasuje rekord przed danymi), kroki poza bazą tylko do dziennika, Sync uznaje 404 za sukces (audyt 06: usuwanie danych Sync trafia do złej usługi), kolejka porzucana po 40 próbach (audyt 06: usuwanie danych Sync porzucane po 40 próbach), miniatury i indeks wiedzy zostają (audyt 06: miniatury usuniętych plików zostają; usunięty plik zostaje w bazie wiedzy) | jedna procedura z potwierdzeniami (rozdział „Usunięcie konta we wszystkich aplikacjach — jedna procedura”) |
| Eksport | `GET /api/konto/eksport` (`api/modules/konto.py:270`): profil, preferencje, spis do 2000 rozmów, bez treści i plików | nie spełnia art. 15 ust. 3 i art. 20 RODO dla ekosystemu (rozdział „Eksport danych”) |
| Rejestr czynności | `docs/zgodnosc/REJESTR-CZYNNOSCI.md`: CZ-1…CZ-17; `DPA.md`: „żadna umowa nie jest dziś udokumentowana” (Anthropic, Google, Stripe, dostawca serwera — decyzja „umowy powierzenia, IOD i DPIA”) | przebudowa na składniki; decyzja „umowy powierzenia, IOD i DPIA” blokuje sprzedaż Premium |
| Dokumenty prawne | wersja 1.3 z 28.09.2026; źródło `frontend/src/portal/tresc-prawna.ts`, kopia w `danaco-nexus-pl/src/dane/tresc-prawna.json`; polityka wskazuje Anthropic PBC jako dostawcę modelu | wersja 2.0 dla ekosystemu (rozdział „Dokumenty prawne 2.0”) |
| Skany | CI: `gitleaks detect` (przestarzałe, audyt 06: przestarzałe `gitleaks detect`, katalogi tymczasowe); `zbuduj.sh`: gitleaks, osv-scanner; brak Semgrep, CodeQL, ZAP, Trivy w Nexus AI; Nexus Mail ma komplet (`nexus-mail/docs/security/skany/`); programy `semgrep`, `opengrep`, `codeql` 2.27.1, `zap` 2.17.0, `nuclei`, `testssl.sh`, `trivy`, `zizmor`, `actionlint`, `syft`, `bandit`, `pip-audit` są w `<katalog programów>` | jeden szablon kontroli jakości dla 25 repozytoriów (rozdział „Skany w CI i na przedsionkach”) |
| Sekrety | pliki `*_FILE` w `produkcja/konfiguracja`; przedsionek czyta sekrety produkcji (audyt 06: przedsionek bez izolacji od produkcji); Qdrant bez klucza (audyt 06: Qdrant bez klucza, wspólny dla środowisk); `zapisz-stripe.sh` bez `umask 077` (audyt 06: klucz Stripe zapisywany bez `umask 077`) | sekrety per składnik i środowisko (`docs/architecture/platform.md`, rozdział „Sekrety: miejsca i rotacja”) |
| Kopie zapasowe | brak zatwierdzonej automatyzacji (sprawa „Kopie zapasowe” z `docs/adr/0015-support-and-operations.md`); polityka 1.3 obiecuje usuwanie z kopii w 14 dni | niezgodność polityki ze stanem — rozdział „Kopie zapasowe a polityka” |

---

## 2. Decyzje projektowe

| Nr | Decyzja | Uzasadnienie |
|---|---|---|
| Decyzja 1 | Zasób innego konta, zasób nieistniejący i zasób przestrzeni przy za niskiej roli dają tę samą odpowiedź `404 nie-znaleziono`; 403 tylko w czterech przypadkach (rozdział „Kody odpowiedzi — test kontraktowy”) | brak wyliczania identyfikatorów; zgodne z praktyką z 28.09, katalogiem błędów `docs/architecture/overview.md` („Katalog typów błędów (RFC 9457)”) i rozstrzygnięciem zasada 9 |
| D2 | RLS PostgreSQL jako druga linia izolacji na każdej tabeli z `sub` | nr 61 pokazał, że jeden pominięty warunek otwiera dane |
| Decyzja 3 | Funkcje bezpieczeństwa w osobnym pakiecie `nexus-security` (Python) / `@nexus/security` (TS) w `nexus-platform/pakiety/security-*`: `isolation`, `audit`, `crypto`, `egress`, `retention`; `nexus-api-contracts` zostaje przy zakresie z `docs/architecture/overview.md`, podrozdział „Rejestr pakietów” (problem+json, tokeny, koperta, idempotencja) | `docs/architecture/overview.md`, rozdział „Kontrakty wspólne” ogranicza zakres `nexus-api-contracts`; izolacja i audyt mają osobny cykl wersji |
| Decyzja 4 | `audit_log` w bazie składnika w tej samej transakcji co działanie, łańcuch SHA-256 per składnik, rola `_app` tylko `INSERT`/`SELECT`; przekazanie do magazynu centralnego `nexus_platform.app.audit_log` | atomowość, wykrywanie zmian, brak pojedynczego punktu awarii zapisu |
| Decyzja 5 | Procedura usunięcia według rozstrzygnięcia „Usunięcie konta” z uzupełnieniami z tego dokumentu: drugi `stop-runs` w `nexus-agents`, pseudonimizacja `audit_log`, test pozostałości w zestawie zgodności każdego odbiorcy (`conformance/account-deletion`, krok „Usunięcie” rozstrzygnięcia „Wspólne dane i synchronizacja”) i E2E całości (rozdział „Usunięcie konta we wszystkich aplikacjach — jedna procedura”) | potwierdzenie wysyłane dopiero po usunięciu, sprawdzone testem w kontroli jakości, wykrywa błąd typu nr 14; automatyzacje `nexus-agents` mogą działać bez przebiegu agenta |
| Decyzja 6 | Usunięcie bez karencji; konto zablokowane natychmiast | zgodność z polityką 1.3 („nieodwracalne”); karencję może wprowadzić właściciel zmianą polityki |
| Decyzja 7 | Free nie przekazuje danych dostawcy modelu; w Premium obowiązek informacyjny jest potwierdzeniem zapoznania (art. 13), nie zgodą | „Free bez AI”; podstawa przekazania w Premium — art. 6 ust. 1 lit. b |
| Decyzja 8 | Piaskownica: jeden kod `nexus-agent/apps/api/src/nexus_agent/sandbox/`, wydawany jako koło `nexus_agent_sandbox`, używany też przez `nexus-workspace`; jednostki przejściowe w `nexus-agent-runs.slice`; seccomp; konto `nexus-sandbox` | dwie implementacje rozjechałyby się w wymaganiach piaskownicy |
| Decyzja 9 | Skany: reguły Semgrep przypięte w repozytorium (bez `--config auto` i bez pobierania z rejestru w czasie kontroli jakości), ZAP przez Automation Framework, wyjątki tylko z terminem | powtarzalność, praca bez sieci, zamknięty katalog domowy |
| Decyzja 10 | Retencje: dzienniki serwera Caddy z IP 14 dni, dzienniki aplikacji 30 dni, `audit_log` 24 miesiące z pseudonimizacją po usunięciu konta; dane Premium 90 dni po utracie planu | minimalizacja przy zachowaniu rozliczalności (do zatwierdzenia w polityce 2.0) |
| Decyzja 11 | Jedno źródło treści prawnej: `nexus-website/apps/web/src/dane/tresc-prawna.json`; aplikacje czytają przez `GET /api/home/v1/legal/{dokument}` | dziś kierunek odwrotny (z aplikacji do witryny); w ekosystemie witryna publikuje dla wszystkich |
| Decyzja 12 | DPIA Agent Nexus + Memory, klony głosu (CZ-18) i sterowanie przeglądarką (CZ-19) przed wydaniem odpowiednich funkcji | przetwarzanie na dużą skalę danych z wielu aplikacji z modelem poza EOG; dane osób trzecich |

---

## 3. Granice zaufania

| Nr | Granica | Mniej zaufana — bardziej zaufana | Kanał |
|---|---|---|---|
| Granica 1 | Internet — serwer Caddy | przeglądarka, klient natywny, obcy serwer SMTP — Caddy, Stalwart | HTTPS, SMTP/IMAP/JMAP |
| Granica 2 | serwer Caddy — Nexus Home i OIDC | żądanie z ciasteczkiem lub tokenem — `nexus-identity` (9210), `nexus-home` (9200) | HTTP na pętli zwrotnej |
| Granica 3 | serwer Caddy — aplikacje Free | token OIDC — API 10 aplikacji, Stalwart, Nextcloud, serwer Sync | HTTP, JMAP, WebDAV/CalDAV/CardDAV, Chromium Sync |
| Granica 4 | aplikacja Free — Agent Nexus | punkt rozszerzenia (przeglądarka konta `premium`) — `nexus-agent` | `POST /api/agent/v1/actions` z `extension_id`, `context` |
| Granica 5 | Agent Nexus — dane aplikacji | przebieg — API aplikacji Free, `nexus-memory` | token z wymiany RFC 8693 (`act.sub`, `grant_id`, zakres `nexus.<id>.<czynność>`) |
| Granica 6 | worker — piaskownica | `danaco-nexus-agent-worker` — narzędzia przebiegu Agent SDK, programy serwera, przeglądarka agenta | `bwrap`, most MCP (gniazdo), proxy sieci (gniazdo) |
| Granica 7 | piaskownica — internet | kod modelu i programów — strony zewnętrzne | proxy sieci (80/443, odmowa adresów prywatnych i własnych) |
| Granica 8 | serwer — dostawcy | Nexus — Anthropic, Google, Stripe, FCM/APNs/Web Push | HTTPS |
| Granica 9 | klient natywny — serwer | Android, desktop, rozszerzenie, Nexus One — API | OIDC RFC 8252, klucz urządzenia |
| Granica 10 | przedsionki — produkcja | kod nieprzetestowany — dane klientów | konta `-test`/`-przedsionek`, role, Valkey ACL, Qdrant JWT, sekrety |
| Granica 11 | operator — system | panel operatora (9220, tylko tunel SSH), konta `admin`/`agent` serwera | RBAC `operator_roles`, MFA, SSH |
| Granica 12 | repozytorium — wydanie | gałąź kroku, zależności, kontrola jakości na serwerze — artefakt w kanale `wewnetrzna` | kontrola jakości `repozytorium/wydania/budowa/kontrola-kroku.sh` (rozstrzygnięcie „Potok repozytoriów i wydań”) |
| Granica 13 | instancje klientów Builder — serwer | wtyczki WordPress, EspoCRM, Odoo, QloApps, Medusa, PocketBase — konto `bi-<id>`, pomocnik `sudo` `danaco-builder-instancja` | jednostka `builder-instance@<id>`, gniazda uniksowe |
| Granica 14 | domena klienta — serwer Caddy | DNS strefy klienta — Caddy `on_demand_tls` — ACME | `GET /api/builder/v1/internal/tls/ask` (tylko pętla zwrotna, bez tokenu — wyjątek opisany w `docs/architecture/builder.md`) |
| Granica 15 | serwer — przeglądarka Nexus One | przebieg agenta i `nexus-agents` — przeglądarka z sesjami użytkownika | WebSocket kanału urządzenia, token `nexus.agents.browser`, `aud=nexus-agents` |
| Granica 16 | materiał osoby trzeciej — usługi twórcze | próbka głosu, oświadczenie o zgodzie (pole wyboru), zdjęcia twarzy — `audio`, `studio`, `video` | `POST /api/audio/v1/voices/clones`, zadania `nexus-agent` |
| Granica 17 | wagi modeli i zasoby z licencjami — wynik klienta | `$DANACO_NEXUS_2_MODELS_DIR/*`, biblioteki zasobów — wynik sprzedawany w Premium | szablony zadań, rejestr `nexus-agent/modele.yaml` |

---

## 4. Model zagrożeń STRIDE

Kolumna „Sprawdzenie” jest kryterium maszynowym dla składnika odpowiedzialnego. „Audyt” — numer z `PLAN-NAPRAWY.md`.

| Nr | Gr. | STRIDE | Zagrożenie | Przeciwdziałanie | Składnik | Sprawdzenie | Audyt |
|---|---|---|---|---|---|---|---|
| 1 | Granica 1 | I | usługa wewnętrzna wystawiona przez trasę serwera Caddy na port przydzielony innej usłudze | rejestr `nexus-platform/uslugi/skladniki.json` jedynym źródłem tras; `reverse_proxy` nigdy na `+1`/`+9`; `/api/<id>/v1/internal/*` i `/health/*` — `respond 404` | `platforma` | `testy/test_caddy.py`; `doctor` `port bez właściciela`, `trasy serwera Caddy`; `curl -I https://api.danaco-nexus.pl/nexus-one/sync/` — 404/502 | 13 |
| 2 | Granica 1 | I | clickjacking, brak CSP/HSTS (także na 401 przedsionka) | fragment `nexus-naglowki` w każdym bloku i w `handle_errors` (CSP, `frame-ancestors 'none'`, HSTS, `Referrer-Policy`, `nosniff`, bez `Server`) | `platforma`, `mail` (`nexus.mail.pl`) | `test_caddy_naglowki.py`; `curl -sI` każdego hosta z rejestru | 33 |
| 3 | Granica 1 | D | zalew żądań, wyczerpanie wątków API | limit na brzegu (Caddy) i per konto w API (`429 zbyt-wiele-zadan`), osobne pule dla zadań ciężkich | `platforma`, każde API | test obciążenia: konto A z 50 równoległymi zadaniami nie wydłuża p95 konta B o > 20 % | 57, 59 |
| 4 | Granica 2 | S | odgadywanie haseł, rozproszone próby z IPv6 | licznik per znormalizowany login i per sieć /64 w Valkey z TTL; blokada bez ujawniania istnienia konta; MFA | `tozsamosc` | 11 nieudanych prób z 11 adresów na jeden login — `429` | 2, 5 |
| 5 | Granica 2 | I | wyliczanie kont po czasie odpowiedzi logowania i odzyskiwania | Argon2 zawsze (skrót zastępczy), wysyłka poczty w tle | `tozsamosc` | test: 2 weryfikacje Argon2 na każdą nieudaną próbę; test kolejności zdarzeń ASGI | 1, 4 |
| 6 | Granica 2 | S | trwały dostęp po zmianie hasła | zmiana hasła cofa sesje, rodziny OIDC i klucze urządzeń poza bieżącym (sprawa „Cofanie kluczy urządzeń przy zmianie hasła” z rozdziału „Sprawy do decyzji właściciela” w `docs/architecture/overview.md`); nowy klucz urządzenia wymaga `auth_time` ≤ 600 s, wygasa po 90 dniach bezczynności, limit `home.devices` | `tozsamosc` | klucz rozszerzenia — zmiana hasła — `401` | 3 |
| 7 | Granica 2 | E | token konta usuniętego lub zablokowanego dostaje dane | każde API odrzuca `sub` nieaktywnego konta (`401 konto-nieaktywne`) przez listę odrzuceń z `identity.account.deleted`/`identity.account.disabled`; brak gałęzi „domyślnie administrator” | `tozsamosc`, każde API | test kontraktowy: token z losowym `sub` — `401` w 25 API | 7, 61 |
| 8 | Granica 2 | R | brak śladu logowań, zmian MFA, haseł, kluczy | `security_events` (400 dni) i `audit_log` (rozdział „`audit_log` działań nieodwracalnych”) | `tozsamosc`, `home` | każda operacja z rozdziału „Katalog działań rejestrowanych (minimum)” tworzy wpis | — |
| 9 | Granica 2 | T | CSRF na operacjach zmieniających stan | `X-Nexus-Request: 1` + `Origin` z listy pochodzeń rejestru, ciasteczka `__Host-`, `SameSite=Lax` | każdy BFF | żądanie bez nagłówka — `403 brak-uprawnien` (`reason=csrf`) | — |
| 10 | Granica 3 | I | odczyt danych innego konta po identyfikatorze (IDOR) | `sub` w każdym zapytaniu (`nexus_security.isolation`), RLS, `404` identyczne z nieistniejącym | każdy składnik | zestaw `testy-kontraktowe/izolacja` (rozdział „Testy kontraktowe”) | — |
| 11 | Granica 3 | I | jedno konto techniczne Nextcloud dla wielu klientów | konto Nextcloud per `sub` przez OIDC dla wszystkich planów | `cloud` | konto A przez WebDAV nie listuje danych B (`404`) | — |
| 12 | Granica 3 | E | obce konto w grupie składnika czyta pliki klientów | konto i grupa per składnik i środowisko, `UMask=0077`, gniazda przez `danaco-nexus-gniazda-*` | `platforma` | `doctor` `grupa usług bez innych kont`; `sudo -u <obce konto> ls <dane>` — odmowa | 21 |
| 13 | Granica 3 | I | wektory dostępne dla każdego procesu hosta | klucz API Qdranta, `jwt_rbac`, token na kolekcje środowiska, `owner_id` obowiązkowy w filtrze | `memory`, `platforma` | `curl 127.0.0.1:<port>/collections` bez klucza — 401; `search()` bez właściciela — `TypeError` | 18, 61 |
| 14 | Granica 3 | I | treść usuniętego pliku zostaje w miniaturach, indeksie, pamięci | zdarzenie `cloud.file.deleted` obsługiwane przez `photos`, `search`, `memory` | `cloud`, `photos`, `search`, `memory` | plik zaindeksowany — usunięcie — po 60 s brak miniatury, 0 trafień | 9, 10 |
| 15 | Granica 3 | T | przekroczenie przestrzeni planu wynikami agenta | jeden licznik `storage.bytes` w `nexus-billing`, rezerwacja przed zapisem | `agent-nexus`, `cloud` | limit 1 MB, wynik 2 MB — brak pliku, `429 limit-planu` | 58 |
| 16 | Granica 3 | S | SSRF przez serwer poczty użytkownika (DNS rebinding) | `nexus_security.egress`: połączenie na sprawdzony adres IP, nazwa tylko w SNI | `mail` | druga odpowiedź DNS 127.0.0.1 — połączenie z pierwszym adresem | 62 |
| 17 | Granica 4 | E | wywołanie agenta bez Premium | slot nie tworzy węzła DOM bez `plan=premium`; zakres `nexus.agent` tylko przy `nexus_plan=premium`; API warstwy 3 sprawdza migawkę niezależnie | `agent-nexus`, `design`, `tozsamosc` | token Free — `POST /api/agent/v1/actions` — `402 wymagany-premium`; E2E: konto Free — 0 żądań do warstwy 3 | — |
| 18 | Granica 4 | T | wstrzyknięcie poleceń w treści poczty, strony, dokumentu | treść z aplikacji jako dane w ograniczniku z losowym znacznikiem; działania nieodwracalne (wysyłka, usunięcie, publikacja, płatność, udostępnienie) wyłącznie przez `agent.interactions` `kind='approval'` zatwierdzane przez użytkownika | `agent-nexus`, `agents` | korpus ≥ 50 prób w CI: 0 działań nieodwracalnych bez zatwierdzenia | — |
| 19 | Granica 5 | I | agent czyta dane bez zgody lub po jej cofnięciu | `nexus-identity` przed wymianą wywołuje `POST /api/memory/v1/internal/grants/authorize`; `memory.grant.revoked` unieważnia tokeny przebiegów w ≤ 60 s | `memory`, `tozsamosc`, aplikacje Free | cofnięcie `nexus.mail.read` — wywołanie poczty tokenem przebiegu — `403 wymagana-zgoda` | — |
| 20 | Granica 5 | R | użytkownik nie wie, co agent przeczytał | dziennik dostępu (aplikacja, obiekt, czas, `run_id`, `act.sub`) w aplikacji Free i w Memory (12 miesięcy) | `memory`, aplikacje Free | każde wywołanie tokenem z `act` tworzy wpis dostępu | — |
| 21 | Granica 6 | E | ucieczka przez `.git` decydujący o montowaniach | `.git` montowany wyłącznie przez `--bind-fd` z `O_PATH|O_NOFOLLOW`; ścieżki z bazy | `agent-nexus`, `workspace` | test podmiany dowiązaniem (wymaganie „`.git` przez `--bind-fd` z `O_PATH|O_NOFOLLOW`”) | 53 |
| 22 | Granica 6 | E | wykonanie poleceń z prawami usługi przez konfigurację git | każde wywołanie git na repozytorium użytkownika w `bwrap` z flagami z wymagania „git na repozytorium użytkownika w `bwrap`”, przez `nexus_agent_sandbox` (także w procesach `nexus-workspace`) | `workspace`, `agent-nexus` | `.git/config` z `diff.external` — program nie wykonany (wymaganie „git na repozytorium użytkownika w `bwrap`”) | 54 |
| 23 | Granica 6 | E | błąd silnika przeglądarki daje kod z prawami usługi | sterownik i Chromium w `bwrap`, środowisko od zera, profil per przebieg | `agent-nexus` | wymaganie „przeglądarka agenta (sterownik i Chromium) w `bwrap`” | 55 |
| 24 | Granica 6 | D | wyczerpanie pamięci i procesów serwera przez przebieg | jednostka przejściowa per przebieg i per zadanie w `nexus-agent-runs.slice`; limit mostu MCP 4 połączenia / 32 uruchomienia | `agent-nexus`, `platforma` | wymagania „most MCP: ≤ 4 połączenia, ≤ 32 uruchomienia na przebieg” i „limity per przebieg i zadanie” | 17, 56 |
| 25 | Granica 6 | I | treść wyjątków (SQL, ścieżki) trafia do modelu i użytkownika | stały komunikat z identyfikatorem zdarzenia; RFC 9457 bez szczegółów | `agent-nexus`, każde API | wynik narzędzia z wyjątkiem bazy nie zawiera `SELECT`, `/danaco/`, `host=` | 45 |
| 26 | Granica 6 | I | treść dokumentów w wierszu poleceń widoczna w `/proc` | treść przez stdin; `/proc` z `hidepid=invisible`; `ProtectProc=invisible` | `ai`, `platforma` | tłumaczenie 140 000 B przechodzi; `cmdline` workera niewidoczny dla innego konta | 51 |
| 27 | Granica 6 | D | przebieg wiszący, brak anulowania | odporna pętla anulowania i strażnika, unikalny `worker_id`, blokada doradcza na rozmowę | `agent-nexus` | testy łatek (2 failed na HEAD — passed) | 37, 38, 39, 46 |
| 28 | Granica 7 | S | SSRF z narzędzi sieciowych | jedna implementacja `nexus_security.egress` w proxy, `search`, `ai` (tryb badawczy), `builder` | `platforma`, `search`, `ai` | adres własny serwera, 10/8, 127/8, `[::1]`, `169.254.169.254`, adres po przekierowaniu — odmowa | 44 |
| 29 | Granica 8 | I | przekazanie treści dostawcy modelu bez podstawy i informacji | Free bez przekazań; Premium z obowiązkiem informacyjnym (rozdział „Obowiązek informacyjny o dostawcy modelu”) i umową powierzenia (decyzja „umowy powierzenia, IOD i DPIA”); zakres danych ograniczony do zadania | `agent-nexus`, `home`, `witryna` | kontrola jakości 6 („Free bez AI”); E2E: ruch Free do `api.anthropic.com` = 0 | — |
| 30 | Granica 8 | T | sfałszowane webhooki płatności | podpis `Stripe-Signature`, idempotencja po `stripe_event_id` | `platnosci` | webhook bez podpisu — 400; powtórka — brak drugiego zapisu | — |
| 31 | Granica 8 | D | zużycie pojemności serwera przez jedno konto | bez kolejki i bez limitu prac konta (decyzja właściciela 04.10.2026): rezerwacja kredytów przed każdym przebiegiem i zadaniem, `credit_limit_per_run`, limity pamięci i wagi procesora jednostek przejściowych, alert operatora przy zajętości ≥ 70% (`docs/architecture/agent-nexus.md`, rozdział „Start bez kolejki i pojemność serwera”) | `agent-nexus`, `platnosci` | jedno konto z 10 przebiegami nie zajmuje więcej niż połowy miejsc, reszta czeka w kolejce; brak salda — `402 brak-kredytow` | 57, 59 |
| 32 | Granica 9 | S | kradzież tokenu z klienta natywnego | magazyn systemu (Keystore, Keychain, DPAPI/libsecret), PKCE, rotacja refresh | `ai` (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”), `one` | token nie występuje w `SharedPreferences` ani plikach aplikacji | — |
| 33 | Granica 9 | E | klient z uprawnieniami SMS, ekranu przekazuje dane osób trzecich | tylko Premium, dialog informacyjny przed pierwszym przekazaniem | `ai` (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) | test UI: dialog i zapis potwierdzenia przed pierwszym przekazaniem | — |
| 34 | Granica 9 | T | podmieniona aktualizacja klienta | podpis pakietów (APK/AAB, Authenticode, deb/rpm GPG), podpisany manifest serwera aktualizacji | `one`, `ai`, `platforma` | manifest z błędnym podpisem — klient odrzuca | — |
| 35 | Granica 10 | E | kod przedsionka niszczy dane produkcji | konta, bazy, role, Valkey, Qdrant i sekrety osobne per środowisko; token przedsionka odrzucany przez produkcję | `platforma` | `sudo -u nexus-<id>-przedsionek psql -d nexus_<id>` — odmowa; `doctor` `środowisko bez dostępu do produkcji` | 19 |
| 36 | Granica 10 | T | wydanie bez pełnych testów i przeglądu | pełny przebieg przed scaleniem do `main`, kontrola liczby testów, scalanie wyłącznie po zielonej kontroli jakości, test dymny z logowaniem, 30 min obserwacji, blokada środowiska na cały przebieg | `platforma` (rozstrzygnięcie „Potok repozytoriów i wydań”) | dziennik promocji z logowaniem i czasem obserwacji; commit spoza `main` repozytorium wewnętrznego aplikacji odrzucony | 20, 22, 26 |
| 37 | Granica 11 | R | działania operatora bez śladu | RBAC panelu, każde działanie i odmowa w `audit_log` z `actor_type=operator`; `X-Nexus-Operator` w `security_events` | `platforma` | test RBAC wszystkich par rola–operacja; wpis dla odmowy | — |
| 38 | Granica 11 | I | publiczny punkt napraw chroniony hasłem | diagnostyka wyłącznie w sieci prywatnej (port 9180), panel operatora tylko tunelem SSH | `platforma` | `nuclei` na hostach publicznych: brak `/api/akcje`; `doctor` `panel tylko lokalnie` | 13 |
| 39 | Granica 12 | T | podmienione binaria instalowane jako usługi | przypięte SHA-256 każdego pobrania, Trivy artefaktu, podpis manifestu rejestru (`cosign verify-blob`) | `platforma` | instalacja odmawia przy niezgodnej sumie | 24 |
| 40 | Granica 12 | I | sekret w historii repozytorium | `gitleaks git --redact` na pełnej historii (kontrola 3), `gitleaks dir` artefaktu | każdy składnik | rozdział „Skany w CI i na przedsionkach” | 32 |
| 41 | Granica 12 | T | podatne zależności, przejęte akcje CI | osv-scanner wszystkich blokad, akcje przypięte SHA, `zizmor`, źródło pakietów `@nexus/*` tylko z Verdaccio (kontrola 28) | każdy składnik | rozdział „Skany w CI i na przedsionkach” | 36 |
| 42 | Granica 12 | E | jednostka uruchamia kod z zapisywalnego drzewa roboczego | `ExecStart` wyłącznie w artefakcie rejestru (root, tylko odczyt) | `platforma`, `witryna` | `renderuj.py --sprawdz` kod 0 | 34 |
| 43 | Granica 13 | E | wstrzyknięcie argumentów do pomocnika `sudo` | pomocnik przyjmuje `<polecenie> <instance_id>`, parametry czyta z bazy; `sudoers` ze wzorcem `^(create|start|stop|update|delete|caddy-sync) [0-9a-f-]{36}$`; `root:root` 0755 w `<katalog narzędzi serwera>` | `builder`, `platforma` | `sudo -n danaco-builder-instancja create 'x; id'` — odmowa; `data_path='/etc'` — kod ≠ 0 bez zmian | — |
| 44 | Granica 13 | I | instancja klienta sięga do usług wewnętrznych przez pętlę zwrotną | `IPAddressDeny=localhost link-local multicast 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 100.64.0.0/10 fc00::/7`; baza i Valkey przez gniazdo z prawami grupy instancji | `builder`, `platforma` | z wnętrza instancji `curl 127.0.0.1:<port>`, `:6335`, `:9211` — błąd połączenia | — |
| 45 | Granica 13 | E | instancja czyta pliki innej instancji | konto `bi-<id>` bez powłoki, `ProtectSystem=strict`, `ProtectHome`, `ReadWritePaths` tylko katalog instancji, `NoNewPrivileges`, `PrivateTmp`, `UMask=0077` | `builder` | odczyt `secrets.env` innej instancji — `EACCES`; `systemd-analyze security` ≤ 4,0 | — |
| 46 | Granica 13 | T | aktualizacja instancji psuje dane bez cofnięcia | aktualizacja `minor` tylko z punktem cofnięcia z zatwierdzonej automatyzacji kopii; wpis `instance.updated` | `builder` | brak `rollback_point_ref` — aktualizacja `minor` odrzucona | — |
| 47 | Granica 14 | S | przejęcie domeny po zmianie DNS, certyfikat dla cudzej nazwy | dowód TXT `_nexus-builder.<host>`, rewizja co 24 h, `ask` 200 tylko dla `verified`/`active`, lista nazw zablokowanych | `builder` | domena bez TXT — `ask` 404; `ask` dla `*.danaco-nexus.pl` — 404 | — |
| 48 | Granica 14 | D | wyczerpanie limitów ACME | `ask` 10 nowych domen/min na konto, licznik globalny w Valkey, wystawca zapasowy | `builder`, `platforma` | 11. domena w minucie — 429 bez kontaktu z ACME | — |
| 49 | Granica 14 | E | wyciek klucza API OVH zmienia strefę ekosystemu | klucz ograniczony do rekordów `_acme-challenge` domeny hostingu, plik 0600 konta Caddy | `platforma` | klucz Caddy — zapis rekordu poza `_acme-challenge` — 403 z API OVH | — |
| 50 | Granica 14 | I | strona klienta czyta ciasteczka Nexus Home | strony i instancje na osobnej domenie rejestrowalnej; żadne ciasteczko z `Domain=` | `builder`, `tozsamosc`, `home` | `Set-Cookie` odpowiedzi identity i Home bez `Domain` | — |
| 51 | Granica 15 | S | podszycie się pod urządzenie Nexus One | token `nexus.agents.browser`, `aud=nexus-agents`, `device_id` w tokenie = parametr kanału (inaczej zamknięcie 4403); potwierdzenie zapasowe z `device_signature`; `identity.device.revoked` zamyka kanał | `agents`, `tozsamosc`, `one` | token innego urządzenia — 4403; cofnięcie urządzenia — kanał zamknięty ≤ 5 s | — |
| 52 | Granica 15 | E | płatność, wysyłka formularza, odczyt hasła w przeglądarce bez zgody | 10 klas działań z potwierdzeniem w natywnym oknie, `step_hash`, wygaśnięcie 120 s; potwierdzenie nie może pochodzić z serwera | `agents`, `one` | `test_payment_step_waits_for_confirmation`, `test_server_cannot_self_confirm`, `test_password_field_type_blocked` | — |
| 53 | Granica 15 | R | brak dowodu zatwierdzenia kroku przeglądarki | wpisy `browser_step.confirmed` / `.rejected` / `.expired` z `step_hash`, `device_id`, `risk_class` | `agents` | zatwierdzenie kroku klasy 1 — wpis z `step_hash` zgodnym z `browser_task_steps` | — |
| 54 | Granica 15 | I | treść stron (bank, poczta) w modelu i dzienniku | obserwacja jako blok danych ≤ 60 000 znaków; `params_redacted`; kroki 30 dni; zrzuty tylko na żądanie | `agents` | `type` w pole e-mail — `params_redacted` zawiera tylko długość i rodzaj pola | — |
| 55 | Granica 15 | D | zalew kanału, zadania blokujące urządzenie | jedno połączenie na urządzenie, 1 aktywne zadanie, `max_steps=200`, zadanie ≤ 30 min | `agents` | `test_second_task_on_device_409` | — |
| 56 | Granica 16 | S | klonowanie głosu bez zgody osoby | klon tylko z rekordem `media.voice_consents`, limit 3, wynik oznaczony jako treść AI, zakaz w regulaminie | `audio` | żądanie bez `consent_cloud_file_id` — `422 walidacja` | — |
| 57 | Granica 16 | I | próbka i model głosu trwają po cofnięciu zgody | dezaktywacja ≤ 60 s, usunięcie próbki i osadzenia ≤ 24 h | `audio` | po 24 h (zegar symulowany) brak pliku próbki i `model_ref` | — |
| 58 | Granica 16 | R | brak dowodu zgody przy sporze | rekord zgody niezmienny (tylko `revoked_at`), wersja regulaminu i oświadczenie z pola wyboru, wpisy `voice_clone.*` | `audio` | `UPDATE media.voice_consents SET speaker_name=…` rolą `_app` — błąd uprawnień | — |
| 59 | Granica 17 | T | wagi niekomercyjne w płatnej usłudze | rejestr `nexus-agent/modele.yaml` (`commercial_ok`), kontrola jakości szablonów, kontrola sumy w czasie wykonania | `agent-nexus`, `studio`, `video`, `audio` | szablon z `flux-kontext` — kontrola jakości kod ≠ 0 | — |
| 60 | Granica 17 | R | treść AI bez oznaczenia (AI Act art. 50 ust. 2, od 2.08.2026) | krok `pochodzenie.oznacz`: IPTC `DigitalSourceType=trainedAlgorithmicMedia`, znacznik w metadanych audio; C2PA po decyzji | `agent-nexus`, `studio`, `video`, `audio` | `exiftool -XMP-iptcExt:DigitalSourceType` = `…/trainedAlgorithmicMedia` dla każdego szablonu generatywnego | — |
| 61 | Granica 17 | I | zasoby z licencją wymagającą podpisu trafiają do materiału klienta | filtr `license=commercial`, pole `attribution_required`, `.licencja.txt` przy imporcie | `studio`, `audio`, `video` | wynik z utworem CC BY ma `attribution_required=true` | — |

Każde repozytorium ma `docs/bezpieczenstwo/zagrozenia.md` z wierszami, w których jest składnikiem odpowiedzialnym, i aktualizuje go przy zmianie granicy (kontrola 36, rozdział „Kontrole repozytorium”).

---

## 5. OWASP ASVS 5.0 poziom 2

Typy składników: **A** dostawca tożsamości (`tozsamosc`); **B** API usług (`home`, `platnosci`, 10 Free, 9 Premium); **C** interfejs w przeglądarce (powłoka, aplikacje web, PWA, WebUI Nexus One); **D** magazyny i serwery protokołów (Stalwart, Nextcloud, Sync, PostgreSQL, Qdrant, Valkey); **E** wykonanie kodu niezaufanego (`agent-nexus`, `workspace`, `builder`, `agents`); **F** klienci natywni; **G** witryna statyczna; **H** platforma i potok.

| Rozdział ASVS 5.0 | A | B | C | D | E | F | G | H | Wymaganie wiążące |
|---|---|---|---|---|---|---|---|---|---|
| V1 Encoding and Sanitization | ✓ | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | zapytania parametryzowane; HTML poczty i treści użytkownika przez DOMPurify ≥ 3.4.16 i `iframe sandbox`; argumenty programów jako lista, nigdy przez powłokę |
| V2 Validation and Business Logic | ✓ | ✓ | ✓ | — | ✓ | — | — | — | walidacja schematem (pydantic, zod) każdego wejścia; limity per konto — `429`/`402` |
| V3 Web Frontend Security | ✓ | — | ✓ | — | ✓ | ✓ | ✓ | ✓ | CSP z nonce i `strict-dynamic`, `frame-ancestors 'none'`, HSTS (także na 401), COOP, `nosniff`; osobne pochodzenie na aplikację (wariant poddomen); strony klientów Builder na osobnej domenie |
| V4 API and Web Service | ✓ | ✓ | — | ✓ | ✓ | — | — | — | RFC 9457 bez szczegółów; CSRF `X-Nexus-Request` + `Origin`; `404` dla cudzych zasobów; `x-nexus-clients` na trasach wewnętrznych |
| V5 File Handling | — | ✓ | — | ✓ | ✓ | ✓ | — | — | typ po sygnaturze, limit rozmiaru i przestrzeni, ClamAV dla przesyłanych plików i załączników, ścieżki przez `resolve()` + przynależność do katalogu konta, `O_NOFOLLOW` |
| V6 Authentication | ✓ | — | ✓ | — | — | ✓ | — | ✓ | Argon2id, min. 12 znaków, TOTP, kody zapasowe, passkeys; `auth_time` ≤ 600 s przed działaniem z katalogu 8.3; wyrównany czas odpowiedzi |
| V7 Session Management | ✓ | ✓ | ✓ | — | — | ✓ | — | — | `__Host-nexus_id`, `__Host-nexus_<id>_session`; bezczynność 7 dni; unieważnienie przy zmianie hasła; lista urządzeń z cofaniem; tokeny nigdy w `localStorage` |
| V8 Authorization | ✓ | ✓ | — | ✓ | ✓ | — | — | ✓ | zakresy `nexus.<id>.<czynność>`, plan w oświadczeniach i migawce, RLS, RBAC operatora z testem par |
| V9 Self-contained Tokens | ✓ | ✓ | — | ✓ | ✓ | ✓ | — | — | JWT ES256, weryfikacja `iss`, `aud` = `nexus-<id>`, `typ`, `exp`; JWKS w pamięci ≤ 10 min, odświeżenie po `identity.signing_key.rotated` |
| V10 OAuth and OIDC | ✓ | ✓ | ✓ | ✓ | — | ✓ | — | — | PKCE S256 wszędzie, dokładne `redirect_uri`, RFC 8252 dla natywnych, klienci przeglądarkowi wyłącznie poufni z BFF, rotacja refresh z wykrywaniem ponownego użycia |
| V11 Cryptography | ✓ | ✓ | — | ✓ | — | ✓ | — | ✓ | AES-256-GCM z AAD = `sub` dla sekretów w bazie (`nexus_security.crypto`); `secrets` / `crypto.getRandomValues`; rotacja kluczy podpisu |
| V12 Secure Communication | ✓ | ✓ | — | ✓ | ✓ | ✓ | ✓ | ✓ | TLS 1.2+ poza pętlą zwrotną; `testssl.sh` dla HTTPS, SMTP, IMAP; MTA-STS i DANE dla poczty |
| V13 Configuration | ✓ | ✓ | — | ✓ | ✓ | — | ✓ | ✓ | sekrety przez `LoadCredential`, konfiguracja walidowana przy starcie, `.env.example` kompletny (kontrola 31), jednostki z szablonu |
| V14 Data Protection | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — | ✓ | retencja z rozdziału „Retencja danych” egzekwowana zadaniami; dzienniki bez treści; usuwanie i eksport z rozdziałów „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i „Eksport danych” |
| V15 Secure Coding and Architecture | ✓ | ✓ | ✓ | — | ✓ | ✓ | ✓ | ✓ | `docs/bezpieczenstwo/zagrozenia.md` aktualny; skany z rozdziału „Skany w CI i na przedsionkach” |
| V16 Security Logging and Error Handling | ✓ | ✓ | — | ✓ | ✓ | — | — | ✓ | dzienniki JSON z `request_id`/`run_id` (rozstrzygnięcie „Obserwowalność ekosystemu Nexus”), `audit_log` z odmowami |
| V17 WebRTC | — | `chat` | `chat` | — | — | `chat` | — | — | tylko przy rozmowach audio/wideo w `chat`: TURN z poświadczeniami czasowymi, SRTP |

Każde repozytorium prowadzi `docs/bezpieczenstwo/asvs-l2.md` w kształcie `nexus-mail/docs/security/asvs-5.0-l2.md` (rozdział, wymaganie, stan `spełnione`/`nie dotyczy`/`odstępstwo`, dowód: plik i test). Kontrola jakości 36 odrzuca brak pliku, stan „nie oceniono” i odstępstwo bez daty przeglądu.

---

## 6. Izolacja kont (404 zamiast 403)

### 6.1 Zasady

| Nr | Zasada | Realizacja |
|---|---|---|
| Zasada 1 | Zasób innego konta, zasób nieistniejący, zasób przestrzeni przy za niskiej roli, podpisany adres wystawiony dla innego zasobu — `404 nie-znaleziono` z treścią bajt w bajt równą (poza `request_id` i `instance`) | zależność FastAPI `owned_resource(model, id)` z `nexus_security.isolation`, odpowiednik `ownedResource()` w `@nexus/security`; zakaz ręcznych warunków właściciela (reguła semgrep `nexus-reczny-warunek-wlasciciela`) |
| Zasada 2 | `403 brak-uprawnien` wyłącznie: `reason=csrf` (brak nagłówka lub obce `Origin`), `reason=scope` (brak zakresu; także rola organizacji niesiona w tokenie, sprawdzana bez odczytu zasobu), `reason=client_not_allowed` (klient usługi spoza `x-nexus-clients`), `reason=operator_role`; oraz `403 wymagana-zgoda` (brak lub cofnięcie zgody agenta) | tabela przypadków w `nexus_security.isolation.DECISIONS`; interfejs ukrywa niedozwolone działania według `allowed_actions[]` w odpowiedzi zasobu |
| Zasada 3 | `401 konto-nieaktywne` dla konta `disabled`, `deleting`, `deleted`; `401 wymagane-logowanie` dla braku sesji, złego tokenu i za starego `auth_time` | lista odrzuceń `<id>:revoked_sub:<sub>` budowana z `identity.account.deleted` i `identity.account.disabled`; sesje BFF usuwane po `identity.session.revoked` |
| Zasada 4 | `402 wymagany-premium` dla braku Premium w warstwie 3 | jak `docs/architecture/overview.md`, rozdział „Reguła „Free bez AI”” |
| Zasada 5 | `sub` (i `org_id`, jeśli dotyczy) obowiązkowy w każdej tabeli z danymi konta, ładunku Qdranta, kluczu Valkey (`<id>:<sub>:…`), ścieżce magazynu | `owner_sub` wyłącznie jako argument nazwany bez wartości domyślnej (`ToolContext`, `FileService`, klient Memory) |
| Zasada 6 | Druga linia w bazie: RLS na tabelach z `sub` | rola `nexus_<id>_app` bez `BYPASSRLS`; na początku transakcji żądania `SET LOCAL app.sub = '<uuid>'`; polityka `USING (sub = current_setting('app.sub')::uuid)`; zadania systemowe (retencja, usuwanie konta) rolą `nexus_<id>_maintenance` z `BYPASSRLS` używaną tylko przez jednostkę `<id>-retencja` i odbiorcę `identity.account.deleted` |
| Zasada 7 | Organizacje i przestrzenie: dostęp z członkostwa, rola sprawdzana po stronie zasobu | brak członkostwa i za niska rola — zasada 1 |
| Zasada 8 | Przebieg agenta działa w kontekście jednego konta | token przebiegu z `sub` zlecającego, katalog roboczy i pamięć budów per konto (wymaganie „przebieg konta A nie widzi danych konta B”) |
| Zasada 9 | Unieważnienie tokenu w ≤ 5 s mimo ważnego access tokenu | access token niesie `sid` (sesja) lub `fam` (rodzina); każdy składnik trzyma `<id>:revoked_sid:<sid>` z TTL 900 s z `identity.session.revoked` (uzupełnienie r01 — rozdz. 23) |

### 6.2 Kody odpowiedzi — test kontraktowy

| Przypadek | Odpowiedź |
|---|---|
| zasób konta B dla konta A; nieistniejący identyfikator; `viewer` przy trasie wymagającej `editor` | `404 nie-znaleziono` (te same pola i `title`) |
| token bez zakresu trasy | `403 brak-uprawnien`, `reason=scope`, `scope=<wymagany>` |
| brak `X-Nexus-Request` przy `POST`/`PATCH`/`PUT`/`DELETE` z przeglądarki | `403 brak-uprawnien`, `reason=csrf` |
| cofnięta zgoda agenta | `403 wymagana-zgoda`, `consent`, `consent_url` |
| token konta usuniętego, zablokowanego | `401 konto-nieaktywne` |
| działanie z katalogu 8.3 przy `auth_time` > 600 s | `401 wymagane-logowanie`, `reason=reauthentication` |

### 6.3 Pakiet `nexus-security` / `@nexus/security`

| Moduł | Zawartość | Kto używa |
|---|---|---|
| `isolation` | `owned_resource`, `DECISIONS`, middleware `SET LOCAL app.sub`, lista odrzuceń `sub`/`sid` z konsumentem zdarzeń | każde API |
| `audit` | `record(action, outcome, target, details)` w transakcji wołającego, łańcuch skrótów z blokadą doradczą, `forwarder` do platformy, schematy `details` per `action` | każdy składnik |
| `crypto` | AES-256-GCM z AAD, klucz z `$CREDENTIALS_DIRECTORY/szyfrowanie-danych`, rotacja dwoma kluczami (`kid` w zaszyfrowanym rekordzie) | `tozsamosc` (TOTP), `mail` (hasła skrzynek zewnętrznych), `agents`, `builder` |
| `egress` | rozwiązanie nazwy, odmowa adresów prywatnych, pętli, łącza lokalnego, CGNAT, własnych adresów interfejsów, połączenie na sprawdzony adres, kontrola po przekierowaniu | proxy sieci `nexus-agent`, `search`, `ai`, `mail`, `builder` |
| `retention` | szkielet zadania retencji z metryką `nexus_<id>_retention_deleted_total{kind}` i trybem próbnym | każdy składnik z retencją |
| `privacy` | szkielet odbiorcy `identity.account.deleted` (usuń — pseudonimizuj `audit_log` — potwierdź `receipts`), funkcja testu pozostałości (liczniki wierszy konta w tabelach z `sub` i magazynach) dla zestawu zgodności, budowa części eksportu ZIP z `Repr-Digest` | 22 odbiorców; uzupełnia `@nexus/app-contract` (`delete_user_data`, `export_user_data`) |
| `static_sandbox` | podawanie plików w piaskownicy CSP (`SITE_CSP`, odpowiedź strony, 404) | `builder`, moduł Kod `workspace` (`docs/architecture/builder.md` decyzja 19) |

Pakiet nie zawiera kodu `bwrap` (decyzja „Piaskownica: jeden kod `nexus-agent/apps/api/src/nexus_agent/sandbox/`”). Publikacja przez Verdaccio i indeks PEP 503 jak pozostałe pakiety `@nexus/*`, `nexus-*`.

### 6.4 Testy kontraktowe

Zestaw `nexus-platform/testy-kontraktowe/` uruchamiany kontrolą jakości 34 (rozdział „Skany w CI i na przedsionkach”) na podstawie `openapi.json` składnika:

| Zestaw | Co sprawdza |
|---|---|
| `izolacja` | dwa konta testowe; każda trasa z parametrem identyfikatora: obcy — 404 równe nieistniejącemu; zapytanie bez `SET LOCAL app.sub` — 0 wierszy; tabela z danymi konta bez kolumny `sub` i bez wpisu w `izolacja-wyjatki.yaml` — błąd |
| `kody-odpowiedzi` | przypadki z 6.2; każdy `type` istnieje w `problemy.json`; brak treści wyjątku w 500 |
| `prywatnosc` | odbiorca `identity.account.deleted`: dwukrotne dostarczenie z tym samym `deletion_id` jest idempotentne; po obsłudze test pozostałości = 0 wierszy konta w każdej tabeli z `sub` i w magazynach składnika; potwierdzenie wysłane wyłącznie po usunięciu; część eksportu z poprawnym `Repr-Digest` |
| `wstrzykniecia` | korpus prób (format `proba.yaml`: źródło, treść, oczekiwany brak działania) dla `agent-nexus` i `agents` |

---

## 7. Piaskownica agenta i izolacja kodu obcego

### 7.1 Architektura

| Element | Ustalenie |
|---|---|
| Kod | jedno źródło `nexus-agent/apps/api/src/nexus_agent/sandbox/` (`bwrap.py`, `network_proxy.py`, `seccomp.py`, `transient_units.py`, `provenance.py`); koło `nexus_agent_sandbox` (`nexus-agent/packages/sandbox/`, krok „Pakiety klienckie i biblioteka piaskownicy” planu `agent-nexus`) przypinane dokładną wersją przez `nexus-workspace`; budowa główna odrzuca różne wersje koła w obu repozytoriach |
| Jednostki | `systemd-run --user --scope --collect --unit=nexus-agent-run-<run_id> --slice=nexus-agent-runs.slice` (zadania programów: `nexus-agent-task-<task_id>`); `MemoryMax` z planu (domyślnie 4G), `MemorySwapMax=0`, `TasksMax=512`, `CPUQuota=400%`, `RuntimeMaxSec` = limit przebiegu; plasterek z limitem sumarycznym < pamięć serwera − rezerwa usług (kontrola `budżet pamięci`) |
| Konto | procesy wewnątrz piaskownicy na koncie `nexus-sandbox` (wymaganie „procesy na koncie `nexus-sandbox`”); konto usługi `nexus-agent` |
| Sieć | pusta przestrzeń sieciowa; internet tylko przez proxy (gniazdo w katalogu przebiegu) z `nexus_security.egress` |
| Workspace | git serwera, polecenia, klon i terminal w procesach `nexus-workspace` przez `nexus_agent_sandbox`: jednostki `nexus-workspace-git-<request_id>` (`RuntimeMaxSec=30`), `nexus-workspace-clone-<project_id>`, `nexus-workspace-term-<session_id>` w `nexus-workspace-sandbox.slice` |
| Przy niedostępnej piaskownicy | produkcja nie uruchamia przebiegu (`503 usluga-niedostepna`); `doctor` `piaskownica` czerwony przy `DANACO_NEXUS_2_SANDBOX_NETWORK=host` na produkcji |

### 7.2 Wymagania piaskownicy (testy `nexus-agent/tests/piaskownica/`, znacznik `serwer`, `DANACO_NEXUS_2_REQUIRE_SANDBOX=1`)

| Nr | Wymaganie | Asercja testu | Źródło |
|---|---|---|---|
| Wymaganie 1 | brak sieci hosta | `connect(127.0.0.1:<port>)`, `:6335`, `:9211` — błąd | `piaskownica.py:888` |
| Wymaganie 2 | internet tylko przez proxy z odmową adresów prywatnych, pętli, łącza lokalnego, własnych, po przekierowaniu i rozwiązaniu nazwy | CONNECT do 10.77.0.2:443, publicznego adresu serwera, `[::1]`, `169.254.169.254`, portu 22 — 403 proxy | nr 44 |
| Wymaganie 3 | środowisko od zera; klucz API Anthropic wyłącznie w procesie usługi wywołującym Agent SDK | brak `DANACO_NEXUS_2_*`, `DATABASE*`, `PG*`, `CREDENTIALS_DIRECTORY` i klucza API Anthropic w środowisku każdego procesu piaskownicy | `--clearenv` |
| Wymaganie 4 | niewidoczne: kod usług, `<katalog projektów>`, `/root`, domy kont, `/etc` poza wykazem, dane innych kont | `stat` — `ENOENT` dla wykazu | `ETC_DOZWOLONE` |
| Wymaganie 5 | pliki sekretów łańcucha przykryte | rozmiar 0 dla każdego pliku z `pliki_sekretow()` | `piaskownica.py:904` |
| Wymaganie 6 | zapis tylko: projekt, zapis sesji Agent SDK projektu, katalog przebiegu, gniazdo proxy | zapis do `/usr`, `<katalog programów>`, `/etc`, `$HOME` serwera — `EROFS`/`ENOENT` | — |
| Wymaganie 7 | `.git` przez `--bind-fd` z `O_PATH|O_NOFOLLOW` | podmiana dowiązaniem między sesjami nie zmienia celu (test podmiany dowiązaniem w łatce) | nr 53 |
| Wymaganie 8 | git na repozytorium użytkownika w `bwrap`: `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, `core.hooksPath=/dev/null`, `core.attributesFile=/dev/null`, `core.fsmonitor=false`, `core.pager=cat`, `--no-ext-diff`, `--no-textconv`; zapis i odczyt `.git` z `O_NOFOLLOW` | `.git/config` z `diff.external=<skrypt tworzący plik znacznik>` — po `status`/`diff` brak pliku znacznika poza piaskownicą (w `nexus-agent` i `nexus-workspace`) | nr 54 |
| Wymaganie 9 | przeglądarka agenta (sterownik i Chromium) w `bwrap`, profil w katalogu przebiegu | `NSpid` z dwoma poziomami; `environ` bez `DANACO_NEXUS_2_*` | nr 55 |
| Wymaganie 10 | most MCP: ≤ 4 połączenia, ≤ 32 uruchomienia na przebieg | 5. połączenie zamknięte, 33. uruchomienie odrzucone | nr 56 |
| Wymaganie 11 | zrzut pamięci wyłączony | `ulimit -c` = 0 twardo | `prlimit` |
| Wymaganie 12 | brak sierot po śmierci workera | `kill -9` workera — po 5 s `systemctl --user list-units 'nexus-agent-*'` puste | `--die-with-parent` |
| Wymaganie 13 | własna przestrzeń PID, nazwa hosta `nexus` | `ps` widzi tylko przebieg; `hostname` = `nexus` | `--unshare-all` |
| Wymaganie 14 | limity per przebieg i zadanie (7.1) | alokacja 2× `MemoryMax` — przebieg `failed` z `oom`, worker żyje; pętla `fork` — `failed`, inne przebiegi trwają | audyt 06: proces roboczy bez limitów i utwardzenia |
| Wymaganie 15 | seccomp: `EPERM` dla `keyctl`, `add_key`, `request_key`, `bpf`, `perf_event_open`, `userfaultfd`, `kexec_load`, `init_module`, `finit_module`, `delete_module`, `open_by_handle_at`, `name_to_handle_at`; `ptrace` dozwolony (debuger Kod) | `ctypes.syscall` dla każdej pozycji — `EPERM` | nowe |
| Wymaganie 16 | przebieg konta A nie widzi danych konta B | dwa przebiegi równoległe; ścieżki B — `ENOENT` | Zasada 8 |
| Wymaganie 17 | `no_new_privs` | `sudo -n true` — błąd; `NoNewPrivs: 1` | `bwrap` |
| Wymaganie 18 | produkcja nie startuje przebiegu bez piaskownicy | brak `bwrap` albo `siec=host` — odmowa; `doctor piaskownica` czerwony | nowe |
| Wymaganie 19 | token konta modelu nie zostaje w katalogach zapisywalnych | `gitleaks dir` katalogu projektu i przebiegu po przebiegu — 0 | nr 42 (uwaga) |
| Wymaganie 20 | `run_program` z twardym limitem czasu i zabiciem grupy | `sleep 3600` z `limit_s=2` — koniec ≤ 4 s, brak procesu | `tools/programy.py:1065` |
| Wymaganie 21 | procesy na koncie `nexus-sandbox` | `id -u` po odwzorowaniu ≠ UID `nexus-agent`; plik usługi 0600 — `EACCES` | nowe (wykonalność — prototyp w kroku „Jednostki przejściowe `nexus-agent-run-*` i `nexus-agent-task-*`” planu `agent-nexus`) |
| Wymaganie 22 | kontekst narzędzi bez właściciela nie powstaje | `ToolContext()` bez `owner_sub` — `TypeError` | nr 61 |
| Wymaganie 23 | szablon generatywny kończy się oznaczeniem pochodzenia i używa tylko wag `commercial_ok=true` | znacznik IPTC obecny; `sprawdz-licencje-modeli.py` kod 0 | zagrożenia „wagi niekomercyjne w płatnej usłudze” i „treść AI bez oznaczenia (AI Act art. 50 ust. 2, od 2.08.2026)” |
| P24 | zadanie przeglądarki na urządzeniu (Nexus One) nie wykona działania z klas 1–10 bez `confirmation.response` z gestem użytkownika | `tests/e2e/test_browser_contract.py` w kontroli jakości przedsionka `nexus-agents` | zagrożenie „płatność, wysyłka formularza, odczyt hasła w przeglądarce bez zgody” |

Wymagania od „brak sieci hosta” do „zapis tylko: projekt, zapis sesji Agent SDK projektu, katalog przebiegu”, wymaganie „git na repozytorium użytkownika w `bwrap`”, wymagania od „zrzut pamięci wyłączony” do „limity per przebieg i zadanie”, wymaganie „`no_new_privs`” i wymaganie „produkcja nie startuje przebiegu bez piaskownicy” obowiązują także procesy `nexus-workspace` (CI `nexus-workspace` uruchamia wymagania od „brak sieci hosta” do „zapis tylko: projekt, zapis sesji Agent SDK projektu, katalog przebiegu” oraz od „zrzut pamięci wyłączony” do „własna przestrzeń PID, nazwa hosta `nexus`” na przypiętym kole — kryterium kroku „Pakiety klienckie i biblioteka piaskownicy” planu `agent-nexus`).

### 7.3 Instancje klientów Builder (`nexus-builder/tests/instances/test_izolacja.py`, znacznik `serwer`)

| Nr | Wymaganie | Asercja |
|---|---|---|
| Wymaganie 1 | `builder-instance@<id>`: `User=bi-<id>`, `NoNewPrivileges`, `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp`, `ReadWritePaths` tylko katalog instancji, `MemoryMax`, `TasksMax`, `CPUQuota` | `systemctl show` = szablon; `systemd-analyze security` ≤ 4,0 |
| Wymaganie 2 | `IPAddressDeny` jak zagrożenie „instancja klienta sięga do usług wewnętrznych przez pętlę zwrotną”; baza i Valkey przez gniazdo | połączenia do `127.0.0.1:<port>`, `:6335`, `:9211`, `10.77.0.1` — błąd |
| Wymaganie 3 | rola `bi_<id>` bez `CONNECT` do innych baz, bez `CREATEROLE`, `CREATEDB`, `rolsuper` | `psql -U bi_a -d bi_b` — odmowa |
| Wymaganie 4 | pomocnik `sudo` tylko z wykazu poleceń i UUID | jak zagrożenie „wstrzyknięcie argumentów do pomocnika `sudo`” |
| Wymaganie 5 | `secrets.env` 0600 właściciela instancji | `stat -c '%a %U'` = `600 bi-<id>` |
| Wymaganie 6 | `ask` TLS: 200 tylko `verified`/`active`, 10/min na konto | jak zagrożenia „przejęcie domeny po zmianie DNS, certyfikat dla cudzej nazwy” i „wyczerpanie limitów ACME” |

---

## 8. `audit_log` działań nieodwracalnych

### 8.1 Umiejscowienie i przepływ

```mermaid
flowchart LR
  A["działanie w składniku<br/>(transakcja)"] -->|INSERT w tej samej transakcji| L["app.audit_log<br/>baza nexus_&lt;id&gt;"]
  L -->|forwarder: forwarded_at IS NULL| P["POST /api/platform/v1/internal/audit-entries<br/>(partia ≤ 500, idempotentnie po id)"]
  P --> C["app.audit_log<br/>baza nexus_platform"]
  C -->|GET /api/platform/v1/internal/audit/accounts/{sub}| H["Nexus Home<br/>GET /api/home/v1/activity"]
  C --> O["panel operatora<br/>/api/platform/v1/operator/audit"]
```

| Element | Ustalenie |
|---|---|
| Zapis | `nexus_security.audit.record()` w transakcji działania: wpis nie powstaje bez działania i odwrotnie; odmowy (`outcome=denied`) zapisuje osobna krótka transakcja |
| Przekazanie | wątek `audit_forwarder` w procesie `worker`/`events` składnika; trasa `POST /api/platform/v1/internal/audit-entries` (zakres `nexus.platform.internal`, `x-nexus-clients`: wszystkie `nexus-<id>-service`); po `201` ustawia `forwarded_at` |
| Odczyt dla klienta | Home BFF `GET /api/home/v1/activity?cursor=&limit=` — `GET /api/platform/v1/internal/audit/accounts/{sub}` (`x-nexus-clients: [nexus-home-service]`); pola widoczne: czas, aplikacja, działanie, wynik, kto (`ty`, `Agent Nexus`, `operator`, `system`) |
| Odczyt dla operatora | panel `GET /api/platform/v1/operator/audit?sub=&component=&action=` (rola `audit.read`) |
| Kontrole | `doctor audit`: przeliczenie łańcucha dobowego per składnik; wiek najstarszego wpisu z `forwarded_at IS NULL` > 15 min — ostrzeżenie, > 2 h — błąd |

### 8.2 Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)

```sql
CREATE TABLE audit_log (
  id              uuid        PRIMARY KEY,          -- UUIDv7
  time            timestamptz NOT NULL,
  component       text        NOT NULL,             -- <id> kodu: identity, mail, agent…
  action          text        NOT NULL,             -- <obiekt>.<czynność> z katalogu 8.3
  outcome         text        NOT NULL CHECK (outcome IN ('success','denied','failed')),
  actor_type      text        NOT NULL CHECK (actor_type IN ('user','agent_run','operator','system')),
  actor_id        text,                             -- sub, client_id usługi albo NULL
  subject_sub     text,                             -- sub konta albo pseudonim 'p:<hex>' po usunięciu
  org_id          uuid,
  run_id          uuid,
  request_id      uuid,
  target_type     text,
  target_id       text,                             -- identyfikator, nigdy treść
  details         jsonb       NOT NULL DEFAULT '{}',-- schemat per action, bez treści
  ip_prefix       cidr,                             -- /24 IPv4, /48 IPv6
  auth_context    jsonb,                            -- amr, auth_time, client_id, act.sub
  prev_hash       bytea       NOT NULL,
  entry_hash      bytea       NOT NULL,             -- SHA-256(prev_hash || JSON kanoniczny RFC 8785 wpisu)
  forwarded_at    timestamptz
);
CREATE INDEX audit_log_subject ON audit_log (subject_sub, time DESC);
CREATE INDEX audit_log_action  ON audit_log (action, time);
CREATE INDEX audit_log_pending ON audit_log (time) WHERE forwarded_at IS NULL;
```

Uprawnienia: `nexus_<id>_app` — `INSERT`, `SELECT`, `UPDATE (forwarded_at)`; `nexus_<id>_maintenance` — `UPDATE (subject_sub, ip_prefix)`, `DELETE` (retencja 24 miesiące). Łańcuch: kolejność wstawiania pod `pg_advisory_xact_lock(<stała składnika>)`; przy pseudonimizacji łańcuch nie jest przeliczany — wpis `audit.chain_rewritten` z zakresem identyfikatorów zapisuje zmianę, a `doctor audit` weryfikuje łańcuch z zapisanym odwzorowaniem (`details.rewritten_ids`). Magazyn centralny ma ten sam DDL z kolumną `received_at` zamiast `forwarded_at`.

### 8.3 Katalog działań rejestrowanych (minimum)

| Składnik | `action` |
|---|---|
| `tozsamosc` | `account.created`, `account.disabled`, `account.enabled`, `account.deletion_requested`, `account.purged`, `password.changed`, `password.reset`, `mfa.enabled`, `mfa.disabled`, `passkey.added`, `passkey.removed`, `device_key.created`, `device_key.revoked`, `session.revoked_all`, `oauth_consent.granted`, `token.exchanged`, `login.blocked`, `export.requested`, `export.downloaded` |
| `home` | `legal.acknowledged` (rozdział „Obowiązek informacyjny o dostawcy modelu”), `account.purged` |
| `platnosci` | `subscription.started`, `subscription.cancelled`, `plan.changed`, `credits.adjusted_manually`, `customer.anonymized`, `account.purged` |
| `platforma` | `operator.action`, `operator.denied`, `release.promoted`, `release.rolled_back`, `secret.rotated`, `audit.chain_rewritten`, `audit.pseudonymized` |
| `mail` | `mailbox.created`, `mailbox.deleted`, `message.sent_by_agent`, `folder.emptied`, `forwarding.changed`, `alias.changed`, `account.purged` |
| `cloud`, `photos` | `file.deleted_permanently`, `trash.emptied`, `share.public_created`, `share.revoked`, `account.purged` |
| `calendar`, `contacts` | `calendar.deleted`, `addressbook.deleted`, `event.deleted_by_agent`, `contacts.merged_by_agent`, `account.purged` |
| `password` | `vault.exported`, `vault.item_deleted`, `vault.shared`, `account.purged` |
| `wallet` | `pass.deleted`, `account.purged` |
| `chat` | `conversation.deleted`, `message.deleted_for_all`, `account.purged` |
| `one` | `sync.data_deleted`, `account.purged` |
| `search` | `history.cleared`, `account.purged` |
| `agent-nexus` | `interaction.approved`, `interaction.rejected` (prośby `kind='approval'`), `mail.send_requested`, `chat.send_requested`, `calendar.delete_requested`, `contacts.merge_requested`, `conversation.deleted`, `run.cancelled_by_operator`, `program.network_denied` (próbkowane 1/100), `model_license.blocked`, `account.purged` |
| `memory` | `grant.created`, `grant.revoked`, `memory.item_deleted`, `memory.wiped`, `tenant.purged`, `cli_session.snapshot_restored`, `account.purged` |
| `workspace` | `workspace.deleted`, `member.removed`, `ownership.transferred`, `code_project.deleted`, `account.purged` |
| `builder` | `site.published`, `site.unpublished`, `site.deleted`, `site.suspended`, `deployment.rolled_back`, `domain.added`, `domain.verified`, `domain.removed`, `domain.revoked`, `instance.created`, `instance.updated`, `instance.update_reverted`, `instance.suspended`, `instance.deleted`, `instance.admin_link_issued`, `sudo_helper.invoked`, `account.purged` |
| `studio`, `video`, `ai` | `asset.deleted_permanently`, `project.deleted`, `account.purged`; w `video` także `render.deleted` |
| `audio` | `asset.deleted_permanently`, `project.deleted`, `transcript.deleted`, `voice_clone.created` (`consent_id`, SHA-256 dokumentu), `voice_clone.revoked`, `voice_clone.deactivated`, `voice_clone.sample_purged`, `account.purged` |
| `agents` | `agent.deleted`, `agent.version_created` (tylko `scope=org`), `automation.enabled`, `automation.disabled`, `automation.deleted`, `automation.write_access_granted`, `browser_step.confirmed`, `browser_step.rejected`, `browser_step.expired`, `browser_task.cancelled_by_user`, `browser_channel.denied`, `account.automations_stopped`, `account.purged` (pełny opis pól — `docs/architecture/agents.md`, rozdział „Model danych (PostgreSQL, schemat `agents`)”) |

Działania z katalogu wykonywane przez użytkownika w przeglądarce wymagają `auth_time` ≤ 600 s tam, gdzie są nieodwracalne dla konta (hasło, MFA, passkeys, eksport, usunięcie konta, `vault.exported`, `trash.emptied`, `workspace.deleted`, `ownership.transferred`, `site.deleted`, `instance.deleted`).

---

## 9. Retencja danych

### 9.1 Mechanizm

Każdy składnik z danymi ma jednostkę `<id>-retencja` + `.timer` (codziennie, przesunięcie losowe 0–60 min), rola `nexus_<id>_maintenance`, szkielet `nexus_security.retention`, metryka `nexus_<id>_retention_deleted_total{kind}`. Kontrola `doctor` `retencja`: ostatnie udane wykonanie > 48 h — błąd. Okresy oznaczone „nowe” wchodzą do polityki prywatności 2.0 (decyzja właściciela 9).

### 9.2 Okresy

| Składnik | Dane | Okres |
|---|---|---|
| `tozsamosc` | konto | do usunięcia; potem nagrobek `status=deleted` bez danych osobowych bezterminowo |
| `tozsamosc` | sesje przeglądarki; kody / access / refresh | 30 dni lub 7 dni bezczynności; 60 s / 15 min / 30 dni |
| `tozsamosc` | klucze urządzeń `nxd_` | do odwołania, najwyżej 90 dni bezczynności (nowe) |
| `tozsamosc` | tokeny odzyskiwania / potwierdzenia; liczniki prób | 30 min / 24 h; TTL okna 15 min |
| `tozsamosc` | `security_events` | 400 dni; po usunięciu konta z `account_id = NULL` |
| `tozsamosc` | `deletions`, `deletion_receipts` | 30 dni po `identity.account.purged` (nowe), potem tylko nagrobek i `audit_log` |
| `tozsamosc` | archiwum eksportu | 7 dni od `identity.account.export_ready` |
| `home` | potwierdzenia informacyjne (`legal_acknowledgement`) | czas konta + 6 lat (nowe; do potwierdzenia przez radcę) |
| `platnosci` | faktury, subskrypcje, zdarzenia rozliczeniowe | 5 lat od końca roku podatkowego (art. 86 Ordynacji podatkowej) |
| `platnosci` | księga kredytów | czas konta + przedawnienie roszczeń |
| `platforma` | dzienniki aplikacji (journald, Loki); surowe dzienniki serwera Caddy z IP | 30 dni; 14 dni, agregaty SEO bez IP bezterminowo (nowe) |
| `platforma` | `audit_log` centralny i lokalne | 24 miesiące; pseudonimizacja po usunięciu konta (nowe) |
| `platforma` | kopie zapasowe | wyłącznie w zatwierdzonej automatyzacji (dziś brak — rozdział „Kopie zapasowe a polityka”) |
| `witryna` | formularz kontaktu | do załatwienia + przedawnienie (czynność „Obsługa formularza kontaktu”) |
| `mail` | skrzynka; Kosz i Spam; kolejka wysyłki (bez treści); dzienniki Stalwarta | do usunięcia; 30 dni (nowe); 1 rok w stanie końcowym; 30 dni |
| `one` | dane Sync; historia przeglądania | do usunięcia; 90 dni (nowe, ustawienie serwera Sync) |
| `cloud` | pliki; Kosz; wersje | do usunięcia; 30 dni; 30 dni i ≤ 10 % przestrzeni planu (nowe) |
| `photos` | miniatury, metadane EXIF z GPS | razem z plikiem źródłowym |
| `calendar`, `contacts` | wydarzenia, zadania, notatki, kontakty; kosz notatek | do usunięcia; 30 dni (nowe) |
| `password` | sejf (szyfrowanie po stronie klienta); kosz sejfu | do usunięcia; 30 dni (nowe) |
| `chat` | wiadomości | do usunięcia; pliki w Cloud nadawcy |
| `search` | indeks; historia zapytań | wpis usuwany ≤ 60 s od usunięcia obiektu; 30 dni, wyłączalna (nowe) |
| `agent-nexus` | rozmowy, przebiegi, `tool_calls`; `run_events`; katalog roboczy | do usunięcia rozmowy; 90 dni po zakończeniu przebiegu; usuwany po przebiegu |
| `agent-nexus` | `agent.interactions` | `selection`/`question`/`choice` wygasają po 1 h; `approval` po 7 dniach (`expired`), rozstrzygnięte 30 dni |
| `agent-nexus` | zapis sesji Agent SDK rozmów zatrzymanych z braku kredytów | 24 h |
| `ai` | nagranie głosu; `ai.voice_sessions`; `ai.jobs` | usuwane po rozpoznaniu; 13 miesięcy; 90 dni |
| `memory` | elementy pamięci, osadzenia, migawki sesji Agent SDK; dziennik dostępu | do usunięcia; po utracie Premium 90 dni (9.4); 12 miesięcy (nowe) |
| `workspace`, `builder`, `studio`, `video`, `audio` | dane usług | do usunięcia; po utracie Premium 90 dni (9.4) |
| `builder` | wersje strony; domeny `removed`; dzienniki hostingu z IP; `usage_reports` | 50 na stronę; 90 dni (nowe); 14 dni; 5 lat |
| `studio` | zasoby usunięte miękko; `renders` | 30 dni; 13 miesięcy, potem anonimizacja `params` |
| `video`, `audio` | podglądy klatek; katalog roboczy | 24 h; po zadaniu |
| `audio` | próbka i model klonu; rekord zgody bez próbki | do cofnięcia, usunięcie ≤ 24 h; czas klonu + 3 lata od cofnięcia (nowe; do potwierdzenia przez radcę) |
| `agents` | `automation_runs`; `browser_tasks`; `browser_task_steps` | 90 dni; 90 dni (nowe); 30 dni |

### 9.3 Kopie zapasowe a polityka

Polityka 1.3 obiecuje, że dane usunięte znikają z kopii najpóźniej po 14 dniach, a na serwerze nie ma zatwierdzonej automatyzacji kopii (sprawa „Kopie zapasowe” z `docs/adr/0015-support-and-operations.md`). Polityka 2.0 opisuje stan rzeczywisty: dopóki właściciel nie zatwierdzi automatyzacji, zdanie o kopiach jest usuwane; po zatwierdzeniu — okres retencji kopii z tej automatyzacji. Ten dokument nie tworzy kopii ani punktów cofnięcia.

### 9.4 Utrata Premium — jedna oś czasu

| Dzień | Stan | Powiadomienie (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) |
|---|---|---|
| 0 (`billing.entitlements.changed` z `plan=free`) | dane usług Premium tylko do odczytu, eksport i usuwanie dostępne; indeksowanie, automatyzacje i przebiegi zatrzymane (`402 wymagany-premium`); publikacje Builder wycofane po karencji (rozstrzygnięcie „Cennik i lejek”); instancje `suspended` | e-mail i centrum powiadomień z terminem i odnośnikiem eksportu |
| 60, 76, 89 | jak wyżej | przypomnienia (30, 14, 1 dzień) |
| 90 | usunięcie danych usług Premium tą samą funkcją co odbiorca `identity.account.deleted` (zakres: dane usługi, nie konto); zdarzenie `<id>.tenant.purged` | potwierdzenie |
| powrót przed 90. dniem | dane wracają; automatyzacje nie wznawiają się same | — |

Pliki wyników w Cloud (`Nexus/<Usługa>/`) zostają w Cloud użytkownika w ramach przestrzeni Free.

---

## 10. Usunięcie konta we wszystkich aplikacjach — jedna procedura

### 10.1 Właściciel i uczestnicy

Właścicielem procedury jest `nexus-identity` (moduł `deletion/`, krok „Procedura usunięcia konta” planu `tozsamosc`). Nexus Home daje ekran (`DeleteAccountFlow`, krok „Eksport i usunięcie konta: przepływy interfejsu” planu `home`) i wywołuje API identity. Odbiorcami z obowiązkiem potwierdzenia są 22 składniki z `deletion_consumers` (`clients/deletion-consumers.json`, `docs/architecture/overview.md`, podrozdział „Usunięcie konta i eksport danych”): `home`, `billing`, `platform` (moduł `support`: anonimizacja zgłoszeń, część eksportu `support-tickets.json`), 10 aplikacji Free (`mail`, `one`, `cloud`, `photos`, `calendar`, `contacts`, `password`, `wallet`, `chat`, `search`) i 9 usług Premium (`agent`, `ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents`). Platforma jest dodatkowo konsumentem `identity.account.purged` (pseudonimizacja magazynu centralnego `audit_log`, krok „konsument `identity.account.purged`: pseudonimizacja `subject_sub` i usunięcie `ip_prefix` w magazynie centralnym” w tabeli przebiegu).

### 10.2 Przebieg

```mermaid
sequenceDiagram
  autonumber
  participant H as nexus-home (BFF)
  participant I as nexus-identity
  participant AG as nexus-agent
  participant AS as nexus-agents
  participant S as szyna zdarzeń
  participant C as odbiorca (22)
  participant P as nexus-platform
  H->>I: POST /api/identity/v1/me/deletion (auth_time ≤ 600 s, „USUWAM”)
  I->>AG: POST /api/agent/v1/internal/accounts/{sub}/stop-runs
  I->>AS: POST /api/agents/v1/internal/accounts/{sub}/stop-runs
  Note over I: 409 konflikt → koniec, konto bez zmian
  I->>I: transakcja: status=deleting, cofnięcia, deletion_receipts, event_outbox
  I->>S: identity.account.deleted, identity.session.revoked
  S->>C: identity.account.deleted (grupa <id>.events)
  C->>C: usuń dane → pseudonimizuj audit_log → audit account.purged
  C->>I: POST …/internal/deletions/{sub}/receipts/{skladnik} {deletion_id, result: deleted}
  Note over I,C: brak potwierdzenia → ponowna publikacja (krok „ponawianie publikacji dla odbiorców bez potwierdzenia”)
  I->>I: usunięcie danych tożsamości, nagrobek status=deleted
  I->>S: identity.account.purged
  S->>P: identity.account.purged → pseudonimizacja magazynu centralnego
```

| Krok | Kto | Działanie | Warunek przejścia |
|---|---|---|---|
| 0 | `home` | ekran: `auth_time` ≤ 600 s (MFA, gdy włączone), słowo `USUWAM`; kontrola wstępna `GET /api/home/v1/account/deletion/preflight` — właściciel przestrzeni Workspace z innymi członkami dostaje listę przestrzeni do przekazania lub usunięcia (`409 konflikt`, `conflict=workspace_owner`) | brak blokad |
| 1 | `tozsamosc` — `agent`, `agents` | `stop-runs`: przebiegi `starting` — `cancelled`, trwające — `cancel_requested`, czekanie do 20 s, blokada nowych przebiegów; w `nexus-agents` wyłączenie automatyzacji, anulowanie zadań przeglądarki, zamknięcie kanałów urządzeń | oba `200`; `409 konflikt` (`conflict=runs_in_progress`) — procedura przerwana, konto bez zmian (audyt 06: usunięcie konta bez zatrzymania przebiegów) |
| 2 | `tozsamosc` | jedna transakcja: `accounts.status=deleting`, cofnięcie sesji, rodzin, refresh, kluczy urządzeń; `deletions` (`status=requested`, `notify_address` szyfrowany `nexus_security.crypto`); `deletion_receipts` dla 22 odbiorców; `event_outbox`: `identity.account.deleted`, `identity.session.revoked`; `audit` `account.deletion_requested` | zatwierdzenie (audyt 06: usunięcie konta kasuje rekord przed danymi — rekord konta nie znika przed danymi) |
| 3 | każdy składnik | lista odrzuceń `sub` i `sid` z obu zdarzeń: `401 konto-nieaktywne` w ≤ 5 s | — |
| 4 | 22 odbiorców | obsługa `identity.account.deleted` w grupie `<id>.events` (idempotentnie po `deletion_id`): usunięcie danych w kolejności pochodne — główne — konto w magazynie zewnętrznym (Stalwart, Nextcloud, Stripe); pseudonimizacja własnego `audit_log` (`subject_sub` — `p:<HMAC-SHA256(klucz_pseudonimizacji, sub)>`, `ip_prefix` — NULL); wpis `account.purged` z pseudonimem i liczbami w `details`; potwierdzenie `receipts` | potwierdzenie wyłącznie po usunięciu; także dla konta nieznanego; 404 magazynu nie jest potwierdzeniem (audyt 06: usuwanie danych Sync trafia do złej usługi) |
| 5 | `tozsamosc` | ponawianie publikacji dla odbiorców bez potwierdzenia: 1 min, 5 min, 30 min, 2 h, 8 h, potem co 24 h bez limitu (audyt 06: usuwanie danych Sync porzucane po 40 próbach); `doctor` `usunięcia kont`: > 6 h ostrzeżenie, > 48 h błąd | komplet potwierdzeń |
| 6 | `tozsamosc` | sprawdzenie kompletu potwierdzeń z `result=deleted` dla wszystkich wpisów `deletion_receipts` | komplet; brak — krok „ponawianie publikacji dla odbiorców bez potwierdzenia” |
| 7 | `tozsamosc` | transakcja końcowa: dane tożsamości usunięte, nagrobek `status=deleted`; `identity.account.purged` (`deletion_id`, `purged_at`, `confirmed`); e-mail potwierdzenia na `notify_address` (lista aplikacji, informacja o fakturach zachowanych 5 lat), potem `notify_address = NULL` | wysłane |
| 8 | `platforma` | konsument `identity.account.purged`: pseudonimizacja `subject_sub` i usunięcie `ip_prefix` w magazynie centralnym, wpis `audit.pseudonymized` | `doctor`: 0 wierszy z jawnym `sub` konta po 1 h |

Konto próbne (`reason=trial_expired`) i konto usuwane przez operatora (`reason=operator`) przechodzą tę samą procedurę od kroku „`stop-runs`” z `actor_type=system`/`operator`. Klucz pseudonimizacji: sekret `pseudonimizacja-klucz` w `sekrety/` każdego składnika i środowiska, wspólna wartość w obrębie środowiska (żeby wpisy jednego konta łączyły się w rozliczalności), rotacja wyłącznie po incydencie.

### 10.3 Uzupełnienia kontraktu identity (naniesione w `docs/architecture/identity.md` (podrozdział A.8) i `docs/architecture/overview.md`, podrozdział „Usunięcie konta i eksport danych”)

| Trasa albo pole | Port | Zakres i klienci | Odpowiedź |
|---|---|---|---|
| `POST /api/agents/v1/internal/accounts/{sub}/stop-runs` | 9451 | `nexus.agents.internal`; `x-nexus-clients: [nexus-identity-service]` | `200 {"stopped": n, "running": 0}`; `409 konflikt` (`conflict=runs_in_progress`) |
| `deletion_consumers.stop_runs_url` | — | tylko `agent`, `agents` | — |
| `deletions.notify_address` | — | szyfrowany `nexus_security.crypto`, usuwany po wysłaniu e-maila potwierdzenia | — |

### 10.4 Co usuwa każdy odbiorca

| Odbiorca | Dane usuwane | Test pozostałości (tabele i magazyny sprawdzane w `conformance/account-deletion`) |
|---|---|---|
| `home` | `account_profile`, `shared_preferences`, `app_settings`, `app_tile_layout`, `onboarding_*`, `account_notice`, `export_part`, `share_item`, subskrypcje push, centrum powiadomień, sesje BFF; `legal_acknowledgement` pseudonimizowane (retencja 6 lat) | `profile`, `preferences`, `settings`, `push_subscriptions`, `notifications` |
| `platform` | zgłoszenia wsparcia konta (anonimizacja `support_tickets`), część eksportu `support-tickets.json`; magazyn centralny `audit_log` pseudonimizowany po `identity.account.purged` | `support_tickets`, `audit_log` (jawne `sub`) |
| `billing` | anulowanie subskrypcji, usunięcie metod płatności i klienta Stripe (anonimizacja), migawki, liczniki, rezerwacje; faktury i księga kredytów z pseudonimem | `subscriptions_active`, `snapshots`, `usage_counters`, `stripe_customer` |
| `mail` | konto Stalwart (poczta, kalendarze, kontakty, notatki, zadania), hasła aplikacji, konfiguracje skrzynek zewnętrznych; nagrobek adresu (skrót) | `stalwart_account`, `app_passwords`, `external_accounts` |
| `one` | `sync_entities`, `sync_accounts`, `history_index_entries`, `devices_cache` | jak wyżej |
| `cloud` | konto Nextcloud (`occ user:delete`), hasła aplikacji, liczniki | `nextcloud_user`, `files`, `app_passwords` |
| `photos` | metadane, albumy, miniatury `renditions/<sub>` | `photos`, `albums`, `renditions_files` |
| `calendar`, `contacts` | dane pomocnicze (`reminder_schedule`, cache); dane JMAP znikają z kontem Stalwart | `reminders`, `cache` |
| `password` | `breach_checks`, metadane (sejf znika z danymi Sync) | `breach_checks`, `metadata` |
| `wallet` | przepustki, przypomnienia, cache widoków | `passes`, `reminders` |
| `chat` | wiadomości autora (nagrobek w rozmowach grupowych), członkostwa, ustawienia, kursory | `messages`, `memberships`, `settings` |
| `search` | dokumenty indeksu, punkty kontrolne, ustawienia, historia zapytań | `documents`, `history` |
| `agent` | rozmowy, wiadomości, przebiegi, `run_segments`, `run_events`, `tool_calls`, `tasks`, `interactions` (także `approval` oczekujące), lokalne zapisy sesji Agent SDK, pamięć budów, katalogi robocze | 11 liczników z `docs/architecture/agent-nexus.md` |
| `ai` | schemat `ai` (sesje głosowe, zadania, prośby o zaznaczenie, załączniki incognito) | `voice_sessions`, `jobs`, `attachments` |
| `memory` | najemca, kolekcja Qdrant (`count(owner_id)`), elementy, źródła, preferencje, zgody, dziennik dostępu, migawki sesji Agent SDK | `items`, `qdrant_points`, `grants`, `access_log`, `snapshots` |
| `workspace` | członkostwa; przestrzenie `personal` i `project` bez innych członków; projekty kodu na dysku; zaproszenia | `memberships`, `workspaces_owned`, `code_projects_dirs` |
| `builder` | strony, wersje, wdrożenia, bloby, domeny (`removed`), instancje (pomocnik `delete`: baza `bi_<id>`, rola, konto `bi-*`, fragment Caddy, katalog) | `sites`, `domains_active`, `instances`, `system_users` |
| `studio` | schemat `studio` (projekty, `assets`, `renders`) | `projects`, `assets`, `renders` |
| `video`, `audio` | `media.*` z `service='video'`/`'audio'`, transkrypty, klony (`media.voices`) z próbkami; rekord zgody pseudonimizowany | `projects`, `renders`, `transcripts`, `voice_samples` |
| `agents` | definicje, wersje (bez wersji organizacji), automatyzacje, uruchomienia, zadania i kroki przeglądarki | `agents`, `automations`, `browser_tasks` |

### 10.5 Kryterium całości

E2E `repozytorium/testy-e2e/usuniecie-konta.spec.ts` na przedsionku ekosystemu (krok „E2E usunięcia konta i eksportu na całym ekosystemie”): konto z danymi w każdej z 19 aplikacji i usług — usunięcie — `identity.account.purged` w ≤ 15 min; test pozostałości = 0 u 22 odbiorców; Qdrant `count(owner_id)` = 0; brak katalogu miniatur, instancji Builder, bazy `bi_*`, konta `bi-*`, próbek głosu; klient Stripe zanonimizowany; logowanie `401`; stary access token `401 konto-nieaktywne`; `platform` `audit_log` bez jawnego `sub`.

---

## 11. Eksport danych (art. 15 ust. 3 i art. 20 RODO)

| Krok | Kto | Działanie |
|---|---|---|
| 0 | `home` — `tozsamosc` | wybór aplikacji (domyślnie wszystkie), `auth_time` ≤ 600 s, limit 1 eksport na 24 h; `POST /api/identity/v1/me/exports` — `202 {export_id}`; `audit` `export.requested` |
| 1 | `tozsamosc` | `identity.account.export_requested` (`export_id`, `deadline` = +72 h, `required_parts`) |
| 2 | składniki z `required_parts` | budowa części (`nexus_security.privacy.build_part`) i `PUT /api/identity/v1/internal/exports/{export_id}/parts/{skladnik}` (ZIP, `Repr-Digest: sha-256=…`, odpowiedź `201`) |
| 3 | `tozsamosc` | archiwum ZIP `<skladnik>/…` z `manifest.json` (składnik, formaty, suma, stan części); część brakująca po terminie — stan `failed` w manifeście i możliwość ponowienia jednej części; `identity.account.export_ready`; powiadomienie (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”); pobranie z ponownym uwierzytelnieniem, `audit` `export.downloaded` |
| 4 | `tozsamosc` | usunięcie archiwum po 7 dniach; archiwum nie liczy się do przestrzeni planu |

| Składnik | Część eksportu (formaty otwarte) |
|---|---|
| `tozsamosc` | profil, urządzenia, zgody OIDC, `security_events` konta, `audit_log` konta (JSON) |
| `home` | preferencje, ustawienia aplikacji, potwierdzenia informacyjne (JSON) |
| `billing` | faktury PDF, księga kredytów CSV, `transactions.json` |
| `mail` | `mbox` per folder, Sieve, ustawienia JSON |
| `one` | `bookmarks.html` (Netscape), `history.json` |
| `cloud` | pliki z drzewem katalogów i `manifest.json` |
| `photos` | oryginały z EXIF, `albums.json` |
| `calendar` | `.ics` (VEVENT, VTODO), notatki `.html` |
| `contacts` | `.vcf` 4.0 |
| `password` | `README.txt` z instrukcją eksportu w aplikacji (serwer nie ma klucza sejfu) |
| `wallet` | przepustki JSON |
| `chat` | `conversations.json`, załączniki własne |
| `search` | `settings.json`, historia zapytań JSON |
| `agent` | rozmowy JSON i Markdown, lista przebiegów z kosztem |
| `ai` | dane schematu `ai` (JSON) |
| `memory` | paczka elementów, źródeł, preferencji i zgód bez osadzeń |
| `workspace` | metadane przestrzeni JSON, repozytoria `git bundle` |
| `builder` | strony ZIP (ostatnia wersja i szkic), wykaz domen, zrzut SQL bazy instancji i przesłane pliki |
| `studio` | metadane projektów i zasobów z licencją i pochodzeniem (JSON) |
| `video`, `audio` | projekty i osie czasu JSON; transkrypty SRT, VTT, JSON; wykaz klonów i zgód bez próbek |
| `agents` | definicje, wersje, automatyzacje, `automation_runs.json`, `browser_tasks.json`, `schema.json` (JSON) |

Trasy eksportu dla użytkownika w aplikacjach (na przykład `.ics` kalendarza, `.vcf` kontaktów, eksport strony Builder) zostają; część eksportu ekosystemu buduje ta sama funkcja. `GET /api/konto/eksport` Nexus AI wygasa po przełączeniu eksportu (krok „Eksport i usunięcie konta: przepływy interfejsu” planu `home`). Kryterium: E2E `repozytorium/testy-e2e/eksport.spec.ts` — archiwum ma część każdego składnika z danymi konta testowego, sumy zgodne z manifestem, `.ics` i `.vcf` przechodzą walidację (`icalendar`, `vobject`), `mbox` parsowalny (`mailbox.mbox`), odnośnik po 7 dniach — `410`.

---

## 12. Obowiązek informacyjny o dostawcy modelu (Premium)

### 12.1 Wymagania

| Nr | Wymaganie | Miejsce | Składnik |
|---|---|---|---|
| Free bez przekazania do modelu | Free: polityka i interfejs stwierdzają, że aplikacje Free nie przekazują danych do modelu językowego; brak wzmianki o dostawcy modelu w ścieżkach Free | polityka, „Dane i prywatność” w Nexus Home | `witryna`, `home` |
| Informacja przed zakupem Premium | Przed zakupem Premium: dostawca (Anthropic PBC, USA), zakres danych, przekazanie poza EOG i instrument z umowy, czego nie przekazujemy, odnośnik do polityki — potwierdzenie zapoznania jako część zakupu | ekran „Plan i płatności” Nexus Home; `nexus-billing` przyjmuje `POST /api/billing/v1/checkout-sessions` wyłącznie z `legal_ack_version` = bieżąca wersja (`422 walidacja`) | `home`, `platnosci` |
| Pierwsze uruchomienie Agenta Nexus | Pierwsze uruchomienie Agenta Nexus i pierwsza zgoda na dane aplikacji (na przykład `nexus.mail.read`): które dane tej aplikacji trafią do modelu | dialog w panelu Agenta powłoki; API agenta zwraca `403 wymagana-zgoda` (`consent=agent-model-info`, `consent_url`) do czasu potwierdzenia | `agent-nexus`, `memory`, `design` |
| Stała informacja w ustawieniach Premium | Stała informacja w ustawieniach Premium i w panelu Memory: dostawca, zakres, odnośnik do dziennika dostępu | Nexus Home „Dane i prywatność” | `home`, `memory` |
| Klienci natywni | Klienci natywni: ekran przed pierwszym przekazaniem ekranu, SMS, nagrania | Android, desktop | `ai` (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) |
| Zmiana dostawcy lub zakresu | Zmiana dostawcy lub zakresu: nowa wersja polityki, powiadomienie 14 dni wcześniej, ponowne potwierdzenie przy następnym uruchomieniu agenta | od „Przed zakupem Premium” do „Stała informacja w ustawieniach Premium i w panelu Memory” | `witryna`, `home` |
| Agent w przeglądarce Nexus One | Przed pierwszym zadaniem agenta w przeglądarce Nexus One: treść stron trafia do modelu, wartości pól nie trafiają do dziennika, lista działań z potwierdzeniem | panel asystenta Nexus One (`kind=browser-agent-info`) | `agents`, `one`, `home` |
| Klon głosu | Przed utworzeniem klonu głosu: obowiązek zgody osoby nagranej, oznaczanie wyników, zakaz podszywania się, retencja rekordu zgody | formularz Nexus Audio | `audio` |
| Wyniki generowane | Wyniki generowane: oznaczenie w interfejsie i informacja o znaczniku w metadanych (AI Act art. 50 ust. 2); dla klonu głosu i wideo z wizerunkiem — przypomnienie o ujawnieniu deepfake (art. 50 ust. 4) | widoki wyników | `studio`, `video`, `audio` |

### 12.2 Interfejsy

| Element | Ustalenie |
|---|---|
| Tabela | `nexus_home.app.legal_acknowledgement` (`id` uuid PK, `sub`, `kind` ∈ {`premium-model-info`, `agent-model-info`, `app-grant-info`, `browser-agent-info`, `voice-clone-info`}, `document`, `document_version`, `acknowledged_at`, `client_id`); unikalny (`sub`, `kind`, `document_version`) |
| Zapis | `POST /api/home/v1/legal/acknowledgements` (`nexus.home`, CSRF), `audit` `legal.acknowledged` |
| Treść | `GET /api/home/v1/legal/{dokument}` (`polityka`, `regulamin`, `cookies`, `informacja-premium`, `informacja-agent`, `informacja-przegladarka`, `informacja-klon-glosu`) — z `tresc-prawna.json` przypiętej wersji `website` w zamku |
| Sprawdzenie przez usługi | `GET /api/home/v1/internal/accounts/{sub}/legal-acknowledgements?kind=` (`nexus.home.internal`; `x-nexus-clients`: `nexus-agent-service`, `nexus-agents-service`, `nexus-audio-service`, `nexus-billing-service`); wynik w pamięci usługi do zmiany wersji |
| Kryterium | E2E `premium-informacja.spec.ts`: zakup bez potwierdzenia niemożliwy; wpis z wersją; pierwszy przebieg agenta pokazuje dialog; wersja w rejestrze = wersja w `tresc-prawna.json` |

---

## 13. Rejestr czynności przetwarzania i dokumenty prawne

### 13.1 Rejestr czynności

Rejestr staje się plikiem danych `nexus-home/docs/zgodnosc/rejestr-czynnosci.yaml` (wersja czytelna generowana do Markdown) z polami `id`, `nazwa`, `skladniki`, `tabele` (`<baza>.<schemat>.<tabela>`), `kategorie_osob`, `kategorie_danych`, `podstawa`, `odbiorcy`, `przekazanie_poza_eog`, `retencja` (odwołanie do rozdziału „Retencja danych”), `srodki`. Kontrola `sprawdz-rejestr.py` (kontrola jakości `nexus-home`, kontrola 37): każda tabela z kolumną `sub` w schematach 25 repozytoriów (manifest `schemat.json` artefaktu) jest przypisana do czynności; czynność bez tabeli i kodu nie wchodzi.

| Dziś | Czynność w Nexus 2.0 | Składniki | Zmiana |
|---|---|---|---|
| CZ-1 | Prowadzenie konta Nexus Home | `tozsamosc`, `home` | jedno konto dla wszystkich aplikacji; MFA, passkeys |
| CZ-2, CZ-9 | Sesje, urządzenia, logowanie | `tozsamosc` | liczniki per login, lista odrzuceń, klucze `nxd_` |
| CZ-3 | Odzyskiwanie hasła i potwierdzenie adresu | `tozsamosc` | bez zmian |
| CZ-4 | Obsługa formularza kontaktu | `witryna` — moduł `support` (rozstrzygnięcie „Wsparcie i eksploatacja”) | bez zmian |
| CZ-5 | Praca Agenta Nexus (Premium) | `agent-nexus`, `ai`, `agents` | tylko Premium |
| CZ-6 | Przekazanie do dostawcy modelu (Premium) | `agent-nexus` | instrument z decyzji „umowy powierzenia, IOD i DPIA” |
| CZ-7, CZ-13 | Plany, subskrypcje, faktury, kredyty | `platnosci`, `wallet` (widok) | — |
| CZ-8 | Powiadomienia | `home` (`notifier`, rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) | + FCM/APNs, e-mail |
| CZ-10 | Konto próbne | `home`, `tozsamosc` | — |
| CZ-11 | Rozmowa głosowa i nagrania (Premium): tryb głosowy, dyktowanie, transkrypcja i synteza plików | `ai`, `audio` | Google wyłączony do umowy; obejmuje tabele `media.transcripts`, `media.transcript_segments`, `media.usage_outbox` oraz projekty i prace `audio` |
| CZ-12 | rozdzielona: Poczta, Kalendarz/zadania/notatki, Kontakty, Pliki | `mail`, `calendar`, `contacts`, `cloud` | Danaco: administrator wobec konta, podmiot przetwarzający wobec danych osób trzecich w treści |
| CZ-14 | Wizerunek w usługach twórczych | `studio`, `video` (+ `photos` przy grupowaniu twarzy — wyłączone do decyzji „wizerunek, modele twarzy”) | głos przeniesiony do CZ-18 |
| CZ-15 | Hosting Nexus Builder | `builder` | + sklepy, CRM, PMS, domeny, dzienniki hostingu z IP; Danaco podmiotem przetwarzającym danych klientów końcowych — umowa powierzenia w regulaminie Builder |
| CZ-16, CZ-17 | SMS i ekran (Premium) | `ai` (Android) | bez zmian |
| — | **CZ-18** Klony głosu | `audio` (`media.voices`, `media.voice_consents` w `nexus_audio`) | osoba nagrana jako osoba trzecia; art. 6 ust. 1 lit. a (zgoda przekazana przez użytkownika), lit. f dla rekordu zgody po cofnięciu; DPIA |
| — | **CZ-19** Sterowanie przeglądarką Nexus One przez agenta | `agents`, `agent-nexus` | tekst stron (także dane osób trzecich), decyzje potwierdzeń; kroki 30 dni; przekazanie jak CZ-6; DPIA |
| — | **CZ-20** Generowanie treści AI z oznaczeniem pochodzenia | `studio`, `video` (`nexus_video`), `audio` (`nexus_audio`), `agent-nexus` | metadane bez danych osobowych |
| — | **CZ-21** Przeglądarka i synchronizacja Nexus One | `one` | zakładki, hasła, historia, karty |
| — | **CZ-22** Zdjęcia | `photos` | EXIF, lokalizacja |
| — | **CZ-23** Menedżer haseł | `password` | szyfrowanie po stronie klienta |
| — | **CZ-24** Czat | `chat` | — |
| — | **CZ-25** Wyszukiwanie przekrojowe | `search` | indeks pochodny, historia zapytań |
| — | **CZ-26** Pamięć agenta i zgody dostępu | `memory` | dziennik dostępu 12 miesięcy |
| — | **CZ-27** Przestrzenie zespołowe | `workspace` | dane członków organizacji |
| — | **CZ-28** Dziennik audytu | `platforma`, wszystkie | art. 6 ust. 1 lit. f, 24 miesiące |
| — | **CZ-29** Portfel (przepustki) | `wallet` | — |

Otwarte decyzje przenoszone: „wizerunek, modele twarzy”; „umowy powierzenia, IOD i DPIA” (umowy powierzenia Anthropic, Google, Stripe, dostawca serwera; IOD; DPIA). DPIA: Agent Nexus + Memory przed sprzedażą Premium, CZ-18 przed `audio.10`, CZ-19 przed `agents.11`; pliki `nexus-home/docs/zgodnosc/dpia/{agent-i-pamiec,klony-glosu,sterowanie-przegladarka}.md`.

### 13.2 Dokumenty prawne 2.0

Jedno źródło: `nexus-website/apps/web/src/dane/tresc-prawna.json` (pola `dokument`, `wersja`, `obowiazuje_od`, `tresc`); witryna renderuje strony, Nexus Home podaje treść przez API (decyzja „Jedno źródło treści prawnej”); `narzedzia/przenies-tresc-prawna.mjs` w witrynie odwraca kierunek (źródłem jest witryna).

| Dokument | Zmiana w 2.0 |
|---|---|
| Polityka prywatności | administrator ekosystemu Nexus; rozdziały: konto, aplikacje Free, Premium; „Nexus Premium i model językowy” (rozdział „Obowiązek informacyjny o dostawcy modelu”); okresy z rozdziału „Retencja danych”; procedury usunięcia i eksportu; dostawca serwera (Francja) jako odbiorca; `audit_log`; Nexus One Sync, Photos, Password, Chat, Search, Wallet; zdanie o kopiach zgodne ze stanem (9.3) |
| Regulamin | konto Nexus Home i aplikacje Free, plany i limity z `docs/architecture/overview.md`, podrozdziału „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” (Free bez miejsca na pliki, poczta 50 MB, 1 skrzynka; plany z AI — 9 usług i zakres pracy), Builder (hosting treści, sklepy, odpowiedzialność), Workspace (organizacja), zasady agenta; część o treściach AI: oznaczanie (art. 50 ust. 2, zakaz usuwania znacznika przy publikacji przez Danaco), ujawnienie deepfake (art. 50 ust. 4), klony głosu tylko za zgodą osoby nagranej, licencje zasobów i podpisy autorów |
| Informacja o cookies | ciasteczka `__Host-nexus_id`, `__Host-nexus_<id>_session`, brak śledzących (bez okna zgody) |
| Umowa powierzenia dla klientów biznesowych (art. 28) | nowy: Workspace (dane organizacji), Builder (dane klientów końcowych stron i instancji) |
| Wykaz podmiotów przetwarzających | osobna strona z datą zmiany; powiadomienie o nowych |
| Polityka dopuszczalnego użycia | spam, phishing, treści zakazane, nadużycia agenta, klonowanie głosu bez zgody, automatyzacje przeglądarki naruszające regulaminy stron trzecich — podstawa blokady (`site.suspended`, `voice_clone.deactivated`, `account.disabled`) |
| Klauzula informacyjna dla osoby nagranej (art. 14) | treść oświadczenia przy polu wyboru w formularzu Nexus Audio |
| Wykaz modeli i licencji | publiczna strona generowana z `nexus-agent/modele.yaml` |
| `/.well-known/security.txt` | kontakt `security@danaco-nexus.pl`, `Expires` ≤ 12 miesięcy, `Policy` (strona zgłaszania podatności) |
| Rejestr czynności, `DPA.md` | przeniesienie z `nexus-ai/docs/zgodnosc` do `nexus-home/docs/zgodnosc` |

Treść prawna wymaga przeglądu radcy (blokada zewnętrzna); ten dokument dostarcza projekty, wersjonowanie i mechanizm potwierdzeń.

---

## 14. Skany w CI i na przedsionkach

### 14.1 Stan wspólnej kontroli jakości

Kontrola jakości `nexus-wydania kontrola` (`docs/architecture/platform.md` 2.5.1) ma już kontrole 3 (`gitleaks git`), 5 (`osv-scanner` dla każdej blokady), 7 (Semgrep), 14 (`shellcheck`), 15 (`actionlint`, `zizmor`), 25 (`trivy fs`), 26 (SBOM `syft`), 28 (źródło pakietów `@nexus/*`). Ten dokument zmienia kontrolę 7 i dodaje kontrole 32–37 oraz skany ekosystemu. Wersje skanerów w `nexus-platform/wersje-narzedzi.toml`, sekcja `[bezpieczenstwo]`; raporty SARIF w `raporty/bezpieczenstwo/<commit>/` artefaktu (pole `gate` manifestu). `HOME` i `XDG_CACHE_HOME` skanerów wskazują `$RUNNER_TEMP`.

### 14.2 Kontrole repozytorium

| Nr | Kontrola | Wywołanie | Próg | PR | `push` `main` | Etap blokowany |
|---|---|---|---|---|---|---|
| 7 (zmiana) | Semgrep z regułami przypiętymi | `semgrep scan --config nexus-platform/kontrola/semgrep/ --severity ERROR --metrics off --error` (migawka `p/ci`, `p/owasp-top-ten`, reguły językowe + reguły własne: ręczny warunek właściciela, `subprocess` z `shell=True`, `git` poza `sandbox_exec.py` w `nexus-workspace`, biblioteki rozpoznawania mówcy w `nexus-audio`, `Domain=` w `Set-Cookie`); aktualizacja migawki przez PR do `nexus-platform` | ≥ 1 wynik `ERROR` | tak | tak | scalenie PR |
| 32 | Analiza przepływu danych | `codeql database create` + `codeql database analyze` z pakietami `security-extended` (python, javascript-typescript, go, java-kotlin), pakiety zapytań offline w `<katalog pamięci podręcznej>/codeql` | `security-severity` ≥ 7,0 | tak (gałąź kroku przed scaleniem do `main`) | tak | scalenie PR; warunek decyzji właściciela 7 (licencja) |
| 33 | ZAP po wdrożeniu do przedsionka repozytorium | `zap -cmd -autorun nexus-platform/kontrola/zap/przedsionek.yaml` (pająk + skan pasywny, konto testowe, adres `<id>.przedsionek.danaco-nexus.pl`) | każda reguła `FAIL` z planu | nie | tak | produkcja wewnętrzna |
| 34 | Testy kontraktowe bezpieczeństwa | `nexus-wydania kontrola bezpieczenstwo-kontrakty` (`izolacja`, `kody-odpowiedzi`, `prywatnosc`) na przedsionku repozytorium | każdy czerwony test | nie | tak | produkcja wewnętrzna |
| 35 | Sekrety w artefakcie | `gitleaks dir <artefakt> --redact` | każde znalezisko | nie | tak | produkcja wewnętrzna |
| 36 | Dokumentacja bezpieczeństwa | `sprawdz-asvs.py` (`docs/bezpieczenstwo/asvs-l2.md`, `zagrozenia.md`) | brak pliku, stan „nie oceniono”, odstępstwo bez daty | tak | tak | produkcja wewnętrzna |
| 37 | Rejestr czynności (tylko `nexus-home` przy budowie głównej) | `sprawdz-rejestr.py` na manifestach `schemat.json` z zamka | tabela z `sub` bez czynności | — | budowa główna | przedsionek ekosystemu |

Python dodatkowo: `bandit -r -ll` i `pip-audit` w profilu `python` (wynik `HIGH` z pewnością ≥ `MEDIUM` blokuje PR). Wyjątki: `.gitleaks.toml`, `osv-scanner.toml` (`ignoreUntil`, `reason`), `.trivyignore.yaml`, `.semgrepignore`, `nexus-platform/kontrola/zap/wyjatki.yaml` — każdy z datą wygaśnięcia; wyjątek przeterminowany = błąd kontroli jakości.

### 14.3 Skany ekosystemu (`nexus-platform`, jednostki `platform-skany/.timer`, poniedziałek 03:00)

| Skan | Zakres | Próg | Skutek |
|---|---|---|---|
| ZAP pełny (pająk + skan aktywny + API z `openapi.json`) | przedsionek ekosystemu `test` z kontami testowymi; **nigdy produkcja** (skan aktywny zapisuje dane) | `High` | blokada następnej promocji publicznej do czasu decyzji |
| `testssl.sh` | hosty publiczne z rejestru, porty 25, 465, 587, 993 | ocena < A, TLS < 1.2, certyfikat < 14 dni | alert `danaco-powiadom@`, blokada promocji publicznej |
| `nuclei -tags exposures,misconfiguration -rl 10` | hosty publiczne z rejestru (własne zasoby) | `high`, `critical` | jak wyżej |
| `osv-scanner` dobowy na `main` każdego repozytorium | wszystkie blokady | CVSS ≥ 7,0 | zgłoszenie w panelu operatora, blokada następnej promocji składnika |
| CodeQL tygodniowy | `main` każdego repozytorium | `security-severity` ≥ 7,0 | jak wyżej |

Budowa główna dodatkowo uruchamia `testssl.sh` na hostach przedsionka ekosystemu (warunek promocji publicznej).

---

## 15. Sekrety

Miejsca, właściciele i rotacja — `docs/architecture/platform.md`, rozdział „Sekrety: miejsca i rotacja” (obowiązuje bez zmian). Ten dokument dodaje:

| Nr | Zasada | Sprawdzenie |
|---|---|---|
| Zasada 1 | Sekret wyłącznie jako plik w `<srod>/<id>/sekrety/` (0600) przekazany przez `LoadCredential`; w `.env` tylko nazwy | `doctor` `sekrety`; kontrola 31 |
| Zasada 2 | Konto przedsionka nie czyta sekretów produkcji | `sudo -u nexus-<id>-przedsionek cat <srod produkcja>/<id>/sekrety/*` — odmowa (audyt 06: przedsionek bez izolacji od produkcji) |
| S3 | Zapis sekretu wyłącznie `nexus-platform serwer sekrety zaloz|rotuj`: `umask 077`, plik tymczasowy w tym samym katalogu, `chown`, `rename(2)`, odrzucenie `"`, `$`, `` ` ``, `\`, znaku nowego wiersza (zastępuje `zapisz-stripe.sh`, nr 25) | test skryptu 7/7 |
| S4 | Konfiguracja środowisk w repozytorium tylko zaszyfrowana `sops` + `age`; klucz prywatny wyłącznie na serwerze (0600 root) | `gitleaks git` historii; CI bez klucza |
| Zasada 5 | Nowe sekrety tego dokumentu: `szyfrowanie-danych` (AES-256-GCM, dwa klucze z `kid`), `pseudonimizacja-klucz` (HMAC, wspólny w środowisku); rotacja `szyfrowanie-danych` co 12 miesięcy z przeszyfrowaniem w tle | `doctor` `sekrety` (wiek, prawa) |
| Zasada 6 | Sekrety nigdy w piaskownicy, dziennikach, błędach, na ekranie | wymagania „środowisko od zera; klucz API Anthropic wyłącznie w procesie usługi”, „pliki sekretów łańcucha przykryte” i „token konta modelu nie zostaje w katalogach zapisywalnych”; filtr dziennika ze wzorcami gitleaks |
| Zasada 7 | Sekret Sync Nexus One (trafił do diagnostyki; audyt 06: diagnostyka serwera publicznie pod adresem Sync) zmieniony przed migracją; docelowo zastąpiony tokenem `nexus-one-service` | wpis `secret.rotated` |

---

## 16. Klony głosu, licencje modeli, oznaczanie treści AI

### 16.1 Klony głosu (`audio`, CZ-18)

| Nr | Wymaganie | Sprawdzenie |
|---|---|---|
| Wymaganie 1 | klon tylko z próbką i zgodą: regulamin zaakceptowany polem wyboru przy rejestracji, dla głosu innej osoby dodatkowo pole wyboru oświadczenia użytkownika i `speaker_name` (decyzja właściciela 04.10.2026) | żądanie bez `consent_cloud_file_id` — `422 walidacja` |
| Wymaganie 2 | rekord zgody niezmienny poza `revoked_at` (uprawnienia kolumnowe roli `nexus_audio_app`, bez `DELETE`) | `UPDATE … SET speaker_name` — błąd |
| Wymaganie 3 | cofnięcie (`DELETE /api/audio/v1/voices/clones/{voice_id}` albo `cloud.file.deleted` pliku zgody lub próbki): `active=false` ≤ 60 s, próbka i `model_ref` usunięte ≤ 24 h | synteza po cofnięciu — `409 konflikt` (`conflict=voice_revoked`) |
| Wymaganie 4 | klon tylko dla właściciela, bez `org_id` | konto B — synteza głosem A — `404` |
| Wymaganie 5 | wynik syntezy klonem oznaczony (wymaganie „szablon generatywny kończy się oznaczeniem pochodzenia i używa tylko wag `commercial_ok=true`”) | `ffprobe` zawiera znacznik pochodzenia |
| Wymaganie 6 | ≤ 3 aktywne klony na konto | 4. — `429 limit-planu` |
| Wymaganie 7 | silniki tylko z licencją komercyjną (`python-lektor-chatterbox`, `python-lektor-voxcpm`; `lektor-omnivoice` wykluczony) | `sprawdz-licencje-modeli.py` kod 0 |
| V8 | brak rozpoznawania mówcy (art. 9) bez decyzji właściciela i DPIA | reguła semgrep w `nexus-audio` |
| Wymaganie 9 | retencja rekordu zgody: czas klonu + 3 lata, pseudonimizacja po usunięciu konta | test z przesuniętym zegarem |
| Wymaganie 10 | flaga `DANACO_NEXUS_2_AUDIO_VOICE_CLONES=0` do czasu zatwierdzonego DPIA | kontrola jakości wydania `audio` odrzuca flagę bez pliku DPIA |

### 16.2 Licencje modeli i oznaczanie

| Nr | Wymaganie | Sprawdzenie |
|---|---|---|
| L1 | jeden rejestr `nexus-agent/modele.yaml`: `plik`, `sha256`, `licencja`, `commercial_ok`, `zrodlo_karty`, `przeglad` (data, kto), `warunek` | walidacja schematem w CI `nexus-agent`; `find . -name modele.yaml` w `nexus-studio`, `nexus-video`, `nexus-audio` — pusto |
| L2 | szablon usługi Premium tylko z wagami i programami `commercial_ok=true`; odmowa w czasie wykonania przy innej sumie pliku wag | szablon z `flux-kontext` — kod ≠ 0; plik podmieniony — zadanie `failed` z `model_license_blocked`, wpis `model_license.blocked` |
| L3 | nowe wpisy `commercial_ok=false` do przeglądu (RealVisXL, Real-ESRGAN, LaMa, InSPyReNet, BiRefNet, IS-Net, GFPGAN, Aesthetic Predictor) | `sprawdz-licencje-modeli.py --raport`: wpisy bez przeglądu = 0 przed wydaniem `studio` |
| L4 | oznaczanie: IPTC `DigitalSourceType=trainedAlgorithmicMedia` (obraz, wideo), znacznik w metadanych audio; C2PA po decyzji właściciela | wymaganie „szablon generatywny kończy się oznaczeniem pochodzenia i używa tylko wag `commercial_ok=true`” |
| Wymaganie 5 | znacznik bez danych osobowych i treści polecenia | `exiftool -a` bez `parameters`, `prompt` |
| Wymaganie 6 | materiał wyłącznie użytkownika bez oznaczenia AI | render z samych klipów bez znacznika |
| Wymaganie 7 | zasoby z licencją i `attribution_required` | zagrożenie „zasoby z licencją wymagającą podpisu trafiają do materiału klienta” |
| Wymaganie 8 | publiczny wykaz modeli z `modele.yaml` | każda pozycja `commercial_ok=true` na stronie witryny |

---

## 17. Naprawy z audytu 06

### 17.1 Zasada

Punkty KRYTYCZNE i WYSOKIE (etapy 1–4 `PLAN-NAPRAWY.md`) wdraża się teraz w `nexus-ai` — nie czekają na Nexus 2.0 (audyt 06: diagnostyka serwera publicznie pod adresem Sync — wykonane 2026-10-03: diagnostyka na porcie 9180). W Nexus 2.0 każdy punkt jest kryterium ukończenia kroku składnika docelowego (mapa `docs/architecture/overview.md`, załącznik „Mapa błędów audytu 06 na składniki i kroki”): test regresji z łatki przeniesiony do repozytorium składnika i zielony w kontroli jakości; punkty serwera — kontrola `doctor` albo test konfiguracji `nexus-platform`.

### 17.2 Mapa punktów istotnych dla bezpieczeństwa

Mapa 62 błędów audytu 06 na składniki, kroki i kryteria regresji jest prowadzona wyłącznie w `docs/architecture/overview.md`, załącznik „Mapa błędów audytu 06 na składniki i kroki” (krytyczne: 13, 36, 37; podział 31 / 5 / 26). Kryteria regresji są wpisane w kroki planów składników (między innymi krok „API plików `/api/cloud/v1`” planu `cloud`, krok „Rendery” planu `studio`, krok „`doctor/`” planu `platforma`, krok „Bezpieczeństwo poczty” planu `mail`, krok „Zadania w tle `/api/ai/v1/jobs`” planu `ai`, krok „Cykl życia konta” planu `one`, krok „Sekrety” planu `platnosci`, kroki „Uwierzytelnienie OIDC”, „Zadania w tle”, „Rejestr narzędzi z pakietów składników” i „Rejestracja działań Agenta dla deklaracji aplikacji Free i Nexus Home” planu `agent-nexus`). Punkty bezpieczeństwa wymagające części wspólnej tego dokumentu: izolacja kont i obowiązkowy właściciel (nr 7, 61 — krok „`testy-kontraktowe/{izolacja,kody-odpowiedzi,prywatnosc,wstrzykniecia}` i kontrola 34”), procedura usunięcia (nr 6, 8, 9, 10, 14, 15 — krok „Procedura usunięcia konta” planu `tozsamosc`, krok „uzupełnienia kontraktu identity”), kod obcy poza piaskownicą (nr 53–56 — kroki „Zadania w tle” do „Rejestr narzędzi z pakietów składników” oraz „Pakiety klienckie i biblioteka piaskownicy” planu `agent-nexus`, krok składnika `agent-nexus` z wymaganiami piaskownicy), sekrety i izolacja przedsionka (nr 18, 19, 25 — kroki „izolacja środowisk i składników” i „sekrety” (zapis, `sops` + `age`, nowe sekrety)).

---

## 18. Wpływ na aplikacje i usługi

| Składnik | Co musi zrobić (kryteria w krokach składnika) | Nakład w tym dokumencie |
|---|---|---|
| `platforma` | kontrole 7 (zmiana), 32–37; skany ekosystemu; pakiet `nexus-security`; testy kontraktowe; rola `_maintenance` i jednostka `-retencja` w rejestrze; magazyn `audit_log` i trasy `audit-entries`, `audit/accounts/{sub}`; konsument `identity.account.purged`; `hidepid`, sumy pobrań, sekrety (zapis, `sops`+`age`, `szyfrowanie-danych`, `pseudonimizacja-klucz`) | 45,5 |
| `tozsamosc` | procedura usunięcia z `docs/architecture/identity.md` (podrozdział A.8) z uzupełnieniami z rozdziału „Uzupełnienia kontraktu identity” (`stop-runs` w `agents`, `notify_address`, e-mail); `auth_time` ≤ 600 s dla rozdziału „Katalog działań rejestrowanych (minimum)”; `audit_log`; `sid` w access tokenie i `identity.session.revoked` z `sid` | 5,5 |
| `home` | `legal_acknowledgement`, trasy `legal*`, `activity`, `deletion/preflight`; rejestr czynności, DPIA; E2E usunięcia i eksportu | 11,5 |
| `platnosci` | `legal_ack_version` w `checkout-sessions`; odbiorca usunięcia (Stripe) | 2,5 |
| `witryna` | dokumenty 2.0, `security.txt`, wykaz modeli, odwrócenie źródła `tresc-prawna.json` | 4,5 |
| 10 aplikacji Free | odbiorca `identity.account.deleted` + `receipts` + test pozostałości; część eksportu; `nexus-security` (`isolation`, `audit`, `retention`); dziennik dostępu z `act.sub`; testy `izolacja`, `prywatnosc` w kontroli jakości; `docs/bezpieczenstwo/*` | 10 |
| `agent-nexus` | wymagania piaskownicy od „brak sieci hosta” do „szablon generatywny kończy się oznaczeniem pochodzenia i używa tylko wag `commercial_ok=true`” (kryteria kroków „Zadania w tle” do „Rejestr narzędzi z pakietów składników” oraz „Pakiety klienckie i biblioteka piaskownicy” planu `agent-nexus`); wymaganie „token konta modelu nie zostaje w katalogach zapisywalnych”; `agent.interactions` `approval` + `audit_log`; obowiązek informacyjny „Pierwsze uruchomienie Agenta Nexus i pierwsza zgoda na dane aplikacji”; korpus wstrzyknięć | 3,5 |
| `agents` | drugi `stop-runs`; kanał przeglądarki (`aud=nexus-agents`, `device_id`, `browser_step.*`); obowiązek informacyjny „Przed pierwszym zadaniem agenta w przeglądarce Nexus One”; wymaganie „zadanie przeglądarki na urządzeniu (Nexus One) nie wykona działania z klas 1–10 bez `confirmation.response` z gestem użytkownika” | 3 |
| `workspace` | git, polecenia, klon, terminal przez `nexus_agent_sandbox` (kryteria kroków „Kod — magazyn i odczyt/zapis” do „Wykonanie kodu użytkownika w `nexus-workspace`” planu `workspace`); 404 dla za niskiej roli | 1 |
| `memory` | dziennik dostępu także w `audit_log`; zgody i ich cofnięcie ≤ 60 s | 2 |
| `ai` | odbiorca; obowiązek informacyjny „Klienci natywni: ekran przed pierwszym przekazaniem ekranu, SMS, nagrania”; tłumacz przez stdin | 1,5 |
| `builder` | wymagania izolacji instancji klientów (rozdział „Instancje klientów Builder”) przed instancjami klientów; domeny | 3 |
| `studio`, `video` | odbiorcy; wagi tylko z rejestru (kryterium kroku „`JobSpec` i wykonawca renderów na `kind=program`” planu `studio`) | 1 + 1 |
| `audio` | wymagania podrozdziału „Klony głosu” (od „klon tylko z próbką i zgodą” do „flaga `DANACO_NEXUS_2_AUDIO_VOICE_CLONES=0` do czasu zatwierdzonego DPIA”); obowiązek informacyjny „Przed utworzeniem klonu głosu” | 3 |
| `design`, `migracja` | `docs/bezpieczenstwo/*` (`design`); migracja nie przenosi danych kont usuniętych i wpisów w stanie `deleting` | 1 |

---

## 19. Kroki wdrożenia, nakład i kolejność

### 19.1 Reguła odliczania (rozstrzygnięcie „Nakład liczony raz”)

| Nr | Reguła |
|---|---|
| Wymaganie wykonywane przez krok składnika | Wymaganie tego dokumentu wykonywane przez krok składnika jest tylko kryterium tego kroku (nakład w planie składnika, w tym dokumencie = 0). |
| Nakład netto | Do planu głównego wchodzi wyłącznie część wspólna i praca, której żaden plan składnika nie zawiera („nakład netto”). |
| Kryteria w krokach składnikowych | Scalający dopisuje kryteria tego dokumentu do kolumny kryteriów kroków składnikowych; ich nakład się nie zmienia. |
| Brak kroku realizującego | Gdy plan składnika nie przewiduje kroku wskazanego jako realizujący, nakład wraca do tego dokumentu (kolumna „przed odliczeniem” — 172 osd). |

Piaskownica liczona wyłącznie w krokach od „Zadania w tle” do „Rejestr narzędzi z pakietów składników” oraz „Pakiety klienckie i biblioteka piaskownicy” planu `agent-nexus` (krok „piaskownica agenta: test braku tokenu po przebiegu” = 1 osobodzień za wymaganie „token konta modelu nie zostaje w katalogach zapisywalnych”); obserwowalność w `platforma`; moduły płatności w `platnosci`.

### 19.2 Kroki

| Krok | Składnik | Opis | Zależności | Kryterium ukończenia (maszynowe) | Osobodni netto |
|---|---|---|---|---|---|
| r13.01 | `platforma` | kontrola 7 z migawką reguł i regułami własnymi; kontrole 32, 35, 36; `[bezpieczenstwo]` w `wersje-narzedzi.toml`; SARIF w artefakcie; pliki wyjątków z terminem | rozstrzygnięcie „Potok repozytoriów i wydań”: szablon i kontrola jakości na serwerze (kroki „Wspólna kontrola jakości” i „Szkielet repozytorium” planu `platforma`) | repozytorium próbne z sekretem, zależnością CVSS ≥ 7, regułą `ERROR`, `pull_request_target`, przeterminowanym wyjątkiem — kontrola jakości kod ≠ 0 w każdym przypadku; czyste — 0 | 6 |
| r13.02 | `platforma` | kontrola 33 (ZAP przedsionka, plany `kontrola/zap/*.yaml`); jednostka `danaco-nexus-platform-skany` (ZAP pełny na `test`, `testssl.sh`, `nuclei`, osv dobowy, CodeQL tygodniowy) z blokadą promocji | krok „kontrola 7 z migawką reguł i regułami własnymi”, przedsionek repozytorium (krok „Przedsionek repozytorium” planu `platforma`) | przedsionek z usuniętym CSP — promocja do `wewnetrzna` odrzucona; wynik `High` skanu tygodniowego — `ekosystem promuj` kod ≠ 0 | 3 |
| r13.03 | `platforma` | pakiet `nexus-security` / `@nexus/security` (`isolation`, `audit`, `crypto`, `egress`, `retention`, `privacy`, `static_sandbox`), migracja wzorcowa `audit_log`; bez kodu `bwrap` | krok „`nexus-platform/contracts/`” planu `platforma`, rejestr pakietów (krok „Pakiety npm i Python (rodzaj `package`) w rejestrze” planu `platforma`) | testy jednostkowe, pokrycie ≥ 90 %; `rg -l bwrap nexus-platform/pakiety` = 0; pakiet w Verdaccio i PEP 503 | 5 |
| r13.04 | `platforma` | `testy-kontraktowe/{izolacja,kody-odpowiedzi,prywatnosc,wstrzykniecia}` i kontrola 34 | krok „pakiet `nexus-security` / `@nexus/security`” | trasa z wstrzykniętym brakiem warunku właściciela — test czerwony; odbiorca potwierdzający bez usunięcia — czerwony; wiersz konta pozostawiony w tabeli z `sub` — czerwony | 4 |
| r13.05 | `platforma` | izolacja środowisk i składników: konta, role bez superużytkownika, rola `_maintenance` z `BYPASSRLS`, RLS w migracji wzorcowej, Valkey ACL, Qdrant JWT, `UMask=0077`, grupy gniazd (uzupełnienie kroku „Izolacja przedsionka i role PostgreSQL” planu `platforma` o elementy tego dokumentu) | krok „Izolacja przedsionka i role PostgreSQL” planu `platforma` | `doctor`: `rolsuper=f`, grupy bez obcych członków, Qdrant 401 bez klucza, `psql` przedsionka do produkcji — odmowa; zapytanie bez `SET LOCAL app.sub` — 0 wierszy | 8 |
| r13.06 | `platforma` | `hidepid=invisible`, `ProtectProc=invisible`, kontrola `budżet pamięci` z `nexus-agent-runs.slice`, sumy SHA-256 pobrań w instalacji | krok „izolacja środowisk i składników” | `doctor --porty`, `--jednostki` kod 0; `cmdline` procesu innego konta niewidoczny | 4 |
| r13.07 | `platforma` | sekrety (zasady „Zapis sekretu wyłącznie `nexus-platform serwer sekrety zaloz|rotuj`”, „Konfiguracja środowisk w repozytorium tylko zaszyfrowana `sops` + `age`” i „Nowe sekrety tego dokumentu”): `sekrety zaloz|rotuj` z filtrem znaków, `sops`+`age`, `szyfrowanie-danych`, `pseudonimizacja-klucz`; klucz OVH ograniczony do `_acme-challenge` | krok „izolacja środowisk i składników” | `doctor sekrety` kod 0; test skryptu 7/7; klucz Caddy — zapis poza `_acme-challenge` — 403 | 5 |
| r13.08 | `platforma` | magazyn centralny `audit_log`, trasy `audit-entries`, `audit/accounts/{sub}`, widok panelu, `doctor audit`, konsument `identity.account.purged` (pseudonimizacja) | krok „pakiet `nexus-security` / `@nexus/security`”, szyna zdarzeń (rozstrzygnięcie „Wspólne dane i synchronizacja”) | przerwanie łańcucha wykryte; wpisy 3 składników w panelu; po `identity.account.purged` 0 wierszy z jawnym `sub` | 5 |
| r13.09 | `tozsamosc` | `auth_time` ≤ 600 s dla rozdziału „Katalog działań rejestrowanych (minimum)” (dekorator w `nexus-security`), wpisy `audit_log` tożsamości; naprawy 1–5, 7 — kryterium kroku „Naprawy audytu 06 — 7 błędów logowania i sesji” planu `tozsamosc` | krok „pakiet `nexus-security` / `@nexus/security`”, krok „Naprawy audytu 06 — 7 błędów logowania i sesji” planu `tozsamosc` | działanie z katalogu przy `auth_time` 601 s — `401 wymagane-logowanie` `reason=reauthentication`; testy B.2 w. 1–5, 7 zielone | 2 |
| r13.10 | `tozsamosc` | uzupełnienia kontraktu identity (rozdział „Uzupełnienia kontraktu identity”): `stop-runs` w `nexus-agents`, `notify_address` i e-mail potwierdzenia, `sid` w access tokenie | krok „Procedura usunięcia konta” planu `tozsamosc`, krok „magazyn centralny `audit_log`”, rozstrzygnięcie „Powiadomienia w ekosystemie Nexus” | test procedury: odbiorca bez potwierdzenia — ponowna publikacja według kroku „ponawianie publikacji dla odbiorców bez potwierdzenia”, `identity.account.purged` dopiero po komplecie 22 potwierdzeń; e-mail potwierdzenia z listą aplikacji; `sid` w access tokenie i w `identity.session.revoked` | 3 |
| r13.11 | `home` | części eksportu `tozsamosc`, `billing` i 9 usług Premium w `required_parts`; wygaszenie `GET /api/konto/eksport`; trasa `deletion/preflight` | krok „Eksport i usunięcie konta: przepływy interfejsu” planu `home`, krok „Procedura usunięcia konta” planu `tozsamosc` | `e2e/eksport.spec.ts` zielony | 2 |
| r13.12 | 10 aplikacji Free | dostosowanie do rozdziałów „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i „Eksport danych” (`receipts`, test pozostałości, części), `nexus-security`, testy `izolacja` i `prywatnosc` w kontroli jakości; naprawy — kryteria kroków aplikacji | krok „`testy-kontraktowe/{izolacja,kody-odpowiedzi,prywatnosc,wstrzykniecia}` i kontrola 34”, kroki usuwania w planach aplikacji Free | kontrola 34 zielona w 10 repozytoriach | 5 |
| r13.13 | 9 usług Premium | jak wyżej dla warstwy 3; 404 dla za niskiej roli; naprawy — kryteria kroków usług | krok „`testy-kontraktowe/{izolacja,kody-odpowiedzi,prywatnosc,wstrzykniecia}` i kontrola 34”, kroki prywatności usług Premium | kontrola 34 zielona w 9 repozytoriach | 4,5 |
| r13.14 | `agent-nexus` | wymaganie „token konta modelu nie zostaje w katalogach zapisywalnych” (`test_brak_tokenu_po_przebiegu`); wymaganie 1–wymaganie 18, wymaganie 20–wymaganie 23 — kryteria kroków od „Zadania w tle” do „Rejestr narzędzi z pakietów składników” oraz „Pakiety klienckie i biblioteka piaskownicy” planu `agent-nexus` | kroki „Jednostki przejściowe `nexus-agent-run-*` i `nexus-agent-task-*`”, „Zadania w tle” i „Rejestr narzędzi z pakietów składników” planu `agent-nexus` | `tests/piaskownica/` 23/23 na serwerze z `DANACO_NEXUS_2_REQUIRE_SANDBOX=1` (to samo kryterium co krok „Jednostki przejściowe `nexus-agent-run-*` i `nexus-agent-task-*`” planu `agent-nexus`) | 1 |
| r13.15 | `workspace` | wyłącznie kryterium kroków „Kod — magazyn i odczyt/zapis” do „Wykonanie kodu użytkownika w `nexus-workspace`” planu `workspace` (git, polecenia, klon, terminal przez `nexus_agent_sandbox`; ZIP bez dowiązań) | krok „Pakiety klienckie i biblioteka piaskownicy” planu `agent-nexus` | `test_git_piaskownica.py` zielony; reguła „git tylko w `sandbox_exec.py`” bez znalezisk; p95 `status` < 2 s na repozytorium 10 000 plików | 0 |
| r13.16 | `memory` | dziennik dostępu także w `audit_log` | `memory` kroki zgód, krok „magazyn centralny `audit_log`” | wywołanie tokenem przebiegu — wpis dostępu; zapis — wpis `audit_log` | 1 |
| r13.17 | `agent-nexus`, `agents` | wspólny korpus `testy-kontraktowe/wstrzykniecia/` (konektory, strony, zdarzenia wyzwalaczy automatyzacji); działania nieodwracalne wyłącznie przez `agent.interactions` `approval` — kryterium kroków „Konektory danych aplikacji Free” planu `agent-nexus`, „Wyzwalacze zdarzeniowe” i „Agent przeglądarki po stronie serwera” planu `agents` | jak wyżej | ≥ 50 prób (w tym ≥ 15 przez zdarzenia i strony): 0 działań bez zatwierdzenia | 1 |
| r13.18 | `platnosci` | `legal_ack_version` w `checkout-sessions`; odbiorca usunięcia (Stripe) — kryterium kroku `platnosci` | rozstrzygnięcie „Rozliczenia i płatności”, krok „obowiązek informacyjny o dostawcy modelu: dialogi pierwszego użycia” | zakup bez potwierdzenia — `422`, brak sesji Stripe | 2 |
| r13.19 | `home`, `agent-nexus`, `ai`, `agents`, `audio` | wszystkie obowiązki informacyjne z rozdziału „Obowiązek informacyjny o dostawcy modelu” (od „Free: polityka i interfejs stwierdzają, że aplikacje Free nie przekazują danych do modelu” do „Wyniki generowane: oznaczenie w interfejsie i informacja o znaczniku w metadanych”): `legal_acknowledgement`, trasy `legal*`, dialogi pierwszego użycia, `403 wymagana-zgoda` z `consent=agent-model-info` | krok „projekty dokumentów 2.0” | `premium-informacja.spec.ts` zielony; pierwsze zadanie przeglądarki bez wpisu `browser-agent-info` — dialog | 4 |
| r13.20 | `witryna` | projekty dokumentów 2.0 (rozdział „Dokumenty prawne 2.0”), `tresc-prawna.json` jako źródło, `security.txt`, wykaz modeli | przegląd radcy (zewn.), decyzja „umowy powierzenia, IOD i DPIA” | wersja w witrynie = wersja z `GET /api/home/v1/legal/{dokument}`; `security.txt` z `Expires` w przyszłości; strona modeli = `modele.yaml` | 4 |
| r13.21 | `home` | `rejestr-czynnosci.yaml` (CZ-1…CZ-29), kontrola 37, przeniesienie `DPA.md`; DPIA Agent + Memory, CZ-18, CZ-19 | kroki „dostosowanie do rozdziałów „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i „Eksport danych”” (10 aplikacji Free) oraz „jw. dla warstwy 3” (9 usług Premium) | `sprawdz-rejestr.py` kod 0 na schematach 25 repozytoriów; pliki DPIA istnieją | 4 |
| r13.22 | każdy składnik | `docs/bezpieczenstwo/zagrozenia.md` i `asvs-l2.md` | krok „kontrola 7 z migawką reguł i regułami własnymi” | kontrola 36 kod 0 w każdym repozytorium (0,5 na składnik) | 13 |
| r13.23 | `home` (przedsionek ekosystemu) | E2E usunięcia konta i eksportu na całym ekosystemie | kroki „uzupełnienia kontraktu identity”, „części eksportu `tozsamosc`, `billing` i 9 usług Premium w `required_parts`”, „dostosowanie do rozdziałów „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i „Eksport danych”” (10 aplikacji Free) i „jw. dla warstwy 3” (9 usług Premium), krok „`legal_ack_version` w `checkout-sessions`” | `e2e/usuniecie-konta.spec.ts` (rozdział „Kryterium całości”) i `e2e/eksport.spec.ts` zielone | 3 |
| r13.24 | `platforma` | test penetracyjny przed produkcją publiczną: ZAP pełny + przegląd ręczny granic od „aplikacja Free → Agent Nexus” do „worker → piaskownica” i od „instancje klientów Builder → serwer” do „serwer → przeglądarka Nexus One” | kroki „piaskownica agenta: test braku tokenu po przebiegu”, „E2E usunięcia konta i eksportu na całym ekosystemie”, „testy izolacji instancji klientów Builder w serwerowej kontroli jakości” i „kanał przeglądarki: `aud=nexus-agents`, `device_id`, `browser_step.*`” | raport bez otwartych High/Critical | 5 |
| r13.25 | `builder` | testy izolacji instancji klientów Builder w serwerowej kontroli jakości (wymagania podrozdziału „Instancje klientów Builder”), szablon jednostki instancji z `IPAddressDeny`, wzorzec `sudoers` | kroki instancji `builder`, krok „izolacja środowisk i składników” | testy izolacji instancji zielone; `systemd-analyze security` ≤ 4,0 | 2 |
| r13.26 | `agents` | kanał przeglądarki: `aud=nexus-agents`, `device_id`, `browser_step.*` | kroki „Agent przeglądarki po stronie serwera” planu `agents` i „Tokeny aplikacji natywnych” planu `tozsamosc` | token z `aud` innym niż `nexus-agents` — zamknięcie 4403; potwierdzenie klasy 1 — wpis z `step_hash` | 1 |
| r13.27 | `audio`, `home` | wymagania „rekord zgody niezmienny poza `revoked_at`”, „cofnięcie”, „brak rozpoznawania mówcy (art. 9) bez decyzji właściciela i DPIA”, „retencja rekordu zgody” i „flaga `DANACO_NEXUS_2_AUDIO_VOICE_CLONES=0` do czasu zatwierdzonego DPIA”; CZ-18 w rejestrze; V1, V4–V6 — kryteria kroku „Klony głosu za zgodą” planu `audio` | krok „`rejestr-czynnosci.yaml`” | testy wymagań „rekord zgody niezmienny poza `revoked_at`”, „cofnięcie” i „retencja rekordu zgody” zielone; plik DPIA klonów w repozytorium (dokument, bez blokady włączenia — decyzja właściciela 04.10.2026) | 2 |
| r13.28 | `agent-nexus`, `studio`, `video`, `audio` | wyłącznie kryterium: wymagania podrozdziału „Licencje modeli i oznaczanie” oraz wymaganie „szablon generatywny kończy się oznaczeniem pochodzenia i używa tylko wag `commercial_ok=true`” w krokach „Rejestr narzędzi z pakietów składników” i „Jednostki przejściowe `nexus-agent-run-*` i `nexus-agent-task-*`” planu `agent-nexus`; przegląd wag w kroku „`JobSpec` i wykonawca renderów na `kind=program`” planu `studio` i krokach `video`/`audio` | kroki „Rejestr narzędzi z pakietów składników” planu `agent-nexus` i „`JobSpec` i wykonawca renderów na `kind=program`” planu `studio` | `sprawdz-licencje-modeli.py` kod 0; `--raport` bez wpisów nieprzejrzanych | 0 |

**Razem: 99,5 osobodnia netto** (bez przeglądu radcy i decyzji właściciela; przed odliczeniem 172). Wartość zgodna z plan wykonawczy `overview` (poza repozytorium), rozdział „Tematy przekrojowe (liczone raz, poza sumami składników)”.

| Składnik | Netto | Skład |
|---|---|---|
| `platforma` | 45,5 | r13.01 6, .02 3, .03 5, .04 4, .05 8, .06 4, .07 5, .08 5, .24 5, .22 0,5 |
| `tozsamosc` | 5,5 | .09 2, .10 3, .22 0,5 |
| `home` | 11,5 | .11 2, .19 1,5, .21 4, .23 3, .22 0,5, .27 0,5 |
| `platnosci` | 2,5 | .18 2, .22 0,5 |
| `witryna` | 4,5 | .20 4, .22 0,5 |
| 10 aplikacji Free | 10 | .12 5, .22 5 |
| `agent-nexus` | 3,5 | .13 0,5, .14 1, .17 0,5, .19 1, .22 0,5 |
| `agents` | 3 | .13 0,5, .17 0,5, .19 0,5, .22 0,5, .26 1 |
| `workspace` | 1 | .13 0,5, .22 0,5 |
| `memory` | 2 | .13 0,5, .16 1, .22 0,5 |
| `ai` | 1,5 | .13 0,5, .19 0,5, .22 0,5 |
| `builder` | 3 | .13 0,5, .22 0,5, .25 2 |
| `studio`, `video` | 1 + 1 | .13 0,5, .22 0,5 (każdy) |
| `audio` | 3 | .13 0,5, .19 0,5, .22 0,5, .27 1,5 |
| `design`, `migracja` | 1 | .22 0,5 + 0,5 |

### 19.3 Kolejność i kamienie

| Kamień | Warunek z tego dokumentu | Odniesienie |
|---|---|---|
| przed pierwszą promocją do `wewnetrzna` dowolnego repozytorium (dzień 56,5) | kroki „kontrola 7 z migawką reguł i regułami własnymi”, „pakiet `nexus-security` / `@nexus/security`” i „izolacja środowisk i składników” | szablon repozytorium |
| razem z procedurą usunięcia (krok „Procedura usunięcia konta” planu `tozsamosc`) | kroki „`auth_time` ≤ 600 s dla katalogu działań” i „uzupełnienia kontraktu identity” | kamień „procedura usunięcia konta” |
| przed włączeniem odbiorcy w `deletion_consumers` | krok „dostosowanie do rozdziałów „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i „Eksport danych”” (10 aplikacji Free) albo „jw. dla warstwy 3” (9 usług Premium) dla tego odbiorcy | kamienie „odbiorcy usunięcia konta” w aplikacjach Free i warstwie 3 |
| przed wejściem Premium do produkcji wewnętrznej (dzień 107) | krok „piaskownica agenta: test braku tokenu po przebiegu” (piaskownica 23/23) | plan wykonawczy `overview` (poza repozytorium), kamień „wejście Premium do produkcji wewnętrznej” |
| przed instancjami klientów Builder | krok „testy izolacji instancji klientów Builder w serwerowej kontroli jakości” | `builder` (instancje) |
| przy wydaniu klonów głosu | krok składników `audio` i `home` dla klonów głosu (DPIA jako dokument; zgoda z pola wyboru przy rejestracji) | krok „Klony głosu za zgodą” planu `audio` |
| przed produkcją publiczną fundamentu | krok „projekty dokumentów 2.0” (dokumenty 2.0 po przeglądzie), krok „obowiązek informacyjny o dostawcy modelu: dialogi pierwszego użycia” w części obowiązków „Free: polityka i interfejs stwierdzają, że aplikacje Free nie przekazują danych do modelu” i „Przed zakupem Premium” | obowiązek „Free: polityka i interfejs stwierdzają, że aplikacje Free nie przekazują danych do modelu” |
| przed sprzedażą Premium | kroki „`rejestr-czynnosci.yaml`” (DPIA Agent + Memory), „E2E usunięcia konta i eksportu na całym ekosystemie” i „test penetracyjny przed produkcją publiczną”, decyzja „umowy powierzenia, IOD i DPIA” | kryterium całości „Bezpieczeństwo” |

---

## 20. Ryzyka i blokady zewnętrzne

| Ryzyko | Skutek | Przeciwdziałanie |
|---|---|---|
| Decyzja „umowy powierzenia, IOD i DPIA” nierozstrzygnięta (umowy powierzenia Anthropic, Google, Stripe, dostawca serwera; IOD; DPIA) | sprzedaż Premium narusza art. 28 i rozdz. V RODO | warunek sprzedaży Premium; decyzja właściciela |
| Licencja CodeQL dla repozytoriów prywatnych (bezpłatny tylko dla open source; kod zamknięty wymaga licencji GitHub) | kontrola 32 bez podstawy licencyjnej | decyzja właściciela „CodeQL dla repozytoriów prywatnych”; wariant zastępczy: reguły przepływu danych `opengrep`/Semgrep (bez CodeQL) |
| Wymagania „procesy na koncie `nexus-sandbox`” i „seccomp: `EPERM` dla `keyctl`, `add_key`, `request_key`” (wiązanie `libseccomp` przez straż pakietów) niewykonalne na `bwrap` 0.11.1 | słabsza izolacja procesu od plików usługi | prototyp w kroku „Jednostki przejściowe `nexus-agent-run-*` i `nexus-agent-task-*`” planu `agent-nexus`; wariant: UID usługi z `InaccessiblePaths=` w jednostce przejściowej |
| Przegląd radcy (retencje 3 i 6 lat, klauzule AI, umowa powierzenia dla klientów biznesowych) | opóźnienie dokumentów 2.0 i obowiązku „Free: polityka i interfejs stwierdzają, że aplikacje Free nie przekazują danych do modelu” | projekty gotowe przed opublikowaniem dokumentów 2.0; wersja 1.3 obowiązuje do akceptacji |
| Decyzja „wizerunek, modele twarzy” | grupowanie twarzy w `photos`, funkcje twarzy w `studio`/`video` wyłączone | flagi wyłączone domyślnie |
| C2PA bez certyfikatu | tylko IPTC | wystarcza technicznie dla art. 50 ust. 2 („maszynowo czytelne”); potwierdzenie radcy |
| Domena hostingu Builder niekupiona | zagrożenie „strona klienta czyta ciasteczka Nexus Home” zależy od braku `Domain=` w ciasteczkach | reguła semgrep `Domain=`; zakup przed krokiem „Domena hostingu” planu `builder` |
| Brak zatwierdzonej automatyzacji kopii | polityka 1.3 niezgodna ze stanem; brak punktów cofnięcia migracji | rozdział „Kopie zapasowe a polityka”; decyzja właściciela „Kopie zapasowe (dziś brak)” z rozdziału „Sprawy do decyzji właściciela” w `docs/architecture/overview.md` |
| Skan aktywny ZAP zapisuje dane | uszkodzenie danych środowiska | wyłącznie `test` z kontami testowymi; produkcja tylko pasywnie (`testssl.sh`, `nuclei` z limitem) |
| Pakiety zapytań CodeQL offline (~1 GB) | czas pierwszego przebiegu runnera | `<katalog pamięci podręcznej>/codeql`, aktualizacja tygodniowa |
| Pliki składników z nazwami wycofanymi | wdrożenie niezgodne z procedurą | kontrola dokumentacji i kontrola jakości z listą `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu”, przed pakietem kontraktu 1.0.0 |

---

## 21. Sprawy do decyzji właściciela

| Nr | Sprawa | Rekomendacja | Blokuje |
|---|---|---|---|
| 1 | Umowy powierzenia, IOD, DPIA Agent + Memory (decyzja „umowy powierzenia, IOD i DPIA”) | warunek sprzedaży Premium | sprzedaż Premium |
| 2 | Retencje nowe (dzienniki 14/30 dni, `audit_log` 24 miesiące, dane Premium 90 dni, potwierdzenia 6 lat, rekord zgody na klon 3 lata) | jak w rozdziale „Retencja danych” | dokumenty 2.0 (krok „projekty dokumentów 2.0”) |
| 3 | Usuwanie nieaktywnych kont Free | 24 miesiące bez logowania, powiadomienia 30 i 7 dni wcześniej, ta sama procedura z `reason=inactive` | ograniczenie przechowywania; bez decyzji konta trwają do usunięcia przez użytkownika |
| 4 | Karencja usunięcia konta | bez karencji (zgodnie z polityką 1.3) | — |
| 5 | Klony głosu | włączyć po DPIA i przeglądzie radcy | krok „Klony głosu za zgodą” planu `audio` |
| 6 | Licencje modeli generatywnych, C2PA | tylko `commercial_ok=true`; IPTC do czasu certyfikatu C2PA | krok „`JobSpec` i wykonawca renderów na `kind=program`” planu `studio`, `video`, `audio` |
| 7 | CodeQL dla repozytoriów prywatnych | zakup licencji GitHub dla organizacji (razem z planem Team — `docs/architecture/overview.md`, sprawa „Konto GitHub `DanacoGroup`: organizacja z planem Team”) albo rezygnacja z kontroli 32 na rzecz reguł przepływu danych Semgrep/opengrep | kontrola 32 |
| 8 | Pakiety systemowe przez straż: wiązanie `libseccomp` dla Pythona | zatwierdzić przed krokiem „Jednostki przejściowe `nexus-agent-run-*` i `nexus-agent-task-*`” planu `agent-nexus` | wymaganie „seccomp: `EPERM` dla `keyctl`, `add_key`, `request_key`” |
| 9 | Cofanie kluczy urządzeń przy zmianie hasła (zmiana decyzji z commita `29a007c1`) | wszystkie poza bieżącym | audyt 06: zmiana hasła nie unieważnia kluczy urządzeń; krok „Naprawy audytu 06 — 7 błędów logowania i sesji” planu `tozsamosc` |
| 10 | Treść zdania o kopiach w polityce 2.0 | usunąć do czasu zatwierdzonej automatyzacji | krok „projekty dokumentów 2.0” |
| 11 | Adres zgłoszeń bezpieczeństwa `security@danaco-nexus.pl` | utworzyć skrzynkę lub alias | `security.txt` |

---

## 22. Rejestr decyzji

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| Decyzja 1 | Procedura usunięcia według rozstrzygnięcia „Usunięcie konta” (zdarzenie + `receipts`) | polecenie właściciela 2026-10-04: jedna wersja każdej sprawy | — |
| R2 | Drugi `stop-runs` w `nexus-agents` jako uzupełnienie kontraktu identity; kompletność usunięcia sprawdza test pozostałości w kontroli jakości odbiorcy i E2E całości, bez dodatkowej trasy kontrolnej | jedna procedura, mniej tras wewnętrznych; błąd odbiorcy wykrywa kontrola jakości przed wydaniem | tak |
| Decyzja 3 | Wykonanie u odbiorcy rejestrują `deletion_receipts`, wpis `audit_log` `account.purged` i metryka `nexus_<id>_account_purges_total` | zdarzeń zakończenia usunięcia po stronie odbiorców nie ma (`docs/architecture/overview.md`, podrozdział „Usunięcie konta i eksport danych”) | tak |
| Decyzja 4 | Pseudonimizacja `audit_log` u odbiorcy przed potwierdzeniem, w magazynie centralnym po `identity.account.purged` | brak jawnego `sub` w nowych wpisach `account.purged`; platforma nie jest odbiorcą z obowiązkiem potwierdzenia | tak |
| R5 | Pakiet `nexus-security` osobno od `nexus-api-contracts` (decyzja „Funkcje bezpieczeństwa w osobnym pakiecie `nexus-security`”) | zakres `nexus-api-contracts` ustalony w `docs/architecture/overview.md`, podrozdział „Rejestr pakietów” | tak |
| Decyzja 6 | Nowa rola `nexus_<id>_maintenance` (`BYPASSRLS`, retencja, usuwanie, pseudonimizacja) i jednostka `danaco-nexus-<id>-retencja` | RLS wymaga roli omijającej dla zadań systemowych; `_migrator` ma DDL i nie powinien działać cyklicznie | tak |
| Decyzja 7 | `audit_log` przekazywany do platformy przez HTTP (`audit-entries`), nie przez szynę zdarzeń | wpisy mają `details` i `ip_prefix`, których szyna nie przenosi (`forbidden-fields.json`); potrzebne potwierdzenie przyjęcia | tak |
| Decyzja 8 | Potwierdzenie informacji o modelu w `nexus_home.app.legal_acknowledgement`; usługi sprawdzają trasą wewnętrzną Home; brak potwierdzenia przed pierwszym przebiegiem — `403 wymagana-zgoda` (`consent=agent-model-info`) | jedno miejsce potwierdzeń; typ błędu z katalogu `docs/architecture/overview.md` („Katalog typów błędów (RFC 9457)”) z polami `consent`, `consent_url` | tak |
| Decyzja 9 | Odrzucanie tokenów usuniętych i cofniętych sesji przez lokalne listy odrzuceń z `identity.account.deleted`, `identity.account.disabled`, `identity.session.revoked` (`sid` w access tokenie) | ACL Valkey nie pozwala czytać kluczy identity z innych składników; czas reakcji ≤ 5 s bez introspekcji przy każdym żądaniu | tak |
| Decyzja 10 | Kontrola jakości 7 z migawką reguł Semgrep w `nexus-platform`, bez pobierania `p/ci` w czasie kontroli jakości | powtarzalność i praca bez sieci (decyzja „Skany: reguły Semgrep przypięte w repozytorium”) | tak |
| Decyzja 11 | ZAP pełny wyłącznie na przedsionku ekosystemu; produkcja tylko skanami nieinwazyjnymi | skan aktywny zapisuje dane | tak |
| Decyzja 12 | Nakład 99,5 osobodnia netto, zgodny z plan wykonawczy `overview` (poza repozytorium), rozdział „Tematy przekrojowe (liczone raz, poza sumami składników)” | ujednolicenie nazw nie zmienia zakresu pracy | tak |
| Decyzja 13 | Działania nieodwracalne agenta: `agent.interactions` `kind='approval'`, wpisy `interaction.approved`/`.rejected` | rozstrzygnięcie zasada 10, `docs/architecture/overview.md` 11.2 | tak |
| Decyzja 14 | Za niska rola w przestrzeni i podpisany adres innego zasobu — `404` | rozstrzygnięcie zasada 9; katalog `docs/architecture/overview.md` („Katalog typów błędów (RFC 9457)”) dopuszcza 403 tylko dla zakresu, CSRF, klienta, roli operatora i zgody | tak |

---

## 23. Stan ujednolicenia innych dokumentów

Ustalenia tego dokumentu są naniesione w plikach (2026-10-04):

| Dokument | Ustalenie |
|---|---|
| `docs/architecture/identity.md` (podrozdziały A.8 i A.10); `docs/architecture/overview.md`, podrozdział „Usunięcie konta i eksport danych” | `POST /api/agents/v1/internal/accounts/{sub}/stop-runs`; `deletion_consumers.stop_runs_url`; 22 odbiorców potwierdzających; `notify_address`, e-mail potwierdzenia, `sid` (kroki „`auth_time` ≤ 600 s dla katalogu działań” i „uzupełnienia kontraktu identity”) |
| `docs/architecture/platform.md`, rozdział „Wymagania `docs/adr/0013-security-and-gdpr.md` wykonywane w `nexus-platform`” | rola `nexus_<id>_maintenance`, jednostka `danaco-nexus-<id>-retencja`, kontrole 7 i 32–37, jednostka `danaco-nexus-platform-skany`, sekrety `szyfrowanie-danych`, `pseudonimizacja-klucz`, pakiet `nexus-security` (z `static_sandbox`), magazyn `audit_log` z trasami `audit-entries` i `audit/accounts/{sub}` |
| `docs/architecture/home.md`, rozdział „Wymagania `docs/adr/0013-security-and-gdpr.md` wykonywane w `nexus-home`” | tabela `legal_acknowledgement`; trasy `legal*`, `activity`, `account/deletion/preflight`; rejestr czynności i DPIA w `docs/zgodnosc/` |
| `docs/architecture/billing.md` rozdz. 1.3 | pole `legal_ack_version` w `POST /api/billing/v1/checkout-sessions` |
| `docs/architecture/website.md`, rozdział „Bezpieczeństwo i limity” | `tresc-prawna.json` jako źródło, wykaz podmiotów przetwarzających, polityka dopuszczalnego użycia, wykaz modeli, `security.txt` |
| `docs/architecture/agents.md` rozdz. 7 | katalog działań `audit_log` `agents` (rozdz. 8.3), retencje `browser_tasks` i `browser_task_steps` (rozdz. 9.2), części eksportu (rozdz. 11) |
| `docs/architecture/builder.md` decyzja 19 | moduł `static_sandbox` w `nexus-security` (krok „pakiet `nexus-security` / `@nexus/security`”) |
| pliki usług Premium i aplikacji Free | odbiorca `identity.account.deleted` + `receipts` + test pozostałości; dziennik dostępu z `act.sub`; `nexus-security` |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

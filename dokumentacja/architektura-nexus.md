<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Architektura Nexus 2.0 — ekosystem pod kontem Nexus Home

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Klasa dokumentu | plik główny architektury całości; jedyne źródło kontraktów wspólnych 26 składników |
| Zlecenie | `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja/ZLECENIE.md` (właściciel, 2026-10-03) |
| Podstawa | rozstrzygnięcia wiążące 2026-10-04 (rozdział „Rozstrzygnięcia wiążące (2026-10-04)”), 26 plików `architektura-<id>.md` i 26 plików `plan-wykonawczy-<id>.md` w tym katalogu, rozwiązania `solutions/01-r01.md` … `15-r15.md` |
| Data | 2026-10-04 |
| Dokumenty siostrzane | `struktura-ekosystemu.md` (perspektywa użytkownika i oferty), `plan-wykonawczy-nexus.md` (harmonogram całości), `solutions/01-r01.md` … `15-r15.md` |
| Hierarchia źródeł przy sprzeczności | `ZLECENIE.md` → rozstrzygnięcia wiążące (rozdział „Rozstrzygnięcia wiążące (2026-10-04)”) → ten dokument z załącznikami → `solutions/<nr>-r<nr>.md` → `architektura-<id>.md` → `plan-wykonawczy-<id>.md` |

## Spis treści

0. Słownik i identyfikatory
1. Marka i ekosystem
2. Warstwy i składniki
3. Nexus Home jako fundament
4. Reguła „Free bez AI”
5. Tożsamość: jeden dostawca OIDC
6. Uprawnienia Free/Premium, płatności i kredyty
7. System projektowy, powłoka i rejestr aplikacji
8. Wspólne usługi platformy i topologia
9. Model danych użytkownika
10. Kontrakty wspólne (API, błędy, tokeny usług, zdarzenia, punkty rozszerzeń)
11. Integracje między aplikacjami („naczynia połączone”)
12. Warstwa Premium z Agentem Nexus
13. Klienci natywni
14. Bezpieczeństwo i RODO
15. Układ repozytoriów i budowy
16. Co przechodzi z obecnych projektów, co wygasa
17. Decyzje architektoniczne (ADR)
18. Kontrola zgodności dokumentacji i kodu
19. Sprawy do decyzji właściciela
20. Nakład i kamienie fundamentu — wejście do `plan-wykonawczy-nexus.md`
21. Styki z `struktura-ekosystemu.md` i `plan-wykonawczy-nexus.md`
- Załącznik A. Kontrakty wspólne — treść pełna
- Załącznik B. Porty, konta i bazy 26 składników
- Załącznik C. Macierz zależności składników od fundamentu
- Załącznik D. Mapa błędów audytu 06 na składniki i kroki

---

## 0. Słownik i identyfikatory

### 0.1 Nazwy produktów (wyłącznie ze zlecenia)

| Nazwa | Znaczenie w architekturze |
|---|---|
| **Nexus** | marka i środowisko cyfrowe użytkownika; nie aplikacja, nie AI, nie poczta, nie chmura |
| **Nexus Home** | konto użytkownika i fundament ekosystemu; aplikacja `nexus-home` (strona, konta, plany i płatności, panel konta) |
| **aplikacja usługowa (Free)** | Mail, One, Cloud, Photos, Calendar (z notatkami), Contacts, Password, Wallet, Chat, Search — dostępne po założeniu konta, bez AI |
| **Nexus Premium** | plan płatny; odblokowuje 9 usług: Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents |
| **Agent Nexus** | jeden asystent, jedna pamięć, jeden kontekst, jedna historia — warstwa Premium nad aplikacjami Free |
| **Nexus Notes** | notatki; część aplikacji Nexus Calendar (repozytorium `nexus-calendar`), bez osobnego repozytorium (ADR 6) |

### 0.2 Pojęcia potoku

| Pojęcie | Znaczenie | Identyfikator środowiska |
|---|---|---|
| przedsionek składnika (repozytorium) | środowisko podglądu jednego repozytorium po kontroli jakości, host `<id>.przedsionek.danaco-nexus.pl` | `przedsionek` |
| produkcja wewnętrzna | kanał `wewnetrzna` w rejestrze artefaktów `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/`; gotowy składnik czeka na budowę główną | (kanał, nie środowisko uruchomieniowe) |
| budowa główna | złożenie ekosystemu z wersji aplikacji przypiętych w zamek ekosystemu `components.lock.json` w `materialy/potok/wydania/ecosystem/` | — |
| przedsionek ekosystemu | cały ekosystem z wersji zamka, `test.danaco-nexus.pl` | `test` |
| produkcja końcowa publiczna | cały ekosystem, platforma i witryna pod `danaco-nexus.pl` | `produkcja` |

### 0.3 Identyfikatory składników

Identyfikator składnika (kolumna 2) służy nazwom plików dokumentacji; identyfikator kodu (kolumna 3) jest jedyną nazwą w kodzie, trasach, zakresach, zdarzeniach, kontach, bazach, jednostkach i hostach. `n` to pozycja składnika i podstawa bloku portów (załącznik „Porty, konta i bazy 26 składników”).

| `n` | Składnik (pliki) | Kod (`<id>`) | Repozytorium | Warstwa |
|---|---|---|---|---|
| 0 | `home` | `home` | `nexus-home` | 1 — Nexus Home i tożsamość |
| 1 | `tozsamosc` | `identity` | `nexus-identity` | 1 |
| 2 | `platforma` | `platform` | `nexus-platform` | 4 — platforma |
| 3 | `platnosci` | `billing` | `nexus-billing` | 4 |
| 4 | `design` | `design` | `nexus-design` | 4 |
| 5 | `witryna` | `website` | `nexus-website` | 4 |
| 6 | `migracja` | `migracja` (skrypty) | katalog `nexus-platform/migracje` | 4 |
| 7–16 | `mail`, `one`, `cloud`, `photos`, `calendar`, `contacts`, `password`, `wallet`, `chat`, `search` | jak składnik | `nexus-<id>` | 2 — aplikacje Free |
| 17 | `agent-nexus` | `agent` | `nexus-agent` | 3 — Nexus Premium |
| 18–25 | `ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents` | jak składnik | `nexus-<id>` | 3 |

Razem 26 składników i 25 repozytoriów w organizacji GitHub `DanacoGroup` (migracja nie ma repozytorium). Uwaga nazewnicza: dzisiejszy kod Nexusa AI 1.0 to repozytorium `danaco-nexus` (cała aplikacja Nexus AI); w Nexus 2.0 nazwa **Nexus AI** oznacza wyłącznie usługę Premium (czat, głos, analiza plików, OCR, multimedia) w nowym repozytorium `nexus-ai`.

### 0.4 Rozstrzygnięcia wiążące (2026-10-04)

Każdy plik dokumentacji stosuje dokładnie te wersje. Inny wariant w dowolnym pliku jest błędem; kontrola maszynowa — rozdział „Kontrola zgodności dokumentacji i kodu”. Sprawy „Poddomeny czy ścieżki dla aplikacji”, „Oferta, ceny i limity” oraz „Układ repozytoriów, wdrożenia i kontrola kodu” rozstrzygnął właściciel 04.10.2026; wcześniej sprawa „Poddomeny czy ścieżki dla aplikacji” była otwarta z rekomendacją.

| Nr | Sprawa | Jedyna obowiązująca wersja | Szczegóły |
|---|---|---|---|
| 1 | Koperta zdarzeń | `id` (UUIDv7), `type`, `source` = `nexus-<repozytorium>/<proces>`, `subject` (`sub` konta albo `null`), `time` (RFC 3339 UTC), `data_version`, `request_id`, `data` | załącznik „Koperta zdarzeń i publikacja” |
| 2 | Tabela wychodząca | `event_outbox` (`id`, `stream`, `envelope`, `attempts`, `last_error`, `created_at`, `published_at`) w bazie każdego składnika; u odbiorcy `processed_events (group_name, event_id)` | załącznik „Koperta zdarzeń i publikacja” |
| 3 | Nazwy zdarzeń | `<id>.<obiekt>.<czynność w czasie przeszłym>`, obiekt wieloczłonowy łączony podkreśleniem; tożsamość `identity.*`, płatności `billing.*`, platforma `platform.*`, Nexus Home `home.*` | załączniki „Koperta zdarzeń i publikacja” i „Katalog zdarzeń fundamentu” |
| 4 | Usunięcie konta | `identity.account.deleted` = żądanie usunięcia (konto zablokowane) → każdy składnik usuwa dane i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` → po komplecie `identity.account.purged` | rozdział „Cykl życia konta”, załącznik „Usunięcie konta i eksport danych” |
| 5 | Eksport danych | `identity.account.export_requested` → składnik zapisuje część `PUT /api/identity/v1/internal/exports/{export_id}/parts/{skladnik}` → `identity.account.export_ready` | rozdział „Cykl życia konta”, załącznik „Usunięcie konta i eksport danych” |
| 6 | Prefiks tras | publiczne `/api/<id>/v1/…`, wewnętrzne `/api/<id>/v1/internal/…` | załącznik „Konwencje API” |
| 7 | Uprawnienia Free/Premium | jedna trasa `GET /api/billing/v1/entitlements/{sub}`; zdarzenie `billing.entitlements.changed`; jeden moduł uprawnień w `nexus-billing` | rozdział „Uprawnienia Free/Premium, płatności i kredyty” |
| 8 | Błędy HTTP | RFC 9457 `application/problem+json`, `type` = `https://danaco-nexus.pl/problemy/<kod>`; katalog 19 kodów | załącznik „Katalog typów błędów (RFC 9457)” |
| 9 | Tokeny | `aud` = `nexus-<id>`; zakresy wąskie `nexus.<id>.<czynność>`; zakres wewnętrzny usługi `nexus.<id>.internal` z listą klientów trasy `x-nexus-clients` | załączniki „Tokeny użytkownika i oświadczenia planu” i „Uwierzytelnianie między usługami” |
| 10 | Kontrola stanu i metryki | `GET /health/live`, `GET /health/ready` na porcie usługi; `GET /metrics` na porcie wewnętrznym; nazwy `nexus_<id>_<miara>_<jednostka>` | załącznik „Konwencje API”, podrozdział „Kontrola stanu, metryki i trasy operacyjne” |
| 11 | Porty | 8930–8999 i 9180 zajęte; składniki od 9200 w kolejności `n`, blok 10 portów: produkcja `+0` (HTTP), `+1` (wewnętrzny), `+2`, `+3`, `+4` (procesy dodatkowe; `+4` tylko dla trzeciego portu procesów dodatkowych: `mail`, `workspace`, `builder`, `agents`), przedsionek składnika `+5`, `+6`, przedsionek ekosystemu `+7`, `+8`, `+9` rezerwa | załącznik „Porty, konta i bazy 26 składników” |
| 12 | Środowiska | `produkcja`, `test` (przedsionek ekosystemu), `przedsionek` (przedsionek składnika); przyrostki `-test`, `-przedsionek` kont i jednostek, `_test`, `_przedsionek` baz; host `<id>.przedsionek.danaco-nexus.pl`; przypięcie wersji `nexus-home/components.lock.json` | rozdział „Konwencja środowisk (jedna dla 26 składników)” |
| 13 | Python | 3.12 (`.python-version` = `3.12`, `requires-python = "==3.12.*"`) | załącznik „Wersje narzędzi” |
| 14 | Aplikacje Free bez AI | narzędzia agenta do aplikacji Free (`mail_*`, `cloud_*`, `calendar_*` …) to łączniki w `nexus-agent`; repozytoria Free nie zawierają kodu AI | rozdział „Reguła „Free bez AI”” |
| 15 | Granica Agent / Memory | bieżące sesje Agent SDK w `nexus-agent`; `nexus-memory` przechowuje migawki i pamięć długą; kontekst `GET /api/memory/v1/context` | rozdział „Warstwa Premium z Agentem Nexus” |
| 16 | Punkty Premium w aplikacjach Free | plik `extensions/premium.json`; zdarzenia `<id>.premium_extension.viewed` i `<id>.premium_extension.activated` | rozdział „Punkty rozszerzeń Premium”, załącznik „Punkty rozszerzeń Premium” |
| 17 | Nakład liczony raz | piaskownica agenta w `agent-nexus`, obserwowalność w `platforma`, bezpieczeństwo i RODO („Bezpieczeństwo i RODO ekosystemu Nexus”) tylko część wspólna, moduły płatności i uprawnień w `platnosci`; w pozostałych plikach odwołanie bez osobodni | `plan-wykonawczy-nexus.md`, rozdział „Nakład całości” |
| 18 | Poddomeny czy ścieżki dla aplikacji | **rozstrzygnięte przez właściciela 04.10.2026:** poddomeny `<id>.danaco-nexus.pl`; adresy skrzynek w osobnej domenie `@nexus.mail.pl` | rozdziały „Adresy (decyzja właściciela nr 1, rozstrzygnięcie wiążące 18)” i „Sprawy do decyzji właściciela” |
| 19 | Oferta, ceny i limity | **decyzja właściciela 04.10.2026:** plany `free`, `standard`, `premium`, `professional`, `business`, `ultra` (+ `internal_unlimited`); `nexus_plan` ∈ {`free`, `standard`, `premium`}; ceny netto + 23% VAT, miesięcznie albo rocznie (11 za 12); bez okresu próbnego; bez sprzedaży miejsc; liczby kredytów niewidoczne dla klienta; przekroczenie limitu → baner z propozycją wyższego planu | załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”, `solutions/14-r14.md` |
| 20 | Układ repozytoriów, wdrożenia i kontrola kodu | **decyzja właściciela 04.10.2026:** model Vercel/Turborepo (`apps/`, `packages/`), repozytorium zbiorcze `nexus-home`, podgląd PR, cofnięcie do dowolnej przechowywanej wersji; szybka pętla `danaco-quality-check` ≤ 5 s po każdej małej zmianie i przy commicie, pełna kontrola jakości CI raz na PR | załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”, rozdziały „Repozytoria”, „Model wdrożeń (zgodność z Vercel)” i „Dostęp do podglądów (`test` i przedsionki)”, `architektura-platforma.md`, rozdział „Trzy poziomy kontroli (decyzja właściciela 04.10.2026)” |
| 21 | Obecny system i środowisko testerów | **decyzja właściciela 04.10.2026:** obecny Nexus AI (`danaco-nexus.pl`, repozytorium `danaco-nexus`, jego baza, Stalwart, Nextcloud, płatności) działa dalej bez zmian i służy testerom; Nexus 2.0 powstaje wyłącznie w nowych repozytoriach i środowiskach; testerzy korzystają z `beta.danaco-nexus.pl` (hasło podglądu od właściciela) z prawdziwymi płatnościami Stripe od pierwszej budowy ekosystemu; sprzedaż komercyjna rusza w Google Play i App Store (zakup w aplikacji); przełączenie `danaco-nexus.pl` na Nexus 2.0 to osobna, przyszła decyzja właściciela, bez migracji danych z Nexusa 1.0 (`plan-wykonawczy-nexus.md`, rozdział „Obecny system i start bez migracji”) | wszystkie składniki | kroki zmieniające obecny system (naprawy audytu 06 w `danaco-nexus`) wyłącznie na polecenie |
| 22 | Działa i wygląda — warunek ukończenia każdego kroku z interfejsem | **polecenie właściciela 04.10.2026:** krok z interfejsem jest ukończony dopiero, gdy ekrany realnie działają i wyglądają jak wzorzec: (1) każda aplikacja ma wzorce kluczowych ekranów (krok „Wzorce ekranów 19 aplikacji” w `plan-wykonawczy-design.md`, katalog `screens/` w repozytorium aplikacji: plik `screens.json` z listą ekranów, danymi przykładowymi i stanami); (2) kontrola jakości „Działa i wygląda” (`architektura-platforma.md`, rozdział „Lista kontroli”) przechodzi przez ekrany w prawdziwej przeglądarce na podglądzie PR i porównuje zrzuty ze wzorcem; (3) PR kroku zawiera zrzuty ekranów (telefon 360 px i komputer 1280 px, motyw jasny i ciemny); (4) przy każdym kamieniu milowym orkiestrator publikuje pokaz dla właściciela: stronę ze zrzutami i odnośnikiem do `beta.danaco-nexus.pl` (`plan-wykonawczy-nexus.md`, rozdział „Tryb wykonania: orkiestracja agentów (decyzja „Obsada”, 04.10.2026)”) | wszystkie składniki z interfejsem | brak |
| 23 | Układ projektu i katalogów | **decyzje właściciela 05.10.2026:** (1) wszystko, co dotyczy projektu, leży w `/danaco-nexus/danaco-projects/danaco-nexus-2.0`; (2) obszary z kodem: `products/apps/` (12 aplikacji: `nexus-home-app`, `nexus-mail`, `nexus-one`, `nexus-cloud`, `nexus-photos`, `nexus-calendar`, `nexus-contacts`, `nexus-password`, `nexus-wallet`, `nexus-chat`, `nexus-search`, `nexus-ai`), `products/native/` (`nexus-mobile`, `nexus-desktop`), `products/sites/` (`nexus-website`), `platform/` (`nexus-identity`, `nexus-billing`, `nexus-platform`), `design/` (`nexus-design`, `nexus-brand`), `content/` (`nexus-content`), `marketing/` (`nexus-marketing`), `delivery/` (`nexus-environments`), `quality/` (`nexus-quality`), `operations/` (`nexus-operations`), `models/` (`nexus-models`), `documentation/` (`nexus-docs`); w nich wyłącznie repozytoria; (3) obszary działające poza git (to, co służy budowie i wypychaniu na produkcję): `environments/{production,test,staging,previews}/<aplikacja>/{app,config,data}`, `releases/{apps,ecosystem,channels}`, `registries/{npm,python,models}`, `pipeline/{runs,locks,reports}`, `build/{state,logs,worktrees}`; poza projektem są wyłącznie programy wspólne serwera (Caddy, programy baz danych, kosz, Claude Code, środowiska uruchomieniowe) w `/danaco-nexus/danaco-services` — aplikacje wydane na produkcję i przedsionek oraz dane ich baz leżą w projekcie, w `environments/<etap>/<aplikacja>/{app,config,data}`, konfiguracja w `/etc` i dzienniki w `/danaco-nexus/danaco-services/logs/nexus-home/{production,test,staging,previews,pipeline}/`; (4) **Nexus AI to jedna aplikacja z modułami** w repozytorium `nexus-ai` (`packages/<moduł>/`): `chat`, `agent` (dawny składnik `agent-nexus`, repozytorium `nexus-agent`), `memory`, `agents`, `workspace`, `builder`, `studio`, `video`, `audio`; kroki planów tych składników wykonuje się w `nexus-ai` w module o tej nazwie; (5) nazwy dawnego układu `/danaco/nexus/` (`rejestr/…`, `aplikacja/srodowiska/…`, `wykonanie/…`, `apps/<id>`) czyta się według tabeli odpowiedników w `architektura-platforma.md`, rozdział „Układ katalogów docelowy” (układ po rozstrzygnięciach „Układ projektu i repozytoriów Nexus 2.0” oraz „Wydanie całej aplikacji”) | wszystkie składniki | brak |
| 24 | Adres środowiska testerów | **decyzja wykonawcy 05.10.2026 (zgodna z rozstrzygnięciem 21):** `test.danaco-nexus.pl`, `mail.danaco-nexus.pl`, `cloud.danaco-nexus.pl`, `app.danaco-nexus.pl`, `api.danaco-nexus.pl` i `danaco-nexus.pl` należą do obecnego systemu i zostają bez zmian; środowisko testerów Nexus 2.0 (dawne `test` w dokumentach) działa pod `beta.danaco-nexus.pl`, a aplikacje pod `<id>.beta.danaco-nexus.pl` (hasło podglądu jak w rozdziale „Dostęp do podglądów (`test` i przedsionki)”); przedsionki składników pod `<id>.staging.danaco-nexus.pl`, podglądy PR pod `pr-<n>.<id>.staging.danaco-nexus.pl`; przejęcie adresów produkcji (w tym `danaco-nexus.pl`) przez Nexus 2.0 to osobna, przyszła decyzja właściciela, bez migracji danych | wszystkie składniki, kroki planu platformy „Przedsionek repozytorium”, „Przedsionek ekosystemu `test.danaco-nexus.pl`” i „Model wdrożeń Vercel”, DNS | żadnego wpisu Caddy ani DNS istniejących hostów nie zmienia się |
| 25 | Zasoby systemowe Nexus 2.0 (uzgodnione z planem przeprowadzki katalogów, 05.10.2026) | (1) każda ścieżka w jednostkach systemd, plikach Caddy i konfiguracji klastrów wskazuje `/danaco-nexus/danaco-projects/…` albo `/danaco-nexus/danaco-services/…`, nigdy `/danaco/…`; wyjątek: programy wspólne dostępne dziś tylko pod starą ścieżką (np. `/danaco-nexus/danaco-services/postgresql`) — takie odwołanie zapisuje się z plikiem i wierszem; (2) klaster PostgreSQL przedsionków: dane w `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/staging/nexus-home/data/postgres` (klaster wspólny wszystkich aplikacji) (miejsce danych produkcji czeka na decyzję właściciela); (3) każda jednostka ma `RequiresMountsFor=` z punktem montowania, z którego korzysta (`/danaco-nexus/danaco-projects` lub `/danaco-nexus/danaco-services`); (4) każdy utworzony zasób (konto, jednostka, port, ścieżki, pliki w `/etc`, odwołania do `/danaco/…`) agent dopisuje wierszem do `/danaco-nexus/danaco-projects/danaco-nexus-2.0/build/workspace/dzienniki/zasoby-systemowe.md` | kroki tworzące zasoby systemowe (kroki eksploatacji i potoku wydań planu platformy, wydania składników) | brak |
| 26 | Nazwy w kodzie i układ wnętrza repozytoriów (05.10.2026, standard katalogów) | (1) w każdym repozytorium na najwyższym poziomie wyłącznie katalogi z załącznika „Układ repozytorium i struktura kodu (model Vercel / Turborepo)” (`apps`, `packages`, `openapi`, `contracts`, `migrations`, `extensions`, `config`, `tests`, `tools`, `deploy`, `docs`); katalogi opisane w architekturach składników po polsku (np. w `nexus-platform`: `uslugi/`, `serwer/`, `potok/`, `panel/`, `szablon-repozytorium/`, `pakiety/`, `obserwowalnosc/`) stają się programami w `apps/<nazwa>` albo bibliotekami w `packages/<nazwa>`; (2) nazwy w kodzie (katalogi, pliki, pakiety, moduły, polecenia CLI, jednostki, konta, tabele, kolumny, zmienne) są angielskie według słownika `glossary-names.md` (wiążący); polska nazwa z dokumentacji, której brak w słowniku, dostaje angielski termin branżowy, a wykonawca zapisuje parę „polska → angielska” w `/danaco-nexus/danaco-projects/danaco-nexus-2.0/build/workspace/dzienniki/propozycje-nazw.md`; (3) teksty dla ludzi (interfejs, dokumentacja, komunikaty, opisy PR) po polsku; (4) kod z polskimi nazwami w kodzie, który już powstał, przemianowuje się w następnym kroku danego repozytorium; (5) miejsca ujednolicone: E2E przekrojowe (w dokumentach `nexus-home/e2e/`) → repozytorium `quality/nexus-quality` (`tests/e2e/`); katalog `observability/` w repozytoriach → `config/observability/`; `screens/` i wzorce ekranów (rozstrzygnięcie „Działa i wygląda — warunek ukończenia każdego kroku z interfejsem”) → `tests/visual/screens/` (`screens.json` i zrzuty wzorcowe); wynik budowy `registry/` i `obserwacja.toml` → `releases/ecosystem/<wersja>/`; skrót hasła podglądu jeden plik `/etc/danaco/caddy/staging-password` (oba warianty z dokumentów); zapis sesji CLI Memory (`/danaco/dane/nexus-memory/cli-store`) → `environments/<środowisko>/nexus-ai/data/cli-store/` | wszystkie repozytoria | brak |
| 27 | Dostęp do modeli Claude | **decyzja właściciela 06.10.2026:** Nexus 2.0 korzysta z modeli Claude wyłącznie przez Claude Agent SDK rozliczany kluczem API Anthropic. Zakazane: Claude Code CLI jako silnik produktu, rotacja kont, konta subskrypcyjne i logowanie OAuth do Claude. Klucz API to sekret usługi (manifest sekretów, `/etc/danaco/nexus-home/<środowisko>/<składnik>/secrets/`, 0600), nigdy w kodzie ani dziennikach; obowiązkowy limit wydatków (globalny i na aplikację) i liczenie zużycia (tokeny, koszt) na użytkownika i aplikację w bazie składnika, dostępne dla rozliczeń (`nexus-billing`). **Zasada rozliczeń (decyzja właściciela 06.10.2026):** jedno konto API Anthropic Danaco i jeden klucz dla wszystkich użytkowników; każde wywołanie API — także wewnętrzne wywołania Agent SDK i podagenci — jest przypisane do użytkownika, który uruchomił czynność, i zapisane w jego rozliczeniu. Użytkownik płaci za te same pozycje, które Anthropic nalicza Danaco (tokeny wejścia z promptem systemowym, historią, plikami i wynikami narzędzi; tokeny wyjścia z myśleniem; zapis i odczyt pamięci podręcznej; narzędzia po stronie Anthropic), według cennika modelu użytego w wywołaniu: koszt = pola `usage` odpowiedzi API × mnożnik marży z konfiguracji (nie stała w kodzie), także dla wywołań przerwanych, zakończonych błędem i odrzuconych. Przed każdym wywołaniem liczy się tokeny wejścia (`count_tokens`) i sprawdza saldo; brak pokrycia wejścia i minimalnej odpowiedzi = wywołanie nie jest wysyłane, a czynność kończy się komunikatem o braku kredytów; w pozostałych przypadkach `max_tokens` ogranicza saldo. Saldo nie schodzi poniżej zera, nie ma stanu „nieopłacone”, Danaco nie dopłaca za użytkownika (`architektura-platnosci.md`, rozdział „Rozliczenie wywołań API Anthropic (jeden klucz, koszt z `usage`, brak salda ujemnego)”). Zapisy dokumentów zakładające CLI czyta się jako Agent SDK z tym samym zakresem funkcji | `nexus-ai` (moduły agent, builder, workspace, studio i pozostałe korzystające z modeli), `nexus-billing`, `platforma` (sekrety) | wszystkie kroki z Claude Code CLI wykonuje się na Agent SDK |
| 28 | Układ projektu i repozytoriów Nexus 2.0 | **decyzja właściciela 06.10.2026 (zastępuje układ z rozstrzygnięcia „Układ projektu i katalogów”, punkty 1–3):** układ jak w Nexus 1.0. (1) `/danaco-nexus/danaco-projects/danaco-nexus-2.0` nie jest repozytorium; elementy: `nexus-home` (strona, konta, plany i płatności, panel konta), `nexus-ai`, `nexus-mail`, `nexus-one`, `nexus-chat`, `nexus-cloud`, `nexus-calendar`, `nexus-contacts`, `nexus-photos`, `nexus-search`, `nexus-password`, `nexus-wallet`, `nexus-desktop`, `nexus-mobile`, `nexus-design`, `nexus-brand`; każdy ma `kod/` (repozytorium wewnętrzne, bez zdalnego), `wersje/`, `przedsionek/` i `produkcja/` (`aplikacja` → `../wersje/<wersja>/files`, `konfiguracja/`, `dane/`) oraz `przywracanie/` (punkty `1`…`20` i `bazowy`, dowiązania na `../wersje/`); `nexus-home/kod/` ma `strona/` (dawne `nexus-website`), `konta/` (`nexus-identity`), `plany-i-platnosci/` (`nexus-billing`), `panel-konta/` (`nexus-home-app`). (2) `repozytorium/` to jedyne repozytorium GitHub `DanacoGroup/danaco-nexus-2.0`: elementy przez git subtree z `<element>/kod` po każdym scaleniu, `platforma/` (serwer, usługi, Caddy, jednostki, kontrole — z `nexus-platform`), `umowy/` (kontrakty i pakiety kontraktowe), `testy-e2e/`, `dokumentacja/`, `wydania/` (potok wydań `nexus-releases`, szablon repozytorium, skrypty budowy). (3) `materialy/` poza gitem: marketing, treści, modele, Chromium, budowa, potok. (4) Dawne repozytoria `DanacoGroup/nexus-<id>` są zarchiwizowane; tam, gdzie dokumentacja mówi o „repozytorium `nexus-<id>`”, chodzi o `kod/` elementu albo katalog w `repozytorium/`; pole `repository` w `nexus-release.toml` i rejestrze zostaje identyfikatorem składnika. (5) Dzienniki: `/danaco-nexus/danaco-services/logs/danaco-nexus-2.0/<element>/<etap>/`. (6) W czasie budowy Nexus 2.0 nie zmienia DNS, Caddy ani certyfikatów domen `danaco-nexus.pl` i `nexus.mail.pl`; przedsionki i podgląd 2.0 tylko lokalnie (porty, tunel), chyba że właściciel wskaże osobny adres | wszystkie składniki | brak |
| 29 | Wydanie całej aplikacji | **decyzja właściciela 07.10.2026 (zastępuje wydania pojedynczych składników z `architektura-platforma.md` część W):** jednostką wydania jest aplikacja, czyli element z jednym repozytorium wewnętrznym `kod/`: 16 aplikacji (`home`, `ai`, `mail`, `one`, `chat`, `cloud`, `calendar`, `contacts`, `photos`, `search`, `password`, `wallet`, `desktop`, `mobile`, `design`, `brand`), każda z jednym numerem wersji `RRRRMMDD-GGMMSS-commit`. Aplikacji nie dzieli się na mniejsze wydania: (1) `nexus-home` wydaje się w całości (strona, konta, plany i płatności, panel konta — deklaracja `kod/nexus-release.toml` z polem `parts`, części w podkatalogach artefaktu); `nexus-ai` wydaje się w całości z wszystkimi modułami (agent, pamięć, agenci, workspace, builder, studio, wideo, audio); (2) kontrola jakości sprawdza każdą część jej profilem; artefakt aplikacji wymaga zielonej kontroli jakości wszystkich części na tym samym commicie `main` repozytorium wewnętrznego (bez PR i bez GitHuba); (3) wersja trafia do `<element>/wersje/<wersja>`; przełączenie przestawia jedno dowiązanie `przedsionek/aplikacja` albo `produkcja/aplikacja` i restartuje usługi wszystkich składników aplikacji; składnik będący częścią działa z podkatalogu wydania (`aplikacja/<część>`) i ma dane w `dane/<składnik>`; (4) cofnięcie produkcji: `przywracanie/1…20` (od najnowszej poprzedniej) i `przywracanie/bazowy` (pierwsza wersja produkcyjna); przedsionek nie ma punktów cofnięcia; (5) rejestr usług `components.json` zostaje rejestrem procesów (konta, bazy, porty, jednostki): pole `repozytorium` wskazuje element aplikacji, `czesc` — podkatalog części; rejestr `wydania/config/repositories.toml` zawiera wpisy części do kontroli jakości, wydawalny jest tylko wpis o identyfikatorze aplikacji; (6) tam, gdzie plany i architektury mówią o wydaniu, kanale, wersji albo zamku „składnika” (`components.lock.json`, `aktualizacja/<id>`, kroki „Wydanie”), chodzi o aplikację; zamek ekosystemu wymienia aplikacje, nie części; (7) platforma (`repozytorium/platforma`, składniki `platform` i `migracja`) nie jest aplikacją: instaluje ją instalator platformy z `main` repozytorium `danaco-nexus-2.0`, a jej dane środowisk są w `nexus-home/<przedsionek|produkcja>/dane`; (8) dowiązania `aplikacja` i `przywracanie/*` są względne (`../wersje/<wersja>/files`); (9) środowisko `test` (przedsionek ekosystemu dla testerów) jest wstrzymane razem z adresami na domenach Nexusa 1.0 (rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”, punkt 6); katalog `<element>/test/` powstaje dopiero po wskazaniu przez właściciela osobnego adresu; (10) `nexus-desktop` i `nexus-mobile` dostają deklarację wydania `kod/nexus-release.toml` w krokach „Repozytorium nexus-desktop z potokiem (Tauri 2)” i „Repozytorium nexus-mobile z potokiem rodzaju `client`” (repozytoria z potokiem rodzaju `client`), `nexus-brand` — w pierwszym kroku, który wnosi do niego treść | wszystkie składniki, potok wydań | brak |

### 0.5 Oznaczenia kroków planów

Krok planu ma identyfikator `<składnik>.<numer>` z numerem dwucyfrowym, np. `mail.15`, `agent-nexus.07`. Plany z częściami mają literę części: `platforma.E01` … (eksploatacja), `platforma.W01` … (potok wydań), `platforma.K01`, `platforma.K02` (kontrakty w kodzie), `platnosci.P01` … (płatności i kredyty), `platnosci.U01` … (uprawnienia). Kroki tematów przekrojowych: `r04.R01` … (szyna i dane wspólne), `r04.K01` … (kontrakt aplikacji Free), `r07.01` … (powiadomienia), `r09.01` … (klienci natywni, w `plan-wykonawczy-ai.md`), `r12.01` … (obserwowalność), `r13.01` … (bezpieczeństwo i RODO). Zależność od kroku innego planu podaje się zawsze tytułem kroku z tabeli definicji tego planu; identyfikator pozostaje kluczem harmonogramu i gałęzi `krok/<id>`.

---

## 1. Marka i ekosystem

### 1.1 Zasada

Użytkownik nie wybiera produktu, tylko zakłada konto. Odpowiedź na pytanie „Co dostaję po założeniu konta?” jest zarazem kształtem architektury:

| Zasada zlecenia | Skutek architektoniczny |
|---|---|
| Nexus to środowisko, nie aplikacja | jedna marka, jedna powłoka nawigacji (`@nexus/design-shell`), jeden rejestr aplikacji (`registry/apps.json`), jeden system projektowy (`nexus-design`) |
| Każdy zaczyna w Nexus Home | jedno konto (`sub`), jeden dostawca OIDC (`nexus-identity`), ekran logowania `/zaloguj` z repozytorium `nexus-home`, panel startowy z kaflami wszystkich aplikacji |
| W Free nie ma AI | reguła egzekwowana na pięciu poziomach (rozdział „Reguła „Free bez AI””); kod AI wyłącznie w 9 repozytoriach warstwy 3 |
| Plany według załącznika „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” | Free (Nexus Home i 10 aplikacji, bez miejsca na pliki), Personal Standard (miejsce bez AI) oraz plany z Agentem Nexus: Personal Premium, Professional, Business, Ultra AI; poziom `premium` odblokowuje zakresy `nexus.agent` i usług Premium, kredyty i punkty rozszerzeń |
| Aplikacje to „naczynia połączone” | wspólne magazyny prawdy (Stalwart, Nextcloud, Chromium Sync), jedna szyna zdarzeń, jeden licznik przestrzeni, jeden indeks wyszukiwania, jedno centrum powiadomień (rozdział „Integracje między aplikacjami („naczynia połączone”)”) |
| Nexus ≠ Google: AI jest warstwą premium | Agent Nexus czyta dane aplikacji Free wyłącznie przez wymianę tokenu po zgodzie w Nexus Memory; aplikacje Free nigdy nie wołają agenta (rozdziały „Reguła „Free bez AI”” i „Warstwa Premium z Agentem Nexus”) |

### 1.2 Struktura ekosystemu

```
NEXUS
├── Nexus Home ............................ nexus-home (strona, konta, plany i płatności, panel konta)
├── Mail ......... nexus-mail       ├── Contacts ... nexus-contacts
├── One .......... nexus-one        ├── Password ... nexus-password
├── Cloud ........ nexus-cloud      ├── Wallet ..... nexus-wallet
├── Photos ....... nexus-photos     ├── Chat ....... nexus-chat
├── Calendar ..... nexus-calendar   └── Search ..... nexus-search
│   (kalendarz, zadania, notatki)
├── Nexus Premium
│   ├── Agent Nexus .. nexus-agent     ├── Studio ... nexus-studio
│   ├── AI ........... nexus-ai        ├── Video .... nexus-video (+ biblioteka nexus-media-core)
│   ├── Memory ....... nexus-memory    ├── Audio .... nexus-audio
│   ├── Workspace .... nexus-workspace └── Agents ... nexus-agents
│   └── Builder ...... nexus-builder
└── fundament: nexus-platform (z migracjami), nexus-billing, nexus-design, nexus-website
```

Oferta widziana przez użytkownika (pakiety, nazwy w nawigacji, adresy, ceny, przepływy) jest opisana w `struktura-ekosystemu.md`; ten dokument opisuje, jak ją zbudować.

---

## 2. Warstwy i składniki

### 2.1 Cztery warstwy

| Warstwa | Składniki (repozytorium) | Co daje | Czego nie robi |
|---|---|---|---|
| 1. Nexus Home i tożsamość | `nexus-home`, `nexus-identity` | konto, logowanie OIDC, profil, ustawienia, urządzenia, panel startowy, kontekst powłoki, budowa główna ekosystemu | nie wywołuje modeli; nie przechowuje danych aplikacji |
| 2. Aplikacje Free (10) | `nexus-mail`, `nexus-one`, `nexus-cloud`, `nexus-photos`, `nexus-calendar`, `nexus-contacts`, `nexus-password`, `nexus-wallet`, `nexus-chat`, `nexus-search` | komunikacja, przeglądarka, pliki i zdjęcia (od planu Personal Standard), organizacja z notatkami, hasła, finanse, czat, wyszukiwanie | żadnego wywołania agenta, modeli ani proxy modeli; punkty rozszerzeń Premium tylko zadeklarowane |
| 3. Nexus Premium (9) | `nexus-agent`, `nexus-ai`, `nexus-memory`, `nexus-workspace`, `nexus-builder`, `nexus-studio`, `nexus-video`, `nexus-audio`, `nexus-agents` | jeden Agent Nexus z jedną pamięcią i historią; usługi twórcze i agenci specjalistyczni | nie zastępuje aplikacji Free; nie ma własnych kont ani płatności |
| 4. Platforma i elementy wspólne | `nexus-platform` (z `migrations/`), `nexus-billing`, `nexus-design`, `nexus-website` | środowiska, izolacja, potok wydań, panel operatora, obserwowalność; plan, uprawnienia, Stripe, kredyty; tokeny i powłoka; witryna publiczna | nie zawiera logiki aplikacji |

### 2.2 Diagram zależności

Strzałka `A --> B` = „A korzysta z B”. Macierz zależności każdego składnika od elementów fundamentu: załącznik „Macierz zależności składników od fundamentu”.

```mermaid
flowchart TB
  subgraph W1["Warstwa 1: Nexus Home i tożsamość"]
    home["Nexus Home · nexus-home"]
    identity["dostawca OIDC · nexus-identity"]
  end
  subgraph W2["Warstwa 2: aplikacje Free (bez AI)"]
    mail["Mail · Stalwart"]
    calendar["Calendar + notatki"]
    contacts["Contacts"]
    cloud["Cloud · Nextcloud"]
    photos["Photos"]
    chat["Chat"]
    one["One · Chromium + Sync"]
    password["Password"]
    wallet["Wallet"]
    search["Search · indeks"]
  end
  subgraph W3["Warstwa 3: Nexus Premium"]
    agent["Agent Nexus · nexus-agent"]
    memory["Memory · zgody, Qdrant"]
    uslugi["AI, Workspace, Builder,<br/>Studio, Video, Audio, Agents"]
  end
  subgraph W4["Warstwa 4: platforma"]
    platform["nexus-platform<br/>środowiska, potok, szyna, doctor"]
    billing["nexus-billing<br/>plan, uprawnienia, kredyty"]
    design["nexus-design<br/>tokeny, powłoka"]
    website["nexus-website"]
  end
  home --> identity
  home --> billing
  home --> design
  home -->|components.lock.json| platform
  identity <-->|migawka uprawnień / klient usługi| billing
  website -->|rejestr aplikacji, cennik| home
  W2 -->|OIDC, uprawnienia, powłoka, środowiska| W1
  W2 --> W4
  calendar -->|JMAP| mail
  contacts -->|JMAP, CardDAV| mail
  photos -->|WebDAV, trasy usługowe| cloud
  chat -->|załączniki| cloud
  password -->|REST Sync| one
  wallet -->|faktury, saldo| billing
  search -.->|search-documents| mail & cloud & calendar & contacts & photos & chat
  uslugi --> agent
  agent --> memory
  memory -->|decyzja zgody| identity
  agent -.->|wymiana tokenu RFC 8693, tylko premium| W2
  W3 -->|kredyty, 402| billing
```

### 2.3 Repozytoria z wartościami podstawowymi

| `n` | Repozytorium | Rodzaj artefaktu | Źródło kodu | Plik architektury | Nakład (osobodni, plan składnika) |
|---|---|---|---|---|---|
| 0 | `nexus-home` | `ecosystem` + `service` + `web` + `package` | Nexus AI `frontend/src/portal`, `api/modules/konto.py`, `urzadzenia.py`, `ustawienia`; reszta nowa | `architektura-home.md` | 63 |
| 1 | `nexus-identity` | `service` + `package` | Nexus AI `backend/nexus/oidc`, `api/auth.py`, `portal/konta.py`; zachowanie z `nexus-mail-accounts`, `nexus-account` | `architektura-tozsamosc.md` | 94 |
| 2 | `nexus-platform` | `tool` + `service` + `package` | Nexus AI `deploy/*`, `doctor.py`, `kontrole/`; `nexus-mail-infra`, `nexus-mail-admin`; `nexus-infra/update-server` (wzorzec) | `architektura-platforma.md` | 154 |
| 3 | `nexus-billing` | `service` + `web` + `package` | Nexus AI `backend/nexus/platnosci`, `lejek/`, `frontend/src/platnosci` | `architektura-platnosci.md` | 90,5 |
| 4 | `nexus-design` | `package` + `web` | `nexus-ai/marka`, `design-tokens`; `nexus-design-system` (Nexus One); `packages/design-system`, `brand` (Nexus Mail) | `architektura-design.md` | 88,5 |
| 5 | `nexus-website` | `web` (statyczny) | `danaco-nexus-pl` (Astro), portal treści Nexus AI | `architektura-witryna.md` | 58 |
| 6 | (`nexus-platform/migracje`) | część artefaktu `nexus-platform` | dane Nexus AI, Nexus Mail, Nexus One | (migracja z Nexusa 1.0 – poza planem 2.0) | 33 (38 z rezerwą) |
| 7 | `nexus-mail` | `service` + `web` + `client` | 6 repozytoriów `nexus-mail-*`; Nexus AI `skrzynki/`, `deploy/poczta` | `architektura-mail.md` | 80,5 |
| 8 | `nexus-one` | `client` + `service` | `nexus-one-1` (wiążąca linia), `nexus-one-2/dist` | `architektura-one.md` | 143 (110 bez macOS i Androida) |
| 9 | `nexus-cloud` | `service` + `web` | Nexus AI `cloud.py`, `cloud_service.py`, `chmura_konta.py`, `deploy/chmura` | `architektura-cloud.md` | 73,5 |
| 10 | `nexus-photos` | `service` + `web` | nowe (wzorzec miniatur z `tools/imaging.py`) | `architektura-photos.md` | 54,5 |
| 11 | `nexus-calendar` | `service` + `web` | Nexus Mail F8 (`CalendarApi`, `Task`, `Notes`), Nexus AI `kalendarz.py` | `architektura-calendar.md` | 80 |
| 12 | `nexus-contacts` | `service` + `web` | Nexus Mail F8 (`ContactsApi`) | `architektura-contacts.md` | 47 |
| 13 | `nexus-password` | `service` + `web` | nowe; dane haseł z serwera Sync Nexus One | `architektura-password.md` | 82 + zewnętrzny audyt kryptograficzny |
| 14 | `nexus-wallet` | `web` (+ API przepustek) | nowe; widok nad `nexus-billing` | `architektura-wallet.md` | 35,5 |
| 15 | `nexus-chat` | `service` + `web` | nowe; wzorce WebSocket i Web Push | `architektura-chat.md` | 60 |
| 16 | `nexus-search` | `service` + `web` | `tools/research.py`, `research/web.py`; indeks nowy | `architektura-search.md` | 76 |
| 17 | `nexus-agent` | `service` + `package` | Nexus AI `backend/nexus/agent`, `worker.py`, `kolejka_zadan.py`, `mcp_server.py`, `tools/` | `architektura-agent-nexus.md` | 129 |
| 18 | `nexus-ai` | `service` + `web` + `client` | czat, `VoiceMode`, `ocr/`, `tlumacz`, `research`, `wycinanie`; klienci natywni | `architektura-ai.md` | 61 |
| 19 | `nexus-memory` | `service` | `knowledge.py` (Qdrant, fastembed), `modules/wiedza`; zgody nowe | `architektura-memory.md` | 91 |
| 20 | `nexus-workspace` | `service` + `web` | `platnosci/grupy.py`, `api/modules/grupy.py`, `kod.py` | `architektura-workspace.md` | 57,5 |
| 21 | `nexus-builder` | `service` + `web` | `tworczy/strony.py`, `tools/strony.py`, `kit_www.py` | `architektura-builder.md` | 94 |
| 22 | `nexus-studio` | `service` + `web` | `tworczy/obrazy.py`, `tools/images.py`, `imaging.py`, `ikony.py` | `architektura-studio.md` | 84 |
| 23 | `nexus-video` | `service` + `web` + `package` (`nexus-media-core`) | `modules/studio` (montaż), render kampanii | `architektura-video.md` | 68 |
| 24 | `nexus-audio` | `service` + `web` | `tools/speech.py`, `transkrypcja_proces.py`, Piper, Whisper | `architektura-audio.md` | 59 |
| 25 | `nexus-agents` | `service` + `web` | `api/modules/agenci.py`, `models/agenci.py`, `modules/agenci` | `architektura-agents.md` | 57 |

---

## 3. Nexus Home jako fundament

### 3.1 Rola

Nexus Home (`architektura-home.md`) jest aplikacją konta całego ekosystemu:

| Odpowiedzialność | Realizacja |
|---|---|
| Wejście do ekosystemu | ekran `/zaloguj*` (`nexus-home/kod/panel-konta/apps/home-login`) podawany na hoście wystawcy `danaco-nexus.pl`, wywołuje API interakcji `/api/identity/v1/*`; rejestracja `prompt=create` → `/zaloguj/rejestracja?interakcja=<id>`; z witryny `GET {home}/api/home/v1/auth/login?screen=register&plan=&tier=&app=&source=&return_to=` |
| Konto | profil (firma, awatar; nazwa w `nexus-identity`), bezpieczeństwo (hasło, TOTP, passkeys, konta zewnętrzne — proxy do `nexus-identity`), urządzenia i sesje, eksport, usunięcie konta |
| Ustawienia wspólne | `shared_preferences` (język, motyw `system`/`light`/`dark`, strefa czasowa, aplikacja startowa, format daty, początek tygodnia, powiadomienia); zdarzenie `home.preferences.changed`; jedyne źródło `locale` i `zoneinfo` w tokenach |
| Ustawienia aplikacji | `app_settings` per (`sub`, `app_id`) ze schematami `contracts/ustawienia-aplikacji/<id>.json` rejestrowanymi przez potok (`PUT /api/home/v1/internal/apps/{app_id}/settings-schema`); także ustawienia usług Premium (np. `app_settings[ai].voice`) |
| Panel startowy | kafle z `registry/apps.json`; stan kafla `available` / `locked` (Premium bez uprawnienia) / `maintenance` / `hidden`; karta `home.dashboard.agent` (punkt `dashboard_card`) tylko w Premium |
| Plan i płatności | ekran „Plan i płatności” nad API `nexus-billing` (zakup i zmiana planu, portal Stripe, faktury, zakres pracy); Nexus Wallet jest tylko widokiem i kieruje operacje zapisu tutaj |
| Kontekst powłoki | `GET /api/home/v1/internal/accounts/{sub}/shell-context` dla BFF wszystkich aplikacji; każda aplikacja podaje go przeglądarce pod `GET /api/<id>/v1/shell/context` na własnym pochodzeniu |
| Powiadomienia | moduł `notifier` (temat „Powiadomienia w ekosystemie Nexus”) w bloku portów `home` (9202/9203), procesy `@1`, `@2` z dzierżawą; źródła: zdarzenia aplikacji + podgląd `GET /api/<id>/v1/internal/notification-previews/{id}` |
| Budowa główna | odbiorca: zamek ekosystemu `components.lock.json` w `materialy/potok/wydania/ecosystem/` (wymienia aplikacje), złożenie `registry/apps.json` i `registry/extensions.json`, E2E przekrojowe w `repozytorium/testy-e2e`; wykonuje potok wydań na serwerze (`architektura-platforma.md`, część „Potok repozytoriów i wydań, budowa główna”, rozdział „Budowa główna”) |

### 3.2 Moduły repozytorium (`nexus-home/kod/panel-konta`)

| Katalog | Zawartość |
|---|---|
| `apps/home-web` | aplikacja Nexus Home (React 19, Vite, PWA z `share_target`), osadzona w `<NexusShell>` z `@nexus/design-shell/react` |
| `apps/home-login` | ekrany `/zaloguj`, `/zaloguj/rejestracja`, `/mfa`, `/zgoda`, `/potwierdzenie`, `/odzyskiwanie`, `/nowe-haslo`, `/blad` bez powłoki |
| `apps/home-api` | BFF FastAPI (Python 3.12), 127.0.0.1:9200, `/metrics` na 9201; moduły `auth`, `shell`, `profile`, `preferences`, `settings`, `apps`, `dashboard`, `onboarding`, `premium_points`, `security`, `devices`, `plan`, `account` (eksport, usunięcie, odbiorca `identity.account.deleted`), `share`, `internal`, `events` |
| `packages/preferences-client` | `@nexus/preferences-client` dla wszystkich aplikacji web (cache, kolejka offline, motyw) |
| `packages/native-bridge` | `@nexus/native` — most powłok natywnych (zależnie od decyzji w temacie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, rozdział „Klienci natywni”) |
| `openapi/`, `contracts/` | `openapi/openapi.json`; `contracts/zdarzenia/` (schematy `home.*`), `contracts/ustawienia-aplikacji/`, `contracts/przekierowania/konto.json` (mapa adresów konta dla 301) |
| korzeń | `package.json`, `turbo.json`, `pnpm-workspace.yaml`; pozostałe części aplikacji `nexus-home` są w `nexus-home/kod/strona`, `konta`, `plany-i-platnosci` (rozdział „Repozytoria”) |

Model danych (`nexus_home`): `account_profile`, `shared_preferences`, `app_settings`, `app_settings_schema`, `app_tile_layout`, `app_maintenance`, `onboarding_state`, `onboarding_step`, `account_notice`, `export_part`, `share_item`, `idempotency_record`, `event_outbox`, `processed_events`. Nexus Home nie przechowuje pól tożsamości, haseł, sesji dostawcy, planu ani faktur.

### 3.3 Co odróżnia Nexus Home od pozostałych aplikacji

1. Jest jedynym składnikiem, który zna wszystkie inne: rejestr aplikacji.
2. Jest jedyną aplikacją, którą każde konto ma zawsze (także konto próbne i niepotwierdzone — z ograniczeniami z rozdziału „Stany konta”).
3. Jest punktem wejścia procedur RODO dla klienta (eksport, usunięcie), ale właścicielem procedur jest `nexus-identity` (rozdział „Cykl życia konta”).
4. W Free nie zawiera ani jednego wywołania warstwy 3; karta agenta i element `shell.bar.agent` nie tworzą węzła DOM bez `plan=premium`.

---

## 4. Reguła „Free bez AI”

Żaden składnik warstw 1, 2 i 4 nie wywołuje modelu, proxy modeli, Agenta Nexus ani usługi Premium. Aplikacja Free może wyłącznie **zadeklarować** punkt rozszerzenia (`extensions/premium.json`); wypełnia go usługa Premium (`extensions.json`), a uruchamia przeglądarka konta `premium` bezpośrednio wobec API warstwy 3. Warstwa 3 czyta dane aplikacji Free wyłącznie tokenem z wymiany (RFC 8693), który `nexus-identity` wydaje tylko kontu `premium` i tylko po decyzji zgody w Nexus Memory.

| Poziom | Mechanizm | Właściciel | Kryterium maszynowe |
|---|---|---|---|
| Tożsamość | zakresy `nexus.agent`, `nexus.ai`, `nexus.memory` … wydawane tylko przy `nexus_plan=premium` (reguła `allowed_scopes(snapshot)` z pakietu `nexus-entitlements`); wymiana tokenu odrzucana dla konta `free` | `nexus-identity`, `nexus-billing` | konto `free` prosi o `nexus.agent` → token bez zakresu; wymiana tokenu → `400 invalid_target`; `contract/entitlements/cases/claims.json` zielony |
| API | każde API warstwy 3 sprawdza oświadczenie i migawkę uprawnień; brak → `402 wymagany-premium` | 9 repozytoriów Premium | test kontraktowy wspólny (rozdział „API”) w każdym repozytorium Premium |
| Kod i zależności | profil kontroli jakości `free` (kontrola „Zależności Free bez AI”) w 16 repozytoriach warstw 1, 2, 4: zakaz klientów modeli (`anthropic`, `@anthropic-ai/*`, `openai`, `@google/genai`, `mistralai`, `cohere`, `ollama`, `litellm`, `langchain*`, `llama-index*`, `fastembed`, `qdrant-client`) i klientów API warstwy 3; jedna lista `nexus-platform/contracts/free-bez-ai.json` | `nexus-platform` | kontrola jakości czerwona przy dowolnym trafieniu; `ekosystem sprawdz` odrzuca składnik `layer ≠ premium` konsumujący pakiet z listy |
| Sieć i system | jednostki usług Free bez dostępu do gniazd i portów warstwy 3 (`IPAddressDeny=`), role baz warstwy 3 niedostępne dla ról Free | `nexus-platform` | kontrola `doctor` „konto usługi Free nie ma dostępu do gniazd i baz Premium” |
| Interfejs | `ExtensionSlot` / `nx-extension-slot` renderuje się tylko przy `plan=premium` i usłudze w `services`; bez tego nie pobiera manifestu ani skryptów Premium | `nexus-design` | E2E na przedsionku ekosystemu: konto `free` przechodzi 10 aplikacji, 0 żądań przeglądarki do hostów i tras warstwy 3 |

Skutek: funkcje „po cichu AI” (klasyfikacja poczty, OCR zdjęć, wyszukiwanie semantyczne, podsumowania) istnieją wyłącznie jako działania Premium w punktach rozszerzeń. Nexus Search w Free jest pełnotekstowy; Photos w Free ma tylko miniatury libvips; nowa karta Nexus One w Free nie ma asystenta.

---

## 5. Tożsamość: jeden dostawca OIDC

Szczegóły: `architektura-tozsamosc.md` (część „Architektura” i część „Rozwiązanie” — „Jednolite logowanie i tożsamość”).

### 5.1 Trzy systemy kont → jeden

| Dziś | Los w Nexus 2.0 |
|---|---|
| Dostawca OIDC Nexus AI (`backend/nexus/oidc`, produkcyjny dla Nexus One) | **podstawa** `nexus-identity` (kod przenoszony z historią) |
| `nexus-mail-accounts` (OIDC, MFA, passkeys; 0 kont w bazie) | zachowanie i testy jako specyfikacja MFA i passkeys; repozytorium wygaszone |
| `nexus-one/nexus-account` (serwer Sync z tokenami Nexusa przez JWKS) | część kont wygasza się; serwer Sync zostaje w `nexus-one` (`sync-server`) jako serwer zasobów weryfikujący JWKS `nexus-identity` |

### 5.2 Ustalenia

| Element | Ustalenie |
|---|---|
| Wystawca | `https://danaco-nexus.pl` bez zmiany (Nexus One ma go wbudowanego); trasy `/.well-known/*`, `/oauth/*`; zmiana wystawcy tylko jako krok migracji z podwójnym JWKS |
| Podpis | ES256, JWKS `/.well-known/jwks.json`, rotacja kluczy (`identity.signing_key.rotated`), OAuth 2.1 z PKCE |
| Sesja dostawcy | ciasteczko `__Host-nexus_id` (logowanie jednokrotne dla wszystkich aplikacji) |
| Klienci przeglądarkowi | każda aplikacja ma backend (BFF) i klienta poufnego `nexus-<id>-web` (`private_key_jwt`, kod + PKCE); powrót `<adres aplikacji>/api/<id>/v1/auth/callback`; ciasteczko `__Host-nexus_<id>_session` (`HttpOnly`, `Secure`, `SameSite=Lax`); tokeny nigdy w `localStorage`; klient publiczny SPA niedopuszczony |
| Klienci natywni | `nexus-<id>-<platforma>` (publiczni, PKCE, RFC 8252) |
| Klienci usług | `nexus-<id>-service` (`client_credentials`, `private_key_jwt`), wyjątki ról na innym koncie systemowym: `nexus-platform-pipeline-service`, `nexus-platform-migrations-service`; panel operatora: `nexus-platform-service` |
| Odbiorca | `aud` = `nexus-<id>` usługi docelowej, jeden na składnik (`nexus-api`, `nexus-one-sync` przyjmowane przejściowo ≥ 180 dni) |
| Metody logowania | hasło (Argon2id, skróty przenoszone bajtowo), TOTP, kody zapasowe, passkeys, Google, Microsoft, Apple, GitHub, SSO organizacji OIDC/SAML (organizacje Business) |
| Urządzenia | limit `home.devices` (Free 5) z katalogu uprawnień; klucze `nxd_` przeniesione 1:1 i ważne do zakończenia prac nad klientami natywnymi (temat „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) |
| SSO usług z magazynami | Nextcloud: przejściowo `forward_auth` `GET /api/identity/v1/sso/forward-auth` (127.0.0.1:9210), docelowo `user_oidc`; Stalwart: katalog OIDC (`claimUsername`); Chromium Sync: JWKS |
| Świeże uwierzytelnienie | hasło, MFA, passkeys, adres, usunięcie konta, eksport wymagają `auth_time` ≤ 600 s, inaczej `401 wymagane-logowanie` z `reason=reauthentication` |
| Model danych (`nexus_identity`) | `accounts` (`id` = `sub`, `kind` `regular`/`trial`/`operator`, `status` `pending`/`active`/`disabled`/`deleting`/`deleted`), `password_credentials`, `totp_factors`, `recovery_codes`, `passkeys`, `external_identities`, `organizations`, `organization_members`, `sso_connections`, `browser_sessions`, `clients`, `resources`, `consents`, `authorization_codes`, `devices`, `device_keys`, `token_families`, `refresh_tokens`, `security_events`, `entitlement_snapshots`, `deletion_consumers`, `deletions`, `deletion_receipts`, `idempotency_keys`, `event_outbox` |

### 5.3 Oświadczenia planu w tokenie

| Oświadczenie | Wartość | Uwaga |
|---|---|---|
| `nexus_plan` | `free` / `standard` / `premium` (poziom planu z załącznika „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”, także w okresie łaski) | dziś niesie kod planu handlowego; zmiana znaczenia dopiero po wydaniu Nexus One czytającego `nexus_tier` |
| `nexus_active` | `true` dla konta potwierdzonego, niepróbnego, z działającym planem; niezmiennik `nexus_plan=premium ⇒ nexus_active=true` | zmiana względem dziś: Nexus One dostępny każdemu potwierdzonemu kontu Free (decyzja właściciela „Nexus One w Free”) |
| `nexus_tier` | kod planu handlowego z `nexus-billing` (`free` dla Free) | mapowanie planów `osobisty`, `pro`, `zespol`, `bez_limitu` → temat „Cennik i lejek” (`solutions/14-r14.md`) |
| `nexus_org` | UUID organizacji Business albo `null` | — |
| `nexus_ent_v` | wersja migawki uprawnień | aplikacja odrzuca starszą pamięć podręczną |
| `nexus_mail_account` | adres skrzynki albo adres techniczny `u<sub bez myślników>@accounts.nexus.invalid`; w każdym tokenie z `aud` = `nexus-mail` | Stalwart mapuje konto po `claimUsername` = `nexus_mail_account` (`solutions/01-r01.md`, decyzja „Oświadczenie konta pocztowego: `nexus_mail_account`”) |
| `nexus_mailbox` | adres skrzynki `@nexus.mail.pl` albo brak oświadczenia; tylko w tokenie z `aud` = `nexus-mail` | do wyświetlania w aplikacjach |

Plan i usługi `nexus-identity` kopiuje z migawki zdarzenia `billing.entitlements.changed`; przy niedostępności `nexus-billing` używa migawki ≤ 24 h, potem `nexus_plan=free`.

---

## 6. Uprawnienia Free/Premium, płatności i kredyty

Szczegóły: `architektura-platnosci.md` (część „Płatności, kredyty i rozliczenia” oraz część „Model uprawnień Free/Premium”).

### 6.1 Jedno źródło prawdy o planie

`nexus-billing` jest jedynym miejscem kontaktu ze Stripe (REST, `KlientStripe` z Nexus AI) i jedynym źródłem planu. Prowadzi subskrypcje planów z załącznika „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” (miesięczne i roczne), faktury i VAT, kredyty, lejek zakupowy oraz moduł uprawnień (katalog cech `catalog/features.yaml`, poziomy `tiers.yaml`, silnik `engine.py`, migawka `subject_entitlements`).

| Interfejs | Kto woła |
|---|---|
| `GET /api/billing/v1/entitlements/{sub}` (jedyna trasa usługowa bez `internal`, tylko port wewnętrzny) | każdy składnik z backendem (`nexus-<id>-service`); pamięć 60 s z unieważnianiem po `billing.entitlements.changed`, do 15 min ponad termin tylko przy niedostępności `nexus-billing` (`architektura-platnosci.md`, część „Model uprawnień Free/Premium”, rozdział „Biblioteki klienckie”) |
| `billing.entitlements.changed` (`sub`, `plan`, `active`, `tier`, `org_id`, `version`, `state`, `paid_state`, `source`, `services`, `limits`, `previous`, `changed_features`, `reason`, `effective_at`) | wszyscy; `nexus-identity` zapisuje migawkę i wymusza odświeżenie tokenów |
| `/api/billing/v1/entitlements/me*`, `checkout-sessions`, `catalog` | BFF Nexus Home i Nexus Wallet (zakres `nexus.billing`) |
| `/api/billing/v1/internal/entitlements/{sub}/reservations` (+ `commit`, `DELETE`) | rezerwacje limitów ilościowych (Cloud, Mail, Photos, Chat, Builder, Agents, identity dla `home.devices`) |
| `PUT /api/billing/v1/internal/entitlements/{sub}/usage/{metric}`, `POST …/increments` | jeden licznik przestrzeni `storage.bytes` (składowe mierzone przez `nexus-cloud` i `nexus-mail`) |
| `/api/billing/v1/internal/credit-reservations` (+ `heartbeat`, `capture`, `release`), `credit-balances/{sub}`, `credit-rates` | wyłącznie klienci warstwy 3 |
| `POST /api/billing/v1/webhooks/stripe` | Stripe → proces `danaco-nexus-billing-webhooks` (9232) |
| `/api/billing/v1/internal/import/*` | `nexus-platform-migrations-service` tylko w oknie przełączenia migracji „tożsamość, płatności i profil Home” |

### 6.2 Limity planów

Wartości ofert i limitów — załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”; w Free: brak miejsca na pliki i zdjęcia (`storage.bytes` = 0), poczta `mail.bytes` 50 MB, bilety PDF `wallet.files_bytes` 10 MB, plik w czacie 10 MB, 1 skrzynka, usługi Premium niedostępne (`402 wymagany-premium`).

Przekroczenie limitu w REST → `429 limit-planu` (`limit_name`, `limit`, `used`, `requested`, `unit`, `plan`, `upgrade_url`), a interfejs pokazuje baner z propozycją wyższego planu (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); WebDAV Nextclouda zachowuje 507 protokołu.

### 6.3 Stany konta

| Stan | `nexus_plan` / `nexus_active` | Co działa |
|---|---|---|
| konto próbne / niepotwierdzone | `free` / `false` | Nexus Home; bez skrzynki i Nexus One |
| Free | `free` / `true` | Nexus Home + 10 aplikacji Free z limitami |
| Personal Standard | `standard` / `true` | Nexus Home + 10 aplikacji z miejscem 100 MB, bez AI |
| plan z AI (`active`, `grace`) | `premium` / `true` | Agent Nexus i 8 usług, zakres pracy z planu |
| po utracie Premium | `free` / `true` | dane Premium tylko do odczytu i eksportu przez 90 dni (powiadomienia w dniach 0, 60, 76, 89), potem usunięcie |
| `disabled` / `deleting` | — | `401 konto-nieaktywne` |

### 6.4 Kredyty (kontrakt dla warstwy 3)

Kredyt jest jednostką salda o stałej wartości pieniężnej; koszt wywołania modelu wynika z pól `usage` odpowiedzi API, cennika modelu i mnożnika marży (rozstrzygnięcie „Dostęp do modeli Claude”; `architektura-platnosci.md`, rozdział „Rozliczenie wywołań API Anthropic (jeden klucz, koszt z `usage`, brak salda ujemnego)”). Przebieg rezerwuje kredyty przed wywołaniem modelu (`credit-reservations`), przed każdym wywołaniem API sprawdza saldo i ogranicza `max_tokens`, odnawia rezerwację (`heartbeat`), obciąża po każdym wywołaniu narzędzia z kluczem idempotencji `<run_id>:<tool_call_id>` (naprawa audytu 06 — załącznik „Mapa błędów audytu 06 na składniki i kroki”) i zwalnia resztę. Brak salda → `402 brak-kredytow` z propozycją wyższego planu albo przedłużenia dostępu; liczba przebiegów naraz nie jest ograniczona planem (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) — pracę ogranicza zakres kredytów. Księga `credit_ledger` na koncie użytkownika (każde konto płaci za siebie); liczby kredytów nie trafiają do żadnej treści dla klienta. Nexus Wallet pokazuje saldo, faktury i metody płatności; zapisy płatności wykonuje ekran Nexus Home.

### 6.5 Organizacje Business

Organizacja (`organizations`, `organization_members` w `nexus-identity`) łączy konta planu Business z tej samej zweryfikowanej domeny poczty firmowej (`kind=business`, jedna organizacja na domenę; załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”). Dołączyć może wyłącznie konto z własnym planem Business i adresem w domenie organizacji; każde konto płaci własną subskrypcję — `nexus-billing` nie sprzedaje miejsc. Wspólne usługi: dysk organizacji w Nexus Cloud, czat firmowy i pokoje dyskusyjne w Nexus Chat, przestrzeń `team` w Nexus Workspace, agenci organizacji w Nexus Agents. Utrata planu Business (`billing.entitlements.changed` z `tier` ≠ `business`) wyłącza konto z organizacji (`identity.organization.membership_changed` z `role=null`); dane we wspólnych zasobach należą do organizacji. Metadane obiektów Stripe: `nexus_sub`, `nexus_source`, `nexus_plan_code`, `nexus_period`.

---

## 7. System projektowy, powłoka i rejestr aplikacji

Szczegóły: `architektura-design.md` (rozwiązanie „System projektowy i nawigacja między aplikacjami” w rozdziale „Rozwiązanie — system projektowy i nawigacja między aplikacjami”).

### 7.1 Jeden pakiet zamiast trzech

| Dziś | Wkład do `nexus-design` |
|---|---|
| `nexus-ai/marka`, `design-tokens` (JSON, `build.py`) | znak, paleta, ikony aplikacji |
| `nexus-one/nexus-design-system` (tokeny W3C, Lit, React) | format tokenów W3C DTCG, komponenty Lit dla WebUI przeglądarki |
| `nexus-mail/packages/design-system`, `packages/brand` | komponenty React, warianty znaku |
| kopia stylu w witrynie Astro | zastąpiona pakietami |

Pakiety: `@nexus/design-tokens`, `-tailwind`, `-fonts`, `-icons` (`icons/app/<id>.svg`), `-styles`, `-lit`, `@nexus/design-react` (z `/auth` dla ekranów logowania), `-brand`, `@nexus/design-shell` (`/core`, `/theme`, `/react`, `/element`, `/theme-boot.js`). Dostępność WCAG 2.2 AA jest testem kontroli jakości. Budowa główna dopuszcza jedną wersję główną `nexus-design` w całym ekosystemie (`package_constraints.same_major`).

### 7.2 Powłoka

Powłoka (`@nexus/design-shell`) daje każdej aplikacji pasek z przełącznikiem aplikacji, menu konta, centrum powiadomień, pole wyszukiwania (Nexus Search), baner `402` i panel wyników Agenta Nexus. Dane pobiera wyłącznie z BFF aplikacji gospodarza: `GET /api/<id>/v1/shell/context`, `PATCH /api/<id>/v1/shell/preferences`. BFF składa odpowiedź z `GET /api/home/v1/internal/accounts/{sub}/shell-context`. Element `shell.bar.agent` (nie jest punktem rozszerzenia aplikacji) i sloty `ExtensionSlot` (React) / `nx-extension-slot` (Lit) nie tworzą węzła DOM bez `plan=premium` i usługi w `services`.

### 7.3 Rejestr aplikacji

Każde repozytorium z interfejsem ma `app.manifest.json`; budowa główna składa je w `registry/apps.json` (schemat `nexus-platform/contracts/rejestr-aplikacji.schema.json`).

| Pole | Opis |
|---|---|
| `id`, `product_name`, `kind` (`home`/`free`/`premium`), `category` (obszar ze zlecenia), `summary` | tożsamość wpisu; nazwy wyłącznie ze zlecenia |
| `repository`, `url`, `icon` (`app-<id>`), `required_scope`, `plan`, `order`, `platforms` | `url` wypełniany przy budowie z `urls.production.json` / `urls.preview.json` (zmiana wariantu adresów nie zmienia manifestów) |
| `status` (`available`/`planned`) | ustawia budowa główna (`available`, gdy wersja jest w zamku) |

Stan per konto (`available`, `locked`, `maintenance`, `hidden`) liczy Nexus Home. Witryna czyta `apps.json` z kanału ekosystemu `test` przy budowie.

### 7.4 Adresy (decyzja właściciela nr 1, rozstrzygnięcie wiążące 18)

**Rozstrzygnięte 04.10.2026 (decyzja „Adresy aplikacji” w `plan-wykonawczy-nexus.md`): wariant poddomen** — każda aplikacja i usługa na własnej poddomenie `<id>.danaco-nexus.pl`; poczta ma osobną domenę adresów skrzynek `@nexus.mail.pl`. Kolumna „Ścieżki” zostaje wyłącznie jako zapis rozważanego wariantu.

| Element | Poddomeny (rekomendacja) | Ścieżki |
|---|---|---|
| witryna, wystawca OIDC, `/zaloguj` | `https://danaco-nexus.pl/` | jw. |
| Nexus Home | `https://home.danaco-nexus.pl/` | `https://danaco-nexus.pl/home/` |
| aplikacja Free / usługa Premium | `https://<id>.danaco-nexus.pl/` | `https://danaco-nexus.pl/<id>/` (także usługi Premium; `/premium/<id>` należy do witryny) |
| API składnika | `https://<id>.danaco-nexus.pl/api/<id>/v1/…` | `https://danaco-nexus.pl/api/<id>/v1/…` |
| przedsionek ekosystemu | `https://<id>.test.danaco-nexus.pl/` | `https://test.danaco-nexus.pl/<id>/` |
| przedsionek składnika | `https://<id>.przedsionek.danaco-nexus.pl/` | bez zmiany |
| domena poczty | `@nexus.mail.pl` (bez zmiany) | jw. |

Uzasadnienie rekomendacji: osobne pochodzenie (origin) na aplikację izoluje skutki XSS i service workerów; `mail.` i `cloud.danaco-nexus.pl` już działają. Koszt: rekord wieloznaczny A/AAAA, certyfikaty HTTP-01 na nazwę, CORS i ochrona CSRF nagłówkiem `X-Nexus-Request: 1` + `Origin` (SameSite nie chroni między poddomenami). Prefiks tras `/api/<id>/v1/` jest unikalny, więc oba warianty działają bez zmian w kodzie.

---

## 8. Wspólne usługi platformy i topologia

Szczegóły: `architektura-platforma.md` (część „Usługi serwera, środowiska, izolacja, panel operatora” i część „Potok repozytoriów i wydań, budowa główna”).

### 8.1 Serwery

| Serwer | Rola w Nexus 2.0 |
|---|---|
| `danaco-nexus` (125 GB RAM) | **wszystkie 26 składników** we wszystkich środowiskach; jedno wejście publiczne (Caddy 80/443 i Stalwart 25/465/587/993); jeden klaster PostgreSQL 18 na rodzaj środowiska; jeden Stalwart; jeden Nextcloud; runnery CI; rejestr artefaktów i pakietów |
| `danaco-kvm-gra2` | brak roli do decyzji właściciela (kandydat: runner, kopie w ramach zatwierdzonej automatyzacji, drugi węzeł magazynów) |
| `danaco-system`, `danaco-web`, `danaco-data` | do likwidacji; Nexus 2.0 niczego na nich nie umieszcza |

Sieć prywatna docelowo: vRack 10.10.0.0/24 i WireGuard do komputera właściciela. Do potwierdzenia jej stanu panel operatora jest dostępny wyłącznie tunelem SSH (`ssh -L 9220:127.0.0.1:9220 danaco-nexus`).

### 8.2 Konwencja środowisk (jedna dla 26 składników)

| Element | Produkcja publiczna | Przedsionek ekosystemu | Przedsionek składnika |
|---|---|---|---|
| Identyfikator | `produkcja` | `test` | `przedsionek` |
| Wersja z | zamek `rejestr/ekosystem/kanaly/produkcja` | zamek `rejestr/ekosystem/kanaly/test` | kanał `rejestr/skladniki/<id>/kanaly/przedsionek` |
| Jednostka | `danaco-nexus-<id>[-<rola>].service` | `…-test.service` | `…-przedsionek.service` (zatrzymywana po 24 h bez przestawienia) |
| Migracja schematu | `danaco-nexus-<id>-migracje.service` (jedyna z rolą DDL) | `…-migracje-test.service` | `…-migracje-przedsionek.service` |
| Konto (UID) | `nexus-<id>` (1100+n) | `nexus-<id>-test` (1200+n) | `nexus-<id>-przedsionek` (1300+n) |
| Baza / rola DML / rola DDL | `nexus_<id>` (5436) / `nexus_<id>_app` / `nexus_<id>_migrator` | `nexus_<id>_test` (5434) / `_test_app` / `_test_migrator` | `nexus_<id>_przedsionek` (5434) / `_przedsionek_app` / `_przedsionek_migrator` |
| Valkey | użytkownik `nexus_<id>`, klucze `<id>:*`, strumień `nexus:events:<id>` | `nexus_<id>_test`, `test:<id>:*` | `nexus_<id>_przedsionek`, `przedsionek:<id>:*` |
| Port HTTP (API, BFF, `/health/*`) | `9200 + 10·n` | `9207 + 10·n` | `9205 + 10·n` |
| Port wewnętrzny (`/metrics`, `/api/<id>/v1/internal/*`) | `9201 + 10·n` | `9208 + 10·n` | `9206 + 10·n` |
| Procesy dodatkowe | `9202 + 10·n`, `9203 + 10·n`, `9204 + 10·n` (załącznik „Porty, konta i bazy 26 składników”) | pula 9460–9499 | pula 9460–9499 |
| Katalog | `/danaco-nexus/danaco-projects/danaco-nexus-2.0/nexus-<id>/produkcja` (`biezaca` → wersja w rejestrze, `konfiguracja/`, `sekrety/`, `dane/`, `uzytkownicy/`, `logi/`) | `…/srodowiska/test/<id>/` | `…/srodowiska/przedsionek/<id>/` |

Zakres 8930–8999 i port 9180 są zajęte (dzisiejszy Nexus AI, Nexus One, diagnostyka serwera) i nie są przydzielane; `+4` jest trzecim portem procesów dodatkowych wyłącznie w `mail`, `workspace`, `builder`, `agents`, `+9` to rezerwa.

### 8.3 Porty produkcji (blok `9200 + 10·n`)

| `n` | `<id>` | API / wewn. | Procesy dodatkowe (według pliku składnika) |
|---|---|---|---|
| 0 | `home` | 9200 / 9201 | `notifier` 9202, 9203 |
| 1 | `identity` | 9210 / 9211 | — |
| 2 | `platform` | 9220 / 9221 | panel operatora na 9220 (tylko 127.0.0.1); `support` 9222, 9223 |
| 3 | `billing` | 9230 / 9231 | webhooki Stripe 9232 |
| 4–6 | `design`, `website`, `migracja` | zarezerwowane, bez procesu HTTP | — |
| 7 | `mail` | 9270 / 9271 | Stalwart HTTP 9272, `control-plane` API 9273, webmail wewn. 9274 |
| 8 | `one` | 9280 / 9281 | serwer Sync i aktualizacji 9282, 9283 (dziś 8960/8970 — zwalniane) |
| 9 | `cloud` | 9290 / 9291 | Nextcloud 9292 (dziś 8940/8945) |
| 10 | `photos` | 9300 / 9301 | — |
| 11 | `calendar` | 9310 / 9311 | 9312, 9313 |
| 12 | `contacts` | 9320 / 9321 | 9322, 9323 |
| 13 | `password` | 9330 / 9331 | `nexus-password-breach` 9332 |
| 14 | `wallet` | 9340 / 9341 | — |
| 15 | `chat` | 9350 / 9351 | instancja `@2` 9352, 9353 |
| 16 | `search` | 9360 / 9361 | `indexer` 9362 |
| 17 | `agent` | 9370 / 9371 | `worker` — / 9373 |
| 18–25 | `ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents` | 9380 … 9450 / +1 | `memory-worker` — / 9393; `workspace` `events` — / 9403, `terminal` 9402 / 9404; `builder` `worker` — / 9413, `hosting` 9412 / 9414; `agents` `scheduler` — / 9453, `triggers` — / 9454 (załącznik „Porty, konta i bazy 26 składników”) |

Usługi wspólne poza blokiem: PostgreSQL 5436 (produkcja), 5434 (przedsionki), 5435 (testy CI); Qdrant 6355/6356 i 6345/6346 (wyłącznie `memory`, z kluczem); LanguageTool `127.0.0.1:13010`; obserwowalność 13000–13008; Verdaccio 127.0.0.1:4873; indeks PEP 503 127.0.0.1:4874.

### 8.4 Usługi wspólne

| Usługa | Ustalenie | Właściciel |
|---|---|---|
| Rejestr składników | `nexus-platform/uslugi/skladniki.json` — jedyne źródło jednostek, kont, portów, baz, użytkowników Valkey, hostów i tras Caddy; test `testy/test_rejestr.py` (26 wpisów, unikalne porty, limity nazw) | `platforma` |
| Caddy | jeden plik `/etc/caddy/witryny/nexus-<id>.caddy` na składnik, renderowany z rejestru; `404` na `/health/*` i `^/api/[a-z]+/v1/internal/` z zewnątrz; nadaje `X-Request-Id` | `platforma` |
| PostgreSQL 18 | baza na składnik, bez superużytkownika, bez złączeń między bazami | `platforma` |
| Valkey | instancja produkcji i przedsionków z ACL; szyna zdarzeń `danaco-nexus-valkey-events` (Valkey Streams `nexus:events:<id>`, grupy `<id>.events`) | `platforma` (instancja), `solutions/04-r04.md` (transport) |
| Qdrant | tylko `nexus-memory`, z kluczem, osobny dla przedsionków | `platforma` |
| Sekrety | `aplikacja/srodowiska/<srod>/<id>/sekrety/` (0700 root, pliki 0600, `LoadCredential`); zapis wyłącznie `nexus-platform serwer/sekrety.py` | `platforma` |
| `nexus-doctor` | kontrole gotowości, portów bez właściciela (9200–9499), kolejek wychodzących, usunięć kont, izolacji Free/Premium, certyfikatów, nagłówków | `platforma` |
| Panel operatora | `danaco-nexus-platform`, 127.0.0.1:9220, logowanie przez `nexus-identity` z MFA (`amr` ∈ {`mfa`, `hwk`}), zakres `nexus.platform`, RBAC z `operator_roles` (wzorzec `nexus-mail-admin`), kolejki `/api/<id>/v1/internal/queues*` | `platforma` |
| Obserwowalność (temat „Obserwowalność ekosystemu Nexus”) | dzienniki JSON z `request_id` i `run_id`, Prometheus `/metrics` (`nexus_<id>_<miara>_<jednostka>`, etykieta `srodowisko`), ślady OpenTelemetry (`traceparent`), Grafana, SLO, alerty `danaco-powiadom@` | `platforma` (nakład liczony raz) |
| Rejestr pakietów | Verdaccio `danaco-nexus-npm` (zakres `@nexus`, bez łącza do npmjs dla `@nexus/*`), PEP 503 dla `nexus-*` | `platforma` (instalacja wymaga zgody właściciela) |
| Powiadomienia (temat „Powiadomienia w ekosystemie Nexus”) | `notifier` w `nexus-home`; kanały Web Push, FCM/APNs, e-mail, w aplikacji | `home` |
| Wsparcie (temat „Wsparcie i eksploatacja”) | moduły `support`, `status`, `help` w `nexus-platform` (proces `danaco-nexus-platform-support` 9222/9223): formularz `POST /api/platform/v1/support/kontakt` z witryny, zgłoszenia z Nexus Home przez BFF, strona stanu `status.danaco-nexus.pl`, runbooki na aplikację, centrum pomocy w witrynie | `solutions/15-r15.md` |
| Kopie zapasowe | wyłącznie automatyzacja zatwierdzona przez właściciela (dziś brak — decyzja „Kopie zapasowe”) | właściciel |

---

## 9. Model danych użytkownika

### 9.1 Klucz konta

`sub` = UUID konta Nexus Home, niezmienny przez całe życie konta (decyzja architektoniczna „`sub` stabilny = `portal_users.id`”). Dla kont istniejących `sub` = `portal_users.id` Nexus AI; konto administratora dostaje rekord z `sub` = `ADMIN_OWNER`. Usunięte konto zostaje nagrobkiem `status=deleted` bez danych osobowych, żeby `sub` nigdy nie wrócił. Każda tabela z danymi konta ma `sub` (lub `owner_id`) jako kolumnę obowiązkową; zasób innego konta → `404`.

### 9.2 Magazyny prawdy

| Dane | Właściciel | Magazyn | Dostęp innych składników | Protokół dla klientów |
|---|---|---|---|---|
| konto, metody logowania, sesje, urządzenia, organizacje, procedury usunięcia i eksportu | `nexus-identity` | PostgreSQL `nexus_identity` | OIDC, `/api/identity/v1/internal/*` | OIDC |
| profil (firma, awatar), preferencje wspólne, ustawienia aplikacji, układ panelu, komunikaty | `nexus-home` | `nexus_home` | `…/internal/accounts/{sub}/preferences`, `shell-context`, `home.preferences.changed` | — |
| plan, subskrypcje, faktury, kredyty, uprawnienia, licznik przestrzeni | `nexus-billing` | `nexus_billing` + Stripe | `entitlements/{sub}`, zdarzenia `billing.*` | — |
| poczta | `nexus-mail` | Stalwart 0.16.24 (RocksDB `/danaco-nexus/danaco-mail/server/dane`, adopcja w miejscu) | `control-plane` jedyny zarządca kont | JMAP, IMAP, SMTP Submission |
| kalendarze, zadania, notatki (skrzynka `Notes`) | `nexus-calendar` (dane w Stalwarcie `nexus-mail`) | Stalwart | `@nexus/jmap-client` | JMAP, CalDAV, IMAP (notatki) |
| kontakty | `nexus-contacts` (dane w Stalwarcie) | Stalwart | podpowiedzi adresów `nexus.contacts.internal` | JMAP, CardDAV |
| pliki | `nexus-cloud` | Nextcloud (`uid` = `sub`, kwota dynamiczna) | `/api/cloud/v1/internal/users/{sub}/files*`, `…/quota`, `user-shares` | WebDAV |
| zdjęcia (oryginały w `/Zdjęcia`), załączniki czatu (`/Nexus Chat/`), dokumenty Wallet (`/Wallet/`), kopie profilu One | odpowiednio `photos`, `chat`, `wallet`, `one` (metadane we własnej bazie) | Nextcloud | jw. | — |
| zakładki, historia, hasła i passkeys przeglądarki | `nexus-one` | serwer Chromium Sync (PostgreSQL `nexus_one`) | Nexus Password przez `/api/one/v1/sync/*` | Chromium Sync |
| rozmowy czatu | `nexus-chat` | `nexus_chat` | `search-documents` | WebSocket |
| przepustki Wallet | `nexus-wallet` | `nexus_wallet` | — | — |
| indeks wyszukiwania (pochodny, bez kopii treści) | `nexus-search` | `nexus_search` | zasilany zdarzeniami + `GET /api/<id>/v1/internal/search-documents/{id}` | — |
| rozmowy z agentem, przebiegi, zadania, prośby o zatwierdzenie | `nexus-agent` | `nexus_agent` (schemat `agent`) | API agenta | SSE |
| pamięć długa, migawki sesji Agent SDK, zgody, dziennik dostępu agenta | `nexus-memory` | `nexus_memory` + Qdrant | `GET /api/memory/v1/context`, decyzje zgód | — |
| przestrzenie, członkowie, projekty kodu | `nexus-workspace` | `nexus_workspace` + repozytoria git | `…/resources/{type}/{id}/access` | — |
| strony, instancje aplikacji klientów | `nexus-builder` | `nexus_builder` + hosting | — | HTTP (strony publiczne) |
| projekty graficzne, wideo, audio | `studio`, `video`, `audio` | bazy własne (`nexus_video`, `nexus_audio` z jedną definicją schematu `media`), pliki w Cloud `Nexus/<usługa>/` | — | — |
| agenci użytkownika, automatyzacje | `nexus-agents` | `nexus_agents` | profil wersji dla `nexus-agent` | — |

Reguła: składnik nie czyta cudzej bazy — tylko API i zdarzenia (decyzja architektoniczna „Baza na składnik, bez złączeń między bazami”). Pliki wynikowe usług Premium leżą w Nexus Cloud użytkownika i liczą się do jednego licznika przestrzeni (naprawa audytu 06 — załącznik „Mapa błędów audytu 06 na składniki i kroki”).

### 9.3 Jeden licznik przestrzeni

`storage.bytes` jest jeden na konto w `nexus-billing` (`usage_counters` z kluczem `sub`, `metric`, `component`). Składowe raportują właściciele magazynów: `cloud` (wszystko w Nextcloud, w tym Photos, Chat, Wallet, One, wyniki Premium) i `mail` (jeżeli decyzja „poczta w Free” nie wydzieli `mail.bytes`). Zapis ponad limit wymaga rezerwacji (`…/reservations`); progi 80 % i 100 % ogłasza `billing.usage.threshold_reached`; stan `nad_limitem` blokuje zapis, nie usuwa danych.

### 9.4 Cykl życia konta

**Usunięcie** (rozstrzygnięcie wiążące „Usunięcie konta”, właściciel procedury `nexus-identity`):

1. Nexus Home → `POST /api/identity/v1/me/deletion` (świeże uwierzytelnienie, słowo `USUWAM`).
2. `nexus-identity` → `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` w `nexus-agent` (i `nexus-agents`); `409 konflikt` (`conflict=runs_in_progress`) przerywa procedurę bez zmian w koncie.
3. Jedna transakcja: `accounts.status=deleting`, cofnięcie sesji, rodzin tokenów i kluczy urządzeń, wiersze `deletion_receipts` dla każdego odbiorcy z `deletion_consumers`, zdarzenia `identity.account.deleted` i `identity.session.revoked` w `event_outbox`.
4. Każdy odbiorca (Home, Billing, 10 aplikacji Free, 9 usług Premium) jako konsument zdarzenia usuwa dane i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` z `{"deletion_id","result":"deleted"}`. Potwierdzeniem nie jest brak odpowiedzi ani `404` magazynu.
5. Brak potwierdzenia w 24 h → ponowna publikacja z tym samym `deletion_id`, bez limitu prób; `doctor`: > 6 h ostrzeżenie, > 48 h błąd.
6. Po komplecie: usunięcie danych tożsamości, `identity.account.purged`. Faktury i księga kredytów zostają (obowiązek księgowy), klient Stripe zanonimizowany.

**Eksport** (rozstrzygnięcie „Eksport danych”): `POST /api/identity/v1/me/exports` → `identity.account.export_requested` (`required_parts`) → każdy składnik `PUT /api/identity/v1/internal/exports/{export_id}/parts/{skladnik}` (ZIP, `Repr-Digest`, termin 72 h) → `identity.account.export_ready`; archiwum dostępne 7 dni.

**Utrata Premium**: dzień 0 — przetwarzanie zatrzymane, dane tylko do odczytu, eksport i usuwanie dostępne, publikacje Builder wycofane po karencji, automatyzacje wstrzymane; dzień 90 — usunięcie danych Premium (Memory, Agent, usługi twórcze). Dane aplikacji Free zostają bez zmian.

---

## 10. Kontrakty wspólne

Źródło w kodzie: `nexus-platform/contracts/` (schematy zdarzeń, rejestru aplikacji, punktów rozszerzeń, `problemy.json`, `trasy.json`, `free-bez-ai.json`) i biblioteki `nexus-api-contracts` (Python) / `@nexus/api-contracts` (TS) — tylko `X-Request-Id`, problem+json, weryfikacja tokenów i zakresów, `client_credentials`, koperta zdarzeń, `Idempotency-Key`, nagłówki wycofania. Pełna treść kontraktów: załącznik „Kontrakty wspólne — treść pełna”; ten rozdział podaje skrót.

### 10.1 API

| Element | Ustalenie |
|---|---|
| Prefiks | publiczne `/api/<id>/v1/…`, wewnętrzne `/api/<id>/v1/internal/…` (tylko port wewnętrzny, poza Caddy); wyjątki: protokoły standardowe (`/.well-known/*`, `/oauth/*`, `/jmap/*`, WebDAV, Chromium Sync), `/health/*`, `/zaloguj*`, jedyna trasa usługowa bez `internal`: `GET /api/billing/v1/entitlements/{sub}` |
| Format | JSON `snake_case`, RFC 3339 UTC, UUID kanoniczne, kwoty `amount_minor` + `currency`, rozmiary `*_bytes` |
| Opis | OpenAPI 3.1 `openapi/openapi.json` generowany z kodu; `oasdiff breaking` w kontroli jakości |
| CSRF | trasy zmieniające stan z przeglądarki: `X-Nexus-Request: 1` + `Origin` z listy pochodzeń rejestru |
| Paginacja | kursor: `?limit=50&cursor=…`, odpowiedź `{"items":[…],"next_cursor":…}`, `limit` ≤ 200 |
| Idempotencja | `Idempotency-Key` (UUID) obowiązkowy w `POST` ze skutkiem zewnętrznym w `identity`, `billing` i uruchamiających przebieg; 24 h w bazie składnika; powtórka → `Idempotent-Replayed: true` |
| `X-Request-Id` | nadaje Caddy (UUID), przenoszony w wywołaniach wewnętrznych, kopercie zdarzeń, dziennikach i problem+json |
| Wersjonowanie | zmiana niezgodna → `/api/<id>/v2/` obok `v1`; wycofanie z `Deprecation`, `Sunset`, `Link`; okres 90 dni (API wewnętrzne i przeglądarkowe), 180 dni (klienci natywni, Nexus One); po terminie `410 wersja-wycofana` |
| Kontrola stanu | `GET /health/live`, `GET /health/ready?rodzaj=lekka\|ciezka` na porcie HTTP usługi, bez tokenu, `404` z zewnątrz; `GET /metrics` na porcie wewnętrznym |
| Test kontraktowy wspólny | w każdej kontroli jakości: problem+json z `request_id` dla 401/403/404/422, brak treści wyjątku w 500, `404` dla zasobu innego konta, w warstwie 3 `402` dla konta `free`; każdy `type` istnieje w `problemy.json` |

### 10.2 Błędy (RFC 9457, `application/problem+json`, `type` = `https://danaco-nexus.pl/problemy/<typ>`)

| Typ | Status | Typ | Status |
|---|---|---|---|
| `nieprawidlowe-zadanie` | 400 | `konflikt` (`state`, `idempotency_in_progress`, `runs_in_progress`) | 409 |
| `wymagane-logowanie` (`reason`: `session_missing`, `token_invalid`, `reauthentication`, `mfa`) | 401 | `wersja-wycofana` | 410 |
| `konto-nieaktywne` | 401 | `warunek-niespelniony` | 412 |
| `wymagany-premium` (`service`, `reason`, `upgrade_url`) | 402 | `za-duze` / `typ-nieobslugiwany` | 413 / 415 |
| `brak-kredytow` | 402 | `walidacja` (`errors[]` z JSON Pointer), `klucz-idempotencji-uzyty` | 422 |
| `brak-uprawnien` (`scope`, `client_not_allowed`, `operator_role`, `csrf`) | 403 | `limit-planu` | 429 |
| `wymagana-zgoda` (`consent`, `consent_url`, `state`) | 403 | `zbyt-wiele-zadan` (`Retry-After`) | 429 |
| `nie-znaleziono` (także zasób innego konta) | 404 | `blad-wewnetrzny` / `usluga-niedostepna` | 500 / 503 |

Pola wspólne: `type`, `title` i `detail` po polsku bez danych technicznych, `status`, `instance`, `request_id`. Nowy typ tylko przez PR do `problemy.json`; otwarte typy `zlosliwe-oprogramowanie` (422), `zasob-usuniety` (410) — decyzja O-08.

### 10.3 Tokeny i zakresy

| Rodzaj | Ustalenie |
|---|---|
| Token użytkownika | `aud` = `nexus-<id>`; zakresy wąskie `nexus.<id>.<czynność>` (rozstrzygnięcie „Tokeny”, np. `nexus.mail.read`, `nexus.mail.write`, `nexus.contacts.read`, `nexus.one.sync`, `nexus.one.policy`); zakresy fundamentu `nexus.home`, `nexus.identity`, `nexus.billing`, `nexus.platform` (tylko operatorzy z MFA); zakresy Premium `nexus.agent`, `nexus.ai`, `nexus.memory`, `nexus.workspace`, `nexus.builder`, `nexus.studio`, `nexus.video`, `nexus.audio`, `nexus.agents` tylko przy `nexus_plan=premium` |
| Token usługi | `client_credentials`, `private_key_jwt`, ważność 5 min, `aud` = usługa docelowa, jeden zakres wewnętrzny na usługę docelową `nexus.<id>.internal`; najmniejsze uprawnienie przez listę `x-nexus-clients` trasy w OpenAPI (klient spoza listy → `403 brak-uprawnien`, `client_not_allowed`) |
| Działanie w imieniu konta | wyłącznie warstwa 3: wymiana tokenu RFC 8693 (`subject_token` z `nexus.agent`, `actor_token` usługi Premium, `audience` = `nexus-<id aplikacji>`, zakres wąski); `nexus-identity` wywołuje przed wydaniem `POST /api/memory/v1/internal/grants/authorize`; token zawiera `act.sub` (np. `nexus-agent-service`), `run_id`, `grant_id`; aplikacja Free przyjmuje go jak każdy inny i prowadzi dziennik dostępu z `act.sub` |
| Okres przejściowy | `nexus.sync` ≡ `nexus.one.sync`, `nexus.browser_policy` ≡ `nexus.one.policy`, `nexus.assistant` ≡ `nexus.agent`; `aud` `nexus-one-sync` i `nexus-api` przyjmowane ≥ 180 dni |

Trasy wewnętrzne fundamentu i dopuszczeni klienci — załącznik „Uwierzytelnianie między usługami” (identity: `accounts/{sub}`, `accounts/lookup`, `accounts/{sub}/mailbox`, `deletions/{sub}/receipts/{skladnik}`, `exports/{id}/parts/{skladnik}`, `admin/*`, `/oauth/introspect`; agent i agents: `accounts/{sub}/stop-runs`; memory: `grants/authorize`, `grants/check`; home: `preferences`, `apps/{app_id}/settings`, `shell-context`, `settings-schema`, `maintenance`; billing: rozdział „Jedno źródło prawdy o planie”; platform: `releases`, `operator-roles/{sub}`; aplikacje: `search-documents`, `notification-previews/{id}`, `import/*`, `queues*`).

### 10.4 Zdarzenia

**Koperta** (rozstrzygnięcie „Koperta zdarzeń”):

```json
{
  "id": "0192f3a4-5b6c-7d8e-9f00-112233445566",
  "type": "billing.entitlements.changed",
  "data_version": 1,
  "source": "nexus-billing/webhooks",
  "subject": "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b",
  "time": "2026-10-03T21:15:04Z",
  "request_id": "a3c1e2d4-5f60-4718-8a9b-0c1d2e3f4a5b",
  "data": {}
}
```

| Element | Ustalenie |
|---|---|
| Nazwa | `<id>.<obiekt>.<czynność w czasie przeszłym>` (obiekt wieloczłonowy łączony podkreśleniem); tożsamość `identity.*`, płatności `billing.*`, platforma `platform.*`, Home `home.*` |
| Treść | `data` bez sekretów, tokenów, treści wiadomości i plików — tylko identyfikatory i metadane (`forbidden-fields.json`); treść odbiorca pobiera przez API wydawcy |
| Publikacja | tabela `event_outbox` (`id`, `stream`, `envelope`, `attempts`, `last_error`, `created_at`, `published_at`) w transakcji zmiany; przekaźnik `XADD nexus:events:<id>`; retencja 7 dni |
| Odbiór | grupa `<id>.events` (osobne grupy dla procesów skalowanych osobno: `search.indexer`, `home.notifier`, `billing.funnel`, `cloud.provisioning`, `cloud.storage`, `photos.ingest`, `password.sync-watch`); idempotencja `processed_events (group_name, event_id)` w transakcji skutku |
| Kolejność | gwarantowana w obrębie jednego `subject` i `type` |
| Kontekst śladu | `traceparent` (W3C) jest polem wpisu strumienia obok `envelope`, nie polem koperty; identyfikator obiektu (np. `message_id`, `file_id`) leży w `data` |
| Wersje | `data_version`; niezgodna zmiana → nowa wersja, wydawca publikuje obie przez okres wycofania; rejestr typów `nexus-platform/contracts/zdarzenia/<type>.v<n>.json` |

Katalog zdarzeń fundamentu (`identity.*` 18 typów, `billing.*` 13, `platform.*` 12, `home.*` 4) z polami i odbiorcami: załącznik „Katalog zdarzeń fundamentu”; zdarzenia aplikacji Free: `architektura-<id>.md` (załącznik „Kontrakt wspólny”) i rejestr typów w `solutions/04-r04.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”; zdarzenia usług Premium (`agent.run.*`, `agent.task.*`, `agent.interaction.requested`, `memory.grant.revoked`, `memory.tenant.*` i pozostałe): rozdział „Interfejsy” pliku `architektura-<id>.md` usługi. Typ użyty w dowolnym pliku istnieje w pliku wydawcy (rozdział „Kontrola zgodności dokumentacji i kodu”).

### 10.5 Punkty rozszerzeń Premium

| Strona | Plik | Zawartość |
|---|---|---|
| aplikacja Free i Nexus Home | `extensions/premium.json` (rozstrzygnięcie „Punkty Premium w aplikacjach Free”) | działanie `id` = `<id aplikacji>.<miejsce>.<działanie>`, `place` (`placement` ∈ `toolbar`, `context_menu`, `side_panel`, `empty_state`, `search_results`, `dashboard_card`), `data` (wyłącznie identyfikatory: `uuid`, `jmap-id`, `nextcloud-file-id`, `chromium-entity-id`, `iso-date`, `enum`, `integer`), `required_scopes` (zawsze `nexus.agent` + zakres aplikacji), `free_behavior` (`hidden`/`teaser`), `funnel`, `premium_provider`, `status` (`planned`/`active`) |
| usługa Premium | `extensions.json` | `extension_id`, `action` (`POST /api/<usługa>/v1/…`), `requires` (`plan`, `service`, `scopes`, `consent`) |
| budowa główna | `registry/extensions.json` | scalenie z przypiętych wersji; kontrola jakości odrzuca działanie bez deklaracji, z `premium_provider` ≠ `service` albo `active` bez rejestracji |

Lejek: aplikacja publikuje `<id>.premium_extension.viewed` / `.activated` przez własne `POST /api/<id>/v1/premium-extension-events`; przejście do oferty `{home}/premium?from=<extension_id>`. Wywołanie (przeglądarka → `POST /api/agent/v1/actions` z `extension_id`, `context` i `Idempotency-Key`) zwraca `202` z `run_id`, `status_url`, `events_url` (SSE) i `presentation`; wynik pokazuje panel Agenta w powłoce, aplikacja Free go nie odbiera.

Miejsca zadeklarowane przez aplikacje (lista wiążąca w plikach aplikacji Free; minimum z załącznika „Punkty rozszerzeń Premium”): `home.dashboard.agent`, `mail.message.actions`, `mail.compose.assist`, `mail.thread.summarize`, `cloud.file.actions`, `photos.photo.actions`, `calendar.event.actions`, `one.newtab.ask`, `one.sidepanel.agent`, `search.results.actions`, `password.audit.explain`.

### 10.6 Wersje narzędzi i pakiety

| Element | Wartość |
|---|---|
| Python | `.python-version` = `3.12`, `requires-python = "==3.12.*"`, interpreter 3.12.14 (`nexus-platform/wersje-narzedzi.toml`) |
| Node / pnpm / uv | 26.8.2 / 12.4.2 / 0.12.13 |
| PostgreSQL / Stalwart | 18 / 0.16.24 |
| Pakiety wspólne | npm `@nexus/*` (Verdaccio 127.0.0.1:4873), Python `nexus-*` (PEP 503 127.0.0.1:4874); wyłącznie z `main` po zielonej kontroli jakości (załącznik „Rejestr pakietów”) |
| Pakiety kontraktowe | `@nexus/api-contracts` / `nexus-api-contracts`, `@nexus/identity-client` / `nexus-identity-client`, `@nexus/entitlements` / `nexus-entitlements`, `@nexus/billing-client` / `nexus-billing-client`, `@nexus/app-contract` / `nexus-app-contract` (kontrakt aplikacji Free: `delete_user_data`, `export_user_data`), `@nexus/events` / `events-python` (szyna zdarzeń z tematu „Wspólne dane i synchronizacja”), `@nexus/design-*`, `@nexus/preferences-client`, `@nexus/jmap-client`, `@nexus/sse-client`, `@nexus/agent-conversation`, `@nexus/agent-embed`, `nexus-media-core` |

---

## 11. Integracje między aplikacjami („naczynia połączone”)

Korzyść z pakietu bierze się z tego, że aplikacje dzielą konto, magazyny i zdarzenia. Każdy przepływ ma jednego właściciela danych; drugi składnik używa API, protokołu albo zdarzenia.

### 11.1 Przepływy w warstwie Free (bez AI)

| Przepływ | Od → do | Mechanizm |
|---|---|---|
| Kalendarz, zadania i notatki w tej samej usłudze co poczta | Calendar → Mail (Stalwart) | JMAP `CalendarApi`, `Task`, skrzynka `Notes`; zaproszenia iMIP przez wysyłkę poczty |
| Podpowiedzi adresów | Mail, Chat → Contacts | `nexus.contacts.read` (użytkownik) albo `nexus.contacts.internal` (usługa) |
| Zdjęcia w chmurze | Photos → Cloud | oryginały w `/Zdjęcia`, `photos.ingest` na zdarzeniach Cloud, miniatury libvips |
| Załączniki czatu i poczty | Chat, Mail → Cloud | zapis w Cloud nadawcy (`/Nexus Chat/`, `/Nexus Mail/`), licznik przestrzeni |
| Notatki w przeglądarce | One (panel boczny) → Calendar | API `nexus-calendar` (zastępuje notatki łatki 0011) |
| Hasła i passkeys | Password → One (Sync) | REST `/api/one/v1/sync/*` (`aud` `nexus-one`), szyfrowanie Nigori po stronie klienta |
| Kopia profilu przeglądarki | One → Cloud | `/Kopie zapasowe/Nexus One` |
| Plan, faktury, saldo | Wallet → Billing | odczyt `GET /api/billing/v1/…`; zapisy przez Nexus Home |
| Wyszukiwanie przekrojowe | Search ← Mail, Cloud, Photos, Calendar, Contacts, Chat | zdarzenia + `GET /api/<id>/v1/internal/search-documents/{id}` (`nexus-search-service`); historia One wyłącznie lokalnie (decyzja „historia Nexus One w Search”), przepustki Wallet poza indeksem (decyzja „przepustki Wallet w Search”) |
| Powiadomienia | wszystkie → Home (`notifier`) | zdarzenie + `GET /api/<id>/v1/internal/notification-previews/{id}`; preferencje kanałów w Nexus Home |
| Preferencje | Home → wszystkie | `home.preferences.changed`, `@nexus/preferences-client` (język, motyw, strefa czasowa) |
| Konto i limity | Identity, Billing → wszystkie | `identity.account.created` (założenie skrzynki z kwotą poczty planu, konta Nextcloud z miejscem planu, kolekcji, konta Sync, pustego indeksu), `billing.entitlements.changed` |
| Udostępnianie z systemu | dowolna aplikacja → Home `share_target` → wybór aplikacji docelowej | `POST /share-target`, przechowanie do 1 h |

### 11.2 Przepływy Premium (Agent Nexus nad aplikacjami)

| Przepływ | Mechanizm |
|---|---|
| Wejście do agenta z aplikacji Free | punkt rozszerzenia → `POST /api/agent/v1/actions` z identyfikatorami; treść agent pobiera tokenem z wymiany |
| Dostęp agenta do danych | łączniki `mail_*`, `cloud_*`, `calendar_*`, `contacts_*`, `photos_*`, `chat_*`, `search_*` w `nexus-agent` (rozstrzygnięcie „Aplikacje Free bez AI” — repozytoria Free nie zawierają kodu AI); zgody w Nexus Memory (`on_demand`/`indexed`), cofnięcie działa ≤ 60 s; Password i Wallet poza katalogiem zgód |
| Jedna pamięć | `nexus-agent` trzyma bieżące sesje Agent SDK; po każdej turze migawka do `nexus-memory`; kontekst przebiegu `GET /api/memory/v1/context` (rozstrzygnięcie „Granica Agent / Memory”) |
| Wyszukiwanie semantyczne | `nexus-search` w Premium scala wynik z `/api/memory/v1/search` tokenem delegowanym |
| Działania nieodwracalne | wysyłka poczty i wiadomości, usunięcie wydarzenia, scalenie kontaktów, publikacja — tylko po zatwierdzeniu użytkownika (`agent.interactions`, `kind='approval'`) i z wpisem `audit_log` |
| Usługi twórcze | Studio, Video, Audio, Builder zapisują wyniki w Nexus Cloud (`Nexus/<usługa>/`); Video i Audio dzielą `nexus-media-core`; Audio dostarcza mowę dla AI i Video |
| Przestrzenie zespołu | Workspace wiąże organizację (identity), miejsca (billing), folder Cloud, przestrzeń pamięci Memory i zasoby usług przez trasy `…/resources/{type}/{id}/access` |
| Przeglądarka | panel boczny i karta „Zapytaj Nexus” w Nexus One (tylko Premium) na API agenta; zadania w przeglądarce (wymaganie Nexus One „automatyzacje na żądanie”) z potwierdzeniami przez `nexus-agents` |
| Wyniki w tle | `agent.run.completed`, `agent.run.failed`, `agent.interaction.requested` → `notifier` |

```mermaid
sequenceDiagram
  autonumber
  participant P as Przeglądarka (Nexus Mail w powłoce)
  participant S as Powłoka nexus-design
  participant A as nexus-agent
  participant M as nexus-memory
  participant I as nexus-identity
  participant F as nexus-mail (API)
  P->>S: kontekst powłoki (plan=premium, services ∋ agent)
  S->>P: slot mail.thread.summarize widoczny
  P->>A: POST /api/agent/v1/actions {extension_id, context.thread_id}
  A->>M: grants/check (zgoda mail.read)
  A-->>P: 202 run_id, events_url
  A->>I: /oauth/token token-exchange (audience nexus-mail, scope nexus.mail.read)
  I->>M: POST /api/memory/v1/internal/grants/authorize
  M-->>I: allow
  I-->>A: token z act.sub=nexus-agent-service
  A->>F: GET wątek (token delegowany)
  F-->>A: treść (dziennik dostępu z act.sub)
  A-->>P: SSE: wynik w panelu Agenta
```

---

## 12. Warstwa Premium z Agentem Nexus

Szczegóły: `architektura-agent-nexus.md`, `architektura-memory.md` (z tematu „Pamięć agenta między aplikacjami (Nexus Memory)”) i pliki 7 usług.

| Element | Ustalenie |
|---|---|
| Jeden silnik | Agent Nexus (`nexus-agent`) jest jedynym miejscem wywołania modelu: biblioteka Claude Agent SDK w procesie usługi, rozliczana kluczem API (sekret usługi), z limitami wydatków (globalnym, na aplikację, na użytkownika) i rozliczeniem zużycia na użytkownika i aplikację w `nexus-billing` (rozstrzygnięcie „Dostęp do modeli Claude”); przebiegi i zadania startują od razu, bez kolejki (decyzja właściciela 04.10.2026, `architektura-agent-nexus.md`, rozdział „Start bez kolejki i pojemność serwera (decyzja właściciela 04.10.2026)”); `ToolContext.complete` dla krótkich wywołań z narzędzi; proxy `nexus-mail-copilot` i `nexus-copilot` wygaszane |
| API | przebiegi (`conversation_id`, `source_app`, `mode`, `input`, `context_refs[]` w postaci `{app, type, id}`, `incognito`, `agent_definition_id`, `credit_limit_per_run`, `parent_run_id`), SSE z `Last-Event-ID`, prośby `…/interactions/{id}`, działania punktów rozszerzeń `…/actions` |
| Kolejka | `kind` ∈ {`agent_run`, `program`, `tool`, `vm_session`}; prace usług jako `program` z `job_type` (`builder.site.build`, `studio.*`, `media.*`, `audio.*`, `ai.*`); `JobSpec` 1–20 kroków; listy dozwolone programów `allowlist/<usługa>.yaml` |
| Tryby | `chat`, `research`, `code`, `site`, `documents`, `translate`, `studio_logo`, `studio_image`; głos jako pole `voice` |
| Rejestr narzędzi | 83 narzędzia (rdzeń i łączniki 26, `ai` 14, `builder` 18, `memory` 5, `agents` 6, `audio` 5, `video` 4, `studio` 4, `workspace` 1) jako pakiety usług z punktami wejścia `nexus_agent.tools`, `nexus_agent.modes`, `nexus_agent.routers` |
| Piaskownica | bwrap z proxy sieci i seccomp, konto `nexus-sandbox`, jednostki przejściowe `nexus-agent-run-<run_id>` i `nexus-agent-task-<task_id>` w `nexus-agent-runs.slice`; biblioteka `nexus_agent_sandbox` dla Workspace (git, terminal); wymagania dla piaskownicy (`solutions/13-r13.md`, rozdział „Wymagania dla piaskownicy”); programy serwera `/danaco-nexus/danaco-programs` tylko przez kolejkę |
| Pamięć i zgody | Nexus Memory: jedyny klient Qdrant, kolekcja na konto i przestrzeń Workspace, zgody i dziennik dostępu (12 miesięcy), migawki sesji Agent SDK `tar.zst`, incognito bez migawek |
| Licencje i oznaczanie | rejestr `modele.yaml` (`commercial_ok`), kontrola jakości odrzuca szablon z wagami niekomercyjnymi; oznaczanie IPTC `trainedAlgorithmicMedia` (AI Act art. 50), C2PA po decyzji |
| Usługi | Nexus AI (interfejs rozmowy, głos, OCR, tłumaczenie, tryb badawczy; właściciel kontraktu klientów natywnych), Workspace (przestrzenie `personal`/`project`/`team`, moduł Kod), Builder (strony, sklepy, CRM, PMS, hosting), Studio (grafika, `nexus-imaging`), Video (oś czasu, rendery, `nexus-media-core`), Audio (synteza, transkrypcja, muzyka, jedyne źródło zużycia głosu), Agents (agenci, automatyzacje, zadania w przeglądarce) |
| Kolejność | `agent-nexus` etapy 1–3 (API, start zadań, piaskownica, ok. 73 osobodni) są wejściem wszystkich usług; usługi startują równolegle na atrapie odpowiedzi Agent SDK `nexus_agent_fake_sdk` (krok „Atrapa Agent SDK jako koło nexus_agent_fake_sdk” planu agent-nexus) |

---

## 13. Klienci natywni

Rekomendacja z tematu „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” (`architektura-ai.md`, rozdział „Klienci natywni ekosystemu (`solutions/09-r09.md`)”): jeden kod interfejsu web (React + `nexus-design`, moduły aplikacji z manifestem) i jeden most natywny `@nexus/native` w trzech nośnikach — przeglądarka (PWA), Capacitor 8 (Android, iOS), Tauri 2 (Windows, macOS, Linux). Nexus One zostaje osobną aplikacją (Chromium 154) z panelem Nexus Home. Wygaszane: Electron (`nexus-ai/desktop`), Expo (`nexus-mail/apps/mobile`), osobny Tauri Nexus Mail. Wariant repozytoriów (osobne `nexus-mobile` i `nexus-desktop`, lista 25 → 27, albo `nexus-home/clients/*`) jest decyzją właściciela (rozdział „Sprawy do decyzji właściciela”, sprawa „Repozytoria klientów natywnych”). Płatność Premium wyłącznie w witrynie i Nexus Home, bez zakupów w aplikacjach sklepowych (rekomendacja). Aktualizacje desktopu z serwera aktualizacji (`nexus-one` jako kandydat na usługę wspólną). Klucze `nxd_` wygasają po wydaniu klientów natywnych.

---

## 14. Bezpieczeństwo i RODO

### 14.1 Granice zaufania i zasady

| Granica | Zasada | Sprawdzenie |
|---|---|---|
| Internet → ekosystem | jedno wejście (Caddy, Stalwart), usługi tylko na `127.0.0.1`, nagłówki CSP/HSTS z szablonu, `404` na trasy wewnętrzne i `/health/*` | test renderu Caddy; `doctor` „port bez właściciela” |
| Przeglądarka → aplikacja | BFF z ciasteczkiem `__Host-`, tokeny tylko po stronie serwera, CSRF `X-Nexus-Request` + `Origin`, osobne pochodzenia aplikacji (wariant poddomen); moduły usług Premium wołają `nexus-agent` przez proxy BFF swojego pochodzenia (`/api/<id>/v1/agent/*`), a punkty rozszerzeń w aplikacjach Free — BFF Agenta z CORS z poświadczeniami dla pochodzeń z `registry/apps.json` (załącznik „Punkty rozszerzeń Premium”) | test kontraktowy; E2E „żadne żądanie przeglądarki nie ma nagłówka `Authorization`” |
| Konto → konto | `404` dla cudzych zasobów, `sub`/`owner_id` obowiązkowy w warstwie danych | test izolacji E2E przekrojowych w `repozytorium/testy-e2e` |
| Usługa → usługa | `client_credentials` z `private_key_jwt`, `x-nexus-clients` na trasie, bez sekretów współdzielonych (zastępuje HMAC i `X-Nexus-Sekret`) | biblioteka `nexus-api-contracts`, test trasy bez listy klientów |
| Free → Premium | rozdział „Reguła „Free bez AI”” | E2E „konto Free → 0 żądań do warstwy 3” |
| Premium → dane Free | wymiana tokenu po zgodzie, dziennik dostępu z `act.sub`, treść jako dane (ochrona przed wstrzyknięciem poleceń), działania nieodwracalne tylko po zatwierdzeniu | korpus ≥ 50 prób wstrzyknięcia w CI |
| Agent → serwer | piaskownica bwrap, konto `nexus-sandbox`, limity cgroup, proxy sieci (SSRF), most MCP z limitem połączeń | wymagania dla piaskownicy (`solutions/13-r13.md`) |
| Środowiska | konto, baza, Valkey i Qdrant osobne dla `produkcja`, `test`, `przedsionek`; token przedsionka odrzucany przez produkcję; runnery bez dostępu do środowisk (`nftables` blokuje 9200–9499 i 13000–13999) | kontrole `doctor` „środowisko bez dostępu do produkcji” |
| Operator | panel tylko tunelem SSH/siecią prywatną, MFA, RBAC, `operator_audit`, `X-Nexus-Operator` w `security_events` | kontrola `panel tylko lokalnie` |

### 14.2 RODO

| Wymaganie | Realizacja |
|---|---|
| Usunięcie konta we wszystkich aplikacjach | jedna procedura `nexus-identity` z potwierdzeniami (rozdział „Cykl życia konta”) |
| Eksport | jedna procedura z częściami składników (rozdział „Cykl życia konta”) |
| Minimalizacja w zdarzeniach i dziennikach | lista pól zakazanych, dzienniki bez treści, `audit_log` 24 miesiące, dzienniki aplikacji 30 dni, serwera Caddy 14 dni |
| Free bez przekazań do dostawcy modelu | test architektoniczny i E2E (ruch do `api.anthropic.com` = 0 dla Free) |
| Premium | obowiązek informacyjny przy pierwszym użyciu agenta i pierwszej zgodzie; umowy powierzenia (Anthropic, Google, Stripe, dostawca serwera), IOD, DPIA Agent + Memory — warunek sprzedaży Premium |
| Rejestr czynności | nowy układ (m.in. sterowanie przeglądarką, treści AI z oznaczeniem) |
| Klony głosu | tylko po DPIA i zgodzie osoby nagranej (rekord zgody 3 lata) |
| Skany w CI | gitleaks, osv-scanner, Trivy, semgrep, CodeQL, ZAP na przedsionku ekosystemu; ASVS L2 |

### 14.3 Audyt 06 w nowej architekturze

62 błędy z `materialy/audyt/06-audyt-2026-10-03/PLAN-NAPRAWY.md` mają składnik docelowy: fundament — 31, aplikacje Free — 5, usługi Premium — 26 (załącznik „Mapa błędów audytu 06 na składniki i kroki”). Naprawa wchodzi do nowego repozytorium jako kryterium ukończenia kroku planu: test regresji z łatki przeniesiony do repozytorium docelowego i zielony w kontroli jakości; błędy serwera — kontrola `doctor` albo test konfiguracji `nexus-platform`. Krytyczne: diagnostyka pod adresem Sync (`platforma`) oraz `.git` i git poza piaskownicą w trybie Kod (`agent-nexus`, `workspace`). Pełna mapa z krokami: załącznik „Mapa błędów audytu 06 na składniki i kroki”.

---

## 15. Układ repozytoriów i budowy

### 15.1 Repozytoria

**Repozytoria (rozstrzygnięcia „Układ projektu i repozytoriów Nexus 2.0” oraz „Wydanie całej aplikacji”).** Jedynym repozytorium GitHub jest `DanacoGroup/danaco-nexus-2.0` (katalog `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/`); GitHub służy wyłącznie jako zdalne repozytorium, bez przepływów GitHub Actions i runnerów GitHuba. Dawne repozytoria `DanacoGroup/nexus-<id>` są zarchiwizowane. Każda z 16 aplikacji (`nexus-home`, `nexus-ai`, `nexus-mail`, `nexus-one`, `nexus-chat`, `nexus-cloud`, `nexus-calendar`, `nexus-contacts`, `nexus-photos`, `nexus-search`, `nexus-password`, `nexus-wallet`, `nexus-desktop`, `nexus-mobile`, `nexus-design`, `nexus-brand`) ma repozytorium wewnętrzne `nexus-<aplikacja>/kod` bez zdalnego; układ katalogów każdego repozytorium — załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”. Dawne osobne repozytoria składników są częściami albo modułami aplikacji: `nexus-home/kod/strona` (dawne `nexus-website`), `nexus-home/kod/konta` (`nexus-identity`), `nexus-home/kod/plany-i-platnosci` (`nexus-billing`), `nexus-home/kod/panel-konta` (`nexus-home-app`); `nexus-ai/kod/packages/<moduł>` (`agent`, `memory`, `agents`, `workspace`, `builder`, `studio`, `video`, `audio`). Kroki planu scala się do `main` repozytorium wewnętrznego lokalnie, po zielonej kontroli jakości na serwerze (`repozytorium/wydania/budowa/kontrola-kroku.sh`, `scal-krok.sh`), bez PR i bez GitHuba; stan `main` aplikacji przechodzi do `repozytorium/<element>/` przez git subtree (`repozytorium/wydania/budowa/wyslij-element.sh`). W `repozytorium/` są też `platforma/` (dawne `nexus-platform`: serwer, usługi, Caddy, jednostki, kontrole), `umowy/` (kontrakty i pakiety kontraktowe), `wydania/` (potok wydań i szablon repozytorium), `testy-e2e/` i `dokumentacja/`; zmiany w nich idą przez PR w `DanacoGroup/danaco-nexus-2.0`. Profil kontroli jakości `free` mają części z `layer ≠ premium`. Wydzielenie kodu z `danaco-nexus` z historią (`git filter-repo`).

### 15.2 Potok

```mermaid
flowchart LR
  PR["gałąź kroku<br/>nexus-&lt;aplikacja&gt;/kod"] -->|kontrola jakości na serwerze<br/>+ scalenie lokalne| MAIN["main"]
  MAIN -->|pełna kontrola jakości, artefakt, SBOM| ACC["przyjęcie do rejestru<br/>platform.release.accepted"]
  ACC --> PRZ["przedsionek składnika<br/>&lt;id&gt;.przedsionek.danaco-nexus.pl"]
  PRZ -->|gotowość + dym z logowaniem<br/>+ 30 min obserwacji| WEW["produkcja wewnętrzna<br/>kanał wewnetrzna<br/>platform.release.promoted"]
  WEW -->|wpis aplikacji w zamku ekosystemu| HOME["budowa główna"]
  HOME -->|kontrakty, apps.json, extensions.json, Caddy| TEST["przedsionek ekosystemu<br/>test.danaco-nexus.pl"]
  TEST -->|E2E przekrojowe + 30 min<br/>+ akceptacja treści witryny| PUB["produkcja publiczna<br/>danaco-nexus.pl<br/>platform.ecosystem.promoted"]
```

| Etap | Ustalenie |
|---|---|
| Kontrola jakości | `nexus-wydania kontrola` na serwerze `danaco-nexus` (`repozytorium/wydania/budowa/kontrola-kroku.sh`; 32 kontrole, dla każdej części aplikacji przed scaleniem gałęzi kroku; w trakcie pracy szybka pętla ≤ 5 s — `architektura-platforma.md`, rozdział „Trzy poziomy kontroli (decyzja właściciela 04.10.2026)”: wersje narzędzi, blokady, gitleaks, osv-scanner, lintery, typy, testy z kontrolą liczby testów, „Free bez AI”, OpenAPI `oasdiff`, schematy zdarzeń, problem+json, WCAG, SBOM); profile `python`, `node`, `web`, `free`, `e2e`, `go`, `rust`, `chromium` |
| Artefakt | wersja `<RRRRMMDD>-<GGMMSS>-<commit 8>`, manifest SHA-256, utwardzenie root, `rename(2)` (wzorzec `deploy/wydania`); manifest `nexus-release.toml` z `smoke.ready`, `smoke.login`, `smoke.public_probes`, `migrations_required`, `contracts.provides/requires`, `rollback_floor` |
| Przyjęcie | tylko commit z `main` repozytorium wewnętrznego aplikacji z zieloną kontrolą jakości wszystkich części na tym commicie (egzekucja po stronie serwera, bez PR) |
| Przełączenie | wyłącznie `nexus-platform uslugi przelacz <id> --srodowisko <srod> --wersja <w>` (konto `nexus-potok`); blokada środowiska na cały przebieg z cofnięciem |
| Zamek | `components.lock.json` w `materialy/potok/wydania/ecosystem/` (wpisy aplikacji): wersja, commit, sumy, migracje, kontrakty, `rollback_floor`, `start_order` (`platform` 5, `identity` 10, `billing` 20, `design` 30, aplikacje 50, `home` 80, `website` 85, przejściowy `danaco-nexus` 90), pakiety, `package_constraints.same_major`, sumy rejestrów; aktualizuje go potok po zielonych kontrolach |
| Budowa główna | `nexus-wydania ekosystem sprawdz` (zgodność kontraktów SemVer, pakiety, Free bez AI), złożenie rejestrów, render Caddy z rejestru składników przypiętej wersji `platform`, testy kontraktowe (`schemathesis`, oczekiwania konsumentów), E2E przekrojowe, wersja ekosystemu `<RRRRMMDD>-<GGMMSS>-<commit nexus-home>` |
| Promocja publiczna | po E2E na `test`, 30 min obserwacji i (dla zmian witryny) porównaniu treści 1:1 z akceptacją właściciela |
| Cofnięcie | całość: zamek poprzedni (`platform.ecosystem.rolled_back`); składnik: zamek z jedną zmianą (`platform.component.rolled_back`), nie poniżej `rollback_floor`; migracje schematu wyłącznie w modelu `expand`/`contract` |
| Monolit przejściowy | `danaco-nexus` w zamku z `transitional: true`, dopóki usługi nie są wydzielone; dzisiejszy układ `aplikacja/{produkcja,przedsionek,wersje}` obsługuje tylko monolit |

### 15.3 Układ katalogów serwera

| Ścieżka | Zawartość |
|---|---|
| `/danaco-nexus/danaco-projects/danaco-nexus-2.0` | katalog projektu Nexus 2.0 (rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”, nie jest repozytorium): elementy `nexus-<nazwa>/` z `kod/` (repozytorium wewnętrzne), `wersje/`, `przedsionek/`, `produkcja/`, `przywracanie/`; `repozytorium/` (GitHub `DanacoGroup/danaco-nexus-2.0`); `materialy/` (poza gitem). W `/danaco-nexus/danaco-services` są tylko programy wspólne serwera i dzienniki (`/danaco-nexus/danaco-services/logs/danaco-nexus-2.0/<element>/<etap>/`) |
| `/danaco-nexus/danaco-projects/danaco-nexus-2.0/build/workspace/` | stan wykonania planu przez orkiestrację agentów: `stan/`, `dziennik/`, `drzewa/` (`plan-wykonawczy-nexus.md`, rozdział „Tryb wykonania: orkiestracja agentów (decyzja „Obsada”, 04.10.2026)”) |
| `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/versions/<w>/files` | niezmienne artefakty |
| `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/channels/{przedsionek,wewnetrzna}` | kanały składnika z listą `*-poprzednie/1…5` |
| `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/ecosystem/{wersje,kanaly/test,kanaly/produkcja}` | wersje ekosystemu z `registry/` i zamki kanałów |
| `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/rejestry/npm/`, `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/rejestry/python/simple/` | rejestry pakietów |
| `/danaco-nexus/danaco-projects/danaco-nexus-2.0/nexus-<id>/<srod>` | środowiska uruchomieniowe |
| `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/locks/` | blokady środowisk potoku |

### 15.4 Wydanie wewnętrzne a budowa główna

Aplikacja kończy pracę na kanale `wewnetrzna`; nic z niej nie trafia na produkcję publiczną inaczej niż przez zamek ekosystemu. Dzięki temu każda zmiana ekosystemu jest jedną wersją zamka z listą wersji aplikacji, a cofnięcie całości jest przestawieniem jednego dowiązania.

### 15.5 Macierz zależności składników od fundamentu (skrót)

| Grupa składników | OIDC i zakres | Klient usługi | Uprawnienia | Billing | Design i powłoka | Platforma i potok | Zdarzenia fundamentu obowiązkowe | Migracja |
|---|---|---|---|---|---|---|---|---|
| `home` | ● klient poufny | ● | ● | ● (ekran planu) | ● (właściciel treści panelu) | ● | `identity.*`, `billing.*`, `platform.release.promoted` | ○ ustawienia |
| `tozsamosc`, `platnosci` | ● (właściciele) | ● | ● | ● | ○ ekrany logowania | ● | wzajemnie `billing.*` / `identity.*` | ● konta, Stripe |
| aplikacje Free | ● | ● | ● limity | ● zajętość (Mail, Cloud, Photos, Chat), Wallet — widok | ● | ● | `identity.account.*`, `identity.credentials.changed`, `identity.session.revoked`, `billing.entitlements.changed`, `home.preferences.changed` | ● Mail, One, Cloud; ○ Calendar, Contacts, Password |
| usługi Premium | ● zakres premium | ● + wymiana tokenu, kredyty | ● premium | ● kredyty | ● | ● (+ piaskownica dla agenta) | `identity.account.deleted`, `billing.entitlements.changed`, `billing.credits.*` | ● Agent, Memory; ○ Workspace, Builder, AI, Agents |

Pełna macierz 26 × 12: załącznik „Macierz zależności składników od fundamentu”.

### 15.6 Model wdrożeń (zgodność z Vercel)

Decyzja właściciela 04.10.2026: struktura katalogów, etapy wypuszczania i cofanie do poprzednich wydań według modelu Vercel.

| Vercel | Nexus | Gdzie opisane |
|---|---|---|
| monorepo Turborepo (`apps/`, `packages/`, `turbo.json`) | układ z załącznika „Układ repozytorium i struktura kodu (model Vercel / Turborepo)” w każdym repozytorium wewnętrznym `nexus-<aplikacja>/kod`; całość w `DanacoGroup/danaco-nexus-2.0` przez git subtree | rozdział „Repozytoria”, załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)” |
| Deployment — niezmienne wdrożenie z identyfikatorem | wersja artefaktu `<RRRRMMDD>-<GGMMSS>-<commit 8>` w `rejestr/skladniki/<id>/wersje/<w>/` (root, tylko odczyt) | `architektura-platforma.md`, rozdział „Artefakt i produkcja wewnętrzna” |
| Preview Deployment gałęzi i PR | **podgląd PR**: interfejs z PR pod `pr-<numer>.<id>.przedsionek.danaco-nexus.pl` (pliki statyczne z budowy PR, API przedsionka składnika), adres w komentarzu PR; usuwany po scaleniu albo zamknięciu PR; **przedsionek składnika** = podgląd `main` | `architektura-platforma.md`, rozdział „Podgląd PR, przechowywanie wersji i lista wdrożeń”, krok „Model wdrożeń Vercel” planu platformy |
| Production Deployment | kanał `wewnetrzna` aplikacji → zamek ekosystemu → przedsionek ekosystemu `test` → produkcja publiczna | rozdział „Potok” |
| Promote | `nexus-wydania promuj <id>`; promocja ekosystemu po E2E na `test` | rozdział „Potok” |
| Instant Rollback | `nexus-wydania wewnetrzna cofnij <id> --do <wersja>` i `nexus-wydania ekosystem cofnij --do <wersja ekosystemu>` — przestawienie dowiązania na wersję już zbudowaną, bez przebudowy; dowolna przechowywana wersja nie starsza niż `rollback_floor` | `architektura-platforma.md`, rozdział „Polecenia (`nexus-wydania`, pakiet `nexus_wydania` w `repozytorium/wydania/pipeline`)” |
| lista wdrożeń | `nexus-wydania wersje <id>` i panel operatora: wersja, kanał, commit, PR, data, stan, możliwość cofnięcia | `architektura-platforma.md`, rozdział „Polecenia (`nexus-wydania`, pakiet `nexus_wydania` w `repozytorium/wydania/pipeline`)” |
| ochrona podglądu hasłem | kontrola dostępu przedsionków i `test` (rozdział „Dostęp do podglądów (`test` i przedsionki)”) | rozdział „Dostęp do podglądów (`test` i przedsionki)” |

Przechowywanie wersji (cofnięcie możliwe do każdej przechowywanej): wersje, które były w kanale `wewnetrzna` albo w produkcji ekosystemu w ostatnich 90 dniach, oraz zawsze 20 ostatnich wersji kanału; wersje wyłącznie przedsionkowe i podglądy PR — 14 dni. Sprzątanie raz na dobę: `nexus-wydania sprzataj --wykonaj` z jednostki `danaco-nexus-rejestr-sprzataj.timer` (przez kosz, `architektura-platforma.md`, rozdział „Polecenia (`nexus-wydania`, pakiet `nexus_wydania` w `repozytorium/wydania/pipeline`)”). Dowiązania `*-poprzednie/1…5` zostają jako szybkie wskaźniki ostatnich wersji.

### 15.7 Dostęp do podglądów (`test` i przedsionki)

Decyzja właściciela 04.10.2026: bieżący podgląd na `*.test.danaco-nexus.pl` (i przedsionki `*.przedsionek.danaco-nexus.pl`) jest chroniony hasłem właściciela.

| Element | Ustalenie |
|---|---|
| DNS | rekordy wieloznaczne A/AAAA `*.test.danaco-nexus.pl` i `*.przedsionek.danaco-nexus.pl` zakłada potok przez API OVH (`deploy/dns/ustaw-dns.py` przeniesiony do `nexus-platform/dns/`, plik strefy `danaco-nexus.pl.json`); poświadczenia API w miejscu sekretów konta `admin` (0600), nigdy w repozytorium |
| Certyfikaty | na nazwę, HTTP-01 (polityka CAA strefy bez certyfikatów wieloznacznych, `deploy/dns/EGZEKWOWANIE-POCZTY.md`) |
| Kontrola dostępu | Caddy `forward_auth` do `127.0.0.1` usługi `nexus-platform` (`GET /api/platform/v1/internal/podglad/sprawdz`); bez ważnego ciasteczka — przekierowanie na formularz `https://test.danaco-nexus.pl/_dostep` (dla przedsionków `https://przedsionek.danaco-nexus.pl/_dostep`); poprawne hasło ustawia ciasteczko `nexus_podglad` (HMAC, `Secure`, `HttpOnly`, `SameSite=Lax`, `Domain=.test.danaco-nexus.pl` albo `.przedsionek.danaco-nexus.pl`, ważność 30 dni); limit 5 prób na 15 min z adresu |
| Hasło | podane przez właściciela 04.10.2026; zastępuje dotychczasowe hasło przedsionka; przechowywany wyłącznie skrót argon2id w istniejącym miejscu sekretu `/etc/danaco/caddy/przedsionek-haslo` (0600, root; `architektura-platforma.md`, rozdział „Sekrety: miejsca i rotacja”, tabela sekretów); ustawienie i zmiana: `nexus-platform podglad haslo` (odczyt z wejścia, nie z argumentu); hasło nie trafia do dokumentacji, repozytoriów ani dzienników |
| Dlaczego nie `basic_auth` | okno hasła przeglądarki pojawiałoby się osobno dla każdej z ok. 25 poddomen, a żądania między poddomenami (logowanie OIDC, API z BFF) nie przenoszą danych `basic_auth`; jedno ciasteczko na domenę podglądów działa dla wszystkich hostów |
| Wyjątki | testy dymne, E2E i sondy idą po pętli zwrotnej albo sieci prywatnej z tokenem potoku i nie przechodzą przez kontrolę dostępu; webhooki zewnętrzne przedsionków (Stripe w trybie testowym) — ścieżki z listy `podglad.wyjatki` w rejestrze składników |
| Indeksowanie | `X-Robots-Tag: noindex, nofollow` i `robots.txt` z `Disallow: /` na wszystkich hostach podglądów |

---

## 16. Co przechodzi z obecnych projektów, co wygasa

| Projekt dziś | Przechodzi do | Wygasa |
|---|---|---|
| Nexus AI (`danaco-nexus`, kod Nexusa AI 1.0) | rozpad na `nexus-identity` (oidc, auth, konta, urządzenia), `nexus-billing` (platnosci, lejek), `nexus-platform` (deploy, systemd, doctor, kontrole), `nexus-website` (portal treści), `nexus-design` (marka, tokeny), `nexus-home` (portal konta, ustawienia), `nexus-cloud`, `nexus-mail` (skrzynki, `deploy/poczta`), `nexus-calendar` (kalendarz), `nexus-agent` (agent, worker, kolejka, MCP, narzędzia), `nexus-ai` (czat, głos, OCR, tłumacz, research), `nexus-memory` (wiedza), `nexus-workspace` (grupy, kod), `nexus-builder` (strony), `nexus-studio`, `nexus-video`, `nexus-audio`, `nexus-agents` | repozytorium `danaco-nexus` archiwizowane po wydzieleniu ostatniego składnika; Electron desktop |
| Nexus Mail (6 repozytoriów `nexus-mail-*`) | `nexus-mail` (webmail, desktop i mobile do decyzji w temacie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, pakiety `jmap-client`, `domain`, `sync`, `bff`, plan Stalwarta, `control-plane`); `nexus-calendar` i `nexus-contacts` (F8); `nexus-design` (design-system, brand); `nexus-platform` (wzorce monitoringu z `nexus-mail-infra`, RBAC z `nexus-mail-admin`) | `nexus-mail-accounts` (→ `nexus-identity`), `nexus-mail-copilot` (→ `nexus-agent`), Compose/Helm/Terraform tylko jako środowisko deweloperskie, Expo |
| Nexus One linia 1 (`nexus-one-1`) | `nexus-one`: przeglądarka, serwer Sync, serwer aktualizacji; `nexus-design-system` → `nexus-design` | `nexus-account` jako serwer kont, `nexus-cloud` (S3; wzorce tus, ClamAV, wersje do oceny w Cloud), `nexus-copilot` (→ `nexus-agent`) |
| Nexus One linia 2 (`nexus-one-2`) | `dist/` (pakiety, budowa Windows) jako wkład do pakowania `nexus-one` | kopia robocza po przeniesieniu |
| Witryna (`danaco-nexus-pl`, Astro) | `nexus-website` (zmiana nazwy repozytorium — dotyczy zasobu 1.0 i wymaga osobnej decyzji właściciela; strona ekosystemu, `cennik.json` z artefaktu `billing`) | układ wydań witryny 1.0 → potok wspólny |
| Działająca aplikacja 1.0 | wzorzec układu wydań; dane klientów nie są przenoszone (Nexus 2.0 startuje bez migracji danych z Nexusa 1.0) | układ monolitu po wydzieleniu |

Start bez migracji (decyzja właściciela 07.10.2026): dane klientów Nexusa 1.0 nie są przenoszone; Nexus 2.0 zaczyna z pustymi danymi, a klienci zakładają konta w 2.0 w Nexus Home. Okien przełączenia, punktów bez powrotu ani punktów cofnięcia migracji nie ma (`solutions/10-r10.md`).

---

## 17. Decyzje architektoniczne (ADR)

| Nr | Decyzja | Najważniejsza konsekwencja |
|---|---|---|
| 1 | Jedna tożsamość: dostawca OIDC Nexus Home (`nexus-identity`) z kodu Nexus AI; usługi przez `client_credentials`, działanie w imieniu konta tylko przez wymianę tokenu | wygaszenie `nexus-mail-accounts` i serwera kont `nexus-account`; zmiana znaczenia `nexus_plan` po wydaniu Nexus One z `nexus_tier` |
| 2 | Jeden system projektowy i jedna powłoka (`nexus-design`) | jedna wersja główna `nexus-design` w budowie głównej |
| 3 | Jedna platforma wydań (`nexus-platform`) na wzorcu `deploy/wydania`, natywny systemd bez Dockera na produkcji, wydania z `main` po zielonej kontroli jakości na serwerze | naprawy potoku z audytu 06 raz dla 25 repozytoriów |
| 4 | Baza na składnik, bez złączeń między bazami; magazyny specjalistyczne przy właścicielu (Stalwart — `mail`, Nextcloud — `cloud`, Qdrant — `memory`, Sync — `one`) | dane wspólne przez API i zdarzenia |
| 5 | `sub` stabilny = `portal_users.id` | migracja bez przepisywania kluczy |
| 6 | Notatki w Nexus Calendar | jeden magazyn notatek (Stalwart `Notes`), panel One przez API Calendar |
| 7 | „Free bez AI” egzekwowane maszynowo na pięciu poziomach | AI w aplikacjach wyłącznie jako działania Premium |
| 8 | Szyna zdarzeń na Valkey Streams z kopertą z załącznika „Koperta zdarzeń i publikacja” i `event_outbox` (`solutions/04-r04.md`) | zmiana koperty po wydaniu pakietu 1.0.0 wymaga nowej wersji głównej i 90 dni podwójnej publikacji |
| 9 | Jeden Agent Nexus na Claude Agent SDK z kluczem API; łączniki aplikacji w `nexus-agent`; zgody i pamięć długa w `nexus-memory` | repozytoria Free bez kodu AI; Memory w ścieżce każdej wymiany tokenu |
| 10 | Jeden licznik miejsca w `nexus-billing`, składowe od właścicieli magazynów | limit miejsca planu (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) obejmuje pliki, zdjęcia, pocztę w planach płatnych, bilety i wyniki Premium; w Free poczta i bilety mają osobne małe limity |

---

## 18. Kontrola zgodności dokumentacji i kodu

Rozstrzygnięcia z rozdziału „Rozstrzygnięcia wiążące (2026-10-04)” i kontrakty z załącznika „Kontrakty wspólne — treść pełna” są sprawdzane maszynowo w dwóch miejscach: w tej dokumentacji (przed startem prac) i w każdym repozytorium (kontrola jakości, kontrola „nazwy wycofane” z pliku `nexus-platform/contracts/wycofane-nazwy.txt`). Tabela niżej jest jedynym miejscem dokumentacji, w którym wolno wymienić nazwy wycofane; jest wzorcem pliku `wycofane-nazwy.txt`.

| Dziedzina | Wersja obowiązująca | Nazwy wycofane (kontrola jakości odrzuca) |
|---|---|---|
| Trasy | `/api/<id>/v1/…`, `/api/<id>/v1/internal/…`, `GET /api/billing/v1/entitlements/{sub}`, `GET /api/memory/v1/context` | `/api/v1/<id>/…`, `/api/v1/…` bez identyfikatora składnika, `/internal/v1/…`, `/internal/<id>/v1/…`, `/api/v1/entitlements/*`, `/api/v1/credit-reservations`, `/api/v1/org-subscriptions`, `/api/notifications/v1/*` (powiadomienia: `/api/home/v1/notifications/*`), `POST /api/memory/v1/context` |
| Kontrola stanu i metryki | `/health/live`, `/health/ready`, `/metrics` na porcie `+1` | `/healthz`, `/readyz`, `/health` i `/ready` bez członu, `/internal/v1/live`, `/internal/v1/ready`, `/api/<id>/v1/health*`, metryki na porcie `+9`, pola manifestu `smoke.health`, `smoke.probes` |
| Błędy | 19 kodów z załącznika „Katalog typów błędów (RFC 9457)” | `premium-wymagane`, `zgoda-wymagana`, `grant_required`, `grant_revoked`, `limit-free-przekroczony`, `limit-planu-przekroczony`, `kredyty-wyczerpane`, `limit-rownoleglosci`, `uwierzytelnienie-wymagane`, `ponowne-uwierzytelnienie`, `wymagane-ponowne-logowanie`, `mfa-wymagane`, `brak-zakresu`, `zadanie-w-toku`, `przebiegi-trwaja`, `konto-zablokowane`, `storage_quota_exceeded`, `brak-miejsca` (507 w REST) |
| Zakresy usług | `nexus.<id>.internal` + lista `x-nexus-clients` | `nexus.internal.<usługa>.<uprawnienie>`, `nexus.memory.service`, `nexus.workspace.service`, `nexus.studio.ops`, `nexus.search.index`, `nexus.search.indexer`, `nexus.contacts.suggest`, `nexus.platform.migration`, `billing:entitlements:read`, `identity:read`, `agent:runs:stop`, `deletion:notify`, `identity:admin`, nagłówek `X-Nexus-Wewnetrzny`, sekrety współdzielone (`X-Nexus-Sekret`, HMAC) |
| Zakresy użytkownika | `nexus.<id>`, `nexus.<id>.<czynność>`, `nexus.platform` (operatorzy) | `nexus.<id>:read`, `nexus.<id>:write`, `nexus.operator`; po okresie przejściowym: `nexus.sync`, `nexus.browser_policy`, `nexus.assistant` |
| Koperta i publikacja zdarzeń | załącznik „Koperta zdarzeń i publikacja” | pola koperty `event_id`, `occurred_at`, `user_id`, `schema_version`; `traceparent` i `object_id` w kopercie; tabele `outbox_events`, `outbox` |
| Usunięcie i eksport konta | załącznik „Usunięcie konta i eksport danych” | `identity.account.deletion_requested`, `identity.account.deletion_completed`, `identity.user.deleted`, `home.account.*`, `home.export.*`, `<id>.account_data.deleted`, `<id>.account.purged`, `<id>.export.part_ready`, `<id>.export.part_failed`, trasy `account-deletions`, `purge`, `data-presence`, potwierdzenie odpowiedzią HTTP 200/202/204 |
| Zdarzenia fundamentu | załącznik „Katalog zdarzeń fundamentu” | `billing.entitlement.changed`, `billing.plan.changed`, `billing.premium.started`, `billing.premium.ended`, `billing.subscription.expired`, `billing.subscription.activated`, `billing.group.*`, `billing.seat.assigned`, `billing.seat.released`, `billing.trial.ending`, `platnosci.*`, `tozsamosc.*`, `identity.account.locked`, `home.profile.updated`, `home.settings.updated`, `agent.job.*` |
| Zdarzenia aplikacji | nazwy nadawców z rejestru `solutions/04-r04.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)” | `mail.message.read`, `mail.message.sent`, `cloud.folder.deleted` (usunięcie folderu = `cloud.file.deleted` z `node_type=folder`), `cloud.storage_usage.changed`, `cloud.storage_quota.state_changed`, `cloud.share.revoked`, `photos.share.revoked`, `photos.album.shared`, `calendar.task.due_soon`, `wallet.pass.*_reminder_due`, `wallet.billing_portal.opened`, `chat.message.sent`, `chat.conversation.member_*`, `chat.attachment.*`, `one.sync.cleared`, `one.sync_data.changed`, `one.release.published`, `password.breach.detected`, `search.reindex.*`, `<id>.premium_extension.clicked`, `<id>.premium_extension.dismissed`, `platform.migration.account_completed`, `agent-nexus.run.finished`; grupy `calendar.provisioning`, `contacts.provisioning`; proces `mail-events-bridge` |
| Punkty rozszerzeń i lejek | `extensions/premium.json`, `extensions.json`, `ExtensionSlot` / `nx-extension-slot`, `<id>.premium_extension.*`, `{home}/premium?from=<extension_id>` | `extension-points.json`, `PremiumExtensionSlot`, `<id>.premium_prompt.*`, parametr `?z=`, trasa `/prompt-events` |
| Pakiety | `@nexus/*` (Verdaccio 127.0.0.1:4873), `nexus-*` (PEP 503 127.0.0.1:4874) | `@danacogroup/*`, GitHub Packages, `pakiety.danaco-nexus.pl`, nazwy bez zakresu `nexus-shell`, `nexus-react`, `nexus-lit`, `nexus-styles` |
| Porty i środowiska | załącznik „Porty, konta i bazy 26 składników”, rozdział „Konwencja środowisk (jedna dla 26 składników)” | porty `10000 + 10·n`, `11000 + 10·n`, `12000 + 10·n`; przyrostki `-repo`, `-przedsionek-repo`, `_przedsionek_repo` (`-staging` i `_staging` są poprawne od rozstrzygnięć „Układ projektu i katalogów”, „Adres środowiska testerów”, „Zasoby systemowe Nexus 2.0” i „Nazwy w kodzie i układ wnętrza repozytoriów”); rola `_migracje` |
| Oświadczenia i metadane | `nexus_mail_account`, `nexus_mailbox`, metadane Stripe `nexus_sub` | `nexus_account`, metadane Stripe `nexus_org_id` |
| Plany i miejsca | kody z załącznika „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”: `free`, `standard`, `premium`, `professional`, `business`, `ultra`, `internal_unlimited` | `premium_group`, `premium_pro_legacy`, plan „Nexus Premium dla grupy”, tabele `org_subscriptions`, `org_seats`, trasy `/api/billing/v1/group/seats`, `/api/billing/v1/internal/org-subscriptions/*`, pole `seats` w zakupie, okres próbny (`trial_days`, `trial_credits`, `paid_state=trial`, stan `trialing`), `agent.concurrent_runs` |

Kontrola dokumentacji (wynik każdego polecenia pusty; wyjątek — tabela powyżej):

```bash
cd /danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja
P="$(ls architektura-*.md plan-wykonawczy-*.md | grep -vx architektura-nexus.md) struktura-ekosystemu.md rozwiazania"
rg -n -P '/api/v1/|/internal/v1|/internal/[a-z<>-]+/v1|/healthz|/readyz|/api/[a-z<>-]+/v1/health' $P
rg -n 'premium-wymagane|zgoda-wymagana|grant_required|grant_revoked|limit-planu-przekroczony|brak-zakresu|zadanie-w-toku|brak-miejsca|mfa-wymagane|ponowne-uwierzytelnienie' $P
rg -n -P 'nexus\.internal\.|nexus\.memory\.service|nexus\.studio\.ops|nexus\.operator\b|X-Nexus-Wewnetrzny' $P
rg -n -P 'deletion_requested|deletion_completed|home\.export\.|account-deletions|data-presence|export\.part_|(?<!identity)\.account\.purged|outbox_events|occurred_at|agent\.job\.' $P
rg -n -P '@danacogroup|PremiumExtensionSlot|extension-points\.json|_migracje\b|\b1[012][0-9]{3}\b' $P
rg -n -P 'robocze/|\bg[123]-a(0[1-9]|10)\b' $P
```

Kontrole uzupełniające: komplet 52 plików składników i 15 rozwiązań; wymagane części plików (`architektura-<id>.md`: cel, repozytorium i moduły, interfejsy, model danych, zależności, przejście kodu, punkty rozszerzeń, bezpieczeństwo i limity; `plan-wykonawczy-<id>.md`: kroki z kryteriami i zależnościami, nakład, ryzyka, wydanie przez przedsionek); port `+0` składnika w jego architekturze; każde zdarzenie użyte w dowolnym pliku istnieje w pliku wydawcy; każde odwołanie do kroku (jego tytuł) wskazuje istniejący krok w tabeli definicji planu; suma nakładu planu składnika równa wartości w `plan-wykonawczy-nexus.md`, rozdział „Nakład całości”.

## 19. Sprawy do decyzji właściciela

Sprawy przekrojowe. Sprawy składnikowe z wariantami są w rejestrach decyzji plików składników (`architektura-home.md`, rozdział „Sprawy do decyzji właściciela”; `architektura-tozsamosc.md`, rozdział „Sprawy do decyzji właściciela”; `architektura-platnosci.md`, rozdział „Do decyzji właściciela” w części „Płatności, kredyty i rozliczenia” i rozdział „Sprawy do decyzji właściciela” w części „Model uprawnień Free/Premium”; `architektura-design.md`, rozdział „Sprawy do decyzji właściciela”; `architektura-witryna.md`, rozdział „Sprawy do decyzji właściciela”; `architektura-platforma.md`, rozdziały „Sprawy do decyzji właściciela” w części „Usługi serwera, środowiska, izolacja, panel operatora” i w części „Potok repozytoriów i wydań, budowa główna”, migracja z Nexusa 1.0 – poza planem 2.0 5.2, plany aplikacji Free i usług Premium).

| Nr | Sprawa | Rekomendacja | Blokuje | Decyzja w `plan-wykonawczy-nexus.md` |
|---|---|---|---|---|
| 1 | Adresy aplikacji: poddomeny czy ścieżki | **rozstrzygnięte 04.10.2026:** poddomeny `<id>.danaco-nexus.pl`, wystawca bez zmiany, adresy skrzynek `@nexus.mail.pl` | przedsionek ekosystemu z hostami, mapa 301, `redirect_uris` | decyzja „Adresy aplikacji” |
| 2 | Nexus One w Free | wpuścić potwierdzone konta `free` (okresu próbnego planów nie ma — załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) | zmiana znaczenia `nexus_plan` (`solutions/02-r02.md`) | decyzja „Nexus One w Free” |
| 3 | DNS i certyfikaty poddomen i `*.przedsionek` | rekord wieloznaczny A/AAAA + HTTP-01 na nazwę | przedsionki składników | decyzja „DNS i certyfikaty” |
| 4 | Instalacja Verdaccio (`danaco-nexus-npm`) przez straż pakietów | zgoda | pakiety `@nexus/*` | decyzja „Instalacja Verdaccio i indeksu PEP 503 (straż pakietów)” |
| 5 | Pakiety systemowe: `libseccomp` dla Pythona, Prometheus, Alertmanager, Loki, Alloy, Tempo, Grafana, Qdrant ≥ 1.11 | zatwierdzić przed piaskownicą, obserwowalnością i Memory | kroki „Jednostki przejściowe przebiegów i zadań” (plan agent-nexus), „Obserwowalność” (plan platformy) i „Warstwa wektorowa” (plan memory) | decyzja „Pakiety systemowe: obserwowalność, `libseccomp`, Qdrant ≥ 1.11” |
| 6 | Sieć prywatna (vRack po awarii 03.10, WireGuard) | potwierdzić; do tego czasu panel tunelem SSH | etap 2 panelu operatora (krok „Dostęp do panelu operatora” planu platformy) | decyzja „Sieć prywatna vRack i WireGuard” |
| 7 | Konto GitHub `DanacoGroup`: organizacja z planem Team | tak | ochrona `main`, wspólne runnery | decyzja „Konto GitHub i repozytoria” |
| 8 | Kopie zapasowe (dziś brak) | automatyzacja zatwierdzona przez właściciela przed oknami migracji | ryzyko utraty poczty i plików; punkty cofnięcia migracji | decyzje „Kopie zapasowe”, „kopia danych produkcji na przedsionek ekosystemu (próba B)”, „migawka magazynu Stalwarta” i „Rozmowy szyfrowane Nexus Chat” |
| 9 | Obsada | 47 stanowisk w harmonogramie + 2 przekrojowe; rozważyć drugiego wykonawcę części E platformy i `ai` | terminy kamieni (`plan-wykonawczy-nexus.md`, rozdziały „Kolejność składników i harmonogram” i „Ścieżka krytyczna”) | decyzja „Obsada” |
| 10 | Rola `danaco-kvm-gra2`; zawartość VPS przed likwidacją | brak roli do decyzji; spis przez właściciela | skala runnerów (krok „Runnery własne `nexus-ci`, `nexus-wydania`, `nexus-build`” planu platformy) | decyzja „Rola `danaco-kvm-gra2`” |
| 11 | Cofanie kluczy urządzeń przy zmianie hasła | wszystkie poza bieżącym | krok „Naprawy audytu 06 — 7 błędów logowania i sesji” planu tożsamości | decyzja „Cofanie kluczy urządzeń przy zmianie hasła” |
| 12 | Repozytoria klientów natywnych (`nexus-mobile`, `nexus-desktop` czy `nexus-home/clients/*`) | osobne repozytoria (`nexus-mobile`, `nexus-desktop`) | kroki „Repozytorium nexus-mobile z potokiem rodzaju `client`”, „Repozytorium nexus-desktop z potokiem (Tauri 2)”, „Port agenta komputera w `nexus-desktop`” i „Budowa główna: wpisy `mobile` i `desktop` w zamku ekosystemu” | decyzja „Repozytoria klientów natywnych” |
| 13 | Limity Free | **rozstrzygnięte 04.10.2026:** bez miejsca na pliki i zdjęcia, poczta 50 MB, bilety 10 MB, plik w czacie 10 MB (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); pozostałe wartości z `solutions/02-r02.md` | `nexus-billing` `tiers.yaml` (krok „Katalog cech `entitlements/catalog/features.yaml` + schemat JSON” planu płatności) | decyzja „Limity Free” |
| 14 | Cennik i plany | **rozstrzygnięte 04.10.2026:** załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”; bez mapowania planów (brak płacących klientów) | `cennik.json`, Wallet, witryna | decyzje „Cennik i plany” oraz „Mapowanie planów obecnych klientów i retencje” |
| 15 | Dostawca wyszukiwania w sieci bez AI | płatne API niezależnego indeksu, limit dzienny i budżet z wyłącznikiem | krok „Wyszukiwanie w sieci” planu wyszukiwania | decyzja „Wyszukiwanie w sieci bez AI” |
| 16 | Umowy powierzenia, IOD, DPIA Agent + Memory; retencje | warunek produkcji publicznej Premium | sprzedaż Premium | decyzje „Umowy powierzenia (Anthropic, Google, Stripe, dostawca serwera), IOD, DPIA Agent + Memory” oraz „Mapowanie planów obecnych klientów i retencje” |
| 17 | Licencje modeli generatywnych; klony głosu; Google TTS/STT | tylko `commercial_ok=true`; klony po DPIA; Google wyłączony do umowy | kroki „`JobSpec` i wykonawca renderów na `kind=program`” (plan studio), „Szablony animacji” (plan video), „Muzyka”, „Klony głosu za zgodą” i „Silniki w procesie” (plan audio) | decyzje „Licencje modeli generatywnych, C2PA”, „Dostawca Google Cloud TTS/STT” i „Klony głosu” |
| 18 | Domena hostingu stron Builder; znaczenie „PMS” | osobna domena przed krokiem „Domena hostingu” planu builder; PMS hotelowy | kroki „Domena hostingu” i „Receptury PMS” planu builder | decyzje „Domena hostingu stron klientów Builder i klucz DNS-01 (OVH, ograniczony do `_acme-challenge`)” oraz „Znaczenie „PMS”” |
| 19 | Płatność Premium w aplikacjach sklepowych | **rozstrzygnięte 04.10.2026 (właściciel):** zakup w aplikacji (Google Play Billing, StoreKit 2) obok Stripe w witrynie | publikacja w sklepach (krok „Karty sklepów i deklaracje uprawnień w `nexus-mobile` i `nexus-desktop`”) | decyzja „Płatność Premium w aplikacjach sklepowych” |
| 20 | Okresy wycofania API | 90 / 180 dni | kontrakt 1.0 (krok „Potok pakietów kontraktu i szyny”) | decyzja „Okresy wycofania API” |
| 21 | Usunięcie tabel źródłowych po migracji (nieodwracalne) | po raportach zgodności i okresie obserwacji | wygaszenie monolitu (`migracja.22`) | decyzja „Usunięcie tabel źródłowych” |

---

## 20. Nakład i kamienie fundamentu — wejście do `plan-wykonawczy-nexus.md`

### 20.1 Nakład (sumy tabel kroków planów)

| Pozycja | Osobodni | Źródło |
|---|---|---|
| Fundament (7 składników + kontrakty w kodzie planu platformy: kroki „`nexus-platform/contracts/`” i „schemat rejestru aplikacji, szablon `app.manifest.json`, pliki `urls.production.json` / `urls.preview.json` dla obu wariantów adresów”) | 630,5: `home` 63,5, `tozsamosc` 94, `platnosci` 107,5 (z krokami „Sprzedaż w Google Play” i „Sprzedaż w App Store” — sklepy), `design` 108 (z krokiem „Wzorce ekranów 19 aplikacji”), `witryna` 55, `platforma` 161,5 (z krokiem „Kontrola „Działa i wygląda””), kontrakty 8, `migracja` 33 (+5 rezerwy) | plany składników; `plan-wykonawczy-nexus.md`, rozdział „Składniki” |
| Aplikacje Free (10) | 739 (733,5 bez kroków warunkowych „Indeks historii dla Nexus Search za zgodą” (plan one) i „Dokumenty dla Nexus Search” (plan wallet); 706 bez macOS i Androida Nexus One) | jw. |
| Usługi Premium (9) | 713 | jw. |
| Tematy przekrojowe | „Wspólne dane i synchronizacja” 55,5; „Pamięć agenta między aplikacjami (Nexus Memory)” 12; „Wyszukiwanie przekrojowe (Nexus Search)” 2,5; „Powiadomienia w ekosystemie Nexus” 36; „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” 93,5; „Obserwowalność ekosystemu Nexus” 67 netto; „Bezpieczeństwo i RODO ekosystemu Nexus” 99,5 netto; „Cennik i lejek” 24; „Wsparcie i eksploatacja” 60,5 — razem 450,5; całość 2533, w tym etap przełączenia 126,5 (+5 rezerwy) i naprawy obecnego systemu 8,5 poza planem — do wykonania 2398 | `plan-wykonawczy-nexus.md`, rozdział „Tematy przekrojowe (liczone raz, poza sumami składników)” |

Reguła odliczania (rozstrzygnięcie „Nakład liczony raz”): piaskownica liczona w `agent-nexus`, obserwowalność w `platforma`, moduły uprawnień i płatności w `platnosci`, bezpieczeństwo i RODO („Bezpieczeństwo i RODO ekosystemu Nexus”) tylko część wspólna; kroki tematów będące kryterium odbioru kroków składników nie są doliczane.

### 20.2 Kamienie fundamentu (harmonogram planu głównego, wariant zalecany)

| Kamień | Co odblokowuje | Dzień |
|---|---|---|
| 1. Fundament techniczny (szablon repozytorium od dnia 17, runner, rejestr składników, przedsionki, pakiety `@nexus/*` i `nexus-*`, kontrakty, szyna) | zakładanie repozytoriów aplikacji i usług | 55 |
| 2. Jedno OIDC | logowanie we wszystkich aplikacjach, klienci usług, wymiana tokenu | 80,5 |
| 3. Płatności i uprawnienia | limity Free, 402/429, kredyty (kontrakt kredytów dla usług Premium od dnia 48) | 89,5 |
| 4. Nexus Home z powłoką (`nexus-design` 1.0 w dniu 61,5) | osadzenie aplikacji, sloty rozszerzeń | 97,5 |
| 5. Ekosystem na przedsionku, kontrakt aplikacji Free 1.0 | budowa główna z wersjami aplikacji i usług, usuwanie konta z potwierdzeniami | 92 |
| 6. Testerzy z płatnościami live na `beta.danaco-nexus.pl` | konto, plan i zakup prawdziwą kartą | 97,5 |
| 7. Sprzedaż w sklepach; przełączenie domeny (osobna decyzja) | Google Play i App Store (kroki „Sprzedaż w Google Play” i „Sprzedaż w App Store” planu płatności oraz „Zakup w aplikacji: wtyczka `billing` w `nexus-mobile`”); przełączenie `danaco-nexus.pl` to osobna, przyszła decyzja właściciela, bez migracji danych | 161,5 / — |

Kolejność całości: fundament i pakiety kontraktu zdarzeń i aplikacji Free 1.0.0; aplikacje Free od dnia 17 (repozytoria z szablonu, kontrakt w kontroli jakości przed wydaniem); `agent-nexus` od dnia 17 (przebiegi i zadania, piaskownica), API v1 po oświadczeniach planu; `memory`, `ai` i `agents` po kroku „Oświadczenia planu” planu tożsamości, pozostałe usługi Premium od dnia 17 (szkielet i kroki bez tokenów kont); aktywacja działań Premium w deklaracjach aplikacji (`status: active`) po wydaniu aplikacji i dostawców. Ścieżki krytyczne — `plan-wykonawczy-nexus.md`, rozdział „Ścieżka krytyczna”.

---

## 21. Styki z `struktura-ekosystemu.md` i `plan-wykonawczy-nexus.md`

| Dokument | Co bierze z tego dokumentu | Co oddaje |
|---|---|---|
| `struktura-ekosystemu.md` | warstwy, rejestr aplikacji (pola, kategorie, `kind`, stany kafli), adresy obu wariantów (poddomeny, ścieżki), limity Free (rozdział „Limity planów”), stany konta (rozdział „Stany konta”), przepływy (rozdział „Integracje między aplikacjami („naczynia połączone”)”), mapowanie projektów (rozdział „Co przechodzi z obecnych projektów, co wygasa”) | nazwy w nawigacji i teksty oferty, cennik i mapowanie planów (`solutions/14-r14.md`), lista działań Premium w aplikacjach, decyzje „historia Nexus One w Search”, „przepustki Wallet w Search”, „wyszukiwanie w sieci bez AI”, „poczta w Free”, „wersje plików w Free” i „limity Free” |
| `plan-wykonawczy-nexus.md` | kolejność warstw i zależności (rozdziały „Warstwy i składniki” i „Macierz zależności składników od fundamentu (skrót)”), potok (rozdział „Potok”), nakład i kamienie fundamentu (rozdział „Nakład i kamienie fundamentu — wejście do `plan-wykonawczy-nexus.md`”), kontrola zgodności (rozdział „Kontrola zgodności dokumentacji i kodu”), sprawy właściciela blokujące etapy (rozdział „Sprawy do decyzji właściciela”) | harmonogram 26 składników, ścieżka krytyczna, obsada, kamienie milowe całości |
| `solutions/01-r01.md`–`15-r15.md` | kontrakty z rozdziałów „Tożsamość: jeden dostawca OIDC”, „Uprawnienia Free/Premium, płatności i kredyty”, „System projektowy, powłoka i rejestr aplikacji”, „Kontrakty wspólne”, „Układ repozytoriów i budowy” i z załącznika „Kontrakty wspólne — treść pełna” jako wiążące | rozwinięcia tematów (logowanie, uprawnienia, płatności, szyna i kontrakt aplikacji Free, pamięć, wyszukiwanie, powiadomienia, powłoka, klienci, start bez migracji, potok, obserwowalność, bezpieczeństwo, cennik, wsparcie) |

---

## Załącznik A. Kontrakty wspólne — treść pełna

Kontrakty z tego załącznika wiążą wszystkie 25 repozytoriów. Ich źródło w kodzie: `nexus-platform/contracts/` (schematy zdarzeń, rejestru aplikacji, punktów rozszerzeń, `problemy.json`, `trasy.json`, `free-bez-ai.json`, `shell-context.schema.json`, `wycofane-nazwy.txt`) oraz biblioteki `nexus-api-contracts` (Python) i `@nexus/api-contracts` (TypeScript) z `nexus-platform/pakiety/`. Biblioteki zawierają wyłącznie: obsługę `X-Request-Id`, budowę problem+json, weryfikację tokenów i zakresów, pobieranie tokenu `client_credentials`, sprawdzanie listy `x-nexus-clients`, budowę i walidację koperty zdarzeń, obsługę `Idempotency-Key`, nagłówki wycofania i wzorcową migrację tabel `event_outbox` i `processed_events`. Nie zawierają logiki składników. Kontrakty w kodzie powstają w krokach „`nexus-platform/contracts/`” i „schemat rejestru aplikacji, szablon `app.manifest.json`, pliki `urls.production.json` / `urls.preview.json` dla obu wariantów adresów” planu platformy.

### A.1 Konwencje API

#### A.1.1 Adresy, format, opis

| Element | Ustalenie |
|---|---|
| Prefiks | `/api/<id>/v1/` w każdym składniku, `<id>` = identyfikator kodu (rozdział „Identyfikatory składników”); ścieżki zasobów w liczbie mnogiej, po angielsku, kebab-case (`/api/home/v1/devices`, `/api/billing/v1/checkout-sessions`); poza wzorcem wyłącznie protokoły standardowe (`/.well-known/*`, `/oauth/*`, `/jmap/*`, WebDAV, CalDAV, CardDAV, Chromium Sync `/nexus-one/sync/*`), kontrola stanu `/health/*` i ekrany `/zaloguj*` |
| Rejestr prefiksów | każdy składnik ma dokładnie jeden prefiks `/api/<id>/`; wykaz `nexus-platform/contracts/trasy.json` (`id`, host, port HTTP, port wewnętrzny) sprawdzany przy renderze Caddy i w kontroli jakości. `nexus-billing` ma wszystkie trasy pod `/api/billing/v1/` (`entitlements`, `checkout-sessions`, `catalog`, `webhooks/stripe`, `internal/credit-reservations` …); `nexus-platform` — pod `/api/platform/v1/` (`operator/*`, `components`, `ecosystem/*`, `support/*`, `status/*`) |
| Trasy wewnętrzne | trasy wywoływane wyłącznie przez inne usługi: `/api/<id>/v1/internal/…`; jedyny wyjątek: `GET /api/billing/v1/entitlements/{sub}` (trasa usługowa bez członu `internal`). Obie kategorie słuchają wyłącznie na porcie wewnętrznym, Caddy ich nie wystawia; uwierzytelnienie tokenem `client_credentials` z zakresem `nexus.<id>.internal` i listą `x-nexus-clients` trasy (załącznik „Uwierzytelnianie między usługami”) |
| Format | `application/json; charset=utf-8`; pola `snake_case`; daty i czas RFC 3339 w UTC z `Z`; identyfikatory UUID kanoniczne; kwoty `amount_minor` (liczba całkowita w jednostkach najmniejszych) + `currency` (ISO 4217); rozmiary w bajtach (`*_bytes`) |
| Opis kontraktu | OpenAPI 3.1 w repozytorium składnika (`openapi/openapi.json`), generowany z kodu; kontrola jakości porównuje plik z wygenerowanym i wykrywa zmiany niezgodne wstecz (`oasdiff breaking`) |
| Uwierzytelnianie | `Authorization: Bearer <access token>` (klienci natywni, wywołania między usługami) albo ciasteczko sesji backendu aplikacji (przeglądarka); nigdy klucz w adresie |
| Ochrona przed CSRF | trasa zmieniająca stan wywoływana z przeglądarki wymaga nagłówka `X-Nexus-Request: 1` i zgodnego `Origin` (lista pochodzeń z rejestru aplikacji); przy poddomenach `SameSite` nie chroni między aplikacjami tej samej witryny |
| Świeże uwierzytelnienie | operacje wrażliwe (hasło, MFA, passkeys, adres, usunięcie konta, eksport) wymagają `auth_time` ≤ 600 s; inaczej `401 wymagane-logowanie` z `reason=reauthentication`, `max_age=600` i `login_url` |
| Izolacja kont | zasób innego konta → `404`; zapytania zawsze filtrowane po `sub`; `owner_id` obowiązkowy w warstwie danych |
| Treść błędów | odpowiedź nie zawiera treści wyjątku, SQL, ścieżek serwera ani śladu stosu; pełny wyjątek tylko w dzienniku z `request_id` |

#### A.1.2 Kody odpowiedzi

| Kod | Kiedy |
|---|---|
| 200 / 201 / 202 / 204 | sukces; `201` z `Location`; `202` dla operacji asynchronicznych z `status_url`; `204` bez treści |
| 304 / 412 | `ETag` + `If-None-Match` / `If-Match` dla zasobów edytowalnych |
| 400 | niepoprawna składnia żądania |
| 401 | brak, nieważny albo wygasły token; wymagane świeże uwierzytelnienie albo MFA (`wymagane-logowanie` z `reason`); konto usunięte lub zablokowane (`konto-nieaktywne`) |
| 402 | brak usługi Premium (`wymagany-premium`); brak kredytów (`brak-kredytow`) |
| 403 | brak zakresu, roli operatora albo klient spoza listy `x-nexus-clients` (`brak-uprawnien`); brak zgody użytkownika na dostęp Agenta Nexus (`wymagana-zgoda`) |
| 404 | brak zasobu albo zasób innego konta |
| 409 | konflikt stanu; żądanie z tym samym `Idempotency-Key` w toku; usunięcie konta przy trwających przebiegach (`konflikt` z polem `conflict`) |
| 410 | wycofana wersja API po dacie `Sunset` |
| 413 / 415 | za duża treść; nieobsługiwany typ treści |
| 422 | błąd walidacji pól; `Idempotency-Key` użyty z inną treścią |
| 429 | wyczerpany limit planu (`limit-planu`); limit częstotliwości lub liczby zadań w toku (`zbyt-wiele-zadan`, nagłówek `Retry-After`) |
| 500 / 502 / 503 / 504 | błąd usługi; `503` z `Retry-After`, gdy zależność nie odpowiada |

#### A.1.3 `X-Request-Id`

UUID (RFC 9562) kanoniczny, małe litery. Nadaje go Caddy dla każdego żądania z zewnątrz (wartość od klienta trafia do nagłówka `X-Client-Request-Id` tylko w dzienniku); usługa, która dostała żądanie bez nagłówka (zadanie w tle), nadaje własny. Przekazywany bez zmiany w każdym wywołaniu wewnętrznym, w kopercie zdarzenia (`request_id`) i w każdym wpisie dziennika JSON (`solutions/12-r12.md`). Zwracany w nagłówku odpowiedzi i w polu `request_id` każdego problem+json.

#### A.1.4 Paginacja, filtrowanie, sortowanie

| Element | Ustalenie |
|---|---|
| Model | kursor nieprzezroczysty: `GET …?limit=50&cursor=<napis>`; `limit` domyślnie 50, maksymalnie 200; większy → `422 walidacja` |
| Odpowiedź | `{"items": [...], "next_cursor": "<napis>" \| null}`; bez `total`; `?include_total=true` tylko tam, gdzie składnik deklaruje to w OpenAPI |
| Sortowanie | `?sort=created_at` / `?sort=-created_at`; dozwolone pola w OpenAPI; kursor związany z sortowaniem |
| Filtrowanie | parametry nazwane po polach (`?status=active`, `?created_after=…`); bez języka zapytań w adresie |
| Wyjątki | protokoły standardowe (JMAP, CalDAV, CardDAV, WebDAV, Chromium Sync) zachowują własną paginację |

#### A.1.5 Idempotencja (`Idempotency-Key`)

| Element | Ustalenie |
|---|---|
| Kiedy obowiązkowy | `POST` tworzący zasób lub wywołujący skutek zewnętrzny w `nexus-identity` (rejestracja, zaproszenie, usunięcie konta), `nexus-billing` (subskrypcja, doładowanie, rezerwacja i obciążenie kredytów, faktura) i w API warstwy 3 uruchamiającym przebieg (`POST /api/agent/v1/actions`, `POST /api/agent/v1/runs`); w pozostałych `POST` zalecany |
| Format | UUID nadany przez klienta |
| Przechowywanie | para (`sub` lub `client_id`, metoda + ścieżka, klucz) → skrót treści żądania + zapisana odpowiedź; 24 h; w bazie składnika |
| Powtórzenie | ta sama treść → ta sama odpowiedź z `Idempotent-Replayed: true`; inna treść → `422 klucz-idempotencji-uzyty`; pierwsze żądanie w toku → `409 konflikt` z `conflict=idempotency_in_progress` |
| Obciążenie kredytów | klucz `<run_id>:<tool_call_id>` — obciążenie po wznowieniu przebiegu nie liczy się dwa razy (audyt 06 — załącznik „Mapa błędów audytu 06 na składniki i kroki”) |
| Stripe | `nexus-billing` przekazuje własny klucz do Stripe (`Idempotency-Key`) |

#### A.1.6 Wersjonowanie i wycofywanie

| Element | Ustalenie |
|---|---|
| Zmiany zgodne | nowe pole w odpowiedzi, nowy zasób, nowy parametr opcjonalny, nowy typ problemu — bez zmiany wersji; klienci ignorują nieznane pola |
| Zmiany niezgodne | usunięcie lub zmiana znaczenia pola, nowe pole obowiązkowe, zmiana kodu odpowiedzi → `/api/<id>/v2/` obok `/api/<id>/v1/` |
| Wycofanie | `Deprecation: @<unix>` (RFC 9745), `Sunset: <data HTTP>` (RFC 8594), `Link: <dokumentacja>; rel="deprecation"`; minimum 90 dni dla API wewnętrznych i przeglądarkowych, 180 dni dla API klientów natywnych i Nexus One; po `Sunset` → `410 wersja-wycofana` |
| Zdarzenia | wersja schematu `data` w polu `data_version`; niezgodna zmiana `data` = nowy `data_version`, wydawca publikuje obie wersje przez okres wycofania |
| Kontrola | kontrola jakości repozytorium wydawcy czerwona przy zmianie niezgodnej bez nowej wersji (`oasdiff breaking`, porównanie schematów JSON zdarzeń) |

#### A.1.7 Test kontraktowy wspólny

Każde repozytorium uruchamia w kontroli jakości zestaw testów z `nexus-platform/pakiety` na własnym API: problem+json z `request_id` dla 401, 403, 404, 422; `X-Request-Id` w odpowiedzi; brak treści wyjątku w odpowiedzi 500; 404 dla zasobu innego konta; trasa `internal` bez listy `x-nexus-clients` → kontrola jakości czerwona; w warstwie 3 — `402 wymagany-premium` dla konta `free`. Przypadki uprawnień (aplikacja × stan konta × trasa) dostarcza zadanie CI `entitlements-contract` (krok „Testy kontraktowe uprawnień dla każdej aplikacji” planu płatności); każdy `type` w odpowiedziach istnieje w `problemy.json`.

#### A.1.8 Kontrola stanu, metryki i trasy operacyjne

| Trasa | Port | Uwierzytelnienie | Odpowiedź | Kto woła |
|---|---|---|---|---|
| `GET /health/live` | HTTP usługi (`+0`, `+5`, `+7`), `127.0.0.1` | brak; Caddy odpowiada `404` na `/health/*` z zewnątrz; żądanie z nagłówkiem proxy (`X-Forwarded-For`, `Forwarded`, `Via`) → `403` | `200 {"status": "ok"}` | systemd (`ExecStartPost`), `nexus-doctor` |
| `GET /health/ready?rodzaj=lekka\|ciezka` | jw. | jw. | `200\|503 {"status", "skladnik", "srodowisko", "wersja", "kontrole": [{"nazwa", "ok", "ostrzezenie", "szczegoly"}]}`; `szczegoly` bez ścieżek, adresów i treści wyjątków | `nexus-doctor`, potok (pole manifestu `smoke.ready`) |
| `GET /metrics` | wewnętrzny (`+1`, `+6`, `+8`) | brak; port poza Caddy i zablokowany dla kont runnerów w `nftables` | format Prometheus; nazwy `nexus_<id>_<miara>_<jednostka>` (np. `nexus_billing_webhook_events_total`, `nexus_identity_login_duration_seconds`); etykiety `srodowisko`, `status_class` | Prometheus (`solutions/12-r12.md`) |
| `GET /api/<id>/v1/internal/queues`, `GET …/queues/{kolejka}/items`, `POST …/items/{id}/retry`, `POST …/items/{id}/discard` | wewnętrzny | `client_credentials` klienta `nexus-platform-service`, zakres `nexus.<id>.internal` | lista kolejek i pozycji | panel operatora |

Gotowość nie wymaga tokenu, żeby awaria `nexus-identity` nie dawała fałszywej czerwieni wszystkich składników. Test dymny z logowaniem (`smoke.login`) woła trasę publiczną składnika tokenem konta testowego (`GET /api/<id>/v1/me` albo trasa z `smoke.public_probes`).

### A.2 Katalog typów błędów (RFC 9457)

Adres typu: `https://danaco-nexus.pl/problemy/<typ>`. Pola wspólne każdej odpowiedzi: `type`, `title` (po polsku, stały dla typu), `status`, `detail` (po polsku, dla użytkownika, bez danych technicznych), `instance` (ścieżka żądania), `request_id`.

| Typ | Status | `title` | Rozszerzenia | Wydawcy |
|---|---|---|---|---|
| `nieprawidlowe-zadanie` | 400 | Nieprawidłowe żądanie | — | wszyscy |
| `wymagane-logowanie` | 401 | Wymagane zalogowanie | `login_url`; `reason` ∈ {`session_missing`, `token_invalid`, `reauthentication`, `mfa`}; `max_age` (600, przy `reauthentication`) | wszyscy; `reauthentication` — `nexus-identity` i BFF; `mfa` — panel operatora, organizacje z `mfa_required` |
| `konto-nieaktywne` | 401 | Konto jest nieaktywne | `reason` ∈ {`deleted`, `disabled`, `pending_deletion`} | wszyscy (kontrola aktywności przy sesji i kluczu urządzenia) |
| `wymagany-premium` | 402 | Ta funkcja wymaga wyższego planu | `service`, `reason` ∈ {`plan_without_ai`, `plan_not_business`, `account_unverified`, `account_trial`, `subscription_ended`}, `required_tier`, `upgrade_url` | warstwa 3, funkcje organizacji Business, powłoka, `nexus-billing` |
| `brak-kredytow` | 402 | Zakres pracy w tym okresie został wykorzystany | `upgrade_url`, `top_up_url` (liczby kredytów nie trafiają do odpowiedzi dla klienta; `required`, `balance`, `reserved` tylko w odpowiedziach tras wewnętrznych) | `nexus-billing`, warstwa 3 |
| `brak-uprawnien` | 403 | Brak uprawnienia do tej operacji | `required_scope`, `reason` ∈ {`scope`, `client_not_allowed`, `operator_role`, `csrf`} | wszyscy |
| `wymagana-zgoda` | 403 | Wymagana zgoda na dostęp Agenta Nexus | `consent` (np. `mail.read`), `consent_url`, `state` ∈ {`missing`, `revoked`}, `scopes` | warstwa 3 |
| `nie-znaleziono` | 404 | Nie znaleziono | — | wszyscy (także zasób innego konta) |
| `konflikt` | 409 | Konflikt stanu | `conflict` ∈ {`state`, `idempotency_in_progress`, `runs_in_progress`, `active_subscription`}; `retry_after_seconds`; `running_runs` | wszyscy |
| `wersja-wycofana` | 410 | Ta wersja API została wycofana | `successor` | wszyscy |
| `warunek-niespelniony` | 412 | Zasób zmienił się w międzyczasie | `current_etag` | składniki z `If-Match` |
| `za-duze` | 413 | Za duża treść | `max_bytes` | wszyscy |
| `typ-nieobslugiwany` | 415 | Nieobsługiwany typ treści | `supported` | wszyscy |
| `walidacja` | 422 | Niepoprawne dane | `errors`: lista `{"pointer", "detail", "code"}` (JSON Pointer; `code` — kod swoisty składnika, np. `unknown_mode`) | wszyscy |
| `klucz-idempotencji-uzyty` | 422 | Ten klucz idempotencji użyto z inną treścią | — | wszyscy z `Idempotency-Key` |
| `limit-planu` | 429 | Przekroczono limit planu | `limit_name` (klucz cechy: `storage.bytes`, `mail.mailboxes`, `home.devices`, `builder.published_sites` …), `limit`, `used`, `requested`, `unit`, `plan`, `upgrade_url` | aplikacje Free i Premium, `nexus-billing`, `nexus-identity` (`home.devices`); także zapis ponad przestrzeń w API REST (WebDAV Nextclouda zachowuje kod 507 protokołu bez problem+json) |
| `zbyt-wiele-zadan` | 429 | Zbyt wiele żądań | `retry_after_seconds`, `limit_scope` ∈ {`ip`, `account`, `login`} | wszyscy |
| `blad-wewnetrzny` | 500 | Wystąpił błąd. Spróbuj ponownie | — | wszyscy |
| `usluga-niedostepna` | 503 | Usługa chwilowo niedostępna | `retry_after_seconds`, `dependency` (identyfikator składnika) | wszyscy |

Zasady: nowy typ dodaje wyłącznie PR do `nexus-platform/contracts/problemy.json` z wpisem w rejestrze decyzji `nexus-platform/docs/decyzje/`; kontrola jakości odrzuca typ spoza katalogu. Pod adresem typu witryna publikuje stronę pomocy z opisem. Odpowiedzi OIDC (`/oauth/*`) zachowują format OAuth 2.1 (`error`, `error_description`). Typy otwarte do decyzji O-08: `zlosliwe-oprogramowanie` (422), `zasob-usuniety` (410).

### A.3 Tokeny użytkownika i oświadczenia planu

| Element | Ustalenie |
|---|---|
| `aud` | `nexus-<id>` usługi, dla której wydano token |
| Zakres aplikacji | `nexus.<id>` (wejście do aplikacji); jest równoważny parze `nexus.<id>.read` + `nexus.<id>.write` — klient może żądać zakresu aplikacji albo jednego lub obu zakresów wąskich odczytu i zapisu; przyznając zakres aplikacji, `nexus-identity` wypisuje w `scope` tokenu także `nexus.<id>.read` i `nexus.<id>.write` (`solutions/01-r01.md`, decyzja „Zakres aplikacji `nexus.<id>` w tokenie użytkownika obejmuje zakresy wąskie”); zakresy wąskie `nexus.<id>.<czynność>` deklarowane w OpenAPI składnika (np. `nexus.mail.read`, `nexus.mail.write`, `nexus.contacts.read`, `nexus.one.sync`, `nexus.one.policy`, `nexus.agents.browser`) |
| Zakresy fundamentu | `nexus.home` (Nexus Home, BFF), `nexus.identity` (`/api/identity/v1/me*`), `nexus.billing` (trasy klienta `/api/billing/v1/*` i `/api/billing/v1/entitlements/me*`, przyznawany każdemu kontu), `nexus.platform` (panel operatora: konto z rolą w `operator_roles` i `amr` ∈ {`mfa`, `hwk`}) |
| Zakresy Premium | `nexus.agent`, `nexus.ai`, `nexus.memory`, `nexus.workspace`, `nexus.builder`, `nexus.studio`, `nexus.video`, `nexus.audio`, `nexus.agents` — wydawane tylko przy `nexus_plan=premium` |
| Klient Nexus Home | `nexus-home-web` żąda `openid profile email offline_access nexus.home.read nexus.home.write nexus.identity.read nexus.identity.write nexus.billing.read nexus.billing.write` (równoważnie `nexus.home nexus.identity nexus.billing`) i dostaje tokeny dla `aud` `nexus-home`, `nexus-identity`, `nexus-billing` przez parametr `resource` (RFC 8707) |
| Okres przejściowy (≥ 180 dni) | `nexus.sync` ≡ `nexus.one.sync`, `nexus.browser_policy` ≡ `nexus.one.policy`, `nexus.assistant` ≡ `nexus.agent`; `aud` `nexus-one-sync` i `nexus-api` przyjmowane obok `nexus-one` |

| Oświadczenie | Wartość |
|---|---|
| `nexus_plan` | `free`, `standard` albo `premium` (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); `premium` dla planów `premium`, `professional`, `business`, `ultra` i `internal_unlimited` przy stanie opłacenia `active` albo `grace`; `standard` nie daje dostępu do usług Premium. Dziś pole niesie kod planu handlowego i tak czyta je Nexus One — zmiana znaczenia po wydaniu Nexus One czytającego `nexus_tier` (krok „Migracja oświadczeń bez zrywania Nexus One” planu płatności, jego dwa etapy) |
| `nexus_active` | `true` dla konta potwierdzonego (`status=active`, adres potwierdzony), niepróbnego (`kind≠trial`) z działającym planem; `false` dla konta próbnego i niepotwierdzonego; niezmiennik `nexus_plan=premium ⇒ nexus_active=true` |
| `nexus_tier` | kod planu z załącznika „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” (`free`, `standard`, `premium`, `professional`, `business`, `ultra`, `internal_unlimited`); `free` dla Free i konta próbnego |
| `nexus_org` | UUID organizacji Business albo jawne `null` |
| `nexus_ent_v` | wersja migawki uprawnień (`subject_entitlements.version`); aplikacja odrzuca pamięć podręczną o niższej wersji |
| `nexus_mail_account` | nazwa konta w Stalwarcie: adres skrzynki `@nexus.mail.pl`, a dla konta bez skrzynki adres techniczny `u<sub bez myślników>@accounts.nexus.invalid`; w każdym tokenie z `aud` = `nexus-mail`, który dostaje każde aktywne konto (Calendar i Contacts w Free działają bez skrzynki); `claimUsername` katalogu OIDC Stalwarta |
| `nexus_mailbox` | adres skrzynki `@nexus.mail.pl` albo brak; tylko w tokenie z `aud` = `nexus-mail`; służy do wyświetlania |

Przy niedostępności `nexus-billing`: migawka nie starsza niż 24 h → jej wartości; starsza albo brak → `nexus_plan=free`, `nexus_tier=free`, `nexus_active` liczone z danych konta w `nexus-identity`.

### A.4 Uwierzytelnianie między usługami

| Element | Ustalenie |
|---|---|
| Klient | każdy składnik z backendem ma jednego klienta poufnego `nexus-<id>-service`; proces na innym koncie systemowym dostaje klienta `nexus-<id>-<rola>-service` (`nexus-platform-pipeline-service` — potok, `nexus-platform-migrations-service` — okna migracji); panel operatora wywołuje składniki klientem `nexus-platform-service` |
| Uwierzytelnienie klienta | `private_key_jwt` (RFC 7523): klucz ES256 w pliku 0600 konta usługi, klucz publiczny w rejestrze klientów; rotacja przez dwa aktywne klucze; bez sekretów współdzielonych |
| Odbiorca | `aud` = `nexus-<id>` usługi docelowej; jeden token na odbiorcę |
| Ważność | 5 min; pamięć podręczna do 60 s przed wygaśnięciem; bez `refresh_token` |
| Oświadczenia | `sub` = `client_id`, `client_id`, `scope`, `aud`, `iat`, `exp`, `jti`; bez oświadczeń planu |
| Zakres | jeden zakres wewnętrzny na usługę docelową: `nexus.<id>.internal`; najmniejsze uprawnienie zapewnia lista klientów trasy `x-nexus-clients` w OpenAPI; klient spoza listy → `403 brak-uprawnien` (`reason=client_not_allowed`) |
| Przedsionek | osobny zestaw klientów i kluczy; token przedsionka odrzucany przez produkcję |
| Działanie w imieniu konta | wyłącznie warstwa 3: wymiana tokenu RFC 8693 (`subject_token` z zakresem `nexus.agent`, `actor_token` usługi Premium, `audience` = `nexus-<id aplikacji>`, zakres wąski); `nexus-identity` przed wydaniem woła `POST /api/memory/v1/internal/grants/authorize`; token zawiera `act.sub`, `run_id`, `grant_id`; wydawany tylko kontu z `nexus_plan=premium` i `nexus_active=true` |

| Usługa docelowa (zakres) | Trasa (port wewnętrzny) | Klienci dopuszczeni (`x-nexus-clients`) |
|---|---|---|
| `nexus-identity` (`nexus.identity.internal`) | `GET /api/identity/v1/internal/accounts/{sub}`, `POST /api/identity/v1/internal/accounts/lookup` | `nexus-billing-service`, `nexus-home-service`, `nexus-mail-service`, `nexus-search-service`, `nexus-platform-service` |
| | `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` | każdy odbiorca z `deletion_consumers` |
| | `PUT /api/identity/v1/internal/exports/{export_id}/parts/{skladnik}` | każdy składnik z danymi konta |
| | `PUT /api/identity/v1/internal/accounts/{sub}/mailbox` | wyłącznie `nexus-mail-service` |
| | `POST /oauth/introspect` (RFC 7662, port HTTP składnika) | `nexus-ai-service` (klucze `nxd_`), `nexus-mail-service` (klienci IMAP z tokenem) |
| | `POST /oauth/token` z `grant_type=urn:ietf:params:oauth:grant-type:token-exchange` | klienci warstwy 3 z rejestru (`nexus-agent-service`, `nexus-memory-service`, `nexus-agents-service` i pozostali po wpisie) |
| | `/api/identity/v1/internal/admin/*` (wyszukiwanie, `disable`, `enable`, `revoke-sessions`, `mfa/reset`, `mailbox-address`, rejestr klientów, rotacja kluczy, `deletions?status=pending`); nagłówek `X-Nexus-Operator: <sub operatora>` trafia do `security_events` | wyłącznie `nexus-platform-service` |
| `nexus-agent` (`nexus.agent.internal`) | `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` | wyłącznie `nexus-identity-service` |
| `nexus-agents` (`nexus.agents.internal`) | `POST /api/agents/v1/internal/accounts/{sub}/stop-runs` (automatyzacje i zadania w przeglądarce) | wyłącznie `nexus-identity-service` |
| `nexus-home` (`nexus.home.internal`) | `GET /api/home/v1/internal/accounts/{sub}/preferences`, `…/apps/{app_id}/settings`, `…/shell-context`, `…/avatar`; `PATCH /api/home/v1/internal/accounts/{sub}/preferences` | BFF każdej aplikacji z interfejsem; `nexus-identity-service` (odczyt `locale`, `zoneinfo`) |
| | `PUT /api/home/v1/internal/apps/{app_id}/settings-schema` | `nexus-platform-pipeline-service` |
| | `PUT /api/home/v1/internal/apps/{app_id}/maintenance` | `nexus-platform-service` |
| `nexus-billing` (`nexus.billing.internal`) | `GET /api/billing/v1/entitlements/{sub}`, `POST /api/billing/v1/internal/entitlements/lookups` (≤ 500) | `nexus-identity-service` i każdy składnik z backendem |
| | `POST /api/billing/v1/internal/entitlements/{sub}/reservations`, `…/{id}/commit`, `DELETE …/{id}` | `nexus-cloud-service`, `nexus-mail-service`, `nexus-photos-service`, `nexus-chat-service`, `nexus-builder-service`, `nexus-agents-service`, `nexus-identity-service` (`home.devices`) |
| | `PUT /api/billing/v1/internal/entitlements/{sub}/usage/{metric}`, `POST …/usage/{metric}/increments` | `nexus-cloud-service`, `nexus-mail-service`, `nexus-photos-service`, `nexus-chat-service`, `nexus-agent-service`, `nexus-identity-service`, `nexus-builder-service` |
| | `POST /api/billing/v1/internal/credit-reservations`, `…/{id}/heartbeat`, `…/{id}/capture`, `…/{id}/release`; `GET /api/billing/v1/internal/credit-balances/{sub}`; `GET /api/billing/v1/internal/credit-rates` | wyłącznie klienci warstwy 3 |
| | `PUT`/`DELETE /api/billing/v1/internal/entitlements/{sub}/overrides/{feature}`, `POST /api/billing/v1/internal/credit-grants`, `GET /api/billing/v1/internal/accounts/{sub}`, `…/{sub}/balance` | `nexus-platform-service`, `nexus-billing-service` (polecenie `nexus-billing-cli`) |
| | `/api/billing/v1/internal/import/*` | wyłącznie `nexus-platform-migrations-service`, tylko w oknie migracji |
| `nexus-memory` (`nexus.memory.internal`) | `POST /api/memory/v1/internal/grants/authorize`, `POST /api/memory/v1/internal/grants/check` | `nexus-identity-service`; usługi warstwy 3 |
| każdy składnik z kolejką trwałą (`nexus.<id>.internal`) | `/api/<id>/v1/internal/queues*` | wyłącznie `nexus-platform-service` |
| `nexus-platform` (`nexus.platform.internal`) | `PUT /api/platform/v1/internal/releases` | wyłącznie `nexus-platform-pipeline-service` |
| | `GET /api/platform/v1/internal/releases*` | `nexus-home-service`, `nexus-platform-service` |
| | `GET /api/platform/v1/internal/operator-roles/{sub}` | wyłącznie `nexus-identity-service` |
| aplikacje Free i usługi Premium (`nexus.<id>.internal`) | `GET /api/<id>/v1/internal/search-documents`, `GET /api/<id>/v1/internal/search-documents/{id}`; `GET /api/<id>/v1/internal/notification-previews/{id}`; `/api/<id>/v1/internal/import/*`; `GET /api/<id>/v1/internal/resources/{type}/{id}/access` (usługi Premium) | `nexus-search-service`; `nexus-home-service`; `nexus-platform-migrations-service` (okna przełączenia migracji „poczta, kalendarze i MX `nexus.mail.pl`” oraz „chmura, AI, strony i witryna”); `nexus-workspace-service` |

Pola i modele tras projektują pliki właścicieli: `architektura-tozsamosc.md`, `architektura-platnosci.md`, `architektura-home.md`, `architektura-platforma.md`, `architektura-memory.md`.

### A.5 Koperta zdarzeń i publikacja

```json
{
  "id": "0192f3a4-5b6c-7d8e-9f00-112233445566",
  "type": "billing.entitlements.changed",
  "data_version": 1,
  "source": "nexus-billing/webhooks",
  "subject": "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b",
  "time": "2026-10-03T21:15:04Z",
  "request_id": "a3c1e2d4-5f60-4718-8a9b-0c1d2e3f4a5b",
  "data": { }
}
```

| Pole | Typ | Opis |
|---|---|---|
| `id` | UUIDv7 | identyfikator zdarzenia nadawany przez wydawcę; odbiorca idempotentny po `id` (dostarczanie co najmniej raz) |
| `type` | napis | `<id>.<obiekt>.<czynność>` w czasie przeszłym |
| `data_version` | liczba ≥ 1 | wersja schematu `data` |
| `source` | napis | `nexus-<repozytorium>/<proces>`; `<proces>` = rola procesu z rejestru składników (`api` dla procesu głównego), np. `nexus-identity/api`, `nexus-billing/webhooks`, `nexus-mail/events` |
| `subject` | UUID albo `null` | `sub` konta; `null` dla zdarzeń bez konta (`platform.*`) |
| `time` | RFC 3339 UTC | chwila zajścia faktu |
| `request_id` | UUID albo `null` | `X-Request-Id` żądania, które wywołało zdarzenie; `null` dla zadań w tle |
| `data` | obiekt | treść według `nexus-platform/contracts/zdarzenia/<type>.v<data_version>.json`; identyfikator obiektu i dodatkowe identyfikatory (`run_id`, `org_id`, `task_id`) leżą tutaj |

Zasady treści: `data` nie zawiera sekretów, haseł, tokenów ani treści wiadomości i plików — tylko identyfikatory i metadane; lista pól zakazanych `nexus-platform/contracts/zdarzenia/forbidden-fields.json`. Kolejność gwarantowana w obrębie jednego `subject` i jednego `type`. Kontekst śladu W3C (`traceparent`) jest polem wpisu strumienia obok `envelope`, nie koperty. Transport, strumienie i grupy — `solutions/04-r04.md`, rozdział „Szyna zdarzeń na Valkey”.

Tabela wychodząca (jeden DDL w 25 repozytoriach; wydawca zapisuje zdarzenie w tej samej transakcji co zmianę danych):

```sql
CREATE TABLE event_outbox (
  id            uuid        PRIMARY KEY,                 -- = envelope.id (UUIDv7)
  stream        text        NOT NULL,                    -- nexus:events:<id>
  envelope      jsonb       NOT NULL,                    -- pełna koperta
  attempts      integer     NOT NULL DEFAULT 0,
  last_error    text,
  created_at    timestamptz NOT NULL DEFAULT now(),
  published_at  timestamptz
);
CREATE INDEX event_outbox_pending ON event_outbox (created_at) WHERE published_at IS NULL;

CREATE TABLE processed_events (
  group_name    text        NOT NULL,                    -- grupa odbiorcy, np. mail.events
  event_id      uuid        NOT NULL,                    -- = envelope.id
  processed_at  timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (group_name, event_id)
);
```

| Element | Ustalenie |
|---|---|
| Miejsce | schemat `app` bazy każdego składnika publikującego zdarzenia; tabele zakłada migracja składnika rolą `nexus_<id>[_<srod>]_migrator`; wzorcowa migracja Alembic w pakiecie `nexus-api-contracts` |
| Przekaźnik | proces składnika (wątek tła albo rola `worker`/`events`) z biblioteki szyny `events-python` / `events-ts`: `SELECT … WHERE published_at IS NULL ORDER BY created_at LIMIT 100 FOR UPDATE SKIP LOCKED` → `XADD <stream> MINID ~ <teraz − 7 dni> * envelope <json> traceparent <w3c>` → `published_at = now()`; przy błędzie `attempts + 1`, `last_error` bez treści danych |
| Retencja | `event_outbox`: wiersze opublikowane usuwane po 7 dniach; `processed_events`: czyszczenie po 8 dniach |
| Odbiór | grupa `<id>.events`; proces skalowany osobno ma własną grupę `<id>.<rola>` (`search.indexer`, `home.notifier`, `billing.funnel`, `cloud.provisioning`, `cloud.storage`, `photos.ingest`, `password.sync-watch`); wpis `processed_events` w tej samej transakcji co skutek |
| Kontrola | `doctor`: najstarszy wiersz z `published_at IS NULL` > 5 min — ostrzeżenie, > 30 min — błąd; test kontraktowy: migracja składnika tworzy obie tabele z kolumnami i indeksem jak wyżej |

### A.6 Katalog zdarzeń fundamentu

Kolumny „Odbiorcy” wskazują składniki, które obsługują zdarzenie w swoich planach.

**`identity.*` (wydawca `nexus-identity`)**

| Zdarzenie | Kiedy | Pola `data` (v1) | Odbiorcy |
|---|---|---|---|
| `identity.account.created` | konto założone (rejestracja, logowanie zewnętrzne lub SSO, konto próbne, migracja) | `kind` ∈ {`regular`, `trial`, `operator`}, `email`, `email_verified`, `locale`, `method` ∈ {`password`, `google`, `microsoft`, `apple`, `github`, `sso`, `migration`}, `organization_id`, `signup_context` (`{plan, app, tier, source}` albo `null`) | `home` (profil, preferencje domyślne), `platnosci` (projekcja konta, migawka Free); `mail` (skrzynka po potwierdzeniu adresu), `cloud` (konto Nextcloud z miejscem planu), `calendar`, `contacts` (kolekcje domyślne), `wallet`, `chat`, `search` (pusty indeks), `one` (konto Sync) |
| `identity.account.updated` | zmiana profilu tożsamości | `changed` (`name`, `locale`, `time_zone`), nowe wartości | `home`, `platnosci`; `mail`, `contacts`, `chat`, `cloud`, `one`; `agent-nexus`, `memory` |
| `identity.account.email_changed` | potwierdzona zmiana adresu | `email`, `email_verified` | `home`, `platnosci`, `mail`, `contacts` |
| `identity.account.email_verified` | potwierdzenie adresu | `email` | `platnosci` (stan `unverified` → `free`), `mail` (skrzynka Free), `wallet` (lejek) |
| `identity.account.disabled` / `identity.account.enabled` | blokada / odblokowanie przez operatora lub organizację | `reason` ∈ {`operator`, `organization`, `abuse`} (tylko `disabled`), `by` | `home`, `platnosci`, `platforma`; wszystkie aplikacje i usługi z sesją backendu |
| `identity.credentials.changed` | hasło, TOTP, kody zapasowe, passkey, tożsamość zewnętrzna | `kind` ∈ {`password`, `totp`, `recovery_codes`, `passkey`, `external_identity`}, `action` ∈ {`added`, `removed`, `changed`, `reset`}, `provider`, `revoked_sessions`, `revoked_device_keys` | `home`; `mail` (hasła aplikacji), `cloud` (hasła aplikacji Nextcloud), `one` (tokeny Sync), `password` (ponowne odblokowanie sejfu), powiadomienia; `ai`, `agent-nexus` |
| `identity.session.created` | nowa sesja przeglądarkowa lub rodzina tokenów | `session_id` albo `family_id`, `client_id`, `auth_methods`, `device_id` | powiadomienia (nowe logowanie) |
| `identity.session.revoked` | wylogowanie, cofnięcie, ponowne użycie tokenu, zmiana hasła, blokada, usunięcie, migracja | `session_id` albo `family_id`, `client_id`, `reason` ∈ {`logout`, `revoked`, `reuse`, `code_reuse`, `password`, `disabled`, `new_login`, `deleted`, `migration`}, `device_id` | `home`; każda aplikacja i usługa z sesją backendu |
| `identity.device.registered` | pierwsze logowanie instalacji, wydanie klucza `nxd_` | `device_id`, `client_id`, `kind` ∈ {`oidc`, `device_key`}, `name`, `platform` | `home` |
| `identity.device.revoked` | cofnięcie z listy, zmiana hasła, usunięcie konta | `device_id`, `client_id`, `kind`, `reason` | `home`, `platnosci` (zwolnienie `home.devices`), `one`, `mail`, `ai` |
| `identity.account.deleted` | żądanie usunięcia przyjęte: przebiegi zatrzymane, konto `deleting`, sesje, rodziny tokenów i klucze cofnięte w tej samej transakcji; ponawiane z tym samym `deletion_id` do kompletu potwierdzeń | `deletion_id`, `reason` ∈ {`user`, `operator`, `trial_expired`}, `requested_at`, `required_consumers`, `mailbox_address`, `organization_ids` | wszyscy z `deletion_consumers` (załącznik „Usunięcie konta i eksport danych”, w tym `platform` — moduł `support`); `platform.audit` (dziennik) |
| `identity.account.purged` | wszyscy z `required_consumers` potwierdzili; dane tożsamości usunięte (rekord zostaje jako nagrobek `status=deleted` bez danych osobowych) | `deletion_id`, `purged_at`, `confirmed` (lista `{consumer, confirmed_at}`) | `platforma` (dziennik audytu, kontrola `doctor`), `search`, `memory` (kontrola braku resztek) |
| `identity.account.export_requested` | konto zleciło eksport danych | `export_id`, `deadline`, `required_parts` | wszyscy z `required_parts` (załącznik „Usunięcie konta i eksport danych”) |
| `identity.account.export_ready` | wszystkie części przyjęte, archiwum gotowe | `export_id`, `size_bytes`, `download_expires_at` | `home` (odnośnik w panelu), powiadomienia |
| `identity.organization.membership_changed` | dodanie, zmiana roli, usunięcie członka organizacji | `organization_id`, `account`, `role` ∈ {`owner`, `admin`, `member`} albo `null` przy usunięciu, `by` | `platnosci` (projekcja `org_roles`), `home`, `cloud`, `chat`, `workspace`, `memory`, `agents` |
| `identity.organization.sso_changed` | połączenie SSO dodane, zmienione, wyłączone | `organization_id`, `connection_id`, `protocol`, `enabled` | `home`, `one` |
| `identity.signing_key.rotated` | klucz `next` opublikowany, `current` zmieniony | `published_kid`, `current_kid`, `retiring_kid`, `activates_at` | wszyscy weryfikujący tokeny (odświeżenie JWKS); `mail` (Stalwart po ≥ 300 s), `one` |

**`billing.*` (wydawca `nexus-billing`)**

| Zdarzenie | Kiedy | Pola `data` (v1) | Odbiorcy |
|---|---|---|---|
| `billing.subscription.changed` | utworzenie, zmiana planu, okresu, stanu, `cancel_at_period_end`, koniec subskrypcji | `subscription_id`, `tier`, `tier_before`, `period` ∈ {`month`, `year`}, `status` ∈ {`active`, `past_due`, `canceled`, `incomplete`}, `status_before`, `current_period_end`, `cancel_at_period_end`, `stripe_event_id` | `home`, `wallet`, `workspace`, `tozsamosc` |
| `billing.entitlements.changed` | zmiana migawki uprawnień konta | `sub`, `plan` ∈ {`free`, `standard`, `premium`}, `active`, `tier`, `org_id`, `version`, `state`, `paid_state` ∈ {`none`, `active`, `grace`}, `source` ∈ {`own`, `override`}, `services`, `limits`, `previous`, `changed_features`, `reason` ∈ {`account_created`, `account_status`, `subscription`, `org_membership`, `override`, `catalog`, `migration`}, `effective_at` — pełny stan, bez dodatkowego odczytu | `tozsamosc` (migawka, odświeżenie tokenów; zdarzenie z `version` ≤ zapamiętanej pomijane), `home`, wszystkie 10 aplikacji, wszystkie 9 usług |
| `billing.usage.threshold_reached` | próg 80 % / 100 % metryki z limitem | `metric`, `used`, `limit`, `threshold` ∈ {80, 100}, `plan` | `home`, powiadomienia, `cloud`, `photos` |
| `billing.usage.changed` | zmiana składowej licznika z limitem (np. `storage.bytes`) | `metric`, `component`, `used`, `limit` | `cloud` (grupa `cloud.storage`, kwota dynamiczna Nextclouda) |
| `billing.credits.low` | udział zużycia ≥ 0,85 (raz na okres) | `billing_account`, `balance`, `reserved`, `threshold`, `usage_share`, `period_end` | `home`, `wallet`, powiadomienia, `agent-nexus` |
| `billing.credits.exhausted` | saldo < 1 albo odmowa rezerwacji 402 (raz na okres) | `billing_account`, `period_end`, `reservation_ref` | `home`, `wallet`, powiadomienia, `agent-nexus` |
| `billing.credits.topped_up` | doładowanie albo nowy przydział okresu | `billing_account`, `credits`, `reason` ∈ {`top_up`, `renewal`, `plan`}, `invoice_id` | `home`, `wallet` |
| `billing.invoice.issued` / `billing.invoice.paid` | faktura wystawiona / opłacona | `invoice_id`, `number`, `kind` (`subscription`/`top_up`), `amount_minor` (`amount_total_minor`, `tax_minor` dla `paid`), `currency`, `issued_at` (`period_start`, `period_end`, `hosted_invoice_url` dla `paid`) | `home`, `wallet`, powiadomienia |
| `billing.credit_note.issued` | nota korygująca albo zwrot przypisane do konta | `credit_note_id`, `invoice_id`, `number`, `amount_minor`, `tax_minor`, `refund_minor`, `currency`, `issued_at` | `wallet`, powiadomienia |
| `billing.payment.failed` | nieudana płatność albo wymagane 3-D Secure | `invoice_id`, `amount_minor`, `currency`, `attempt`, `next_attempt_at`, `action_required` | `home`, `wallet`, powiadomienia |
| `billing.renewal.upcoming` | `invoice.upcoming` planu rocznego (rozliczenie roczne, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) | `subscription_id`, `amount_minor`, `currency`, `renewal_at` | powiadomienia |

**`platform.*` (wydawca `nexus-platform`; `subject` = `null` poza zdarzeniami zgłoszeń, `solutions/15-r15.md`, rozdział „Zdarzenia”)**

| Zdarzenie | Kiedy | Pola `data` (v1) | Odbiorcy |
|---|---|---|---|
| `platform.release.accepted` / `platform.release.rejected` | wersja przyjęta do rejestru / odrzucona | `component`, `version`, `commit`, `pull_request`, `artifact_sha256` / `component`, `run_id`, `reason` | `platforma` (panel operatora), obserwowalność |
| `platform.release.staged` | wersja w przedsionku składnika, test dymny wykonany | `component`, `version`, `smoke` (`ready`, `login`, `public_probes`), `url` | `platforma` |
| `platform.release.promoted` | wersja w kanale `wewnetrzna` | `component`, `version`, `previous`, `observation_minutes` | potok wydań (aktualizacja wpisu aplikacji w zamku ekosystemu), `platforma`, `one` (kanał `beta` klienta) |
| `platform.ecosystem.staged` / `platform.ecosystem.promoted` | wersja ekosystemu w przedsionku ekosystemu / w produkcji publicznej | `ecosystem_version`, `changed_components`, `e2e` (`collected`, `passed`), `contracts` / `ecosystem_version`, `previous`, `changed_components`, `migrations_applied` | `platforma`, `witryna` (operacje SEO), `one` (kanał `stable`) |
| `platform.ecosystem.rolled_back` / `platform.component.rolled_back` | cofnięcie całości / jednego składnika (także samego kanału `wewnetrzna`) | `from`, `to`, `reason` ∈ {`smoke_test_failed`, `observation_failed`, `operator`}, `initiator` / `component`, `from`, `to`, `ecosystem_version` (`null` = cofnięcie kanału `wewnetrzna`), `reason`, `initiator` | `platforma`, `home`, `one` (kanał `beta` klientów) |
| `platform.doctor.failed` / `platform.doctor.recovered` | kontrola `doctor` w błędzie / wróciła do `ok` | `srodowisko`, `skladnik`, `kontrola`, `szczegoly` | `platforma` (alert) |
| `platform.operator_role.changed` | nadanie / odebranie roli operatora | `operator`, `target`, `role_before`, `role`, `organization_id` | `platforma` (dziennik) |
| `platform.migration_step.completed` | skrypt migracji zakończony w trybie `wykonaj` | `script`, `report_sha256`, `compliant`, `window` (`O1`/`O2`/`O3` albo `null`) | `platforma` (panel operatora) |
| `platform.support_ticket.created` | nowe zgłoszenie (formularz witryny, Nexus Home, e-mail, zgłoszenie z czatu); `subject` = zgłaszający albo `null` | `ticket_id`, `application`, `category`, `priority`, `source` | `home` (`notifier`: operatorzy dyżuru) |
| `platform.support_ticket.answered` | odpowiedź operatora; `subject` = zgłaszający | `ticket_id`, `status` | `home` (`notifier`: użytkownik) |
| `platform.support_ticket.sla_breached` | przekroczony próg terminu odpowiedzi (80 % albo 100 %) | `ticket_id`, `priority`, `threshold` | `home` (`notifier`: dyżurny) |
| `platform.incident.opened` / `.updated` / `.resolved` | incydent na stronie stanu | `incident_id`, `kind`, `state`, `components`, `audience` | `home` (`notifier`: baner, e-mail subskrybentów; kafle stanu) |
| `platform.maintenance.scheduled` | zaplanowane prace serwisowe | `incident_id`, `starts_at`, `ends_at`, `components`, `audience` | `home` (`notifier`) |
| `platform.alert.fired` | alert Alertmanagera (włączenie albo wygaszenie) | `alert_name`, `component`, `severity`, `status` ∈ {`firing`, `resolved`} | `home` (`notifier`: operatorzy) |
| `platform.help_export.published` | nowy eksport treści pomocy `tresci.json` | `export_id`, `sha256`, `items` | `platforma` (potok: budowa witryny) |

Do czasu uruchomienia szyny zdarzenia `platform.*` trafiają do `rejestr/dziennik/zdarzenia.jsonl`.

**`home.*` (wydawca `nexus-home`)**

| Zdarzenie | Kiedy | Pola `data` (v1) | Odbiorcy |
|---|---|---|---|
| `home.preferences.changed` | zapis wspólnych preferencji | `version`, `changed`, `preferences` (`language`, `theme` ∈ {`system`, `light`, `dark`}, `time_zone`, `reduced_motion`, `start_app`, `date_format`, `week_start`, `single_key_shortcuts`, `notifications`) | `tozsamosc` (oświadczenia `locale`, `zoneinfo`), wszystkie 10 aplikacji, wszystkie 9 usług |
| `home.settings.changed` | zapis ustawień jednej aplikacji | `app_id`, `version`, `schema_version`, `changed` (bez wartości) | aplikacja albo usługa `app_id` |
| `home.profile.changed` | zmiana `company` lub awatara | `changed` (`company`, `avatar`) | `platnosci` (dane nabywcy), `mail`, `chat`, `contacts` |
| `home.onboarding.completed` | wdrożenie konta zakończone albo odrzucone | `completed_steps`, `dismissed` | `platnosci` (lejek) |
| `home.premium_offer.viewed` | wejście na stronę oferty `{home}/premium` | `from` (`extension_id` albo `null`), `surface` | `platnosci` (lejek, `solutions/14-r14.md`) |
| `home.premium_extension.viewed` / `home.premium_extension.activated` | punkt `home.dashboard.agent` pokazany / użyty | `extension_id`, `kind`, `surface`, `session_id` | `platnosci` (lejek) |

### A.7 Usunięcie konta i eksport danych

Przebieg usunięcia (właściciel procedury `nexus-identity`):

1. Nexus Home (BFF) → `POST /api/identity/v1/me/deletion` (świeże uwierzytelnienie, słowo `USUWAM`).
2. `nexus-identity` → synchronicznie `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` i `POST /api/agents/v1/internal/accounts/{sub}/stop-runs`; `409 konflikt` z `conflict=runs_in_progress` przerywa procedurę bez zmian w koncie.
3. Jedna transakcja w `nexus-identity`: `accounts.status=deleting`, cofnięcie sesji, rodzin tokenów i kluczy urządzeń, wiersze `deletion_receipts` dla każdego odbiorcy z `deletion_consumers`, zdarzenia `identity.account.deleted` i `identity.session.revoked` w `event_outbox`.
4. Każdy odbiorca (grupa `<id>.events`) usuwa dane konta i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` z treścią `{"deletion_id", "result": "deleted"}` (`Idempotency-Key` = `deletion_id`). Potwierdzeniem jest wyłącznie ta trasa z `result=deleted`, także dla konta nieznanego składnikowi; nie są potwierdzeniem brak odpowiedzi, błąd ani `404` magazynu.
5. Odbiorca bez potwierdzenia → ponowna publikacja z tym samym `data.deletion_id` (nowe `id` koperty) po 1 min, 5 min, 30 min, 2 h i 8 h, potem co 24 h bez limitu prób (`architektura-tozsamosc.md`, rozdział „Reguły potwierdzeń”); `doctor` „usunięcia kont”: odbiorca bez potwierdzenia > 6 h — ostrzeżenie, > 48 h — błąd.
6. Po komplecie potwierdzeń `nexus-identity` usuwa dane tożsamości i publikuje `identity.account.purged`. Faktury i księga kredytów zostają (obowiązek księgowy), klient Stripe zanonimizowany.

`deletion_consumers` (rejestr w `nexus-identity`, wpis przy pierwszym wydaniu składnika): 22 odbiorców potwierdzających — `home`, `billing`, `platform` (moduł `support`: anonimizacja zgłoszeń konta, część eksportu `support-tickets.json`; `solutions/15-r15.md`, decyzja „Moduł `support` jest odbiorcą usunięcia konta i częścią eksportu”), 10 aplikacji Free, 9 usług Premium; ci sami składnicy tworzą `required_parts` eksportu. `platform` zapisuje ponadto `identity.account.deleted` i `identity.account.purged` w dzienniku audytu (grupa `platform.audit`); `design` i `website` nie mają danych konta. Każdy składnik opisuje w swojej architekturze, co usuwa, i ma test „konto usunięte → 0 wierszy z `sub` w bazie i 0 obiektów w magazynie”.

Przebieg eksportu: Nexus Home (BFF) → `POST /api/identity/v1/me/exports` (świeże uwierzytelnienie) → `identity.account.export_requested` (`export_id`, `deadline`, `required_parts`) → każdy składnik z `required_parts` zapisuje część `PUT /api/identity/v1/internal/exports/{export_id}/parts/{skladnik}` (archiwum ZIP, nagłówek `Repr-Digest` RFC 9530; odpowiedź `201` = przyjęte; część pusta to ZIP z plikiem `README.txt`) → po komplecie `identity.account.export_ready`. Termin części 72 h; archiwum dostępne 7 dni; brak części po terminie → archiwum z wykazem brakujących części i alert operatora.

### A.8 Punkty rozszerzeń Premium

Deklaracja w aplikacji Free i Nexus Home (`extensions/premium.json`, schemat `nexus-platform/contracts/rozszerzenia/premium-extensions.schema.json`):

```json
{
  "schema_version": 1,
  "app": "mail",
  "extensions": [
    {
      "id": "mail.thread.summarize",
      "app": "mail",
      "place": { "surface": "web", "view": "thread", "anchor": "toolbar.after-reply", "placement": "toolbar", "route": "/mail/thread", "trigger": "premium-mail-thread-summarize" },
      "action": "summarize",
      "title_key": "premium.mail.thread.summarize",
      "data": [ { "name": "thread_id", "type": "jmap-id", "required": true } ],
      "user_input": false,
      "required_scopes": ["nexus.agent", "nexus.mail.read"],
      "free_behavior": "teaser",
      "funnel": { "viewed": "mail.premium_extension.viewed", "activated": "mail.premium_extension.activated" },
      "premium_provider": "agent",
      "status": "planned"
    }
  ]
}
```

| Pole | Opis |
|---|---|
| `id` | `<id aplikacji>.<miejsce>.<działanie>`; unikalny w ekosystemie; właścicielem punktu jest aplikacja |
| `place.placement` | `toolbar`, `context_menu`, `side_panel`, `empty_state`, `search_results`, `dashboard_card` |
| `data` | wyłącznie identyfikatory i parametry (`uuid`, `jmap-id`, `nextcloud-file-id`, `chromium-entity-id`, `iso-date`, `enum`, `integer`); treść usługa Premium pobiera tokenem z wymiany |
| `required_scopes` | zawsze `nexus.agent` + zakres wąski aplikacji potrzebny Agentowi |
| `free_behavior` | `hidden` (slot bez węzła DOM) albo `teaser` (zaślepka z banerem Premium) |
| `funnel` | `<id>.premium_extension.viewed` i `<id>.premium_extension.activated` publikowane przez własne `POST /api/<id>/v1/premium-extension-events` (`{extension_id, kind, surface, session_id}`); przejście do oferty `{home}/premium?from=<extension_id>` |
| `premium_provider` | `agent`, `ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio` albo `agents` |
| `status` | `planned` albo `active` (`active` wymaga rejestracji dostawcy w budowie głównej) |

Rejestracja w usłudze Premium (`extensions.json`): `extension_id`, `action` (`method`, `path` = `/api/<id usługi>/v1/…`, `kind`), `requires` (`plan`, `service`, `scopes`, `consent`). Etykieta i ikona pochodzą z deklaracji aplikacji i z `nexus-design`. Budowa główna składa deklaracje i rejestracje z przypiętych wersji w `registry/extensions.json`.

| Etap | Kto sprawdza | Warunek | Wynik przy niespełnieniu |
|---|---|---|---|
| Budowa | budowa główna | `extension_id` istnieje w deklaracjach; rejestrujący składnik jest warstwy 3 i równy `premium_provider`; `requires.plan` = `premium`; `status: active` ma rejestrację | kontrola jakości czerwona |
| Pokazanie | powłoka w przeglądarce | kontekst powłoki z BFF gospodarza: `plan=premium` i `requires.service` ∈ `services` | slot bez węzła DOM; manifest i skrypty Premium niepobierane |
| Wykonanie | API usługi Premium | token z `requires.scopes`, uprawnienie, zgoda, kredyty | `402 wymagany-premium` / `403 wymagana-zgoda` / `402 brak-kredytow` / `429 zbyt-wiele-zadan` |
| Dostęp do danych | aplikacja Free (API) | token z wymiany z `act.sub` usługi Premium i zakresem wąskim | `403 brak-uprawnien` |

Wywołanie: przeglądarka → BFF Agenta `{agent}/api/agent/v1/actions` (ciasteczko `__Host-nexus_agent_session`, `fetch` z `credentials: "include"`, CORS z poświadczeniami wyłącznie dla pochodzeń z `registry/apps.json`, `X-Nexus-Request` + `Origin`; brak sesji → 401 i przejście na `{agent}/api/agent/v1/auth/login?return=<adres>` bez pytania przy aktywnej sesji `nexus-identity`) (`Idempotency-Key`; treść `{extension_id, context: {app, type, data}, input}`) → `202` z `run_id`, `status`, `status_url`, `events_url` (SSE), `presentation`. Wynik pokazuje panel Agenta w powłoce; aplikacja Free wyniku nie odbiera. Aplikacja Free w kodzie umieszcza tylko komponent `ExtensionSlot` (React) albo `nx-extension-slot` (Lit) z `@nexus/design-shell`; nie importuje kodu warstwy 3 i nie zna adresów usług Premium. Element `shell.bar.agent` w pasku powłoki nie jest punktem rozszerzenia aplikacji, ale ma ten sam warunek pokazania.

### A.9 Rejestr aplikacji

Każde repozytorium z interfejsem ma `app.manifest.json`; budowa główna składa wpisy z przypiętych wersji w `registry/apps.json` wersji ekosystemu (`materialy/potok/wydania/ecosystem/<wersja>/`, rozstrzygnięcie „Nazwy w kodzie i układ wnętrza repozytoriów”, punkt 5) (schemat `nexus-platform/contracts/rejestr-aplikacji.schema.json`). Powłoka w przeglądarce woła wyłącznie BFF aplikacji gospodarza: `GET /api/<id>/v1/shell/context`, `PATCH /api/<id>/v1/shell/preferences`; BFF składa odpowiedź z `GET /api/home/v1/internal/accounts/{sub}/shell-context` (schemat `nexus-platform/contracts/shell-context.schema.json`). Witryna czyta `apps.json` z kanału ekosystemu `test` przy budowie, a przed pierwszą budową główną — plik wzorcowy `nexus-platform/contracts/przyklady/apps.json`.

| Pole | Typ | Opis |
|---|---|---|
| `id` | napis | identyfikator kodu (`mail`, `one`, …, `agent`, `ai`, …) |
| `product_name` | napis | nazwa produktu wyłącznie ze zlecenia |
| `kind` | `home` \| `free` \| `premium` | warstwa |
| `category` | napis | obszar ze zlecenia (Tożsamość, Komunikacja, Internet, Dane, Organizacja, Bezpieczeństwo, Finanse, Społeczność, Wyszukiwanie, Zdjęcia, Nexus Premium) |
| `summary` | napis | krótki opis po polsku |
| `repository` | napis | `nexus-<aplikacja>` (element z repozytorium wewnętrznym `kod/`) |
| `url` | adres | wypełniany przy budowie z `urls.production.json` / `urls.preview.json` |
| `icon` | napis | `app-<id>` (plik `icons/app/<id>.svg` w `nexus-design`) |
| `required_scope` | napis | zakres wejścia (`nexus.<id>`; Nexus Home — `openid`) |
| `plan` | `free` \| `premium` | minimalny plan |
| `order` | liczba | kolejność w przełączniku (Home 0, aplikacje Free 10–100, usługi Premium 200–280) |
| `status` | `available` \| `planned` | ustawia budowa główna (`available`, gdy wersja jest w zamku etapu) |
| `platforms` | lista | `web`, `desktop`, `android`, `ios`, `extension` |

Stan per konto (`state` ∈ {`available`, `locked`, `maintenance`, `hidden`}) liczy Nexus Home: `locked` — usługa Premium bez uprawnienia, `maintenance` — flaga operatora, `hidden` — ukryta przez użytkownika w panelu.

### A.10 Wersje narzędzi

Jedno źródło: `nexus-platform/wersje-narzedzi.toml` (kontrola jakości „Wersja interpretera i narzędzi”). Pliki `.python-version` i `.nvmrc` są zarządzane szablonem repozytorium; inna wartość czerwieni kontrolę jakości.

| Narzędzie | Wersja wiążąca | Uwagi |
|---|---|---|
| Python | 3.12 (`.python-version` = `3.12`, `requires-python = "==3.12.*"`), interpreter 3.12.14 | zmiana tylko PR w `wersje-narzedzi.toml` i przebieg kontroli jakości wszystkich repozytoriów |
| uv | 0.12.13 | `uv lock --check` obowiązkowy |
| Node.js | 26.8.2 | jedna wersja dla profilu `node`; Nexus Mail przechodzi z 24 na 26 w kroku „Założenie repozytorium `nexus-mail` z szablonu platformy” planu mail |
| pnpm | 12.4.2 | `pnpm-lock.yaml`, `pnpm install --frozen-lockfile`; `npm` tylko w repozytoriach przenoszonych do kroku migracji |
| PostgreSQL | 18 | klastry 5436 (produkcja), 5434 (przedsionki i test), 5435 (testy CI) |
| Stalwart | 0.16.24 | właściciel `mail` |

### A.11 Rejestr pakietów

Pakiety współdzielone są artefaktami rodzaju `package` potoku: powstają tylko z `main` po zielonej kontroli jakości, przechodzą przyjęcie (`nexus-wydania przyjmij`) i dopiero potem trafiają do rejestru.

| Element | Ustalenie |
|---|---|
| npm | Verdaccio jako usługa `danaco-nexus-npm` (magazyn `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/rejestry/npm/`), `http://127.0.0.1:4873/`, bez wystawienia w Caddy; zakres `@nexus` (`access: $all`, `publish: nexus-wydania`), bez łącza do npmjs.org dla `@nexus/*`; instalacja wymaga zgody właściciela (straż pakietów) |
| Python | statyczny indeks PEP 503 `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/rejestry/python/simple/` budowany przez przyjęcie, podawany przez Caddy `file_server` na `http://127.0.0.1:4874/simple/`; w `pyproject.toml`: `[[tool.uv.index]] name = "nexus"`, `url = "http://127.0.0.1:4874/simple/"`, `explicit = true` i `[tool.uv.sources]` dla pakietów `nexus-*` |
| Wersje | semver w pakiecie (pole `version`, podnoszone w kroku zmieniającym pakiet), wersja artefaktu `<RRRRMMDD>-<GGMMSS>-<commit 8>` w rejestrze; manifest łączy obie (`contracts.provides`, np. `design.shell`) |
| Instalacja | `.npmrc` z wierszem `@nexus:registry=http://127.0.0.1:4873/`; bez tokenów przy odczycie; dostęp spoza serwera wyłącznie tunelem SSH |
| Kontrola jakości | profil `node`: `.npmrc` obecny, `pnpm-lock.yaml` bez `registry.npmjs.org` dla `@nexus/*`; profil `python`: `uv.lock` wskazuje indeks `nexus` dla `nexus-*`; osv-scanner dla każdej blokady |
| Przypięcie | wersja pakietu `nexus-design` w `components.lock.json` jako kontrakt `design.shell`; jedna wersja główna `nexus-design` w całym ekosystemie |

Pakiety kontraktowe: `@nexus/api-contracts` / `nexus-api-contracts`, `@nexus/identity-client` / `nexus-identity-client`, `@nexus/entitlements` / `nexus-entitlements`, `@nexus/billing-client` / `nexus-billing-client`, `@nexus/app-contract` / `nexus-app-contract` (kontrakt aplikacji Free, `solutions/04-r04.md`, rozdział „Kontrakt aplikacji Free”), `@nexus/events` / `nexus-events` (szyna), `@nexus/design-*`, `@nexus/preferences-client`, `@nexus/jmap-client`, `@nexus/sse-client`, `@nexus/agent-conversation`, `@nexus/agent-embed`, `nexus-media-core`.

### A.12 Konwencja środowisk

Symbole: `<id>` — identyfikator kodu, `<rola>` — rola procesu z rejestru składników, `<srod>` — identyfikator środowiska, `n` — pozycja składnika (rozdział „Identyfikatory składników”).

| Element | Produkcja publiczna | Przedsionek ekosystemu | Przedsionek składnika |
|---|---|---|---|
| Identyfikator środowiska | `produkcja` | `test` | `przedsionek` |
| Skąd bierze wersję | zamek `rejestr/ekosystem/kanaly/produkcja` | zamek `rejestr/ekosystem/kanaly/test` | kanał `rejestr/skladniki/<id>/kanaly/przedsionek` |
| Jednostka usługi | `danaco-nexus-<id>[-<rola>].service` | `danaco-nexus-<id>[-<rola>]-test.service` | `danaco-nexus-<id>[-<rola>]-przedsionek.service` |
| Jednostka migracji schematu (jedyna z rolą DDL) | `danaco-nexus-<id>-migracje.service` | `danaco-nexus-<id>-migracje-test.service` | `danaco-nexus-<id>-migracje-przedsionek.service` |
| `target` składnika / środowiska | `danaco-nexus-<id>.target` / `danaco-nexus-produkcja.target` | `danaco-nexus-<id>-test.target` / `danaco-nexus-test.target` | `danaco-nexus-<id>-przedsionek.target`; zatrzymywany timerem `danaco-nexus-platform-przedsionek-sprzatanie.timer` po 24 h bez przestawienia |
| Konto systemowe (UID) | `nexus-<id>` (`1100+n`) | `nexus-<id>-test` (`1200+n`) | `nexus-<id>-przedsionek` (`1300+n`) |
| Baza PostgreSQL 18 (klaster) | `nexus_<id>` (5436) | `nexus_<id>_test` (5434) | `nexus_<id>_przedsionek` (5434) |
| Rola DML / rola DDL | `nexus_<id>_app` / `nexus_<id>_migrator` | `nexus_<id>_test_app` / `nexus_<id>_test_migrator` | `nexus_<id>_przedsionek_app` / `nexus_<id>_przedsionek_migrator` |
| Valkey: użytkownik ACL, klucze, kanały | `nexus_<id>`; `<id>:*`; `&<id>.*`; strumień `nexus:events:<id>` | `nexus_<id>_test`; `test:<id>:*`; `&test.<id>.*` | `nexus_<id>_przedsionek`; `przedsionek:<id>:*`; `&przedsionek.<id>.*` |
| Qdrant (wyłącznie `memory`) | 6355/6356, kolekcje `nexus_memory_*` | 6345/6346, `test_memory_*` | 6345/6346, `przedsionek_memory_*` |
| Port HTTP (API, BFF, `/health/*`) | `9200 + 10·n` | `9207 + 10·n` | `9205 + 10·n` |
| Port wewnętrzny (`/metrics`, `/api/<id>/v1/internal/*`, trasy usługowe) | `9201 + 10·n` | `9208 + 10·n` | `9206 + 10·n` |
| Procesy dodatkowe | `9202 + 10·n`, `9203 + 10·n`, `9204 + 10·n` (załącznik „Porty, konta i bazy 26 składników”) | pula 9460–9499 | pula 9460–9499 |
| Host (wariant poddomen) | `<id>.danaco-nexus.pl`; witryna i wystawca OIDC `danaco-nexus.pl` | `<id>.test.danaco-nexus.pl`; `test.danaco-nexus.pl` | `<id>.przedsionek.danaco-nexus.pl`; własny wystawca `https://identity.przedsionek.danaco-nexus.pl` tylko dla przedsionka `identity` |
| Katalog środowiska | `/danaco-nexus/danaco-projects/danaco-nexus-2.0/nexus-<id>/produkcja` | `…/srodowiska/test/<id>/` | `…/srodowiska/przedsionek/<id>/` |
| Zawartość katalogu | `biezaca` → `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/versions/<wersja>/files`; `konfiguracja/` (0750 `root:<konto>`), `sekrety/` (0700 root, pliki 0600, `LoadCredential`), `dane/`, `uzytkownicy/`, `logi/` | jw. | jw. |
| Blokada środowiska (potok) | `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/locks/produkcja.lock` | `…/locks/test.lock` | `…/locks/przedsionek-<id>.lock` |
| Grupa dostępu do gniazd PostgreSQL i Valkey | `danaco-nexus-gniazda-produkcja` | `danaco-nexus-gniazda-przedsionki` | `danaco-nexus-gniazda-przedsionki` |

Zasady: publicznie słucha tylko Caddy (80/443) i Stalwart (25, 465, 587, 993); każdy składnik słucha na `127.0.0.1`; port wewnętrzny nigdy nie jest celem Caddy; Caddy odpowiada `404` na `/health/*` i na ścieżki `^/api/[a-z]+/v1/internal/`; dowiązanie `biezaca` przestawia wyłącznie `nexus-platform uslugi przelacz <id> --srodowisko <srod> --wersja <w>` wołane przez konto `nexus-potok`; konto innej usługi nigdy nie jest w grupie składnika. Najdłuższe nazwy mieszczą się w limitach: konto `nexus-workspace-przedsionek` (27 znaków), rola `nexus_workspace_przedsionek_migrator` (36), jednostka `danaco-nexus-billing-raport-marzy-przedsionek.timer` (51); test `testy/test_rejestr.py` sprawdza limity i unikalność portów.

### A.13 Układ repozytorium i struktura kodu (model Vercel / Turborepo)

Decyzja właściciela 04.10.2026. Obowiązuje 23 repozytoria aplikacji i usług oraz własny kod `nexus-home`. `nexus-platform` (narzędzia potoku, kontrakty, usługi wspólne serwera) i `nexus-design` (wyłącznie pakiety `packages/*`) mają układ opisany w swoich architekturach; zasady rozmiaru kodu dotyczą wszystkich 25 repozytoriów.

| Katalog / plik | Zawartość | Zasada |
|---|---|---|
| `apps/<nazwa>/` | każdy osobno budowany program: `web` (interfejs), `api` (usługa HTTP z BFF), `worker`, `browser`, `sync-server`, `update-server`, `nextcloud`, `breach-range` | jeden program = jeden katalog z własnym `package.json` albo `pyproject.toml`; procesy z tego samego kodu (np. API i proces roboczy jednego pakietu Pythona) to punkty wejścia jednej aplikacji, wymienione w `nexus-release.toml [processes]` |
| `packages/<nazwa>/` | biblioteki: klienci API (`<id>-client`, `clients-python`, `clients-typescript`), narzędzia agenta (`agent-tools`), komponenty i logika współdzielona | jedna odpowiedzialność na pakiet, własne testy, publiczne API przez jeden plik wejścia |
| `openapi/openapi.json` | opis API generowany z kodu | podrozdział „Adresy, format, opis” |
| `contracts/` | `zdarzenia/<type>.v<n>.json`, `oczekiwania/*.json`, kontrakty własne składnika | `solutions/11-r11.md`, wymaganie „pliki kontraktów” |
| `migrations/` | migracje baz z nagłówkiem fazy `expand` / `contract` / `data` | `architektura-platforma.md`, rozdział „Szablon (`repozytorium/wydania/repository-template/`)” |
| `extensions/premium.json` | deklaracja punktów rozszerzeń (aplikacje Free, Nexus Home) | załącznik „Punkty rozszerzeń Premium” |
| `config/` | dane deklaratywne bez kodu: listy dozwolone programów (`config/allowlist/`), katalog cen (`config/catalog/`), zasiew rejestru klientów (`config/clients/`) | walidowane schematem w kontroli jakości |
| `tests/` | testy przekrojowe repozytorium: `contract/`, `e2e/`, `integration/`, `vectors/` | testy jednostkowe leżą przy kodzie w `apps/*` i `packages/*` |
| `tools/` | skrypty deweloperskie, budowy i pakowania | bez logiki produkcyjnej |
| `deploy/` | szablony jednostek systemd, wpis rejestru składników | renderuje `nexus-platform` |
| `docs/` | `adr/`, `pomoc/`, runbook | |
| korzeń | `README.md`, `nexus-release.toml`, `app.manifest.json`, `package.json` + `pnpm-workspace.yaml` + `turbo.json` (zadania `build`, `lint`, `typecheck`, `test` z pamięcią wyników Turborepo), `pyproject.toml` (obszar roboczy `uv`), blokady, `.quality-check.toml`, `lefthook.yml`, `.python-version`, `.nvmrc`, `.npmrc`, `*.env.example` | pliki narzędzi zarządzane szkieletem repozytorium (`architektura-platforma.md`, rozdział „Szablon (`repozytorium/wydania/repository-template/`)”) |

Niedozwolone na najwyższym poziomie: `src/`, `backend/`, `frontend/`, `service/`, `services/`, `web/`, `scripts/`, `e2e/`, `migracje/`, `alembic/`, `kontrakty/`, `clients/`, `lib/`, `utils/` oraz inne nazwy polskie. Kontrola: `nexus-wydania repozytorium sprawdz` (kontrola jakości „Pliki szablonu”).

**Nazwy katalogów i plików (standard katalogów serwerów Danaco z 03.10.2026, `/danaco-nexus/danaco-projects/przeprowadzka-katalogow/uklad-katalogow.md`).** W repozytoriach Nexus 2.0 i na serwerze nazwy katalogów i plików są angielskie (małe litery, myślniki); dokumentacja i opisy `README.md` są po polsku. Polskie nazwy ścieżek, które zostały w tej dokumentacji, wykonawca zapisuje według tabeli:

| W dokumentacji | W repozytorium i na serwerze |
|---|---|
| `kontrakty/`, `migracje/` | `contracts/`, `migrations/` |
| `zdarzenia/`, `oczekiwania/`, `przekierowania/` | `events/`, `expectations/`, `redirects/` |
| `pomoc/`, `decyzje/`, `dokumenty/` | `help/`, `decisions/`, `documents/` |
| `narzedzia/`, `szablon-repozytorium/` | `tools/`, `repository-template/` |
| `dane/`, `dzienniki/`, `konfiguracja/` | `data/`, `logs/`, `config/` |
| inne polskie nazwy katalogów i plików | odpowiednik angielski z terminologii branżowej; to samo pojęcie = ta sama nazwa wszędzie |

**Struktura i rozmiar kodu (kontrola jakości „Układ i rozmiar kodu”).** Kod składa się z małych, nazwanych jednostek o jednej odpowiedzialności; interfejsy powstają z komponentów `nexus-design` i komponentów aplikacji, nie z plików łączących wiele warstw.

| Reguła | Próg | Narzędzie |
|---|---|---|
| długość pliku źródłowego (bez plików generowanych, danych i blokad) | ≤ 400 linii; plik testów ≤ 600 | `nexus-wydania repozytorium rozmiar`; ESLint `max-lines` |
| długość funkcji / metody / komponentu | ≤ 60 linii | ESLint `max-lines-per-function`; ruff `PLR0915` (≤ 50 instrukcji) |
| złożoność | cyklomatyczna ≤ 10 | ruff `C901`, ESLint `complexity` |
| komponent interfejsu | jeden eksportowany komponent na plik; style, stan i wywołania API w osobnych modułach (`*.css` lub tokeny, `use*.ts`, `api/*.ts`) | ESLint `react/no-multi-comp`, przegląd PR |
| warstwy usługi | `routes` (HTTP) → `service` (logika) → `repository` (baza); trasa nie wykonuje zapytań do bazy | `import-linter` (Python), `eslint-plugin-boundaries` (TS) |
| pliki zbiorcze | zakaz plików `utils`, `helpers`, `common`, `misc` powyżej 150 linii | `nexus-wydania repozytorium rozmiar` |

Przekroczenie progu w kodzie przenoszonym z obecnych projektów (np. `api/modules/kod.py`, 1460 linii) usuwa krok przeniesienia — kod przechodzi do nowego repozytorium już podzielony; wyjątków nie zapisuje się w konfiguracji.

**Mapa przejścia z wcześniejszych opisów.** Drzewa katalogów w architekturach składników są zapisane w układzie powyżej. Ścieżka bez nazwy repozytorium w tabelach przeniesień, która zaczyna się od starej nazwy katalogu nowego repozytorium, czyta się według tej mapy (ścieżki obecnego kodu `nexus-ai/backend/nexus/…`, `frontend/src/…` pozostają ścieżkami stanu wyjściowego):

| Repozytorium | Wcześniej | Teraz |
|---|---|---|
| wszystkie | `backend/`, `service/`, `src/<pakiet>/` | `apps/api/` (`apps/api/src/<pakiet>/` w pakietach z układem `src`) |
| wszystkie | `frontend/`, `web/` | `apps/web/` |
| wszystkie | `agent_tools/` | `packages/agent-tools/` |
| wszystkie | `allowlist/` | `config/allowlist/` |
| wszystkie | `migracje/`, `alembic/` | `migrations/` |
| wszystkie | `e2e/`, `contract-tests/`, `test-vectors/` | `tests/e2e/`, `tests/contract/`, `tests/vectors/` |
| wszystkie | `scripts/`, `narzedzia/` | `tools/` |
| `nexus-calendar`, `nexus-chat`, `nexus-contacts`, `nexus-wallet` | `contracts/openapi.yaml` | `openapi/openapi.json` |
| `nexus-agent` | `clients/js/`, `embed/`, `testing/fake_cli/` | `packages/agent-client/`, `packages/agent-embed/`, `packages/fake-sdk/` |
| `nexus-ai` | `kontrakty/`, `clients/` | `contracts/`, `packages/clients/` |
| `nexus-billing` | `catalog/`, `clients/python/`, `clients/typescript/`, `contracts/events/` | `config/catalog/`, `packages/clients-python/`, `packages/clients-typescript/`, `contracts/zdarzenia/` |
| `nexus-cloud` | `nextcloud/` | `apps/nextcloud/` |
| `nexus-home` | `apps/web/`, `apps/login/`, `services/home-api/`, `contracts/` | `apps/home-web/`, `apps/home-login/`, `apps/home-api/`, `openapi/` + `contracts/` |
| `nexus-identity` | `clients/` (zasiew rejestru) | `config/clients/` |
| `nexus-one` | `browser/`, `sync-server/`, `update-server/`, `packaging/` | `apps/browser/`, `apps/sync-server/`, `apps/update-server/`, `tools/packaging/` |
| `nexus-password` | `services/api/`, `services/breach-range/` | `apps/api/`, `apps/breach-range/` |
| `nexus-website` | `src/`, `public/`, `wejscia/`, `operacje/seo/` | `apps/web/src/`, `apps/web/public/`, `apps/web/wejscia/`, `tools/seo/` |

### A.14 Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)

Jedyne źródło wartości oferty dla całej dokumentacji. Wartości techniczne trafiają do `nexus-billing/config/catalog/cennik.json` (ceny, nazwy, kody cen Stripe) i `tiers.yaml` (limity); pozostałe pliki odwołują się do tej tabeli.

| Parametr | Free | Personal Standard | Personal Premium | Professional | Business | Ultra AI |
|---|---|---|---|---|---|---|
| kod planu (`nexus_tier`, `plans.code`) | `free` | `standard` | `premium` | `professional` | `business` | `ultra` |
| `nexus_plan` (poziom w tokenie) | `free` | `standard` | `premium` | `premium` | `premium` | `premium` |
| cena miesięczna netto (+ 23% VAT) | 0 zł | 8,50 zł | 89 zł | 249 zł | 449 zł | 889 zł |
| cena roczna netto (+ 23% VAT; 12 miesięcy w cenie 11) | — | 93,50 zł | 979 zł | 2 739 zł | 4 939 zł | 9 779 zł |
| aplikacje | Nexus Home i 10 aplikacji; Cloud i Photos bez miejsca na pliki — wejście pokazuje baner z propozycją wyższego planu | Nexus Home i 10 aplikacji | wszystko z Personal Standard + Agent Nexus i 8 usług Premium | jak Personal Premium | jak Personal Premium + łączenie usług z kontami Business tej samej domeny | jak Professional |
| miejsce (`storage.bytes`: pliki, zdjęcia, poczta, bilety, wyniki usług Premium — jeden licznik) | 0 (bez plików i zdjęć) | 100 MB | 1 GB | 2 GB | 4 GB | 2 GB |
| poczta | osobny limit `mail.bytes` 50 MB (z załącznikami) | w miejscu planu | w miejscu planu | w miejscu planu | w miejscu planu | w miejscu planu |
| skrzynki | 1 na użytkownika | 1 | 1 | 1 | 1 (w domenie `@nexus.mail.pl` albo we własnej domenie firmy) | 1 |
| własna domena poczty | — | — | — | — | tak | — |
| bilety i karty PDF w Wallet | osobny limit `wallet.files_bytes` 10 MB | w miejscu planu | w miejscu planu | w miejscu planu | w miejscu planu | w miejscu planu |
| plik w czacie (`chat.attachment_max_bytes`, pojedynczy plik; przekaz z urządzenia na urządzenie, nie zapis w chmurze) | 10 MB | 100 MB | 100 MB | 100 MB | 100 MB | 100 MB |
| kredyty na okres (wewnętrzne, **nigdy nie pokazywane klientowi**) | — | — | 4 000 | 20 000 | 20 000 | 80 000 |
| zadania Agenta naraz | — | — | bez limitu (pracę ogranicza wyłącznie zakres kredytów) | bez limitu | bez limitu | bez limitu |
| przedłużenie dostępu (20, 50, 100, 150, 200 zł netto) | — | — | tak | tak | tak | tak |
| okres próbny | brak we wszystkich planach | | | | | |

Plan wewnętrzny `internal_unlimited` (konto właściciela, `nexus_plan=premium`, poza sprzedażą i Stripe) nie ma limitów. Pozostałe limity Free bez zmian w `tiers.yaml`: `mail.send_per_day` 100 (konto < 14 dni: 20), `home.devices` 5, `calendar.calendars` 10, `contacts.entries` 5 000, `chat.group_members` 50, `wallet.passes` 100, `search.web_per_day` 200; w planach płatnych wartości wyższe według `tiers.yaml`.

| Zasada | Ustalenie |
|---|---|
| Ceny | netto; witryna, banery i strony oferty pokazują kwotę netto z dopiskiem „+ 23% VAT”; kwota z VAT pojawia się przed zakupem — na ekranie zakupu w Nexus Home i w kasie Stripe (`tax_behavior=exclusive`, Stripe Tax albo stawka 23%) |
| Okres rozliczenia | miesięczny albo roczny (opcjonalnie, od startu); roczny = 11 × cena miesięczna za 12 miesięcy |
| Przekroczenie dowolnego limitu | w każdym planie: miejsce, poczta, bilety, plik w czacie, kredyty, liczba obiektów — odpowiedź `429 limit-planu` albo `402 brak-kredytow` z `upgrade_url` i **baner z propozycją wyższego planu** (Free → Personal Standard, Personal Standard → Personal Premium, Personal Premium → Professional, Professional → Business albo Ultra AI); w Ultra AI przy kredytach — przedłużenie dostępu |
| Kredyty | jednostka wewnętrzna; żadna treść dla klienta (witryna, Nexus Home, Wallet, wiadomości, faktury) nie pokazuje liczby kredytów; klient widzi stan opisowy („zakres pracy wykorzystany w 85%”) |
| Business — łączenie usług | konta Business z tej samej zweryfikowanej domeny poczty firmowej tworzą jedną organizację (`kind=business`, jedna na domenę); wspólne usługi: udostępnianie dysków między kontami (każde konto ma własny dysk i jest jego administratorem, gościom nadaje uprawnienie odczyt, odczyt i zapis albo administrator — `architektura-cloud.md`, rozdział „Dysk użytkownika i goście (decyzja właściciela 04.10.2026)”; bez dysku organizacji), czat firmowy i pokoje dyskusyjne (Nexus Chat), przestrzeń `team` w Nexus Workspace, agenci organizacji (Nexus Agents); dołączyć może wyłącznie konto z własnym planem Business w tej domenie; każde konto płaci za siebie, plan nie sprzedaje miejsc; utrata planu Business wyłącza konto z organizacji (dysk zostaje przy koncie; udostępnienia innym kontom działają według uprawnień nadanych przez właściciela dysku) |
| Obecne konta | brak płacących klientów (0 subskrypcji Stripe): konta klientów przechodzą na `free`, konto właściciela na `internal_unlimited`; bez praw nabytych i bez mapowania planów |

---

## Załącznik B. Porty, konta i bazy 26 składników

Wartości wynikają z konwencji z załącznika „Konwencja środowisk” i bloku portów `9200 + 10·n` (rozstrzygnięcie „Porty”); szczegóły procesów — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” pliku `architektura-<składnik>.md`. Składniki bez procesu (`design`, `website`, `migracja`) mają blok portów zarezerwowany; nie mają konta, bazy ani użytkownika Valkey (migracja działa na koncie `nexus-platform`).

| `n` | Składnik | Kod | Repozytorium | Konto (UID) produkcja / `test` / `przedsionek` | Baza produkcja / `test` / `przedsionek` | Valkey (ACL) | HTTP / wewn. produkcja | Procesy dodatkowe produkcja (HTTP / metryki) | Przedsionek składnika | Przedsionek ekosystemu `test` |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | `home` | `home` | `nexus-home` | `nexus-home` (1100) / `nexus-home-test` (1200) / `nexus-home-przedsionek` (1300) | `nexus_home` / `nexus_home_test` / `nexus_home_przedsionek` | `nexus_home`, `nexus_home_test`, `nexus_home_przedsionek` | 9200 / 9201 | `notifier` 9202 / 9203 | 9205 / 9206 | 9207 / 9208 |
| 1 | `tozsamosc` | `identity` | `nexus-identity` | `nexus-identity` (1101) / `nexus-identity-test` (1201) / `nexus-identity-przedsionek` (1301) | `nexus_identity` / `nexus_identity_test` / `nexus_identity_przedsionek` | `nexus_identity`, `nexus_identity_test`, `nexus_identity_przedsionek` | 9210 / 9211 | — | 9215 / 9216 | 9217 / 9218 |
| 2 | `platforma` | `platform` | `nexus-platform` | `nexus-platform` (1102) / `nexus-platform-test` (1202) / `nexus-platform-przedsionek` (1302) | `nexus_platform` / `nexus_platform_test` / `nexus_platform_przedsionek` | `nexus_platform`, `nexus_platform_test`, `nexus_platform_przedsionek` | 9220 / 9221 | panel operatora na 9220 (tylko `127.0.0.1`); `support` 9222 / 9223 (`solutions/15-r15.md`, decyzja „Publiczne trasy wsparcia obsługuje osobny proces `danaco-nexus-platform-support`”) | 9225 / 9226 | 9227 / 9228 |
| 3 | `platnosci` | `billing` | `nexus-billing` | `nexus-billing` (1103) / `nexus-billing-test` (1203) / `nexus-billing-przedsionek` (1303) | `nexus_billing` / `nexus_billing_test` / `nexus_billing_przedsionek` | `nexus_billing`, `nexus_billing_test`, `nexus_billing_przedsionek` | 9230 / 9231 | webhooki Stripe 9232 | 9235 / 9236 | 9237 / 9238 |
| 4 | `design` | `design` | `nexus-design` | — | — | — | zarezerwowane 9240–9249 | bez procesu (pakiety) | — | — |
| 5 | `witryna` | `website` | `nexus-website` | — | — | — | zarezerwowane 9250–9259 | bez procesu (pliki statyczne przez Caddy) | — | — |
| 6 | `migracja` | `migracja` | `nexus-platform` (`migrations/`) | — | — | — | zarezerwowane 9260–9269 | bez procesu (narzędzie `nexus-migracje` na koncie `nexus-platform`) | — | — |
| 7 | `mail` | `mail` | `nexus-mail` | `nexus-mail` (1107) / `nexus-mail-test` (1207) / `nexus-mail-przedsionek` (1307) | `nexus_mail` / `nexus_mail_test` / `nexus_mail_przedsionek` | `nexus_mail`, `nexus_mail_test`, `nexus_mail_przedsionek` | 9270 / 9271 | Stalwart HTTP 9272, `control-plane` (API publiczne) 9273, webmail wewn. 9274 | 9275 / 9276 | 9277 / 9278 |
| 8 | `one` | `one` | `nexus-one` | `nexus-one` (1108) / `nexus-one-test` (1208) / `nexus-one-przedsionek` (1308) | `nexus_one` / `nexus_one_test` / `nexus_one_przedsionek` | `nexus_one`, `nexus_one_test`, `nexus_one_przedsionek` | 9280 / 9281 | serwer Sync i aktualizacji 9282 / 9283 | 9285 / 9286 | 9287 / 9288 |
| 9 | `cloud` | `cloud` | `nexus-cloud` | `nexus-cloud` (1109) / `nexus-cloud-test` (1209) / `nexus-cloud-przedsionek` (1309) | `nexus_cloud` / `nexus_cloud_test` / `nexus_cloud_przedsionek` | `nexus_cloud`, `nexus_cloud_test`, `nexus_cloud_przedsionek` | 9290 / 9291 | Nextcloud 9292 | 9295 / 9296 | 9297 / 9298 |
| 10 | `photos` | `photos` | `nexus-photos` | `nexus-photos` (1110) / `nexus-photos-test` (1210) / `nexus-photos-przedsionek` (1310) | `nexus_photos` / `nexus_photos_test` / `nexus_photos_przedsionek` | `nexus_photos`, `nexus_photos_test`, `nexus_photos_przedsionek` | 9300 / 9301 | — | 9305 / 9306 | 9307 / 9308 |
| 11 | `calendar` | `calendar` | `nexus-calendar` | `nexus-calendar` (1111) / `nexus-calendar-test` (1211) / `nexus-calendar-przedsionek` (1311) | `nexus_calendar` / `nexus_calendar_test` / `nexus_calendar_przedsionek` | `nexus_calendar`, `nexus_calendar_test`, `nexus_calendar_przedsionek` | 9310 / 9311 | `worker` 9312 / 9313 | 9315 / 9316 | 9317 / 9318 |
| 12 | `contacts` | `contacts` | `nexus-contacts` | `nexus-contacts` (1112) / `nexus-contacts-test` (1212) / `nexus-contacts-przedsionek` (1312) | `nexus_contacts` / `nexus_contacts_test` / `nexus_contacts_przedsionek` | `nexus_contacts`, `nexus_contacts_test`, `nexus_contacts_przedsionek` | 9320 / 9321 | `worker` 9322 / 9323 | 9325 / 9326 | 9327 / 9328 |
| 13 | `password` | `password` | `nexus-password` | `nexus-password` (1113) / `nexus-password-test` (1213) / `nexus-password-przedsionek` (1313) | `nexus_password` / `nexus_password_test` / `nexus_password_przedsionek` | `nexus_password`, `nexus_password_test`, `nexus_password_przedsionek` | 9330 / 9331 | `nexus-password-breach` 9332 | 9335 / 9336 | 9337 / 9338 |
| 14 | `wallet` | `wallet` | `nexus-wallet` | `nexus-wallet` (1114) / `nexus-wallet-test` (1214) / `nexus-wallet-przedsionek` (1314) | `nexus_wallet` / `nexus_wallet_test` / `nexus_wallet_przedsionek` | `nexus_wallet`, `nexus_wallet_test`, `nexus_wallet_przedsionek` | 9340 / 9341 | — | 9345 / 9346 | 9347 / 9348 |
| 15 | `chat` | `chat` | `nexus-chat` | `nexus-chat` (1115) / `nexus-chat-test` (1215) / `nexus-chat-przedsionek` (1315) | `nexus_chat` / `nexus_chat_test` / `nexus_chat_przedsionek` | `nexus_chat`, `nexus_chat_test`, `nexus_chat_przedsionek` | 9350 / 9351 | instancja `@2` 9352 / 9353 | 9355 / 9356 | 9357 / 9358 |
| 16 | `search` | `search` | `nexus-search` | `nexus-search` (1116) / `nexus-search-test` (1216) / `nexus-search-przedsionek` (1316) | `nexus_search` / `nexus_search_test` / `nexus_search_przedsionek` | `nexus_search`, `nexus_search_test`, `nexus_search_przedsionek` | 9360 / 9361 | `indexer` 9362 | 9365 / 9366 | 9367 / 9368 |
| 17 | `agent-nexus` | `agent` | `nexus-agent` | `nexus-agent` (1117) / `nexus-agent-test` (1217) / `nexus-agent-przedsionek` (1317) | `nexus_agent` / `nexus_agent_test` / `nexus_agent_przedsionek` | `nexus_agent`, `nexus_agent_test`, `nexus_agent_przedsionek` | 9370 / 9371 | `worker` — / 9373 | 9375 / 9376 | 9377 / 9378 |
| 18 | `ai` | `ai` | `nexus-ai` | `nexus-ai` (1118) / `nexus-ai-test` (1218) / `nexus-ai-przedsionek` (1318) | `nexus_ai` / `nexus_ai_test` / `nexus_ai_przedsionek` | `nexus_ai`, `nexus_ai_test`, `nexus_ai_przedsionek` | 9380 / 9381 | — | 9385 / 9386 | 9387 / 9388 |
| 19 | `memory` | `memory` | `nexus-memory` | `nexus-memory` (1119) / `nexus-memory-test` (1219) / `nexus-memory-przedsionek` (1319) | `nexus_memory` / `nexus_memory_test` / `nexus_memory_przedsionek` | `nexus_memory`, `nexus_memory_test`, `nexus_memory_przedsionek` | 9390 / 9391 | `worker` — / 9393 | 9395 / 9396 | 9397 / 9398 |
| 20 | `workspace` | `workspace` | `nexus-workspace` | `nexus-workspace` (1120) / `nexus-workspace-test` (1220) / `nexus-workspace-przedsionek` (1320) | `nexus_workspace` / `nexus_workspace_test` / `nexus_workspace_przedsionek` | `nexus_workspace`, `nexus_workspace_test`, `nexus_workspace_przedsionek` | 9400 / 9401 | `events` — / 9403; `terminal` 9402 / 9404 | 9405 / 9406 | 9407 / 9408 |
| 21 | `builder` | `builder` | `nexus-builder` | `nexus-builder` (1121) / `nexus-builder-test` (1221) / `nexus-builder-przedsionek` (1321) | `nexus_builder` / `nexus_builder_test` / `nexus_builder_przedsionek` | `nexus_builder`, `nexus_builder_test`, `nexus_builder_przedsionek` | 9410 / 9411 | `worker` — / 9413; `hosting` 9412 / 9414 | 9415 / 9416 | 9417 / 9418 |
| 22 | `studio` | `studio` | `nexus-studio` | `nexus-studio` (1122) / `nexus-studio-test` (1222) / `nexus-studio-przedsionek` (1322) | `nexus_studio` / `nexus_studio_test` / `nexus_studio_przedsionek` | `nexus_studio`, `nexus_studio_test`, `nexus_studio_przedsionek` | 9420 / 9421 | — | 9425 / 9426 | 9427 / 9428 |
| 23 | `video` | `video` | `nexus-video` | `nexus-video` (1123) / `nexus-video-test` (1223) / `nexus-video-przedsionek` (1323) | `nexus_video` / `nexus_video_test` / `nexus_video_przedsionek` | `nexus_video`, `nexus_video_test`, `nexus_video_przedsionek` | 9430 / 9431 | — | 9435 / 9436 | 9437 / 9438 |
| 24 | `audio` | `audio` | `nexus-audio` | `nexus-audio` (1124) / `nexus-audio-test` (1224) / `nexus-audio-przedsionek` (1324) | `nexus_audio` / `nexus_audio_test` / `nexus_audio_przedsionek` | `nexus_audio`, `nexus_audio_test`, `nexus_audio_przedsionek` | 9440 / 9441 | — | 9445 / 9446 | 9447 / 9448 |
| 25 | `agents` | `agents` | `nexus-agents` | `nexus-agents` (1125) / `nexus-agents-test` (1225) / `nexus-agents-przedsionek` (1325) | `nexus_agents` / `nexus_agents_test` / `nexus_agents_przedsionek` | `nexus_agents`, `nexus_agents_test`, `nexus_agents_przedsionek` | 9450 / 9451 | `scheduler` — / 9453; `triggers` — / 9454 | 9455 / 9456 | 9457 / 9458 |

Procesy dodatkowe w przedsionkach dostają porty z puli 9460–9499 przydzielane w `nexus-platform/uslugi/skladniki.json` (krok „Miejsca dla aplikacji Free i usług Premium (19 składników), wyłącznie własne instancje Nexusa 2.0” planu platformy). Port `+9` każdego bloku jest rezerwą; `+4` używają wyłącznie składniki z trzecim portem procesów dodatkowych (`mail` — webmail wewn. 9274, `workspace`, `builder`, `agents`). Usługi wspólne poza blokami: PostgreSQL 5436 (produkcja), 5434 (przedsionki), 5435 (testy CI); Qdrant 6355/6356 i 6345/6346; LanguageTool `127.0.0.1:13010`; obserwowalność 13000–13008; Verdaccio 4873; indeks PEP 503 4874.

## Załącznik C. Macierz zależności składników od fundamentu

Oznaczenia: ● zależność obowiązkowa, ○ zależność częściowa (opis w nawiasie), — brak; „wł.” — składnik jest właścicielem elementu. Kolumny: 1 — OIDC (klient lub serwer zasobów, załącznik „Tokeny użytkownika i oświadczenia planu”); 2 — klient usługi `client_credentials` (załącznik „Uwierzytelnianie między usługami”); 3 — tokeny delegowane RFC 8693 (● żąda wymiany, ○ przyjmuje token delegowany); 4 — BFF i trasy powłoki (rozdział „Ustalenia”, załącznik „Rejestr aplikacji”); 5 — uprawnienia `nexus-entitlements`; 6 — kredyty (rezerwacje i obciążenia); 7 — licznik przestrzeni `storage.bytes` (● składowa, ○ rezerwacja albo zapis do Cloud); 8 — system projektowy i powłoka (`nexus-design`); 9 — platforma i potok (`nexus-platform`); 10 — szyna zdarzeń i kontrakt aplikacji Free (`solutions/04-r04.md`); 11 — usunięcie konta i eksport (odbiorca w `deletion_consumers`, część eksportu); 12 — migracja danych w oknie przełączenia: okno pierwsze („tożsamość, płatności i profil Home”), okno drugie („poczta, kalendarze i MX `nexus.mail.pl`”) albo okno trzecie („chmura, AI, strony i witryna”).

| Składnik | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `home` | ● klient poufny | ● | — | ● (gospodarz powłoki) | ● | ○ (ekran planu) | ○ (strona przestrzeni) | ● (właściciel treści panelu) | ● | ● szyna, punkt `home.dashboard.agent` | ● | ○ ustawienia (`migracja.23`, okno pierwsze) |
| `tozsamosc` | wł. | ● | wł. (wystawca wymiany) | ○ (`/zaloguj` w `nexus-home`) | ● | — | — | ○ (ekrany logowania) | ● | ● szyna | wł. (koordynator) | ● konta, sesje, klucze (okno pierwsze) |
| `platforma` | ● (panel operatora) | ● | — | ● (moduł panelu w powłoce) | — | — | — | ● | wł. | wł. (instancje szyny, pakiety) | ● (moduł `support`) | ● (narzędzie `nexus-migracje`) |
| `platnosci` | ● | ● | — | ○ (ekrany w Nexus Home) | wł. | wł. | wł. (licznik) | ○ | ● | ● szyna | ● (anonimizacja klienta Stripe) | ● Stripe, plany (okno pierwsze) |
| `design` | — | — | — | wł. (powłoka, slot rozszerzeń) | — | — | — | wł. | ● | ○ (komponent slotu) | — | — |
| `witryna` | ○ (odnośniki logowania) | — | — | — | ○ (cennik z katalogu) | — | — | ● | ● | — | — | ● przełączenie 1:1 (O3) |
| `migracja` | — | ● | — | — | — | — | — | — | ● | — | — | wł. |
| `mail` | ● | ● | ○ | ● | ● limity | — | ● składowa `mail` | ● | ● | ● kontrakt Free | ● | ● poczta (O2) |
| `one` | ● | ● | ○ | ○ (przeglądarka natywna, WebUI) | ● | — | ○ (kopia profilu w Cloud) | ● | ● | ● kontrakt Free | ● | ○ dane Sync (okno pierwsze, `migracja.13`) |
| `cloud` | ● | ● | ○ | ● | ● limity | — | ● składowa `cloud`, kwota | ● | ● | ● kontrakt Free | ● | ● chmura (O3) |
| `photos` | ● | ● | ○ | ● | ● limity | — | ○ (zapis do Cloud) | ● | ● | ● kontrakt Free | ● | — |
| `calendar` | ● | ● | ○ | ● | ● limity | — | ○ (rezerwacja obrazu notatki) | ● | ● | ● kontrakt Free | ● | ● kalendarze i notatki (O2) |
| `contacts` | ● | ● | ○ | ● | ● limity | — | ○ (rezerwacja zdjęcia) | ● | ● | ● kontrakt Free | ● | ○ (w `migracja.09`, O2) |
| `password` | ● | ● | ○ (wyłącznie `explicit_ref`) | ● (BFF bez CORS) | ● | — | — | ● | ● | ● kontrakt Free | ● | — |
| `wallet` | ● | ● | ○ (wyłącznie `explicit_ref`) | ● | ● | — | ○ (PDF w Cloud) | ● | ● | ● kontrakt Free | ● | — |
| `chat` | ● | ● | ○ | ● | ● limity | — | ○ (załączniki w Cloud) | ● | ● | ● kontrakt Free | ● | — |
| `search` | ● | ● | ○ | ● | ● limity | — | — | ● | ● | ● kontrakt Free, grupa `search.indexer` | ● | — |
| `agent-nexus` | ● zakres Premium | ● | ● | ● (BFF Agenta dla punktów rozszerzeń) | ● Premium | ● | ○ (wyniki w Cloud) | ● | ● (+ piaskownica) | ● szyna, `extensions.json` | ● (+ `stop-runs`) | ● rozmowy i przebiegi (O3) |
| `ai` | ● zakres Premium | ● | ● | ● (+ proxy do Agenta i głosu) | ● Premium | ● | ○ | ● | ● | ● szyna | ● | ● (O3) |
| `memory` | ● zakres Premium | ● | ● | ● | ● Premium | ○ | — | ● | ● (+ Qdrant) | ● szyna, grupa `memory.indexer` | ● | ● wiedza (O3) |
| `workspace` | ● zakres Premium | ● | ● | ● | ● Premium | ● | ○ | ● | ● (+ piaskownica terminala) | ● szyna | ● | ● kod (O3) |
| `builder` | ● zakres Premium | ● | ● | ● | ● Premium | ● | ○ | ● | ● | ● szyna | ● | ● strony (O3) |
| `studio` | ● zakres Premium | ● | ● | ● | ● Premium | ● | ○ | ● | ● | ● szyna | ● | — |
| `video` | ● zakres Premium | ● | ● | ● | ● Premium | ● | ○ | ● | ● | ● szyna | ● | — |
| `audio` | ● zakres Premium | ● | ● | ● | ● Premium | ● | ○ | ● | ● | ● szyna | ● | — |
| `agents` | ● zakres Premium | ● | ● | ● | ● Premium | ● | ○ | ● | ● | ● szyna, grupy `agents.triggers`, `agents.events` | ● (+ `stop-runs`) | ● automatyzacje (O3) |

## Załącznik D. Mapa błędów audytu 06 na składniki i kroki

Źródło: `materialy/audyt/06-audyt-2026-10-03/AUDYT.md` i `PLAN-NAPRAWY.md` (numeracja kart 01–62; zapis `06/§k.m` w plikach oznacza punkt m rozdziału k audytu). Naprawa wchodzi do nowego repozytorium jako kryterium kroku: test regresji z łatki przeniesiony i zielony w kontroli jakości albo kontrola `doctor`. Kroki planu platformy od „Serwer Caddy i diagnostyka” do „Porządek” oraz „Naprawy audytu 06 w obecnym potoku `danaco-nexus`” naprawiają błędy na obecnym systemie przed wydzieleniem.

| Nr | Waga | Błąd (skrót) | Składnik docelowy | Krok z kryterium |
|---|---|---|---|---|
| 01 | ŚREDNI | czas odpowiedzi logowania zdradza istnienie konta | `tozsamosc` | „Naprawy audytu 06 — 7 błędów logowania i sesji” (`tozsamosc`) |
| 02 | ŚREDNI | ograniczenie prób logowania tylko po adresie IP | `tozsamosc` | „Naprawy audytu 06 — 7 błędów logowania i sesji” (`tozsamosc`) |
| 03 | ŚREDNI | zmiana hasła nie unieważnia kluczy urządzeń | `tozsamosc` | „Naprawy audytu 06 — 7 błędów logowania i sesji” (`tozsamosc`; decyzja „Cofanie kluczy urządzeń przy zmianie hasła”) |
| 04 | NISKI | odzyskiwanie hasła zdradza istnienie konta | `tozsamosc` | „Naprawy audytu 06 — 7 błędów logowania i sesji” (`tozsamosc`) |
| 05 | NISKI | słownik licznika logowań bez ograniczeń | `tozsamosc` | „Naprawy audytu 06 — 7 błędów logowania i sesji” (`tozsamosc`) |
| 06 | ŚREDNI | usunięcie konta kasuje rekord przed danymi | `tozsamosc` | „Naprawy audytu 06 — 7 błędów logowania i sesji” oraz „Procedura usunięcia konta” (`tozsamosc`) |
| 07 | NISKI | `/api/auth/me` dla konta bez rekordu portalu | `tozsamosc` | „Naprawy audytu 06 — 7 błędów logowania i sesji” (`tozsamosc`) |
| 08 | NISKI | usunięcie konta bez zatrzymania przebiegów | `tozsamosc`, `agent-nexus`, `agents` | „Procedura usunięcia konta” (`tozsamosc`, `stop-runs`) oraz „Kontrakt prywatności” (`agent-nexus`) |
| 09 | ŚREDNI | miniatury usuniętych plików zostają | `cloud` | „API plików `/api/cloud/v1`” (`cloud`) |
| 10 | ŚREDNI | usunięty plik zostaje w bazie wiedzy | `memory` | „API `projects`, `items`, `sources`; proces roboczy indeksowania” (`memory`) |
| 11 | NISKI | zapis treści pliku przed zatwierdzeniem w bazie | `cloud` | „API plików `/api/cloud/v1`” (`cloud`) |
| 12 | NISKI | edycja obrazu bez zmiany rozszerzenia | `studio` | „Rendery” (`studio`) |
| 13 | KRYTYCZNY | diagnostyka serwera publicznie pod adresem Sync | `platforma`, `one` | „Serwer Caddy i diagnostyka” (`platforma`) oraz „Jednostki, konto i porty na platformie” (`one`) |
| 14 | WYSOKI | usuwanie danych Sync trafia do złej usługi | `one`, `tozsamosc` | „Cykl życia konta” (`one`) oraz „Procedura usunięcia konta” (`tozsamosc`) |
| 15 | ŚREDNI | usuwanie danych Sync porzucane po 40 próbach | `one` | „Cykl życia konta” (`one`) |
| 16 | WYSOKI | kontrola cykliczna i raport marży niezainstalowane | `platforma`, `platnosci` | „Kontrola cykliczna i raport marży” (`platforma`) oraz „Faktury, VAT, lejek i raport marży” (`platnosci`) |
| 17 | WYSOKI | proces roboczy bez limitów i utwardzenia | `platforma` | „Limity i utwardzenie usług” (`platforma`) |
| 18 | WYSOKI | Qdrant bez klucza, wspólny dla środowisk | `platforma`, `memory` | „Klucz Qdranta” i „Qdrant przedsionków 6345 i tokeny” (`platforma`) oraz „Warstwa wektorowa” (`memory`) |
| 19 | WYSOKI | przedsionek bez izolacji od produkcji | `platforma` | „Izolacja przedsionka i role PostgreSQL” oraz „Klaster PostgreSQL przedsionka 5434 i role per składnik” (`platforma`) |
| 20 | WYSOKI | CI na `main` czerwone, kontrola jakości po 2 testach | `platforma` | „Naprawy audytu 06 w obecnym potoku `danaco-nexus`” oraz „Wspólna kontrola jakości `nexus-wydania kontrola` z profilami, uruchamiana na serwerze” (`platforma`) |
| 21 | WYSOKI | konto `nexus-one-sync` w grupie `danaco-nexus` | `platforma`, `one` | „Izolacja przedsionka i role PostgreSQL” (`platforma`) oraz „Jednostki, konto i porty na platformie” (`one`) |
| 22 | ŚREDNI | promocja bez obserwacji i logowania w dymie | `platforma` | „Naprawy audytu 06 w obecnym potoku `danaco-nexus`” oraz „Promocja do produkcji wewnętrznej, PR `ekosystem aktualizuj` do `nexus-home`” (`platforma`) |
| 23 | ŚREDNI | jednostki poczty bez kontroli certyfikatu | `platforma`, `mail` | „Jednostki poczty” (`platforma`) |
| 24 | NISKI | pobieranie Qdranta i FrankenPHP bez sum | `platforma` | „Sumy SHA-256 w instalacji” (`platforma`) |
| 25 | NISKI | klucz Stripe zapisywany bez `umask 077` | `platnosci`, `platforma` | „Sekrety” (`platnosci`) oraz „Sekrety” (`platforma`) |
| 26 | ŚREDNI | blokada promocji zwalniana przed dymem | `platforma` | „Naprawy audytu 06 w obecnym potoku `danaco-nexus`” oraz „Promocja do produkcji wewnętrznej, PR `ekosystem aktualizuj` do `nexus-home`” (`platforma`) |
| 27 | NISKI | LanguageTool kończy restart stanem `failed` | `platforma` | „Limity i utwardzenie usług” (`platforma`) |
| 28 | NISKI | brak limitów pamięci w pozostałych usługach | `platforma` | „Limity i utwardzenie usług” oraz „Miejsca dla aplikacji Free i usług Premium (19 składników), wyłącznie własne instancje Nexusa 2.0” (`platforma`) |
| 29 | NISKI | Caddy ponawia certyfikaty nazw bez DNS | `platforma` | „Caddy: nazwy bez DNS i nagłówki” (`platforma`) |
| 30 | NISKI | narośl w repozytorium roboczym | `platforma` | „Porządek” (`platforma`) |
| 31 | NISKI | CI bez części skryptów, inny Python | `platforma` | „Naprawy audytu 06 w obecnym potoku `danaco-nexus`” (`platforma`) |
| 32 | NISKI | przestarzałe `gitleaks detect`, katalogi tymczasowe | `platforma` | „Naprawy audytu 06 w obecnym potoku `danaco-nexus`” (`platforma`) |
| 33 | NISKI | nagłówki bezpieczeństwa `nexus.mail.pl` | `platforma`, `mail` | „Caddy: nazwy bez DNS i nagłówki” (`platforma`) oraz „Bezpieczeństwo poczty” (`mail`) |
| 34 | NISKI | jednostka SEO uruchamia kod z drzewa roboczego | `platforma`, `witryna` | „Porządek” (`platforma`) |
| 35 | NISKI | `.env.example` niezgodny z konfiguracją | `platforma` | „Porządek” (`platforma`) |
| 36 | KRYTYCZNY | `.git` w trybie Kod zapisywalny dla agenta | `agent-nexus`, `workspace` | „Izolacja trybu Kod i przeglądarki” (`agent-nexus`) oraz „Sesje kodu” (`workspace`) |
| 37 | KRYTYCZNY | git poza piaskownicą na repozytorium agenta | `agent-nexus`, `workspace` | „Izolacja trybu Kod i przeglądarki” (`agent-nexus`) oraz „Sesje kodu” (`workspace`) |
| 38 | WYSOKI | przeglądarka agenta poza piaskownicą | `agent-nexus`, `agents` | „Izolacja trybu Kod i przeglądarki” (`agent-nexus`) oraz „Agent przeglądarki po stronie serwera” (`agents`) |
| 39 | WYSOKI | most MCP bez limitu połączeń | `agent-nexus` | „Jednostki przejściowe przebiegów i zadań” (`agent-nexus`) |
| 40 | WYSOKI | błąd bazy w `_watch_cancel` | `agent-nexus` | „Naprawy procesu roboczego z audytu 06” (`agent-nexus`) |
| 41 | WYSOKI | wyjątek w `execute` zostawia `running` | `agent-nexus` | „Naprawy procesu roboczego z audytu 06” (`agent-nexus`) |
| 42 | ŚREDNI | `worker_id` z `hostname:pid` | `agent-nexus` | „Naprawy procesu roboczego z audytu 06” (`agent-nexus`) |
| 43 | ŚREDNI | ponowne naliczanie kosztu po wznowieniu | `agent-nexus` | „Rozliczenie” (`agent-nexus`) |
| 44 | ŚREDNI | wznowienie bez zapisu sesji CLI gubi treść | `agent-nexus` | „Naprawy procesu roboczego z audytu 06” (`agent-nexus`) |
| 45 | NISKI | błąd przed startem CLI zostawia most MCP | `agent-nexus` | „Naprawy procesu roboczego z audytu 06” (`agent-nexus`) |
| 46 | NISKI | błędny wpis rejestru programów zatrzymuje przebiegi | `agent-nexus` | „Naprawy procesu roboczego z audytu 06” (`agent-nexus`) |
| 47 | NISKI | `research/web.py` nie blokuje adresów serwera | `ai`, `agent-nexus` | „Tryb badawczy” (`ai`; proxy sieci `nexus-agent`) |
| 48 | ŚREDNI | treść wyjątków narzędzi do modelu i na ekran | `agent-nexus` | „Rejestr narzędzi z pakietów składników” (`agent-nexus`) |
| 49 | NISKI | wyścig pobierania zadań | `agent-nexus` | „Naprawy procesu roboczego z audytu 06” (`agent-nexus`) |
| 50 | NISKI | zbyt szerokie wzorce limitu konta Claude | `agent-nexus` | „Dostęp do modeli przez Claude Agent SDK z kluczem API” (`agent-nexus`) |
| 51 | NISKI | usuwanie katalogu zadania blokuje pętlę | `agent-nexus` | „Naprawy procesu roboczego z audytu 06” (`agent-nexus`) |
| 52 | NISKI | limit zadań twórczych blokuje wszystkie konta | `agent-nexus`, `studio`, `video`, `audio` | „Zadania w tle” (`agent-nexus`; limit per konto) |
| 53 | NISKI | pozycja w kolejce bez blokady rozmowy | `agent-nexus` | „Naprawy procesu roboczego z audytu 06” (`agent-nexus`) |
| 54 | ŚREDNI | tłumacz przekazuje tekst w argumencie | `ai` | „Zadania w tle `/api/ai/v1/jobs`” (`ai`) |
| 55 | NISKI | kontrola limitu czasu czyta cudzą konfigurację | `platforma` | „`doctor/`: kontrole platformy” (`platforma`) |
| 56 | WYSOKI | moduły Obrazy, Tłumacz, Wycinanie bez kredytów | `agent-nexus`, `ai`, `studio` | „Rozliczenie” (`agent-nexus`), „Wycinanie” (`ai`) oraz „Limity i zużycie” (`studio`) |
| 57 | ŚREDNI | pliki wynikowe agenta poza limitem przestrzeni | `agent-nexus`, `cloud` | „Zadania w tle” (`agent-nexus`) oraz „Kwota dynamiczna Nextclouda” (`cloud`) |
| 58 | ŚREDNI | szybka akcja rozszerzenia bez limitu równoległości | `agent-nexus` | „Rejestracja działań Agenta dla deklaracji aplikacji Free i Nexus Home” (`agent-nexus`) |
| 59 | NISKI | plik wynikowy zostaje bez rekordu | `agent-nexus` | „Zadania w tle” (`agent-nexus`) |
| 60 | NISKI | domyślny właściciel otwiera dostęp | `agent-nexus`, `memory` | „Uwierzytelnienie OIDC” (`agent-nexus`) oraz „API `projects`, `items`, `sources`; proces roboczy indeksowania” (`memory`) |
| 61 | NISKI | kontrola serwera poczty sprawdza inny DNS | `mail` | „Bezpieczeństwo poczty” (`mail`) |
| 62 | NISKI | zależności npm z podatnościami | `platforma` (kontrola jakości) i każde repozytorium | „Naprawy audytu 06 w obecnym potoku `danaco-nexus`” oraz „Wspólna kontrola jakości `nexus-wydania kontrola` z profilami, uruchamiana na serwerze” (`platforma`; osv-scanner w kontroli jakości) |

Podział według składnika głównego: fundament 31 (`tozsamosc` 8, `platforma` 22, `platnosci` 1), aplikacje Free 5 (`cloud` 2, `one` 2, `mail` 1), usługi Premium 26 (`agent-nexus` 22, `ai` 2, `memory` 1, `studio` 1). Krytyczne: diagnostyka serwera publicznie pod adresem Sync (`platforma`, `one`) oraz `.git` w trybie Kod zapisywalny dla agenta i git poza piaskownicą (`agent-nexus`, `workspace`).

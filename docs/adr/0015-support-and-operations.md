<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0015-support-and-operations.md -->
<!-- Responsibility:   Documents 0015-support-and-operations.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Wsparcie i eksploatacja

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Temat | Centrum pomocy, zgłoszenia, strona stanu usług, runbooki na aplikację, panel operatora, powiadomienia o awariach, kopie zapasowe |
| Warstwa | fundament (`platforma`, moduły `support`, `status`, `help`) i wszystkie aplikacje (runbooki, pomoc) |
| Repozytorium wykonawcze | `nexus-platform` (moduły `support`, `status`, `help`; polecenia `runbook-kontrola`, `pomoc-kontrola`); treść pomocy i runbooki w repozytoriach składników |
| Podstawa | `docs/architecture/product-vision.md`; `docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”; `docs/architecture/overview.md` (rozdziały „Wspólne usługi platformy i topologia”, „Cykl życia konta”, „Kontrakty wspólne”); `docs/architecture/platform.md` (rozdziały od „Tabela docelowa: 26 składników” do „Caddy: jedno źródło konfiguracji”, od „Panel operatora: model RBAC” do „Zdarzenia publikowane przez platformę”, „Model danych (baza `nexus_platform`)”); plan wykonawczy `platform` (poza repozytorium) (kroki od „`doctor/`” do „Przeniesienie funkcji poczty z `nexus-mail-admin`”, „Zimny start i próbny restart całości”, „Dostęp do panelu operatora”); `docs/architecture/website.md` (rozdziały „Formularz kontaktowy → moduł `support` (styk z rozwiązaniem „Wsparcie i eksploatacja”)” i „Centrum pomocy — miejsce i kontrakt treści (rozwiązanie „Wsparcie i eksploatacja”)”); `docs/architecture/ecosystem-structure.md` (rozdziały „Usługi wspólne widziane przez użytkownika”, „Naczynia połączone — przepływy między aplikacjami”, „Adresy i domeny”); opracowanie robocze|
| Data | 2026-10-04 |
| Stan | rozwiązanie gotowe do wdrożenia; sprawy oznaczone „decyzja właściciela” pozostają otwarte z rekomendacją |

Hierarchia źródeł przy sprzeczności: `docs/architecture/product-vision.md` — rozstrzygnięcia wiążące 2026-10-04 — `docs/architecture/overview.md` — `architektura-<id>.md` — ten dokument. Nazwy wycofane wymienia wyłącznie `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu”.

## Spis treści

1. Stan wyjściowy
2. Decyzje projektowe
3. Architektura rozwiązania
4. Centrum pomocy
5. Zgłoszenia
6. Strona stanu usług
7. Panel operatora — moduły wsparcia i eksploatacji
8. Powiadomienia o awariach i dyżur
9. Kopie zapasowe
10. Runbooki: wzór, kontrakt gotowości, runbooki wspólne i aplikacji
11. Interfejsy
12. Model danych
13. Zdarzenia
14. Kroki wdrożenia
15. Wpływ na składniki
16. Ryzyka
17. Sprawy do decyzji właściciela
18. Niezgodności w plikach końcowych do poprawy

---

## 1. Stan wyjściowy

Ścieżki sprawdzone 2026-10-04 (wyłącznie odczyt).

| Element | Dziś (ścieżka) | Co przechodzi do Nexus 2.0 |
|---|---|---|
| Formularz kontaktowy | `nexus-ai/backend/nexus/api/modules/portal.py:345` (`POST /api/portal/kontakt`, pole-pułapka, limit żądań `_limit(request, "kontakt", …)`), model `portal_messages` (`models/portal.py`), `portal/zgloszenia.py` (`KATEGORIE` w. 37, `po_zgloszeniu` w. 53 — wiadomość do zespołu i potwierdzenie bez treści nadawcy, `usun_obsluzone` w. 95); w produkcji 0 wierszy | logika walidacji, pole-pułapka, limit, potwierdzenie bez treści i retencja — moduł `support` w `nexus-platform`; tabela — `support_tickets` (migracja jest przemianowaniem) |
| Treści portalu | `portal/materialy.py`, `portal/tresc.py`, `portal/repozytorium.py`, `models/portal.py` (`RODZAJE`: `blog`, `wiedza`, `dokumentacja`, `strona`); 33 pozycje w produkcji; eksport `wersja: 1` do witryny `danaco-nexus-pl` | redakcja wiedzy, bloga i stron — moduł `help`; 9 pozycji `dokumentacja` — `docs/pomoc/` repozytoriów; eksport `wersja: 2` (kontrakt `docs/architecture/website.md` 7.5) |
| Skrzynka obsługi | `support@danaco-nexus.pl` w katalogu wewnętrznym Stalwarta (`nexus-ai/deploy/poczta/README.md`) | trzecie wejście zgłoszeń (import JMAP) i adres nadawcy odpowiedzi |
| Kontrola gotowości | `nexus-ai/backend/nexus/doctor.py`, pakiet `kontrole/` (kształt `Check`, rodzaje lekka/ciężka), timer `danaco-nexus-kontrola` z `OnFailure=danaco-powiadom@%n.service` | `nexus_platform.doctor` (krok „`doctor/`” planu `platforma`); to rozwiązanie dokłada test kontraktu gotowości i czyta wynik dla strony stanu |
| Powiadomienia o awarii | `nexus-ai/deploy/serwer/danaco-powiadom` (sendmail przez msmtp na alias `root`, najwyżej 1 wiadomość na jednostkę na 60 min, zmienne próbne `DANACO_POWIADOM_DO`, `DANACO_POWIADOM_MSMTP`), `POWIADOMIENIA.md` | bez zmian jako poziom 1 alarmów; szablon `danaco-powiadom@.service` w `nexus-platform/uslugi/szablony` |
| Zimny start, sekrety | `deploy/serwer/ZIMNY-START.md`, `ROTACJA-SEKRETOW.md`, `po-starcie.sh` | wzór sekcji runbooka; `nexus-platform serwer sekrety rotuj` (`docs/architecture/platform.md`, rozdział „Sekrety: miejsca i rotacja”) |
| Cofnięcie wydania | `deploy/wydania/cofnij.sh`, `uklad.sh` (`ILE_POPRZEDNICH=5`) | `nexus-wydania ekosystem cofnij` z `rollback_floor` (krok „Promocja publiczna i cofnięcie” planu `platforma`) |
| Kopie | `backend/nexus/kontrole/kopia.py` — mechanizm kopii usunięty przez właściciela, kontrola zwraca ostrzeżenie `BEZ_KOPII`; `nexus-mail-infra/backup/{backup.sh,restore.sh,README.md}` (RPO 1 h, RTO 30 min) — stos deweloperski | zasada rozdziału „Kopie zapasowe”: tylko automatyzacja zatwierdzona przez właściciela; skrypty Nexus Mail wyłącznie jako wzorzec dla niej |
| Panel operatora | `nexus-mail/nexus-mail-admin/packages/rbac/src/rbac.ts` (`ROLES = ['owner','admin','helpdesk','auditor']`), `rbac.test.ts` | RBAC w `nexus-platform/operator/api/rbac.py` (krok „Panel operatora — API” planu `platforma`); to rozwiązanie dokłada operacje i widoki |
| Monitoring | `nexus-mail-infra/compose/observability/alerts.yml`, `blackbox.yml` | Prometheus 13000, Alertmanager 13001, blackbox 13007 (krok „Obserwowalność (wpięcie)” planu `platforma`); to rozwiązanie czyta wynik sond |
| Stan portalu | `GET /api/portal/stan` (`portal.py:971`) | nie jest stroną stanu; wygasa z portalem |

Braki: nie ma strony stanu usług, kolejki zgłoszeń ze statusami i terminami, runbooków per aplikacja ani centrum pomocy dla wielu aplikacji; kopii zapasowych nie ma z decyzji właściciela.

---

## 2. Decyzje projektowe

| Nr | Decyzja | Uzasadnienie | Odrzucone warianty |
|---|---|---|---|
| Decyzja 1 | Wsparcie jest częścią składnika `platform` (`nexus-platform`): moduły `support` (zgłoszenia), `status` (strona stanu), `help` (redakcja i eksport treści). Bez nowego repozytorium i bez nowego identyfikatora składnika | lista 26 składników jest zamknięta (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”); panel operatora i `doctor` są już w `nexus-platform`; baza `nexus_platform` istnieje | osobne repozytorium `nexus-support` (27. składnik, nowy blok portów); zewnętrzny system pomocy (dane osobowe poza serwerem, drugi system kont) |
| D2 | Trasy według rozstrzygnięcia wiążącego „Prefiks tras”: publiczne `/api/platform/v1/support/…`, wewnętrzne `/api/platform/v1/internal/…`. Formularz witryny: `POST /api/platform/v1/support/kontakt` | prefiks `/api/<id>/v1/` z identyfikatorem składnika; `support` nie jest identyfikatorem składnika | — |
| Decyzja 3 | Publiczne trasy wsparcia obsługuje osobny proces `danaco-nexus-platform-support` na 127.0.0.1:<port> (HTTP) i 9223 (wewnętrzny: `/metrics`, trasy `internal`) — procesy dodatkowe `+2`, `+3` bloku `platform` | panel operatora (9220) zostaje wyłącznie lokalny (`docs/architecture/platform.md`, rozdział „Sieć prywatna i dostępność panelu operatora”, kontrola `panel tylko lokalnie`); awaria lub przeciążenie formularza publicznego nie dotyka panelu | trasa formularza w procesie panelu (wymagałaby publicznego bloku Caddy do procesu panelu) |
| Decyzja 4 | Zgłoszenie z Nexus Home przechodzi przez BFF: przeglądarka — `POST /api/home/v1/support/tickets` — `nexus-home` — `POST /api/platform/v1/internal/support/tickets` tokenem `nexus-home-service` | wzorzec BFF (`docs/architecture/overview.md`, rozdział „Ustalenia”: tokeny nigdy w przeglądarce, klient publiczny SPA niedopuszczony) | bezpośrednie wywołanie `nexus-platform` z przeglądarki tokenem użytkownika |
| Decyzja 5 | Centrum pomocy: artykuły pomocy w repozytoriach składników (`docs/pomoc/NN-adres.md`), wiedza, blog i strony w module `help`; eksport `tresci.json` `wersja: 2` składany w budowie głównej; witryna renderuje `/help`, `/wiedza`, `/blog` statycznie | artykuł zmienia się razem z funkcją (przegląd w PR aplikacji); wiedzę i blog redaguje się bez PR, jak dziś w panelu portalu; witryna nie ma bazy | całość w repozytoriach (redakcja bloga przez PR); baza pomocy w `nexus-website` (witryna statyczna) |
| Decyzja 6 | Strona stanu jako pliki statyczne generowane co minutę przez `platform-status` i podawane przez Caddy z dysku pod `status.danaco-nexus.pl` | działa, gdy API, bazy i aplikacje leżą; zero zależności od `nexus-home` | trasa API (pada razem z API); usługa zewnętrzna (wymaga zgody właściciela — rozdział „Sprawy do decyzji właściciela”) |
| Decyzja 7 | Źródła stanu: kontrakt gotowości (`GET /health/ready?rodzaj=lekka` na porcie usługi) i sondy blackbox; stan komponentu = najgorszy z dwóch po 2 zgodnych pomiarach | gotowość widzi zależności (baza, Valkey, magazyn prawdy), blackbox widzi drogę użytkownika (DNS, TLS, Caddy) | jedno źródło (fałszywe „działa” przy awarii serwera Caddy albo fałszywa „awaria” przy chwilowym błędzie) |
| Decyzja 8 | Runbook = jeden plik w każdym repozytorium w stałym wzorze (rozdział „Wzór runbooka”), ścieżka w `nexus-release.toml` (klucz `runbook`, domyślnie `docs/runbook.md`), sprawdzany poleceniem `nexus-platform runbook-kontrola` w kontroli jakości | runbook zmienia się razem z usługą; brak sekcji blokuje wydanie | wspólny dokument eksploatacji (rozjeżdża się z kodem) |
| Decyzja 9 | Kopie: sekcja „Odtworzenie z kopii” runbooka odwołuje się wyłącznie do automatyzacji zatwierdzonej przez właściciela; gdy jej nie ma, zawiera stwierdzenie braku i procedurę odbudowy bez kopii | decyzja właściciela; kopie doraźne są zakazane, także przed operacją nieodwracalną | zrzut przed operacją; przeniesienie `nexus-mail-infra/backup` bez decyzji |
| Decyzja 10 | Powiadomienia o awariach: `OnFailure=danaco-powiadom@%n.service` w każdej jednostce `danaco-nexus-*`, Alertmanager do tego samego adresata, zdarzenia `platform.*` do `notifier` dla operatorów | sprawdzony mechanizm z ograniczeniem częstotliwości; jedno centrum powiadomień | osobny system dyżurów (brak zespołu dyżurnego) |
| Decyzja 11 | Import `support@` przez JMAP Stalwarta z pętli zwrotnej, kluczem konta usługowego `svc-support-import` ograniczonym do skrzynki `support` i `allowedIps` = `127.0.0.1`; śledzenie `Email/changes` co 60 s i przy JMAP push; zaimportowana wiadomość dostaje słowo kluczowe `$nexus-imported` (bez przenoszenia i usuwania) | protokół standardowy, ten sam serwer; klucz odwoływalny bez zmiany hasła skrzynki | IMAP IDLE (drugi klient pocztowy); przekierowanie na webhook (Sieve i parsowanie MIME w platformie); hasło skrzynki |
| Decyzja 12 | Moduł `support` jest odbiorcą usunięcia konta i częścią eksportu: na `identity.account.deleted` anonimizuje zgłoszenia konta i potwierdza `…/receipts/platform`; na `identity.account.export_requested` zapisuje część `…/parts/platform` | zgłoszenia zawierają dane osobowe powiązane z `sub` i adresem; rozstrzygnięcia wiążące „Usunięcie konta” i „Eksport danych” wymagają potwierdzenia od każdego składnika z danymi konta | platforma tylko jako dziennik audytu (dzisiejszy zapis `docs/architecture/platform.md`, rozdział „Bezpieczeństwo i RODO w skrócie” — poprawka w rozdziale „Stan ujednolicenia plików końcowych”) |
| Decyzja 13 | Wsparcie nie używa AI: żadnej klasyfikacji, streszczania ani podpowiedzi odpowiedzi modelem; profil kontroli jakości `free` obowiązuje `nexus-platform` | reguła „Free bez AI” (`docs/architecture/overview.md`, rozdział „Reguła „Free bez AI””) dotyczy warstwy 4 | automatyczna klasyfikacja zgłoszeń modelem |

---

## 3. Architektura rozwiązania

```mermaid
flowchart LR
  subgraph Klient
    W[Witryna danaco-nexus.pl<br/>/help, /contact]
    H[Nexus Home<br/>Pomoc, Zgłoś problem]
    S[status.danaco-nexus.pl]
    E[E-mail na support@]
  end
  subgraph nexus-platform
    SUP[danaco-nexus-platform-support<br/>127.0.0.1:<port> / 9223<br/>moduły support, help]
    PAN[danaco-nexus-platform<br/>panel operatora 127.0.0.1:<port>]
    GEN[platform-status<br/>generator strony stanu]
    SLA[platform-support-sla]
    IMP[danaco-nexus-platform-support-import<br/>JMAP Email/changes]
    DB[(nexus_platform)]
    DOC[nexus-doctor]
  end
  W -->|POST /api/platform/v1/support/kontakt| SUP
  H -->|BFF: /api/platform/v1/internal/support/tickets| SUP
  E --> STW[Stalwart nexus-mail] --> IMP --> DB
  SUP --> DB
  PAN --> DB
  GEN -->|GET /health/ready?rodzaj=lekka| SKL[26 składników]
  GEN -->|API Prometheusa 13000| PROM[blackbox, Prometheus]
  GEN --> S
  SLA --> DB
  SUP -->|event_outbox → nexus:events:platform| BUS[(Valkey szyny)]
  BUS --> NOT[notifier w nexus-home]
  ALM[Alertmanager 13001] -->|webhook 9223| SUP
  ALM -->|e-mail| ROOT[alias root → dyżur]
  DOC -->|OnFailure| POW[danaco-powiadom@] --> ROOT
```

### 3.1 Jednostki i porty (wpisy do `nexus-platform/uslugi/skladniki.json`, blok `platform` 9220–9229)

| Jednostka | Rola | Port | Uwagi |
|---|---|---|---|
| `platform` | panel operatora (API `/api/platform/v1/operator/*`, pliki panelu), dodatkowe trasy tego rozwiązania w panelu | 127.0.0.1:<port> / 9221 | istnieje w kroku „Panel operatora — API” planu `platforma`; to rozwiązanie dokłada moduły (rozdział „Panel operatora — moduły wsparcia i eksploatacji”) |
| `platform-support` | publiczny formularz, trasy wewnętrzne wsparcia, eksport pomocy, odbiornik webhooka Alertmanagera, konsument zdarzeń (`platform.support`) | 127.0.0.1:<port> (HTTP, `/health/live`, `/health/ready`), 9223 (wewnętrzny: `/metrics`, `/api/platform/v1/internal/*`) | nowa; konto `nexus-platform`; limity 512M / 1G / 256 |
| `platform-support-import` | import skrzynki `support@` (JMAP) | bez portu | jedna instancja, dzierżawa `pg_try_advisory_lock` |
| `platform-support-sla/.timer` | przypomnienia o terminach, zamykanie po 7 dniach, retencja | — | co 15 min |
| `platform-status/.timer` | generator strony stanu | — | co 1 min; zapis do `nexus-home/<srod>/dane/status/` |
| przedsionki | te same jednostki z przyrostkiem `-test` i `-przedsionek` | porty dodatkowe z puli 9460–9499 (przydział w rejestrze) | `docs/architecture/platform.md` 5.1.1 |

Kontrola `doctor` `timery obowiązkowe` dostaje dwa wpisy: `platform-status`, `platform-support-sla`.

### 3.2 Trasy Caddy (pole `caddy` wpisu `platform`, render `nexus-platform caddy renderuj`)

| Host | Ścieżka | Cel |
|---|---|---|
| `danaco-nexus.pl` (fragment hosta wspólnego, przed `website`) | `POST /api/platform/v1/support/kontakt` | 127.0.0.1:<port>, `request_body { max_size 32KB }` |
| `status.danaco-nexus.pl` | `/` | `file_server` z `…/produkcja/platform/dane/status/`, `Cache-Control: max-age=30`; `stan.json` z `Access-Control-Allow-Origin` dla pochodzeń z rejestru aplikacji (tylko `GET`, bez poświadczeń) |
| `status.test.danaco-nexus.pl` | jak wyżej dla środowiska `test` | z hasłem przedsionka |
| każdy | `/api/platform/v1/internal/*`, `/health/*` | `respond 404` |

Panel operatora nie dostaje bloku Caddy (etap 1: tunel SSH; etap 2: `operator.danaco-nexus.internal` — `docs/architecture/platform.md` 5.6).

---

## 4. Centrum pomocy

### 4.1 Źródło treści i publikacja

| Etap | Miejsce | Mechanizm |
|---|---|---|
| Pisanie — pomoc | `nexus-<id>/docs/pomoc/NN-adres.md` w każdym repozytorium z interfejsem; `nexus-home/docs/pomoc/` dla konta, płatności, Premium, powiadomień | nagłówek YAML: `tytul`, `aplikacja` (`<id>`, `konto`, `platnosci`), `kategoria` (4.2), `plan` (`free`/`premium`), `znaczniki`, `zajawka`, `seo.tytul`, `seo.opis`, `powiazane` (adresy); treść Markdown |
| Pisanie — wiedza, blog, strony | moduł `help` (panel operatora, operacje `help.content.*`) | przejęcie `portal_content` i logiki `portal/materialy.py`, `portal/tresc.py`; stany `szkic` — `opublikowany` |
| Kontrola | kontrola jakości repozytorium | `nexus-platform pomoc-kontrola docs/pomoc` (w `nexus_wydania`): obowiązkowe pola, unikalny `adres` w aplikacji, istniejące `powiazane`, brak terminów wewnętrznych (lista zakazana: nazwy jednostek, porty, ścieżki serwera, identyfikatory punktów rozszerzeń), LanguageTool 127.0.0.1:<port> |
| Zbiór | budowa główna (`nexus-wydania ekosystem zloz`, krok „Budowa główna” planu `platforma`) | `docs/pomoc/` z artefaktów przypiętych w `components.lock.json` + opublikowane pozycje `help` (`GET /api/platform/v1/internal/help/export`, klient `nexus-platform-pipeline-service`) — `tresci.json` `wersja: 2`; `id` artykułu pomocy = UUIDv5 z `<repozytorium>/<adres>` (stały między wydaniami); `id` wpisów bloga bez zmian (ciągłość Atom) |
| Publikacja | `nexus-website` | `narzedzia/pobierz-tresci.sh` — `wejscia/tresci.json`; strony `/help`, `/help/<aplikacja>`, `/help/<aplikacja>/<adres>`, `/wiedza`, `/blog`, `/problemy/<typ>` |
| Przebudowa po publikacji w `help` | `nexus-platform` | zdarzenie `platform.help_export.published` — budowa witryny i promocja ścieżką szybką tylko przy `content_only = true` (`docs/architecture/website.md` 7.5) |
| Wyszukiwanie | witryna; powłoka | witryna: indeks statyczny z eksportu (`/help/search`); powłoka: tytuły i adresy artykułów w katalogu ustawień i pomocy `nexus-search` (podpowiedzi „Pomoc: …”, bez AI) |
| W aplikacji | powłoka `@nexus/design-shell` | „Pomoc” w menu konta — `/help/<aplikacja bieżąca>`; komunikat błędu z `problem+json` linkuje do `danaco-nexus.pl/problemy/<typ>` |

Przekierowania: `/portal/dokumentacja/<adres>` — 301 na `/help/<aplikacja>/<adres>` w oknie przełączenia migracji: chmura, AI, strony i witryna (decyzja D2 `docs/architecture/website.md`); przydział 9 dzisiejszych pozycji dokumentacji: Nexus AI — `ai` (usługa Premium), pozostałe według treści w kroku „Treść: minimalny zestaw”.

### 4.2 Struktura per aplikacja

Każda aplikacja (Nexus Home, 10 Free, 9 Premium) ma te same kategorie; minimalny zestaw jest warunkiem budowy głównej dla produkcji publicznej (kontrola na `tresci.json`).

| Kategoria | Minimalne artykuły |
|---|---|
| Pierwsze kroki | co to jest i co dostajesz; pierwsze uruchomienie |
| Codzienne użycie | 2–4 najczęstsze czynności |
| Połączenia z innymi aplikacjami | przepływy od „Mail → Cloud: „Zapisz załącznik w Cloud”” do ostatniego przepływu dotyczące aplikacji (`docs/architecture/ecosystem-structure.md`, rozdział „Naczynia połączone — przepływy między aplikacjami”) |
| Konto, limity i prywatność | limit planu i skutek przekroczenia, gdzie są dane, usunięcie danych |
| Rozwiązywanie problemów | typowe kody `problem+json` aplikacji |
| Nexus Premium w tej aplikacji | co robi Agent Nexus w punktach rozszerzeń (`plan: premium`; aplikacje Free) |

| Aplikacja | Artykuły swoiste |
|---|---|
| Nexus Home | rejestracja, MFA i passkeys, urządzenia, eksport danych, usunięcie konta, zmiana planu, powiadomienia i ciche godziny, miejsce i limity planów |
| Nexus Mail | wybór adresu `@nexus.mail.pl`, programy pocztowe (IMAP/SMTP, autokonfiguracja), spam i kwarantanna, limity wysyłki, poczta przy pełnej przestrzeni |
| Nexus One | instalacja (deb, rpm, tar.xz, Windows), fraza synchronizacji i jej utrata, urządzenia, notatki w panelu bocznym |
| Nexus Cloud | programy Nextcloud i Login Flow v2, WebDAV, linki publiczne, kosz, przekroczenie miejsca planu |
| Nexus Photos | wysyłanie z telefonu, albumy, udostępnianie bez lokalizacji, dlaczego zdjęcia zajmują miejsce w Cloud |
| Nexus Calendar | CalDAV w telefonie, zaproszenia, zadania, notatki, odnośniki ICS |
| Nexus Contacts | CardDAV, import vCard i CSV, scalanie duplikatów |
| Nexus Password | fraza i kod odzyskiwania, import haseł, passkeys, „operator nie odzyska sejfu”, sprawdzanie wycieków |
| Nexus Wallet | faktury, metody płatności (zmiana w Nexus Home), przepustki, dlaczego Wallet nie przechowuje kart |
| Nexus Chat | zaproszenia, wyciszanie, blokowanie i zgłaszanie nadużyć, „czat nie jest szyfrowany end-to-end” |
| Nexus Search | wyszukiwanie we własnych danych, operatory, czego nie indeksuje (Password, Wallet, historia One), limit wyszukiwania w sieci |
| Usługi Premium (9) | kredyty i ich zużycie, zgody w Nexus Memory, co się dzieje po utracie Premium (90 dni tylko do odczytu) |

Strony `/problemy/<typ>`: to rozwiązanie dopisuje w `nexus-platform/contracts/problemy.json` pola `pomoc_tytul` i `pomoc_co_zrobic` dla każdego typu z katalogu (`docs/architecture/overview.md` 10.2), po polsku, bez danych technicznych.

---

## 5. Zgłoszenia

### 5.1 Wejścia i przebieg

| Wejście | Trasa / mechanizm | Tożsamość | Dane dołączane automatycznie |
|---|---|---|---|
| Formularz witryny `/contact` | `POST /api/platform/v1/support/kontakt` (kontrakt 11.1) | brak (`user_sub = null`) | `aplikacja`, `zrodlo` (adres strony) |
| Nexus Home: Pomoc — Zgłoś problem | przeglądarka — `POST /api/home/v1/support/tickets` (BFF) — `POST /api/platform/v1/internal/support/tickets` (`nexus-home-service`) | `sub` z sesji BFF | aplikacja, z której przyszedł, wersja składnika z `components.lock.json`, `request_id` ostatniego błędu w powłoce (bez treści danych) |
| E-mail na `support@danaco-nexus.pl` | import JMAP (decyzja „Import `support@` przez JMAP Stalwarta z pętli zwrotnej”) | adres nadawcy; dopasowanie do `sub` przez `GET /api/identity/v1/internal/accounts/lookup?email=` | `In-Reply-To` albo `[#<numer>]` w temacie dopisuje do istniejącego zgłoszenia |
| Zgłoszenie nadużycia w czacie | zdarzenie `chat.report.created` (grupa `platform.support`) | `subject` zdarzenia | odnośnik do `GET /api/chat/v1/internal/reports/{id}`; rozstrzygnięcie w `nexus-chat`, w zgłoszeniu tylko stan |

Przebieg: wejście — `support_tickets` (`status = nowe`) — kolejka w panelu — odpowiedź operatora (`JMAP EmailSubmission` z tożsamości `support@`, temat z `[#<numer>]`) — użytkownik dostaje e-mail i powiadomienie w aplikacji (`platform.support_ticket.answered`). Potwierdzenie przyjęcia nie powtarza treści nadawcy (jak dziś `po_zgloszeniu` — ochrona przed wysyłaniem cudzych treści z adresu Nexusa).

### 5.2 Reguły

| Element | Ustalenie |
|---|---|
| Kategorie | dzisiejsze `KATEGORIE` (`pytanie`, `zakres pracy`, `firma`, `płatności`, `błąd`, `inne`) + `awaria`, `konto i logowanie`, `bezpieczeństwo`, `nadużycie` |
| Statusy | `nowe` — `w_toku` — `oczekuje_na_uzytkownika` — `rozwiazane` — `zamkniete` (samoczynnie 7 dni po `rozwiazane`); `odrzucone` (spam) |
| Priorytet | `krytyczny` (awaria dla wielu użytkowników, bezpieczeństwo, utrata danych), `wysoki` (użytkownik nie może korzystać z aplikacji; `bezpieczeństwo` zawsze co najmniej `wysoki`), `normalny`, `niski` |
| Ochrona formularza | limit 5 żądań / 10 min na adres IP i 20 / dobę na adres e-mail (Valkey `nexus_platform`, klucz `platform:support:limit:*`), pole-pułapka `strona`, `X-Nexus-Request: 1` + `Origin`; przekroczenie — `429 zbyt-wiele-zadan` z `Retry-After` |
| Izolacja | użytkownik widzi wyłącznie własne zgłoszenia; cudze — `404 nie-znaleziono` |
| Dane w panelu | bez treści poczty, plików, haseł i rozmów użytkownika; zgłoszenie z czatu — wyłącznie kopia zgłoszonych wiadomości z `nexus-chat` |
| Retencja | treść zgłoszeń zamkniętych usuwana po 365 dniach (metadane zostają do statystyk); termin ostateczny ustala rozstrzygnięcie „Bezpieczeństwo i RODO ekosystemu Nexus” |
| Usunięcie konta | decyzja „Moduł `support` jest odbiorcą usunięcia konta i częścią eksportu”: anonimizacja `name`, `email`, `user_sub`, treści wiadomości użytkownika; potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/platform` |

### 5.3 Terminy odpowiedzi (rekomendacja; wartości ostateczne — decyzja właściciela „Terminy odpowiedzi i dyżur” (decyzja 39 / O-18))

| Priorytet | Pierwsza odpowiedź Free | Pierwsza odpowiedź Premium | Cel rozwiązania |
|---|---|---|---|
| krytyczny | 4 h w godzinach dyżuru | 2 h w godzinach dyżuru | obejście lub naprawa w 1 dzień roboczy; wpis na stronie stanu w 30 min od potwierdzenia |
| wysoki | 1 dzień roboczy | 8 h roboczych | 3 dni robocze |
| normalny | 3 dni robocze | 1 dzień roboczy | 10 dni roboczych |
| niski | 5 dni roboczych | 3 dni robocze | według planu prac |

Pomiar: `first_response_at − created_at` w godzinach z grafiku dyżurów. Plan zgłaszającego (do terminu) pobierany przy utworzeniu z `GET /api/billing/v1/entitlements/{sub}`. `platform-support-sla` co 15 min oznacza przekroczenie 80 % i 100 % (`platform.support_ticket.sla_breached`); przy 100 % dla `krytyczny` uruchamia też `danaco-powiadom`. Publikacja terminów w regulaminie dopiero po 30 dniach pomiaru.

---

## 6. Strona stanu usług

| Element | Ustalenie |
|---|---|
| Adres | `https://status.danaco-nexus.pl/` (`index.html`, `stan.json`, `historia.json` — 90 dni, `kanal.atom`) |
| Komponenty (15) | Nexus Home (logowanie i konto), Nexus Mail — webmail, Nexus Mail — doręczanie poczty, Nexus One — synchronizacja, Nexus One — aktualizacje, Nexus Cloud, Nexus Photos, Nexus Calendar, Nexus Contacts, Nexus Password, Nexus Wallet, Nexus Chat, Nexus Search, powiadomienia, Nexus Premium (Agent Nexus i usługi) |
| Stany | `działa`, `spowolnienie`, `częściowa awaria`, `awaria`, `prace serwisowe` |
| Źródło 1 | `GET /health/ready?rodzaj=lekka` na porcie usługi każdego procesu z `status_components.probe_sources`: `200` i wszystkie `ok` — `działa`; `200` z `ostrzezenie: true` — `częściowa awaria`; `503` albo brak odpowiedzi w 3 s — `awaria` |
| Źródło 2 | sondy blackbox (rozstrzygnięcie „Obserwowalność ekosystemu Nexus”) przez API Prometheusa `http://127.0.0.1:<port>/api/v1/query` (`probe_success`, `probe_duration_seconds`): HTTP 2xx adresów publicznych, `smtp_banner` 25/587, `tls_connect` 465/993 |
| Reguła | stan = najgorszy z dwóch źródeł; zmiana po 2 kolejnych zgodnych pomiarach (1/min); `spowolnienie`, gdy p95 sondy > 2 s przez 5 min (próg w `konfiguracja/status.toml`, nie w kodzie); aktywne `prace serwisowe` z panelu mają pierwszeństwo |
| Odwzorowanie (przykłady, produkcja) | „Nexus Mail — webmail”: `ready` 127.0.0.1:<port> i 9273 (control-plane) + sonda `https://mail.danaco-nexus.pl/`; „Nexus Mail — doręczanie poczty”: Stalwart 9272 `/health/live/ready` + `smtp_banner` + `tls_connect` 993; „Nexus One — synchronizacja”: 9282; „Nexus One — aktualizacje”: 9283; „Nexus Cloud”: 9290 + Nextcloud 9292 `status.php`; „Nexus Chat”: 9350 i 9352 — `częściowa awaria`, gdy działa jedna instancja; „powiadomienia”: `notifier` 9202, 9203; „Nexus Premium”: 9370 (`nexus-agent`) |
| Incydenty | operator tworzy wpis w panelu (tytuł, komponenty, stan, aktualizacje); prace serwisowe zapowiadane z wyprzedzeniem (restart serwera — 7 dni przed, wzór `ZIMNY-START.md`) |
| Niezależność | generator czyta tylko źródła 1 i 2 oraz tabele incydentów; przy niedostępnej `nexus_platform` publikuje stan z samych sond i oznaczenie „brak danych o incydentach”; Caddy podaje ostatni plik przy zatrzymanym generatorze; `stan.json` ma `generated_at`, a strona po 5 min bez odświeżenia pokazuje ostrzeżenie |
| Powłoka | przełącznik aplikacji i panel startowy czytają `stan.json` (kafel `maintenance` przy `prace serwisowe` łączy się z `app_maintenance` Nexus Home); baner incydentu przez `platform.incident.opened` i kanał `notifier` |
| Prywatność | bez nazw jednostek, portów i treści błędów — tylko komponent i opis operatora |
| Wygląd | tokeny `@nexus/design-tokens` wkompilowane w plik, motyw jasny i ciemny, WCAG 2.2 AA, działa bez JavaScriptu (lista komponentów w HTML) |

Format `stan.json`:

```json
{
  "generated_at": "2026-10-04T10:00:00Z",
  "overall": "działa",
  "components": [
    {"id": "mail-webmail", "name": "Nexus Mail — webmail", "app": "mail", "state": "działa", "since": "2026-10-03T22:10:00Z"}
  ],
  "incidents": [
    {"id": "0192…", "kind": "incydent", "title": "…", "state": "w_trakcie", "components": ["mail-delivery"], "updates": [{"time": "…", "body": "…"}]}
  ]
}
```

---

## 7. Panel operatora — moduły wsparcia i eksploatacji

Panel buduje `platforma` (kroki „Panel operatora — API” i „Panel operatora — interfejs” planu `platforma`): proces `danaco-nexus-platform` na 127.0.0.1:<port>, logowanie przez `nexus-identity` klientem `nexus-platform-operator` (zakres `nexus.platform`, `aud` = `nexus-platform`, `amr` ∈ {`mfa`, `hwk`}), rola z `operator_roles` przy każdym żądaniu, wpis `operator_audit` i pole `powod` przy każdej zmianie, dostęp tunelem SSH (`ssh -L 9220:127.0.0.1:<port> Nexus 1.0). RBAC przeniesiony z `nexus-mail-admin` (`owner`, `admin`, `helpdesk`, `auditor`). To rozwiązanie nie powiela tego projektu, dokłada operacje i widoki.

### 7.1 Nowe operacje RBAC

| Operacja | owner | admin | helpdesk | auditor |
|---|---|---|---|---|
| `tickets.read` | ✓ | ✓ | ✓ | ✓ |
| `tickets.write` (status, kategoria, odpowiedź, notatka) | ✓ | ✓ | ✓ | — |
| `tickets.assign` | ✓ | ✓ | ✓ | — |
| `status.read` | ✓ | ✓ | ✓ | ✓ |
| `status.write` (incydenty, prace serwisowe) | ✓ | ✓ | ✓ | — |
| `runbooks.read` | ✓ | ✓ | ✓ | ✓ |
| `help.content.read` | ✓ | ✓ | ✓ | ✓ |
| `help.content.write` | ✓ | ✓ | — | — |
| `help.content.publish` | ✓ | ✓ | — | — |
| `chat.reports.read` | ✓ | ✓ | ✓ | ✓ |
| `chat.reports.resolve` | ✓ | ✓ | ✓ | — |
| `oncall.read` | ✓ | ✓ | ✓ | ✓ |
| `oncall.manage` | ✓ | — | — | — |

### 7.2 Widoki

| Widok | Zawartość | Dane |
|---|---|---|
| Kolejka zgłoszeń | filtry: aplikacja, priorytet, status, przekroczony termin, przydział | `support_tickets` |
| Karta zgłoszenia | historia wiadomości, zdarzenia (zmiany statusu z `powod`), odpowiedź, notatka wewnętrzna, karta użytkownika (plan, aplikacje, urządzenia, ostatnie zgłoszenia) | `support_*`; `GET /api/platform/v1/operator/accounts/{sub}` (krok „Panel operatora — API” planu `platforma`) |
| Stan usług | bieżący stan 15 komponentów, edytor incydentów i prac serwisowych, wynik ostatnich kontroli `doctor` | `status_*`, `doctor_results` |
| Runbooki | lista z wersji przypiętych w zamku produkcji: składnik, wersja, odnośnik do pliku w artefakcie (`rejestr/skladniki/<id>/wersje/<w>/pliki/<runbook>`) | rejestr artefaktów (odczyt grupą `nexus-rejestr-odczyt`) |
| Pomoc | redakcja wiedzy, bloga i stron; podgląd; publikacja | `help_items`, `help_exports` |
| Zgłoszenia czatu | kolejka i rozstrzygnięcie przez trasy `nexus-chat` | `/api/chat/v1/internal/reports*` |
| Dyżury | grafik, godziny robocze | `oncall_shifts` |
| Zaległe usunięcia kont | odbiorcy bez potwierdzenia > 48 h z działaniem „Ponów” | `GET /api/identity/v1/internal/admin/deletions?status=pending` (istniejąca trasa z kroku „Panel operatora — API” planu `platforma`) |

Testy: każda para rola × nowa operacja w `testy/test_rbac.py`; E2E Playwright: `helpdesk` odpowiada na zgłoszenie, `auditor` dostaje `403 brak-uprawnien` (`operator_role`).

---

## 8. Powiadomienia o awariach i dyżur

| Poziom | Źródło | Kanał | Adresat | Reakcja |
|---|---|---|---|---|
| 1 — awaria jednostki | `OnFailure=danaco-powiadom@%n.service` każdej jednostki `danaco-nexus-*` | e-mail przez msmtp na alias `root`, najwyżej 1 na jednostkę na 60 min | dyżurny (dziś właściciel przez `/etc/aliases`) | runbook składnika, sekcja 10 |
| 2 — `doctor` czerwony | `platform-doctor@produkcja` (5 min) kończy się kodem 1 | jak poziom 1; ostrzeżenia raz dziennie zbiorczo | jak poziom 1 | jak poziom 1 |
| 3 — alert metryk | Alertmanager 13001 (reguły rozstrzygnięcia „Obserwowalność ekosystemu Nexus”: `ServiceDown`, `MailPortDown`, `CertificateExpiresSoon`, `SlowHealth`, `DoctorCzerwony`, `nexus_events_dead_total`) | e-mail + webhook `POST 127.0.0.1:<port>/api/platform/v1/internal/alerts` — `platform.alert.fired` — `notifier` (w aplikacji, push) | jak poziom 1 + operatorzy z dyżuru | runbook; wpis na stronie stanu, gdy widoczne dla użytkowników |
| 4 — termin zgłoszenia | `platform-support-sla` | `platform.support_ticket.sla_breached` — `notifier`; dla `krytyczny` także `danaco-powiadom` | dyżurny | odpowiedź na zgłoszenie |
| 5 — usunięcie konta niedokończone | kontrola `doctor` (odbiorca bez potwierdzenia > 48 h) | poziom 2 | dyżurny | panel: „Ponów” |

Dyżur: tabela `oncall_shifts`; z niej `nexus-platform uslugi renderuj` generuje adresata aliasu `root` w `/etc/aliases` (przez `newaliases`), listę odbiorców kategorii `operations.*` w `notifier` i godziny robocze terminów. Skład dyżuru i godziny — decyzja właściciela (rozdział „Sprawy do decyzji właściciela”).

---

## 9. Kopie zapasowe

Zasada wiążąca: kopie, migawki, zrzuty i odtworzenia wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela. Dziś takiej automatyzacji nie ma (`kontrole/kopia.py`, ostrzeżenie `BEZ_KOPII`; sprawa „Kopie zapasowe” (O-12 / decyzja 30)).

| Element | Ustalenie |
|---|---|
| Runbooki | sekcja 7 każdego runbooka: „Kopii nie ma z decyzji właściciela. Odtworzenie: odbudowa usług z repozytorium i artefaktu produkcji wewnętrznej; dane z magazynów prawdy, które przetrwały; magazyny pochodne przebudowywane ze źródeł.” Operator nie wykonuje kopii ani zrzutów doraźnie, także przed operacją nieodwracalną |
| Po zatwierdzeniu automatyzacji | sekcja 7 dostaje polecenie odtworzenia z tej automatyzacji (wzorzec `nexus-mail-infra/backup/restore.sh`: sprawdzenie sum, zatrzymanie, przywrócenie, start do zdrowia); kontrola `doctor` `kopia zapasowa` czyta wyłącznie znacznik stanu tej automatyzacji |
| Punkty cofnięcia w planie | tylko te, które przewiduje zatwierdzony plan (na przykład P-C1 w oknie przełączenia migracji: tożsamość, płatności i profil Home — decyzja 30 w plan wykonawczy `overview` (poza repozytorium)) |
| Magazyny odtwarzalne bez kopii | indeks `nexus-search` (`reindex --all`), miniatury Photos (`renditions/rebuild`), `address_suggestions` Contacts, `note_index` Calendar, strumienie Valkey ulotnego, strona stanu (generator) |
| Magazyny bez kopii = trwała utrata przy awarii dysku | RocksDB Stalwarta (poczta, kalendarze, kontakty, notatki), pliki Nextcloud, `nexus_one` (sejfy haseł, Sync), `nexus_chat`, `nexus_identity`, `nexus_billing`, `nexus_platform` (zgłoszenia) — ryzyko „Brak kopii zapasowych (decyzja właściciela)” |

---

## 10. Runbooki

### 10.1 Wzór runbooka

Plik wskazany w `nexus-release.toml` (domyślnie `docs/runbook.md`; Nexus One zachowuje `docs/operations/runbook.md`). `nexus-platform runbook-kontrola <plik> --skladnik <id>` sprawdza sekcje, tabele i pola, porównuje jednostki, porty i nazwy sekretów z `skladniki.json`, sprawdza składnię poleceń z sekcji 3 (`bash -n`) i zwraca kod 1 przy braku.

```markdown
# Runbook <nazwa aplikacji> (`nexus-<id>`)

| Pole | Wartość |
|---|---|
| Wersja dokumentu | commit repozytorium |
| Komponenty strony stanu | <lista z rozdziału „Strona stanu usług”> |

## 1. Usługi
| Jednostka systemd | Rola | Port (z rejestru) | Zależy od | OnFailure |
## 2. Magazyny danych
| Magazyn | Baza / ścieżka | Magazyn prawdy czy pochodny | Odtwarzalny z |
## 3. Sprawdzenie stanu
`curl -fsS '127.0.0.1:<port HTTP>/health/ready?rodzaj=lekka'`, `systemctl is-active <jednostki>`, `nexus-doctor --srodowisko produkcja --skladnik <id>`; kod 0 = zdrowe
## 4. Zimny start
kolejność, `systemctl start danaco-nexus-<id>.target`, czas oczekiwania, kryterium
## 5. Rotacja sekretów
| Sekret (nazwa w rejestrze) | Co to jest | Wystawca | Polecenie (`nexus-platform serwer sekrety rotuj <id> <nazwa> --srodowisko <srod>`) | Restart | Unieważnienie starej wartości |
## 6. Cofnięcie wydania
`nexus-wydania ekosystem cofnij --skladnik <id> --do <wersja>` (albo z panelu `POST /api/platform/v1/ecosystem/rollback`), warunki: blokada promocji, `rollback_floor`, migracje wyłącznie rozszerzające
## 7. Odtworzenie z kopii
wyłącznie automatyzacja zatwierdzona przez właściciela; dziś: tekst z rozdziału „Kopie zapasowe”
## 8. Wyczerpanie miejsca
objaw, kontrola, co wolno usunąć (tylko artefakty odtwarzalne, przez kosz), czego nie wolno
## 9. Awarie zależności
| Zależność | Objaw | Zachowanie aplikacji | Działanie |
## 10. Objawy i działania
| Objaw (alert, zgłoszenie) | Prawdopodobna przyczyna | Sprawdzenie | Działanie | Eskalacja |
## 11. Komunikacja
kiedy wpis na stronie stanu, kiedy wiadomość do użytkowników
```

Zasady wspólne każdego runbooka:

- Sekrety: wartości nigdy w runbooku ani na ekranie; zapis wyłącznie `nexus-platform serwer sekrety` (atomowo, 0600, `LoadCredential`); każda wymiana pod blokadą promocji; po wymianie unieważnienie u wystawcy; bez plików z przyrostkami kopii.
- Cofnięcie: przestawienie dowiązania `aplikacja/srodowiska/<srod>/<id>/biezaca` na wcześniejszą niezmienną wersję z rejestru, bez budowania; wykonuje potok (`potok-cofnij@<id>`), panel tylko zleca.
- Wyczerpanie miejsca: najpierw `nexus-wydania sprzataj` (podgląd, potem wykonanie; chroni wersje z kanałów i okno cofnięcia), potem pamięci podręczne i dane pochodne; usuwanie przez kosz (`rm` — `<zasób serwera>`); nigdy magazynów prawdy.

### 10.2 Kontrakt gotowości (rozstrzygnięcie wiążące 10)

| Trasa | Port | Odpowiedź | Kto czyta |
|---|---|---|---|
| `GET /health/live` | port HTTP usługi (`+0`), Caddy zwraca `404` z zewnątrz | `200 {"ok": true}` | systemd (`ExecStartPost` czeka na 200), Caddy przy kilku instancjach (`health_uri /health/live`) |
| `GET /health/ready?rodzaj=lekka` | jak wyżej | `200`/`503` `{"status", "skladnik", "srodowisko", "wersja", "kontrole": [{"nazwa", "ok", "ostrzezenie", "szczegoly"}]}`; `szczegoly` bez ścieżek, adresów i treści wyjątków; żądanie z `X-Forwarded-For`, `Forwarded` albo `Via` — 403 | strona stanu (źródło 1), `doctor` (`gotowość składników`), test dymny (`smoke.ready`) |
| `GET /health/ready?rodzaj=ciezka` | jak wyżej | to samo z kontrolami ciężkimi (logowanie JMAP kontem testowym, EICAR do skanera) | `doctor.run`, po wydaniu |
| `GET /metrics` | port wewnętrzny (`+1`) | Prometheus, nazwy `nexus_<id>_<miara>_<jednostka>` | Prometheus (rozstrzygnięcie „Obserwowalność ekosystemu Nexus”) |

Kontrole obowiązkowe aplikacji Free w `rodzaj=lekka`: baza, magazyn prawdy (Stalwart `/health/live/ready`, Nextcloud `status.php`, serwer Sync), JWKS `nexus-identity`, szyna zdarzeń, opóźnienie konsumentów (> 300 s ostrzeżenie, > 1800 s `ok=false`), wiek `event_outbox` (> 30 min `ok=false`), wpisy martwe swoich grup (> 0 ostrzeżenie). Stan zdegradowany (Wallet bez `nexus-billing`, Chat bez Valkey ulotnego) = `200` z `ostrzezenie: true`.

### 10.3 Zimny start całego serwera

Mechanizm: `danaco-nexus-produkcja.target` w `multi-user.target`, `danaco-nexus-<id>.target` na składnik, `PartOf=` w każdej jednostce, `RequiresMountsFor=/danaco` (krok „Zimny start i próbny restart całości” planu `platforma`).

| Krok | Co | Kryterium |
|---|---|---|
| 1 | `/danaco` zamontowany | `findmnt -n /danaco` kod 0 |
| 2 | usługi wspólne: `danaco-nexus-2-postgres-production` (5436), `danaco-nexus-postgres-przedsionki` (5434), `danaco-nexus-valkey`, Valkey szyny, `clamav-daemon`, `danaco-nexus-2-languagetool` (13010), obserwowalność 13000–13008 | `systemctl is-active` każdej — `active` |
| 3 | `danaco-nexus-identity`, `-identity-worker` | `curl -fsS '127.0.0.1:<port>/health/ready?rodzaj=lekka'` — 200 |
| 4 | magazyny: `danaco-nexus-mail-stalwart` (9272), `danaco-nexus-cloud-nextcloud` (9292) | `curl -fsS 127.0.0.1:<port>/health/live/ready`; `status.php` — `"installed":true`, `"maintenance":false` |
| 5 | fundament: `danaco-nexus-billing` (+ `-webhooks`), `danaco-nexus-platform` (+ `-support`, `-status.timer`), `danaco-nexus-home` (+ `-events`, `notifier`) | `ready` 200 na 9230, 9220, 9222, 9200, 9202 |
| 6 | fala 1: Mail (control-plane — webmail), One (Sync — aktualizacje), Cloud (API — worker — cron) | `ready` 200 na 9273, 9270, 9282, 9283, 9290 |
| 7 | fala 2: Calendar, Contacts, Photos, Password (+ `breach`), Wallet, Chat (`@1`, `@2`) | `ready` 200 na 9310, 9320, 9300, 9330, 9340, 9350, 9352 |
| 8 | fala 3: Search (API — indeksator) | `ready` 200 na 9360; `nexus_search_indexer_lag_seconds` maleje |
| 9 | warstwa 3: `nexus-agent`, `nexus-memory`, usługi Premium | `ready` 200 na 9370…9450 |
| 10 | serwer Caddy `danaco-caddy` | 2xx przez serwer Caddy dla każdego hosta z rejestru; `doctor` `certyfikaty serwera Caddy` — OK |
| 11 | całość | `nexus-doctor --srodowisko produkcja; echo $?` — `0` w ≤ 10 min; `systemctl --failed --no-legend \| grep -c Nexus 1.0 → `0`; `stan.json` → `overall = "działa"` |

### 10.4 Runbooki wspólne (`nexus-platform/docs/runbooki/`)

| Plik | Objaw | Sprawdzenie | Działanie | Dotknięte |
|---|---|---|---|---|
| `zimny-start.md` | restart serwera | 10.3 | 10.3 | wszystkie |
| `stalwart.md` | `MailPortDown`, `ready` Mail, Calendar, Contacts czerwone | `systemctl status danaco-nexus-mail-stalwart`, `journalctl -u … -b`, `curl 127.0.0.1:<port>/health/live/ready` | restart; błąd konfiguracji — plan z bieżącego artefaktu (`stalwart-cli apply --dry-run`, potem zastosowanie); poczta przychodząca nie ginie (nadawcy ponawiają do 5 dni) | Mail, Calendar, Contacts, Search, import `support@` |
| `nextcloud.md` | `status.php` nie odpowiada lub `maintenance: true` | `occ status`, `occ background-job:list` | restart; `occ maintenance:mode --off` po ustaleniu przyczyny; skaner niedostępny — zapis odrzucany | Cloud, Photos, Chat, Wallet, One, Mail (przepływy „Mail — Cloud: „Zapisz załącznik w Cloud”” i „Mail — Cloud: eksport skrzynki”) |
| `valkey.md` | utrata sesji BFF, Chat bez budzenia | `valkey-cli -s <gniazdo> --user <użytkownik> PING` | restart; Chat — odpytywanie i `resync_required` | aplikacje z BFF, Chat, Nextcloud |
| `szyna-zdarzen.md` | brak powiadomień, Search nie indeksuje, licznik przestrzeni stoi | `nexus-events pending`, metryka zaległości | restart; outboksy publikują zaległe wpisy, konsumenci wznawiają od `XACK`; martwe: `nexus-events requeue --group <grupa>` | wszystkie |
| `postgresql.md` | `ready` 503, kontrola bazy czerwona | `pg_isready -p 5436` | restart; uszkodzenie danych — sekcja 7 (bez kopii) i incydent (`docs/eksploatacja/INCYDENTY.md`) | wszystkie z bazą |
| `miejsce.md` | kontrola `miejsce` czerwona, błędy zapisu | `df -h /danaco`, `nexus-wydania sprzataj` (podgląd) | `sprzataj`, pamięci podręczne, dane pochodne; nigdy magazyny prawdy; trwały brak — decyzja właściciela | wszystkie |
| `caddy.md` | blackbox czerwony dla wszystkich hostów, kontrole wewnętrzne zielone | `caddy validate --config <katalog konfiguracji Caddy>/Caddyfile`, `doctor` `trasy serwera Caddy`, `konfiguracja serwera Caddy zgodna` | `nexus-platform caddy wdroz --srodowisko produkcja` (render z rejestru, przywrócenie z migawki wersji ekosystemu) | wszystkie, także strona stanu (rozdział „Sprawy do decyzji właściciela”, sprawa „Drugi punkt strony stanu”) |
| `notifier.md` | brak powiadomień, rośnie zaległość `notifier` | `systemctl status 'danaco-nexus-home-notifier@*'` | restart; zapasowa instancja przejmuje dzierżawę ≤ 20 s | wszystkie |

### 10.5 Runbooki aplikacji Free — elementy swoiste

Sekcje 6 i 7 są dla wszystkich jednakowe (10.1, 9). Jednostki i porty według `docs/architecture/overview.md`, rozdział „Porty produkcji (blok `9200 + 10·n`)”; ostateczne nazwy ról podaje rejestr `skladniki.json` (krok „Miejsca dla aplikacji Free i usług Premium (19 składników), wyłącznie własne instancje Nexusa 2.0” planu `platforma`), a `runbook-kontrola` porównuje je z runbookiem.

| Aplikacja | Usługi i porty | Magazyny | Zimny start | Rotacja sekretów (nazwy) | Swoiste awarie |
|---|---|---|---|---|---|
| Mail (`n` = 7) | `danaco-nexus-mail` (webmail, 9270/9271), `-mail-control` (9273), `-mail-stalwart` (9272; dziś `danaco-poczta`), `-mail-stalwart-cert.*`, `-mail-stalwart-logi.*` | RocksDB Stalwarta (prawda: poczta, kalendarze, zadania, notatki, kontakty), `nexus_mail` | PostgreSQL, Valkey, szyna — identity — Stalwart — control-plane — webmail — Caddy; przed Calendar i Contacts | DKIM (dwuetapowo, aktywacja po weryfikacji DNS), klucz API zarządzania Stalwarta, klucze kont usługowych (`svc-support-import` i pozostałe), sekret webhooków, `klucz-uslugi.pem`, sekret klienta `nexus-mail-web`, hasła `noreply@`, `support@` | control-plane niedostępny — poczta działa, nie działa zakładanie skrzynek; kolejka wychodząca rośnie (limity, reputacja IP i PTR — `nexus-mail/BLOCKERS.md`) |
| One (8) | `-one-sync` (9282), `-one-update` (9283), API 9280/9281, `-one-threats.timer` | `nexus_one` (Sync: szyfrogramy), katalog wydań | PostgreSQL, szyna — migracje — Sync — aktualizacje — Caddy | klucze szyfrowania pól (nowy na początku listy, stary po przeszyfrowaniu), klucz CUP tylko z wydaniem przeglądarki, klucz OpenPGP repozytorium, sekret Sync (rotacja natychmiastowa — audyt) | przeglądarka nie cofa się: `update-server catalog rollout --rollout 0` i wydanie `n+1`; błąd tokenu po rotacji JWKS |
| Cloud (9) | `danaco-nexus-cloud` (9290/9291), `-cloud-nextcloud` (9292), `-cloud-worker`, `-cloud-nextcloud-cron.timer` | pliki Nextcloud, `nexus_cloud_nextcloud` (prawda), `nexus_cloud` | PostgreSQL, Valkey, szyna — `clamav-daemon` — Nextcloud — API — worker — cron; przed Photos | sekret webhooków, klucz HMAC `content_url`, sekret klienta `nexus-cloud-web`, klucz szyfrowania haseł aplikacji | rozjazd licznika i kwoty — `POST /api/cloud/v1/internal/users/{sub}/reconcile`; skaner niedostępny — zapis 503 |
| Photos (10) | `danaco-nexus-photos` (9300/9301), `-photos-worker` | oryginały w Cloud; `nexus_photos`; miniatury (pochodne) | po Cloud | `klucz-uslugi.pem` | utrata miniatur — `POST /api/photos/v1/internal/renditions/rebuild`; publiczny link z lokalizacją — incydent bezpieczeństwa |
| Calendar (11) | `danaco-nexus-calendar` (9310/9311; role 9312, 9313), `-calendar-migracje` | Stalwart (prawda); `nexus_calendar` (przypomnienia, odnośniki, indeks notatek) | Stalwart, JWKS — migracje — API — worker | sekret klienta `nexus-calendar-web`, klucz `svc-calendar-reminders` | przypomnienia nie wychodzą (dzierżawa, zaległość); odnośniki publiczne nieodtwarzalne bez kopii |
| Contacts (12) | `danaco-nexus-contacts` (9320/9321; 9322, 9323), `-contacts-migracje` | Stalwart (prawda); `nexus_contacts` | jak wyżej | sekret klienta `nexus-contacts-web`, klucz `svc-contacts-indexer` | PostgreSQL niedostępny — tryb awaryjny podpowiedzi; wysyłka poczty nie zależy od Contacts |
| Password (13) | `danaco-nexus-password` (9330/9331), `-password-breach` (9332), `-password-breach-update.timer` | sejf w serwerze Sync `nexus-one`; `nexus_password`; indeks wycieków | identity — migracje — `breach` (suma SHA-256 indeksu) — API | klucz HMAC kursorów, `klucz-uslugi.pem`; klucze sejfu są u użytkownika — operator ich nie ma | zgubiona fraza i kod — brak odzyskania (wiedza zerowa); zgłoszenia `bezpieczeństwo` ≥ `wysoki` |
| Wallet (14) | `danaco-nexus-wallet` (9340/9341), `-wallet-reminders.timer` | `nexus_wallet` (przepustki); płatności w `nexus-billing` | identity — billing — migracje — API — zegar | klucz przepustek (`rotate-pass-key`, przeszyfrowanie partiami) | `nexus-billing` niedostępny — sekcje rozliczeń 503, `ready` z ostrzeżeniem |
| Chat (15) | `danaco-nexus-chat@1` (9350/9351), `@2` (9352/9353), `-chat-retencja.timer` | `nexus_chat` (prawda); Valkey ulotny (odtwarzalny) | PostgreSQL — migracje — Valkey — `@1`, `@2` | `klucz-uslugi.pem` | restart — ramka 1012 i wznowienie; nadużycia — sankcje i zgłoszenia w panelu |
| Search (16) | `danaco-nexus-search` (9360/9361), `-search-indexer`, `-search-reconcile.timer` | `nexus_search` (pochodny, w całości odtwarzalny) | PostgreSQL — API (słownik `polish_ispell`) — indeksator | `klucz-uslugi.pem`, klucz dostawcy wyszukiwania w sieci | wynik z cudzych danych — incydent, `systemctl stop danaco-nexus-search`; odbudowa `nexus-search-cli reindex --all` |

Runbooki fundamentu (`home` z `notifier`, `identity`, `billing`, `platform`) i usług Premium (9) piszą właściciele tych składników w swoich krokach wydania, według wzoru 10.1; `runbook-kontrola` we wspólnej kontroli jakości obejmuje wszystkie 25 repozytoriów.

---

## 11. Interfejsy

### 11.1 API publiczne (`danaco-nexus-platform-support`, 9222)

| Metoda | Trasa | Opis | Uwierzytelnienie |
|---|---|---|---|
| POST | `/api/platform/v1/support/kontakt` | formularz witryny; ciało `{name ≤ 120, email, subject ≤ 200, message 10–5000, strona (pole-pułapka), aplikacja: <id> \| null, zrodlo}`; tworzy zgłoszenie `source=web` | brak; `X-Nexus-Request: 1` + `Origin` z listy; limit żądań |

Odpowiedzi: `201 {"ok": true}` (także dla wypełnionego pola-pułapki, bez zapisu); `403 brak-uprawnien` (`reason=csrf`) bez nagłówka; `422 walidacja` z `errors[]`; `429 zbyt-wiele-zadan` z `Retry-After` — `application/problem+json` z `request_id`.

### 11.2 API wewnętrzne (`danaco-nexus-platform-support`, 9223; zakres `nexus.platform.internal`, lista `x-nexus-clients`)

| Metoda | Trasa | Opis | Klienci |
|---|---|---|---|
| POST | `/api/platform/v1/internal/support/tickets` | nowe zgłoszenie w imieniu `sub` (`{sub, aplikacja, kategoria, subject, message, context: {component_version, request_id}}`), `Idempotency-Key` | `nexus-home-service` |
| GET | `/api/platform/v1/internal/support/accounts/{sub}/tickets?cursor=` | zgłoszenia użytkownika (lista, kursor) | `nexus-home-service` |
| GET | `/api/platform/v1/internal/support/accounts/{sub}/tickets/{id}` | zgłoszenie z wiadomościami (bez notatek wewnętrznych); cudze — 404 | `nexus-home-service` |
| POST | `/api/platform/v1/internal/support/accounts/{sub}/tickets/{id}/messages` | odpowiedź użytkownika | `nexus-home-service` |
| GET | `/api/platform/v1/internal/help/export` | bieżący `tresci.json` `wersja: 2` (opublikowane pozycje `help`) | `nexus-platform-pipeline-service` |
| POST | `/api/platform/v1/internal/alerts` | odbiornik webhooka Alertmanagera (format webhook v4) — `platform.alert.fired` | Alertmanager z pętli zwrotnej (bez tokenu, tylko 127.0.0.1, nagłówki proxy — 403) |
| GET | `/api/platform/v1/internal/queues*` | kontrakt kolejek (`docs/architecture/platform.md` 6.4): `support-import`, `support-sla`, `outbox` | `nexus-platform-service` |

Nexus Home wystawia przeglądarce odpowiedniki przez BFF: `POST /api/home/v1/support/tickets`, `GET /api/home/v1/support/tickets`, `GET /api/home/v1/support/tickets/{id}`, `POST /api/home/v1/support/tickets/{id}/messages` (zakres `nexus.home`, CSRF `X-Nexus-Request: 1`).

### 11.3 API panelu operatora (`danaco-nexus-platform`, 9220; zakres `nexus.platform`, RBAC 7.1)

| Metoda | Trasa | Operacja |
|---|---|---|
| GET | `/api/platform/v1/operator/support/tickets?status=&priority=&aplikacja=&sla_breached=&assigned_to=&cursor=` | `tickets.read` |
| GET | `/api/platform/v1/operator/support/tickets/{id}` | `tickets.read` |
| PATCH | `/api/platform/v1/operator/support/tickets/{id}` `{status?, priority?, category?, powod}` | `tickets.write` |
| PUT | `/api/platform/v1/operator/support/tickets/{id}/assignee` `{operator_sub, powod}` | `tickets.assign` |
| POST | `/api/platform/v1/operator/support/tickets/{id}/messages` `{body, internal}` | `tickets.write` |
| GET, POST | `/api/platform/v1/operator/status/incidents` | `status.read` / `status.write` |
| POST | `/api/platform/v1/operator/status/incidents/{id}/updates` `{state, body, powod}` | `status.write` |
| GET | `/api/platform/v1/operator/runbooks?srodowisko=produkcja` | `runbooks.read` |
| GET, POST | `/api/platform/v1/operator/help/items` | `help.content.read` / `help.content.write` |
| PATCH | `/api/platform/v1/operator/help/items/{id}` | `help.content.write` |
| POST | `/api/platform/v1/operator/help/items/{id}/publish` `{powod}` | `help.content.publish` |
| GET | `/api/platform/v1/operator/chat/reports?cursor=` | `chat.reports.read` (wywołuje `GET /api/chat/v1/internal/reports`, `nexus.chat.internal`) |
| POST | `/api/platform/v1/operator/chat/reports/{id}/resolution` `{decision, powod}` | `chat.reports.resolve` (wywołuje `POST /api/chat/v1/internal/reports/{id}/resolution`) |
| GET, PUT | `/api/platform/v1/operator/oncall` | `oncall.read` / `oncall.manage` |

Wywołania do innych składników: token `client_credentials` klienta `nexus-platform-service`, nagłówki `X-Request-Id` i `X-Nexus-Operator`.

---

## 12. Model danych (baza `nexus_platform`, migracje roli `nexus_platform_migrator`)

| Tabela | Klucz | Kolumny |
|---|---|---|
| `support_tickets` | `id` UUIDv7 | `number` (sekwencja, `[#…]` w temacie), `user_sub` uuid NULL, `email`, `name`, `application`, `category`, `priority`, `status`, `subject`, `plan_at_creation` (`free`/`premium`), `assigned_to` uuid NULL, `source` (`web`, `home`, `email`, `chat_report`), `external_ref`, `created_at`, `first_response_at`, `resolved_at`, `closed_at`, `sla_due_at`, `anonymized_at`, `legacy_portal_message_id`; indeksy `(status, priority, sla_due_at)`, `(user_sub, created_at DESC)` |
| `support_ticket_messages` | `id` UUIDv7 | `ticket_id`, `author_type` (`user`, `operator`, `system`), `author_sub`, `body`, `internal` bool, `jmap_email_id`, `message_id_header`, `created_at` |
| `support_ticket_events` | `id` UUIDv7 | `ticket_id`, `actor_sub`, `type` (`status`, `assignee`, `priority`, `category`), `old_value`, `new_value`, `powod`, `created_at`; bez `UPDATE`/`DELETE` dla roli aplikacji |
| `support_mailbox_state` | `mailbox` | `jmap_state`, `checked_at` |
| `status_components` | `id` (na przykład `mail-delivery`) | `name`, `application`, `probe_sources` jsonb (`[{kind: ready, unit, port} \| {kind: blackbox, job, instance}]`), `display_order` |
| `status_measurements` | (`component_id`, `measured_at`) | `source` (`ready`, `blackbox`), `state`, `latency_ms`; retencja 90 dni |
| `status_incidents` | `id` UUIDv7 | `title`, `kind` (`incydent`, `prace_serwisowe`), `state` (`w_trakcie`, `monitorowany`, `rozwiazany`, `zaplanowany`), `audience` (`all`, `app:<id>`), `starts_at`, `ends_at`, `created_by` |
| `status_incident_updates` | `id` UUIDv7 | `incident_id`, `state`, `body`, `created_at`, `created_by` |
| `status_incident_components` | (`incident_id`, `component_id`) | `state` |
| `help_items` | `id` UUIDv7 | `rodzaj` (`wiedza`, `blog`, `strona`), `aplikacja`, `slug`, `tytul`, `zajawka`, `tresc_md`, `znaczniki`, `seo` jsonb, `autor`, `stan` (`szkic`, `opublikowany`), `opublikowano`, `zmieniono`, `powiazane`, `dawne_adresy`, `legacy_portal_content_id` |
| `help_exports` | `id` UUIDv7 | `generated_at`, `sha256`, `items`, `components_lock_version` |
| `oncall_shifts` | `id` UUIDv7 | `operator_sub`, `starts_at`, `ends_at`, `role` (`pierwsza_linia`, `eskalacja`) |
| `event_outbox`, `processed_events` | według rozstrzygnięcia wiążącego 2 | — |

Migracja (skrypt w `nexus-platform/migracje`, test na danych syntetycznych): `portal_messages` — `support_tickets` (`handled` — `zamkniete`/`nowe`, `odpowiedziano_at` — `first_response_at`, `kategoria` — `category`, `source=web`) — dziś 0 wierszy; `portal_content` (33 pozycje) — `help_items` (`wiedza`, `blog`, `strona`) i `docs/pomoc/` (9 pozycji `dokumentacja`), `id` w `legacy_portal_content_id`, dawne adresy w `dawne_adresy`.

---

## 13. Zdarzenia

Koperta według rozstrzygnięcia „Koperta zdarzeń” (`source` = `nexus-platform/support`, `nexus-platform/status`, `nexus-platform/help`), strumień `nexus:events:platform`, publikacja z `event_outbox`. `data` bez treści zgłoszeń i adresów e-mail.

| Zdarzenie | `subject` | `data` | Konsumenci |
|---|---|---|---|
| `platform.support_ticket.created` | zgłaszający albo `null` | `ticket_id`, `application`, `category`, `priority`, `source` | `home.notifier` (operatorzy dyżuru) |
| `platform.support_ticket.answered` | zgłaszający | `ticket_id`, `status` | `home.notifier` (użytkownik, w aplikacji) |
| `platform.support_ticket.sla_breached` | `null` | `ticket_id`, `priority`, `threshold` (80, 100) | `home.notifier` (dyżurny) |
| `platform.incident.opened`, `.updated`, `.resolved` | `null` | `incident_id`, `kind`, `state`, `components[]`, `audience` | `home.notifier` (baner, e-mail subskrybentów), `home.events` (kafle) |
| `platform.maintenance.scheduled` | `null` | `incident_id`, `starts_at`, `ends_at`, `components[]`, `audience` | `home.notifier` |
| `platform.alert.fired` | `null` | `alert_name`, `component`, `severity`, `status` (`firing`, `resolved`) | `home.notifier` (operatorzy) |
| `platform.help_export.published` | `null` | `export_id`, `sha256`, `items` | potok (budowa witryny ścieżką szybką) |

Konsumowane przez moduł `support` (grupa `platform.support`): `chat.report.created`, `identity.account.deleted` (anonimizacja i potwierdzenie), `identity.account.export_requested` (część eksportu `support-tickets.json`).

Rodzaje powiadomień do katalogu `notifier` (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”):

| Zdarzenie | Rodzaj | Priorytet | Kanały domyślne | `group_key` |
|---|---|---|---|---|
| `platform.support_ticket.answered` | `support.answer` | normal | w aplikacji | `support:{ticket_id}` |
| `platform.support_ticket.created` | `operations.ticket_new` | high dla `krytyczny`, normal pozostałe | w aplikacji, push | `support:queue` |
| `platform.support_ticket.sla_breached` | `operations.sla` | urgent | w aplikacji, push, e-mail (niewyłączalny) | `support:sla` |
| `platform.alert.fired` | `operations.alert` | urgent | w aplikacji, push | `status:alert:{alert_name}` |
| `platform.incident.*` | `service.incident` | high | w aplikacji (baner); e-mail tylko subskrybentom strony stanu | `status:{incident_id}` |
| `platform.maintenance.scheduled` | `service.maintenance` | normal | w aplikacji, e-mail | `status:maintenance` |

Zdarzenia z `subject = null` i polem `audience` są rozgłoszeniowe: `notifier` rozwija odbiorców z listy kont (`audience=all` albo `app:<id>`) albo z grafiku dyżurów (`operations.*`).

---

## 14. Kroki wdrożenia

Zapis kroków jak w plan wykonawczy `overview` (poza repozytorium), załącznik „Oznaczenia kroków” (`<składnik>.<nn>`, `platforma.E<nn>`, `platforma.W<nn>`).

| Nr | Krok | Kryterium ukończenia (maszynowe) | Zależności | Osd |
|---|---|---|---|---|
| `r15.01` | Wzór runbooka `docs/runbook.szablon.md` w szablonie repozytorium, polecenie `nexus-platform runbook-kontrola`, klucz `runbook` w `nexus-release.toml`, wpięcie do wspólnej kontroli jakości | testy: plik bez sekcji 7 — kod 1; jednostka, port albo sekret spoza `skladniki.json` — kod 1; wzór wypełniony — kod 0; kontrola jakości `nexus-platform` zielona | kroki „Wspólna kontrola jakości” i „Szkielet `nexus-platform`” planu `platforma` | 1,5 |
| `r15.02` | Test kontraktu gotowości `testy/test_gotowosc_skladnikow.py` na przedsionku ekosystemu | dla każdego procesu z rejestru: `curl -fsS '127.0.0.1:<port HTTP>/health/ready?rodzaj=lekka'` — 200 i zgodność ze schematem; zatrzymanie bazy usługi próbnej — 503 w ≤ 5 s; nagłówek `X-Forwarded-For` — 403; `/health/*` przez Caddy — 404; `doctor` `gotowość składników` — OK | krok „`doctor/`” planu `platforma`, szkielet usługi aplikacji Free (rozstrzygnięcie „Wspólne dane i synchronizacja”) | 2 |
| `r15.03` | `OnFailure=danaco-powiadom@%n.service` i `ExecStartPost` czekający na `/health/live` w szablonach jednostek | każda jednostka `danaco-nexus-*` z renderu ma oba wpisy; `systemd-analyze verify` kod 0 | krok „Szkielet `nexus-platform`” planu `platforma` | 1 |
| `r15.04` | Runbooki wspólne (rozdziały „Zimny start całego serwera” i „Runbooki wspólne”) w `nexus-platform/docs/runbooki/` | 9 plików; `runbook-kontrola` kod 0 dla każdego | krok „Wzór runbooka `docs/runbook.szablon.md` w szablonie repozytorium”; krok „Zimny start i próbny restart całości” planu `platforma` | 3 |
| `r15.05` | Runbooki 10 aplikacji Free (rozdział „Runbooki aplikacji Free — elementy swoiste”) w ich repozytoriach | `runbook-kontrola` w kontroli jakości każdego z 10 repozytoriów kod 0 | krok „Wzór runbooka `docs/runbook.szablon.md` w szablonie repozytorium”; kroki „`deploy/`: szablony jednostek `danaco-nexus-mail*`” planu `mail`, „Dokumentacja i runbook” planu `one`, „Wydanie: przedsionek repozytorium → produkcja wewnętrzna; runbook” planu `cloud`, „Wydanie: przedsionek repozytorium → produkcja wewnętrzna” planu `photos`, „Wydanie: przedsionek repozytorium → produkcja wewnętrzna; jednostki systemd, Caddy, runbook” planu `calendar`, „Wydanie: przedsionek repozytorium → produkcja wewnętrzna, runbook” planu `contacts`, „Wydanie do produkcji wewnętrznej” planu `password`, „Wydanie: przedsionek repozytorium → produkcja wewnętrzna” planu `wallet`, „Wdrożenie i dane do runbooka” planu `chat`, „Wydanie: przedsionek repozytorium → produkcja wewnętrzna, cofnięcie” planu `search` | 5,5 |
| `r15.06` | Moduł `support`: model (rozdział „Model danych”), migracje, proces `danaco-nexus-platform-support` (9222/9223), trasy z rozdziałów „API publiczne” i „API wewnętrzne”, import `support@` (`-support-import`), odpowiedzi przez `EmailSubmission`, zdarzenia `platform.support_ticket.*`, konsument `chat.report.created`, wpis `platform` w Caddy dla formularza | pytest pokrycie ≥ 90 %; cudze zgłoszenie — 404; na stosie testowym Stalwarta: wiadomość na `support@` — zgłoszenie ≤ 2 min, odpowiedź w wątku dopisuje się, odpowiedź operatora wychodzi z `support@` z `[#numer]`, potwierdzenie bez treści nadawcy; klucz `svc-support-import` przy `Email/query` innego konta — `forbidden`; `nexus-contract check-events` zielony; `ss -ltnp \| grep -E ':922[23]'` — tylko 127.0.0.1; `nexus-doctor --kontrola "panel tylko lokalnie"` — OK | krok „Rejestr klientów i serwerów zasobów w bazie” planu `tozsamosc`; kroki „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko”, „Valkey z ACL na środowisko”, „Caddy: jedno źródło” i „Panel operatora — API” planu `platforma`; krok „`deploy/`: szablony jednostek `danaco-nexus-mail*`” planu `mail` (konto `support@`, klucz `svc-support-import`), krok „Stos kontroli jakości” planu `mail`; krok „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień” planu `chat` | 7,5 |
| `r15.07` | Usunięcie i eksport: moduł `support` w `deletion_consumers` (`platform`), anonimizacja, potwierdzenie `…/receipts/platform`, część eksportu `…/parts/platform` | test: `identity.account.deleted` — pola osobowe puste, `anonymized_at` ustawione, potwierdzenie z `result: "deleted"` (atrapa `nexus-identity` z OpenAPI); powtórka zdarzenia — brak drugiego skutku (`processed_events`); eksport — ZIP z `support-tickets.json` i `Repr-Digest` | krok „Moduł `support`”; krok „Organizacje Business i SSO organizacji” planu `tozsamosc` | 1,5 |
| `r15.08` | Migracja `portal_messages` — `support_tickets` | test na danych syntetycznych: liczba rekordów zgodna, `first_response_at` przeniesione; przebieg na produkcji kończy się kodem 0 i raportem | krok „Moduł `support`”; `migracja.01`, `migracja.03` | 0,5 |
| `r15.09` | Formularze: witryna `/contact` na `/api/platform/v1/support/kontakt`; Nexus Home „Pomoc — Zgłoś problem” i lista własnych zgłoszeń przez BFF | Playwright: zgłoszenie z witryny (`formularz.mjs`) i z Nexus Home widoczne w kolejce panelu; 422 i 429 jako `problem+json`; axe bez naruszeń WCAG 2.2 AA; pole-pułapka — 201 bez wiersza w bazie | krok „Moduł `support`”; krok „`/contact` (formularz — `POST /api/platform/v1/support/kontakt`, adres siedziby tylko tu)” planu `witryna`, krok „Rejestr, stan aplikacji i panel startowy” planu `home`, krok „`@nexus/design-shell`” planu `design` | 2 |
| `r15.10` | Terminy i przypomnienia (`platform-support-sla`), zamykanie po 7 dniach, retencja 365 dni | test z zegarem symulowanym: 80 % — `sla_breached` z `threshold=80`; 100 % dla `krytyczny` — zdarzenie i wywołanie `danaco-powiadom` (próbny `DANACO_POWIADOM_MSMTP`); zgłoszenie `rozwiazane` + 7 dni — `zamkniete` | krok „Moduł `support`” | 2 |
| `r15.11` | Panel operatora — moduły wsparcia i eksploatacji (rozdziały „Nowe operacje RBAC”, „Widoki” i „API panelu operatora”) w `operator/api` i `operator/web` | `testy/test_rbac.py`: każda para rola × nowa operacja; E2E: `helpdesk` odpowiada, `auditor` — 403; rozstrzygnięcie zgłoszenia czatu zmienia stan w `nexus-chat`; widok zaległych usunięć pokazuje odbiorcę > 48 h | kroki „Panel operatora — API” i „Panel operatora — interfejs” planu `platforma`; krok „Moderacja i ochrona przed spamem” planu `chat`; krok „Organizacje Business i SSO organizacji” planu `tozsamosc` | 6 |
| `r15.12` | Strona stanu: tabele `status_*`, generator, `platform-status`, host `status.danaco-nexus.pl` w Caddy, odbiornik Alertmanagera | zatrzymanie usługi próbnej — komponent `awaria` w ≤ 3 min; ostrzeżenie w `ready` — `częściowa awaria`; zatrzymana `nexus_platform` — strona nadal generowana z sond z oznaczeniem; `curl -fsS https://status.danaco-nexus.pl/stan.json \| jq '.components \| length'` — 15; alert próbny — `platform.alert.fired` w strumieniu | krok „Test kontraktu gotowości `testy/test_gotowosc_skladnikow.py` na przedsionku ekosystemu”; krok „Obserwowalność (wpięcie)” planu `platforma`; rekord DNS i certyfikat hosta (blokada zewnętrzna) | 6 |
| `r15.13` | Kafle stanu w przełączniku i baner incydentu w powłoce | Playwright: incydent na komponencie — baner (przez `platform.incident.opened` i `notifier`) i oznaczenie kafla z `stan.json` | krok „Strona stanu: tabele `status_*`, generator, `platform-status`, host `status.danaco-nexus.pl` w Caddy, odbiornik Alertmanagera”; krok „`@nexus/design-shell`” planu `design`, krok „Rejestr, stan aplikacji i panel startowy” planu `home`, krok „Kanał A, API `/api/home/v1/notifications/*`” rozstrzygnięcia „Powiadomienia w ekosystemie Nexus” | 1,5 |
| `r15.14` | Centrum pomocy — mechanizm: moduł `help` (przejęcie `portal_content`), `pomoc-kontrola`, zbiór `docs/pomoc` w budowie głównej, eksport `tresci.json` `wersja: 2`, `platform.help_export.published`, katalog pomocy w `nexus-search` | artykuł w `nexus-mail/docs/pomoc` po budowie głównej jest w `tresci.json` i pod `/help/mail/<adres>`; walidacja schematem `docs/architecture/website.md`, rozdział „Centrum pomocy — miejsce i kontrakt treści (rozwiązanie „Wsparcie i eksploatacja”)”; `id` artykułu stały między dwiema budowami; wpis bloga zachowuje `id`; `odnosniki.mjs` witryny 0 błędów; podpowiedź „Pomoc: <tytuł>” w `GET /api/search/v1/suggest` | krok „Pomoc, wiedza, blog, strony treści” planu `witryna`, krok „Budowa główna” planu `platforma`, krok „Usługa zapytań” planu `search` | 6 |
| `r15.15` | Treść: minimalny zestaw (rozdział „Struktura per aplikacja”) dla Nexus Home, 10 Free, 9 Premium, artykuły swoiste, teksty `/problemy/<typ>`, przydział 9 pozycji dokumentacji | `pomoc-kontrola` kod 0 we wszystkich repozytoriach; każda aplikacja ma ≥ 1 artykuł w każdej kategorii (kontrola na `tresci.json`); każdy typ z `problemy.json` ma `pomoc_tytul` i `pomoc_co_zrobic` | krok „Centrum pomocy — mechanizm”; funkcje aplikacji na przedsionku | 9 |
| `r15.16` | Ćwiczenia na przedsionku ekosystemu: zimny start, cofnięcie wydania, rotacja sekretu, awaria szyny zdarzeń, awaria Stalwarta; protokoły w `nexus-platform/docs/runbooki/protokoly.md` | po restarcie `nexus-doctor --srodowisko test` kod 0; cofnięcie aplikacji próbnej i test dymny zielony; `ready` zielone po rotacji; po restarcie szyny zaległość wraca do 0, 0 utraconych zdarzeń na 1000 | kroki od „`OnFailure=danaco-powiadom@%n.service` i `ExecStartPost`” do „Runbooki 10 aplikacji Free” oraz „Strona stanu”; krok „Przedsionek ekosystemu `test.danaco-nexus.pl`” planu `platforma` | 3 |
| `r15.17` | Dyżur: `oncall_shifts`, render aliasu `root`, odbiorcy `operations.*`, godziny robocze terminów | test: zmiana dyżuru zmienia adresata w wyrenderowanym `/etc/aliases` i listę odbiorców `operations.sla` | krok „Terminy i przypomnienia”; decyzja właściciela (rozdział „Sprawy do decyzji właściciela”, sprawa „Terminy odpowiedzi i dyżur”) | 1 |
| `r15.18` | Uzgodnienia w kontraktach i plikach końcowych (rozdziały „Wpływ na składniki” i „Stan ujednolicenia plików końcowych”) | rejestr `contracts/zdarzenia/` zawiera 9 typów z rozdziału „Zdarzenia” i przechodzi `nexus-contract check-events`; katalog rodzajów `notifier` zawiera 6 rodzajów; `rg -n '/api/support/v1\|support\.ticket\.\|status\.incident\.' docs/*.md` — 0 | krok „Miejsca dla aplikacji Free i usług Premium (19 składników), wyłącznie własne instancje Nexusa 2.0” planu `platforma`, krok „Pełny katalog źródeł” rozstrzygnięcia „Powiadomienia w ekosystemie Nexus” | 1 |
| | **Razem** | | | **60,5** |

Różnica względem plan wykonawczy `overview` (poza repozytorium), rozdział „Tematy przekrojowe (liczone raz, poza sumami składników)” (58,5 osd): +1,5 za krok „Usunięcie i eksport” (moduł `support` jako odbiorca usunięcia i eksportu — decyzja „Moduł `support` jest odbiorcą usunięcia konta i częścią eksportu”), +0,5 za osobny proces publiczny (decyzja „Publiczne trasy wsparcia obsługuje osobny proces `danaco-nexus-platform-support`”) w kroku „Moduł `support`”. Runbooki fundamentu i Premium liczą właściciele składników; panel (operacje wspólne, logowanie, RBAC bazowy) liczy `platforma` (kroki od „Panel operatora — API” do „Przeniesienie funkcji poczty z `nexus-mail-admin`” planu `platforma`).

Kolejność i równoległość: kroki od „Wzór runbooka `docs/runbook.szablon.md` w szablonie repozytorium” do „`OnFailure=danaco-powiadom@%n.service` i `ExecStartPost`” na starcie (po kroku „`doctor/`” planu `platforma`); „Moduł `support`” przed krokami „Usunięcie i eksport”, „Migracja `portal_messages` — `support_tickets`”, „Formularze”, „Terminy i przypomnienia” i „Panel operatora — moduły wsparcia i eksploatacji”; „Test kontraktu gotowości” przed „Strona stanu” przed „Kafle stanu w przełączniku i baner incydentu w powłoce”; „Centrum pomocy — mechanizm” przed „Treść: minimalny zestaw”; „Ćwiczenia na przedsionku ekosystemu” po krokach od „`OnFailure=danaco-powiadom@%n.service` i `ExecStartPost`” do „Runbooki 10 aplikacji Free” i po „Strona stanu”. Ścieżka krytyczna: „Wzór runbooka” — „Moduł `support`” — „Panel operatora — moduły wsparcia i eksploatacji” (15,5 osd) albo „Centrum pomocy — mechanizm” — „Treść: minimalny zestaw” (15 osd).

---

## 15. Wpływ na składniki

| Składnik | Co dostarcza dla tego rozwiązania | Krok składnika |
|---|---|---|
| `platforma` | wpisy jednostek i portów z rozdziału „Jednostki i porty” w `skladniki.json`; pole `caddy` (formularz, host `status.`); `nexus.platform.internal` dla klientów `nexus-home-service` i `nexus-platform-pipeline-service`; polkit bez zmian; timery w kontroli `timery obowiązkowe` | kroki „Caddy: jedno źródło”, „`doctor/`”, „Panel operatora — API” i „Miejsca dla aplikacji Free i usług Premium (19 składników), wyłącznie własne instancje Nexusa 2.0” planu `platforma` |
| `tozsamosc` | `platform` w `deletion_consumers` i `required_parts` eksportu; `GET /api/identity/v1/internal/accounts/lookup?email=` dla `nexus-platform-service` | krok „Organizacje Business i SSO organizacji” planu `tozsamosc` |
| `home` | BFF `/api/home/v1/support/tickets*`; pozycje „Pomoc” i „Zgłoś problem” w powłoce; kafle stanu z `stan.json`; `docs/pomoc/` konta i płatności; runbook z `notifier` | krok „Rejestr, stan aplikacji i panel startowy” planu `home` |
| `design` | element powłoki „Pomoc”, baner incydentu, stan kafla `maintenance` | krok „`@nexus/design-shell`” planu `design` |
| `witryna` | formularz na `/api/platform/v1/support/kontakt`; render `tresci.json` `wersja: 2`; strony `/problemy/<typ>` z polami tego rozwiązania; odnośnik „Stan usług” w stopce do `status.danaco-nexus.pl` | kroki „Pomoc, wiedza, blog, strony treści” i „`/contact` (formularz → `POST /api/platform/v1/support/kontakt`, adres siedziby tylko tu)” planu `witryna` |
| `migracja` | przeniesienie `portal_messages`, `portal_content` | `migracja.01`, `migracja.03` |
| `mail` | konto `support@` i klucz `svc-support-import` w planie Stalwarta (`allowedIps` = 127.0.0.1, uprawnienie tylko do skrzynki `support`); Submission z tożsamości `support@`; runbook; `docs/pomoc/` | krok „`deploy/`: szablony jednostek `danaco-nexus-mail*`” planu `mail` i krok „Przełączenie produkcji w oknie przełączenia migracji” planu `mail` |
| `chat` | `chat.report.created`; trasy `/api/chat/v1/internal/reports*` dla `nexus-platform-service` | kroki „Moderacja i ochrona przed spamem” i „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień” planu `chat` |
| `search` | katalog pomocy w podpowiedziach | krok „Usługa zapytań” planu `search` |
| `notifier` (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) | 6 rodzajów z rozdziału „Zdarzenia”, obsługa zdarzeń rozgłoszeniowych z `audience`, odbiorcy z grafiku dyżurów | kroki „Pełny katalog źródeł” i „Obciążenie, kontrole `doctor`, runbook, wydanie” rozstrzygnięcia „Powiadomienia w ekosystemie Nexus” |
| pozostałe aplikacje Free (`one`, `cloud`, `photos`, `calendar`, `contacts`, `password`, `wallet`) | kontrakt gotowości (rozdział „Kontrakt gotowości”), `OnFailure`, runbook, `docs/pomoc/`, mapa kodów błędów do artykułów | kroki wydania z kroku „Runbooki 10 aplikacji Free” |
| usługi Premium (9) | jak wyżej (runbook i pomoc liczone u właścicieli); komponent „Nexus Premium” na stronie stanu czyta `ready` `nexus-agent` | plany usług Premium |
| obserwowalność (rozstrzygnięcie „Obserwowalność ekosystemu Nexus”) | sondy blackbox dla hostów z rozdziału „Strona stanu usług”; webhook Alertmanagera na `127.0.0.1:<port>/api/platform/v1/internal/alerts` | krok „Obserwowalność (wpięcie)” planu `platforma` |
| bezpieczeństwo (rozstrzygnięcie „Bezpieczeństwo i RODO ekosystemu Nexus”) | termin retencji zgłoszeń; `INCYDENTY.md` jako procedura incydentów i naruszeń RODO | rozstrzygnięcie „Bezpieczeństwo i RODO ekosystemu Nexus” |

---

## 16. Ryzyka

| Nr | Ryzyko | Skutek | Ograniczenie |
|---|---|---|---|
| Ryzyko 1 | Brak kopii zapasowych (decyzja właściciela) | awaria dysku = trwała utrata poczty, plików, sejfów haseł, rozmów, kont i zgłoszeń | wyłącznie decyzja właściciela o automatyzacji (sprawa „Kopie zapasowe”); runbooki opisują odbudowę bez kopii; magazyny pochodne odtwarzalne |
| R2 | Strona stanu na tym samym serwerze co usługi | przy awarii całego Nexus 1.0 strona jest niedostępna | ostatni plik podaje Caddy przy padniętych usługach; drugi punkt — sprawa „Drugi punkt strony stanu” |
| Ryzyko 3 | Jeden dyżurny (właściciel) | terminy odpowiedzi niewykonalne poza godzinami | publikacja terminów po 30 dniach pomiaru; sprawa „Terminy odpowiedzi i dyżur” |
| Ryzyko 4 | Spam na formularzu i `support@` | zapchana kolejka | limity, pole-pułapka, status `odrzucone`, filtr spamu Stalwarta przed importem |
| R5 | Import JMAP zależy od Stalwarta | zgłoszenia e-mail opóźnione przy awarii poczty | stan `support_mailbox_state` — import nadrabia od zapamiętanego stanu; formularze działają niezależnie |
| Ryzyko 6 | Rozjazd runbooka z rejestrem | błędne polecenia w awarii | `runbook-kontrola` porównuje z `skladniki.json` w każdej kontroli jakości |
| Ryzyko 7 | Rozjazd kontraktu gotowości między plikami (rozdział „Stan ujednolicenia plików końcowych”, pozycja „kontrola stanu i metryki”) | `doctor` i strona stanu pytają zły port | jedna wersja wiążąca (rozdział „Kontrakt gotowości”); test kroku „Test kontraktu gotowości `testy/test_gotowosc_skladnikow.py` na przedsionku ekosystemu” |
| Ryzyko 8 | Dane osobowe w zgłoszeniach | naruszenie RODO przy wycieku lub nieusunięciu | decyzja „Moduł `support` jest odbiorcą usunięcia konta i częścią eksportu”, retencja, panel bez treści danych użytkownika, `operator_audit` |
| Ryzyko 9 | Blokada zewnętrzna: DNS i certyfikat `status.danaco-nexus.pl` | krok „Strona stanu” nie kończy się na produkcji | rekord przed wpisem do Caddy (kontrola `certyfikaty serwera Caddy`) |

---

## 17. Sprawy do decyzji właściciela

| Nr | Sprawa | Warianty | Rekomendacja |
|---|---|---|---|
| 1 | Kopie zapasowe (O-12, decyzja 30) | brak (stan dziś) / automatyzacja zatwierdzona przez właściciela (wzorzec `nexus-mail-infra/backup`: RPO 1 h, RTO 30 min; zakres: RocksDB Stalwarta, pliki Nextcloud, bazy z magazynami prawdy) | decyzja wyłącznie właściciela; to rozwiązanie nie tworzy kopii; ryzyko „Brak kopii zapasowych (decyzja właściciela)” odnotowane |
| 2 | Terminy odpowiedzi i dyżur (O-18, decyzja 39) | wartości z rozdziału „Terminy odpowiedzi” / łagodniejsze dla Free / bez terminów dla Free; dyżur: sam właściciel / operator `helpdesk` w godzinach roboczych i właściciel dla `krytyczny` | wartości z rozdziału „Terminy odpowiedzi”, publikacja po 30 dniach pomiaru; operator `helpdesk` w godzinach roboczych, właściciel dla `krytyczny` |
| 3 | Drugi punkt strony stanu | tylko Nexus 1.0 / kopia plików na serwer pomocniczy (rola serwera — sprawa „Rola serwer pomocniczy” planu głównego) / usługa zewnętrzna | etap 1 na Nexus 1.0; po decyzjach „Rola serwer pomocniczy” i „Sieć prywatna vRack i WireGuard” planu głównego kopia plików strony stanu na serwer pomocniczy przez `rsync` po SSH co minutę z DNS przełączanym ręcznie; `danaco-web` odpada (do likwidacji) |
| 4 | Adresy aplikacji (rozstrzygnięcie wiążące „Poddomeny czy ścieżki dla aplikacji”) | poddomeny / ścieżki | nie wpływa na to rozwiązanie: formularz na hoście wystawcy `danaco-nexus.pl`, strona stanu na `status.danaco-nexus.pl` w obu wariantach |

---

## 18. Stan ujednolicenia plików końcowych

Ustalenia tego rozwiązania są naniesione w plikach (2026-10-04):

| Nr | Sprawa | Wersja obowiązująca | Pliki |
|---|---|---|---|
| 1 | formularz kontaktowy | `POST /api/platform/v1/support/kontakt` (rozstrzygnięcie „Prefiks tras”, decyzja „Trasy według rozstrzygnięcia wiążącego „Prefiks tras””) | `docs/architecture/overview.md`, rozdział „Usługi wspólne”, `docs/architecture/website.md`, plan wykonawczy `website` (poza repozytorium), `docs/architecture/ecosystem-structure.md` |
| 2 | kontrola stanu i metryki | `/health/live`, `/health/ready` na porcie usługi `+0`; `/metrics` na porcie wewnętrznym `+1` (procesy dodatkowe `+3`) — rozstrzygnięcie „Kontrola stanu i metryki” | `docs/architecture/platform.md`, plan wykonawczy `platform` (poza repozytorium) (krok „Obserwowalność (wpięcie)”) |
| 3 | moduł `support` jako odbiorca usunięcia | potwierdzenie `…/receipts/platform` i część eksportu `…/parts/platform` (decyzja „Moduł `support` jest odbiorcą usunięcia konta i częścią eksportu”); `platform` w `deletion_consumers` | `docs/architecture/platform.md`, `docs/architecture/identity.md`, `docs/architecture/overview.md`, podrozdział „Usunięcie konta i eksport danych” |
| 4 | dostęp do panelu operatora | bez hosta publicznego (`docs/architecture/platform.md`, rozdział „Sieć prywatna i dostępność panelu operatora”): etap 1 tunel SSH, etap 2 sieć prywatna | `docs/architecture/platform.md`, plan wykonawczy `platform` (poza repozytorium) |
| 5 | porty Nexus One | serwer Sync 9280 / 9281, serwer aktualizacji 9282 / 9283 (`docs/architecture/one.md`, rozdział „Porty składnika”, reguła „Porty” z rozstrzygnięć wiążących) | `docs/architecture/one.md` |
| 6 | nakład tego rozwiązania | 60,5 osd | plan wykonawczy `overview` (poza repozytorium), rozdział „Tematy przekrojowe (liczone raz, poza sumami składników)” |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

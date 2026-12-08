<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/billing.md -->
<!-- Responsibility:   Documents billing.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — płatności i uprawnienia (`platnosci`, repozytorium `nexus-billing`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/billing.md` (para: plan wykonawczy `billing` (poza repozytorium)) |
| Składnik | `platnosci` (identyfikator techniczny `billing`) — subskrypcje Stripe, kredyty, faktury, Nexus Wallet (styk), moduł uprawnień Free/Premium (temat „Model uprawnień Free/Premium”) i rozliczenia (temat „Rozliczenia i płatności”) |
| Repozytorium | `nexus-home/kod/plany-i-platnosci` (moduł uprawnień `apps/api/src/nexus_billing/entitlements/`) |
| Pozycja w tabeli składników | `n = 3` (`docs/architecture/overview.md` rozdz. 0.3); blok portów 9230–9239: produkcja 9230 (API), 9231 (wewnętrzny), 9232 (webhooki Stripe, proces `danaco-nexus-billing-webhooks`), przedsionek składnika 9235/9236, przedsionek ekosystemu 9237/9238 |
| Warstwa | fundament (warstwa 1): Nexus Home, tożsamość, platforma, płatności, system projektowy, witryna, migracja |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdz. 0.4 i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów, kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi i rejestr pakietów. `nexus-billing` jest właścicielem trasy `GET /api/billing/v1/entitlements/{sub}` i zdarzenia `billing.entitlements.changed` (rozstrzygnięcie 7). Tabela podaje wartości tego składnika.

| Element | Wartość dla `platnosci` |
|---|---|
| Identyfikator kodu, pozycja `n` | `billing`, 3 |
| Repozytorium | `nexus-home/kod/plany-i-platnosci` (moduł uprawnień `apps/api/src/nexus_billing/entitlements/`) |
| Porty produkcji | 9230 HTTP (trasy klienta `/api/billing/v1/*`, `/api/billing/v1/entitlements/me*`, `/health/*`), 9231 wewnętrzny (`/api/billing/v1/internal/*`, `GET /api/billing/v1/entitlements/{sub}`, `/metrics`), 9232 — proces `webhooks` (`POST /api/billing/v1/webhooks/stripe` i pętle w tle) |
| Porty przedsionków | przedsionek składnika 9235 / 9236, przedsionek ekosystemu 9237 / 9238; proces `webhooks` w obu przedsionkach z puli 9460–9499 |
| Konta, bazy, Valkey | `nexus-billing` (UID 1103), `nexus-billing-test`, `nexus-billing-przedsionek`; bazy `nexus_billing`, `nexus_billing_test`, `nexus_billing_przedsionek`; role `nexus_billing_app`, `nexus_billing_migrator`; klucze `billing:*` |
| Jednostki | `danaco-nexus-billing`, `danaco-nexus-billing-webhooks`, `danaco-nexus-billing-raport-marzy.{service,timer}`, `danaco-nexus-billing-migracje` (warianty `-test`, `-przedsionek`) |
| Hosty (wariant poddomen) | `billing.danaco-nexus.pl` (trasy klienta i webhook Stripe; bez interfejsu), `billing.test.danaco-nexus.pl`, `billing.przedsionek.danaco-nexus.pl` |
| Tokeny | `aud` = `nexus-billing`; zakres `nexus.billing` (każde konto, także Free); zakres wewnętrzny `nexus.billing.internal` z listą `x-nexus-clients`; klient `nexus-billing-service` (procesy API, `webhooks` i polecenie `nexus-billing-cli`) |
| Zdarzenia | wydawca `billing.*` (strumień `nexus:events:billing`, katalog `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”); grupy odbiorcze `billing.events` (`identity.*`) i `billing.funnel` (zdarzenia lejka `<id>.premium_extension.*`) |

Plik ma dwie części z własną numeracją rozdziałów: **część „Płatności, kredyty i rozliczenia”** (temat „Rozliczenia i płatności”, rozwiązanie w `docs/adr/0003-billing-and-payments.md`) i **część „Model uprawnień Free/Premium”** (temat „Model uprawnień Free/Premium”, `docs/adr/0002-free-premium-entitlements.md`). Plan wykonawczy obu części (rozdz. 3) jest w plan wykonawczy `billing` (poza repozytorium); kroki mają tytuły: od „Szkielet `nexus-billing`” … do „Most przejściowy monolitu Nexus AI” i od „Katalog cech” … do „Wydanie”; kroki innych planów zapisuje się `<składnik>.<numer>` (`docs/architecture/overview.md` rozdz. 0.5). Gdy `docs/adr/0003-billing-and-payments.md` lub `docs/adr/0002-free-premium-entitlements.md` podaje kształt bardziej szczegółowy (na przykład DDL), obowiązuje kształt z rozwiązania, a ten plik wskazuje jego miejsce.

## 1. Rola, zakres Free/Premium i ochrona danych

### 1.1 Rola

`nexus-billing` jest jedynym źródłem prawdy o planie konta i jedynym miejscem kontaktu ze Stripe. Prowadzi subskrypcje planów z `docs/architecture/overview.md`, załącznika „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” (miesięczne i roczne), kredyty (rezerwacja, obciążenie, zwolnienie — kontrakt dla usług Premium w części „Płatności, kredyty i rozliczenia” rozdz. 4), faktury i VAT, lejek zakupowy oraz moduł uprawnień: katalog cech i limitów (`catalog/tiers.yaml`), stan konta, migawkę uprawnień publikowaną zdarzeniem `billing.entitlements.changed` i trasy odczytu dla usług. Tożsamość kopiuje migawkę do oświadczeń tokenu; aplikacje egzekwują ją bibliotekami `nexus-entitlements` / `@nexus/entitlements`.

### 1.2 Zakres planów (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”)

| Obszar | Free | Personal Standard | Plany z Agentem Nexus (Personal Premium, Professional, Business, Ultra AI) |
|---|---|---|---|
| Plan | `free` (konto potwierdzone, nie próbne: `nexus_active=true`) | `standard` (`nexus_plan=standard`) | `premium`, `professional`, `business`, `ultra` (`nexus_plan=premium`); bez okresu próbnego; bez sprzedaży miejsc |
| Limity (`tiers.yaml`) | `storage.bytes` 0, `mail.bytes` 52428800, `wallet.files_bytes` 10485760, `chat.attachment_max_bytes` 10485760, `mail.mailboxes` 1, `home.devices` 5, `mail.send_per_day` 100, `search.web_per_day` 200 | `storage.bytes` 104857600 (pliki, zdjęcia, poczta, bilety) | `storage.bytes` 1 GB / 2 GB / 4 GB / 2 GB; kredyty na okres 4 000 / 20 000 / 20 000 / 80 000 (wewnętrzne) |
| Usługi AI i kredyty | brak (402 `wymagany-premium`, `reason=plan_without_ai`) | brak (jak Free) | kredyty z rezerwacją i obciążeniem; 402 `brak-kredytow` z propozycją wyższego planu albo przedłużenia dostępu |
| Płatności | zakup planu (Stripe Checkout) | zakup, zmiana planu, portal klienta Stripe, faktury, Nexus Wallet | jak wyżej |
| Ceny i okres | — | netto + 23% VAT; miesięcznie albo rocznie (11 × cena miesięczna); kwota z VAT na ekranie zakupu i w kasie Stripe | jak wyżej |

Webhook Stripe: `POST /api/billing/v1/webhooks/stripe` — proces `danaco-nexus-billing-webhooks` (port 9232). Metadane obiektów Stripe: `nexus_sub` (= `sub`), `nexus_source`, `nexus_plan_code`, `nexus_period`. Trasy: `/api/billing/v1/entitlements/me*`, `GET /api/billing/v1/entitlements/{sub}` (tylko port wewnętrzny), `/api/billing/v1/internal/entitlements/{lookups,{sub}/reservations,{sub}/usage/{metric},{sub}/overrides/{feature}}`, `/api/billing/v1/internal/credit-reservations` (+`heartbeat`/`capture`/`release`), `credit-balances`, `credit-rates`, `credit-grants`, `/api/billing/v1/internal/import/*`.

### 1.3 Bezpieczeństwo i RODO w skrócie

- Usunięcie konta: `nexus-billing` jako odbiorca `identity.account.deleted` anuluje subskrypcję, anonimizuje klienta Stripe z zachowaniem faktur i księgi (obowiązek ustawowy przechowywania dokumentów księgowych) i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/billing`.
- Eksport: część `billing` (subskrypcje, faktury, ruchy kredytów) przez `PUT /api/identity/v1/internal/exports/{id}/parts/billing`.
- Klucze Stripe wyłącznie w sekretach `nexus-billing` (0600); środowiska `test` i `przedsionek` odrzucają klucz `*_live_*` przy starcie.

Co składnik przejmuje z Nexus AI (`platnosci/*`, `usuwanie_konta.py`, lejek) — część „Płatności, kredyty i rozliczenia” rozdz. 2.7 i część „Model uprawnień Free/Premium” rozdz. 2.14.

# Część „Płatności, kredyty i rozliczenia” (temat „Rozliczenia i płatności”)

Wymagania `docs/adr/0013-security-and-gdpr.md` (krok `r13.18`): pole `legal_ack_version` w `POST /api/billing/v1/checkout-sessions` — zakup bez potwierdzenia bieżącej wersji dokumentów — `422 walidacja`, brak sesji Stripe; odbiorca `identity.account.deleted` anonimizuje klienta Stripe, faktury i księga kredytów zostają z pseudonimem.

## 2. Architektura

### 2.1 Stan wyjściowy (odczyt kodu Nexus AI `1166b63a`)

#### 2.1.1 Plany

| Element | Fakt | Źródło |
|---|---|---|
| Katalog planów | trzy plany sprzedażowe `osobisty`, `pro`, `zespol` (nazwa „Grupa”) + plan wewnętrzny `bez_limitu` („Właściciel”, poza cennikiem i Stripe) | `platnosci/plany.py:96-200` |
| Limity w katalogu | `osobisty`: `zadania_rownolegle` 4, `kredyty_okresowo` 4000, `przestrzen_mb` 1024, `skrzynki_poczty` 1; `pro`: 8 / 20 000 / 2048 / 10, wersje i synchronizacja; `zespol`: 8 / 20 000 / 2048 na osobę / 10, `oplata_za_miejsce=True`, `konta` 5 jako wartość zastępcza | `plany.py:96-185` |
| Okres próbny | nie jest osobnym planem: tryb planu `osobisty` — 7 dni, 300 kredytów, 100 MB, bez poczty, synchronizacji i wersji; karta podawana od razu | `plany.py:39-47, 122-125` |
| Ceny | kwoty z `DANACO_NEXUS_2_BILLING_AMOUNTS` (grosze), identyfikatory cen z `DANACO_NEXUS_2_BILLING_PRICES` (`plan:okres=price_…`, `miejsca:okres=price_…`); okresy `miesiac`, `rok`; pakiety kredytów wycofane 28.09.2026 (klucz `pakiet:` pomijany) | `konfiguracja.py:1-120` |
| Cennik witryny | `cennik.json`: `osobisty` 89 zł, `pro` 249 zł, `grupa` 249 zł + 49 zł/użytkownika (2–20), tylko okres miesięczny; przedłużenia 20/50/100/150/200 zł | `danaco-nexus-pl/src/dane/cennik.json` |
| **Rozbieżności** | `cennik.json` ma `zadaniaNaraz` 1 / 4 / 8, katalog aplikacji 4 / 8 / 8; kod planu Grupa: `grupa` (witryna) wobec `zespol` (aplikacja); witryna nie zna ceny rocznej | `cennik.json:15,42,66`; `plany.py:103,135,166` |
| Kontrola spójności oferty | `fakty.py` buduje wiążące fakty z katalogu i porównuje liczby w tekstach powierzchni (aplikacja, portal, cennik) | `fakty.py:1-30, 939-1176` |
| Oświadczenia planu dziś | `nexus_plan` = kod planu (`osobisty`/`pro`/`zespol`/`bez_limitu`) albo `null`; `nexus_active` tylko dla `aktywna` i `zalegla` (okres próbny i gość: `false`) | `oidc/roszczenia.py:21-75` |
| Dane produkcji (inwentarz migracji) | 23 wiersze `platnosci_subskrypcje` (konto istniejące 1, właściciel instalacji 1 — `bez_limitu`, osierocone 21), **0 klientów i 0 subskrypcji Stripe**, 0 faktur, 0 Grup; 81 sald (suma 1 154 987, w tym osierocone 78 z sumą 42 698), 128 ruchów księgi (suma zmian = suma sald) | (migracja z Nexusa 1.0 – poza planem 2.0) rozdz. 2.3 |

#### 2.1.2 Stany subskrypcji

| Stan Nexusa (`platnosci_subskrypcje.status`) | Stan Stripe | Uprawnia do limitów planu | Daje `nexus_active` |
|---|---|---|---|
| `brak` | — | nie | nie |
| `probna` | `trialing` | tak (zakres próbny) | nie |
| `aktywna` | `active` | tak | tak |
| `zalegla` | `past_due`, `unpaid` | tak (okres łaski) | tak |
| `anulowana` | `canceled`, `incomplete_expired`, `paused` | nie | nie |
| `niepelna` | `incomplete` | nie | nie |

Źródła: `model.py:22-29`, `uslugi.py:54-63`, `oidc/roszczenia.py:23`. Jedna subskrypcja na konto (`uzytkownik` UNIQUE), kolejność zdarzeń pilnowana polem `zdarzenie_at` pod blokadą wiersza (`uslugi.py:105-155`). Okres próbny tylko raz na konto i klienta Stripe (`uslugi.probny_wykorzystany`, `:413-444`).

#### 2.1.3 Kredyty

| Element | Fakt | Źródło |
|---|---|---|
| Jednostka | kredyt = jednostka pracy agenta, nie pieniądz; użytkownik nie widzi liczby, tylko udział zużycia (pasek) | `kredyty.py:1-10, 452-475` |
| Saldo | `platnosci_kredyty` (PK `owner_id`): `saldo`, `przydzielone`, `zuzyte` | `kredyty.py:87-96` |
| Księga | `platnosci_kredyty_ruchy`: `zmiana`, `saldo_po`, `powod`, `opis`, `run_id`, `szczegoly`, `klucz_stripe` (indeks unikalny częściowy — idempotencja przydziałów ze Stripe) | `kredyty.py:99-128` |
| Powody przydziału | `start`, `okres-probny`, `plan`, `odnowienie`, `konto-testowe`; zakup: `zakup`; zużycie: `przebieg` | `kredyty.py:82-84`, `zdarzenia.py:212,235` |
| Przelicznik | 1 kredyt / 1000 żetonów wejścia (z odczytem pamięci podręcznej), 5 / 1000 wyjścia, minimum 1; dopłaty `KOSZT_NARZEDZI` (14 narzędzi, 2–20 kredytów); stawki nadpisywalne `DANACO_NEXUS_2_KREDYT_*` | `kredyty.py:30-79, 152-167` |
| Sprawdzenie przed pracą | `sprawdz_przed_zleceniem`: saldo ≥ `PROG_ZLECENIA` (1), konto bez historii dostaje przydział startowy | `kredyty.py:395-407`; wywołanie `api/conversations.py:503` |
| Obciążenie | po zakończeniu przebiegu: `koszt_przebiegu(usage, narzędzia)` i `obciaz` na koncie rozliczeniowym; saldo przycinane do zera (`faktyczna = -min(-zmiana, saldo)`) | `agent/runner.py:1518-1534`; `kredyty.py:247` |
| Strażnik w trakcie | co `run_check_s` sumuje koszt trwających przebiegów konta (`_w_toku`, w pamięci procesu) i zatrzymuje przy `saldo − suma < 0` albo przekroczeniu pułapu | `agent/runner.py:2030-2070` |
| Pułapy | `DANACO_NEXUS_2_RUN_CREDIT_CAP` „gosc=…,probny=…,osobisty=…,*=…”, bez wpisu brak pułapu (decyzja decyzja 12) | `pulapy.py` |
| Limit zadań naraz | liczony w `api/conversations.py:568-585` (409), dla Grupy wspólny (`konta_wspolnego_limitu_zadan`) | `conversations.py`, `grupy.py:211` |
| Doładowanie | tylko kwoty 20/50/100/150/200 zł, 30 kredytów za złotówkę, Checkout `mode=payment` z metadaną `doladowanie` | `kredyty.py:425-449`, `uslugi.py:771-832` |
| Ostrzeżenia | 85 % zużycia albo wyczerpanie — wiadomość raz na okres | `kredyty.py:58`, `powiadomienia.py:763-808` |
| Alarm | płatność starsza niż 60 min bez przydziału w księdze — błąd kontroli `doctor --cykliczny` | `alarm_przydzialu.py` |

#### 2.1.4 Grupa

`grupy`, `grupy_czlonkowie` (UNIQUE `uzytkownik_id`), `grupy_zaproszenia` (PK `token_hash`) w `models/grupy.py`. Konto rozliczeniowe członka = założyciel (`grupy.konto_rozliczeniowe`, `:145`); miejsca = ilość pozycji ceny `miejsca:<okres>` w subskrypcji (`uslugi._miejsca_subskrypcji`, `:905`), zakres 2–20 (`uslugi.py:336-337`); zmiana planu z Grupą i na Grupę za przełącznikiem `DANACO_NEXUS_2_PLATNOSCI_ZMIANA_GRUPY` (domyślnie wyłączona, `konfiguracja.py:96-99`). Na produkcji 0 Grup (migracja z Nexusa 1.0 — poza planem 2.0).

#### 2.1.5 Webhooki

| Element | Fakt | Źródło |
|---|---|---|
| Podpis | HMAC-SHA256 nad `t.treść`, okno 300 s, jeden sekret | `podpis.py` |
| Dziennik | `platnosci_zdarzenia` (PK = identyfikator zdarzenia Stripe), stany `przyjete`, `w_toku`, `przetworzone`, `pominiete`, `blad`, `porzucone`; `stan_przed` dla wiadomości po ponowieniu | `model.py:120-142` |
| Obsługiwane typy | `checkout.session.completed`, `customer.subscription.created/updated/deleted/trial_will_end`, `invoice.paid`, `invoice.payment_failed`, `invoice.payment_action_required`, `invoice.upcoming` | `zdarzenia.py:67-77, 491-501` |
| Ponawianie | pętla procesu roboczego co 300 s, paczka 20, przerwy 1/5/15/60/180/360/720 min, `PROBY_MAX` 8, osierocone po 10 min | `zdarzenia.py:56-65`, `worker.py:77` |
| Wspólne konto Stripe | konto Stripe dzielone z danaco-lex.pl i e-kancelaria.app; zdarzenia bez konta Nexusa — `pominiete` | `docs/platnosci/README.md:252-266`, `zdarzenia.py:97-158` |
| Wskazanie konta | `metadata.uzytkownik` (UUID, adres e-mail albo login administratora), `client_reference_id`, `subscription_details.metadata` / `parent.subscription_details.metadata`, potem `stripe_customer_id` | `zdarzenia.py:80-158` |

#### 2.1.6 Faktury i VAT

Faktury wystawia Stripe; Nexus przechowuje kopię (`platnosci_faktury`: numer, kwota brutto w groszach, stan, adres PDF i strony). Kasa zbiera NIP i adres (`tax_id_collection`, `billing_address_collection=required`, `uslugi.parametry_kasy`, `:365-380`, za przełącznikiem zbierania NIP i adresu). Brak `automatic_tax` w kodzie. Raport marży zakłada parametr `stawka_vat_proc` z opisem „brak = 0: spółka poza rejestrem podatników VAT” (`lejek/marza.py:58-59`) — **status VAT spółki: NIEZNANE — do decyzji właściciela**.

#### 2.1.7 Naprawy audytu 06 w obszarze płatności

| Błąd (waga po weryfikacji; numer w mapie `docs/architecture/overview.md`, załącznik „Mapa błędów audytu 06 na składniki i kroki”) | Stan dziś | Gdzie w tym planie |
|---|---|---|
| `deploy/zapisz-stripe.sh` bez `umask 077`, bez kontroli konta, zapis za dowiązaniem, rozwinięcie `$`/`` ` ``/`\` w `nexus.env`, pliki roota po uruchomieniu przez root (NISKI; nr 25) | łatka w audycie, test 6/7 czerwonych → 7/7 | krok „Sekrety” planu płatności, rozdz. 2.8 (zapis przez `nexus-platform` `serwer/sekrety.py`, przypadki testowe z tego dokumentu) |
| Moduły Obrazy/Tłumacz/Wycinanie bez kredytów i bez limitu na konto (WYSOKI; nr 57) | `tworczy/zadania.py:137-191` bez sprawdzenia i obciążenia; test T5: brak ruchu w księdze, 202/202/202 | krok „Rezerwacje i obciążenia kredytów” (kontrakt), rozdz. 4 (kryteria: „zadanie `kind=tool` od rezerwacji do `capture`”, „trzy równoległe rezerwacje `tool` jednego konta”) |
| Szybka akcja rozszerzenia bez limitu i z obciążeniem po fakcie (ŚREDNI; nr 59) | `rozszerzenie.py:97-123`; test równoległych akcji: saldo 3, dwie akcje — 200/200, druga obciążona 1 zamiast 2 | krok „Rezerwacje i obciążenia kredytów”, rozdz. 4 (kryteria: „dwa równoległe wywołania modelu szybkiej akcji przy saldzie na jedno”, „trzy równoległe `quick_action` przy dużym saldzie”) |
| Wyścig pierwszego przydziału: `IntegrityError` na `platnosci_kredyty.owner_id` (obserwacja) | `_zapisz_ruch` zakłada wiersz bez obsługi konfliktu | krok „Księga kredytów” i „Rezerwacje i obciążenia kredytów” (kryterium „50 równoległych pierwszych rezerwacji świeżego konta Premium”) |
| Po wznowieniu koszt narzędzi naliczany ponownie (ŚREDNI, właściciel `agent-nexus`; nr 40) | `obciaz` nie jest idempotentne | kontrakt: klucz idempotencji obciążenia (rozdz. 4.4), test „przebieg wznowiony 2 razy z powtórzonymi `tool_call_ids`” |
| Pliki wynikowe agenta poza limitem przestrzeni (ŚREDNI, właściciel `agent-nexus`; nr 58) | brak licznika wspólnego | `PUT /api/billing/v1/internal/entitlements/{sub}/usage/{metric}` i `POST /api/billing/v1/internal/entitlements/{sub}/usage/{metric}/increments` (rozdz. 2.4.2), licznik `usage_counters` (część „Model uprawnień Free/Premium”) |
| Raport marży niezainstalowany (WYSOKI, właściciel `platforma`; nr 16) | brak `raport-marzy` | krok „Faktury, VAT, lejek i raport marży” (jednostka `billing-raport-marzy` w repozytorium `nexus-billing`, na liście „timery obowiązkowe” `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”) |

### 2.2 Cel i miejsce w ekosystemie

`nexus-billing` jest jedynym miejscem, które: rozmawia ze Stripe (jedyny posiadacz klucza Stripe — także w migracji); przechowuje subskrypcje, faktury i księgę kredytów; wylicza, jaki plan handlowy i jaki stan opłacenia ma konto; prowadzi rezerwacje i obciążenia kredytów za pracę Agenta Nexus i usług Premium. W tym samym repozytorium i tej samej bazie działa moduł uprawnień `entitlements` (decyzja „Usługa uprawnień w `nexus-billing`, nie w `nexus-identity`” części „Model uprawnień Free/Premium”): silnik migawek uprawnień, katalog cech, rezerwacje limitów i liczniki zużycia. Część „Płatności, kredyty i rozliczenia” opisuje płatności i wspólne elementy repozytorium; znaczenie pól uprawnień i katalog cech opisuje część „Model uprawnień Free/Premium”.

`nexus-billing` nie decyduje o cenach ani mapowaniu planów na Free/Premium (temat „Cennik i lejek”), nie nadaje znaczenia oświadczeniom (część „Model uprawnień Free/Premium”), nie wysyła wiadomości (temat „Powiadomienia w ekosystemie Nexus”), nie prowadzi organizacji, członkostwa ani zaproszeń Grupy (`nexus-identity` — `docs/architecture/identity.md`, `nexus-workspace` — `docs/architecture/workspace.md`), nie ma własnych ekranów (widok „Plan i płatności” należy do Nexus Home — `docs/architecture/home.md`; Nexus Wallet — `docs/architecture/wallet.md`). Free nie zawiera AI: konto bez uprawnienia Premium nie dostaje rezerwacji kredytów (402 `wymagany-premium`).

### 2.3 Repozytorium i moduły

Repozytorium `nexus-home/kod/plany-i-platnosci`; **Python 3.12.14** (wersja z `nexus-platform/wersje-narzedzi.toml`, kontrola jakości 1 `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”; `pyproject.toml`: `requires-python = "==3.12.*"`, `.python-version` = `3.12`, `uv.lock`), FastAPI, SQLAlchemy 2 (async), asyncpg, Alembic, Pydantic 2, `httpx`; bez biblioteki `stripe` (decyzja z `docs/platnosci/README.md` rozdz. 1 utrzymana). Repozytorium nie zawiera ekranów; zawiera generowanych klientów API i klientów uprawnień (część „Model uprawnień Free/Premium”). Pakietu interfejsu w `nexus-billing` nie ma: widoki „Plan i płatności” powstają wyłącznie w `nexus-home/nexus-home-app/apps/home-web/src/features/plan/` (krok „Plan i płatności w `features/plan`” planu Nexus Home) i wołają `nexus-billing` przez BFF Nexus Home klientem `@nexus/billing-client`.

```
nexus-billing/
├── config/catalog/cennik.json              jedyne źródło cen i parametrów handlowych planów (treść: temat „Cennik i lejek”); przeniesione z danaco-nexus-pl
├── config/catalog/cennik.schema.json       schemat JSON (walidowany w kontroli jakości; kształt wymagany przez `docs/architecture/website.md` rozdz. 6.2)
├── apps/api/src/nexus_billing/
│   ├── app_public.py                FastAPI na porcie HTTP: trasy klienta /api/billing/v1/*, /api/billing/v1/entitlements/me*, /health/*
│   ├── app_internal.py              FastAPI na porcie wewnętrznym: trasy usług /api/billing/v1/internal/* (`docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”), /api/billing/v1/internal/import/*, /api/billing/v1/internal/queues*
│   ├── app_webhooks.py              FastAPI na porcie webhooków: POST /api/billing/v1/webhooks/stripe
│   ├── config.py                    ustawienia DANACO_NEXUS_2_BILLING_*, odczyt sekretów z $CREDENTIALS_DIRECTORY
│   ├── db.py, models/               modele tabel z rozdz. 2.5
│   ├── auth/                        weryfikacja tokenów użytkownika (JWKS nexus-identity) i tokenów usług (zakresy nexus.billing.internal)
│   ├── idempotency.py               Idempotency-Key wg `docs/architecture/overview.md`, załącznik „Idempotencja (`Idempotency-Key`)” (tabela idempotency_requests)
│   ├── problems.py                  problem+json z katalogu nexus-platform/contracts/problemy.json
│   ├── stripe/client.py             KlientStripe (protokół) + KlientHttpStripe (REST, httpx)
│   ├── stripe/signature.py          weryfikacja Stripe-Signature, wiele sekretów
│   ├── catalog/                     wczytanie cennik.json, zgodność z cenami Stripe, fakty planów, budowa cennika dla witryny
│   ├── subscriptions/               stany, Checkout, Portal klienta, zmiana planu, okres miesięczny i roczny, kupony
│   ├── webhooks/                    przyjęcie, dziennik, przejęcie, ponawianie, obsługa typów
│   ├── credits/ledger.py            księga i saldo
│   ├── credits/pricing.py           cennik modeli Anthropic, marża z konfiguracji, koszt z pól usage, kontrola i rozliczenie wywołań API (rozdz. 4.7)
│   ├── credits/rates.py             KOSZT_NARZEDZI (programy serwera) i jednostki mediów (sprawa „Ceny pozycji niebędących kosztem Anthropic”)
│   ├── credits/reservations.py      rezerwacje kredytów, limity w trakcie (wiersz limit_reservations przez entitlements/reservations.py w tej samej transakcji), obciążenia, zwolnienia, wygaszanie
│   ├── credits/run_caps.py          pułapy jednego zadania (z pulapy.py)
│   ├── credits/top_ups.py           doładowania kwotami z cennik.json
│   ├── organizations/               projekcja org_roles z identity.organization.membership_changed (organizacje Business, bez miejsc)
│   ├── entitlements/                moduł uprawnień (projekt i semantyka: część „Model uprawnień Free/Premium” rozdz. 2.2):
│   │   ├── catalog/                 features.yaml, tiers.yaml — jedyne źródło liczb limitów (ładowane do plans.limits)
│   │   ├── engine.py                migawka konta: stan subskrypcji → poziom → organizacja → nadpisania
│   │   ├── api.py                   /api/billing/v1/entitlements/me*, /catalog, /{sub}, POST /lookups, /{sub}/overrides/{feature}
│   │   ├── reservations.py          rezerwacje limitów ilościowych (POST /api/billing/v1/internal/entitlements/{sub}/reservations, tabela limit_reservations)
│   │   ├── usage.py                 liczniki zużycia (PUT /api/billing/v1/internal/entitlements/{sub}/usage/{metric}, POST …/usage/{metric}/increments)
│   │   └── events.py                billing.entitlements.changed, billing.usage.threshold_reached (przez events/outbox.py)
│   ├── invoices/                    kopia faktur, VAT z faktur Stripe, miejsce na KSeF (sprawa „KSeF”)
│   ├── wallet/                      zestawienia tylko do odczytu dla Nexus Wallet i panelu operatora
│   ├── funnel/                      pomiar lejka i raport marży (z lejek/)
│   ├── migration_import/            trasy /api/billing/v1/internal/import/* (kontrakt migracji, rozdz. 6)
│   ├── events/outbox.py, payloads.py   jedna tabela event_outbox dla wszystkich zdarzeń billing.*; schematy danych
│   ├── events/consumers.py          odbiór identity.* (idempotentny po id koperty)
│   ├── accounts/deletions.py        reakcja na identity.account.deleted i przyjęcie koperty identity.account.deleted
│   ├── checks/                      kontrole gotowości: zdarzenia porzucone, płatność bez przydziału, opóźnienie outbox, ceny
│   ├── background.py                pętle w procesie webhooków: ponawianie, wygaszanie rezerwacji, outbox, alarm przydziału
│   └── cli.py                       nexus-billing-cli: przydział ręczny, konto testowe, raport marży, porównanie cienia
├── packages/clients-python/                  pakiet nexus-entitlements (część „Model uprawnień Free/Premium”) + nexus-billing-client (kredyty, generowany z OpenAPI)
├── packages/clients-typescript/              @nexus/entitlements (część „Model uprawnień Free/Premium”) + @nexus/billing-client (dla BFF Nexus Home i Nexus Wallet)
├── openapi/openapi.json             OpenAPI 3.1 generowany z kodu (`docs/architecture/overview.md`, załącznik „Adresy, format, opis”); kontrola jakości: zgodność i oasdiff breaking
├── contracts/zdarzenia/*.schema.json   schematy JSON danych zdarzeń billing.*
├── contracts/entitlements/          przypadki testów kontraktowych (część „Model uprawnień Free/Premium”); lista zależności zakazanych w Free tylko w nexus-platform/contracts/free-bez-ai.json
├── contracts/credits/               przypadki kryteriów z rozdz. 4.6 (od „rezerwacja `run` konta Free” do „`identity.account.deleted` w trakcie przebiegu”) jako scenariusze dla atrapy usług Premium
├── deploy/sekrety.json              manifest nazw sekretów dla serwer/sekrety.py: nazwy, wzorce, okres rotacji
├── deploy/systemd/                  danaco-nexus-billing, -webhooks, -raport-marzy.{service,timer}; warianty -test i -przedsionek renderuje nexus-platform z rejestru (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora” rozdz. 5.1)
├── tests/                           jednostkowe, PostgreSQL, nagrane zdarzenia Stripe, kontraktowe
└── docs/                            README, KREDYTY, FAKTY (generowany), runbook sekretów
```

Jednostki systemd i porty (rejestr `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora” rozdz. 5.3, wiersz 3; konwencja `docs/architecture/overview.md`, załącznik „Konwencja środowisk”):

| Jednostka | Rola | Port | Wystawienie |
|---|---|---|---|
| `danaco-nexus-billing` | API: trasy klienta i `/health/*` (port HTTP), trasy usług, importu i kolejek oraz `/metrics` (port wewnętrzny) | 9230 HTTP, 9231 wewnętrzny | Caddy `nexus-billing.caddy` (host `billing.danaco-nexus.pl`): `/api/billing/v1/*` — 9230; `/health/*` i `^/api/billing/v1/internal/` — `respond 404`; 9231 tylko `127.0.0.1` |
| `danaco-nexus-billing-webhooks` | przyjmowanie webhooków Stripe oraz pętle w tle (ponawianie zdarzeń, wygaszanie rezerwacji, publikacja `event_outbox`, alarm przydziału) | 9232 | Caddy: `/api/billing/v1/webhooks/stripe` — 9232 (bez tokenu, `request_body { max_size 1MB }`) |
| `billing-raport-marzy` / `.timer` | tygodniowy raport marży | — | — |
| `billing-migracje` | migracje Alembic rolą `nexus_billing_migrator` przy wdrożeniu | — | — |

Środowiska według konwencji `docs/architecture/overview.md`, załącznik „Konwencja środowisk” (przyrostek `test` = przedsionek ekosystemu, przyrostek `przedsionek` = przedsionek składnika; pozycja składnika n = 3):

| Element | Produkcja | Przedsionek ekosystemu | Przedsionek repozytorium |
|---|---|---|---|
| Identyfikator środowiska (`DANACO_NEXUS_2_BILLING_ENVIRONMENT`, `--srodowisko`) | `produkcja` | `test` | `przedsionek` |
| Jednostki | `danaco-nexus-billing`, `danaco-nexus-billing-webhooks`, `danaco-nexus-billing-raport-marzy.{service,timer}` | `danaco-nexus-billing-test`, `danaco-nexus-billing-webhooks-test`, `danaco-nexus-billing-raport-marzy-test.{service,timer}` | `danaco-nexus-billing-przedsionek`, `danaco-nexus-billing-webhooks-przedsionek`, `danaco-nexus-billing-raport-marzy-przedsionek.{service,timer}` |
| `target` składnika | `danaco-nexus-billing.target` | `danaco-nexus-billing-test.target` | `danaco-nexus-billing-przedsionek.target` |
| Konto systemowe | `nexus-billing` (UID 1103) | `nexus-billing-test` (UID 1203) | `nexus-billing-przedsionek` (UID 1303) |
| Baza / klaster | `nexus_billing` (5436) | `nexus_billing_test` (5434) | `nexus_billing_przedsionek` (5434) |
| Rola aplikacji / migracji | `nexus_billing_app` / `nexus_billing_migrator` | `nexus_billing_test_app` / `nexus_billing_test_migrator` | `nexus_billing_przedsionek_app` / `nexus_billing_przedsionek_migrator` |
| Valkey: użytkownik, prefiks | `nexus_billing`, `billing:*` | `nexus_billing_test`, `test:billing:*` | `nexus_billing_przedsionek`, `przedsionek:billing:*` |
| Porty: HTTP / wewnętrzny / webhooki | 9230 / 9231 / 9232 | 9237 / 9238 / z puli 9460–9499 | 9235 / 9236 / z puli 9460–9499 |
| Katalog środowiska i sekrety | `<katalog środowisk>/production/nexus-home` (`sekrety/`) | `…/srodowiska/test/billing/` | `…/srodowiska/przedsionek/billing/` |
| Klucz Stripe | `rk_live_…` (etap przełączenia) | `rk_live_…` — środowisko testerów z prawdziwymi płatnościami (decyzja właściciela 04.10.2026, sprawa „Tryb live przed przełączeniem”); własny punkt webhooka i filtr `metadata.nexus_env=test` | wyłącznie `rk_test_…` |
| Uruchomienie | stałe | stałe (`danaco-nexus-test.target`) | na żądanie potoku, sprzątane po 24 h |

Port `/metrics`: wewnętrzny 9231 (`docs/architecture/overview.md`, załącznik „Konwencja środowisk”). Rola aplikacji bez superużytkownika; DDL wyłącznie rolą `_migrator` w jednostce migracji. Valkey: użytkownik `nexus_billing` z prefiksem `billing:*` — wyłącznie sygnał wybudzenia pętli webhooków (`billing:webhooks:wake`) i liczniki częstotliwości tras klienta; trwałą kolejką webhooków jest tabela `stripe_events` w PostgreSQL (rozdz. 2.5), z której kontrakt kolejek platformy czyta stan.

### 2.4 Interfejsy

#### 2.4.0 Przestrzenie tras

| Przestrzeń | Port | Uwierzytelnienie | Zastosowanie |
|---|---|---|---|
| `/api/billing/v1/*` | HTTP 9230 (przez Caddy) | token dostępu użytkownika, `aud=nexus-billing`, zakres `nexus.billing` (BFF Nexus Home i Nexus Wallet przekazują token użytkownika) | trasy klienta |
| `/api/billing/v1/entitlements/me*` | HTTP 9230 | token użytkownika z `aud=nexus-billing` i zakresem `nexus.billing` albo `nexus.home`; trasy `GET` przyjmują także `nexus.billing.read` i `nexus.home.read` (przeglądarka Nexus One) | migawka uprawnień konta (część „Model uprawnień Free/Premium” rozdz. 2.6.1) |
| `GET /api/billing/v1/entitlements/{sub}`, `/api/billing/v1/internal/*` | wewnętrzny 9231, tylko `127.0.0.1` | token usługi `client_credentials` + `private_key_jwt`, `aud=nexus-billing`, zakres `nexus.billing.internal`, klient z listy `x-nexus-clients` trasy | kontrakty między usługami: rezerwacje kredytów, uprawnienia, liczniki, import migracji |
| `/api/billing/v1/internal/queues*`, `GET /api/billing/v1/internal/accounts/{sub}` | wewnętrzny 9231 | token `nexus-platform-service` z zakresem `nexus.billing.internal` | trasy operacyjne platformy: kontrakt kolejek, widok konta dla panelu operatora |
| `/health/live`, `/health/ready` | HTTP 9230, tylko `127.0.0.1` (Caddy odpowiada 404) | bez tokenu; żądanie z nagłówkami proxy — 403 | kontrola stanu dla `nexus-doctor` i potoku |
| `/metrics` | wewnętrzny 9231 | bez tokenu, tylko `127.0.0.1` | Prometheus |
| `/api/billing/v1/webhooks/stripe` | webhooki 9232 (przez Caddy) | podpis `Stripe-Signature` | webhook Stripe |

Zasady wspólne wszystkich przestrzeni (`docs/architecture/overview.md`, załącznik „Konwencje API”): błędy RFC 9457 z katalogu typów `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”, pola snake_case, kwoty `*_minor` + `currency`, paginacja kursorem (`limit` ≤ 200, `next_cursor`), `X-Request-Id` obowiązkowy w wywołaniach usług, cudze konto — 404, `Idempotency-Key` (UUID) obowiązkowy w każdym `POST`/`PUT` zmieniającym stan.

#### 2.4.1 Trasy klienta `/api/billing/v1/...`

Wywołujący: BFF Nexus Home (`home_api.plan`, `docs/architecture/home.md`) i BFF Nexus Wallet (`docs/architecture/wallet.md`) z tokenem użytkownika; Nexus Wallet woła wyłącznie trasy `GET` (rozdz. 5). Trasy zmieniające stan wymagają `Idempotency-Key` (UUID klienta, przechowywany 24 h).

| Metoda | Trasa | Działanie | Następca (Nexus AI) |
|---|---|---|---|
| GET | `/api/billing/v1/catalog` | publiczny cennik: plany z załącznika „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”, ceny netto miesięczne i roczne ze stawką VAT 23%, możliwość zakupu, kwoty przedłużenia dostępu; bez liczb kredytów, bez danych konta, bez uwierzytelnienia | `GET /api/platnosci/cennik` |
| GET | `/api/billing/v1/subscription` | subskrypcja konta: plan (`tier`), okres (`month`/`year`), stan, `state` (tytuł, komunikat, działanie z `stany.py`), faktura do zapłaty, następny plan w propozycji (`upgrade_tier`) | `GET /api/platnosci/subskrypcja`, `/plany` |
| POST | `/api/billing/v1/checkout-sessions` | `{tier, period, coupon?, accept_terms, immediate_performance}` — `{url, mode: "checkout"\|"portal"}`; `period` ∈ {`month`, `year`}; ceny netto z `tax_behavior=exclusive` — Checkout pokazuje kwotę z VAT przed zapłatą; konto z aktywną subskrypcją dostaje `mode=portal` albo zmianę planu; adresy powrotu ustala serwer (rozdz. 2.4.5) | `POST /api/platnosci/checkout` |
| POST | `/api/billing/v1/checkout-sessions/{session_id}/sync` | uzgodnienie po powrocie z Checkoutu bez czekania na webhook | `POST /api/platnosci/powrot` |
| POST | `/api/billing/v1/plan-changes/preview` | `{tier, period}` — koszt netto i z VAT z `invoices/create_preview`, `token` podglądu (ważny 3600 s) | `POST /api/platnosci/zmiana/podglad` |
| POST | `/api/billing/v1/plan-changes` | `{tier, period, token}`; nieaktualny podgląd — 409 `konflikt` | `POST /api/platnosci/zmiana` |
| POST | `/api/billing/v1/portal-sessions` | `{flow: null\|"subscription_cancel"\|"payment_method_update"}` — `{url}` | `POST /api/platnosci/portal`, `/rezygnacja` |
| POST | `/api/billing/v1/coupons/validate` | `{code}` — rabat albo 422 `walidacja` | `POST /api/platnosci/kupon` |
| GET | `/api/billing/v1/invoices` | faktury z bazy; `?refresh=1` najpierw ze Stripe | `GET /api/platnosci/faktury` |
| GET | `/api/billing/v1/invoices/{invoice_id}` | jedna faktura z adresem strony; adres PDF pobierany ze Stripe przy każdym żądaniu (nie buforowany) | nowe |
| GET | `/api/billing/v1/transactions` | historia transakcji: `kind` ∈ {`subscription_payment`, `top_up`, `refund`, `plan_change`, `failed_payment`}, kwota, data, faktura; filtry `kind`, `from`, `to` | nowe (wymaganie `docs/architecture/wallet.md`) |
| GET | `/api/billing/v1/credits` | `{available: bool, usage_share, period_end, exhausted}` — bez liczb kredytów (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”: liczby nigdy nie trafiają do klienta); dla Free i Personal Standard `{available: false}` | `GET /api/platnosci/kredyty` |
| GET | `/api/billing/v1/credits/ledger` | historia pracy: data, usługa, opis, udział w zakresie okresu — bez liczb kredytów; stronicowanie `cursor`, `limit` ≤ 200; dla planów bez AI 402 `wymagany-premium` | część `GET /api/platnosci/kredyty` |
| POST | `/api/billing/v1/top-ups` | `{amount_minor}` z `cennik.json` `przedluzenie.kwoty` — `{url}` (Checkout `mode=payment`, `invoice_creation.enabled=true`); Free i Personal Standard 402 | `POST /api/platnosci/doladowanie/checkout` |
| GET | `/api/billing/v1/payment-methods` | karty klienta: `brand`, `last4`, `exp_month`, `exp_year`, `default` (Stripe `GET /v1/customers/{id}/payment_methods?type=card`) | nowe |
| GET | `/api/billing/v1/wallet/summary` | zbiorczy widok dla Nexus Wallet (rozdz. 5) | nowe |
| POST | `/api/billing/v1/funnel/source` | źródło pierwszego wejścia konta (za `DANACO_NEXUS_2_BILLING_FUNNEL_SOURCE_ENABLED`) | `POST /api/lejek/zrodlo` |

Trasy uprawnień dla konta na tym samym porcie — `GET /api/billing/v1/entitlements/me`, `/me/services/{service}`, `/me/limits`, `/me/usage`, `POST /me/check`, `GET /api/billing/v1/entitlements/catalog` — projekt i semantyka: część „Model uprawnień Free/Premium” rozdz. 2.6.1. Trasy zapisu (`checkout-sessions`, `plan-changes`, `portal-sessions`, `top-ups`) wymagają świeżego uwierzytelnienia (`auth_time` ≤ 600 s, inaczej `401 wymagane-logowanie` z `reason=reauthentication` i `max_age=600`) i mają limit 10 żądań/min na konto (`docs/adr/0003-billing-and-payments.md`, decyzja 15).

#### 2.4.2 Trasy usług `/api/billing/v1/internal/...` (port wewnętrzny)

| Metoda | Trasa | Zakres usługi | Kto woła | Działanie |
|---|---|---|---|---|
| POST | `/api/billing/v1/internal/credit-reservations` | `nexus.billing.internal` | `nexus-agent`, `nexus-ai`, `nexus-agents`, `nexus-studio`, `nexus-video`, `nexus-audio`, `nexus-builder` (warstwa 3) | rezerwacja kredytów i miejsca w limicie zadań w trakcie przed pracą (rozdz. 4) |
| GET | `/api/billing/v1/internal/credit-reservations/{reservation_id}` | j.w. | j.w. | stan rezerwacji |
| POST | `/api/billing/v1/internal/credit-reservations/{reservation_id}/heartbeat` | j.w. | strażnik przebiegu | przedłużenie ważności + decyzja `continue`/`stop` |
| POST | `/api/billing/v1/internal/credit-reservations/{reservation_id}/capture` | j.w. | j.w. | obciążenie za segment/narzędzie (wielokrotne, idempotentne); `final: true` zamyka rezerwację |
| POST | `/api/billing/v1/internal/credit-reservations/{reservation_id}/release` | j.w. | j.w. | zwolnienie reszty blokady; bez obciążeń — `released`, z obciążeniami — `closed` |
| GET | `/api/billing/v1/internal/credit-balances/{sub}` | j.w. | warstwa 3 | `{billing_account, balance, reserved, available, usage_share, period_end}` |
| POST | `/api/billing/v1/internal/credit-reservations/{reservation_id}/calls` | `nexus.billing.internal` | proxy modelu `nexus-agent` | kontrola przed wywołaniem API: pokrycie wejścia i minimalnej odpowiedzi, `allowed_max_tokens`, blokada wywołania (rozdz. 4.7) |
| POST | `/api/billing/v1/internal/credit-reservations/{reservation_id}/calls/{call_id}/settle` | `nexus.billing.internal` | proxy modelu `nexus-agent` | rozliczenie wywołania z pól `usage` (także przerwanego, z błędem, odrzuconego) |
| GET | `/api/billing/v1/internal/credit-rates` | `nexus.billing.internal` | warstwa 3 (kosztorys, na przykład `?service=video`) | cennik modeli (`pricing_version`), `KOSZT_NARZEDZI`, stawki jednostek, `rates_version`; bez mnożnika marży |
| GET | `/api/billing/v1/entitlements/{sub}` | `nexus.billing.internal` | `nexus-identity` (oświadczenia), wszystkie składniki z backendem | migawka uprawnień: `plan`, `active`, `tier`, `org_id`, `state`, `services`, `limits`, `version` (semantyka: część „Model uprawnień Free/Premium” rozdz. 2.6; pola wymagane przez `docs/architecture/identity.md`, rozdział „Skąd identity bierze plan i preferencje oraz jak je odświeża”) |
| POST | `/api/billing/v1/internal/entitlements/lookups` | j.w. | `nexus-identity`, `nexus-platform/migracje` | migawki do 500 kont w jednym żądaniu `{subs: [sub]}` — `{items: [migawka], not_found: [sub]}` |
| PUT, DELETE | `/api/billing/v1/internal/entitlements/{sub}/overrides/{feature}` | `nexus.billing.internal` | panel operatora (`nexus-platform-service`), polecenie `nexus-billing-cli` (`nexus-billing-service`) | nadpisania (część „Model uprawnień Free/Premium” rozdz. 2.6.2) |
| POST | `/api/billing/v1/internal/entitlements/{sub}/reservations`; POST `…/{sub}/reservations/{id}/commit`; DELETE `…/{sub}/reservations/{id}` | `nexus.billing.internal` | aplikacje z limitami ilościowymi (Cloud, Mail, Photos, Chat, Search, Builder, Agents) i `nexus-identity` (`home.devices`) | rezerwacje limitów w `limit_reservations` (część „Model uprawnień Free/Premium” rozdz. 2.6.2); **nie** dla zadań w trakcie warstwy 3 — te bierze rezerwacja kredytów (rozdz. 4.5 reguła 2) |
| PUT | `/api/billing/v1/internal/entitlements/{sub}/usage/{metric}` | `nexus.billing.internal` | `nexus-cloud` i `nexus-mail` (składowe `storage.bytes`; pliki wynikowe usług Premium leżą w Cloud — audyt nr 58), `nexus-mail` (`mail.mailboxes`), `nexus-identity` (`home.devices`) | pomiar zajętości (stan bezwzględny) `{component, value, measured_at}` do `usage_counters` (część „Model uprawnień Free/Premium” rozdz. 2.10); 409 `konflikt` dla pomiaru starszego niż zapisany |
| POST | `/api/billing/v1/internal/entitlements/{sub}/usage/{metric}/increments` | `nexus.billing.internal` | `nexus-mail` (`mail.send_per_day`), `nexus-search` (`search.web_per_day`), `nexus-builder` i usługi Premium z zużyciem mierzonym | przyrost `{component, delta, measured_at}` (dla zużycia mierzonego także `period_start`, `period_end`) z `Idempotency-Key`; licznik okresowy zerowany według okresu cechy z katalogu (część „Model uprawnień Free/Premium” rozdz. 2.3) |
| POST | `/api/billing/v1/internal/credit-grants` | `nexus.billing.internal` | panel operatora (`nexus-platform-service`), `nexus-billing-cli` (`nexus-billing-service`) | przydział ręczny (`test_account`, `correction`) z `Idempotency-Key` |
| POST | `/api/billing/v1/internal/import/subscriptions`, `/credit-opening-balances`, `/credit-ledger-history`, `/stripe-events`, `/funnel`, `/stripe-metadata`; GET `/api/billing/v1/internal/import/summary` | `nexus.billing.internal` | `nexus-platform/migracje` (klient `nexus-platform-migrations-service`), tylko w oknie migracji | import danych Nexus AI (rozdz. 6) |

**Usunięcie konta — kontrakt potwierdzeń (rozstrzygnięcie wiążące 4; semantyka `docs/architecture/identity.md`, rozdział „Usunięcie konta — jedna procedura”).** `nexus-billing` jest odbiorcą zdarzenia `identity.account.deleted` (szyna zdarzeń tematu „Wspólne dane i synchronizacja”, idempotencja w `processed_events`) i potwierdza wykonanie wyłącznie wywołaniem `POST /api/identity/v1/internal/deletions/{sub}/receipts/billing` z `{"deletion_id", "result": "deleted"}` tokenem `nexus-billing-service` (zakres `nexus.identity.internal`); kod odpowiedzi doręczenia nie jest potwierdzeniem.

| Etap | Wejście | Działanie `nexus-billing` | Wynik |
|---|---|---|---|
| 1 | zdarzenie `identity.account.deleted` (szyna zdarzeń tematu „Wspólne dane i synchronizacja”) | znacznik `account_projection.deletion_started_at`; od tej chwili nowe rezerwacje kredytów i limitów konta — `401 konto-nieaktywne`; aktywne rezerwacje przyjmują ostatnie obciążenia i są zamykane (identity zatrzymuje przebiegi `nexus-agent` i `nexus-agents` synchronicznie przez `stop-runs` przed blokadą konta — audyt nr 8); anulowanie subskrypcji Stripe (tryb według tematu „Bezpieczeństwo i RODO ekosystemu Nexus”: natychmiast albo na koniec okresu, domyślnie natychmiast bez zwrotu — do decyzji „Okres przechowywania faktur i księgi po usunięciu konta”) | etap 2 w tym samym przebiegu odbiorcy, po zamknięciu rezerwacji |
| 2 | to samo zdarzenie `identity.account.deleted` (`id`, `subject`=`sub`, `data.deletion_id`) | w jednej transakcji: anonimizacja `stripe_customers` (`email_snapshot`=NULL, `anonymized_at`), usunięcie `subject_entitlements`, `entitlement_overrides`, `usage_counters`, `limit_reservations` konta, zamknięcie pozostałych `credit_reservations` (`released`), usunięcie `org_roles` i `account_projection` konta; faktury, `credit_ledger` i `credit_ledger_history` zachowane (okres przechowywania według decyzji „Okres przechowywania faktur i księgi po usunięciu konta”) z `actor_sub` bez danych osobowych; usunięcie klienta Stripe (`DELETE /v1/customers/{id}`) po zakończeniu subskrypcji, ponawiane przez pętlę w tle | po zakończeniu (także usunięcia klienta Stripe) `POST /api/identity/v1/internal/deletions/{sub}/receipts/billing` z `result: "deleted"`; ponowne zdarzenie z tym samym `id` — bez zmian (idempotencja w `processed_events`) i ponowne potwierdzenie; nieznane konto — potwierdzenie bez zmian w danych |
| 3 | kontrola | `checks/deletion_leftovers.py`: dla kont z `identity.account.deleted` 0 wierszy w tabelach z etapu 2 poza księgą i fakturami | wynik w `/health/ready` (kontrola `usuniecia`) |

#### 2.4.3 Trasy operacyjne `/health/*` i `/api/billing/v1/internal/queues*` (kontrakt `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora” rozdz. 6.3, 6.4)

| Metoda | Trasa | Działanie |
|---|---|---|
| GET | `/health/live` (9230) | proces działa |
| GET | `/health/ready?rodzaj=lekka\|ciezka` (9230) | gotowość: baza, sekrety obecne (`$CREDENTIALS_DIRECTORY`), tryb klucza (`live`/`test`) zgodny ze środowiskiem, konto Stripe zgodne z `DANACO_NEXUS_2_BILLING_STRIPE_ACCOUNT_ID`, ceny katalogu zgodne ze Stripe, brak zdarzeń `abandoned`, płatność bez przydziału ≤ 60 min, opóźnienie `event_outbox` ≤ 5 min, niezmiennik księgi `credit_balances.balance = Σ credit_ledger.delta` (kontrola `ksiega`, `rodzaj=ciezka`); każda kontrola z nazwą w odpowiedzi |
| GET | `/api/billing/v1/internal/queues` | `[{"kolejka": "stripe-webhooks", "oczekujace", "w_toku", "nieudane", "najstarszy_s"}, {"kolejka": "outbox", …}]` |
| GET | `/api/billing/v1/internal/queues/{kolejka}/items?stan=&po=` | identyfikator zdarzenia Stripe, typ, stan, liczba prób, ostatni błąd (bez treści ładunku) |
| POST | `/api/billing/v1/internal/queues/{kolejka}/items/{id}/retry`, `…/discard` `{powod, operator}` | ponowienie / porzucenie zdarzenia Stripe; wpis w dzienniku audytu |
| GET | `/api/billing/v1/internal/accounts/{sub}` | widok konta dla panelu operatora (`GET /api/platform/v1/operator/accounts/{sub}`, `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora” rozdz. 6.2): `{sub, plan, active, tier, org_id, subscription: {id, status, period, current_period_end, cancel_at_period_end, source}, stripe_customer_id, credits: {balance, reserved, usage_share, period_end}, open_reservations, last_invoice: {number, status, amount_total_minor, currency, issued_at}, failed_stripe_events, overrides}`; bez danych karty; 404 dla nieznanego konta |

#### 2.4.4 Zdarzenia `billing.*`

Koperta według `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja” (`id`, `type`, `data_version`, `source` = `nexus-billing/api` dla zmian z tras albo `nexus-billing/webhooks` dla zmian z webhooków i pętli, `subject`=`sub`, `time`, `request_id`, `data`); zapis do `event_outbox` w tej samej transakcji co zmiana stanu, publikacja z procesu `danaco-nexus-billing-webhooks`, dostarczanie co najmniej raz, kolejność gwarantowana w obrębie `subject` i `type`. Zdarzenia dotyczące uprawnień w Grupie są rozsyłane osobno do każdego członka (`subject` = członek). Pola kwot: `*_minor` + `currency` (`docs/architecture/overview.md`, załącznik „Adresy, format, opis”).

| Typ | Kiedy | `data` (v1) |
|---|---|---|
| `billing.subscription.changed` | utworzenie, zmiana planu, okresu, stanu, `cancel_at_period_end`, koniec subskrypcji | `subscription_id`, `tier`, `tier_before`, `period` ∈ {`month`, `year`}, `status` ∈ {`active`, `past_due`, `canceled`, `incomplete`}, `status_before`, `current_period_end`, `cancel_at_period_end`, `stripe_event_id` |
| `billing.entitlements.changed` | zmiana migawki uprawnień konta (subskrypcja, członkostwo w organizacji Business, nadpisanie, katalog, założenie konta) | `plan` ∈ {`free`, `standard`, `premium`}, `active` (bool), `tier` (albo `null`), `org_id` (albo `null`), `state`, `services` (lista id usług Premium), `limits`, `version` (rosnąca na koncie), `previous` {`plan`, `active`, `tier`}, `changed_features`, `reason` ∈ {`subscription`, `org_membership`, `override`, `catalog`, `account_created`, `migration`}, `effective_at` — pełny stan, więc `tozsamosc` zapisuje migawkę z `data` bez dodatkowego odczytu |
| `billing.credits.low` | po obciążeniu, gdy udział zużycia ≥ 0,85 (raz na okres rozliczeniowy) | `billing_account`, `balance`, `reserved`, `threshold`, `usage_share`, `period_end` |
| `billing.credits.exhausted` | dostępne saldo < 1 po obciążeniu albo odmowa rezerwacji 402 (raz na okres) | `billing_account`, `period_end`, `reservation_ref` |
| `billing.credits.topped_up` | zaksięgowane doładowanie albo nowy przydział okresu | `billing_account`, `credits`, `reason` ∈ {`top_up`, `renewal`, `plan`}, `invoice_id` |
| `billing.invoice.issued` | `invoice.finalized` przypisane do konta | `invoice_id`, `number`, `kind` (`subscription`/`top_up`), `amount_minor`, `currency`, `issued_at` |
| `billing.invoice.paid` | `invoice.paid` przypisane do konta | `invoice_id`, `stripe_invoice_id`, `number`, `kind`, `amount_total_minor`, `tax_minor`, `currency`, `period_start`, `period_end`, `hosted_invoice_url` |
| `billing.credit_note.issued` | `credit_note.created` przypisane do konta (nota korygująca, zwrot) | `credit_note_id`, `invoice_id`, `number`, `amount_minor`, `tax_minor`, `refund_minor`, `currency`, `issued_at` (`docs/adr/0003-billing-and-payments.md` rozdz. 9.1) |
| `billing.payment.failed` | `invoice.payment_failed`, `invoice.payment_action_required` | `invoice_id`, `stripe_invoice_id`, `amount_minor`, `currency`, `attempt`, `next_attempt_at` (albo `null`), `action_required` (3-D Secure) |
| `billing.renewal.upcoming` | `invoice.upcoming` dla planu rocznego | `subscription_id`, `amount_minor`, `currency`, `renewal_at` |
| `billing.usage.threshold_reached` | próg 80 % / 100 % metryki (moduł `entitlements`) | `metric`, `used`, `limit`, `threshold` |
| `billing.usage.changed` | zmiana składowej licznika z limitem (moduł `entitlements`, nie częściej niż raz na 60 s na konto i metrykę) | `metric`, `component`, `used`, `limit` |

Zdarzenia odbierane:

| Zdarzenie (wydawca) | Reakcja `nexus-billing` |
|---|---|
| `identity.account.created` (`nexus-identity`) | migawka Free (`subject_entitlements`), projekcja `account_projection` (data założenia, `kind`) dla lejka; bez klienta Stripe |
| `identity.account.updated` (`nexus-identity`) | aktualizacja `email` i nazwy klienta Stripe, gdy klient istnieje |
| `identity.account.deleted` (`nexus-identity`, szyna zdarzeń tematu „Wspólne dane i synchronizacja”, grupa `billing.events`) | etap 1 z 2.4.2: odmowa nowych rezerwacji kredytów i limitów (`401 konto-nieaktywne`), zamknięcie aktywnych po ostatnim obciążeniu, anulowanie subskrypcji Stripe (tryb według decyzji „Okres przechowywania faktur i księgi po usunięciu konta”); etap 2: anonimizacja `stripe_customers`, usunięcie migawek (`subject_entitlements`, `entitlement_overrides`), liczników (`usage_counters`), rezerwacji (`limit_reservations`, pozostałe `credit_reservations` — `released`), `org_roles`, `account_projection` konta; faktury i księga zachowane (według decyzji „Okres przechowywania faktur i księgi po usunięciu konta”); potwierdzenie `receipts/billing`; kontrola braku resztek |
| `identity.account.export_requested` (`nexus-identity`) | część eksportu `PUT /api/identity/v1/internal/exports/{export_id}/parts/billing`: subskrypcje, faktury, noty korygujące, ruchy kredytów (ZIP, termin 72 h) |
| `identity.organization.membership_changed` (`nexus-identity`) | projekcja `org_roles` organizacji Business; `billing.entitlements.changed` z `reason=org_membership` (zmiana `org_id` w migawce) |

#### 2.4.5 Adresy powrotu ze Stripe

Adresy ustala serwer; klient nie podaje adresu. `DANACO_NEXUS_2_BILLING_HOME_URL` = adres Nexus Home etapu z pliku `urls.<etap>.json` (jedyne miejsce zmiany adresów): wariant ścieżek `danaco-nexus.pl/home`, wariant poddomen (rekomendacja, decyzja właściciela — rozstrzygnięcie 18) `https://home.danaco-nexus.pl`; przedsionek ekosystemu `https://home.test.danaco-nexus.pl` (B); przedsionek repozytorium — adres atrapy Home z konfiguracji testu E2E. Nie jest to domena główna z dopisanym `/home/billing`. Ekran „Plan i płatności” to trasa `/billing` w `nexus-home/nexus-home-app/apps/home-web/src/features/plan/` (krok „Plan i płatności w `features/plan`” planu Nexus Home); przekierowanie `/m/platnosci` — `<adres Home>/billing` (migracja z Nexusa 1.0 — poza planem 2.0). Przy starcie `nexus-billing` sprawdza, że `DANACO_NEXUS_2_BILLING_HOME_URL` jest adresem `https` bez końcowego `/` i bez ścieżki `/billing` (inaczej kod wyjścia 78):

| Przepływ | Adres |
|---|---|
| Checkout — sukces | `<DANACO_NEXUS_2_BILLING_HOME_URL>/billing?checkout=success&session_id={CHECKOUT_SESSION_ID}` — BFF Home woła `POST /api/billing/v1/checkout-sessions/{session_id}/sync` |
| Checkout — rezygnacja | `<DANACO_NEXUS_2_BILLING_HOME_URL>/billing?checkout=cancel` |
| Doładowanie — sukces | `<DANACO_NEXUS_2_BILLING_HOME_URL>/billing?checkout=success&action=top_up&session_id={CHECKOUT_SESSION_ID}` |
| Wejście na doładowanie (`top_up_url` w `402 brak-kredytow`, przycisk Wallet) | `<DANACO_NEXUS_2_BILLING_HOME_URL>/billing?action=top_up` |
| Działania z Nexus Wallet | `<adres Home>/billing?action=buy\|change\|cancel\|payment_method_update\|top_up&return=<ścieżka /wallet/*>` (`docs/adr/0003-billing-and-payments.md` rozdz. 12) |
| Portal klienta | `return_url` = `<DANACO_NEXUS_2_BILLING_HOME_URL>/billing` |

#### 2.4.6 Zakresy OIDC

`nexus.billing` (trasy klienta; przyznawany każdemu kontu, także Free — konto Free kupuje plan). Wywołania wewnętrzne: jeden zakres `nexus.billing.internal` (rozstrzygnięcie 9); rozdział uprawnień między wywołujących wyznacza lista `x-nexus-clients` przy każdej trasie w OpenAPI (rezerwacje kredytów, odczyt i rezerwacje uprawnień, liczniki — składniki z limitami; import — `nexus-platform-migrations-service`, tylko w oknie migracji; widok konta i kolejki — `nexus-platform-service`). Katalog zakresów prowadzi część „Model uprawnień Free/Premium” i `docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”, rejestrację klientów usług — `tozsamosc`.

### 2.5 Model danych (PostgreSQL, baza `nexus_billing`)

Kwoty w jednostkach najmniejszych (`bigint`, kolumny `*_minor`) z `currency`, czasy `timestamptz` UTC, identyfikator konta `account_sub uuid` = `sub` Nexus Home. Jedna baza dla części płatności i modułu `entitlements` (część „Model uprawnień Free/Premium”); DDL tabel kluczowych — `docs/adr/0003-billing-and-payments.md` rozdz. 13.3.

**Tabele części płatności**

| Tabela | Kolumny | Klucze i indeksy | Pochodzenie |
|---|---|---|---|
| `stripe_customers` | `account_sub`, `stripe_customer_id`, `email_snapshot`, `legacy_reference` (dawne `uzytkownik`), `created_at`, `updated_at`, `anonymized_at` | PK `account_sub`; UNIQUE `stripe_customer_id` (gdy nie NULL) | z `platnosci_subskrypcje.stripe_customer_id` |
| `plans` | `code` (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”: `free`, `standard`, `premium`, `professional`, `business`, `ultra`, `internal_unlimited`), `name`, `credits_per_period`, `price_month_minor` (netto), `price_year_minor` (netto, = 11 × `price_month_minor`), `vat_rate` (23), `currency`, `stripe_price_ids jsonb` (`month`, `year`; `tax_behavior=exclusive`), `sellable`, `level` (`free`/`standard`/`premium`), `sort_order`, `upgrade_to` (kod planu proponowanego przy przekroczeniu limitu), `limits jsonb` (klucze cech rozdz. 2.3 — wartość; wypełniane wyłącznie z `entitlements/catalog/tiers.yaml`), `catalog_version`, `updated_at` | PK `code`; CHECK `jsonb_typeof(limits) = 'object'` | `platnosci_plany` + `cennik.json` (ceny) + `tiers.yaml` (limity); odtwarzana z katalogu przy starcie; jedna tabela planów dla płatności i uprawnień  |
| `subscriptions` | `id`, `account_sub`, `source` (`stripe`/`operator`), `stripe_subscription_id`, `plan_code`, `period` (`month`/`year`), `status` (`none`, `active`, `past_due`, `canceled`, `incomplete`), `current_period_start`, `current_period_end`, `cancel_at_period_end`, `coupon_code`, `consents jsonb` (regulamin, zgoda na natychmiastowe świadczenie), `last_event_at`, `created_at`, `updated_at` | PK `id`; UNIQUE `account_sub`; UNIQUE `stripe_subscription_id` (gdy nie NULL); FK `plan_code` — `plans.code`; CHECK `source='operator' OR stripe_subscription_id IS NOT NULL OR status='none'` | `platnosci_subskrypcje` |
| `subscription_items` | `stripe_item_id`, `subscription_id`, `stripe_price_id`, `kind` (`plan`), `quantity` | PK `stripe_item_id`; FK `subscription_id` — `subscriptions.id` ON DELETE CASCADE | nowe (dziś liczone z ładunku) |
| `credit_balances` | `billing_account_sub`, `balance`, `granted`, `used`, `updated_at` | PK `billing_account_sub`; CHECK `balance >= 0` | `platnosci_kredyty` |
| `credit_ledger` | `id`, `billing_account_sub`, `actor_sub` (konto wykonujące pracę; równe `billing_account_sub`), `delta`, `balance_after`, `reason` (`opening_balance`, `plan`, `renewal`, `test_account`, `top_up`, `charge`, `correction`), `description`, `service`, `ref_type` (`run`, `task`, `tool`, `quick_action`, `stripe`, `migration`), `ref_id`, `reservation_id`, `idempotency_key`, `stripe_object_id`, `details jsonb` (między innymi `api_cost`, `pricing_version`, `rates_version`, `model`, `usage`, `request_id`), `created_at` | PK `id`; UNIQUE `idempotency_key` (gdy nie NULL); UNIQUE `stripe_object_id` (gdy nie NULL); idx `(billing_account_sub, created_at desc)`; FK `reservation_id` — `credit_reservations.id` | `platnosci_kredyty_ruchy` (po migracji: wpis `opening_balance`) |
| `credit_ledger_history` | `id`, `billing_account_sub`, `delta`, `balance_after`, `reason`, `description`, `ref_id`, `stripe_key`, `source` (`nexus-ai`), `source_id`, `created_at` | PK `id`; UNIQUE `(source, source_id)`; UNIQUE `stripe_key` (gdy nie NULL); tylko odczyt (rola aplikacji bez `UPDATE`/`DELETE`) | `platnosci_kredyty_ruchy` (kontrakt `migracja`) |
| `credit_reservations` | `id`, `billing_account_sub`, `actor_sub`, `service`, `kind` (`run`, `task`, `tool`, `quick_action`), `ref_id`, `hold`, `pending_cost`, `charged`, `run_cap`, `limit_reservation_id`, `status` (`active`, `closed`, `released`, `expired`), `expires_at`, `created_at`, `closed_at` | PK `id`; UNIQUE `(service, kind, ref_id)`; idx częściowy `(billing_account_sub, kind) WHERE status='active'`; idx `(expires_at) WHERE status='active'`; FK `limit_reservation_id` — `limit_reservations.id` (część „Model uprawnień Free/Premium”) | nowe (dziś `_w_toku` w pamięci `runner.py`) |
| `credit_calls` | `id`, `reservation_id`, `billing_account_sub`, `actor_sub`, `model`, `anthropic_request_id` (nullable), `input_tokens_counted`, `allowed_max_tokens`, `hold`, `status` (`active`, `completed`, `aborted`, `error`, `rejected`, `reconcile`), `usage jsonb`, `api_cost numeric`, `ledger_entry_id`, `created_at`, `settled_at` | PK `id`; FK `reservation_id` — `credit_reservations.id`; FK `ledger_entry_id` — `credit_ledger.id`; idx `(billing_account_sub) WHERE status IN ('active','reconcile')` | nowe (rozdz. 4.7) |
| `credit_charged_tool_calls` | `reservation_id`, `tool_call_id`, `ledger_entry_id` | PK `(reservation_id, tool_call_id)` | nowe (naprawa audytu nr 40) |
| `invoices` | `id`, `stripe_invoice_id`, `account_sub`, `kind`, `number`, `amount_total_minor`, `tax_minor`, `currency`, `status` (`draft`, `open`, `paid`, `void`, `uncollectible`), `hosted_url`, `ksef_number`, `ksef_status` (przy rozstrzygnięciu sprawy „KSeF” za KSeF), `issued_at`, `paid_at`, `created_at` | PK `id`; UNIQUE `stripe_invoice_id`; idx `(account_sub, issued_at desc)` | `platnosci_faktury` (+ `kind`, `tax_minor`; adres PDF nie jest przechowywany) |
| `credit_notes` | `id`, `stripe_credit_note_id`, `invoice_id`, `account_sub`, `number`, `amount_minor`, `tax_minor`, `refund_minor`, `currency`, `reason`, `status` (`issued`/`void`), `issued_at` | PK `id`; UNIQUE `stripe_credit_note_id`; FK `invoice_id` — `invoices.id`; idx `(account_sub, issued_at desc)` | nowe — noty korygujące i zwroty (`docs/adr/0003-billing-and-payments.md` rozdz. 9.1) |
| `coupons` | `id`, `code`, `stripe_promotion_id`, `stripe_coupon_id`, `percent_off`, `amount_off_minor`, `currency`, `description`, `active`, `expires_at`, `checked_at` | PK `id`; UNIQUE `code` | `platnosci_kupony` |
| `stripe_events` | `id` (Stripe `evt_…`), `type`, `livemode`, `source` (`webhook`, `poll`, `import`), `status` (`received`, `processing`, `processed`, `skipped`, `failed`, `abandoned`), `skip_reason`, `error`, `payload jsonb`, `attempts`, `next_attempt_at`, `created` (czas zdarzenia w Stripe), `taken_at`, `received_at`, `processed_at`, `state_before jsonb` | PK `id`; idx `(status, taken_at)`; idx `(type)` | `platnosci_zdarzenia` |
| `org_roles` | `org_id`, `member_sub`, `role`, `source_event_id`, `updated_at` | PK `(org_id, member_sub)`; UNIQUE `member_sub` (konto w jednej organizacji Business — rozdz. 2.9) | projekcja `identity.organization.membership_changed` |
| `account_projection` | `account_sub`, `kind` (`regular`/`trial`/`operator`), `status`, `email_verified`, `created_at`, `deletion_started_at`, `source_event_id`, `updated_at` | PK `account_sub` | projekcja `identity.account.*`; jedna tabela dla uprawnień (część „Model uprawnień Free/Premium” rozdz. 2.11) i lejka |
| `processed_events` | `group_name`, `event_id` (= `id` koperty), `processed_at` | PK `(group_name, event_id)`; usuwane po 30 dniach | idempotencja odbiorców `billing.events` i `billing.funnel`; DDL wspólny `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja” |
| `idempotency_requests` | `caller` (`sub` albo `client_id`), `method_path`, `key`, `request_hash`, `status` (`in_progress`/`done`), `response jsonb`, `status_code`, `created_at` | PK `(caller, method_path, key)`; usuwane po 24 h | nowe (`docs/architecture/overview.md`, załącznik „Idempotencja (`Idempotency-Key`)”) |
| `funnel_test_accounts`, `funnel_entry_sources`, `funnel_events`, `margin_parameters` | jak `lejek_konta_testowe`, `lejek_zrodla_wejscia`, `lejek_zdarzenia`, `lejek_parametry_marzy` | PK jak dziś (`konto_id` — `account_sub`); `funnel_events` z kolumnami `kind`, `type`, `time`, `source`, `extension_id`, `from_ref`, `plan`, `tier`, `amount_minor`, `currency`, `request_id`, `funnel_entry_sources.cta` (dawne `z`) — model `docs/adr/0014-pricing-and-funnel.md` rozdz. 8.2 | `models/lejek.py` |

**Tabele wspólne z modułem `entitlements` (projekt rozdz. 2.11; jedna definicja w repozytorium)**

| Tabela | Klucz | Rola w części płatności |
|---|---|---|
| `entitlement_features` | `key` | katalog cech z `features.yaml`; liczby limitów `credits/reservations.py` czyta z `plans.limits` |
| `subject_entitlements`, `entitlement_overrides` | `sub`; (`sub`, `feature_key`) | wynik `engine.py` po każdej zmianie subskrypcji i członkostwa w organizacji; `version` w `billing.entitlements.changed` |
| `usage_counters` | (`sub`, `metric`, `component`, `period_start`) | cel `PUT /api/billing/v1/internal/entitlements/{sub}/usage/{metric}` i `POST …/increments`; kolumny — część „Model uprawnień Free/Premium” rozdz. 2.11 |
| `limit_reservations` | `id` | rezerwacje limitów ilościowych `POST /api/billing/v1/internal/entitlements/{sub}/reservations` (skrzynki, urządzenia, obiekty aplikacji); przebiegów Agenta nie limituje (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) |
| `event_outbox` | `id` (= `id` koperty, UUIDv7) | jedna tabela dla wszystkich zdarzeń `billing.*`: `stream`, `envelope`, `attempts`, `last_error`, `created_at`, `published_at`; indeks `event_outbox_pending`; DDL wspólny `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja” |

Widoki raportowe: `funnel_accounts`, `accounts_without_test`, `funnel_events_all`, `margin_weekly` (z `lejek/widoki.py`, `lejek/marza.py`). Widok `funnel_accounts` bierze dane kont z `account_projection`, nie z cudzej bazy.

### 2.6 Zależności

| Składnik | Co `nexus-billing` bierze | Co oddaje |
|---|---|---|
| `tozsamosc` (`nexus-identity`, `tozsamosc`) | weryfikacja tokenów (JWKS), tokeny usług, zdarzenia `identity.account.*` i `identity.organization.membership_changed`, organizacje (`organizations.id` = `org_id`), zdarzenie `identity.account.deleted` | `GET /api/billing/v1/entitlements/{sub}`, `billing.entitlements.changed`, potwierdzenie usunięcia |
| część „Model uprawnień Free/Premium” (temat „Model uprawnień Free/Premium”) | projekt modułu `entitlements`, katalog cech i zakresów, typy problemów | stan subskrypcji, księga kredytów, `billing.subscription.changed` |
| temat „Cennik i lejek” (`docs/architecture/wallet.md`) | treść `cennik.json` (plany i ceny z `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”, okresy, kwoty przedłużenia dostępu), zasada niepokazywania liczby kredytów, taksonomia lejka | katalog z ceną Stripe zweryfikowaną, `GET /api/billing/v1/catalog` |
| `platforma` (części „Usługi serwera, środowiska, izolacja, panel operatora” i „Potok repozytoriów i wydań, budowa główna”) | środowiska, konta usług, `serwer/sekrety.py` i `LoadCredential`, PostgreSQL, Valkey, Caddy, potok wydań, panel operatora | artefakt wersjonowany, jednostki systemd, manifest sekretów, `/health/*` i `/api/billing/v1/internal/queues*` |
| `witryna` | — | `dist/catalog/cennik.json` w artefakcie `nexus-billing` (witryna kopiuje go przy budowie do `wejscia/cennik.json`) |
| `home` (`home`) | adres Nexus Home etapu (`urls.<etap>.json`) | trasy klienta, `@nexus/billing-client`, adresy powrotu `<adres Home>/billing` |
| `wallet` | — | trasy odczytu, rozdz. 5 |
| `agent-nexus`, `agents`, `ai`, `studio`, `video`, `audio`, `builder` | rezerwacje, obciążenia, raporty zużycia | kontrakt rozdz. 4, atrapa `nexus-billing-contract` |
| `workspace`, `cloud`, `chat`, `agents` | — | `billing.entitlements.changed` (`tier=business` warunkiem udziału w organizacji Business) |
| r04 | transport szyny zdarzeń | zdarzenia z `event_outbox` |
| r07 | — | zdarzenia `billing.*` jako źródło wiadomości (szablony z `powiadomienia.py`) |
| `migracja` (`migracja`) | wykonanie importu i przełączenia | kontrakt danych rozdz. 6, trasy `/api/billing/v1/internal/import/*` |

### 2.7 Przechodzi / wydzielić / zbudować / wygasić

Każdy plik `backend/nexus/platnosci/`:

| Ścieżka źródłowa | Decyzja | Miejsce docelowe |
|---|---|---|
| `platnosci/__init__.py` | wygasić | zastąpiony pakietem `nexus_billing` |
| `platnosci/alarm_przydzialu.py` | przechodzi | `nexus_billing/checks/payment_without_grant.py` (+ kontrola w `/health/ready`) |
| `platnosci/fakty.py` | wydzielić | fakty planów i porównanie z cennikiem — `catalog/facts.py`, generowanie `docs/FAKTY.md`; skanowanie tekstów powierzchni innych repozytoriów — wygasić (powierzchnie renderują liczby z `cennik.json` z artefaktu) |
| `platnosci/grupy.py` | wydzielić | `konto_rozliczeniowe`, `miejsca_planu`, `miejsca_grupy`, `oplacony_plan_grupy`, `subskrypcja_grupy`, `plan_grupy_czlonka`, `konta_wspolnego_limitu_zadan` — **wygasić** (plan grupowy i miejsca nie przechodzą, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); `zaloz`, `zapros`, `przyjmij`, `usun_czlonka`, `przekaz_zalozyciela`, `rozwiaz` — organizacje Business w `nexus-identity` (`tozsamosc`) i zaproszenia w `nexus-workspace` |
| `platnosci/klient.py` | przechodzi | `stripe/client.py`; nowe metody: `pobierz_cene` (`GET /prices/{id}`), `metody_platnosci`, `ustaw_metadane_subskrypcji`, `ustaw_metadane_klienta` (migracja) |
| `platnosci/konfiguracja.py` | przechodzi ze zmianami | `config.py`: sekrety z `$CREDENTIALS_DIRECTORY`, dwa sekrety webhooka, kwoty z `cennik.json` (wygasa `DANACO_NEXUS_2_BILLING_AMOUNTS`), `DANACO_NEXUS_2_BILLING_HOME_URL` do adresów powrotu; prefiks zmiennych `DANACO_NEXUS_2_BILLING_` |
| `platnosci/kredyty.py` | przechodzi i rozbudować | `credits/ledger.py`, `credits/rates.py`, `credits/top_ups.py` (kwoty z `cennik.json`), nowe `credits/reservations.py`; naprawa wyścigu założenia salda |
| `platnosci/model.py` | przechodzi | `models/` (tabele rozdz. 2.5, nazwy angielskie) |
| `platnosci/plany.py` | wydzielić | ceny i opisy handlowe — `catalog/cennik.json`; wartości limitów — `entitlements/catalog/tiers.yaml` (część „Model uprawnień Free/Premium”), ładowane do `plans.limits`; `PLAN_BEZ_LIMITU` — subskrypcja `source='operator'` i poziom według tematu „Cennik i lejek” (decyzja „Plan `bez_limitu` zastępowany nadpisaniami operatora lub planem `internal`” części „Model uprawnień Free/Premium”); `do_kupienia`, `synchronizuj_plany`, `wyzszy_plan_w_sprzedazy` — `catalog/` |
| `platnosci/podpis.py` | przechodzi | `stripe/signature.py` (lista sekretów) |
| `platnosci/powiadomienia.py` | wydzielić | `rachunek`, `okres_faktury`, `migawka`, porównanie przed/po — `events/payloads.py`; kolejkowanie wiadomości i kody szablonów — notifier tematu „Powiadomienia w ekosystemie Nexus” jako konsument `billing.*`; `zaproszenie_do_grupy`, `grupa_opuszczona`, `grupa_nowy_zalozyciel` — `nexus-workspace` + notifier |
| `platnosci/publikacja.py` | przenieść do innego składnika | `nexus-builder` `limits.py` (`docs/architecture/builder.md`); billing dostarcza limit `builder.published_sites` przez `entitlements` |
| `platnosci/pulapy.py` | przechodzi | `credits/run_caps.py`; rozpoznanie gościa z rodzaju konta (`account_projection.kind`) zamiast odczytu `portal_users` |
| `platnosci/stany.py` | przechodzi | `subscriptions/states.py` |
| `platnosci/uprawnienia.py` | wydzielić | `Limity`, `limity_planu`, `limity_subskrypcji`, `limity_uzytkownika`, `sprawdz`, `LimitPrzekroczony` — `entitlements/engine.py`, `entitlements/problems.py` (rozdz. 2.14); `komunikat_braku_miejsca`, `opis_przestrzeni`, `opis_rozmiaru` — aplikacje (Cloud, AI) i `nexus-design`; `limit_stron` — `nexus-builder` |
| `platnosci/uslugi.py` | przechodzi | `subscriptions/{checkout,portal,plan_change,coupons}.py` (tryb próbny nie przechodzi), `invoices/service.py` |
| `platnosci/zdarzenia.py` | przechodzi ze zmianami | `webhooks/{processor,retry,handlers}.py`; `_uzgodnij_chmure` — wygasić (Cloud konsumuje `billing.entitlements.changed`); wskazanie konta: `metadata.nexus_sub`, `client_reference_id`, potem dawne `uzytkownik`; nowy typ `invoice.finalized` |

Pozostałe źródła:

| Ścieżka źródłowa | Decyzja | Miejsce docelowe |
|---|---|---|
| `backend/nexus/lejek/{__init__,konta_testowe,marza,polecenia,ustawienia,widoki,zdarzenia,zrodlo}.py` | przechodzi | `nexus_billing/funnel/` (taksonomia zdarzeń i definicje mierników ustala temat „Cennik i lejek”) |
| `backend/nexus/models/lejek.py` | przechodzi | `models/funnel.py` |
| `backend/nexus/models/grupy.py` | wydzielić | organizacje i członkostwo — `nexus-identity` (`organizations`, `organization_members`); zaproszenia — `nexus-workspace`; `org_roles` (projekcja) — billing |
| `backend/nexus/api/modules/platnosci.py` | przechodzi | `api/client.py` (trasy 2.4.1) |
| `backend/nexus/api/modules/grupy.py` | przenieść do innego składnika | `nexus-workspace` (`docs/architecture/workspace.md`) |
| `backend/nexus/api/modules/lejek.py` | przechodzi | `api/funnel.py` |
| `backend/nexus/api/modules/rozszerzenie.py` (szybka akcja) | poza billing (`nexus-ai`) | woła rezerwację `kind=quick_action` |
| `backend/nexus/tworczy/zadania.py` (zadania modułów) | poza billing (`nexus-studio`/`nexus-ai`, zadania `kind=tool`) | woła rezerwację `kind=tool` |
| `backend/nexus/oidc/roszczenia.py` `plan_i_aktywnosc` | wydzielić | dane: `entitlements/engine.py` (część „Model uprawnień Free/Premium”); wydawanie oświadczeń: `nexus-identity` |
| `backend/nexus/api/modules/nexus_one.py:50-70` (saldo dla Nexus One) | wygasić | Nexus One czyta `GET /api/billing/v1/credits` |
| `backend/nexus/kontrole/platnosci.py`, `kontrole/pulapy.py` | przechodzi | `checks/stripe_events.py`, `checks/run_caps.py` (wynik w `/health/ready`) |
| `backend/nexus/worker.py` pętla „ponawianie zdarzeń Stripe” | przechodzi | `background.py` w `danaco-nexus-billing-webhooks` |
| `backend/nexus/worker.py` pętla „wycofanie stron ponad limit” | poza billing | `nexus-builder` |
| `backend/nexus/cli.py:95` (przydział konta testowego) | przechodzi | `nexus-billing-cli grant --reason test_account` (przez `POST /api/billing/v1/internal/credit-grants`) |
| `backend/tests/test_platnosci.py` (117 testów), `test_kredyty.py`, `test_platnosci_wyscig.py`, `test_pulapy.py`, `test_lejek.py` | przechodzi | `tests/` (dostosowane do nowych tras) |
| `backend/tests/test_grupy.py` | wydzielić | rozliczenia grupy wygasają; zaproszenia, skład — `nexus-workspace` |
| `backend/tests/test_rozszerzenie.py` | poza billing | `nexus-ai` |
| `frontend/src/platnosci/{Plany,MojaSubskrypcja,Kredyty,BrakKredytow,PasekDostepu,PasekPlanu,StanPlanu,ZgodyPrzedKasa,ZmianaPlanuGrupy,index}.tsx`, `api.ts` i testy (`platnosci.test.tsx`, `zgody-kasy.test.tsx`, `zmiana-grupy.test.tsx`, `__tests__/regresja-cennika.test.ts`) | przenieść do innego składnika | `nexus-home/nexus-home-app/apps/home-web/src/features/plan/` (krok „Plan i płatności w `features/plan`” planu Nexus Home; trasa `/billing`); `api.ts` zastępuje `@nexus/billing-client` z `nexus-billing/clients/typescript`; `BrakKredytow.tsx`, `PasekDostepu.tsx` jako komponenty powłoki — `home` i `design` |
| `frontend/src/platnosci/Grupa.tsx`, `grupa.test.tsx`, `czlonek-grupy.test.tsx` | wydzielić | widok miejsc wygasa; członkowie i zaproszenia organizacji Business — `nexus-workspace` |
| `frontend/src/modules/platnosci/index.tsx` | wygasić | wejście do modułu zastępuje ekran `<adres Home>/billing` w `nexus-home` |
| `docs/platnosci/README.md`, `KREDYTY.md` | przechodzi | `docs/` w `nexus-billing` |
| `docs/platnosci/FAKTY.md` | przechodzi | generowany przez `catalog/facts.py` |
| `docs/platnosci/pomiar-koszyka.md` | przenieść | temat „Cennik i lejek” (`docs/architecture/wallet.md`) |
| `deploy/zapisz-stripe.sh` | wygasić | `nexus-platform` `serwer/sekrety.py` (`platforma`, część „Usługi serwera, środowiska, izolacja, panel operatora”) + manifest `nexus-billing/deploy/sekrety.json` (rozdz. 2.8) |
| `danaco-nexus-pl/src/dane/cennik.json` | przechodzi | `nexus-billing/config/catalog/cennik.json` (właściciel pliku: billing; treść: temat „Cennik i lejek”); witryna kopiuje `dist/catalog/cennik.json` z artefaktu `nexus-billing` przy budowie |

Do zbudowania od nowa: rezerwacje kredytów, noty korygujące (`credit_notes`), ceny roczne i netto z VAT (`tax_behavior=exclusive`), uzupełnianie luk webhooków i uzgadnianie dobowe ze Stripe, most przejściowy monolitu (`docs/adr/0003-billing-and-payments.md` rozdz. 8.5), (`credits/reservations.py`), trasy usług i trasy operacyjne, `event_outbox` i zdarzenia `billing.*`, projekcje `org_roles` i `account_projection`, weryfikacja cen Stripe względem `cennik.json`, budowa cennika dla witryny z limitami z `tiers.yaml`, obsługa dwóch sekretów webhooka, widoki Wallet i transakcje, metody płatności, uwierzytelnienie tokenem usług, `openapi/openapi.json` i schematy zdarzeń, manifest sekretów, trasy importu migracji.

### 2.8 Bezpieczeństwo i limity

**Sekrety Stripe (naprawa `deploy/zapisz-stripe.sh`, audyt nr 25)**

| Element | Ustalenie |
|---|---|
| Miejsce | `<katalog sekretów>/` (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora” rozdz. 5.1 i 5.5; `<srod>` ∈ {`produkcja`, `test` — przedsionek ekosystemu, `przedsionek` — przedsionek repozytorium}): `stripe-secret-key`, `stripe-webhook-secret`, `stripe-webhook-secret-previous` |
| Uprawnienia | katalog `0700 root`, pliki `0600 root` (plan wykonawczy `platform` (poza repozytorium), część „Usługi serwera, środowiska, izolacja, panel operatora” rozdz. 3.6 i 5.5); konto usługi nie czyta plików bezpośrednio; żadnego sekretu w `*.env` (kontrola `sekrety` `platforma` część „Usługi serwera, środowiska, izolacja, panel operatora” i gitleaks) |
| Przekazanie do procesu | `LoadCredential=stripe-secret-key:<katalog sekretów>/stripe-secret-key` (i dwa sekrety webhooka) w `danaco-nexus-billing` i `danaco-nexus-billing-webhooks`; aplikacja czyta `$CREDENTIALS_DIRECTORY/<nazwa>`; brak sekretów w zmiennych środowiskowych |
| Zapis | wyłącznie `nexus-platform` `serwer/sekrety.py zaloz\|rotuj\|sprawdz billing <nazwa>` (`platforma`, część „Usługi serwera, środowiska, izolacja, panel operatora”); `nexus-billing` dostarcza manifest `deploy/sekrety.json`: `{"nazwa": "stripe-secret-key", "wzorzec": "^(sk\|rk)_(live\|test)_[A-Za-z0-9]{16,}$", "rotacja_dni": 365}`, `{"nazwa": "stripe-webhook-secret", "wzorzec": "^whsec_[A-Za-z0-9]{16,}$", "rotacja_dni": 365}`, `{"nazwa": "stripe-webhook-secret-previous", "wzorzec": "^whsec_[A-Za-z0-9]{16,}$", "opcjonalny": true}`; polecenie z `--srodowisko produkcja|test|przedsionek`; po zapisie `sekrety.py` restartuje `target` składnika w środowisku (`danaco-nexus-billing.target`, `-test.target`, `-przedsionek.target`) i sprawdza `GET /health/ready` |
| Wymagania wobec `sekrety.py` (z audytu, kryteria kroku „Sekrety” planu płatności) | `umask 077`; działa wyłącznie jako root (inne konto — kod 2); zapis przez plik tymczasowy w katalogu celu i `rename` (dowiązanie w miejscu pliku jest podmieniane, cel dowiązania nienaruszony); wartość czytana bez echa, nigdy na ekranie i w dzienniku; wartość niezgodna ze wzorcem manifestu (w tym zawierająca `$`, `` ` ``, `\`, `"`, spację, znak nowej linii) → kod 4 bez zapisu; pułapka sprzątająca pliki tymczasowe; brak uprawnień do restartu → kod 3 z komunikatem, bez wołania `sudo` |
| Rodzaj klucza | klucz ograniczony Stripe (`rk_live_…`/`rk_test_…`) z uprawnieniami: Customers zapis, Checkout Sessions zapis, Customer portal zapis, Subscriptions zapis, Invoices odczyt (+ podgląd), Prices odczyt, Promotion codes i Coupons odczyt, Payment methods odczyt |
| Tryb | środowiska `test` i `przedsionek` odrzucają przy starcie klucz `*_live_*` (kod wyjścia 78); produkcja odrzuca klucz `*_test_*` bez `DANACO_NEXUS_2_BILLING_ALLOW_TEST_KEY=1`; `/health/ready` podaje tryb i porównuje identyfikator konta Stripe z `DANACO_NEXUS_2_BILLING_STRIPE_ACCOUNT_ID` |
| Rotacja klucza API | nowy klucz ograniczony w panelu Stripe — `sekrety.py rotuj billing stripe-secret-key` — restart — `ready` zielone — unieważnienie starego klucza w panelu; co 12 miesięcy i po każdym podejrzeniu wycieku |
| Rotacja sekretu webhooka | „roll secret” w panelu Stripe z okresem nakładania (do 24 h): `sekrety.py rotuj billing stripe-webhook-secret` przenosi bieżący do `stripe-webhook-secret-previous`; weryfikator akceptuje podpis zgodny z którymkolwiek; po końcu okresu `sekrety.py usun billing stripe-webhook-secret-previous` |

**Pozostałe zasady:** webhook bez sesji i ciasteczek, podpis przed parsowaniem, okno 300 s; cena wyłącznie po stronie serwera (klient podaje kod planu i okres); adresy powrotu ustalane po stronie serwera (2.4.5); trasy usług i operacyjne tylko na porcie wewnętrznym `127.0.0.1` i z tokenem usługi; cudze konto — 404; dane karty nigdy w bazie (marka i 4 cyfry tylko z API Stripe, bez zapisu); usunięcie konta: dane osobowe w `stripe_customers` anonimizowane, faktury i księga przechowywane przez okres wymagany przepisami (długość — NIEZNANE, do decyzji właściciela/r13), klient Stripe usuwany po zakończeniu subskrypcji.

**Limity:** plan nie ogranicza liczby przebiegów, zadań ani narzędzi w trakcie — pracę ogranicza zakres kredytów okresu (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); nadmiar przebiegów czeka w kolejce `nexus-agent`; ważność rezerwacji 15 min od ostatniego sygnału; webhook 1 MB treści; `Idempotency-Key` przechowywany 24 h; trasy klienta 60 żądań/min na konto (Checkout i Portal 10/min), 429 `zbyt-wiele-zadan` z `limit_scope=account`.

---

## 4. Kontrakt kredytów dla usług Premium (rezerwacja, obciążenie, idempotencja, limity w trakcie)

### 4.1 Pojęcia

| Pojęcie | Znaczenie |
|---|---|
| konto rozliczeniowe (`billing_account`) | konto, z którego schodzą kredyty: zawsze konto użytkownika (każde konto płaci za siebie, także w organizacji Business); wywołujący podaje `actor_sub` |
| rezerwacja | blokada na pracę jednego zlecenia: przebiegu agenta (`run`), zadania w tle (`task`), wywołania narzędzia bez rozmowy (`tool`, moduły Obrazy/Tłumacz/Wycinanie) albo szybkiej akcji rozszerzenia (`quick_action`) |
| `hold` | kwota zablokowana przy rezerwacji: dla `tool` uruchamianego jako program serwera — koszt z `KOSZT_NARZEDZI` (min. 1; do decyzji „Ceny pozycji niebędących kosztem Anthropic”); dla `run`, `task` i `quick_action` — `estimate` wywołującego, nie mniej niż próg 1; blokada ta jest tylko pułapem pracy, a pokrycie każdego wywołania API sprawdza osobna blokada wywołania (`call`, rozdz. 4.7) |
| wywołanie API (`call`) | jedno żądanie do API Anthropic (także wewnętrzne wywołanie Agent SDK, wywołanie podagenta i `ToolContext.complete`) przypisane do użytkownika, który uruchomił czynność; ma własną blokadę kosztu maksymalnego, rozliczenie z pól `usage` odpowiedzi i zapis w księdze (rozdz. 4.7) |
| dostępne saldo | `balance − Σ max(hold − charged, pending_cost, 0)` po aktywnych rezerwacjach konta rozliczeniowego `− Σ` blokady aktywnych wywołań API (`call`) tego konta (obciążenia są księgowane od razu) |
| obciążenie (`capture`) | wpis `charge` w księdze z kluczem idempotencji; koszt wywołań modelu liczy `nexus-billing` z pól `usage` odpowiedzi, cennika modelu i mnożnika marży (rozdz. 4.7), koszt programów serwera i jednostek mediów — z przelicznika `credits/rates.py` |

### 4.2 Przebieg

```
warstwa 3 (nexus-agent, nexus-ai, …)              nexus-billing (port wewnętrzny, token usługi)
POST /api/billing/v1/internal/credit-reservations ─────────────────▶ blokada wiersza credit_balances konta rozliczeniowego
  {actor_sub, service, kind, ref_id,                ├ uprawnienie Premium? nie → 402 wymagany-premium
                                                    ├ dostępne saldo < hold → 402 brak-kredytow (+ billing.credits.exhausted)
                                                    └ zapis credit_reservations
◀── 201 {reservation_id, hold, run_cap, expires_at, billing_account}
praca … co 60 s:
POST /api/billing/v1/internal/credit-reservations/{id}/heartbeat ──▶ pending_cost := koszt narastający segmentu
  {usage_cumulative, tools_since_last_capture}      ◀── {action: continue|stop, reason: credits|run_cap, available}
koniec segmentu / narzędzia:
POST /api/billing/v1/internal/credit-reservations/{id}/capture ────▶ koszt z przelicznika, wpis charge (Idempotency-Key)
  {usage, tools, tool_call_ids, final: false}       ◀── 201 {ledger_entry_id, charged, balance_after}
koniec pracy:
POST …/{id}/capture z final: true  albo  POST …/{id}/release ──▶ status closed, zwolnienie reszty hold
praca nie ruszyła (odmowa piaskownicy, przebieg bez CLI):
POST /api/billing/v1/internal/credit-reservations/{id}/release ────▶ status released, 0 obciążeń
```

Przed każdym wywołaniem API w ramach rezerwacji obowiązuje dodatkowo kontrola wywołania (`calls`, `settle`) z rozdz. 4.7: pokrycie wejścia i minimalnej odpowiedzi, ograniczenie `max_tokens`, rozliczenie z `usage`. Sygnał `heartbeat` zostaje dla pracy niebędącej wywołaniem modelu (programy serwera, jednostki mediów) i dla pułapu `run_cap`.

### 4.3 Treść żądań i odpowiedzi

Nagłówki każdego wywołania: `Authorization: Bearer <token usługi>` (`aud=nexus-billing`, zakres `nexus.billing.internal`), `X-Request-Id`, `Idempotency-Key`. Klucz idempotencji jest UUID (`docs/architecture/overview.md`, załącznik „Idempotencja (`Idempotency-Key`)”) wyliczanym deterministycznie jako UUIDv5 w przestrzeni nazw `x-idempotency-namespace` z `openapi/openapi.json` (funkcja `idempotency_key(name)` w `nexus-billing-client`), z nazwy:

| Operacja | Nazwa do UUIDv5 |
|---|---|
| utworzenie rezerwacji | `<service>:<kind>:<ref_id>` |
| obciążenie segmentu przebiegu | `<run_id>:<segment_id>` |
| obciążenie wywołania narzędzia w zadaniu | `<run_id>:<tool_call_id>` (`docs/architecture/overview.md`, załącznik „Idempotencja (`Idempotency-Key`)”) |
| obciążenie szybkiej akcji / zadania `tool` | `<ref_id>:final` |
| zwolnienie | `<reservation_id>:release` |

Dzięki temu wywołujący po restarcie odtwarza ten sam klucz bez zapisu po swojej stronie.

`POST /api/billing/v1/internal/credit-reservations`:

```json
{
  "actor_sub": "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b",
  "service": "agent",
  "kind": "run",
  "ref_id": "0192f3a4-5b6c-7d8e-9f00-112233445566",
  "estimate": 1,
  "tool": null,
  "rate_code": null
}
```

Dla `kind=tool`: `"tool": "upscale_image"` (hold = `KOSZT_NARZEDZI["upscale_image"]`); dla `kind=quick_action`: `"rate_code": "quick_action"`. `service` = identyfikator aplikacji wywołującej (`agent`, `ai`, `agents`, `studio`, `video`, `audio`, `builder`). Odpowiedź `201` (nagłówek `Location`) albo — przy powtórzeniu z tą samą treścią — ta sama odpowiedź z `Idempotent-Replayed: true`:

```json
{
  "reservation_id": "0192f3a4-0000-7000-8000-000000000001",
  "billing_account": "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b",
  "hold": 1,
  "run_cap": 0,
  "available_after": 3120,
  "expires_at": "2026-10-03T18:40:00Z",
  "status": "active"
}
```

`POST /api/billing/v1/internal/credit-reservations/{id}/capture`:

```json
{
  "usage": {"input_tokens": 9205, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 3000, "output_tokens": 900, "server_tool_use": {"web_search_requests": 0}},
  "tools": ["web_search", "upscale_image"],
  "tool_call_ids": ["tc-1", "tc-2"],
  "rate_code": null,
  "description": "Praca agenta",
  "final": false
}
```

Usługi mediów (`nexus-audio`, `nexus-video`, `nexus-studio`) podają w `capture` i `heartbeat` także `units` (`audio_s`, `chars`, `machine_s`), wyceniane stawkami z `GET /api/billing/v1/internal/credit-rates` (`docs/adr/0003-billing-and-payments.md` rozdz. 8.3). Odpowiedź `201`: `{"ledger_entry_id", "charged", "balance_after", "reservation_status"}`. Każdy `tool_call_id` jest rozliczany tylko raz w obrębie rezerwacji (PK `credit_charged_tool_calls (reservation_id, tool_call_id)`) — naprawa audytu nr 40 „po wznowieniu koszt narzędzi naliczany ponownie”.

`POST …/{id}/heartbeat`: `{"usage_cumulative": {…}, "tools_since_last_capture": ["…"]}` — `{"action": "continue"|"stop", "reason": null|"credits"|"run_cap", "available": 812, "expires_at": "…"}`. `stop` z `credits`, gdy `balance − Σ pending/hold innych rezerwacji − pending_cost tej < 0` (dzisiejsza reguła strażnika `runner.py:2061-2064`); z `run_cap`, gdy `charged + pending_cost > run_cap > 0`.

`POST …/{id}/release`: `{"reason": "not_started"|"finished"|"cancelled"|"failed"}` — `200 {"status": "released"|"closed", "charged"}`. Obciążenia przyjęte przez `capture` przed `release` zostają niezależnie od powodu — praca przerwana błędem (także błędem platformy) jest rozliczana za zużycie do chwili błędu, bez zwrotu (decyzja właściciela 04.10.2026); `released` z 0 obciążeń tylko wtedy, gdy praca nie ruszyła.

Błędy (typy z katalogu `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”):

| Status | Typ | Pola | Kiedy |
|---|---|---|---|
| 402 | `wymagany-premium` | `service`, `upgrade_url` | konto rozliczeniowe bez Premium (Free bez AI) |
| 402 | `brak-kredytow` | `required`, `balance`, `reserved`, `top_up_url` (`<DANACO_NEXUS_2_BILLING_HOME_URL>/billing?action=top_up`) | dostępne saldo < `hold` |
| 429 | `zbyt-wiele-zadan` | `retry_after_seconds`, `limit_scope`=`jobs`, rozszerzenia `kind`, `limit`, `in_progress` (`docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”) | limit zadań w trakcie |
| 404 | `nie-znaleziono` | — | nieznana rezerwacja albo rezerwacja innej usługi |
| 409 | `konflikt` | `retry_after_seconds` | pierwsze żądanie z tym kluczem jeszcze w trakcie |
| 409 | `konflikt` | `conflict` | `capture` po `release` bez `final` (rezerwacja `released`) |
| 422 | `klucz-idempotencji-uzyty` | — | ten sam klucz z inną treścią |
| 503 | `usluga-niedostepna` | `retry_after_seconds`, `dependency`=`billing` | baza niedostępna |

### 4.4 Idempotencja

| Operacja | Klucz | Zachowanie przy powtórzeniu |
|---|---|---|
| utworzenie rezerwacji | `(service, kind, ref_id)` UNIQUE + `Idempotency-Key` | ta sama treść — ta sama odpowiedź, `Idempotent-Replayed: true`; inna treść — `422 klucz-idempotencji-uzyty` |
| obciążenie | `credit_ledger.idempotency_key` UNIQUE | ta sama odpowiedź, `Idempotent-Replayed: true`, saldo bez zmian |
| obciążenie narzędzia | `(reservation_id, tool_call_id)` PK | wywołanie narzędzia już rozliczone pomijane w koszcie nowego obciążenia |
| kontrola i rozliczenie wywołania API | `<call_id>` (UUIDv5 z `<reservation_id>:<anthropic_request_ref>`), klucz `<call_id>:settle` | ta sama odpowiedź z `Idempotent-Replayed: true`; wywołanie rozliczane jeden raz |
| zwolnienie, `capture` z `final` | stan rezerwacji | `closed`/`released` — `200` z tym samym stanem |
| obciążenie po wygaśnięciu | — | przyjmowane (praca wykonana musi być rozliczona); rezerwacja `expired` przechodzi w `closed` |
| przydział ze Stripe | `credit_ledger.stripe_object_id` UNIQUE | jak dziś `klucz_stripe` |

### 4.5 Reguły

1. Rezerwacja, sygnał, obciążenie i zwolnienie wykonują się w jednej transakcji z `SELECT … FOR UPDATE` na `credit_balances` konta rozliczeniowego (wiersz założony wcześniej `INSERT … ON CONFLICT DO NOTHING`).
2. Plan nie ogranicza liczby rezerwacji w trakcie (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); jedynym ograniczeniem jest saldo kredytów okresu. Wywołujący nie zakłada osobnej rezerwacji limitu dla przebiegów.
3. Brak kredytów — `402 brak-kredytow` z `upgrade_url` (propozycja wyższego planu) i `top_up_url`; plan bez AI — `402 wymagany-premium` (`reason=plan_without_ai`). Odpowiada to rozróżnieniu `credits_exhausted` / `premium_required` z `docs/architecture/agent-nexus.md`, decyzja „Brak kredytów — `402 brak-kredytow` obok `402 wymagany-premium`”.
4. Saldo nigdy nie schodzi poniżej zera, a stanu „nieopłacone” nie ma: kolumny `unpaid` i zapisu o nadwyżce nie ma w modelu. Nadwyżce zapobiega kontrola przed wywołaniem z blokadą kosztu maksymalnego (rozdz. 4.7), nie przycinanie po fakcie. Gdyby mimo to koszt z `usage` przekroczył blokadę (błąd szacowania), księga księguje tyle, ile zostało na koncie, a zdarzenie jest błędem krytycznym: metryka `nexus_billing_charge_capped_total` (licznik zdarzeń, bez kwot na koncie użytkownika) i alert operatora; Danaco nie dopłaca za użytkownika i nie zapisuje długu.
5. Rezerwacja bez sygnału i obciążenia przez 15 min — pętla w `danaco-nexus-billing-webhooks` ustawia `expired` i zwalnia `hold` (zabezpieczenie po awarii wywołującego). Przebieg dłuższy wysyła sygnał co 60 s.
6. Przydziału startowego nie ma: konto z planem z AI dostaje przydział `plan` na okres, a konto bez AI nie dostaje kredytów; okresu próbnego nie ma (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); dzisiejszy `pierwszy_przydzial` nie przechodzi (`docs/adr/0003-billing-and-payments.md` rozdz. 7.3 pkt 7).
7. Koszt wywołań modelu: cennik modelu użytego w wywołaniu (`credits/pricing.py`, plik `config/catalog/anthropic_prices.json`: wejście, wyjście, zapis i odczyt pamięci podręcznej, wyszukiwanie w sieci — wartości z cennika Anthropic, wersjonowane) × pola `usage` odpowiedzi × mnożnik marży z konfiguracji (rozdz. 4.7); stawki `1K_INPUT`, `1K_OUTPUT`, `MINIMUM` i stała `quick_action`=2 nie przechodzą. Pozycje niebędące kosztem Anthropic (`KOSZT_NARZEDZI` dla programów serwera, jednostki mediów `units`) zostają w `credits/rates.py` do decyzji „Ceny pozycji niebędących kosztem Anthropic”; zmiana cen i stawek tylko w repozytorium `nexus-billing` (wersje w `details.pricing_version` i `details.rates_version` każdego obciążenia, `GET /api/billing/v1/internal/credit-rates`).
8. Brak odpowiedzi `nexus-billing`: rezerwacja — wywołujący odmawia pracy (`503 usluga-niedostepna` do klienta); obciążenie — wywołujący ponawia z tym samym kluczem z własnej skrzynki nadawczej (`docs/architecture/agent-nexus.md` rozdz. 7.6).
9. `identity.account.deleted` — nowe rezerwacje konta (jako `actor_sub` i jako konto rozliczeniowe) `401 konto-nieaktywne`; aktywne rezerwacje przyjmują obciążenia za pracę już wykonaną (`capture` dalej działa) i są zamykane po ostatnim obciążeniu (identity zatrzymuje przebiegi `nexus-agent` i `nexus-agents` synchronicznie przez `stop-runs` przed blokadą konta — audyt nr 8). Po kopercie `identity.account.deleted` pozostałe rezerwacje mają stan `released`, a `capture` na nich — `404 nie-znaleziono` (praca po usunięciu konta nie jest rozliczana).

### 4.6 Kryteria (testy w `nexus-billing/tests/credits/`, PostgreSQL)

| Id | Test | Oczekiwany wynik | Źródło |
|---|---|---|---|
| Kryterium 1 | rezerwacja `run` konta Free | `402 wymagany-premium`, 0 wierszy w `credit_reservations` i `limit_reservations` | Free bez AI |
| Kryterium 2 | zadanie `kind=tool` (`change_background`) od rezerwacji do `capture` z `final: true` | w księdze dokładnie jeden wpis `charge` = 6, `ref_type=tool`, `ref_id` = numer zadania | audyt 06 WYSOKI nr 57 (T5: brak ruchu w księdze) |
| Kryterium 3 | trzy równoległe rezerwacje `tool` jednego konta | `201`, `201`, `429 zbyt-wiele-zadan` (`kind=tool`, `limit=2`) | audyt 06 WYSOKI nr 57 (T5: 202/202/202) |
| Kryterium 4 | saldo pokrywa jedno wywołanie modelu szybkiej akcji (blokada z kontroli wywołania), dwie równoległe wywołania | jedno `201`, drugie `402 brak-kredytow`; po rozliczeniu pierwszego saldo = saldo początkowe − koszt z `usage` × marża | audyt 06 ŚREDNI nr 59 (test równoległych akcji: 200/200, obciążenie 1) |
| Kryterium 5 | trzy równoległe `quick_action` przy dużym saldzie | `201`, `201`, `429 zbyt-wiele-zadan` | audyt 06 ŚREDNI nr 59 |
| Kryterium 6 | 50 równoległych pierwszych rezerwacji świeżego konta Premium | 0 błędów 500, jeden wiersz `credit_balances`, brak przydziału `start` | audyt 06 obserwacja `IntegrityError` |
| Kryterium 7 | przebieg wznowiony 2 razy: obciążenia segmentów z powtórzonymi `tool_call_ids` | każde wywołanie narzędzia w kosztach dokładnie raz | audyt 06 ŚREDNI nr 40 |
| Kryterium 8 | powtórzenie obciążenia z tym samym `Idempotency-Key` (10 razy równolegle) | jeden wpis; pozostałe odpowiedzi z `Idempotent-Replayed: true` albo `409 konflikt`; saldo zmienione raz | idempotencja `docs/architecture/overview.md`, załącznik „Idempotencja (`Idempotency-Key`)” |
| Kryterium 9 | rezerwacja bez sygnału 15 min (zegar wstrzyknięty) | `expired`, hold zwolniony, późne obciążenie przyjęte | wygaszanie |
| Kryterium 10 | dwa przebiegi tego samego konta naraz przy saldzie na jeden | drugi dostaje `402 brak-kredytow` z `upgrade_url`; brak odmowy z powodu liczby przebiegów | saldo |
| Kryterium 11 | sygnał przy `charged + pending_cost > run_cap` | `stop`, `reason=run_cap` | pułapy decyzja 12 |
| Kryterium 12 | `identity.account.deleted` w trakcie przebiegu: nowa rezerwacja, potem `capture final` trwającej | `401 konto-nieaktywne`; `capture` przyjęte (jeden wpis `charge`); po usunięciu danych konta (etap 2) kolejne `capture` — `404` | usuwanie konta |
| Kryterium 13 | kontrola wywołania przy saldzie za niskim na samo wejście i minimalną odpowiedź (`count_tokens` wykonane, atrapa API Anthropic liczy żądania `messages`) | `402 brak-kredytow`, 0 żądań `messages` w atrapie, 0 wpisów `charge`, czynność zatrzymana z komunikatem o braku kredytów | wymaganie rozliczeń pkt 4 |
| Kryterium 14 | kontrola wywołania przy saldzie pokrywającym wejście: odpowiedź zużywa całe dozwolone `max_tokens` (także z myśleniem i wyszukiwaniem w sieci do limitu `max_uses`) | `max_tokens` wysłane do API ≤ dozwolone z salda; koszt z `usage` × marża ≤ saldo przed wywołaniem; saldo po ≥ 0; test własności (Hypothesis) na losowych saldach, cennikach i `usage` | pkt 4, 5 |
| Kryterium 15 | wywołanie przerwane w trakcie strumienia (połączenie zerwane po N żetonach wyjścia; anulowanie przez użytkownika) | wpis `charge` za żetony wejścia i wyjścia odczytane do chwili przerwania, `settle` ze statusem `aborted`, blokada zwolniona; stan wątpliwy do uzgodnienia z raportem Anthropic oznaczony w `details` | pkt 3 |
| Kryterium 16 | wywołanie zakończone błędem lub odrzucone (429, 529, 4xx, `stop_reason=refusal` z `usage`) | naliczone dokładnie to, co wynika z `usage` odpowiedzi (0, gdy odpowiedź jej nie zawiera); `settle` ze statusem `error` albo `rejected`; blokada zwolniona | pkt 3 |
| Kryterium 17 | zestaw wywołań wielu użytkowników z zapisem pól `usage` (wejście, wyjście, zapis i odczyt pamięci podręcznej, `server_tool_use`) na różnych modelach | Σ naliczeń użytkowników ÷ marża = Σ kosztu z `usage` i cennika modeli (tolerancja: zaokrąglenie do najmniejszej jednostki salda × liczba wpisów); `details.api_cost` sumuje się dokładnie do kosztu z `usage` | pkt 6 |
| Kryterium 18 | wywołania wewnętrzne i podagenci (żądania z procesu Agent SDK, w tym modelu krótkiego i podagenta, równolegle z żądaniem głównym) dwóch użytkowników | każde wywołanie przypisane do użytkownika, który uruchomił czynność (`actor_sub`, `reservation_id`); żądanie bez ważnego tokenu przebiegu odrzucone przed wysłaniem do API; zużycie jednego użytkownika nie zmienia salda drugiego | pkt 1 |
| Kryterium 19 | zmiana mnożnika `DANACO_NEXUS_2_BILLING_MARGIN` w konfiguracji; start bez wartości | naliczenie zmienia się proporcjonalnie bez zmiany kodu; brak wartości lub wartość ≤ 0 — usługa nie startuje, `/health/ready` 503 | pkt 2 |
| Kryterium 20 | 50 równoległych wywołań jednego konta przy saldzie na kilka | suma blokad ≤ saldo, część dostaje `402 brak-kredytow`, saldo po rozliczeniu ≥ 0, żaden wpis księgi nie przekracza salda sprzed niego | pkt 4, 5 |

Przypadki od „kontrola wywołania przy saldzie za niskim na samo wejście i minimalną odpowiedź” do „50 równoległych wywołań jednego konta przy saldzie na kilka” uruchamia też atrapa API Anthropic w testach `nexus-agent` (proxy modelu, `docs/architecture/agent-nexus.md` rozdz. 4). Te same przypadki od „zadanie `kind=tool` od rezerwacji do `capture`” do „trzy równoległe `quick_action` przy dużym saldzie” usługi Premium powtarzają w swoich testach E2E (moduły Obrazy/Tłumacz/Wycinanie i szybka akcja) — kryteria ukończenia kroku „Rozliczenie” planu Agent Nexus i zadań `kind=tool`; scenariusze są w `contracts/credits/` i w atrapie `nexus-billing-contract`.

---

### 4.7 Rozliczenie wywołań API Anthropic (jeden klucz, koszt z `usage`, brak salda ujemnego)

Wiążące wymaganie właściciela (06.10.2026; `docs/architecture/overview.md` rozstrzygnięcie 27). Dotyczy każdego żądania do API Anthropic wykonanego w imieniu użytkownika, niezależnie od drogi: przebieg Agent SDK, wywołanie wewnętrzne SDK (na przykład model krótki, streszczanie kontekstu), podagent, `ToolContext.complete`.

**Jedno konto, przypisanie do użytkownika.** Danaco ma jedno konto API Anthropic i jeden klucz (`docs/architecture/agent-nexus.md` rozdz. 4). Przypisanie do użytkownika nie wynika z konta Anthropic, tylko z tokenu przebiegu, który proxy modelu sprawdza przed każdym żądaniem: token wskazuje użytkownika, rezerwację i `billing_account`. Żądanie bez ważnego tokenu nie jest przekazywane do API. Każde wywołanie ma wiersz w `credit_calls` (rozdz. 2.5) powiązany z rezerwacją i wpisem księgi, z identyfikatorem żądania Anthropic (nagłówek odpowiedzi `request-id`) do uzgodnień.

**Za co płaci użytkownik.** Za te same pozycje, które Anthropic nalicza Danaco: tokeny wejścia (prompt systemowy, historia, pliki, wyniki narzędzi), tokeny wyjścia (w tym myślenie), zapis i odczyt pamięci podręcznej (`cache_creation_input_tokens`, `cache_read_input_tokens`) i narzędzia po stronie Anthropic (`server_tool_use`, na przykład wyszukiwanie w sieci), według cennika modelu, którym wykonano wywołanie (pole `model` odpowiedzi).

**Wzór.** `koszt_api = Σ pozycja × cena pozycji modelu` (cennik z `config/catalog/anthropic_prices.json`, wersja w `details.pricing_version`); `naliczenie = koszt_api × DANACO_NEXUS_2_BILLING_MARGIN`, przeliczone na jednostkę salda (`DANACO_NEXUS_2_BILLING_CREDITS_PER_USD`, sprawa „Jednostka i kurs salda”) i zaokrąglone w górę do najmniejszej jednostki salda. Marża jest mnożnikiem z konfiguracji wydania, bez wartości domyślnej w kodzie; bez niej usługa nie startuje (kryterium „zmiana mnożnika `DANACO_NEXUS_2_BILLING_MARGIN` w konfiguracji; start bez wartości”). Dokładny `koszt_api` zapisuje się w `details.api_cost` (liczba dziesiętna), co pozwala sprawdzić, że suma naliczeń podzielona przez marżę odpowiada zużyciu z odpowiedzi API (kryterium „zestaw wywołań wielu użytkowników z zapisem pól `usage` na różnych modelach”).

**Kontrola przed każdym wywołaniem (proxy modelu, `credit-reservations/{id}/calls`).**

1. Proxy wylicza liczbę tokenów wejścia przez `POST /v1/messages/count_tokens` dla tego samego żądania (model, `system`, `messages`, `tools`) i wysyła do `nexus-billing`: `{model, input_tokens, requested_max_tokens, cache_write: bool, web_search_max_uses}`. Klucza Anthropic `nexus-billing` nie posiada (decyzja „Lista zależności zakazanych w Free tylko w `nexus-platform/contracts/free-bez-ai.json`” części „Płatności, kredyty i rozliczenia”).
2. `nexus-billing` liczy koszt wejścia (przy `cache_write=true` po stawce zapisu pamięci podręcznej, jako górne ograniczenie) i koszt minimalnej odpowiedzi (`DANACO_NEXUS_2_BILLING_MIN_OUTPUT_TOKENS` w konfiguracji wydania) z marżą. Gdy dostępne saldo tego nie pokrywa: `402 brak-kredytow` z `reason=input_not_covered`; proxy nie wysyła żądania do API, praca kończy się z `end_reason=credits`, a użytkownik widzi komunikat o braku kredytów z odnośnikiem do doładowania. Wywołanie nie kosztuje nic.
3. Gdy pokrywa: odpowiedź `201 {call_id, allowed_max_tokens, allowed_web_search_uses, hold}`, gdzie `allowed_max_tokens = min(requested_max_tokens, ⌊(dostępne saldo − koszt wejścia) ÷ (cena żetonu wyjścia × marża)⌋)`; limit `max_uses` narzędzia wyszukiwania w sieci jest obniżany tak, aby suma kosztu wejścia, wyszukiwań i wyjścia mieściła się w saldzie. Proxy zapisuje te wartości w żądaniu przed wysłaniem. Myślenie liczy się do `max_tokens`; gdy wybrany model przyjmuje budżet myślenia (`budget_tokens`), proxy obniża go poniżej dozwolonego `max_tokens`, a gdy się nie da — traktuje saldo jako niewystarczające (pkt 2).
4. `hold` = koszt wejścia + koszt `allowed_max_tokens` + koszt dozwolonych wyszukiwań, z marżą; zmniejsza dostępne saldo do chwili rozliczenia, więc równoległe wywołania jednego konta (podagenci) nie przekroczą salda razem (kryterium „50 równoległych wywołań jednego konta przy saldzie na kilka”).

**Rozliczenie (`credit-reservations/{id}/calls/{call_id}/settle`).** Proxy po zakończeniu wywołania wysyła `{status: completed | aborted | error | rejected, usage, model, request_id}` z polami `usage` odpowiedzi (przy strumieniu: `message_start` i skumulowane `message_delta`). `nexus-billing` liczy naliczenie wzorem powyżej, księguje wpis `charge` z kluczem idempotencji `<call_id>:settle` i zwalnia resztę blokady. Naliczane jest wszystko, co Anthropic naliczył, także wywołania przerwane, zakończone błędem lub odrzucone: przy przerwanym strumieniu liczą się żetony wejścia i wyjścia odczytane do chwili przerwania, a gdy odpowiedź nie niesie `usage` (błąd przed przetworzeniem) — zero. Wywołanie, którego zużycia nie da się ustalić (zerwane połączenie bez zdarzeń końcowych), zostaje w stanie wymagającym uzgodnienia z dobowym raportem zużycia i kosztów Anthropic (sprawa „Uzgodnienie wywołań ze stanem niepewnym”); do tego czasu jego blokada nie jest zwalniana, a po wygaśnięciu (15 min) obciążenie obejmuje zużycie znane z kontroli (wejście) i odczytane z strumienia.

**Saldo i brak długu.** Saldo nie schodzi poniżej zera (`CHECK balance >= 0`), nie istnieje stan „nieopłacone”, a Danaco nie pokrywa różnicy za użytkownika (reguła 4 w rozdz. 4.5). Kontrola przed wywołaniem sprawia, że dozwolony koszt maksymalny mieści się w saldzie. Limity wydatków `nexus-agent` (globalny, na aplikację, na użytkownika w USD) pozostają osobną barierą bezpieczeństwa platformy i nie zastępują salda: `max_budget_usd` przebiegu to mniejsza z wartości reszty limitów i dostępnego salda ÷ marża.

**Pozycje spoza Anthropic.** Programy serwera (`KOSZT_NARZEDZI`) i jednostki mediów (`units`) nie są kosztem Anthropic; ich ceny zostają w `credits/rates.py` do decyzji „Ceny pozycji niebędących kosztem Anthropic”.

## 5. Styk z Nexus Wallet

Nexus Wallet jest wyłącznie widokiem: nie zapisuje niczego w `nexus-billing`, nie tworzy sesji Checkout ani Portalu, nie doładowuje. Przyciski „Zmień plan”, „Przedłuż dostęp”, „Zmień kartę”, „Zapłać fakturę” prowadzą do ekranu „Plan i płatności” w Nexus Home (`<adres Home>/billing?action=…`, adres z `manage_url`, rozdz. 2.4.5), który przez BFF Home woła trasy zapisu. Wallet przekazuje do `nexus-billing` token dostępu użytkownika (`aud=nexus-billing`, zakres `nexus.billing`), a `nexus-billing` wyznacza konto z `sub`. Wallet nie ma tras zapisu (`docs/architecture/wallet.md`).

| Trasa (`GET`, zakres `nexus.billing`) | Dane dla Wallet |
|---|---|
| `/api/billing/v1/wallet/summary` | `plan` (`tier`, `name`, `period`, `status`, `current_period_end`, `cancel_at_period_end`), `next_payment` (`amount_minor`, `currency`, `date` — z podglądu faktury, pamięć podręczna 1 h), `credits` (`available`, `usage_share`, `exhausted`, `period_end`; bez liczb kredytów), `payment_method` (`brand`, `last4`, `exp_month`, `exp_year` albo `null`), `invoice_due` (faktura do zapłaty z `hosted_url` albo `null`), `organization` (`org_id`, nazwa organizacji Business, rola albo `null`), `manage_url` (`<DANACO_NEXUS_2_BILLING_HOME_URL>/billing`) |
| `/api/billing/v1/subscription` | stan subskrypcji z `state` (tytuł, komunikat, działanie) |
| `/api/billing/v1/invoices`, `/invoices/{invoice_id}` | lista faktur: numer, data, kwota brutto, VAT, stan, rodzaj, adres strony; adres PDF świeży przy każdym żądaniu |
| `/api/billing/v1/transactions` | historia transakcji (rodzaj `subscription_payment`, `top_up`, `refund`, `plan_change`, `failed_payment`; kwota, data, faktura, noty korygujące) |
| `/api/billing/v1/credits`, `/credits/ledger` | udział zużycia; historia: data, opis („Praca agenta”, „Przedłużenie dostępu”), udział w zakresie okresu, usługa — bez liczb kredytów; w planach bez AI `{available: false}` / 402 |
| `/api/billing/v1/payment-methods` | karty: marka, 4 cyfry, ważność, domyślna |
| `/api/billing/v1/catalog` | cennik do porównania planów |

Zdarzenia dla Wallet (odświeżenie widoku; powiadomienia przez temat „Powiadomienia w ekosystemie Nexus”): `billing.invoice.issued`, `billing.invoice.paid`, `billing.credit_note.issued`, `billing.payment.failed`, `billing.credits.low`, `billing.subscription.changed`. Wallet nie przechowuje kopii danych rozliczeń.

---

## 6. Migracja subskrypcji Stripe — kontrakt danych dla poza planem 2.0

> Migracja danych z Nexusa 1.0 jest poza planem budowy Nexusa 2.0 (decyzja właściciela 07.10.2026; ewentualnie osobny projekt). Rozdział zostaje wyłącznie jako materiał informacyjny i nie jest zależnością żadnego kroku.

Wykonanie (kolejność, okna, cofnięcie, komunikacja, skrypty w `nexus-platform/migracje`) należy do planu `migracja`; tu wyłącznie kontrakt. Stan danych z inwentarza migracji: 0 klientów i 0 subskrypcji Stripe, 0 faktur, 0 Grup; konta klientów przechodzą na `free`, konto właściciela na `internal_unlimited` (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”, bez mapowania planów); do przeniesienia: subskrypcja właściciela instalacji (`bez_limitu`, `aktywna`) i historia ruchów kredytów kont istniejących; 21 subskrypcji i 78 sald osieroconych nie przechodzi (wykazane licznością i sumą w raporcie).

**Sposób zapisu: trasy importu (nie CLI z dostępem do bazy).** Skrypt migracji (`migrations/nexus_migrations/cele.py`) woła trasy `nexus-billing` na porcie wewnętrznym tokenem klienta `nexus-platform-migrations-service` z zakresem `nexus.billing.internal` (`docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”). Każda trasa przyjmuje wsad do 500 rekordów, jest idempotentna po kluczu źródła i zwraca `{accepted, skipped, errors: [{source_id, reason}]}`.

| Trasa | Wsad | Klucz idempotencji | Cel |
|---|---|---|---|
| `POST /api/billing/v1/internal/import/subscriptions` | `{account_sub, source: "stripe"\|"operator", plan_code, status, period, current_period_start, current_period_end, cancel_at_period_end, coupon_code, stripe_customer_id?, stripe_subscription_id?, legacy_reference, last_event_at}` | `account_sub` | `stripe_customers`, `subscriptions`; status `none` bez Stripe — konto Free (wiersz nie powstaje, `skipped` z powodem) |
| `POST /api/billing/v1/internal/import/credit-opening-balances` | `{billing_account_sub, balance, granted, used, source_balance_after_last}` | `billing_account_sub` | `credit_balances` + jeden wpis `credit_ledger` `reason=opening_balance`, `ref_type=migration`, `delta = balance` |
| `POST /api/billing/v1/internal/import/credit-ledger-history` | `{source_id, billing_account_sub, delta, balance_after, reason, description, run_id, stripe_key, created_at}` | `(source='nexus-ai', source_id)` | `credit_ledger_history` (tylko odczyt; widoczna w `GET /api/billing/v1/credits/ledger`) |
| `POST /api/billing/v1/internal/import/stripe-events` | `{id, type, status, received_at, processed_at}` (ostatnie 90 dni) | `id` | `stripe_events` (rozpoznawanie duplikatów po przełączeniu adresu webhooka) |
| `POST /api/billing/v1/internal/import/funnel` | `{test_accounts, entry_sources, events, margin_parameters}` | klucze źródła | `funnel_*`, `margin_parameters` |
| `POST /api/billing/v1/internal/import/stripe-metadata` | `{dry_run: bool, accounts: [account_sub]}` | `account_sub` | `nexus-billing` sam zapisuje metadane w Stripe (`Idempotency-Key: nexus-migracja-<obiekt>`); zwraca raport bez danych osobowych: identyfikator Stripe, `sub`, wynik |
| `GET /api/billing/v1/internal/import/summary` | — | — | liczności i sumy do raportu zgodności migracji |

Klucz Stripe pozostaje wyłącznie w `nexus-billing`; skrypt migracji nie potrzebuje sekretu Stripe (`<katalog konfiguracji serwera>/nexus-platform/migracje.env` go nie zawiera).

**Księga: bilans otwarcia + historia tylko do odczytu.** Nowa księga zaczyna się wpisem `opening_balance` na konto (= `platnosci_kredyty.saldo`); ruchy źródła trafiają do `credit_ledger_history` bez wpływu na saldo. Niezmiennik po imporcie: `credit_balances.balance = Σ credit_ledger.delta` dla każdego konta; `Σ opening_balance` = `Σ saldo` kont istniejących w źródle; dla każdego konta `saldo` źródła = ostatnie `saldo_po` w źródle (spójność księgi źródła sprawdza skrypt migracji przed wysłaniem).

**Odwzorowanie pól (baza Nexus AI — `nexus_billing`)**

| Źródło | Cel | Reguły |
|---|---|---|
| `platnosci_subskrypcje.uzytkownik` (String 100: UUID z łącznikami, adres e-mail albo login administratora) | `account_sub`, `stripe_customers.legacy_reference` | UUID — `sub` bez zmiany (`docs/architecture/overview.md` rozdz. 17, ADR 5); e-mail — `portal_users.id` po adresie; login administratora i `ADMIN_OWNER` `00000000-0000-0000-0000-0000000000a1` — `sub` rekordu konta właściciela (migracja z Nexusa 1.0 — poza planem 2.0); nierozpoznane — raport, bez importu |
| `platnosci_subskrypcje.stripe_customer_id` | `stripe_customers.stripe_customer_id` | bez zmiany; konflikt dwóch kont na jednym kliencie — raport |
| `platnosci_subskrypcje.stripe_subscription_id`, `plan_kod`, `status`, `okres`, `okres_od`, `okres_do`, `anuluj_na_koniec`, `kupon`, `zdarzenie_at` | `subscriptions.*` | `plan_kod`: `bez_limitu` — `internal_unlimited`; każdy inny kod i stan — konto `free` bez wiersza subskrypcji (brak płacących klientów, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”; `migrations/mapy/plany.json` z dwoma wpisami); `aktywna` — `active` |
| subskrypcja właściciela (`bez_limitu`, `aktywna`, bez Stripe) | `subscriptions` z `source='operator'`, `stripe_subscription_id` NULL | `engine.py` (część „Model uprawnień Free/Premium”) daje `plan=premium`, `tier` = `internal_unlimited` (decyzja „Plan `bez_limitu` zastępowany nadpisaniami operatora lub planem `internal`” części „Model uprawnień Free/Premium”) |
| `platnosci_kredyty` (konta istniejące) | `credit_balances` + `opening_balance` | `owner_id` — `billing_account_sub` |
| `platnosci_kredyty_ruchy` (konta istniejące) | `credit_ledger_history` | `powod` bez tłumaczenia (zachowany napis źródła), `klucz_stripe` — `stripe_key`, `run_id` — `ref_id` |
| `platnosci_faktury`, `platnosci_kupony` | `invoices`, `coupons` | dziś 0 wierszy; przy > 0 trasa analogiczna (`/api/billing/v1/internal/import/invoices`) dopisywana przed oknem |
| `platnosci_zdarzenia` | `stripe_events` | ostatnie 90 dni (dziś 1 wiersz) |
| `grupy`, `grupy_czlonkowie` | — (nie przechodzą: plan grupowy wygasa, organizacje Business powstają od nowa przez weryfikację domeny) | dziś 0 wierszy |
| `lejek_*` | `funnel_*`, `margin_parameters` | `konto_id` — `account_sub` |

**Metadane obiektów Stripe — klucz `nexus_sub`, wartość = `sub`**, zgodny z nazwami pól `sub`, `account_sub`, `member_sub`, `owner_sub` w API i zdarzeniach; dziś 0 obiektów Stripe Nexusa, więc zapis metadanych nie wymaga przepisywania danych. Polecenie `nexus-billing-cli migrate-stripe-metadata --dry-run|--apply`, używane przez plan `migracja`, jest cienką nakładką na trasę `POST /api/billing/v1/internal/import/stripe-metadata` (token `nexus.billing.internal`, bez klucza Stripe po stronie skryptu migracji).

| Obiekt | Dziś | Po migracji (zapisuje `nexus-billing`) | Odczyt w okresie przejściowym |
|---|---|---|---|
| Customer | `metadata.uzytkownik` | `metadata.nexus_sub` = `sub`, `metadata.nexus_source` = `nexus-billing` | `nexus_sub`, potem `uzytkownik` |
| Subscription | `metadata.uzytkownik`, `plan`, `okres` | `metadata.nexus_sub`, `nexus_plan_code`, `nexus_period` (dawne klucze zostają do końca subskrypcji) | j.w.; faktury przez `parent.subscription_details.metadata` |
| Checkout Session (nowe) | `client_reference_id` = `uzytkownik`, `metadata.uzytkownik`, `plan`, `okres`, `doladowanie`, `kwota_gr`, `kredyty` | `client_reference_id` = `sub`, `metadata.nexus_sub`, `nexus_plan_code`, `nexus_period`, `nexus_top_up_minor` | — |

Identyfikatory cen Stripe nie zmieniają się przy migracji; zmiana cen istniejących subskrypcji to decyzja tematu „Cennik i lejek” i osobny krok planu `migracja`. Filtr zdarzeń obcych produktów na wspólnym koncie Stripe: brak `metadata.nexus_sub` i `client_reference_id` niebędący UUID — `skipped`.

**Warunek przełączenia** (dla planu `migracja`, okno przełączenia „tożsamość, płatności, profil Home”): `GET /api/billing/v1/internal/import/summary` zgodny z raportem migracji; `nexus-billing-cli shadow-compare` = 0 różnic; most monolitu (krok „Most przejściowy monolitu Nexus AI”) zielony na przedsionku ekosystemu; od chwili przełączenia adresu webhooka w panelu Stripe zdarzenia przyjmuje wyłącznie `nexus-billing` (`/api/billing/v1/webhooks/stripe`), punkt Nexus AI zwraca 410; zdarzenia z okna przełączenia Stripe doręcza ponownie (do 3 dni), pętla uzupełniania luk pobiera brakujące z `GET /v1/events`, a dziennik `stripe_events` rozpoznaje duplikaty.

---

## 7. Rozwiązanie — Rozliczenia i płatności

### 7.1 Problem i stan wyjściowy

Rozliczenia są dziś częścią monolitu Nexus AI: Stripe przez REST bez biblioteki, trzy plany sprzedażowe i plan wewnętrzny, okres próbny jako tryb planu, kredyty jako jednostka pracy agenta z księgą, doładowania kwotami, plan Grupa z miejscami, webhook z dziennikiem i ponawianiem (rozdz. 2.1). Słabości z punktu widzenia Nexus 2.0: (1) kredyty sprawdzane i obciążane w procesie agenta (stan trwających przebiegów w pamięci `runner.py`), więc każda inna usługa musiałaby powtarzać tę logikę — moduły i szybka akcja już jej nie powtórzyły (audyt 06); (2) plan i stan opłacenia wyliczane wewnątrz OIDC przez odczyt tabel płatności; (3) dwa niezgodne źródła parametrów planów (`plany.py` i `cennik.json`); (4) sekrety w plikach zapisywanych skryptem z wadami (audyt 06); (5) wiadomości o płatnościach wysyłane z modułu płatności zamiast przez wspólne powiadomienia.

### 7.2 Rozwiązanie

| Decyzja | Uzasadnienie | Odrzucone warianty |
|---|---|---|
| Jedno repozytorium `nexus-billing` z bazą `nexus_billing`, jedyny posiadacz klucza Stripe, razem z modułem uprawnień część „Model uprawnień Free/Premium” | jedno miejsce prawdy o pieniądzach, kredytach i uprawnieniach; rezerwacja kredytów w jednej transakcji | billing jako biblioteka w każdej usłudze (wiele kopii klucza i księgi); uprawnienia w osobnej usłudze (dwie bazy, rozjazd stanu) |
| Stripe przez REST (`httpx`) bez biblioteki `stripe` | kod działa produkcyjnie, atrapa protokołu w testach, pełna kontrola wersji API | oficjalna biblioteka — możliwa później przez inną implementację protokołu `KlientStripe` |
| `cennik.json` w `nexus-billing/catalog` jako jedyne źródło cen; witryna bierze plik z artefaktu; liczby limitów jedynie w `tiers.yaml` (część „Model uprawnień Free/Premium”) i wstawiane do pliku dla witryny przy budowie; ceny Stripe weryfikowane przy starcie | każda liczba ma jedno miejsce zapisu; rozbieżność ze Stripe wykrywana maszynowo | ceny w zmiennych środowiska (`DANACO_NEXUS_2_BILLING_AMOUNTS`) — dziś rozjechane z witryną; `cennik.json` w witrynie z kontrolą jakości porównującą z katalogiem billing (dwa pliki z cenami) |
| Kredyty z rezerwacją przed pracą i obciążeniem idempotentnym po pracy w `nexus-billing` | usuwa całą klasę błędów z audytu 06; usługi Premium nie liczą salda | obciążenie po fakcie bez rezerwacji (dzisiejszy stan — praca bez zapłaty przy wyścigu) |
| Koszt wywołań modelu liczy `nexus-billing` z pól `usage` odpowiedzi API, cennika modelu i mnożnika marży z konfiguracji (rozdz. 4.7) | użytkownik płaci za te same pozycje, które Anthropic nalicza Danaco; jedno miejsce cen; zmiana cen i marży bez wydań usług | stały przelicznik kredytów na żetony; koszt liczony przez wywołującego |
| Kontrola przed każdym wywołaniem API (`count_tokens`, blokada kosztu maksymalnego, ograniczenie `max_tokens`); saldo nigdy poniżej zera, bez stanu „nieopłacone” | Danaco nie dopłaca za użytkownika; praca bez pokrycia nie rusza | przycinanie po fakcie z zapisem nadwyżki (`unpaid`); dług na koncie |
| Ceny netto z VAT 23% doliczanym w Stripe (`tax_behavior=exclusive`), okres miesięczny albo roczny (11 × cena miesięczna), bez okresu próbnego (decyzja właściciela 04.10.2026) | jedna lista cen w `cennik.json`, dwie ceny Stripe na plan | okres próbny (odrzucony przez właściciela) |
| Organizacje Business: członkostwo w `nexus-identity` (jedna organizacja na domenę), zaproszenia w `nexus-workspace`; każde konto ma własną subskrypcję Business, billing nie sprzedaje miejsc | rozdział tożsamości od pieniędzy; zgodne z ofertą (Business = plan jednej osoby) | plan grupowy z miejscami (wycofany 04.10.2026) |
| Zdarzenia `billing.*` przez `event_outbox`; wiadomości wysyła notifier tematu „Powiadomienia w ekosystemie Nexus” | jedna droga powiadomień; zdarzenie nie ginie przy restarcie | wysyłka poczty z billing (dziś `powiadomienia.py`) |
| Sekrety przez `serwer/sekrety.py` (`platforma`, część „Usługi serwera, środowiska, izolacja, panel operatora”) i `LoadCredential`, klucz ograniczony, dwa sekrety webhooka | brak sekretów w środowisku procesów; jeden mechanizm zapisu dla wszystkich składników; rotacja bez przerwy | własny skrypt zapisu w repozytorium billing; pliki czytane przez aplikację z `nexus.env` (dziś) |
| Ekrany płatności w Nexus Home (`features/plan`), Wallet tylko widok | jedna ścieżka zapisu; billing bez interfejsu | pakiet interfejsu w `nexus-billing`; zakup i doładowanie z Wallet |

### 7.3 Przepływy

| Przepływ | Kroki |
|---|---|
| Zakup Premium | Nexus Home `<adres Home>/billing` — BFF — `POST /api/billing/v1/checkout-sessions` — Stripe Checkout (karta, NIP, regulamin) — `checkout.session.completed` + `customer.subscription.created` — `subscriptions` — `engine.py` — `billing.subscription.changed` + `billing.entitlements.changed` — `nexus-identity` odświeża oświadczenia — aplikacje włączają punkty rozszerzeń Premium; powrót `<DANACO_NEXUS_2_BILLING_HOME_URL>/billing?checkout=success` — `…/sync` |
| Dołączenie do organizacji Business | konto z planem `business` i adresem w zweryfikowanej domenie organizacji — zaproszenie przez `nexus-workspace` — członkostwo w `nexus-identity` (`identity.organization.membership_changed`) — `billing.entitlements.changed` z `reason=org_membership` (zmiana `org_id`); konto bez planu Business dostaje `402 wymagany-premium` z `reason=plan_not_business` i propozycją planu |
| Zakup roczny | Checkout z ceną `year` (11 × cena miesięczna netto, VAT doliczany) — `billing.subscription.changed` z `period=year`; 30 dni przed odnowieniem `invoice.upcoming` — `billing.renewal.upcoming` |
| Odnowienie | `invoice.paid` (subskrypcja) — przydział `renewal` (idempotentny po `in_…`) — `billing.invoice.paid`, `billing.credits.topped_up` |
| Nieudana płatność | `invoice.payment_failed` — stan `past_due` (okres łaski, plan działa) — `billing.payment.failed`; po próbach Stripe `customer.subscription.deleted` — `canceled` — `billing.entitlements.changed` (członek organizacji Business traci członkostwo, rozdz. 2.9 części „Model uprawnień Free/Premium”) |
| Doładowanie | `POST /api/billing/v1/top-ups` (kwota z cennika) — Checkout `mode=payment` — `checkout.session.completed` z `nexus_top_up_minor` — przydział `top_up` — `billing.credits.topped_up` |
| Praca agenta | rozdz. 4 |
| Zmiana planu | podgląd (`invoices/create_preview`, kwota netto i z VAT) — zmiana z `proration_behavior=create_prorations` i tokenem podglądu — `billing.subscription.changed`; zmiana z `business` na inny plan wyłącza konto z organizacji Business |
| Rezygnacja | Portal klienta (przepływ `subscription_cancel`) — `cancel_at_period_end` — na koniec okresu `canceled` |
| Usunięcie konta | (1) `identity.account.deleted` (szyna) — odmowa nowych rezerwacji (`401 konto-nieaktywne`), zamknięcie trwających po ostatnim obciążeniu, anulowanie subskrypcji Stripe (tryb według tematu „Bezpieczeństwo i RODO ekosystemu Nexus”); (2) po zamknięciu rezerwacji `nexus-billing` usuwa dane: anonimizacja `stripe_customers`, usunięcie migawek, nadpisań, liczników, rezerwacji limitów, `org_roles` i projekcji konta; faktury i księga zachowane (według decyzji „Okres przechowywania faktur i księgi po usunięciu konta”) — potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/billing` (po usunięciu klienta Stripe); (3) `nexus-identity` publikuje `identity.account.purged` po potwierdzeniach wszystkich odbiorców |

### 7.4 Interfejsy i model danych

Przestrzenie tras — rozdz. 2.4.0; trasy klienta — 2.4.1; usług — 2.4.2; operacyjne — 2.4.3; zdarzenia — 2.4.4; adresy powrotu — 2.4.5; model — 2.5; kontrakt kredytów — 4; Wallet — 5; migracja — 6; wersja wiążąca tras, zdarzeń i DDL — `docs/adr/0003-billing-and-payments.md` rozdz. 13.

### 7.5 Kroki wdrożenia

Plan z rozdz. 3 (plan wykonawczy `billing` (poza repozytorium), część „Płatności, kredyty i rozliczenia”: 19 kroków, 62 osobodni; warunkowo krok warunkowy (decyzja „KSeF” rozstrzygnięta za KSeF), +6) w kolejności wykonania z plan wykonawczy `billing` (poza repozytorium) rozdz. 3.1: „Szkielet `nexus-billing`”, „Klient Stripe i podpis”, „Katalog”, „Model danych i trasy importu”, „Klienci dla ekranów”, „Księga kredytów”, „Rezerwacje i obciążenia kredytów”, „Paczka kontraktowa dla usług Premium”, „Webhooki”, „Subskrypcje”, „Faktury, VAT, lejek i raport marży”, „Zdarzenia, integracja z `entitlements` i usuwanie konta”, „Tryb równoległy (cień)”, „Sekrety”, „Organizacje Business”, „Most przejściowy monolitu Nexus AI”, „Obserwowalność i kontrole”, „Wydanie”, „Przełączenie produkcji”. Kamienie: **kontrakt kredytów dla usług Premium** po kroku „Paczka kontraktowa dla usług Premium”; **rozliczenia klientów na przedsionku** po kroku „Klienci dla ekranów”; **most monolitu** (krok „Most przejściowy monolitu Nexus AI”) zielony na przedsionku ekosystemu przed oknem przełączenia „tożsamość, płatności, profil Home”; **produkcja wewnętrzna** po kroku „Wydanie”; **przełączenie produkcji** w kroku „Przełączenie produkcji” w oknie przełączenia „tożsamość, płatności, profil Home” (plan `migracja`).

---

## 8. Rejestr decyzji i sprawy do decyzji właściciela

### 8.1 Decyzje przyjęte w zadaniu

| Nr | Decyzja | Odwracalna |
|---|---|---|
| Decyzja 1 | Trasy klienta pod `/api/billing/v1/…` (port HTTP); kontrakty usług pod `/api/billing/v1/internal/…` na porcie wewnętrznym: kredyty `credit-reservations` (`capture`, `release`, `heartbeat`), uprawnienia w jednej przestrzeni `/api/billing/v1/internal/entitlements/*` (`/{sub}`, `POST /lookups`, `POST /{sub}/reservations`, `PUT /{sub}/usage/{metric}`, `POST /{sub}/usage/{metric}/increments`, `/{sub}/overrides/{feature}`) i `GET /api/billing/v1/entitlements/{sub}`; trasy operacyjne `/health/*` (port HTTP) i `/api/billing/v1/internal/queues*` | tak |
| D2 | `cennik.json` przenosi się do `nexus-billing/config/catalog/`; witryna pobiera plik z artefaktu przypiętego w `components.lock.json`; treść ustala temat „Cennik i lejek”; liczby limitów tylko w `tiers.yaml` (część „Model uprawnień Free/Premium”) | tak |
| Decyzja 3 | Rezerwacja przed każdą pracą płatną (`run`, `task`, `tool`, `quick_action`); plan nie ogranicza liczby prac w trakcie (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); koszt liczy billing | tak |
| Decyzja 4 | Saldo nigdy poniżej zera, bez stanu „nieopłacone” i bez zapisu nadwyżki; zapobiega temu kontrola przed wywołaniem (rozdz. 4.7), a nieprzewidziane przekroczenie to błąd krytyczny z alertem (decyzja właściciela 06.10.2026, zastępuje wcześniejszy zapis `unpaid`) | tak |
| Decyzja 5 | Wiadomości o płatnościach wysyła notifier tematu „Powiadomienia w ekosystemie Nexus” na podstawie `billing.*`; billing nie wysyła poczty | tak |
| Decyzja 6 | Jeden katalog zdarzeń `billing.*` (rozdz. 2.4.4, 12 typów, w tym `billing.credits.exhausted`, `billing.credits.topped_up`, `billing.invoice.paid`, `billing.credit_note.issued`, `billing.renewal.upcoming`, `billing.usage.changed`) w katalogu `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”; usługi Premium nie definiują własnych zdarzeń płatności | tak |
| Decyzja 7 | Organizacje Business: członkostwo w `nexus-identity` (jedna organizacja na zweryfikowaną domenę), zaproszenia w `nexus-workspace`; billing prowadzi tylko projekcję ról `org_roles`; miejsc i planu grupowego nie ma (decyzja właściciela 04.10.2026) | tak |
| Decyzja 8 | Sekrety w `<katalog sekretów>/` (0700/0600 root), zapis przez `serwer/sekrety.py` (`platforma`, część „Usługi serwera, środowiska, izolacja, panel operatora”), `LoadCredential`, klucz ograniczony Stripe, dwa sekrety webhooka | tak |
| Decyzja 9 | Metadane Stripe `nexus_sub` (wartość = `sub`), `nexus_source`, `nexus_plan_code`, `nexus_period`, `nexus_org_id`; dawne klucze (`uzytkownik`, `plan`, `okres`) czytane do końca subskrypcji | tak (dopisanie metadanych w Stripe jest trwałe, ale nieszkodliwe) |
| Decyzja 10 | Lejek i raport marży w `nexus-billing/funnel` (dane z faktur i księgi); taksonomię ustala temat „Cennik i lejek” | tak |
| Decyzja 11 | Python 3.12.14 (zgodnie z `wersje-narzedzi.toml` i kontrolą jakości `platforma`, części „Potok repozytoriów i wydań, budowa główna”) | tak |
| Decyzja 12 | Moduł `entitlements` (część „Model uprawnień Free/Premium”) w tym samym pakiecie i bazie; wspólne tabele `plans` (z `limits` z `tiers.yaml`), `entitlement_features`, `org_roles`, `usage_counters`, `limit_reservations`, `account_projection`, `event_outbox`, `idempotency_requests` w jednym łańcuchu Alembic (krok „Model danych i trasy importu”) | tak |
| Decyzja 13 | Jednostka webhooków `danaco-nexus-billing-webhooks` (port 9232, Caddy `/api/billing/v1/webhooks/stripe`) prowadzi też pętle w tle (ponawianie, uzupełnianie luk, uzgadnianie, wygaszanie rezerwacji, publikacja `event_outbox`, odbiór `identity.*`); osobnej jednostki `-worker` nie ma | tak |
| Decyzja 14 | Ekrany płatności wyłącznie w `nexus-home/nexus-home-app/apps/home-web/src/features/plan/` (krok „Plan i płatności w `features/plan`” planu Nexus Home); `packages/billing-ui` nie powstaje; `nexus-billing` dostarcza klienta `@nexus/billing-client`; ekran pod `<adres Home>/billing`, adresy powrotu ze Stripe `<DANACO_NEXUS_2_BILLING_HOME_URL>/billing…` ustala serwer, `DANACO_NEXUS_2_BILLING_HOME_URL` = adres Nexus Home etapu z `urls.<etap>.json` | tak |
| Decyzja 15 | Migracja przez trasy `/api/billing/v1/internal/import/*`, księga z bilansem otwarcia i `credit_ledger_history`; klucz Stripe nie trafia do skryptów migracji | tak |
| Decyzja 16 | Kwoty w API, zdarzeniach i bazie jako `*_minor` + `currency`; błędy z katalogu `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)” (`brak-kredytow`, `zbyt-wiele-zadan`, `klucz-idempotencji-uzyty`) | tak |
| Decyzja 17 | Usunięcie konta: `identity.account.deleted` (żądanie) — odmowa rezerwacji i anulowanie subskrypcji, potem anonimizacja i usunięcie migawek, liczników i rezerwacji; potwierdzenie wyłącznie `receipts/billing` (rozstrzygnięcie 4) | tak |
| Decyzja 18 | Panel operatora woła `nexus-billing` klientem `nexus-platform-service` z zakresem `nexus.billing.internal` (lista `x-nexus-clients` tras operatora) | tak |
| Decyzja 19 | Kolejność kroków części „Płatności, kredyty i rozliczenia” według rozdz. 7.5; nakład 62 osobodni (53 + przyrosty `docs/adr/0003-billing-and-payments.md` rozdz. 18) | tak |
| Decyzja 20 | Środowiska według `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora” rozdz. 5.1: `produkcja`, `test` (przedsionek ekosystemu: `-test`, `nexus_billing_test`), `przedsionek` (przedsionek repozytorium: `-przedsionek`, `nexus_billing_przedsionek`); sekrety pod `<katalog sekretów>/` | tak (przed założeniem kont) |
| Decyzja 21 | Lista zależności zakazanych w Free tylko w `nexus-platform/contracts/free-bez-ai.json`; `nexus-billing` objęty profilem `free` kontroli jakości (bez `anthropic`, `openai` i podobnych) | tak |
| Decyzja 22 | Kody planów według `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”: `free`, `standard`, `premium`, `professional`, `business`, `ultra`, poza sprzedażą `internal_unlimited`; bez aliasów praw nabytych (brak płacących klientów) | tak |
| Decyzja 23 | Bez okresu próbnego w żadnym planie (decyzja właściciela 04.10.2026); tabela `trial_usages` i przełącznik `DANACO_NEXUS_2_BILLING_TRIAL_PER_CARD` nie powstają | tak |
| Decyzja 24 | Noty korygujące i zwroty w `credit_notes`, zdarzenie `billing.credit_note.issued`; trzy tryby VAT (`DANACO_NEXUS_2_BILLING_TAX_MODE`: `exempt`, `inclusive_fixed`, `stripe_tax`) | tak |
| Decyzja 25 | `Stripe-Version` przypięty (`DANACO_NEXUS_2_BILLING_STRIPE_API_VERSION`); uzupełnianie luk co 15 min z `GET /v1/events` (okno 72 h) i dobowe uzgadnianie subskrypcji ze Stripe | tak |
| Decyzja 26 | Koszt pracy liczony z pól `usage` wywołań modelu (rozdz. 4.7) oraz z jednostek mediów `units` (`audio_s`, `chars`, `machine_s`) i programów serwera (stawki do decyzji „Ceny pozycji niebędących kosztem Anthropic”) | tak |
| Decyzja 27 | Most przejściowy: od okna przełączenia „tożsamość, płatności, profil Home” do okna przełączenia „chmura, AI, strony, witryna” monolit Nexus AI rozlicza pracę agenta i modułów przez `nexus-billing` (`nexus-billing-client`, przełącznik `DANACO_NEXUS_2_REMOTE_CREDITS`), krok „Most przejściowy monolitu Nexus AI” | tak |
| Decyzja 28 | Przydziału startowego (`start`) nie ma; konto z planem z AI dostaje przydział `plan` na okres | tak |
| Decyzja 29 | Jedno konto i jeden klucz API Anthropic dla wszystkich użytkowników; każde wywołanie (także wewnętrzne i podagentów) przypisane przez token przebiegu do użytkownika, który uruchomił czynność (decyzja właściciela 06.10.2026) | tak |
| Decyzja 30 | Koszt = pola `usage` × cennik modelu wywołania × mnożnik marży z konfiguracji (`DANACO_NEXUS_2_BILLING_MARGIN`, bez wartości domyślnej); płatne także wywołania przerwane, z błędem i odrzucone | tak |
| Decyzja 31 | Przed każdym wywołaniem: `count_tokens`, pokrycie wejścia i minimalnej odpowiedzi albo odmowa bez wysyłania, `max_tokens` ograniczone saldem (rozdz. 4.7) | tak |

### 8.2 Do decyzji właściciela

| Nr | Sprawa | Warianty | Rekomendacja |
|---|---|---|---|
| Sprawa 1 | Konto Stripe | (a) osobne konto Stripe dla Nexusa; (b) wspólne z danaco-lex.pl i e-kancelaria.app jak dziś | (a): klucz ograniczony nie widzi cudzych klientów, brak obcych zdarzeń; dziś 0 klientów Stripe Nexusa, więc zmiana przed pierwszą sprzedażą nie wymaga przenoszenia danych kart |
| Sprawa 2 | Status VAT spółki i VAT OSS | (a) ceny brutto, sprzedaż jak dziś; (b) Stripe Tax (`automatic_tax`) z rejestracją OSS; (c) sprzedaż tylko w Polsce | **rozstrzygnięte 04.10.2026:** ceny netto + 23% VAT doliczany w Stripe (`tax_behavior=exclusive`); witryna pokazuje netto z dopiskiem „+ 23% VAT”, kwota z VAT na ekranie zakupu i w kasie; VAT OSS dla konsumentów z innych krajów UE — do ustalenia z księgowością przed sprzedażą poza Polską |
| S3 | KSeF | (a) faktury B2B przez KSeF (moduł `invoices/ksef.py` z programem serwera z dziedziny `danaco`); (b) bez KSeF, jeśli spółka nie jest czynnym podatnikiem VAT | zależne od sprawy „Status VAT spółki i VAT OSS” |
| S4 | Tryb live przed przełączeniem | **rozstrzygnięte 04.10.2026 (właściciel):** live od razu na środowisku testerów `test` (od kroku „Wydanie” planu płatności); przedsionek składnika zawsze testowy | (b) |
| Sprawa 5 | Rozliczenia w sklepach | **rozstrzygnięte 04.10.2026 (właściciel):** Google Play Billing i App Store (StoreKit 2) — sprzedaż komercyjna rusza w sklepach; zakup w przeglądarce (Stripe) zostaje dla witryny i testerów | (b) |
| Sprawa 6 | Cena Wycinania (`run_program` z SAM3) | dziś 1 kredyt (minimum) | wpis w `KOSZT_NARZEDZI` według właściciela (dotyczy tylko programów serwera; zależne od sprawy „Ceny pozycji niebędących kosztem Anthropic”) |
| Sprawa 7 | Okres przechowywania faktur i księgi po usunięciu konta | według przepisów rachunkowych i temat „Bezpieczeństwo i RODO ekosystemu Nexus” | NIEZNANE — do decyzji |
| Sprawa 8 | Konto właściciela instalacji (`ADMIN_OWNER`, plan `bez_limitu`) w Nexus Home | (a) zwykłe konto Nexus Home z subskrypcją `source='operator'`; (b) bez rozliczeń | (a) |
| Sprawa 9 | Kody planów (decyzja „Kody planów”, rozdz. 8.1) | (a) nowe kody; (b) dotychczasowe `osobisty`, `pro`, `zespol`, `bez_limitu` | **rozstrzygnięte 04.10.2026:** kody z załącznika „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”; bez mapowania (brak płacących klientów) |
| Sprawa 11 | Kumulacja kredytów z planu | (a) bez granicy (dziś); (b) saldo z przydziałów planu najwyżej 2 × `credits_per_period` | (b), granica konfigurowalna (S-r03-3) |
| Sprawa 12 | Stawki mediów `units.audio_s`, `units.chars`, `units.machine_s` | wartości z `docs/adr/0003-billing-and-payments.md` rozdz. 8.3 albo inne | wartości z rozdz. 8.3, korekta po 30 dniach raportu marży (S-r03-4); zależne od sprawy „Ceny pozycji niebędących kosztem Anthropic” |
| Sprawa 14 | Jednostka i kurs salda | (a) kredyt = stała wartość w USD (`DANACO_NEXUS_2_BILLING_CREDITS_PER_USD`); (b) saldo w groszach (`amount_minor`, PLN) z kursem USD/PLN w konfiguracji | (a) z przeliczeniem przydziałów planów (`credits_per_period`) i doładowań na wartość pieniężną; wartość mnożnika marży i kursu ustala właściciel przed krokiem „Rezerwacje i obciążenia kredytów” |
| Sprawa 15 | Pokazywanie użytkownikowi kosztu pozycji | dziś liczby kredytów nie trafiają do klienta (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); wymaganie „płaci za te same pozycje” sugeruje pokazanie kosztu wywołań | pokazać koszt pracy w historii (bez rozbicia na pozycje) albo rozbicie na pozycje; decyzja tematu „Cennik i lejek” |
| Sprawa 16 | Uzgodnienie wywołań ze stanem niepewnym (połączenie zerwane bez `usage`) | (a) dobowe uzgodnienie z raportem zużycia i kosztów Anthropic (API administracyjne, osobny klucz administracyjny, sekret poza `nexus-billing`); (b) obciążenie z danych znanych proxy modelu | (a); trasy i pola raportu potwierdzić w dokumentacji Anthropic przed wdrożeniem |
| Sprawa 17 | Ceny pozycji niebędących kosztem Anthropic (programy serwera `KOSZT_NARZEDZI`, jednostki mediów) | (a) zostają stawki stałe; (b) koszt zasobów Danaco × ta sama marża | (a) do czasu decyzji; wymaganie właściciela dotyczy pozycji naliczanych przez Anthropic |
| Sprawa 13 | Ustawienia odzyskiwania płatności w panelu Stripe | Smart Retries 4 próby w 14 dni + anulowanie / inne | jak w `docs/adr/0003-billing-and-payments.md` rozdz. 7.4 (S-r03-5) |

---

## 9. Styki z innymi składnikami

| Z kim | `nexus-billing` oddaje | `nexus-billing` oczekuje |
|---|---|---|
| `home` (`docs/architecture/home.md`) | trasy klienta 2.4.1, `@nexus/billing-client`, adresy powrotu `<DANACO_NEXUS_2_BILLING_HOME_URL>/billing…` z parametrem `action`, komponenty i testy z `frontend/src/platnosci` do przeniesienia | ekran `features/plan` pod `<adres Home>/billing` (krok „Plan i płatności w `features/plan`” planu Nexus Home), adres Home etapu w `urls.<etap>.json`, BFF `home_api.plan` z tokenem `aud=nexus-billing`, świeże logowanie przed zapisem, wybór okresu (miesiąc albo rok), kwota z VAT przed zakupem, banery propozycji wyższego planu, potwierdzenie usunięcia `receipts/home` |
| `tozsamosc` (`docs/architecture/identity.md`) | `GET /api/billing/v1/entitlements/{sub}`, `POST /api/billing/v1/internal/entitlements/lookups` (`plan`, `active`, `tier`, `org_id`, `version`), `billing.entitlements.changed` z pełnym stanem, rezerwacje i pomiar `home.devices`, potwierdzenie usunięcia `receipts/billing`, część eksportu `parts/billing` | weryfikacja tokenów, klient `nexus-billing-service`, zdarzenia `identity.account.*` i `identity.organization.membership_changed`, publikacja `identity.account.deleted` z ponawianiem, organizacje (`organizations.id`), `sub` konta właściciela instalacji |
| część „Model uprawnień Free/Premium” (moduł `entitlements`) | dane subskrypcji, księga, rezerwacje kredytów | silnik migawek, katalog cech, liczniki, rezerwacje limitów, katalog zakresów |
| `design` (`docs/architecture/design.md`) | — | komponenty i tokeny używane przez `features/plan` w Nexus Home |
| `witryna` (`docs/architecture/website.md`) | `dist/catalog/cennik.json` w artefakcie `nexus-billing` | kopiowanie pliku z artefaktu przy budowie (`wejscia/cennik.json`), kontrola budowy głównej `website-cennik-zgodny` |
| `platforma`, część „Usługi serwera, środowiska, izolacja, panel operatora” (`docs/architecture/platform.md`) | jednostki systemd (`danaco-nexus-billing`, `-webhooks`, timer raportu marży, `-migracje`; warianty `-test`, `-przedsionek`), manifest `deploy/sekrety.json`, `/health/*`, kontrakt kolejek (`stripe-webhooks`, `outbox`), `GET /api/billing/v1/internal/accounts/{sub}`, `POST /api/billing/v1/internal/credit-grants` | wpis w rejestrze (porty 9230–9232), konto usługi, `serwer/sekrety.py`, `LoadCredential`, Caddy (`billing.danaco-nexus.pl`: `/api/billing/v1/*`, `/api/billing/v1/webhooks/stripe`; 404 dla `/health/*` i tras `internal`), Valkey `nexus_billing`, panel operatora |
| `platforma`, część „Potok repozytoriów i wydań, budowa główna” (potok) | artefakt, test dymny, `openapi/openapi.json`, schematy zdarzeń | szablon kontroli jakości (Python 3.12.14), rejestr artefaktów i pakietów, `components.lock.json` |
| `docs/architecture/overview.md` (kontrakty wspólne) | trasy, zdarzenia `billing.*` (15 typów) i odbiorcy w brzmieniu tego pliku | konwencje załącznika „Kontrakty wspólne — treść pełna” bez zmian w trakcie wykonania |
| `wallet` (`docs/architecture/wallet.md`, temat „Cennik i lejek”) | trasy odczytu rozdz. 5; `catalog` | treść `cennik.json`, mapowanie planów na Free/Premium, decyzja o pokazywaniu liczby kredytów, taksonomia lejka; Wallet bez tras zapisu |
| temat „Wspólne dane i synchronizacja” (`docs/adr/0004-shared-data-and-sync.md`) | zdarzenia w `event_outbox` | transport szyny, definicja licznika `storage.bytes` |
| temat „Powiadomienia w ekosystemie Nexus” (`docs/adr/0007-notifications.md`) | zdarzenia `billing.*` z danymi do wiadomości (szablony z `powiadomienia.py`: `okres-probny-konczy-sie`, `platnosc-wymaga-potwierdzenia`, `odnowienie-wkrotce`, `dostep-konczy-sie`, `dostep-wyczerpany` i inne) | wysyłka wiadomości |
| aplikacje Free `cloud`, `mail`, `photos`, `chat`, `search`, `one` | `billing.entitlements.changed`, limity (`storage.bytes`, `mail.mailboxes`, `mail.send_per_day`, `search.web_per_day`), `PUT …/usage/{metric}`, `POST …/increments`, `POST …/reservations` | egzekwowanie limitów po swojej stronie, pomiary zajętości (`cloud`, `mail`) |
| usługi Premium `agent-nexus`, `agents`, `ai`, `studio`, `video`, `audio` | kontrakt rozdz. 4, atrapa `nexus-billing-contract`, klient `nexus-billing-client`, stawki `units` | rezerwacje przed pracą, obciążenia z kluczem idempotencji, zadania modułów jako `kind=tool`, szybka akcja jako `kind=quick_action`; bez limitu liczby prac w trakcie |
| `workspace` (`docs/architecture/workspace.md`) | `billing.entitlements.changed` (`tier=business` warunkiem przestrzeni `team`) | zarządzanie członkami i zaproszeniami organizacji Business |
| `builder` (`docs/architecture/builder.md`) | limit `builder.published_sites`, `POST …/reservations`, `POST …/usage/{metric}/increments`, rezerwacje kredytów | raporty zużycia; przeniesienie `publikacja.py` |

# Część „Model uprawnień Free/Premium” (temat „Model uprawnień Free/Premium”)

## 1. Stan wyjściowy: gdzie dziś sprawdza się plan

### 1.1 Źródło planu i oświadczenia

| Fakt | Źródło |
|---|---|
| `nexus_plan` = kod planu (`osobisty`, `pro`, `zespol`, `bez_limitu`) albo `null`; `nexus_active` = bool; oba zawsze w `id_token` i `userinfo` niezależnie od zakresów | `backend/nexus/oidc/roszczenia.py` w. 62–65 |
| Plany uprawniające: `PLANY_UPRAWNIAJACE = {osobisty, pro, zespol, bez_limitu}`; statusy opłacone: `aktywna`, `zalegla` (zaległość = okres łaski Stripe) | `oidc/roszczenia.py` w. 21–23 |
| Okres próbny planu (`probna`) i konto próbne (gość, `PortalUser.plan == "probny"`) mają `nexus_active=false` (decyzja właściciela 30.09: Nexus One tylko dla opłaconych) | `oidc/roszczenia.py` w. 1–6, 50–53; `nexus-one-1/docs/architecture/integracja-nexus.md` w. 134–137 |
| Kolejność rozstrzygania: subskrypcja grupy (członek) przed własną | `oidc/roszczenia.py` w. 47–59; `platnosci/grupy.py` `subskrypcja_grupy` w. 169–180 |
| Statusy subskrypcji: `brak`, `probna`, `aktywna`, `zalegla`, `anulowana`, `niepelna`; uprawniające do limitów: `probna`, `aktywna`, `zalegla` | `platnosci/model.py` w. 21–27 |
| Czas życia: token dostępu 15 min, `id_token` 15 min, token odświeżania 30 dni | `oidc/tokeny.py` w. 27–28; `oidc/serwis.py` w. 26 |
| Zakresy: `openid`, `email`, `profile`, `offline_access`, `nexus.sync`, `nexus.assistant`, `nexus.cloud`, `nexus.browser_policy`, `nexus.calendar`; odbiorcy `nexus-api` i `nexus-one-sync` | `oidc/klienci.py` w. 11–30 |
| Odkrywanie publikuje `nexus_plan`, `nexus_active` w `claims_supported` | `api/oidc.py` w. 115–130 |
| `PortalUser.plan` ma wartość domyślną `start` (pole prezentacyjne, nie źródło uprawnień) | `models/portal.py` w. 76–77 |

### 1.2 Egzekwowanie

| Co | Gdzie | Odpowiedź dziś |
|---|---|---|
| Aktywny plan płatny dla tokenu OIDC (asystent, przebiegi, chmura) | `oidc/usluga.py` `wymagaj_uslugi` w. 44–50; wpięcie: `api/conversations.py` w. 31, `api/runs.py` w. 24, `api/modules/cloud.py` w. 62, `api/modules/nexus_one.py` w. 82, 157 | 402 `{"kod":"wymagana_usluga_nexus","zakup_url","komunikat"}` — format własny, nie RFC 9457 (`oidc/usluga.py` w. 27–32) |
| Stan usługi dla przeglądarki | `GET /api/nexus-one/uprawnienia` (`api/modules/nexus_one.py` w. 46–67): `plan`, `aktywny`, `asystent`, `chmura`, `kredyty`, `zakup_url` | 200 / 403 brak zakresu |
| Limity planu (źródło: subskrypcja, nigdy klient) | `platnosci/uprawnienia.py` `limity_planu` w. 159–191, `limity_uzytkownika` w. 201–219 | — |
| Zadania równoległe (w grupie liczone łącznie) | `api/conversations.py` w. 560–585; `platnosci/grupy.py` `konta_wspolnego_limitu_zadan` w. 211–228 | 409 |
| Przestrzeń konta (jeden licznik: pliki + skrzynki) | `api/files.py` `zajete_miejsce` w. 81–96, wysyłka w. 127–151, nadpisanie w. 426–440; import z chmury `api/modules/cloud.py` w. 695 | 413 z `komunikat_braku_miejsca` |
| Rozmiar jednego pliku — ustawienie serwera, nie plan (`DANACO_NEXUS_2_UPLOAD_LIMIT_MB`, domyślnie 2048) | `platnosci/plany.py` `limity_pozycji` w. 199–208; `config.py` w. 111 | 413 |
| Liczba skrzynek `@nexus.mail.pl` | `skrzynki/uslugi.py` `powod_odmowy` w. 90–102, wpięcie w. 441–444 | 402 |
| Limit miejsca skrzynki = cała przestrzeń planu (twarda jest tylko wysyłka plików) | `skrzynki/uslugi.py` `limit_planu` w. 261–268 | — |
| Konto Nextcloud tylko przy `synchronizacja`; limit Nextcloud = przestrzeń planu | `chmura_konta.py` w. 375–400 | — |
| Publikacja stron (kontrola planu `DANACO_NEXUS_2_SITES_LIMITS`) | `platnosci/uprawnienia.py` `limit_stron` w. 145–156; `api/modules/strony.py` w. 376–388 | 402 |
| Kredyty przed zleceniem (także szybka akcja rozszerzenia) | `api/modules/rozszerzenie.py` w. 97–101; `docs/platnosci/README.md` rozdz. 9 | 402 |
| Pułap kredytów na przebieg według klucza `gosc` / `probny` / kod planu | `platnosci/pulapy.py` w. 70–88 | — |
| `automatyzacje`, `konta`, `wersjonowanie` — nigdzie nie sprawdzane | `docs/platnosci/README.md` rozdz. 9; `platnosci/plany.py` w. 9–17 | — |
| Konto próbne bez rejestracji: plan `probny`, domena `goscie.danaco-nexus.local`, 2 dni | `api/auth.py` w. 497–500, `POST /api/auth/gosc` w. 522; sprzątanie `usuwanie_konta.py` `_wygasle_konta_probne` w. 317–332 (konta z płatnością pomijane, `z_platnoscia`) | — |
| Liczba urządzeń — brak limitu; urządzenia w `oidc_urzadzenia` (`cofniete_at`) | `models/oidc.py` w. 41–54 | — |
| Nexus One czyta `nexus_plan` (tylko zapis do `account.plan`, bez rozgałęzień) i `nexus_active` (decyduje o asystencie i banerze) | `nexus-one-browser/nexus/browser/signin/oidc_tokens.cc` w. 137–138; brak innych użyć `plan` w `nexus-one-browser/nexus` | — |
| Serwer Sync Nexus One sprawdza tylko zakres `nexus.sync` i odbiorcę, nie plan | `nexus-account/service/src/nexus-sync/nexus-token.guard.ts` w. 17, 39 | — |
| Nexus Mail nie zna planów: limit skrzynek samoobsługowych 3 (konto młodsze niż 7 dni — 1), domyślna kwota 15 GB | `nexus-mail-server/apps/control-plane/src/config.ts` w. 74–78, 93–96; `mailboxes.service.ts` w. 235–245 (409 `mailbox-limit`) | 409 |

### 1.3 Sprzeczności stanu obecnego, które model rozwiązuje

| Sprzeczność | Źródło | Rozstrzygnięcie w modelu |
|---|---|---|
| Cennik obiecuje „poczta nie zajmuje miejsca”, a `zajete_miejsce` dolicza skrzynki do przestrzeni | `platnosci/plany.py` w. 108, 138 vs `api/files.py` w. 81–96 | jeden licznik ze składowymi; w Free poczta ma osobny limit `mail.bytes` 50 MB, w planach płatnych poczta jest w miejscu planu (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”, rozstrzygnięte 04.10.2026) |
| Okres próbny i brak planu wyłączają skrzynkę (ochrona przed spamem), a zlecenie daje każdemu Free 1 skrzynkę | `platnosci/uprawnienia.py` w. 162–186; `docs/architecture/product-vision.md` w. 21 | skrzynka Free z ograniczeniami konta młodego (wzorzec Nexus Mail `NEW_ACCOUNT_*`, `PROBATION_DAYS`), decyzja „Skrzynka Free dostępna przy `nexus_active=true`” |
| Konto próbne (gość) uruchamia agenta bez rejestracji i bez planu | `api/auth.py` w. 522–531 („Gość dostaje to samo okno co klient płacący”) | w Nexus 2.0 konto próbne nie ma AI; decyzja „Konto próbne bez AI, bez skrzynki i bez Nexus One” |
| Chmura w Nexus One wymaga planu płatnego, a w Nexus 2.0 Cloud jest aplikacją Free | `api/modules/cloud.py` w. 62; `api/modules/nexus_one.py` w. 35–39 | `nexus.cloud` w Free bez miejsca na pliki: wejście pokazuje baner z propozycją planu (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) |
| Nexus One dostępny tylko przy `nexus_active=true` (= opłacony plan), a zlecenie stawia Nexus One w Free | `oidc/roszczenia.py` w. 1–6; `docs/architecture/product-vision.md` w. 22 | `nexus_active` zmienia znaczenie na „konto potwierdzone, plan obowiązuje” (decyzja „`nexus_active` = konto potwierdzone, nie próbne, plan obowiązuje”, zgodnie z `docs/architecture/overview.md` i decyzja 2); asystent w Nexus One warunkowany `nexus_plan=premium` (2.8.5) |
| 402 w trzech kształtach (`{"kod"}`, `HTTPException.detail`, `BladSkrzynki`) i 409/413 dla limitów planu | rozdz. 1.2 | jeden format RFC 9457 z typami z rozstrzygnięć wiążących 8 i katalogu `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)” (rozdz. 2.8.2) |

---

## 2. Architektura

### 2.1 Cel i miejsce w ekosystemie

Jeden model uprawnień dla 26 składników: kto (konto, organizacja) ma dostęp do której aplikacji i usługi oraz w jakich ilościach. Dwa poziomy planu: **Free** (Nexus Home + 10 aplikacji, bez AI) i **Premium** (Free + 9 usług Premium z Agentem Nexus). Plan handlowy (`nexus_tier`, temat „Cennik i lejek”) zmienia wyłącznie wartości limitów wewnątrz poziomu Premium, nigdy listę dostępnych usług w poprzek poziomów.

Trzy warstwy egzekwowania, każda wystarczająca sama w sobie dla dostępu do usług Premium:

| Warstwa | Co rozstrzyga | Gdzie |
|---|---|---|
| Token (oświadczenia i zakresy) | czy aplikacja w ogóle rozmawia z usługą (`nexus.<id>`), szybka decyzja bez sieci | `nexus-identity` wydaje, każda aplikacja sprawdza |
| API uprawnień | stan bieżący (po zmianie planu w ciągu sekund), limity, zużycie, rezerwacje limitów | `nexus-billing`, moduł `entitlements` |
| Usługa docelowa | usługi Premium same odrzucają żądania kont bez uprawnienia (402 `wymagany-premium`), niezależnie od interfejsu | `nexus-agent`, `nexus-ai`, `nexus-memory`, … |

### 2.2 Repozytorium i moduły

**Rozstrzygnięcie: usługa uprawnień należy do `nexus-billing`** (moduł `apps/api/src/nexus_billing/entitlements/` z drzewa części „Płatności, kredyty i rozliczenia” rozdz. 2.3), a `nexus-identity` jest jej klientem przy wydawaniu tokenów — zgodnie z rozstrzygnięciem wiążącym 7 („jeden moduł uprawnień w `nexus-billing`, nakład liczony raz, w `platnosci`”).

| Kryterium | `nexus-billing` | `nexus-identity` |
|---|---|---|
| Źródło prawdy o planie | subskrypcja, status, kredyty — wszystko w `nexus-billing` (dziś `platnosci/model.py`, `grupy.py`) | musiałby kopiować stan subskrypcji |
| Kod do przeniesienia | `platnosci/uprawnienia.py`, `plany.py`, `pulapy.py`, `grupy.py` przechodzą razem jako jeden pakiet | `oidc/roszczenia.py` (60 wierszy) importuje dziś z `platnosci` — zależność już biegnie w tę stronę |
| Zdarzenie zmiany | `billing.entitlements.changed` według `docs/architecture/overview.md` rozdz. 0.4 jest zdarzeniem `billing` | identity musiałby publikować zdarzenie cudzej dziedziny |
| Obciążenie | rezerwacje i liczniki zużycia to zapisy o dużej częstotliwości; nie mogą dzielić awarii z logowaniem | dostawca OIDC powinien być mały i odporny |
| Rezerwacje kredytów (część „Płatności, kredyty i rozliczenia”) i limitów (część „Model uprawnień Free/Premium”) | jedna baza `nexus_billing`, jedna tabela zdarzeń wychodzących `event_outbox` | dwie bazy |

Konsekwencja: `nexus-identity` przy wydaniu i odświeżeniu tokenu pobiera migawkę uprawnień z `nexus-billing` (`GET /api/billing/v1/entitlements/{sub}`, rozdz. 2.6.2) i trzyma ją w pamięci podręcznej unieważnianej zdarzeniem (`docs/architecture/identity.md`, rozdział „Skąd identity bierze plan i preferencje oraz jak je odświeża”).

Moduły w `nexus-billing` (układ katalogów rozdz. 2.3; poniżej tylko części należące do uprawnień):

| Ścieżka | Zawartość |
|---|---|
| `apps/api/src/nexus_billing/entitlements/catalog/features.yaml` | katalog cech (klucz, usługa, rodzaj `access`/`quota`/`rate`/`metered`, jednostka, `premium_only`), schemat JSON, walidacja przy starcie |
| `apps/api/src/nexus_billing/entitlements/catalog/tiers.yaml` | **jedyne miejsce liczb limitów**: dla każdego kodu planu (`free`, kody Premium z tematu „Cennik i lejek”) — `level` (`free` \| `premium`), `sort_order`, `limits` (klucz cechy — wartość, `-1` = bez limitu); przy starcie wartości trafiają do `plans.level`, `plans.sort_order`, `plans.limits`; `catalog/cennik.json` (część „Płatności, kredyty i rozliczenia”) nie zawiera liczb limitów, a plik dla witryny `dist/catalog/cennik.json` dostaje je z `tiers.yaml` przy budowie |
| `apps/api/src/nexus_billing/entitlements/engine.py` | obliczenie migawki konta: stan konta — poziom — organizacja — nadpisania operatora (port `roszczenia.py` `plan_i_aktywnosc`, `uprawnienia.py` `limity_planu`, `grupy.py` `subskrypcja_grupy`) |
| `apps/api/src/nexus_billing/entitlements/api.py` | trasy `/api/billing/v1/entitlements/...` i `/api/billing/v1/internal/entitlements/...` (rozdz. 2.6) |
| `apps/api/src/nexus_billing/entitlements/callers.py` | lista klientów usług dopuszczonych do każdej grupy tras wewnętrznych (2.6.4) |
| `apps/api/src/nexus_billing/entitlements/reservations.py` | rezerwacje limitów ilościowych (odrębne od rezerwacji kredytów `credits/reservations.py` z `platnosci`) |
| `apps/api/src/nexus_billing/entitlements/usage.py` | liczniki zużycia i progi |
| `apps/api/src/nexus_billing/entitlements/events.py` | treść `billing.entitlements.changed` i `billing.usage.threshold_reached`; zapis przez wspólny `events/outbox.py` (`platnosci`) do `event_outbox` |
| `apps/api/src/nexus_billing/entitlements/problems.py` | budowa problemów `wymagany-premium`, `limit-planu` |
| `clients/python/` | pakiet `nexus-entitlements` (obok `nexus-billing-client`) |
| `clients/typescript/` | pakiet `@nexus/entitlements` (obok `@nexus/billing-client`) |
| `openapi/openapi.json` | jeden plik OpenAPI `nexus-billing` (trasy części „Płatności, kredyty i rozliczenia” i trasy `entitlements`), generowany z kodu |
| `contracts/entitlements/cases/*.json` | przypadki testów kontraktowych uprawnień dla wszystkich aplikacji (wspólne dla Pythona i TypeScriptu) |

Schemat zdarzenia leży w `nexus-platform/contracts/zdarzenia/billing.entitlements.changed.v1.json` (`docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”); `contracts/events/` w `nexus-billing` zawiera kopię generowaną do testów.

### 2.3 Katalog uprawnień

Klucz cechy: `<id aplikacji>.<cecha>`; dla limitów ilościowych klucz cechy jest zarazem nazwą metryki zużycia, kluczem w `tiers.yaml` i wartością pola `limit_name` w problemie `limit-planu` (rozdz. 2.8.2). Zakres OIDC: `nexus.<id aplikacji>`. Kolumny „Free” i „Premium” podają wartość domyślną poziomu; wartości liczbowe Premium zależne od planu handlowego oznaczono „wg `nexus_tier` (temat „Cennik i lejek”)”. `—` = niedostępne. Każda usługa Premium wymaga `nexus_plan=premium`; w Free jej zakres nie jest przyznawany, a usługa zwraca 402 `wymagany-premium`.

#### 2.3.1 Nexus Home i aplikacje Free (10)

| Aplikacja | Repozytorium | Zakres OIDC | Free | Premium | Limity Free | Uzasadnienie / status wartości |
|---|---|---|---|---|---|---|
| Nexus Home | `nexus-home` | `openid`, `profile`, `email`, `offline_access`, `nexus.home` | tak | tak | `home.devices` = 5 aktywnych urządzeń | konto jest fundamentem (`docs/architecture/product-vision.md` w. 14); limit urządzeń: dziś brak (`models/oidc.py` w. 41–54); 5 pokrywa telefon, komputer, tablet, przeglądarkę i zapas, a ogranicza współdzielenie konta Free — **wartość do decyzji właściciela („Liczba urządzeń Free / Premium”)**; Premium: 10, do decyzji („Liczba urządzeń Free / Premium”) |
| Nexus Mail | `nexus-mail` | `nexus.mail` (wąskie: `nexus.mail.read` — tylko w wymianie tokenu, `docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”) | tak | tak | `mail.mailboxes` = 1 skrzynka `@nexus.mail.pl` (1 na użytkownika we wszystkich planach); `mail.bytes` = 52 428 800 (50 MB z załącznikami, osobny limit Free); `mail.aliases` = 0; `mail.custom_domain` = nie (tylko Business); `mail.send_per_day` = 100 (konto młodsze niż 14 dni: 20) | 1 skrzynka na użytkownika i limit poczty Free — decyzja właściciela 04.10.2026 (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); limit wysyłki chroni domenę przed kontami masowymi (`platnosci/uprawnienia.py` w. 162–166, Nexus Mail `config.ts` w. 72, 93–96); w planach płatnych poczta liczy się do `storage.bytes`; własna domena firmy tylko w planie Business |
| Nexus One | `nexus-one` | `nexus.one`; wąskie `nexus.one.sync`, `nexus.one.policy`; w okresie przejściowym (min. 180 dni) przyjmowane aliasy `nexus.sync` ≡ `nexus.one.sync`, `nexus.browser_policy` ≡ `nexus.one.policy` (`docs/architecture/overview.md`, załącznik „Tokeny użytkownika i oświadczenia planu”, decyzja 3) | tak | tak | `one.sync` = tak; urządzenia liczone w `home.devices` | przeglądarka i Sync są w Free (`docs/architecture/product-vision.md` w. 22); dziś Sync nie sprawdza planu (`nexus-token.guard.ts`), więc Free nic nie traci; dostęp do Nexus One wymaga `nexus_active=true`, które ma każde potwierdzone konto Free (2.4); karta „Zapytaj Nexus” i panel agenta — punkt rozszerzenia Premium (2.8.4, 2.8.5) |
| Nexus Cloud | `nexus-cloud` | `nexus.cloud` | tak | tak | `storage.bytes` = 0 (bez plików; wejście do aplikacji pokazuje baner z propozycją planu Personal Standard); odczyt plików udostępnionych przez inne konta — tak | decyzja właściciela 04.10.2026 (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”): pliki i zdjęcia od planu Personal Standard (100 MB); w planach płatnych `cloud.file_max_bytes`, `cloud.versions` = tak, `cloud.desktop_sync` = tak, `cloud.share_links` = tak |
| Nexus Photos | `nexus-photos` | `nexus.photos` | tak | tak | `storage.bytes` = 0 (wejście pokazuje baner z propozycją planu); `photos.face_grouping` = nie | magazyn w Nexus Cloud (`docs/architecture/overview.md` rozdz. 2), więc wspólny licznik; rozpoznawanie twarzy i opisy obrazów to modele — wyłącznie przez Agenta Nexus w Premium (punkt rozszerzenia `photos.photo.actions`) |
| Nexus Calendar (z Notes) | `nexus-calendar` | `nexus.calendar` | tak | tak | `calendar.calendars` = 10; `calendar.shared_calendars` = tak; notatki w przestrzeni pocztowej Stalwarta | zakres `nexus.calendar` istnieje (`oidc/klienci.py` w. 20); Notes w Calendar według `docs/architecture/overview.md` ADR 6; liczba kalendarzy chroni przed nadużyciem subskrypcji ICS — **wartość do decyzji właściciela („Limity Calendar, Contacts, Password (współdzielenie), Chat, Search”)** |
| Nexus Contacts | `nexus-contacts` | `nexus.contacts` | tak | tak | `contacts.entries` = 5 000 | dane JMAP/CardDAV na Stalwarcie (`docs/architecture/overview.md` rozdz. 2); limit chroni import masowy — **do decyzji właściciela („Limity Calendar, Contacts, Password (współdzielenie), Chat, Search”)** |
| Nexus Password | `nexus-password` | `nexus.password` | tak | tak | `password.entries` = bez limitu (`-1`); `password.sharing` = nie | menedżer haseł bez limitu, bo ograniczanie bezpieczeństwa w Free szkodzi użytkownikowi i marce; współdzielenie haseł z innymi kontami — **do decyzji właściciela („Limity Calendar, Contacts, Password (współdzielenie), Chat, Search”)** |
| Nexus Wallet | `nexus-wallet` | `nexus.wallet` (+ `nexus.billing` tylko do tras `GET`, rozdz. 2.4.1) | tak | tak | `wallet.files_bytes` = 10 485 760 (bilety i karty PDF, osobny limit Free); `wallet.passes` = 100; widok metod płatności i faktur; bez liczb kredytów | styk z `nexus-billing` (rozdz. 5 części „Płatności, kredyty i rozliczenia”); brak limitów ilościowych |
| Nexus Chat | `nexus-chat` | `nexus.chat` | tak | tak | `chat.group_members` = 50; `chat.attachment_max_bytes` = 10 485 760 (pojedynczy plik; przekaz z urządzenia na urządzenie, bez zapisu w chmurze nadawcy) | rozmowy między ludźmi, bez AI; limit grupy — **do decyzji właściciela („Limity Calendar, Contacts, Password (współdzielenie), Chat, Search”)** |
| Nexus Search | `nexus-search` | `nexus.search` | tak | tak | `search.web_per_day` = 200; indeks własnych danych bez limitu | wyszukiwanie w sieci kosztuje zapytania do dostawcy (`tools/research.py`, `research/web.py`); bez AI; wyszukiwanie semantyczne — tylko Premium (Memory, temat „Wyszukiwanie przekrojowe (Nexus Search)”) — **dzienny limit do decyzji właściciela („Limity Calendar, Contacts, Password (współdzielenie), Chat, Search”)** |

#### 2.3.2 Usługi Premium (9)

| Usługa | Repozytorium | Zakres OIDC | Free | Premium | Limity Premium | Uzasadnienie / status wartości |
|---|---|---|---|---|---|---|
| Agent Nexus | `nexus-agent` | `nexus.agent` (alias `nexus.assistant` przez min. 180 dni) | — | tak | kredyty według `nexus_tier` (księga i rezerwacje kredytów — rozdz. 4); liczba przebiegów w trakcie bez limitu planu (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) | warstwa Premium nad wszystkimi aplikacjami (`docs/architecture/product-vision.md` w. 16); egzekwowanie dziś w `api/conversations.py` w. 560–585 i `wymagaj_uslugi` |
| Nexus AI | `nexus-ai` | `nexus.ai` | — | tak | kredyty wspólne z Agentem Nexus; szybkie akcje bez limitu planu w trakcie — szybkie akcje (rozszerzenie przeglądarki, działania z punktów rozszerzeń; `kind=quick_action`, rozdz. 4.5 p. 2); `ai.voice` = tak; `ai.ocr` = tak; plik do analizy według `cloud.file_max_bytes` | czat, głos, OCR, analiza plików (`docs/architecture/product-vision.md` w. 32); jedna jednostka pracy — kredyt (część „Płatności, kredyty i rozliczenia”); szybka akcja rozszerzenia dziś bez rezerwacji (`api/modules/rozszerzenie.py` w. 97–101; audyt 06) — limit naraz i rezerwacja kredytów zamykają tę lukę; wartość 2 do przeglądu w temacie „Cennik i lejek” |
| Nexus Memory | `nexus-memory` | `nexus.memory` | — | tak | `memory.items` — **do decyzji właściciela („Limity Memory, Workspace, Studio, Video, Audio”)**; `memory.app_access` = zgody per aplikacja (temat „Pamięć agenta między aplikacjami (Nexus Memory)”) | brak pamięci w Free (`docs/adr/0005-agent-memory-across-apps.md`) |
| Nexus Workspace | `nexus-workspace` | `nexus.workspace` | — | tak | `workspace.spaces` według `nexus_tier` — do decyzji („Limity Memory, Workspace, Studio, Video, Audio”) | przestrzenie projektowe; dziś `api/modules/kod.py` bez limitu |
| Nexus Builder | `nexus-builder` | `nexus.builder` | — | tak | `builder.published_sites` według `DANACO_NEXUS_2_SITES_LIMITS` (dziś kontrola planu, `uprawnienia.py` w. 145–156); zużycie mierzone `builder.storage_gb_hours` (bez limitu, do wyceny w temacie „Cennik i lejek”) | wartości ustala właściciel (decyzja decyzja 13 w kodzie) |
| Nexus Studio | `nexus-studio` | `nexus.studio` | — | tak | kredyty; `studio.render_max_px` — do decyzji („Limity Memory, Workspace, Studio, Video, Audio”) | obrazy przez modele i programy serwera |
| Nexus Video | `nexus-video` | `nexus.video` | — | tak | kredyty; `video.render_minutes_month` — do decyzji („Limity Memory, Workspace, Studio, Video, Audio”) | render FFmpeg/Remotion zużywa CPU serwera |
| Nexus Audio | `nexus-audio` | `nexus.audio` | — | tak | kredyty; `audio.tts_minutes_month` — do decyzji („Limity Memory, Workspace, Studio, Video, Audio”) | Piper, Whisper |
| Nexus Agents | `nexus-agents` | `nexus.agents` | — | tak | `agents.custom` według `nexus_tier`; `agents.automations` według `nexus_tier` (wartości `tiers.yaml`: Personal Premium 20, Professional, Business i Ultra AI 100; dziś Pro 20, Grupa 100, niesprawdzane — `plany.py` w. 126, 155; `docs/platnosci/README.md` rozdz. 9) | automatyzacje w tle; po raz pierwszy egzekwowane |

Elementy wspólne bez cech planu: `nexus-identity` (zakresy `openid`, `profile`, `email`, `offline_access`), `nexus-billing` (`nexus.billing` dla Nexus Home, Nexus Wallet i ekranów płatności — przyznawany każdemu kontu, także Free, bo konto Free kupuje Premium; rozdz. 2.4.4), `nexus-design`, `nexus-website`, `nexus-platform`.

Klucze limitów obowiązujące w `tiers.yaml`, w `limits` migawki i zdarzenia oraz w `limit_name`: `storage.bytes`, `mail.bytes`, `wallet.files_bytes`, `chat.attachment_max_bytes`, `mail.mailboxes`, `mail.custom_domain`, `org.shared_services`, `mail.send_per_day`, `home.devices`, `builder.published_sites`, `agents.automations`, `search.web_per_day` oraz pozostałe klucze z tabel 2.3.1 i 2.3.2.

#### 2.3.3 Reguła zgodności katalogu

Każda cecha usługi Premium istnieje w `features.yaml` z `premium_only: true`, a plany poziomów `free` i `standard` w `tiers.yaml` nie mają dla niej wartości różnej od 0 / `false`. Test katalogu (krok „Katalog cech”) odrzuca wpis, w którym cecha `premium_only` ma w planie `free` wartość dodatnią albo `true`, plan `premium`, w którym brakuje którejkolwiek z 9 usług, klucz w `tiers.yaml` spoza `features.yaml` oraz plik `catalog/cennik.json` zawierający pole `limits` (liczby limitów wyłącznie w `tiers.yaml`).

Plik `tiers.yaml` (wartości z `docs/architecture/overview.md`, załącznika „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”, decyzja właściciela 04.10.2026; poza sprzedażą tylko `internal_unlimited`):

```yaml
version: 2
tiers:
  free:
    level: free
    sort_order: 0
    upgrade_to: standard
    limits:
      storage.bytes: 0                    # bez plików i zdjęć; Cloud i Photos pokazują baner z propozycją planu
      mail.bytes: 52428800                # poczta z załącznikami
      wallet.files_bytes: 10485760        # bilety i karty PDF
      chat.attachment_max_bytes: 10485760 # pojedynczy plik w czacie (przekaz z urządzenia na urządzenie)
      mail.mailboxes: 1
      mail.send_per_day: 100
      home.devices: 5
      search.web_per_day: 200
      agents.automations: 0
  standard:
    level: standard
    sort_order: 10
    upgrade_to: premium
    limits:
      storage.bytes: 104857600            # pliki, zdjęcia, poczta, bilety — jeden licznik
      chat.attachment_max_bytes: 104857600
      mail.mailboxes: 1
      mail.send_per_day: 300
      home.devices: 10
      search.web_per_day: 500
      agents.automations: 0
  premium:
    level: premium
    sort_order: 20
    upgrade_to: professional
    credits_per_period: 4000              # wewnętrzne, nigdy nie pokazywane klientowi
    limits:
      storage.bytes: 1073741824
      chat.attachment_max_bytes: 104857600
      mail.mailboxes: 1
      mail.send_per_day: 500
      home.devices: 10
      agents.automations: 20
  professional:
    level: premium
    sort_order: 30
    upgrade_to: ultra
    credits_per_period: 20000
    limits:
      storage.bytes: 2147483648
      chat.attachment_max_bytes: 104857600
      mail.mailboxes: 1
      mail.send_per_day: 1000
      home.devices: 20
      agents.automations: 100
  business:
    level: premium
    sort_order: 40
    upgrade_to: ultra
    credits_per_period: 20000
    limits:
      storage.bytes: 4294967296
      chat.attachment_max_bytes: 104857600
      mail.mailboxes: 1
      mail.custom_domain: true
      mail.send_per_day: 1000
      home.devices: 20
      agents.automations: 100
      org.shared_services: true           # łączenie usług z kontami Business tej samej domeny
  ultra:
    level: premium
    sort_order: 50
    upgrade_to: null                      # przy kredytach: przedłużenie dostępu
    credits_per_period: 80000
    limits:
      storage.bytes: 2147483648
      chat.attachment_max_bytes: 104857600
      mail.mailboxes: 1
      mail.send_per_day: 1000
      home.devices: 20
      agents.automations: 100
  internal_unlimited:
    level: premium
    sort_order: 99
    sellable: false
    credits_per_period: 1000000
    limits: {}                            # bez limitów (konto właściciela)
```

Plan nie ogranicza liczby przebiegów Agenta, zadań ani narzędzi w trakcie (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) — w katalogu nie ma cech `agent.concurrent_runs`, `agent.concurrent_tools`, `ai.concurrent_quick_actions`. Wartości `mail.send_per_day`, `home.devices`, `search.web_per_day` i `agents.automations` w planach płatnych są propozycją technyczną spoza oferty (nie komunikowane klientowi).

### 2.4 Oświadczenia w tokenie

Semantyka według `docs/architecture/overview.md`, załącznik „Tokeny użytkownika i oświadczenia planu” (decyzja właściciela 2: Nexus One w Free); wydanie i podpis — `docs/architecture/identity.md`, rozdział „Oświadczenia i zakresy — mechanika wydawania”.

| Oświadczenie | Typ | Znaczenie | Kiedy obecne |
|---|---|---|---|
| `nexus_plan` | `"free"` \| `"standard"` \| `"premium"` | poziom, którego uprawnienia obowiązują teraz: `premium`, gdy konto jest potwierdzone i ma subskrypcję planu z AI (`premium`, `professional`, `business`, `ultra`) albo `internal_unlimited` w stanie opłacenia `active` albo `grace`; `standard` dla subskrypcji planu Personal Standard w tym stanie; w każdym innym przypadku `free`. Okresu próbnego nie ma (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) | zawsze |
| `nexus_active` | bool | `true`, gdy konto jest potwierdzone (`accounts.status=active`, adres potwierdzony), nie jest kontem próbnym (`accounts.kind≠'trial'`) i obowiązujący plan działa — dla `free` każde takie konto, dla `standard` i `premium` stan opłacenia `active`/`grace`; `false` dla konta próbnego i konta niepotwierdzonego. Niezmiennik: `nexus_plan="premium"` — `nexus_active=true` | zawsze |
| `nexus_tier` | napis | kod planu z `docs/architecture/overview.md`, załącznika „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”: `free` (także konto próbne), `standard`, `premium`, `professional`, `business`, `ultra`, `internal_unlimited` | zawsze |
| `nexus_org` | UUID \| `null` | identyfikator organizacji Business (rozdz. 2.9), do której konto należy; `null`, gdy nie należy; w migawce i zdarzeniu to samo pole nazywa się `org_id` | zawsze (jawny `null`, żeby klient nie mylił braku z błędem parsowania) |
| `nexus_ent_v` | liczba całkowita | wersja migawki uprawnień konta (`subject_entitlements.version`); rośnie przy każdej zmianie; klient porównuje ją z wersją w zdarzeniu i w pamięci podręcznej | zawsze (`docs/architecture/overview.md`, załącznik „Tokeny użytkownika i oświadczenia planu”) |

Stan opłacenia (`paid_state` ∈ {`none`, `active`, `grace`}) **nie** trafia do tokenu: jest w migawce API i w zdarzeniu (2.6, 2.12). Rozróżnienie „opłacone / łaska” potrzebne jest tylko Nexus Home (baner, panel planu) i `nexus-billing`; żadna aplikacja nie odmawia dostępu na jego podstawie.

#### 2.4.1 Zakresy w tokenie

`scope = żądane ∩ allowed_scopes(klient) ∩ dozwolone_przez_plan(migawka)` (`docs/architecture/identity.md`, rozdział „Oświadczenia i zakresy — mechanika wydawania”), liczone przy `/authorize`, wymianie kodu i każdym odświeżeniu. `dozwolone_przez_plan`:

| Warunek migawki | Zakresy dozwolone |
|---|---|
| `nexus_active=false` (konto próbne, niepotwierdzone) | `openid`, `profile`, `email`, `offline_access`, `nexus.home`, `nexus.billing`, zakresy aplikacji Free z wyjątkiem `nexus.one*` i `nexus.mail` (konto próbne bez skrzynki i bez Nexus One — decyzja „Konto próbne bez AI, bez skrzynki i bez Nexus One”) |
| `nexus_plan` ∈ {`free`, `standard`}, `nexus_active=true` | powyższe + `nexus.one`, `nexus.one.sync`, `nexus.one.policy`, `nexus.mail` (i aliasy przejściowe) |
| `nexus_plan=premium` | powyższe + 9 zakresów Premium (`nexus.agent`, `nexus.ai`, `nexus.memory`, `nexus.workspace`, `nexus.builder`, `nexus.studio`, `nexus.video`, `nexus.audio`, `nexus.agents`) i alias `nexus.assistant` |

Zgoda na zakres Premium może istnieć przy koncie Free albo Standard (aplikacja prosi z góry o `nexus.agent`), ale zakres trafia do tokenu dopiero przy `nexus_plan=premium`. Kupno Premium nie wymaga ponownej autoryzacji, a utrata Premium usuwa zakres przy najbliższym odświeżeniu. Funkcję `dozwolone_przez_plan` dostarcza pakiet `nexus-entitlements` (`allowed_scopes(snapshot)`), a jej wpięcie w wydawanie tokenów wykonuje krok „Oświadczenia planu” planu tożsamości. Zakres wewnętrzny `nexus.billing.internal` (2.6.4) nigdy nie trafia do tokenu użytkownika.

#### 2.4.2 Czas życia a zmiana planu

| Zdarzenie | Skutek w tokenie | Skutek w API | Najdłuższe opóźnienie |
|---|---|---|---|
| Zakup albo zmiana planu | nowe oświadczenia przy najbliższym odświeżeniu; aplikacje po zdarzeniu `billing.entitlements.changed` wymuszają odświeżenie (biblioteka kliencka, rozdz. 2.7) | natychmiast po unieważnieniu pamięci podręcznej | sekundy (zdarzenie) / 15 min (bez zdarzenia — `TTL_DOSTEPU`) |
| Utrata planu z AI (koniec okresu łaski, anulowanie po końcu okresu, zmiana na plan bez AI) | zakresy Premium znikają przy odświeżeniu | usługi Premium sprawdzają uprawnienie przez API (pamięć podręczna unieważniona zdarzeniem) i odrzucają 402 `wymagany-premium` mimo ważnego tokenu | sekundy; token z zakresem Premium bez pokrycia w API nie wystarcza |
| Potwierdzenie adresu, przeniesienie konta próbnego do zwykłego | `nexus_active` — `true` przy odświeżeniu (wyzwalacz: `identity.account.email_verified` albo `identity.account.updated` ze zmianą `kind` — przeliczenie migawki) | natychmiast | sekundy |
| Zablokowanie lub żądanie usunięcia konta | `identity.account.disabled` / `identity.session.revoked` / `identity.account.deleted` (żądanie usunięcia, rozstrzygnięcie wiążące 4) — `docs/architecture/identity.md` | migawka ze `state=disabled`, każde sprawdzenie — 401 `konto-nieaktywne` | według `docs/architecture/identity.md` |

Introspekcja (RFC 7662) nie jest używana do decyzji o planie: zastępuje ją trasa sprawdzenia uprawnienia (2.6), która zna stan bieżący i limity. Introspekcję jako mechanizm tokenu opisuje `docs/architecture/identity.md`.

Krótkie tokeny: obecne 15 min (`oidc/tokeny.py` w. 27) zostają; nie skraca się ich, bo opóźnienie zmiany planu rozwiązuje zdarzenie i API, a krótszy token zwiększa ruch odświeżania.

### 2.5 Stany konta i przejścia

Pole `state` migawki (i zdarzenia) przyjmuje wartości z kolumny „`state`”. Rodzaj konta próbnego ma w całym fundamencie jedną wartość: `accounts.kind = 'trial'` (`docs/architecture/identity.md`, rozdział „Model danych (baza `nexus_identity`)”; w zdarzeniu `identity.account.created` pole `kind=trial`; `docs/architecture/overview.md`). `nexus_tier` konta próbnego = `free`.

| Stan | `state` | Warunek (dane `nexus-billing` / `nexus-identity`) | `nexus_plan` | `nexus_active` | `nexus_tier` | `paid_state` | Dostęp |
|---|---|---|---|---|---|---|---|
| Konto próbne (tylko okres przejściowy, decyzja „Konto próbne bez AI, bez skrzynki i bez Nexus One”) | `trial_account` | `accounts.kind = 'trial'` | `free` | `false` | `free` | `none` | Nexus Home i aplikacje Free bez skrzynki pocztowej i bez Nexus One; wygasa po 2 dniach (`GOSC_DNI`); **bez AI** |
| Konto niepotwierdzone | `unverified` | `accounts.kind = 'regular'`, adres niepotwierdzony | `free` | `false` | `free` | dowolny | jak konto próbne; subskrypcja (jeżeli istnieje) czeka na potwierdzenie adresu |
| Free | `free` | konto potwierdzone, brak subskrypcji | `free` | `true` | `free` | `none` | Nexus Home + 10 aplikacji z limitami Free (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”), w tym Nexus One i 1 skrzynka; Cloud i Photos — baner z propozycją planu |
| Plan aktywny | `plan_active` | subskrypcja `active` | `standard` albo `premium` (według poziomu planu) | `true` | kod planu | `active` | poziom planu z limitami `tiers.yaml` |
| Plan anulowany do końca okresu | `plan_canceling` | `active` + `cancel_at_period_end` (`platnosci` `subscriptions`, dziś `anuluj_na_koniec`, `platnosci/model.py` w. 66) | jak wyżej | `true` | kod planu | `active` | pełne do `current_period_end`; baner informacyjny w Nexus Home |
| Zaległość (okres łaski) | `plan_grace` | subskrypcja `past_due` | jak wyżej | `true` | kod planu | `grace` | pełne; baner „płatność nie przeszła”; rezerwacje kredytów dozwolone do wyczerpania salda |
| Anulowane / wygasłe | `free` | `canceled`, `incomplete`, brak | `free` | `true` | `free` | `none` | Free; dane ponad limity Free zachowane według tematu „Bezpieczeństwo i RODO ekosystemu Nexus” (retencja), zapis ponad limit — `429 limit-planu` z propozycją planu, usługi Premium 402 `wymagany-premium` z `reason=subscription_ended` |
| Członek organizacji Business | stan własnej subskrypcji | `tier=business` + rola w `org_roles` | `premium` | `true` | `business` | własny | wspólne usługi organizacji; utrata planu Business — wyłączenie z organizacji przez `nexus-identity` (rozdz. 2.9) |
| Zablokowane | `disabled` | `accounts.status ∈ {disabled, deleting}` | — | — | — | — | brak tokenów (`docs/architecture/identity.md`); `GET /api/billing/v1/entitlements/{sub}` zwraca migawkę `state=disabled`, a biblioteka odpowiada 401 `konto-nieaktywne` |

Przejścia (wyzwalacz — stan):

```mermaid
stateDiagram-v2
    [*] --> Niepotwierdzone: identity.account.created (kind=regular)
    [*] --> KontoProbne: identity.account.created (kind=trial)
    Niepotwierdzone --> Free: identity.account.email_verified
    KontoProbne --> Free: rejestracja z adresem (identity.account.updated, kind=regular)
    KontoProbne --> [*]: sprzątanie po GOSC_DNI (identity.account.deleted)
    Free --> PlanAktywny: billing.subscription.changed (active)
    PlanAktywny --> Anulowanie: cancel_at_period_end
    Anulowanie --> PlanAktywny: wznowienie przed końcem okresu
    Anulowanie --> Free: koniec okresu
    PlanAktywny --> Zaleglosc: płatność odrzucona (past_due)
    Zaleglosc --> PlanAktywny: płatność przyjęta
    Zaleglosc --> Free: koniec okresu łaski (canceled)
    PlanAktywny --> CzlonekBusiness: identity.organization.membership_changed (tier=business, ta sama domena)
    CzlonekBusiness --> PlanAktywny: membership_changed z role=null / zmiana planu z business
    Free --> Zablokowane: identity.account.disabled / identity.account.deleted
```

Jedno źródło planu: własna subskrypcja konta (albo plan wewnętrzny operatora); organizacja Business nie daje planu ani kredytów — każde konto płaci za siebie (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”).

Każde przejście zwiększa `version` migawki i zapisuje `billing.entitlements.changed` w `event_outbox` w tej samej transakcji.

### 2.6 API uprawnień

Przestrzeń tras uprawnień w `nexus-billing` według rozstrzygnięć wiążących 6 i 7: trasy konta **`/api/billing/v1/entitlements/...`**, jedyna trasa odczytu migawki dla usług **`GET /api/billing/v1/entitlements/{sub}`**, pozostałe trasy usług **`/api/billing/v1/internal/entitlements/...`**. Trasy kredytów, faktur i subskrypcji należą do części „Płatności, kredyty i rozliczenia”. Błędy RFC 9457 z `request_id`, nagłówek `X-Request-Id`. Odpowiedzi z migawką niosą `ETag: "<sub>:<version>"` i `Cache-Control: private, max-age=30`. Trasy `/internal/` i `GET /api/billing/v1/entitlements/{sub}` działają wyłącznie na porcie wewnętrznym 9231 i nie są publikowane przez Caddy; przyjmują wyłącznie token usługi z zakresem `nexus.billing.internal`.

Migawka (wspólny kształt `/me` i `/{sub}`; pola według `docs/architecture/overview.md`):

```json
{
  "sub": "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b",
  "plan": "premium",
  "active": true,
  "tier": "premium",
  "org_id": null,
  "version": 42,
  "state": "plan_active",
  "paid_state": "active",
  "source": "own",
  "services": ["agent", "ai", "memory", "workspace", "builder", "studio", "video", "audio", "agents"],
  "limits": {"storage.bytes": 1073741824, "mail.mailboxes": 1, "home.devices": 10},
  "usage": {"storage.bytes": {"used": 31457280, "limit": 2147483648}},
  "upgrade_url": "https://home.danaco-nexus.pl/premium"
}
```

`limits` kluczuje się kluczami cech z 2.3 (`-1` = bez limitu); te same klucze niesie `tiers.yaml`, zdarzenie (2.12) i pole `limit_name` problemu `limit-planu`.

#### 2.6.1 Trasy dla konta (token użytkownika, odbiorca `nexus-billing`)

Token dostępu z `aud` = `nexus-billing` (`docs/architecture/overview.md`, załącznik „Tokeny użytkownika i oświadczenia planu”, rozstrzygnięcie wiążące 9) i zakresem `nexus.billing` albo `nexus.home`. Powłoka w przeglądarce nie woła tych tras bezpośrednio — czyta kontekst przez `GET /api/home/v1/shell/context` `nexus-home`, który korzysta z `/me` tokenem konta.

| Metoda i trasa | Odpowiedź 2xx | Odpowiedzi błędu |
|---|---|---|
| `GET /api/billing/v1/entitlements/me` | 200 migawka | 401 `wymagane-logowanie`, 401 `konto-nieaktywne`; 304 przy zgodnym `If-None-Match` |
| `GET /api/billing/v1/entitlements/me/services/{service}` | 200 `{service, allowed: true, plan, tier, version}` | 401; 402 `wymagany-premium`; 404 `nie-znaleziono` (nieznana usługa) |
| `POST /api/billing/v1/entitlements/me/check` | 200 `{results: [{feature, allowed, limit, used, reason}]}` dla do 50 cech w jednym żądaniu (rozruch aplikacji) | 401; 422 `walidacja` |
| `GET /api/billing/v1/entitlements/me/limits` | 200 `{limits: {...}, tier, version}` | 401 |
| `GET /api/billing/v1/entitlements/me/usage` | 200 `{metrics: {"storage.bytes": {used, limit, components: {cloud, mail, agent_files, chat}}, "home.devices": {...}, "mail.mailboxes": {...}}, measured_at}` | 401 |
| `GET /api/billing/v1/entitlements/catalog` | 200 lista cech z poziomami Free/Premium i opisem (bez cen; ceny — `GET /api/billing/v1/catalog`, część „Płatności, kredyty i rozliczenia”) — publiczna, bez tokenu | — |

#### 2.6.2 Trasy dla usług (token `client_credentials`, `aud=nexus-billing`, zakres `nexus.billing.internal`)

Jeden zakres wewnętrzny `nexus.billing.internal` (rozstrzygnięcie wiążące 9); rozdział uprawnień na odczyt, rezerwacje, pomiary i operatora wykonuje `entitlements/callers.py` według listy klientów z tabeli 2.6.4 (klient spoza listy — 403 `brak-uprawnien`).

| Metoda i trasa | Grupa tras (2.6.4) | Kto woła | Treść | Odpowiedź 2xx | Odpowiedzi błędu |
|---|---|---|---|---|---|
| `GET /api/billing/v1/entitlements/{sub}` | odczyt | `nexus-identity` przy wydaniu tokenu (`docs/architecture/identity.md`, rozdział „Skąd identity bierze plan i preferencje oraz jak je odświeża”); aplikacje przy pracy bez tokenu użytkownika (zadania w tle); usługi Premium | — | 200 migawka | 404 `nie-znaleziono` |
| `POST /api/billing/v1/internal/entitlements/lookups` | odczyt | `nexus-identity` (rozgrzanie pamięci), `nexus-platform/migracje` | `{subs: [...]}` ≤ 500 | 200 `{items: [migawka], not_found: [sub]}` | 422 `walidacja` |
| `POST /api/billing/v1/internal/entitlements/{sub}/reservations` | rezerwacje | aplikacje z limitem ilościowym (Cloud, Mail, Photos, Chat, Builder, Agents, Search; `nexus-identity` dla urządzeń) | `{metric, amount, ttl_s ≤ 900}` + nagłówek `Idempotency-Key` | 201 `{reservation_id, expires_at, remaining}`; powtórzenie z tym samym kluczem — 200 ta sama rezerwacja | 429 `limit-planu`; 402 `wymagany-premium` (metryka usługi Premium dla Free); 422 `klucz-idempotencji-uzyty`; 503 `usluga-niedostepna` |
| `POST /api/billing/v1/internal/entitlements/{sub}/reservations/{id}/commit` | rezerwacje | j.w. | `{amount}` (≤ zarezerwowanej) | 200 `{metric, used}` | 404; 409 `konflikt` (rezerwacja wygasła lub zwolniona) |
| `DELETE /api/billing/v1/internal/entitlements/{sub}/reservations/{id}` | rezerwacje | j.w. | — | 204 | 404 |
| `PUT /api/billing/v1/internal/entitlements/{sub}/usage/{metric}` | pomiary | `nexus-cloud`, `nexus-mail` (`storage.bytes`, `mail.mailboxes`), `nexus-identity` (`home.devices`) | `{component, value, measured_at}` — pomiar stanu z systemu źródłowego | 204 | 409 `konflikt` (pomiar starszy niż zapisany) |
| `POST /api/billing/v1/internal/entitlements/{sub}/usage/{metric}/increments` | pomiary | `nexus-mail` (`mail.send_per_day`), `nexus-search` (`search.web_per_day`), `nexus-builder` i usługi Premium z zużyciem mierzonym | `{component, delta, measured_at}` (zużycie mierzone także `period_start`, `period_end`) + `Idempotency-Key` | 201 | 422 `klucz-idempotencji-uzyty` |
| `PUT /api/billing/v1/internal/entitlements/{sub}/overrides/{feature}` | operator | panel operatora (`nexus-platform-service`, RBAC operatora), `nexus-billing-cli` (`nexus-billing-service`) | `{value, reason, expires_at?}` | 200; wpis w `audit_log` (temat „Bezpieczeństwo i RODO ekosystemu Nexus”) | 422 `walidacja` |
| `DELETE /api/billing/v1/internal/entitlements/{sub}/overrides/{feature}` | operator | j.w. | — | 204 | 404 |

Stan organizacji Business (członkowie, role, domena) czyta się z `nexus-identity`; `nexus-billing` nie prowadzi subskrypcji organizacji ani miejsc (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”).

Metryki rezerwowane: `storage.bytes`, `mail.bytes`, `wallet.files_bytes`, `mail.mailboxes`, `home.devices`, `builder.published_sites`, `agents.automations`, `search.web_per_day`, `mail.send_per_day`. Liczba przebiegów i zadań Agenta w trakcie nie jest limitem planu (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”).

#### 2.6.3 Kody odpowiedzi tras uprawnień

| Kod | Typ (katalog `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”) | Kiedy |
|---|---|---|
| 401 | `wymagane-logowanie` | brak lub nieważny token |
| 401 | `konto-nieaktywne` | konto zablokowane albo usuwane (migawka `state=disabled`) |
| 402 | `wymagany-premium` | usługa Premium albo metryka usługi Premium dla konta bez planu z AI (`plan_without_ai`); funkcja organizacji dla konta bez planu Business (`plan_not_business`) |
| 403 | `brak-uprawnien` (`required_scope`) | token bez wymaganego zakresu; klient usługi spoza listy grupy tras (2.6.4) |
| 404 | `nie-znaleziono` | nieznane konto, usługa, rezerwacja |
| 409 | `konflikt` | rezerwacja wygasła; pomiar starszy |
| 422 | `walidacja`, `klucz-idempotencji-uzyty` | błędna treść; klucz użyty z inną treścią |
| 429 | `limit-planu` | rezerwacja ponad limit planu |
| 429 | `zbyt-wiele-zadan` (`limit_scope=account`) | ograniczenie żądań `/me*` (2.15) |
| 503 | `usluga-niedostepna` | brak dostępu do bazy |

#### 2.6.4 Klienci tras wewnętrznych

Jeden zakres `nexus.billing.internal` przyznawany w rejestrze klientów `nexus-identity` wyłącznie klientom usług (`client_credentials` + `private_key_jwt`); grupy tras rozdziela lista klientów w `entitlements/callers.py` (sprawdzana po `client_id` z tokenu i zgodna z `x-nexus-clients` w OpenAPI, test kontraktowy w kroku „API uprawnień”).

| Grupa tras | Trasy | Dopuszczeni klienci |
|---|---|---|
| odczyt | `GET /api/billing/v1/entitlements/{sub}`, `POST …/internal/entitlements/lookups` (`lookups` tylko `nexus-identity-service` i `nexus-platform-migrations-service`) | `nexus-identity-service` i backend każdego składnika |
| rezerwacje | `…/internal/entitlements/{sub}/reservations*` | `nexus-cloud-service`, `nexus-mail-service`, `nexus-photos-service`, `nexus-chat-service`, `nexus-search-service`, `nexus-builder-service`, `nexus-agents-service`, `nexus-identity-service` (`home.devices`) |
| pomiary | `…/internal/entitlements/{sub}/usage/{metric}` (stan), `…/increments` (przyrost) | stan: `nexus-cloud-service`, `nexus-mail-service`, `nexus-identity-service`; przyrost: `nexus-mail-service`, `nexus-search-service`, `nexus-builder-service` i usługi Premium z zużyciem mierzonym |
| operator | `…/internal/entitlements/{sub}/overrides/{feature}` | `nexus-platform-service`, `nexus-billing-service` (polecenie `nexus-billing-cli`) |

### 2.7 Biblioteki klienckie

| Pakiet | Ścieżka | Odbiorcy |
|---|---|---|
| `nexus-entitlements` (Python 3.12, `.python-version` = `3.12`, interpreter 3.12.14 według `docs/architecture/overview.md`, załącznik „Wersje narzędzi” i rozstrzygnięcia wiążącego 13) | `nexus-billing/clients/python` | FastAPI: `nexus-home`, `nexus-identity`, `nexus-agent`, `nexus-ai`, `nexus-memory`, `nexus-workspace`, `nexus-builder`, `nexus-studio`, `nexus-video`, `nexus-audio`, `nexus-agents`, `nexus-cloud` (warstwa API), `nexus-photos`, `nexus-search`, `nexus-wallet` |
| `@nexus/entitlements` (TypeScript, ESM, Node 26.8.2 według `docs/architecture/overview.md`, załącznik „Wersje narzędzi”, pnpm 12.4.2; także przeglądarka) | `nexus-billing/clients/typescript` | NestJS: `nexus-mail` (control-plane, bff), `nexus-chat`, `nexus-password`, `nexus-calendar`, `nexus-contacts`; interfejsy React i WebUI Nexus One (`@nexus/entitlements/browser` — tylko typy problemów i odczyt kontekstu powłoki) |

Pakiety publikowane do rejestru produkcji wewnętrznej (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, `docs/architecture/overview.md`, załącznik „Rejestr pakietów”); token usługi pobierają przez pakiet `nexus-platform/pakiety/api-python` / `api-ts`, nie samodzielnie.

Interfejs (te same nazwy w obu językach, styl języka):

| Funkcja | Działanie |
|---|---|
| `EntitlementsClient(base_url, token_provider, cache)` | klient z pamięcią podręczną LRU (domyślnie 10 000 kont, TTL 60 s) |
| `snapshot(sub)` | migawka z pamięci albo `GET /api/billing/v1/entitlements/{sub}` z `If-None-Match` |
| `require_service(service)` | zależność FastAPI / strażnik NestJS: token — zakres `nexus.<service>` — `service ∈ snapshot.services` — odmowa 402 `wymagany-premium` |
| `allowed_scopes(snapshot)` | reguła 2.4.1 dla `nexus-identity` |
| `reserve(sub, metric, amount, key)` — kontekst `with`/`using` | `commit(amount)` przy sukcesie, `release` przy wyjątku |
| `report_usage(sub, metric, component, value, measured_at)` | pomiar stanu |
| `report_increment(sub, metric, component, delta, measured_at, key)` | przyrost licznika okresowego albo zużycia mierzonego |
| `on_changed(handler)` | subskrypcja `billing.entitlements.changed` (transport szyny zdarzeń tematu „Wspólne dane i synchronizacja”); domyślny handler usuwa wpis konta z pamięci, gdy `data.version` > zapamiętanej |
| `problem_premium_required(...)`, `problem_plan_limit(...)` | budowa odpowiedzi `wymagany-premium` (402) i `limit-planu` (429) zgodnych z 2.8.2 |

Zasady pamięci podręcznej i awarii:

| Sytuacja | Zachowanie |
|---|---|
| Zdarzenie `billing.entitlements.changed` | usunięcie wpisu konta; interfejs w przeglądarce dostaje zdarzenie przez kanał powiadomień (temat „Powiadomienia w ekosystemie Nexus”) i wymusza odświeżenie tokenu |
| `nexus-billing` niedostępny, wpis w pamięci | wpis używany do 15 min ponad TTL (równo z `TTL_DOSTEPU`), potem jak niżej |
| `nexus-billing` niedostępny, brak wpisu | cechy Free: dostęp na podstawie tokenu (konto uwierzytelnione, `nexus_active=true`); usługi Premium: decyzja z `nexus_plan` w tokenie; rezerwacje: 503 (bez rezerwacji nie przekracza się limitu) |
| Wersja w tokenie (`nexus_ent_v`) wyższa niż w pamięci | wpis odrzucony, pobranie świeżej migawki |

### 2.8 Egzekwowanie

#### 2.8.1 Wzorzec middleware w aplikacji

Kolejność sprawdzeń (jak dziś w `api/modules/nexus_one.py` w. 1–5), jedna dla wszystkich repozytoriów:

| Krok | Sprawdzenie | Odmowa |
|---|---|---|
| 1 | token ważny, wystawca, odbiorca (`docs/architecture/identity.md`) | 401 `wymagane-logowanie` |
| 2 | zakres `nexus.<id aplikacji>` | 403 `brak-uprawnien` |
| 3 | dla trasy oznaczonej usługą Premium: `require_service(<id>)` | 402 `wymagany-premium` |
| 4 | zasób należy do konta (`sub`) albo organizacji z rolą | 404 `nie-znaleziono` (nie 403) |
| 5 | działanie zwiększające zużycie: `reserve(...)` przed zapisem, `commit` po zapisie | 429 `limit-planu` |

Przykład (FastAPI, `nexus-agent`):

```python
router = APIRouter(
    prefix="/api/agent/v1/runs",
    dependencies=[Depends(require_scope("nexus.agent")), Depends(entitlements.require_service("agent"))],
)
```

Trasy aplikacji Free nie mają kroku 3. Trasy Free z limitem (wysyłka do Cloud, założenie skrzynki, rejestracja urządzenia) mają krok 5.

#### 2.8.2 Odpowiedzi 402 i pokrewne (`application/problem+json`)

Typy i rozszerzenia według katalogu `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)” (rozstrzygnięcie wiążące 8).

Brak usługi Premium — typ `wymagany-premium`, 402; rozszerzenia `service`, `reason`, `upgrade_url`:

```json
{
  "type": "danaco-nexus.pl/problemy/wymagany-premium",
  "title": "Ta funkcja wymaga Nexus Premium",
  "status": 402,
  "detail": "Agent Nexus jest dostępny w Nexus Premium.",
  "instance": "/api/agent/v1/runs",
  "request_id": "6f1c2d3e-4a5b-4c6d-8e7f-90a1b2c3d4e5",
  "service": "agent",
  "reason": "plan_without_ai",
  "upgrade_url": "https://home.danaco-nexus.pl/premium?from=banner:mail"
}
```

`reason` ∈ {`plan_without_ai`, `plan_not_business`, `account_unverified`, `account_trial`, `subscription_ended`}; `required_tier` — najniższy plan dający funkcję (`premium` albo `business`). `upgrade_url` = `{home}/premium?from=<źródło>` z adresem Nexus Home etapu (`urls.<etap>.json`); `from` = `banner:<app>` dla baneru 402 albo identyfikator działania punktu rozszerzenia (`docs/adr/0014-pricing-and-funnel.md` rozdz. 6.3); dla `account_unverified` wskazuje ekran potwierdzenia adresu w Nexus Home.

Przekroczenie limitu planu — typ `limit-planu`, 429 (rozstrzygnięcie wiążące 8); rozszerzenia `limit_name`, `limit`, `used`, `requested`, `unit`, `plan`, `upgrade_url`:

```json
{
  "type": "danaco-nexus.pl/problemy/limit-planu",
  "title": "Przekroczono limit planu",
  "status": 429,
  "detail": "Brak miejsca na koncie. Usuń niepotrzebne pliki.",
  "instance": "/api/cloud/v1/files",
  "request_id": "0c7d3a9e-1f2b-4c5d-8e9f-a0b1c2d3e4f5",
  "limit_name": "storage.bytes",
  "limit": 104857600,
  "used": 52101120,
  "requested": 1048576,
  "unit": "B",
  "plan": "free",
  "upgrade_url": "https://home.danaco-nexus.pl/premium?from=banner:cloud"
}
```

Dla limitów stanu (`storage.bytes`, `mail.mailboxes`, `home.devices`) odpowiedź nie ma nagłówka `Retry-After`, bo czekanie nie zwalnia limitu; dla limitów dobowych (`mail.send_per_day`, `search.web_per_day`) `Retry-After` wskazuje początek następnej doby (UTC). Dla `plan=premium` `upgrade_url` wskazuje zmianę planu handlowego w Nexus Home (`<adres Home>/billing?action=change`), a `detail` nie wspomina przejścia na Premium. Dla `limit-planu` w Free odpowiedź może nieść zamiast oferty `manage_url` (zarządzanie danymi) — wybór po decyzji „Wezwanie do wyższego planu przy limicie” (`docs/adr/0014-pricing-and-funnel.md`).

Pozostałe odpowiedzi związane z planem:

| Sytuacja | Kod i typ |
|---|---|
| Brak kredytów | 402 `brak-kredytow` (`required`, `balance`, `reserved`, `top_up_url`) — wydaje `nexus-billing` (część „Płatności, kredyty i rozliczenia” rozdz. 4) |
| Brak zgody na dostęp Agenta Nexus do danych aplikacji | 403 `wymagana-zgoda` (`consent`, `consent_url`) — temat „Pamięć agenta między aplikacjami (Nexus Memory)” |
| Rozmiar jednego żądania ponad limit techniczny serwera (nie plan) | 413 `za-duze` (`max_bytes`) |
| Konto zablokowane / usuwane | 401 `konto-nieaktywne` (`reason` ∈ {`disabled`, `pending_deletion`, `deleted`}) |

Teksty `detail` nie zawierają nazw silnika, modelu ani dostawcy (zasada z `docs/platnosci/README.md` rozdz. 9, test `backend/tests/test_kredyty.py`).

#### 2.8.3 Baner „brak usługi Premium” — kontrakt komponentu dla `docs/architecture/design.md`

| Element | Kontrakt |
|---|---|
| Komponenty | `PremiumRequiredBanner`, `PlanLimitBanner` w `nexus-design` (React) i odpowiedniki Lit (`<nexus-premium-required>`, `<nexus-plan-limit>`) dla WebUI Nexus One |
| Wejście | `problem` (obiekt `wymagany-premium` albo `limit-planu` jak w 2.8.2) **albo** pola `service`, `reason`, `upgradeUrl`; `variant` ∈ {`inline`, `page`, `dialog`}; `onDismiss?`; `source` (id aplikacji) |
| Funkcja pomocnicza | `bannerPropsFromProblem(problem)` — jedyne miejsce mapowania `reason` i `type` na tekst |
| Treść | nazwa usługi ze słownika zlecenia, jedno zdanie korzyści, przycisk z nazwą proponowanego planu (`upgrade_tier` z odpowiedzi: „Przejdź na Personal Standard”, „Przejdź na Personal Premium” …) — `upgradeUrl`; dla `account_unverified` — „Potwierdź adres e-mail” — ekran Nexus Home; dla `account_trial` — „Załóż bezpłatne konto”; dla `limit-planu` — pasek zużycia `used/limit` i propozycja wyższego planu (każdy plan, każdy limit — `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) |
| Zakazy | baner nie wykonuje żadnego żądania do usług Premium, nie importuje kodu agenta ani modeli; nie pokazuje cen (ceny tylko na stronie cennika, temat „Cennik i lejek”) |
| Dostępność | `role="status"` dla `inline`, `role="dialog"` z pułapką fokusu dla `dialog`; WCAG 2.2 AA (temat „System projektowy i nawigacja między aplikacjami”) |
| Test kontraktowy | migawka renderu dla każdej wartości `reason` i obu typów problemu; test, że pakiet komponentu nie ma zależności od `@nexus/agent*` |

#### 2.8.4 Punkty rozszerzeń Premium w aplikacjach Free

| Element | Ustalenie |
|---|---|
| Deklaracja punktu | repozytorium aplikacji Free: plik `extensions/premium.json` (rozstrzygnięcie wiążące 16; format `docs/adr/0004-shared-data-and-sync.md` rozdz. 15.1.2: `schema_version`, `app`, `extensions[]` z polami `id` = `<app>.<miejsce>.<rodzaj>`, `place.placement`, `data`, `required_scopes`, `free_behavior`, `funnel`, `premium_provider`, `status`); przykłady punktów: `mail.message.actions`, `mail.compose.assist`, `cloud.file.actions`, `photos.photo.actions`, `calendar.event.actions`, `one.newtab.ask`, `one.sidepanel.agent`, `search.results.actions`, `home.dashboard.agent` (`docs/architecture/home.md` rozdz. 2.7.2) |
| Rejestracja działania | repozytorium usługi Premium: plik `extensions.json` (`service`, `extensions[]` z `point`, `label`, `icon`, `action` — trasa `/api/<service>/v1/…` usługi Premium, `requires`: `plan`, `service`, `scopes`, `consent`) — `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”; budowa główna składa je w `registry/extensions.json` |
| Zdarzenia lejka | aplikacja Free publikuje `<id>.premium_extension.viewed` (punkt pokazany) i `<id>.premium_extension.activated` (punkt użyty) — rozstrzygnięcie wiążące 16; `data`: `extension_id`, `plan`, `surface`, `session_id`, w `activated` także `target` (`offer` dla Free, `service` dla Premium); odbiorca: grupa `billing.funnel` (`docs/adr/0014-pricing-and-funnel.md` rozdz. 6.2); zdarzenia nie niosą treści danych |
| Warunek pokazania (powłoka) | `plan = "premium"` **i** `active = true` **i** `requires.service ∈ services` z kontekstu powłoki (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”; `docs/architecture/design.md` rozdz. 2.4.3.1, `docs/architecture/home.md` rozdz. 2.7.2). Przy nowym znaczeniu `nexus_active` (2.4) rozstrzygające jest `plan`; `active` dodatkowo wyklucza konta niepotwierdzone. W Free i dla konta próbnego slot nie tworzy węzła DOM z działaniem, nie pobiera manifestu ani skryptów Premium; może pokazać wyłącznie `PremiumRequiredBanner` (2.8.3) |
| Warunek wykonania (usługa Premium) | token z `requires.scopes`, uprawnienie z API uprawnień (`require_service`), zgoda (temat „Pamięć agenta między aplikacjami (Nexus Memory)”), kredyty; odmowy: 402 `wymagany-premium` / 403 `wymagana-zgoda` / 402 `brak-kredytow` / 429 `zbyt-wiele-zadan` |
| Ładowanie kodu | aplikacja Free zawiera wyłącznie komponent slotu z `nexus-design` z `id` punktu i kontekstem `{type, id}`; kod działań i panel wyników dostarcza powłoka/usługa Premium po spełnieniu warunku pokazania; serwer usługi Premium odrzuca pobranie modułu tokenem bez `nexus.<service>` (402 `wymagany-premium`) |
| Kierunek wywołań | backend aplikacji Free nigdy nie wywołuje agenta ani modeli; Agent Nexus czyta dane aplikacji Free tokenem z wymiany (RFC 8693, `docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”), wydawanym tylko kontu `premium`; narzędzia agenta do aplikacji (`mail_*`, `cloud_*`, `calendar_*`, …) są łącznikami w `nexus-agent` (rozstrzygnięcie wiążące 14) |
| Kontrola maszynowa | (1) kontrola zależności „Free bez AI” w szablonie kontroli jakości według **jednej** listy `nexus-platform/contracts/free-bez-ai.json` (`docs/architecture/overview.md` rozdz. 4, `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”); profil `free` kontroli jakości obejmuje `nexus-home`, `nexus-identity`, `nexus-billing`, `nexus-design`, `nexus-website`, `nexus-platform` i 10 aplikacji Free; ten dokument nie prowadzi własnej listy zależności zakazanych; (2) przypadki kontraktowe uprawnień z 2.6 (krok „Testy kontraktowe uprawnień dla każdej aplikacji”); (3) scenariusz E2E konta Free na przedsionku ekosystemu: 0 żądań do hostów i tras warstwy 3 (`docs/architecture/overview.md` rozdz. 4) — przypadki dostarcza krok „Przypadki Free bez AI” planu płatności |

W ten sposób nie istnieje ścieżka, w której konto Free uruchamia AI: token Free nie ma zakresów Premium, wymiana tokenu jest odrzucana dla `free`, usługa Premium odrzuca token Free (402 `wymagany-premium`), rezerwacja kredytów konta Free jest odrzucana (402 `wymagany-premium` z `nexus-billing`, część „Płatności, kredyty i rozliczenia”), powłoka nie pobiera kodu Premium, backend Free nie wywołuje modeli, a kontrola jakości odrzuca zależności od klientów modeli.

#### 2.8.5 Nexus One po zmianie znaczenia `nexus_active`

| Element | Dziś | Docelowo (krok „Migracja oświadczeń bez zrywania Nexus One”, etap B) |
|---|---|---|
| Dostęp do przeglądarki i Sync | `nexus_active=true` (opłacony plan) — `oidc_tokens.cc` w. 137–138 | `nexus_active=true` — każde potwierdzone konto Free, Standard i z planem z AI; konto próbne i niepotwierdzone bez Nexus One |
| Asystent, karta „Zapytaj Nexus”, panel agenta | warunek `nexus_active` | warunek `nexus_plan == "premium"` (i zakres `nexus.agent` w tokenie); dla Free punkt `one.sidepanel.agent` pusty |
| Baner | „wymagana usługa Nexus” przy `nexus_active=false` | dla Free: brak baneru dostępu; baner Premium tylko w punkcie rozszerzenia (`PremiumRequiredBanner` wariant `inline`, Lit) |
| Etykieta planu | `account.plan` — `nexus_plan` (kod handlowy) | `account.plan` — `nexus_tier` |

Kolejność jest wiążąca: nowe znaczenie `nexus_active` wchodzi dopiero po wydaniu Nexus One, który warunkuje asystenta `nexus_plan`. Gdyby weszło wcześniej, stara wersja Nexus One pokazałaby kontu Free interfejs asystenta; AI i tak by nie ruszyło (token Free bez `nexus.agent`/`nexus.assistant`, API 402 `wymagany-premium`), ale interfejs byłby mylący.

### 2.9 Organizacje Business

| Element | Ustalenie (decyzja właściciela 04.10.2026, `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) |
|---|---|
| Byt | organizacja `kind=business` w `nexus-identity` — jedna na zweryfikowaną domenę poczty firmowej; plan grupowy i miejsca nie istnieją |
| Członkostwo | wyłącznie konta z własnym planem `business` i adresem w domenie organizacji; każde konto płaci własną subskrypcję; kredyty i miejsce każdego konta osobno |
| Role | `owner` (zakłada organizację po weryfikacji domeny), `admin` (zarządza członkami i wspólnymi usługami), `member`; w `nexus-billing` czytane z `org_roles.role` (projekcja) |
| Wspólne usługi | udostępnianie dysków między kontami (dysk należy do konta; goście z uprawnieniem odczyt, odczyt i zapis albo administrator — `docs/architecture/cloud.md` rozdz. 5.1a; bez dysku organizacji), czat firmowy i pokoje dyskusyjne (Nexus Chat), przestrzeń `team` (Nexus Workspace), agenci organizacji (Nexus Agents); SSO organizacji (krok „Organizacje Business i SSO organizacji” planu tożsamości) |
| Utrata planu | `billing.entitlements.changed` z `tier` ≠ `business` — `nexus-identity` usuwa członkostwo (`identity.organization.membership_changed` z `role=null`); dane we wspólnych zasobach należą do organizacji; ostatni `owner` traci rolę — rolę dostaje najstarszy `admin`, a bez niego organizacja przechodzi w stan zawieszony (dane zachowane według tematu „Bezpieczeństwo i RODO ekosystemu Nexus”) |
| Zdarzenia wejściowe | `identity.organization.membership_changed` — projekcja `org_roles` i `billing.entitlements.changed` z `reason=org_membership` (zmiana `org_id`) |
| Limit przynależności | konto należy najwyżej do jednej organizacji (UNIQUE `org_roles.member_sub`) |

### 2.10 Liczniki zużycia

| Metryka | Składowe | Kto mierzy | Jak trafia do licznika | Gdzie zapis | Egzekwowanie |
|---|---|---|---|---|---|
| `storage.bytes` (jeden licznik przestrzeni — `docs/adr/0004-shared-data-and-sync.md`, decyzja 10) | `cloud` (całe konto Nextcloud: pliki, zdjęcia, załączniki Chat nadawcy i pliki wynikowe usług Premium), `mail` (konto Stalwarta — według decyzji „Limit poczty w Free”) | `nexus-cloud` (kwota i zajętość Nextcloud), `nexus-mail` (warstwa sterująca: `GET /v1/mailboxes/{id}/quota`, dziś `nexus-mail-server/apps/control-plane/src/mailboxes/mailboxes.controller.ts` w. 56–59) | `PUT …/internal/entitlements/{sub}/usage/storage.bytes` po każdej zmianie > 1 MB i uzgodnienie dobowe (wzorzec `skrzynki/uzgodnienie.py`) | `usage_counters` | kwota dynamiczna Nextclouda i bezpiecznik Stalwarta; dla zapisów poza Nextcloudem rezerwacja `storage.bytes` (zastępuje blokadę procesu `_blokada_przestrzeni`, `api/files.py` w. 99–106, która nie działa między usługami); kwota Nextcloud i Stalwart ustawiana na limit planu, poczta przychodząca nie jest odrzucana poniżej pełnego limitu (zasada `skrzynki/uslugi.py` w. 261–268) |
| `home.devices` | urządzenia OIDC i klucze `nxd_` (`nexus-one-desktop`, `nexus-one-android`, aplikacje natywne tematu „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) | `nexus-identity` (tabela `devices`, aktywne = `revoked_at IS NULL`, `docs/architecture/identity.md`, rozdział „Model danych (baza `nexus_identity`)”) | rezerwacja przy rejestracji nowej instalacji (`docs/architecture/identity.md`, rozdział „Urządzenia, limit `home.devices`, tokeny aplikacji natywnych i klucze `nxd_`”), zwolnienie przy `identity.device.revoked`; pomiar dobowy `PUT` | `usage_counters`, `limit_reservations` | 429 `limit-planu` przy logowaniu nowego urządzenia (przeglądarka systemowa pokazuje ekran Nexus Home z listą urządzeń do cofnięcia, `docs/architecture/home.md`) |
| `mail.mailboxes` | skrzynki `@nexus.mail.pl` | `nexus-mail` | rezerwacja przed `createForSelf` | `usage_counters`, `limit_reservations` | 429 `limit-planu` (zastępuje 409 `mailbox-limit` w `mailboxes.service.ts` w. 240–245 i 402 w `skrzynki/uslugi.py` w. 444) |
| `mail.send_per_day` | wysłane wiadomości | `nexus-mail` (Stalwart, licznik w Valkey) | licznik okna dobowego w `nexus-mail`, raport co godzinę | `usage_counters` (`period_start` = doba) | lokalnie w `nexus-mail` (ścieżka wysyłki nie może czekać na sieć), 429 `limit-planu` z `Retry-After` |
| `builder.published_sites`, `agents.automations` | — | `nexus-builder`, `nexus-agents` | rezerwacja | `usage_counters`, `limit_reservations` | 429 `limit-planu` |
| `builder.storage_gb_hours` i inne zużycie mierzone bez limitu | — | `nexus-builder`, usługi Premium | `POST …/internal/entitlements/{sub}/usage/{metric}/increments` z `Idempotency-Key` | `usage_counters` (`period_start` = okres rozliczeniowy) | brak (wycena w temacie „Cennik i lejek”) |
| `search.web_per_day` | zapytania do wyszukiwarki sieciowej | `nexus-search` | licznik dobowy, raport | `usage_counters` | lokalnie, 429 `limit-planu` z `Retry-After` |

Progi 80% i 100% każdej metryki z limitem publikują `billing.usage.threshold_reached` (powiadomienia — temat „Powiadomienia w ekosystemie Nexus”).

### 2.11 Model danych (wspólny z `platnosci`, baza `nexus_billing`)

Jedna lista tabel bazy `nexus_billing` dotyczących uprawnień (tabela zdarzeń wychodzących według rozstrzygnięcia wiążącego 2). Kolumna „Właściciel modułu” wskazuje, który dokument je projektuje. Wszystkie tabele powstają w **jednym łańcuchu migracji Alembic** `nexus-billing`, wykonywanym w kroku „Model danych i trasy importu” (rozdz. 3.1), na PostgreSQL 18.

| Tabela | Klucz | Kolumny | Właściciel modułu | Uwagi |
|---|---|---|---|---|
| `plans` | `code` | kolumny części „Płatności, kredyty i rozliczenia” rozdz. 2.5 (`internal`, ceny miesięczne i roczne netto, `vat_rate`, `upgrade_to`, `sellable`, `catalog_version`) + **`level`** (`free` \| `standard` \| `premium`), **`sort_order`**, **`limits jsonb`** | część „Płatności, kredyty i rozliczenia” (ceny, Stripe), część „Model uprawnień Free/Premium” (`level`, `sort_order`, `limits`) | `level`, `sort_order`, `limits` wypełniane przy starcie wyłącznie z `entitlements/catalog/tiers.yaml`; plan `free` jest wierszem tej tabeli (`level=free`, `sellable=false`); `limits` kluczowane kluczami cech z 2.3 |
| `entitlement_features` | `key` | `service`, `kind` (`access` \| `quota` \| `rate` \| `metered`), `unit`, `premium_only` (bool), `description` | część „Model uprawnień Free/Premium” | odtwarzana z `entitlements/catalog/features.yaml` przy starcie (wzorzec `plany.py` `synchronizuj_plany` w. 211–231) |
| `subject_entitlements` | `sub` | `plan`, `active`, `tier_code` (FK `plans.code`), `org_id` (nullable), `state`, `paid_state`, `source` (`own` \| `override`), `version` (bigint), `limits jsonb`, `computed_at` | część „Model uprawnień Free/Premium” | migawka wyliczana przez `engine.py` z `subscriptions`, `org_roles`, `entitlement_overrides` i `account_projection`; jedyne miejsce, z którego czytają trasy i zdarzenie |
| `entitlement_overrides` | (`sub`, `feature_key`) | `value`, `reason`, `set_by`, `expires_at` (nullable), `created_at` | część „Model uprawnień Free/Premium” | zastępuje plan wewnętrzny `bez_limitu` dla pojedynczych kont (decyzja „Plan `bez_limitu` zastępowany nadpisaniami operatora lub planem `internal`”) |
| `account_projection` | `account_sub` | `kind` (`regular` \| `trial` \| `operator`), `status`, `email_verified` (bool), `created_at`, `source_event_id`, `updated_at` | część „Model uprawnień Free/Premium” (kolumny stanu), część „Płatności, kredyty i rozliczenia” (lejek) | projekcja z `identity.account.created`, `identity.account.updated`, `identity.account.email_verified`, `identity.account.disabled`/`enabled`, `identity.account.deleted`; ta sama tabela dla uprawnień i widoku `funnel_accounts` część „Płatności, kredyty i rozliczenia” (rozdz. 2.5, `docs/architecture/overview.md`) |
| `limit_reservations` | `id` (UUID) | `sub`, `metric`, `amount`, `state` (`held` \| `committed` \| `released` \| `expired`), `idempotency_key` (UNIQUE z `sub`), `expires_at`, `created_at` | część „Model uprawnień Free/Premium” | rezerwacje limitów ilościowych; odrębne od `credit_reservations` (część „Płatności, kredyty i rozliczenia”), bo dotyczą innego zasobu i nie mają obciążeń |
| `usage_counters` | (`sub`, `metric`, `component`, `period_start`) | `org_id` (nullable), `value numeric`, `period_end` (nullable), `measured_at`, `source_service`, `updated_at` | część „Model uprawnień Free/Premium” | **jedna tabela zużycia**; klucz rozdz. 2.5 (`sub`, `metric`, `component`) rozszerzony o `period_start`: metryki stanu (`kind=quota`) mają `period_start = '-infinity'`, metryki okresowe (`rate`, `metered`) — początek doby lub okresu rozliczeniowego; idempotencję przyrostów zapewnia `idempotency_requests` (część „Płatności, kredyty i rozliczenia”) |
| `org_roles` | (`org_id`, `member_sub`) | `role` (`owner` \| `admin` \| `member`), `source_event_id`, `updated_at` | część „Płatności, kredyty i rozliczenia” (projekcja) | UNIQUE `member_sub` (konto w jednej organizacji Business); projekcja `identity.organization.membership_changed` |
| `event_outbox` | `id` (UUIDv7) | `stream`, `envelope` (jsonb, koperta 2.12), `attempts`, `last_error`, `created_at`, `published_at` (nullable) | część „Płatności, kredyty i rozliczenia” (mechanizm) | tabela wychodząca według rozstrzygnięcia wiążącego 2; część „Model uprawnień Free/Premium” tylko zapisuje wiersze `billing.entitlements.changed` i `billing.usage.threshold_reached` w transakcji zmiany |
| `idempotency_requests` | (`caller`, `method_path`, `key`) | kolumny części „Płatności, kredyty i rozliczenia” rozdz. 2.5 | część „Płatności, kredyty i rozliczenia” | obsługuje `Idempotency-Key` tras rezerwacji i przyrostów |
| `subscriptions`, `credit_reservations` | jak część „Płatności, kredyty i rozliczenia” | jak część „Płatności, kredyty i rozliczenia” | część „Płatności, kredyty i rozliczenia” | tylko odczyt przez silnik uprawnień |

### 2.12 Zdarzenia

Publikowane przez `nexus-billing` w kopercie z rozstrzygnięcia wiążącego 1: `id` (UUIDv7), `type`, `source` = `nexus-billing/<proces>` (`nexus-billing/api` dla zmian z tras, `nexus-billing/webhooks` dla zmian z pętli i webhooków), `subject` (`sub` konta), `time` (RFC 3339 UTC), `data_version`, `request_id`, `data`; zapis do `event_outbox` w tej samej transakcji co zmiana; transport r04. Zdarzenia uprawnień członka organizacji są rozsyłane osobno do każdego członka (`subject` = członek, jak w części „Płatności, kredyty i rozliczenia” rozdz. 2.4.4).

**`billing.entitlements.changed`, `data_version` 1 — jeden schemat** (`docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”; pola obowiązkowe rozstrzygnięcia wiążącego 7: `sub`, `plan`, `active`, `limits`; plik `nexus-platform/contracts/zdarzenia/billing.entitlements.changed.v1.json`):

| Pole `data` | Typ | Znaczenie |
|---|---|---|
| `sub` | UUID | konto, którego dotyczy migawka (równe `subject` koperty) |
| `plan` | `free` \| `premium` | jak `nexus_plan` |
| `active` | bool | jak `nexus_active` |
| `tier` | napis | jak `nexus_tier` |
| `org_id` | UUID \| `null` | jak `nexus_org` |
| `version` | liczba całkowita | `subject_entitlements.version`; odbiorca pomija zdarzenie z wersją ≤ zapamiętanej |
| `state` | napis | stan z 2.5 |
| `paid_state` | `none` \| `active` \| `grace` | stan opłacenia |
| `source` | `own` \| `org` \| `override` | skąd pochodzi plan |
| `services` | lista id usług Premium | usługi dostępne (pusta dla Free) |
| `limits` | obiekt | wartości limitów, klucze z 2.3 |
| `previous` | obiekt `{plan, active, tier, org_id, state, paid_state}` | stan sprzed zmiany (odbiorca wyprowadza „początek/koniec Premium” bez osobnych zdarzeń) |
| `changed_features` | lista kluczy cech | cechy, których wartość albo dostępność zmieniła się względem `previous` |
| `reason` | `account_created` \| `account_status` \| `subscription` \| `org_membership` \| `override` \| `catalog` \| `migration` | wyzwalacz (`migration` dla migawek tworzonych przy migracji, krok „Wydanie” planu płatności) |
| `effective_at` | RFC 3339 UTC | chwila, od której obowiązuje nowy stan |

Pozostałe:

| Zdarzenie | `data` | Odbiorcy |
|---|---|---|
| `billing.usage.threshold_reached` | `{sub, metric, used, limit, threshold: 80 \| 100, plan}` | temat „Powiadomienia w ekosystemie Nexus” (powiadomienia), `nexus-home` |
| `billing.usage.changed` | `{sub, metric, component, used, limit}` | `nexus-cloud` (grupa `cloud.storage`: przeliczenie kwoty dynamicznej Nextclouda ≤ 2 min; `docs/adr/0004-shared-data-and-sync.md` sprawa 2) |

Konsumowane przez moduł uprawnień:

| Zdarzenie | Wydawca | Skutek w module uprawnień |
|---|---|---|
| `billing.subscription.changed` | `nexus-billing` (wewnątrz procesu, część „Płatności, kredyty i rozliczenia”) | przeliczenie migawki właściciela subskrypcji |
| `identity.account.created` | `nexus-identity` | utworzenie `account_projection` (`kind`) i migawki Free |
| `identity.account.updated`, `identity.account.email_verified` | `nexus-identity` | zmiana `kind`, potwierdzenie adresu — przeliczenie (`reason=account_status`) |
| `identity.account.disabled`, `identity.account.enabled` | `nexus-identity` | migawka `state=disabled` albo przeliczenie |
| `identity.account.deleted` | `nexus-identity` (żądanie usunięcia — rozstrzygnięcie wiążące 4) | migawka `state=disabled`; usunięcie `usage_counters`, `limit_reservations`, `entitlement_overrides`; potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/billing` wysyła `nexus-billing` raz za cały składnik, po usunięciu danych płatności i uprawnień (część „Płatności, kredyty i rozliczenia”) |
| `identity.account.purged` | `nexus-identity` | usunięcie wiersza `subject_entitlements` i `account_projection` |
| `identity.device.revoked` | `nexus-identity` | zwolnienie `home.devices` |
| `identity.organization.membership_changed` | `nexus-identity` | przez projekcję `org_roles` (krok „Organizacje Business”) — przeliczenie migawki członka (`reason=org_membership`) |

### 2.13 Zależności

| Od | Czego | Rodzaj |
|---|---|---|
| `nexus-identity` (`docs/architecture/identity.md`) | weryfikacja tokenów (JWKS), tokeny usług z zakresem `nexus.billing.internal`, zdarzenia konta i organizacji (`identity.organization.membership_changed`), rejestr urządzeń z wywołaniem rezerwacji, trasa potwierdzeń usunięcia | twarda |
| `nexus-billing` część płatności (`platnosci`) | szkielet repozytorium, łańcuch migracji, `subscriptions`, `plans`, `org_roles`, `event_outbox`, `idempotency_requests`, rezerwacje kredytów | twarda (ten sam proces i baza) |
| `nexus-platform` kontrakty (`docs/architecture/overview.md` — `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”) | katalog typów problemów `problemy.json`, schematy zdarzeń, pakiety `api-python`/`api-ts`, lista `free-bez-ai.json`, `wersje-narzedzi.toml` | twarda |
| temat „Wspólne dane i synchronizacja” (`docs/adr/0004-shared-data-and-sync.md`) | szyna zdarzeń (Valkey), definicja jednego licznika przestrzeni | twarda |
| `nexus-design` (`docs/architecture/design.md`) | komponenty banerów i slotu | interfejs |
| temat „Cennik i lejek” (`docs/adr/0014-pricing-and-funnel.md`) | kody planów i wartości `tiers.yaml` z `docs/architecture/overview.md`, załącznika „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” | dane |
| `nexus-platform` (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”) | baza `nexus_billing` (PostgreSQL 18), rola `nexus_billing_app`, jednostki `danaco-nexus-billing` i `-webhooks`, panel operatora | wdrożenie |

### 2.14 Przechodzi / wydzielić / zbudować / wygasić

| Ścieżka źródłowa (Nexus AI) | Miejsce docelowe | Działanie |
|---|---|---|
| `backend/nexus/oidc/roszczenia.py` `plan_i_aktywnosc`, `PLANY_UPRAWNIAJACE`, `STATUSY_OPLACONE` | `nexus-billing/apps/api/src/nexus_billing/entitlements/engine.py` | przechodzi z nową regułą `nexus_active` (2.4); `roszczenia_konta` — `nexus-identity` jako odczyt migawki (`docs/architecture/identity.md`) |
| `backend/nexus/platnosci/uprawnienia.py` (`Limity`, `limity_planu`, `limity_uzytkownika`, `sprawdz`, `LimitPrzekroczony`, `komunikat_braku_miejsca`, `limit_stron`) | `entitlements/engine.py`, `entitlements/problems.py` | przechodzi; `LimitPrzekroczony` — problem `limit-planu` (429); `limit_stron` — `nexus-builder` (rozdz. 2.7) |
| `backend/nexus/platnosci/plany.py` (`KATALOG`, `PLAN_BEZ_LIMITU`, `limity_pozycji`) | wartości limitów — `entitlements/catalog/tiers.yaml` (część „Model uprawnień Free/Premium”); definicje cech — `entitlements/catalog/features.yaml`; ceny i opisy handlowe — `catalog/cennik.json` (część „Płatności, kredyty i rozliczenia”) | wydzielić liczby limitów od cen; `bez_limitu` — plan `internal` albo nadpisania operatora |
| `backend/nexus/platnosci/pulapy.py` | `credits/run_caps.py` (część „Płatności, kredyty i rozliczenia”) | przechodzi (część „Płatności, kredyty i rozliczenia”); klucz `gosc` wygasa — konto `kind=trial` nie dostaje rezerwacji kredytów |
| `backend/nexus/platnosci/grupy.py`, `models/grupy.py` | członkostwo i role — `nexus-identity` (organizacje Business); miejsca, konto rozliczeniowe i dziedziczenie planu wygasają | wygasić |
| `backend/nexus/oidc/usluga.py` (`wymagaj_uslugi`, `OdmowaUslugi`) | biblioteki `require_service`, problem `wymagany-premium` | zastąpić; pole `kod: "wymagana_usluga_nexus"` utrzymane w problemie jako alias przez 2 wydania Nexus One (krok „Migracja oświadczeń bez zrywania Nexus One”) |
| `GET /api/nexus-one/uprawnienia` (`api/modules/nexus_one.py` w. 46–67) | `GET /api/billing/v1/entitlements/me` | utrzymać jako adapter do czasu wydania Nexus One na nowej trasie |
| `api/files.py` `zajete_miejsce`, `_blokada_przestrzeni` | `usage_counters` + `limit_reservations` | zastąpić |
| `skrzynki/uslugi.py` `powod_odmowy`, `limit_planu` | `nexus-mail` + rezerwacja `mail.mailboxes` | przechodzi do `nexus-mail`, sprawdzenie przez bibliotekę |
| `chmura_konta.py` warunek `synchronizacja` | `nexus-cloud` | wygasić warunek (konto Nextcloud dla każdego Free), kwota z `storage.bytes` |
| `api/auth.py` `POST /api/auth/gosc`, `GOSC_*`; `usuwanie_konta.py` `_wygasle_konta_probne` | `nexus-identity` `POST /api/identity/v1/trial-accounts` (`tozsamosc`) do czasu decyzji „Czy usunąć konto próbne bez rejestracji (`/wyprobuj`)”; potem wygasić | wygasić po decyzji („Konto próbne bez AI, bez skrzynki i bez Nexus One”) |
| — | trasy `/api/billing/v1/entitlements/*` i `/api/billing/v1/internal/entitlements/*`, rezerwacje limitów, liczniki, zdarzenie, biblioteki, testy kontraktowe, przypadki „Free bez AI” | zbudować od nowa |

### 2.15 Bezpieczeństwo i limity

| Zasada | Ustalenie |
|---|---|
| Źródło prawdy | uprawnienia rozstrzyga serwer z danych `nexus-billing`; nigdy dane przysłane przez klienta (zasada istniejąca, `uprawnienia.py` w. 3) |
| Usługi Premium | każda sprawdza uprawnienie po stronie serwera; token z zakresem Premium bez potwierdzenia migawki nie wystarcza |
| Trasy usług | wyłącznie token usługi (`client_credentials` + `private_key_jwt`, `docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”) z zakresem `nexus.billing.internal` i `client_id` z listy grupy tras (2.6.4); trasy `/internal/` nie wystawione przez Caddy na zewnątrz |
| Izolacja | `/me` zwraca tylko migawkę właściciela tokenu; `/{sub}` tylko tokenom usług; brak wyliczania kont |
| Nadpisania operatora | tylko grupa „operator” (`nexus-platform-service`, `nexus-billing-service` dla `nexus-billing-cli`); każde w `audit_log` (temat „Bezpieczeństwo i RODO ekosystemu Nexus”), z `reason` i opcjonalnym `expires_at` |
| Odporność | rezerwacje idempotentne (`Idempotency-Key`), wygasają po `ttl_s` (pętla w `danaco-nexus-billing-webhooks` co minutę, obok wygaszania rezerwacji kredytów części „Płatności, kredyty i rozliczenia”); liczniki odrzucają pomiar starszy niż zapisany (wzorzec `Subskrypcja.zdarzenie_at`, `platnosci/model.py` w. 71–73) |
| Awaria `nexus-billing` widziana z identity | migawka nie starsza niż 24 h — jej wartości; starsza albo brak — `nexus_plan=free`, a `nexus_active` z danych konta identity (`status`, `kind`, adres potwierdzony; `docs/architecture/identity.md`, rozdział „Skąd identity bierze plan i preferencje oraz jak je odświeża”) — wartość `false` odcięłaby Free od Nexus One |
| Ograniczenie żądań | `/me*`: 60/min na konto (429 `zbyt-wiele-zadan`, `limit_scope=account`); `lookups`: tylko `nexus-identity-service` i migracje |
| Prywatność | migawka nie zawiera danych płatniczych ani kwot |

### 2.16 Plany obecnych kont (bez mapowania; `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”)

Produkcja nie ma płacących klientów (0 subskrypcji Stripe), więc plany nie są mapowane:

| Dziś | `nexus_plan` | `nexus_active` | `nexus_tier` | `state` | Uwagi |
|---|---|---|---|---|---|
| konto klienta z dowolnym planem i stanem (`brak`, `probna`, `aktywna`, `anulowana`, `niepelna`) | `free` | `true` (konto potwierdzone) | `free` | `free` | limity Free; pliki ponad limit Free tylko do odczytu z propozycją planu |
| `probny` — konto próbne gościa (`api/auth.py` w. 497–500) | `free` | `false` | `free` | `trial_account` | `accounts.kind='trial'`; w Nexus 2.0 bez AI, `/wyprobuj` prowadzi do rejestracji Free (decyzje „Konto próbne bez AI, bez skrzynki i bez Nexus One” i „Czy usunąć konto próbne bez rejestracji (`/wyprobuj`)”) |
| `bez_limitu` (konto właściciela, `plany.py` w. 177–190) | `premium` | `true` | `internal_unlimited` | `plan_active` | subskrypcja `source='operator'` (sprawa „Konto właściciela instalacji” części „Płatności, kredyty i rozliczenia”), poza sprzedażą |

## 4. Rozwiązanie — Model uprawnień Free/Premium

1. **Jeden model, dwa poziomy.** Free = Nexus Home + 10 aplikacji (Mail, One, Cloud, Photos, Calendar z Notes, Contacts, Password, Wallet, Chat, Search) bez AI. Premium = Free + 9 usług (Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents). Plan handlowy (`nexus_tier`) zmienia tylko wartości limitów w Premium; liczby limitów żyją wyłącznie w `nexus-billing/apps/api/src/nexus_billing/entitlements/catalog/tiers.yaml`.
2. **Usługa uprawnień w `nexus-billing`** (moduł `entitlements`): tam jest stan subskrypcji, miejsc i kredytów; jedna baza (PostgreSQL 18), jeden łańcuch migracji i jedna tabela `event_outbox` z częścią płatności (`platnosci`); `nexus-identity` jest klientem przy wydawaniu tokenów.
3. **Token:** `nexus_plan` ∈ {`free`,`standard`,`premium`} (poziom planu z załącznika „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”, także w okresie łaski), `nexus_active` = konto potwierdzone i plan obowiązuje (Free też `true`; konto próbne `kind='trial'` i niepotwierdzone `false`), `nexus_tier`, `nexus_org`, `nexus_ent_v`. Stan opłacenia tylko w API. Zakresy Premium trafiają do tokenu tylko przy `nexus_plan=premium`, liczone przy każdym odświeżeniu. Tokeny dostępu 15 min zostają.
4. **API:** dla konta `/api/billing/v1/entitlements/me`, `/me/services/{service}`, `/me/check`, `/me/limits`, `/me/usage`, `/catalog`; dla usług `GET /api/billing/v1/entitlements/{sub}` oraz `/api/billing/v1/internal/entitlements/…`: `lookups`, rezerwacje limitów, pomiary i przyrosty zużycia, nadpisania operatora; zakres `nexus.billing.internal` z listą klientów na grupę tras. Stan organizacji — trasa `org-subscriptions` z `platnosci`.
5. **Biblioteki** `nexus-entitlements` (Python 3.12) i `@nexus/entitlements` (TypeScript, Node 26.8.2) z pamięcią podręczną (60 s), unieważnianiem po `billing.entitlements.changed` (jeden schemat: `sub`, `plan`, `active`, `tier`, `org_id`, `version`, `state`, `paid_state`, `source`, `services`, `limits`, `previous`, `changed_features`, `reason`, `effective_at`) i ustalonym zachowaniem przy awarii.
6. **Egzekwowanie** w trzech warstwach (token, API, usługa docelowa); kolejność 401 — 403 — 402 — 404 — limit; typy wiążące: `wymagane-logowanie` 401, `brak-uprawnien` 403, `wymagana-zgoda` 403, `wymagany-premium` 402, `brak-kredytow` 402, `limit-planu` 429, `zbyt-wiele-zadan` 429, `konflikt` 409.
7. **Free bez AI z konstrukcji:** brak zakresów Premium w tokenie Free, wymiana tokenu odrzucana dla Free, usługi Premium i rezerwacja kredytów odrzucają 402 `wymagany-premium`, powłoka nie pobiera kodu Premium (punkty w `extensions/premium.json` + działania `extensions.json`, warunek `plan=premium ∧ active ∧ service ∈ services`), backend Free nie wywołuje modeli, kontrola jakości z jedną listą `free-bez-ai.json` i scenariusz E2E. Konto próbne (`kind=trial`) traci AI.
8. **Nexus One w Free:** dostęp przy `nexus_active=true`; asystent warunkowany `nexus_plan=premium`; nowe znaczenie oświadczeń dopiero po wydaniu Nexus One z tym warunkiem.
9. **Organizacje Business:** jedna organizacja na zweryfikowaną domenę, wyłącznie konta z własnym planem Business, role `owner`/`admin`/`member` (projekcja `org_roles`), wspólne usługi (dysk, czat, przestrzeń `team`, agenci), SSO z `docs/architecture/identity.md`; bez miejsc i dziedziczenia planu.
10. **Liczniki:** jeden licznik miejsca `storage.bytes` ze składowymi (cloud, mail w planach płatnych, pliki agenta, bilety); w Free osobne liczniki `mail.bytes` i `wallet.files_bytes`; urządzenia w `nexus-identity`, skrzynki w `nexus-mail`; jedna tabela `usage_counters`, twarde limity przez `limit_reservations`; liczba prac Agenta w trakcie nie jest limitem planu.
11. **Wdrożenie:** 35,5 osobodnia (kroki od „Katalog cech” do „Wydanie”, krok 3 jako „Silnik migawki dla stanów konta i subskrypcji” i „Silnik migawki dla organizacji Business”) bez pracy liczonej w planach `tozsamosc`, części „Płatności, kredyty i rozliczenia” i `platforma` części „Potok repozytoriów i wydań, budowa główna”, migracja oświadczeń dwuetapowa bez zrywania Nexus One, testy kontraktowe uprawnień w każdym z 25 repozytoriów.

---

## 5. Rejestr decyzji i sprawy do decyzji właściciela

### 5.1 Decyzje przyjęte w zadaniu

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| Decyzja 1 | Usługa uprawnień w `nexus-billing`, nie w `nexus-identity` | rozdz. 2.2; rozstrzygnięcie wiążące 7 | tak (moduł wydzielalny) |
| D2 | `nexus_active` = konto potwierdzone, nie próbne, plan obowiązuje (Free i Standard `true`); niezmiennik `plan=premium ⇒ active=true` | `docs/architecture/overview.md`, załącznik „Tokeny użytkownika i oświadczenia planu”; zlecenie stawia Nexus One w Free; slot Agenta (`docs/architecture/home.md` rozdz. 2.7.2, `docs/architecture/design.md` rozdz. 2.4.3.1) widoczny w każdym planie z AI | tak |
| Decyzja 3 | Dodatkowe oświadczenie `nexus_ent_v` (wersja migawki) | spójność pamięci podręcznej aplikacji z tokenem; przyjęte w `docs/architecture/overview.md` | tak |
| Decyzja 4 | Zakresy Premium = zgoda ∩ plan, liczone przy każdym odświeżeniu | zakup bez ponownej autoryzacji, utrata bez czekania na wygaśnięcie refresh (30 dni); zgodne z `docs/architecture/identity.md`, rozdział „Oświadczenia i zakresy — mechanika wydawania” | tak |
| Decyzja 5 | Konto próbne bez AI, bez skrzynki i bez Nexus One; `/wyprobuj` w Nexus 2.0 prowadzi do rejestracji Free; trasa kont próbnych wygasa po decyzji „Czy usunąć konto próbne bez rejestracji (`/wyprobuj`)” | wymaganie „brak ścieżki, w której Free uruchamia AI”; okresu próbnego planów nie ma (decyzja właściciela 04.10.2026) | tak — wymaga potwierdzenia właściciela (decyzja „Czy usunąć konto próbne bez rejestracji (`/wyprobuj`)”) |
| Decyzja 6 | Typy problemów według rozstrzygnięcia wiążącego 8 (`wymagany-premium` 402, `limit-planu` 429, `zbyt-wiele-zadan` 429, `wymagane-logowanie` 401, `brak-uprawnien` 403, `wymagana-zgoda` 403, `brak-kredytow` 402, `konflikt` 409), pozostałe z katalogu `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”; 413 `za-duze` tylko dla limitu technicznego | rozstrzygnięcie wiążące; ujednolicenie trzech obecnych kształtów | tak |
| Decyzja 7 | Skrzynka Free dostępna przy `nexus_active=true` (adres potwierdzony), z limitem wysyłki konta młodego | zlecenie (1 skrzynka) a ochrona domeny (`uprawnienia.py` w. 162–166) | tak |
| Decyzja 8 | Organizacje Business (jedna na domenę) w `nexus-identity`; w `nexus-billing` tylko projekcja `org_roles` | SSO i role są tożsamością; plan płaci każde konto osobno (decyzja właściciela 04.10.2026) | tak |
| Decyzja 9 | Zakresy Nexus One: `nexus.one` + wąskie `nexus.one.sync`, `nexus.one.policy`; aliasy `nexus.sync`, `nexus.browser_policy`, `nexus.assistant` przez min. 180 dni (do wygaszenia ostatniej wersji Nexus One, która ich żąda) | `docs/architecture/overview.md`, załącznik „Tokeny użytkownika i oświadczenia planu” | tak |
| Decyzja 10 | Plan `bez_limitu` zastępowany nadpisaniami operatora lub planem `internal` (rozstrzyga temat „Cennik i lejek”, sprawa „Konto właściciela instalacji” części „Płatności, kredyty i rozliczenia”) | plan wewnętrzny nie powinien być kodem handlowym | tak |
| Decyzja 11 | Przestrzeń tras uprawnień: konto `/api/billing/v1/entitlements/...`, odczyt dla usług `GET /api/billing/v1/entitlements/{sub}`, pozostałe trasy usług `/api/billing/v1/internal/entitlements/...`; stan organizacji z trasy `org-subscriptions` części „Płatności, kredyty i rozliczenia” | rozstrzygnięcia wiążące 6 i 7 | tak |
| Decyzja 12 | Jedna lista tabel (rozdz. 2.11): `plans` z `level`, `sort_order`, `limits` z `tiers.yaml`, `org_roles`, `limit_reservations`, `usage_counters`, `event_outbox` | nazwa tabeli wychodzącej według rozstrzygnięcia wiążącego 2 | tak (przed pierwszym wydaniem) |
| Decyzja 13 | Rodzaj konta próbnego: `trial` (`accounts.kind`) w całym fundamencie | `nexus-identity` jest właścicielem tabeli `accounts` (`docs/architecture/identity.md`, rozdział „Model danych (baza `nexus_identity`)”) | tak |
| Decyzja 14 | Punkty rozszerzeń: plik `extensions/premium.json` w aplikacji Free (rozstrzygnięcie wiążące 16) i `extensions.json` w usłudze Premium (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”) | jeden kontrakt dla aplikacji, powłoki i budowy głównej | tak |
| Decyzja 15 | Jeden zakres wewnętrzny `nexus.billing.internal` z listą klientów na grupę tras zamiast osobnych zakresów | rozstrzygnięcie wiążące 9; zachowany rozdział odczyt / rezerwacje / pomiary / operator (2.6.4) | tak |
| Decyzja 16 | Liczby limitów wyłącznie w `entitlements/catalog/tiers.yaml`; `catalog/cennik.json` bez limitów | `docs/architecture/overview.md`; jedno miejsce zapisu każdej liczby | tak |
| Decyzja 17 | Plan nie limituje liczby prac Agenta w trakcie (decyzja właściciela 04.10.2026); jedynym ograniczeniem pracy jest zakres kredytów okresu | prostsza oferta; przebiegi i zadania startują od razu, bez kolejki — pojemność serwera według `docs/architecture/agent-nexus.md` rozdz. 8.3 | tak |
| Decyzja 18 | Kody planów i wartości `tiers.yaml` według `docs/architecture/overview.md`, załącznika „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” (`free`, `standard`, `premium`, `professional`, `business`, `ultra`, `internal_unlimited`) | decyzja właściciela 04.10.2026 | tak |

### 5.2 Sprawy do decyzji właściciela

| Nr | Sprawa | Rekomendacja |
|---|---|---|
| Sprawa 1 | Czy usunąć konto próbne bez rejestracji (`/wyprobuj`) w Nexus 2.0 | tak: rejestracja Free jest bezpłatna i natychmiastowa (okresu próbnego planów nie ma) |
| Sprawa 2 | Limit poczty w Free | **rozstrzygnięte 04.10.2026:** w Free osobny limit poczty 50 MB z załącznikami; w planach płatnych poczta w miejscu planu |
| Sprawa 3 | Liczba urządzeń Free / Premium | 5 / 10 |
| Sprawa 4 | Limity wysyłki poczty Free i domeny własne w Premium | 100/dobę (konto < 14 dni: 20); domeny własne w Premium |
| Sprawa 5 | Synchronizacja chmury z komputerem w Free | tak (bez wersji plików) |
| Sprawa 6 | Limity Calendar, Contacts, Password (współdzielenie), Chat, Search | wartości z rozdz. 2.3.1 |
| Sprawa 7 | Limity Memory, Workspace, Studio, Video, Audio | ustalić w temacie „Cennik i lejek” razem z kredytami |
| Sprawa 8 | Organizacja `business` bez Premium (samo SSO i zasady) | tak, jako ścieżka sprzedaży do firm |
| Sprawa 9 | Nexus One dostępny w Free (zmiana decyzji z 30.09 zapisanej w `oidc/roszczenia.py` w. 3–5; decyzja właściciela 2 w `docs/architecture/overview.md`) | wpuścić konta Free (zgodnie ze zleceniem); konto próbne bez Nexus One; blokuje etap B kroku „Migracja oświadczeń bez zrywania Nexus One” |

---

## 6. Styki

| Z kim | Oddaję | Oczekuję |
|---|---|---|
| `tozsamosc` (`docs/architecture/identity.md`) | semantyka oświadczeń 2.4 (`nexus_active` = konto potwierdzone i plan obowiązuje), reguła zakresów `allowed_scopes` z przypadkami `claims.json` (krok „Reguła zakresów i przypadki oświadczeń dla `nexus-identity`”), trasa `GET /api/billing/v1/entitlements/{sub}`, zachowanie przy awarii billing (2.15), `nexus_ent_v`, rezerwacja i pomiar `home.devices` (krok „Rezerwacja `home.devices` w `nexus-identity`”) | wpięcie oświadczeń i zakresów w kroku „Oświadczenia planu” planu tożsamości, klienci usług z tabeli 2.6.4, zdarzenia `identity.account.*` (z `kind`, `email_verified`; `identity.account.deleted` jako żądanie i `identity.account.purged`) i `identity.organization.membership_changed`, trasa potwierdzeń `receipts/billing`, organizacje i SSO (krok „Organizacje Business i SSO organizacji” planu tożsamości), rejestr urządzeń z wywołaniem rezerwacji (krok „Tokeny aplikacji natywnych” planu tożsamości) |
| część „Płatności, kredyty i rozliczenia” | silnik uprawnień, moduły `entitlements/` z `catalog/tiers.yaml`, modele tabel 2.11 do łańcucha migracji, jeden schemat `billing.entitlements.changed`, przestrzeń tras uprawnień 2.6, lista klientów 2.6.4 | `subscriptions` z `paid_state` (krok „Subskrypcje”), `plans` z kolumnami `level`/`sort_order`/`limits`/`upgrade_to`, `org_roles` (krok „Organizacje Business”), `event_outbox` (krok „Zdarzenia, integracja z `entitlements` i usuwanie konta”), `idempotency_requests`, migracja w kroku „Model danych i trasy importu”, plik dla witryny z limitami z `tiers.yaml` (krok „Katalog”), potwierdzenie usunięcia za cały składnik |
| `design` (`docs/architecture/design.md`) | kontrakt banerów 2.8.3 (typy `wymagany-premium`, `limit-planu`), warunek slotu 2.8.4 (`plan = premium` i `active` i usługa w `services`) | komponenty React i Lit, slot i panel wyników |
| `home` (`docs/architecture/home.md`) | `/me`, `/me/usage` do panelu planu, przestrzeni i urządzeń; `paid_state` do banerów anulowania i zaległości; `upgrade_to` do banerów propozycji planu; ekran listy urządzeń jako cel 429 `limit-planu` dla `home.devices` | ekrany planu (miesiąc albo rok, kwota z VAT), zużycia, organizacji Business (z `nexus-identity`) i urządzeń; `GET /api/home/v1/shell/context`; punkt `home.dashboard.agent` widoczny w planach z AI |
| `platforma`, część „Usługi serwera, środowiska, izolacja, panel operatora” (`docs/architecture/platform.md`) | wymagania: baza `nexus_billing` (PostgreSQL 18), jednostki `danaco-nexus-billing` i `-webhooks`, trasy `/internal/` niepublikowane | środowiska, panel operatora z RBAC dla nadpisań (klient `nexus-platform-service`) |
| `platforma`, część „Potok repozytoriów i wydań, budowa główna” (potok) | zadania CI `entitlements-contract` i `free-no-ai-e2e`, przypadki kontraktowe | szablon kontroli jakości z kontrolą zależności według `nexus-platform/contracts/free-bez-ai.json`, włączenie zadań do kontroli jakości 25 repozytoriów, rejestr pakietów, `wersje-narzedzi.toml` (Python 3.12.14, Node 26.8.2, PostgreSQL 18) |
| `docs/architecture/overview.md` (kontrakty wspólne) | semantyka oświadczeń i zakresów (załącznik „Tokeny użytkownika i oświadczenia planu”), lista klientów tras `nexus-billing` (załącznik „Uwierzytelnianie między usługami”), schemat `billing.entitlements.changed` (załącznik „Katalog zdarzeń fundamentu”) | katalog `problemy.json` (załącznik „Katalog typów błędów (RFC 9457)”), konwencje załączników „Konwencje API” i „Koperta zdarzeń i publikacja” |
| temat „Wspólne dane i synchronizacja” (`docs/adr/0004-shared-data-and-sync.md`) | definicja metryki `storage.bytes` i składowych | transport zdarzeń, uzgodnienie zajętości magazynów |
| temat „Cennik i lejek” (`docs/adr/0014-pricing-and-funnel.md`) | mapowanie 2.16, katalog cech bez cen, klucze i struktura `tiers.yaml`, odbiór zdarzeń `<id>.premium_extension.*` w grupie `billing.funnel` | treść oferty z załącznika „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”, teksty banerów propozycji planu |
| `one` (`docs/architecture/one.md`) | 2.8.5: warunek asystenta `nexus_plan=="premium"`, etykieta z `nexus_tier`, zakresy `nexus.one*` z aliasami | wydanie Nexus One przed etapem B kroku „Migracja oświadczeń bez zrywania Nexus One” |
| aplikacje Free | biblioteki, middleware, `extensions/premium.json`, przypadki kontraktowe | wpięcie w każdej aplikacji, pomiary zajętości (Cloud, Mail), przyrosty (Mail, Search), zdarzenia `<id>.premium_extension.*` |
| usługi Premium | `require_service`, problem `wymagany-premium`, limity w migawce | odrzucanie tokenów Free po stronie serwera, `extensions.json`, zgody dostępu agenta (temat „Pamięć agenta między aplikacjami (Nexus Memory)”, 403 `wymagana-zgoda`), rezerwacje kredytów według części „Płatności, kredyty i rozliczenia” rozdz. 4 |
| temat „Powiadomienia w ekosystemie Nexus” (`docs/adr/0007-notifications.md`) | `billing.usage.threshold_reached`, `billing.entitlements.changed` | powiadomienia i kanał do wymuszenia odświeżenia tokenu w przeglądarce |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

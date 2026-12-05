<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0003-billing-and-payments.md -->
<!-- Responsibility:   Documents 0003-billing-and-payments.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Rozliczenia i płatności

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków migracji, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Temat | Rozliczenia i płatności |
| Warstwa | fundament |
| Składnik | `platnosci` (identyfikator techniczny `billing`), repozytorium `nexus-home/kod/plany-i-platnosci` |
| Zakres | Stripe przez REST (`KlientStripe`), subskrypcje miesięczne i roczne, kredyty jako jednostka pracy Agenta Nexus, doładowania, faktury, organizacje Business (bez miejsc), webhooki i ponawianie, VAT, Nexus Wallet jako widok klienta, przeniesienie `backend/nexus/platnosci` do `nexus-billing` |
| Podstawa | `docs/architecture/product-vision.md`; rozstrzygnięcia wiążące 2026-10-04 (`docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”); `docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia” (rozdziały „Rola, zakres Free/Premium i ochrona danych”, „Architektura”, „Kontrakt kredytów dla usług Premium (rezerwacja, obciążenie, idempotencja, limity w trakcie)”, „Styk z Nexus Wallet”) i część „Model uprawnień Free/Premium”; plan wykonawczy `billing` (poza repozytorium), część „Płatności, kredyty i rozliczenia”; `docs/architecture/overview.md`, rozdział „Uprawnienia Free/Premium, płatności i kredyty”; `docs/architecture/ecosystem-structure.md`, rozdziały o ofercie Premium i decyzjach właściciela dotyczących struktury i oferty; `docs/architecture/wallet.md`; (migracja z Nexusa 1.0 – poza planem 2.0) rozdziały o stanie wyjściowym i inwentarzu migracji; plan wykonawczy `overview` (poza repozytorium), rozdział „Ścieżka krytyczna”; odczyt kodu Nexus AI `main` `1166b63a` (`backend/nexus/platnosci/*.py`, 6 949 wierszy w 17 plikach) |
| Data | 2026-10-04 |
| Stan | rozwiązanie do wdrożenia; sprawy do decyzji właściciela w rozdziale „Sprawy do decyzji właściciela” |

Dokument jest rozwiązaniem tematu „Rozliczenia i płatności”: zbiera decyzje, interfejsy, model danych i kroki w jedną całość gotową do wykonania. Pełne tabele tras, zdarzeń i kolumn są w `docs/architecture/billing.md` (część „Płatności, kredyty i rozliczenia”) — tutaj są w wersji wiążącej, a tam, gdzie to rozwiązanie domyka luki albo usuwa niezgodności między dokumentami, zmiana jest oznaczona **„zmiana w tym rozwiązaniu”** i naniesiona w pliku źródłowym (rozdział „Poprawki do innych dokumentów”).

## Spis treści

1. Rozwiązanie w skrócie
2. Stan wyjściowy (fakty z kodu)
3. Decyzje projektowe
4. Architektura i procesy
5. `KlientStripe` — dostęp do Stripe przez REST
6. Katalog i plany
7. Subskrypcje i okresy rozliczenia
8. Kredyty, rezerwacje i doładowania
9. Faktury, zwroty i VAT
10. Organizacje Business (bez miejsc)
11. Webhooki, ponawianie i uzgadnianie ze Stripe
12. Nexus Wallet jako widok klienta
13. Interfejsy i model danych (wersja wiążąca)
14. Sprawy do decyzji właściciela
15. Poprawki do innych dokumentów
16. Przeniesienie `backend/nexus/platnosci` do `nexus-billing`
17. Wpływ na aplikacje i usługi
18. Kroki wdrożenia, kryteria i nakład
19. Ryzyka

---

## 1. Rozwiązanie w skrócie

1. **Jedno miejsce pieniędzy.** `nexus-billing` (Python 3.12, FastAPI, PostgreSQL `nexus_billing`) jest jedynym posiadaczem klucza Stripe i jedynym źródłem planu, subskrypcji, faktur, księgi kredytów i uprawnień Free/Premium (moduł `entitlements` z rozstrzygnięcia „Model uprawnień Free/Premium” w tym samym repozytorium i bazie).
2. **Stripe przez REST bez biblioteki `stripe`.** Przenosimy działający `KlientStripe` (protokół) i `KlientHttpStripe` (`httpx`) z Nexus AI, dopisujemy 9 metod, przypinamy `Stripe-Version`, ponawiamy bezpieczne wywołania i każde `POST` wysyłamy z `Idempotency-Key`.
3. **Plany według decyzji właściciela 04.10.2026** (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”). Plan (`nexus_tier`) wyznacza limity z `tiers.yaml` i zakres pracy Agenta. Sprzedajemy pięć planów płatnych: `standard` (8,50 zł), `premium` (89 zł), `professional` (249 zł), `business` (449 zł), `ultra` (889 zł) — ceny netto + 23% VAT, miesięcznie albo rocznie (12 miesięcy w cenie 11); `internal_unlimited` poza sprzedażą.
4. **Bez okresu próbnego** w każdym planie (decyzja właściciela 04.10.2026); karta przy zakupie, kwota z VAT pokazana przed zapłatą.
5. **Kredyt = jednostka pracy Agenta Nexus.** Każda płatna praca (przebieg, zadanie, narzędzie, szybka akcja, synteza i rozpoznawanie mowy) najpierw rezerwuje kredyty w `nexus-billing`, potem obciąża idempotentnie. Koszt liczy wyłącznie `nexus-billing` z jednego przelicznika. Klient nie widzi liczby kredytów, tylko pasek udziału zużycia.
6. **Doładowania** (przedłużenie dostępu) wyłącznie kwotami z `cennik.json` (20/50/100/150/200 zł, 30 kredytów za 1 zł), Checkout `mode=payment`, tylko w planach z AI.
7. **Faktury wystawia Stripe**; `nexus-billing` trzyma kopię (`invoices`, `tax_minor`) oraz — **zmiana w tym rozwiązaniu** — noty korygujące i zwroty (`credit_notes`). VAT: ceny netto + 23 % (decyzja właściciela 04.10.2026, tryb `exclusive_fixed`); OSS i KSeF według decyzji w sprawie „KSeF”; kod obsługuje cztery tryby bez przebudowy.
8. **Organizacje Business:** organizacja i członkostwo w `nexus-identity` (jedna na domenę), zaproszenia w `nexus-workspace`; każde konto płaci własny plan Business — `nexus-billing` nie sprzedaje miejsc i nie ma wspólnej puli kredytów.
9. **Webhooki** przyjmuje osobny proces `danaco-nexus-billing-webhooks` (port 9232): podpis przed parsowaniem, zapis do `stripe_events`, przetwarzanie z ponawianiem (8 prób, przerwy do 12 h) i — **zmiana w tym rozwiązaniu** — uzupełnianie luk z `GET /v1/events` oraz dobowe uzgadnianie subskrypcji ze Stripe.
10. **Nexus Wallet** tylko czyta (`GET /api/billing/v1/...`); wszystkie zapisy (zakup, zmiana planu, karta, rezygnacja, doładowanie) robi ekran „Plan i płatności” w Nexus Home (`<adres Home>/billing`).
11. **Most przejściowy (zmiana w tym rozwiązaniu).** Od okna przełączenia tożsamości, płatności i profilu Home (dzień 103) do przeniesienia rozmów do Agenta Nexus (okno przełączenia chmury, AI, stron i witryny, dzień 155,5) monolit Nexus AI rozlicza pracę agenta już przez `nexus-billing` (rezerwacje i obciążenia), a nie we własnych tabelach — inaczej dwie księgi rozjechałyby się na 66 dni.

## 2. Stan wyjściowy (fakty z kodu)

Odczyt `backend/nexus/platnosci` w kodzie Nexusa AI 1.0 (`main` `1166b63a`). Szczegóły z numerami wierszy: `docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Architektura”.

| Obszar | Stan dziś | Co zostaje | Co jest słabe |
|---|---|---|---|
| Klient Stripe | `klient.py` (258 w.): protokół `KlientStripe` z 13 metodami, `KlientHttpStripe` na `httpx`, kodowanie formularza `koduj_formularz`, opcjonalny `Stripe-Version` (`konfiguracja.wersja_api`, domyślnie pusty), `Idempotency-Key` tylko gdy wywołujący poda | protokół, kodowanie, mapowanie błędów (`card_error` dla klienta, reszta ogólnie) | brak ponawiania przy 429/5xx; brak metod: anulowanie subskrypcji, usunięcie klienta, metody płatności, cena, faktura, noty, lista zdarzeń; wersja API zależna od konta |
| Plany | `plany.py`: `osobisty`, `pro`, `zespol`, wewnętrzny `bez_limitu`; ceny w `DANACO_NEXUS_2_BILLING_AMOUNTS`/`DANACO_NEXUS_2_BILLING_PRICES`; witryna ma osobny `cennik.json` | — | dwa źródła liczb (na przykład zadania naraz 4/8/8 w kodzie, 1/4/8 na witrynie; `zespol` wobec `grupa`) |
| Okres próbny | tryb planu `osobisty`: 7 dni, 300 kredytów, karta od razu (`payment_method_collection=always`, `uslugi.py:537–541`), raz na konto i klienta Stripe | mechanizm `trial_period_days` | nie chroni przed nowym kontem z tą samą kartą |
| Kredyty | `kredyty.py` (475 w.): saldo `platnosci_kredyty`, księga `platnosci_kredyty_ruchy`, przelicznik 1/1000 żetonów wejścia, 5/1000 wyjścia, `KOSZT_NARZEDZI` (14 pozycji); obciążenie po przebiegu w `runner.py`; strażnik trwających przebiegów w pamięci procesu | księga, przelicznik, idempotencja przydziałów ze Stripe (`klucz_stripe`) | brak rezerwacji (audyt 06: moduły Obrazy/Tłumacz/Wycinanie bez obciążenia — nr 57, szybka akcja obciążana po fakcie — nr 59, podwójne naliczanie narzędzi po wznowieniu — nr 40, wyścig pierwszego przydziału) |
| Odnowienie | `przydziel_z_planu` dopisuje pełny przydział okresu do salda (kredyty kumulują się bez wygasania) | zachowanie dla obecnych klientów | brak górnej granicy salda (sprawa „Kumulacja kredytów z planu”) |
| Doładowania | 20/50/100/150/200 zł, `KREDYTY_ZA_ZLOTOWKE = 30` (`kredyty.py:449–464`), Checkout `mode=payment` | kwoty i przelicznik | kwoty w kodzie, nie w cenniku |
| Grupa | `grupy.py` (520 w.): Grupa, członkowie, zaproszenia, konto rozliczeniowe założyciela, miejsca 2–20 jako ilość ceny `miejsca:<okres>` | miejsca i konto rozliczeniowe | członkostwo i zaproszenia w module płatności |
| Webhooki | `zdarzenia.py` (739 w.): 9 typów, dziennik `platnosci_zdarzenia`, przerwy 1/5/15/60/180/360/720 min, 8 prób; podpis HMAC-SHA256 z oknem 300 s (`podpis.py`) | dziennik, przejęcie atomowe, kolejność po `zdarzenie_at` | jeden sekret webhooka (rotacja z przerwą), brak uzupełniania utraconych zdarzeń |
| Faktury i VAT | Stripe wystawia faktury, kopia w `platnosci_faktury`; Checkout zbiera NIP i adres (`tax_id_collection`, `billing_address_collection=required`, `uslugi.py:376–377`); brak `automatic_tax` | kopia faktur | brak not korygujących i zwrotów; status VAT spółki NIEZNANY |
| Powiadomienia | `powiadomienia.py` (907 w.) wysyła wiadomości o płatnościach | szablony treści | wysyłka poczty z modułu płatności zamiast wspólnego centrum powiadomień |
| Dane produkcji (inwentarz migracji) | 0 klientów i 0 subskrypcji Stripe, 0 faktur, 0 Grup; salda 2 kont istniejących i właściciela instalacji; 78 sald i 21 subskrypcji osieroconych | — | — |

## 3. Decyzje projektowe

| Nr | Decyzja | Uzasadnienie | Odrzucone |
|---|---|---|---|
| Decyzja 1 | Jedno repozytorium `nexus-billing`, jedna baza `nexus_billing` dla płatności i modułu `entitlements` (rozstrzygnięcie „Model uprawnień Free/Premium”) | rezerwacja kredytów w jednej transakcji; jeden stan planu dla tokenu i API | billing jako biblioteka w każdej usłudze (wiele kopii klucza i księgi); osobna usługa uprawnień (dwie bazy, rozjazd) |
| D2 | Stripe przez REST (`httpx`) z protokołem `KlientStripe`; bez biblioteki `stripe` | kod działa produkcyjnie; atrapa protokołu w testach; pełna kontrola wersji API i ponawiania; jeden zależny pakiet mniej w łańcuchu dostaw | oficjalna biblioteka — możliwa później jako druga implementacja protokołu, bez zmiany reszty kodu |
| Decyzja 3 | `Stripe-Version` przypięty w `config.py` (`DANACO_NEXUS_2_BILLING_STRIPE_API_VERSION`), ten sam przy nagrywaniu zdarzeń testowych i w ustawieniu punktu webhooka | kształt obiektów (`parent.subscription_details`, `promotion.coupon`) nie zmienia się po aktualizacji konta Stripe | wersja domyślna konta (dziś) |
| Decyzja 4 | `cennik.json` w `nexus-billing/config/catalog/` jako jedyne źródło cen; liczby limitów tylko w `entitlements/catalog/tiers.yaml`; witryna, Nexus Home i Wallet biorą cennik z artefaktu albo z `GET /api/billing/v1/catalog`; cena Stripe sprawdzana przy starcie | każda liczba ma jedno miejsce zapisu; rozjazd ze Stripe wyłącza sprzedaż planu i zapala `ready` | ceny w zmiennych środowiska; dwa pliki z kontrolą jakości porównującą |
| Decyzja 5 | Plany według `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”: sprzedawane `standard`, `premium`, `professional`, `business`, `ultra`; poza sprzedażą `internal_unlimited`; `free` bez subskrypcji | decyzja właściciela 04.10.2026 | plany Premium i Premium dla grupy (wycofane) |
| Decyzja 6 | Bez okresu próbnego; ceny netto + 23 % VAT; okres miesięczny albo roczny (11 × miesiąc) | decyzja właściciela 04.10.2026 | okres próbny raz na kartę (wycofany) |
| Decyzja 7 | Kredyty z rezerwacją przed pracą i obciążeniem idempotentnym (kontrakt `docs/architecture/billing.md`, rozdział „Kontrakt kredytów dla usług Premium (rezerwacja, obciążenie, idempotencja, limity w trakcie)”); bez limitu prac w trakcie (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) | usuwa błędy audytu 06 nr 40, 57, 59 i wyścig pierwszego przydziału; usługi Premium nie liczą salda | obciążenie po fakcie (dziś) |
| Decyzja 8 | Koszt liczy `nexus-billing` z raportu zużycia: żetony, wywołania narzędzi oraz — **zmiana w tym rozwiązaniu** — jednostki mediów `units` (`audio_s`, `chars`, `machine_s`) | jeden przelicznik dla Agenta, Audio, Video, Studio; zmiana stawek bez wydań usług | kosztorys liczony przez wywołującego |
| Decyzja 9 | Saldo nie schodzi poniżej zera; nadwyżka kosztu w `credit_ledger.unpaid` | zachowanie dzisiejsze dla klienta; miara strat dla raportu marży | dług na koncie |
| Decyzja 10 | Organizacje Business: organizacja w `nexus-identity` (jedna na domenę), zaproszenia w `nexus-workspace`; billing tylko projekcja `org_roles` — bez subskrypcji organizacji i miejsc | rozdział tożsamości od pieniędzy; każde konto płaci za siebie | plan grupowy z miejscami (wycofany) |
| Decyzja 11 | Zdarzenia `billing.*` przez `event_outbox` w transakcji zmiany stanu; wiadomości wysyła centrum powiadomień (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) | zdarzenie nie ginie przy restarcie; jedna droga powiadomień | wysyłka poczty z billing (`powiadomienia.py`) |
| Decyzja 12 | Webhook przyjmowany w osobnym procesie, zapis przed przetworzeniem, odpowiedź 200 po zapisie | Stripe nie czeka na logikę; awaria logiki nie gubi zdarzenia | przetwarzanie w żądaniu webhooka |
| Decyzja 13 | **Zmiana w tym rozwiązaniu:** uzupełnianie luk co 15 min z `GET /v1/events` (okno 72 h) i dobowe uzgadnianie stanu subskrypcji ze Stripe | webhook może nie dojść (awaria Caddy, zła konfiguracja punktu, okno przełączenia tożsamości, płatności i profilu Home); Stripe przechowuje zdarzenia 30 dni | poleganie wyłącznie na ponowieniach Stripe (do 3 dni) |
| Decyzja 14 | Wszystkie ekrany zapisu płatności w `nexus-home/nexus-home-app/apps/home-web/src/features/plan/` (trasa `/billing`); Wallet tylko czyta | jedna ścieżka zapisu, jedno miejsce świeżego uwierzytelnienia | zakup i doładowanie z Wallet |
| Decyzja 15 | Trasy zapisu płatności wymagają świeżego logowania (`auth_time` ≤ 600 s), inaczej `401 wymagane-logowanie` z `reason=reauthentication`, `max_age=600` | ochrona przed przejętą sesją; zgodność z katalogiem błędów (kod `wymagane-logowanie` (`reason=reauthentication`) wycofany) | brak wymogu |
| Decyzja 16 | Sekrety Stripe przez `nexus-platform` `serwer/sekrety.py` i `LoadCredential`; klucz ograniczony `rk_*`; dwa sekrety webhooka do rotacji bez przerwy | naprawa audytu 06 („klucz Stripe zapisywany bez `umask 077`”); brak sekretów w środowisku procesów | `deploy/zapisz-stripe.sh` i `nexus.env` (dziś) |
| Decyzja 17 | Karty wyłącznie w Stripe Checkout i Customer Portal; w bazie Nexusa brak danych karty (marka i 4 cyfry tylko w odpowiedzi API, bez zapisu) | zakres PCI DSS SAQ A | własny formularz karty (Stripe Elements) — SAQ A-EP |
| Decyzja 18 | **Zmiana w tym rozwiązaniu:** most przejściowy — od okna przełączenia tożsamości, płatności i profilu Home do okna przełączenia chmury, AI, stron i witryny monolit Nexus AI rozlicza pracę agenta i modułów przez `nexus-billing` (`nexus-billing-client`) | jedna księga od chwili importu; naprawy audytu 57/59 działają też w monolicie | zamrożenie księgi monolitu i drugi import w oknie przełączenia chmury, AI, stron i witryny (dwie prawdy przez 66 dni, ręczne korekty) |
| Decyzja 19 | Kwoty `*_minor` (`bigint`, grosze) + `currency`; okresy `month`/`year` (import: `miesiac` — `month`, `rok` — `year`) | brak błędów zaokrągleń; nazwy w kodzie po angielsku | kwoty w złotych z przecinkiem |

## 4. Architektura i procesy

```mermaid
flowchart LR
  subgraph Klient
    HOME["Nexus Home<br/>/billing (features/plan)"]
    WALLET["Nexus Wallet<br/>(tylko odczyt)"]
  end
  subgraph nexus-billing
    API["danaco-nexus-billing<br/>9230 publiczny / 9231 wewnętrzny"]
    WH["danaco-nexus-billing-webhooks<br/>9232 + pętle w tle"]
    DB[("PostgreSQL nexus_billing<br/>5436")]
    TIMER["raport-marzy.timer"]
  end
  STRIPE["Stripe<br/>Checkout, Portal, API"]
  ID["nexus-identity"]
  P3["warstwa Premium:<br/>nexus-agent, nexus-ai, nexus-audio,<br/>nexus-video, nexus-studio, nexus-builder, nexus-agents"]
  WS["nexus-workspace"]
  BUS["szyna zdarzeń (Valkey)"]
  NOTIF["centrum powiadomień"]

  HOME -- "BFF, token nexus.billing" --> API
  WALLET -- "GET, token nexus.billing" --> API
  API -- "REST + Idempotency-Key" --> STRIPE
  STRIPE -- "webhook Stripe-Signature" --> WH
  WH -- "GET /v1/events (luki)" --> STRIPE
  API --- DB
  WH --- DB
  P3 -- "credit-reservations" --> API
  ID -- "entitlements/{sub}, lookups" --> API
  WH -- "event_outbox → billing.*" --> BUS
  BUS -- "identity.*" --> WH
  BUS --> NOTIF
  BUS --> ID
```

| Proces (jednostka systemd) | Porty (produkcja / przedsionek ekosystemu `test` / przedsionek repozytorium) | Rola |
|---|---|---|
| `danaco-nexus-billing` | 9230 publiczny i 9231 wewnętrzny (z `/metrics`) / 9237, 9238 / 9235, 9236 | trasy klienta `/api/billing/v1/*`, trasy usług `/api/billing/v1/internal/*`, `GET /api/billing/v1/entitlements/{sub}` (tylko 9231), `/health/*` |
| `danaco-nexus-billing-webhooks` | 9232 / pula 9460–9499 / pula 9460–9499 | `POST /api/billing/v1/webhooks/stripe`; pętle: przetwarzanie i ponawianie `stripe_events`, uzupełnianie luk, uzgadnianie dobowe, wygaszanie rezerwacji, publikacja `event_outbox`, odbiór `identity.*`, alarm „płatność bez przydziału”, usuwanie klientów Stripe po usunięciu konta |
| `billing-raport-marzy` | — | tygodniowy raport marży (naprawa audytu 06 („kontrola cykliczna i raport marży niezainstalowane”)) |

Konto systemowe `nexus-billing` (UID 1103), baza `nexus_billing` (role `nexus_billing_app`, `nexus_billing_migrator`), Valkey użytkownik `nexus_billing` z prefiksem `billing:*` (tylko sygnał wybudzenia i liczniki częstotliwości). Sekrety w `<katalog sekretów>/` (0700/0600 root). Środowiska `test` i `przedsionek` używają wyłącznie kluczy `rk_test_*`, każde z własnym punktem webhooka w trybie testowym Stripe.

Moduły kodu (pełne drzewo: `docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Architektura”):

| Moduł `apps/api/src/nexus_billing/` | Odpowiedzialność |
|---|---|
| `stripe/client.py`, `stripe/signature.py` | `KlientStripe`, `KlientHttpStripe`, ponawianie, podpis z listą sekretów |
| `catalog/` | wczytanie `cennik.json`, zgodność cen ze Stripe, `dist/catalog/cennik.json` dla witryny |
| `subscriptions/` | Checkout (miesiąc albo rok, VAT doliczany), powrót, Portal, zmiana planu, kupony, stany dla interfejsu |
| `credits/` | `ledger.py`, `rates.py`, `reservations.py`, `run_caps.py`, `top_ups.py` |
| `invoices/` | kopia faktur, noty korygujące, VAT, miejsce na KSeF |
| `organizations/` | projekcja `org_roles` organizacji Business |
| `webhooks/` | przyjęcie, dziennik, przetwarzanie, ponawianie, uzupełnianie luk, uzgadnianie |
| `entitlements/` | moduł z rozstrzygnięcia „Model uprawnień Free/Premium” (silnik migawki, katalog cech, liczniki, rezerwacje limitów) |
| `wallet/`, `funnel/`, `migration_import/`, `accounts/deletions.py`, `events/`, `checks/` | widoki Wallet, lejek i marża, import migracji, usuwanie konta, outbox i odbiorcy, kontrole gotowości |

## 5. `KlientStripe` — dostęp do Stripe przez REST

### 5.1 Protokół

Metody przeniesione z `platnosci/klient.py` (nazwy w kodzie po angielsku, zgodnie z konwencją repozytorium; dawna nazwa w nawiasie) i dopisane:

| Metoda | Wywołanie Stripe | Stan |
|---|---|---|
| `create_customer` (`utworz_klienta`) | `POST /v1/customers` | przeniesiona |
| `get_customer`, `update_customer` | `GET`/`POST /v1/customers/{id}` | przeniesione |
| `delete_customer` | `DELETE /v1/customers/{id}` | **nowa** (usunięcie konta) |
| `create_checkout_session`, `get_checkout_session` | `POST /v1/checkout/sessions`, `GET /v1/checkout/sessions/{id}` | przeniesione |
| `create_portal_session` | `POST /v1/billing_portal/sessions` (`flow_data.type` ∈ {`subscription_cancel`, `payment_method_update`}) | przeniesiona |
| `get_subscription`, `update_subscription` | `GET`/`POST /v1/subscriptions/{id}`  | przeniesione |
| `cancel_subscription` | `DELETE /v1/subscriptions/{id}` (`prorate`, `invoice_now` według decyzji w sprawie „Anulowanie przy usunięciu konta i przechowanie danych”) | **nowa** |
| `list_subscriptions` | `GET /v1/subscriptions?status=all&created[gte]=` (uzgadnianie dobowe) | **nowa** |
| `preview_invoice` | `POST /v1/invoices/create_preview` | przeniesiona |
| `list_invoices`, `get_invoice` | `GET /v1/invoices?customer=`, `GET /v1/invoices/{id}` (świeży `invoice_pdf`) | `get_invoice` **nowa** |
| `list_credit_notes` | `GET /v1/credit_notes?invoice=` | **nowa** |
| `find_promotion_code` | `GET /v1/promotion_codes?code=` | przeniesiona |
| `get_price` | `GET /v1/prices/{id}` (kontrola cen przy starcie) | **nowa** |
| `list_payment_methods`, `get_payment_method` | `GET /v1/customers/{id}/payment_methods?type=card`, `GET /v1/payment_methods/{id}` (dane karty dla widoku metod płatności) | **nowe** |
| `list_events` | `GET /v1/events?created[gte]=&type=` (uzupełnianie luk) | **nowa** |
| `close` (`zamknij`) | — | przeniesiona |

### 5.2 Zasady wywołań

| Zasada | Ustalenie |
|---|---|
| Uwierzytelnienie | `Authorization: Bearer` z `$CREDENTIALS_DIRECTORY/stripe-secret-key`; klucz ograniczony `rk_*` z uprawnieniami z `docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Architektura” (dopisane: Credit notes odczyt, Events odczyt, Payment methods odczyt) |
| Wersja API | `Stripe-Version` z `DANACO_NEXUS_2_BILLING_STRIPE_API_VERSION` (obowiązkowa; brak — kod wyjścia 78) |
| Idempotencja | każde `POST` i `DELETE` z `Idempotency-Key`; klucz deterministyczny: `nexus-billing:<operacja>:<identyfikator Nexusa>` (na przykład `nexus-billing:checkout:<request Idempotency-Key>`, `nexus-billing:cancel:<deletion_id>`), więc ponowienie po awarii nie tworzy drugiego obiektu |
| Ponawianie | `GET` i wywołania z `Idempotency-Key`: przy błędzie sieci, 409 `idempotency_error` z flagą ponowienia, 429 i 5xx — do 3 prób, przerwy 0,5 s, 2 s, 8 s z losowym rozrzutem; nagłówek `Retry-After` ma pierwszeństwo; `Stripe-Should-Retry: false` przerywa ponawianie |
| Czas | połączenie 5 s, odpowiedź 20 s (`DANACO_NEXUS_2_BILLING_STRIPE_TIMEOUT_S`) |
| Błędy | `card_error` — treść Stripe dla płacącego (`422 walidacja` z `detail`); pozostałe 4xx — `502 usluga-niedostepna` z `dependency=stripe` bez treści Stripe; treść błędu tylko w dzienniku z `request_id` |
| Metryki | `nexus_billing_stripe_requests_total{method,path_template,status}`, `nexus_billing_stripe_request_duration_seconds` |
| Testy | `httpx.MockTransport` (jednostkowe) i atrapa `FakeStripe` implementująca protokół (integracyjne); nagrane zdarzenia w przypiętej wersji API |

## 6. Katalog i plany

### 6.1 Kody planów

Wartości wiążące — `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”.

| Kod (`plans.code` = `nexus_tier`) | Nazwa w interfejsie | `nexus_plan` | Sprzedaż | Cena netto / mies. (+ 23% VAT) | Cena netto / rok | Kredyty na okres (wewnętrzne) | Źródło dziś |
|---|---|---|---|---|---|---|---|
| `free` | Nexus Free | `free` | — (bez subskrypcji) | 0 zł | — | 0 (402 `wymagany-premium`) | konto bez subskrypcji |
| `standard` | Personal Standard | `standard` | tak | 8,50 zł | 93,50 zł | 0 | nowy |
| `premium` | Personal Premium | `premium` | tak | 89 zł | 979 zł | 4 000 | `osobisty` (kwota) |
| `professional` | Professional | `premium` | tak | 249 zł | 2 739 zł | 20 000 | `pro` (kwota) |
| `business` | Business | `premium` | tak | 449 zł | 4 939 zł | 20 000 | nowy |
| `ultra` | Ultra AI | `premium` | tak | 889 zł | 9 779 zł | 80 000 | nowy |
| `internal_unlimited` | — | `premium` | nie (subskrypcja `source='operator'`, bez Stripe) | — | — | bez pułapu (`run_cap=0`) | `bez_limitu` |

Liczby limitów (miejsce, poczta, bilety, plik w czacie, urządzenia) stoją wyłącznie w `tiers.yaml`; tabela `plans` dostaje je przy starcie (`plans.limits`). Plan nie ogranicza liczby prac Agenta w trakcie. Rozliczenie roczne sprzedawane od startu jako opcja (`price_year_minor` = 11 × `price_month_minor`, `stripe_price_ids.year`).

### 6.2 Kształt `catalog/cennik.json`

Pełny kształt pliku — `docs/adr/0014-pricing-and-funnel.md`, rozdział o pliku `cennik.json` (`wersjaSchematu` 3: `cenyNetto: true`, `vat: 23`, `rokZaMiesiecy: 11`, `plany[]` z `kod`, `nazwa`, `cena.miesiac`, `cena.rok`, `stripeLookupKeys.miesiac`, `stripeLookupKeys.rok`, `uslugi`, `zawartosc`; `przedluzenie.kwoty`). `nexus-billing` przelicza kwoty na `*_minor` przy wczytaniu; przedłużenie: 30 kredytów za 1 zł netto, przydział = `amount_minor × 30 / 100` w arytmetyce całkowitej. Plik w repozytorium nie zawiera liczb limitów; artefakt `dist/catalog/cennik.json` dla witryny ma limity pokazywane w ofercie wstawione z `tiers.yaml` przy budowie (bez kredytów). Identyfikatory cen Stripe różnią się między trybem testowym i live — mapy w `catalog/stripe-prices.<srod>.json` (dwie ceny na plan: `month`, `year`; `tax_behavior=exclusive`).

### 6.3 Kontrola cen przy starcie

Dla każdego planu `sellable`: `get_price(id)` — `unit_amount` = cena netto z cennika, `currency` = `pln`, `recurring.interval` = `month`/`year`, `tax_behavior=exclusive`, `active=true`; cena roczna = 11 × miesięczna. Niezgodność — plan `sellable=false` w bazie, kontrola `ceny` w `/health/ready` = błąd, `POST /api/billing/v1/checkout-sessions` dla planu — `409 konflikt` (`conflict=state`). Zmiana ceny = PR w `nexus-billing` (treść z rozstrzygnięcia „Cennik i lejek”) + nowa cena w panelu Stripe + przypięcie wersji w `components.lock.json`.

## 7. Subskrypcje i okresy rozliczenia

### 7.1 Stany

| `subscriptions.status` | Stan Stripe | `nexus_plan` / `nexus_active` | `state` (migawka z rozstrzygnięcia „Model uprawnień Free/Premium”) | Kredyty | Komunikat w Nexus Home |
|---|---|---|---|---|---|
| `none` | — | `free` / `true` | `free` | brak | sekcja planów „Zobacz plany” |
| `active` | `active` | według poziomu planu / `true` | `plan_active` | w planach z AI przydział `plan`, potem `renewal` | odznaka z nazwą planu |
| `past_due` | `past_due`, `unpaid` | według poziomu planu / `true` | `plan_grace` | bez nowego przydziału | „Płatność nie przeszła” + „Zmień kartę” |
| `canceled` | `canceled`, `incomplete_expired`, `paused` | `free` / `true` | `free` | saldo zostaje (używalne po powrocie do planu z AI) | „Plan wygasł” + propozycja planu |
| `incomplete` | `incomplete` | `free` / `true` | `free` | brak | „Dokończ płatność” (strona faktury) |

Kolejność zdarzeń: zmiana stanu tylko, gdy `event.created` ≥ `subscriptions.last_event_at` (pod `SELECT … FOR UPDATE` wiersza subskrypcji); zdarzenie starsze zapisuje się jako `skipped` z powodem `stale`. Przy każdej zmianie: `billing.subscription.changed` i — gdy zmienia się migawka — `billing.entitlements.changed` w tej samej transakcji.

### 7.2 Zakup (Checkout)

`POST /api/billing/v1/checkout-sessions` z BFF Nexus Home (`Idempotency-Key`, świeże logowanie, decyzja 15 z rozdziału „Decyzje projektowe”). Parametry wysyłane do Stripe ustala serwer:

| Parametr Checkout | Wartość |
|---|---|
| `mode` | `subscription` (plan), `payment` (doładowanie) |
| `customer` | istniejący `stripe_customers.stripe_customer_id`; brak — `create_customer` z `metadata.nexus_sub`, `nexus_source=nexus-billing` |
| `client_reference_id` | `sub` |
| `line_items` | cena planu (`month` albo `year`, netto, `tax_behavior=exclusive`) |
| `subscription_data.metadata` | `nexus_sub`, `nexus_plan_code`, `nexus_period` |
| `payment_method_collection` | `always` |
| `consent_collection.terms_of_service` | `required`; `custom_text.terms_of_service_acceptance` z treścią regulaminu |
| `tax_id_collection.enabled`, `billing_address_collection` | `true`, `required` |
| `automatic_tax.enabled`, `line_items[].tax_rates` | według trybu VAT (rozdział „Faktury, zwroty i VAT”; decyzja właściciela 04.10.2026: `exclusive_fixed` — stawka 23 % doliczana do ceny netto, kwota z VAT widoczna w Checkout przed zapłatą) |
| `success_url`, `cancel_url` | `<DANACO_NEXUS_2_BILLING_HOME_URL>/billing?checkout=success&session_id={CHECKOUT_SESSION_ID}`, `…/billing?checkout=cancel` |
| `allow_promotion_codes` | `false`; kupon wyłącznie przez `discounts` po `POST /api/billing/v1/coupons/validate` |
| `locale` | `pl` |

Ciało żądania od klienta: `{tier, period, coupon?, accept_terms, immediate_performance}` (`period` ∈ {`month`, `year`}). Cena i adresy powrotu nigdy nie przychodzą od klienta. `immediate_performance=true` to zgoda konsumenta na rozpoczęcie świadczenia przed upływem terminu odstąpienia (zapis w `subscriptions.consents jsonb` z czasem i treścią — zmiana w tym rozwiązaniu). Powrót `?checkout=success` — BFF woła `POST /api/billing/v1/checkout-sessions/{session_id}/sync`, który pobiera sesję i subskrypcję ze Stripe i stosuje ten sam kod co webhook (idempotentnie po identyfikatorze subskrypcji).

### 7.3 Okres rozliczenia, VAT i przydziały

1. Okresu próbnego nie ma (decyzja właściciela 04.10.2026); `trial_usages`, `trial_period_days`, `billing.trial.ending` nie powstają.
2. Okres `month` albo `year`; cena roczna = 11 × cena miesięczna (12 miesięcy w cenie 11). Zmiana okresu = zmiana planu z podglądem kosztu (7.4).
3. Ceny netto, VAT 23 % doliczany przez Stripe (`tax_behavior=exclusive`); ekran zakupu w Nexus Home i Checkout pokazują kwotę netto, VAT i kwotę z VAT przed zapłatą.
4. Pierwsza opłacona faktura planu z AI (`invoice.paid`) — przydział `plan` (zakres pracy planu z `tiers.yaml`); kolejne okresy — `renewal`. Plan `standard` nie dostaje kredytów.
5. Konto, które przeszło migrację z saldem i bez planu z AI, nie dostaje przydziału `start` (Free i Standard nie mają AI); dzisiejszy `pierwszy_przydzial` znika dla nowych kont.

### 7.4 Zmiana planu, rezygnacja, nieudana płatność

| Przepływ | Wykonanie |
|---|---|
| Zmiana planu albo okresu | `POST /api/billing/v1/plan-changes/preview` — `preview_invoice` z `subscription_details.items` i `proration_behavior=create_prorations` — `token` (3600 s, skrót ciała); `POST /api/billing/v1/plan-changes` z tokenem — `update_subscription`; zmiana bez ważnego tokenu — `409 konflikt` |
| Przejście z `business` na inny plan | dozwolone; po zmianie konto wychodzi z organizacji Business (`nexus-identity` po `billing.entitlements.changed`); ekran podglądu ostrzega o utracie wspólnych usług |
| Rezygnacja | Portal Stripe, przepływ `subscription_cancel` — `cancel_at_period_end=true` — do końca okresu plan działa (baner z datą) — `customer.subscription.deleted` — `canceled` |
| Nieudana płatność | `invoice.payment_failed` — `past_due` (okres łaski, plan działa) — `billing.payment.failed` (powiadomienie: „Płatność nie przeszła”, przycisk „Zmień kartę”); ustawienia Stripe (panel, krok operatora): Smart Retries 4 próby w 14 dni, po ostatniej nieudanej — anulowanie subskrypcji — `canceled` |
| 3-D Secure | `invoice.payment_action_required` — `billing.payment.failed` z `action_required=true` i `hosted_invoice_url` |

## 8. Kredyty, rezerwacje i doładowania

### 8.1 Jednostka i przydziały

Kredyt jest wewnętrzną jednostką pracy Agenta Nexus i usług Premium — nie pieniądzem i nie produktem. Interfejs pokazuje udział zużycia (`usage_share` 0–1) i datę odnowienia; słowo „kredyt” i liczby nie pojawiają się w cenniku ani w interfejsie (`docs/architecture/ecosystem-structure.md` 4.2).

| Przydział (`credit_ledger.reason`) | Kiedy | Kwota | Klucz idempotencji |
|---|---|---|---|
| `plan` | pierwsza płatna faktura subskrypcji | `credits_per_period` | `in_…` |
| `renewal` | kolejna opłacona faktura cyklu | `credits_per_period` (dopisanie; górna granica salda — sprawa „Kumulacja kredytów z planu”) | `in_…` |
| `top_up` | `checkout.session.completed` z `mode=payment` i `metadata.nexus_top_up_minor` | `amount_minor × 30 / 100` | `cs_…` |
| `opening_balance` | import migracji | saldo źródła | `(billing_account_sub)` |
| `test_account`, `correction` | `POST /api/billing/v1/internal/credit-grants` (panel operatora, `nexus-billing-cli grant`) | podana | `Idempotency-Key` |
| `charge` | obciążenie | ujemna | `Idempotency-Key` obciążenia |

Konto rozliczeniowe (`billing_account_sub`) = zawsze konto użytkownika (każde konto płaci za siebie). Wylicza je `nexus-billing`; wywołujący podaje tylko `actor_sub`.

### 8.2 Rezerwacja, sygnał, obciążenie, zwolnienie

Kontrakt wiążący: `docs/architecture/billing.md`, rozdział „Kontrakt kredytów dla usług Premium (rezerwacja, obciążenie, idempotencja, limity w trakcie)” (trasy, ciała, idempotencja UUIDv5, reguły 1–9, testy kontraktowe kredytów). Skrót:

| Krok | Trasa (port 9231, token usługi `aud=nexus-billing`, zakres `nexus.billing.internal`) | Wynik |
|---|---|---|
| rezerwacja | `POST /api/billing/v1/internal/credit-reservations` `{actor_sub, service, kind, ref_id, estimate?, tool?, rate_code?}` | `201 {reservation_id, billing_account, hold, run_cap, available_after, expires_at}`; `402 wymagany-premium`; `402 brak-kredytow` (`top_up_url`); `429 zbyt-wiele-zadan` (`limit_scope=jobs`, `kind`, `limit`, `in_progress`) |
| sygnał (co 60 s) | `POST …/{reservation_id}/heartbeat` `{usage_cumulative, tools_since_last_capture, units_cumulative?}` | `{action: continue\|stop, reason: null\|credits\|run_cap, available, expires_at}` |
| obciążenie | `POST …/{reservation_id}/capture` `{usage?, tools?, tool_call_ids?, units?, rate_code?, description, final}` | `201 {ledger_entry_id, charged, unpaid, balance_after, reservation_status}` |
| zwolnienie | `POST …/{reservation_id}/release` `{reason: not_started\|finished\|cancelled}` | `200 {status: released\|closed, charged}` |

`kind` ∈ {`run`, `task`, `tool`, `quick_action`}; plan nie ogranicza liczby rezerwacji w trakcie (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) — jedynym ograniczeniem jest saldo okresu. Rezerwacja bez sygnału 15 min — `expired` (pętla w `-webhooks`), późne obciążenie przyjmowane.

### 8.3 Przelicznik (`credits/rates.py`, `GET /api/billing/v1/internal/credit-rates`)

| Pozycja | Stawka | Źródło |
|---|---|---|
| `input_1k` (żetony wejścia z odczytem pamięci podręcznej) | 1 kredyt / 1000 | `kredyty.py:30–79` |
| `output_1k` | 5 kredytów / 1000 | j.w. |
| `minimum` obciążenia | 1 | j.w. |
| `tools.<nazwa>` | `KOSZT_NARZEDZI`, 14 pozycji, 2–20 | j.w. |
| `quick_action` | 2 | `rozszerzenie.py` |
| **`units.audio_s`** (rozpoznawanie mowy, `nexus-audio`) — zmiana w tym rozwiązaniu | 1 kredyt / rozpoczęte 60 s, do decyzji właściciela (sprawa „Stawki mediów `units.audio_s`, `units.chars`, `units.machine_s`”) | nowe; jedno źródło zużycia głosu (`docs/architecture/audio.md`, decyzja „Rozliczenie trybu głosowego i dyktowania wyłącznie w `nexus-audio`”) |
| **`units.chars`** (synteza mowy) — zmiana w tym rozwiązaniu | 1 kredyt / rozpoczęte 1000 znaków, do decyzji (sprawa „Stawki mediów `units.audio_s`, `units.chars`, `units.machine_s`”) | nowe |
| **`units.machine_s`** (zadania programów: Video, Audio, Studio, Builder) — zmiana w tym rozwiązaniu | 1 kredyt / rozpoczęte 60 s pracy procesu, do decyzji (sprawa „Stawki mediów `units.audio_s`, `units.chars`, `units.machine_s`”) | nowe; zastępuje osobne kosztorysy `video`/`audio` |

Każde obciążenie zapisuje `details.rates_version`. Zmiana stawek wyłącznie w repozytorium `nexus-billing` (PR + wydanie), nigdy w usługach. Rozszerzenie `units` jest addytywne (pole opcjonalne w `capture` i `heartbeat`), więc kontrakt pozostaje w wersji `v1`.

**Zadania mediów (zmiana w tym rozwiązaniu, jedna droga dla usług Premium):**

| Praca | Kto rezerwuje | `service` / `kind` | `ref_id` | Raport |
|---|---|---|---|---|
| przebieg agenta | `nexus-agent` | `agent` / `run` | `run_id` | żetony + `tool_call_ids` po segmencie |
| zadanie w tle (program, render, montaż) | `nexus-agent` (z `billing.service` usługi zlecającej) | `video`/`audio`/`studio`/`builder` / `task` | `task_id` | `units.machine_s` + narzędzia, `final` po zadaniu |
| narzędzie bez rozmowy (Obrazy, Tłumacz, Wycinanie) | `nexus-studio` / `nexus-ai` | `studio`/`ai` / `tool` | numer zadania modułu | `final` po zadaniu |
| szybka akcja rozszerzenia | `nexus-ai` | `ai` / `quick_action` | identyfikator akcji | `final` |
| synteza i rozpoznawanie mowy (tryb głosowy, dyktowanie) | `nexus-audio` | `audio` / `tool` ∈ {`audio_transcription`, `audio_speech`} | `request_id` | `units.audio_s` albo `units.chars`, `final` |

Usługa, która nie ma `reservation_id`, nie raportuje zużycia — wpis `media.usage_outbox` w `nexus-audio` niesie `reservation_id` utworzony przy żądaniu.

### 8.4 Doładowania

`POST /api/billing/v1/top-ups` `{amount_minor}` (tylko kwoty z `cennik.json`, inaczej `422 walidacja`) — Checkout `mode=payment`, `metadata.nexus_top_up_minor`, `nexus_credits`, `invoice_creation.enabled=true` (faktura za doładowanie) — `checkout.session.completed` — przydział `top_up` — `billing.credits.topped_up` (`reason=top_up`). Konto Free i Personal Standard — `402 wymagany-premium`. Doładowane kredyty nie wygasają.

### 8.5 Most przejściowy dla monolitu Nexus AI (zmiana w tym rozwiązaniu)

| Element | Ustalenie |
|---|---|
| Problem | okno przełączenia tożsamości, płatności i profilu Home (dzień 103) importuje salda do `nexus-billing` i przełącza webhook; rozmowy i agent zostają w monolicie Nexus 1.0 do okna przełączenia chmury, AI, stron i witryny (dzień 155,5). Bez mostu monolit obciąża dalej `platnosci_kredyty`, a zakupy i odnowienia trafiają do `nexus-billing` — dwie księgi |
| Rozwiązanie | w repozytorium Nexus 1.0 (składnik przejściowy, `transitional: true`) moduł `backend/nexus/platnosci/zdalne.py` z klientem `nexus-billing-client`; `kredyty.sprawdz_przed_zleceniem`, `obciaz` i strażnik `runner.py:2030–2070` wołają rezerwację `service=agent`, `kind=run`, `ref_id=run_id`, sygnał co 60 s i `capture` po segmencie; `tworczy/zadania.py` — `kind=tool`; `rozszerzenie.py` — `kind=quick_action` |
| Włączenie | przełącznik `DANACO_NEXUS_2_REMOTE_CREDITS=1` ustawiany w oknie przełączenia tożsamości, płatności i profilu Home tuż po imporcie końcowym; przed tym oknem wyłączony (monolit liczy lokalnie, tryb cienia porównuje) |
| Uwierzytelnienie | klient usługi `nexus-agent-service` (ten sam, którego użyje `nexus-agent`; zakres `nexus.billing.internal`), sekret przez `LoadCredential` w jednostce monolitu |
| Wygaszenie | z wygaszeniem monolitu (poza planem 2.0); `nexus-agent` używa tego samego kontraktu |
| Kryterium | E2E na przedsionku ekosystemu: przebieg w monolicie obciąża `credit_ledger` w `nexus_billing_test` dokładnie raz na segment; `platnosci_kredyty_ruchy` bez nowych wierszy po włączeniu przełącznika; testy kontraktowe kredytów (kontrakt kredytów z rozdziału „Kontrakt kredytów dla usług Premium (rezerwacja, obciążenie, idempotencja, limity w trakcie)”) zielone na trasach monolitu |

## 9. Faktury, zwroty i VAT

### 9.1 Faktury i noty korygujące

| Obiekt | Źródło | Zapis w `nexus-billing` | Zdarzenie |
|---|---|---|---|
| faktura | `invoice.finalized`, `invoice.paid`, `invoice.payment_failed`, `invoice.voided` | `invoices` (`kind` ∈ {`subscription`, `top_up`}, `number`, `amount_total_minor`, `tax_minor`, `currency`, `status`, `hosted_url`, `issued_at`, `paid_at`); adres PDF zawsze świeży z `get_invoice` | `billing.invoice.issued`, `billing.invoice.paid`, `billing.payment.failed` |
| **nota korygująca (zmiana w tym rozwiązaniu)** | `credit_note.created`, `credit_note.voided` | `credit_notes` (`stripe_credit_note_id`, `invoice_id`, `number`, `amount_minor`, `tax_minor`, `reason`, `refund_minor`, `status`, `issued_at`) | **`billing.credit_note.issued`** (nowe: `credit_note_id`, `invoice_id`, `number`, `amount_minor`, `refund_minor`, `currency`, `issued_at`) |
| **zwrot bez noty (zmiana w tym rozwiązaniu)** | `charge.refunded` | wiersz w `transactions_view` jako `refund` (z `charge.amount_refunded`); jeżeli faktura ma notę, zwrot łączy się z nią | — (zwrot widoczny w `GET /api/billing/v1/transactions`) |

Zwrot pieniędzy robi operator w panelu Stripe (nota korygująca z `refund_amount`), nie aplikacja; zwrot za doładowanie nie cofa automatycznie kredytów — operator dopisuje `correction` przez `credit-grants`, gdy kredyty nie zostały zużyte (reguła w runbooku `docs/runbook-zwroty.md`).

### 9.2 VAT — cztery tryby jednym przełącznikiem

`DANACO_NEXUS_2_BILLING_TAX_MODE` (zmiana w tym rozwiązaniu; wartość wynika z decyzji w sprawie „Status VAT spółki”):

| Tryb | Kiedy | Checkout i faktura | Ceny w `cennik.json` |
|---|---|---|---|
| `exempt` | spółka poza rejestrem VAT (zwolnienie podmiotowe) | bez `automatic_tax`; faktura bez VAT ze stopką o podstawie zwolnienia (`invoice_settings.footer` klienta — tekst do akceptacji księgowości); `tax_minor=0` | kwoty końcowe |
| `inclusive_fixed` | czynny podatnik VAT, sprzedaż tylko w Polsce | stawka podatkowa Stripe `tax_rates` 23 % `inclusive=true` na pozycjach; Checkout z `billing_address_collection=required`, adres spoza PL — odrzucenie przed płatnością (`shipping_address_collection` nie dotyczy; kontrola `customer_details.address.country` w `sync`) | brutto |
| `stripe_tax` | sprzedaż konsumentom w UE z rejestracją VAT OSS | `automatic_tax.enabled=true`, `customer_update.address=auto`, ceny `tax_behavior=inclusive`; rejestracje w panelu Stripe Tax | brutto (stała cena końcowa niezależnie od państwa) |
| `exclusive_fixed` | **wybrany 04.10.2026:** czynny podatnik VAT, ceny netto + 23 % VAT | stawka podatkowa Stripe `tax_rates` 23 % `inclusive=false` na pozycjach (`tax_behavior=exclusive`); Checkout pokazuje netto, VAT i kwotę z VAT przed zapłatą; `billing_address_collection=required` | netto |

Prezentacja (decyzja właściciela 04.10.2026): witryna i banery podają cenę netto z dopiskiem „+ 23% VAT”, ekran zakupu i Checkout — także kwotę z VAT; Wallet i Nexus Home pokazują `tax_minor` z faktury. NIP nabywcy firmowego zbiera Checkout (`tax_id_collection`); sprawdzenie NIP z białą listą VAT jest poza pierwszym wydaniem (program `biala-lista-vat` z `<katalog programów>` służy operatorowi do kontroli ręcznej).

### 9.3 KSeF

Od 2026 r. faktury B2B czynnego podatnika VAT w Polsce muszą przechodzić przez KSeF; faktury Stripe nie są fakturami ustrukturyzowanymi. Przy trybie `inclusive_fixed` albo `stripe_tax` i sprzedaży firmom (`customer_details.tax_ids` z typem `eu_vat`/`pl_nip` — dokładny typ według przypiętej wersji API) powstaje moduł `invoices/ksef.py`: po `invoice.paid` buduje fakturę FA w schemacie KSeF z danych faktury Stripe, wysyła ją przez API KSeF (`httpx`, token KSeF w sekretach `billing`), zapisuje numer KSeF w `invoices.ksef_number` i stan `ksef_status` (`pending`, `accepted`, `rejected`); odrzucenie — kontrola `ksef` w `/health/ready` i kolejka operatora. Faktura Stripe zostaje dokumentem dla konsumenta. Program `ksef` z `<katalog programów>` jest narzędziem operatora do weryfikacji, nie zależnością usługi. Nakład warunkowy (rozdział „Kroki wdrożenia, kryteria i nakład”).

## 10. Organizacje Business (bez miejsc)

| Element | Właściciel | Ustalenie (decyzja właściciela 04.10.2026, `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) |
|---|---|---|
| organizacja `kind=business` (jedna na zweryfikowaną domenę), członkowie, role | `nexus-identity` | zakłada konto z planem `business`; członkami są wyłącznie konta Business z adresem w domenie; zdarzenie `identity.organization.membership_changed` |
| zaproszenia, skład zespołu, przestrzeń `team` | `nexus-workspace` | przyjęcie zaproszenia sprawdza `tier=business` i domenę (`docs/architecture/workspace.md` 4.5) |
| płatność | `nexus-billing` | każde konto ma własną subskrypcję `business`; brak subskrypcji organizacji, miejsc i wspólnej puli kredytów |
| utrata planu Business | `nexus-identity` | po `billing.entitlements.changed` z `tier` ≠ `business` — usunięcie członkostwa (`membership_changed` z `role=null`); dane we wspólnych zasobach należą do organizacji |

## 11. Webhooki, ponawianie i uzgadnianie ze Stripe

### 11.1 Przyjęcie

| Krok | Ustalenie |
|---|---|
| Wejście | Caddy: `/api/billing/v1/webhooks/stripe` — 9232, `request_body { max_size 1MB }`, bez ciasteczek i tokenu |
| Podpis | `Stripe-Signature` (`t`, `v1`), HMAC-SHA256 nad `t.treść` surową, okno 300 s, lista sekretów (`stripe-webhook-secret`, `stripe-webhook-secret-previous`); niezgodny — `400` bez zapisu |
| Zapis | `INSERT … ON CONFLICT (id) DO NOTHING` do `stripe_events` (`status=received`, `payload`, `livemode`); niezgodność `livemode` ze środowiskiem — `skipped` (`reason=livemode`) |
| Odpowiedź | `200` po zapisie (cel p95 < 200 ms); wybudzenie pętli `billing:webhooks:wake` w Valkey |
| Obce zdarzenia (wspólne konto Stripe, sprawa „Konto Stripe”) | brak `metadata.nexus_sub` i `client_reference_id` niebędący UUID — `skipped` (`reason=foreign`) |

### 11.2 Przetwarzanie i ponawianie

| Element | Ustalenie |
|---|---|
| Przejęcie | `UPDATE stripe_events SET status='processing', taken_at=now() WHERE id = (SELECT id … WHERE status IN ('received','failed') AND next_attempt_at <= now() ORDER BY created FOR UPDATE SKIP LOCKED LIMIT 20)`; osierocone `processing` po 10 min wracają do kolejki |
| Przerwy | 1, 5, 15, 60, 180, 360, 720 min (z `zdarzenia.py:56–65`), 8 prób, potem `abandoned` |
| Typy obsługiwane (12) | `checkout.session.completed`, `customer.subscription.created`, `.updated`, `.deleted`, ``, `invoice.finalized`, `invoice.paid`, `invoice.payment_failed`, `invoice.payment_action_required`, `invoice.upcoming`, **`credit_note.created`** (zmiana w tym rozwiązaniu), **`charge.refunded`** (zmiana w tym rozwiązaniu); `invoice.voided`, `credit_note.voided` jako aktualizacja stanu w obsłudze faktur i not |
| Skutek | w jednej transakcji: zmiana stanu, wpisy księgi, migawka uprawnień, wiersze `event_outbox`, `stripe_events.status='processed'`, `state_before` |
| Operator | `GET /api/billing/v1/internal/queues` (kolejki `stripe-webhooks`, `outbox`), `…/items/{id}/retry`, `…/discard` z wpisem audytu |
| Alarmy | `abandoned` > 0 — `/health/ready` 503 (kontrola `zdarzenia`); płatność bez przydziału > 60 min — kontrola `przydzial`; opóźnienie `event_outbox` > 5 min — kontrola `outbox` |

### 11.3 Uzupełnianie luk i uzgadnianie (zmiana w tym rozwiązaniu)

| Pętla | Częstotliwość | Działanie | Wynik |
|---|---|---|---|
| uzupełnianie luk | co 15 min | `list_events(created[gte]=teraz−72 h, types=12 typów)`; brakujące `id` w `stripe_events` zapisuje jako `received` z `source='poll'` | zdarzenie utracone po drodze przetworzone ≤ 15 min; metryka `nexus_billing_webhook_events_recovered_total` |
| uzgadnianie subskrypcji | raz na dobę 03:30 UTC | `list_subscriptions` zmienionych w 48 h + wszystkie `active`/`past_due` z bazy: porównanie `status`, `current_period_end`, `cancel_at_period_end`, `period` | różnica — zastosowanie stanu Stripe tym samym kodem co webhook (`source='reconcile'`) i wpis w dzienniku; > 0 różnic dwa dni z rzędu — kontrola `uzgodnienie` = ostrzeżenie |
| przydziały | razem z uzgadnianiem | `invoice.paid` z 7 dni bez wpisu `plan`/`renewal`/`top_up` w księdze | wpis przydziału (idempotentny po `in_…`) |

Okno przełączenia tożsamości, płatności i profilu Home: po zmianie adresu webhooka w panelu Stripe zdarzenia z ostatnich 72 h dociąga pętla uzupełniania; import `stripe_events` z 90 dni (kontrakt migracji) rozpoznaje duplikaty.

## 12. Nexus Wallet jako widok klienta

Wallet (`nexus-wallet`, aplikacja Free) nie zapisuje niczego w `nexus-billing`, nie tworzy sesji Checkout ani Portalu i nie przechowuje kopii danych rozliczeń. BFF Wallet przekazuje token użytkownika (`aud=nexus-billing`, zakres `nexus.billing`; wymiana tokenu RFC 8693 z tokenu `aud=nexus-wallet`).

| Ekran Wallet | Trasa `nexus-billing` (GET) | Uwagi |
|---|---|---|
| pulpit | `/api/billing/v1/wallet/summary` | `plan`, `next_payment` (podgląd faktury, pamięć 1 h), `credits` (`available`, `usage_share`, `exhausted`, `period_end`), `payment_method`, `invoice_due`, `group`, `manage_url` |
| plan | `/api/billing/v1/subscription`, `/catalog` | stan z `state` (tytuł, komunikat, działanie) |
| faktury | `/api/billing/v1/invoices`, `/invoices/{invoice_id}` | `invoice_pdf` świeży przy każdym żądaniu (Wallet odpowiada `303`, `Cache-Control: no-store`); `credit_notes[]` przy fakturze (zmiana w tym rozwiązaniu) |
| transakcje | **`/api/billing/v1/transactions`** (jedno źródło — zmiana w tym rozwiązaniu) | `kind` ∈ {`subscription_payment`, `top_up`, `refund`, `plan_change`, `failed_payment`}; Wallet nie składa historii sam z faktur |
| zakres pracy | `/api/billing/v1/credits`, `/credits/ledger` | Free: `{available: false}` i `402 wymagany-premium` dla historii |
| karty | `/api/billing/v1/payment-methods` | marka, 4 cyfry, ważność, domyślna |

Działania zapisu prowadzą na ekran Nexus Home z parametrem `action` (zmiana w tym rozwiązaniu — jeden zapis zamiast `/home/plan?action=…` i `?top_up=1`):

| Przycisk w Wallet | Adres | Trasa wołana przez Nexus Home |
|---|---|---|
| „Zobacz plany” | `<adres Home>/billing?action=buy&from=wallet` | `POST /api/billing/v1/checkout-sessions` |
| „Zmień plan” | `<adres Home>/billing?action=change&return=/wallet/plan` | `POST /api/billing/v1/plan-changes/preview`, `/plan-changes` |
| „Zrezygnuj” | `<adres Home>/billing?action=cancel&return=/wallet/plan` | `POST /api/billing/v1/portal-sessions` `{flow: "subscription_cancel"}` |
| „Zmień kartę” | `<adres Home>/billing?action=payment_method_update&return=/wallet/payment-methods` | `POST /api/billing/v1/portal-sessions` `{flow: "payment_method_update"}` |
| „Przedłuż dostęp” | `<adres Home>/billing?action=top_up&return=/wallet/activity` | `POST /api/billing/v1/top-ups` |
| „Zapłać fakturę” | `hosted_url` faktury (strona Stripe) | — |

`return` przyjmuje wyłącznie ścieżki względne z listy dozwolonej w Nexus Home (`/wallet/*`, `/billing`); `top_up_url` w odpowiedzi `402 brak-kredytow` = `<DANACO_NEXUS_2_BILLING_HOME_URL>/billing?action=top_up`. Odświeżenie widoku Wallet po zdarzeniach `billing.invoice.issued`, `billing.invoice.paid`, `billing.payment.failed`, `billing.credits.low`, `billing.subscription.changed`, `billing.credit_note.issued`.

## 13. Interfejsy i model danych (wersja wiążąca)

### 13.1 Trasy

Konwencje wspólne: błędy RFC 9457 (`danaco-nexus.pl/problemy/<kod>`), pola `snake_case`, kwoty `*_minor` + `currency`, paginacja `cursor` (`limit` ≤ 200), `X-Request-Id`, `Idempotency-Key` (UUID, 24 h) w każdym `POST`/`PUT` zmieniającym stan, cudze konto — 404.

| Przestrzeń | Port | Kto | Trasy |
|---|---|---|---|
| klienta | 9230 (Caddy) | BFF Nexus Home (zapis i odczyt), BFF Wallet (odczyt) — token `nexus.billing` | `GET /catalog` (bez logowania), `GET /subscription`, `POST /checkout-sessions`, `POST /checkout-sessions/{session_id}/sync`, `POST /plan-changes/preview`, `POST /plan-changes`, `POST /portal-sessions`, `POST /coupons/validate`, `GET /invoices`, `GET /invoices/{invoice_id}`, `GET /transactions`, `GET /credits`, `GET /credits/ledger`, `POST /top-ups`, `GET /payment-methods`, `GET /wallet/summary`, `POST /funnel/source`; uprawnienia `GET /entitlements/me*`, `POST /entitlements/me/check` — wszystkie z prefiksem `/api/billing/v1` |
| usług | 9231 (`127.0.0.1`) | klienci `nexus-<id>-service` z listy `x-nexus-clients` — token `nexus.billing.internal` | `GET /api/billing/v1/entitlements/{sub}`; `/api/billing/v1/internal/entitlements/{lookups, {sub}/reservations[/{id}/commit], {sub}/usage/{metric}[/increments], {sub}/overrides/{feature}}`; `/api/billing/v1/internal/credit-reservations[/{id}[/heartbeat\|/capture\|/release]]`; `GET /api/billing/v1/internal/credit-balances/{sub}`; `GET /api/billing/v1/internal/credit-rates`; `POST /api/billing/v1/internal/credit-grants`; `/api/billing/v1/internal/import/*` (tylko okno migracji) |
| operacyjna | 9231 | `nexus-platform-service` | `/health/live`, `/health/ready?rodzaj=lekka\|ciezka`, `/metrics`, `/api/billing/v1/internal/queues*`, `GET /api/billing/v1/internal/accounts/{sub}` |
| webhook | 9232 (Caddy) | Stripe | `POST /api/billing/v1/webhooks/stripe` |

Trasy zapisu klienta (`checkout-sessions`, `plan-changes`, `portal-sessions`, `top-ups`) — świeże logowanie (decyzja 15 z rozdziału „Decyzje projektowe”), limit 10/min na konto; pozostałe 60/min; przekroczenie — `429 zbyt-wiele-zadan` (`limit_scope=account`).

### 13.2 Zdarzenia

Koperta: `id` (UUIDv7), `type`, `source` = `nexus-billing/webhooks` (wszystkie zdarzenia publikuje proces `-webhooks`; zdarzenia z tras API powstają w `event_outbox` z `source` = `nexus-billing/api`), `subject` (`sub`), `time`, `data_version`, `request_id`, `data`.

| Typ | Odbiorcy |
|---|---|
| `billing.subscription.changed` | Nexus Home, `nexus-workspace`, powiadomienia, Wallet |
| `billing.entitlements.changed` | wszyscy (identity zapisuje migawkę i odświeża tokeny) |
| `billing.credits.low`, `billing.credits.exhausted`, `billing.credits.topped_up` | `nexus-agent`, powiadomienia, Wallet, Nexus Home |
| `billing.invoice.issued`, `billing.invoice.paid`, `billing.payment.failed` | powiadomienia, Wallet |
| **`billing.credit_note.issued`** (nowe — zmiana w tym rozwiązaniu, zgłoszenie do katalogu zdarzeń fundamentu) | powiadomienia, Wallet |
| `billing.renewal.upcoming` | powiadomienia |
| `billing.usage.threshold_reached` | powiadomienia, aplikacje z limitami |

Odbierane: `identity.account.created`, `identity.account.updated`, `identity.account.deleted` (etapy 1–2 z `docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Architektura”; potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/billing`), `identity.account.export_requested` (część `PUT /api/identity/v1/internal/exports/{id}/parts/billing`: subskrypcje, faktury, noty, ruchy kredytów), `identity.organization.membership_changed`.

Przykład:

```json
{
  "id": "0192f3b0-7c1e-7a10-8a55-3f0c2d9e4b11",
  "type": "billing.subscription.changed",
  "source": "nexus-billing/webhooks",
  "subject": "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b",
  "time": "2026-10-04T09:12:44Z",
  "data_version": 1,
  "request_id": "evt_1QxYz…",
  "data": {
    "subscription_id": "0192f3a4-0000-7000-8000-0000000000aa",
    "tier": "premium",
    "tier_before": null,
    "period": "month",
    "status": "active",
    "status_before": null,
    "current_period_end": "2026-10-11T09:12:40Z",
    "cancel_at_period_end": false,
    "stripe_event_id": "evt_1QxYz…"
  }
}
```

### 13.3 Model danych — tabele kluczowe (DDL Alembic, PostgreSQL 18)

Pełna lista tabel: `docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Architektura”. Poniżej tabele, w których to rozwiązanie ustala kształt albo dodaje kolumny.

```sql
CREATE TABLE subscriptions (
  id                   uuid PRIMARY KEY,
  account_sub          uuid NOT NULL UNIQUE,
  source               text NOT NULL CHECK (source IN ('stripe','operator')),
  stripe_subscription_id text UNIQUE,
  plan_code            text NOT NULL REFERENCES plans(code),
  period               text CHECK (period IN ('month','year')),
  status               text NOT NULL CHECK (status IN ('none','active','past_due','canceled','incomplete')),
  current_period_start timestamptz,
  current_period_end   timestamptz,
  cancel_at_period_end boolean NOT NULL DEFAULT false,
  coupon_code          text,
  consents             jsonb NOT NULL DEFAULT '{}'::jsonb,   -- zmiana w tym rozwiązaniu: regulamin, natychmiastowe świadczenie
  last_event_at        timestamptz,
  created_at           timestamptz NOT NULL DEFAULT now(),
  updated_at           timestamptz NOT NULL DEFAULT now(),
  CHECK (source = 'operator' OR stripe_subscription_id IS NOT NULL OR status = 'none')
);

CREATE TABLE credit_balances (
  billing_account_sub  uuid PRIMARY KEY,
  balance              bigint NOT NULL DEFAULT 0 CHECK (balance >= 0),
  granted              bigint NOT NULL DEFAULT 0,
  used                 bigint NOT NULL DEFAULT 0,
  updated_at           timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE credit_reservations (
  id                   uuid PRIMARY KEY,
  billing_account_sub  uuid NOT NULL,
  actor_sub            uuid NOT NULL,
  service              text NOT NULL,
  kind                 text NOT NULL CHECK (kind IN ('run','task','tool','quick_action')),
  ref_id               text NOT NULL,
  hold                 bigint NOT NULL CHECK (hold >= 1),
  pending_cost         bigint NOT NULL DEFAULT 0,
  charged              bigint NOT NULL DEFAULT 0,
  run_cap              bigint NOT NULL DEFAULT 0,
  limit_reservation_id uuid REFERENCES limit_reservations(id),
  status               text NOT NULL CHECK (status IN ('active','closed','released','expired')),
  expires_at           timestamptz NOT NULL,
  created_at           timestamptz NOT NULL DEFAULT now(),
  closed_at            timestamptz,
  UNIQUE (service, kind, ref_id)
);
CREATE INDEX credit_reservations_active ON credit_reservations (billing_account_sub, kind) WHERE status = 'active';
CREATE INDEX credit_reservations_expiry ON credit_reservations (expires_at) WHERE status = 'active';

CREATE TABLE credit_ledger (
  id                   uuid PRIMARY KEY,
  billing_account_sub  uuid NOT NULL,
  actor_sub            uuid,
  delta                bigint NOT NULL,
  balance_after        bigint NOT NULL CHECK (balance_after >= 0),
  reason               text NOT NULL CHECK (reason IN ('opening_balance','plan','renewal','test_account','top_up','charge','correction')),
  description          text NOT NULL,
  service              text,
  ref_type             text CHECK (ref_type IN ('run','task','tool','quick_action','stripe','migration')),
  ref_id               text,
  reservation_id       uuid REFERENCES credit_reservations(id),
  idempotency_key      uuid UNIQUE,
  stripe_object_id     text UNIQUE,
  unpaid               bigint NOT NULL DEFAULT 0,
  details              jsonb NOT NULL DEFAULT '{}'::jsonb,   -- rates_version, usage, units
  created_at           timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX credit_ledger_account ON credit_ledger (billing_account_sub, created_at DESC);

CREATE TABLE stripe_events (
  id                   text PRIMARY KEY,                     -- evt_…
  type                 text NOT NULL,
  livemode             boolean NOT NULL,
  source               text NOT NULL DEFAULT 'webhook' CHECK (source IN ('webhook','poll','import')),  -- zmiana w tym rozwiązaniu
  status               text NOT NULL CHECK (status IN ('received','processing','processed','skipped','failed','abandoned')),
  skip_reason          text,
  error                text,
  payload              jsonb NOT NULL,
  attempts             integer NOT NULL DEFAULT 0,
  next_attempt_at      timestamptz NOT NULL DEFAULT now(),
  created              timestamptz NOT NULL,                 -- event.created ze Stripe
  taken_at             timestamptz,
  received_at          timestamptz NOT NULL DEFAULT now(),
  processed_at         timestamptz,
  state_before         jsonb
);
CREATE INDEX stripe_events_queue ON stripe_events (status, next_attempt_at);

CREATE TABLE invoices (
  id                   uuid PRIMARY KEY,
  stripe_invoice_id    text NOT NULL UNIQUE,
  account_sub          uuid NOT NULL,
  kind                 text NOT NULL CHECK (kind IN ('subscription','top_up')),
  number               text,
  amount_total_minor   bigint NOT NULL,
  tax_minor            bigint NOT NULL DEFAULT 0,
  currency             text NOT NULL,
  status               text NOT NULL CHECK (status IN ('draft','open','paid','void','uncollectible')),
  hosted_url           text,
  ksef_number          text,                                 -- zmiana w tym rozwiązaniu, wypełniane przy sprawie „KSeF” = tak
  ksef_status          text CHECK (ksef_status IN ('pending','accepted','rejected')),
  issued_at            timestamptz,
  paid_at              timestamptz,
  created_at           timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX invoices_account ON invoices (account_sub, issued_at DESC);

CREATE TABLE credit_notes (                                   -- zmiana w tym rozwiązaniu
  id                   uuid PRIMARY KEY,
  stripe_credit_note_id text NOT NULL UNIQUE,
  invoice_id           uuid NOT NULL REFERENCES invoices(id),
  account_sub          uuid NOT NULL,
  number               text NOT NULL,
  amount_minor         bigint NOT NULL,
  tax_minor            bigint NOT NULL DEFAULT 0,
  refund_minor         bigint NOT NULL DEFAULT 0,
  currency             text NOT NULL,
  reason               text,
  status               text NOT NULL CHECK (status IN ('issued','void')),
  issued_at            timestamptz NOT NULL
);
CREATE INDEX credit_notes_account ON credit_notes (account_sub, issued_at DESC);
```

Rola `nexus_billing_app` nie ma `UPDATE`/`DELETE` na `credit_ledger` i `credit_ledger_history` (księga tylko dopisywana); korekta = nowy wpis `correction`. Niezmiennik sprawdzany testem i kontrolą `ksiega` w `/health/ready?rodzaj=ciezka`: `credit_balances.balance = Σ credit_ledger.delta` dla każdego konta.

## 14. Sprawy do decyzji właściciela

Sprawy z `docs/architecture/billing.md`, rozdziału „Rejestr decyzji i sprawy do decyzji właściciela”, obowiązują bez zmian (konto Stripe, status VAT, KSeF, tryb live, Google Play, cena Wycinania, okres przechowywania, konto właściciela instalacji). Rekomendacje skrótowo i sprawy nowe:

| Nr | Sprawa | Warianty | Rekomendacja |
|---|---|---|---|
| Sprawa 1 | Konto Stripe | (a) osobne dla Nexusa; (b) wspólne z danaco-lex.pl i e-kancelaria.app | (a) — dziś 0 klientów Stripe Nexusa, przeniesienie nic nie kosztuje |
| Sprawa 2 | Status VAT spółki — `DANACO_NEXUS_2_BILLING_TAX_MODE` | `exempt` / `inclusive_fixed` / `stripe_tax` | decyzja z księgowością przed krokiem 12; kod obsługuje wszystkie trzy |
| S3 | KSeF | (a) moduł `invoices/ksef.py`; (b) brak przy `exempt` | wynika ze sprawy „Status VAT spółki” |
| S4 | Tryb live przed oknem przełączenia tożsamości, płatności i profilu Home | (a) tylko test do kroku 18; (b) wcześniej | (a) |
| Sprawa 7 | Anulowanie przy usunięciu konta i przechowywanie faktur/księgi | natychmiast bez zwrotu / na koniec okresu; okres przechowywania według przepisów rachunkowych | natychmiast bez zwrotu za bieżący okres (konto i tak przestaje istnieć); okres — do potwierdzenia z księgowością |
| S-r03-1 | Kody planów | — | **rozstrzygnięte 04.10.2026:** kody z `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”; bez mapowania (brak płacących klientów) |
| S-r03-2 | Okres próbny | — | **nie dotyczy:** bez okresu próbnego (decyzja właściciela 04.10.2026) |
| S-r03-3 | Kumulacja kredytów z planu | (a) bez granicy (dziś); (b) saldo z przydziałów planu najwyżej 2 × `credits_per_period`, doładowania bez granicy | (b) — ogranicza zobowiązanie wobec klienta przy długich przerwach w pracy; obecni klienci: granica od pierwszego odnowienia po oknie przełączenia tożsamości, płatności i profilu Home z zawiadomieniem |
| S-r03-4 | Stawki mediów `units.audio_s`, `units.chars`, `units.machine_s` | wartości z rozdziału o kredytach, rezerwacjach i doładowaniach albo inne | przyjąć wartości z tego rozdziału na start, korekta po 30 dniach danych raportu marży |
| S-r03-5 | Ustawienia odzyskiwania płatności w panelu Stripe | Smart Retries 4 próby w 14 dni + anulowanie / inne | jak w rozdziale „Subskrypcje i okresy rozliczenia” |

## 15. Stan ujednolicenia innych dokumentów

Jedna wersja każdej nazwy i trasy (polecenie właściciela 2026-10-04). Ustalenia tego rozwiązania są naniesione w plikach składników (2026-10-04):

| Sprawa | Wersja obowiązująca | Pliki |
|---|---|---|
| trasy kredytów i uprawnień | `POST /api/billing/v1/internal/credit-reservations`, `GET /api/billing/v1/internal/credit-balances/{sub}`, `GET /api/billing/v1/internal/credit-rates`, `GET /api/billing/v1/entitlements/{sub}`; zakres `nexus.billing.internal` z listą `x-nexus-clients` | `docs/architecture/agent-nexus.md`, `docs/architecture/ai.md`, `docs/architecture/audio.md`, `docs/architecture/video.md` |
| rezerwacja przebiegu | jedna rezerwacja kredytów na przebieg; bez limitu liczby przebiegów w trakcie (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) | `docs/architecture/agent-nexus.md`, `docs/architecture/overview.md`, rozdział „Uprawnienia Free/Premium, płatności i kredyty” |
| brak kredytów | `402 brak-kredytow` (problem+json) | usługi Premium |
| zużycie mediów | stawki `units.audio_s`, `units.chars`, `units.machine_s` w `credit-rates` (rozdział „Kredyty, rezerwacje i doładowania”); `nexus-audio` tworzy rezerwację `kind=tool` na żądanie | `docs/architecture/audio.md`, `docs/architecture/video.md`, `docs/architecture/ai.md`, `docs/architecture/billing.md` |
| Nexus Wallet | przepływ Portalu `subscription_cancel`; adresy `<adres Home>/billing?action=…`; transakcje z `GET /api/billing/v1/transactions` (rozdział „Nexus Wallet jako widok klienta”); świeże logowanie po stronie `nexus-billing`: `401 wymagane-logowanie` z `reason=reauthentication` i `max_age=600` (`docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”) | `docs/architecture/wallet.md` |
| doładowanie | `<DANACO_NEXUS_2_BILLING_HOME_URL>/billing?action=top_up`; powrót `…/billing?checkout=success&action=top_up&session_id=…` | `docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdziały „Kontrakt kredytów dla usług Premium (rezerwacja, obciążenie, idempotencja, limity w trakcie)” i „Architektura” |
| przydział startowy przy pierwszej rezerwacji | brak (rozdział „Subskrypcje i okresy rozliczenia”); zachowanie dzisiejszego kodu opisuje wyłącznie stan wyjściowy | `docs/architecture/billing.md`, rozdział „Kontrakt kredytów dla usług Premium (rezerwacja, obciążenie, idempotencja, limity w trakcie)” |
| model danych i webhooki | `credit_notes`, `subscriptions.consents`, `stripe_events.source`, `invoices.ksef_*`, `billing.credit_note.issued`, 12 typów webhooków (rozdziały „Faktury, zwroty i VAT”, „Webhooki, ponawianie i uzgadnianie ze Stripe”, „Interfejsy i model danych (wersja wiążąca)”) | `docs/architecture/billing.md`, plan wykonawczy `billing` (poza repozytorium) |
| procesy `nexus-billing` | `api` i `webhooks` (pętla wygaszania rezerwacji w `danaco-nexus-billing-webhooks`); `source` zdarzeń = `nexus-billing/webhooks` albo `nexus-billing/api` | plan wykonawczy `billing` (poza repozytorium), `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja” |
| katalog zdarzeń `billing.*` | 14 typów (z `billing.credit_note.issued`) | `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu” |
| most monolitu | krok „Most przejściowy monolitu Nexus AI” przed `migracja.18` | plan wykonawczy `billing` (poza repozytorium), plan wykonawczy `overview` (poza repozytorium) |

## 16. Przeniesienie `backend/nexus/platnosci` do `nexus-billing`

### 16.1 Procedura

| Krok | Działanie | Kryterium |
|---|---|---|
| 1 | Klon roboczy Nexus 1.0 w katalogu potoku (`<katalog potoku>/runs/`), `git filter-repo` z zachowaniem historii ścieżek: `backend/nexus/platnosci/`, `backend/nexus/lejek/`, `backend/nexus/models/lejek.py`, `backend/nexus/models/grupy.py`, `backend/nexus/api/modules/platnosci.py`, `api/modules/lejek.py`, `kontrole/platnosci.py`, `kontrole/pulapy.py`, `backend/tests/test_platnosci*.py`, `test_kredyty.py`, `test_pulapy.py`, `test_lejek.py`, `test_grupy.py`, `docs/platnosci/`; `--path-rename backend/nexus/:apps/api/src/nexus_billing/legacy/`, `backend/tests/:tests/legacy/` | `git log --follow` na `apps/api/src/nexus_billing/legacy/platnosci/kredyty.py` pokazuje historię z Nexus 1.0 |
| 2 | Wypchnięcie jako pierwszy commit `nexus-home/kod/plany-i-platnosci` na gałęzi `wydzielenie`, potem nałożenie szablonu repozytorium `nexus-platform/szablon-repozytorium/` (kontrola jakości, `pyproject.toml`, `.python-version` = `3.12`) | PR `wydzielenie` — `main` z zieloną kontrolą jakości (testy dziedziczone uruchomione na atrapie bazy) |
| 3 | Przeniesienie modułów z `legacy/` do docelowego drzewa według tabeli w rozdziale „Plik po pliku” (jeden PR na moduł), z usunięciem `legacy/` po ostatnim | `legacy/` nie istnieje; 117 testów `test_platnosci.py` + `test_kredyty.py` + `test_platnosci_wyscig.py` + `test_pulapy.py` + `test_lejek.py` zielone na nowych trasach |
| 4 | W Nexus 1.0 pliki `platnosci/` zostają do okna przełączenia tożsamości, płatności i profilu Home (monolit sprzedaje do tego okna); od tego okna most `zdalne.py` (rozdział „Most przejściowy dla monolitu Nexus AI”); usunięcie z monolitu z jego wygaszeniem | po tym oknie `grep -r 'platnosci_kredyty' backend/nexus` w monolicie = tylko ścieżki tylko do odczytu |

### 16.2 Plik po pliku

| Źródło (`backend/nexus/platnosci/`) | Wiersze | Decyzja | Cel w `apps/api/src/nexus_billing/` |
|---|---|---|---|
| `klient.py` | 258 | przechodzi + 9 metod, ponawianie, wersja | `stripe/client.py` |
| `podpis.py` | 82 | przechodzi + lista sekretów | `stripe/signature.py` |
| `konfiguracja.py` | 208 | przechodzi ze zmianami (`DANACO_NEXUS_2_BILLING_*`, `$CREDENTIALS_DIRECTORY`, kwoty z cennika) | `config.py` |
| `model.py` | 142 | przechodzi (nazwy angielskie, tabele z rozdziału „Model danych — tabele kluczowe (DDL Alembic, PostgreSQL 18)”) | `models/` |
| `plany.py` | 263 | wydzielić: ceny — `catalog/cennik.json`; limity — `entitlements/catalog/tiers.yaml`; `bez_limitu` — `internal_unlimited` z `source='operator'` | `catalog/` |
| `stany.py` | 293 | przechodzi | `subscriptions/states.py` |
| `uslugi.py` | 1 076 | przechodzi, podział | `subscriptions/{checkout,portal,plan_change,coupons}.py`, `invoices/service.py` |
| `zdarzenia.py` | 739 | przechodzi ze zmianami (+3 typy, `nexus_sub`, uzupełnianie luk) | `webhooks/{intake,processor,retry,handlers,backfill,reconcile}.py` |
| `kredyty.py` | 475 | przechodzi i rozbudować (rezerwacje, `units`, `unpaid`, wyścig) | `credits/{ledger,rates,reservations,top_ups}.py` |
| `pulapy.py` | 88 | przechodzi | `credits/run_caps.py` |
| `alarm_przydzialu.py` | 116 | przechodzi | `checks/payment_without_grant.py` |
| `grupy.py` | 520 | wydzielić: miejsca i konto rozliczeniowe — `groups/`; zaproszenia i skład — `nexus-workspace`; organizacje — `nexus-identity` | `groups/` |
| `uprawnienia.py` | 233 | wydzielić: limity — `entitlements/engine.py` (rozstrzygnięcie „Model uprawnień Free/Premium”); teksty komunikatów — aplikacje i `nexus-design` | `entitlements/` |
| `powiadomienia.py` | 907 | wydzielić: dane do wiadomości — `events/payloads.py`; wysyłka i szablony — centrum powiadomień (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) | `events/payloads.py` |
| `fakty.py` | 1 298 | wydzielić: fakty planów — `catalog/facts.py`; skanowanie tekstów innych repozytoriów — wygasić | `catalog/facts.py` |
| `publikacja.py` | 231 | przenieść | `nexus-builder` (`limits.py`) |
| `__init__.py` | 20 | wygasić | — |

Poza katalogiem: `frontend/src/platnosci/*` — `nexus-home/nexus-home-app/apps/home-web/src/features/plan/` (`Grupa.tsx` wygasa; członkowie organizacji Business w `nexus-workspace`); `frontend/src/modules/platnosci/index.tsx` — wygasić; `deploy/zapisz-stripe.sh` — wygasić na rzecz `serwer/sekrety.py`; `api/modules/nexus_one.py:50–70` (saldo dla Nexus One) — wygasić, Nexus One czyta `GET /api/billing/v1/credits`; `danaco-nexus-pl/src/dane/cennik.json` — `nexus-billing/config/catalog/cennik.json`.

## 17. Wpływ na aplikacje i usługi

| Składnik | Co się zmienia | Co musi zrobić | Krok zależny |
|---|---|---|---|
| `nexus-home` | ekran „Plan i płatności” (`/billing`) z plików `frontend/src/platnosci`; BFF `home_api.plan` | obsługa `?checkout=success\|cancel`, `?action=buy\|change\|cancel\|payment_method_update\|top_up`, `return`; świeże logowanie przed zapisem (`prompt=login`, `max_age=600`); klient `@nexus/billing-client`; wybór okresu i kwota z VAT przed Checkout | krok „Plan i płatności w `features/plan`” planu `home` po kroku „`@nexus/billing-client`, przekazanie komponentów do Home” |
| `nexus-identity` | oświadczenia `nexus_plan`, `nexus_active`, `nexus_tier` z migawki | konsument `billing.entitlements.changed`; klient `nexus-billing-service` z zakresem `nexus.identity.internal`; klienci usług z `nexus.billing.internal`; `auth_time` w tokenie | krok „Rejestr klientów i serwerów zasobów w bazie” planu `tozsamosc`, krok „Silnik migawki dla stanów konta i subskrypcji” |
| `nexus-wallet` | widok bez zapisu | ustalenia z rozdziału „Stan ujednolicenia innych dokumentów” (Nexus Wallet); trasy z rozdziału „Nexus Wallet jako widok klienta”; reakcja na `billing.credit_note.issued` | plan `wallet` po kroku „`@nexus/billing-client`, przekazanie komponentów do Home” |
| `nexus-website` | ceny z artefaktu `nexus-billing` | budowa kopiuje `dist/catalog/cennik.json` z wersji w `components.lock.json`; kontrola jakości `ceny-zgodne` (suma SHA-256) | kroki „Porządek repozytorium”, „Potok”, „Dane” planu `witryna` po kroku „Katalog” |
| `nexus-agent` | rozliczenie przebiegów i zadań | kontrakt kredytów z rozdziału „Kontrakt kredytów dla usług Premium (rezerwacja, obciążenie, idempotencja, limity w trakcie)” + `units.machine_s` w zadaniach; ustalenia z rozdziału „Stan ujednolicenia innych dokumentów” (trasy, jedna rezerwacja) | krok „Rozliczenie” planu `agent-nexus` po kroku „Paczka kontraktowa dla usług Premium” |
| `nexus-ai` | szybka akcja, narzędzia bez rozmowy (Tłumacz, OCR) | rezerwacje `quick_action`/`tool` | plan `ai` po kroku „Paczka kontraktowa dla usług Premium” |
| `nexus-audio` | jedyne źródło zużycia głosu | rezerwacja `tool` na żądanie (`audio_transcription`, `audio_speech`), `capture` z `units` | krok „Kredyty i limity” planu `audio` po kroku „Paczka kontraktowa dla usług Premium” |
| `nexus-video`, `nexus-studio`, `nexus-builder`, `nexus-agents` | zadania przez `nexus-agent` | `billing.service` i `units` w zleceniu zadania; Studio: rezerwacje `tool` dla Obrazów i Wycinania | po kroku „Rozliczenie” planu `agent-nexus` |
| `nexus-workspace` | organizacje Business | `billing.entitlements.changed` (`tier=business`) | krok „Zespół organizacji Business” planu `workspace` po kroku „Organizacje Business” |
| aplikacje Free z limitami (`cloud`, `mail`, `photos`, `chat`) | bez kredytów (Free bez AI) | tylko liczniki i rezerwacje limitów modułu `entitlements` (rozstrzygnięcie „Model uprawnień Free/Premium”) | — |
| `nexus-platform` | sekrety, jednostki, Caddy, panel operatora | manifest `deploy/sekrety.json` (+ `ksef-token` przy sprawie „KSeF” = tak); wpis rejestru (porty 9230–9232); adaptery panelu na `GET /api/billing/v1/internal/accounts/{sub}`, kolejki | kroki „Sekrety” i „Usługi per składnik fundamentu” planu `platforma` |
| centrum powiadomień (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) | wiadomości o płatnościach | konsument `billing.*` z szablonami z `powiadomienia.py` (`okres-probny-konczy-sie`, `platnosc-wymaga-potwierdzenia`, `odnowienie-wkrotce`, `dostep-konczy-sie`, `dostep-wyczerpany`) + nowy `nota-korygujaca` | rozstrzygnięcie „Powiadomienia w ekosystemie Nexus” |
| `migracja` | import i przełączenie | trasy `/api/billing/v1/internal/import/*`; mapa planów `bez_limitu→internal_unlimited`, pozostałe — `free` (brak płacących klientów); okresy `miesiac→month`, `rok→year`; włączenie `DANACO_NEXUS_2_REMOTE_CREDITS=1` w oknie przełączenia tożsamości, płatności i profilu Home | `migracja.18` |
| Nexus 1.0 (monolit, przejściowo) | most rozliczeń | moduł `platnosci/zdalne.py` (rozdział „Most przejściowy dla monolitu Nexus AI”) | krok „Most przejściowy monolitu Nexus AI” |

## 18. Kroki wdrożenia, kryteria i nakład

Kroki od „Szkielet `nexus-billing`” do „Most przejściowy monolitu Nexus AI” (identyfikatory w kolumnie „Krok”) z plan wykonawczy `billing` (poza repozytorium), część „Płatności, kredyty i rozliczenia”, obowiązują z pełnymi kryteriami; poniżej skrót kryterium i **przyrosty nakładu z tego rozwiązania** (liczone wyłącznie w składniku `platnosci`, rozstrzygnięcie wiążące „Nakład liczony raz”; plan składnika zawiera je w sumie 63,5 osd). Kolejność wykonania — plan wykonawczy `billing` (poza repozytorium), rozdział „Repozytorium i potok wydań”. Kontrola jakości CI: pytest na PostgreSQL 18, ruff, mypy `--strict`, vitest klienta TS, `oasdiff breaking`, `schemathesis`, gitleaks, osv-scanner.

| Lp. | Krok | Zakres | Kryterium ukończenia (maszynowe) — skrót | Osobodni (bez tego rozwiązania) | Przyrost z tego rozwiązania (w planie) |
|---|---|---|---|---|---|
| 1 | `platnosci.P01` | szkielet, trzy aplikacje FastAPI, Alembic, jednostki w trzech środowiskach | CI zielone; `uslugi przelacz billing --srodowisko test\|przedsionek` kod 0; trasa usługi na porcie publicznym — 404; test idempotencji (replay, 422, 409) | 3 | — |
| 2 | `platnosci.P02` | `KlientStripe`, podpis z dwoma sekretami | testy `MockTransport`; podpis starym i nowym sekretem przyjęty; `rk_live_` na `test`/`przedsionek` — kod 78; **zmiana w tym rozwiązaniu:** brak `DANACO_NEXUS_2_BILLING_STRIPE_API_VERSION` — kod 78; 429/503 ze Stripe ponowione 3 razy z tym samym `Idempotency-Key`; `Stripe-Should-Retry: false` — bez ponowienia | 2 | +0,5 |
| 3 | `platnosci.P03` | katalog, `cennik.json`, kontrola cen, `dist/catalog/cennik.json` | `check-jsonschema`; cena niezgodna — `sellable=false` i `ready` błąd; brak liczb limitów w pliku źródłowym; **zmiana w tym rozwiązaniu:** kody planów z rozdziału „Katalog i plany”, `stripe-prices.<srod>.json` | 3 | — |
| 4 | `platnosci.P04` | model danych, trasy importu | import danych syntetycznych inwentarza (23/81/128) zgodny; drugi import bez zmian; `alembic heads` = 1; **zmiana w tym rozwiązaniu:** tabela `credit_notes`, kolumny z rozdziału „Interfejsy i model danych (wersja wiążąca)” | 3 | — (w ramach kroku) |
| 5 | `platnosci.P06` | webhooki, dziennik, ponawianie, 10 typów | nagrane zdarzenia: każdy typ — oczekiwany stan; duplikat bez zmian; odwrotna kolejność — stan nowszy; obce — `skipped`; przerwanie procesu — jeden przydział | 4 | +1: **zmiana w tym rozwiązaniu** 12 typów; pętla uzupełniania: zdarzenie usunięte z ruchu webhooka (atrapa `list_events`) przetworzone ≤ 15 min, `source='poll'`; uzgadnianie: rozjazd `status` w atrapie — naprawiony i wpis w dzienniku |
| 6 | `platnosci.P09` | subskrypcje, Checkout (miesiąc i rok), Portal, zmiana planu | 117 przeniesionych testów zielonych; cena i adres od klienta ignorowane; E2E zakupu na przedsionku (karta `4242…`) — `active` ≤ 30 s | 5 | +1: **zmiana w tym rozwiązaniu** `POST /checkout-sessions` z `auth_time` starszym niż 600 s — `401 wymagane-logowanie`, `reason=reauthentication`; `consents`; **04.10.2026** ceny roczne (11 × miesiąc) |
| 7 | `platnosci.P05` | księga kredytów | Hypothesis 500 przykładów: `balance = Σ delta`, `balance ≥ 0`; test wyścigu (50 równoległych pierwszych przydziałów) | 3 | — |
| 8 | `platnosci.P07` | rezerwacje, obciążenia, przelicznik, pułapy | testy kontraktowe kredytów zielone; `schemathesis` 0 błędów | 6 | +0,5: **zmiana w tym rozwiązaniu** `units` w `capture`/`heartbeat`; test: `capture` z `units.audio_s=61` — 2 kredyty, `details.rates_version` zapisane; `GET credit-rates?service=audio` zwraca `units.*`; bez limitu prac w trakcie |
| 9 | `platnosci.P08` | paczka kontraktowa dla usług Premium | test kontraktowy `nexus-agent` przeciw atrapie zielony; **zmiana w tym rozwiązaniu:** scenariusze `units` w `contracts/credits/` | 2 | — |
| 10 | `platnosci.P10` | zdarzenia, `entitlements`, usuwanie konta | K12; restart między zapisem a publikacją nie gubi zdarzenia; pełna migawka w `billing.entitlements.changed` | 4 | — |
| 11 | `platnosci.P11` | organizacje Business (projekcja `org_roles`) | `membership_changed` — `org_roles` i migawka z `org_id`; konto innego planu — 402 `plan_not_business`; 0 zdarzeń `billing.seat.*` i `billing.group.*` | 1 | — |
| 12 | `platnosci.P12` | faktury, VAT (konfiguracja Stripe dla Checkout i zmiany planu), lejek, raport marży | `test_lejek.py` zielony; timer `enabled` na `test` i produkcji | 3 | +2: **zmiana w tym rozwiązaniu** `credit_note.created` — wiersz `credit_notes` i `billing.credit_note.issued`; `charge.refunded` — `GET /transactions` z `kind=refund`; trzy tryby `DANACO_NEXUS_2_BILLING_TAX_MODE` — test parametrów Checkout dla każdego; +1 (04.10.2026): VAT 23 % `exclusive` — Checkout i podgląd zmiany planu z kwotą z VAT |
| 13 | `platnosci.P13` | `@nexus/billing-client`, przekazanie komponentów do Home | typy bez błędów; vitest każdej trasy; test kontraktowy BFF Home | 2 | — |
| 14 | `platnosci.P14` | sekrety, manifest, runbook | 10 przypadków `sekrety.py`; `nexus-doctor --kontrola sekrety --skladnik billing` — `OK` | 2 | — |
| 15 | `platnosci.P16` | obserwowalność, kontrole, widok konta operatora | `abandoned` — `ready` 503; metryki pod 9231; test kontraktowy panelu | 3 | — |
| 16 | `platnosci.P15` | tryb cienia 7 dni | `shadow-compare` = 0 różnic przez 7 dni | 3 | — |
| 17 | **`platnosci.P19`** | most przejściowy monolitu (rozdział „Most przejściowy dla monolitu Nexus AI”) w repozytorium Nexus 1.0 | E2E na przedsionku ekosystemu: przebieg monolitu obciąża `nexus_billing_test` raz na segment; 0 nowych wierszy `platnosci_kredyty_ruchy` po włączeniu przełącznika; testy kontraktowe kredytów na trasach monolitu; przełącznik wyłączony — zachowanie dzisiejsze (test regresji `test_kredyty.py` zielony) | — | +4 |
| 18 | `platnosci.P17` | wydanie: przedsionek repozytorium — produkcja wewnętrzna — przedsionek ekosystemu | dym przedsionka; artefakt z SHA-256; witryna bierze `cennik.json` z artefaktu; E2E przez prawdziwy Nexus Home | 2 | — |
| 19 | `platnosci.P18` | przełączenie produkcji w oknie przełączenia tożsamości, płatności i profilu Home (wykonuje `migracja`) | `shadow-compare` 0; 24 h: 0 `failed`/`abandoned`; webhook Nexus AI — 410; **zmiana w tym rozwiązaniu:** `DANACO_NEXUS_2_REMOTE_CREDITS=1` i pierwszy przebieg produkcji obciąża `credit_ledger` | 2 | — |
| | | **Razem część „Płatności, kredyty i rozliczenia”** | | **53** | **+9 — 62 (wartość planu składnika)** |
| warunkowo | `platnosci.P20` | KSeF (sprawa „KSeF” = tak): `invoices/ksef.py`, sekret `ksef-token`, kolejka operatora | faktura B2B testowa przyjęta w środowisku testowym KSeF, numer zapisany w `invoices.ksef_number`; odrzucenie — `ready` ostrzeżenie i pozycja w `queues` | — | +6 |

Wpływ na harmonogram: przyrosty są w planie składnika i w harmonogramie planu głównego (część „Płatności, kredyty i rozliczenia” jednym wykonawcą w dniach 24,5–98,5; kontrakt kredytów, krok „Paczka kontraktowa dla usług Premium”, w dniu 49,5; plan wykonawczy `overview` (poza repozytorium), rozdział „Ścieżka krytyczna”). Drugi wykonawca tej części przyspiesza kontrakt kredytów do dnia 44 (plan wykonawczy `overview` (poza repozytorium), rozdział „Ścieżka krytyczna”). Krok „Most przejściowy monolitu Nexus AI” wykonuje w dniach 75,5–79,5 wykonawca monolitu (po kroku „Paczka kontraktowa dla usług Premium”); warunek okna przełączenia tożsamości, płatności i profilu Home: ten krok zielony na przedsionku ekosystemu przed `migracja.18`.

**Wydanie:** gałąź kroku — kontrola jakości na serwerze — scalenie lokalne do `main` — artefakt `<RRRRMMDD>-<GGMMSS>-<commit>` (koło Pythona, `dist/catalog/cennik.json`, `openapi/openapi.json`, migracje, jednostki, `deploy/sekrety.json`) — przedsionek repozytorium `billing.przedsionek.danaco-nexus.pl` (Stripe test, własny punkt webhooka, porty 9235/9236) — produkcja wewnętrzna (`rejestr/skladniki/billing/kanaly/wewnetrzna`) — aktualizacja wpisu aplikacji w zamku ekosystemu (`components.lock.json`, `start_order` 20) — przedsionek ekosystemu `test` (9237/9238) — produkcja publiczna w oknie przełączenia tożsamości, płatności i profilu Home.

## 19. Ryzyka

| Ryzyko | Skutek | Postępowanie |
|---|---|---|
| Wspólne konto Stripe z danaco-lex.pl i e-kancelaria.app (sprawa „Konto Stripe”) | klucz ograniczony widzi cudze obiekty; obce zdarzenia; wspólny limit zapytań | decyzja w sprawie „Konto Stripe” przed krokiem „Wydanie”; do tego czasu filtr `skipped` (`reason=foreign`) i test na nagranym obcym zdarzeniu |
| Nieustalony status VAT i KSeF (sprawy „Status VAT spółki” i „KSeF”) | sprzedaż B2B bez KSeF przy czynnym VAT — naruszenie obowiązku fakturowania | tryb `DANACO_NEXUS_2_BILLING_TAX_MODE` wybierany przed krokiem „Faktury, VAT (konfiguracja Stripe dla Checkout i zmiany planu), lejek, raport marży”; sprzedaż live dopiero po decyzji (sprawa „Tryb live przed oknem przełączenia tożsamości, płatności i profilu Home”) |
| Zerowy zapas łańcucha `nexus-billing` — uprawnienia (kroki od „Silnik migawki dla stanów konta i subskrypcji” do „Reguła zakresów i przypadki oświadczeń dla `nexus-identity`”) — Nexus Home do okna przełączenia tożsamości, płatności i profilu Home | każde opóźnienie przesuwa to okno | codzienny raport kroków łańcucha; drugi wykonawca części „Płatności, kredyty i rozliczenia” (plan wykonawczy `overview` (poza repozytorium), rozdział „Ścieżka krytyczna”) |
| Rozjazd ksiąg monolitu i `nexus-billing` po oknie przełączenia | podwójne albo brakujące obciążenia | krok „Most przejściowy monolitu Nexus AI” jako warunek okna; kontrola `ksiega` i `shadow-compare` |
| Utracone webhooki (konfiguracja punktu, awaria Caddy, okno przełączenia tożsamości, płatności i profilu Home) | brak przydziału po płatności, zły stan planu | uzupełnianie luk co 15 min, uzgadnianie dobowe, alarm „płatność bez przydziału” > 60 min |
| Zmiana wersji API Stripe | inny kształt obiektów | przypięty `Stripe-Version`, nagrane zdarzenia w tej wersji, aktualizacja wersji tylko PR-em z nowym nagraniem |
| Ceny w panelu Stripe niezgodne z `cennik.json` | plan niesprzedawalny | kontrola cen przy starcie i w `ready`; zmiana cen = PR + cena w panelu przed wydaniem |
| Ceny netto na witrynie a prawo konsumenckie | reklamacje klientów indywidualnych | kwota z VAT na ekranie zakupu i w Checkout przed zapłatą (decyzja właściciela 04.10.2026) |
| Termin usług Premium (kroki „Rozliczenie” planu `agent-nexus` i „Kredyty i limity” planu `audio`) przed krokiem „Paczka kontraktowa dla usług Premium” | testy kontraktowe bez atrapy | atrapa `nexus-billing-contract` z tego kroku odrzuca trasy spoza kontraktu (404) |
| Sprzedaż w sklepach (sprawa „Sprzedaż w sklepach” z `docs/architecture/billing.md`) | prowizja sklepu 15–30%, osobne rozliczenia | rozstrzygnięte 04.10.2026: Google Play Billing (krok „Sprzedaż w Google Play”) i App Store (krok „Sprzedaż w App Store”); jedna aktywna subskrypcja na konto niezależnie od kanału |
| Kumulacja kredytów bez granicy (sprawa „Kumulacja kredytów z planu”) | rosnące zobowiązanie wobec klientów nieaktywnych | decyzja przed krokiem „Księga kredytów”; granica konfigurowalna (`DANACO_NEXUS_2_BILLING_PLAN_CREDIT_CAP_PERIODS`) |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

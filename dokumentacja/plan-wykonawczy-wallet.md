# Plan wykonawczy — Nexus Wallet (`wallet`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy okien O1–O3, kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `plan-wykonawczy-wallet.md` (para: `architektura-wallet.md`) |
| Składnik | `wallet` — Nexus Wallet, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-wallet/kod` (repozytorium wewnętrzne aplikacji `nexus-wallet`; w `DanacoGroup/danaco-nexus-2.0` jako `nexus-wallet/` przez git subtree) |
| Pozycja w tabeli składników | `n = 14` (`architektura-nexus.md` rozdz. 0.3); wartości — `architektura-wallet.md` rozdz. 0 |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne i oznaczenia

Plan stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A) oraz kontrakt aplikacji Free i transport zdarzeń z `solutions/04-r04.md`; wartości składnika podaje `architektura-wallet.md` rozdz. 0. Kroki mają identyfikatory `wallet.01` …; zależności od innych planów zapisano identyfikatorami ich kroków (`architektura-nexus.md` rozdz. 0.5). Treść kroków innych składników — rozdz. 6.1.

Krok `wallet.13` (dokumenty dla Nexus Search) jest **warunkowy**: wykonuje się go tylko po decyzji właściciela O-05 „indeksować przepustki” (`plan-wykonawczy-nexus.md`, sprawa D36; rekomendacja: poza indeksem). Kolejność wykonania: `wallet.01` → `.02` → `.03` → `.04` → `.05` → `.06` → `.07` → (`.13`) → `.08` → `.09` → `.10` → `.11` → `.12`.

## 1. Kroki

| Nr | Krok | Wynik | Kryterium ukończenia (sprawdzalne maszynowo) | Zależność | Osobodni |
|---|---|---|---|---|---|
| `wallet.01` | Szkielet repozytorium, kontrola jakości, szkielet usługi, BFF i weryfikacja tokenów | repozytorium z szablonu, kontrola jakości na serwerze (profile python, node, free), `app.py` (9340) i `internal_app.py` (9341), `/health/live`, `/health/ready`, moduł `bff` (logowanie `nexus-wallet-web`, sesja w Valkey, ciasteczko `__Host-nexus_wallet_session`, `/shell/context`), baza i role z rejestru | CI zielone na `main`; `conformance/service` (S1–S15) zielony; test: token podpisany obcym kluczem → 401, token bez `nexus.wallet.read` → 403, ważna sesja → 200 na `/summary` (atrapa billing); żądanie `POST` bez `X-Nexus-Request` → 403; odpowiedzi BFF bez tokenów; `GET /health/ready?rodzaj=lekka` → 200 z kontrolami `postgres`, `valkey`, `valkey-events`, `jwks`; po zatrzymaniu bazy → 503; z zewnątrz `/health/*` i `/api/wallet/v1/internal/*` → 404; `alembic upgrade head` i `downgrade base` na pustej bazie | `platforma.W04`, `platforma.W06`, `platforma.E24`, `platforma.E17`, `tozsamosc.05`, `tozsamosc.07`, `home.15`, `r04.K07`, `r04.K08` | 4 |
| `wallet.02` | Odczyt `nexus-billing` i testy kontraktowe | `billing.py` na `nexus-billing-client` (Python, z `openapi/openapi.json`); `contracts/oczekiwania/billing.json` | `pytest tests/contract` przeciw atrapie `nexus-billing-contract` — wszystkie trasy `GET` z architektury rozdz. 3.1 zgodne; `nexus-wydania ekosystem oczekiwania` lokalnie: 100% oczekiwań spełnionych; zmiana schematu billing łamiąca kontrakt czerwieni CI Wallet | `wallet.01`, `platnosci.P08` | 2 |
| `wallet.03` | Pulpit, subskrypcja, plany (widok) | `/summary`, `/subscription`, `/plans`; własne widoki tylko do odczytu (stany z `state`, w tym członek organizacji Business) | testy widoków dla wszystkich kodów stanu z `nexus-billing`; E2E: konto Free widzi „Nexus Free” i przycisk „Zobacz planm” prowadzący na `{home}/premium?from=wallet`; klucz `wallet:summary:{sub}` bez pola `payment_method` (test) | `wallet.02`, `platnosci.P09`, `design.06` | 4 |
| `wallet.04` | Metody płatności i faktury (widok) | `/payment-methods`, `/invoices`, `/invoices/{id}`, `/invoices/{id}/pdf` (303), `/invoices/{id}/pay` (303) | E2E na Stripe w trybie testowym (przedsionek `nexus-billing`): zakup przez `{home}/billing` kartą `4242 4242 4242 4242` → Wallet pokazuje `visa ••4242`; zmiana karty w portalu przez Home na `5555 5555 5555 4444` → Wallet pokazuje `mastercard ••4444`; karta `4000 0000 0000 0341` → faktura `open`, „Zapłać” prowadzi na `invoice.stripe.com`; `/pdf` ma `Cache-Control: no-store`, adres nie trafia do bazy ani Valkey; `test_no_card_data.py` zielony | `wallet.03`, `platnosci.P09`, `platnosci.P12`, `home.09` | 2 |
| `wallet.05` | Zakres pracy i historia transakcji | `/credits`, `/credits/history`, `/transactions` | konto Free → `/credits` `{"available": false}`, `/credits/history` → 402 `wymagany-premium` zgodny ze schematem problemu; E2E Premium: przedłużenie dostępu przez Home kartą testową → pozycja `top_up` w `/transactions`; zwrot w Stripe → pozycja `refund`; historia zakresu bez liczb kredytów | `wallet.04`, `platnosci.P09`, `platnosci.U04` | 2 |
| `wallet.06` | Zdarzenia i cykl życia konta | `event_outbox` z przekaźnikiem, `processed_events`, `account_deletions`, `export_parts`; grupa `wallet.events` (`billing.*`, `identity.account.deleted`, `identity.account.export_requested`); typy `wallet.*` w rejestrze; `lifecycle/deletion.py`, `lifecycle/export.py` | `nexus-contract check-events` kod 0; to samo `billing.subscription.changed` dostarczone 2 razy → jedna obsługa, klucz `wallet:summary:{sub}` usunięty; `stripe trigger invoice.payment_failed` na przedsionku → `billing.payment.failed` odebrane przez `wallet.events`; `conformance/account-deletion` (`r04.R10`): `identity.account.deleted` → potwierdzenie `receipts/wallet` z `result=deleted` ≤ 15 min, 0 wierszy konta w `wallet_passes`, `wallet_pass_reminders`, `wallet_preferences`, powtórzenie z tym samym `deletion_id` → bez drugiego skutku, konto nieznane → to samo potwierdzenie, baza zatrzymana → brak `XACK` i ponowienie, token usuniętego `sub` → 401 `konto-nieaktywne`; `conformance/account-export` (`r04.R11`): `PUT …/parts/wallet` z `Repr-Digest` zgodnym z treścią, `passes.json` z odszyfrowanymi kodami, powtórzenie → 200, konto bez przepustek → ZIP z samym `README.txt` | `wallet.03`, `r04.R02`, `r04.R04`, `r04.R10`, `r04.R11`, `platnosci.P10`, `tozsamosc.16` | 4 |
| `wallet.07` | Przepustki: model, API, szyfrowanie, import, PDF w Cloud | tabele, `/passes*`, `crypto.py`, `validation.py`, `pkpass.py`, `ticket_pdf.py`, `cloud_client.py`; lista i karta pełnoekranowa z `bwip-js`; zapis PDF według architektury rozdz. 3.5 | pytest: zapis i odczyt z kluczem, odczyt bez klucza → błąd, rotacja klucza na 1000 wierszach bez utraty; `4111111111111111` → 422 `walidacja`, EAN-13 `5901234123457` przyjęty; import próbnego `.pkpass` → przepustka z kodem; archiwum z wpisem `../x` → 422; Playwright: zrzut karty z kodem QR dekodowany przez `zxing` = wartość wejściowa; test `cloud_client`: żądanie z sesją konta A nie tworzy wywołania z `sub` konta B; E2E z `nexus-cloud` z `cloud.12`: PDF 2 MB → 200, plik `/Wallet/<pass_id>.pdf` z `sha256` równym skrótowi, wpis w `service_writes` z `client_id = nexus-wallet-service`; `GET …/ticket-pdf` zwraca identyczne bajty; plik 11 MB → 413 bez wywołania Cloud; konto Free z zajętością 49,5 MB i PDF 1 MB → 429 `limit-planu` bez przesłania treści; plik EICAR z nagłówkiem `%PDF-` → 422 i brak pliku w `/Wallet/`; trwałe usunięcie przepustki → plik w Cloud 404; 101. przepustka w Free → 429 `limit-planu` | `wallet.01`, `cloud.12`, `tozsamosc.05`, `platnosci.U04` | 6 |
| `wallet.13` | **Warunkowy (O-05):** dokumenty dla Nexus Search | trasy `search-documents` na porcie 9341, publikacja `wallet.pass.created`, `.updated`, `.deleted` | `nexus-search-contract test --base-url http://127.0.0.1:9346` zielony; odpowiedź bez `barcode_value*`, `member_number*`, `notes`, `cloud_file_id`; `user_id` innego konta → 404; przepustka usunięta miękko → 404; token bez `nexus.wallet.internal` → 403; zmiana samej wartości kodu → 0 zdarzeń `.updated`, zmiana tytułu → 1; E2E z `nexus-search`: nowa przepustka „Bilet koncert” → trafienie w wyszukiwaniu ≤ 10 s, usunięcie → brak trafienia ≤ 10 s | `wallet.07`, `search.08`, `tozsamosc.05` | 1,5 |
| `wallet.08` | Przypomnienia przepustek i powiadomienia | zegar `danaco-nexus-wallet-reminders`, `wallet_pass_reminders`, trasa `notification-previews` (kontrakt `solutions/07-r07.md`), adresy docelowe dla rodzajów `wallet.*` | test z zamrożonym czasem: bilet z `event_at` za 24 h → jedno `wallet.pass.event_upcoming` z `reminder_kind = event_24h`, ponowne uruchomienie zegara → brak duplikatu; karta z `valid_until` za 7 dni → jedno `wallet.pass.expiring`; `check-events` → 0; test dostawcy podglądu (`r07.10`): `body` ≤ 120 znaków, `user_id` innego konta → 404, odpowiedź ≤ 1 s, bez tokenu `nexus-home-service` → 401; E2E: powiadomienie `wallet.pass_event_upcoming` w centrum powiadomień z adresem `{wallet}/passes/{pass_id}` | `wallet.06`, `wallet.07`, `r07.04`, `r07.10` | 2 |
| `wallet.09` | Punkty rozszerzeń Premium | `extensions/premium.json` (4 działania, architektura rozdz. 7), `ExtensionSlot` w widokach, `POST /premium-extension-events` | `nexus-contract check-extensions` (warstwa 3) i `--manifest` kod 0; zadanie `free-no-ai` (warstwy 1–2) zielone; `premium-free-guard.spec.ts` (warstwa 4): konto Free, kliknięcie każdego działania `teaser` → 0 żądań do celów z `premium-targets.json`, jedno `POST /api/wallet/v1/premium-extension-events` z `"kind":"activated"`, przejście na `{home}/premium?from=<extension_id>`; działania `hidden` bez węzła DOM; strażnik wyjścia (warstwa 5) bez naruszeń; `wallet.premium_extension.viewed/.activated` zgodne z rejestrem | `wallet.06`, `r04.K01`–`r04.K05`, `platnosci.U09`, `design.10` | 2 |
| `wallet.10` | Interfejs w powłoce, dostępność, E2E całości | trasy `{wallet}/`, `/plan`, `/payment-methods`, `/invoices`, `/activity`, `/passes` w `@nexus/design-shell`; stany ładowania, pusty, błędu, niedostępności billing i Cloud | axe-core: 0 naruszeń WCAG 2.2 AA na 6 trasach; Lighthouse dostępność ≥ 95; pełny zestaw E2E (`wallet.03`–`wallet.09`, `wallet.13` gdy wykonany) zielony na przedsionku repozytorium; k6: 20 równoległych `PUT …/ticket-pdf` po 10 MB → wyłącznie 200 i 429, 0 odpowiedzi 5xx, RSS procesu < `MemoryMax` | `wallet.09`, `design.10`, `home.07` | 4 |
| `wallet.11` | Wydanie: przedsionek repozytorium → produkcja wewnętrzna | artefakt w rejestrze, `docs/runbook.md` (`solutions/15-r15.md`) | kontrole przejścia z rozdz. 5 (etapy 1–4) zielone; wpis artefaktu z `SHA256SUMS` i wynikami E2E; zdarzenie `platform.release.staged` z `dym.login: "ok"` | `wallet.10`, `platforma.W07`, `platforma.W08`, `platforma.W09`, `platforma.E22` | 2 |
| `wallet.12` | Budowa główna, przedsionek ekosystemu, produkcja publiczna | wersja w `components.lock.json`; Wallet na przedsionku ekosystemu i na produkcji publicznej; mapa przekierowań uzupełniona | kontrole z rozdz. 5 (etapy 5–7) zielone; `curl -I https://danaco-nexus.pl/m/platnosci` → 301 na `{home}/billing` (`migracja.14`) | `wallet.11`, `platforma.W10`, `platforma.W11`, `platforma.W12`, `migracja.14` | 2 |

## 2. Suma nakładu

| Pozycja | Osobodni |
|---|---|
| `wallet.01`–`wallet.12` | 4 + 2 + 4 + 2 + 2 + 4 + 6 + 2 + 2 + 4 + 2 + 2 = **36** |
| `wallet.13` (warunkowy, O-05) | 1,5 — razem 37,5 |

`wallet.01` (+1 względem wcześniejszego szacunku) obejmuje BFF z sesją serwerową i kontekstem powłoki; `wallet.03` (+1) — własne widoki tylko do odczytu, bo `packages/billing-ui` nie powstaje (`architektura-platnosci.md` D14). Największy krok `wallet.07` (6 osobodni) obejmuje cztery ścieżki wejścia przepustek (ręczne, obraz, `.pkpass`, PDF przez Cloud) i szyfrowanie z rotacją klucza.

## 3. Wymagania migracyjne (poza planem 2.0)

> Migracja danych z Nexusa 1.0 jest poza planem budowy Nexusa 2.0 (decyzja właściciela 07.10.2026; ewentualnie osobny projekt). Rozdział zostaje wyłącznie jako materiał informacyjny i nie jest zależnością żadnego kroku.

| Co | Skąd | Dokąd | Kolejność |
|---|---|---|---|
| Brak danych Wallet do przeniesienia | — | — | subskrypcje, faktury, kredyty przenosi `nexus-billing` (`migracja.07`); przepustek dziś nie ma |
| Adres modułu płatności | `/m/platnosci`, `/m/platnosci?zakup=…`, `?powrot=rozliczenia` | `{home}/billing` z zachowaniem zapytania | `migracja.14`, okno O1 (`migracja.18`) |
| Widok faktur | `/m/platnosci?widok=faktury` | `{wallet}/invoices` | `migracja.14` (`mapy/przekierowania.json`) |
| Odnośniki w wiadomościach o płatnościach (`platnosci/powiadomienia.py`) | `/m/platnosci` | adresy z architektury rozdz. 3.4 (`{wallet}/invoices/{id}`, `{wallet}/plan`, `{home}/billing`) | razem z przeniesieniem korespondencji do centrum powiadomień (`r07.09`) |
| Adres powrotu portalu Stripe | adres aplikacji Nexus AI | `{home}/billing` (nie Wallet) | krok operatora `architektura-platnosci.md` część P |

## 4. Ryzyka i blokady zewnętrzne

| Ryzyko / blokada | Skutek | Środek |
|---|---|---|
| Konto Stripe wspólne z innymi serwisami (`docs/platnosci/README.md` rozdz. 5; `architektura-platnosci.md` część P S1) | zmiana konfiguracji portalu dotyka innych serwisów | decyzja właściciela S1; Wallet zależy od niej tylko pośrednio (E2E `wallet.04`) |
| Dostęp do Stripe w trybie testowym z przedsionka | brak E2E `wallet.04`, `wallet.05` | E2E na przedsionku `nexus-billing` (`platnosci.P17`); Stripe CLI (`stripe listen`, `stripe trigger`) na wspólnym runnerze |
| Zmiana decyzji „Wallet tylko widok” (sprawa W-1) | `wallet.03`–`wallet.05` rozszerzają się o formularze zapisu i świeże uwierzytelnienie | ok. +3 osobodni; API odczytu bez zmian |
| Opóźnienie tras `GET /api/billing/v1/*` | `wallet.03`–`wallet.05` stoją | praca na atrapie `nexus-billing-contract`; `wallet.07`–`wallet.09` niezależne od billing |
| Opóźnienie tras usługowych Cloud (`cloud.12`) | brak PDF biletów | przepustki bez PDF działają; `ticket_pdf.py` testowany na atrapie z `contracts/oczekiwania/cloud.json`; przycisk „Dodaj PDF biletu” ukryty przełącznikiem konfiguracji do czasu `cloud.12` na przedsionku |
| Przepływ 10 MB przez backend | zużycie pamięci przy równoległych zapisach | najwyżej 4 równoczesne zapisy PDF na proces (5. → 429 z `Retry-After`); `MemoryMax` uwzględnia 40 MB buforów; test obciążeniowy w `wallet.10` |
| Format `.pkpass` | odczyt nie wymaga licencji; zapis i podpis wymagają certyfikatu Apple | Wallet tylko odczytuje |

## 5. Wydanie: przedsionek repozytorium → produkcja wewnętrzna → budowa główna → produkcja publiczna

Pojęcia i polecenia według `architektura-platforma.md` część W: artefakt `nexus-wallet` w wersji `<RRRRMMDD>-<GGMMSS>-<commit 8 znaków>`, plik przypięcia `components.lock.json`, migracje z fazą `expand` / `data` / `contract`; porty — `architektura-wallet.md` rozdz. 0.1.

| Nr | Etap | Kontrole przejścia (wszystkie maszynowe) |
|---|---|---|
| 1 | Kontrola jakości (gałąź kroku przed scaleniem do `main`) | ruff, mypy `--strict`, pytest (pokrycie ≥ 85% w `api/`, `passes/`, `events/`, `lifecycle/`, `bff/`), eslint, tsc, vitest, gitleaks, osv-scanner, Trivy, `test_no_card_data.py`, zakaz zależności `stripe`/`@stripe/*`, `check-events`, `check-extensions` (warstwa 3), zadanie `free-no-ai` (warstwy 1–2), test warstwy 5, `conformance/service`, `conformance/account-deletion`, `conformance/account-export`, `nexus-search-contract test` (gdy `wallet.13` wykonany), migracje wyłącznie `expand` do etapu 7 |
| 2 | Artefakt | koło Pythona + `.venv` z blokady, `web/dist`, `migrations/`, `contracts/`, `meta/openapi.json`, `meta/premium-extensions.json`, jednostki; `SHA256SUMS`, niezmienny |
| 3 | Przedsionek repozytorium (`wallet.przedsionek.danaco-nexus.pl`, `nexus-wallet-przedsionek`, `nexus_wallet_przedsionek`) | `nexus-wydania przedsionek wallet`: migracje `expand` kod 0; `GET http://127.0.0.1:9345/health/ready?rodzaj=ciezka` 200; test dymny z logowaniem przez BFF kontem testowym → `GET /api/wallet/v1/summary` 200; pełne E2E Playwright na Stripe w trybie testowym przeciw przedsionkowi `nexus-billing`; `premium-free-guard.spec.ts` zielony; axe-core 0 naruszeń; obserwacja 30 min bez błędów 5xx |
| 4 | Produkcja wewnętrzna | `nexus-wydania promuj wallet` → kanał `wewnetrzna`; wpis artefaktu z wynikami E2E i `dym.login: "ok"`; `platform.release.promoted`; PR `aktualizacja/wallet` do `nexus-home` |
| 5 | Budowa główna | `ekosystem sprawdz`: `check-extensions --manifest` kod 0, deklaracja scalona w `registry/extensions.json` (`r04.K06`); odwołania lejka `solutions/14-r14.md` do działań Wallet istnieją w katalogu; oczekiwania Wallet wobec `nexus-billing` i `nexus-cloud` spełnione przez wersje z tego samego zamka; schematy `wallet.*` zgodne z rejestrem; zakresy `nexus.wallet*` w rejestrze klientów `nexus-identity` |
| 6 | Przedsionek ekosystemu (`wallet.test.danaco-nexus.pl`, `nexus-wallet-test`, `nexus_wallet_test`) | migracje w kolejności `start_order` (po `nexus-billing` i `nexus-cloud`); scenariusze przekrojowe: (a) konto Free → `{wallet}/` → „Zobacz plany” → `{home}/premium?from=wallet` → `home.premium_offer.viewed` z `from = wallet` → Checkout testowy → powrót → Wallet pokazuje Premium w ≤ 30 s; (b) `stripe trigger invoice.payment_failed` → powiadomienie `wallet.payment_failed` z adresem `{wallet}/invoices/{id}`; (c) usunięcie konta testowego → potwierdzenie `receipts/wallet` w ≤ 15 min, 0 wierszy konta w `nexus_wallet_test`, `identity.account.purged`; (d) eksport konta → część `wallet` przyjęta (201) z `passes.json`; (e) PDF biletu → plik w Cloud `/Wallet/`, zajętość w `GET /api/cloud/v1/quota` wzrosła o rozmiar pliku; (f) bilet z `event_at` za 24 h (czas przedsionka przesunięty) → powiadomienie `wallet.pass_event_upcoming`; (g) gdy `wallet.13` wykonany — nowa przepustka w wynikach Nexus Search ≤ 10 s; (h) `premium-free-guard` na zbudowanym ekosystemie; Schemathesis na `/api/wallet/v1` bez błędów |
| 7 | Produkcja publiczna | `nexus-wydania ekosystem promuj`: migracje `expand` na `nexus_wallet`; przełączenie wersji i przeładowanie `danaco-nexus-wallet.target`; test dymny tylko odczytem (bez zakupu w trybie live): logowanie kontem testowym, `GET /api/wallet/v1/summary` 200, `GET /api/wallet/v1/passes` 200, `GET http://127.0.0.1:9340/health/ready?rodzaj=lekka` 200; `doctor` — porty 9340–9341 z właścicielem; `curl -I /m/platnosci` → 301; 30 min obserwacji: 0 odpowiedzi 5xx, `nexus_events_pending{group="wallet.events"}` = 0 |
| 8 | Cofnięcie | `nexus-wydania ekosystem cofnij --skladnik wallet --do <wersja>` z kontrolą `rollback_floor`; migracje wyłącznie `expand` co najmniej 7 dni po wydaniu publicznym; `contract` dopiero, gdy żadna wersja z listy cofnięć nie czyta usuwanych obiektów |

## 6. Kroki innych składników i kroki, na które czekają inni

### 6.1 Kroki innych składników używane w tym pliku

| Odwołanie | Plan | Treść kroku | Do czego potrzebne |
|---|---|---|---|
| `platforma.W04`, `platforma.W06` | `plan-wykonawczy-platforma.md` część W | wspólna kontrola jakości z profilem `free`; szablon repozytorium | `wallet.01` |
| `platforma.W07`–`platforma.W12` | jw. | artefakt i rejestr, przedsionek repozytorium, promocja, budowa główna, przedsionek ekosystemu, produkcja publiczna i cofnięcie | `wallet.11`, `wallet.12` |
| `platforma.E17`, `platforma.E22`, `platforma.E24` | `plan-wykonawczy-platforma.md` część E | `doctor` i kontrakt gotowości; przedsionek repozytorium; miejsce n = 14 (konto, baza, Valkey, Caddy, jednostki z zegarem przypomnień) | `wallet.01`, `wallet.11` |
| `tozsamosc.05` | `plan-wykonawczy-tozsamosc.md` | rejestr klientów: `nexus-wallet-web` (poufny BFF, zasoby `nexus-wallet`, `nexus-billing`), `nexus-wallet-service` (`nexus.cloud.internal`, `nexus.home.internal`, `nexus.identity.internal`), zakres `nexus.wallet.internal` dla `nexus-home-service` i `nexus-search-service` | `wallet.01`, `wallet.07`, `wallet.13` |
| `tozsamosc.07` | jw. | `nexus-identity-client` (JWKS, cofnięcia `sid`, 401 `konto-nieaktywne`) | `wallet.01` |
| `tozsamosc.16` | jw. | koordynator usunięcia i eksportu (`deletion_consumers`, `required_parts`, trasy `receipts` i `parts`) | `wallet.06` |
| `home.07`, `home.09`, `home.15` | `plan-wykonawczy-home.md` | rejestr aplikacji i panel; ekran `{home}/billing` z parametrami `action` i `return`; kontekst powłoki | `wallet.01`, `wallet.04`, `wallet.10` |
| `platnosci.P08` | `plan-wykonawczy-platnosci.md` | `openapi/openapi.json`, klient `nexus-billing-client`, atrapa `nexus-billing-contract` | `wallet.02` |
| `platnosci.P09` | jw. | subskrypcje, Checkout, Portal, metody płatności, transakcje | `wallet.03`–`wallet.05` (E2E) |
| `platnosci.P10` | jw. | zdarzenia `billing.*` w `event_outbox` | `wallet.06` |
| `platnosci.P12` | jw. | faktury z `pdf_url`, `hosted_url`, `billing.invoice.issued`/`paid` | `wallet.04` |
| `platnosci.U04`, `platnosci.U09` | jw. | API uprawnień z cechami `wallet.passes`, `wallet.import_max_bytes`, usługą `agent`; oświadczenia `nexus_plan` w tokenie | `wallet.05`, `wallet.07`, `wallet.09` |
| `cloud.12` | `plan-wykonawczy-cloud.md` | trasy usługowe `/api/cloud/v1/internal/users/{sub}/…` z korzeniem `/Wallet/` i stanem przestrzeni | `wallet.07` |
| `search.08` | `plan-wykonawczy-search.md` | pakiet `search-contract` | `wallet.13` |
| `r04.R02`, `r04.R04`, `r04.R10`, `r04.R11` | `solutions/04-r04.md` | rejestr typów; biblioteka `nexus-events`; zestawy usuwania i eksportu | `wallet.06` |
| `r04.K01`–`r04.K08` | `solutions/04-r04.md` rozdz. 15 | schemat deklaracji, wymagania slotu, `check-extensions`, generator testu warstwy 4, strażnik wyjścia, `conformance/service`, wpięcie kontraktu w szablon | `wallet.01`, `wallet.09` |
| `r07.04`, `r07.09`, `r07.10` | `solutions/07-r07.md` | API centrum powiadomień i kanał w aplikacji; wiersze katalogu rodzajów `wallet.*`; kontrakt `notification-previews` | `wallet.08` |
| `design.06`, `design.10` | `plan-wykonawczy-design.md` | `@nexus/design-react`; `@nexus/design-shell` z `ExtensionSlot`, banerem 402 i `links.premium` | `wallet.03`, `wallet.09`, `wallet.10` |

### 6.2 Kroki Nexus Wallet, na które czekają inni

| Kto czeka | Krok | Co dostarcza krok |
|---|---|---|
| `r07.09`, `r07.10` (centrum powiadomień) | `wallet.04`, `wallet.05`, `wallet.08` | adresy docelowe dla rodzajów `wallet.*`; przypomnienia i trasa podglądu |
| `tozsamosc.16` (koordynator) | `wallet.06` | potwierdzenie `receipts/wallet`, część eksportu `wallet` |
| `search.09` (tylko po O-05) | `wallet.13` | `search-documents` i `wallet.pass.*` |
| `agent-nexus` (działania Premium) | `wallet.09` | deklaracja `extensions/premium.json` |
| `witryna`, `solutions/14-r14.md` (lejek) | `wallet.03`, `wallet.09` | ekran planu z `from=wallet`; działania `teaser` |

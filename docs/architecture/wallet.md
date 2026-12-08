<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/wallet.md -->
<!-- Responsibility:   Documents wallet.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus Wallet (`wallet`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/wallet.md` (para: plan wykonawczy `wallet` (poza repozytorium)) |
| Składnik | `wallet` — Nexus Wallet, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-wallet/kod` (repozytorium wewnętrzne aplikacji `nexus-wallet`; w `repozytorium danaco-nexus-2.0` jako `nexus-wallet/` przez git subtree) |
| Pozycja w tabeli składników | `n = 14` (rozdział „Identyfikatory składników” w `docs/architecture/overview.md`); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów, kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium”) i regułę „Free bez AI” (łączniki narzędzi agenta `wallet_*` są w `nexus-agent`). Transport zdarzeń, licznik przestrzeni i kontrakt aplikacji Free opisuje `docs/adr/0004-shared-data-and-sync.md`. Cennik, plany (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) i lejek opisuje `docs/adr/0014-pricing-and-funnel.md`; Wallet jest jednym z ekranów, na których te dane są widoczne. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość dla `wallet` |
|---|---|
| Identyfikator kodu, pozycja `n` | `wallet`, 14 |
| Repozytorium | `nexus-wallet/kod` |
| Porty | produkcja 9340 (HTTP) / 9341 (wewnętrzny); przedsionek składnika 9345 / 9346; przedsionek ekosystemu 9347 / 9348 — rozdział „Porty składnika” |
| Konta, bazy, Valkey | `nexus-wallet`, `nexus-wallet-test`, `nexus-wallet-przedsionek`; bazy `nexus_wallet`, `nexus_wallet_test`, `nexus_wallet_przedsionek`; role `nexus_wallet_app`, `nexus_wallet_migrator`; klucze Valkey `wallet:*` |
| Hosty (wariant poddomen) | `wallet.danaco-nexus.pl`, `wallet.test.danaco-nexus.pl`, `wallet.przedsionek.danaco-nexus.pl`; w tekście `{wallet}` = adres Wallet etapu, `{home}` = adres Nexus Home etapu |
| Tokeny | `aud` = `nexus-wallet`; zakres aplikacji `nexus.wallet` (= `nexus.wallet.read` + `nexus.wallet.write`, załącznik „Tokeny użytkownika i oświadczenia planu”); zakres wewnętrzny `nexus.wallet.internal` z listą `x-nexus-clients`; klienci `nexus-wallet-web` (BFF), `nexus-wallet-service` |
| Zdarzenia | wydawca `wallet.*` (strumień `nexus:events:wallet`, `source` = `nexus-wallet/api` albo `nexus-wallet/reminders`); grupa odbiorcza `wallet.events`; lejek `wallet.premium_extension.viewed` / `.activated` (`POST /api/wallet/v1/premium-extension-events`) |

Architektura i plan są parą (plan wykonawczy `wallet` (poza repozytorium)). Kroki planu mają identyfikatory `wallet.01` …; kroki innych planów zapisuje się `<składnik>.<numer>`, kroki rozwiązań przekrojowych — krok „Schematy: envelope.schema.json, registry.schema.json, forbidden-fields.json”, krok „Schemat deklaracji premium-extensions.schema.json”, krok „Schemat notifications” … (rozdział „Oznaczenia kroków planów” w `docs/architecture/overview.md`).

### 0.1 Porty składnika

| Przesunięcie | Produkcja | Przedsionek składnika (`-przedsionek`) | Przedsionek ekosystemu (`-test`) | Proces i rola |
|---|---|---|---|---|
| `+0` | 9340 | 9345 | 9347 | API i BFF `/api/wallet/v1/*`, `/health/*` |
| `+1` | 9341 | 9346 | 9348 | port wewnętrzny: `/api/wallet/v1/internal/*`, `/metrics` |

Zegar przypomnień jest jednostką `oneshot` bez portu (rozstrzygnięcie „Porty”).

### 0.2 Ustalenia wspólne z innymi dokumentami

| Sprawa | Ustalenie |
|---|---|
| Źródło prawdy płatności | wyłącznie `nexus-billing` (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Styk z Nexus Wallet”); Wallet jest widokiem tylko do odczytu, zapis wykonuje ekran `{home}/billing` (krok „Plan i płatności w features/plan”) |
| Przepustki Wallet w Nexus Search | **decyzja właściciela „indeksować przepustki”** (plan wykonawczy `overview` (poza repozytorium), sprawa „Historia Nexus One w Search, przepustki Wallet w Search”); rekomendacja: poza indeksem w etapie 1 (`docs/architecture/search.md`, decyzja „wyłączenia z indeksu”). Krok „Dokumenty dla Nexus Search” jest warunkowy — wykonywany tylko po decyzji „indeksować” |
| Wstępne sprawdzenie miejsca przed zapisem PDF | `GET /api/cloud/v1/internal/users/{sub}/quota` (trasa usługowa z kroku „Trasy usługowe dla aplikacji (port wewnętrzny)”, zakres `nexus.cloud.internal`); zależność Wallet od Cloud = wyłącznie krok „Trasy usługowe dla aplikacji (port wewnętrzny)” |
| Usunięcie konta i eksport | konsument `identity.account.deleted` i `identity.account.export_requested` w grupie `wallet.events` (rozstrzygnięcia „Usunięcie konta” i „Eksport danych”, załącznik „Usunięcie konta i eksport danych”) |
| Rodzaje powiadomień | katalog `docs/adr/0007-notifications.md`, rozdział „Tożsamość, płatności, Nexus Home”: rodzaje `wallet.*` (także dla zdarzeń `billing.*`), adresy `{wallet}/…` i `{home}/billing` |
| Lejek Premium | `{home}/premium?from=<extension_id>`; z ekranu planu Wallet `from=wallet` (`docs/adr/0014-pricing-and-funnel.md`, rozdział „Parametry źródła: from i z”) |

## 1. Cel i miejsce w ekosystemie

Nexus Wallet to aplikacja obszaru „Finanse” w Nexus Home. **Nie jest źródłem prawdy płatności.** Źródłem prawdy planów, subskrypcji, faktur, metod płatności i kredytów jest `nexus-billing` (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”). Wallet jest **widokiem klienta** tych danych (trasy `GET /api/billing/v1/...`, część „Płatności, kredyty i rozliczenia”, rozdział „Styk z Nexus Wallet”) oraz samodzielnym magazynem przepustek (karty lojalnościowe, bilety), które z płatnościami nie mają związku.

Operacje zapisujące płatności (zakup Premium, zmiana planu, rezygnacja, zmiana karty, przedłużenie dostępu) **nie są wykonywane przez API Wallet**. Przyciski tych operacji prowadzą do ekranu „Plan i płatności” `{home}/billing?action=…&return=…` (krok „Plan i płatności w features/plan”), który woła trasy zapisu `nexus-billing` (część „Płatności, kredyty i rozliczenia”, rozdział „Styk z Nexus Wallet” i decyzja „Ekrany płatności wyłącznie w nexus-home”: jedna ścieżka zapisu).

Co dostaje użytkownik Free (bez AI, bez opłaty):

| Funkcja | Zakres w Free | Źródło danych |
|---|---|---|
| Plan i stan konta | nazwa planu (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”), okres (miesiąc albo rok), stan subskrypcji (tytuł, komunikat i działanie z `state`), data odnowienia lub końca, przycisk „Zobacz plany” — `{home}/premium?from=wallet` | `GET /api/billing/v1/wallet/summary`, `/subscription` |
| Metody płatności | metoda domyślna (marka, cztery ostatnie cyfry, ważność); zmiana karty — `{home}/billing?action=payment_method_update`; bez zakupu — stan pusty z wyjaśnieniem | `GET /api/billing/v1/payment-methods` |
| Faktury | lista, szczegół, pobranie PDF (przekierowanie 303 na świeży adres), przycisk „Zapłać” przy fakturze otwartej (strona faktury Stripe z `hosted_url`) | `GET /api/billing/v1/invoices`, `/invoices/{id}` |
| Zakres pracy | w Free: informacja „Zakres pracy Agenta Nexus jest częścią Nexus Premium”; w Premium pasek udziału zużycia bez liczb (`docs/adr/0014-pricing-and-funnel.md`, rozdział „Kredyty”) | `GET /api/billing/v1/credits` |
| Historia transakcji | opłaty subskrypcji, przedłużenia dostępu, zwroty, zmiany miejsc, nieudane płatności; w Free — stan pusty | `GET /api/billing/v1/transactions` |
| Przepustki | przechowywanie i okazywanie kart lojalnościowych, kart członkowskich, kuponów i biletów (kod kreskowy lub QR, PDF biletu), przypomnienia o wydarzeniu i końcu ważności | `nexus-wallet` (tabela `wallet_passes`) |

Wallet nie obiecuje płatności zbliżeniowych, nie przechowuje kart płatniczych i nie jest portfelem pieniężnym (brak salda pieniężnego, przelewów, wypłat).

### 1.1 Decyzja: przepustki i karty lojalnościowe wchodzą do Free

| Wariant | Ocena |
|---|---|
| **A. Przepustki w Free (wybrany)** | Konto Free bez zakupu ma w Wallet tylko plan Free i pustą listę faktur — bez przepustek aplikacja byłaby ekranem bez treści. Przepustki to zapis i odczyt danych z renderowaniem kodu u klienta: bez AI, bez Stripe, poza zakresem PCI DSS (karta lojalnościowa nie jest kartą płatniczą). Koszt utrzymania niski (jedna tabela, jeden zegar). PDF biletów leży w Nexus Cloud i liczy się do jednego licznika przestrzeni (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Jeden licznik przestrzeni”, składowa `cloud`). |
| B. Przepustki tylko w Premium | Odrzucony: Premium to Agent Nexus i AI, nie przechowywanie danych. |
| C. Przepustki poza zakresem 2.0 | Odrzucony: pusta aplikacja w panelu startowym obniża aktywację Free (miernik `free_activation_rate`, `docs/adr/0014-pricing-and-funnel.md`, rozdział „Mierniki”). |

Zakres przepustek w Free:
- typy: `loyalty_card`, `membership_card`, `coupon`, `ticket`, `boarding_pass` (wyłącznie jako bilet z kodem i PDF, bez integracji z przewoźnikiem);
- formaty kodów: QR, Code 128, EAN-13, PDF417, Aztec, Data Matrix — renderowane w przeglądarce biblioteką `bwip-js` (npm, MIT; wersja przypięta w `pnpm-lock.yaml` i sprawdzona w kroku „Przepustki: model, API, szyfrowanie, import, PDF w Cloud”);
- import: ręczne wpisanie, zdjęcie lub plik obrazu z kodem (dekodowanie w przeglądarce przez `BarcodeDetector`, a gdy go brak — `zxing-wasm`), plik PDF biletu (zapis do Nexus Cloud, rozdział „Zapis PDF biletu do Nexus Cloud”), plik `.pkpass` (odczyt `pass.json` i kodu; bez podpisu Apple i bez aktualizacji push przewoźnika);
- **bez** płatności, bez NFC, bez „dodaj do Apple Wallet / Google Wallet” (wymaga kont wydawcy i certyfikatów);
- limit liczby przepustek — cecha `wallet.passes` z katalogu uprawnień (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, `docs/architecture/ecosystem-structure.md`, rozdział „Limity Free”: 100 w Free); wartość nie jest zaszyta w kodzie.

## 2. Repozytorium `nexus-wallet` i moduły

Repozytorium budowane od nowa z szablonu (krok „Szkielet repozytorium”) z wpiętym kontraktem aplikacji Free (krok „Wpięcie kontraktu w szablon repozytorium”):
- backend i BFF: Python 3.12, FastAPI, SQLAlchemy 2 (async), Alembic, `httpx` — ten sam stos co `nexus-billing`; logowanie i sesja według wzorca BFF Nexus Home (moduł `auth` w `home-api`, `docs/architecture/home.md`), weryfikacja tokenów `nexus-identity-client`, odczyt `nexus-billing` klientem `nexus-billing-client` (Python, generowany z `openapi/openapi.json` — krok „Paczka kontraktowa dla usług Premium”), szkielet usługi z `nexus-app-contract` (wszystkie obowiązki szkieletu usługi);
- frontend: React + TypeScript + Vite — własne widoki tylko do odczytu (plan, faktury, metody płatności, transakcje) i przepustek; komponenty i tokeny wyłącznie z `nexus-design` (krok „@nexus/design-styles + @nexus/design-react”), osadzenie w powłoce `@nexus/design-shell` (krok „@nexus/design-shell”); ekrany zapisu płatności są wyłącznie w Nexus Home (`docs/architecture/billing.md`, decyzja „Ekrany płatności wyłącznie w nexus-home” — `packages/billing-ui` nie powstaje);
- magazyn: PostgreSQL (baza `nexus_wallet`), Valkey środowiska (`wallet:*`, ACL `nexus_wallet`) i Valkey szyny (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Instancje i środowiska”).

```
nexus-wallet/
├── apps/api/
│   ├── pyproject.toml, uv.lock
│   ├── nexus_wallet/
│   │   ├── app.py                  # FastAPI na 9340 (API, BFF, /health/live, /health/ready); szkielet usługi
│   │   ├── internal_app.py         # port 9341: /api/wallet/v1/internal/*, /metrics
│   │   ├── config.py               # zmienne środowiskowe walidowane przy starcie; sekrety z $CREDENTIALS_DIRECTORY
│   │   ├── bff/                    # logowanie OIDC (kod + PKCE, private_key_jwt), sesja w Valkey, ciasteczko __Host-nexus_wallet_session, kontekst powłoki
│   │   ├── auth.py                 # weryfikacja tokenów (nexus-identity-client), zakresy, tokeny usług
│   │   ├── billing.py              # odczyt tras GET /api/billing/v1/* przez nexus-billing-client tokenem użytkownika z sesji
│   │   ├── cloud_client.py         # trasy usługowe Nexus Cloud /api/cloud/v1/internal/users/{sub}/..., token nexus-wallet-service
│   │   ├── api/
│   │   │   ├── summary.py          # /summary
│   │   │   ├── subscription.py     # /subscription, /plans
│   │   │   ├── payment_methods.py  # /payment-methods
│   │   │   ├── invoices.py         # /invoices, /invoices/{id}, /invoices/{id}/pdf, /invoices/{id}/pay
│   │   │   ├── credits.py          # /credits, /credits/history
│   │   │   ├── transactions.py     # /transactions
│   │   │   ├── passes.py           # /passes, /passes/import
│   │   │   ├── ticket_pdf.py       # /passes/{pass_id}/ticket-pdf → trasa usługowa Cloud /Wallet/
│   │   │   ├── premium_extensions.py  # POST /premium-extension-events
│   │   │   └── internal/           # notification-previews (r07), search-documents (warunkowo, wallet.13)
│   │   ├── passes/
│   │   │   ├── model.py            # wallet_passes, wallet_pass_reminders
│   │   │   ├── crypto.py           # AES-256-GCM pól barcode_value, member_number
│   │   │   ├── validation.py       # odrzucanie numerów kart płatniczych (Luhn + zakresy IIN)
│   │   │   ├── pkpass.py           # odczyt pass.json z archiwum .pkpass (zipfile, bez wykonywania treści)
│   │   │   └── reminders.py        # przypomnienia → event_outbox
│   │   ├── lifecycle/
│   │   │   ├── deletion.py         # konsument identity.account.deleted; delete_user_data(subject)
│   │   │   └── export.py           # konsument identity.account.export_requested; część eksportu wallet
│   │   ├── events/handlers.py      # grupa wallet.events
│   │   └── cli.py                  # nexus-wallet-cli: rotate-pass-key, reminders-run
│   ├── migrations/                 # Alembic, nagłówek fazy expand|data|contract
│   └── tests/
├── apps/web/
│   ├── src/routes/                 # /, /plan, /payment-methods, /invoices, /invoices/:invoice_id, /activity, /passes, /passes/:pass_id
│   ├── src/billing/                # widoki tylko do odczytu (plan, faktury, transakcje, metoda płatności, pasek zakresu pracy)
│   ├── src/passes/                 # lista, karta na pełnym ekranie, import, dodanie PDF biletu
│   ├── src/premium/                # kotwice ExtensionSlot dla punktów z deklaracji
│   └── e2e/                        # Playwright; premium-free-guard.spec.ts (warstwa 4)
├── extensions/premium.json         # deklaracja punktów rozszerzeń (załącznik „Punkty rozszerzeń Premium”)
├── contracts/                      # openapi.yaml (opis API), zdarzenia/*.schema.json, oczekiwania/billing.json, cloud.json
├── deploy/systemd/                 # wallet, -reminders.service/.timer, -migracje.service
└── docs/                           # README.md, runbook.md, adr/
```

Konsumenci szyny i przekaźnik `event_outbox` działają w procesie API jako zadania tła (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Publikacja: event_outbox”), więc składnik ma jedną długo działającą jednostkę; zegar przypomnień to jednostka `oneshot` bez portu.

### 2.1 Decyzja: zmiana karty przez Stripe Customer Portal

| Wariant | Ocena |
|---|---|
| **Customer Portal + Checkout (wybrany)** | Pole karty nigdy nie jest renderowane w domenie Nexusa: zmiana karty, rezygnacja i historia rozliczeń odbywają się na stronie Stripe. Kod istnieje: `KlientStripe.utworz_sesje_portalu(klient, adres_powrotu, przeplyw)` (`backend/nexus/platnosci/klient.py`), przepływ `subscription_cancel` (`backend/nexus/platnosci/uslugi.py` w. 323–324 i 849); `nexus-billing` przyjmuje `POST /api/billing/v1/portal-sessions` z przepływami `cancel` i `payment_method_update` (krok „Subskrypcje”). Kwalifikuje Danaco do PCI DSS SAQ A. |
| Stripe Elements | Odrzucony: pole karty w ramce na stronie Nexusa przenosi obowiązki ochrony skryptów strony płatności (PCI DSS 4.0, wymagania 6.4.3 i 11.6.1), wymaga SetupIntent i 3-D Secure w naszym interfejsie. |

Wallet sam nie tworzy sesji portalu: „Zmień kartę” prowadzi do `{home}/billing?action=payment_method_update&return={wallet}/payment-methods`, a ekran Nexus Home woła `POST /api/billing/v1/portal-sessions`.

## 3. Interfejsy

### 3.1 API REST `/api/wallet/v1/`

Zasady wspólne (`docs/architecture/overview.md`, załącznik „Konwencje API”, szkielet usługi): JSON, błędy RFC 9457 z załącznika „Katalog typów błędów (RFC 9457)”, kursor `{items, next_cursor}` (`limit` ≤ 200), czasy RFC 3339 UTC z `Z`, identyfikatory przepustek UUIDv7. Identyfikatory faktur to identyfikatory `nexus-billing` (UUID). Kwoty `amount_minor` z polem `currency` — jak w `nexus-billing`. Przeglądarka uwierzytelnia się sesją BFF (ciasteczko `__Host-nexus_wallet_session`, nagłówek `X-Nexus-Request` i kontrola `Origin` — `docs/architecture/overview.md`, rozdział „Bezpieczeństwo i RODO”); kolumna „Zakres” podaje zakres tokenu `aud=nexus-wallet` z sesji. Wszystkie wywołania `nexus-billing` to `GET` tokenem `aud=nexus-billing` z tej samej sesji (rozdział „Sposób wywołania nexus-billing”).

| Metoda | Trasa | Opis | Zakres | Wywołanie `nexus-billing` |
|---|---|---|---|---|
| GET | `/auth/login`, `/auth/callback` | logowanie klienta poufnego `nexus-wallet-web` (kod + PKCE, zasoby `nexus-wallet` i `nexus-billing`) | — | — |
| POST | `/auth/logout` | wylogowanie, usunięcie sesji serwerowej | sesja | — |
| GET | `/me` | `sub`, nazwa, `auth_time` | sesja | — |
| GET | `/shell/context` | kontekst powłoki z `GET /api/home/v1/internal/accounts/{sub}/shell-context` (załącznik „Rejestr aplikacji”) | sesja | — |
| PATCH | `/shell/preferences` | zmiana preferencji powłoki przekazywana do Nexus Home (załącznik „Rejestr aplikacji”) | sesja | — |
| GET | `/shell/suggest`, `/shell/avatar` | podpowiedzi pola wyszukiwania powłoki (przez `GET /api/search/v1/internal/accounts/{sub}/suggest`, `nexus.search.internal`) i awatar konta (`docs/adr/0008-design-system-and-navigation.md`, rozdział „Powłoka Nexus Home — kontrakt”) | sesja | — |
| GET | `/summary` | pulpit: plan, stan subskrypcji, data odnowienia, następna płatność, faktura do zapłaty, pasek zakresu pracy (Premium), metoda domyślna, liczba przepustek, najbliższe wydarzenie z przepustki | `nexus.wallet.read` | `GET /api/billing/v1/wallet/summary` |
| GET | `/subscription` | stan subskrypcji z `state` (tytuł, komunikat, działanie), okres, organizacja Business konta | `nexus.wallet.read` | `GET /api/billing/v1/subscription` |
| GET | `/plans` | katalog planów do porównania z odnośnikiem do `{home}/premium?from=wallet` | `nexus.wallet.read` | `GET /api/billing/v1/catalog` |
| GET | `/payment-methods` | metoda domyślna: `brand`, `last4`, `exp_month`, `exp_year`; nigdy pełny numer; `[]` bez zakupu | `nexus.wallet.read` | `GET /api/billing/v1/payment-methods` |
| GET | `/invoices` | faktury: numer, data, kwota brutto, VAT, stan, rodzaj; `?refresh=1` przekazywane dalej | `nexus.wallet.read` | `GET /api/billing/v1/invoices` |
| GET | `/invoices/{invoice_id}` | szczegół faktury bez adresów Stripe; pole `actions`: `download`, `pay` (gdy `status=open`) | `nexus.wallet.read` | `GET /api/billing/v1/invoices/{invoice_id}` |
| GET | `/invoices/{invoice_id}/pdf` | `303 See Other` na świeży `pdf_url`; `Cache-Control: no-store`, `Referrer-Policy: no-referrer`; adres nie jest zapisywany ani buforowany | `nexus.wallet.read` | jak wyżej |
| GET | `/invoices/{invoice_id}/pay` | `303` na `hosted_url` faktury otwartej (płatność u Stripe); faktura nieotwarta — 409 `konflikt` | `nexus.wallet.read` | jak wyżej |
| GET | `/credits` | zakres pracy: w Premium `usage_share` (0–1), `exhausted`, `period_end`, bez liczby kredytów; w Free `{"available": false}` | `nexus.wallet.read` | `GET /api/billing/v1/credits` |
| GET | `/credits/history` | historia zakresu (przydziały, przedłużenia, udział zużycia dzienny, bez liczb kredytów); w planach bez AI 402 `wymagany-premium` | `nexus.wallet.read` | `GET /api/billing/v1/credits/ledger` |
| GET | `/transactions` | historia transakcji: `kind` ∈ {`subscription_payment`, `top_up`, `refund`, `plan_change`, `failed_payment`}, kwota, data, faktura; filtry `kind`, `from`, `to` | `nexus.wallet.read` | `GET /api/billing/v1/transactions` |
| GET | `/passes` | lista przepustek (bez odszyfrowanej wartości kodu) | `nexus.wallet.read` | — |
| POST | `/passes` | dodanie przepustki (pola z rozdziału „Tabele”) | `nexus.wallet.write` | — |
| GET | `/passes/{pass_id}` | przepustka z odszyfrowanym kodem i numerem członkowskim; pole `ticket_pdf` (`present`, `size_bytes`) | `nexus.wallet.read` | — |
| PATCH | `/passes/{pass_id}` | zmiana pól (`If-Match` z `ETag`; 412 `warunek-niespelniony` przy niezgodności) | `nexus.wallet.write` | — |
| DELETE | `/passes/{pass_id}` | usunięcie miękkie, trwałe po 30 dniach; przy trwałym Wallet usuwa PDF biletu trasą usługową Cloud (`mode=permanent`, rozdział „Zapis PDF biletu do Nexus Cloud”) | `nexus.wallet.write` | — |
| POST | `/passes/import` | import `.pkpass` (multipart, do `wallet.import_max_bytes`); zwraca przepustkę do zatwierdzenia | `nexus.wallet.write` | — |
| PUT | `/passes/{pass_id}/ticket-pdf` | dodanie lub zastąpienie PDF biletu: `application/pdf`, `Content-Length` ≤ 10 MiB; zapis w Nexus Cloud `/Wallet/<pass_id>.pdf` (rozdział „Zapis PDF biletu do Nexus Cloud”) | `nexus.wallet.write` | — |
| GET | `/passes/{pass_id}/ticket-pdf` | treść PDF strumieniowo z Nexus Cloud (`Content-Disposition: inline`, `Cache-Control: no-store`); plik usunięty w Cloud — 404 i wyczyszczenie `cloud_file_id` | `nexus.wallet.read` | — |
| DELETE | `/passes/{pass_id}/ticket-pdf` | odłączenie PDF: plik do kosza użytkownika w Cloud (`mode=trash`) | `nexus.wallet.write` | — |
| POST | `/premium-extension-events` | zdarzenie lejka (załącznik „Punkty rozszerzeń Premium”): `{extension_id, kind: "viewed"\|"activated", surface, session_id}` — `wallet.premium_extension.viewed` / `.activated` w `event_outbox`; `extension_id` spoza deklaracji — 422 `walidacja` | `nexus.wallet.read` | — |

Trasy wewnętrzne (port 9341, nigdy w Caddy):

| Metoda | Trasa | Opis | Uwierzytelnienie |
|---|---|---|---|
| GET | `/api/wallet/v1/internal/notification-previews/{pass_id}?user_id=` | podgląd dla centrum powiadomień (kontrakt `docs/adr/0007-notifications.md`, krok „Kontrakt notification-previews”): tytuł przepustki (≤ 120 znaków) i czas wydarzenia; przepustka innego konta — 404 | `nexus-home-service`, zakres `nexus.wallet.internal` |
| GET | `/api/wallet/v1/internal/search-documents/{pass_id}?user_id=`, `/api/wallet/v1/internal/search-documents?user_id=&cursor=&limit=` | **tylko po decyzji „indeksować przepustki”** (krok „Dokumenty dla Nexus Search”): dokument `SearchDocument` (rozdział „Nexus Search (warunkowo, decyzja „indeksować przepustki”)”) i lista do reindeksacji | `nexus-search-service`, zakres `nexus.wallet.internal` |
| GET | `/metrics` | Prometheus | sieć wewnętrzna |

Kontrola stanu na porcie 9340: `GET /health/live`, `GET /health/ready?rodzaj=lekka|ciezka` (rozstrzygnięcie „Kontrola stanu i metryki”, kontrole w rozdziale „Dane do runbooka”); Caddy nie wystawia `/health/*`.

Operacje płatnicze z ekranów Wallet (wykonuje Nexus Home, krok „Plan i płatności w features/plan”; Wallet tylko nawiguje):

| Przycisk w Wallet | Dokąd prowadzi | Trasa zapisu `nexus-billing` (woła BFF Home) |
|---|---|---|
| „Zobacz plany” | `{home}/premium?from=wallet` | `POST /api/billing/v1/checkout-sessions` |
| „Zmień plan albo okres” | `{home}/billing?action=change&return={wallet}/plan` | `POST /api/billing/v1/plan-changes/preview`, `/plan-changes` |
| „Zrezygnuj” | `{home}/billing?action=cancel&return={wallet}/plan` | `POST /api/billing/v1/portal-sessions` (`flow=cancel`) |
| „Zmień kartę” | `{home}/billing?action=payment_method_update&return={wallet}/payment-methods` | `POST /api/billing/v1/portal-sessions` (`flow=payment_method_update`) |
| „Przedłuż dostęp” (Premium) | `{home}/billing?action=top_up&return={wallet}/activity` | `POST /api/billing/v1/top-ups` |
| „Zapłać” przy fakturze otwartej | `GET /api/wallet/v1/invoices/{id}/pay` — strona faktury Stripe | — (płatność u Stripe) |

Odpowiedzi szczególne (katalog z załącznika „Katalog typów błędów (RFC 9457)”):

| Kod | Kiedy | Treść |
|---|---|---|
| 402 `wymagany-premium` | `/credits/history` na koncie Free | `upgrade_url` = `{home}/premium?from=wallet` |
| 429 `limit-planu` | dodanie przepustki ponad `wallet.passes`; brak miejsca w liczniku przestrzeni przy PDF biletu | `limit_name`, `limit`, `used`, `requested`, `unit`, `plan`, `upgrade_url` (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”) |
| 404 `nie-znaleziono` | przepustka albo faktura innego konta | — |
| 409 `konflikt` | `/invoices/{id}/pay` dla faktury nieotwartej | komunikat po polsku |
| 412 `warunek-niespelniony` | `If-Match` niezgodny z wersją przepustki | — |
| 413 `za-duze` | PDF biletu albo `.pkpass` większy niż `wallet.import_max_bytes` — na podstawie `Content-Length`, przed odczytem ciała | „Plik biletu może mieć najwyżej 10 MB.” |
| 415 `typ-nieobslugiwany` | PDF bez `application/pdf` | — |
| 422 `walidacja` | numer karty płatniczej w przepustce; plik niebędący PDF; plik zainfekowany (wynik skanu Cloud przekazany bez zmiany treści) | „Ten plik nie może zostać zapisany, bo program antywirusowy uznał go za niebezpieczny.” |
| 503 `usluga-niedostepna` | `nexus-billing` albo Nexus Cloud niedostępny | „Dane rozliczeń są chwilowo niedostępne. Przepustki działają bez zmian.” / „Pliki biletów są chwilowo niedostępne.” |

### 3.2 Sposób wywołania `nexus-billing`

BFF Wallet przekazuje do `nexus-billing` **token dostępu użytkownika** z sesji (`aud=nexus-billing`, zakres `nexus.billing`), a `nexus-billing` sam weryfikuje go przez JWKS i wyznacza konto z `sub`. Klient `nexus-wallet-web` prosi przy logowaniu o zasoby `nexus-wallet` i `nexus-billing` (parametr `resource`, RFC 8707; `docs/architecture/identity.md` A.4.5). Wallet nie ma poświadczeń usługi z prawem działania w imieniu dowolnego konta — kompromitacja Wallet nie daje dostępu do rozliczeń innych kont. Zakres `nexus.billing` ma każde konto, także Free. Wallet nie ma klucza Stripe, sekretu webhooka ani identyfikatorów cen.

### 3.3 Zdarzenia

Koperta, strumienie i outbox według rozstrzygnięć „Koperta zdarzeń” i „Tabela wychodząca” oraz `docs/adr/0004-shared-data-and-sync.md`, rozdziału „Szyna zdarzeń na Valkey”: `source` = `nexus-wallet/api` (zdarzenia z żądań) albo `nexus-wallet/reminders` (zegar), `subject` = `sub`, `data.object_id` = `pass_id`; strumień `nexus:events:wallet`; jedna grupa `wallet.events`; idempotencja konsumentów przez `processed_events` w tej samej transakcji co skutek.

Konsumowane (grupa `wallet.events`):

| Zdarzenie | Nadawca | Skutek w Wallet |
|---|---|---|
| `billing.subscription.changed`, `billing.entitlements.changed` | `nexus-billing` | unieważnienie `wallet:summary:{sub}`; przełączenie sekcji Premium; nowa wartość `wallet.passes` |
| `billing.invoice.issued`, `billing.invoice.paid`, `billing.credit_note.issued` | `nexus-billing` | unieważnienie listy faktur i historii transakcji |
| `billing.payment.failed` | `nexus-billing` | unieważnienie; na pulpicie karta „Płatność odrzucona” albo (przy `action_required`) „Płatność wymaga potwierdzenia” z działaniem „Zapłać” / „Zmień kartę” |
| `billing.credits.low`, `billing.credits.exhausted`, `billing.credits.topped_up` | `nexus-billing` | unieważnienie paska zakresu |
| `identity.account.deleted` | `nexus-identity` | usunięcie danych konta i potwierdzenie (rozdział „Usuwanie konta i eksport danych”) |
| `identity.account.export_requested` | `nexus-identity` | część eksportu `wallet` (rozdział „Usuwanie konta i eksport danych”) |

Publikowane (przez `event_outbox`):

| Zdarzenie | `data.object_id` | `data` (bez treści wrażliwej) | Konsumenci | Kiedy | Krok |
|---|---|---|---|---|---|
| `wallet.pass.event_upcoming` | `pass_id` | `event_at`, `reminder_kind` (`event_24h`, `event_2h`) | `home.notifier` | zegar: wydarzenie z biletu za 24 h i za 2 h | krok „Przypomnienia przepustek i powiadomienia” |
| `wallet.pass.expiring` | `pass_id` | `valid_until`, `reminder_kind` (`expiry_7d`) | `home.notifier` | zegar: koniec ważności karty lub kuponu za 7 dni | krok „Przypomnienia przepustek i powiadomienia” |
| `wallet.premium_extension.viewed` / `.activated` | — | `extension_id`, `kind`, `surface`, `session_id` | `billing.funnel` | pokazanie zaślepki (raz na sesję i działanie) / kliknięcie | krok „Punkty rozszerzeń Premium” |
| `wallet.pass.created` / `.updated` / `.deleted` | `pass_id` | `kind` / `kind`, `changed[]` (`title`, `issuer`, `valid_from`, `valid_until`, `event_at`, `location_text`, `ticket_pdf`) / — | `search.indexer` | **tylko po decyzji „indeksować przepustki”**; zmiana wyłącznie kodu, numeru członkowskiego lub notatek nie publikuje `.updated` | krok „Dokumenty dla Nexus Search” |

Tytuł przepustki, wartość kodu, numer członkowski, wydawca i miejsce wydarzenia nie wchodzą do żadnego zdarzenia; centrum powiadomień pobiera tytuł z trasy podglądu tylko przy włączonym podglądzie treści.

### 3.4 Powiadomienia

Wallet **nie wysyła** powiadomień. Centrum powiadomień (proces w `nexus-home`, grupa `home.notifier`) konsumuje `billing.*` i `wallet.pass.*` i samo buduje treść; Wallet dostarcza zdarzenia przypomnień, trasę podglądu i adresy docelowe. Katalog rodzajów należy do `docs/adr/0007-notifications.md` (rozdział „Tożsamość, płatności, Nexus Home”); rodzaje mają prefiks `wallet`, bo Wallet jest widokiem finansów klienta:

| Zdarzenie | Rodzaj | Priorytet; kanały | Adres docelowy | Trasa Wallet istnieje od |
|---|---|---|---|---|
| `billing.payment.failed` (`action_required = false` / `true`) | `wallet.payment_failed` / `wallet.payment_action_required` | urgent; A, P, E | `{wallet}/invoices/{invoice_id}` | krok „Metody płatności i faktury (widok)” |
| `billing.invoice.paid` | `wallet.invoice_paid` | normal; A, E | `{wallet}/invoices/{invoice_id}` | krok „Metody płatności i faktury (widok)” |
| `billing.subscription.changed`, `billing.renewal.upcoming` | `wallet.subscription_changed`, `wallet.renewal_upcoming` | normal / high / normal; A, E | `{home}/billing` | — |
| `billing.credits.low`, `billing.credits.exhausted`, `billing.credits.topped_up` | `wallet.credits_low`, `wallet.credits_exhausted`, `wallet.credits_topped_up` | normal / high / low | `{wallet}/plan` | krok „Zakres pracy i historia transakcji” |
| `wallet.pass.event_upcoming` | `wallet.pass_event_upcoming` | high; A, P | `{wallet}/passes/{pass_id}` | krok „Przypomnienia przepustek i powiadomienia” |
| `wallet.pass.expiring` | `wallet.pass_expiring` | normal; A, P | `{wallet}/passes/{pass_id}` | krok „Przypomnienia przepustek i powiadomienia” |

Dzisiejsza korespondencja e-mail o płatnościach (`backend/nexus/platnosci/powiadomienia.py`, funkcja `po_zdarzeniu`) przechodzi do centrum powiadomień jako konsumenta `billing.*` (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”), nie do Wallet.

### 3.5 Zapis PDF biletu do Nexus Cloud

Wallet nie wystawia protokołu standardowego. Plik PDF biletu zapisuje **backend Wallet trasą usługową Nexus Cloud** (`docs/architecture/cloud.md`, rozdziały „Zapis PDF biletów Wallet” i „Trasy usługowe i wewnętrzne (token usługowy, port wewnętrzny)”, krok „Trasy usługowe dla aplikacji (port wewnętrzny)”): klient usługowy `nexus-wallet-service`, korzeń `/Wallet/`, operacje zapis, odczyt, usunięcie, limit klienta 10 MiB.

Uwierzytelnienie: token `client_credentials` (`private_key_jwt`) klienta `nexus-wallet-service` (`aud = nexus-cloud`, zakres `nexus.cloud.internal`). Backend Wallet wywołuje trasy usługowe **wyłącznie dla `sub` z sesji bieżącego żądania** (`cloud_client.py` przyjmuje `sub` tylko od `auth.py`; test w kroku „Przepustki: model, API, szyfrowanie, import, PDF w Cloud”). Cloud ogranicza klienta do korzenia `/Wallet/` i zapisuje każde wywołanie w dzienniku `service_writes`.

| Krok | Wywołanie | Wykonuje | Odpowiedzi błędne |
|---|---|---|---|
| 1. Przyjęcie pliku | `PUT /api/wallet/v1/passes/{pass_id}/ticket-pdf` z `application/pdf`; przed odczytem ciała: przepustka należy do `sub`, `Content-Length` ≤ `wallet.import_max_bytes` | przeglądarka — BFF Wallet | 404 `nie-znaleziono`; 413 `za-duze`; 415 `typ-nieobslugiwany` |
| 2. Wstępne sprawdzenie miejsca | `GET /api/cloud/v1/internal/users/{sub}/quota` — gdy wolne miejsce < `Content-Length`, Wallet odpowiada 429 `limit-planu` bez odczytu ciała | backend Wallet | 429 `limit-planu` |
| 3. Bufor i skrót | ciało do `SpooledTemporaryFile` (≤ 10 MiB w pamięci, bez zapisu na dysk), równolegle SHA-256; pierwsze bajty muszą być `%PDF-` | backend Wallet | 422 `walidacja` „To nie jest plik PDF.” |
| 4. Zapis | `POST /api/cloud/v1/internal/users/{sub}/files` z `X-Target-Path: <pass_id>.pdf` (względem `/Wallet/`), `Content-Length`, `X-Content-Sha256`, `X-Conflict: fail` (przy zastąpieniu najpierw `DELETE` poprzedniego pliku); Cloud: limit klienta, rezerwacja w liczniku, skan `zINSTREAM`, zapis do Nextcloud, zatwierdzenie rezerwacji; odpowiedź 201 `{file_id, path, etag, size_bytes, sha256}` | backend Wallet — Cloud | 413, 429 `limit-planu`, 422 `walidacja`, 503 `usluga-niedostepna` — przekazywane bez zmiany treści |
| 5. Powiązanie | `UPDATE wallet_passes SET cloud_file_id, ticket_pdf_size`; niezgodny `sha256` w odpowiedzi — wycofanie i `DELETE …?mode=permanent` | backend Wallet | 503 `usluga-niedostepna` przy niezgodności |
| 6. Odczyt, odłączenie, usunięcie | odczyt: `GET …/users/{sub}/files/{file_id}/content` strumieniowo (404 — `cloud_file_id = NULL`, komunikat „Plik biletu został usunięty z Nexus Cloud”); odłączenie: `DELETE …?mode=trash`; usunięcie trwałe przepustki (po 30 dniach): `DELETE …?mode=permanent` | backend Wallet — Cloud | 404 traktowane jako stan docelowy |

Licznik przestrzeni: bajty PDF należą do składowej `cloud`; Wallet nie jest źródłem liczonym i nie raportuje zużycia; rezerwację wykonuje Cloud w kroku 4. Skutek kompromitacji Wallet: dostęp do biletów w `/Wallet/` wszystkich kont, nie do pozostałych plików — węższy niż token przeglądarki z `nexus.cloud.write`, którego Wallet nie żąda.

### 3.6 Zakresy OIDC i klienci

| Zakres | Klient | Uwagi |
|---|---|---|
| `openid`, `profile`, `nexus.wallet`, `nexus.billing` | `nexus-wallet-web` (poufny BFF, `docs/architecture/identity.md` A.4.5) | tokeny w sesji serwerowej; `nexus.billing` wyłącznie do tras `GET` |
| `nexus.cloud.internal` | `nexus-wallet-service` (`client_credentials`, `aud = nexus-cloud`) | trasy usługowe w korzeniu `/Wallet/` i odczyt stanu przestrzeni |
| `nexus.home.internal` | `nexus-wallet-service` | kontekst powłoki `GET /api/home/v1/internal/accounts/{sub}/shell-context` |
| `nexus.identity.internal` | `nexus-wallet-service` | potwierdzenie usunięcia i część eksportu (załącznik „Usunięcie konta i eksport danych”) |
| `nexus.wallet.internal` | `nexus-home-service` (centrum powiadomień); `nexus-search-service` (po decyzji „indeksować przepustki”) | trasy z rozdziału „API REST /api/wallet/v1/”, „Trasy wewnętrzne”; lista `x-nexus-clients` na trasie |
| `nexus.agent` | nigdy | punkty rozszerzeń w Free nie wywołują Agenta (`check-extensions`, zadanie `free-no-ai`) |

### 3.7 Nexus Search (warunkowo, decyzja „indeksować przepustki”)

Rekomendacja: przepustki **poza indeksem** w etapie 1 (`docs/architecture/search.md`, decyzja „wyłączenia z indeksu”). Gdy właściciel zdecyduje „indeksować”, krok „Dokumenty dla Nexus Search” dostarcza:

| Element | Ustalenie (kontrakt `docs/architecture/search.md`, rozdział „Kontrakt aplikacji źródłowej (implementuje każda aplikacja z tabeli 10.4)”) |
|---|---|
| Pola dokumentu | `source = wallet`, `kind = pass`, `source_id = pass_id`, `title`, tekst wyszukiwany: `issuer`, `location_text`; fasety `pass_kind`, `valid_until`, `event_at`; `deep_link` `{wallet}/passes/{pass_id}`; `source_version` = `wallet_passes.version` |
| Pola wyłączone | `barcode_value_enc`, `member_number_enc`, `notes`, `cloud_file_id` (treść PDF nie jest indeksowana) — test kontraktowy sprawdza ich brak |
| Trasy i zdarzenia | `search-documents` (rozdział „API REST /api/wallet/v1/”), `wallet.pass.created/.updated/.deleted` (rozdział „Zdarzenia”) |
| Dane finansowe | faktury, transakcje i metody płatności nie są indeksowane |
| Zależności | krok „Pakiet kontraktu dla aplikacji” (pakiet `search-contract`), krok „Odwzorowania sześciu źródeł” (włączenie źródła) |

## 4. Model danych

Magazyn prawdy przepustek: PostgreSQL `nexus_wallet`. Klucz konta: `user_id` = `sub`. Dane rozliczeń: brak w Wallet.

### 4.1 Tabele

| Tabela | Klucze | Kolumny | Uwagi |
|---|---|---|---|
| `wallet_passes` | PK `id` (UUIDv7); indeks `(user_id, deleted_at, sort_at)` | `user_id`, `kind` (`loyalty_card`, `membership_card`, `coupon`, `ticket`, `boarding_pass`), `title` varchar(120), `issuer` varchar(120), `barcode_format` (`qr`, `code128`, `ean13`, `pdf417`, `aztec`, `datamatrix`, `none`), `barcode_value_enc` bytea, `member_number_enc` bytea, `key_id` smallint, `valid_from`, `valid_until`, `event_at`, `location_text` varchar(200), `color` varchar(7), `notes` varchar(1000), `cloud_file_id` varchar(200), `ticket_pdf_size` bigint, `source` (`manual`, `image`, `pkpass`, `pdf`), `version` int (ETag), `sort_at`, `created_at`, `updated_at`, `deleted_at` | pola `_enc`: AES-256-GCM, klucz z `$CREDENTIALS_DIRECTORY/pass-encryption-key` (`LoadCredential`), `key_id` wskazuje klucz przy rotacji; numery kart lojalnościowych bywają identyfikatorem osoby u wydawcy |
| `wallet_pass_reminders` | PK `(pass_id, reminder_kind, fire_at)`; FK `pass_id` ON DELETE CASCADE | `reminder_kind` (`event_24h`, `event_2h`, `expiry_7d`), `fire_at`, `emitted_at` | idempotencja zegara |
| `wallet_preferences` | PK `user_id` | `pass_sort`, `reminders_enabled` bool, `updated_at` | ustawienia interfejsu; kanały powiadomień ustawia centrum powiadomień |
| `event_outbox` | DDL `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja” | koperta jsonb, strumień, czasy, liczba prób, ostatni błąd | wpisy opublikowane usuwane po 7 dniach; najstarszy nieopublikowany > 30 min — `ok=false` w `/health/ready` |
| `processed_events` | PK `(group_name, event_id)` | `processed_at` | jedna grupa `wallet.events`; czyszczenie po 8 dniach |
| `account_deletions` | PK `deletion_id` | `subject_hash`, `counts` jsonb, `completed_at` | idempotencja konsumenta usunięcia; bez `sub`; usuwane po 90 dniach |
| `export_parts` | PK `export_id` | `subject_hash`, `sha256`, `size_bytes`, `sent_at` | idempotencja części eksportu; usuwane po 30 dniach |

Valkey środowiska (ACL `nexus_wallet`, klucze `~wallet:*`): `wallet:summary:{sub}` — podsumowanie z `nexus-billing` **bez pola `payment_method`** (usuwane przed zapisem), TTL 60 s, unieważniane zdarzeniami `billing.*`; `wallet:session:{id}` — sesja BFF; `wallet:ratelimit:{sub}:{trasa}` — limity szybkości.

### 4.2 Czego Wallet nie przechowuje

| Dane | Gdzie są | Uzasadnienie |
|---|---|---|
| Numer karty płatniczej, CVC, pełna data ważności | wyłącznie Stripe | PCI DSS SAQ A |
| Marka i cztery ostatnie cyfry karty | Stripe; `nexus-billing` przekazuje w locie | Wallet ich nie zapisuje ani nie buforuje |
| Plany, subskrypcje, faktury, kupony, salda i księga kredytów | `nexus-billing` | jedno źródło prawdy płatności |
| Adresy PDF faktur i stron faktur Stripe | pobierane z `nexus-billing` przy każdym żądaniu | kto ma adres, ma fakturę |
| Identyfikator klienta Stripe | `nexus-billing` | Wallet nie rozmawia ze Stripe |
| Pliki PDF biletów | Nexus Cloud `/Wallet/` | jeden magazyn plików, jeden licznik przestrzeni |

Walidacja przepustek (`passes/validation.py`): wartość kodu i numer członkowski złożone z 13–19 cyfr, przechodzące test Luhna i zaczynające się prefiksem IIN karty płatniczej (2, 3, 4, 5, 6), są odrzucane (422 `walidacja`) z komunikatem „To wygląda na numer karty płatniczej. Nexus Wallet nie przechowuje kart płatniczych — kartę do płatności za Nexus dodasz w Metodach płatności.”

### 4.3 Usuwanie konta i eksport danych (załącznik „Usunięcie konta i eksport danych”)

| Element | Ustalenie Wallet |
|---|---|
| Wyzwalacz usunięcia | `identity.account.deleted` (`subject` = `sub`, `data.deletion_id`) na `nexus:events:identity`, grupa `wallet.events`; koordynator `nexus-identity` (krok „Procedura usunięcia konta”) |
| Co usuwa | `wallet_passes` (także miękko usunięte), `wallet_pass_reminders` (kaskada), `wallet_preferences`, `export_parts` konta, klucze `wallet:summary:{sub}`, `wallet:session:*` konta, `wallet:ratelimit:{sub}:*`; nieopublikowane wpisy `event_outbox` konta |
| Czego nie usuwa | pliki `/Wallet/*.pdf` (usuwa je `nexus-cloud` z kontem Nextcloud); dane rozliczeń (`nexus-billing`); dokumenty indeksu (`nexus-search`) |
| Potwierdzenie | `POST /api/identity/v1/internal/deletions/{sub}/receipts/wallet` z `{"deletion_id", "result": "deleted"}` (token `nexus-wallet-service`, `Idempotency-Key` = `deletion_id`) — także dla konta nieznanego; najpóźniej 15 min od zdarzenia; baza niedostępna — brak `XACK`, zdarzenie wraca do grupy |
| Po usunięciu | żądanie z tokenem tego `sub` — 401 `konto-nieaktywne` (`nexus-identity-client`) |
| Wyzwalacz eksportu | `identity.account.export_requested` `{export_id, deadline, required_parts}` w grupie `wallet.events` |
| Część eksportu `wallet` | ZIP: `README.txt` (opis pól), `passes.json` — nieusunięte przepustki z **odszyfrowanymi** wartościami kodu i numerem członkowskim (art. 20 RODO) i ścieżką pliku PDF w Cloud (`/Wallet/<pass_id>.pdf`; plik jest w części `cloud`), `preferences.json`; konto bez przepustek — ZIP z samym `README.txt` |
| Czego część nie zawiera | faktur i historii transakcji — eksportuje je część `billing` |
| Przesłanie | `PUT /api/identity/v1/internal/exports/{export_id}/parts/wallet` (`Content-Type: application/zip`, `Repr-Digest: sha-256=:<base64>:` — RFC 9530); 201 przy przyjęciu, powtórzenie z tym samym skrótem — 200 |
| Testy | `conformance/account-deletion` (krok „Usunięcie: zestaw conformance/account-deletion”), `conformance/account-export` (krok „Eksport: zestaw conformance/account-export”) w kontroli jakości; scenariusz przekrojowy na przedsionku ekosystemu (plan, rozdział „Wydanie: przedsionek repozytorium → produkcja wewnętrzna → budowa główna → produkcja publiczna”, etap „Przedsionek ekosystemu”) |

## 5. Zależności

| Składnik | Kierunek | Interfejs | Kroki Wallet | Charakter |
|---|---|---|---|---|
| `tozsamosc` | korzysta z | klient poufny `nexus-wallet-web` (zasoby `nexus-wallet`, `nexus-billing`), klient `nexus-wallet-service` (`nexus.cloud.internal`, `nexus.home.internal`, `nexus.identity.internal`), zakres `nexus.wallet.internal` dla `nexus-home-service` — krok „Rejestr klientów i serwerów zasobów w bazie”; `nexus-identity-client` — krok „Pakiety klienckie nexus-identity-client i @nexus/identity-client” | krok „Szkielet repozytorium, kontrola jakości, szkielet usługi, BFF i weryfikacja tokenów”, krok „Przepustki: model, API, szyfrowanie, import, PDF w Cloud” | twarda |
| `tozsamosc` | korzysta z | koordynator usunięcia i eksportu (`deletion_consumers`, `required_parts`, trasy `receipts` i `parts`) — krok „Procedura usunięcia konta” | krok „Zdarzenia i cykl życia konta” | twarda |
| `home` | korzysta z | ekran `{home}/billing` z parametrami `action` i `return` — krok „Plan i płatności w features/plan”; kontekst powłoki — krok „Kontekst powłoki i API wewnętrzne powłoki”; rejestr aplikacji i panel — krok „Rejestr, stan aplikacji i panel startowy”; centrum powiadomień (`home.notifier`) | krok „Pulpit, subskrypcja, plany (widok)”, krok „Metody płatności i faktury (widok)”, krok „Interfejs w powłoce, dostępność, E2E całości” | twarda |
| `platnosci` | korzysta z | trasy `GET /api/billing/v1/wallet/summary`, `/subscription`, `/catalog`, `/payment-methods`, `/invoices`, `/invoices/{id}`, `/transactions`, `/credits`, `/credits/ledger`; `openapi/openapi.json`, klient `nexus-billing-client` i atrapa — krok „Paczka kontraktowa dla usług Premium”, krok „Subskrypcje”, krok „Faktury, VAT, lejek i raport marży” | krok „Odczyt nexus-billing i testy kontraktowe”–krok „Zakres pracy i historia transakcji” | twarda |
| `platnosci` | korzysta z | zdarzenia `billing.*` (rozdział „Zdarzenia”) — krok „Zdarzenia, integracja z entitlements i usuwanie konta”; cechy `wallet.passes`, `wallet.import_max_bytes`, usługa `agent` w API uprawnień — krok „API uprawnień”; oświadczenia `nexus_plan` dla slotów — krok „Reguła zakresów i przypadki oświadczeń dla nexus-identity” | krok „Zakres pracy i historia transakcji”, krok „Zdarzenia i cykl życia konta”, krok „Przepustki: model, API, szyfrowanie, import, PDF w Cloud”, krok „Punkty rozszerzeń Premium” | twarda |
| `platnosci` | dostarcza dla | `wallet.premium_extension.viewed` / `.activated` (grupa `billing.funnel`) | krok „Punkty rozszerzeń Premium” | miękka |
| `cloud` | korzysta z | trasy usługowe `/api/cloud/v1/internal/users/{sub}/…` w korzeniu `/Wallet/` i `…/quota` — krok „Trasy usługowe dla aplikacji (port wewnętrzny)” | krok „Przepustki: model, API, szyfrowanie, import, PDF w Cloud” | miękka (bez Cloud — przepustki bez PDF) |
| `search` | dostarcza dla | tylko po decyzji „indeksować przepustki”: `search-documents` i `wallet.pass.*`; korzysta z `search-contract` — krok „Pakiet kontraktu dla aplikacji” | krok „Dokumenty dla Nexus Search” | warunkowa |
| rozwiązanie „Wspólne dane i synchronizacja” (`docs/adr/0004-shared-data-and-sync.md`) i kontrakt aplikacji Free | korzysta z | szyna, `event_outbox`, `processed_events`, rejestr typów, biblioteka `nexus-events`, zestawy usuwania i eksportu (krok „Rejestr typów i schematy data”, krok „events-python (nexus-events)”, krok „Usunięcie: zestaw conformance/account-deletion”, krok „Eksport: zestaw conformance/account-export”); schemat deklaracji, `check-extensions`, generator testu warstwy 4, strażnik wyjścia, `conformance/service`, szablon wpięcia (krok „Schemat deklaracji premium-extensions.schema.json”–krok „Strażnik wyjścia HTTP (warstwa 5)”, krok „Zestaw zgodności conformance/service szkieletu usługi”, krok „Wpięcie kontraktu w szablon repozytorium”) | krok „Szkielet repozytorium, kontrola jakości, szkielet usługi, BFF i weryfikacja tokenów”, krok „Zdarzenia i cykl życia konta”, krok „Punkty rozszerzeń Premium” | twarda |
| `notifier` (`docs/adr/0007-notifications.md`) | dostarcza dla | `wallet.pass.event_upcoming`, `wallet.pass.expiring`, trasa podglądu, adresy docelowe — krok „Kanał A, API /api/home/v1/notifications/*, SSE przez BFF, usunięcie konta i część eksportu”, krok „Pełny katalog źródeł”, krok „Kontrakt notification-previews” | krok „Przypomnienia przepustek i powiadomienia” | miękka |
| `design` | korzysta z | `@nexus/design-react` (krok „@nexus/design-styles + @nexus/design-react”), `@nexus/design-shell` z `ExtensionSlot`, banerem 402 i `links.premium` (krok „@nexus/design-shell”) | krok „Pulpit, subskrypcja, plany (widok)”, krok „Punkty rozszerzeń Premium”, krok „Interfejs w powłoce, dostępność, E2E całości” | twarda |
| `platforma` | korzysta z | kontrola jakości (krok „Wspólna kontrola jakości”), szablon (krok „Szkielet repozytorium”), artefakt i potok (krok „Artefakt i rejestr”–krok „Promocja publiczna i cofnięcie”); miejsce n = 14 (krok „Miejsca dla aplikacji Free i usług Premium”), `doctor` i kontrakt gotowości (krok „doctor/: kontrole platformy”), przedsionek repozytorium (krok „Przedsionek repozytorium (środowisko przedsionek)”) | krok „Szkielet repozytorium, kontrola jakości, szkielet usługi, BFF i weryfikacja tokenów”, krok „Wydanie: przedsionek repozytorium → produkcja wewnętrzna”, krok „Budowa główna, przedsionek ekosystemu, produkcja publiczna” | twarda |
| `migracja` | korzysta z | przekierowanie `/m/platnosci` — `{home}/billing`, `/m/platnosci?widok=faktury` — `{wallet}/invoices` — `migracja.14` | krok „Budowa główna, przedsionek ekosystemu, produkcja publiczna” | miękka |
| `agent-nexus` | dostarcza dla | działania z rozdziału „Punkty rozszerzeń Premium” (aktywne tylko w Premium; rejestracja w `extensions.json` usługi) | krok „Punkty rozszerzeń Premium” | miękka |
| `docs/adr/0014-pricing-and-funnel.md` | korzysta z | treść `cennik.json` (`GET /api/billing/v1/catalog`), parametr `from=wallet`, działania `teaser` Wallet w lejku | krok „Pulpit, subskrypcja, plany (widok)”, krok „Punkty rozszerzeń Premium” | miękka |

## 6. Przejście kodu

| Ścieżka źródłowa | Miejsce docelowe | Działanie |
|---|---|---|
| `nexus-ai/frontend/src/platnosci/MojaSubskrypcja.tsx`, `StanPlanu.tsx`, `Kredyty.tsx` | `nexus-home/nexus-home-app/apps/home-web/src/features/plan/` (krok „Plan i płatności w features/plan”) | **nie** do Wallet; Wallet buduje własne widoki tylko do odczytu na tych samych danych `nexus-billing` (stany z `state`, pasek zakresu pracy bez liczb) |
| `nexus-ai/frontend/src/platnosci/Plany.tsx`, `ZgodyPrzedKasa.tsx`, `ZmianaPlanuGrupy.tsx`, `index.tsx` (powroty `?zakup=…`) | Nexus Home (krok „Plan i płatności w features/plan”) | **nie** do Wallet (operacje zapisu i powroty Stripe); Wallet nawiguje do `{home}/billing` |
| `nexus-ai/frontend/src/platnosci/api.ts` (`kwota`, formatowanie dat) | `nexus-wallet/apps/web/src/billing/` | wzorzec formatowania kwot i dat; klient API Wallet od nowa |
| `nexus-ai/frontend/src/platnosci/BrakKredytow.tsx`, `PasekPlanu.tsx`, `PasekDostepu.tsx`, `Grupa.tsx` | `nexus-ai` (Premium), powłoka `nexus-design`, Nexus Home, `nexus-workspace` | **nie** do Wallet; Wallet pokazuje tylko stan „Plan Grupa — opłaca założyciel …” z `group.billing_by` |
| `nexus-ai/backend/nexus/platnosci/*`, `nexus-ai/backend/nexus/api/modules/platnosci.py` | `nexus-billing` (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”) | **nie** do Wallet |
| `nexus-ai/docs/platnosci/README.md`, rozdziały „Wykaz tras” i „Plan Grupa: miejsca, wspólny zakres pracy, zaproszenia, role” | `nexus-wallet/docs/README.md` (część o widokach) | opis widoków do Wallet; reszta w `nexus-billing` |
| `nexus-ai/frontend/src/modules/platnosci/index.tsx` (moduł `/m/platnosci`) | — | wygasić; `/m/platnosci` — `{home}/billing`, `/m/platnosci?widok=faktury` — `{wallet}/invoices` (`migracja.14`) |

Do zbudowania od nowa: BFF i widoki tylko do odczytu nad API `nexus-billing`, przepustki (model, szyfrowanie z rotacją, import `.pkpass`, zapis PDF trasą usługową Cloud, przypomnienia), cykl życia konta, punkty rozszerzeń Premium, interfejs w powłoce; warunkowo dokumenty dla Nexus Search.

## 7. Punkty rozszerzeń Premium (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”)

W kotwicy aplikacja umieszcza wyłącznie komponent `ExtensionSlot` z `@nexus/design-shell` (krok „@nexus/design-shell”); widoczność ustala powłoka z kontekstu powłoki, bez wywołania sieciowego z kodu aplikacji. W Free `hidden` nie tworzy węzła DOM, `teaser` renderuje zaślepkę z `data-testid` = `place.trigger`; pokazanie zaślepki wysyła `kind: "viewed"`, kliknięcie `kind: "activated"` do `POST /api/wallet/v1/premium-extension-events` i przenosi na `{home}/premium?from=<extension_id>`. Dane dla Agenta nigdy nie obejmują danych karty ani wartości kodu przepustki. Źródłem prawdy jest `extensions/premium.json` (w artefakcie `meta/premium-extensions.json`).

| `id` | `place` (`view`, `placement`, `anchor`, `route`) | `action` | `data` | `required_scopes` | `free_behavior` | Etykieta |
|---|---|---|---|---|---|---|
| `wallet.spending.analyze` | `activity`, `toolbar`, `toolbar.after-filters`, `/activity` | `analyze` | `period_start` (`iso-date`, wymagane), `period_end` (`iso-date`, wymagane) | `nexus.agent`, `nexus.wallet.read`, `nexus.billing` | `teaser` | „Podsumuj wydatki” |
| `wallet.pass.import_from_mail` | `passes`, `toolbar`, `toolbar.import`, `/passes` | `import_from_mail` | `since` (`iso-date`, opcjonalne) | `nexus.agent`, `nexus.mail.read`, `nexus.wallet.write` | `teaser` | „Znajdź bilety w poczcie” |
| `wallet.subscriptions.review` | `summary`, `side_panel`, `cards.after-plan`, `/` | `review` | brak | `nexus.agent`, `nexus.mail.read` | `hidden` | „Przegląd subskrypcji” |
| `wallet.invoice.explain` | `invoice`, `toolbar`, `header.actions`, `/invoices/:invoice_id` | `explain` | `invoice_id` (`uuid`, wymagane) | `nexus.agent`, `nexus.billing` | `hidden` | „Wyjaśnij fakturę” |

Wspólne pola: `place.surface = "web"`, `user_input: false`, `premium_provider: "agent"`, `status: "planned"`, `title_key` = `premium.<id>`, `place.trigger` = `premium-<id z kropkami i podkreśleniami zamienionymi na myślniki>`. `wallet.subscriptions.review` i `wallet.invoice.explain` są `hidden`, bo konto Free bez zakupu nie ma subskrypcji ani faktur do wyjaśnienia. Agent szuka wiadomości z biletami i fakturami w Nexus Mail w granicach zgód (`docs/architecture/memory.md`); przepustki tworzy przez `POST /api/wallet/v1/passes` tokenem z wymiany (krok „Wymiana tokenu RFC 8693”). Punkt `wallet.pass.import_from_mail` ma drugi slot w stanie pustym listy przepustek (kotwica `empty-state.actions`).

Fragment deklaracji:

```json
{
  "schema_version": 1,
  "app": "wallet",
  "extensions": [
    {
      "id": "wallet.spending.analyze",
      "app": "wallet",
      "place": {
        "surface": "web",
        "view": "activity",
        "anchor": "toolbar.after-filters",
        "placement": "toolbar",
        "route": "/activity",
        "trigger": "premium-wallet-spending-analyze"
      },
      "action": "analyze",
      "title_key": "premium.wallet.spending.analyze",
      "data": [
        { "name": "period_start", "type": "iso-date", "required": true },
        { "name": "period_end", "type": "iso-date", "required": true }
      ],
      "user_input": false,
      "required_scopes": ["nexus.agent", "nexus.wallet.read", "nexus.billing"],
      "free_behavior": "teaser",
      "funnel": {
        "viewed": "wallet.premium_extension.viewed",
        "activated": "wallet.premium_extension.activated"
      },
      "premium_provider": "agent",
      "status": "planned"
    }
  ]
}
```

## 8. Bezpieczeństwo i limity Free

### 8.1 PCI DSS i dane płatnicze

- Zakres SAQ A: dane karty wyłącznie na stronach Stripe (Checkout, Customer Portal, strona faktury). Wallet nie osadza `js.stripe.com`.
- Test `tests/test_no_card_data.py` przeszukuje schemat bazy `nexus_wallet`, zawartość kluczy Valkey `wallet:*` po teście i odpowiedzi API pod kątem wartości pasujących do PAN (Luhn, 13–19 cyfr) — zero trafień; kontrola jakości blokuje zależności `stripe`, `@stripe/*`.

### 8.2 Świeże uwierzytelnienie

Wallet nie wykonuje operacji finansowych, więc nie wymaga świeżego logowania. Trasy zapisu płatności w `nexus-billing` (`checkout-sessions`, `plan-changes`, `portal-sessions`, `top-ups`) wymagają `auth_time` ≤ 600 s — inaczej 401 `wymagane-logowanie` z `reason=reauthentication` (`docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”); obsługuje to ekran `{home}/billing`. „Zapłać” przy fakturze otwartej prowadzi na stronę Stripe, gdzie płatność potwierdza Stripe (3-D Secure).

### 8.3 Pozostałe zasady

- Izolacja kont: każde zapytanie do `wallet_passes` z warunkiem `user_id = sub`; zasób innego konta — 404.
- Sesja: ciasteczko `__Host-nexus_wallet_session` (`HttpOnly`, `Secure`, `SameSite=Lax`); żądania zmieniające stan wymagają `X-Nexus-Request` i zgodnego `Origin`.
- Limity szybkości (429 `zbyt-wiele-zadan` z `Retry-After`): trasy `GET` 60 żądań/min na konto; `/passes/import` i `PUT …/ticket-pdf` po 30 na godzinę; `/premium-extension-events` 120 na godzinę; równocześnie najwyżej 4 zapisy PDF na proces.
- Import `.pkpass`: limit `wallet.import_max_bytes`, odczyt `zipfile` bez rozpakowania na dysk, odrzucenie wpisów z `..` i ścieżek absolutnych, najwyżej 50 wpisów i 20 MiB po rozpakowaniu.
- PDF biletu przechodzi przez backend wyłącznie w pamięci (≤ 10 MiB), sygnatura `%PDF-`, skan antywirusowy w Cloud; Wallet nie parsuje treści PDF.
- Trasy dla usług wyłącznie na porcie 9341; Caddy ich nie wystawia (test w kroku „Szkielet repozytorium, kontrola jakości, szkielet usługi, BFF i weryfikacja tokenów”).
- Dziennik audytu (`docs/adr/0013-security-and-gdpr.md`, `audit_log`): usunięcie przepustki, usunięcie PDF biletu w Cloud, rotacja klucza przepustek, usunięcie danych konta, część eksportu — z `request_id`.
- Nagłówki bezpieczeństwa i CSP według `docs/adr/0013-security-and-gdpr.md`; `Referrer-Policy: no-referrer` na trasach `/invoices/*`.

### 8.4 Limity Free (katalog uprawnień `docs/architecture/billing.md`, część „Model uprawnień Free/Premium” — wartości nie są zaszywane)

| Limit | Cecha | Free | Premium |
|---|---|---|---|
| Liczba przepustek | `wallet.passes` | 100 (`docs/architecture/ecosystem-structure.md`, rozdział „Limity Free”, decyzja sprawa 16) | 1000 |
| Rozmiar pliku `.pkpass` i PDF biletu | `wallet.import_max_bytes` | 10 MiB | 10 MiB |
| Pliki PDF biletów | `storage.bytes` (składowa `cloud`) | wspólny licznik | wspólny licznik |
| Historia zakresu pracy | usługa `agent` | niedostępna (402) | dostępna |

## 9. Dane do runbooka

| Pozycja | Wartość |
|---|---|
| Usługi systemd | `wallet` (uvicorn na 9340 i aplikacja wewnętrzna na 9341, przekaźnik `event_outbox`, konsument `wallet.events`), `wallet-reminders` + `.service` (`oneshot`, co 15 min), `wallet-migracje` (`oneshot`, wołana przez promocję); `danaco-nexus-wallet.target`; przyrostki: przedsionek ekosystemu `-test`, przedsionek składnika `-przedsionek` |
| Konta systemowe | `nexus-wallet`, `nexus-wallet-test`, `nexus-wallet-przedsionek`; UID 1114, 1214, 1314 (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Konwencje (wiążące dla 26 składników)”) |
| Porty | rozdział „Porty składnika”; nasłuch wyłącznie `127.0.0.1`; Caddy kieruje ruch tylko na port `+0` |
| Caddy | `<katalog konfiguracji Caddy>/witryny/nexus-wallet.caddy`: host `wallet.danaco-nexus.pl`; `/api/wallet/v1/*` (bez `internal`) — 9340; reszta — statyczny `web/dist` |
| Magazyny | PostgreSQL 5436 `nexus_wallet` (przedsionki: klaster 5434); Valkey środowiska (`wallet:*`); Valkey szyny (strumień `nexus:events:wallet`; grupa `wallet.events` na `nexus:events:billing`, `nexus:events:identity`); Nexus Cloud `/Wallet/` |
| Sekrety (`<katalog sekretów>/`, `LoadCredential`) | `pass-encryption-key`, `pass-encryption-key-previous` (w trakcie rotacji), klucz prywatny klienta `klucz-uslugi.pem` (`nexus-wallet-service` i `nexus-wallet-web`, `private_key_jwt`), klucz sesji BFF, hasła Valkey; brak sekretów Stripe |
| Zimny start | PostgreSQL — Valkey środowiska — Valkey szyny — `nexus-identity` (JWKS) — `nexus-billing` — `danaco-nexus-wallet-migracje` — `danaco-nexus-wallet` — zegar przypomnień; brak `nexus-cloud` nie blokuje startu |
| Awaria `nexus-billing` | sekcje rozliczeń 503 z komunikatem, przepustki działają; kontrola `billing` z ostrzeżeniem, nie `ok=false` |
| Awaria `nexus-cloud` | przepustki działają; PDF biletu — 503 „Pliki biletów są chwilowo niedostępne.”; kontrola `cloud` z ostrzeżeniem |
| Awaria szyny | wpisy czekają w `event_outbox`; konsumenci ponawiają połączenie 1–30 s |
| Rotacja klucza przepustek | nowy plik `pass-encryption-key` z nowym `key_id`, stary — `pass-encryption-key-previous`; `nexus-wallet-cli rotate-pass-key` przeszyfrowuje partiami po 500; po 0 wierszy ze starym `key_id` — usunięcie pliku poprzedniego |
| Kontrola zdrowia | `GET 127.0.0.1:<port>/health/live`; `GET 127.0.0.1:<port>/health/ready?rodzaj=lekka\|ciezka` (`{skladnik, wersja, kontrole: [...]}`, 503 przy `ok=false`). `lekka`: `postgres`, `valkey`, `valkey-events`, `jwks`. `ciezka` dodatkowo: `outbox` (> 30 min — `ok=false`), `opoznienie-konsumentow` (`nexus_events_lag_seconds{group="wallet.events"}` > 300 s — ostrzeżenie, > 1800 s — `ok=false`), `martwe-zdarzenia` (> 0 — ostrzeżenie), `przypomnienia` (ostatnie uruchomienie zegara starsze niż 45 min — ostrzeżenie), `billing` i `cloud` (niedostępność — ostrzeżenie) |
| Metryki | `/metrics` na 9341: `http_requests_total`, `http_request_duration_seconds`, metryki szyny (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Biblioteka szyny”), `nexus_wallet_passes_total`, `nexus_wallet_billing_upstream_errors_total{route}`, `nexus_wallet_reminders_last_run_timestamp` |
| Zależności zewnętrzne | Stripe pośrednio (przez `nexus-billing`) |

## 10. Rejestr decyzji i sprawy do decyzji właściciela

Decyzje o cenach, planach, okresach rozliczenia, `nexus_tier`, katalogu `cennik.json` i lejku są w `docs/adr/0014-pricing-and-funnel.md` (rozdziały „Sprawy do decyzji właściciela” i „Rejestr decyzji tego opracowania” tego rozwiązania) — Wallet ich nie powtarza.

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| Płatności tylko w nexus-billing | Wallet bez własnego źródła prawdy płatności; jedyne źródło — `nexus-billing` | `docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Styk z Nexus Wallet” | tak |
| Zmiana karty przez Stripe Customer Portal | Zmiana karty przez Stripe Customer Portal + Checkout, nie Elements | SAQ A, gotowy kod `utworz_sesje_portalu` | tak |
| Przepustki i karty lojalnościowe w Free | Przepustki i karty lojalnościowe w Free, bez płatności zbliżeniowych i bez Apple/Google Wallet | rozdział „Decyzja: przepustki i karty lojalnościowe wchodzą do Free” | tak |
| Token użytkownika w BFF Wallet | BFF Wallet przekazuje token użytkownika (`aud=nexus-billing`) do `nexus-billing`; brak poświadczeń działania w imieniu dowolnego konta | rozdział „Sposób wywołania nexus-billing” | tak |
| Wallet jako widok płatności | Wallet tylko widok; operacje zapisu płatności na ekranie `{home}/billing` | `docs/architecture/billing.md`, decyzja „Ekrany płatności wyłącznie w nexus-home” | tak (sprawa „Operacje płatności z ekranów Wallet”) |
| Odrzucanie numerów kart płatniczych | Odrzucanie numerów kart płatniczych w przepustkach | utrzymanie Wallet poza PCI DSS | tak |
| Zapis PDF biletu w Cloud | PDF biletu zapisuje backend Wallet trasą usługową Cloud (`/Wallet/`, krok „Trasy usługowe dla aplikacji (port wewnętrzny)”); rezerwację wykonuje Cloud | węższy skutek kompromitacji niż `nexus.cloud.write` w przeglądarce | tak |
| Przypomnienia o przepustkach | Przypomnienia `wallet.pass.event_upcoming` i `wallet.pass.expiring` z polem `reminder_kind`; rodzaje powiadomień `wallet.*` z katalogu `docs/adr/0007-notifications.md` | jedno brzmienie w trzech dokumentach | tak |
| Konsumenci szyny w procesie API | Konsumenci szyny w procesie API; jedna jednostka długo działająca + zegar `oneshot` | jedna jednostka na składnik w części „Usługi serwera, środowiska, izolacja, panel operatora” | tak |
| Historia transakcji z nexus-billing | Historia transakcji z `GET /api/billing/v1/transactions` (z rodzajem `refund`), bez składania w Wallet | jedno źródło; zwroty i noty korygujące zna tylko `nexus-billing` | tak |

| Nr | Sprawa | Warianty | Rekomendacja |
|---|---|---|---|
| Sprawa 05 | Przepustki Wallet w Nexus Search | (a) poza indeksem w etapie 1; (b) indeksowane bez kodu, numeru i notatek (krok „Dokumenty dla Nexus Search”, +1,5 osd) | (a) — zgodnie z `docs/architecture/search.md`, decyzja „wyłączenia z indeksu” |
| Sprawa 1 | Operacje płatności z ekranów Wallet | (a) Wallet tylko widok, przyciski — `{home}/billing`; (b) formularze zapisu w Wallet | (a) na pierwsze wydanie; (b) po danych z lejka, jeśli przejście Wallet — Home obniża konwersję (koszt ok. 3 osd) |
| Sprawa 5 | Faktury w Nexus Search | (a) poza indeksem; (b) rodzaj `invoice` (numer, data, kwota) | (a) |

## 11. Ścieżki źródłowe sprawdzone

Ścieżki bez przedrostka są względne wobec kodu Nexusa AI 1.0; pozostałe korzenie oznaczono nazwą.

| Ścieżka | Co potwierdza |
|---|---|
| `backend/nexus/platnosci/klient.py` (stan z 03.10.2026; plik usunięty później w Nexusie 1.0) | protokół `KlientStripe`, `utworz_sesje_portalu`, `lista_faktur` |
| `backend/nexus/platnosci/uslugi.py` (w. 323–324, 849) (stan z 03.10.2026; plik usunięty później w Nexusie 1.0) | przepływ portalu `subscription_cancel` |
| `backend/nexus/platnosci/powiadomienia.py` (stan z 03.10.2026; plik usunięty później w Nexusie 1.0) | `po_zdarzeniu` — korespondencja o płatnościach |
| `backend/nexus/api/modules/platnosci.py` | trasy `/api/platnosci/*` (następca w `nexus-billing`) |
| `docs/platnosci/README.md`, `KREDYTY.md` | trasy, stany, konfiguracja portalu, zasady kredytów |
| `frontend/src/platnosci/` | ekrany i ich przeznaczenie (rozdział „Przejście kodu”) |
| `frontend/src/modules/platnosci/index.tsx` | moduł `/m/platnosci` |

---

## Załącznik 1. Kontrakt wspólny — wiersze dotyczące Nexus Wallet (`docs/adr/0004-shared-data-and-sync.md` i kontrakt aplikacji Free)

**Magazyn prawdy (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Mapa”)**

| Aplikacja (repozytorium) | Byty | Magazyn prawdy | Protokół dostępu klientów | Magazyn pomocniczy (PostgreSQL 5436, baza aplikacji) | Fakty z kodu |
|---|---|---|---|---|---|
| Nexus Wallet (`nexus-wallet`) | **przepustki**, przypomnienia; widok płatności | przepustki: PostgreSQL `nexus_wallet`; PDF biletów w Nexus Cloud (`/Wallet/`); płatności: `nexus-billing` i Stripe | REST przez BFF | `wallet_passes`, `wallet_pass_reminders`, `wallet_preferences`, `event_outbox`, `processed_events`, `account_deletions`, `export_parts`; Valkey `wallet:summary:{sub}` (TTL 60 s) | rozdział „Model danych” |

**Klienci offline i konflikty (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Reguły offline i konfliktów”)**

| Typ danych | Zapis offline | Wykrycie konfliktu | Rozstrzygnięcie | Ziarnistość scalania |
|---|---|---|---|---|
| przepustki | nie (odczyt z pamięci klienta) | `If-Match` — 412 | klient pobiera świeży zasób i ponawia zmianę pola | pole |
| płatności | nie | — | operacje płatnicze wyłącznie online | — |

**Rejestr typów zdarzeń (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”)** — typy nadawcy `nexus-wallet`, ładunki i konsumenci: tabela w rozdziale „Zdarzenia” (jedno źródło).

**Zachowanie przy przekroczeniu przestrzeni (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Zachowanie aplikacji przy przekroczeniu”)**

| Aplikacja | `warning` | `exceeded` | Kod i komunikat | Skąd aplikacja zna stan |
|---|---|---|---|---|
| Nexus Wallet | — | przepustki działają; PDF biletu — odmowa | 429 `limit-planu` | `GET /api/cloud/v1/internal/users/{sub}/quota` i odpowiedź Cloud |

**Usuwanie konta — zakres danych (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Co usuwa każdy odbiorca”)**

| Dzisiejszy krok w `usun_dane_konta` | Odbiorca (`deletion_consumers`) | Co usuwa w Nexus 2.0 |
|---|---|---|
| — (nowa aplikacja) | `wallet` | tabele z rozdziału „Usuwanie konta i eksport danych”; dane płatności zostają w `nexus-billing`, PDF biletów usuwa `cloud` |

**Wpływ `docs/adr/0004-shared-data-and-sync.md` na aplikację (rozdział „Wpływ na aplikacje i usługi”)**

| Aplikacja | Magazyn prawdy | Publikuje | Konsumuje (grupa `wallet.events`) | Licznik przestrzeni | Offline | Usuwanie / eksport | Kroki w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Wallet | `nexus_wallet` (przepustki) + `nexus-billing` | `wallet.pass.event_upcoming`, `wallet.pass.expiring`, lejek; `wallet.pass.created/.updated/.deleted` tylko po decyzji „indeksować przepustki” | `billing.*` (rozdział „Zdarzenia”), `identity.account.deleted`, `identity.account.export_requested` | PDF w składowej `cloud` | brak zapisu offline | konsument `identity.account.deleted`; `passes.json` | krok „Zdarzenia i cykl życia konta”, krok „Przypomnienia przepustek i powiadomienia” |

**Wpływ kontraktu aplikacji Free (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Kontrakt aplikacji Free”)**

| Aplikacja | Backend | Punkty rozszerzeń | Szyna: publikacja / konsumpcja | Licznik przestrzeni | Cykl życia konta | Kontrole jakości | Krok w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Wallet | FastAPI — Python | 4 | tak / tak | 429 dla PDF | konsument `identity.account.deleted` + `passes.json` | wszystkie | krok „Punkty rozszerzeń Premium” |

## Załącznik 2. Runbook Nexus Wallet — elementy swoiste (`docs/adr/0015-support-and-operations.md`)

Sekcje „Cofnięcie wydania” i „Odtworzenie z kopii” mają treść wspólnego wzoru runbooka (kopie wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela).

| Sekcja | Treść |
|---|---|
| Usługi | `wallet` (API, BFF, przekaźnik outboksu, konsumenci `wallet.events`), `wallet-reminders` + `.service`, `wallet-migracje`, `danaco-nexus-wallet.target` |
| Porty | rozdział „Porty składnika” |
| Magazyny | płatności: `nexus-billing` (Wallet bez danych finansowych); przepustki: `nexus_wallet` (pola szyfrowane); Valkey `wallet:summary:{sub}` bez pola metody płatności; PDF biletów w Cloud `/Wallet/` |
| Zimny start | PostgreSQL — Valkey — Valkey szyny — `nexus-identity` — `nexus-billing` — `-migracje` — `danaco-nexus-wallet` (`9340/health/ready`) — zegar przypomnień |
| Rotacja sekretów | klucz przepustek (rozdział „Model danych użytkownika”), klucz sesji BFF, klucz klienta usługi, hasła Valkey; brak sekretów Stripe |
| Swoiste awarie | `nexus-billing` niedostępny — sekcje rozliczeń 503, przepustki działają; rozjazd stanu po webhooku — runbook `nexus-billing` (ponawianie webhooków); zegar przypomnień nie działa — kontrola `przypomnienia` z ostrzeżeniem, ręcznie `nexus-wallet-cli reminders-run` |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

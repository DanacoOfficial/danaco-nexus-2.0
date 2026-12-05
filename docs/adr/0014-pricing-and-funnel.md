<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0014-pricing-and-funnel.md -->
<!-- Responsibility:   Documents 0014-pricing-and-funnel.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Cennik i lejek

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Temat | Oferta planów (decyzja właściciela 04.10.2026), kredyty, lejek od rejestracji Free do Premium, `cennik.json` jako jedyne źródło cen, strony cennika, mierniki konwersji |
| Warstwa | fundament (`platnosci`, `witryna`, `home`) i aplikacje Free (punkty styku) |
| Zlecenie | `docs/architecture/product-vision.md` (właściciel, 2026-10-03) |
| Podstawa | `docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”, `docs/architecture/overview.md`, `docs/architecture/ecosystem-structure.md`, plan wykonawczy `overview` (poza repozytorium), `docs/architecture/billing.md` (części „Płatności, kredyty i rozliczenia” i „Model uprawnień Free/Premium”), `docs/architecture/home.md`, `docs/architecture/website.md`, `docs/architecture/wallet.md` |
| Stan kodu sprawdzony | `nexus-ai/backend/nexus/platnosci/plany.py`, `nexus-ai/backend/nexus/lejek/*`, `nexus-ai/docs/lejek/*`, `danaco-nexus-pl/src/dane/cennik.json` (odczyt 2026-10-04) |
| Data | 2026-10-04 |
| Hierarchia przy sprzeczności | `docs/architecture/product-vision.md` — rozstrzygnięcia wiążące — `docs/architecture/overview.md` — ten dokument — pliki składników |

## Spis treści

1. Problem i stan wyjściowy
2. Oferta planów
3. Obecne konta i konto gościa
4. Kredyty
5. `cennik.json` — jedyne źródło cen
6. Lejek od rejestracji Free do Premium
7. Strony cennika i oferty
8. Mierniki konwersji (moduł `funnel`)
9. Architektura i interfejsy — zestawienie
10. Kroki wdrożenia
11. Wpływ na aplikacje i usługi
12. Ryzyka
13. Niezgodności w innych plikach do poprawy
14. Sprawy do decyzji właściciela
15. Rejestr decyzji tego opracowania

---

## 1. Problem i stan wyjściowy

### 1.1 Fakty z kodu (2026-10-04)

| Fakt | Źródło |
|---|---|
| Plany sprzedażowe `osobisty`, `pro`, `zespol` („Grupa”) i wewnętrzny `bez_limitu` | `nexus-ai/backend/nexus/platnosci/plany.py` w. 89–182 |
| Kredyty na okres: 4 000 / 20 000 / 20 000 (wspólne dla grupy) / 1 000 000 | `plany.py` `kredyty_okresowo` |
| Zadania naraz w kodzie: 4 / 8 / 8 | `plany.py` `limity["zadania_rownolegle"]` |
| Skrzynki: 1 / 10 / 10; przestrzeń 1 GB / 2 GB / 2 GB na osobę | `plany.py`, `cennik.json` |
| Okres próbny tylko w Osobistym: 7 dni, karta, 300 kredytów, 100 MB, bez poczty, synchronizacji i wersji plików | `plany.py` w. 114–116, `cennik.json` `okresProbny` |
| Żaden plan nie jest bezpłatny; konto bez planu ma zakres okresu próbnego | `platnosci/uprawnienia.py` |
| Kwoty: 89 zł, 249 zł, 249 zł + 49 zł/os. (2–20), tylko miesięcznie; spoza kodu (`DANACO_NEXUS_2_BILLING_AMOUNTS`), zgodność ze Stripe pilnowana ręcznie | `docs/platnosci/README.md` |
| Witryna: `src/dane/cennik.json` („Jedyne źródło cen witryny”), kod Grupy `grupa`, zadania naraz **1 / 4 / 8** (kod egzekwuje 4 / 8 / 8) | `danaco-nexus-pl/src/dane/cennik.json` |
| Przedłużenie dostępu: 20, 50, 100, 150, 200 zł | `platnosci/kredyty.py` |
| Lejek: 16 zdarzeń (`wejscie_konto_probne`, `rejestracja`, `plany_obejrzane`, `kasa_otwarta`, `platnosc_udana` …), tabele `lejek_konta_testowe`, `lejek_zrodla_wejscia` (UTM + znacznik `z`), `lejek_zdarzenia`, `lejek_parametry_marzy`, pulpit Metabase, raport marży | `backend/nexus/lejek/*`, `models/lejek.py`, `deploy/lejek/`, `tools/lejek/metabase_pulpit.py` |
| Zasada oceny: bez testów A/B (ruch zbyt mały), kohorty tygodniowe, jedna zmiana na etap na tydzień, próg zapisany przed wdrożeniem | `docs/lejek/zasada-oceny.md`, `dziennik-decyzji.md` |
| Konto gościa `/wyprobuj`: `POST /api/auth/gosc`, plan `probny`, 2 dni, 300 kredytów, pełny agent; od cf31aaf konto powstaje dopiero po „Zacznij” | `api/auth.py` w. 497–577 |
| Stan produkcji: 2 konta klientów portalu + konto właściciela, **0 subskrypcji Stripe**, 0 skrzynek i 0 kont Nextcloud klientów | `docs/architecture/ecosystem-structure.md` 13.3, (migracja z Nexusa 1.0 – poza planem 2.0) 2.3 |

### 1.2 Co trzeba rozwiązać

1. Dziś istnieją trzy miejsca z cenami (`plany.py`, `DANACO_NEXUS_2_BILLING_AMOUNTS` + ceny Stripe, `cennik.json` witryny) i dwie rozbieżności (kod `zespol`/`grupa`, zadania naraz).
2. Dzisiejsze plany są planami dostępu do AI bez wersji bezpłatnej. Nexus 2.0 ma ofertę z `docs/architecture/overview.md`, podrozdział „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”: Free (Nexus Home + 10 aplikacji, bez AI i bez miejsca na pliki), Personal Standard (miejsce bez AI) i cztery plany z Agentem Nexus (Personal Premium, Professional, Business, Ultra AI).
3. Lejek mierzy dziś drogę „gość z AI — zakup”. Nowa droga: rejestracja Free — używanie aplikacji — zetknięcie z punktem rozszerzenia Premium albo z limitem planu — oferta — płatność (okresu próbnego nie ma). Punkty styku leżą w aplikacjach, które nie mogą wywoływać AI.
4. Decyzja właściciela 04.10.2026 zastępuje zasadę ze zlecenia „Premium nie jest więcej GB”: plany różnią się miejscem i zakresem pracy Agenta, a przekroczenie dowolnego limitu prowadzi do propozycji wyższego planu.

---

## 2. Oferta planów

### 2.1 Decyzja właściciela (04.10.2026)

Oferta, ceny i limity — wyłącznie `docs/architecture/overview.md`, podrozdział „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”; ten rozdział opisuje skutki dla cennika, lejka i stron. Dotychczasowa rekomendacja (Free + Premium 89 zł + Premium dla grupy 249 zł + 49 zł/os., 7 dni próby) jest wycofana.

### 2.2 Oferta

| Parametr | Free | Personal Standard | Personal Premium | Professional | Business | Ultra AI |
|---|---|---|---|---|---|---|
| kod (`nexus_tier`) / `nexus_plan` | `free` / `free` | `standard` / `standard` | `premium` / `premium` | `professional` / `premium` | `business` / `premium` | `ultra` / `premium` |
| cena netto / mies. (+ 23% VAT) | 0 zł | 8,50 zł | 89 zł | 249 zł | 449 zł | 889 zł |
| cena netto / rok (11 × miesiąc) | — | 93,50 zł | 979 zł | 2 739 zł | 4 939 zł | 9 779 zł |
| miejsce (pliki, zdjęcia, poczta, bilety) | brak; poczta 50 MB, bilety 10 MB osobno | 100 MB | 1 GB | 2 GB | 4 GB | 2 GB |
| Agent Nexus i 8 usług Premium | — | — | tak | tak | tak | tak |
| zakres pracy Agenta (wewnętrznie, nie pokazywany) | — | — | 4 000 | 20 000 | 20 000 | 80 000 |
| szczególne | Cloud i Photos — baner z propozycją planu; plik w czacie do 10 MB | — | — | — | własna domena poczty; łączenie usług z kontami Business tej samej domeny | największy zakres pracy |

Wspólne: 1 skrzynka na użytkownika, bez okresu próbnego, bez sprzedaży miejsc w grupie, płatność miesięczna albo roczna, przedłużenie dostępu (20, 50, 100, 150, 200 zł netto) w planach z AI, liczba prac Agenta w toku bez limitu (ogranicza ją zakres pracy). Rejestracja Free nie wymaga karty; skrzynka działa po potwierdzeniu adresu — ochrona domeny `nexus.mail.pl`.

### 2.3 Zasada treści oferty

| Zasada | Kontrola maszynowa |
|---|---|
| Ceny na witrynie, banerach i stronach oferty — netto z dopiskiem „+ 23% VAT”; kwota z VAT na ekranie zakupu w Nexus Home i w kasie Stripe | walidator `cennik.json` (pole `cenyNetto: true`, `vat: 23`); test zbudowanego HTML: każda kwota oferty ma w tym samym elemencie dopisek „+ 23% VAT”; test E2E ekranu zakupu: kwota z VAT obecna przed przyciskiem płatności |
| Słowo „kredyt”, liczby kredytów, nazwy silnika i dostawcy modelu nie występują w żadnej treści dla klienta (zakres pracy opisowo: „×5”, „×20”, „największy zakres pracy”) | test słownikowy walidatora; `GET /api/billing/v1/credits` bez liczb (rozdział „Kredyty”) |
| Free opisane jako środowisko, nie jako „wersja próbna” | przegląd treści przez właściciela (porównanie 1:1 przed podmianą strony publicznej, `docs/architecture/ecosystem-structure.md`, decyzja „teksty dla użytkownika”) |
| Przekroczenie dowolnego limitu w każdym planie — baner z propozycją wyższego planu (`plans.upgrade_to`) | test kontraktu `limit-planu` i `brak-kredytow`: odpowiedź ma `upgrade_url` z `to=<kod>`; wyjątek: Ultra AI przy kredytach — przedłużenie dostępu |

---

## 3. Obecne konta i konto gościa

### 3.1 Obecne konta (bez mapowania planów)

Produkcja nie ma płacących klientów (0 subskrypcji Stripe; `docs/architecture/ecosystem-structure.md` 13.3, migracja z Nexusa 1.0 – poza planem 2.0 2.3), więc planów nie mapuje się i nie ma praw nabytych:

| Dziś | `nexus_plan` / `nexus_tier` | Komunikat |
|---|---|---|
| konto klienta portalu z dowolnym planem i stanem | `free` / `free` | „Twoje konto to teraz konto Nexus Free. Plany z Agentem Nexus znajdziesz w Nexus Home.” |
| `bez_limitu` (konto właściciela) | `premium` / `internal_unlimited` | brak |
| gość `/wyprobuj` (`probny`) | — | nie migruje (rozdział „Konto gościa `/wyprobuj` — wygaszone”) |

Mapa `nexus-platform/migrations/mapy/plany.json` ma dwa wpisy (rozdział „`mapy/plany.json`”).

### 3.2 Plan z ceny, nie z metadanych

`nexus-billing` wyznacza `plans.code` subskrypcji z identyfikatora ceny Stripe (mapa `stripeLookupKeys` z `cennik.json` — kod; dwie ceny na plan: `month`, `year`); `metadata.nexus_plan_code` jest kopią. Przy rozjeździe wygrywa cena, a `nexus-billing` zapisuje ostrzeżenie `nexus_billing_catalog_metadata_mismatch_total`. `nexus_tier` w tokenie = `plans.code`.

### 3.3 Konto gościa `/wyprobuj` — wygaszone

| Wariant | Ocena |
|---|---|
| **A. Wygasić konto gościa z AI; `/wyprobuj` — 301 na rejestrację Free — wybrany** | Free jest bezpłatne, więc „wypróbowanie Nexusa” to założenie konta Free; okresu próbnego planów nie ma (decyzja właściciela 04.10.2026). Konto gościa daje AI anonimowo (koszt 300 kredytów na adres IP) i łamie zasadę „Free = środowisko, AI = Premium”. Od 20.09 żadne konto gościa nie przeszło do zakupu. |
| B. Zostawić gościa jako pokaz Agenta | Odrzucony: trzeci, anonimowy poziom z AI. |

Skutki: `POST /api/auth/gosc`, `GOSC_*`, `LicznikKontGoscia` nie przechodzą do `nexus-identity` po oknie przełączenia migracji: tożsamość, płatności i profil Home (w okresie przejściowym konto `kind='trial'` bez AI, `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, decyzja „Konto próbne bez AI, bez skrzynki i bez Nexus One”); `/wyprobuj` — 301 `{home}/api/home/v1/auth/login?screen=register&plan=free&source=witryna-wyprobuj` (`docs/architecture/ecosystem-structure.md` 13.4); zdarzenie `wejscie_konto_probne` wygasa. Do wygaszenia badania produkcji nadal blokują na `/wyprobuj` żądania inne niż GET/HEAD.

---

## 4. Kredyty

Okresu próbnego nie ma w żadnym planie (decyzja właściciela 04.10.2026); tabela `trial_usages`, pole `okresProbny` i stan `trialing` nie powstają.

### 4.2 Kredyty

| Ustalenie | Szczegół |
|---|---|
| Rola | wewnętrzna jednostka pracy Agenta Nexus, wyłącznie w planach z AI; kontrakt rezerwacji `credit-reservations` w `docs/architecture/billing.md` P 4 |
| Free i Personal Standard | saldo nie istnieje; rezerwacja — `402 wymagany-premium`; Wallet i Nexus Home nie pokazują sekcji zakresu pracy |
| Prezentacja | liczby kredytów **nie są pokazywane**. `GET /api/billing/v1/credits` zwraca `usage_share` (0–1), `period_end`, `exhausted`, `top_up_available`; pola `balance`, `granted`, `used` tylko w trasie operatora `GET /api/billing/v1/internal/accounts/{sub}` |
| Treść | pasek „Wykorzystany zakres pracy” w Nexus Home i Wallet; brak słowa „kredyt” |
| Przelicznik | `DANACO_NEXUS_2_CREDITS_PER_1K_INPUT`, `_WYJSCIE`, `_MINIMUM`, `KOSZT_NARZEDZI` — `nexus-billing/apps/api/src/nexus_billing/credits/rates.py` bez zmian wartości |
| Wartości okresowe | `tiers.yaml` (`credits_per_period`: 4 000 / 20 000 / 20 000 / 80 000) — kolumna `plans.credits_per_period`; `cennik.json` ich nie zawiera |
| Brak salda | `402 brak-kredytow` z `upgrade_url` (propozycja wyższego planu) i `top_up_url` = `{home}/billing?view=top-up`; zdarzenia `billing.credits.low` (≥ 85 %), `billing.credits.exhausted` |
| Weryfikacja wartości | pomiar koszyka (`nexus-ai/docs/platnosci/pomiar-koszyka.md`, metoda gotowa, pomiaru brak) — kontrola kosztu planów przy wartościach z podrozdziału „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” (krok „Wpis decyzji właściciela o ofercie”) |

---

## 5. `cennik.json` — jedyne źródło cen

### 5.1 Decyzja o miejscu

| Wariant | Ocena |
|---|---|
| **A. `nexus-billing/config/catalog/cennik.json` + `cennik.schema.json`; artefakt `nexus-billing` zawiera skompilowany `dist/catalog/cennik.json`; witryna, Nexus Home i Wallet czytają ten sam katalog — wybrany** | jedno źródło dla kodu, który pobiera pieniądze, i stron, które je obiecują (`docs/architecture/billing.md`, decyzja „Ceny planów” z rejestru tego opracowania i decyzja o katalogu planów części „Model uprawnień Free/Premium”); usuwa `KATALOG` z `plany.py`, `DANACO_NEXUS_2_BILLING_AMOUNTS` i ręczną kontrolę zgodności ze Stripe |
| B. Plik w witrynie | odrzucony: `nexus-billing` nie może zależeć od witryny; dziś skutkiem są rozbieżności z 1.1 |
| C. Ceny tylko w Stripe, strony z API | odrzucony: witryna jest statyczna (Astro, Lighthouse 100/100) i nie zależy od API przy budowie; opisy planów nie mieszkają w Stripe |

Podział liczb (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, decyzja „Liczby limitów wyłącznie w `entitlements/catalog/tiers.yaml`; `catalog/cennik.json` bez limitów”): **ceny netto, stawka VAT, kody, nazwy, opisy, kwoty przedłużenia** — `catalog/cennik.json`; **limity cech i kredyty okresowe** (miejsce, poczta, bilety, plik w czacie, urządzenia, zakres pracy) — wyłącznie `entitlements/catalog/tiers.yaml`. Plik źródłowy `cennik.json` nie ma pola `limity`; plik skompilowany `dist/catalog/cennik.json` dostaje `plany[].limity` (miejsce i limity pokazywane w ofercie — bez kredytów) z `tiers.yaml` przy budowie artefaktu (polecenie `nexus-billing-cli catalog build`).

### 5.2 Kształt pliku źródłowego

Klucze polskie jak w dzisiejszym pliku witryny (ciągłość `src/lib/cennik.js`); wartości kodów po angielsku, bo trafiają do tokenu (`nexus_tier`) i Stripe. Kwoty w złotych jak dziś; `nexus-billing` przelicza na `*_minor`.

```json
{
  "$schema": "danaco-nexus.pl/schematy/cennik.schema.json",
  "wersjaSchematu": 3,
  "wersjaKatalogu": "2026-10-04",
  "decyzja": "Decyzja właściciela z 2026-10-04",
  "waluta": "PLN",
  "cenyNetto": true,
  "vat": 23,
  "rokZaMiesiecy": 11,
  "plany": [
    { "kod": "free", "nazwa": "Nexus Free", "grupa": "free", "cena": { "miesiac": 0, "rok": 0 },
      "aplikacje": ["home", "mail", "one", "cloud", "photos", "calendar", "contacts", "password", "wallet", "chat", "search"],
      "zawartosc": ["Konto Nexus Home i adres @nexus.mail.pl", "Przeglądarka Nexus One z synchronizacją", "Kalendarz z zadaniami i notatkami, kontakty, hasła, Wallet, Chat i wyszukiwanie"] },
    { "kod": "standard", "nazwa": "Personal Standard", "grupa": "personal", "cena": { "miesiac": 8.50, "rok": 93.50 },
      "stripeLookupKeys": { "miesiac": "nexus_standard_month", "rok": "nexus_standard_year" },
      "zawartosc": ["Wszystkie aplikacje Nexus z miejscem na pliki i zdjęcia"] },
    { "kod": "premium", "nazwa": "Personal Premium", "grupa": "personal", "cena": { "miesiac": 89, "rok": 979 },
      "stripeLookupKeys": { "miesiac": "nexus_premium_month", "rok": "nexus_premium_year" },
      "uslugi": ["agent", "ai", "memory", "workspace", "builder", "studio", "video", "audio", "agents"], "wyrozniony": true,
      "zawartosc": ["Agent Nexus we wszystkich aplikacjach — jedna pamięć, jeden kontekst, jedna historia", "Czat, głos, analiza plików, OCR i multimedia", "Workspace, Builder, Studio, Video, Audio i agenci specjalistyczni"] },
    { "kod": "professional", "nazwa": "Professional", "grupa": "premium", "cena": { "miesiac": 249, "rok": 2739 },
      "stripeLookupKeys": { "miesiac": "nexus_professional_month", "rok": "nexus_professional_year" },
      "uslugi": ["agent", "ai", "memory", "workspace", "builder", "studio", "video", "audio", "agents"],
      "zawartosc": ["Wszystko z Personal Premium", "Pięć razy większy zakres pracy Agenta Nexus"] },
    { "kod": "business", "nazwa": "Business", "grupa": "premium", "cena": { "miesiac": 449, "rok": 4939 },
      "stripeLookupKeys": { "miesiac": "nexus_business_month", "rok": "nexus_business_year" },
      "uslugi": ["agent", "ai", "memory", "workspace", "builder", "studio", "video", "audio", "agents"],
      "zawartosc": ["Wszystko z Professional", "Poczta we własnej domenie firmy", "Wspólny dysk, czat firmowy i pokoje dyskusyjne z kontami Business Twojej firmy", "Wspólne projekty i agenci firmy"] },
    { "kod": "ultra", "nazwa": "Ultra AI", "grupa": "premium", "cena": { "miesiac": 889, "rok": 9779 },
      "stripeLookupKeys": { "miesiac": "nexus_ultra_month", "rok": "nexus_ultra_year" },
      "uslugi": ["agent", "ai", "memory", "workspace", "builder", "studio", "video", "audio", "agents"],
      "zawartosc": ["Wszystko z Professional", "Największy zakres pracy Agenta Nexus — dwadzieścia razy więcej niż w Personal Premium"] }
  ],
  "wewnetrzne": [ { "kod": "internal_unlimited", "doKupienia": false } ],
  "przedluzenie": { "kwoty": [20, 50, 100, 150, 200], "tylkoPlanyZAI": true }
}
```

Miejsce i limity (na przykład „100 MB”, „1 GB”) nie są wpisane w `zawartosc`: trafiają do pliku skompilowanego z `tiers.yaml` jako `plany[].limity` i strony wyświetlają je z tego pola. Kwota roczna jest sprawdzana przez walidator (`rok` = 11 × `miesiac`).

### 5.3 Wartości `tiers.yaml`

Pełny plik — `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Reguła zgodności katalogu” (wartości z `docs/architecture/overview.md`, podrozdział „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”).

### 5.4 Walidator

`nexus-billing/config/catalog/validate.py` (JSON Schema 2020-12 przez `jsonschema` + reguły), uruchamiany w kontroli jakości `nexus-billing` (`nexus-billing-cli catalog check`) i — na pliku skompilowanym — w kontroli jakości `nexus-website` (`check-jsonschema`) oraz w budowie głównej (`website-cennik-zgodny`).

| Reguła | Wynik przy błędzie |
|---|---|
| kody unikalne w `plany` i `wewnetrzne`; każdy kod istnieje w `tiers.yaml`; dokładnie 6 planów sprzedawanych z podrozdziału „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” | kod 1 |
| plan `free`: cena 0, `aplikacje` = dokładnie 11 identyfikatorów (Home + 10) | kod 1 |
| plany `premium`, `professional`, `business`, `ultra` mają dokładnie 9 usług Premium; `free` i `standard` żadnej | kod 1 |
| każdy plan płatny ma `stripeLookupKeys` `miesiac` i `rok`; `rok` = 11 × `miesiac`; `cenyNetto: true`, `vat: 23` | kod 1 |
| plik źródłowy nie zawiera pola `limity` ani `limityTechniczne` | kod 1 |
| `plany[].zawartosc` bez liczb kredytów i bez wartości limitów wpisanych ręcznie (limity tylko z `tiers.yaml`) | kod 1 |
| cała treść bez „kredyt”, „żeton”, nazw silnika i dostawcy modelu | kod 1 |
| `decyzja` ≠ szablon `<data>` w artefakcie promowanym do kanału `wewnetrzna` | kod 1 |
| zgodność kwot ze Stripe: `GET /v1/prices?lookup_keys[]=…` — `unit_amount` = cena × 100, `currency=pln`, `recurring.interval`, `tax_behavior=exclusive` | przy starcie `nexus-billing`: plan `sellable=false`, `/health/ready?rodzaj=ciezka` — `catalog: degraded`, metryka `nexus_billing_catalog_price_mismatch` = 1; w teście dymnym przedsionka — błąd |

### 5.5 Przepływ katalogu przez potok

```mermaid
flowchart LR
  src["nexus-billing<br/>catalog/cennik.json<br/>entitlements/catalog/tiers.yaml"] -->|catalog build + check| art["artefakt nexus-billing<br/>dist/catalog/cennik.json"]
  art -->|kanał wewnetrzna| reg["<katalog wydań>/apps/home"]
  reg -->|pobierz-wejscia.sh| web["nexus-website<br/>wejscia/cennik.json → /cennik, /premium"]
  reg --> lock["nexus-home<br/>components.lock.json"]
  lock -->|website-cennik-zgodny| eco["budowa główna"]
  art -->|start usługi| api["GET /api/billing/v1/catalog"]
  api --> home["Nexus Home /premium, /billing"]
  api --> wallet["Nexus Wallet /plan"]
```

Warunek budowy głównej `website-cennik-zgodny`: `inputs.cennik.version` w manifeście artefaktu witryny = wersja `billing` w `components.lock.json` i `wersjaKatalogu` obu plików równa. Zmiana ceny = PR do `nexus-billing` — promocja — automatyczna przebudowa witryny — jeden PR zamka z obiema wersjami (plan wykonawczy `website` (poza repozytorium) ryzyko 107).

---

## 6. Lejek od rejestracji Free do Premium

### 6.1 Etapy i sygnały

Wyłącznie typy zdarzeń istniejące w katalogach składników (koperta z podrozdziału „Koperta zdarzeń i publikacja”) i zapisy wewnętrzne `nexus-billing`. Żaden sygnał nie niesie treści, adresów e-mail ani tytułów.

| Etap | Definicja | Sygnał | Rodzaj |
|---|---|---|---|
| Wejście | pierwsze wejście z witryny lub kampanii | `POST /api/billing/v1/funnel/source` (UTM + znacznik `z`; za `DANACO_NEXUS_2_BILLING_FUNNEL_SOURCE_ENABLED`) — `funnel_entry_sources` | zapis wewnętrzny |
| Rejestracja Free | konto założone | `identity.account.created` (`signup_context`: `plan`, `app`, `tier`, `source`) | szyna |
| Potwierdzenie adresu | warunek skrzynki i `nexus_active=true` | `identity.account.email_verified` | szyna |
| Pierwsze kroki | lista „Pierwsze kroki” w Home | `home.onboarding.completed` | szyna |
| Aktywacja Free | ≥ 2 różne aplikacje użyte w 7 dni od rejestracji | `mail.message.sent`, `one.device.registered`, `cloud.file.created`, `photos.photo.created`, `calendar.event.created` / `calendar.task.created` / `calendar.note.created`, `contacts.contact.created`, `password.vault.passphrase_set`, `wallet.pass.created`, `chat.message.created` (Search bez zdarzenia aktywności — zapytania nie trafiają na szynę) | szyna |
| Zetknięcie z Premium | wyświetlenie zaślepki działania `teaser` (raz na sesję i działanie) | `<id>.premium_extension.viewed` (`plan=free`) | szyna |
| Zainteresowanie | kliknięcie zaślepki | `<id>.premium_extension.activated` (`plan=free`, `target=offer`) | szyna |
| Obejrzenie oferty | ekran `{home}/premium` | `POST /api/billing/v1/funnel/offer-views` z `from` — `funnel_events` `kind=internal`, `type=offer_viewed` | zapis wewnętrzny |
| Kasa | sesja Checkout utworzona | `POST /api/billing/v1/checkout-sessions` (pole `from`) — `type=checkout_opened` | zapis wewnętrzny |
| Zetknięcie z limitem | odpowiedź `429 limit-planu` albo `402 brak-kredytow` z banerem propozycji planu | `POST /api/billing/v1/funnel/offer-views` z `from=limit:<limit_name>` po kliknięciu baneru | zapis wewnętrzny |
| Pierwsza płatność | pierwsza opłacona faktura subskrypcji konta | `billing.invoice.paid` (`kind=subscription`), pierwsza dla `subject` | szyna |
| Użycie Premium | pierwszy zakończony przebieg Agenta | `agent.run.completed`, pierwszy dla `subject` | szyna |
| Utrzymanie | odnowienie po 1., 3., 6. okresie | kolejne `billing.invoice.paid` | szyna |
| Ryzyko | nieudana płatność, rezygnacja, zakres 85 % / wyczerpany | `billing.payment.failed`, `billing.subscription.changed` (`cancel_at_period_end` false — true), `billing.credits.low`, `billing.credits.exhausted` | szyna |
| Rozszerzenie | przedłużenie dostępu, wyższy plan, dołączenie do organizacji Business | `billing.credits.topped_up` (`reason=top_up`), `billing.subscription.changed` (`tier` wyższy niż `tier_before`), `identity.organization.membership_changed` | szyna |

Decyzja: osobnego zdarzenia otwarcia kasy na szynie **nie ma** — fakt zna tylko `nexus-billing`, a katalog `billing.*` (podrozdział „Katalog zdarzeń fundamentu”) nie ma odbiorcy dla niego poza lejkiem; zapis wewnętrzny w tej samej transakcji co utworzenie sesji wystarcza i nie zmienia kontraktu zdarzeń.

### 6.2 Kontrakt zdarzeń punktów rozszerzeń (rozstrzygnięcie wiążące „Punkty Premium w aplikacjach Free”, `docs/architecture/overview.md`, podrozdział „Punkty rozszerzeń Premium”)

| Element | Ustalenie |
|---|---|
| Deklaracja | `extensions/premium.json` w repozytorium aplikacji Free i `nexus-home`; pole `funnel` = `{"viewed": "<id>.premium_extension.viewed", "activated": "<id>.premium_extension.activated"}` |
| Trasa w aplikacji | `POST /api/<id>/v1/premium-extension-events`, ciało `{"extension_id", "kind": "viewed"\|"activated", "surface", "session_id"}`; nagłówki CSRF `X-Nexus-Request: 1` + `Origin`; `extension_id` spoza deklaracji — `422 walidacja`; 202 bez treści; limit 1 `viewed` na (`sub`, `extension_id`, `session_id`), 60 żądań/min na konto — `429 zbyt-wiele-zadan` |
| Zdarzenia | `<id>.premium_extension.viewed`, `<id>.premium_extension.activated`; `data` (v1): `extension_id` (identyfikator działania `<id>.<miejsce>.<działanie>`), `plan` (`free`/`premium`), `surface` (`web`, `pwa`, `desktop`, `mobile`, `one_webui`), `session_id` (losowy identyfikator karty, bez związku z sesją BFF), `target` (`offer` dla Free, `service` dla Premium — tylko w `activated`) |
| Nexus Home | te same nazwy z prefiksem `home.` (`home.premium_extension.viewed` / `.activated`) przez `POST /api/home/v1/premium-extension-events`; pole `point` z `docs/architecture/home.md` zastępuje `extension_id` (rozdz. 13 poz. 4); punkty `home.dashboard.agent` i sekcja „Nexus Premium” panelu (`home.dashboard.premium`) |
| Przejście do oferty | `{home}/premium?from=<extension_id>` |
| Odbiorca | grupa `billing.funnel` (`nexus-billing/funnel`) |
| Zakaz | żadne żądanie do hostów i tras warstwy 3 w Free (warstwa 4 testu `free-no-ai`) |

Odrzucenie zaślepki („Nie teraz”) nie jest osobnym zdarzeniem — rozstrzygnięcie „Punkty Premium w aplikacjach Free” zna dwa rodzaje. Ukrycie zaślepki do końca sesji zapisuje tylko interfejs w pamięci karty. Udział odrzuceń, jeśli właściciel go zażąda, wymaga nowej wersji `data_version` 2 z rodzajem `dismissed` (decyzja „Pomiar odrzuceń zaślepek”).

### 6.3 Parametry źródła: `from` i `z`

| Parametr | Znaczenie | Wartości | Gdzie zapisywany |
|---|---|---|---|
| `from` | skąd zalogowane konto weszło na ofertę Premium | identyfikator działania z `registry/extensions.json`; `banner:<app>` (baner 402); `dashboard` (panel Home); `wallet` (ekran planu Wallet); `shell` (menu konta, przełącznik aplikacji); `website:<strona>` (rejestracja z witryny z wybranym planem); `limit:<limit_name>` (baner przekroczenia limitu) | `funnel_events.from_ref` (`varchar(120)`, walidacja `^[a-z0-9_.:-]{1,120}$`, wartość spoza wzorca — `other`) |
| `z` | znacznik wezwania wejścia z zewnątrz (dziś w kodzie lejka), przenoszony razem z UTM | dowolny znacznik kampanii, na przykład `wyprobuj`, `cennik-karta-premium` | `funnel_entry_sources.cta` (dziś kolumna `z` w `lejek_zrodla_wejscia`) |

Oba parametry istnieją, bo mierzą różne rzeczy: `z` — wejście anonimowe z witryny i kampanii (przed rejestracją), `from` — punkt w ekosystemie, z którego zalogowane konto przeszło do oferty (`docs/architecture/overview.md`, podrozdział „Punkty rozszerzeń Premium”).

### 6.4 Punkty styku w aplikacjach (działania `teaser`)

Identyfikatory i miejsca pochodzą z deklaracji aplikacji (`docs/architecture/ecosystem-structure.md` 10.3 — lista wiążąca). Działania `hidden` nie tworzą węzła DOM i nie są punktami lejka.

| Aplikacja | Działania `teaser` | Miejsce i moment naturalnej potrzeby | Dostawca w Premium |
|---|---|---|---|
| Nexus Home | `home.dashboard.agent` (karta), sekcja „Nexus Premium” panelu | panel startowy; jedna pozycja „Nexus Premium — Agent Nexus i 8 usług” | Agent Nexus |
| Nexus Mail | `mail.compose.draft_assist`, `mail.thread.summarize`, `mail.message.reply_draft` | redaktor nowej wiadomości; długi wątek; odpowiedź | Agent Nexus |
| Nexus One | `one.sidebar.agent` | panel boczny — informacja o Premium bez żądań sieciowych | Agent Nexus |
| Nexus Cloud | `cloud.file.summarize`, `cloud.folder.ask`, `cloud.file.send_to_agent` | podgląd dokumentu; folder z wieloma plikami; menu pliku | Agent Nexus, Nexus AI |
| Nexus Photos | `photos.library.search_by_content`, `photos.album.auto_create`, `photos.photo.edit_assist` | wyszukiwanie w bibliotece; porządkowanie albumów; przeglądarka zdjęcia | Nexus Memory, Agent Nexus, Nexus Studio |
| Nexus Calendar | `calendar.event.schedule_assist`, `calendar.task.plan_day`, `calendar.note.summarize` | spotkanie z uczestnikami; długa lista zadań; długa notatka | Agent Nexus |
| Nexus Contacts | `contacts.contact.enrich`, `contacts.contact.history_overview` | kontakt bez telefonu lub firmy; karta kontaktu | Agent Nexus |
| Nexus Password | `password.audit.explain` | raport kontroli haseł (Agent dostaje wyłącznie liczniki) | Agent Nexus |
| Nexus Wallet | `wallet.spending.analyze`, `wallet.pass.import_from_mail` | historia transakcji; pusta lista przepustek | Agent Nexus |
| Nexus Chat | `chat.thread.summarize`, `chat.message.translate` | powrót do wielu nieprzeczytanych; wiadomość w obcym języku | Agent Nexus, Nexus AI |
| Nexus Search | `search.results.answer`, `search.results.semantic` | zapytanie w formie pytania; brak wyników pełnotekstowych | Agent Nexus, Nexus Memory |

Razem 22 działania `teaser` w 10 aplikacjach + 2 punkty w Nexus Home. Zasady zaślepki: stała w swoim miejscu, bez samoczynnych okien; ikona Agenta Nexus, etykieta z `title_key`, jedno zdanie korzyści, przycisk „Zobacz plany z Agentem Nexus”, przycisk „Nie teraz”; komponent slotu `ExtensionSlot` / `nx-extension-slot` z `@nexus/design-shell` (`docs/architecture/design.md`).

### 6.5 Odpowiedzi 402 i 429 a lejek

| Odpowiedź | Treść i przejście | Pomiar |
|---|---|---|
| `402 wymagany-premium` (`service`, `reason`, `upgrade_url`) | baner powłoki (`PremiumRequiredBanner` / `<nexus-premium-required>`, `bannerPropsFromProblem`): „Ta funkcja jest w planach z Agentem Nexus.” + „Zobacz plany”; `upgrade_url` = `{home}/premium?from=<extension_id>` gdy żądanie dotyczy działania, inaczej `{home}/premium?from=banner:<app>`; bez cen | `offer_viewed` z `from` |
| `402 brak-kredytow` (plany z AI) | „Wykorzystano zakres pracy w tym okresie.” + propozycja wyższego planu (`upgrade_url`) i „Przedłuż dostęp” (`top_up_url`); w Ultra AI tylko przedłużenie | `billing.credits.exhausted`, `billing.credits.topped_up` |
| `429 limit-planu` w każdym planie (`storage.bytes`, `mail.bytes`, `wallet.files_bytes`, `chat.attachment_max_bytes`, `search.web_per_day` …) | pasek `used/limit`, „Ten plan ma limit [nazwa limitu]. Wyższy plan da Ci więcej.” + przycisk z nazwą planu z `plans.upgrade_to` (`upgrade_url` = `{home}/premium?to=<kod>&from=limit:<limit_name>`) i „Zarządzaj miejscem” (`manage_url`); w Free wejście do Cloud i Photos pokazuje ten sam baner zamiast zawartości (decyzja właściciela 04.10.2026) | `offer_viewed` z `from=limit:<limit_name>` |

Przykład 402 (kontrakt `docs/architecture/overview.md` 10.2):

```json
{
  "type": "danaco-nexus.pl/problemy/wymagany-premium",
  "title": "Ta funkcja wymaga wyższego planu",
  "status": 402,
  "detail": "Podsumowanie wydatków przygotowuje Agent Nexus w planach Personal Premium i wyższych.",
  "instance": "/api/agent/v1/actions",
  "request_id": "0192f3a4-5b6c-7d8e-9f00-112233445566",
  "service": "agent",
  "reason": "plan_without_ai",
  "required_tier": "premium",
  "extension_id": "wallet.spending.analyze",
  "upgrade_url": "https://home.danaco-nexus.pl/premium?from=wallet.spending.analyze"
}
```

Konto Premium nigdy nie widzi zaślepki ani `402 wymagany-premium`; jeśli je dostanie, powłoka zapisuje błąd w dzienniku z `request_id` (to błąd uprawnień, nie lejek).

### 6.6 Przebieg Free — Premium (sekwencja)

```mermaid
sequenceDiagram
  participant U as Przeglądarka (konto free)
  participant A as BFF aplikacji Free
  participant B as nexus-billing
  participant H as Nexus Home
  participant S as Stripe
  participant I as nexus-identity
  U->>A: POST /api/cloud/v1/premium-extension-events {kind: viewed}
  A-->>B: cloud.premium_extension.viewed (szyna, grupa billing.funnel)
  U->>A: POST …/premium-extension-events {kind: activated}
  U->>H: GET {home}/premium?from=cloud.file.summarize
  H->>B: POST /api/billing/v1/funnel/offer-views {from}
  H->>B: GET /api/billing/v1/catalog
  U->>H: Wybór planu i okresu, kwota z VAT (świeże uwierzytelnienie ≤ 600 s)
  H->>B: POST /api/billing/v1/checkout-sessions {tier: premium, period: month, from, accept_terms, immediate_performance}
  B->>S: Checkout (cena netto, tax_behavior=exclusive)
  S-->>B: webhook checkout.session.completed, customer.subscription.created
  B-->>I: billing.entitlements.changed (plan=premium)
  B-->>B: billing.subscription.changed (active) → funnel_events
  I-->>U: odświeżony token: nexus_plan=premium, zakresy Premium
```

---

## 7. Strony cennika i oferty

| Powierzchnia | Adres (wariant poddomen) | Zawartość | Dane | Zdarzenia |
|---|---|---|---|---|
| Witryna `nexus-website` | `danaco-nexus.pl/cennik` | porównanie sześciu planów z podrozdziału „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” (Free, Personal Standard, Personal Premium, Professional, Business, Ultra AI): ceny netto z dopiskiem „+ 23% VAT”, przełącznik miesiąc / rok („12 miesięcy w cenie 11”), miejsce z `plany[].limity`, zakres pracy Agenta opisowo („×5”, „×20”), bez liczb kredytów; pytania: zakres pracy, przedłużenie, zmiana planu, rezygnacja, dane po rezygnacji; JSON-LD `Product` + `Offer` (`price` netto, `priceSpecification.valueAddedTaxIncluded=false`) | `wejscia/cennik.json` (artefakt `billing`) | wejście `z` przez `POST /api/billing/v1/funnel/source` po rejestracji (bez ciasteczek, migawka w pamięci karty jak dziś `frontend/src/lejek/wejscie.ts`) |
| Witryna | `/premium`, `/premium/<id>` | Agent Nexus i 8 usług; przycisk „Wybierz plan” — `{home}/api/home/v1/auth/login?screen=register&plan=<kod>&source=witryna-premium` | `cennik.json` + treść | — |
| Witryna | `/` | „Cennik w skrócie”: Free 0 zł, plany od 8,50 zł netto miesięcznie | `cennik.json` | — |
| Nexus Home | `{home}/premium` (nowa trasa SPA) | oferta po zalogowaniu: bieżący plan, porównanie planów, kontekst z `from` (działanie albo limit), propozycja `to`, wybór planu i okresu; **przed płatnością kwota z VAT** (netto + 23% VAT = brutto), zgody przed kasą (`ZgodyPrzedKasa.tsx`), „Kup plan” | `GET /api/home/v1/plan/catalog`, `GET /api/home/v1/plan` | `offer_viewed`, `checkout_opened` |
| Nexus Home | `{home}/billing` | zarządzanie planem: subskrypcja, okres, zmiana planu z podglądem kosztu, rezygnacja (Portal), karta, faktury, przedłużenie, miejsce (`?view=storage`), zakres pracy (pasek bez liczb) | `/api/home/v1/plan/*` | — |
| Nexus Wallet | `{wallet}/plan` | widok planu, faktur, transakcji; konto bez planu z AI: „Zobacz plany” — `{home}/premium?from=wallet`; zapis tylko przez `{home}/billing` | `GET /api/billing/v1/wallet/summary`, `/catalog` | `offer_viewed` z `from=wallet` |
| Nexus AI dziś | `frontend/src/portal/strony/Cennik.tsx`, `GET /api/platnosci/cennik` | wygasają; `/portal/cennik` — 301 `/cennik` | — | — |

Trasy Nexus Home po rejestracji z witryny (`docs/architecture/home.md` 2.8.3): `plan=<kod płatny>` — `{home}/premium?to=<kod>&from=website:<source bez prefiksu witryna->`; `plan=free` — panel albo aplikacja z `app`.

Dostępność (WCAG 2.2 AA, test kontroli jakości `nexus-design`): tabela porównania jako `<table>` z nagłówkami wierszy, ceny jako tekst (nie grafika), przełącznik miesiąc / rok jako grupa przycisków z `aria-pressed`, baner w regionie `aria-live`, zamknięcie Esc i powrót fokusu.

---

## 8. Mierniki konwersji (moduł `funnel`)

### 8.1 Moduł

| Element | Ustalenie |
|---|---|
| Miejsce | `nexus-billing/apps/api/src/nexus_billing/funnel/` (z `nexus-ai/backend/nexus/lejek/*`), API `api/funnel.py`, model `models/funnel.py` |
| Proces | konsument szyny w grupie `billing.funnel` (strumienie `nexus:events:identity`, `:billing`, `:home`, 10 aplikacji Free, `:agent`, `:workspace`) w procesie `danaco-nexus-billing-webhooks` (port wewnętrzny 9231); idempotencja `processed_events (group_name, event_id)` |
| Baza | `nexus_billing` (przedsionek `nexus_billing_przedsionek`) |
| Widoki | `funnel_accounts`, `funnel_events_all`, `margin_weekly` (z dzisiejszych `lejek/widoki.py`, `lejek/marza.py`) + widoki mierników `funnel_metric_<nazwa>` zakładane `nexus-billing-cli funnel views` |
| Pulpit | Metabase „Lejek sprzedażowy” (`tools/lejek/metabase_pulpit.py` — `nexus-billing/tools/funnel_dashboard.py`), rola tylko do odczytu `lejek_analityka` z dostępem wyłącznie do widoków |
| Metryki Prometheus | `nexus_billing_funnel_events_total{type}`, `nexus_billing_funnel_unknown_events_total`, `nexus_billing_funnel_consumer_lag_seconds`, `nexus_billing_catalog_price_mismatch`, `nexus_billing_catalog_metadata_mismatch_total` |
| Retencja | `funnel_events` 24 miesiące, potem agregaty tygodniowe; usunięcie konta — wiersze konta anonimizowane (`account_sub` — UUID losowy przypisany raz), potwierdzenie `receipts/billing` w ramach procedury `nexus-billing` |
| Konta testowe | `funnel_test_accounts` (dziś `lejek_konta_testowe`) wyłączone ze wszystkich widoków |

### 8.2 Model danych

| Tabela | Klucze | Kolumny |
|---|---|---|
| `funnel_events` | PK `id` (UUID: `id` koperty albo UUIDv7 zapisu wewnętrznego); indeks `(account_sub, type, time)`; indeks `(type, time)` | `account_sub uuid`, `kind` (`bus`/`internal`), `type varchar(80)` (zamknięta lista z 6.1: nazwa zdarzenia albo `entry`, `offer_viewed`, `checkout_opened`), `time timestamptz` (z `time` koperty), `source varchar(60)` (z `source` koperty albo `nexus-billing/api`), `extension_id varchar(80) null`, `from_ref varchar(120) null`, `plan varchar(10) null` (`free`/`standard`/`premium`), `tier varchar(40) null`, `amount_minor bigint null`, `currency char(3) null`, `request_id uuid null` |
| `funnel_entry_sources` | PK `account_sub` | jak `lejek_zrodla_wejscia`; kolumna `z` — `cta` |
| `funnel_test_accounts` | PK `account_sub` | jak `lejek_konta_testowe` |
| `margin_parameters` | PK `name` | jak `lejek_parametry_marzy` |

### 8.3 Mierniki

| Miernik (widok `funnel_metric_<nazwa>`) | Wzór | Okno | Kohorta |
|---|---|---|---|
| `signup_verification_rate` | konta z `identity.account.email_verified` / konta z `identity.account.created` | 7 dni | tydzień rejestracji |
| `free_activation_rate` | konta z aktywnością w ≥ 2 aplikacjach / rejestracje | 7 dni | tydzień rejestracji |
| `apps_per_active_account` | średnia liczba aplikacji z aktywnością na konto aktywne | 30 dni | tydzień rejestracji |
| `premium_extension_view_reach` | konta z ≥ 1 `*.premium_extension.viewed` / aktywowane konta Free | 30 dni | tydzień rejestracji |
| `premium_extension_click_rate` (na `extension_id`) | `activated` (`plan=free`) / `viewed` | 30 dni | tydzień wyświetlenia |
| `extension_to_offer_rate` | `offer_viewed` z `from` = działanie / `activated` tego działania | 1 dzień | tydzień kliknięcia |
| `offer_to_checkout_rate` (według `from`) | `checkout_opened` / `offer_viewed` | 7 dni | tydzień obejrzenia |
| `free_to_paid_rate` (według `tier`) | pierwsza płatność / rejestracje | 30 i 90 dni | tydzień rejestracji |
| `limit_to_upgrade_rate` (według `limit_name`) | zakupy wyższego planu w 7 dni po `offer_viewed` z `from=limit:*` / takie obejrzenia | 7 dni | tydzień obejrzenia |
| `checkout_to_paid_rate` | pierwsze `billing.invoice.paid` / `checkout_opened` | 1 dzień | tydzień kasy |
| `annual_share` | subskrypcje z `period=year` / wszystkie nowe | miesiąc | według `tier` |
| `paid_monthly_churn` | przejścia do `canceled` w miesiącu / aktywne plany płatne na początek miesiąca | miesiąc | według `tier` |
| `payment_failure_recovery_rate` | `billing.invoice.paid` tej samej faktury po `billing.payment.failed` / wszystkie `billing.payment.failed` | 14 dni | tydzień błędu |
| `credits_exhausted_share` | konta z `billing.credits.exhausted` / aktywne plany z AI | okres | według `tier` |
| `top_up_rate` | konta z `billing.credits.topped_up` (`reason=top_up`) / aktywne plany z AI | miesiąc | według `tier` |
| `arppu_minor` | przychód netto (`margin_weekly`) / płacące konta | miesiąc | według `tier` |
| `weekly_margin` | dzisiejszy raport marży | tydzień | według `tier` |

Zasada oceny bez zmian (`docs/lejek/zasada-oceny.md` przeniesiony do `nexus-billing/docs/funnel/`): progi docelowe wpisuje właściciel w `dziennik-decyzji.md` przed startem sprzedaży; pierwsze 4 tygodnie po produkcji publicznej to pomiar bazowy; jedna zmiana na etap na tydzień; rekalibracja po 8 tygodniach.

---

## 9. Architektura i interfejsy — zestawienie

### 9.1 Trasy (nowe albo zmienione przez to opracowanie)

| Składnik | Metoda i trasa | Uwierzytelnienie | Opis |
|---|---|---|---|
| `nexus-billing` | `GET /api/billing/v1/catalog` | bez tokenu | plany z `dist/catalog/cennik.json` + `sellable` (bez danych konta), ceny netto miesięczne i roczne, stawka VAT, limity pokazywane w ofercie, kwoty przedłużenia; bez `wewnetrzne` i bez liczb kredytów |
| `nexus-billing` | `POST /api/billing/v1/checkout-sessions` | token użytkownika, `nexus.billing`, świeże uwierzytelnienie | rozszerzone o opcjonalne `from` (wzorzec z 6.3) i `period` (`month`/`year`) |
| `nexus-billing` | `POST /api/billing/v1/funnel/offer-views` | token użytkownika, `nexus.billing` | nowa: `{from}` — `funnel_events` `offer_viewed`; 202; 1 zapis na (`sub`, `from`, dzień) |
| `nexus-billing` | `POST /api/billing/v1/funnel/source` | sesja konta | bez zmian (dziś `POST /api/lejek/zrodlo`); pole `z` — kolumna `cta` |
| `nexus-billing` | `GET /api/billing/v1/credits` | token użytkownika | bez liczb kredytów (podrozdział „Kredyty”) |
| `nexus-billing` | `GET /api/billing/v1/internal/funnel/metrics?name=&from=&to=` | `nexus.billing.internal`, klient `nexus-platform-service` | wartości mierników dla panelu operatora |
| `nexus-home` | `GET /api/home/v1/plan/catalog`, `POST /api/home/v1/plan/checkout` | sesja BFF | `from` przekazywane do `nexus-billing`; trasa SPA `/premium` |
| `nexus-home` | `POST /api/home/v1/premium-extension-events` | sesja BFF | `home.premium_extension.*` (pole `extension_id`) |
| 10 aplikacji Free | `POST /api/<id>/v1/premium-extension-events` | sesja BFF | rozdział „Kontrakt zdarzeń punktów rozszerzeń” |
| `nexus-identity` | usunięcie `POST /api/auth/gosc` po oknie przełączenia migracji: tożsamość, płatności i profil Home | — | rozdział „Konto gościa `/wyprobuj` — wygaszone” |

### 9.2 Zdarzenia

| Typ | Wydawca | Odbiorca w tym opracowaniu | Zmiana |
|---|---|---|---|
| `<id>.premium_extension.viewed` / `.activated` (10 aplikacji + `home`) | aplikacja | `billing.funnel` | `data` ustalone w 6.2 (`extension_id`, `plan`, `surface`, `session_id`, `target`) |
| `identity.account.created`, `identity.account.email_verified` | `nexus-identity` | `billing.funnel` | bez zmian |
| `home.onboarding.completed` | `nexus-home` | `billing.funnel` | bez zmian |
| `billing.subscription.changed`, `billing.invoice.paid`, `billing.payment.failed`, `billing.credits.low`, `billing.credits.exhausted`, `billing.credits.topped_up` | `nexus-billing` | `billing.funnel` (wewnętrznie), `home.notifier` | bez zmian |
| typy aktywności aplikacji (6.1) | aplikacje Free | `billing.funnel` | bez zmian, nowy odbiorca |
| `agent.run.completed`, `identity.organization.membership_changed` | `nexus-agent`, `nexus-identity` | `billing.funnel` | bez zmian, nowy odbiorca |

### 9.3 Technologia

Bez nowych zależności: Python 3.12, FastAPI, SQLAlchemy i Alembic w `nexus-billing` (jak `platnosci/`), `jsonschema` (już w łańcuchu kontroli jakości), Valkey Streams przez `events-python`, Astro 7 w witrynie (`src/lib/cennik.js`), React 19 w Nexus Home (`features/plan`), Metabase istniejący, Stripe REST przez `KlientStripe`.

---

## 10. Kroki wdrożenia

Klucze kroków mają postać `r14.<nn>`; kroki składników według załącznika „Oznaczenia kroków” plan wykonawczy `overview` (poza repozytorium).

| Nr | Krok | Kryterium ukończenia (maszynowe) | Zależność | Osd |
|---|---|---|---|---|
| `r14.01` | Inwentarz subskrybentów i rozbieżności | raport skryptu `inwentarz` zawiera `plan_kod × status` z wyłączeniem `lejek_konta_testowe` (`jsonschema` raportu zielony); lista rozbieżności `plany.py` — `cennik.json` w rejestrze decyzji migracji | `migracja.02` | 1 |
| `r14.02` | Wpis decyzji właściciela o ofercie | decyzja z 04.10.2026 (`docs/architecture/overview.md`, podrozdział „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) w `nexus-billing/docs/funnel/dziennik-decyzji.md`; pole `decyzja` w `cennik.json` ≠ szablon; wynik pomiaru koszyka dla 4 planów z AI dołączony | krok „Inwentarz subskrybentów i rozbieżności” | 1 |
| `r14.03` | Schemat, walidator i kompilacja katalogu | `catalog/cennik.schema.json`, `catalog/validate.py`, `nexus-billing-cli catalog build\|check`; testy reguł z rozdziału „Walidator” zielone, w tym przypadki celowo błędne (liczba kredytów w `zawartosc`, pole `limity` w źródle, `rok` ≠ 11 × `miesiac`, słowo „kredyt”) — kod 1; `dist/catalog/cennik.json` zawiera `plany[].limity` z `tiers.yaml` | krok „Wpis decyzji właściciela o ofercie”, krok „Katalog” planu `platnosci` (część „Płatności, kredyty i rozliczenia”), krok „Katalog cech `entitlements/catalog/features.yaml` + schemat JSON” planu `platnosci` (część „Model uprawnień Free/Premium”) | 3 |
| `r14.04` | Katalog i kody planów w `nexus-billing` | `tiers.yaml` z kodami z podrozdziału „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”; `plans` wypełniane z obu plików; `GET /api/billing/v1/catalog` z 6 planami; test na 10 cenach trybu testowego (5 planów × miesiąc i rok) — właściwy `plans.code` i `period`; Checkout pokazuje kwotę z VAT (`tax_behavior=exclusive`); rozjazd kwoty — `sellable=false` i `catalog: degraded` | krok „Schemat, walidator i kompilacja katalogu”, krok „Katalog” planu `platnosci`, krok „Księga kredytów” planu `platnosci` | 2 |
| `r14.05` | Cennik witryny z artefaktu | `/cennik`, `/premium`, `/` budowane z `wejscia/cennik.json`; test: zmiana kwoty w artefakcie — zmiana na stronie i w JSON-LD bez zmiany kodu stron; każda kwota z dopiskiem „+ 23% VAT”; przełącznik miesiąc / rok; brak liczb kredytów w HTML; Lighthouse 100/100 | krok „Schemat, walidator i kompilacja katalogu”, kroki „Dane” i „Premium” planu `witryna` | 3 |
| `r14.06` | Oferta w Nexus Home | trasa SPA `/premium`; `from` przekazywane do `offer-views` i `checkout-sessions`; E2E przedsionka: konto Free z `?from=cloud.file.summarize` widzi kontekst, przechodzi do Checkout trybu testowego, ekran zakupu pokazuje kwotę z VAT przed płatnością, po webhooku token ma `nexus_plan=premium`; konto Free przy wejściu do Cloud widzi baner z propozycją Personal Standard | krok „Katalog i kody planów w `nexus-billing`”, kroki „Rejestr, stan aplikacji i panel startowy” i „Plan i płatności w `features/plan`” planu `home` | 2 |
| `r14.07` | Punkty styku i odpowiedzi 402 | deklaracje-wzorce `extensions/premium.json` 10 aplikacji i Home zawierają działania `teaser` z rozdziału „Punkty styku w aplikacjach (działania `teaser`)” (`nexus-contract check-extensions --catalog` — każdy `app` ma ≥ 1 `teaser`, każde odwołanie z rozdziału „Punkty styku w aplikacjach (działania `teaser`)” istnieje); rejestr zdarzeń: `data` z rozdziału „Kontrakt zdarzeń punktów rozszerzeń” dla 11 wydawców; `rg -n "premium_prompt\|premium-prompt-events\|extensions/premium.json" nexus-platform/kontrakty` — 0; `bannerPropsFromProblem`: `upgrade_url` z `?from=`, test migawek dla `banner:<app>`; test warstwy 4: kliknięcie — zero żądań do warstwy 3, jedno `POST /api/<id>/v1/premium-extension-events` z `kind=activated`, nawigacja do `{home}/premium?from=` | krok „Wpis decyzji właściciela o ofercie”, kroki „Schemat deklaracji `premium-extensions.schema.json`”, „Specyfikacja zachowania slotu i testy kontraktowe slotu” i „`nexus-contract validate-manifest`, `build-registry` i `--catalog`” rozstrzygnięcia „Wspólne dane i synchronizacja”, krok „Kontrakt banerów z `docs/architecture/design.md`” planu `platnosci`, krok „Tryb `teaser` `ExtensionSlot` / `nx-extension-slot`” planu `design` | 2 |
| `r14.08` | Moduł `funnel` | konsument `billing.funnel`; `funnel_events` idempotentna (podwójne dostarczenie — 1 wiersz); zapisy `offer_viewed`, `checkout_opened`; widoki z rozdziału „Mierniki” przez `nexus-billing-cli funnel views`; zestaw zdarzeń wzorcowych — oczekiwana wartość każdego miernika (test parametryzowany, 18 przypadków); metryki Prometheus z rozdziału „Moduł” na 9231; anonimizacja przy `identity.account.deleted` | krok „Katalog i kody planów w `nexus-billing`”, kroki „Zdarzenia, integracja z `entitlements` i usuwanie konta” i „Faktury, VAT, lejek i raport marży” planu `platnosci`, krok „`events-python`” rozstrzygnięcia „Wspólne dane i synchronizacja” | 5 |
| `r14.09` | Pulpit i raport marży | pulpit Metabase na widokach `funnel_*`; raport marży według `tier`; rola `lejek_analityka`: `SELECT` na `funnel_events` — odmowa, na widokach — wynik | krok „Moduł `funnel`” | 2 |
| `r14.10` | Wygaszenie konta gościa | po oknie przełączenia migracji: tożsamość, płatności i profil Home: brak `POST /api/auth/gosc` w `openapi/openapi.json` `nexus-identity`; `curl -sI danaco-nexus.pl/wyprobuj` — 301 na `{home}/api/home/v1/auth/login?screen=register&plan=free&source=witryna-wyprobuj` | `migracja.14`, `migracja.18`, krok „Wygaszenie `nexus-mail-accounts` i funkcji kont `nexus-account`” planu `tozsamosc` | 1 |
| `r14.11` | Mapa planów dla migracji | `nexus-platform/migrations/mapy/plany.json` (rozdział „`mapy/plany.json`”, dwa wpisy); `nexus-migracje platnosci --dry-run` na danych syntetycznych: konta klientów — `free`, konto właściciela — `internal_unlimited`; drugie uruchomienie bez zmian | krok „Katalog i kody planów w `nexus-billing`”, `migracja.03`, `migracja.07` | 1 |
| `r14.12` | Wiadomości do klientów | szablon z rozdziału „Obecne konta (bez mapowania planów)” w zestawie komunikatów migracji; test renderowania; LanguageTool bez błędów; test słownikowy: brak „kredyt”; wysyłka ≥ 14 dni przed oknem przełączenia migracji: tożsamość, płatności i profil Home | krok „Mapa planów dla migracji”, `migracja.15`, krok „Pełny katalog źródeł” rozstrzygnięcia „Powiadomienia w ekosystemie Nexus” | 1 |
| | **Razem** | | | **24** |

Nakład jest liczony raz, w temacie „Cennik i lejek” (plan wykonawczy `overview` (poza repozytorium), rozdział „Tematy przekrojowe (liczone raz, poza sumami składników)”). Zaślepki w aplikacjach liczą się w planach aplikacji, komponent slotu w `design`, rezerwacje kredytów i Checkout w `platnosci`. Krok „Wpis decyzji właściciela o ofercie” musi zakończyć się przed krokiem „Katalog” planu `platnosci` (katalog `nexus-billing`; harmonogram plan wykonawczy `overview` (poza repozytorium): dzień 30).

### 10.1 `mapy/plany.json`

```json
{
  "wersja": 2,
  "wersjaKatalogu": "2026-10-04",
  "plany": [
    { "zrodlo": "bez_limitu", "kod": "internal_unlimited", "nexus_plan": "premium", "nexus_tier": "internal_unlimited" },
    { "zrodlo": "*",          "kod": "free",               "nexus_plan": "free",    "nexus_tier": "free", "uwagi": "każdy inny plan i stan — brak płacących klientów" },
    { "zrodlo": "probny",     "kod": null, "nexus_plan": null, "nexus_tier": null, "uwagi": "konto gościa — bez migracji" }
  ]
}
```

Cofnięcie: kody wracają przez odtworzenie poprzedniej wersji pliku i ponowne `--apply`.

### 10.2 Wydanie

Wszystkie zmiany trafiają do repozytoriów składników i przechodzą ich potok (rozstrzygnięcie „Potok repozytoriów i wydań”): PR do `main` — kontrola jakości — przedsionek składnika (`billing.przedsionek.danaco-nexus.pl` z trybem testowym Stripe, `website.przedsionek…`, `home.przedsionek…`) — kanał `wewnetrzna` — `components.lock.json` — przedsionek ekosystemu `test` (E2E lejka z kroków „Oferta w Nexus Home” i „Punkty styku i odpowiedzi 402”) — produkcja publiczna po akceptacji witryny przez właściciela (porównanie treści 1:1).

---

## 11. Wpływ na aplikacje i usługi

| Składnik | Co robi z powodu tego opracowania |
|---|---|
| `nexus-billing` (`platnosci`) | `catalog/cennik.json`, schemat, walidator, kompilacja z `tiers.yaml`; kody planów z podrozdziału „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”; ceny miesięczne i roczne netto; plan z ceny; `funnel/` z grupą `billing.funnel`, trasy `funnel/offer-views`, `internal/funnel/metrics`; `from` w `checkout-sessions`; `GET /credits` bez liczb |
| `nexus-identity` (`tozsamosc`) | `nexus_tier` z kodów z podrozdziału „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”; organizacje Business; wygaszenie `POST /api/auth/gosc` po oknie przełączenia migracji: tożsamość, płatności i profil Home |
| `nexus-home` | trasa SPA `/premium` (oferta, kwota z VAT przed zakupem), `/billing` (zarządzanie, `?view=storage`, `?view=top-up`); banery propozycji planu przy limitach; przekazanie `from`; `home.premium_extension.*` z polem `extension_id`; po rejestracji z `plan=premium` — `/premium?tier=` |
| `nexus-design` | `bannerPropsFromProblem` z `upgrade_url` `?to=&from=`; zaślepka slotu z przyciskiem „Zobacz plany z Agentem Nexus”; `PlanLimitBanner` z propozycją planu `upgrade_to` |
| `nexus-website` | `/cennik`, `/premium`, `/` z `wejscia/cennik.json`; usunięcie `src/dane/cennik.json` z gita; JSON-LD z ofertą sześciu planów; ceny netto z dopiskiem VAT |
| `nexus-mail` | działania `teaser` z 6.4 w `extensions/premium.json`; trasa `premium-extension-events`; limit `mail.bytes` w Free; własna domena firmy w planie Business |
| `nexus-one` | `one.sidebar.agent` jako `teaser` w WebUI (Lit `nx-extension-slot`), zdarzenia przez API `nexus-one`, przejście do `{home}/premium?from=one.sidebar.agent` w nowej karcie |
| `nexus-cloud` | działania `teaser`; w Free wejście pokazuje baner z propozycją planu; przekroczenie miejsca — baner z propozycją wyższego planu; pliki ponad limit po zmianie planu tylko do odczytu |
| `nexus-photos`, `nexus-calendar`, `nexus-contacts`, `nexus-password`, `nexus-chat`, `nexus-search` | działania `teaser` z 6.4, trasa `premium-extension-events`, publikacja typów aktywności z 6.1 |
| `nexus-wallet` | `{wallet}/plan`: plan, faktury, pasek zakresu pracy bez liczb; Free — przejście `{home}/premium?from=wallet`; działania `teaser` z 6.4 |
| `nexus-agent` i usługi Premium | `402 wymagany-premium` z `extension_id` i `required_tier` dla konta bez planu z AI; `agent.run.completed` jako sygnał lejka; rejestracje `extensions.json` aktywują działania (fala 4) |
| `nexus-workspace` | przestrzeń `team` organizacji Business; zaproszenia tylko dla kont Business tej samej domeny |
| `nexus-platform/migracje` | `mapy/plany.json`, szablony komunikatów, przekierowania `/wyprobuj`, `/portal/cennik` |

---

## 12. Ryzyka

| Ryzyko | Skutek | Środek |
|---|---|---|
| Brak decyzji właściciela o cenie i limitach przed krokiem „Katalog” planu `platnosci` | katalog nie przechodzi walidacji (`decyzja` = szablon) | krok „Wpis decyzji właściciela o ofercie” w pierwszym tygodniu; do decyzji przedsionek z plikiem `--zastepczy`, kanał `wewnetrzna` zablokowany |
| Ceny Stripe niezałożone dla nowych `lookup_keys` | plany niesprzedawalne | właściciel zakłada ceny w panelu Stripe (blokada zewnętrzna); kontrola przy starcie wykrywa |
| Mały ruch (9 adresów w 4 h, 28.09) | mierniki bez istotności statystycznej | kohorty tygodniowe, brak testów A/B, decyzje na podstawie trendu 8 tygodni (`zasada-oceny.md`) |
| Nadużycie darmowych skrzynek `@nexus.mail.pl` | reputacja domeny | potwierdzenie adresu, limit wysyłki młodego konta (warunek wejścia poczty do Free) |
| Zaślepki odbierane jako natrętne | spadek aktywacji Free | zaślepki stałe w miejscu, bez okien; miernik `free_activation_rate` przed i po fali 4 |
| Rozjazd wersji katalogu witryny i `nexus-billing` | różne ceny na stronie i w kasie | `website-cennik-zgodny` w budowie głównej; jeden PR zamka |
| Banery propozycji planu przy każdym limicie odbierane jako natrętne | spadek zadowolenia | baner tylko przy przekroczeniu albo wejściu do aplikacji niedostępnej w planie, bez okien samoczynnych; miernik `limit_to_upgrade_rate` i liczba odrzuceń baneru |
| Pliki składników z nazwami wycofanymi | czerwone kontrole jakości `check-events`, `check-extensions` | stan ujednolicenia z rozdziału „Stan ujednolicenia innych plików” i kontrola jakości z listą nazw wycofanych przed pakietem kontraktu 1.0.0 (krok „Potok pakietów kontraktu i szyny” rozstrzygnięcia „Wspólne dane i synchronizacja”) |

---

## 13. Stan ujednolicenia innych plików

Ustalenia tego opracowania (oferta z decyzji właściciela 04.10.2026) są naniesione w plikach składników:

| Sprawa | Wersja obowiązująca | Pliki |
|---|---|---|
| oferta, ceny, limity | `docs/architecture/overview.md`, podrozdział „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” | wszystkie pliki odwołują się do załącznika |
| adres oferty | `{home}/premium?to=<kod>&from=<extension_id>`, `from=banner:<app>`, `from=limit:<limit_name>` | `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Odpowiedzi 402 i pokrewne” |
| dane zdarzeń lejka | `extension_id`, `kind`, `surface`, `session_id` (`docs/architecture/overview.md`, podrozdział „Punkty rozszerzeń Premium”) | `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Punkty rozszerzeń Premium w aplikacjach Free”, `docs/architecture/home.md` |
| przekroczenie limitu | baner z propozycją wyższego planu w każdym planie | `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Odpowiedzi 402 i pokrewne”, `docs/architecture/design.md`, `docs/architecture/ecosystem-structure.md` |
| kody planów | `free`, `standard`, `premium`, `professional`, `business`, `ultra`, `internal_unlimited` | `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Reguła zgodności katalogu”, `docs/architecture/identity.md` |
| zapis otwarcia kasy | zapis wewnętrzny `checkout_opened` w `nexus-billing` (bez zdarzenia na szynie) | plan wykonawczy `wallet` (poza repozytorium), `docs/architecture/billing.md` |
| ceny na witrynie | netto z dopiskiem „+ 23% VAT”; kwota z VAT przed zakupem | `docs/architecture/website.md` |
| organizacje | Business, jedna na domenę, bez miejsc | `docs/architecture/identity.md`, `docs/architecture/workspace.md`, `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Organizacje Business” |

## 14. Sprawy do decyzji właściciela

Ofertę rozstrzygnął właściciel 04.10.2026 (`docs/architecture/overview.md`, podrozdział „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”). Odpowiednik w planie głównym (rozdział „Decyzje właściciela”): decyzja „Okres przechowania danych po utracie planu” = decyzja „Mapowanie planów obecnych klientów i retencje”.

| Nr | Sprawa | Warianty | Rekomendacja | Blokuje |
|---|---|---|---|---|
| r14-D2 | Ceny planów | — | **rozstrzygnięte 04.10.2026:** `docs/architecture/overview.md`, podrozdział „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” | — |
| r14-D3 | Zadania naraz | — | **rozstrzygnięte 04.10.2026:** bez limitu, ogranicza zakres pracy | — |
| r14-D4 | Rozliczenie roczne | — | **rozstrzygnięte 04.10.2026:** opcjonalne od startu, 12 miesięcy w cenie 11 | — |
| r14-D5 | Limity Premium | — | **rozstrzygnięte 04.10.2026:** miejsce 1 / 2 / 4 / 2 GB, pokazywane w ofercie | — |
| r14-D6 | Zakres pracy w okresie próbnym | — | **nie dotyczy:** okresu próbnego nie ma | — |
| r14-D7 | Wezwanie do wyższego planu przy limicie | — | **rozstrzygnięte 04.10.2026:** tak, w każdym planie i przy każdym limicie | — |
| r14-D8 | Okres przechowania danych po utracie planu (`docs/architecture/ecosystem-structure.md`, ustalenie „okres przechowania danych Premium po utracie planu” i decyzja „okres przechowania danych Premium po utracie planu” z rozdziału „Decyzje właściciela dotyczące struktury i oferty”; plan wykonawczy `overview` (poza repozytorium), decyzja „Mapowanie planów obecnych klientów i retencje”) | 90 / 180 dni | 90 dni | regulamin, komunikaty z kroku „Wiadomości do klientów” |
| r14-D9 | Pomiar odrzuceń zaślepek | brak / rodzaj `dismissed` w `data_version` 2 | brak w pierwszym wydaniu; wrócić po 8 tygodniach | kontrakt zdarzeń |
| r14-D10 | Przechowanie odcisku karty | — | **nie dotyczy:** bez okresu próbnego odcisk karty nie jest zapisywany | — |

---

## 15. Rejestr decyzji tego opracowania

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| 1 | Oferta sześciu planów z podrozdziału „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” | decyzja właściciela | tak |
| 2 | `nexus_tier` ∈ {`free`, `standard`, `premium`, `professional`, `business`, `ultra`, `internal_unlimited`}; `nexus_plan` ∈ {`free`, `standard`, `premium`} | token rozróżnia poziom dostępu, kod — limity | tak |
| 3 | Bez okresu próbnego (decyzja właściciela 04.10.2026) | decyzja właściciela | tak |
| 4 | Przekroczenie dowolnego limitu — baner z propozycją wyższego planu (`plans.upgrade_to`) | decyzja właściciela 04.10.2026 | tak |
| 5 | Liczby kredytów niepokazywane; `GET /credits` zwraca udział zużycia | decyzja właściciela 04.10.2026: liczby kredytów nigdy i nigdzie nie pokazywane klientowi | tak |
| 6 | `cennik.json` w `nexus-billing/catalog` bez limitów; limity w `tiers.yaml`; plik skompilowany dla witryny | jedno miejsce zapisu każdej liczby (`docs/architecture/billing.md` decyzja 2, decyzja 16) | tak |
| 7 | Plan subskrypcji wyznaczany z ceny Stripe | metadane mogą się rozjechać; cena jest faktem rozliczenia | tak |
| 8 | Konto gościa `/wyprobuj` wygaszone; 301 na rejestrację Free | Free bezpłatne; AI tylko w Premium | tak |
| 9 | Nazwy lejka z rozstrzygnięcia „Punkty Premium w aplikacjach Free”: `<id>.premium_extension.viewed/.activated`, `premium-extension-events`, `extensions/premium.json`, przejście `{home}/premium?from=` | rozstrzygnięcie wiążące i `docs/architecture/overview.md` 10.5; jedna wersja nazw lejka w całym ekosystemie | nie bez nowej wersji głównej kontraktu |
| 10 | `z` zostaje wyłącznie dla wejść z zewnątrz (UTM), `from` dla wejść z ekosystemu | dwa różne pomiary; `z` już działa w kodzie lejka | tak |
| 11 | Otwarcie kasy bez zdarzenia na szynie; zapis wewnętrzny `checkout_opened` | fakt zna tylko `nexus-billing`, brak innego odbiorcy; katalog z podrozdziału „Katalog zdarzeń fundamentu” bez zmian | tak |
| 12 | Oferta po zalogowaniu pod `{home}/premium`, zarządzanie pod `{home}/billing` | rozdzielenie sprzedaży i obsługi; zgodność z `docs/architecture/overview.md` 10.5 | tak |
| 13 | `limit-planu` w Free bez wezwania do Premium (rekomendacja, decyzja „Wezwanie do wyższego planu przy limicie”) | zlecenie: Premium nie jest „więcej GB” | tak |
| 14 | Treść Premium bez przestrzeni i skrzynek — sprawdzane walidatorem i testem HTML | zlecenie; uwaga weryfikatora r1 (5) | tak |
| 15 | Moduł lejka w `nexus-billing/funnel`, grupa `billing.funnel`, tabela `funnel_events` z kolumnami `kind`, `extension_id`, `from_ref` | jeden konsument dla całego lejka; zasady prywatności dzisiejszego lejka bez zmian | tak |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

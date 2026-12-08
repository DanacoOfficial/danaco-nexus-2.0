<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/website.md -->
<!-- Responsibility:   Documents website.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — witryna ekosystemu (`witryna`, repozytorium `nexus-website`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/website.md` (para: plan wykonawczy `website` (poza repozytorium)) |
| Składnik | `witryna` (identyfikator techniczny `website`) — publiczna, statyczna witryna marki Nexus pod `danaco-nexus.pl/`: strona ekosystemu, aplikacje, Nexus Premium, cennik, pomoc, blog, wiedza, strony prawne |
| Repozytorium | `nexus-home/kod/strona` (dziś `danaco-nexus-pl`, gałąź Astro; zmiana nazwy w kroku planu) |
| Pozycja w tabeli składników | `n = 5` (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | fundament (warstwa 1): Nexus Home, tożsamość, platforma, płatności, system projektowy, witryna, migracja |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): prefiksy tras, katalog błędów RFC 9457 (strony `/problemy/<typ>`), rejestr aplikacji (załącznik „Rejestr aplikacji”), konwencję środowisk i hostów, potok wydań, wersje narzędzi i rejestr pakietów. Witryna nie ma kont użytkowników, tokenów ani zdarzeń, więc kontrakty zdarzeń, usunięcia konta i eksportu jej nie dotyczą. Tabela podaje wartości tego składnika.

| Element | Wartość dla `witryna` |
|---|---|
| Identyfikator kodu, pozycja `n` | `website`, 5 |
| Repozytorium | `nexus-home/kod/strona` (dziś `danaco-nexus-pl`; zmiana nazwy w kroku „Porządek repozytorium”), rodzaj `web` (pliki statyczne), profile kontroli jakości `node` i `static` |
| Porty | blok 9250–9259 zarezerwowany, nieużywany (witrynę podaje Caddy z katalogu wersji) |
| Konta, bazy, Valkey | konto `nexus-website` wyłącznie w produkcji (jednostki SEO, rozdział „Operacje SEO — właściciel: `nexus-website`”); bez bazy, Valkey i kont w środowiskach `test` i `przedsionek` |
| Jednostki | `danaco-nexus-website-seo-agregaty.{service,timer}`, `website-seo-zgloszenie` (tylko produkcja) |
| Hosty | produkcja `danaco-nexus.pl` (obsługa domyślna hosta wspólnego), przedsionek ekosystemu `test.danaco-nexus.pl`, przedsionek składnika `website.przedsionek.danaco-nexus.pl` |
| Tokeny i zdarzenia | brak: witryna nie jest klientem OIDC (decyzja „Witryna nie jest klientem OIDC i nie wykrywa sesji”) i nie publikuje zdarzeń; promocję wersji ogłasza platforma (`platform.release.promoted`) |
| Formularz kontaktowy | `POST /api/platform/v1/support/kontakt` — moduł `support` w `nexus-platform` (`docs/adr/0015-support-and-operations.md`, decyzja „Trasy według rozstrzygnięcia wiążącego „Prefiks tras””, rozdział „API publiczne (`danaco-nexus-platform-support`, 9222)”) |

Numeracja rozdziałów jest wspólna dla pary plików: rozdziały 1–13 i 17–19 są w tym pliku, rozdziały 14–16 (plan wykonawczy) — w plan wykonawczy `website` (poza repozytorium). Kroki planu mają identyfikatory `witryna.01` … `witryna.19` (klucze harmonogramu); kroki innych planów zapisuje się tytułami (`docs/architecture/overview.md`, rozdział „Oznaczenia kroków planów”). Warianty adresów aplikacji (rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji”, decyzja właściciela) nazywa się słownie: wariant poddomen (rekomendowany) i wariant ścieżek.

## 1. Rola, zakres Free/Premium i ochrona danych

### 1.1 Rola

Witryna jest wejściem klienta do ekosystemu: przedstawia Nexus Home, 10 aplikacji Free i Nexus Premium, cennik z `cennik.json` przypiętej wersji `billing` (warunek budowy głównej `website-cennik-zgodny`), centrum pomocy i treści (blog, wiedza) z eksportu treści, a rejestrację i logowanie przekazuje do Nexus Home (`GET {home}/api/home/v1/auth/login?screen=register&plan=&tier=&app=&source=&return_to=`). Witryna nie ma własnych kont ani sesji.

### 1.2 Zakres Free i Premium

Witryna jest publiczna i jednakowa dla wszystkich odwiedzających. Rozróżnienie Free/Premium dotyczy treści: strony aplikacji Free (`/apps/*`) i usług Premium (`/premium/*`), cennik, porównanie planów. Przyciski „Załóż konto” i „Kup Premium” przekazują parametry `plan`, `tier`, `app`, `source` do Nexus Home.

### 1.3 Bezpieczeństwo i RODO w skrócie

- Witryna nie przetwarza danych kont; formularz kontaktowy wysyła zgłoszenie do `POST /api/platform/v1/support/kontakt` (moduł `support` w `nexus-platform`, `docs/adr/0015-support-and-operations.md`) z ograniczeniem liczby żądań i bez zapisu w witrynie.
- Bez skryptów śledzących stron trzecich; nagłówki CSP i HSTS z szablonu Caddy; przedsionki z `X-Robots-Tag: noindex` i ochroną hasłem podglądów (`docs/architecture/overview.md`, rozdział „Dostęp do podglądów (`test` i przedsionki)”).
- Zmiana treści widocznej dla klienta wymaga porównania treści 1:1 i akceptacji właściciela przed promocją publiczną (rozdział „Porównanie treści 1:1 i akceptacja właściciela (krok obowiązkowy)”; decyzja właściciela z 29.09.2026, pamięć „Rozdział witryny tylko 1:1”).

Co witryna przejmuje z `danaco-nexus-pl` i portalu Nexus AI — rozdział „Tabela: przechodzi / wydzielić / zbudować / wygasić”.

# Architektura

## 2. Cel i miejsce w ekosystemie

`nexus-website` to publiczna, statyczna witryna marki Nexus pod `danaco-nexus.pl`. Odpowiada na pytanie ze zlecenia: „Co dostaję po założeniu konta?”. Przedstawia Nexus Home, 10 aplikacji Free, Nexus Premium z 9 usługami, cennik, pomoc, pobieranie aplikacji, dokumenty prawne i kontakt, a każde wezwanie do działania prowadzi do rejestracji albo logowania w Nexus Home (`nexus-identity`).

Granice:
- witryna nie ma kont, sesji ani tokenów; nie wywołuje modeli (Free bez AI dotyczy także witryny — nie ma na niej czatu ani asystenta);
- w czasie działania jedynym ruchem do usług jest wysłanie formularza kontaktowego; cennik, rejestr aplikacji, treści pomocy i manifest pobierania wchodzą przy budowie;
- składnik budowy głównej: repozytorium oddaje wersjonowany artefakt do produkcji wewnętrznej, a na produkcję końcową publiczną trafia on dopiero przez budowę główną `nexus-home`.

## 3. Stan wyjściowy (odczyt 2026-10-03)

### 3.1 Dwie strony publiczne — która jest dziś „prawdziwa”

| Co | Gdzie | Stan |
|---|---|---|
| Witryna Astro (etap 1) | kod witryny 1.0 (Astro 7.3.5, `package.json` `danaco-nexus-witryna` 0.1.0, zależności `astro`, `marked` 18.0.14, `sanitize-html` 2.17.7, Node ≥ 24) | wdrożona 28.09.2026 23:12 UTC i **cofnięta 29.09.2026 00:17 UTC na polecenie właściciela**: strona główna miała ok. 1/3 treści dawnej (5060 px wobec 15 659 px). Decyzja właściciela (pamięć „Rozdział witryny tylko 1:1”): nowej witryny Astro nie wdrażać bez porównania treści i akceptacji |

Wniosek wiążący dla planu: **treścią wyjściową do porównania 1:1 jest strona aplikacji (landing + portal), nie witryna Astro**. Witryna Astro daje szkielet techniczny (budowa, wydania, kontrole jakości, SEO), a nie treść.

### 3.2 Repozytorium `danaco-nexus-pl` — gałęzie

| Gałąź | Commit | Commitów | Uwagi |
|---|---|---|---|
| `main` (= `origin/main`) | `e1110c7` | 1 | sam początek repozytorium |
| `etap-1/szkielet` (bieżąca) | `ec6deeb` | 18 | 7 commitów przed `origin/etap-1/szkielet` (`870384a`), niewypchnięte |
| `seo/wdrozenie-planu` (= origin) | `6f316db` | 28 | łatki SEO 0001–0010 z `nexus-ai/deploy/seo/witryna/`; z niej zbudowana wersja `20260928-231354-6f316db` |

Łatki niezałożone: `nexus-ai/deploy/wydania/witryna/0001-Z45-…patch` (wersja tylko ze stanu zatwierdzonego i wypchniętego) i `0002-Z46-…patch` (CI GitHub Actions: budowa z migawki, kontrola odnośników, vnu).

### 3.3 Drzewo stron witryny Astro

| Adres | Plik | Źródło danych |
|---|---|---|
| `/` | `src/pages/index.astro` | `src/dane/produkty.json`, eksport treści (najnowsze wpisy) |
| `/nexus` | `src/pages/nexus.astro` | `src/dane/nexus.js`, `cennik.json` |
| `/cennik` | `src/pages/cennik.astro` | `src/dane/cennik.json` przez `src/lib/cennik.js` |
| `/contact` | `src/pages/contact.astro`, `src/skrypty/kontakt.js` | `witryna.json` (`api.kontakt` = `/api/portal/kontakt`, nagłówek `X-Nexus-Request`) |
| `/privacy`, `/regulamin`, `/cookies` | `src/components/DokumentPrawny.astro` | `src/dane/tresc-prawna.json` (generowany `narzedzia/przenies-tresc-prawna.mjs` z `main` aplikacji) |
| `/portal/blog[/<adres>]`, `/portal/wiedza[/<adres>]`, `/portal/dokumentacja[/<adres>]`, `/portal/s/<adres>` | `src/pages/portal/**` | `tresci/tresci-portalu.json` (eksport `wersja: 1`; migawka wersji: blog 5, wiedza 14, dokumentacja 9, strona 0) |
| `/portal/atom.xml`, `/portal/rss.xml`, `/sitemap.xml`, `/robots.txt`, `/404` | `src/pages/*.js`, `src/lib/kanaly.js` | eksport treści |

### 3.4 Źródła danych, eksport treści, kontrola jakości

| Element | Fakt (ścieżka) |
|---|---|
| Ceny | `src/dane/cennik.json` — „jedyne źródło cen witryny”: plany `osobisty` 89 zł, `pro` 249 zł, `grupa` 249 zł + 49 zł/os. (2–20 os.), okres próbny 7 dni/300 kredytów/100 MB, przedłużenie 20–200 zł; dane strukturalne `Offer` liczone w `src/lib/seo.js` (`oferty`). Stan dzisiejszy: w Nexus 2.0 plany i okres próbny ustala `docs/adr/0014-pricing-and-funnel.md` (próba = pełne Premium przez 7 dni; treść witryny bez kredytów i przestrzeni próby) |
| Produkty | `src/dane/produkty.json` — `nexus` (dostępny) i dwa miejsca `kolejny-1`, `kolejny-2` bez nazw |
| Adresy | `src/dane/witryna.json` — `adres` `danaco-nexus.pl`, `aplikacja.adres` + ścieżki `/wyprobuj`, `/zaloguj`, `/m/platnosci`, `/portal/konto` |
| Przekierowania | `src/dane/przekierowania.json` — `#PRZEKIEROWANIA#` w `wydania/caddy/witryna.szablon.caddy` (10 wpisów 301) |
| Eksport treści | `narzedzia/eksport-tresci.sh` — `deploy/nexus-cli.sh eksport-tresci-portalu` na koncie Nexus 1.0 (odczyt bazy produkcji), format `wersja: 1`, cztery rodzaje; Markdown przez `marked` + `sanitize-html` |
| Budowa | `wydania/zbuduj.sh` (eksport — `pnpm install --offline` — `astro build` — kontrola jakości `narzedzia/kontrola/odnosniki.mjs` — `wersje/<RRRRMMDD-GGMMSS-commit7>`, plik `caddy/witryna.caddy`, `WYDANIE-*`); blokada `flock` |
| Promocja | `wydania/wypchnij.sh przedsionek|produkcja`, `cofnij.sh [N]`, `wersje.sh`, `sprzataj.sh`; dowiązania przestawiane `mv -T` (`uklad.sh: przestaw`) |
| Kontrola | `wydania/kontrola.sh` — vnu, podglądy 1440/390, axe, kontrast na pikselach, przewijanie w poziomie (320/360/390), pa11y, Lighthouse 13.4.1; **raportuje, nie blokuje** (na przykład `vnu … || true`); jedyną kontrolą jakości blokującą w `zbuduj.sh` są odnośniki |
| Wynik kontroli (wersja `03200a8`) | Lighthouse telefon 99–100 we wszystkich kategoriach, LCP telefon 1,50–1,89 s, CLS 0, TBT 0 ms; vnu 0 błędów (35 stron); axe 0 naruszeń (56 przebiegów); pa11y 0 błędów, 843 ostrzeżenia; kontrast min. 5,05:1; formularz 16/16; odnośniki 2179/0 błędów (`README.md` rozdz. 9) |
| Operacje SEO poza witryną | Nexus AI `deploy/seo/`: `indexnow.py`, `gsc_konto_uslugi.py` (domena `sc-domain:danaco-nexus.pl` zweryfikowana), `agregaty_dziennika.py` + jednostki `danaco-nexus-seo-agregaty.{service,timer}`, `languagetool_witryny.py`, `jezyk_witryny.py` |
| Stopka | Astro `src/components/Stopka.astro` — bez adresu siedziby; aplikacja `frontend/src/witryna/Stopka.tsx` + `frontend/src/portal/sprzedawca.ts` (`oznaczeniaRejestrowe`: KRS, NIP, REGON; `adresSiedziby` osobno). Decyzja właściciela 29.09.2026: stopka strony produktu **bez adresu siedziby**; nazwa spółki, KRS, NIP, REGON zostają |

### 3.5 Caddy — etap 4 nieprzełączony

| Blok | Stan (`<katalog konfiguracji Caddy>/witryny/`) |
|---|---|
| `danaco-nexus.pl`, `www` | aplikacja Nexus AI (127.0.0.1:<port>), w tym strona produktu i `/portal/*` |
| `test.danaco-nexus.pl` | przedsionek aplikacji (127.0.0.1:<port>) |
| `app.danaco-nexus.pl`, `test-app.danaco-nexus.pl` | `danaco-nexus.rozdzial-app.caddy` — `app.` z `noindex`, `test-app.` za hasłem (działa od 28.09.2026) |
| Projekt przełączenia | Nexus AI `deploy/caddy/przelaczenie-domeny.caddy.projekt` (próba 2: witryna w ostatnim `handle`, łatka witryny 0009) — nieużywany od cofnięcia |

### 3.6 Tabela: przechodzi / wydzielić / zbudować / wygasić

| Źródło | Decyzja | Miejsce docelowe w `nexus-website` (albo właściciel) |
|---|---|---|
| `danaco-nexus-pl/astro.config.mjs`, `package.json`, `pnpm-*.yaml` | przechodzi (zmiana nazwy pakietu na `nexus-website`) | korzeń repozytorium |
| `wydania/{uklad,zbuduj,wypchnij,cofnij,wersje,sprzataj,podglad,kontrola}.sh` | budowa i kontrola przechodzą do poleceń `pnpm run buduj:oba` i `narzedzia/kontrola/`; przestawianie wersji i promocja **wygasają** na rzecz `nexus_wydania` (`docs/architecture/platform.md` część W, krok „Witryna (nexus-website) na nowym potoku”) | `package.json` (skrypty), `narzedzia/kontrola/`; promocja — `nexus-platform` |
| `narzedzia/kontrola/{odnosniki,axe,kontrast,przelew,formularz,lighthouse,podglady}.mjs` | przechodzi; z raportu robią się kontrolą jakości z progami (rozdział „Kryteria jakości jako progi maszynowe”) | `narzedzia/kontrola/` |
| `narzedzia/caddy.mjs`, `wydania/caddy/witryna.szablon.caddy` | **wygasić**: artefakt nie niesie konfiguracji Caddy (`docs/architecture/platform.md`, część W, rozdział „Format artefaktu”). Reguły podawania plików (`try_files`, adres kanoniczny bez `.html` i ukośnika, pamięć podręczna `/_astro/*`, 404, `noindex` przedsionków) przechodzą do wpisu witryny w rejestrze `nexus-platform/uslugi/skladniki.json` (rozdział „Wpis witryny w rejestrze składników `nexus-platform/uslugi/skladniki.json`”, `docs/architecture/platform.md`, część E, rozdział „Caddy: jedno źródło konfiguracji”); sekcja `#PRZEKIEROWANIA#` — do (migracja z Nexusa 1.0 – poza planem 2.0) | wpis `website` w `nexus-platform/uslugi/skladniki.json` |
| `src/lib/{seo,kanaly,markdown,tresci,cennik}.js` | przechodzi, rozszerzenie typów danych strukturalnych | `src/lib/` |
| `src/components/{Okruszki,DokumentPrawny,ListaPortalu,PozycjaPortalu,KartaWpisu,LukHero,Gradienty,Ikony}.astro`, `public/tla/*`, `public/ladowanie/*` | przechodzi; wygląd z tokenów `nexus-design` | `src/components/`, `public/` |
| `src/style/tokens.css`, `narzedzia/zasoby.sh`, `narzedzia/ikony.mjs`, `public/marka/*`, `public/kroje/*` | wygasić; zastępuje pakiet `nexus-design` (tokeny, kroje, znaki aplikacji) | zależność od `nexus-design` |
| `src/dane/produkty.json` (v1) | przebudować do v2 (rozdział „Schemat `produkty.json` (wersja 2)”) | `src/dane/produkty.json` |
| `src/dane/cennik.json` | **wydzielić** do `nexus-billing` (decyzja `docs/architecture/billing.md`, część P, „`cennik.json` przenosi się do `nexus-billing/config/catalog/`”: właściciel pliku — billing, treść — rozwiązanie „Cennik i lejek”); witryna przestaje go trzymać w gicie i czyta go przy budowie z artefaktu `nexus-billing` w produkcji wewnętrznej (rozdział „Rola `cennik.json`”) | `nexus-billing/config/catalog/cennik.json` — w witrynie `wejscia/cennik.json` (poza gitem) |
| `src/dane/witryna.json` | przebudować: adresy Nexus Home, tożsamości i kontaktu na środowisko | `src/dane/adresy.<srodowisko>.json` + `witryna.json` |
| `src/dane/przekierowania.json` | wydzielić do (migracja z Nexusa 1.0 – poza planem 2.0) (`nexus-platform/migracje`) | poza repozytorium witryny |
| `src/dane/nexus.js`, `src/pages/nexus.astro`, `src/pages/index.astro` | wygasić (stara architektura „rodziny produktów AI”); treść przechodzi przez porównanie 1:1 na strony Premium | — |
| `narzedzia/eksport-tresci.sh` (format `wersja: 1`) | zastąpić kontraktem eksportu `wersja: 2` z centrum pomocy rozwiązania „Wsparcie i eksploatacja” | `narzedzia/pobierz-tresci.sh` |
| `narzedzia/przenies-tresc-prawna.mjs` | przechodzi, zmiana źródła na dokumenty prawne ekosystemu (`docs/adr/0013-security-and-gdpr.md`) | `narzedzia/` |
| Nexus AI `frontend/src/landing/` (`tresc.ts`: `HERO_MARKA`, `HERO_WARIANTY`, `WSTEPY_SEKCJI`, `KOLEJNOSC_SEKCJI`; `sekcje.tsx`, `SekcjaPolecen.tsx`, `SekcjaFunkcje.tsx`, `SekcjaNarzedzi.tsx`, `InstallSection.tsx`, `PlanyCennika.tsx`) i media `frontend/public/{kampania,film,ruch,tla,znak}` | treść i media przechodzą przez porównanie 1:1 (rozdział „Porównanie treści 1:1 i akceptacja właściciela (krok obowiązkowy)”) na `/premium`, `/premium/agent`, `/premium/ai`, `/download`; kod React jest wzorcem, nie przechodzi wprost | `src/pages/premium/**`, katalog mediów `<korzeń projektu>/build/workspace/media/witryna` |
| Nexus AI `frontend/src/witryna/` (`mapa-witryny.ts`, `Nawigacja.tsx`, `Stopka.tsx`) | wzorzec jednej nawigacji i jednej stopki (rozstrzygnięcie o jednej nawigacji i jednej stopce z `05-witryna-spojnosc`) | `src/components/Nawigacja.astro`, `Stopka.astro`, `src/dane/mapa-witryny.json` |
| Nexus AI `frontend/src/portal/sprzedawca.ts` | wydzielić dane rejestrowe | `src/dane/sprzedawca.json` (KRS, NIP, REGON w stopce; adres siedziby wyłącznie `/contact` i dokumenty prawne) |
| Nexus AI `frontend/src/portal/strony/{Glowna,Oferta,Funkcje,Narzedzia,Zastosowania,Cennik,Kontakt,Szukaj,Dokumentacja,ListaWpisow,Wpis,Prywatnosc,Regulamin,Cookies}.tsx`, `frontend/src/landing/`, `backend/nexus/portal/prerender.py`, `kanaly.py` | wygasić w aplikacji **po** przełączeniu (zadanie repozytorium `nexus-ai` po kroku „Akceptacja właściciela i przełączenie”); witryna przejmuje mapę witryny i kanał Atom | — |
| Nexus AI `backend/nexus/portal/{tresc,repozytorium,materialy}.py`, `docs/portal/tresci-*` | wydzielić do centrum pomocy rozwiązania „Wsparcie i eksploatacja” (moduł `help` w `nexus-platform`) — źródło eksportu `wersja: 2` | poza witryną |
| Nexus AI `backend/nexus/portal/zgloszenia.py`, `POST /api/portal/kontakt` (`api/modules/portal.py:345`) | wydzielić do modułu `support` rozwiązania „Wsparcie i eksploatacja” | poza witryną; witryna zna tylko kontrakt (rozdział „Formularz kontaktowy → moduł `support` (styk z rozwiązaniem „Wsparcie i eksploatacja”)”) |
| Nexus AI `frontend/src/portal/strony/{Konto,PanelKlienta,PanelAdministratora}.tsx` | nie należą do witryny | `nexus-home` (`docs/architecture/home.md`), panel operatora `nexus-platform` (`docs/architecture/platform.md` część E) |
| Nexus AI `deploy/seo/{languagetool_witryny,jezyk_witryny}.py` + pliki wyjątków | przechodzi do kontroli jakości witryny | `narzedzia/kontrola/` |
| Nexus AI `deploy/seo/{indexnow,gsc_konto_uslugi,agregaty_dziennika}.py`, jednostki `danaco-nexus-seo-agregaty.*` | przechodzi do **`nexus-website`** (decyzja „Operacje SEO należą do `nexus-website`”, zgodna z `docs/architecture/platform.md`, część E, rozdział „Tabela docelowa: 26 składników” i tabelą przejścia): kod w repozytorium witryny, jednostki renderuje platforma z wpisu `website` rejestru składników | `operacje/seo/` w `nexus-website`; jednostki `danaco-nexus-website-seo-agregaty.{service,timer}`, `website-seo-zgloszenie`, konto `nexus-website` (rozdział „Operacje SEO — właściciel: `nexus-website`”) |
| Nexus AI `deploy/wydania/witryna/0001-Z45`, `0002-Z46` | nałożyć w kroku „Porządek repozytorium” | `wydania/zbuduj.sh`, `.github/workflows/ci.yml` |
| Nexus AI `deploy/caddy/przelaczenie-domeny.caddy.projekt` | wydzielić do (migracja z Nexusa 1.0 – poza planem 2.0) i `docs/architecture/platform.md` część E | poza witryną |

## 4. Repozytorium i moduły

Repozytorium: część `strona/` repozytorium wewnętrznego `nexus-home/kod` (`docs/architecture/overview.md`, rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”), gałąź wydań `main`, scalanie lokalne po zielonej kontroli jakości na serwerze (bez PR); stary kod witryny 1.0 tylko do odczytu (krok „Porządek repozytorium”).

```
nexus-website/
├── package.json, pnpm-workspace.yaml, turbo.json  # obszar roboczy repozytorium (`docs/architecture/overview.md`, załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”)
├── apps/web/astro.config.mjs   # output static, build.format file, trailingSlash never (bez zmian)
├── apps/web/package.json       # zależności aplikacji: astro, marked, sanitize-html, pakiety @nexus/design-* (rozdział „System projektowy (`nexus-design`)”)
├── .npmrc                      # @nexus:registry=http://<adres rejestru npm>/ (rejestr npm `docs/architecture/design.md`)
├── apps/web/src/
│   ├── dane/
│   │   ├── produkty.json       # treść marketingowa Nexus Home, 10 aplikacji, 9 usług (schemat z rozdziału „Schemat `produkty.json` (wersja 2)”)
│   │   ├── produkty.schema.json
│   │   ├── witryna.json        # nazwa, język, poczta, obraz OG, producent
│   │   ├── sprzedawca.json     # firma, KRS, NIP, REGON, adres siedziby (adres tylko /contact i prawne)
│   │   ├── mapa-witryny.json   # nawigacja, stopka, 404 — jedno źródło odsyłaczy
│   │   └── adresy.{przedsionek,produkcja}.json  # kontakt, stan usług, pobieranie (adresy Home i aplikacji — z urls.<etap>.json)
│   ├── lib/                    # seo.js, kanaly.js, markdown.js, tresci.js, cennik.js, produkty.js, adresy.js
│   ├── components/             # Nawigacja, Stopka, KartaAplikacji, SiatkaAplikacji, RamkaPremium, Okruszki, DokumentPrawny, ...
│   ├── layouts/                # Uklad.astro (meta, JSON-LD, motyw), UkladAplikacji.astro, UkladPomocy.astro
│   └── pages/                  # mapa w rozdziale „Architektura informacji”
├── apps/web/public/motyw.js             # skrypt motywu ładowany w <head> jako plik (bez skryptu wbudowanego; CSP script-src 'self')
├── apps/web/wejscia/                    # pliki z budowy (poza gitem, zapisywane przez narzedzia/pobierz-*.sh): cennik.json (z artefaktu nexus-billing), rejestr-aplikacji.json, urls.production.json i urls.preview.json (rozdział „Pozostałe pliki danych”), trasy-zarezerwowane.json, tresci.json, pobieranie.json, problemy.json, narzedzia-agenta.json
├── contracts/oczekiwania/      # billing-cennik.json, home-rejestracja.json, kontakt.json — oczekiwania wobec dostawców (format z rozdziału „Testy kontraktowe między składnikami” w `docs/architecture/platform.md`, część W)
├── tools/                  # pobierz-tresci.sh, pobierz-wejscia.sh, przenies-tresc-prawna.mjs, porownanie/, kontrola/
├── tools/seo/               # agregaty_dziennika.py, indexnow.py, gsc_konto_uslugi.py (z nexus-ai/deploy/seo; decyzja „Operacje SEO należą do `nexus-website`”)
└── nexus-release.toml          # deklaracja składnika dla potoku (rozdział „Kontrakt artefaktu — zgodny z manifestem `docs/architecture/platform.md`, część W, rozdział „Format artefaktu””)
```

Skrypty `wydania/*.sh` (dzisiejszy drugi układ wydań) wygasają po kroku „Witryna (nexus-website) na nowym potoku” — witryna jest wydawana tym samym `nexus_wydania` co każdy składnik (`docs/architecture/platform.md` część W). Do tego czasu działają bez zmian dla budów próbnych.

Moduły (`src/lib`):

| Moduł | Rola |
|---|---|
| `produkty.js` | czyta `produkty.json` i `wejscia/rejestr-aplikacji.json`; łączy po `id`; daje listy Free/Premium, kategorie obszarów, dane strony aplikacji |
| `cennik.js` | jak dziś: wartości pochodne z `wejscia/cennik.json` (cena od, miejsca, za użytkownika); nowe: Free 0 zł i limity Free; plany z `internal: true` pomijane |
| `adresy.js` | adresy wezwań: `logowanie({return_to})`, `rejestracja({plan, app, tier, source, return_to})` — obie na jedną trasę `GET {home}/api/home/v1/auth/login` (rejestracja z `screen=register`), `aplikacja(id)`, `kontakt`; adres Nexus Home i aplikacji z `wejscia/urls.<etap>.json`, reszta z `adresy.<srodowisko>.json`; rozdział „Logowanie i rejestracja (`nexus-identity`, Nexus Home)” |
| `seo.js` | meta, kanoniczny, OG, JSON-LD (rozdział „SEO i wydajność”) |
| `kanaly.js` | `sitemap.xml`, `robots.txt`, `blog/atom.xml` |
| `tresci.js`, `markdown.js` | eksport treści `wersja: 2`, render Markdown + `sanitize-html` |

## 5. Architektura informacji

### 5.1 Zasada

Strona główna odpowiada na „Co dostajesz po założeniu konta”, nie sprzedaje AI. Kolejność opowieści: konto (Nexus Home) — 10 aplikacji Free pogrupowanych w obszary ze zlecenia (Tożsamość, Komunikacja, Internet, Dane, Organizacja, Bezpieczeństwo, Finanse, Społeczność, Wyszukiwanie, Zdjęcia) — „naczynia połączone” (jedno konto, jedna synchronizacja, jedno miejsce na dane) — Nexus Premium jako Agent Nexus nad wszystkimi aplikacjami — cennik — pobieranie. Na stronach Free AI nie występuje poza wydzieloną ramką Premium (kontrola jakości z rozdziału „Kryteria jakości jako progi maszynowe”).

### 5.2 Prefiksy adresów i podział hosta

Strony marketingowe aplikacji stoją pod prefiksami `/apps/<id>` i `/premium/<id>`. Dzięki temu witryna nie koliduje z adresami samych aplikacji w żadnym wariancie rozstrzygnięcia „Poddomeny czy ścieżki dla aplikacji” (`danaco-nexus.pl/<id>/` albo poddomeny). `<id>` to identyfikator kodu z `docs/architecture/overview.md`, rozdział „Identyfikatory składników” (angielski, równy końcówce repozytorium); pozostałe ścieżki są polskie, jak dziś.

**Zgodność z rozstrzygnięciem „Poddomeny czy ścieżki dla aplikacji”.** Wybór między ścieżkami a poddomenami jest decyzją właściciela (rekomendacja: poddomeny — `docs/architecture/overview.md`, rozdziały „Adresy (decyzja właściciela nr 1, rozstrzygnięcie wiążące 18)” i „Sprawy do decyzji właściciela”). Niezależnie od wyniku: witryna zawsze stoi pod `danaco-nexus.pl/`, Nexus Home nigdy pod `/` domeny głównej, a dostawca OIDC i ekran logowania `/zaloguj` są na hoście wystawcy `danaco-nexus.pl`. W wariancie poddomen Nexus Home stoi pod `home.danaco-nexus.pl`, aplikacje i usługi pod `<id>.danaco-nexus.pl`; w wariancie ścieżek — Nexus Home pod `danaco-nexus.pl/home/`, aplikacje i usługi Premium pod `danaco-nexus.pl/<id>/` (bez `/premium/`). Przedsionek ekosystemu: `test.danaco-nexus.pl` (witryna i OIDC przedsionka), w wariancie poddomen dodatkowo `home.test.danaco-nexus.pl` i `<id>.test.danaco-nexus.pl`. Witryna jest na `danaco-nexus.pl` **obsługą domyślną** (ostatni `handle`, pole `domyslna` wpisu `website` w rejestrze `docs/architecture/platform.md`, część E, rozdział „Wpis witryny w rejestrze składników `nexus-platform/uslugi/skladniki.json`”): podaje każdą ścieżkę, której nie zajmuje inny składnik.

Ścieżki zarezerwowane, pod którymi witrynie nie wolno wygenerować żadnego pliku (kontrola jakości `trasy-zarezerwowane`, rozdział „Kontrola jakości budowy (blokuje powstanie wersji; `wydania/zbuduj.sh` i CI)”). Lista ma jedno źródło — `nexus-platform/contracts/trasy-zarezerwowane.json` (utrzymuje `docs/architecture/platform.md` część E; pierwszą wersję wnosi PR z kroku „Szkielet architektury informacji”); witryna pobiera ją przy budowie do `wejscia/trasy-zarezerwowane.json`, a test `testy/test_caddy.py` w `nexus-platform` sprawdza, że każdą ścieżkę z listy zajmuje wskazany składnik.

| Ścieżka na `danaco-nexus.pl` | Właściciel | Wariant adresów | Źródło |
|---|---|---|---|
| `/.well-known/openid-configuration`, `/.well-known/oauth-authorization-server`, `/.well-known/jwks.json`, `/oauth/*` (w tym `/oauth/userinfo`), `/api/identity/v1/*` | `nexus-identity` | oba | `docs/architecture/platform.md`, część E, rozdział „Tabela docelowa: 26 składników”; prefiks tras — rozstrzygnięcie „Prefiks tras” |
| `/zaloguj`, `/zaloguj/*` | `nexus-home` — punkt wejścia ekranów logowania, rejestracji, MFA i odzyskiwania (`nexus-home/nexus-home-app/apps/home-login`) na hoście wystawcy, na tym samym pochodzeniu co `/api/identity/v1/*` i ciasteczko `__Host-nexus_id` | oba | `docs/architecture/overview.md`, rozdział „Nexus Home jako fundament”; `docs/architecture/home.md`, rozdział „Ekran logowania `/zaloguj`” |
| `/api/*`, `/nexus-one/*`, `/nexus-one2/*`, `/s/*`, `/download/*` (pliki klientów — **nie** strona `/download`), `/marka/e-mail/*`, `/share-target`, `/assets/*`, `/sw.js`, `/workbox-*`, `/manifest.webmanifest`, `/icons/*`, `/screenshots/*`, `/og.png` | składniki z prefiksem `/api/<id>/v1/` (na przykład `/api/platform/v1/support/kontakt` — moduł `support`, rozdział „Formularz kontaktowy — moduł `support` (styk z rozwiązaniem „Wsparcie i eksploatacja”)”) oraz proxy i reguły przejściowe (migracja z Nexusa 1.0 – poza planem 2.0) (4.3 B, decyzja „Kontrole jakości blokują (dziś raport)”) | oba | (migracja z Nexusa 1.0 – poza planem 2.0) rozdz. 4.3 B |
| stare adresy aplikacji (`/wyprobuj`, `/czat`, `/c/*`, `/m/*`, `/portal/konto`, `/portal/panel`, `/portal/admin`, `/portal/grupa`, `/cloud`, `/chmura`) | przekierowania (migracja z Nexusa 1.0 – poza planem 2.0) (`/zaloguj` bez przekierowania; `/wyprobuj` — trasa BFF `auth/login?screen=register`) | oba | (migracja z Nexusa 1.0 – poza planem 2.0) rozdz. 4.3 B |
| `/home`, `/home/*` | `nexus-home` | ścieżki (w wariancie poddomen rezerwacja bez trasy) | `docs/architecture/overview.md`, rozdział „Adresy (decyzja właściciela nr 1, rozstrzygnięcie wiążące 18)” |
| `/<id>`, `/<id>/*` dla 19 identyfikatorów aplikacji i usług: `mail`, `one`, `cloud`, `photos`, `calendar`, `contacts`, `password`, `wallet`, `chat`, `search`, `agent`, `ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents` | aplikacja albo usługa `<id>` | ścieżki (w wariancie poddomen rezerwacja bez trasy) | `docs/architecture/overview.md`, rozdziały „Identyfikatory składników” i „Adresy (decyzja właściciela nr 1, rozstrzygnięcie wiążące 18)” |
| `/problemy/<typ>` | witryna (strony typów problemów, `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”) | oba | rozdział „Mapa stron (pełna)” |

Razem z `home` lista obejmuje identyfikatory wszystkich 20 aplikacji i usług (Nexus Home, 10 Free, 9 Premium). Rezerwacja obowiązuje w obu wariantach: w wariancie poddomen ścieżki `/<id>` nie mają trasy w Caddy, ale witryna i tak ich nie generuje, więc późniejsza zmiana wariantu nie wymaga przenoszenia stron. Prefiksy witryny (`/apps`, `/premium`, `/nexus-home`, `/cennik`, `/contact`, `/help`, `/blog`, `/wiedza`, `/pages`, `/problemy`, `/download`, `/privacy`, `/regulamin`, `/cookies`, `/_astro`) nie pokrywają się z żadnym identyfikatorem; `/nexus-home` (strona marketingowa) nie koliduje z `/home` (aplikacja w wariancie ścieżek), bo dopasowanie Caddy `path /home /home/*` nie obejmuje `/nexus-home`.

Kształt pliku `trasy-zarezerwowane.json` (wersja 1):

```json
{
  "wersja": 1,
  "trasy": [
    { "sciezka": "/oauth/", "dopasowanie": "prefiks", "wlasciciel": "identity", "warianty": ["poddomeny", "sciezki"] },
    { "sciezka": "/zaloguj", "dopasowanie": "dokladne-i-prefiks", "wlasciciel": "home", "warianty": ["poddomeny", "sciezki"] },
    { "sciezka": "/download/", "dopasowanie": "prefiks", "wlasciciel": "migracja", "warianty": ["poddomeny", "sciezki"] },
    { "sciezka": "/home", "dopasowanie": "dokladne-i-prefiks", "wlasciciel": "home", "warianty": ["sciezki"] },
    { "sciezka": "/mail", "dopasowanie": "dokladne-i-prefiks", "wlasciciel": "mail", "warianty": ["sciezki"] }
  ]
}
```

`dopasowanie`: `dokladne` (tylko ta ścieżka), `prefiks` (ścieżka kończy się `/`, wszystko pod nią), `dokladne-i-prefiks` (`/x` i `/x/*`). `warianty` mówi, w którym wariancie adresów (`poddomeny`, `sciezki`) trasa istnieje w Caddy; kontrola jakości witryny sprawdza wszystkie wiersze bez względu na wariant. Strona `/download` (dokładnie ta ścieżka) i pliki `/download/*` współistnieją: wiersz `/download/` ma dopasowanie `prefiks`, a witryna nie generuje plików pod `/download/`.

### 5.3 Mapa stron (pełna)

Oznaczenia źródła danych: **PJ** = `produkty.json`, **RA** = rejestr aplikacji z budowy głównej (`docs/architecture/overview.md`, załącznik „Rejestr aplikacji”), **CJ** = `cennik.json` z artefaktu `nexus-billing` (`wejscia/cennik.json`), **TP** = eksport treści centrum pomocy rozwiązania „Wsparcie i eksploatacja” (moduł `help`), **MP** = manifest pobierania (`docs/adr/0009-mobile-and-desktop-clients.md`, `nexus-platform`), **DP** = dokumenty prawne (`docs/adr/0013-security-and-gdpr.md`), **SP** = `sprzedawca.json`.

| Adres | Strona | Źródło treści | Źródło danych | JSON-LD | Mapa witryny |
|---|---|---|---|---|---|
| `/` | Strona główna: „Co dostajesz po założeniu konta” — konto, 10 aplikacji w obszarach, naczynia połączone, Premium, cennik w skrócie, pobieranie, pytania | redakcja (teksty za akceptacją właściciela) | PJ, RA, CJ | `Organization`, `WebSite`, `FAQPage` (tylko pytania widoczne na stronie) | tak |
| `/nexus-home` | Nexus Home: tożsamość, profil, ustawienia, synchronizacja, panel startowy z przełącznikiem aplikacji, bezpieczeństwo konta (MFA, passkeys, urządzenia) | redakcja; fakty z `docs/architecture/home.md`, `docs/architecture/identity.md` | PJ (`home`), RA | `SoftwareApplication` (`offers` 0 PLN), `BreadcrumbList` | tak |
| `/apps` | Przegląd 10 aplikacji Free w obszarach | redakcja | PJ, RA | `ItemList` z `SoftwareApplication` | tak |
| `/apps/mail` | Nexus Mail, adres `@nexus.mail.pl` | redakcja; fakty z `docs/architecture/mail.md` | PJ, RA, CJ (limity Free) | `SoftwareApplication`, `BreadcrumbList`, `FAQPage` warunkowo | tak |
| `/apps/one` | Nexus One (przeglądarka) | jak wyżej `docs/architecture/one.md` | PJ, RA, MP | jak wyżej | tak |
| `/apps/cloud` | Nexus Cloud, od planu Personal Standard | jak wyżej `docs/architecture/cloud.md` | PJ, RA, CJ | jak wyżej | tak |
| `/apps/photos` | Nexus Photos | jak wyżej `docs/architecture/photos.md` | PJ, RA, CJ | jak wyżej | tak |
| `/apps/calendar` | Nexus Calendar — kalendarz, zadania, notatki (Nexus Notes jako część Calendar, `docs/architecture/overview.md` ADR 6) | jak wyżej `docs/architecture/calendar.md` | PJ, RA | jak wyżej | tak |
| `/apps/contacts` | Nexus Contacts | jak wyżej | PJ, RA | jak wyżej | tak |
| `/apps/password` | Nexus Password | jak wyżej | PJ, RA | jak wyżej | tak |
| `/apps/wallet` | Nexus Wallet | jak wyżej | PJ, RA | jak wyżej | tak |
| `/apps/chat` | Nexus Chat | jak wyżej | PJ, RA | jak wyżej | tak |
| `/apps/search` | Nexus Search | jak wyżej | PJ, RA | jak wyżej | tak |
| `/premium` | Nexus Premium: Agent Nexus — jeden asystent, jedna pamięć, jeden kontekst, jedna historia — i 9 usług; sekcja `#zastosowania` (cel 301 z `/portal/zastosowania` i `/zastosowania`) | redakcja + treść strony produktu Nexus AI przeniesiona przez porównanie 1:1 (hero i sekcje właściciela z `frontend/src/landing/tresc.ts` w miejscu wskazanym przez właściciela — sprawa „Gdzie stoją teksty właściciela strony produktu”) | PJ, RA, CJ | `Product` z `Offer` z CJ, `ItemList` usług | tak |
| `/premium/agent` | Agent Nexus | landing Nexus AI: polecenia (`SekcjaPolecen.tsx`), „Jak działa”, prywatność; `docs/architecture/agent-nexus.md` | PJ, RA | `SoftwareApplication` z `offers` Premium, `BreadcrumbList` | tak |
| `/premium/agent/tools` | Katalog narzędzi agenta (dziś `/portal/narzedzia`; cel 301 z tego adresu) | eksport rejestru narzędzi z `nexus-agent` (`docs/architecture/agent-nexus.md`) | wejście `narzedzia-agenta.json` | `ItemList` | tak |
| `/premium/ai` | Nexus AI: czat, głos, analiza plików, OCR, multimedia (cel 301 z `/portal/funkcje`) | landing Nexus AI (`SekcjaFunkcje.tsx`, grupy funkcji), `/portal/funkcje` | PJ, RA | jak wyżej | tak |
| `/premium/memory`, `/premium/workspace`, `/premium/builder`, `/premium/studio`, `/premium/video`, `/premium/audio`, `/premium/agents` | strona każdej usługi Premium (7 stron) | redakcja; fakty z `architektura-<id>.md` usług Premium; media z `frontend/public/{kampania,film,ruch}` przypisane w porównaniu 1:1 | PJ, RA | jak wyżej | tak |
| `/cennik` | sześć planów z `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” (ceny netto „+ 23% VAT”, przełącznik miesiąc / rok), miejsce, zakres pracy opisowo, przedłużenie, pytania o płatności | treść cennika z `docs/adr/0014-pricing-and-funnel.md` — tu nieprojektowana | CJ (plik z artefaktu `nexus-billing`, rozdział „Rola `cennik.json`”) | `Product` + `Offer`/`UnitPriceSpecification`, `FAQPage` warunkowo | tak |
| `/help` | Centrum pomocy: wyszukiwarka, kategorie na aplikację | eksport rozwiązania „Wsparcie i eksploatacja” (miejsce i kontrakt, rozdział „Centrum pomocy — miejsce i kontrakt treści (rozwiązanie „Wsparcie i eksploatacja”)”) | TP | `CollectionPage`, `BreadcrumbList` | tak |
| `/help/search` | Wyszukiwarka treści witryny (pomoc, wiedza, blog; indeks statyczny; parametr `q`) — cel 301 z `/portal/szukaj`; nie Nexus Search | redakcja | TP | `SearchResultsPage` | nie (`noindex` wyników) |
| `/help/<aplikacja>` | Kategoria pomocy jednej aplikacji (`<aplikacja>` = `id` z RA albo `konto`, `platnosci`) | TP | TP | `CollectionPage` | tak |
| `/help/<aplikacja>/<adres>` | Artykuł pomocy | TP | TP | `TechArticle`, `BreadcrumbList` | tak |
| `/wiedza`, `/wiedza/<adres>` | Centrum wiedzy (artykuły informacyjne; dziś `/portal/wiedza`) | TP (rodzaj `wiedza`) | TP | `Article` | tak |
| `/blog`, `/blog/<adres>` | Blog (dziś `/portal/blog`) | TP (rodzaj `blog`) | TP | `BlogPosting` | tak |
| `/blog/atom.xml`, `/blog/rss.xml` | Kanały Atom i RSS bloga (`id`/`guid` wpisów bez zmian — ciągłość czytników; cele 301 z `/portal/atom.xml`, `/portal/rss.xml`) | TP | TP | — | nie |
| `/pages/<adres>` | Strony treści rodzaju `strona` (dziś `/portal/s/<adres>`) | TP (rodzaj `strona`) | TP | `WebPage` | tak |
| `/problemy/<typ>` | Opis typu problemu API (adres z pola `type` odpowiedzi RFC 9457, na przykład `/problemy/wymagany-premium` — kody według rozstrzygnięcia „Błędy HTTP”) — strona pomocy dla klienta: co się stało, co zrobić | `nexus-platform/contracts/problemy.json` (`docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”) + tekst rozwiązania „Wsparcie i eksploatacja” | wejście `problemy.json` | `WebPage` | nie (`noindex`) |
| `/download` | Pobieranie aplikacji: Nexus One (Windows, Linux, Android), klienci natywne Nexus Home/Mail według decyzji rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, instalacja PWA | redakcja + kroki instalacji z `InstallSection.tsx` (przez porównanie 1:1) | MP | `SoftwareApplication` z `downloadUrl`, `softwareVersion` | tak |
| `/contact` | Formularz — moduł `support` (zgłoszenia rozwiązania „Wsparcie i eksploatacja”); poczta; dane spółki **z adresem siedziby** (jedyne miejsce poza dokumentami prawnymi) | redakcja | SP, `adresy.*.json` (`kontakt`) | `ContactPage` | tak |
| `/privacy`, `/regulamin`, `/cookies` | Dokumenty prawne ekosystemu | DP (`docs/adr/0013-security-and-gdpr.md`), przeniesione poleceniem | DP | `WebPage` | tak |
| `/404` | Strona błędu z mapą witryny | `mapa-witryny.json` | — | — | nie |
| `/sitemap.xml`, `/robots.txt` | mapa i reguły robotów | `kanaly.js` | wszystkie powyższe | — | — |

Razem: 35 stron stałych (`/`, `/nexus-home`, `/apps` + 10, `/premium` + 9 + `/premium/agent/tools`, `/cennik`, `/help`, `/help/search`, `/wiedza`, `/blog`, `/download`, `/contact`, 3 prawne, `/404`), strony z eksportu treści oraz po jednej stronie `/problemy/<typ>` na typ z katalogu problemów. Nie ma stron `/zaloguj` ani `/rejestracja` — to przyciski prowadzące do trasy Nexus Home (rozdział „Logowanie i rejestracja (`nexus-identity`, Nexus Home)”); ścieżka `/zaloguj*` na `danaco-nexus.pl` należy do `nexus-home` (rozdział „Prefiksy adresów i podział hosta”). Nie ma strony stanu usług — odsyłacz do strony stanu modułu `status` (`docs/adr/0015-support-and-operations.md`).

### 5.4 Adresy nowe i jedna mapa 301 (styk z poza planem 2.0)

> Migracja danych z Nexusa 1.0 jest poza planem budowy Nexusa 2.0 (decyzja właściciela 07.10.2026; ewentualnie osobny projekt). Rozdział zostaje wyłącznie jako materiał informacyjny i nie jest zależnością żadnego kroku.

Przekierowania 301 ze starych adresów (reguły, kody, Caddy, test, kolejność, `Cache-Control`) **projektuje i utrzymuje (migracja z Nexusa 1.0 – poza planem 2.0)** w jednym pliku `nexus-platform/migrations/mapy/przekierowania.json`. Witryna nie definiuje reguł; oddaje w każdej wersji plik `adresy-witryny.json` (generowany przy budowie):

```json
{
  "wersja": "<wersja witryny>",
  "adresy": [
    { "adres": "/blog/<adres>", "poprzednie": ["/portal/blog/<adres>"] },
    { "adres": "/help/ai/<adres>", "poprzednie": ["/portal/dokumentacja/<adres>"] },
    { "adres": "/cennik", "poprzednie": ["/portal/cennik"] }
  ]
}
```

`adres` — każda strona z mapy z rozdziału „Mapa stron (pełna)” i każdy kanał; `poprzednie` — dawne adresy tej samej treści (dla pozycji eksportu z pola `dawne_adresy`, rozdział „Centrum pomocy — miejsce i kontrakt treści (rozwiązanie „Wsparcie i eksploatacja”)”; dla stron stałych ze stałej listy w `src/dane/mapa-witryny.json`). Generator (migracja z Nexusa 1.0 – poza planem 2.0) czyta ten plik z przypiętej wersji witryny i wytwarza z niego wiersze tabeli 4.3 A, dzięki czemu **istnieje jedna mapa 301**, a zmiana adresu treści w witrynie nie wymaga ręcznej zmiany w (migracja z Nexusa 1.0 – poza planem 2.0). `nexus-migracje przekierowania sprawdz` (migracja z Nexusa 1.0 — poza planem 2.0) odrzuca wiersz, którego cel nie występuje w `adresy[].adres`.

#### 5.4.1 Uzgodniona lista par adresów treści — zastępuje wiersze witryny w poza planem 2.0 rozdz. 4.3 A

> Migracja danych z Nexusa 1.0 jest poza planem budowy Nexusa 2.0 (decyzja właściciela 07.10.2026; ewentualnie osobny projekt). Rozdział zostaje wyłącznie jako materiał informacyjny i nie jest zależnością żadnego kroku.

Rozstrzygnięcie sprzeczności decyzji „Treści bez prefiksu `/portal`” (`/blog`, `/wiedza`, `/help` z 301) wobec (migracja z Nexusa 1.0 – poza planem 2.0) rozdz. 4.3 A („`/portal/blog|wiedza|dokumentacja` bez zmiany”): **obowiązuje decyzja „Treści bez prefiksu `/portal`”**. Uzasadnienie: (1) przełączenie domeny i tak zmienia całą stronę, więc wszystkie adresy treści zmieniają się raz, w jednym oknie przełączenia migracji (chmura, AI, strony, witryna), zamiast drugiej rundy 301 po decyzji rozwiązania „Wsparcie i eksploatacja” (migracja z Nexusa 1.0 — poza planem 2.0); (2) `/portal` jest pozostałością aplikacji Nexus AI, a w wariancie poddomen aplikacje nie dzielą już hosta z witryną; (3) ciągłość kanałów zapewnia niezmienione `id` wpisów. Wariant zachowania `/portal/*` pozostaje sprawą „Zmiana adresów treści `/portal/…`” właściciela; przy wyborze b) zmienia się wyłącznie kolumna „Adres w witrynie” poniżej i `src/pages` — mapa 301 dalej powstaje z `adresy-witryny.json`.

| Stary adres | Adres w witrynie | Zmiana wobec (migracja z Nexusa 1.0 – poza planem 2.0) rozdz. 4.3 A |
|---|---|---|
| `/portal` | `/` | zgodne |
| `/portal/oferta` | `/premium` | zgodne |
| `/portal/funkcje` | `/premium/ai` | **zmiana**: było `/premium#funkcje` — funkcje Nexus AI mają własną stronę (rozdział „Mapa stron (pełna)”) |
| `/portal/zastosowania`, `/zastosowania` | `/premium#zastosowania` | zgodne |
| `/portal/narzedzia` | `/premium/agent/tools` | **zmiana**: było `/premium/agent` — katalog narzędzi ma własną stronę |
| `/portal/cennik`, `/portal/kontakt`, `/portal/prywatnosc`, `/portal/regulamin`, `/portal/cookies` | `/cennik`, `/contact`, `/privacy`, `/regulamin`, `/cookies` | zgodne |
| `/portal/szukaj` | `/help/search` | zgodne (strona dodana do mapy z rozdziału „Mapa stron (pełna)”) |
| `/portal/blog` | `/blog` | **zmiana**: było „bez zmiany” |
| `/portal/blog/<adres>` | `/blog/<adres>` (ten sam `<adres>`) | **zmiana**: było „bez zmiany” |
| `/portal/wiedza`, `/portal/wiedza/<adres>` | `/wiedza`, `/wiedza/<adres>` | **zmiana**: było „bez zmiany” |
| `/portal/dokumentacja` | `/help` | **zmiana**: było „bez zmiany” |
| `/portal/dokumentacja/<adres>` | `/help/<aplikacja>/<adres>` — `<aplikacja>` z pola `aplikacja` pozycji eksportu (9 dzisiejszych pozycji dotyczy Nexus AI — `ai`; przydział potwierdza rozwiązanie „Wsparcie i eksploatacja”) | **zmiana**: było „bez zmiany” |
| `/portal/s/<adres>` | `/pages/<adres>` | **zmiana**: było „bez zmiany”; `/s/<adres>` zostaje dla stron klientów `nexus-builder` (migracja z Nexusa 1.0 — poza planem 2.0), więc treść portalu nie może tam przejść |
| `/portal/atom.xml`, `/portal/rss.xml` | `/blog/atom.xml`, `/blog/rss.xml` | **zmiana**: było „bez zmiany” |
| `/nexus` | `/premium` | zgodne |
| `/start` | `/` | zgodne |
| `/cennik`, `/contact`, `/privacy`, `/regulamin`, `/cookies` | bez zmiany | zgodne (usunięcie dzisiejszych 301 z Caddy aplikacji w oknie przełączenia migracji (chmura, AI, strony, witryna)) |
| `/index.html`, `/<ścieżka>/`, `/<ścieżka>.html` | ścieżka kanoniczna | zgodne; reguła zostaje we wpisie witryny w rejestrze składników (`pliki.kanoniczny`, rozdział „Wpis witryny w rejestrze składników `nexus-platform/uslugi/skladniki.json`”), nie w mapie 301 |

Liczba pozycji `strona` w eksporcie: migawka witryny (`tresci/tresci-portalu.json`) — 0, (migracja z Nexusa 1.0 – poza planem 2.0) rozdz. 2.4 — 5. Rozbieżność rozstrzyga krok „Pomoc, wiedza, blog, strony treści” (eksport z bieżącej bazy produkcji); niezależnie od liczby każda pozycja dostaje wpis w `adresy-witryny.json`.

### 5.5 Nawigacja i stopka

- Jedna nawigacja i jedna stopka na każdej stronie (rozstrzygnięcie o jednej nawigacji i jednej stopce z `05-witryna-spojnosc/PLAN.md`), odsyłacze z `mapa-witryny.json`.
- Pasek: znak Nexus, „Aplikacje”, „Premium”, „Cennik”, „Pomoc”, „Pobierz”; po prawej „Zaloguj się” i „Załóż konto”.
- Stopka: kolumny Aplikacje (10), Premium, Konto i plany (Nexus Home, cennik, pobieranie), Pomoc (pomoc, wiedza, blog, kontakt, stan usług); wiersz prawny: `© <rok> Danaco Holding Group Sp. z o.o.`, KRS, NIP, REGON z `sprzedawca.json`, odsyłacze prawne, przełącznik motywu i „Wycisz animacje”.
- **Stopka nie zawiera adresu siedziby** (decyzja właściciela 29.09.2026: `danaco-nexus.pl` to strona produktu, nie strona spółki). Adres siedziby występuje wyłącznie na `/contact` i w dokumentach prawnych. Kontrola maszynowa: kontrola jakości z rozdziału „Kryteria jakości jako progi maszynowe”, warunek `stopka-bez-adresu`.

## 6. Model danych

### 6.1 Schemat `produkty.json` (wersja 2)

Rejestr aplikacji (identyfikator, nazwa, adres aplikacji, znak, rodzaj) ma jedno źródło: rejestr aplikacji `nexus-home` (dane przełącznika aplikacji, `docs/architecture/overview.md`). `produkty.json` trzyma wyłącznie treść marketingową kluczowaną tym samym `id`. Kontrola jakości wymaga równości zbiorów `id` (decyzja „Tożsamość aplikacji wyłącznie z rejestru aplikacji `nexus-home`”).

Korzeń:

| Pole | Typ | Wymagane | Opis |
|---|---|---|---|
| `wersja` | liczba | tak | `2` |
| `obszary` | tablica | tak | obszary ze zlecenia: `{ "kod": "komunikacja", "nazwa": "Komunikacja", "kolejnosc": 2 }` (tozsamosc, komunikacja, internet, dane, organizacja, bezpieczenstwo, finanse, spolecznosc, wyszukiwanie, zdjecia) |
| `home` | obiekt `Pozycja` | tak | Nexus Home (`id` = `home`, `rodzaj` = `fundament`) |
| `aplikacje` | tablica `Pozycja` | tak | dokładnie 10 pozycji `rodzaj` = `free` |
| `premium` | obiekt | tak | `{ "naglowek", "opis", "agent": "agent", "uslugi": [Pozycja × 9] }` |

`Pozycja`:

| Pole | Typ | Wymagane | Opis |
|---|---|---|---|
| `id` | tekst `^[a-z]+$` | tak | identyfikator aplikacji (`mail`, `one`, …, `agent`, `ai`, …); równy `id` w rejestrze aplikacji |
| `rodzaj` | `fundament` \| `free` \| `premium` | tak | musi zgadzać się z rejestrem |
| `obszar` | kod obszaru | dla `free` | przypisanie do obszaru (Nexus Notes: `organizacja` w ramach `calendar`) |
| `haslo` | tekst ≤ 80 znaków | tak | jedno zdanie na kartę |
| `opis` | tekst ≤ 300 znaków | tak | akapit na kartę i `description` strony |
| `funkcje` | tablica `{ tytul, opis, ikona }` (3–8) | tak | sekcja „Co potrafi” |
| `polaczenia` | tablica `{ z: id, opis }` | nie | „naczynia połączone”: z którą aplikacją współpracuje i jak |
| `limityFree` | tablica kluczy `cennik.json` (`free.limity.<klucz>`) | dla `free` | odwołania do limitów; liczby tylko w `cennik.json` |
| `punktyPremium` | tablica `{ tytul, opis }` | nie (tylko `free`) | co dodaje Agent Nexus w tej aplikacji; render wyłącznie w komponencie `RamkaPremium` (`data-premium`) |
| `platformy` | tablica z `web`, `android`, `ios`, `windows`, `linux`, `macos` | tak | dostępność; pobieranie z MP |
| `stan` | `dostepna` | tak | strona produktu powstaje wyłącznie dla produktu wydanego (decyzja właściciela 04.10.2026: nic „w przygotowaniu” — budujemy na gotowo; klient widzi wyłącznie produkty wydane); przełączenie witryny (okno przełączenia migracji: chmura, AI, strony, witryna) następuje, gdy wszystkie 20 aplikacji i usług są w produkcji |
| `media` | tablica `{ rodzaj: obraz\|film\|petla, plik, opis, plakat? }` | nie | pliki z katalogu mediów; `opis` obowiązkowy (tekst alternatywny) |
| `pytania` | tablica `{ pytanie, odpowiedz }` | nie | pytania na stronie i `FAQPage` |
| `seo` | `{ tytul ≤ 60, opis 70–160, obrazOg? }` | tak | metadane strony |
| `kolejnosc` | liczba | tak | kolejność w siatkach |

Nie ma w `produkty.json`: nazwy wyświetlanej, adresu aplikacji i znaku (rejestr aplikacji), cen i liczb limitów (`cennik.json`), adresów pobierania (MP). Plik `produkty.schema.json` (JSON Schema 2020-12) jest walidowany w kontroli jakości.

### 6.2 Rola `cennik.json`

**Własność (uzgodnione z `docs/architecture/billing.md`, część P, decyzja „`cennik.json` przenosi się do `nexus-billing/config/catalog/`”).** Plik `cennik.json` ma jednego właściciela: repozytorium `nexus-billing` (`catalog/cennik.json` + `catalog/cennik.schema.json`); treść ustala `docs/adr/0014-pricing-and-funnel.md`. Kopia w `danaco-nexus-pl/src/dane/cennik.json` przechodzi do `nexus-billing` w kroku „Katalog” planu `nexus-billing` i znika z gita witryny w kroku „Dane”. Witryna jest wyłącznie czytelnikiem.

| Element | Ustalenie |
|---|---|
| Skąd witryna bierze plik | `narzedzia/pobierz-wejscia.sh` czyta z rejestru produkcji wewnętrznej wersję `nexus-billing` z kanału `wewnetrzna` (`<katalog wydań>/apps/home/channels/wewnetrzna` — `pliki/catalog/cennik.json`, układ z rozdziału „Format artefaktu” w `docs/architecture/platform.md`, część W), sprawdza sumę z `manifest.json` billing i zapisuje plik jako `wejscia/cennik.json`. Bez sieci, bez API |
| Co trafia do manifestu witryny | `inputs.cennik = { "component": "billing", "version": "<wersja billing>", "sha256": "<suma pliku>" }` (rozdział „Kontrakt artefaktu — zgodny z manifestem `docs/architecture/platform.md`, część W, rozdział „Format artefaktu””) |
| Co witryna z niego liczy | wszystkie ceny netto (miesięczne i roczne), stawkę VAT, limity pokazywane w ofercie, kwoty przedłużeń — strony, pytania, `Offer` w JSON-LD (`src/lib/cennik.js`), jak dziś; plany `internal: true` (dzisiejszy `bez_limitu`) i `sellable: false` nie są pokazywane |
| Kształt | schemat `cennik.schema.json` z artefaktu billing (nie kopia w witrynie); oczekiwania witryny wobec pliku zapisane jako `contracts/oczekiwania/billing-cennik.json` (format `docs/architecture/platform.md` część W, rozdział „Testy kontraktowe między składnikami”): `free.cena == 0`, `free.limity.przestrzenMb`, `premium.plany[].kod` (= `nexus_tier`), `cena`, `cenaZaUzytkownika?`, `minUzytkownikow?`, `maxUzytkownikow?`, `okresProbny?`, `zawartosc[]`, `przedluzenie.kwoty`, `brutto` (sprawa „Ceny brutto i okres roczny”) |
| Zgodność z ceną sprzedaży | ceny Stripe weryfikuje `nexus-billing` przy starcie (krok „Katalog” planu `nexus-billing`: plan niezgodny — `sellable=false`); witryna nie sprawdza Stripe |
| Zgodność witryny z przypiętym billing | budowa główna odmawia złożenia, gdy `inputs.cennik.sha256` witryny ≠ suma `catalog/cennik.json` wersji billing przypiętej w tym samym `components.lock.json` (warunek `website-cennik-zgodny`, `docs/architecture/platform.md`, część W, rozdział „Składanie ekosystemu”) |
| Zmiana ceny | zmiana w `nexus-home/kod/plany-i-platnosci` — promocja billing do `wewnetrzna` — zdarzenie `platform.release.promoted` (`component: billing`) — potok uruchamia budowę `nexus-website` z `main` — nowa wersja witryny — aktualizacja zamka obejmuje **obie** wersje (billing i website) w jednej zmianie, bo warunek `website-cennik-zgodny` nie przepuści jednej bez drugiej |
| Czas działania | witryna nigdy nie pobiera cen w czasie działania; `GET /api/billing/v1/catalog` (`docs/architecture/billing.md` część P) służy tylko testowi dymnemu przedsionka ekosystemu (porównanie kwot na `/cennik` z odpowiedzią katalogu) |
| Okres przejściowy | dopóki `nexus-billing` nie ma wersji w `wewnetrzna`, `pobierz-wejscia.sh --zastepczy` bierze plik z `danaco-nexus-pl` (stan dzisiejszy) i zapisuje `inputs.cennik.component = "zastepczy"`; przyjęcie do `wewnetrzna` odmawia takiej wersji (kontrola jakości `ceny-zgodne`) — budowy zastępcze służą tylko przedsionkowi repozytorium |

### 6.3 Pozostałe pliki danych

| Plik | Pola | Uwagi |
|---|---|---|
| `adresy.przedsionek.json`, `adresy.produkcja.json` | `etap` (`preview` \| `production` — który plik `urls.<etap>.json` czytać), `kontakt` (ścieżka API), `stanUslug`, `pobieranie` | razem z `urls.<etap>.json` jedyna różnica między dwiema budowami w artefakcie (rozdział „Kontrakt artefaktu — zgodny z manifestem `docs/architecture/platform.md`, część W, rozdział „Format artefaktu””); wartości w rozdziale „Logowanie i rejestracja (`nexus-identity`, Nexus Home)” |
| `wejscia/urls.production.json`, `wejscia/urls.preview.json` | adresy witryny, Nexus Home i każdej aplikacji (`docs/architecture/overview.md`, rozdział „Adresy (decyzja właściciela nr 1, rozstrzygnięcie wiążące 18)”): kopia `registry/urls.<etap>.json` z bieżącej wersji ekosystemu w kanale `test` (źródło `nexus-home/registry/`, `docs/architecture/platform.md`, część W, rozdział „Składanie ekosystemu”); przed pierwszą budową główną — wzorce z `nexus-platform/contracts/` (krok „Schemat rejestru aplikacji” planu `nexus-platform`) | jedyne miejsce zmiany adresów i wariantu adresów; witryna nie powtarza adresów Home ani aplikacji we własnych plikach |
| `wejscia/trasy-zarezerwowane.json` | `nexus-platform/contracts/trasy-zarezerwowane.json` | kontrola jakości `trasy-zarezerwowane` (rozdziały „Prefiksy adresów i podział hosta” i „Kontrola jakości budowy (blokuje powstanie wersji; `wydania/zbuduj.sh` i CI)”) |
| `wejscia/cennik.json` | plik `catalog/cennik.json` z artefaktu `nexus-billing` | spoza gita; rozdział „Rola `cennik.json`” |
| `wejscia/rejestr-aplikacji.json` | `registry/apps.json` (`docs/architecture/overview.md`, załącznik „Rejestr aplikacji”) z bieżącej wersji ekosystemu w kanale `test` (`<katalog wydań>/ecosystem/channels/test`); przed pierwszą budową główną — plik wzorcowy `nexus-platform/contracts/rejestr-aplikacji.przyklad.json` | witryna budowana jest przed budową główną, więc czyta rejestr poprzedniej wersji ekosystemu; zmiana listy aplikacji dochodzi do witryny przez jej przebudowę po `platform.ecosystem.promoted` (`docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”) |
| `wejscia/problemy.json` | `nexus-platform/contracts/problemy.json` z przypiętej wersji `nexus-platform` | strony `/problemy/<typ>` |
| `sprzedawca.json` | `nazwa`, `krs`, `nip`, `regon`, `sadRejestrowy`, `kapital`, `adresSiedziby` | przeniesione z `frontend/src/portal/sprzedawca.ts`; `adresSiedziby` używany tylko na `/contact` i w prawnych |
| `mapa-witryny.json` | `pasek[]`, `stopka[{tytul, pozycje[]}]`, `prawne[]` | wzorzec `frontend/src/witryna/mapa-witryny.ts` |
| `wejscia/tresci.json` | kontrakt z rozdziału „Centrum pomocy — miejsce i kontrakt treści (rozwiązanie „Wsparcie i eksploatacja”)” | spoza gita; suma SHA-256 w `WYDANIE-TRESCI` |
| `wejscia/pobieranie.json` | kontrakt z rozdziału „Pobieranie aplikacji” | spoza gita |

## 7. Interfejsy i integracje

### 7.1 Logowanie i rejestracja (`nexus-identity`, Nexus Home)

Witryna nie jest klientem OIDC i nie trzyma tokenów (decyzja „Witryna nie jest klientem OIDC i nie wykrywa sesji”; w rejestrze klientów `docs/architecture/identity.md`, rozdział „Rejestr klientów OIDC (25 repozytoriów)”, `nexus-website` nie ma wpisu klienta). Przyciski są zwykłymi odsyłaczami do trasy BFF Nexus Home (`docs/architecture/home.md`, rozdziały „Interfejsy” i „Parametry z witryny i walidacja `return_to`”), która rozpoczyna przepływ OAuth 2.1 z PKCE u dostawcy OIDC. Witryna celuje w trasę BFF, a nie w ekran `/zaloguj`, bo: (1) tylko trasa BFF zakłada stan logowania (`state`, `code_verifier`, `nonce`) — ekran bez parametru `interakcja` i tak na nią przekierowuje, więc odsyłacz do ekranu dodaje zbędny skok; (2) adres trasy BFF nie zależy od układu ekranów (rejestracja to ten sam ekran `/zaloguj?interakcja=<id>` z krokiem `register`, `docs/architecture/home.md`, rozdział „Widoki, wejścia i wywołania `nexus-identity`”); (3) trasa BFF przyjmuje parametry pod tymi samymi nazwami, pod którymi trafiają one do `signup_context` w `identity.account.created` (`docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”).

**Jedna trasa i jedne nazwy parametrów (decyzja „Wezwania do działania prowadzą do jednej trasy BFF Nexus Home”).**

| Element | Ustalenie |
|---|---|
| Trasa (jedyna dla logowania i rejestracji z witryny) | `GET {home}/api/home/v1/auth/login` (`docs/architecture/home.md`, rozdział „Interfejsy”); rejestracja to ta sama trasa z `screen=register` |
| `{home}` | adres Nexus Home etapu z `urls.<etap>.json` (`docs/architecture/overview.md`, rozdział „Adresy (decyzja właściciela nr 1, rozstrzygnięcie wiążące 18)”): w wariancie poddomen `https://home.danaco-nexus.pl`, w wariancie ścieżek `danaco-nexus.pl` (API składnika pod hostem głównym z prefiksem `/api/home/v1/`) |
| Nazwy parametrów | angielskie, jak w API i w `signup_context`: `screen`, `plan`, `app`, `tier`, `source`, `return_to`. Witryna **nie używa** nazw `aplikacja`, `zrodlo`, `powrot` ani adresów ekranów `/zaloguj*` |
| Przejście do rejestracji | `screen=register` — BFF dodaje `prompt=create` i parametr `nexus_signup` do `/oauth/authorize` — dostawca otwiera ekran `/zaloguj?interakcja=<id>` z krokiem `register` |

Parametry (lista dozwolona; inne parametry BFF ignoruje, wartości spoza reguł zastępuje brakiem bez błędu dla klienta; walidacja autorytatywna — `docs/architecture/home.md`, rozdział „Parametry z witryny i walidacja `return_to`”):

| Parametr | Wartości | Kiedy witryna go wysyła |
|---|---|---|
| `screen` | `login` (domyślnie, pomijany) \| `register` | `register` na każdym przycisku „Załóż konto” i „Wybierz Premium” |
| `plan` | `free` \| `premium` | przy `screen=register` |
| `app` | `id` z rejestru aplikacji (`rodzaj` `free` albo `premium`) | na stronach `/apps/<id>` i `/premium/<id>` |
| `tier` | kod planu `premium.plany[].kod` z `cennik.json` (= `nexus_tier`) | tylko przy `plan=premium` |
| `source` | `^witryna-[a-z0-9-]{1,72}$` (≤ 80 znaków) | zawsze przy `screen=register`: `witryna-<adres strony bez ukośników, z myślnikami>` (na przykład `witryna-aplikacje-mail`, `witryna-cennik`) |
| `return_to` | ścieżka względna Nexus Home albo `url` aplikacji z rejestru | „Zaloguj się” — brak; „Załóż konto” na `/apps/<id>` — `url` aplikacji `<id>`; przy `plan=premium` — brak, bo BFF po powrocie kieruje na ofertę `{home}/premium?tier=<tier>&from=website:<strona>` (`docs/adr/0014-pricing-and-funnel.md`, rozdział „Strony cennika i oferty”) |

| Przycisk | Odsyłacz | Kto obsługuje |
|---|---|---|
| „Zaloguj się” (pasek) | `{home}/api/home/v1/auth/login` | `docs/architecture/home.md` |
| „Załóż konto” (pasek, strona główna) | `…/auth/login?screen=register&plan=free&source=witryna-<strona>` | `docs/architecture/home.md` — `docs/architecture/identity.md` (`prompt=create`) |
| „Załóż konto” na `/apps/<id>` | `…&plan=free&app=<id>&source=witryna-aplikacje-<id>&return_to=<url aplikacji <id>>` | jak wyżej |
| „Wybierz Premium” (`/cennik`, `/premium`, `/premium/<id>`) | `…&plan=premium&tier=<kod>&source=witryna-<strona>` (na `/premium/<id>` także `app=<id>`) | jak wyżej + oferta Nexus Home `{home}/premium`, z której zakup prowadzi Checkout `nexus-billing` |
| „Otwórz <aplikacja>” | `url` z rejestru aplikacji | aplikacja (jej BFF loguje przez `prompt=none`) |

Łańcuch po stronie dostawców:

1. `GET {home}/api/home/v1/auth/login` zapisuje `screen`, `plan`, `app`, `tier`, `source`, `return_to` w stanie logowania Valkey `home:login:<state>`; przy `screen=register` przekierowuje na `<wystawca>/oauth/authorize?…&prompt=create&nexus_signup=<{plan, app, tier, source}>` (`docs/architecture/home.md`, rozdział „Parametry z witryny i walidacja `return_to`”).
2. `nexus-identity` obsługuje `prompt=create`, zapisuje `nexus_signup` w interakcji i otwiera ekran `/zaloguj?interakcja=<id>` z krokiem `register` (`docs/architecture/identity.md`, rozdział „Trasy OIDC/OAuth (bez prefiksu `/api`, port publiczny 9210)”).
3. Ekran rejestracji (`nexus-home/nexus-home-app/apps/home-login`) wysyła `POST /api/identity/v1/registrations` bez danych atrybucji; `nexus-identity` przenosi `nexus_signup` interakcji do `signup_context = {plan, app, tier, source}` — **te same klucze** co parametry trasy.
4. `signup_context` trafia do `data` zdarzenia `identity.account.created` (`docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”); `nexus-billing` liczy z niego atrybucję lejka (taksonomia `source` — `docs/adr/0014-pricing-and-funnel.md`).
5. Po `GET {home}/api/home/v1/auth/callback` Nexus Home kieruje: `plan=premium` — `{home}/premium?tier=<tier>&from=website:<source bez prefiksu witryna->`, `app` — `url` aplikacji z rejestru, inaczej `return_to` po walidacji albo panel.

Kryterium potwierdzenia: test Playwright z kroku „Wezwania do działania” (plan wykonawczy witryny) i plik `contracts/oczekiwania/home-rejestracja.json` (format `docs/architecture/platform.md` część W, rozdział „Testy kontraktowe między składnikami”), odtwarzany przez `nexus-wydania ekosystem oczekiwania` na przedsionku ekosystemu:

```json
{
  "dostawca": "home",
  "kontrakt": "home.auth-login",
  "wersja_kontraktu": ">=1.0.0,<2.0.0",
  "przypadki": [
    { "nazwa": "rejestracja-free-z-aplikacji",
      "zadanie": "GET {home}/api/home/v1/auth/login?screen=register&plan=free&app=mail&source=witryna-aplikacje-mail&return_to={url:mail}",
      "oczekiwane": { "status": 302, "location_zawiera": ["/oauth/authorize", "prompt=create"] } },
    { "nazwa": "rejestracja-premium",
      "zadanie": "GET {home}/api/home/v1/auth/login?screen=register&plan=premium&tier={tier:pierwszy}&source=witryna-cennik",
      "oczekiwane": { "status": 302, "location_zawiera": ["/oauth/authorize", "prompt=create"] } },
    { "nazwa": "logowanie",
      "zadanie": "GET {home}/api/home/v1/auth/login",
      "oczekiwane": { "status": 302, "location_zawiera": ["/oauth/authorize"], "location_nie_zawiera": ["prompt=create"] } },
    { "nazwa": "obcy-return_to",
      "zadanie": "GET {home}/api/home/v1/auth/login?return_to=https://example.com",
      "oczekiwane": { "status": 302, "stan_logowania_bez": ["return_to"] } }
  ]
}
```

Witryna nie wykrywa stanu zalogowania (bez ciasteczek i bez zapytań między pochodzeniami).

**Adresy w dwóch budowach.** Adresy witryny, Nexus Home i aplikacji witryna bierze z `wejscia/urls.<etap>.json` (rozdział „Pozostałe pliki danych” — jedyne miejsce zmiany wariantu adresów); `adresy.<srodowisko>.json` wskazuje tylko etap i trzyma adresy spoza rejestru. Hosty według konwencji środowisk (rozstrzygnięcie „Środowiska”, `docs/architecture/platform.md`, część E, rozdział „Konwencja środowisk”): przedsionek ekosystemu ma przyrostek hosta `test` (`test.danaco-nexus.pl`, w wariancie poddomen `home.test.` i `<id>.test.danaco-nexus.pl`), przedsionek repozytorium — `<id>.przedsionek.danaco-nexus.pl`.

| Klucz (źródło) | Budowa `strona-produkcja` | Budowa `strona-przedsionek` |
|---|---|---|
| `etap` (`adresy.*.json`) | `production` | `preview` |
| `witryna` (`urls.<etap>.json`) | `danaco-nexus.pl` | `https://test.danaco-nexus.pl` |
| `home` (`urls.<etap>.json`) — poddomeny / ścieżki | `https://home.danaco-nexus.pl` / `danaco-nexus.pl/home` | `https://home.test.danaco-nexus.pl` / `https://test.danaco-nexus.pl/home` |
| trasa wezwań (liczona: host API Home + `/api/home/v1/auth/login`) — poddomeny / ścieżki | `https://home.danaco-nexus.pl/api/home/v1/auth/login` / `danaco-nexus.pl/api/home/v1/auth/login` | `https://home.test.danaco-nexus.pl/api/home/v1/auth/login` / `https://test.danaco-nexus.pl/api/home/v1/auth/login` |
| `aplikacje` (`urls.<etap>.json` + `wejscia/rejestr-aplikacji.json`) | `https://<id>.danaco-nexus.pl/` / `danaco-nexus.pl/<id>/` | `https://<id>.test.danaco-nexus.pl/` / `https://test.danaco-nexus.pl/<id>/` |
| `kontakt` (`adresy.*.json`) | `/api/platform/v1/support/kontakt` (to samo pochodzenie, rozdział „Formularz kontaktowy — moduł `support` (styk z rozwiązaniem „Wsparcie i eksploatacja”)”) | jak wyżej |

Wariant `strona-przedsionek` podaje ten sam katalog na dwóch hostach: przedsionek ekosystemu `test.danaco-nexus.pl` i przedsionek repozytorium `website.przedsionek.danaco-nexus.pl` (rozdział „Ścieżka”). Na obu wezwania prowadzą do Nexus Home **przedsionka ekosystemu** (`etap` `preview`) — przedsionek repozytorium witryny nie ma własnego Nexus Home ani wystawcy, a `identity.przedsionek.danaco-nexus.pl` (`docs/architecture/platform.md`, część E, rozdział „Konwencja środowisk”) służy tylko testom `nexus-identity`. Adres kanoniczny w tym wariancie wskazuje `test.danaco-nexus.pl`; oba hosty mają `X-Robots-Tag: noindex`, więc nie powstaje duplikat w indeksie.

### 7.2 System projektowy (`nexus-design`)

| Element | Kontrakt (ustala `docs/architecture/design.md`) | Użycie w witrynie |
|---|---|---|
| Tokeny | `@nexus/design-tokens` — `css/tokens.css` (`--nx-*`, `:root` + `[data-theme]` + `prefers-color-scheme`), motywy `light`, `dark` (`amoled` witryna nie oferuje) | zastępuje `src/style/tokens.css`; klucz motywu w `localStorage` `nexus-theme` (jak dziś) |
| Kroje | `@nexus/design-fonts` — `woff2/*.woff2`, `fonts.css` | zastępuje `public/kroje/*` |
| Ikony interfejsu | `@nexus/design-icons` — `svg/*.svg`, `sprite.svg` | ikony w kartach funkcji (`produkty.json` `funkcje[].ikona` = nazwa z `icons.json`) |
| Znaki | `@nexus/design-brand` — znaki Nexus, Nexus Home, Nexus Premium, 10 aplikacji, 9 usług | karty, nagłówki stron aplikacji, obrazy OG; zastępuje `public/marka/*` |
| Komponenty | `@nexus/design-styles` — CSS komponentów niezależny od biblioteki (`dist/*.css`) | witryna składa przyciski, karty i znaczniki w `.astro` z klasami `@nexus/design-styles`; **bez** `@nexus/design-react`, `@nexus/design-lit` i bez integracji React w Astro (zero JS komponentów). Powłoka `@nexus/design-shell` **nie jest używana** (strony statyczne bez kontekstu konta) |
| Instalacja | `.npmrc` `@nexus:registry=http://<adres rejestru npm>/` (`docs/architecture/design.md`, rozdział „Rejestr pakietów npm”); `pnpm install --offline --frozen-lockfile` z magazynu zasilonego z tego rejestru | budowa bez sieci zewnętrznej |
| Wersja | wspólna wersja wszystkich pakietów (`docs/architecture/design.md`, decyzja „Wspólna wersja wszystkich pakietów `nexus-design`”), przypięta dokładnie w `package.json`; numer trafia do `manifest.json` artefaktu | krok „Wykonanie migracji witryny na wersji przedpremierowej nexus-design” — wersja przedpremierowa `0.y.z` po kroku „@nexus/design-styles + @nexus/design-react”; przepięcie na `1.0.0` (po kroku „Wydanie 1.0.0”) w kroku „Kontrola pełna” |

Wersja przedpremierowa (plan wykonawczy `overview` (poza repozytorium), decyzja 17): witryna jest na ścieżce krytycznej, a `nexus-design` 1.0.0 powstaje dopiero w dniu 61,5 harmonogramu. Krok „Wykonanie migracji witryny na wersji przedpremierowej nexus-design” korzysta więc z wersji `0.y.z` opublikowanej w rejestrze npm po kroku „@nexus/design-styles + @nexus/design-react” (tokeny, kroje, ikony, znaki i style komponentów już stabilne co do nazw klas). Zmiany wersji `0.y` mogą łamać zgodność — każde podbicie to osobny krok witryny z pełną kontrolą jakości z rozdziału „Kontrola jakości budowy (blokuje powstanie wersji; `wydania/zbuduj.sh` i CI)” i kontrolą z rozdziału „Kontrola wersji” (axe i kontrast w obu motywach, zrzuty `/`, `/cennik`). Krok „Wykonanie migracji witryny na wersji przedpremierowej nexus-design” jest wykonaniem kroku „Migracja witryny” planu `nexus-design` w repozytorium witryny: kryteria obu kroków sprawdza się razem, a nakład liczy się raz, w kroku „Migracja witryny” planu `nexus-design` (rozstrzygnięcie „Nakład liczony raz”).

### 7.3 Dane planu (`nexus-billing`)

Wyłącznie odczyt pliku `catalog/cennik.json` z artefaktu `nexus-billing` przy budowie (rozdział „Rola `cennik.json`”); `GET /api/billing/v1/catalog` tylko w teście dymnym przedsionka ekosystemu. Witryna nie zna Stripe, nie tworzy sesji płatności i nie ma żadnych kluczy.

### 7.4 Formularz kontaktowy — moduł `support` (styk z rozwiązaniem „Wsparcie i eksploatacja”)

| Element | Kontrakt |
|---|---|
| Wywołanie | `POST /api/platform/v1/support/kontakt` na tym samym pochodzeniu — proces `danaco-nexus-platform-support` modułu `support` w `nexus-platform` (127.0.0.1:<port>; `docs/adr/0015-support-and-operations.md`, decyzje „Trasy według rozstrzygnięcia wiążącego „Prefiks tras”” i „Publiczne trasy wsparcia obsługuje osobny proces `danaco-nexus-platform-support`”, rozdział „API publiczne (`danaco-nexus-platform-support`, 9222)”); fragment Caddy hosta wspólnego `danaco-nexus.pl` stoi przed `website`. Do czasu powstania modułu Caddy kieruje tę ścieżkę do dzisiejszego `POST /api/portal/kontakt` aplikacji Nexus AI (reguła przejściowa migracja z Nexusa 1.0 – poza planem 2.0) |
| Nagłówki | `Content-Type: application/json`, `X-Nexus-Request: 1` (dzisiejszy `konta.sprawdz_naglowek`) |
| Ciało | `{ "name": ≤ 120, "email": adres, "subject": ≤ 200, "message": 10–5000, "strona": "" (pole-pułapka), "aplikacja": id \| null, "zrodlo": adres strony }` |
| Odpowiedzi | `201 {"ok": true}`; `422` i `429` (`zbyt-wiele-zadan`) jako `application/problem+json` z `request_id` (`docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”); `403` bez nagłówka |
| Interfejs | walidacja po stronie przeglądarki, komunikaty po polsku, stany wysyłania, sukcesu i błędu; formularz działa klawiaturą |
| Kontrola | `narzedzia/kontrola/formularz.mjs` (dziś 16/16 warunków) rozszerzony o `aplikacja` i problem+json |

### 7.5 Centrum pomocy — miejsce i kontrakt treści (rozwiązanie „Wsparcie i eksploatacja”)

Witryna daje miejsce (`/help`, `/wiedza`, `/blog`) i render; treść, redakcję i panel prowadzi moduł `help` w `nexus-platform` (`docs/adr/0015-support-and-operations.md`). Kontrakt eksportu `wersja: 2` (rozszerzenie dzisiejszego `wersja: 1`):

```json
{
  "wersja": 2,
  "wygenerowano": "2026-10-03T12:00:00Z",
  "pozycje": [
    {
      "id": "uuid", "rodzaj": "pomoc|wiedza|blog|strona",
      "aplikacja": "mail|…|konto|platnosci|null", "slug": "a-z0-9-",
      "tytul": "…", "zajawka": "…", "tresc_md": "…",
      "znaczniki": ["…"], "autor": null,
      "seo": { "tytul": "…", "opis": "…", "obraz_og": "/…|https://…" },
      "opublikowano": "RFC 3339", "zmieniono": "RFC 3339",
      "powiazane": ["uuid"],
      "dawne_adresy": ["/portal/dokumentacja/<adres>"]
    }
  ]
}
```

Reguły: tylko opublikowane pozycje; `id` wpisów bloga bez zmian względem dzisiejszych (ciągłość Atom); `dawne_adresy` — dawne adresy pozycji (dla treści z portalu wypełnia adapter `wersja: 1` — `wersja: 2`; zmiana `slug` w rozwiązaniu „Wsparcie i eksploatacja” dopisuje poprzedni adres), źródło kolumny `poprzednie` w `adresy-witryny.json` (rozdział „Adresy nowe i jedna mapa 301 (styk z poza planem 2.0)”); `zmieniono` = zmiana treści (dzisiejsze `lastmod`); budowa odrzuca plik niezgodny ze schematem. Dostarczenie: eksport modułu `help` (`docs/adr/0015-support-and-operations.md`); `narzedzia/pobierz-tresci.sh` zapisuje go do `wejscia/tresci.json`. Przebudowa po publikacji: moduł `help` publikuje zdarzenie publikacji treści (nazwa i kształt — `docs/adr/0015-support-and-operations.md`), `nexus-platform` uruchamia budowę witryny i promocję według `docs/architecture/platform.md` część W (ścieżka szybka tylko dla zmian treści — sprawa „Przebudowa witryny po publikacji artykułu pomocy”). Wyszukiwarka `/help`: indeks statyczny po stronie przeglądarki, budowany z eksportu; narzędzie do wyboru z dziedziny `web` programów serwera w kroku „Pomoc, wiedza, blog, strony treści”.

### 7.6 Pobieranie aplikacji

`wejscia/pobieranie.json` z manifestu wydań klientów (`docs/adr/0009-mobile-and-desktop-clients.md`, `nexus-platform`, serwer aktualizacji Nexus One): `[{ "aplikacja": "one", "platforma": "windows|linux|android|…", "format": "msi|deb|rpm|tar.xz|apk|…", "wersja": "…", "adres": "https://…", "sha256": "…", "rozmiar": bajty, "wymagania": "…" }]`. Strona `/download` pokazuje sumę SHA-256 i rozmiar. Pliki instalacyjne nie są częścią witryny.

### 7.7 Zdarzenia

Witryna nie publikuje zdarzeń (jest statyczna). Promocję wersji ogłasza platforma (`platform.release.promoted`, `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”). Witryna nie ma zakresów OIDC.

## 8. SEO i wydajność

| Obszar | Ustalenie |
|---|---|
| Język | witryna wyłącznie po polsku: `<html lang="pl">`, `inLanguage: pl-PL`, **bez `hreflang`** (decyzja „Witryna jednojęzyczna (pl), bez `hreflang`”). Wersja angielska tylko decyzją właściciela (sprawa „Wersja angielska witryny”); wtedy prefiks `/en/`, pary `hreflang` `pl`/`en` + `x-default` — `/`, osobne mapy w indeksie map |
| Metadane | każda strona: `<title>` ≤ 60 znaków bez podwójnej nazwy marki (łatka 0010), `description` 70–160, kanoniczny bez ukośnika i `.html`, OG (`og:title`, `og:description`, `og:image` 1200×630 z opisem, `og:locale pl_PL`), `twitter:card summary_large_image`; obraz OG na aplikację z jej znakiem (generowany przy budowie) |
| Dane strukturalne | graf na stronę (`src/lib/seo.js: graf`): `Organization` (jedna encja spółki, łatka 0005) i `WebSite` wszędzie; typy stron według tabeli z rozdziału „Mapa stron (pełna)”; `FAQPage` tylko z pytań widocznych na stronie (audyt 04, 5.4); `Offer` z `cennik.json`; Free jako `offers.price: 0` |
| Mapa witryny | `sitemap.xml` ze wszystkich stron mapy (bez `/404`), `lastmod` tylko przy zmianie treści; adres w `robots.txt` |
| `robots.txt` | z decyzji D2 SEO (łatka 0006): roboty blokowane i grupy imienne; brak ścieżek aplikacji (witryna ich nie ma) |
| Treść bez JavaScriptu | całość treści w HTML z budowy (audyt 04, 5.2 — dzisiejszy problem portalu znika z założenia) |
| Wydajność | JS tylko jako pliki (`assetsInlineLimit: 0`, gotowe pod CSP); najwyżej dwa tła WebGL na stronę (rozstrzygnięcie o tłach WebGL z `05-witryna-spojnosc`); media: pętle ≤ 2 MB, filmy po kliknięciu ≤ 15 MB, plakaty ≤ 150 kB (rozstrzygnięcie o rozmiarach mediów), poza wersjami w katalogu mediów `<korzeń projektu>/build/workspace/media/witryna` z manifestem sum |
| Po promocji | IndexNow i zgłoszenie mapy w Search Console — operacje witryny (rozdział „Operacje SEO — właściciel: `nexus-website`”), uruchamiane przez potok po promocji publicznej |

### 8.1 Operacje SEO — właściciel: `nexus-website`

Jeden właściciel jednostki agregatów SEO: **`nexus-website`**, jedna nazwa jednostki: **`danaco-nexus-website-seo-agregaty`** (`.service` + `.timer`), jedno konto: **`nexus-website`**. Potwierdzenie w `docs/architecture/platform.md` część E: wiersz `witryna` tabeli z rozdziału „Tabela docelowa: 26 składników” (jednostki `website-seo-agregaty/.timer` i `website-seo-zgloszenie`, konto `nexus-website`) i tabela przejścia (`<ścieżka środowiska>` — `nexus-website`); nazwa zgodna z konwencją `danaco-nexus-<id>[-<rola>]` (rozstrzygnięcie „Środowiska”) przy `id` = `website` i roli `seo-agregaty`. Dzisiejsza nazwa `danaco-nexus-seo-agregaty` (konto `caddy`) jest stanem wyjściowym: krok „Porządek (NISKI ×3)” planu `nexus-platform` przenosi ją tymczasowo do `<katalog narzędzi serwera>` (naprawa audytu, NISKI), a krok „Operacje SEO w nexus-website” ją usuwa i uruchamia jednostkę docelową. Platforma odpowiada wyłącznie za **naprawę** audytu (przeniesienie z drzewa roboczego), nie za kod — bez sprzeczności z decyzją „Operacje SEO należą do `nexus-website`”. Dane (dzienniki ruchu witryny, mapa witryny, lista adresów do IndexNow) i decyzje (co zgłaszać) należą do witryny, platforma daje mechanizm jednostek.

| Element | Ustalenie |
|---|---|
| Kod | `nexus-website/tools/seo/{agregaty_dziennika.py,indexnow.py,gsc_konto_uslugi.py}` (przeniesione z `nexus-ai/deploy/seo/`, z testami `tests/test_agregaty_dziennika.py`); w artefakcie `pliki/operacje/seo/` |
| Jednostki (tylko produkcja publiczna; w środowiskach `test` i `przedsionek` nie powstają) | `website-seo-agregaty` + `.timer` (dziennie), `website-seo-zgloszenie` (`oneshot`: IndexNow dla adresów zmienionych względem poprzedniej wersji publicznej + ponowne zgłoszenie `sitemap.xml` w Search Console); wpis w polu `jednostki` rekordu `website` rejestru `skladniki.json` (rozdział „Wpis witryny w rejestrze składników `nexus-platform/uslugi/skladniki.json`”), render szablonem `nexus-platform`; `ExecStart` wskazuje `<katalog środowisk>/production/nexus-home/app/operacje/seo/…` (`biezaca` — `pliki/` wersji z rejestru, `docs/architecture/overview.md`; miejsce dozwolone, naprawa audytu NISKI „SEO”) |
| Konto | `nexus-website` (konto produkcji według `docs/architecture/platform.md`, część E, rozdział „Konwencja środowisk”; jedynym procesem konta są jednostki SEO); odczyt dzienników Caddy przez ACL tylko do odczytu na katalogu dzienników (ustawia `docs/architecture/platform.md` część E); sekrety (klucz IndexNow, konto usługi GSC) przez `LoadCredential` z magazynu sekretów `docs/architecture/platform.md` część E |
| Wyzwalacz zgłoszenia | krok promocji publicznej `docs/architecture/platform.md`, część W (rozdział „Promocja do produkcji publicznej”) po przełączeniu, gdy wersja `website` w zamku zmieniła się (`platform.ecosystem.promoted` z `website` w `changed_components`, `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”): `systemctl start website-seo-zgloszenie`; porażka nie cofa promocji, tylko daje powiadomienie |
| Wyniki | agregaty do `<katalog środowisk>/production/nexus-home/data/seo/` (katalog środowiska składnika, `docs/architecture/platform.md`, część E, rozdział „Konwencja środowisk”) |

## 9. Kryteria jakości jako progi maszynowe

### 9.1 Kontrola jakości budowy (blokuje powstanie wersji; `wydania/zbuduj.sh` i CI)

| Warunek | Narzędzie | Próg |
|---|---|---|
| `schemat-danych` | walidacja JSON Schema: `produkty.json` (`produkty.schema.json` witryny), `wejscia/cennik.json` (`cennik.schema.json` **z artefaktu billing**), `wejscia/tresci.json`, `wejscia/pobieranie.json`, `wejscia/rejestr-aplikacji.json` (`rejestr-aplikacji.schema.json` z `nexus-platform`) | 0 błędów |
| `rejestr-zgodny` | `narzedzia/kontrola/rejestr.mjs` | zbiór `id` w `produkty.json` = zbiór w rejestrze aplikacji; 1 `fundament`, 10 `free`, 9 `premium` |
| `ceny-zgodne` | `narzedzia/kontrola/ceny.mjs` (wzorzec łatki 0004) | (1) `wejscia/cennik.json` pochodzi z artefaktu billing: suma pliku = suma w `manifest.json` billing wersji z kanału `wewnetrzna`, `inputs.cennik.component == "billing"` (przy `zastepczy` warunek nie przechodzi na `main`, przechodzi z ostrzeżeniem na gałęzi kroku); (2) każda kwota na stronach (`/cennik`, `/premium*`, `/apps/*`, pytania) i w `Offer` JSON-LD jest wartością wyliczoną z `wejscia/cennik.json` — 0 liczb z „zł” spoza zbioru; (3) każdy plan `sellable: true`, `internal: false` ma wiersz na `/cennik`, plan `internal: true` nie występuje w HTML. Zgodność z wersją billing przypiętą w zamku sprawdza budowa główna (`website-cennik-zgodny`, rozdział „Rola `cennik.json`”) |
| `trasy-zarezerwowane` | `narzedzia/kontrola/trasy.mjs` | 0 plików w obu wariantach `dist` pod ścieżkami z `wejscia/trasy-zarezerwowane.json` (rozdział „Prefiksy adresów i podział hosta”: `/.well-known/`, `/oauth/`, `/zaloguj`, `/api/`, `/s/`, `/download/`, `/m/`, `/c/`, `/assets/`, `/home`, 19 identyfikatorów `/<id>`, …) z uwzględnieniem dopasowania (`/mail` i `/mail/*`, `/mail.html`); plik wejściowy musi zawierać wiersze dla wszystkich 20 identyfikatorów z rejestru aplikacji (brak wiersza — błąd) |
| `parametry-wezwan` | `narzedzia/kontrola/wezwania.mjs` | każdy odsyłacz do trasy wezwań (`…/api/home/v1/auth/login`) ma wyłącznie parametry z listy 7.1 (`screen`, `plan`, `app`, `tier`, `source`, `return_to`) i poprawne wartości (`app` ∈ rejestr, `tier` ∈ `cennik.json` i tylko przy `plan=premium`, `source` według wzorca, `return_to` ∈ rejestr lub ścieżka względna Home); 0 odsyłaczy do `/zaloguj*` i `auth/login?screen=register`; 0 parametrów `aplikacja`, `zrodlo`, `powrot` |
| `adresy-pokryte` | `narzedzia/kontrola/adresy.mjs` | każda pozycja eksportu z `dawne_adresy` i każda strona stała z dawnym adresem ma wpis w `adresy-witryny.json`; 0 duplikatów `poprzednie` |
| `html` | vnu (`--errors-only`) na wszystkich `*.html` | 0 błędów (dziś raport z `|| true` — zmiana na blokadę) |
| `odnosniki` | `narzedzia/kontrola/odnosniki.mjs` | 0 martwych odnośników wewnętrznych i kotwic; każdy adres z `sitemap.xml` istnieje |
| `odnosniki-zewnetrzne` | sprawdzarka odnośników z dziedziny `web` z listą wyjątków w repozytorium | 0 błędów poza wyjątkami |
| `free-bez-ai` | `narzedzia/kontrola/free-bez-ai.mjs` | na `/`, `/nexus-home`, `/apps/**` poza elementami `[data-premium]`: 0 wystąpień słów z listy (`AI`, `asystent`, `agent`, `model językowy`, `sztuczna inteligencja`) |
| `stopka-bez-adresu` | `narzedzia/kontrola/stopka.mjs` | element `footer` każdej strony nie zawiera `sprzedawca.adresSiedziby` ani wzorca kodu pocztowego `\b\d{2}-\d{3}\b`; zawiera KRS, NIP, REGON |
| `jezyk` | `languagetool_witryny.py`, `jezyk_witryny.py` (z `deploy/seo`) | 0 zgłoszeń poza plikami wyjątków |
| `bez-zastepczych` | wyszukanie w HTML | 0 wystąpień „lorem”, „TODO”, „Tekst tutaj”, nazw plików i identyfikatorów technicznych w treści |
| `dwie-budowy` | `diff` `strona-przedsionek/` — `strona-produkcja/` | różnice wyłącznie w wartościach z `adresy.*.json` |
| sekrety, zależności | `gitleaks`, `osv-scanner` na `pnpm-lock.yaml` (wspólna kontrola jakości rozwiązania „Potok repozytoriów i wydań”) | 0 znalezisk |

### 9.2 Kontrola wersji (blokuje promocję do produkcji wewnętrznej; `wydania/kontrola.sh` z kodem wyjścia ≠ 0 przy przekroczeniu)

| Warunek | Zakres | Próg |
|---|---|---|
| Lighthouse telefon | strony: `/`, `/nexus-home`, `/apps`, 2 strony aplikacji, `/premium`, `/premium/agent`, `/cennik`, `/help`, artykuł pomocy, `/download`, `/contact`, `/regulamin`; mediana z 3 przebiegów | wszystkie kategorie = 100 (próg wspólnej kontroli jakości `docs/architecture/platform.md` część W, kontrola 22: każda kategoria < 1,00 = błąd; stan dziś 99–100); LCP ≤ 2,0 s; CLS ≤ 0,02; TBT ≤ 150 ms |
| Lighthouse komputer | te same strony, `--preset=desktop` | wszystkie kategorie ≥ 98; LCP ≤ 1,0 s |
| Waga | każda strona, pierwsze wczytanie bez mediów po kliknięciu | HTML+CSS+JS skompresowane ≤ 350 kB; JS ≤ 150 kB |
| WCAG 2.2 A i AA — axe-core | wszystkie strony stałe + po jednej z każdego rodzaju treści × motyw ciemny i jasny × 1440 i 390 px | 0 naruszeń |
| pa11y (WCAG2AA) | jak wyżej | 0 błędów; ostrzeżenia w raporcie |
| Kontrast na pikselach (`kontrast.mjs`) | elementy nad tłami i mediami | tekst ≥ 4,5:1 (duży ≥ 3:1), elementy interfejsu ≥ 3:1 |
| WCAG 2.2 — warunki dodatkowe (Playwright, `narzedzia/kontrola/klawiatura.mjs`) | wszystkie strony stałe | odsyłacz „Przejdź do treści” pierwszy w kolejności; każdy element aktywny osiągalny klawiszem Tab z widocznym fokusem niezasłoniętym przez pasek (2.4.11); cele dotyku ≥ 24×24 px (2.5.8); „Pomoc” i „Kontakt” w tym samym miejscu na każdej stronie (3.2.6); `prefers-reduced-motion` i przełącznik zatrzymują animacje (2.2.2) |
| Przewijanie w poziomie (`przelew.mjs`) | 320, 360, 390 px | 0 stron z przewijaniem |
| Formularz (`formularz.mjs`) | `/contact` z podstawionym API | 100% warunków |

## 10. Wydania

### 10.1 Ścieżka

`nexus-website` (PR — `main`, CI) — **przedsionek repozytorium** `https://website.przedsionek.danaco-nexus.pl` (wariant `strona-przedsionek/`, podgląd za hasłem przedsionka, `X-Robots-Tag: noindex`) — **produkcja wewnętrzna** (rejestr artefaktów `docs/architecture/platform.md` część W) — przypięcie wersji w `components.lock.json` (zamek ekosystemu) — **przedsionek ekosystemu** `test.danaco-nexus.pl` (`noindex`) — **porównanie treści 1:1 i akceptacja właściciela** (rozdział „Porównanie treści 1:1 i akceptacja właściciela (krok obowiązkowy)”; tylko przy zmianie widocznej dla klienta) — **produkcja końcowa publiczna** `danaco-nexus.pl`.

**Hosty przedsionków (decyzja „Hosty: przedsionek repozytorium, przedsionek ekosystemu, produkcja”).** Konwencja: rozstrzygnięcie „Środowiska” (host przedsionka składnika `<id>.przedsionek.danaco-nexus.pl`), `docs/architecture/platform.md`, część E, rozdział „Konwencja środowisk” (przyrostek `przedsionek` = przedsionek repozytorium, przyrostek `test` = przedsionek ekosystemu) i część W, rozdział „Przedsionek repozytorium”. Dla witryny:

| Środowisko (`--srodowisko`) | Host | Podawany katalog | Wezwania prowadzą do |
|---|---|---|---|
| przedsionek repozytorium (`przedsionek`) | `website.przedsionek.danaco-nexus.pl` | `strona-przedsionek/` | Nexus Home przedsionka ekosystemu (rozdział „Logowanie i rejestracja (`nexus-identity`, Nexus Home)”) |
| przedsionek ekosystemu (`test`) | `test.danaco-nexus.pl` (host wspólny z OIDC przedsionka i `/zaloguj` `nexus-home`) | `strona-przedsionek/` | jak wyżej |
| produkcja publiczna (`produkcja`) | `danaco-nexus.pl` (host wspólny z `nexus-identity` i `/zaloguj` `nexus-home`) | `strona-produkcja/` | Nexus Home produkcji |

Hosty `home.test.danaco-nexus.pl` i `<id>.test.danaco-nexus.pl` należą do przedsionka ekosystemu tylko w wariancie poddomen; w wariancie ścieżek wszystko jest pod `test.danaco-nexus.pl`. Rekord DNS przedsionków repozytoriów: rekord wieloznaczny A/AAAA + certyfikat na nazwę HTTP-01 (krok „Przedsionek repozytorium (środowisko przedsionek)” planu `nexus-platform`, sprawa „Rekord DNS przedsionków repozytoriów”); do tego czasu wariant zastępczy ścieżkowy `test.danaco-nexus.pl/przedsionek/website/` (witryna budowana z `base: '/przedsionek/website'` tylko w tym wariancie; kontrola jakości `dwie-budowy` porównuje wtedy z pominięciem prefiksu).

### 10.2 Kontrakt artefaktu — zgodny z manifestem `docs/architecture/platform.md`, część W, rozdział „Format artefaktu”

Witryna jest składnikiem rodzaju `web` i nie ma własnego formatu artefaktu: oddaje `artefakt.tar.zst`, `manifest.json`, `sbom.cdx.json`, `raport-kontroli.json`, podpis i `SHA256SUMS` dokładnie jak każdy składnik; w rejestrze stoi w `<katalog wydań>/apps/home/versions/<wersja>/`, wersja z **8** znakami skrótu (`docs/architecture/platform.md`, część W, rozdział „Wersja”). Zawartość archiwum (`pliki/` po rozpakowaniu):

| Ścieżka w `pliki/` | Zawartość |
|---|---|
| `strona-produkcja/` | pliki WWW z `adresy.produkcja.json` |
| `strona-przedsionek/` | pliki WWW z `adresy.przedsionek.json` (ten sam commit i te same wejścia; kontrola jakości `dwie-budowy`) |
| `adresy-witryny.json` | adresy i dawne adresy (rozdział „Adresy nowe i jedna mapa 301 (styk z poza planem 2.0)”) — wejście generatora 301 (migracja z Nexusa 1.0 – poza planem 2.0) |
| `zrodla/` | `cennik.json`, `rejestr-aplikacji.json`, `urls.production.json`, `urls.preview.json`, `trasy-zarezerwowane.json`, `tresci.json`, `pobieranie.json`, `problemy.json`, `narzedzia-agenta.json` użyte w budowie |
| `kontrola/` | `podsumowanie.json` z wynikami 9.1 i 9.2 (raporty Lighthouse, axe, vnu) |
| `operacje/seo/` | skrypty operacji SEO (rozdział „Operacje SEO — właściciel: `nexus-website`”) |
| `media.json` | lista plików z katalogu mediów `<korzeń projektu>/build/workspace/media/witryna` z sumami SHA-256 (media poza wersjami); przyjęcie odmawia, gdy plik z listy nie istnieje albo ma inną sumę |

Artefakt **nie zawiera** konfiguracji Caddy: manifest nie ma pola `caddy_fragment` (`docs/architecture/platform.md`, część W, rozdział „Format artefaktu”), a reguły podawania witryny są wpisem w rejestrze składników (rozdział „Wpis witryny w rejestrze składników `nexus-platform/uslugi/skladniki.json`”).

`nexus-release.toml` witryny:

```toml
id = "website"
component = "witryna"
kinds = ["web"]
profiles = ["node", "static"]

[build]
command = "pnpm install --offline --frozen-lockfile && narzedzia/pobierz-wejscia.sh && pnpm run buduj:oba"
include = ["dist/strona-produkcja/", "dist/strona-przedsionek/", "dist/adresy-witryny.json", "dist/zrodla/", "dist/kontrola/", "dist/media.json", "operacje/seo/"]

[smoke]
ready = "/"                    # strona główna 200 z HTML
login = false                  # składnik bez logowania; dla rodzaju web: strona główna 200 + skan axe
public_probes = ["/cennik", "/apps", "/help", "/sitemap.xml", "/robots.txt"]

[contracts]
provides = { "website.adresy" = "1.0.0" }
requires = { "billing.catalog" = ">=1.0.0,<2.0.0", "home.auth-login" = ">=1.0.0,<2.0.0", "platform.problemy" = ">=1.0.0,<2.0.0", "platform.trasy-zarezerwowane" = ">=1.0.0,<2.0.0" }

[accessibility]
paths = ["/", "/nexus-home", "/apps", "/apps/mail", "/premium", "/premium/agent", "/cennik", "/help", "/download", "/contact", "/regulamin"]
```

Miejsce montowania i katalog podawany w każdym środowisku nie są w artefakcie: wynikają z wpisu `website` w rejestrze składników (rozdział „Wpis witryny w rejestrze składników `nexus-platform/uslugi/skladniki.json`”).

Pola manifestu (`manifest.json`, `docs/architecture/platform.md`, część W, rozdział „Format artefaktu”), które witryna wypełnia:

| Pole manifestu | Wartość dla witryny |
|---|---|
| `component`, `repository`, `version`, `commit`, `source`, `artifact`, `files_manifest_sha256`, `sbom`, `gate`, `rollback_floor` | jak każdy składnik |
| `kinds` | `["web"]` |
| `runtime` | `{ "python": null, "node": "<wersja z .nvmrc>" }` |
| `migrations` | `[]` |
| `smoke` | z `nexus-release.toml` |
| `web.accessibility_paths` | lista z `[accessibility]` |
| `inputs` | `{ "cennik": {component, version, sha256}, "rejestr-aplikacji": {ecosystem_version, sha256}, "urls": {ecosystem_version, sha256}, "trasy-zarezerwowane": {component: "platform", version, sha256}, "tresci": {sha256, wygenerowano}, "pobieranie": {sha256}, "problemy": {component: "platform", version, sha256} }` — podstawa warunku `website-cennik-zgodny` |
| `content_only` | `true`, gdy wersja różni się od wersji w kanale `produkcja` wyłącznie plikami stron z eksportu treści (`/help/**`, `/wiedza/**`, `/blog/**`, `/pages/**`, mapa i kanały) — liczone przy budowie przez porównanie `files_manifest`; promocja publiczna liczy je ponownie (warunek 11.1) |

### 10.3 Wpis witryny w rejestrze składników `nexus-platform/uslugi/skladniki.json`

Konfiguracja serwera Caddy jest renderowana wyłącznie z rejestru (`docs/architecture/platform.md`, część E, rozdział „Caddy: jedno źródło konfiguracji”: pole `caddy` z kluczami `hosty`, `trasy`, `odrzuc`, `domyslna` — tylko `website`, `pliki` — tylko `cel: plik`, `csp`), a wersja `nexus-platform` z rejestrem jest przypięta w zamku budowy głównej. Wpis witryny wnosi PR do repozytorium `nexus-platform` (kroki „Szkielet architektury informacji” i „Artefakt i promocja przez potok”; właściciel rejestru: część E; przegląd: część W, bo potok podaje katalogi wersji).

```json
{
  "id": "website",
  "skladnik": "witryna",
  "repozytorium": "nexus-home",
  "n": 5,
  "konto": "nexus-website",
  "jednostki": [
    { "nazwa": "danaco-nexus-website-seo-agregaty", "rodzaj": "service+timer", "srodowiska": ["produkcja"], "exec": "operacje/seo/agregaty_dziennika.py", "harmonogram": "daily" },
    { "nazwa": "danaco-nexus-website-seo-zgloszenie", "rodzaj": "service-oneshot", "srodowiska": ["produkcja"], "exec": "operacje/seo/indexnow.py --zmienione-od-poprzedniej-publicznej" }
  ],
  "baza": null,
  "valkey": null,
  "port": null,
  "caddy": {
    "hosty": { "produkcja": "wspolny:danaco-nexus.pl", "test": "wspolny:test.danaco-nexus.pl", "przedsionek": "website.przedsionek.danaco-nexus.pl" },
    "domyslna": true,
    "trasy": [],
    "pliki": {
      "korzen": { "produkcja": "strona-produkcja", "test": "strona-przedsionek", "przedsionek": "strona-przedsionek" },
      "try_files": ["{path}", "{path}.html", "{path}/index.html"],
      "kanoniczny": { "bez_rozszerzenia_html": true, "bez_ukosnika_koncowego": true, "kod": 301 },
      "pamiec_podreczna": [ { "sciezka": "/_astro/*", "naglowek": "public, max-age=31536000, immutable" }, { "sciezka": "*", "naglowek": "public, max-age=300" } ],
      "blad_404": "/404.html",
      "noindex": ["test", "przedsionek"]
    },
    "csp": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; media-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
    "trasy_zarezerwowane": "contracts/trasy-zarezerwowane.json"
  }
}
```

| Pole | Znaczenie dla renderu `docs/architecture/platform.md` część E |
|---|---|
| `domyslna: true` | witryna jest **ostatnim** `handle` bloku hosta wspólnego, bez dopasowania ścieżki; dokładnie jeden składnik z `domyslna` na host — kontrola w `testy/test_caddy.py` |
| kolejność w bloku hosta wspólnego | `identity` — `home` (`/zaloguj*`) — `platform` (`/api/platform/v1/support/kontakt`) — `one` (przejściowe `/nexus-one/*`) — `migracja` (przekierowania migracja z Nexusa 1.0 – poza planem 2.0) — `website` (`docs/architecture/platform.md`, część E, rozdział „Tabela docelowa: 26 składników”) |
| `pliki.korzen[srodowisko]` | `root` = `nexus-home/<srodowisko>/aplikacja/<korzen>` (`biezaca` — `pliki/` wersji z rejestru, rozstrzygnięcie „Środowiska”) |
| `pliki.noindex` | `header X-Robots-Tag "noindex"` w środowiskach `test` i `przedsionek`; ochronę hasłem podglądów (`forward_auth`, `docs/architecture/overview.md`, rozdział „Dostęp do podglądów (`test` i przedsionki)”) dokłada szablon `docs/architecture/platform.md` część E jak dla każdego składnika |
| `csp` | CSP witryny; skrypt motywu jako plik `/motyw.js` (bez skryptu wbudowanego), więc rejestr nie przechowuje skrótów zmieniających się z wersją witryny; HSTS i nagłówki wspólne z `00-nexus-wspolne.caddy` |
| `trasy_zarezerwowane` | odsyłacz do listy z rozdziału „Prefiksy adresów i podział hosta” w tym samym repozytorium `nexus-platform`; test `docs/architecture/platform.md` część E sprawdza, że każdą ścieżkę z listy zajmuje wskazany składnik, a kontrola jakości witryny — że witryna nie ma pod nią plików |
| `jednostki` | jednostki SEO tylko w produkcji (rozdział „Operacje SEO — właściciel: `nexus-website`”); w środowiskach `test` i `przedsionek` konta `nexus-website-test`, `nexus-website-przedsionek` nie powstają, bo witryna nie ma tam procesów |

Kryterium przyjęcia wpisu (krok „Artefakt i promocja przez potok”): `nexus-platform caddy renderuj --srodowisko przedsionek --skladnik website --do <katalog>` — plik z blokiem `website.przedsionek.danaco-nexus.pl`; `pytest -q testy/test_caddy.py` — `website` ostatnia na `danaco-nexus.pl` i `test.danaco-nexus.pl`, jedna `domyslna` na host, `/zaloguj*` w `home`; `caddy validate` na konfiguracji próbnej — 0; `curl` próby `smoke.public_probes` (`docs/architecture/platform.md`, część W, rozdział „Format artefaktu”).

### 10.4 Środowiska i cofnięcie

Środowiska i przestawianie dowiązań prowadzi `nexus_wydania` (`docs/architecture/platform.md` część W); wzorzec `uklad.sh` (niezmienne wersje, `rename`, 5 poprzednich) przechodzi do potoku, a `danaco-nexus-pl/wydania/*.sh` wygasają (krok „Witryna (nexus-website) na nowym potoku”). Cofnięcie produkcji publicznej: `nexus-wydania ekosystem cofnij --skladnik website` (`docs/architecture/platform.md`, część W, rozdział „Cofnięcie”) albo cofnięcie całości. Skrypty witryny nie zmieniają Caddy ani DNS.

## 11. Porównanie treści 1:1 i akceptacja właściciela (krok obowiązkowy)

Podstawa: decyzje właściciela z 29.09.2026 (cofnięcie wdrożenia z 28.09.2026; „zgoda na przełączenie nie jest zgodą na mniejszą treść”). Nexus 2.0 zmienia przekaz strony (Free bez AI), więc porównanie nie żąda identyczności, tylko **pełnego rozliczenia każdej sekcji dawnej strony** i jawnej akceptacji właściciela.

| Nr | Czynność | Wynik | Kryterium maszynowe |
|---|---|---|---|
| 1 | Inwentarz strony obecnej: wszystkie adresy publiczne aplikacji (strona produktu, 25 stron z `05-witryna-spojnosc/przed`, wszystkie pozycje treści), sekcje (kotwica, nagłówek), liczba słów, media | `kontrola/<znacznik>/porownanie/inwentarz-przed.json` | liczba sekcji strony produktu = liczba w `KOLEJNOSC_SEKCJI` + hero + sekcje stałe; 0 adresów z `sitemap.xml` aplikacji poza inwentarzem |
| 2 | Inwentarz nowej witryny (ta sama metoda) | `inwentarz-po.json` | wszystkie strony mapy z rozdziału „Mapa stron (pełna)” |
| 3 | Pełne zrzuty obu wersji 1440 i 390 px obok siebie (`narzedzia/porownanie/zrzuty.mjs`) | `zrzuty/<strona>-{przed,po}-{1440,390}.webp` | zrzut dla każdej pary; wysokości stron w zestawieniu |
| 4 | Mapa pokrycia: każda sekcja „przed” — adres i sekcja „po” ze stanem `przeniesiona` / `zmieniona` / `przeniesiona-na-premium` / `usunieta-celowo` (z uzasadnieniem) / `nowa`; teksty właściciela (`HERO_MARKA`, `HERO_WARIANTY`, `WSTEPY_SEKCJI`) porównane dosłownie | `mapa-pokrycia.csv` | 0 sekcji bez stanu; 0 tekstów właściciela zmienionych bez wpisu `zmieniona`; każdy plik mediów pokazywany dziś ma miejsce albo stan `usunieta-celowo` |
| 5 | Zestawienie dla właściciela: liczby (sekcje, słowa, media przed/po), lista usuniętych i zmienionych, zrzuty | `ZESTAWIENIE.md` w katalogu kontroli wersji | plik powstaje z danych 1–4 skryptem |
| 6 | **Akceptacja właściciela** w rozmowie; operator zapisuje ją poleceniem `nexus-wydania akceptacja website <wersja> --cytat "<słowa właściciela>"` jako `akceptacja.json` `{ "skladnik": "website", "wersja", "sha256_mapy_pokrycia", "sha256_zestawienia", "data", "zapisal", "decyzja_wlasciciela": "<cytat>" }` | `<katalog wydań>/apps/home/akceptacje/<wersja>.json` (0444, root) | plik istnieje, `sha256_mapy_pokrycia` = suma `porownania/<wersja>/mapa-pokrycia.csv`; promocja publiczna bez niego odmawia (rozdział „Blokada promocji publicznej bez akceptacji (warunek `docs/architecture/platform.md`, część W, rozdział „Promocja do produkcji publicznej”)”) |
| 7 | Po przełączeniu: zrzuty produkcji i porównanie z zaakceptowanymi | raport | różnica wysokości stron ≤ 2% względem zaakceptowanych zrzutów |

Wyniki czynności 1–5 nie wchodzą do artefaktu (artefakt jest niezmienny i powstaje przed porównaniem); `narzedzia/porownanie/` uruchamiane na przedsionku ekosystemu zapisuje je w `<katalog wydań>/apps/home/porownania/<wersja>/` (`inwentarz-przed.json`, `inwentarz-po.json`, `zrzuty/`, `mapa-pokrycia.csv`, `ZESTAWIENIE.md`). To samo narzędzie przekazuje się (migracja z Nexusa 1.0 – poza planem 2.0) jako warunek okna przełączenia migracji (chmura, AI, strony, witryna) (krok „Okno przełączenia migracji: chmura, AI, strony, witryna”).

Do akceptacji właściciela publiczna strona zostaje w aplikacji Nexus AI (stan dzisiejszy), a wersje witryny trafiają co najwyżej do przedsionka ekosystemu.

### 11.1 Blokada promocji publicznej bez akceptacji (warunek `docs/architecture/platform.md`, część W, rozdział „Promocja do produkcji publicznej”)

Warunki promocji publicznej (`docs/architecture/platform.md`, część W, rozdział „Promocja do produkcji publicznej”, warunek „Promocja publiczna wymaga akceptacji witryny”) obejmują akceptację treści witryny:

| Warunek | Kontrola maszynowa |
|---|---|
| treść witryny zaakceptowana przez właściciela | gdy wersja `website` w zamku ≠ wersja `website` w kanale `produkcja`: (a) `manifest.content_only == true` i rozstrzygnięcie sprawy „Przebudowa witryny po publikacji artykułu pomocy” = b) — warunek spełniony (nowy artykuł pomocy, wpis bloga); (b) w przeciwnym razie musi istnieć `<katalog wydań>/apps/home/akceptacje/<wersja>.json` z `sha256_mapy_pokrycia` równą sumie `porownania/<wersja>/mapa-pokrycia.csv`; brak pliku, inna suma albo wersja — odmowa `kod 1` z komunikatem „Brak akceptacji treści witryny <wersja> przez właściciela” |

Zasady dodatkowe: warunek nie ma obejścia flagą (także `--pilne`, sprawa decyzja 26 `docs/architecture/platform.md` część W); `nexus-wydania akceptacja` wymaga konta `admin` i zapisuje wpis w `dziennik/operacje.jsonl`; pierwsze przełączenie domeny (okno przełączenia migracji (chmura, AI, strony, witryna) migracja z Nexusa 1.0 – poza planem 2.0) zawsze przechodzi przez wariant (b), niezależnie od `content_only`. Cofnięcie (`ekosystem cofnij`) warunku nie sprawdza — powrót do wersji wcześniej zaakceptowanej albo do strony aplikacji.

## 12. Zależności

| Od | Czego witryna potrzebuje | Krok planu |
|---|---|---|
| `design` | pakiety `@nexus/design-tokens`, `-fonts`, `-icons`, `-styles`, `-brand` w wersji przedpremierowej `0.y.z` po kroku „@nexus/design-styles + @nexus/design-react” i `1.0.0` po kroku „Wydanie 1.0.0”; krok „Wykonanie migracji witryny na wersji przedpremierowej nexus-design” wykonuje krok „Migracja witryny” planu `nexus-design` | kroki „Wykonanie migracji witryny na wersji przedpremierowej nexus-design” i „Kontrola pełna” |
| właściciel (rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji”) | decyzja: ścieżki czy poddomeny — zmienia wyłącznie `urls.<etap>.json` | krok „Wezwania do działania” |
| `home` | rejestr aplikacji `registry/apps.json` i `registry/urls.<etap>.json` z budowy głównej (kanał `test` ekosystemu); trasa `GET /api/home/v1/auth/login` z `screen=register` i parametrami `plan`, `app`, `tier`, `source`, `return_to`, ekran `/zaloguj` (krok „Ekran /zaloguj” planu `nexus-home`), oferta `{home}/premium` | kroki „Dane” i „Wezwania do działania” |
| `tozsamosc` | `prompt=create` i `nexus_signup` w `/oauth/authorize`, `signup_context` w `identity.account.created` (rozdział „Logowanie i rejestracja (`nexus-identity`, Nexus Home)”) | krok „Wezwania do działania” |
| `platnosci` część P, `docs/adr/0014-pricing-and-funnel.md` | `catalog/cennik.json` i `cennik.schema.json` w artefakcie `nexus-billing` w kanale `wewnetrzna` (kroki „Katalog” i „Wydanie” planu `nexus-billing`); treść cennika | kroki „Dane” i „Premium” |
| `platforma` część W (`docs/adr/0011-repository-and-release-pipeline.md`) | rejestr produkcji wewnętrznej, przepływy CI, przedsionek repozytorium `website.przedsionek.danaco-nexus.pl`, pola manifestu `inputs`, `content_only`, warunki `website-cennik-zgodny` (budowa główna) i akceptacji (rozdział „Promocja do produkcji publicznej”), polecenie `nexus-wydania akceptacja`, wyzwolenie zgłoszenia SEO (kroki „Przedsionek repozytorium” i „Witryna (nexus-website) na nowym potoku” planu `nexus-platform`) | kroki „Potok”, „Dane”, „Artefakt i promocja przez potok”, „Akceptacja właściciela i przełączenie” i „Operacje SEO w nexus-website” |
| `platforma` część E | wpis `website` w rejestrze `skladniki.json` (rozdział „Wpis witryny w rejestrze składników `nexus-platform/uslugi/skladniki.json`”) i render bloków Caddy z witryną jako ostatnim `handle` (krok „Caddy: jedno źródło”), `trasy-zarezerwowane.json` (rozdział „Prefiksy adresów i podział hosta”), przedsionek repozytorium i DNS `*.przedsionek` (krok „Przedsionek repozytorium (środowisko przedsionek)”), katalog mediów, jednostki SEO konta `nexus-website`, ACL dzienników | kroki „Szkielet architektury informacji”, „Artefakt i promocja przez potok”, „Akceptacja właściciela i przełączenie” i „Operacje SEO w nexus-website” |
| `platforma`, moduły `support` i `help` (`docs/adr/0015-support-and-operations.md`) | `POST /api/platform/v1/support/kontakt`, eksport treści `wersja: 2`, strona stanu usług | kroki „Pomoc, wiedza, blog, strony treści” i „/kontakt” |
| `migracja` (`docs/adr/0010-start-without-data-migration.md`) | mapa 301 generowana z `adresy-witryny.json` z korektą wierszy 4.3 A (rozdział „Uzgodniona lista par adresów treści — zastępuje wiersze witryny w poza planem 2.0 rozdz. 4.3 A”), przełączenie Caddy w oknie przełączenia migracji (chmura, AI, strony, witryna) (krok „Okno przełączenia migracji: chmura, AI, strony, witryna”), wygaszenie stron w aplikacji | kroki „Porównanie treści 1:1” i „Akceptacja właściciela i przełączenie” |
| `docs/adr/0009-mobile-and-desktop-clients.md` | manifest pobierania, decyzja o klientach natywnych | krok „/pobierz” |
| `docs/adr/0013-security-and-gdpr.md` | dokumenty prawne ekosystemu (Free/Premium, nowe aplikacje) | krok „/kontakt” |
| pliki `architektura-<id>.md` aplikacji Free i usług Premium | fakty o aplikacjach i usługach do treści stron | kroki „Teksty”, „Strony” i „Premium” |

## 13. Bezpieczeństwo i limity

- Witryna statyczna: brak kont, ciasteczek (poza `localStorage` motywu), sekretów i dostępu do baz w czasie działania. Eksport treści przy budowie tylko do odczytu.
- Nagłówki bezpieczeństwa (`X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, `X-Frame-Options`, HSTS) ze wspólnego fragmentu `nexus-naglowki` `docs/architecture/platform.md` część E; wpis witryny w rejestrze (rozdział „Wpis witryny w rejestrze składników `nexus-platform/uslugi/skladniki.json`”) dokłada tylko pamięć podręczną, `noindex` przedsionków i CSP. CSP: `script-src 'self'` bez skrótów (skrypt motywu jako plik `/motyw.js` ładowany w `<head>`); `connect-src 'self'` (formularz); bez zewnętrznych skryptów i fontów.
- Treści z eksportu przez `sanitize-html` (lista dozwolonych znaczników jak dziś); odsyłacze zewnętrzne `rel="noopener"`.
- Parametr `return_to` tylko z listy adresów rejestru aplikacji albo ścieżka względna Nexus Home (rozdział „Logowanie i rejestracja (`nexus-identity`, Nexus Home)”, kontrola jakości `parametry-wezwan`); ostateczną walidację robi Nexus Home (`docs/architecture/home.md`, rozdział „Parametry z witryny i walidacja `return_to`”) — witryna jej nie zastępuje.
- Akceptacja treści zapisywana poza artefaktem, plik 0444 root, zapis tylko z konta `admin` (rozdział „Blokada promocji publicznej bez akceptacji (warunek `docs/architecture/platform.md`, część W, rozdział „Promocja do produkcji publicznej”)”).
- Formularz: pole-pułapka, limit po stronie usługi (dziś `contact_attempts` na adres IP), problem+json bez ujawniania przyczyny odrzucenia automatu.
- Budowa bez sieci (`pnpm install --offline --frozen-lockfile`), zależności przypięte; gitleaks i osv w kontroli jakości.
- Limity: rozmiary stron i mediów z rozdziałów „Kontrola wersji” i „SEO i wydajność”.

---

# Rejestr decyzji i sprawy do decyzji właściciela

Wymagania `docs/adr/0013-security-and-gdpr.md` (krok „projekty dokumentów 2.0, `tresc-prawna.json` jako źródło, `security.txt`, wykaz modeli” dla składnika `witryna`): dokumenty prawne 2.0 w `src/dane/tresc-prawna.json` jako jedyne źródło (aplikacje czytają je przez `GET /api/home/v1/legal/{dokument}`); `/.well-known/security.txt` z polem `Expires` w przyszłości; strony: wykaz podmiotów przetwarzających, polityka dopuszczalnego użycia, wykaz modeli (z `modele.yaml`).

## 17. Rejestr decyzji przyjętych w zadaniu

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| Decyzja 1 | Strony aplikacji pod `/apps/<id>`, usług pod `/premium/<id>`, Nexus Home pod `/nexus-home`; `<id>` = identyfikator kodu z `docs/architecture/overview.md`, rozdział „Identyfikatory składników” | brak kolizji z adresami aplikacji w obu wariantach adresów; jeden identyfikator w całym ekosystemie | tak |
| D2 | Treści bez prefiksu `/portal`: `/blog`, `/wiedza`, `/help` (dokumentacja przechodzi do pomocy), `/pages`; jedna mapa 301 w (migracja z Nexusa 1.0 – poza planem 2.0) generowana z `adresy-witryny.json`; wiersze 4.3 A (migracja z Nexusa 1.0 – poza planem 2.0) korygowane według rozdziału „Uzgodniona lista par adresów treści — zastępuje wiersze witryny w poza planem 2.0 rozdz. 4.3 A” | `/portal` to pozostałość aplikacji; wszystkie adresy treści zmieniają się raz, w oknie przełączenia migracji (chmura, AI, strony, witryna), zamiast drugiej rundy po decyzji rozwiązania „Wsparcie i eksploatacja”; centrum pomocy tego rozwiązania ma jedną nazwę | tak (kosztem drugiej rundy 301) |
| Decyzja 3 | Tożsamość aplikacji (id, nazwa, adres, znak, rodzaj) wyłącznie z rejestru aplikacji `nexus-home`; `produkty.json` tylko treść marketingowa | jedno źródło rejestru dla przełącznika aplikacji i witryny | tak |
| Decyzja 4 | Witryna nie jest klientem OIDC i nie wykrywa sesji; przyciski prowadzą do Nexus Home z dozwolonymi parametrami | witryna statyczna bez ciasteczek; mniejsza powierzchnia ataku | tak |
| Decyzja 5 | Witryna jednojęzyczna (pl), bez `hreflang` | brak treści w innych językach; zgodne z dzisiejszym `inLanguage: pl-PL` | tak |
| Decyzja 6 | Artefakt zawiera dwa warianty budowy (przedsionek, produkcja) różniące się tylko adresami | przedsionek ekosystemu ma prowadzić do Nexus Home przedsionka; kontrola jakości `dwie-budowy` pilnuje równości treści | tak |
| Decyzja 7 | Przekierowania 301 i plik `przekierowania.json` opuszczają repozytorium witryny (migracja z Nexusa 1.0 — poza planem 2.0) | podział zadań `witryna` — `migracja`: przekierowania należą do migracji | tak |
| Decyzja 8 | Porównanie 1:1 = pełne rozliczenie każdej sekcji dawnej strony + akceptacja właściciela zapisana z sumą mapy pokrycia; promocja publiczna blokowana bez niej | decyzje właściciela 29.09.2026; Nexus 2.0 zmienia przekaz, więc identyczność treści nie jest możliwa | nie dotyczy (zasada) |
| Decyzja 9 | Stopka bez adresu siedziby, z KRS/NIP/REGON; adres tylko `/contact` i dokumenty prawne; kontrola jakości `stopka-bez-adresu` | decyzja właściciela 29.09.2026 | tak |
| Decyzja 10 | Kontrole jakości blokują (dziś raport) | kryteria ukończenia muszą być maszynowe | tak |
| Decyzja 11 | `cennik.json` należy do `nexus-billing` (`catalog/`), witryna czyta go z artefaktu billing w `wewnetrzna`; zgodność wersji w zamku pilnuje budowa główna (`website-cennik-zgodny`) | uzgodnienie z `docs/architecture/billing.md`, część P, decyzja „`cennik.json` przenosi się do `nexus-billing/config/catalog/`”; jedna liczba w kasie, aplikacji i witrynie; brak drugiej kopii w gicie witryny | tak |
| Decyzja 12 | Wezwania do działania prowadzą do **jednej** trasy BFF Nexus Home `GET {home}/api/home/v1/auth/login` (`docs/architecture/home.md`, rozdział „Interfejsy”); rejestracja = `screen=register` ( — `prompt=create`); parametry wyłącznie `screen`, `plan`, `app`, `tier`, `source`, `return_to`; brak trasy `auth/login?screen=register` i brak odsyłaczy do ekranów `/zaloguj*`; atrybucja w `signup_context {plan, app, tier, source}` — `identity.account.created` | trasa istnieje w `docs/architecture/home.md`; nazwy równe polom zdarzenia (`docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”) — jedna nazwa każdej wartości od odsyłacza do lejka; niezależność od podziału ekranów `/zaloguj` | tak |
| Decyzja 13 | Hosty: przedsionek repozytorium `website.przedsionek.danaco-nexus.pl`, przedsionek ekosystemu `test.danaco-nexus.pl` (w wariancie poddomen Home `home.test.`), produkcja `danaco-nexus.pl`; wariant `strona-przedsionek` prowadzi do Nexus Home przedsionka ekosystemu | rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji”, `docs/architecture/platform.md`, część E, rozdział „Konwencja środowisk” | tak |
| Decyzja 14 | Artefakt witryny w formacie `docs/architecture/platform.md` część W z dwoma katalogami (`strona-produkcja/`, `strona-przedsionek/`), **bez** konfiguracji Caddy; obsługa domyślna, katalogi środowisk, reguły plików i CSP — wpis `website` w `nexus-platform/uslugi/skladniki.json` (rozdział „Wpis witryny w rejestrze składników `nexus-platform/uslugi/skladniki.json`”) | jedno źródło konfiguracji serwera Caddy (`docs/architecture/platform.md`, część E, rozdział „Caddy: jedno źródło konfiguracji”) | tak |
| Decyzja 15 | Operacje SEO należą do `nexus-website`; jedna nazwa jednostki `danaco-nexus-website-seo-agregaty` (+ `danaco-nexus-website-seo-zgloszenie`), konto `nexus-website`, wpis w rejestrze `docs/architecture/platform.md` część E | dane i decyzje SEO należą do witryny; zgodne z `docs/architecture/platform.md`, część E, rozdział „Tabela docelowa: 26 składników”; platforma odpowiada tylko za naprawę audytu | tak |
| Decyzja 16 | Promocja publiczna bez `akceptacja.json` dla wersji witryny ze zmianą widoczną (`content_only == false`) jest blokowana warunkiem w `docs/architecture/platform.md`, część W, rozdział „Promocja do produkcji publicznej”, bez obejścia flagą | decyzje właściciela 29.09.2026; warunek „Promocja publiczna wymaga akceptacji witryny” w `docs/architecture/platform.md`, część W | nie dotyczy (zasada) |
| Decyzja 17 | Lighthouse telefon: wszystkie kategorie = 100 | jeden próg ze wspólną kontrolą jakości `docs/architecture/platform.md` część W (kontrola „Lighthouse”) | tak |
| Decyzja 18 | Ścieżki zarezerwowane w jednym pliku `nexus-platform/contracts/trasy-zarezerwowane.json`, w tym `/zaloguj*` (`nexus-home`), `/home` i 19 identyfikatorów `/<id>` w obu wariantach adresów; bez `/logowanie*` i `/userinfo` jako tras `nexus-identity` | rezerwacja w obu wariantach adresów eliminuje przenoszenie stron po decyzji właściciela | tak |
| Decyzja 19 | Witryna używa `nexus-design` wyłącznie jako CSS i zasobów (`design-tokens`, `-fonts`, `-icons`, `-styles`, `-brand`), bez React/Lit; krok „Wykonanie migracji witryny na wersji przedpremierowej nexus-design” na wersji przedpremierowej `0.y.z`, przepięcie na `1.0.0` w kroku „Kontrola pełna” | plan wykonawczy `overview` (poza repozytorium); zero JS komponentów na stronach statycznych; brak zależności od integracji React w budowie bez sieci | tak |
| Decyzja 20 | Formularz kontaktowy: `POST /api/platform/v1/support/kontakt` (moduł `support` w `nexus-platform`) | rozstrzygnięcie „Prefiks tras” (prefiks `/api/<id>/v1/` z identyfikatorem składnika `platform`); `docs/adr/0015-support-and-operations.md`, decyzja „Trasy według rozstrzygnięcia wiążącego „Prefiks tras”” | tak |

## 18. Sprawy do decyzji właściciela

| Nr | Sprawa | Warianty | Rekomendacja |
|---|---|---|---|
| Sprawa 1 | Gdzie stoją teksty właściciela strony produktu (`HERO_MARKA`, `HERO_WARIANTY`, `WSTEPY_SEKCJI` — hasła o asystencie AI) | a) dosłownie na `/premium` (hero i sekcje); b) część na stronie głównej — sprzeczne z zasadą „Free bez AI, start od konta” | **przyjęte 04.10.2026:** a |
| Sprawa 2 | Zmiana adresów treści `/portal/blog\|wiedza\|dokumentacja\|s` | a) nowe adresy z decyzji „Treści bez prefiksu `/portal`” + 301 w oknie przełączenia migracji (chmura, AI, strony, witryna) (rozdział „Uzgodniona lista par adresów treści — zastępuje wiersze witryny w poza planem 2.0 rozdz. 4.3 A”); b) zachowanie `/portal/*` | **rozstrzygnięte 04.10.2026:** (a) — `/blog`, `/wiedza`, `/help`, `/pages` z przekierowaniami 301 |
| Sprawa 3 | Wersja angielska witryny | a) tylko polska (decyzja „Witryna jednojęzyczna (pl), bez `hreflang`”); b) `/en/` z `hreflang` | **rozstrzygnięte 04.10.2026:** na początek tylko polska; wersja angielska później, osobną decyzją |
| Sprawa 4 | Które aplikacje i usługi mają publiczne strony w dniu przełączenia | a) wszystkie 20 ze stanem „w przygotowaniu”; b) tylko dostępne | **rozstrzygnięte 04.10.2026:** nic „w przygotowaniu” — budujemy na gotowo; w dniu przełączenia (okno przełączenia migracji: chmura, AI, strony, witryna) wszystkie 20 produktów są wydane i mają pełne strony |
| Sprawa 5 | Przebudowa witryny po publikacji artykułu pomocy | a) pełna ścieżka przez `nexus-home`; b) ścieżka szybka tylko dla zmian treści (ta sama kontrola jakości, bez porównania 1:1) | **przyjęte 04.10.2026:** b — porównanie 1:1 dotyczy zmian stron i układu, nie nowego artykułu |
| Sprawa 6 | Ceny brutto i okres roczny (otwarte z `README.md` rozdz. 10) | w ramach rozwiązania „Cennik i lejek” | — |
| Sprawa 7 | Rekord DNS przedsionków repozytoriów (`*.przedsionek.danaco-nexus.pl`) — warunek decyzji „Hosty: przedsionek repozytorium, przedsionek ekosystemu, produkcja” | a) rekord wieloznaczny + certyfikat DNS-01; b) rekord wieloznaczny A/AAAA + certyfikat na nazwę HTTP-01 | **rozstrzygnięte 04.10.2026:** (b); rekordy `*.test` i `*.przedsionek` zakłada potok przez API OVH (krok „Model wdrożeń Vercel” planu `nexus-platform`), podglądy za hasłem właściciela (`docs/architecture/overview.md`, rozdział „Dostęp do podglądów (`test` i przedsionki)”) |
| Sprawa 8 | Ścieżki czy poddomeny dla aplikacji (rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji”) — sprawa wspólna, tu tylko skutek dla witryny | ścieżki; poddomeny | **rozstrzygnięte 04.10.2026 (decyzja „Treści bez prefiksu `/portal`”): poddomeny**; witryna działa bez zmiany stron (rozdziały „Prefiksy adresów i podział hosta” i „Logowanie i rejestracja (`nexus-identity`, Nexus Home)”) |

---

# Styki

## 19. Co witryna oddaje i czego oczekuje

| Z kim | Witryna oddaje | Witryna oczekuje |
|---|---|---|
| `home` | odsyłacze do jednej trasy `GET {home}/api/home/v1/auth/login` z parametrami z rozdziału „Logowanie i rejestracja (`nexus-identity`, Nexus Home)” (`screen`, `plan`, `app`, `tier`, `source`, `return_to`); oczekiwanie kontraktowe `home-rejestracja.json` (kontrakt `home.auth-login`); strony `/cennik`, `/download` jako cele przycisków panelu | trasa BFF z `screen=register`; ekran `/zaloguj` w `apps/login` na hoście wystawcy; po rejestracji Premium oferta `{home}/premium?tier=<tier>&from=website:<strona>` |
| `tozsamosc` | — | `prompt=create` i `nexus_signup` w `/oauth/authorize`; `signup_context {plan, app, tier, source}` w `identity.account.created` |
| `platnosci` część P | odczyt `cennik.json` wyłącznie z artefaktu billing; oczekiwanie `billing-cennik.json` | `catalog/cennik.json` + schemat w artefakcie w kanale `wewnetrzna`; `GET /api/billing/v1/catalog` do testu dymnego |
| `design` | wymagania: tokeny CSS, kroje, ikony, znaki aplikacji i usług, style komponentów niezależne od biblioteki (witryna bez React/Lit) | pakiety `@nexus/design-tokens`, `-fonts`, `-icons`, `-styles`, `-brand` w wersji `0.y.z` po kroku „@nexus/design-styles + @nexus/design-react” i `1.0.0` po kroku „Wydanie 1.0.0” (oba w planie `nexus-design`) w rejestrze `http://<adres rejestru npm>/` |
| `platforma` część E | PR z wpisem `website` w `uslugi/skladniki.json` (rozdział „Wpis witryny w rejestrze składników `nexus-platform/uslugi/skladniki.json`”) i z `contracts/trasy-zarezerwowane.json` (rozdział „Prefiksy adresów i podział hosta”); `media.json`, skrypty `operacje/seo/` | render z witryną jako ostatnim `handle` i polami `pliki.*`, `/zaloguj*` w `home`, hosty według decyzji „Hosty: przedsionek repozytorium, przedsionek ekosystemu, produkcja”, nagłówki HSTS, jednostki SEO na koncie `nexus-website` z ACL dzienników |
| `platforma` część W | artefakt bez konfiguracji Caddy i `manifest.json` (rozdział „Kontrakt artefaktu — zgodny z manifestem `docs/architecture/platform.md`, część W, rozdział „Format artefaktu””), `nexus-release.toml`, wyniki kontroli, `porownania/` i `akceptacje/` | pola `inputs`, `content_only`; warunek `website-cennik-zgodny` w budowie głównej; warunek akceptacji w rozdziale „Promocja do produkcji publicznej” (rozdział „Blokada promocji publicznej bez akceptacji (warunek `docs/architecture/platform.md`, część W, rozdział „Promocja do produkcji publicznej”)”); polecenie `nexus-wydania akceptacja`; wyzwolenie `danaco-nexus-website-seo-zgloszenie` po promocji |
| `platforma`, moduły `support`, `help`, `status` (rozwiązanie „Wsparcie i eksploatacja”) | miejsce `/help`, `/help/search`, `/wiedza`, `/blog`, `/pages`, `/problemy`, render; formularz zgodny z kontraktem z rozdziału „Formularz kontaktowy → moduł `support` (styk z rozwiązaniem „Wsparcie i eksploatacja”)” | eksport `wersja: 2` z `dawne_adresy`, przydział `aplikacja` 9 artykułów dokumentacji, teksty stron problemów, `POST /api/platform/v1/support/kontakt`, strona stanu usług, zdarzenie publikacji treści |
| `migracja` | `adresy-witryny.json` z `poprzednie` (jedno źródło par adresów treści); narzędzie porównania 1:1 | mapa 301 generowana z `adresy-witryny.json`, korekta wierszy 4.3 A według rozdziału „Uzgodniona lista par adresów treści — zastępuje wiersze witryny w poza planem 2.0 rozdz. 4.3 A”, przełączenie Caddy w oknie przełączenia migracji (chmura, AI, strony, witryna) po akceptacji, wygaszenie stron w aplikacji |
| `docs/architecture/overview.md` | identyfikator `website`, brak publikowanych zdarzeń, strony `/problemy/<typ>` | `problemy.json` (krok „nexus-platform/contracts/” planu `nexus-platform`), wzorce `urls.<etap>.json` i schemat rejestru aplikacji (krok „Schemat rejestru aplikacji” planu `nexus-platform`) |
| `platnosci` i `docs/adr/0014-pricing-and-funnel.md` (rozwiązanie „Cennik i lejek”) | miejsce i render `/cennik`, kontrola zgodności, `source` w atrybucji | treść `cennik.json` (w `nexus-billing`), mapowanie planów, taksonomia `source` lejka |
| aplikacje Free | strony `/apps/<id>` | `architektura-<id>.md` (fakty, limity Free, punkty rozszerzeń Premium), zrzuty interfejsu |
| usługi Premium, `docs/adr/0009-mobile-and-desktop-clients.md`, `docs/adr/0013-security-and-gdpr.md` | strony `/premium/<id>`, `/download` | fakty usług, eksport rejestru narzędzi agenta, manifest pobierania, dokumenty prawne |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

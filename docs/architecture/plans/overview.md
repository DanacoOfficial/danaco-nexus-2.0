<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Plan wykonawczy Nexus 2.0 — całość

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Zlecenie | `docs/architecture/product-vision.md` (właściciel, 2026-10-03) |
| Rola dokumentu | plan wykonania całego przedsięwzięcia: etapy, kolejność 26 składników, harmonogram, ścieżka krytyczna, potok repozytoriów, start bez migracji danych, kamienie milowe, kryteria ukończenia, nakład, ryzyka, decyzje właściciela |
| Data | 2026-10-04 |
| Podstawa | `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)”, załącznik „Kontrakty wspólne — treść pełna”), `docs/architecture/ecosystem-structure.md`, 26 plików `plan-wykonawczy-<id>.md` i 26 plików `architektura-<id>.md`, rozwiązania przekrojowe `docs/adr/0001-single-sign-on-and-identity.md`–`docs/adr/0015-support-and-operations.md` |
| Hierarchia przy sprzeczności | `docs/architecture/product-vision.md` → rozstrzygnięcia wiążące (`docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”) → `docs/architecture/overview.md` → ten dokument → pliki składników i rozwiązań |
| Jednostki | nakład w osobodniach (osd); terminy w dniach roboczych od startu prac (dzień 0); miesiąc ≈ 21 dni roboczych |

## Spis treści

0. Stan dokumentów i ustalenia obowiązujące
1. Cel i wynik końcowy
2. Nakład całości
3. Etapy wykonania
4. Kolejność składników i harmonogram
5. Ścieżka krytyczna
6. Potok repozytoriów
7. Obecny system i start bez migracji
8. Kamienie milowe
9. Kryteria ukończenia całości
10. Ryzyka
11. Decyzje właściciela
12. Rejestr decyzji planu głównego
13. Pierwsze kroki
- Załącznik A. Oznaczenia kroków
- Załącznik B. Metoda harmonogramu

---

## 0. Stan dokumentów i ustalenia obowiązujące

### 0.1 Ustalenia obowiązujące w całym planie

Plan używa wyłącznie wersji z rozstrzygnięć wiążących (`docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”) i kontraktów z załącznika „Kontrakty wspólne — treść pełna”. Nazwy wycofane wymienia wyłącznie `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu”.

| Sprawa | Wersja obowiązująca |
|---|---|
| Trasy | publiczne `/api/<id>/v1/...`, wewnętrzne `/api/<id>/v1/internal/...` (port wewnętrzny); uprawnienia `GET /api/billing/v1/entitlements/{sub}` (`docs/architecture/overview.md`, załącznik „Konwencje API”) |
| Kontrola stanu i metryki | `/health/live`, `/health/ready` na porcie HTTP usługi; `/metrics` na porcie wewnętrznym `+1`; nazwy `nexus_<id>_<miara>_<jednostka>` |
| Zdarzenia | koperta z załącznika „Koperta zdarzeń i publikacja” (`id` UUIDv7, `type`, `source` = `nexus-<repo>/<proces>`, `subject`, `time`, `data_version`, `request_id`, `data`); tabele `event_outbox`, `processed_events`; nazwy `<id>.<obiekt>.<czynność>` według rejestru `docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)” |
| Usunięcie konta | konsument `identity.account.deleted` → `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` → `identity.account.purged` (załącznik „Usunięcie konta i eksport danych”) |
| Eksport | `identity.account.export_requested` → `PUT /api/identity/v1/internal/exports/{id}/parts/{skladnik}` → `identity.account.export_ready` |
| Tokeny | `aud = nexus-<id>`; zakresy `nexus.<id>.<czynność>`, wewnętrzne `nexus.<id>.internal` z listą `x-nexus-clients`; wymiana RFC 8693 dla warstwy 3 (załączniki „Tokeny użytkownika i oświadczenia planu” oraz „Uwierzytelnianie między usługami”) |
| Przeglądarka | BFF z ciasteczkiem `__Host-`, tokeny tylko po stronie serwera, `X-Nexus-Request` + `Origin`; moduły usług Premium wołają `nexus-agent` przez proxy BFF swojego pochodzenia; punkty rozszerzeń w aplikacjach Free — BFF Agenta (załącznik „Punkty rozszerzeń Premium”, rozdział „Granice zaufania i zasady”) |
| Błędy | RFC 9457, `type = danaco-nexus.pl/problemy/<kod>`; 19 kodów z załącznika „Katalog typów błędów (RFC 9457)” |
| Porty | `9200 + 10·n` (n — pozycja w `docs/architecture/overview.md`, rozdział „Identyfikatory składników”): produkcja `+0`/`+1`, przedsionek składnika `+5`/`+6`, przedsionek ekosystemu `test` `+7`/`+8`, procesy dodatkowe `+2`/`+3` (załącznik „Porty, konta i bazy 26 składników”) |
| Środowiska | `produkcja`, `test` (przedsionek ekosystemu, `test.danaco-nexus.pl`), `przedsionek` (przedsionek składnika, `<id>.przedsionek.danaco-nexus.pl`); przypięcie wersji: `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) (załącznik „Konwencja środowisk”) |
| Punkty Premium | `extensions/premium.json` w aplikacji Free i Nexus Home; `extensions.json` w usłudze Premium; zdarzenia `<id>.premium_extension.viewed` / `.activated` (załącznik „Punkty rozszerzeń Premium”, kontrakt z `docs/adr/0004-shared-data-and-sync.md`, rozdział „Kontrakt aplikacji Free”) |
| Pakiety | `@nexus/*` (Verdaccio `<adres rejestru npm>`) i `nexus-*` (PEP 503 `<adres prywatnego indeksu pakietów>`), załącznik „Rejestr pakietów” |
| Python | 3.12 (`.python-version` = `3.12`, `requires-python = "==3.12.*"`), załącznik „Wersje narzędzi” |
| Obecny system (decyzja właściciela 04.10.2026) | obecny Nexus AI (`danaco-nexus.pl`, repozytorium `danaco-nexus`, jego baza, Stalwart, Nextcloud i płatności Stripe) działa dalej bez zmian i służy testerom; Nexus 2.0 powstaje wyłącznie w nowych repozytoriach i nowych środowiskach; żaden krok tego planu nie zmienia obecnego systemu; Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; rozdział „Obecny system i start bez migracji”) |
| Środowisko testerów | `beta.danaco-nexus.pl` (przedsionek ekosystemu) z kontrolą hasła podglądu (`docs/architecture/overview.md`, rozdział „Dostęp do podglądów (`test` i przedsionki)”; hasło przekazuje testerom właściciel); od pierwszej budowy ekosystemu (kamień „Testerzy: konto, plan i płatności live”) Stripe w trybie live — testerzy płacą prawdziwymi kartami; konta zakładane od nowa; poczta testerów w domenie `test.nexus.mail.pl` |

### 0.2 Stan ujednolicenia dokumentów

Pliki składników i rozwiązań ujednolicono z rozstrzygnięciami wiążącymi 2026-10-04 (trasy, porty, kody błędów, koperta zdarzeń, usunięcie konta i eksport, BFF i proxy, nazwy pakietów, numeracja kroków). Warunkiem wejścia etapu „Fundament techniczny” jest pusty wynik kontroli dokumentacji z `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu” (polecenia `rg` i kontrole uzupełniające); tę samą listę nazw wycofanych sprawdza kontrola jakości każdego repozytorium (`nexus-platform/contracts/wycofane-nazwy.txt`).

### 0.3 Porty usług Premium

| Składnik | n | Produkcja (API / wewn.) | Przedsionek składnika | Przedsionek ekosystemu `test` |
|---|---|---|---|---|
| `agent-nexus` | 17 | 9370 / 9371 | 9375 / 9376 | 9377 / 9378 |
| `ai` | 18 | 9380 / 9381 | 9385 / 9386 | 9387 / 9388 |
| `memory` | 19 | 9390 / 9391 | 9395 / 9396 | 9397 / 9398 |
| `workspace` | 20 | 9400 / 9401 | 9405 / 9406 | 9407 / 9408 |
| `builder` | 21 | 9410 / 9411 | 9415 / 9416 | 9417 / 9418 |
| `studio` | 22 | 9420 / 9421 | 9425 / 9426 | 9427 / 9428 |
| `video` | 23 | 9430 / 9431 | 9435 / 9436 | 9437 / 9438 |
| `audio` | 24 | 9440 / 9441 | 9445 / 9446 | 9447 / 9448 |
| `agents` | 25 | 9450 / 9451 | 9455 / 9456 | 9457 / 9458 |

Procesy dodatkowe (hosting Builder, `memory-worker`, `agents-scheduler`, `agents-triggers`, `workspace-terminal`) dostają `+2`/`+3` w produkcji; wartości per składnik podaje rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” jego architektury (np. `docs/architecture/agent-nexus.md`), przydział — `nexus-platform/uslugi/skladniki.json` (krok „Miejsca dla aplikacji Free i usług Premium (19 składników), wyłącznie własne instancje Nexusa 2.0”).

---

## 1. Cel i wynik końcowy

Wynikiem jest ekosystem Nexus 2.0 pod kontem Nexus Home, wydawany jedną budową `nexus-home` na `danaco-nexus.pl`:

| Warstwa | Składniki | Repozytoria |
|---|---|---|
| 1. Nexus Home i tożsamość | `home`, `tozsamosc` | `nexus-home/kod/panel-konta`, `nexus-home/kod/konta` |
| 2. Aplikacje Free (bez AI) | `mail`, `one`, `cloud`, `photos`, `calendar` (z notatkami), `contacts`, `password`, `wallet`, `chat`, `search` | `nexus-<id>` (10) |
| 3. Nexus Premium | `agent-nexus`, `ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents` | `nexus-agent`, `nexus-<id>` (9) |
| 4. Platforma i elementy wspólne | `platforma`, `platnosci`, `design`, `witryna`, `migracja` | `nexus-platform` (z `migrations/`), `nexus-billing`, `nexus-design`, `nexus-website` |

Razem 26 składników i 25 repozytoriów w `DanacoGroup` (27 z `nexus-mobile` i `nexus-desktop` — decyzja „Repozytoria klientów natywnych”). Wynik tego planu: cały ekosystem działa dla testerów na `beta.danaco-nexus.pl` z prawdziwymi płatnościami (od dnia 97,5) oraz sprzedaż w Google Play i App Store. Obecny system działa w tym czasie bez zmian. Nexus 2.0 startuje bez migracji danych z Nexusa 1.0: klienci zakładają konta w 2.0 na pustych danych (rozdział „Obecny system i start bez migracji”).

---

## 2. Nakład całości

### 2.1 Składniki

Wartości są sumami tabel kroków planów składników (kontrola: `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu”, „suma nakładu planu składnika równa wartości w planie głównym”).

| Warstwa | Składnik | Repozytorium | Kroki planu | Osd |
|---|---|---|---|---|
| fundament | `home` | `nexus-home` | wszystkie kroki planu `docs/architecture/plans/home.md` | 63,5 |
| fundament | `tozsamosc` | `nexus-identity` | wszystkie kroki planu `docs/architecture/plans/identity.md` | 94 |
| fundament | `platnosci` | `nexus-billing` | wszystkie kroki części płatności (P) planu `docs/architecture/plans/billing.md` bez kroków „KSeF”, „Sprzedaż w Google Play” i „Sprzedaż w App Store”, wszystkie kroki części uprawnień (U) (w tym dwa etapy silnika migawki: „Silnik migawki dla stanów konta i subskrypcji” i „Silnik migawki dla organizacji Business”) oraz kroki „Sprzedaż w Google Play” i „Sprzedaż w App Store” (sklepy) | 107,5 |
| fundament | `design` | `nexus-design` | wszystkie kroki planu `docs/architecture/plans/design.md` (w tym kroki od „Migracja witryny” do „Migracja Nexus One”, 22 osd, w repozytoriach aplikacji; krok „Wzorce ekranów 19 aplikacji”) | 108 |
| fundament | `witryna` | `nexus-website` | wszystkie kroki planu `docs/architecture/plans/website.md` | 55 |
| fundament | `platforma` | `nexus-platform` | wszystkie kroki części eksploatacji (E) (76) i wszystkie kroki części potoku wydań (W) (85,5) planu `docs/architecture/plans/platform.md` | 161,5 |
| fundament | kontrakty fundamentu | `nexus-platform/kontrakty` | oba kroki części kontraktów fundamentu w kodzie (K) planu `docs/architecture/plans/platform.md` | 8 |
| fundament | `migracja` | `nexus-platform/migracje` | `migracja.01`–`migracja.23` | 33 (+5 rezerwy) |
| | **Razem fundament** | | | **630,5** |
| Free | `mail` | `nexus-mail` | wszystkie kroki planu `docs/architecture/plans/mail.md` | 80,5 |
| Free | `one` | `nexus-one` | wszystkie kroki planu `docs/architecture/plans/one.md` (desktop Linux i Windows 106; macOS — krok „macOS x64/arm64” 8; Android — krok „Android” 25; warunkowy krok „Indeks historii dla Nexus Search za zgodą” 4) | 143 |
| Free | `cloud` | `nexus-cloud` | wszystkie kroki planu `docs/architecture/plans/cloud.md` | 75,5 |
| Free | `photos` | `nexus-photos` | wszystkie kroki planu `docs/architecture/plans/photos.md` | 54,5 |
| Free | `calendar` | `nexus-calendar` | wszystkie kroki planu `docs/architecture/plans/calendar.md` | 80 |
| Free | `contacts` | `nexus-contacts` | wszystkie kroki planu `docs/architecture/plans/contacts.md` | 47 |
| Free | `password` | `nexus-password` | wszystkie kroki planu `docs/architecture/plans/password.md` (bez zewnętrznego audytu) | 83 |
| Free | `wallet` | `nexus-wallet` | wszystkie kroki planu `docs/architecture/plans/wallet.md` (warunkowy krok „Dokumenty dla Nexus Search” 1,5) | 37,5 |
| Free | `chat` | `nexus-chat` | wszystkie kroki planu `docs/architecture/plans/chat.md` (bez rozmów szyfrowanych) | 61 |
| Free | `search` | `nexus-search` | wszystkie kroki planu `docs/architecture/plans/search.md` | 77 |
| | **Razem aplikacje Free** | | | **739** |
| Premium | `agent-nexus` | `nexus-agent` | wszystkie kroki planu `docs/architecture/plans/agent-nexus.md` | 129 |
| Premium | `ai` | `nexus-ai` | wszystkie kroki planu `docs/architecture/plans/ai.md` | 63 |
| Premium | `memory` | `nexus-memory` | wszystkie kroki planu `docs/architecture/plans/memory.md` | 92 |
| Premium | `workspace` | `nexus-workspace` | wszystkie kroki planu `docs/architecture/plans/workspace.md` (57) + dopłata obserwowalności 1,5 | 58,5 |
| Premium | `agents` | `nexus-agents` | wszystkie kroki planu `docs/architecture/plans/agents.md` | 58,5 |
| Premium | `builder` | `nexus-builder` | wszystkie kroki planu `docs/architecture/plans/builder.md` | 95,5 |
| Premium | `studio` | `nexus-studio` | wszystkie kroki planu `docs/architecture/plans/studio.md` | 86,5 |
| Premium | `video` | `nexus-video` (z `nexus-media-core`) | wszystkie kroki planu `docs/architecture/plans/video.md` | 69,5 |
| Premium | `audio` | `nexus-audio` | wszystkie kroki planu `docs/architecture/plans/audio.md` | 60,5 |
| | **Razem usługi Premium** | | | **713** |

Zmiany względem poprzedniej wersji planu: BFF z trasami powłoki i proxy do `nexus-agent` w modułach usług Premium (kroki „Wydzielenie interfejsu czatu do pakietu @nexus/ai”, „Interfejs „Pamięć””, „Interfejs aplikacji Workspace w powłoce Nexus Home i BFF”, „Interfejs w powłoce Nexus Home i BFF”, „Interfejs modułu Builder w powłoce Nexus Home i BFF”, „Interfejs modułu Studio w powłoce Nexus Home i BFF” oraz dwa kroki „Interfejs web/ i BFF” w planach video i audio), katalog biblioteki serwera wszystkich działów w Studio (krok „Biblioteka”), trasy udostępnień Cloud dla Workspace (krok „Trasy usługowe dla aplikacji”), uzupełnienia fundamentu (`platnosci`, `design`, `home`) i aplikacji Free z ujednolicenia 2026-10-04.

### 2.2 Tematy przekrojowe (liczone raz, poza sumami składników)

| Temat | Gdzie wykonywany | Osd | Uwaga |
|---|---|---|---|
| rozwiązanie „Wspólne dane i synchronizacja” (`docs/adr/0004-shared-data-and-sync.md`): szyna zdarzeń (wszystkie kroki rozdziału „Kroki wdrożenia”, 37,5) i kontrakt aplikacji Free (wszystkie kroki rozdziału „Kroki wdrożenia kontraktu”, 18) | `nexus-platform` (pakiety `events-*`, `app-contract-*`) | 55,5 | zespół kontraktu |
| rozwiązanie „Powiadomienia w ekosystemie Nexus” (`docs/adr/0007-notifications.md`, moduł `notifier`, wszystkie kroki) | `nexus-home` | 36 | poza 63,5 osd `home` |
| r14 cennik i lejek | `nexus-billing`, `nexus-website` | 24 | treść `catalog/cennik.json` przed krokiem „Katalog” w `docs/architecture/plans/billing.md` |
| rozwiązanie „Wsparcie i eksploatacja” (moduły `support`, `status`, `help`, runbooki) | `nexus-platform` | 60,5 | bez panelu operatora (liczony w krokach „Panel operatora — API” i „Panel operatora — interfejs” w `docs/architecture/plans/platform.md`) |
| rozwiązanie „Wyszukiwanie przekrojowe (Nexus Search)”: kroki poza repozytorium `search` | — | 2,5 | |
| rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” — klienci natywni (wszystkie kroki) | `home` 65, `platforma` 7, `one` 5, `ai` 6, `migracja` 1, aplikacje 9,5 | 93,5 | poza planami tych składników |
| rozwiązanie „Obserwowalność ekosystemu Nexus” (netto) | `platforma`, `home`, `migracja`, fundament, aplikacje Free | 67 | dopłaty w kroku „Obserwowalność” w `docs/architecture/plans/agent-nexus.md` i w planie `workspace` liczone w składnikach |
| rozwiązanie „Bezpieczeństwo i RODO ekosystemu Nexus” (netto) | `platforma` 45,5, `tozsamosc` 5,5, `home` 11,5, `platnosci` 2,5, `witryna` 4,5, Free 10, Premium 19, `design` + `migracja` 1 | 99,5 | piaskownica liczona wyłącznie w krokach „Zadania w tle”, „Jednostki przejściowe przebiegów i zadań”, „Izolacja trybu Kod i przeglądarki”, „Rejestr narzędzi z pakietów składników” i „Pakiety klienckie i biblioteka piaskownicy” w `docs/architecture/plans/agent-nexus.md` |
| rozwiązanie „Pamięć agenta między aplikacjami (Nexus Memory)”: styki pamięci w innych składnikach | aplikacje Free z katalogu zgód 7, `home` 3, `platforma` 1,5, `agent-nexus` 0,5 | 12 | `tozsamosc` (3), krok „Wejście Premium” w `docs/architecture/plans/search.md` (5), krok „Katalog cech” w `docs/architecture/plans/billing.md` (0,5) i krok „Interfejs `web/` i BFF” w `docs/architecture/plans/audio.md` (0,5) w planach składników (`docs/adr/0005-agent-memory-across-apps.md`, rozdział o nakładzie) |
| | **Razem tematy** | **450,5** | |

### 2.3 Suma

| Pozycja | Osd |
|---|---|
| fundament | 630,5 |
| aplikacje Free | 739 |
| usługi Premium | 713 |
| tematy przekrojowe | 450,5 |
| **Razem (wszystkie kroki planów)** | **2533** |
| etap przełączenia — **usunięty z planu** decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0; rozdział „Obecny system i start bez migracji”); pierwotnie 126,5 (+ 5 rezerwy migracji) | — |
| w tym naprawy obecnego systemu (kroki od „Serwer Caddy i diagnostyka” do „Porządek” oraz krok „Naprawy audytu 06 w obecnym potoku danaco-nexus” w `docs/architecture/plans/platform.md`; poza planem, wyłącznie na polecenie właściciela) | 8,5 |
| **Do wykonania w tym planie** | **2398** |
| wariant bez Nexus One na macOS i Androidzie (kroki „macOS x64/arm64” i „Android” po wydaniu Free) | 2365 |
| wariant bez kroków warunkowych „Indeks historii dla Nexus Search za zgodą” (decyzja „Historia Nexus One w Search”) i „Dokumenty dla Nexus Search” (decyzja „przepustki Wallet w Search”) | 2392,5 |

Poza sumą: krok warunkowy „Warunkowo” (KSeF, 6 osd, w `docs/architecture/plans/billing.md`; decyzja „VAT i tryb live Stripe”), zewnętrzny audyt kryptograficzny Nexus Password (3–6 tygodni kalendarzowych, koszt wykonawcy), rozmowy szyfrowane Nexus Chat (ok. 30 osd, decyzja „Rozmowy szyfrowane Nexus Chat”), stała obsługa Chromium (ok. 72 osd/rok desktop, 104 osd/rok z macOS i Androidem). Klony głosu (krok „Klony głosu za zgodą”, 5 osd) są w sumie; wydanie warunkowe (decyzja „Klony głosu”).

---

## 3. Etapy wykonania

Dni — wariant zalecany (rozdział „Obsada”).

| Etap | Zakres | Kroki | Dni | Kryterium zamknięcia (maszynowe) |
|---|---|---|---|---|
| **Przygotowanie** | decyzje właściciela z terminem „przed startem” w rozdziale „Decyzje właściciela”; konto GitHub; obsada; zatwierdzenie pakietów systemowych | krok „Konfiguracja GitHuba na obecnym koncie i planie” | przed dniem 0 | kontrola dokumentacji z `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu” — wynik pusty; decyzje z terminem „przed startem” zapisane w `nexus-platform/docs/decyzje/` |
| **Fundament techniczny** | `nexus-platform` (narzędzie `nexus-wydania`, kontrola jakości, szablon repozytorium, runnery, rejestr artefaktów, przedsionek składnika, promocja), środowiska i usługi wspólne, Caddy z rejestru, sekrety, `doctor`, Verdaccio i PEP 503, oba kroki kontraktów fundamentu w kodzie, szyna zdarzeń | kroki części eksploatacji od „Serwer Caddy i diagnostyka” do „Obserwowalność” oraz od „Kontrola zgodności dokumentacji i rejestru przed budową” do „Rejestr pakietów”; kroki części potoku wydań od „Naprawy audytu 06 w obecnym potoku danaco-nexus” do „Budowa główna” oraz „Pakiety npm i Python”; oba kroki kontraktów fundamentu w kodzie; sześć pierwszych kroków szyny zdarzeń od „Schematy” do „nexus-contract check-events w kontroli jakości nadawcy i konsumenta” | 0–56,5 | `nexus-wydania repozytorium sprawdz` zielone dla repozytorium próbnego; pierwszy składnik w kanale `wewnetrzna`; `npm view @nexus/design-tokens --registry=http://<adres rejestru npm>/` zwraca wersję; `nexus-doctor` zielony w `produkcja`, `test`, `przedsionek` |
| **Tożsamość, płatności, uprawnienia, system projektowy, Nexus Home** | `nexus-identity` (wydzielenie, rejestr klientów, oświadczenia planu, wymiana tokenu, MFA, passkeys, dostawcy, organizacje, usuwanie i eksport), `nexus-billing` (Stripe, księga kredytów, rezerwacje, uprawnienia), `nexus-design` 1.0, `nexus-home` (konto, `/zaloguj`, preferencje, rejestr aplikacji, powłoka, plan), budowa główna i przedsionek ekosystemu, kontrakt aplikacji Free 1.0 | kroki planu `docs/architecture/plans/identity.md` od „Repozytorium nexus-identity” do „Wymiana tokenu RFC 8693”; kroki części płatności od „Szkielet nexus-billing” do „Wydanie”; wszystkie kroki części uprawnień; kroki planu `docs/architecture/plans/design.md` od „Repozytorium nexus-design/kod z szablonu” do „Wydanie 1.0.0”; wszystkie kroki planu `docs/architecture/plans/home.md`; kroki „Przedsionek ekosystemu test.danaco-nexus.pl” i „Rejestr aplikacji i rozszerzeń w budowie głównej”; kroki szyny zdarzeń „Usunięcie” i „Eksport”; wszystkie kroki kontraktu aplikacji Free | 17–97,5 | token OIDC przedsionka z `nexus_plan` i `nexus_active`; `e2e-raport.json` przedsionka ekosystemu ≥ 8 scenariuszy, konto Free → 402 dla warstwy 3; `@nexus/design-*@1.0.0` w rejestrze; `npm view @nexus/app-contract@1.0.0` zwraca wersję |
| **Środowisko testerów z płatnościami live** | `beta.danaco-nexus.pl`: konto, logowanie, plan i zakup Stripe w trybie live; nowe konta testerów | kroki „Przedsionek ekosystemu test.danaco-nexus.pl”, „Wydanie” (tożsamość), „Wydanie” (Nexus Home), „Wydanie” (płatności) i „Wydanie” (uprawnienia) | 97,5 | zakup planu prawdziwą kartą na `beta.danaco-nexus.pl` → migawka uprawnień z planem ≤ 30 s; obecny system bez zmian (suma kontrolna wdrożenia `danaco-nexus` przed = po) |
| **Aplikacje Free** | 10 aplikacji, `notifier` (rozwiązanie „Powiadomienia w ekosystemie Nexus”), szyna i licznik w aplikacjach (kroki „Źródła Stalwarta”, „Źródło Nextclouda”, „Licznik” i „Silnik offline @nexus/jmap-sync”) | plany aplikacji Free; wszystkie kroki z `docs/adr/0007-notifications.md` | 17–146,5 | każda aplikacja: wydanie wewnętrzne (rozdział „Terminy wydań wewnętrznych (wariant zalecany)”) i wpis w `components.lock.json`; aplikacja dostępna testerom na `beta.danaco-nexus.pl`; E2E przepływów przekrojowych zielone; test „Free bez AI”: 0 żądań do hostów i tras warstwy 3 dla konta Free |
| **Agent Nexus i usługi Premium** | `nexus-agent` (API v1, start przebiegów i zadań bez kolejki, piaskownica — wszystkie 24 wymagania dla piaskownicy, rejestr narzędzi, konektory, punkty rozszerzeń, wygaszenie proxy modeli), `nexus-memory`, `nexus-ai`, `nexus-workspace`, `nexus-agents`, `nexus-builder`, `nexus-studio`, `nexus-video`, `nexus-audio`; klienci natywni (rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) | plany usług Premium; kroki klientów natywnych od „nexus-home/packages/native-bridge” do „19 repozytoriów z interfejsem” (bez kroku „nexus-mobile” dotyczącego zakupu w aplikacji) | 17–150,5 | `tests/piaskownica/` zielone na serwerze z `NEXUS_WYMAGAJ_PIASKOWNICY=1`; 9 wpisów Premium w `components.lock.json`; każde działanie `active` w `extensions/premium.json` ma rejestrację dostawcy (krok „nexus-contract validate-manifest, build-registry”) |
| **Sprzedaż w sklepach i nowa witryna dla testerów** | Google Play Billing i App Store w `nexus-billing` oraz w aplikacji „Nexus” (kroki „Sprzedaż w Google Play”, „Sprzedaż w App Store” i „nexus-mobile” dotyczący zakupu w aplikacji); nowa witryna na `beta.danaco-nexus.pl` (obecna `danaco-nexus.pl` bez zmian) | kroki „Sprzedaż w Google Play” i „Sprzedaż w App Store”; krok „nexus-mobile” dotyczący zakupu w aplikacji; kroki planu `docs/architecture/plans/website.md` od „Porządek repozytorium” do „Artefakt i promocja przez potok” oraz „Operacje SEO w nexus-website” | 68–161,5 | zakup testowy w Play i Sandbox App Store → plan w migawce; witryna na `test` z Lighthouse 100 |
| **Platformy dodatkowe** | Nexus One macOS i Android, klienci natywni w sklepach | kroki „macOS x64/arm64” i „Android”; kroki klientów natywnych w sklepach od „nexus-mobile, nexus-desktop” do „nexus-ai, nexus-mail, nexus-identity” | 133,5–164,5 | podpisane pakiety w kanale `stable`; wersje w ścieżkach testów sklepów |
| **Start bez migracji** | brak przenoszenia danych obecnych klientów; konta zakładane w 2.0 na pustych danych | rozdział „Obecny system i start bez migracji” | — | rozdział „Dane klientów” |

---

## 4. Kolejność składników i harmonogram

### 4.1 Kolejność zależności

```mermaid
flowchart LR
  P["nexus-platform<br/>potok, środowiska, kontrakty"] --> I["nexus-identity"]
  P --> B["nexus-billing"]
  P --> D["nexus-design"]
  P --> FK["szyna i kontrakt Free<br/>(nexus-platform, r04)"]
  B --> I
  I --> H["nexus-home<br/>(budowa główna)"]
  B --> H
  D --> H
  H --> T1(["testerzy: konto i płatności live<br/>dzień 97,5"])
  I --> F["aplikacje Free"]
  FK --> F
  I --> AG["nexus-agent"]
  B --> AG
  AG --> MEM["nexus-memory"]
  AG --> PR["ai, workspace, agents,<br/>builder, studio, video, audio"]
  MEM --> PR
  F --> PR
  PR --> T3(["9 usług Premium dla testerów<br/>dzień 150,5"])
  B --> SK(["sprzedaż w Google Play<br/>i App Store — dzień 161,5"])
  F --> T2(["10 aplikacji Free dla testerów<br/>dzień 146,5"])
```

Kolejność wejścia składników do `components.lock.json` (bez `danaco-nexus` — obecny system nie wchodzi do zamka nowego ekosystemu): `design` (pakiety) → `identity` → `billing` → `home` → `website` → `cloud` → `calendar`, `wallet`, `mail` → `contacts`, `photos`, `search`, `one`, `chat`, `password` → `agent`, `memory`, `video`, `builder`, `agents`, `workspace`, `audio`, `studio`, `ai`.

### 4.2 Obsada

Harmonogram policzono metodą listową (załącznik „Metoda harmonogramu”) dla 546 kroków planów składników i rozwiązań „Wspólne dane i synchronizacja”, „Powiadomienia w ekosystemie Nexus”, „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” (2125,5 osd; bez etapu przełączenia i napraw obecnego systemu) w trzech wariantach obsady. Wykonawca oznacza jedno stanowisko pracujące pełny dzień roboczy nad jednym krokiem naraz.

| Plan | Wariant ograniczony (39) | Wariant podstawowy (43) | **Wariant zalecany (47)** |
|---|---|---|---|
| fundament (`platforma` E 1, W 2, K 1; `tozsamosc` 2; `platnosci` P 1, U 1; `design` 2; `home` 2; `witryna` 2; `migracja` 1) | 15 | 15 | 15 |
| r04 (szyna 1, kontrakt aplikacji Free 1) | 2 | 2 | 2 |
| r07 (`notifier`) | 1 | 1 | 1 |
| `mail`, `one` | 1, 1 | 2, 2 | 2, 2 |
| `cloud`, `calendar`, `password`, `search` | po 1 | po 1 | **po 2** |
| `photos`, `contacts`, `wallet`, `chat` | po 1 | po 1 | po 1 |
| `agent-nexus` | 2 | 2 | 2 |
| `memory`, `builder` | po 1 | po 2 | po 2 |
| `ai`, `workspace`, `agents`, `studio`, `video`, `audio` | po 1 | po 1 | po 1 |
| r09 | 1 | 1 | 1 |
| Razem w harmonogramie | 39 | 43 | 47 |
| zespół przekrojowy poza harmonogramem (r12, r13, r14, r15, r05, r06: 265,5 osd) | 2 | 2 | 2 |

### 4.3 Wyniki harmonogramu (dzień roboczy zakończenia)

| Punkt | Ograniczony (39) | Podstawowy (43) | **Zalecany (47)** |
|---|---|---|---|
| fundament techniczny | 55 | 55 | **55** |
| kontrakt kredytów dla usług Premium (krok „Paczka kontraktowa dla usług Premium”) | 48 | 48 | **48** |
| płatności i uprawnienia | 89,5 | 89,5 | **89,5** |
| jedno OIDC (krok „Wydanie” w `docs/architecture/plans/identity.md`) | 80,5 | 80,5 | **80,5** |
| ekosystem na `test`, kontrakt Free 1.0 | 92 | 92 | **92** |
| Nexus Home z powłoką | 97,5 | 97,5 | **97,5** |
| testerzy: konto, plan i płatności live na `beta.danaco-nexus.pl` | 97,5 | 97,5 | **97,5** |
| Agent Nexus: API v1 i zadania | 92,5 | 92,5 | **92,5** |
| Agent Nexus w produkcji wewnętrznej | 105,5 | 105,5 | **105,5** |
| pierwsza aplikacja Free w produkcji wewnętrznej (Cloud) | 119 | 119 | **103** |
| punkty rozszerzeń Premium | 96,5 | 96,5 | **96,5** |
| sprzedaż w Google Play i App Store | 161,5 | 161,5 | **161,5** |
| 10 aplikacji Free dla testerów | 194,5 | 177,5 | **146,5** |
| 9 usług Premium w produkcji wewnętrznej | 164,5 | 150,5 | **150,5** |
| 9 usług Premium i nowa witryna dla testerów | 164,5 | 150,5 | **150,5** |
| koniec całości | 212,5 | 178,5 | **164,5** |

W wariancie zalecanym: testerzy kupują plany prawdziwymi kartami po ok. 4,6 miesiąca, 10 aplikacji Free dla testerów po ok. 7 miesiąca, sprzedaż w sklepach gotowa po ok. 7,7 miesiąca, usługi Premium dla testerów po ok. 7,2 miesiąca, całość z klientami natywnymi po ok. 7,8 miesiąca. Obecny system działa przez cały ten czas.

### 4.4 Oczekiwania kalendarzowe (poza harmonogramem listowym)

| Oczekiwanie | Gdzie | Wpływ na termin w wariancie zalecanym |
|---|---|---|
| zewnętrzny audyt kryptograficzny Nexus Password 3–6 tygodni | od kroku „Model zagrożeń, przygotowanie i obsługa zewnętrznego audytu kryptograficznego” (dzień 128,5) | wydanie Password testerom bez zmian; wydanie publiczne po raporcie audytu (etap przełączenia) |
| weryfikacja kart sklepów i aplikacji (Google Play, App Store) | kroki „nexus-mobile, nexus-desktop” (sklepy) i „nexus-mobile” (zakup w aplikacji) | dni kalendarzowe sklepów poza harmonogramem; sprzedaż w sklepach po zatwierdzeniu wersji |
| oczekiwania etapu przełączenia (okna w niedziele, 14 dni podwójnego działania, 30 dni witryny) | rozdział „Obecny system i start bez migracji” | poza tym planem |

### 4.5 Pasma prac (wariant zalecany)

| Składnik | Dni | 0–20 | 20–40 | 40–60 | 60–80 | 80–100 | 100–120 | 120–140 | 140–160 | 160–180 |
|---|---|---|---|---|---|---|---|---|---|---|
| `platforma` | 0–98,5 | ■ | ■ | ■ | ■ | ■ |  |  |  |  |
| szyna i kontrakt Free (rozwiązanie „Wspólne dane i synchronizacja”) | 11–103,5 | ■ | ■ | ■ | ■ | ■ | ■ |  |  |  |
| `tozsamosc` | 23–93 |  | ■ | ■ | ■ | ■ |  |  |  |  |
| `platnosci` | 23–96 |  | ■ | ■ | ■ | ■ |  |  |  |  |
| `design` | 17–121 | ■ | ■ | ■ | ■ | ■ | ■ | ■ |  |  |
| `home` | 23–97,5 |  | ■ | ■ | ■ | ■ |  |  |  |  |
| `witryna` | 0–98 | ■ | ■ | ■ | ■ | ■ |  |  |  |  |
| `notifier` (rozwiązanie „Powiadomienia w ekosystemie Nexus”) | 28–128,5 |  | ■ | ■ | ■ | ■ | ■ | ■ |  |  |
| `mail` | 17–122 | ■ | ■ | ■ | ■ | ■ | ■ | ■ |  |  |
| `one` | 17–158,5 | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ |  |
| `cloud` | 17–105 | ■ | ■ | ■ | ■ | ■ | ■ |  |  |  |
| `chat` | 17–139,5 | ■ | ■ | ■ | ■ | ■ | ■ | ■ |  |  |
| `calendar` | 32–116,5 |  | ■ | ■ | ■ | ■ | ■ |  |  |  |
| `contacts` | 32–127,5 |  | ■ | ■ | ■ | ■ | ■ | ■ |  |  |
| `password` | 57–146,5 |  |  | ■ | ■ | ■ | ■ | ■ | ■ |  |
| `photos` | 17–128 | ■ | ■ | ■ | ■ | ■ | ■ | ■ |  |  |
| `wallet` | 83,5–119,5 |  |  |  |  | ■ | ■ |  |  |  |
| `search` | 83,5–130 |  |  |  |  | ■ | ■ | ■ |  |  |
| `agent-nexus` | 17–115,5 | ■ | ■ | ■ | ■ | ■ | ■ |  |  |  |
| `memory` | 78,5–137 |  |  |  | ■ | ■ | ■ | ■ |  |  |
| `builder` | 17–126,5 | ■ | ■ | ■ | ■ | ■ | ■ | ■ |  |  |
| `agents` | 78,5–135 |  |  |  | ■ | ■ | ■ | ■ |  |  |
| `video` | 17–128 | ■ | ■ | ■ | ■ | ■ | ■ | ■ |  |  |
| `audio` | 26–136,5 |  | ■ | ■ | ■ | ■ | ■ | ■ |  |  |
| `studio` | 17–149 | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ |  |
| `ai` | 78,5–150,5 |  |  |  | ■ | ■ | ■ | ■ | ■ |  |
| `workspace` | 17–140,5 | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ |  |
| klienci natywni (rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) | 17–164,5 | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ |

Pasmo obejmuje okres od pierwszego do ostatniego kroku składnika, łącznie z oczekiwaniem na zależności i krokami po wydaniu (wygaszenia, dokumentacja).

### 4.6 Terminy wydań wewnętrznych (wariant zalecany)

| Aplikacja Free | Wydanie wewnętrzne | Krok | Usługa Premium | Wydanie wewnętrzne | Krok |
|---|---|---|---|---|---|
| Cloud | 103 | krok „Wydanie” (`docs/architecture/plans/cloud.md`) | Agent Nexus | 105,5 | krok „Potok wydań” (`docs/architecture/plans/agent-nexus.md`) |
| Calendar | 113,5 | krok „Wydanie” (`docs/architecture/plans/calendar.md`) | Memory (bez indeksowania danych aplikacji) | 125,5 | krok „Wydanie” (`docs/architecture/plans/memory.md`) |
| Wallet | 117,5 | krok „Wydanie” (`docs/architecture/plans/wallet.md`) | Video | 128 | krok „Obserwowalność” (`docs/architecture/plans/video.md`) |
| Mail | 118 | krok „Wydanie” (`docs/architecture/plans/mail.md`) | Builder | 126,5 | krok „Wydanie” (`docs/architecture/plans/builder.md`) |
| Contacts | 123 | krok „Wydanie” (`docs/architecture/plans/contacts.md`) | Memory — indeksowanie danych aplikacji (drugie wydanie) | 137 | krok „Indeksowanie danych aplikacji Free po zgodzie `mode=indexed`” (`docs/architecture/plans/memory.md`) |
| Photos | 126,5 | krok „Wydanie” (`docs/architecture/plans/photos.md`) | Agents | 135 | krok „Potok wydań według sekcji „Wydanie”” (`docs/architecture/plans/agents.md`) |
| Search | 129 | krok „Wydanie” (`docs/architecture/plans/search.md`) | Workspace | 139 | krok „Potok wydań” (`docs/architecture/plans/workspace.md`) |
| One (desktop Linux i Windows) | 133,5 | krok „Potok wszystkich artefaktów do produkcji publicznej” (`docs/architecture/plans/one.md`) | Audio | 136,5 | krok „Obserwowalność, `doctor`” (`docs/architecture/plans/audio.md`) |
| Chat | 138,5 | krok „Wydanie” (`docs/architecture/plans/chat.md`) | Studio | 149 | krok „Wydanie” (`docs/architecture/plans/studio.md`) |
| Password | 141,5 (publicznie po raporcie audytu) | krok „Wydanie do produkcji wewnętrznej” (`docs/architecture/plans/password.md`) | AI | 150,5 | krok „Potok wydań” (`docs/architecture/plans/ai.md`) |

Fundament: krok „Wydanie 1.0.0” (`docs/architecture/plans/design.md`) — 61,5; krok „Wydanie” (`docs/architecture/plans/identity.md`) — 80,5; krok „Wydanie” części płatności (`docs/architecture/plans/billing.md`) — 95; krok „Wydanie” części uprawnień — 96; krok „Wydanie” (`docs/architecture/plans/home.md`) — 97,5.

### 4.7 Tryb wykonania: orkiestracja agentów (decyzja „Obsada”, 04.10.2026)

Plan wykonują agenci Claude Code uruchamiani orkiestracją (narzędzie Workflow) z konta `admin`. Harmonogram z rozdziałów od „Obsada” do „Terminy wydań wewnętrznych (wariant zalecany)” wyznacza kolejność i równoległość; „dzień” harmonogramu jest jednostką szacunku i priorytetu, nie dniem kalendarza. Oczekiwania kalendarzowe z rozdziału „Oczekiwania kalendarzowe (poza harmonogramem listowym)” (cień płatności 7 dni, okna w niedziele, audyt Password, 14 dni podwójnego działania) obowiązują w czasie rzeczywistym.

| Element | Ustalenie |
|---|---|
| Liczba agentów naraz | do 47 — jedno stanowisko z tabeli w rozdziale „Obsada” = jeden agent; orkiestrator nie uruchamia więcej niż 47 kroków jednocześnie (limit konta: `CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS`) |
| Model | Sonnet 5.5 dla wszystkich kroków; przegląd wyglądu przy kamieniach (porównanie zrzutów ze wzorcami, ocena czytelności i spójności) — osobny agent przeglądu; plan podaje dla każdego kroku zakres, pliki, zależności i kryteria, więc agent nie projektuje, tylko wykonuje |
| Jednostka pracy | jeden krok planu składnika (`<składnik>.<nn>`, `platforma.E/W/K<nn>`, `rNN.<nn>`); krok dostępny, gdy wszystkie jego zależności mają stan `zakonczony` |
| Wejście agenta (mało czytania, dużo pisania) | wiersz kroku z planu składnika, wskazane w nim rozdziały architektury (wycinki, nie całe pliki), rozstrzygnięcia wiążące z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”) potrzebne krokowi, stan z `state/<krok>.json`; orkiestrator składa to wejście, agent nie przegląda całej dokumentacji |
| Długość przebiegu | krok do 2 osd — jeden przebieg agenta; krok dłuższy — agent najpierw zapisuje w `state/<krok>.json` listę etapów (każdy ≤ 150 zmienionych linii kodu i kończy się commitem z zielonym `danaco-quality-check --quality`), potem wykonuje je po kolei w jednym przebiegu albo w kolejnych |
| Zapis na bieżąco | kod — w drzewie roboczym `worktrees/<krok>/` (`git worktree` repozytorium składnika, gałąź `krok/<krok>`), commit po każdym etapie; stan — `state/<krok>.json` (`krok`, `stan`: `oczekuje`/`w_toku`/`do_weryfikacji`/`zakonczony`/`zablokowany`, `galaz`, `ostatni_commit`, `etapy[]`, `blokada`); dziennik — dopisywany po każdym etapie `logs/<krok>.md` (co zrobione, co dalej); jeden plik stanu na krok, więc 47 agentów nie pisze do wspólnego pliku |
| Miejsce | `<korzeń projektu>/build/workspace/` (`state/`, `logs/`, `worktrees/`, `README.md` katalogu); repozytoria wewnętrzne aplikacji `<korzeń projektu>/<element>/kod` |
| Kontrola w trakcie pracy (decyzja właściciela 04.10.2026) | trzy poziomy z `docs/architecture/platform.md` (rozdział „Trzy poziomy kontroli (decyzja właściciela 04.10.2026)”): po każdej małej zmianie `danaco-quality-check` (≤ 5 s), przy każdym commicie etapu wszystkie testy jednostkowe repozytorium (`danaco-quality-check --full`) i `danaco-quality-check --quality` (razem ≤ 5 s, etap ≤ 150 zmienionych linii kodu), pełna kontrola jakości CI tylko raz na PR (≤ 400 zmienionych linii kodu); agent nie przechodzi do następnej zmiany przy czerwonym wyniku; pliki ≤ 400 linii, funkcje ≤ 60 linii, komponenty po jednym na plik (`docs/architecture/overview.md`, załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”) |
| Zakończenie kroku | krok z interfejsem: agent uruchamia aplikację na podglądzie PR, przechodzi ekrany w przeglądarce i dołącza zrzuty (kontrola „Działa i wygląda” — rozstrzygnięcie wiążące „Działa i wygląda — warunek ukończenia każdego kroku z interfejsem”); bez zielonej kontroli „Działa i wygląda” krok nie jest ukończony; agent uruchamia kryteria z kolumny „Kryterium”, otwiera PR do `main` (`gh pr create`; krok dłuższy — kilka PR, każdy ≤ 400 linii), ustawia `do_weryfikacji`; po zielonym CI i scaleniu orkiestrator ustawia `zakonczony` i usuwa drzewo robocze kroku |
| Przerwanie sesji | utrata sesji nie traci pracy: commity i pliki stanu są na dysku. Właściciel przełącza konto, uruchamia nową sesję, przejmuje sesję (`/sesja-przejmij <id>`) i poleca kontynuację orkiestracji. Nowy orkiestrator czyta `stan/`: kroki `w_toku` wznawia od ostatniego etapu (`ostatni_commit`, `logs/<krok>.md`), kroki `do_weryfikacji` sprawdza na GitHubie, potem dobiera kolejne kroki dostępne. Wznowienie Workflow `resumeFromRunId` działa tylko w tej samej sesji, dlatego jedynym źródłem stanu jest `stan/` |
| Kroki wymagające właściciela | decyzje z rozdziału „Decyzje właściciela”, zatwierdzenie pakietów straży pakietów (`sudo danaco-zatwierdz-pakiet`), DNS, tryb live Stripe, umowy i audyty zewnętrzne, akceptacja treści witryny 1:1 — agent ustawia `zablokowany` z opisem w `blokada`, orkiestrator pracuje dalej nad pozostałymi krokami i zbiera blokady w raporcie |
| Kontrola kamieni i pokazy | po każdym kamieniu (rozdział „Kamienie milowe”) orkiestrator sprawdza kryteria kamienia, zapisuje wynik w `logs/milestones.md` i publikuje pokaz dla właściciela (`nexus-wydania ekrany pokaz`): strona ze zrzutami wszystkich gotowych ekranów i odnośnikiem do `test.danaco-nexus.pl`; uwagi właściciela z pokazu trafiają jako kroki poprawek przed następnym kamieniem |

Pierwsza orkiestracja (etap „Przygotowanie”) zakłada `<korzeń projektu>/build/workspace/` z `README.md` i pliki `state/<krok>.json` ze stanem `oczekuje` dla 609 kroków harmonogramu i kroków tematów przekrojowych.

---

## 5. Ścieżka krytyczna

Łańcuchy wiążące odtworzono wstecz od kroku docelowego: poprzednikiem jest zależność kończąca się w dniu startu kroku albo — gdy krok czekał na wolnego wykonawcę — poprzedni krok tej samej puli.

### 5.1 Do testerów z płatnościami live (dzień 97,5)

Kroki części eksploatacji planu platformy: „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko”, „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/”, „Szkielet nexus-platform”, „serwer/: programy z przypiętymi sumami”, „Sekrety”, „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć”, „Miejsca klucza podpisu i tokenów”, „Jednostki runnerów jednorazowych z limitami”, „Klaster PostgreSQL testowy CI” — klaster przedsionków, szkielet `nexus-platform`, sekrety, runnery (0–20; jeden wykonawca części eksploatacji) → kroki części potoku wydań „Runnery własne GitHuba”, „Artefakt i rejestr”, „Przedsionek repozytorium”, „Promocja do produkcji wewnętrznej”, „Budowa główna” — runnery, artefakty, przedsionek, promocja, budowa główna (20–45) → krok „Caddy: jedno źródło” (Caddy z rejestru, 45–48) → kroki płatności „Webhooki” i „Subskrypcje” (48–59) → kroki uprawnień „Silnik migawki dla stanów konta i subskrypcji”, od „API 2.6” do „Biblioteka nexus-entitlements” i „Reguła zakresów i przypadki oświadczeń dla nexus-identity” — uprawnienia (59–74,5) → krok „Oświadczenia planu” (74,5–78,5) → kroki `docs/architecture/plans/home.md` „Preferencje wspólne”, „Eksport i usunięcie konta”, „Pakiet @nexus/preferences-client”, „Testy E2E Playwright”, „Wydanie” — konto, plan i budowa główna (78,5–97,5). Równolegle kroki płatności „Obserwowalność i kontrole” i „Wydanie” — wydanie `nexus-billing` (do dnia 95).

### 5.2 Do 10 aplikacji Free dla testerów (dzień 146,5)

Łańcuch z rozdziału „Do testerów z płatnościami live (dzień 97,5)” do kroku „Reguła zakresów i przypadki oświadczeń dla nexus-identity” → kroki uprawnień „Biblioteka @nexus/entitlements”, „Testy kontraktowe uprawnień dla każdej aplikacji”, „Migracja oświadczeń bez zrywania Nexus One. Etap A” (74,5–83,5) → kroki `docs/architecture/plans/one.md` „Uwierzytelnianie wyłącznie tokenami Nexus Home i kontrola zdrowia”, „Przeglądarka”, „Nowa karta i panel boczny jako nośnik ekosystemu”, „Kontrakt REST dla Nexus Password” (83,5–105,5) → kroki `docs/architecture/plans/password.md` od „apps/api” do „Budowa główna i produkcja publiczna” (105,5–146,5).

### 5.3 Do 9 usług Premium dla testerów (dzień 150,5)

Łańcuch z rozdziału „Do testerów z płatnościami live (dzień 97,5)” do kroku „Oświadczenia planu” → kroki `docs/architecture/plans/memory.md` „Repozytorium nexus-memory…”, „Schemat memory” i „Zgody i punkt decyzji” (78,5–94,5) → kroki `docs/architecture/plans/agent-nexus.md` „Konektory danych aplikacji Free”, „Potok wydań”, „Rejestr trybów ModeSpec” (94,5–107,5) → cały plan `ai` jednym wykonawcą (107,5–150,5).

### 5.4 Do końca całości (dzień 164,5)

Łańcuch z rozdziału „Do testerów z płatnościami live (dzień 97,5)” do kroku „Kontekst powłoki i API wewnętrzne powłoki” → klienci natywni (kroki od „nexus-home/packages/native-bridge” do „nexus-home”), zakup w aplikacji — krok „nexus-mobile” (157,5–161,5), sklepy — kroki „nexus-mobile, nexus-desktop” i „nexus-ai, nexus-mail, nexus-identity” (do dnia 164,5); jeden wykonawca klientów natywnych. Równolegle krok „Android” Nexus One (133,5–158,5).

### 5.5 Skrócenie ścieżek (do decyzji przy obsadzie)

Wyniki przeliczenia harmonogramu z dodatkowymi wykonawcami (wariant zalecany jako podstawa):

| Działanie | Testerzy z płatnościami | 10 aplikacji Free dla testerów | 9 usług Premium dla testerów | Koniec | Nowe ograniczenie |
|---|---|---|---|---|---|
| bez zmian (47) | 97,5 | 146,5 | 150,5 | 164,5 | — |
| drugi wykonawca `ai` (48) | 97,5 | 146,5 | 149 | 164,5 | okno przełączenia migracji: chmura, AI, strony, witryna (poza planem 2.0): łańcuch `nexus-agent` → `ai` |
| drugi wykonawca `ai` i drugi `workspace` (49) | 97,5 | 146,5 | 149 | 164,5 | jw. — `workspace` nie leży na ścieżce |
| drugi wykonawca `photos` (48) | 97,5 | 146,5 | 150,5 | 164,5 | `photos` nie leży na ścieżce |
| drugi wykonawca części eksploatacji platformy (48) | 94 | 143 | 147 | 161 | łańcuch `nexus-billing` → uprawnienia → Nexus Home |
| drugi wykonawca `nexus-billing` część płatności (48) | 97,5 | 146,5 | 150,5 | 164,5 | kontrakt kredytów dla usług Premium w dniu 42,5 zamiast 48 |
| drugi wykonawca części płatności i drugi `ai` (49) | 97,5 | 146,5 | 149 | 164,5 | jw. |
| `ai`, `workspace`, `photos` po dwóch i drugi wykonawca części eksploatacji (51) | 94 | 143 | 145,5 | 161 | łańcuch Password i Nexus One |

Wniosek: drugi wykonawca części eksploatacji platformy przyspiesza wszystkie kamienie o ok. 3,5 dnia; drugi wykonawca `ai` przyspiesza usługi Premium; drugi wykonawca części płatności przyspiesza kontrakt kredytów dla usług Premium. Koniec całości wyznacza jeden wykonawca klientów natywnych.

---

## 6. Potok repozytoriów

### 6.1 Przepływ: składnik → przedsionek → produkcja wewnętrzna → budowa główna → przedsionek ekosystemu → produkcja publiczna

| Etap | Miejsce | Warunek przejścia (maszynowy) | Polecenie | Cofnięcie |
|---|---|---|---|---|
| 1. Gałąź kroku | gałąź kroku w repozytorium wewnętrznym aplikacji `nexus-<aplikacja>/kod` | kontrola jakości zielona (kontrole 1–24, 28–31 i 33 „działa i wygląda”, w tym „Free bez AI” z `nexus-platform/contracts/free-bez-ai.json` dla 16 repozytoriów warstw 1, 2, 4 oraz kontrola `wycofane-nazwy`) | `repozytorium/wydania/budowa/kontrola-kroku.sh` na serwerze (kontrola jakości każdej części aplikacji) | porzucenie gałęzi kroku |
| 2. `main` | `main` repozytorium wewnętrznego aplikacji po scaleniu lokalnym (bez PR i bez GitHuba) | zielona kontrola jakości wszystkich części aplikacji na tym samym commicie, pełne testy z kontrolą liczby, kontrole 25–27 | `repozytorium/wydania/budowa/scal-krok.sh` (scalenie, potem `git subtree` do `repozytorium/<element>` i wypchnięcie `repozytorium danaco-nexus-2.0`) | `git revert` w `nexus-<aplikacja>/kod` |
| 3. Przyjęcie | `<katalog wydań>/incoming/ready/` → `rejestr/skladniki/<id>/wersje/<RRRRMMDD>-<GGMMSS>-<commit>/` | commit na `main` repozytorium wewnętrznego aplikacji, kontrola jakości `success`, sumy, podpis, manifest wersji 1 | `nexus-wydania przyjmij`; zdarzenie `platform.release.accepted` | wersja nieprzyjęta, `platform.release.rejected` |
| 4. Przedsionek składnika | `<id>.przedsionek.danaco-nexus.pl`, środowisko `przedsionek`, baza `nexus_<id>_przedsionek` | migracje `expand` kod 0, `GET /health/ready` 200, sondy publiczne 200, logowanie kontem testowym, obserwacja ≥ 30 min, E2E repozytorium | `nexus-wydania przedsionek <id> <wersja>` → `nexus-platform uslugi migruj`, `uslugi przelacz --srodowisko przedsionek`; `platform.release.staged` | `nexus-wydania przedsionek <id> <poprzednia>` |
| 5. Produkcja wewnętrzna | kanał `rejestr/skladniki/<id>/kanaly/wewnetrzna`; pakiety `latest` w Verdaccio i PEP 503 | warunki 4, podpis, zgodność kontraktów z kanałami `wewnetrzna` pozostałych, `consumes` w `wydane.jsonl` | `nexus-wydania promuj`; `platform.release.promoted` | `nexus-wydania wewnetrzna cofnij <id> [N]` |
| 6. Budowa główna | zmiana wpisu aplikacji w zamek ekosystemu `components.lock.json` w `materialy/potok/wydania/ecosystem/` | `nexus-wydania ekosystem sprawdz` (zakresy, `oasdiff`, pakiety `same_major`, `consumes` bez `free-bez-ai`, zgodność `nexus-media-core` w `video` i `audio` — `docs/adr/0011-repository-and-release-pipeline.md`, wymaganie „identyczna wersja pakietu `nexus-media-core` w `consumes` składników `video` i `audio`”), `registry/apps.json` i `registry/extensions.json` zgodne ze schematami, `caddy validate` | `nexus-wydania ekosystem sprawdz`, `nexus-wydania ekosystem zloz` → `rejestr/ekosystem/wersje/<wersja>/` | poprzednia wersja zamka |
| 7. Przedsionek ekosystemu | `test.danaco-nexus.pl` (wariant poddomen: `<id>.test.danaco-nexus.pl`), środowisko `test`, kanał `rejestr/ekosystem/kanaly/test` | `uslugi przelacz --zamek` dla każdej zmiany, gotowość i dym wszystkich składników z logowaniem, E2E przekrojowe 100% (w tym „Free bez AI”: 0 żądań do warstwy 3), kontrakty, dostępność, Lighthouse, obserwacja ≥ 30 min | `nexus-wydania ekosystem test`; `platform.ecosystem.staged` | poprzednia wersja ekosystemu w kanale `test` |
| 8. Produkcja publiczna | `danaco-nexus.pl` i poddomeny, środowisko `produkcja`, kanał `rejestr/ekosystem/kanaly/produkcja` | warunki 7, podpisy, `website-cennik-zgodny`, akceptacja witryny właściciela (`rejestr/skladniki/website/akceptacje/<wersja>.json`) przy zmianie treści | `nexus-wydania ekosystem promuj`; `platform.ecosystem.promoted` | automatycznie przy porażce dymu (`platform.ecosystem.rolled_back`); ręcznie `nexus-wydania ekosystem cofnij [N]` albo `--skladnik <id>` |
| 9. Klienci natywni | kanały serwera aktualizacji Nexus One `dev` → `beta` → `stable` (10 → 50 → 100%) | etapy 4, 5, 8 | `update-server catalog publish\|rollout` | `rollback_allowed`, wstrzymanie wdrażania |

Zasady wspólne: wydania wyłącznie z `main` repozytorium wewnętrznego aplikacji po zielonej kontroli jakości, jednostką wydania jest cała aplikacja (`docs/architecture/overview.md`, rozstrzygnięcie „Wydanie całej aplikacji”); wersje tylko w rejestrze, w środowisku wyłącznie dowiązanie `biezaca`; migracje schematu `expand`/`contract`; trasy Caddy wyłącznie z `nexus-platform/uslugi/skladniki.json`; sekrety w `aplikacja/srodowiska/<srod>/<id>/sekrety/` (`LoadCredential`).

### 6.2 Pliki potoku w każdym repozytorium składnika

| Plik | Treść | Źródło |
|---|---|---|
| `nexus-release.toml` | rodzaj artefaktu (`service`, `web`, `package`, `client`, `tool`, `ecosystem`), `provides`, `requires`, `consumes`, profil kontroli jakości | szablon `nexus-wydania repozytorium zaloz` (krok „Szkielet repozytorium”) |
| `.python-version` = `3.12`, `.nvmrc` | wersje z `wersje-narzedzi.toml` | `docs/architecture/overview.md`, załącznik „Wersje narzędzi” |
| `extensions/premium.json` (aplikacje Free, Nexus Home) / `extensions.json` (usługi Premium) | deklaracje miejsc i rejestracje działań | krok „Schemat deklaracji `premium-extensions.schema.json`”, `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium” |
| `app.manifest.json` | wpis rejestru aplikacji (nazwa produktu, `url`, ikona, warstwa) | krok „schemat rejestru aplikacji, szablon `app.manifest.json`”, załącznik „Rejestr aplikacji” |
| `openapi/openapi.json`, `contracts/zdarzenia/*.v1.json` | kontrakt API i zdarzeń | kroki „`nexus-platform/contracts/`” i „Rejestr typów” |
| `deploy/` | szablony jednostek `danaco-nexus-<id>[-<rola>]` z wariantami `-przedsionek` i `-test` | krok „Miejsca dla aplikacji Free i usług Premium (19 składników), wyłącznie własne instancje Nexusa 2.0” |

### 6.3 Repozytoria i źródła

| Repozytorium | Warstwa | Źródło | Stan dziś |
|---|---|---|---|
| `nexus-home` | 1 | nowe + `danaco-nexus/frontend/src/portal`, `api/modules/konto.py`, `urzadzenia.py` | nie istnieje |
| `nexus-identity` | 1 | wydzielenie `backend/nexus/oidc`, `api/auth.py`, `portal/konta.py` z historią | nie istnieje |
| `nexus-platform` | 4 | wydzielenie `deploy/` (wydania, systemd, serwer), `doctor.py`, `kontrole/`; wzorce `nexus-mail-infra`, `nexus-mail-admin`, `nexus-infra/update-server` | nie istnieje |
| `nexus-billing` | 4 | wydzielenie `backend/nexus/platnosci`, `lejek/` | nie istnieje |
| `nexus-design` | 4 | scalenie `marka/` + `design-tokens/`, `nexus-design-system`, `packages/design-system` | nie istnieje |
| `nexus-website` | 4 | zmiana nazwy `danaco-nexus-witryna` | istnieje |
| `nexus-mail` | 2 | 6 repozytoriów `nexus-mail-*` (import poddrzew) + `skrzynki/`, `deploy/poczta` | brak zdalnego |
| `nexus-one` | 2 | `nexus-one-1` (linia wiążąca) + `nexus-one-2/dist`, budowa Windows | istnieje |
| `nexus-cloud` | 2 | `api/modules/cloud.py`, `cloud_service.py`, `chmura_konta.py`, `deploy/chmura` | nie istnieje |
| `nexus-calendar`, `nexus-contacts` | 2 | Nexus Mail F8 (JMAP), `api/modules/kalendarz.py` | nie istnieją |
| `nexus-photos`, `nexus-password`, `nexus-wallet`, `nexus-chat`, `nexus-search` | 2 | nowe (wzorce wskazane w planach) | nie istnieją |
| `nexus-agent`, `nexus-ai`, `nexus-memory`, `nexus-workspace`, `nexus-agents`, `nexus-builder`, `nexus-studio`, `nexus-video`, `nexus-audio` | 3 | wydzielenie z `danaco-nexus` | nie istnieją |
| `nexus-mobile`, `nexus-desktop` | — | decyzja „Repozytoria klientów natywnych” (wariant C) | — |

Archiwizowane po przeniesieniu: `danaco-nexus` (monolit), `nexus-mail-accounts`, `nexus-mail-copilot`, `nexus-mail-admin`, `nexus-mail-infra` (tylko do odczytu; archiwizacja repozytoriów Nexusa 1.0 wymaga osobnej decyzji właściciela i nie należy do kroków planu); w `nexus-one` usuwane moduły `nexus-cloud`, `nexus-copilot`, `nexus-design-system` i funkcje kont `nexus-account`.

---

## 7. Obecny system i start bez migracji

**Decyzja właściciela 04.10.2026:** obecny system (`danaco-nexus.pl`, Nexus AI, jego dane, poczta i płatności) działa dalej bez zmian i służy testerom. Nexus 2.0 powstaje obok, w nowych repozytoriach i na `beta.danaco-nexus.pl`. **Decyzja właściciela 07.10.2026:** Nexus 2.0 jest samodzielny i startuje bez migracji danych z Nexusa 1.0; nie ma etapu przełączenia ani okien przenoszenia danych. Kroki zapisane w planach składników jako migracja danych z Nexusa 1.0 (wszystkie kroki planu składnika `migracja` i kroki okien przełączenia) są materiałem informacyjnym: nie wchodzą do harmonogramu i nie są zależnością żadnego kroku.

Poza planem (wyłącznie na polecenie właściciela, bo zmieniają obecny system): naprawy audytu 06 w `danaco-nexus` — kroki od „Serwer Caddy i diagnostyka” do „Porządek” oraz krok „Naprawy audytu 06 w obecnym potoku danaco-nexus” w `docs/architecture/plans/platform.md` (8,5 osd).

### 7.1 Projekty → składniki

| Projekt dziś | Co przechodzi | Dokąd | Kiedy (krok, dni wariantu zalecanego) |
|---|---|---|---|
| Nexus AI (`danaco-nexus`) — OIDC, logowanie, konta portalu, urządzenia | `oidc/*`, `api/auth.py`, `portal/konta.py`, `models/oidc.py` | `nexus-identity` | krok „Przeniesienie kodu bez zmiany zachowania” (40–46) |
| Nexus AI — płatności | `platnosci/` (Stripe REST, plany, kredyty, Grupa — wygasa), `lejek/`, `frontend/src/platnosci` | `nexus-billing`, `nexus-home/features/plan` | kroki „Szkielet nexus-billing” i „Klient Stripe i podpis” (23–28,5), krok „Plan i płatności w features/plan” (59–64) |
| Nexus AI — wydania i serwer | `deploy/wydania`, `deploy/systemd`, `deploy/serwer`, `instalacja.sh`, `doctor.py` | `nexus-platform` | kroki „Szkielet nexus-platform” i „serwer/: programy z przypiętymi sumami” (6–11), krok „Repozytorium nexus-platform, pakiet nexus_wydania” (0–5) |
| Nexus AI — agent, przebiegi i zadania, narzędzia | `agent/`, `worker.py`, `kolejka_zadan.py`, `mcp_server.py`, `tools/`, `events.py`, `api/runs.py`, `api/conversations.py` | `nexus-agent` | krok „Repozytorium nexus-agent” (17–21), krok „Zadania w tle” (21–30) |
| Nexus AI — czat, głos, OCR, tłumacz, research | `frontend/src` czat i `VoiceMode`, `voice*.py`, `ocr/`, `tlumacz`, `research` | `nexus-ai` (usługa Premium), mowa w `nexus-audio` | kroki planu `docs/architecture/plans/ai.md` od „Szkielet repozytorium nexus-ai 2.0” do „Opis obrazu” (78,5–146,5), krok „API synchroniczne dla trybu głosowego i dyktowania” (78,5–83,5) |
| Nexus AI — wiedza | `knowledge.py`, Qdrant, `modules/wiedza` | `nexus-memory` | kroki „Warstwa wektorowa” i „API projects, items, sources” (86,5–96,5) |
| Nexus AI — strony, obrazy, studio, agenci, grupy, kod | `tworczy/strony.py`, `obrazy.py`, `modules/studio`, `agenci`, `grupy.py`, `kod.py` | `nexus-builder`, `nexus-studio`, `nexus-video`, `nexus-audio`, `nexus-agents`, `nexus-workspace` | pierwsze kroki (założenie repozytorium) planów tych usług (17–83,5) |
| Nexus AI — chmura | Nextcloud na FrankenPHP, SSO `forward_auth` | `nexus-cloud` (SSO przez `user_oidc`) | kroki „Instancja Nextcloud w nextcloud/ i jednostki w miejscu składnika” i „Logowanie do Nextcloud przez user_oidc z klientem nexus-cloud-web; wyłączenie user_saml” (48–69) |
| Nexus AI — poczta produkcyjna `@nexus.mail.pl` | Stalwart `deploy/poczta` | `nexus-mail` (adopcja w miejscu planem Nexus Mail) | krok „Próba przejścia w miejscu na przedsionku” (próba, 46,5–50,5), krok „Przełączenie produkcji w oknie przełączenia migracji (poczta, kalendarze, MX nexus.mail.pl)” |
| Nexus AI — klienci (Android Capacitor, Electron, rozszerzenie) | powłoki natywne | klienci natywni (`nexus-mobile`, `nexus-desktop`, `nexus-ai/clients/extension`) | kroki klientów natywnych od „nexus-mobile” do „rozszerzenie MV3 clients/extension” (87,5–142,5) |
| Nexus Mail | webmail, `jmap-client`, `sync`, `bff`, `stalwart-plan`, control-plane | `nexus-mail`; `CalendarApi`, `Task`, `Notes` → `nexus-calendar`; `ContactsApi` → `nexus-contacts` | krok „Założenie repozytorium nexus-mail z szablonu platformy” (17–20), krok „ADR C1–C10, wersje bibliotek, kontrakt OpenAPI 3.1” (34–36,5), krok „Repozytorium nexus-contacts z szablonu, kontrola jakości” (32–34) |
| Nexus Mail — konta, copilot, admin, infra | `nexus-mail-accounts`, `nexus-mail-copilot`, `nexus-mail-admin`, `nexus-mail-infra` | wygaszenie; MFA i passkeys do `nexus-identity`, panel poczty do `nexus-platform` (krok „Przeniesienie funkcji poczty z nexus-mail-admin”), wzorce monitoringu do `platforma` | kroki „Wygaszenie nexus-mail-accounts i funkcji kont nexus-account”, „Wygaszenie nexus-mail-copilot”, „Przeniesienie funkcji poczty z nexus-mail-admin” i „Wygaszenie” (`docs/architecture/plans/mail.md`; po oknie przełączenia migracji: chmura, AI, strony, witryna) |
| Nexus One (`nexus-one-1`, wiążąca; `nexus-one-2` jako źródło `dist/` i budowy Windows) | przeglądarka, serwer Sync, serwer aktualizacji | `nexus-one`; `nexus-copilot` → `nexus-agent` (wygaszenie — krok „Wygaszenie nexus-one/nexus-copilot”); `nexus-cloud` → `nexus-cloud` (wzorce tus, ClamAV); notatki panelu → API `nexus-calendar` (krok „Notatki panelu bocznego przez API nexus-calendar”) | kroki „Przebudowa repozytorium nexus-one/kod” i „Wydzielenie serwera Sync z nexus-account” (17–25), kroki od „Serwer aktualizacji na platformie” do „Windows” (98,5–127,5) |
| Witryna `danaco-nexus-pl` | Astro, `cennik.json`, strony prawne, portal treści | `nexus-website`; ceny z `nexus-billing/config/catalog/cennik.json` | kroki „Porządek repozytorium”, „Potok” i „Dane” (10,5–98) |
| Działająca aplikacja Nexusa 1.0 | układ wersji i dowiązań | `aplikacja/srodowiska/<srod>/<id>/biezaca` + rejestr; Nexus 1.0 działa dalej bez zmian | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” (3–6) |

### 7.2 Dane klientów

Dane klientów Nexusa 1.0 nie są przenoszone. Nexus 2.0 zaczyna z pustymi bazami, skrzynkami i przestrzeniami, a klient zakłada konto w 2.0 w Nexus Home i wybiera plan od zera. Okien przełączenia, punktów bez powrotu ani punktów cofnięcia migracji nie ma.

---

## 8. Kamienie milowe

| Numer | Kamień | Dzień (zalecany) | Warunek (kroki) | Kryterium maszynowe | Odblokowuje |
|---|---|---|---|---|---|
| M0 | Start | 0 | decyzje z terminem „przed startem” (rozdział „Decyzje właściciela”) | kontrola dokumentacji z `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu” — wynik pusty | zakładanie repozytoriów |
| M1 | Fundament techniczny | 55 | kroki „Szkielet repozytorium”, „Promocja do produkcji wewnętrznej”, „doctor/”, „Rejestr pakietów”; oba kroki kontraktów fundamentu w kodzie; sześć pierwszych kroków szyny zdarzeń | repozytorium próbne przechodzi kontrolę jakości i przedsionek; pakiet w Verdaccio; `test_rejestr.py`: 26 wpisów, porty z załącznika „Porty, konta i bazy 26 składników” | promocje do produkcji wewnętrznej wszystkich repozytoriów (szablon od dnia 17) |
| M2 | Kontrakt kredytów dla Premium | 48 | kroki „Księga kredytów”, „Rezerwacje i obciążenia kredytów”, „Paczka kontraktowa dla usług Premium” | scenariusze `contracts/credits/` zielone | kroki „Rozliczenie” (`docs/architecture/plans/agent-nexus.md`), „Kredyty i limity” (`docs/architecture/plans/video.md` i `docs/architecture/plans/audio.md`), „Limity i zużycie” (`docs/architecture/plans/studio.md` i `docs/architecture/plans/builder.md`), „Kredyty i polityki” (`docs/architecture/plans/agents.md`) |
| M3 | Płatności i uprawnienia | 89,5 | kroki „Zdarzenia, integracja z entitlements i usuwanie konta”, „Silnik migawki dla organizacji Business”, „Biblioteka nexus-entitlements”, „Biblioteka @nexus/entitlements”, „Testy kontraktowe uprawnień dla każdej aplikacji” | zadanie CI `entitlements-contract` zielone w każdym repozytorium | limity Free, 402/429 w warstwie 3 |
| M4 | Jedno OIDC | 80,5 | kroki „Oświadczenia planu”, „Identity na przedsionku ekosystemu z własną bazą”, „Wydanie” (tożsamość), „Ekran /zaloguj” | logowanie przez `/zaloguj` na `test` dla `nexus-home-web`; token konta Free bez zakresu `nexus.agent` | uwierzytelnianie wszystkich aplikacji i usług |
| M5 | Ekosystem na przedsionku, kontrakt Free 1.0 | 92 | kroki „Przedsionek ekosystemu test.danaco-nexus.pl”, „Procedura usunięcia konta”, „Wpięcie kontraktu w szablon repozytorium”, „Potok pakietów kontraktu i szyny”, „Usunięcie”, „Eksport” | `e2e-raport.json` ≥ 8 scenariuszy; `npm view @nexus/events@1.0.0` i `@nexus/app-contract@1.0.0` zielone | wydania aplikacji Free (kontrakt w kontroli jakości) |
| M6 | Nexus Home z powłoką | 97,5 | kroki „Wydanie 1.0.0” (design), „Rejestr, stan aplikacji i panel startowy”, „Wydanie” (home), „Kontekst powłoki i API wewnętrzne powłoki” | `@nexus/design-shell@1.0.0`; `app.manifest.json` waliduje się w każdym repozytorium | moduły aplikacji w powłoce |
| M7 | Testerzy: konto, plan i płatności live | 97,5 | kroki „Przedsionek ekosystemu test.danaco-nexus.pl”, „Wydanie” (tożsamość), „Wydanie” (home), „Wydanie” (płatności), „Wydanie” (uprawnienia) | zakup planu prawdziwą kartą na `beta.danaco-nexus.pl` → plan w migawce ≤ 30 s; obecny system bez zmian | testy całej platformy przez testerów |
| M8 | Agent Nexus: API v1 i zadania | 92,5 | kroki „API v1 rozmów i przebiegów” i „Zadania w tle” (`docs/architecture/plans/agent-nexus.md`) | E2E przebiegu na atrapie odpowiedzi Agent SDK na przedsionku składnika | integracja usług Premium |
| M9 | Agent Nexus w produkcji wewnętrznej | 105,5 | krok „Potok wydań” (`docs/architecture/plans/agent-nexus.md`) po krokach „Jednostki przejściowe przebiegów i zadań” i „Zgody i punkt decyzji” (`docs/architecture/plans/memory.md`) | piaskownica zielona; wpis `agent` w `components.lock.json` | wejście usług Premium do produkcji wewnętrznej |
| M10 | Pierwsze aplikacje Free | 103 (Cloud), 118 (Mail), 133,5 (One) | kroki „Wydanie” (`docs/architecture/plans/cloud.md`), „Wydanie” (`docs/architecture/plans/mail.md`), „Pierwsze wydanie serwera Sync do produkcji wewnętrznej” i „Potok wszystkich artefaktów do produkcji publicznej” (`docs/architecture/plans/one.md`) | wpisy w zamku; E2E Mail i Cloud na `test` | kolejne aplikacje i Search |
| M11 | Punkty rozszerzeń Premium | 96,5 | kroki „Rejestracja działań Agenta dla deklaracji aplikacji Free i Nexus Home” i „Nexus One: panel boczny” (`docs/architecture/plans/agent-nexus.md`) | testy kontraktowe slotów; konto Free: 0 żądań do warstwy 3; konto Premium: działanie wykonane przez BFF Agenta | działania Premium w 10 aplikacjach i Nexus One |
| M12 | Sprzedaż w Google Play i App Store | 161,5 | kroki „Sprzedaż w Google Play” i „Sprzedaż w App Store”; krok „nexus-mobile” dotyczący zakupu w aplikacji | zakup testowy Play i Sandbox App Store → plan w migawce | sprzedaż komercyjna w sklepach po zatwierdzeniu wersji (krok „nexus-mobile, nexus-desktop” — sklepy) |
| M13 | 10 aplikacji Free dla testerów | 146,5 | kroki „Etapy po produkcji wewnętrznej” (mail), „Potok wszystkich artefaktów do produkcji publicznej” (one), „Budowa główna” (cloud, photos), „Budowa główna i produkcja publiczna” (calendar, contacts, password), „Budowa główna, przedsionek ekosystemu, produkcja publiczna” (wallet), „Budowa główna → przedsionek ekosystemu → produkcja publiczna” (chat), „Przedsionek ekosystemu i produkcja publiczna” (search) | wpisy w zamku; E2E „konto Free przechodzi przez 10 aplikacji” na `beta.danaco-nexus.pl` | oferta Free na witrynie |
| M14 | 9 usług Premium i nowa witryna dla testerów | 150,5 | wydania 9 usług Premium; kroki „Artefakt i promocja przez potok” i „Operacje SEO w nexus-website” (`docs/architecture/plans/website.md`) | E2E Premium na `beta.danaco-nexus.pl`; witryna na `test` z Lighthouse 100 | — (etap przełączenia usunięty z planu) |
| M15 | Wygaszenia — **usunięty z planu** decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0) | — (kamień usunięty) | — | — | — |
| M16 | Nexus One macOS i Android | 141,5 (macOS), 158,5 (Android) | kroki „macOS x64/arm64” i „Android” | podpisane pakiety w kanale `stable` | — |

---

## 9. Kryteria ukończenia całości

| Nr | Kryterium | Sprawdzenie |
|---|---|---|
| 1 | 25 repozytoriów (27 przy wariancie C r09) z kontrolą jakości i ochroną `main` | `nexus-wydania repozytorium sprawdz --wszystkie` kod 0 |
| 2 | `components.lock.json` w `rejestr/ekosystem/kanaly/produkcja` zawiera wszystkie 24 repozytoria składowe (bez `nexus-home`) z artefaktem i nie zawiera `danaco-nexus` | `jq '.components \| keys \| length'` = 24; `jq '.components["danaco-nexus"]'` = `null` |
| 3 | Free bez AI | E2E na `test` i `produkcja`: konto Free przechodzi przez 10 aplikacji, 0 żądań do hostów i tras warstwy 3; kontrola jakości „Free bez AI” zielona w 16 repozytoriach; 5 warstw ochrony z `docs/adr/0004-shared-data-and-sync.md`, rozdział „Pięć warstw ochrony „Free bez AI”” |
| 4 | Premium | konto Premium: działania z `registry/extensions.json` wykonane przez `POST {agent}/api/agent/v1/actions` (BFF Agenta); konto Free → 402 `wymagany-premium` |
| 5 | Jedna tożsamość | `nexus-mail-accounts` zarchiwizowane; `nexus-account` bez funkcji kont; jedno JWKS (`danaco-nexus.pl/.well-known/jwks.json`) w konfiguracji wszystkich składników |
| 6 | Jeden system projektowy | `rg -l '@nexus-mail/design-system\|nexus-design-system\|design-tokens/' --glob '!**/node_modules/**'` w repozytoriach = 0 |
| 7 | Jedna chmura, jedna poczta, jeden agent | `nexus-copilot`, `nexus-mail-copilot` wygaszone; jeden Stalwart z planem `nexus-mail`; jeden Nextcloud w `nexus-cloud` |
| 8 | Samodzielność | brak odczytu i zapisu działających zasobów 1.0 |
| 9 | Usunięcie i eksport konta | E2E: usunięcie konta testowego → `receipts` od wszystkich odbiorców z `deletion_consumers` → `identity.account.purged`; eksport z częściami wszystkich składników |
| 10 | Obserwowalność | `nexus-doctor` zielony we wszystkich środowiskach; metryki `nexus_<id>_*` każdego składnika w Prometheusie; alerty z testami `promtool` |
| 11 | Bezpieczeństwo | skany semgrep, gitleaks, osv, Trivy, ZAP bez ustaleń krytycznych i wysokich; piaskownica — wszystkie 24 wymagania dla piaskownicy zielone; raport audytu kryptograficznego Password bez ustaleń krytycznych i wysokich |
| 12 | Witryna | Lighthouse 100 w czterech kategoriach dla stron kluczowych; mapa przekierowań 100%; `akceptacja.json` właściciela |
| 13 | Cofnięcie | ćwiczenie `nexus-wydania ekosystem cofnij` i `--skladnik <id>` na `test` w ciągu ostatnich 30 dni zielone |
| 14 | Zimny start | krok „Zimny start i próbny restart całości”: restart całości, wszystkie `/health/ready` 200 |
| 15 | Dokumentacja zgodna z kodem | kontrola jakości `wycofane-nazwy` każdego repozytorium zielona; kontrola dokumentacji z `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu” — wynik pusty |

---

## 10. Ryzyka

| Nr | Ryzyko | Skutek | Środek | Właściciel |
|---|---|---|---|---|
| 1 | Powrót nazw wycofanych do kodu lub dokumentów po ujednoliceniu | implementacja według złych tras, portów i zdarzeń; czerwone kontrole jakości `check-events`, `check-extensions` | kontrola jakości `wycofane-nazwy` każdego repozytorium; reguła zamrożenia kontraktu po kroku „Potok pakietów kontraktu i szyny” (zmiana = nowa wersja główna i 90 dni podwójnej publikacji) | zespół kontraktu |
| 2 | Zerowy zapas puli części eksploatacji platformy (jeden wykonawca do dnia 21,5) i łańcucha `nexus-billing` → uprawnienia → Nexus Home do okna przełączenia migracji: tożsamość, płatności i profil Home | każde opóźnienie przesuwa to okno | drugi wykonawca części eksploatacji w dniach 0–60 (to okno w dniu 99,5); codzienny raport kroków łańcucha | koordynator fundamentu |
| 3 | DNS, PTR, MX (OVH) i certyfikaty poddomen | brak przedsionków składników, brak okna przełączenia migracji: poczta, kalendarze, MX `nexus.mail.pl` | decyzje „Adresy aplikacji” i „DNS i certyfikaty” do dnia 30; Z1–Z3 przed tym oknem | właściciel |
| 4 | Brak kopii zapasowych | utrata poczty i plików przy awarii dysku w czasie okien | decyzja „Kopie zapasowe i punkt cofnięcia” przed oknem przełączenia migracji: tożsamość, płatności i profil Home | właściciel |
| 5 | Straż pakietów: Verdaccio, `libseccomp`, Prometheus, Alertmanager, Loki, Alloy, Tempo, Grafana, Qdrant ≥ 1.11 | blokada kroku „Repozytorium nexus-design/kod z szablonu” (dzień 17), kroku „Jednostki przejściowe przebiegów i zadań” (31), kroku „Rejestr pakietów” (49,5), kroku „Obserwowalność” (platforma, 64,5), kroku „Warstwa wektorowa” (88) | zatwierdzenie pakietów przez właściciela (`sudo danaco-zatwierdz-pakiet`) w etapie „Przygotowanie” | właściciel |
| 6 | Konto `DanacoGroup` jest kontem użytkownika | ochrona gałęzi tylko, jeśli daje ją plan konta | egzekucja PR po stronie serwera (decyzja „Konto GitHub i repozytoria” z 04.10.2026: obecne konto i plan) | `platforma` |
| 7 | Zasoby jednego serwera (125 GB RAM): 26 składników × 3 środowiska, budowy Chromium, renderowanie wideo, modele mowy | spadek wydajności produkcji przy budowach | przedsionki składników zatrzymywane timerem po 24 h; budowy na koncie `nexus-build` z limitami cgroup; budowy Chromium poza godzinami okien; rola `danaco-kvm-gra2` (decyzja „Rola danaco-kvm-gra2”) | platforma |
| 8 | Limity wydatków klucza API Anthropic i pojemność serwera | po wyczerpaniu limitu wydatków (globalnego, aplikacji albo użytkownika) albo pamięci nowe przebiegi dostają komunikat błędu „Nie udało się uruchomić zadania. Spróbuj ponownie za chwilę.” (kolejki nie ma) | decyzja „Dostęp do modeli Claude i pojemność serwera”; rozliczenie zużycia na użytkownika i aplikację w `nexus-billing`; alert przy zbliżaniu się do limitu wydatków (krok „Dostęp do modeli przez Claude Agent SDK z kluczem API”) i przy zajętości pamięci ≥ 70%; podniesienie limitu wydatków lub dołożenie pamięci | właściciel |
| 9 | Audyt kryptograficzny Nexus Password | przesunięcie wydania publicznego Password o 3–6 tygodni | zamówienie audytu przy kroku „Import i eksport” (`docs/architecture/plans/password.md`, dzień 123) | właściciel |
| 10 | Sklepy (Google Play, Apple Developer, Microsoft Store) | Nexus One Android/macOS, klienci natywni, FCM/APNs, wygaszenie `nxd_` | poza ścieżką Free; decyzje „Repozytoria klientów natywnych” i „Kolejność platform Nexus One, Widevine” | właściciel |
| 11 | RODO: umowy powierzenia (Anthropic, Google, Stripe, dostawca serwera), IOD, DPIA Agent + Memory | brak podstawy sprzedaży Premium | decyzja „Umowy powierzenia, IOD, DPIA Agent + Memory” przed kamieniem „9 usług Premium i nowa witryna dla testerów” | właściciel |
| 12 | Licencje modeli i programów generatywnych (`remotion`, `hyperframes`, FLUX.1 Kontext) | ryzyko prawne wyników Studio i Video | tylko wagi `commercial_ok=true` w `nexus-agent/modele.yaml`; decyzja „Licencje modeli generatywnych, C2PA” | usługi Premium |
| 13 | Utrzymanie Chromium | 72–104 osd rocznie poza sumą | rytm wydań z `docs/architecture/plans/one.md`; czas budowy mierzony w kroku „Aktualizacja do bieżącego Chromium Stable i procedura wydania upstream” | `one` |
| 14 | Wspólne konto Stripe z innymi produktami | przypisanie cudzych zdarzeń | filtr `metadata.nexus_sub` i `client_reference_id` (UUID) | `platnosci` |
| 15 | Sieć prywatna vRack po awarii 03.10 | panel operatora tylko tunelem SSH | decyzja „Sieć prywatna vRack i WireGuard”; etap 2 panelu po potwierdzeniu | właściciel |
| 16 | Skala obsady (47 + 2 stanowiska) i 609 kroków | rozjazd kontraktów, kolizje w `nexus-platform` | jeden właściciel kontraktów (`nexus-platform/kontrakty`), zamrożenie po kroku „Potok pakietów kontraktu i szyny”, cotygodniowe przeliczenie harmonogramu (załącznik „Metoda harmonogramu”) | koordynator |
| 17 | Nazwa `nexus-ai` (kod Nexusa AI 1.0 to repozytorium `danaco-nexus`) | pomyłki przy wydzieleniu | nowe repozytorium `nexus-ai/kod` zakładane dopiero w kroku „Szkielet repozytorium nexus-ai 2.0”; monolit zostaje `danaco-nexus` do archiwizacji | `ai` |
| 18 | Dostawca wyszukiwania w sieci | koszt rośnie z liczbą kont Free | limit `search.web_per_day`, budżet z wyłącznikiem | właściciel |
| 19 | Jeden wykonawca `ai` na ścieżce okna przełączenia migracji: chmura, AI, strony, witryna (63 osd od dnia 109) | każde opóźnienie `ai` przesuwa to okno | drugi wykonawca `ai` od dnia ok. 109 (to okno w dniu 152) | koordynator usług Premium |

---

## 11. Decyzje właściciela

Termin = dzień roboczy, w którym zaczyna się pierwszy blokowany krok (wariant zalecany). „Przed startem” = przed rozpoczęciem prac (etap „Przygotowanie”).

| Numer | Sprawa | Rekomendacja | Blokuje | Termin |
|---|---|---|---|---|
| D1 | Konto GitHub i repozytoria | **rozstrzygnięte 04.10.2026:** obecne konto `DanacoGroup` na obecnym planie właściciela, bez organizacji i planu Team; każdy składnik ma własne repozytorium git na serwerze i na GitHubie, całość także jako jedno repozytorium w układzie Vercel/Turborepo (`nexus-home` z aplikacjami w osobnych katalogach najwyższego poziomu (`nexus-<id>/`, podmoduły git), `docs/architecture/overview.md`, rozdział „Repozytoria” i załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”); podpisane commity — bez zmian do czasu kluczy właściciela. Układ repozytoriów zastąpiony przez `docs/architecture/overview.md`, rozstrzygnięcia „Układ projektu i repozytoriów Nexus 2.0” i „Wydanie całej aplikacji” (repozytoria wewnętrzne aplikacji, jedno repozytorium GitHub `repozytorium danaco-nexus-2.0`, bez podmodułów) | kroki „Konfiguracja GitHuba na obecnym koncie i planie”, „Szkielet repozytorium”, „Budowa główna” (`docs/architecture/plans/platform.md`) | — |
| D2 | Adresy aplikacji | **rozstrzygnięte 04.10.2026:** poddomeny `<id>.danaco-nexus.pl`; wystawca i `/zaloguj` na `danaco-nexus.pl`; adresy skrzynek w osobnej domenie `@nexus.mail.pl` | krok „Caddy: jedno źródło” (render Caddy), `migracja.14` (mapa 301), `redirect_uris` | — |
| D3 | DNS i certyfikaty | **rozstrzygnięte 04.10.2026:** rekordy wieloznaczne `*.test`, `*.przedsionek` i poddomeny produkcji zakłada potok przez API OVH; certyfikaty na nazwę HTTP-01; podglądy `test` i przedsionków za hasłem właściciela (`docs/architecture/overview.md`, rozdział „Dostęp do podglądów (`test` i przedsionki)”) | kroki „Przedsionek repozytorium”, „Przedsionek repozytorium (środowisko przedsionek)” i „Model wdrożeń Vercel” (`docs/architecture/plans/platform.md`) | — |
| D4 | Rola `danaco-kvm-gra2` | **przyjęte 04.10.2026 według rekomendacji:** brak roli do czasu decyzji; kandydat na runner `nexus-build` | krok „Runnery własne GitHuba” | 21 |
| D5 | Instalacja Verdaccio i indeksu PEP 503 (straż pakietów) | **przyjęte 04.10.2026 według rekomendacji:** zgoda; po stronie właściciela pozostaje tylko czynność: zatwierdzenie pakietów poleceniem `sudo danaco-zatwierdz-pakiet` (straż pakietów — wyłącznie właściciel) | kroki „Repozytorium nexus-design/kod z szablonu” i „Rejestr pakietów” | 17 |
| D6 | Pakiety systemowe: obserwowalność, `libseccomp`, Qdrant ≥ 1.11 | **przyjęte 04.10.2026 według rekomendacji:** zgoda; po stronie właściciela pozostaje tylko czynność: zatwierdzenie pakietów poleceniem `sudo danaco-zatwierdz-pakiet` (wyłącznie właściciel) | kroki „Jednostki przejściowe przebiegów i zadań” (`docs/architecture/plans/agent-nexus.md`), „Obserwowalność” (`docs/architecture/plans/platform.md`), „Warstwa wektorowa” (`docs/architecture/plans/memory.md`) | 27 / 64 / 88 |
| D7 | Obsada | **rozstrzygnięte 04.10.2026:** wykonanie przez orkiestrację agentów Claude Code, do 47 agentów naraz (jedno stanowisko = jeden agent), model Sonnet 5.5, zapis pracy na bieżąco do plików i commitów, wznawianie po przerwaniu sesji (rozdział „Tryb wykonania: orkiestracja agentów”) | harmonogram | — |
| D8 | Cofanie kluczy urządzeń przy zmianie hasła (`docs/architecture/identity.md`, sprawa „Cofanie kluczy urządzeń przy zmianie hasła”) | **rozstrzygnięte 04.10.2026 (właściciel):** wybór użytkownika — pole wyboru „Wyloguj pozostałe urządzenia” przy zmianie hasła (i „wszystkie” przy resecie), domyślnie zaznaczone | krok „Naprawy audytu 06 — 7 błędów logowania i sesji” | 33 |
| D9 | Sieć prywatna vRack i WireGuard | **przyjęte 04.10.2026 według rekomendacji:** potwierdzić stan po awarii 03.10 | etap 2 panelu (krok „Dostęp do panelu operatora”) | 98 |
| D10 | Nexus One w Free | **rozstrzygnięte:** wpuścić potwierdzone konta `free` (okresu próbnego nie ma — załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) | krok „Migracja oświadczeń bez zrywania Nexus One. Etap A” — etap B | — |
| D11 | Serwer Sync Nexus One w procedurze usuwania (`docs/architecture/identity.md`, sprawa „Serwer Sync Nexus One w procedurze usuwania”) | **przyjęte 04.10.2026 według rekomendacji:** odbiorca `identity.account.deleted` w `nexus-one` | krok „Procedura usunięcia konta” | 21 |
| D12 | Okresy wycofania API | **przyjęte 04.10.2026 według rekomendacji:** 90 i 180 dni | kontrakt 1.0 (krok „Potok pakietów kontraktu i szyny”) | 48 |
| D13 | Cennik i plany | **rozstrzygnięte 04.10.2026:** `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” (Free, Personal Standard 8,50 zł, Personal Premium 89 zł, Professional 249 zł, Business 449 zł, Ultra AI 889 zł netto + 23% VAT; rok = 11 miesięcy; bez okresu próbnego; bez mapowania planów) | kroki „Teksty”, „Katalog” (płatności), „Strony” i „Premium” (witryna) | — |
| D14 | Limity Free | **rozstrzygnięte 04.10.2026:** bez plików i zdjęć, poczta 50 MB, bilety 10 MB, plik w czacie 10 MB; pozostałe wartości z propozycji (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) | kroki „Katalog cech” (`docs/architecture/plans/billing.md`), „API control-plane” (`docs/architecture/plans/mail.md`) i „Kosz, wersje, udostępnianie” (`docs/architecture/plans/cloud.md`) | — |
| D15 | VAT (`platnosci` S2) i tryb live Stripe (S4) | **rozstrzygnięte 04.10.2026 (właściciel):** Stripe live od razu na środowisku testerów (od kroku „Wydanie” części płatności, dzień 95); testerzy płacą prawdziwymi kartami; VAT według `docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Do decyzji właściciela” | kroki „Faktury, VAT, lejek i raport marży” i „Wydanie” (`docs/architecture/plans/billing.md`, część płatności) | 59 |
| D16 | Znaki marki aplikacji (kroki planu `docs/architecture/plans/design.md` od „Repozytorium nexus-design/kod z szablonu” do „@nexus/design-shell”) | **przyjęte 04.10.2026 według rekomendacji:** akceptacja znaków Home, Premium i 10 aplikacji; po stronie właściciela pozostaje tylko czynność: obejrzenie znaków przy kroku „@nexus/design-shell”; brak uwag = akceptacja | krok „@nexus/design-brand” | 22 |
| D17 | Repozytoria klientów natywnych (`docs/adr/0009-mobile-and-desktop-clients.md`) | **przyjęte 04.10.2026 według rekomendacji:** wariant C: `nexus-mobile` (Capacitor) i `nexus-desktop` (Tauri 2) + `nexus-home/packages/native-bridge` | kroki klientów natywnych „nexus-mobile” i „nexus-desktop” | 89 |
| D18 | Konto Stalwarta bez skrzynki | **przyjęte 04.10.2026 według rekomendacji:** `accounts.nexus.invalid`, jeśli Stalwart przyjmie | krok „Środowiska planu production, test, przedsionek w stalwart-plan” | 21 |
| D19 | Wyszukiwanie w sieci bez AI | **przyjęte 04.10.2026 według rekomendacji:** płatne API z przekierowaniem jako rezerwą, limit i budżet | krok „Wyszukiwanie w sieci” (`docs/architecture/plans/search.md`) | 106 |
| D20 | Dostęp do modeli Claude i pojemność serwera (bez kolejki — decyzja 04.10.2026) | **przyjęte:** Claude Agent SDK rozliczany kluczem API (`docs/architecture/overview.md`, rozstrzygnięcie „Dostęp do modeli Claude”) z limitami wydatków (globalnym, na aplikację, na użytkownika) i rozliczeniem zużycia na użytkownika i aplikację w `nexus-billing`; pamięć serwera dobrana tak, by zajętość nie przekraczała 70% | krok „Dostęp do modeli przez Claude Agent SDK z kluczem API” | 80 |
| D21 | Domena hostingu stron klientów Builder i klucz DNS-01 (OVH, ograniczony do `_acme-challenge`) | **przyjęte 04.10.2026 według rekomendacji:** zakup osobnej domeny; po stronie właściciela pozostaje tylko czynność: zakup domeny (płatność) | krok „Domena hostingu” (`docs/architecture/plans/builder.md`) | 89 |
| D22 | Znaczenie „PMS” | **przyjęte 04.10.2026 według rekomendacji:** system hotelowy (QloApps) | krok „Receptury PMS” | 101 |
| D23 | Licencje modeli generatywnych, C2PA | **przyjęte 04.10.2026 według rekomendacji:** tylko wagi `commercial_ok=true`; oznaczanie IPTC | kroki „JobSpec i wykonawca renderów na kind=program”, „Szablony animacji” i „Muzyka” | 30 |
| D24 | Mapowanie planów obecnych klientów i retencje (90 dni po utracie Premium; usunięcie konta bez karencji; dzienniki 14/30 dni, `audit_log` 24 miesiące; nieaktywne konta Free) | **przyjęte 04.10.2026 według rekomendacji:** bez mapowania planów (brak płacących klientów, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); retencje jak w opracowaniach | dokumenty prawne (krok „Dokumenty prawne 2.0”), krok „`/contact`”, krok „Cykl życia Premium” | 6 |
| D25 | Dostawca Google Cloud TTS/STT | **przyjęte 04.10.2026 według rekomendacji:** wyłączony do umowy powierzenia | krok „Silniki w procesie” (`docs/architecture/plans/audio.md`) | 28 |
| D26 | Klony głosu | **rozstrzygnięte 04.10.2026 (właściciel):** od pierwszego wydania; zgoda polem wyboru przy rejestracji (regulamin obejmuje głos i wizerunek), dla głosu innej osoby pole wyboru oświadczenia | krok „Klony głosu za zgodą” (poza pierwszym wydaniem) | — |
| D27 | Umowy powierzenia (Anthropic, Google, Stripe, dostawca serwera), IOD, DPIA Agent + Memory | **przyjęte 04.10.2026 według rekomendacji:** warunek sprzedaży Premium; po stronie właściciela pozostaje tylko czynność: podpisanie umów | kamień „9 usług Premium i nowa witryna dla testerów” (okno przełączenia migracji: chmura, AI, strony, witryna) | 154 |
| D28 | Płatność Premium w aplikacjach sklepowych | **rozstrzygnięte 04.10.2026 (właściciel):** sprzedaż Premium także w Google Play i App Store (zakup w aplikacji); start sprzedaży komercyjnej w sklepach; ceny brutto jak w witrynie, w App Store najbliższy próg cenowy nie niższy (kroki „Sprzedaż w Google Play”, „Sprzedaż w App Store”, „nexus-mobile” — zakup w aplikacji) | krok „nexus-mobile, nexus-desktop” (sklepy) | 150 |
| D29 | Kolejność platform Nexus One, Widevine | **przyjęte 04.10.2026 według rekomendacji:** desktop Linux + Windows → Android → macOS; bez zmian w licencjach | kroki „macOS x64/arm64” i „Android” | 135 |
| D30 | Kopie zapasowe i punkt cofnięcia „zrzut `nexus`”, „stan Stripe” | **Usunięte z planu** decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0) | — | — |
| D31 | Kopia danych produkcji na przedsionek ekosystemu (punkt cofnięcia „kopia danych produkcji”, próba B) | **Usunięte z planu** decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0) | — | — |
| D32 | Migawka magazynu Stalwarta (punkt cofnięcia „migawka magazynu Stalwarta”) | **Usunięte z planu** decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0) | — | — |
| D33 | Rozmowy szyfrowane Nexus Chat; punkt cofnięcia „zrzut `nextcloud`” usunięty z planu | **przyjęte 04.10.2026 według rekomendacji:** Chat bez E2E w pierwszym wydaniu; część o punkcie cofnięcia „zrzut `nextcloud`” usunięta z planu decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0) | krok „Model danych i migracje” (`docs/architecture/plans/chat.md`) | 19 |
| D34 | Usunięcie tabel źródłowych (sprawa „Usunięcie tabel źródłowych” z architektury składnika `migracja`) | **Usunięte z planu** decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0) | — | — |
| D35 | Okna w niedziele 03:00–05:00 co 7 dni; tekst prawny komunikatów (sprawy „Okna w niedziele” i „Tekst prawny komunikatów” z architektury składnika `migracja`) | **Usunięte z planu** decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0) | — | — |
| D36 | Historia Nexus One w Search, przepustki Wallet w Search | **przyjęte 04.10.2026 według rekomendacji:** wyłącznie lokalnie; poza indeksem | kroki „Indeks historii dla Nexus Search za zgodą” i „Dokumenty dla Nexus Search” (kroki warunkowe poza harmonogramem) | — |
| D37 | Passkeys w Nexus Password, historia wersji notatek | **przyjęte 04.10.2026 według rekomendacji:** etap 1: wykaz i usuwanie; bez historii w pierwszym wydaniu | kroki „Notatki” (`docs/architecture/plans/calendar.md`) i „Passkeys” (`docs/architecture/plans/password.md`) | 79 / 130 |
| D38 | Konta zewnętrzne IMAP użytkowników Nexus AI | **przyjęte 04.10.2026 według rekomendacji:** informacja i wygaszenie dla Free; źródła danych Agenta w Premium | okno przełączenia migracji: poczta, kalendarze, MX `nexus.mail.pl` | 127 |
| D39 | SLA i dyżury wsparcia | **przyjęte 04.10.2026 według rekomendacji:** wartości `docs/adr/0015-support-and-operations.md`, publikacja po 30 dniach pomiaru | kamień „10 aplikacji Free dla testerów” | 146 |
| D40 | Sprawy witryny (osiem spraw w `docs/architecture/website.md`, rozdział „Sprawy do decyzji właściciela”) | **przyjęte 04.10.2026 według rekomendacji:** sprawa „teksty AI” = wariant a (teksty AI tylko na `/premium`), sprawa „artykuły pomocy” = wariant b (szybka ścieżka dla artykułów pomocy); pozostałe sprawy jak rozstrzygnięto | krok „Pomoc, wiedza, blog, strony treści” (`docs/architecture/plans/website.md`) | przed startem |
| D41 | Potwierdzenie rozstrzygnięć planu głównego (rozdział „Rejestr decyzji planu głównego”) i rejestrów decyzji plików składników | **przyjęte 04.10.2026 według rekomendacji:** potwierdzić | start prac | przed startem |

Sprawy składnikowe z pełnymi wariantami: `docs/architecture/home.md`, rozdział „Sprawy do decyzji właściciela”, `docs/architecture/identity.md`, rozdział „Sprawy do decyzji właściciela” (dwanaście spraw, m.in. klucze dostawców zewnętrznych przed krokiem „Dostawcy zewnętrzni Google, Microsoft, Apple, GitHub”), `docs/architecture/billing.md`, części „Płatności, kredyty i rozliczenia” i „Model uprawnień Free/Premium”, rozdział „Sprawy do decyzji właściciela”, `docs/architecture/design.md`, rozdział „Sprawy do decyzji właściciela”, `docs/architecture/website.md`, rozdział „Sprawy do decyzji właściciela”, `docs/architecture/platform.md`, części „Usługi serwera, środowiska, izolacja, panel operatora” i „Potok repozytoriów i wydań, budowa główna (temat r11)”, rozdział „Sprawy do decyzji właściciela”, (migracja z Nexusa 1.0 – poza planem 2.0) rozdział „Sprawy do decyzji właściciela” (czternaście spraw), plany aplikacji Free (sprawy otwarte aplikacji), `docs/architecture/overview.md`, rozdział „Sprawy do decyzji właściciela”.

---

## 12. Rejestr decyzji planu głównego

| Numer | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| P1 | Repozytoria aplikacji Free zakłada się z szablonu (krok „Szkielet repozytorium”, dzień 17) bez czekania na wpięcie kontraktu (krok „Wpięcie kontraktu w szablon repozytorium”, dzień 94); zielony kontrakt jest warunkiem wydania do produkcji wewnętrznej | przy zależności wszystkich kroków aplikacji Free od kroku „Wpięcie kontraktu w szablon repozytorium” (dzień 94) 10 aplikacji Free trafia do produkcji publicznej w dniu 165,5 zamiast 148,5 | tak |
| P2 | Kroki wydania wewnętrznego czekają na wcześniejsze kroki składnika poza krokami po wydaniu (okna migracji, wygaszenia); kroki dalsze w planie aplikacji Free i usług Premium czekają na wydanie | wydanie obejmuje całość funkcji pierwszego wydania; etapy publiczne i wygaszenia są po nim | — |
| P3 | Nexus Memory wydawana w dwóch częściach: pierwsze wydanie bez kroku „Indeksowanie danych aplikacji Free po zgodzie `mode=indexed`”, drugie po kroku „Wejście Premium” (`docs/architecture/plans/search.md`) | okno przełączenia migracji: chmura, AI, strony, witryna potrzebuje kroków „Narzędzie migracji danych dla rozwiązania „Start bez migracji danych z Nexusa 1.0”” i „Wydanie” (`docs/architecture/plans/memory.md`); łańcuch „Wejście Premium” → „Indeksowanie danych aplikacji Free po zgodzie `mode=indexed`” przesuwał pierwsze wydanie Memory o 11,5 dnia (z dnia 129,5 na 141) | tak |
| P4 | Zależności wzajemne w planach rozstrzygnięte „dostawca przed odbiorcą”: lista w załączniku „Metoda harmonogramu” (67 par) — m.in. „Przestrzenie pamięci Workspace” przed „Folder w Cloud i przestrzeń pamięci w Memory przy zakładaniu”, „Migawki sesji Agent SDK” przed „Sesje Agent SDK i kontekst pamięci”, „Rejestr narzędzi z pakietów składników” przed „JobSpec i wykonawca renderów na kind=program”, „Wsparcie przełączenia trybu głosowego i dyktowania Nexus AI” przed „Tryb głosowy i dyktowanie”, „Źródła Stalwarta” przed „Proces worker” (calendar) i „Zdarzenia contacts.*”, „Silnik offline @nexus/jmap-sync” przed „Uogólnienie packages/sync do JmapTypeBackend<T>”, „Webmail w powłoce Nexus Home” przed „Zgodność CardDAV i integracja z Mail”, „Kontrakt REST dla Nexus Password” przed „BFF i dostęp do Sync” i „Testy kontraktu dostępu do Sync po stronie Nexus Password”, „Wejście Premium” przed „Indeksowanie danych aplikacji Free po zgodzie mode=indexed”, „Organizacje Business i SSO organizacji” przed „Organizacje Business” (płatności) i „Silnik migawki dla organizacji Business”, „Rezerwacja home.devices w nexus-identity” przed „Tokeny aplikacji natywnych” | cykle w kolumnach zależności (ponad 20 cykli) uniemożliwiały jakąkolwiek kolejność; lista w załączniku „Metoda harmonogramu” jest wiążąca dla harmonogramu i ma pierwszeństwo przed kolumnami zależności planów | tak |
| P5 | Krok „Uwierzytelnianie wyłącznie tokenami Nexus Home i kontrola zdrowia” (`docs/architecture/plans/one.md`) wymaga etapu A kroku „Migracja oświadczeń bez zrywania Nexus One” (dodanie `nexus_tier`), nie etapu B (wydanie Nexus One czytającego `nexus_tier`) | cykl: krok „Uwierzytelnianie wyłącznie tokenami Nexus Home i kontrola zdrowia” → krok „Migracja oświadczeń bez zrywania Nexus One” → krok „Przeglądarka” → krok „Uwierzytelnianie wyłącznie tokenami Nexus Home i kontrola zdrowia” | tak |
| P6 | Krok „API v1 rozmów i przebiegów” startuje na atrapie `/grants/check` z pliku kontraktu do kroku „Zgody i punkt decyzji”; wydanie — krok „Potok wydań” (`docs/architecture/plans/agent-nexus.md`) — czeka na krok „Zgody i punkt decyzji” | skraca drogę do API v1 o ok. 7 dni | tak |
| P7 | Kroki okien migracji (krok „Przełączenie produkcji w oknie przełączenia migracji” w planach `mail` i `calendar`, „Przełączenie z Nexus AI i wygaszenia” w `cloud`, „Przełączenie produkcji” w `agent-nexus`, „Narzędzie migracji danych dla rozwiązania „Start bez migracji danych z Nexusa 1.0”” w `memory`, „Przekazanie danych do migracji r10” w `ai`, „Migracja danych” w `agents`, „Skrypty migracji dla r10” w `workspace`, „Migracja stron z Nexus AI” w `builder`, „Przełączenie produkcji” w `platnosci` i „Skrypt nexus-platform/migrations/tozsamosc” w `tozsamosc`) zależą od gotowości narzędzi; okna migracji w planie składnika `migracja` zależą od nich i od wydań składników | jedno okno wykonuje przygotowane kroki wielu składników | — |
| P8 | Próba A przed oknem przełączenia migracji: tożsamość, płatności i profil Home obejmuje zakres tego okna; zakres okna: poczta, kalendarze, MX `nexus.mail.pl` oraz okna: chmura, AI, strony, witryna powtarza się na przedsionku ekosystemu przed tymi oknami | narzędzia tych dwóch okien powstają po pierwszym oknie; wymaganie pełnej próby przed pierwszym oknem przesuwało je do okna: chmura, AI, strony, witryna | tak |
| P9 | Nakład rozwiązań „Obserwowalność ekosystemu Nexus” i „Bezpieczeństwo i RODO ekosystemu Nexus” liczony netto; rozwiązania „Powiadomienia w ekosystemie Nexus” i „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” liczone raz jako tematy | rozstrzygnięcie „Nakład liczony raz” | — |
| P10 | Zalecana obsada 47 stanowisk w harmonogramie + 2 przekrojowe; stanowisko = agent orkiestracji (decyzja „Obsada”, rozdział „Tryb wykonania: orkiestracja agentów”) | 43 stanowiska dają 10 aplikacji Free publicznie w dniu 179; 47 — w dniu 148 | tak |
| P11 | Harmonogram listowy z priorytetem najdłuższej ścieżki do końca (ogona); naprawy audytu 06 (kroki od „Serwer Caddy i diagnostyka” do „Porządek” i krok „Naprawy audytu 06 w obecnym potoku danaco-nexus”) mają pierwszeństwo | priorytet według kolejności w planie opóźniał kroki ścieżki krytycznej; naprawy audytu dotyczą bezpieczeństwa obecnej produkcji | tak |
| P12 | Odwołanie do składnika bez wskazania kroku w kolumnie zależności czytane jako krok domyślny: `tozsamosc` → krok „Oświadczenia planu”, `platnosci` → krok „Biblioteka nexus-entitlements”, `platforma` → krok „Szkielet repozytorium”, `design` → krok „@nexus/design-shell”, `home` → krok „Kontekst powłoki i API wewnętrzne powłoki”; każdy krok w nowym repozytorium czeka na krok „Szkielet repozytorium”, kroki w `nexus-platform` (`migracja`, rozwiązanie „Wspólne dane i synchronizacja”) — na krok „Repozytorium nexus-platform, pakiet nexus_wydania” | jednoznaczna reguła dla odwołań ogólnych (np. „JWKS z `nexus-identity`”) | tak |
| P13 | Punkty rozszerzeń w aplikacjach Free wołają BFF Agenta (`{agent}/api/agent/v1/actions`) z ciasteczkiem `__Host-nexus_agent_session` i CORS z poświadczeniami dla pochodzeń z `registry/apps.json` | aplikacja Free nie może pośredniczyć w żądaniu (krok „Strażnik wyjścia HTTP”); poddomeny `danaco-nexus.pl` są jednym serwisem w rozumieniu przeglądarki | tak |

---

## 13. Pierwsze kroki

| Dzień | Krok | Kryterium |
|---|---|---|
| E0 | decyzje z rozdziału „Decyzje właściciela” (przyjęte 04.10.2026) | wpisy w `nexus-platform/docs/decyzje/` |
| E0 | kontrola dokumentacji z `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu” | wynik pusty |
| 0 | kroki „Teksty” i „Pomoc, wiedza, blog, strony treści” (`docs/architecture/plans/website.md`) — sprawy witryny | PR scalone |
| 0–5 | kroki „Konfiguracja GitHuba na obecnym koncie i planie” i „Repozytorium nexus-platform, pakiet nexus_wydania” — konfiguracja GitHuba, repozytorium `nexus-platform`, `nexus_wydania` | kryteria kroku „Repozytorium nexus-platform, pakiet nexus_wydania” |
| 5–17 | oba kroki kontraktów fundamentu w kodzie; kroki „Wspólna kontrola jakości” i „Szkielet repozytorium” — kontrola jakości i szablon; kroki „Schematy” i „Rejestr typów” — schematy i rejestr zdarzeń | schematy walidują przykłady z `docs/architecture/overview.md`, załącznik „Kontrakty wspólne — treść pełna”; `repozytorium sprawdz` zielone |
| 17 | założenie z szablonu repozytoriów `nexus-billing`, `nexus-design`, `nexus-agent`, `nexus-mail`, `nexus-cloud`, `nexus-one`, `nexus-chat`, `nexus-photos`, `nexus-password`, `nexus-builder`, `nexus-studio`, `nexus-video`, `nexus-workspace`, `nexus-agents` | pierwsze kroki (założenie repozytorium) planów zielone na `main` |
| co tydzień | przeliczenie harmonogramu (załącznik „Metoda harmonogramu”) na stanie kroków | raport dni wszystkich kamieni milowych z rozdziału „Kamienie milowe” |

---

## Załącznik A. Oznaczenia kroków

| Zapis | Plan |
|---|---|
| `<składnik>.<nn>` | krok planu `plan-wykonawczy-<składnik>.md` (np. `mail.05`, `agent-nexus.21`) |
| `platforma.E<nn>`, `platforma.W<nn>`, `platforma.K<nn>` | `docs/architecture/plans/platform.md`: część E (eksploatacja), część W (potok wydań), część K (kontrakty wspólne fundamentu w kodzie) |
| `platnosci.P<nn>`, `platnosci.U<nn>` | `docs/architecture/plans/billing.md`: część P (płatności), część U (uprawnienia); `U03a`, `U03b` — dwa etapy silnika migawki |
| `r04.R<nn>`, `r04.K<nn>` | `docs/adr/0004-shared-data-and-sync.md`: szyna zdarzeń (rozdział „Kroki wdrożenia”), kontrakt aplikacji Free (rozdział „Kroki wdrożenia kontraktu”) |
| `r07.<nn>`, `r09.<nn>`, `r12.<nn>`, `r13.<nn>`, `r14.<nn>`, `r15.<nn>`, `r06.<nn>` | kroki rozwiązań przekrojowych `docs/adr/<nn>-r<nn>.md` |

## Załącznik B. Metoda harmonogramu

- Harmonogram listowy: każda pula wykonawców (tabela w rozdziale „Obsada”) bierze krok o najdłuższej ścieżce do końca całości spośród kroków, których zależności są zakończone; remis — kolejność w planie. Naprawy audytu 06 (kroki od „Serwer Caddy i diagnostyka” do „Porządek” i krok „Naprawy audytu 06 w obecnym potoku danaco-nexus”) mają pierwszeństwo.
- Dane: czas i zależności odczytane z kolumn tabel kroków 26 plików `plan-wykonawczy-<id>.md` oraz `docs/adr/0004-shared-data-and-sync.md`, `docs/adr/0007-notifications.md`, `docs/adr/0009-mobile-and-desktop-clients.md`; kroki warunkowe „Indeks historii dla Nexus Search za zgodą”, „Dokumenty dla Nexus Search” i „KSeF” poza harmonogramem.
- Reguły: P1, P2, P3, P7, P8, P12 z rozdziału „Rejestr decyzji planu głównego”; pierwszy krok w nowym repozytorium czeka na krok „Szkielet repozytorium”; pozostałe kroki składnika czekają na jego pierwszy krok (szkielet repozytorium: pierwszy krok planu składnika, w płatnościach krok „Szkielet nexus-billing”; nie dotyczy platformy, witryny i tematów „Wspólne dane i synchronizacja”, „Powiadomienia w ekosystemie Nexus”, „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”).
- Poprawki kolejności (decyzja „Zależności wzajemne w planach rozstrzygnięte „dostawca przed odbiorcą””) — krok nie czeka na wskazany krok: „Rejestr klientów i serwerów zasobów w bazie” ← „API uprawnień”; „Oświadczenia planu” ← „Zdarzenia, integracja z entitlements i usuwanie konta”; „Procedura usunięcia konta” ← „Obserwowalność i kontrakt prywatności” w `docs/architecture/plans/agents.md` (`stop-runs` w `nexus-agents` testowane na atrapie); „Ekran /zaloguj” ← „Wezwania do działania”; „Caddy: jedno źródło” ← „Webhooki”, „Identity na przedsionku ekosystemu z własną bazą”; „Usługi per składnik fundamentu” ← „Wydanie” (home), „Identity na przedsionku ekosystemu z własną bazą”, „Wydanie” (płatności); „Sekrety” (platforma) ← „Sekrety” (płatności); „Przedsionek repozytorium (środowisko przedsionek)” ← „Artefakt i promocja przez potok”; „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć” i „Jednostki runnerów jednorazowych z limitami” ← „Runnery własne GitHuba”; „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć” i „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki” ← „Artefakt i rejestr”; „Rejestr pakietów” ← „Pakiety npm i Python”; „Skrypt nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py” ← `migracja.04`, `.05`; „Katalog cech” ← „Katalog”; „Model danych” (płatności) ← „Modele SQLAlchemy tabel uprawnień”; „Subskrypcje” i „Klienci dla ekranów” ← „Plan i płatności w features/plan”; „Zdarzenia, integracja z entitlements i usuwanie konta” ← „Oświadczenia planu”; „Organizacje Business” (płatności) ← „Zespół organizacji Business”; „API uprawnień” ← „Silnik migawki dla organizacji Business”; „Szkielet nexus-billing” i „Repozytorium nexus-identity” ← „Usługi per składnik fundamentu” (szkielet bez środowiska; wdrożenie w krokach przedsionka); „Organizacje Business i SSO organizacji” ← „Organizacje Business”, „Silnik migawki dla organizacji Business”; „Rezerwacja home.devices w nexus-identity” ← „Tokeny aplikacji natywnych”; „Most Nextclouda i zdarzenia cloud.*” ← „Źródło Nextclouda”; „Źródła Stalwarta” ← „Proces worker” (calendar), „Zdarzenia contacts.*”; „Silnik offline @nexus/jmap-sync” ← „Uogólnienie packages/sync do JmapTypeBackend<T>”; „Webmail w powłoce Nexus Home” ← „Zgodność CardDAV i integracja z Mail”; „Wydzielenie serwera Sync z nexus-account” ← „Wygaszenie nexus-mail-accounts i funkcji kont nexus-account”; „Kontrakt REST dla Nexus Password” ← „BFF i dostęp do Sync”, „Testy kontraktu dostępu do Sync po stronie Nexus Password”; „Przestrzenie pamięci Workspace” ← „Folder w Cloud i przestrzeń pamięci w Memory przy zakładaniu”; „Migawki sesji Agent SDK” ← „Sesje Agent SDK i kontekst pamięci”; „Narzędzie migracji danych dla rozwiązania „Start bez migracji danych z Nexusa 1.0”” ← „Przełączenie produkcji” (`docs/architecture/plans/agent-nexus.md`); „Obserwowalność i obciążenie” (memory) ← „Indeksowanie danych aplikacji Free po zgodzie `mode=indexed`”; „Wejście Premium” (search) ← „Indeksowanie danych aplikacji Free po zgodzie `mode=indexed`”; „API v1 rozmów i przebiegów” ← „Zgody i punkt decyzji”; „Rejestr narzędzi z pakietów składników” ← „JobSpec i wykonawca renderów na kind=program”; „Wsparcie przełączenia trybu głosowego i dyktowania Nexus AI” ← „Tryb głosowy i dyktowanie”; „@nexus/design-shell” ← „Migracja Nexus Mail”; „Testy E2E Playwright” (home) ← „Organizacja Business i udostępnianie”; `migracja.07` ← „Przełączenie produkcji” (płatności); `migracja.08` ← „Przełączenie z Nexus AI i wygaszenia”; `migracja.10` ← „Przełączenie produkcji w oknie przełączenia migracji (poczta, kalendarze, MX nexus.mail.pl)”; `migracja.16` ← `migracja.08`–`.12`; „Wydanie” (tożsamość) ← `migracja.18`; „Przełączenie produkcji” (płatności) ← `migracja.18`; kroki okien: „Przełączenie produkcji w oknie przełączenia migracji (poczta, kalendarze, MX nexus.mail.pl)” i „Narzędzie migracji `packages/migration`” (calendar) ← `migracja.19`; „Przełączenie z Nexus AI i wygaszenia”, „Przełączenie produkcji” (agent-nexus), „Narzędzie migracji danych dla rozwiązania „Start bez migracji danych z Nexusa 1.0””, „Przekazanie danych do migracji r10”, „Migracja stron z Nexus AI”, „Skrypty migracji dla r10 w `nexus-platform/migrations/workspace/`”, „Migracja danych” (agents) ← `migracja.20`.
- Zależności dodane: `migracja.18` → „Przełączenie produkcji” (płatności); „Przełączenie produkcji” (płatności) → „Wydanie” (płatności, część płatności); `migracja.19` → „Przełączenie produkcji w oknie przełączenia migracji (poczta, kalendarze, MX nexus.mail.pl)”, „Narzędzie migracji `packages/migration`” (calendar), `migracja.09`, `migracja.10`, „Wydanie” (mail), „Wydanie” (calendar), „Wydanie” (contacts); `migracja.20` → kroki okna przełączenia migracji: chmura, AI, strony, witryna, `migracja.08`, `.11`, `.12`, „Porównanie treści 1:1” (witryna) i wydania 9 usług Premium oraz „Wydanie” (cloud); „Potok wydań” (agent-nexus) → „Zgody i punkt decyzji”; „Rejestracja działań Agenta dla deklaracji aplikacji Free i Nexus Home” → „API v1 rozmów i przebiegów”; „Wygaszenie nexus-mail-copilot” i „Wygaszenie nexus-one/nexus-copilot” → `migracja.20`.
- Wynik: 546 kroków, 2125,5 osd w harmonogramie (etap przełączenia i naprawy obecnego systemu poza harmonogramem) (bez tematów r05, r06, r12, r13, r14, r15 — 265,5 osd wykonywane przez zespół przekrojowy).
- Ograniczenia metody: czas kroku jest stały (bez narzutu koordynacji); oczekiwania kalendarzowe ujęto osobno (rozdział „Oczekiwania kalendarzowe (poza harmonogramem listowym)”); zależności miękkie traktowane jak twarde poza poprawkami kolejności. Przy zmianie planów składników harmonogram liczy się ponownie tymi samymi regułami.

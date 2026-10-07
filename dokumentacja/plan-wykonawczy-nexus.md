# Plan wykonawczy Nexus 2.0 — całość

| Pole | Wartość |
|---|---|
| Zlecenie | `/danaco-projects/danaco-nexus-2.0/repozytorium/dokumentacja/ZLECENIE.md` (właściciel, 2026-10-03) |
| Rola dokumentu | plan wykonania całego przedsięwzięcia: etapy, kolejność 26 składników, harmonogram, ścieżka krytyczna, potok repozytoriów, migracja klientów, kamienie milowe, kryteria ukończenia, nakład, ryzyka, decyzje właściciela |
| Data | 2026-10-04 |
| Podstawa | `architektura-nexus.md` (rozstrzygnięcia wiążące rozdz. 0.4, kontrakty zał. A), `struktura-ekosystemu.md`, 26 plików `plan-wykonawczy-<id>.md` i 26 plików `architektura-<id>.md`, rozwiązania przekrojowe `solutions/01-r01.md`–`solutions/15-r15.md` |
| Hierarchia przy sprzeczności | `ZLECENIE.md` → rozstrzygnięcia wiążące (`architektura-nexus.md` rozdz. 0.4) → `architektura-nexus.md` → ten dokument → pliki składników i rozwiązań |
| Jednostki | nakład w osobodniach (osd); terminy w dniach roboczych od startu prac (dzień 0); miesiąc ≈ 21 dni roboczych |

## Spis treści

0. Stan dokumentów i ustalenia obowiązujące
1. Cel i wynik końcowy
2. Nakład całości
3. Etapy wykonania
4. Kolejność składników i harmonogram
5. Ścieżka krytyczna
6. Potok repozytoriów
7. Migracja obecnych klientów i projektów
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

Plan używa wyłącznie wersji z rozstrzygnięć wiążących (`architektura-nexus.md` rozdz. 0.4) i kontraktów z zał. A. Nazwy wycofane wymienia wyłącznie `architektura-nexus.md` rozdz. 18.

| Sprawa | Wersja obowiązująca |
|---|---|
| Trasy | publiczne `/api/<id>/v1/...`, wewnętrzne `/api/<id>/v1/internal/...` (port wewnętrzny); uprawnienia `GET /api/billing/v1/entitlements/{sub}` (zał. A.1) |
| Kontrola stanu i metryki | `/health/live`, `/health/ready` na porcie HTTP usługi; `/metrics` na porcie wewnętrznym `+1`; nazwy `nexus_<id>_<miara>_<jednostka>` |
| Zdarzenia | koperta z zał. A.5 (`id` UUIDv7, `type`, `source` = `nexus-<repo>/<proces>`, `subject`, `time`, `data_version`, `request_id`, `data`); tabele `event_outbox`, `processed_events`; nazwy `<id>.<obiekt>.<czynność>` według rejestru `solutions/04-r04.md` rozdz. 5.10 |
| Usunięcie konta | konsument `identity.account.deleted` → `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` → `identity.account.purged` (zał. A.7) |
| Eksport | `identity.account.export_requested` → `PUT /api/identity/v1/internal/exports/{id}/parts/{skladnik}` → `identity.account.export_ready` |
| Tokeny | `aud = nexus-<id>`; zakresy `nexus.<id>.<czynność>`, wewnętrzne `nexus.<id>.internal` z listą `x-nexus-clients`; wymiana RFC 8693 dla warstwy 3 (zał. A.3–A.4) |
| Przeglądarka | BFF z ciasteczkiem `__Host-`, tokeny tylko po stronie serwera, `X-Nexus-Request` + `Origin`; moduły usług Premium wołają `nexus-agent` przez pośrednika BFF swojego pochodzenia; punkty rozszerzeń w aplikacjach Free — BFF Agenta (zał. A.8, rozdz. 14.1) |
| Błędy | RFC 9457, `type = https://danaco-nexus.pl/problemy/<kod>`; 19 kodów z zał. A.2 |
| Porty | `9200 + 10·n` (n — pozycja w `architektura-nexus.md` rozdz. 0.3): produkcja `+0`/`+1`, przedsionek składnika `+5`/`+6`, przedsionek ekosystemu `test` `+7`/`+8`, procesy dodatkowe `+2`/`+3` (zał. B) |
| Środowiska | `produkcja`, `test` (przedsionek ekosystemu, `test.danaco-nexus.pl`), `przedsionek` (przedsionek składnika, `<id>.przedsionek.danaco-nexus.pl`); przypięcie wersji: `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) (zał. A.12) |
| Punkty Premium | `extensions/premium.json` w aplikacji Free i Nexus Home; `extensions.json` w usłudze Premium; zdarzenia `<id>.premium_extension.viewed` / `.activated` (zał. A.8, kontrakt `solutions/04-r04.md` rozdz. 15) |
| Pakiety | `@nexus/*` (Verdaccio `127.0.0.1:4873`) i `nexus-*` (PEP 503 `127.0.0.1:4874`), zał. A.11 |
| Python | 3.12 (`.python-version` = `3.12`, `requires-python = "==3.12.*"`), zał. A.10 |
| Obecny system (decyzja właściciela 04.10.2026) | obecny Nexus AI (`danaco-nexus.pl`, repozytorium `danaco-nexus`, jego baza, Stalwart, Nextcloud i płatności Stripe) działa dalej bez zmian i służy testerom; Nexus 2.0 powstaje wyłącznie w nowych repozytoriach i nowych środowiskach; żaden krok tego planu nie zmienia obecnego systemu; przełączenie, migracja danych i wygaszenia to osobny etap przełączenia (rozdz. 7), uruchamiany poleceniem właściciela po testach |
| Środowisko testerów | `beta.danaco-nexus.pl` (przedsionek ekosystemu) z bramką hasła podglądu (`architektura-nexus.md` rozdz. 15.7; hasło przekazuje testerom właściciel); od pierwszej budowy ekosystemu (kamień M7) Stripe w trybie live — testerzy płacą prawdziwymi kartami; konta zakładane od nowa; poczta testerów w domenie `test.nexus.mail.pl` |

### 0.2 Stan ujednolicenia dokumentów

Pliki składników i rozwiązań ujednolicono z rozstrzygnięciami wiążącymi 2026-10-04 (trasy, porty, kody błędów, koperta zdarzeń, usunięcie konta i eksport, BFF i pośrednicy, nazwy pakietów, numeracja kroków). Warunkiem wejścia etapu E1 jest pusty wynik kontroli dokumentacji z `architektura-nexus.md` rozdz. 18 (polecenia `rg` i kontrole uzupełniające); tę samą listę nazw wycofanych sprawdza bramka każdego repozytorium (`nexus-platform/contracts/wycofane-nazwy.txt`).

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

Procesy dodatkowe (hosting Builder, `memory-worker`, `agents-scheduler`, `agents-triggers`, `workspace-terminal`) dostają `+2`/`+3` w produkcji; wartości per składnik podaje rozdz. 0 jego architektury, przydział — `nexus-platform/uslugi/skladniki.json` (krok `platforma.E24`).

---

## 1. Cel i wynik końcowy

Wynikiem jest ekosystem Nexus 2.0 pod kontem Nexus Home, wydawany jedną budową `nexus-home` na `danaco-nexus.pl`:

| Warstwa | Składniki | Repozytoria |
|---|---|---|
| 1. Nexus Home i tożsamość | `home`, `tozsamosc` | `nexus-home/kod/panel-konta`, `nexus-home/kod/konta` |
| 2. Aplikacje Free (bez AI) | `mail`, `one`, `cloud`, `photos`, `calendar` (z notatkami), `contacts`, `password`, `wallet`, `chat`, `search` | `nexus-<id>` (10) |
| 3. Nexus Premium | `agent-nexus`, `ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents` | `nexus-agent`, `nexus-<id>` (9) |
| 4. Platforma i elementy wspólne | `platforma`, `platnosci`, `design`, `witryna`, `migracja` | `nexus-platform` (z `migrations/`), `nexus-billing`, `nexus-design`, `nexus-website` |

Razem 26 składników i 25 repozytoriów w `DanacoGroup` (27 z `nexus-mobile` i `nexus-desktop` — decyzja D17). Wynik tego planu: cały ekosystem działa dla testerów na `beta.danaco-nexus.pl` z prawdziwymi płatnościami (od dnia 97,5) oraz sprzedaż w Google Play i App Store. Obecny system działa w tym czasie bez zmian. Przełączenie `danaco-nexus.pl`, przeniesienie danych obecnych klientów i wygaszenie starych systemów to etap przełączenia (rozdz. 7) — poza harmonogramem, na polecenie właściciela.

---

## 2. Nakład całości

### 2.1 Składniki

Wartości są sumami tabel kroków planów składników (kontrola: `architektura-nexus.md` rozdz. 18, „suma nakładu planu składnika równa wartości w planie głównym”).

| Warstwa | Składnik | Repozytorium | Kroki planu | Osd |
|---|---|---|---|---|
| fundament | `home` | `nexus-home` | `home.01`–`home.18` | 63,5 |
| fundament | `tozsamosc` | `nexus-identity` | `tozsamosc.01`–`tozsamosc.21` | 94 |
| fundament | `platnosci` | `nexus-billing` | `platnosci.P01`–`P19`, `platnosci.U01`–`U16` (z `U03a`, `U03b`), `P21`, `P22` (sklepy) | 107,5 |
| fundament | `design` | `nexus-design` | `design.01`–`design.24` (w tym `design.13`–`.16`, 22 osd, w repozytoriach aplikacji; `design.24` wzorce ekranów 19 aplikacji) | 108 |
| fundament | `witryna` | `nexus-website` | `witryna.01`–`witryna.19` | 55 |
| fundament | `platforma` | `nexus-platform` | `platforma.E01`–`E35` (76), `platforma.W01`–`W22` (85,5) | 161,5 |
| fundament | kontrakty fundamentu | `nexus-platform/kontrakty` | `platforma.K01`, `platforma.K02` | 8 |
| fundament | `migracja` | `nexus-platform/migracje` | `migracja.01`–`migracja.23` | 33 (+5 rezerwy) |
| | **Razem fundament** | | | **630,5** |
| Free | `mail` | `nexus-mail` | `mail.01`–`mail.21` | 80,5 |
| Free | `one` | `nexus-one` | `one.01`–`one.29` (desktop Linux i Windows 106; macOS `one.25` 8; Android `one.26` 25; warunkowy `one.29` 4) | 143 |
| Free | `cloud` | `nexus-cloud` | `cloud.01`–`cloud.22` | 75,5 |
| Free | `photos` | `nexus-photos` | `photos.01`–`photos.15` | 54,5 |
| Free | `calendar` | `nexus-calendar` | `calendar.01`–`calendar.18` | 80 |
| Free | `contacts` | `nexus-contacts` | `contacts.01`–`contacts.14` | 47 |
| Free | `password` | `nexus-password` | `password.01`–`password.19` (bez zewnętrznego audytu) | 83 |
| Free | `wallet` | `nexus-wallet` | `wallet.01`–`wallet.13` (warunkowy `wallet.13` 1,5) | 37,5 |
| Free | `chat` | `nexus-chat` | `chat.01`–`chat.19` (bez rozmów szyfrowanych) | 61 |
| Free | `search` | `nexus-search` | `search.01`–`search.19` | 77 |
| | **Razem aplikacje Free** | | | **739** |
| Premium | `agent-nexus` | `nexus-agent` | `agent-nexus.01`–`.28` | 129 |
| Premium | `ai` | `nexus-ai` | `ai.01`–`ai.18` | 63 |
| Premium | `memory` | `nexus-memory` | `memory.01`–`memory.17` | 92 |
| Premium | `workspace` | `nexus-workspace` | `workspace.01`–`.19` (57) + dopłata obserwowalności 1,5 | 58,5 |
| Premium | `agents` | `nexus-agents` | `agents.01`–`agents.15` | 58,5 |
| Premium | `builder` | `nexus-builder` | `builder.01`–`builder.22` | 95,5 |
| Premium | `studio` | `nexus-studio` | `studio.01`–`studio.21` | 86,5 |
| Premium | `video` | `nexus-video` (z `nexus-media-core`) | `video.01`–`video.18` | 69,5 |
| Premium | `audio` | `nexus-audio` | `audio.01`–`audio.17` | 60,5 |
| | **Razem usługi Premium** | | | **713** |

Zmiany względem poprzedniej wersji planu: BFF z trasami powłoki i pośrednikiem do `nexus-agent` w modułach usług Premium (`ai.03`, `memory.12`, `workspace.13`, `agents.09`, `builder.10`, `studio.15`, `video.12`, `audio.12`), katalog biblioteki serwera wszystkich działów w Studio (`studio.12`), trasy udostępnień Cloud dla Workspace (`cloud.12`), uzupełnienia fundamentu (`platnosci`, `design`, `home`) i aplikacji Free z ujednolicenia 2026-10-04.

### 2.2 Tematy przekrojowe (liczone raz, poza sumami składników)

| Temat | Gdzie wykonywany | Osd | Uwaga |
|---|---|---|---|
| r04 szyna zdarzeń (`r04.R01`–`R13`, 37,5) i kontrakt aplikacji Free (`r04.K01`–`K09`, 18) | `nexus-platform` (pakiety `events-*`, `app-contract-*`) | 55,5 | zespół kontraktu |
| r07 powiadomienia (moduł `notifier`, `r07.01`–`r07.12`) | `nexus-home` | 36 | poza 63,5 osd `home` |
| r14 cennik i lejek | `nexus-billing`, `nexus-website` | 24 | treść `catalog/cennik.json` przed `platnosci.P03` |
| r15 wsparcie i eksploatacja (moduły `support`, `status`, `help`, runbooki) | `nexus-platform` | 60,5 | bez panelu operatora (liczony w `platforma.E19`–`E20`) |
| r06 kroki poza repozytorium `search` | — | 2,5 | |
| r09 klienci natywni (`r09.01`–`r09.16`) | `home` 65, `platforma` 7, `one` 5, `ai` 6, `migracja` 1, aplikacje 9,5 | 93,5 | poza planami tych składników |
| r12 obserwowalność (netto) | `platforma`, `home`, `migracja`, fundament, aplikacje Free | 67 | dopłaty w `agent-nexus.20` i `workspace` liczone w składnikach |
| r13 bezpieczeństwo i RODO (netto) | `platforma` 45,5, `tozsamosc` 5,5, `home` 11,5, `platnosci` 2,5, `witryna` 4,5, Free 10, Premium 19, `design` + `migracja` 1 | 99,5 | piaskownica liczona wyłącznie w `agent-nexus.09`–`.12`, `.28` |
| r05 styki pamięci w innych składnikach | aplikacje Free z katalogu zgód 7, `home` 3, `platforma` 1,5, `agent-nexus` 0,5 | 12 | `tozsamosc` (3), `search.15` (5), `platnosci.U01` (0,5) i `audio.12` (0,5) w planach składników (`solutions/05-r05.md` rozdz. 12) |
| | **Razem tematy** | **450,5** | |

### 2.3 Suma

| Pozycja | Osd |
|---|---|
| fundament | 630,5 |
| aplikacje Free | 739 |
| usługi Premium | 713 |
| tematy przekrojowe | 450,5 |
| **Razem (wszystkie kroki planów)** | **2533** |
| w tym etap przełączenia (rozdz. 7; poza harmonogramem, na polecenie właściciela) | 126,5 (+ 5 rezerwy migracji) |
| w tym naprawy obecnego systemu (`platforma.E01`–`E09`, `W01`; poza planem, wyłącznie na polecenie właściciela) | 8,5 |
| **Do wykonania w tym planie** | **2398** |
| wariant bez Nexus One na macOS i Androidzie (`one.25`, `one.26` po wydaniu Free) | 2365 |
| wariant bez kroków warunkowych `one.29` (O-04) i `wallet.13` (O-05) | 2392,5 |

Poza sumą: krok warunkowy `platnosci.P20` (KSeF, 6 osd, decyzja S2), zewnętrzny audyt kryptograficzny Nexus Password (3–6 tygodni kalendarzowych, koszt wykonawcy), rozmowy szyfrowane Nexus Chat (ok. 30 osd, decyzja D33), stała obsługa Chromium (ok. 72 osd/rok desktop, 104 osd/rok z macOS i Androidem). Klony głosu (`audio.10`, 5 osd) są w sumie; wydanie warunkowe (D26).

---

## 3. Etapy wykonania

Dni — wariant zalecany (rozdz. 4.2).

| Etap | Zakres | Kroki | Dni | Kryterium zamknięcia (maszynowe) |
|---|---|---|---|---|
| **E0. Przygotowanie** | decyzje właściciela oznaczone „E0” w rozdz. 11; konto GitHub; obsada; zatwierdzenie pakietów systemowych | `platforma.W02` | przed dniem 0 | kontrola dokumentacji z `architektura-nexus.md` rozdz. 18 — wynik pusty; decyzje E0 zapisane w `nexus-platform/docs/decyzje/` |
| **E1. Fundament techniczny** | `nexus-platform` (narzędzie `nexus-wydania`, bramka, szablon repozytorium, runnery, rejestr artefaktów, przedsionek składnika, promocja), środowiska i usługi wspólne, Caddy z rejestru, sekrety, `doctor`, Verdaccio i PEP 503, kontrakty `platforma.K01`–`K02`, szyna zdarzeń | `platforma.E01`–`E18`, `E27`–`E35`; `platforma.W01`–`W10`, `W18`; `platforma.K01`–`K02`; `r04.R01`–`R06` | 0–56,5 | `nexus-wydania repozytorium sprawdz` zielone dla repozytorium próbnego; pierwszy składnik w kanale `wewnetrzna`; `npm view @nexus/design-tokens --registry=http://127.0.0.1:4873/` zwraca wersję; `nexus-doctor` zielony w `produkcja`, `test`, `przedsionek` |
| **E2. Tożsamość, płatności, uprawnienia, system projektowy, Nexus Home** | `nexus-identity` (wydzielenie, rejestr klientów, oświadczenia planu, wymiana tokenu, MFA, passkeys, dostawcy, organizacje, usuwanie i eksport), `nexus-billing` (Stripe, księga kredytów, rezerwacje, uprawnienia), `nexus-design` 1.0, `nexus-home` (konto, `/zaloguj`, preferencje, rejestr aplikacji, powłoka, plan), budowa główna i przedsionek ekosystemu, kontrakt aplikacji Free 1.0 | `tozsamosc.01`–`.20`, `platnosci.P01`–`P17`, `platnosci.U01`–`U16`, `design.01`–`.12`, `home.01`–`.18`, `platforma.W11`, `W19`, `r04.R10`–`R11`, `r04.K01`–`K09` | 17–97,5 | token OIDC przedsionka z `nexus_plan` i `nexus_active`; `e2e-raport.json` przedsionka ekosystemu ≥ 8 scenariuszy, konto Free → 402 dla warstwy 3; `@nexus/design-*@1.0.0` w rejestrze; `npm view @nexus/app-contract@1.0.0` zwraca wersję |
| **E3. Środowisko testerów z płatnościami live** | `beta.danaco-nexus.pl`: konto, logowanie, plan i zakup Stripe w trybie live; nowe konta testerów | `platforma.W11`, `tozsamosc.11`, `home.12`, `platnosci.P17`, `platnosci.U16` | 97,5 | zakup planu prawdziwą kartą na `beta.danaco-nexus.pl` → migawka uprawnień z planem ≤ 30 s; obecny system bez zmian (suma kontrolna wdrożenia `danaco-nexus` przed = po) |
| **E4. Aplikacje Free** | 10 aplikacji, `notifier` (r07), szyna i licznik w aplikacjach (`r04.R07`–`R09`, `R12`) | plany aplikacji Free; `r07.01`–`r07.12` | 17–146,5 | każda aplikacja: wydanie wewnętrzne (rozdz. 4.6) i wpis w `components.lock.json`; aplikacja dostępna testerom na `beta.danaco-nexus.pl`; E2E przepływów przekrojowych zielone; test „Free bez AI”: 0 żądań do hostów i tras warstwy 3 dla konta Free |
| **E5. Agent Nexus i usługi Premium** | `nexus-agent` (API v1, start przebiegów i zadań bez kolejki, piaskownica P1–P24, rejestr narzędzi, konektory, punkty rozszerzeń, wygaszenie bram modeli), `nexus-memory`, `nexus-ai`, `nexus-workspace`, `nexus-agents`, `nexus-builder`, `nexus-studio`, `nexus-video`, `nexus-audio`; klienci natywni r09 | plany usług Premium; `r09.01`–`r09.15` | 17–150,5 | `tests/piaskownica/` zielone na serwerze z `NEXUS_WYMAGAJ_PIASKOWNICY=1`; 9 wpisów Premium w `components.lock.json`; każde działanie `active` w `extensions/premium.json` ma rejestrację dostawcy (`r04.K06`) |
| **E6. Sprzedaż w sklepach i nowa witryna dla testerów** | Google Play Billing i App Store w `nexus-billing` oraz w aplikacji „Nexus” (`platnosci.P21`, `P22`, `r09.16`); nowa witryna na `beta.danaco-nexus.pl` (obecna `danaco-nexus.pl` bez zmian) | `platnosci.P21`, `P22`; `r09.16`; `witryna.01`–`.15`, `.19` | 68–161,5 | zakup testowy w Play i Sandbox App Store → plan w migawce; witryna na `test` z Lighthouse 100 |
| **E7. Platformy dodatkowe** | Nexus One macOS i Android, klienci natywni w sklepach | `one.25`, `one.26`; `r09.10`–`r09.12` | 133,5–164,5 | podpisane pakiety w kanale `stable`; wersje w ścieżkach testów sklepów |
| **Etap przełączenia (poza planem, na polecenie właściciela)** | przeniesienie danych obecnych klientów (okna O1–O3), przełączenie `danaco-nexus.pl`, wygaszenie monolitu i starych systemów | rozdz. 7 | po testach | rozdz. 7.2 |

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

Harmonogram policzono metodą listową (załącznik B) dla 546 kroków planów składników i rozwiązań r04, r07, r09 (2125,5 osd; bez etapu przełączenia i napraw obecnego systemu) w trzech wariantach obsady. Wykonawca oznacza jedno stanowisko pracujące pełny dzień roboczy nad jednym krokiem naraz.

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
| M1 fundament techniczny | 55 | 55 | **55** |
| M2 kontrakt kredytów dla usług Premium (`platnosci.P08`) | 48 | 48 | **48** |
| M3 płatności i uprawnienia | 89,5 | 89,5 | **89,5** |
| M4 jedno OIDC (`tozsamosc.11`) | 80,5 | 80,5 | **80,5** |
| M5 ekosystem na `test`, kontrakt Free 1.0 | 92 | 92 | **92** |
| M6 Nexus Home z powłoką | 97,5 | 97,5 | **97,5** |
| M7 testerzy: konto, plan i płatności live na `beta.danaco-nexus.pl` | 97,5 | 97,5 | **97,5** |
| M8 Agent Nexus: API v1 i zadania | 92,5 | 92,5 | **92,5** |
| M9 Agent Nexus w produkcji wewnętrznej | 105,5 | 105,5 | **105,5** |
| pierwsza aplikacja Free w produkcji wewnętrznej (Cloud) | 119 | 119 | **103** |
| M11 punkty rozszerzeń Premium | 96,5 | 96,5 | **96,5** |
| M12 sprzedaż w Google Play i App Store | 161,5 | 161,5 | **161,5** |
| M13 10 aplikacji Free dla testerów | 194,5 | 177,5 | **146,5** |
| 9 usług Premium w produkcji wewnętrznej | 164,5 | 150,5 | **150,5** |
| M14 9 usług Premium i nowa witryna dla testerów | 164,5 | 150,5 | **150,5** |
| koniec całości | 212,5 | 178,5 | **164,5** |

W wariancie zalecanym: testerzy kupują plany prawdziwymi kartami po ok. 4,6 miesiąca, 10 aplikacji Free dla testerów po ok. 7 miesiąca, sprzedaż w sklepach gotowa po ok. 7,7 miesiąca, usługi Premium dla testerów po ok. 7,2 miesiąca, całość z klientami natywnymi po ok. 7,8 miesiąca. Obecny system działa przez cały ten czas.

### 4.4 Oczekiwania kalendarzowe (poza harmonogramem listowym)

| Oczekiwanie | Gdzie | Wpływ na termin w wariancie zalecanym |
|---|---|---|
| zewnętrzny audyt kryptograficzny Nexus Password 3–6 tygodni | od `password.14` (dzień 128,5) | wydanie Password testerom bez zmian; wydanie publiczne po raporcie audytu (etap przełączenia) |
| weryfikacja kart sklepów i aplikacji (Google Play, App Store) | `r09.10`, `r09.16` | dni kalendarzowe sklepów poza harmonogramem; sprzedaż w sklepach po zatwierdzeniu wersji |
| oczekiwania etapu przełączenia (okna w niedziele, 14 dni podwójnego działania, 30 dni witryny) | rozdz. 7 | poza tym planem |

### 4.5 Pasma prac (wariant zalecany)

| Składnik | Dni | 0–20 | 20–40 | 40–60 | 60–80 | 80–100 | 100–120 | 120–140 | 140–160 | 160–180 |
|---|---|---|---|---|---|---|---|---|---|---|
| `platforma` | 0–98,5 | ■ | ■ | ■ | ■ | ■ |  |  |  |  |
| r04 szyna i kontrakt Free | 11–103,5 | ■ | ■ | ■ | ■ | ■ | ■ |  |  |  |
| `tozsamosc` | 23–93 |  | ■ | ■ | ■ | ■ |  |  |  |  |
| `platnosci` | 23–96 |  | ■ | ■ | ■ | ■ |  |  |  |  |
| `design` | 17–121 | ■ | ■ | ■ | ■ | ■ | ■ | ■ |  |  |
| `home` | 23–97,5 |  | ■ | ■ | ■ | ■ |  |  |  |  |
| `witryna` | 0–98 | ■ | ■ | ■ | ■ | ■ |  |  |  |  |
| r07 `notifier` | 28–128,5 |  | ■ | ■ | ■ | ■ | ■ | ■ |  |  |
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
| r09 klienci natywni | 17–164,5 | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ | ■ |

Pasmo obejmuje okres od pierwszego do ostatniego kroku składnika, łącznie z oczekiwaniem na zależności i krokami po wydaniu (wygaszenia, dokumentacja).

### 4.6 Terminy wydań wewnętrznych (wariant zalecany)

| Aplikacja Free | Wydanie wewnętrzne | Krok | Usługa Premium | Wydanie wewnętrzne | Krok |
|---|---|---|---|---|---|
| Cloud | 103 | `cloud.20` | Agent Nexus | 105,5 | `agent-nexus.21` |
| Calendar | 113,5 | `calendar.15` | Memory (bez indeksowania danych aplikacji) | 125,5 | `memory.16` |
| Wallet | 117,5 | `wallet.11` | Video | 128 | `video.15` |
| Mail | 118 | `mail.15` | Builder | 126,5 | `builder.20` |
| Contacts | 123 | `contacts.11` | Memory — indeksowanie danych aplikacji (drugie wydanie) | 137 | `memory.08` |
| Photos | 126,5 | `photos.14` | Agents | 135 | `agents.14` |
| Search | 129 | `search.18` | Workspace | 139 | `workspace.17` |
| One (desktop Linux i Windows) | 133,5 | `one.24` | Audio | 136,5 | `audio.15` |
| Chat | 138,5 | `chat.18` | Studio | 149 | `studio.18` |
| Password | 141,5 (publicznie po raporcie audytu) | `password.16` | AI | 150,5 | `ai.15` |

Fundament: `design.12` (1.0.0) — 61,5; `tozsamosc.11` — 80,5; `platnosci.P17` — 95; `platnosci.U16` — 96; `home.12` — 97,5.

### 4.7 Tryb wykonania: orkiestracja agentów (decyzja D7, 04.10.2026)

Plan wykonują agenci Claude Code uruchamiani orkiestracją (narzędzie Workflow) z konta `admin`. Harmonogram z rozdz. 4.2–4.6 wyznacza kolejność i równoległość; „dzień” harmonogramu jest jednostką szacunku i priorytetu, nie dniem kalendarza. Oczekiwania kalendarzowe z rozdz. 4.4 (cień płatności 7 dni, okna w niedziele, audyt Password, 14 dni podwójnego działania) obowiązują w czasie rzeczywistym.

| Element | Ustalenie |
|---|---|
| Liczba agentów naraz | do 47 — jedno stanowisko z tabeli 4.2 = jeden agent; orkiestrator nie uruchamia więcej niż 47 kroków jednocześnie (limit konta: `CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS`) |
| Model | Sonnet 5.5 dla wszystkich kroków; przegląd wyglądu przy kamieniach (porównanie zrzutów ze wzorcami, ocena czytelności i spójności) — osobny agent przeglądu; plan podaje dla każdego kroku zakres, pliki, zależności i kryteria, więc agent nie projektuje, tylko wykonuje |
| Jednostka pracy | jeden krok planu składnika (`<składnik>.<nn>`, `platforma.E/W/K<nn>`, `rNN.<nn>`); krok dostępny, gdy wszystkie jego zależności mają stan `zakonczony` |
| Wejście agenta (mało czytania, dużo pisania) | wiersz kroku z planu składnika, wskazane w nim rozdziały architektury (wycinki, nie całe pliki), rozstrzygnięcia wiążące z `architektura-nexus.md` rozdz. 0.4 i zał. A potrzebne krokowi, stan z `state/<krok>.json`; orkiestrator składa to wejście, agent nie przegląda całej dokumentacji |
| Długość przebiegu | krok do 2 osd — jeden przebieg agenta; krok dłuższy — agent najpierw zapisuje w `state/<krok>.json` listę etapów (każdy ≤ 150 zmienionych linii kodu i kończy się commitem z zieloną `bramka --jakosc`), potem wykonuje je po kolei w jednym przebiegu albo w kolejnych |
| Zapis na bieżąco | kod — w drzewie roboczym `worktrees/<krok>/` (`git worktree` repozytorium składnika, gałąź `krok/<krok>`), commit po każdym etapie; stan — `state/<krok>.json` (`krok`, `stan`: `oczekuje`/`w_toku`/`do_weryfikacji`/`zakonczony`/`zablokowany`, `galaz`, `ostatni_commit`, `etapy[]`, `blokada`); dziennik — dopisywany po każdym etapie `logs/<krok>.md` (co zrobione, co dalej); jeden plik stanu na krok, więc 47 agentów nie pisze do wspólnego pliku |
| Miejsce | `/danaco-projects/danaco-nexus-2.0/materialy/budowa/` (`state/`, `logs/`, `worktrees/`, `README.md` katalogu); repozytoria wewnętrzne aplikacji `/danaco-projects/danaco-nexus-2.0/<element>/kod` |
| Kontrola w trakcie pracy (decyzja właściciela 04.10.2026) | trzy poziomy z `architektura-platforma.md` W 2.5.0: po każdej małej zmianie `bramka` (≤ 5 s), przy każdym commicie etapu wszystkie testy jednostkowe repozytorium (`bramka --pelna`) i `bramka --jakosc` (razem ≤ 5 s, etap ≤ 150 zmienionych linii kodu), pełna bramka CI tylko raz na PR (≤ 400 zmienionych linii kodu); agent nie przechodzi do następnej zmiany przy czerwonym wyniku; pliki ≤ 400 linii, funkcje ≤ 60 linii, komponenty po jednym na plik (`architektura-nexus.md` zał. A.13) |
| Zakończenie kroku | krok z interfejsem: agent uruchamia aplikację na podglądzie PR, przechodzi ekrany w przeglądarce i dołącza zrzuty (kontrola 33 — rozstrzygnięcie wiążące 22); bez zielonej kontroli 33 krok nie jest ukończony; agent uruchamia kryteria z kolumny „Kryterium”, otwiera PR do `main` (`gh pr create`; krok dłuższy — kilka PR, każdy ≤ 400 linii), ustawia `do_weryfikacji`; po zielonym CI i scaleniu orkiestrator ustawia `zakonczony` i usuwa drzewo robocze kroku |
| Przerwanie sesji | utrata sesji nie traci pracy: commity i pliki stanu są na dysku. Właściciel przełącza konto, uruchamia nową sesję, przejmuje sesję (`/sesja-przejmij <id>`) i poleca kontynuację orkiestracji. Nowy orkiestrator czyta `stan/`: kroki `w_toku` wznawia od ostatniego etapu (`ostatni_commit`, `logs/<krok>.md`), kroki `do_weryfikacji` sprawdza na GitHubie, potem dobiera kolejne kroki dostępne. Wznowienie Workflow `resumeFromRunId` działa tylko w tej samej sesji, dlatego jedynym źródłem stanu jest `stan/` |
| Kroki wymagające właściciela | decyzje z rozdz. 11, zatwierdzenie pakietów straży pakietów (`sudo danaco-zatwierdz-pakiet`), DNS, tryb live Stripe, umowy i audyty zewnętrzne, akceptacja treści witryny 1:1 — agent ustawia `zablokowany` z opisem w `blokada`, orkiestrator pracuje dalej nad pozostałymi krokami i zbiera blokady w raporcie |
| Kontrola kamieni i pokazy | po każdym kamieniu (rozdz. 8) orkiestrator sprawdza kryteria kamienia, zapisuje wynik w `logs/milestones.md` i publikuje pokaz dla właściciela (`nexus-wydania ekrany pokaz`): strona ze zrzutami wszystkich gotowych ekranów i odnośnikiem do `test.danaco-nexus.pl`; uwagi właściciela z pokazu trafiają jako kroki poprawek przed następnym kamieniem |

Pierwsza orkiestracja (etap E0) zakłada `/danaco-projects/danaco-nexus-2.0/materialy/budowa/` z `README.md` i pliki `state/<krok>.json` ze stanem `oczekuje` dla 609 kroków harmonogramu i kroków tematów przekrojowych.

---

## 5. Ścieżka krytyczna

Łańcuchy wiążące odtworzono wstecz od kroku docelowego: poprzednikiem jest zależność kończąca się w dniu startu kroku albo — gdy krok czekał na wolnego wykonawcę — poprzedni krok tej samej puli.

### 5.1 Do testerów z płatnościami live (M7, dzień 97,5)

`platforma.E12`, `E28`, `E10`, `E11`, `E16`, `E29`, `E33`, `E31`, `E32` — klaster przedsionków, szkielet `nexus-platform`, sekrety, runnery (0–20; jeden wykonawca części E) → `platforma.W05`, `W07`–`W10` runnery, artefakty, przedsionek, promocja, budowa główna (20–45) → `platforma.E15` Caddy z rejestru (45–48) → `platnosci.P06`, `P09` webhooki i subskrypcje (48–59) → `platnosci.U03a`, `U04`–`U07`, `U09` uprawnienia (59–74,5) → `tozsamosc.06` oświadczenia planu (74,5–78,5) → `home.05`, `.10`, `.06`, `.11`, `.12` konto, plan i budowa główna (78,5–97,5). Równolegle `platnosci.P16`, `P17` wydanie `nexus-billing` (do dnia 95).

### 5.2 Do 10 aplikacji Free dla testerów (M13, dzień 146,5)

Łańcuch z 5.1 do `platnosci.U09` → `platnosci.U08`, `U12`, `U10` (74,5–83,5) → `one.03`, `.13`, `.15`, `.08` (83,5–105,5) → `password.10` … `password.19` (105,5–146,5).

### 5.3 Do 9 usług Premium dla testerów (M14, dzień 150,5)

Łańcuch z 5.1 do `tozsamosc.06` → `memory.01`, `.02`, `.07` (78,5–94,5) → `agent-nexus.13`, `.21`, `.24` (94,5–107,5) → cały plan `ai` jednym wykonawcą (107,5–150,5).

### 5.4 Do końca całości (dzień 164,5)

Łańcuch z 5.1 do `home.15` → klienci natywni `r09.01` … `r09.11`, zakup w aplikacji `r09.16` (157,5–161,5), sklepy `r09.10`, `r09.12` (do dnia 164,5); jeden wykonawca r09. Równolegle `one.26` Nexus One na Androidzie (133,5–158,5).

### 5.5 Skrócenie ścieżek (do decyzji przy obsadzie)

Wyniki przeliczenia harmonogramu z dodatkowymi wykonawcami (wariant zalecany jako podstawa):

| Działanie | Testerzy z płatnościami (M7) | 10 aplikacji Free dla testerów | 9 usług Premium dla testerów | Koniec | Nowe ograniczenie |
|---|---|---|---|---|---|
| bez zmian (47) | 97,5 | 146,5 | 150,5 | 164,5 | — |
| drugi wykonawca `ai` (48) | 97,5 | 146,5 | 149 | 164,5 | O3: łańcuch `nexus-agent` → `ai` |
| drugi wykonawca `ai` i drugi `workspace` (49) | 97,5 | 146,5 | 149 | 164,5 | jw. — `workspace` nie leży na ścieżce |
| drugi wykonawca `photos` (48) | 97,5 | 146,5 | 150,5 | 164,5 | `photos` nie leży na ścieżce |
| drugi wykonawca części E platformy (48) | 94 | 143 | 147 | 161 | łańcuch `nexus-billing` → uprawnienia → Nexus Home |
| drugi wykonawca `nexus-billing` część P (48) | 97,5 | 146,5 | 150,5 | 164,5 | M2 w dniu 42,5 zamiast 48 |
| drugi wykonawca części P i drugi `ai` (49) | 97,5 | 146,5 | 149 | 164,5 | jw. |
| `ai`, `workspace`, `photos` po dwóch i drugi wykonawca części E (51) | 94 | 143 | 145,5 | 161 | łańcuch Password i Nexus One |

Wniosek: drugi wykonawca części E platformy przyspiesza wszystkie kamienie o ok. 3,5 dnia; drugi wykonawca `ai` przyspiesza usługi Premium; drugi wykonawca części P przyspiesza kontrakt kredytów (M2). Koniec całości wyznacza jeden wykonawca klientów natywnych r09.

---

## 6. Potok repozytoriów

### 6.1 Przepływ: składnik → przedsionek → produkcja wewnętrzna → budowa główna → przedsionek ekosystemu → produkcja publiczna

| Etap | Miejsce | Warunek przejścia (maszynowy) | Polecenie | Cofnięcie |
|---|---|---|---|---|
| 1. Gałąź kroku | gałąź kroku w repozytorium wewnętrznym aplikacji `nexus-<aplikacja>/kod` | bramka zielona (kontrole 1–24, 28–31 i 33 „działa i wygląda”, w tym „Free bez AI” z `nexus-platform/contracts/free-bez-ai.json` dla 16 repozytoriów warstw 1, 2, 4 oraz kontrola `wycofane-nazwy`) | `repozytorium/wydania/budowa/bramka-kroku.sh` na serwerze (bramka każdej części aplikacji) | porzucenie gałęzi kroku |
| 2. `main` | `main` repozytorium wewnętrznego aplikacji po scaleniu lokalnym (bez PR i bez GitHuba) | zielona bramka wszystkich części aplikacji na tym samym commicie, pełne testy z kontrolą liczby, kontrole 25–27 | `repozytorium/wydania/budowa/scal-krok.sh` (scalenie, potem `git subtree` do `repozytorium/<element>` i wypchnięcie `DanacoGroup/danaco-nexus-2.0`) | `git revert` w `nexus-<aplikacja>/kod` |
| 3. Przyjęcie | `/danaco-projects/danaco-nexus-2.0/materialy/potok/wydania/incoming/ready/` → `rejestr/skladniki/<id>/wersje/<RRRRMMDD>-<GGMMSS>-<commit>/` | commit na `main` repozytorium wewnętrznego aplikacji, bramka `success`, sumy, podpis, manifest wersji 1 | `nexus-wydania przyjmij`; zdarzenie `platform.release.accepted` | wersja nieprzyjęta, `platform.release.rejected` |
| 4. Przedsionek składnika | `<id>.przedsionek.danaco-nexus.pl`, środowisko `przedsionek`, baza `nexus_<id>_przedsionek` | migracje `expand` kod 0, `GET /health/ready` 200, sondy publiczne 200, logowanie kontem testowym, obserwacja ≥ 30 min, E2E repozytorium | `nexus-wydania przedsionek <id> <wersja>` → `nexus-platform uslugi migruj`, `uslugi przelacz --srodowisko przedsionek`; `platform.release.staged` | `nexus-wydania przedsionek <id> <poprzednia>` |
| 5. Produkcja wewnętrzna | kanał `rejestr/skladniki/<id>/kanaly/wewnetrzna`; pakiety `latest` w Verdaccio i PEP 503 | warunki 4, podpis, zgodność kontraktów z kanałami `wewnetrzna` pozostałych, `consumes` w `wydane.jsonl` | `nexus-wydania promuj`; `platform.release.promoted` | `nexus-wydania wewnetrzna cofnij <id> [N]` |
| 6. Budowa główna | zmiana wpisu aplikacji w zamek ekosystemu `components.lock.json` w `materialy/potok/wydania/ecosystem/` | `nexus-wydania ekosystem sprawdz` (zakresy, `oasdiff`, pakiety `same_major`, `consumes` bez `free-bez-ai`, zgodność `nexus-media-core` w `video` i `audio` — `solutions/11-r11.md` W-R11-1), `registry/apps.json` i `registry/extensions.json` zgodne ze schematami, `caddy validate` | `nexus-wydania ekosystem sprawdz`, `nexus-wydania ekosystem zloz` → `rejestr/ekosystem/wersje/<wersja>/` | poprzednia wersja zamka |
| 7. Przedsionek ekosystemu | `test.danaco-nexus.pl` (wariant poddomen: `<id>.test.danaco-nexus.pl`), środowisko `test`, kanał `rejestr/ekosystem/kanaly/test` | `uslugi przelacz --zamek` dla każdej zmiany, gotowość i dym wszystkich składników z logowaniem, E2E przekrojowe 100% (w tym „Free bez AI”: 0 żądań do warstwy 3), kontrakty, dostępność, Lighthouse, obserwacja ≥ 30 min | `nexus-wydania ekosystem test`; `platform.ecosystem.staged` | poprzednia wersja ekosystemu w kanale `test` |
| 8. Produkcja publiczna | `danaco-nexus.pl` i poddomeny, środowisko `produkcja`, kanał `rejestr/ekosystem/kanaly/produkcja` | warunki 7, podpisy, `website-cennik-zgodny`, akceptacja witryny właściciela (`rejestr/skladniki/website/akceptacje/<wersja>.json`) przy zmianie treści | `nexus-wydania ekosystem promuj`; `platform.ecosystem.promoted` | automatycznie przy porażce dymu (`platform.ecosystem.rolled_back`); ręcznie `nexus-wydania ekosystem cofnij [N]` albo `--skladnik <id>` |
| 9. Klienci natywni | kanały serwera aktualizacji Nexus One `dev` → `beta` → `stable` (10 → 50 → 100%) | etapy 4, 5, 8 | `update-server catalog publish\|rollout` | `rollback_allowed`, wstrzymanie wdrażania |

Zasady wspólne: wydania wyłącznie z `main` repozytorium wewnętrznego aplikacji po zielonej bramce, jednostką wydania jest cała aplikacja (`architektura-nexus.md` rozstrzygnięcie 29); wersje tylko w rejestrze, w środowisku wyłącznie dowiązanie `biezaca`; migracje schematu `expand`/`contract`; trasy Caddy wyłącznie z `nexus-platform/uslugi/skladniki.json`; sekrety w `aplikacja/srodowiska/<srod>/<id>/sekrety/` (`LoadCredential`).

### 6.2 Pliki potoku w każdym repozytorium składnika

| Plik | Treść | Źródło |
|---|---|---|
| `nexus-release.toml` | rodzaj artefaktu (`service`, `web`, `package`, `client`, `tool`, `ecosystem`), `provides`, `requires`, `consumes`, profil bramki | szablon `nexus-wydania repozytorium zaloz` (`platforma.W06`) |
| `.python-version` = `3.12`, `.nvmrc` | wersje z `wersje-narzedzi.toml` | `architektura-nexus.md` zał. A.10 |
| `extensions/premium.json` (aplikacje Free, Nexus Home) / `extensions.json` (usługi Premium) | deklaracje miejsc i rejestracje działań | `r04.K01`, `architektura-nexus.md` zał. A.8 |
| `app.manifest.json` | wpis rejestru aplikacji (nazwa produktu, `url`, ikona, warstwa) | `platforma.K02`, zał. A.9 |
| `openapi/openapi.json`, `contracts/zdarzenia/*.v1.json` | kontrakt API i zdarzeń | `platforma.K01`, `r04.R02` |
| `deploy/` | szablony jednostek `danaco-nexus-<id>[-<rola>]` z wariantami `-przedsionek` i `-test` | `platforma.E24` |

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
| `nexus-agent`, `nexus-ai`, `nexus-memory`, `nexus-workspace`, `nexus-agents`, `nexus-builder`, `nexus-studio`, `nexus-video`, `nexus-audio` | 3 | wydzielenie z `danaco-nexus` (lokalnie `/danaco-projects/danaco-nexus-1.0/nexus/kod`) | nie istnieją |
| `nexus-mobile`, `nexus-desktop` | — | decyzja D17 (wariant C) | — |

Archiwizowane po przeniesieniu: `danaco-nexus` (monolit), `nexus-mail-accounts`, `nexus-mail-copilot`, `nexus-mail-admin`, `nexus-mail-infra` (tylko do odczytu); w `nexus-one` usuwane moduły `nexus-cloud`, `nexus-copilot`, `nexus-design-system` i funkcje kont `nexus-account`.

---

## 7. Obecny system i etap przełączenia

**Decyzja właściciela 04.10.2026:** obecny system (`danaco-nexus.pl`, Nexus AI, jego dane, poczta i płatności) działa dalej bez zmian i służy testerom. Nexus 2.0 powstaje obok, w nowych repozytoriach i na `beta.danaco-nexus.pl`. Wszystko poniżej (rozdz. 7.1–7.4) to **etap przełączenia**: wykonuje się dopiero na polecenie właściciela, po testach; jego kroki są poza harmonogramem i sumą tego planu (2.3). Kroki etapu przełączenia: `migracja.01`–`.23`, `tozsamosc.09`, `.10`, `.21`, `platnosci.P15`, `P18`, `P19`, `mail.10`, `.13`, `.14`, `calendar.13`, `.16`, `cloud.22`, `agent-nexus.18`, `.19`, `.22`, `ai.16`, `ai.18`, `memory.15`, `agents.12`, `workspace.16`, `builder.19`, `studio.19`, `video.16`, `audio.13`, `design.17`, `home.13`, `one.27`, `witryna.16`–`.18`, `platforma.W12`–`W14`, `E25`, `E26` oraz część kroku `builder.20` dotycząca wygaszenia modułu Strony w Nexus AI. Do etapu przełączenia każdy krok, którego kryterium mówi o produkcji publicznej, kończy się na środowisku testerów. Dni podane w rozdz. 7.1–7.2 pochodzą z poprzedniej wersji harmonogramu i zostaną przeliczone przy uruchomieniu etapu.

Poza planem (wyłącznie na polecenie właściciela, bo zmieniają obecny system): naprawy audytu 06 w `danaco-nexus` — `platforma.E01`–`E09`, `platforma.W01` (8,5 osd).

### 7.1 Projekty → składniki

| Projekt dziś | Co przechodzi | Dokąd | Kiedy (krok, dni wariantu zalecanego) |
|---|---|---|---|
| Nexus AI (`danaco-nexus`) — OIDC, logowanie, konta portalu, urządzenia | `oidc/*`, `api/auth.py`, `portal/konta.py`, `models/oidc.py` | `nexus-identity` | `tozsamosc.02` (40–46) |
| Nexus AI — płatności | `platnosci/` (Stripe REST, plany, kredyty, Grupa — wygasa), `lejek/`, `frontend/src/platnosci` | `nexus-billing`, `nexus-home/features/plan` | `platnosci.P01`–`P02` (23–28,5), `home.09` (59–64) |
| Nexus AI — wydania i serwer | `deploy/wydania`, `deploy/systemd`, `deploy/serwer`, `instalacja.sh`, `doctor.py` | `nexus-platform` | `platforma.E10`–`E11` (6–11), `platforma.W03` (0–5), `platforma.W13`–`W14` (monolit na nowym potoku, 38,5–44,5) |
| Nexus AI — agent, przebiegi i zadania, narzędzia | `agent/`, `worker.py`, `kolejka_zadan.py`, `mcp_server.py`, `tools/`, `events.py`, `api/runs.py`, `api/conversations.py` | `nexus-agent` | `agent-nexus.01` (17–21), `agent-nexus.09` (21–30) |
| Nexus AI — czat, głos, OCR, tłumacz, research | `frontend/src` czat i `VoiceMode`, `voice*.py`, `ocr/`, `tlumacz`, `research` | `nexus-ai` (usługa Premium), mowa w `nexus-audio` | `ai.01`–`ai.11` (78,5–146,5), `audio.04` (78,5–83,5) |
| Nexus AI — wiedza | `knowledge.py`, Qdrant, `modules/wiedza` | `nexus-memory` | `memory.03`–`.04` (86,5–96,5) |
| Nexus AI — strony, obrazy, studio, agenci, grupy, kod | `tworczy/strony.py`, `obrazy.py`, `modules/studio`, `agenci`, `grupy.py`, `kod.py` | `nexus-builder`, `nexus-studio`, `nexus-video`, `nexus-audio`, `nexus-agents`, `nexus-workspace` | kroki `.01` usług (17–83,5) |
| Nexus AI — chmura | Nextcloud na FrankenPHP, SSO `forward_auth` | `nexus-cloud` (SSO przez `user_oidc`) | `cloud.03`–`.04` (48–69) |
| Nexus AI — poczta produkcyjna `@nexus.mail.pl` | Stalwart `deploy/poczta` | `nexus-mail` (adopcja w miejscu planem Nexus Mail) | `mail.10` (próba, 46,5–50,5), `mail.13` (O2) |
| Nexus AI — klienci (Android Capacitor, Electron, rozszerzenie) | powłoki natywne | r09 (`nexus-mobile`, `nexus-desktop`, `nexus-ai/clients/extension`) | `r09.02`–`r09.07` (87,5–142,5) |
| Nexus Mail | webmail, `jmap-client`, `sync`, `bff`, `stalwart-plan`, control-plane | `nexus-mail`; `CalendarApi`, `Task`, `Notes` → `nexus-calendar`; `ContactsApi` → `nexus-contacts` | `mail.01` (17–20), `calendar.02` (34–36,5), `contacts.01` (32–34) |
| Nexus Mail — konta, copilot, admin, infra | `nexus-mail-accounts`, `nexus-mail-copilot`, `nexus-mail-admin`, `nexus-mail-infra` | wygaszenie; MFA i passkeys do `nexus-identity`, panel poczty do `nexus-platform` (`platforma.E21`), wzorce monitoringu do `platforma` | `tozsamosc.21`, `agent-nexus.18`, `platforma.E21`, `mail.14` (po O3) |
| Nexus One (`nexus-one-1`, wiążąca; `nexus-one-2` jako źródło `dist/` i budowy Windows) | przeglądarka, serwer Sync, serwer aktualizacji | `nexus-one`; `nexus-copilot` → `nexus-agent` (wygaszenie `agent-nexus.19`); `nexus-cloud` → `nexus-cloud` (wzorce tus, ClamAV); notatki panelu → API `nexus-calendar` (`one.16`) | `one.01`–`.02` (17–25), `one.10`–`.12` (98,5–127,5) |
| Witryna `danaco-nexus-pl` | Astro, `cennik.json`, strony prawne, portal treści | `nexus-website`; ceny z `nexus-billing/config/catalog/cennik.json` | `witryna.01`–`.03` (10,5–98) |
| Działająca aplikacja `/danaco-projects/danaco-nexus-1.0/nexus` | układ wersji i dowiązań | `aplikacja/srodowiska/<srod>/<id>/biezaca` + rejestr; monolit w starym układzie do `platforma.E25` | `platforma.E28` (3–6), `platforma.W14` (etap przełączenia) |

### 7.2 Dane klientów — okna przełączenia

| Okno | Dzień (wariant zalecany) | Kroki migracji | Kroki właścicieli danych | Warunki wejścia | Przerwa dla klientów |
|---|---|---|---|---|---|
| O1 tożsamość i płatności | 102–103 | `migracja.18` (wykonuje `migracja.04`–`.07`, `.13`, `.23`; przekierowania konta z `migracja.14`) | `tozsamosc.10` przeniesienie danych identity, `platnosci.P18` przełączenie Stripe (`nexus_sub`, adres webhooka) | `tozsamosc.09` (Nexus AI jako klient `nexus-ai-web`) na produkcji, wydanie `tozsamosc.11`; `platnosci.P15` cień 7 dni z 0 różnic, `platnosci.P17`; `platforma.W12`; `home.12`; próba A (`migracja.16`), próba B po zatwierdzeniu P-C5; P-C1, P-C4 zatwierdzone | `/oauth/token` 503 ≤ 5 min; zakupy wstrzymane do końca `platnosci.P18` |
| O2 poczta i kalendarze | 127,5–128,5 | `migracja.19` (wykonuje `migracja.09`, `migracja.10`) | `mail.13` (adopcja Stalwarta planem Nexus Mail, wyłączenie modułu `skrzynki` Nexus AI), `calendar.13` (CalDAV/CardDAV → JMAP, notatki) | O1 zamknięte; `mail.10` próba adopcji; wydania `mail.15`, `calendar.15`, `contacts.11`; blokady Z1–Z3 (DNS `nexus.mail.pl`, skrzynki OVH, PTR); P-C2 zatwierdzony; próba A zakresu O2 na przedsionku ekosystemu | wysyłka i IMAP ok. 15 min |
| O3 chmura, AI, strony, witryna | 154–157 | `migracja.20` (wykonuje `migracja.08`, `.11`, `.12`; przekierowania aplikacji i witryny) | `cloud.22`, `agent-nexus.22`, `memory.15`, `ai.16`, `agents.12`, `workspace.16`, `builder.19`, `witryna.17` | wydania 9 usług Premium i `cloud.20`; `witryna.16` porównanie treści 1:1 przekazane i `akceptacja.json` właściciela; narzędzia z trybem próbnym i raportem; przebiegi agenta w toku = 0; P-C3 zatwierdzony; próba A zakresu O3 | moduły AI i chmura ok. 60 min, przyjmowanie przebiegów agenta wstrzymane |
| po O3 | 155,5–161 (+ oczekiwania 4.4) | `migracja.21` (14 dni uzgodnień dobowych), `migracja.22` (wygaszenie źródeł) | `tozsamosc.21` (`nexus-mail-accounts`, konta `nexus-account`, klucze `nxd_` po `r09.12`), `calendar.16`, `one.27` | 14 raportów `nexus-migracje uzgodnij` = 0 rozbieżności; decyzja W9 | brak |

Dane dziś (inwentarz `migracja.02`): 2 konta portalu (bez konta operatora), 0 obiektów Stripe, 0 subskrypcji Web Push, baza `nexus` ok. 13 MB, Stalwart ok. 12 MB, baza `nextcloud` ok. 22 MB. Inwentarz powtarza się w T-7, T-1 i T-0 każdego okna (`nexus-migracje inwentarz`).

### 7.3 Zasady dla klientów

| Sprawa | Zasada |
|---|---|
| Logowanie | ten sam adres e-mail i hasło; wystawca `https://danaco-nexus.pl`, `/.well-known/*`, `/oauth/*` bez zmian (Nexus One loguje się bez aktualizacji); sesje i klucze urządzeń przeniesione skrótami |
| Plan | dzisiejsze plany `osobisty`, `pro`, `zespol`, `bez_limitu` mapowane na Free/Premium według `mapy/plany.json` (`solutions/14-r14.md`, decyzja D24) |
| Konta Free z rozmowami i wiedzą | dane AI zachowane do odczytu i eksportu, nowe rozmowy tylko w Premium; przypomnienia o eksporcie 150 i 173 dni po O3 (retencja W8) |
| Nexus Cloud ponad limit planu (w Free każdy plik) | odczyt i pobieranie działają, nowe pliki zablokowane, baner z propozycją planu; informacja w wiadomości dnia okna O3 |
| Klienci natywni | klucze `nxd_` ważne do wydania nowych wersji w sklepach (r09) i 30 dni bez aktywności |
| Komunikacja | e-mail z `noreply@danaco-nexus.pl` i baner przed każdym oknem: O − 14, O − 3, O, O + 1 (O = dzień okna O1, O2 — tylko konta ze skrzynką, O3); treść bez nazw technicznych; tekst prawny ustala właściciel (W10) |

### 7.4 Punkty bez powrotu i punkty cofnięcia

| Punkt bez powrotu | Kiedy | Cofnięcie przed punktem | Cofnięcie po punkcie |
|---|---|---|---|
| P1 pierwsze zmiany kont w `nexus_identity` | O1 + ok. 1 h | konfiguracja połączenia z poprzedniej wersji artefaktu, tabele kont z powrotem do zapisu | `nexus-migracje tozsamosc --odwrotnie` |
| P2 pierwsze zakupy przez webhook `nexus-billing` | po zmianie adresu webhooka (Z4) | adres webhooka z powrotem na Nexus AI | odtworzenie zdarzeń z `stripe_events` |
| P3 plan Nexus Mail na produkcyjnym Stalwarcie | O2 | plan z `nexus-ai/deploy/poczta` (`zastosuj.sh`) | wyłącznie z P-C2 |
| P4 zmiana MX `nexus.mail.pl` | O2 | poprzedni etap DNS | poczta z okresu zostaje w Stalwarcie |
| P5 pierwsze rozmowy i pliki w `nexus-agent` i `nexus-cloud` | O3 + ok. 1 h | Caddy z poprzedniej wersji artefaktu, Nexus AI z powrotem do zapisu | `agent-i-pamiec --odwrotnie`, P-C3 |
| P6 usunięcie tabel źródłowych | po `migracja.21` i decyzji W9 | — | **nieodwracalne** |

Punkty cofnięcia P-C1 (zrzut `nexus`), P-C2 (magazyn Stalwarta), P-C3 (zrzut `nextcloud`), P-C4 (stan Stripe), P-C5 (kopia danych produkcji na przedsionek do próby B) powstają **wyłącznie po zatwierdzeniu właściciela** (decyzje D30–D34). Bez zatwierdzenia etap korzysta tylko z cofnięcia przed punktem bez powrotu, a punkt bez powrotu nie jest przekraczany.

---

## 8. Kamienie milowe

| Nr | Kamień | Dzień (zalecany) | Warunek (kroki) | Kryterium maszynowe | Odblokowuje |
|---|---|---|---|---|---|
| M0 | Start | 0 | decyzje E0 (rozdz. 11) | kontrola dokumentacji z `architektura-nexus.md` rozdz. 18 — wynik pusty | zakładanie repozytoriów |
| M1 | Fundament techniczny | 55 | `platforma.W06`, `W09`, `E17`, `E35`; `platforma.K01`, `K02`; `r04.R01`–`R06` | repozytorium próbne przechodzi bramkę i przedsionek; pakiet w Verdaccio; `test_rejestr.py`: 26 wpisów, porty z zał. B | promocje do produkcji wewnętrznej wszystkich repozytoriów (szablon od dnia 17) |
| M2 | Kontrakt kredytów dla Premium | 48 | `platnosci.P05`, `P07`, `P08` | scenariusze `contracts/credits/` zielone | `agent-nexus.07`, `video.10`, `audio.11`, `studio.14`, `builder.17`, `agents.08` |
| M3 | Płatności i uprawnienia | 89,5 | `platnosci.P10`, `U03b`, `U07`, `U08`, `U12` | zadanie CI `entitlements-contract` zielone w każdym repozytorium | limity Free, 402/429 w warstwie 3 |
| M4 | Jedno OIDC | 80,5 | `tozsamosc.06`, `.08`, `.11`; `home.14` | logowanie przez `/zaloguj` na `test` dla `nexus-home-web`; token konta Free bez zakresu `nexus.agent` | uwierzytelnianie wszystkich aplikacji i usług |
| M5 | Ekosystem na przedsionku, kontrakt Free 1.0 | 92 | `platforma.W11`, `tozsamosc.16`; `r04.K08`, `r04.K09`, `r04.R10`, `r04.R11` | `e2e-raport.json` ≥ 8 scenariuszy; `npm view @nexus/events@1.0.0` i `@nexus/app-contract@1.0.0` A zielona | wydania aplikacji Free (kontrakt w bramce) |
| M6 | Nexus Home z powłoką | 97,5 | `design.12`; `home.07`, `.12`, `.15` | `@nexus/design-shell@1.0.0`; `app.manifest.json` waliduje się w każdym repozytorium | moduły aplikacji w powłoce |
| M7 | Testerzy: konto, plan i płatności live | 97,5 | `platforma.W11`, `tozsamosc.11`, `home.12`, `platnosci.P17`, `platnosci.U16` | zakup planu prawdziwą kartą na `beta.danaco-nexus.pl` → plan w migawce ≤ 30 s; obecny system bez zmian | testy całej platformy przez testerów |
| M8 | Agent Nexus: API v1 i zadania | 92,5 | `agent-nexus.06`, `.09` | E2E przebiegu na atrapie odpowiedzi Agent SDK na przedsionku składnika | integracja usług Premium |
| M9 | Agent Nexus w produkcji wewnętrznej | 105,5 | `agent-nexus.21` po `.10` i `memory.07` | piaskownica zielona; wpis `agent` w `components.lock.json` | wejście usług Premium do produkcji wewnętrznej |
| M10 | Pierwsze aplikacje Free | 103 (Cloud), 118 (Mail), 133,5 (One) | `cloud.20`, `mail.15`, `one.09`, `one.24` | wpisy w zamku; E2E Mail i Cloud na `test` | kolejne aplikacje i Search |
| M11 | Punkty rozszerzeń Premium | 96,5 | `agent-nexus.16`, `.17` | testy kontraktowe slotów; konto Free: 0 żądań do warstwy 3; konto Premium: działanie wykonane przez BFF Agenta | działania Premium w 10 aplikacjach i Nexus One |
| M12 | Sprzedaż w Google Play i App Store | 161,5 | `platnosci.P21`, `P22`; `r09.16` | zakup testowy Play i Sandbox App Store → plan w migawce | sprzedaż komercyjna w sklepach po zatwierdzeniu wersji (`r09.10`) |
| M13 | 10 aplikacji Free dla testerów | 146,5 | `mail.20`, `one.24`, `cloud.21`, `photos.15`, `calendar.18`, `contacts.14`, `password.19`, `wallet.12`, `chat.19`, `search.19` | wpisy w zamku; E2E „konto Free przechodzi przez 10 aplikacji” na `beta.danaco-nexus.pl` | oferta Free na witrynie |
| M14 | 9 usług Premium i nowa witryna dla testerów | 150,5 | wydania 9 usług Premium; `witryna.15`, `.19` | E2E Premium na `beta.danaco-nexus.pl`; witryna na `test` z Lighthouse 100 | etap przełączenia na polecenie właściciela |
| M15 | Wygaszenia | etap przełączenia (rozdz. 7) | `migracja.22`, `platforma.E25`, `E26`, `design.17`, `tozsamosc.21`, `agent-nexus.18`, `.19` | jak w etapie przełączenia | — |
| M16 | Nexus One macOS i Android | 141,5 (macOS), 158,5 (Android) | `one.25`, `one.26` | podpisane pakiety w kanale `stable` | — |

---

## 9. Kryteria ukończenia całości

| Nr | Kryterium | Sprawdzenie |
|---|---|---|
| 1 | 25 repozytoriów (27 przy wariancie C r09) z bramką i ochroną `main` | `nexus-wydania repozytorium sprawdz --wszystkie` kod 0 |
| 2 | `components.lock.json` w `rejestr/ekosystem/kanaly/produkcja` zawiera wszystkie 24 repozytoria składowe (bez `nexus-home`) z artefaktem i nie zawiera `danaco-nexus` | `jq '.components \| keys \| length'` = 24; `jq '.components["danaco-nexus"]'` = `null` |
| 3 | Free bez AI | E2E na `test` i `produkcja`: konto Free przechodzi przez 10 aplikacji, 0 żądań do hostów i tras warstwy 3; kontrola „Free bez AI” bramki zielona w 16 repozytoriach; 5 warstw ochrony z `solutions/04-r04.md` rozdz. 15.2 |
| 4 | Premium | konto Premium: działania z `registry/extensions.json` wykonane przez `POST {agent}/api/agent/v1/actions` (BFF Agenta); konto Free → 402 `wymagany-premium` |
| 5 | Jedna tożsamość | `nexus-mail-accounts` zarchiwizowane; `nexus-account` bez funkcji kont; jedno JWKS (`https://danaco-nexus.pl/.well-known/jwks.json`) w konfiguracji wszystkich składników |
| 6 | Jeden system projektowy | `rg -l '@nexus-mail/design-system\|nexus-design-system\|design-tokens/' --glob '!**/node_modules/**'` w repozytoriach = 0 |
| 7 | Jedna chmura, jedna poczta, jeden agent | `nexus-copilot`, `nexus-mail-copilot` wygaszone; jeden Stalwart z planem `nexus-mail`; jeden Nextcloud w `nexus-cloud` |
| 8 | Migracja | `nexus-migracje uzgodnij` 14 dni = 0 rozbieżności; P6 wykonany po decyzji W9 |
| 9 | Usunięcie i eksport konta | E2E: usunięcie konta testowego → `receipts` od wszystkich odbiorców z `deletion_consumers` → `identity.account.purged`; eksport z częściami wszystkich składników |
| 10 | Obserwowalność | `nexus-doctor` zielony we wszystkich środowiskach; metryki `nexus_<id>_*` każdego składnika w Prometheusie; alerty z testami `promtool` |
| 11 | Bezpieczeństwo | skany semgrep, gitleaks, osv, Trivy, ZAP bez ustaleń krytycznych i wysokich; piaskownica P1–P24 zielona; raport audytu kryptograficznego Password bez ustaleń krytycznych i wysokich |
| 12 | Witryna | Lighthouse 100 w czterech kategoriach dla stron kluczowych; mapa przekierowań 100%; `akceptacja.json` właściciela |
| 13 | Cofnięcie | ćwiczenie `nexus-wydania ekosystem cofnij` i `--skladnik <id>` na `test` w ciągu ostatnich 30 dni zielone |
| 14 | Zimny start | `platforma.E26`: restart całości, wszystkie `/health/ready` 200 |
| 15 | Dokumentacja zgodna z kodem | kontrola `wycofane-nazwy` w bramce każdego repozytorium zielona; kontrola dokumentacji z `architektura-nexus.md` rozdz. 18 — wynik pusty |

---

## 10. Ryzyka

| Nr | Ryzyko | Skutek | Środek | Właściciel |
|---|---|---|---|---|
| 1 | Powrót nazw wycofanych do kodu lub dokumentów po ujednoliceniu | implementacja według złych tras, portów i zdarzeń; czerwone bramki `check-events`, `check-extensions` | kontrola `wycofane-nazwy` w bramce każdego repozytorium; reguła zamrożenia kontraktu po `r04.K09` (zmiana = nowa wersja główna i 90 dni podwójnej publikacji) | zespół kontraktu |
| 2 | Zerowy zapas puli części E platformy (jeden wykonawca do dnia 21,5) i łańcucha `nexus-billing` → uprawnienia → Nexus Home do O1 | każde opóźnienie przesuwa O1 | drugi wykonawca części E w dniach 0–60 (O1 w dniu 99,5); codzienny raport kroków łańcucha | koordynator fundamentu |
| 3 | DNS, PTR, MX (OVH) i certyfikaty poddomen | brak przedsionków składników, brak O2 | decyzje D2, D3 do dnia 30; Z1–Z3 przed O2 | właściciel |
| 4 | Brak kopii zapasowych (O-12) | utrata poczty i plików przy awarii dysku w czasie okien | decyzja D30 przed O1 | właściciel |
| 5 | Straż pakietów: Verdaccio, `libseccomp`, Prometheus, Alertmanager, Loki, Alloy, Tempo, Grafana, Qdrant ≥ 1.11 | blokada `design.01` (dzień 17), `agent-nexus.10` (31), `platforma.E35` (49,5), `platforma.E18` (64,5), `memory.03` (88) | zatwierdzenie pakietów przez właściciela (`sudo danaco-zatwierdz-pakiet`) w etapie E0 | właściciel |
| 6 | Konto `DanacoGroup` jest kontem użytkownika | ochrona gałęzi tylko, jeśli daje ją plan konta | egzekucja PR po stronie serwera (decyzja D1 z 04.10.2026: obecne konto i plan) | `platforma` |
| 7 | Zasoby jednego serwera (125 GB RAM): 26 składników × 3 środowiska, budowy Chromium, renderowanie wideo, modele mowy | spadek wydajności produkcji przy budowach | przedsionki składników zatrzymywane timerem po 24 h; budowy na koncie `nexus-build` z limitami cgroup; budowy Chromium poza godzinami okien; rola `danaco-server` (D4) | platforma |
| 8 | Limity wydatków klucza API Anthropic i pojemność serwera | po wyczerpaniu limitu wydatków (globalnego, aplikacji albo użytkownika) albo pamięci nowe przebiegi dostają komunikat błędu „Nie udało się uruchomić zadania. Spróbuj ponownie za chwilę.” (kolejki nie ma) | decyzja D20; rozliczenie zużycia na użytkownika i aplikację w `nexus-billing`; alert przy zbliżaniu się do limitu wydatków (`agent-nexus.04`) i przy zajętości pamięci ≥ 70%; podniesienie limitu wydatków lub dołożenie pamięci | właściciel |
| 9 | Audyt kryptograficzny Nexus Password | przesunięcie wydania publicznego Password o 3–6 tygodni | zamówienie audytu przy `password.08` (dzień 123) | właściciel |
| 10 | Sklepy (Google Play, Apple Developer, Microsoft Store) | Nexus One Android/macOS, klienci natywni, FCM/APNs, wygaszenie `nxd_` | poza ścieżką Free; decyzje D17, D29 | właściciel |
| 11 | RODO: umowy powierzenia (Anthropic, Google, Stripe, dostawca serwera), IOD, DPIA Agent + Memory | brak podstawy sprzedaży Premium | decyzja D27 przed M14 | właściciel |
| 12 | Licencje modeli i programów generatywnych (`remotion`, `hyperframes`, FLUX.1 Kontext) | ryzyko prawne wyników Studio i Video | tylko wagi `commercial_ok=true` w `nexus-agent/modele.yaml`; decyzja D23 | usługi Premium |
| 13 | Utrzymanie Chromium | 72–104 osd rocznie poza sumą | rytm wydań z `plan-wykonawczy-one.md`; czas budowy mierzony w `one.23` | `one` |
| 14 | Wspólne konto Stripe z innymi produktami | przypisanie cudzych zdarzeń | filtr `metadata.nexus_sub` i `client_reference_id` (UUID) | `platnosci` |
| 15 | Sieć prywatna vRack po awarii 03.10 | panel operatora tylko tunelem SSH | decyzja D9; etap 2 panelu po potwierdzeniu | właściciel |
| 16 | Skala obsady (47 + 2 stanowiska) i 609 kroków | rozjazd kontraktów, kolizje w `nexus-platform` | jeden właściciel kontraktów (`nexus-platform/kontrakty`), zamrożenie po `r04.K09`, cotygodniowe przeliczenie harmonogramu (załącznik B) | koordynator |
| 17 | Nazwa `nexus-ai` (lokalny katalog `/danaco-projects/danaco-nexus-1.0/nexus/kod` to repozytorium `danaco-nexus`) | pomyłki przy wydzieleniu | nowe repozytorium `nexus-ai/kod` zakładane dopiero w `ai.01`; monolit zostaje `danaco-nexus` do archiwizacji | `ai` |
| 18 | Dostawca wyszukiwania w sieci (O-07) | koszt rośnie z liczbą kont Free | limit `search.web_per_day`, budżet z wyłącznikiem | właściciel |
| 19 | Jeden wykonawca `ai` na ścieżce O3 (63 osd od dnia 109) | każde opóźnienie `ai` przesuwa O3 | drugi wykonawca `ai` od dnia ok. 109 (O3 w dniu 152) | koordynator usług Premium |

---

## 11. Decyzje właściciela

Termin = dzień roboczy, w którym zaczyna się pierwszy blokowany krok (wariant zalecany). „E0” = przed startem.

| Nr | Sprawa | Rekomendacja | Blokuje | Termin |
|---|---|---|---|---|
| D1 | Konto GitHub i repozytoria | **rozstrzygnięte 04.10.2026:** obecne konto `DanacoGroup` na obecnym planie właściciela, bez organizacji i planu Team; każdy składnik ma własne repozytorium git na serwerze i na GitHubie, całość także jako jedno repozytorium w układzie Vercel/Turborepo (`nexus-home` z aplikacjami w osobnych katalogach najwyższego poziomu (`nexus-<id>/`, podmoduły git), `architektura-nexus.md` rozdz. 15.1 i zał. A.13); podpisane commity — bez zmian do czasu kluczy właściciela. Układ repozytoriów zastąpiony przez `architektura-nexus.md` rozstrzygnięcia 28 i 29 (repozytoria wewnętrzne aplikacji, jedno repozytorium GitHub `DanacoGroup/danaco-nexus-2.0`, bez podmodułów) | `platforma.W02`, `platforma.W06`, `platforma.W10` | — |
| D2 | Adresy aplikacji | **rozstrzygnięte 04.10.2026:** poddomeny `<id>.danaco-nexus.pl`; wystawca i `/zaloguj` na `danaco-nexus.pl`; adresy skrzynek w osobnej domenie `@nexus.mail.pl` | `platforma.E15` (render Caddy), `migracja.14` (mapa 301), `redirect_uris` | — |
| D3 | DNS i certyfikaty | **rozstrzygnięte 04.10.2026:** rekordy wieloznaczne `*.test`, `*.przedsionek` i poddomeny produkcji zakłada potok przez API OVH; certyfikaty na nazwę HTTP-01; podglądy `test` i przedsionków za hasłem właściciela (`architektura-nexus.md` rozdz. 15.7) | `platforma.W08`, `platforma.E22`, `platforma.W20` | — |
| D4 | Rola `danaco-server` | **przyjęte 04.10.2026 według rekomendacji:** brak roli do czasu decyzji; kandydat na runner `nexus-build` | `platforma.W05` | 21 |
| D5 | Instalacja Verdaccio i indeksu PEP 503 (straż pakietów) | **przyjęte 04.10.2026 według rekomendacji:** zgoda; po stronie właściciela pozostaje tylko czynność: zatwierdzenie pakietów poleceniem `sudo danaco-zatwierdz-pakiet` (straż pakietów — wyłącznie właściciel) | `design.01`, `platforma.E35` | 17 |
| D6 | Pakiety systemowe: obserwowalność, `libseccomp`, Qdrant ≥ 1.11 | **przyjęte 04.10.2026 według rekomendacji:** zgoda; po stronie właściciela pozostaje tylko czynność: zatwierdzenie pakietów poleceniem `sudo danaco-zatwierdz-pakiet` (wyłącznie właściciel) | `agent-nexus.10`, `platforma.E18`, `memory.03` | 27 / 64 / 88 |
| D7 | Obsada | **rozstrzygnięte 04.10.2026:** wykonanie przez orkiestrację agentów Claude Code, do 47 agentów naraz (jedno stanowisko = jeden agent), model Sonnet 5.5, zapis pracy na bieżąco do plików i commitów, wznawianie po przerwaniu sesji (rozdz. 4.7) | harmonogram | — |
| D8 | Cofanie kluczy urządzeń przy zmianie hasła (`architektura-tozsamosc.md` S1) | **rozstrzygnięte 04.10.2026 (właściciel):** wybór użytkownika — pole wyboru „Wyloguj pozostałe urządzenia” przy zmianie hasła (i „wszystkie” przy resecie), domyślnie zaznaczone | `tozsamosc.03` | 33 |
| D9 | Sieć prywatna vRack i WireGuard | **przyjęte 04.10.2026 według rekomendacji:** potwierdzić stan po awarii 03.10 | etap 2 panelu (`platforma.E34`) | 98 |
| D10 | Nexus One w Free | **rozstrzygnięte:** wpuścić potwierdzone konta `free` (okresu próbnego nie ma — zał. A.14) | `platnosci.U10` etap B | — |
| D11 | Serwer Sync Nexus One w procedurze usuwania (`architektura-tozsamosc.md` S8) | **przyjęte 04.10.2026 według rekomendacji:** odbiorca `identity.account.deleted` w `nexus-one` | `tozsamosc.16` | 21 |
| D12 | Okresy wycofania API | **przyjęte 04.10.2026 według rekomendacji:** 90 i 180 dni | kontrakt 1.0 (`r04.K09`) | 48 |
| D13 | Cennik i plany | **rozstrzygnięte 04.10.2026:** `architektura-nexus.md` zał. A.14 (Free, Personal Standard 8,50 zł, Personal Premium 89 zł, Professional 249 zł, Business 449 zł, Ultra AI 889 zł netto + 23% VAT; rok = 11 miesięcy; bez okresu próbnego; bez mapowania planów) | `witryna.06`, `platnosci.P03`, `witryna.07`–`.08` | — |
| D14 | Limity Free | **rozstrzygnięte 04.10.2026:** bez plików i zdjęć, poczta 50 MB, bilety 10 MB, plik w czacie 10 MB; pozostałe wartości z propozycji (`architektura-nexus.md` zał. A.14) | `platnosci.U01`, `mail.04`, `cloud.10` | — |
| D15 | VAT (`platnosci` S2) i tryb live Stripe (S4) | **rozstrzygnięte 04.10.2026 (właściciel):** Stripe live od razu na środowisku testerów (od `platnosci.P17`, dzień 95); testerzy płacą prawdziwymi kartami; VAT według `architektura-platnosci.md` P 8.2 | `platnosci.P12`, `platnosci.P17` | 59 |
| D16 | Znaki marki aplikacji (`design.01`–`.10`) | **przyjęte 04.10.2026 według rekomendacji:** akceptacja znaków Home, Premium i 10 aplikacji; po stronie właściciela pozostaje tylko czynność: obejrzenie znaków przy `design.10`; brak uwag = akceptacja | `design.09` | 22 |
| D17 | Repozytoria klientów natywnych (`solutions/09-r09.md`) | **przyjęte 04.10.2026 według rekomendacji:** wariant C: `nexus-mobile` (Capacitor) i `nexus-desktop` (Tauri 2) + `nexus-home/packages/native-bridge` | `r09.02`, `r09.05` | 89 |
| D18 | Konto Stalwarta bez skrzynki (O-17) | **przyjęte 04.10.2026 według rekomendacji:** `accounts.nexus.invalid`, jeśli Stalwart przyjmie | `mail.03` | 21 |
| D19 | Wyszukiwanie w sieci bez AI (O-07) | **przyjęte 04.10.2026 według rekomendacji:** płatne API z przekierowaniem jako rezerwą, limit i budżet | `search.12` | 106 |
| D20 | Dostęp do modeli Claude i pojemność serwera (bez kolejki — decyzja 04.10.2026) | **przyjęte:** Claude Agent SDK rozliczany kluczem API (`architektura-nexus.md` rozstrzygnięcie 27) z limitami wydatków (globalnym, na aplikację, na użytkownika) i rozliczeniem zużycia na użytkownika i aplikację w `nexus-billing`; pamięć serwera dobrana tak, by zajętość nie przekraczała 70% | `agent-nexus.04` | 80 |
| D21 | Domena hostingu stron klientów Builder i klucz DNS-01 (OVH, ograniczony do `_acme-challenge`) | **przyjęte 04.10.2026 według rekomendacji:** zakup osobnej domeny; po stronie właściciela pozostaje tylko czynność: zakup domeny (płatność) | `builder.08` | 89 |
| D22 | Znaczenie „PMS” | **przyjęte 04.10.2026 według rekomendacji:** system hotelowy (QloApps) | `builder.15` | 101 |
| D23 | Licencje modeli generatywnych, C2PA | **przyjęte 04.10.2026 według rekomendacji:** tylko wagi `commercial_ok=true`; oznaczanie IPTC | `studio.05`, `video.14`, `audio.08` | 30 |
| D24 | Mapowanie planów obecnych klientów i retencje (90 dni po utracie Premium; usunięcie konta bez karencji; dzienniki 14/30 dni, `audit_log` 24 miesiące; nieaktywne konta Free) | **przyjęte 04.10.2026 według rekomendacji:** bez mapowania planów (brak płacących klientów, zał. A.14); retencje jak w opracowaniach | dokumenty prawne (`r13.20`), `witryna.11`, `memory.11` | 6 |
| D25 | Dostawca Google Cloud TTS/STT | **przyjęte 04.10.2026 według rekomendacji:** wyłączony do umowy powierzenia | `audio.02` | 28 |
| D26 | Klony głosu | **rozstrzygnięte 04.10.2026 (właściciel):** od pierwszego wydania; zgoda polem wyboru przy rejestracji (regulamin obejmuje głos i wizerunek), dla głosu innej osoby pole wyboru oświadczenia | `audio.10` (poza pierwszym wydaniem) | — |
| D27 | Umowy powierzenia (Anthropic, Google, Stripe, dostawca serwera), IOD, DPIA Agent + Memory | **przyjęte 04.10.2026 według rekomendacji:** warunek sprzedaży Premium; po stronie właściciela pozostaje tylko czynność: podpisanie umów | M14 (O3) | 154 |
| D28 | Płatność Premium w aplikacjach sklepowych | **rozstrzygnięte 04.10.2026 (właściciel):** sprzedaż Premium także w Google Play i App Store (zakup w aplikacji); start sprzedaży komercyjnej w sklepach; ceny brutto jak w witrynie, w App Store najbliższy próg cenowy nie niższy (`platnosci.P21`, `P22`, `r09.16`) | `r09.10` | 150 |
| D29 | Kolejność platform Nexus One (O-14), Widevine (O-15) | **przyjęte 04.10.2026 według rekomendacji:** desktop Linux + Windows → Android → macOS; bez zmian w licencjach | `one.25`, `one.26` | 135 |
| D30 | Kopie zapasowe (O-12) i punkt cofnięcia P-C1 (zrzut `nexus`), P-C4 (stan Stripe) | **przyjęte 04.10.2026 według rekomendacji:** automatyzacja zatwierdzona przez właściciela; P-C1 tak | O1 | etap przełączenia |
| D31 | P-C5: kopia danych produkcji na przedsionek ekosystemu (próba B) | **przyjęte 04.10.2026 według rekomendacji:** zgoda | `migracja.17` | etap przełączenia |
| D32 | P-C2: migawka magazynu Stalwarta | **przyjęte 04.10.2026 według rekomendacji:** zgoda | O2 (`mail.13`) | etap przełączenia |
| D33 | P-C3: zrzut `nextcloud`; rozmowy szyfrowane Nexus Chat (O-11) | **przyjęte 04.10.2026 według rekomendacji:** P-C3 tak; Chat bez E2E w pierwszym wydaniu | O3; `chat.03` | etap przełączenia / 19 |
| D34 | Usunięcie tabel źródłowych (W9) — **nieodwracalne** | **przyjęte 04.10.2026 według rekomendacji:** po 14 dniach zgodnych uzgodnień; po stronie właściciela pozostaje tylko czynność: potwierdzenie w dniu operacji (nieodwracalna) | `migracja.22` (P6) | etap przełączenia |
| D35 | Okna w niedziele 03:00–05:00 co 7 dni (W12); tekst prawny komunikatów (W10) | **przyjęte 04.10.2026 według rekomendacji:** zgoda | O1 | etap przełączenia |
| D36 | Historia Nexus One w Search (O-04), przepustki Wallet w Search (O-05) | **przyjęte 04.10.2026 według rekomendacji:** wyłącznie lokalnie; poza indeksem | `one.29`, `wallet.13` (kroki warunkowe poza harmonogramem) | — |
| D37 | Passkeys w Nexus Password (O-13), historia wersji notatek (O-21) | **przyjęte 04.10.2026 według rekomendacji:** etap 1: wykaz i usuwanie; bez historii w pierwszym wydaniu | `calendar.07`, `password.12` | 79 / 130 |
| D38 | Konta zewnętrzne IMAP użytkowników Nexus AI (O-20) | **przyjęte 04.10.2026 według rekomendacji:** informacja i wygaszenie dla Free; źródła danych Agenta w Premium | O2 | 127 |
| D39 | SLA i dyżury wsparcia (O-18) | **przyjęte 04.10.2026 według rekomendacji:** wartości `solutions/15-r15.md`, publikacja po 30 dniach pomiaru | M13 | 146 |
| D40 | Sprawy witryny W1–W8 (`architektura-witryna.md` rozdz. 18) | **przyjęte 04.10.2026 według rekomendacji:** W1 = a (teksty AI tylko na `/premium`), W5 = b (szybka ścieżka dla artykułów pomocy); W2, W3, W4, W7, W8 jak rozstrzygnięto | `witryna.09` | E0 |
| D41 | Potwierdzenie rozstrzygnięć planu głównego (rozdz. 12) i rejestrów decyzji plików składników | **przyjęte 04.10.2026 według rekomendacji:** potwierdzić | start prac | E0 |

Sprawy składnikowe z pełnymi wariantami: `architektura-home.md` 4.2, `architektura-tozsamosc.md` D.2 (S1–S12, m.in. klucze dostawców S9 przed `tozsamosc.14`), `architektura-platnosci.md` P 8.2 i U 5.2, `architektura-design.md` 5.2, `architektura-witryna.md` 18, `architektura-platforma.md` E 16 i W 6.2, `architektura-migracja.md` 5.2 (W1–W14), plany aplikacji Free (O-01–O-22), `architektura-nexus.md` rozdz. 19.

---

## 12. Rejestr decyzji planu głównego

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| P1 | Repozytoria aplikacji Free zakłada się z szablonu (`platforma.W06`, dzień 17) bez czekania na wpięcie kontraktu (`r04.K08`, dzień 94); zielony kontrakt jest warunkiem wydania do produkcji wewnętrznej | przy zależności wszystkich kroków aplikacji Free od `r04.K08` (dzień 94) 10 aplikacji Free trafia do produkcji publicznej w dniu 165,5 zamiast 148,5 | tak |
| P2 | Kroki wydania wewnętrznego czekają na wcześniejsze kroki składnika poza krokami po wydaniu (okna migracji, wygaszenia); kroki dalsze w planie aplikacji Free i usług Premium czekają na wydanie | wydanie obejmuje całość funkcji pierwszego wydania; etapy publiczne i wygaszenia są po nim | — |
| P3 | Nexus Memory wydawana w dwóch częściach: pierwsze wydanie bez `memory.08` (indeksowanie danych aplikacji Free po zgodzie), drugie po `search.15` | O3 potrzebuje `memory.15`, `memory.16`; łańcuch `search.15` → `memory.08` przesuwał pierwsze wydanie Memory o 11,5 dnia (z dnia 129,5 na 141) | tak |
| P4 | Zależności wzajemne w planach rozstrzygnięte „dostawca przed odbiorcą”: lista w załączniku B (67 par) — m.in. `memory.17` przed `workspace.07`, `memory.09` przed `agent-nexus.25`, `agent-nexus.12` przed `studio.05`, `audio.13` przed `ai.06`, `r04.R07` przed `calendar.09` i `contacts.08`, `r04.R12` przed `mail.17`, `mail.06` przed `contacts.10`, `one.08` przed `password.03`–`.04`, `search.15` przed `memory.08`, `tozsamosc.15` przed `platnosci.P11` i `U03b`, `platnosci.U14` przed `tozsamosc.18` | cykle w kolumnach zależności (ponad 20 cykli) uniemożliwiały jakąkolwiek kolejność; lista w załączniku B jest wiążąca dla harmonogramu i ma pierwszeństwo przed kolumnami zależności planów | tak |
| P5 | `one.03` wymaga etapu A `platnosci.U10` (dodanie `nexus_tier`), nie etapu B (wydanie Nexus One czytającego `nexus_tier`) | cykl `one.03` → `platnosci.U10` → `one.13` → `one.03` | tak |
| P6 | `agent-nexus.06` startuje na atrapie `/grants/check` z pliku kontraktu do `memory.07`; wydanie `agent-nexus.21` czeka na `memory.07` | skraca drogę do API v1 o ok. 7 dni | tak |
| P7 | Kroki okien migracji (`mail.13`, `calendar.13`, `cloud.22`, `agent-nexus.22`, `memory.15`, `ai.16`, `agents.12`, `workspace.16`, `builder.19`, `platnosci.P18`, `tozsamosc.10`) zależą od gotowości narzędzi; okna `migracja.18`–`.20` zależą od nich i od wydań składników | jedno okno wykonuje przygotowane kroki wielu składników | — |
| P8 | Próba A (`migracja.16`) przed O1 obejmuje zakres O1; zakres O2 i O3 powtarza się na przedsionku ekosystemu przed tymi oknami (warunek wejścia okna w rozdz. 7.2) | narzędzia O2 i O3 powstają po O1; wymaganie pełnej próby przed O1 przesuwało O1 do okna O3 | tak |
| P9 | Nakład r12 i r13 liczony netto; r07 i r09 liczone raz jako tematy | rozstrzygnięcie 17 (nakład raz) | — |
| P10 | Zalecana obsada 47 stanowisk w harmonogramie + 2 przekrojowe; stanowisko = agent orkiestracji (D7, rozdz. 4.7) | 43 stanowiska dają 10 aplikacji Free publicznie w dniu 179; 47 — w dniu 148 | tak |
| P11 | Harmonogram listowy z priorytetem najdłuższej ścieżki do końca (ogona); naprawy audytu 06 (`platforma.E01`–`E09`, `W01`) mają pierwszeństwo | priorytet według kolejności w planie opóźniał kroki ścieżki krytycznej; naprawy audytu dotyczą bezpieczeństwa obecnej produkcji | tak |
| P12 | Odwołanie do składnika bez numeru kroku w kolumnie zależności czytane jako krok domyślny: `tozsamosc` → `tozsamosc.06`, `platnosci` → `platnosci.U07`, `platforma` → `platforma.W06`, `design` → `design.10`, `home` → `home.15`; każdy krok w nowym repozytorium czeka na `platforma.W06`, kroki w `nexus-platform` (`migracja`, r04) — na `platforma.W03` | jednoznaczna reguła dla odwołań ogólnych (np. „JWKS z `nexus-identity`”) | tak |
| P13 | Punkty rozszerzeń w aplikacjach Free wołają BFF Agenta (`{agent}/api/agent/v1/actions`) z ciasteczkiem `__Host-nexus_agent_session` i CORS z poświadczeniami dla pochodzeń z `registry/apps.json` | aplikacja Free nie może pośredniczyć w żądaniu (strażnik wyjścia `r04.K05`); poddomeny `danaco-nexus.pl` są jednym serwisem w rozumieniu przeglądarki | tak |

---

## 13. Pierwsze kroki

| Dzień | Krok | Kryterium |
|---|---|---|
| E0 | decyzje z rozdz. 11 (przyjęte 04.10.2026) | wpisy w `nexus-platform/docs/decyzje/` |
| E0 | kontrola dokumentacji z `architektura-nexus.md` rozdz. 18 | wynik pusty |
| 0 | `witryna.06` teksty, `witryna.09` sprawy witryny | PR scalone |
| 0–5 | `platforma.W02`–`W03` konfiguracja GitHuba, repozytorium `nexus-platform`, `nexus_wydania` | kryteria `platforma.W03` |
| 5–17 | `platforma.K01`, `K02` kontrakty w kodzie; `platforma.W04`, `W06` bramka i szablon; `r04.R01`, `R02` schematy i rejestr zdarzeń | schematy walidują przykłady z `architektura-nexus.md` zał. A; `repozytorium sprawdz` zielone |
| 17 | założenie z szablonu repozytoriów `nexus-billing`, `nexus-design`, `nexus-agent`, `nexus-mail`, `nexus-cloud`, `nexus-one`, `nexus-chat`, `nexus-photos`, `nexus-password`, `nexus-builder`, `nexus-studio`, `nexus-video`, `nexus-workspace`, `nexus-agents` | kroki `.01` planów zielone na `main` |
| co tydzień | przeliczenie harmonogramu (załącznik B) na stanie kroków | raport dni kamieni M1–M16 |

---

## Załącznik A. Oznaczenia kroków

| Zapis | Plan |
|---|---|
| `<składnik>.<nn>` | krok planu `plan-wykonawczy-<składnik>.md` (np. `mail.05`, `agent-nexus.21`) |
| `platforma.E<nn>`, `platforma.W<nn>`, `platforma.K<nn>` | `plan-wykonawczy-platforma.md`: część E (eksploatacja), część W (potok wydań), część K (kontrakty wspólne fundamentu w kodzie) |
| `platnosci.P<nn>`, `platnosci.U<nn>` | `plan-wykonawczy-platnosci.md`: część P (płatności), część U (uprawnienia); `U03a`, `U03b` — dwa etapy silnika migawki |
| `r04.R<nn>`, `r04.K<nn>` | `solutions/04-r04.md`: szyna zdarzeń (rozdz. 9), kontrakt aplikacji Free (rozdz. 15.5) |
| `r07.<nn>`, `r09.<nn>`, `r12.<nn>`, `r13.<nn>`, `r14.<nn>`, `r15.<nn>`, `r06.<nn>` | kroki rozwiązań przekrojowych `solutions/<nn>-r<nn>.md` |

## Załącznik B. Metoda harmonogramu

- Harmonogram listowy: każda pula wykonawców (tabela 4.2) bierze krok o najdłuższej ścieżce do końca całości spośród kroków, których zależności są zakończone; remis — kolejność w planie. Naprawy audytu 06 (`platforma.E01`–`E09`, `platforma.W01`) mają pierwszeństwo.
- Dane: czas i zależności odczytane z kolumn tabel kroków 26 plików `plan-wykonawczy-<id>.md` oraz `solutions/04-r04.md`, `solutions/07-r07.md`, `solutions/09-r09.md`; kroki warunkowe `one.29`, `wallet.13`, `platnosci.P20` poza harmonogramem.
- Reguły: P1, P2, P3, P7, P8, P12 z rozdz. 12; pierwszy krok w nowym repozytorium czeka na `platforma.W06`; pozostałe kroki składnika czekają na jego pierwszy krok (szkielet repozytorium: `<składnik>.01`, w płatnościach `platnosci.P01`; nie dotyczy platformy, witryny i tematów r04, r07, r09).
- Poprawki kolejności (P4) — krok nie czeka na wskazany krok: `tozsamosc.05` ← `platnosci.U04`; `tozsamosc.06` ← `platnosci.P10`; `tozsamosc.16` ← `agents.13` (`stop-runs` w `nexus-agents` testowane na atrapie); `home.14` ← `witryna.12`; `platforma.E15` ← `platnosci.P06`, `tozsamosc.08`; `platforma.E23` ← `home.12`, `tozsamosc.08`, `platnosci.P17`; `platforma.E16` ← `platnosci.P14`; `platforma.E22` ← `witryna.15`; `platforma.E29`, `E31` ← `platforma.W05`; `platforma.E29`, `E30` ← `platforma.W07`; `platforma.E35` ← `platforma.W18`; `tozsamosc.10` ← `migracja.04`, `.05`; `platnosci.U01` ← `platnosci.P03`; `platnosci.P04` ← `platnosci.U02`; `platnosci.P09`, `P13` ← `home.09`; `platnosci.P10` ← `tozsamosc.06`; `platnosci.P11` ← `workspace.06`; `platnosci.U04` ← `platnosci.U03b`; `platnosci.P01`, `tozsamosc.01` ← `platforma.E23` (szkielet bez środowiska; wdrożenie w krokach przedsionka); `tozsamosc.15` ← `platnosci.P11`, `U03b`; `platnosci.U14` ← `tozsamosc.18`; `cloud.13` ← `r04.R08`; `r04.R07` ← `calendar.09`, `contacts.08`; `r04.R12` ← `mail.17`; `mail.06` ← `contacts.10`; `one.02` ← `tozsamosc.21`; `one.08` ← `password.03`, `.04`; `memory.17` ← `workspace.07`; `memory.09` ← `agent-nexus.25`; `memory.15` ← `agent-nexus.22`; `memory.14` ← `memory.08`; `search.15` ← `memory.08`; `agent-nexus.06` ← `memory.07`; `agent-nexus.12` ← `studio.05`; `audio.13` ← `ai.06`; `design.10` ← `design.15`; `home.11` ← `home.17`; `migracja.07` ← `platnosci.P18`; `migracja.08` ← `cloud.22`; `migracja.10` ← `mail.13`; `migracja.16` ← `migracja.08`–`.12`; `tozsamosc.11` ← `migracja.18`; `platnosci.P18` ← `migracja.18`; kroki okien `mail.13`, `calendar.13` ← `migracja.19`; `cloud.22`, `agent-nexus.22`, `memory.15`, `ai.16`, `builder.19`, `workspace.16`, `agents.12` ← `migracja.20`.
- Zależności dodane: `migracja.18` → `platnosci.P18`; `platnosci.P18` → `platnosci.P17`; `migracja.19` → `mail.13`, `calendar.13`, `migracja.09`, `migracja.10`, `mail.15`, `calendar.15`, `contacts.11`; `migracja.20` → kroki okna O3, `migracja.08`, `.11`, `.12`, `witryna.16` i wydania 9 usług Premium oraz `cloud.20`; `agent-nexus.21` → `memory.07`; `agent-nexus.16` → `agent-nexus.06`; `agent-nexus.18`, `.19` → `migracja.20`; `platforma.E25` → `migracja.21`.
- Wynik: 546 kroków, 2125,5 osd w harmonogramie (etap przełączenia i naprawy obecnego systemu poza harmonogramem) (bez tematów r05, r06, r12, r13, r14, r15 — 265,5 osd wykonywane przez zespół przekrojowy).
- Ograniczenia metody: czas kroku jest stały (bez narzutu koordynacji); oczekiwania kalendarzowe ujęto osobno (rozdz. 4.4); zależności miękkie traktowane jak twarde poza poprawkami P4. Przy zmianie planów składników harmonogram liczy się ponownie tymi samymi regułami.

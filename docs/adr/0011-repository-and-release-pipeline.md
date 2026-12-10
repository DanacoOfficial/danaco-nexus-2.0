<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0011-repository-and-release-pipeline.md -->
<!-- Responsibility:   Documents 0011-repository-and-release-pipeline.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Potok repozytoriów i wydań

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Temat | Repozytoria wewnętrzne aplikacji `nexus-<aplikacja>/kod` i repozytorium `repozytorium danaco-nexus-2.0` (`docs/architecture/overview.md`, rozstrzygnięcia wiążące „Układ projektu i repozytoriów Nexus 2.0” i „Wydanie całej aplikacji”); kontrola jakości, artefakt wersjonowany, przedsionek repozytorium, produkcja wewnętrzna (rejestr artefaktów), budowa główna z przypiętych wersji, przedsionek ekosystemu, produkcja publiczna, cofnięcie; wydania z `main` po zielonej kontroli jakości na serwerze (scalanie lokalne); środowiska i sekrety |
| Warstwa | fundament (`platforma`, część W) |
| Składnik właściciel | `platforma` (potok w `repozytorium/wydania`, pakiet Pythona `nexus_wydania`, polecenie `nexus-wydania`) |
| Podstawa | `docs/architecture/product-vision.md`; `docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”; `docs/architecture/overview.md`, rozdziały „Pojęcia potoku”, „Wspólne usługi platformy i topologia” i „Układ repozytoriów i budowy”; `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna” i część „Usługi serwera, środowiska, izolacja, panel operatora” (rozdziały od „Konwencje (wiążące dla 26 składników)” do „Potok i runnery: konta, jednostki, rejestr, klaster testowy”); plan wykonawczy `platform` (poza repozytorium), część „Potok repozytoriów i wydań” (kroki od „Naprawy audytu 06” do „Szybka pętla i standard kodu w szkielecie”); plan wykonawczy `overview` (poza repozytorium), rozdziały od „Etapy wykonania” do „Potok repozytoriów”; `docs/architecture/ecosystem-structure.md` |
| Stan faktyczny sprawdzony | 2026-10-04, odczyt: `deploy/wydania` w kodzie Nexusa AI 1.0 (17 plików, 2402 wiersze skryptów `.sh`), przepływy GitHub Actions `ci.yml` i `main-z-pr.yml`; `gh api users/DanacoGroup` — `User`; repozytoria `DanacoGroup`: Nexus 1.0, `nexus-one`, `danaco-nexus-witryna` (prywatne) i 7 innych spoza Nexusa; runnery w Nexus 1.0: 0; przepływ `release-linux.yml` w `nexus-one-1` w. 28 `[self-hosted, linux, x64, nexus-build]`; serwer Nexus 1.0: 32 rdzenie |
| Data | 2026-10-04 |

Dokument jest rozwiązaniem tematu: zbiera w jednym miejscu ustalenia potoku w wersji obowiązującej, rozstrzyga rozbieżności, które zostały między plikami (rozdział „Stan ujednolicenia plików”), i podaje kolejność wdrożenia z kryteriami. Pełne tabele szczegółowe (31 kontroli jakości, pola manifestu, warunki promocji) są w `docs/architecture/platform.md` część W; tutaj są przytoczone w postaci potrzebnej do wykonania i odbioru. Przy sprzeczności obowiązuje ten dokument w sprawach z rozdziału „Stan ujednolicenia plików”, a w pozostałych — `docs/architecture/platform.md`.

## Spis treści

1. Problem i stan wyjściowy
2. Decyzje projektowe
3. Przepływ potoku
4. Repozytoria
5. Szablon repozytorium i kontrola jakości na serwerze
6. Konta kontroli jakości i budowy
7. Kontrola jakości
8. Artefakt i rejestr produkcji wewnętrznej
9. Przedsionek repozytorium i promocja do produkcji wewnętrznej
10. Budowa główna, przedsionek ekosystemu, produkcja publiczna
11. Cofnięcie i migracje baz
12. Środowiska i sekrety
13. Interfejsy i model danych
14. Rozstrzygnięcia rozbieżności między plikami
15. Wpływ na aplikacje i usługi
16. Przejście z obecnego stanu bez przerwy wydań
17. Kroki wdrożenia, kryteria i nakład
18. Ryzyka
19. Sprawy do decyzji właściciela

---

## 1. Problem i stan wyjściowy

### 1.1 Dziś

| System | Jak wydaje | Słabość (źródło) |
|---|---|---|
| Nexus AI (Nexus 1.0, kod Nexusa AI 1.0) | `deploy/wydania`: `kopia-budowy.sh` — `zbuduj.sh` (kontrola jakości 20 kroków na drzewie serwera) — `wypchnij.sh przedsionek\|produkcja` — `cofnij.sh`; wersje niezmienne `aplikacja/wersje/<RRRRMMDD>-<GGMMSS>-<commit 8>`, dowiązania `produkcja/biezaca`, `produkcja/poprzednie/1…5`, `przedsionek/wersja` | dwie kontrole jakości (CI na runnerach GitHub z Pythonem 3.13, kontrola jakości serwera z 3.12.14); testmon wpuścił wydanie po 2 testach z 2598 (audyt 06 w. 3973); obserwacja wyłączona i dym bez logowania w 64 z 65 przebiegów (w. 4222); blokada etapów zwalniana przed dymem (w. 5101); osv tylko dla `backend/uv.lock` (w. 6571); commit spoza PR na produkcji (w. 4222) |
| Witryna (`danaco-nexus-pl`) | `wydania/*.sh` — kopia tego samego wzorca, wersje z 7-znakowym skrótem | drugi kod tego samego wzorca |
| Nexus Mail (`nexus-mail-*`) | CI na GitHubie, `release.yml` z release-please, obrazy GHCR, Trivy, cosign | brak zdalnego repozytorium dla 6 repozytoriów; obrazy Docker, których produkcja Nexusa nie używa |
| Nexus One (`nexus-one`) | `release-linux.yml` na runnerze `nexus-build` (którego jednostki na serwerze nie ma), pakiety deb/rpm/tar.xz | brak przedsionka na serwerze |
| Konto GitHub | `DanacoGroup` = konto użytkownika, plan bezpłatny | brak ochrony gałęzi dla repozytoriów prywatnych (API 403), brak wspólnych runnerów |

### 1.2 Wymaganie zlecenia

Każdy składnik to osobne repozytorium. Repozytorium składowe przepuszcza gotowy produkt przez **przedsionek** i wypycha go na **produkcję wewnętrzną** jako element budowy głównej. Budowa główna składa kompletny ekosystem (platforma i witryna) i prowadzi go przez **przedsionek ekosystemu** na **produkcję końcową publiczną**.

### 1.3 Rozwiązanie w siedmiu zdaniach

1. Jedno narzędzie `nexus-wydania` (Python 3.12, `repozytorium/wydania/pipeline`) zastępuje 2402 wiersze Basha `deploy/wydania` i drugi kod witryny; logika dowiązań, blokad i manifestów ma testy.
2. Jedna kontrola jakości (32 kontrole; w trakcie pracy szybka pętla `danaco-quality-check` ≤ 5 s — `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, rozdział „Trzy poziomy kontroli (decyzja właściciela 04.10.2026)”) uruchamiana dla każdej gałęzi kroku na serwerze Nexus 1.0 (`repozytorium/wydania/budowa/kontrola-kroku.sh`) — te same programy i ten sam Python 3.12.14 co produkcja.
3. Artefakt powstaje wyłącznie z commita `main` repozytorium wewnętrznego aplikacji; serwer przyjmuje go tylko po sprawdzeniu pochodzenia z `main` i zielonej kontroli jakości (egzekucja niezależna od GitHuba), podpisuje (`cosign sign-blob`) i utrwala jako niezmienną wersję w `<katalog wydań>/apps/<id>/versions/<wersja>/`.
4. Produkcja wewnętrzna to kanał `wewnetrzna` w rejestrze, a nie środowisko: wersja trafia tam po przedsionku repozytorium (dym z logowaniem i 30 min obserwacji).
5. Budowa główna to wersja zamka ekosystemu `components.lock.json` w `materialy/potok/wydania/ecosystem/` (wpisy aplikacji, aktualizuje potok), z testami kontraktowymi, rejestrem aplikacji i rozszerzeń, migawką Caddy i E2E przekrojowymi na przedsionku ekosystemu `test.danaco-nexus.pl`.
6. Produkcja publiczna to przełączenie środowiska `produkcja` na zamek przedsionka ekosystemu; cofnięcie całości lub jednego składnika trwa sekundy i nie wymaga budowania.
7. Bazy zmieniają się tylko migracjami `expand` (przed kodem) i `contract` (po wyjściu starych wersji z okna cofnięcia), więc cofnięcie kodu nie wymaga cofania danych.

---

## 2. Decyzje projektowe

| Nr | Decyzja | Uzasadnienie (fakt) | Alternatywa odrzucona |
|---|---|---|---|
| Decyzja 1 | Repozytoriów jest 25: `nexus-home` + 24 składowe; `migracja` to katalog `nexus-platform/migracje` — zastąpione przez `docs/architecture/overview.md`, rozstrzygnięcia wiążące „Układ projektu i repozytoriów Nexus 2.0” i „Wydanie całej aplikacji” (16 aplikacji z repozytoriami wewnętrznymi, jedno repozytorium GitHub) | `docs/architecture/overview.md`, rozdział „Identyfikatory składników” | 26. repozytorium `nexus-migration` — wariant zapisany, uruchamiany tylko poleceniem właściciela |
| D2 | Rejestr produkcji wewnętrznej na serwerze (`<katalog wydań>`), nie GHCR ani GitHub Packages | wersja Nexus AI ~652 MB `dist` (nagrania marki 589 MB), limit 500 MB pakietów prywatnych; usługi działają na systemd z katalogu wersji, nie w kontenerach; cofnięcie bez sieci | obrazy OCI — dodatkowe pobieranie i rozpakowanie przy cofnięciu |
| Decyzja 3 | Kontrola jakości wyłącznie na serwerze Nexus 1.0 (`repozytorium/wydania/budowa/kontrola-kroku.sh`); runnery GitHuba usunięte z planu decyzją właściciela 06.10.2026 | programy serwera i Python 3.12.14 tylko tam; dwie kontrole jakości o różnym zakresie to źródło 4 błędów audytu 06 | runnery GitHub — brak programów `<katalog programów>`, inny Python |
| Decyzja 4 | „wydanie tylko z `main` po zielonej kontroli jakości” egzekwuje przyjęcie do rejestru (commit należy do `main` repozytorium wewnętrznego aplikacji, `source.pull_request == null`, raport kontroli jakości z `main`) | konto `User` na planie bezpłatnym nie ma ochrony gałęzi; repozytoria wewnętrzne aplikacji nie mają zdalnego (rozstrzygnięcie wiążące „Układ projektu i repozytoriów Nexus 2.0”) | ochrona gałęzi GitHuba — nie dotyczy repozytoriów wewnętrznych |
| Decyzja 5 | Na `main` zawsze pełne testy i kontrola liczby testów; testmon tylko na gałęzi kroku | wydanie po 2 testach z 2598 | testmon w wydaniu — wycofany |
| Decyzja 6 | Dwa poziomy przedsionka: przedsionek repozytorium (kandydat jednego składnika na tle ostatniego zielonego ekosystemu) i przedsionek ekosystemu (cały zamek) | zlecenie wymaga obu; błąd jednego składnika nie blokuje pozostałych przed budową główną | jeden wspólny przedsionek — winowajca nieczytelny |
| Decyzja 7 | Zamek `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) zmieniany wyłącznie przez potok; jedna zmiana na aplikację (rozstrzygnięcie wiążące „Wydanie całej aplikacji”) | rozstrzygnięcie wiążące „Środowiska”; każda zmiana ekosystemu = jedna wersja zamka z listą wersji | zbiorcze zmiany — ukrywają winowajcę |
| Decyzja 8 | Kanały rejestru przestawia wyłącznie potok; dowiązanie środowiska `aplikacja/srodowiska/<srod>/<id>/biezaca` przestawia wyłącznie `nexus-platform uslugi przelacz` (część E) | jedno polecenie z prawem `sudo -n` dla konta `nexus-potok`; potok nie zna nazw jednostek, kont, baz i portów | potok przestawiający dowiązania sam — dwa kody tej samej operacji |
| Decyzja 9 | Trasy Caddy wyłącznie z rejestru składników `nexus-platform/uslugi/skladniki.json` (wersja `platform` przypięta w zamku); artefakt nie niesie konfiguracji serwera Caddy | audyt 06: trasy na wolne porty, nazwy bez DNS | fragmenty Caddy w artefaktach (`caddy_fragment`) — wycofane |
| Decyzja 10 | Podpis `cosign sign-blob` kluczem potoku przy przyjęciu; weryfikacja przy każdym przestawieniu | atestacje GitHuba dla repozytoriów prywatnych wymagają planu Enterprise | podpis bezkluczowy |
| Decyzja 11 | Obserwacja 30 min w obu przedsionkach; logowanie kontem testowym obowiązkowe w każdym teście dymnym | audyt 06 w. 4222 | obserwacja opcjonalna |
| Decyzja 12 | Pakiety wspólne: Verdaccio `danaco-nexus-npm` `<adres rejestru npm>` (`@nexus/*`, bez łącza do npmjs.org) i indeks PEP 503 `<adres prywatnego indeksu pakietów>` (`nexus-*`); publikacja w przyjęciu, wydanie (`latest`, `wydane.jsonl`) w promocji | `docs/architecture/overview.md`, załącznik „Rejestr pakietów”; ochrona przed podstawieniem nazwy | GitHub Packages — brak rejestru Pythona, limit 500 MB |
| Decyzja 13 | Wersje: składnik `<RRRRMMDD>-<GGMMSS>-<commit 8>` (UTC, czas końca kontroli jakości), ekosystem `<RRRRMMDD>-<GGMMSS>-<8 znaków>` (dawny przyrostek z commita `nexus-home` przestał istnieć — `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, rozdział „`components.lock.json`”); pakiety semver; klienci natywni `1.<wersja główna kontraktu>.<liczba commitów main>` | wzorzec `aplikacja/wersje` | numeracja semver dla usług — brak znaczenia przy wydaniach ciągłych |
| Decyzja 14 | Migracje baz wyłącznie `expand` / `data` / `contract`; `contract` dopiero po wyjściu wersji czytających usuwane obiekty z okna cofnięcia | wydanie nie cofa bazy (`deploy/wydania/README.md` w. 545–561); dziś `test_schemat_dodajacy.py` | migracje dowolne + cofanie bazy — wymaga kopii, których model samodzielnie nie tworzy |
| Decyzja 15 | Kontrola jakości i budowa artefaktu bez przepływów GitHub Actions: `repozytorium/wydania/budowa/kontrola-kroku.sh` przed scaleniem, `nexus-wydania artefakt zbuduj` z `main` | GitHub służy wyłącznie jako zdalne repozytorium (decyzja właściciela 06.10.2026) | przepływy `kontrola.yml`/`wydanie.yml` na runnerach GitHuba — wycofane |
| Decyzja 16 | Blokady potoku poza rejestrem: `<katalog potoku>/locks/` | `docs/architecture/overview.md`, rozdział „Układ katalogów serwera”, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Układ katalogów docelowy” i zgłoszenie Z7; rejestr zawiera tylko dane i dowiązania | blokada `kanaly/.blokada` w rejestrze (część „Potok repozytoriów i wydań, budowa główna”, rozdział „Rejestr produkcji wewnętrznej, kanały i środowiska”) — zastąpiona, rozdział „Stan ujednolicenia plików” |

---

## 3. Przepływ potoku

```mermaid
flowchart LR
  PR["gałąź kroku<br/>nexus-&lt;aplikacja&gt;/kod"] -->|"kontrola jakości na serwerze + scalenie lokalne"| MAIN["main"]
  MAIN -->|"pełna kontrola jakości + artefakt + SBOM<br/>(konto nexus-wydania)"| INBOX["skrzynka przyjęć<br/>rejestr/przyjecia/gotowe"]
  INBOX -->|"commit z main, kontrola jakości zielona, sumy, podpis<br/>platform.release.accepted"| REG["wersja w rejestrze<br/>rejestr/skladniki/&lt;id&gt;/wersje/&lt;w&gt;"]
  REG --> STG["przedsionek repozytorium<br/>&lt;id&gt;.przedsionek.danaco-nexus.pl<br/>środowisko przedsionek"]
  STG -->|"dym z logowaniem + 30 min<br/>platform.release.staged"| INT["produkcja wewnętrzna<br/>kanał wewnetrzna<br/>platform.release.promoted"]
  INT -->|"wpis aplikacji<br/>w zamku ekosystemu"| HOME["budowa główna"]
  HOME -->|"kontrakty, rejestry aplikacji i rozszerzeń,<br/>migawka Caddy"| TEST["przedsionek ekosystemu<br/>test.danaco-nexus.pl<br/>środowisko test"]
  TEST -->|"E2E przekrojowe + 30 min<br/>platform.ecosystem.staged"| PUB["produkcja publiczna<br/>danaco-nexus.pl<br/>środowisko produkcja<br/>platform.ecosystem.promoted"]
  PUB -. "cofnięcie całości / składnika" .-> PUB
```

| Etap | Wejście | Warunek przejścia (maszynowy) | Wykonuje | Cofnięcie |
|---|---|---|---|---|
| 1. Gałąź kroku | gałąź kroku w `nexus-<aplikacja>/kod` | kontrola jakości zielona dla każdej części aplikacji (kontrole 1–24, 28–31; testmon według rozdziału „Testmon”) | `repozytorium/wydania/budowa/kontrola-kroku.sh` na serwerze | porzucenie gałęzi |
| 2. `main` | gałąź kroku po zielonej kontroli jakości | scalenie lokalne (bez PR); pełna kontrola jakości zielona: pełne testy, kontrola liczby, Trivy, SBOM (kontrole 1–32) | `repozytorium/wydania/budowa/scal-krok.sh`, potem `nexus-wydania artefakt zbuduj` | `git revert` w repozytorium wewnętrznym |
| 3. Przyjęcie | `rejestr/przyjecia/gotowe/<repo>--<wersja>/` | schemat manifestu 1 bez pól dodatkowych; commit na `main` repozytorium wewnętrznego aplikacji (`source.pull_request == null`); raport kontroli jakości z `main` zielony; sumy; `preview == false`; rozmiar ≤ 2 GB (`one` ≤ 4 GB); pakiety bez nadpisania wersji | `nexus-wydania przyjmij` (konto `nexus-potok`, jednostka `rejestr-przyjecie`) | wersja nieprzyjęta, `platform.release.rejected` |
| 4. Przedsionek repozytorium | wersja przyjęta | `uslugi migruj --faza expand` kod 0, `uslugi przelacz` kod 0, `/health/live` i `smoke.ready` 200, `smoke.public_probes` 200, logowanie kontem testowym, obserwacja ≥ 30 min | `nexus-wydania przedsionek <id> [<w>]`; `platform.release.staged` | `nexus-wydania przedsionek <id> <poprzednia>` (bez samoczynnego cofania — wersję trzeba móc obejrzeć) |
| 5. Produkcja wewnętrzna | kanał `przedsionek` = środowisko `przedsionek` | warunki 4 + podpis + ponowne sprawdzenie pochodzenia z `main` + zgodność kontraktów z kanałem `wewnetrzna` pozostałych + `consumes` w `wydane.jsonl` | `nexus-wydania promuj <id>`; `platform.release.promoted`; tag `wydanie-<w>`; aktualizacja zamka ekosystemu | `nexus-wydania wewnetrzna cofnij <id> [N]` |
| 6. Budowa główna | zmiana wpisu aplikacji w zamku ekosystemu | `ekosystem sprawdz` (zakresy SemVer, `oasdiff`, pakiety `same_major`, `consumes` bez listy Free bez AI, zgodność `nexus-media-core`); złożenie: sumy i podpisy, `website-cennik-zgodny`, rejestry zgodne ze schematami, `caddy validate` migawek | `nexus-wydania ekosystem aktualizuj`, `ekosystem zloz` — `rejestr/ekosystem/wersje/<we>.tmp/` | poprzednia wersja zamka |
| 7. Przedsionek ekosystemu | wersja ekosystemu | migracje `expand`, `uslugi przelacz --zamek` dla każdej zmiany, `caddy wdroz`, dym wszystkich składników z logowaniem, E2E przekrojowe 100%, kontrakty, dostępność, Lighthouse, obserwacja ≥ 30 min; utrwalenie wersji ekosystemu | `nexus-wydania ekosystem test <we>`; `platform.ecosystem.staged` | kanał `test` na poprzednią wersję (ręcznie) |
| 8. Produkcja publiczna | kanał `test` ekosystemu | warunki 7 + aplikacje zamka z `main` po zielonej kontroli jakości + podpisy + język witryny `sprawdzony` + `website-cennik-zgodny` + akceptacja treści witryny (gdy zmiana witryny nie jest wyłącznie treścią z eksportu); dym całości z logowaniem po przełączeniu | `nexus-wydania ekosystem promuj`; `platform.ecosystem.promoted` | automatycznie przy porażce dymu (`platform.ecosystem.rolled_back`); ręcznie `ekosystem cofnij [N]` lub `--skladnik <id>` |
| 9. Klienci natywni | wersja rodzaju `client` | etap 4 — kanał `dev`, etap 5 — `beta`, etap 8 — `stable` z rolloutem 10 — 50 — 100% co 24 h | serwer aktualizacji Nexus One (`update-server catalog publish\|rollout`) | `rollback_allowed` + `targetversionprefix`, wstrzymanie rolloutu |

Aplikacja kończy pracę na kanale `wewnetrzna`. Nic nie trafia na produkcję publiczną inaczej niż przez zamek ekosystemu.

---

## 4. Repozytoria

### 4.1 Lista (rejestr `repozytorium/wydania/config/repositories.toml`)

`n` = pozycja w `docs/architecture/overview.md`, rozdział „Identyfikatory składników” i podstawa bloku portów `9200 + 10·n`. Kolumna „Konto budowy” to konto budowy artefaktu (rozdział „Konta kontroli jakości i budowy”); kontrola jakości gałęzi kroku biegnie na koncie `nexus-ci`. Kolumna „Stan 2026-10-04” zapisuje stan sprzed rozstrzygnięć wiążących „Układ projektu i repozytoriów Nexus 2.0” i „Wydanie całej aplikacji”.

| n | Składnik | `<id>` | Repozytorium | `layer` | Rodzaj artefaktu | Profile kontroli jakości | Konto budowy | Stan 2026-10-04 |
|---|---|---|---|---|---|---|---|---|
| 0 | `home` | `home` | `nexus-home/kod` | `foundation` | `ecosystem`, `service`, `web`, `package` | python, node, web, e2e, free | `nexus-wydania` | nie istnieje |
| 1 | `tozsamosc` | `identity` | `nexus-home/kod/konta` | `foundation` | `service`, `package` | python, node, free | `nexus-wydania` | nie istnieje (wydzielenie z Nexus 1.0 z historią, `git filter-repo`) |
| 2 | `platforma` | `platform` | `repozytorium/platforma` | `foundation` | `tool`, `service`, `package` | python, node, shell, free | `nexus-wydania` | nie istnieje (wydzielenie `deploy/`) |
| 3 | `platnosci` | `billing` | `nexus-home/kod/plany-i-platnosci` | `foundation` | `service`, `web`, `package` | python, node, free | `nexus-wydania` | nie istnieje |
| 4 | `design` | `design` | `nexus-design/kod` | `foundation` | `package`, `web` | node, web, free | `nexus-wydania` | nie istnieje (scalenie trzech systemów) |
| 5 | `witryna` | `website` | `nexus-home/kod/strona` | `foundation` | `web` | node, web, free | `nexus-wydania` | istnieje jako `danaco-nexus-witryna`; kod przechodzi do `nexus-home/kod/strona` bez zmiany nazwy (krok „Porządek repozytorium” planu `witryna`) |
| 6 | `migracja` | — | migracje w `repozytorium/platforma` | — | część artefaktu `platform` | python | — | — |
| 7 | `mail` | `mail` | `nexus-mail/kod` | `free` | `service`, `web`, `client` | node, rust, web, free | `nexus-wydania` | brak zdalnego dla 6 repozytoriów `nexus-mail-*` |
| 8 | `one` | `one` | `nexus-one/kod` | `free` | `client`, `service` | go, node, web, free | `nexus-build` | istnieje (prywatne), linia `nexus-one-1` wiążąca |
| 9 | `cloud` | `cloud` | `nexus-cloud/kod` | `free` | `service`, `web` | python, node, web, free | `nexus-wydania` | nie istnieje |
| 10–16 | `photos`, `calendar`, `contacts`, `password`, `wallet`, `chat`, `search` | jak składnik | `nexus-<id>/kod` | `free` | `service`, `web` (Wallet: `web`) | według stosu (python, node, web), free | `nexus-wydania` | nie istnieją |
| 17 | `agent-nexus` | `agent` | `nexus-ai/kod` (moduł `packages/agent`) | `premium` | `service`, `package` (`@nexus/agent-embed`, `@nexus/agent-conversation`, `@nexus/sse-client`) | python, node | `nexus-wydania` | nie istnieje |
| 18 | `ai` | `ai` | `nexus-ai/kod` | `premium` | `service`, `web`, `client` | python, node, web | `nexus-wydania` | nie istnieje (kod Nexusa AI 1.0 to repozytorium Nexus 1.0) |
| 19–25 | `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents` | jak składnik | `nexus-ai/kod` (moduł `packages/<id>`) | `premium` | `service`, `web` (Memory: `service`; Video także `package` `nexus-media-core`) | python, node, web | `nexus-wydania` | nie istnieją |
| — | monolit przejściowy | Nexus 1.0 | Nexus 1.0 (Nexus 1.0) | `foundation` | `service`, `web`, `client` | python, node, web, shell | `nexus-wydania` | istnieje; w zamku z `transitional: true` do wygaszenia |

Profil `free` (kontrola 6) mają automatycznie wszystkie repozytoria z `layer ≠ premium`: 16 repozytoriów (wiersze 0–5 i 7–16). Repozytoria klientów natywnych (`nexus-mobile`, `nexus-desktop`) powstaną tylko przy wariancie C rozstrzygnięcia „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” (sprawa właściciela „Repozytoria klientów natywnych” w `docs/architecture/overview.md`, rozdział „Sprawy do decyzji właściciela”); wtedy dostają `layer = "foundation"`, rodzaj `client`, profil `free` i wpis w tym rejestrze — potok nie wymaga zmian.

Format wpisu:

```toml
schema = 1

[[repository]]
id = "identity"                     # <id> w kodzie, trasach, kontach, bazach, jednostkach
component = "tozsamosc"             # identyfikator plików dokumentacji
repository = "nexus-home"               # element aplikacji (rozstrzygnięcie wiążące „Wydanie całej aplikacji”, pkt 5)
layer = "foundation"                # foundation | free | premium
kinds = ["service", "package"]
n = 1                               # blok portów 9200 + 10·n (rejestr składników, kroki „Usługi per składnik fundamentu” i „Miejsca dla aplikacji Free i usług Premium (19 składników)” planu platforma)
runner_group = "nexus-wydania"      # konto budowy: nexus-wydania | nexus-build
template_version = "<sha szablonu>" # kontrola 2 (dryf)
```

### 4.2 Scalanie zmian (`docs/architecture/overview.md`, rozstrzygnięcia wiążące „Układ projektu i repozytoriów Nexus 2.0” i „Wydanie całej aplikacji”)

| Zmiana | Jak trafia do `main` | Egzekucja |
|---|---|---|
| kod aplikacji (`nexus-<aplikacja>/kod`, repozytorium wewnętrzne bez zdalnego) | gałąź kroku — `repozytorium/wydania/budowa/kontrola-kroku.sh` dla każdej części z `parts` — scalenie lokalne (squash) przez `repozytorium/wydania/budowa/scal-krok.sh`, bez PR i bez GitHuba — git subtree do `repozytorium/<element>/` i wypchnięcie `repozytorium danaco-nexus-2.0` | przyjęcie odrzuca commit spoza `main` repozytorium wewnętrznego (`git merge-base --is-ancestor`) i manifest z `source.pull_request` ≠ `null` |
| `platforma/`, `umowy/`, `wydania/`, `testy-e2e/`, `docs/` w `repozytorium danaco-nexus-2.0` | PR | przegląd PR; GitHub bez przepływów GitHub Actions |
| historia | liniowa (squash), bez wymuszonego wypchnięcia `main` | — |
| podpisane commity | niewymagane | do decyzji właściciela |

### 4.3 Repozytoria wygaszane

Nexus 1.0 (po wydzieleniu ostatniego składnika i wyjściu z zamka), `nexus-mail-accounts`, `nexus-mail-copilot` (lokalne, bez zdalnego), `nexus-mail-admin`, `nexus-mail-infra` (tylko do odczytu). Archiwizacja na GitHubie to krok planu `migracja`, nie potoku; dawne repozytoria `DanacoGroup/nexus-<id>` są już zarchiwizowane (`docs/architecture/overview.md`, rozstrzygnięcie wiążące „Układ projektu i repozytoriów Nexus 2.0”).

---

## 5. Szablon repozytorium i kontrola jakości na serwerze

### 5.1 Pliki w repozytorium składowym

Zakłada je `nexus-wydania repozytorium zaloz <id>` (repozytorium lokalne, bez GitHuba + szablon `repozytorium/wydania/repository-template/` + wpis w `repozytorium/wydania/config/repositories.toml`); dryf wykrywa `nexus-wydania repozytorium sprawdz` (kontrola 2). Szablon nie zawiera przepływów GitHub Actions; `repozytorium sprawdz --napraw` usuwa przepływy dawnego szkieletu.

| Plik | Rola | Zarządzany szablonem |
|---|---|---|
| `nexus-release.toml` | deklaracja składnika: id, `layer`, rodzaje, profile, polecenie budowy, ścieżki w artefakcie, próby dymne, kontrakty, migracje, pakiety, ścieżki dostępności, `[inputs]` | nie (schemat sprawdzany) |
| `openapi/openapi.json` | OpenAPI 3.1 generowany z kodu; kontrola jakości porównuje z wygenerowanym i z wersją `wewnetrzna` (`oasdiff breaking`) | nie |
| `contracts/zdarzenia/<type>.v<data_version>.json` | JSON Schema 2020-12 zdarzeń publikowanych przez składnik | nie |
| `contracts/oczekiwania/*.json` | czego składnik oczekuje od innych (trasa, metoda, fragment schematu odpowiedzi) | nie |
| `migrations/` | migracje baz z nagłówkiem fazy `expand` / `data` / `contract` | nie |
| `.gitleaks.toml`, `osv-scanner.toml`, `.semgrepignore` | wyjątki skanerów; wyjątek osv tylko z `ignoreUntil` i `reason` | nie (schemat sprawdzany) |
| `.python-version` = `3.12`, `.nvmrc` = `26.8.2`; `requires-python = "==3.12.*"`, `engines.node = ">=26 <27"` | wersje z `repozytorium/wydania/config/tool-versions.toml` | tak |
| `.npmrc` (`@nexus:registry=http://<adres rejestru npm>/`), `[[tool.uv.index]] name = "nexus"`, `url = "http://<adres prywatnego indeksu pakietów>/simple/"`, `explicit = true` | źródło pakietów wewnętrznych | tak |
| `app.manifest.json` | wpis rejestru aplikacji (repozytoria z interfejsem) | nie (schemat) |
| `extensions/premium.json` (warstwy ≠ premium) / `extensions.json` (warstwa premium) | punkty rozszerzeń / działania Premium | nie (schemat, kontrola 30) |
| `*.env.example` | wzór środowiska; każda zmienna czytana przez kod ma wpis (kontrola 31) | nie |
| `README.md` | opis repozytorium | szkielet |

### 5.2 Uruchamianie kontroli jakości

Decyzja właściciela 10.12.2026 (sprawa D8 audytu z 10.12.2026): kontrola jakości repozytorium `danaco-nexus-2.0` (monorepo) idzie według wzoru projektu Danaco Nurt. Kod leży w jednym repozytorium bez plików `nexus-release.toml` składników, więc `nexus-releases gate` nie jest kontrolą gałęzi; narzędzie zostaje do budowy artefaktu i przyjęcia wersji.

| Kiedy | Polecenie | Wynik |
|---|---|---|
| przed każdym wypchnięciem | hak `.githooks/pre-push`: gitleaks nowych commitów, `tools/standard/check-project-standard.py --full`, `tools/run-tests.sh fast` | odmowa wypchnięcia przy błędzie |
| gałąź przed scaleniem do `main`, lokalnie | `tools/ci/full-check.sh --out <katalog>` na czystym drzewie czubka gałęzi: kroki `head`, `standard`, `commits`, `secrets`, `shell-scripts`, `actionlint`, `lint`, `typecheck`, `ruff`, `build`, `generated-files`, `test`, `home-site-content`, `home-site-build`, `home-site-checks`, `home-site-browser`, `audit-node`, `audit-python` | `<katalog>/<krok>.log`, `summary.txt` (PASS, FAIL, SKIP), `exit-code.txt`; scalenie tylko bez FAIL, każdy SKIP akceptuje osoba scalająca |
| gałąź przed scaleniem do `main`, GitHub | `gh workflow run ci.yml --ref <gałąź>`: przepływ `.github/workflows/ci.yml` uruchamiany wyłącznie ręcznie (`workflow_dispatch`), raz, na czubku gałęzi; zadania Repository standard, Commit messages and sign-off, Secrets, Shell scripts, Workflow files, Lint, Typecheck, Build, Test, Test with services, Website, Dependency policy; akcje przypięte do SHA, uprawnienia `contents: read` | wynik przebiegu na GitHubie; błąd naprawia nowy commit gałęzi |
| tematy commitów | `tools/ci/check-commits.sh origin/main..HEAD`: Conventional Commits 1.0.0, zakres = katalog składnika albo obszar repozytorium, temat do 72 znaków, `Signed-off-by` autora | kod 0/1 |
| scalenie kroku | `repozytorium/wydania/budowa/scal-krok.sh <element> <krok>`: kontrola jakości każdej części z `parts` w `kod/nexus-release.toml`, scalenie lokalne, `wyslij-element.sh` (git subtree, wypchnięcie `repozytorium danaco-nexus-2.0`) | commit `main` repozytorium wewnętrznego |
| wydanie aplikacji | `nexus-wydania artefakt zbuduj` z commita `main` po zielonej kontroli jakości wszystkich części — `artefakt.tar.zst`, `pakiety/`, `manifest.json`, `sbom.cdx.json`, `SHA256SUMS`; Trivy, syft; zapis do `rejestr/przyjecia/robocze/<repo>--<wersja>/`, potem `rename(2)` do `gotowe/` | przesyłka w skrzynce przyjęć |
| budowa główna | `nexus-wydania ekosystem sprawdz` i `ekosystem zloz` po aktualizacji zamka | wersja ekosystemu `<we>.tmp` |

GitHub służy jako zdalne repozytorium `danaco-nexus-2.0` i uruchamia na runnerach GitHuba przepływ `ci.yml` na żądanie; nie ma własnych runnerów ani sekretów potoku na GitHubie (sekrety potoku leżą na serwerze, rozdział „Sekrety”). Pull request, wypchnięcie i harmonogram nie uruchamiają `ci.yml`. Kontrola 15 (`actionlint`) sprawdza przepływy w kroku `actionlint` pełnej kontroli i w zadaniu Workflow files.

---

## 6. Konta kontroli jakości i budowy

Runnery GitHuba (grupy `danaco-nexus-ci`, `nexus-wydania`, `nexus-build`, jednostki `danaco-nexus-runner@`) nie powstają: kroki „Runnery własne GitHuba” i „Jednostki runnerów jednorazowych z limitami” planu `platforma` usunięte z planu decyzją właściciela 06.10.2026. Kontrola jakości i budowa biegną na serwerze; konta zachowują wymagania izolacji:

| Konto | Zadania | Dostęp |
|---|---|---|
| `nexus-ci` | kontrola jakości gałęzi kroku | odczyt `<katalog programów>`; katalog roboczy na przebieg; klaster PostgreSQL testowy CI 5435 (rola `nexus_ci` z `CREATEDB`, baza na proces xdist); odczyt `rejestr/skladniki/*/wersje/` (grupa `nexus-rejestr-odczyt` — testy N−1, `oasdiff`); Verdaccio 4873 i PEP 503 4874 |
| `nexus-wydania` | budowa artefaktu z `main`, budowa główna | jak `nexus-ci` + zapis `rejestr/przyjecia/{robocze,gotowe}/` (grupa `nexus-przyjecia`); klucze podpisu klientów w `<katalog konfiguracji serwera>/nexus-home/runners/release-secrets/` |
| `nexus-build` | budowa Chromium (`one`) | jak `nexus-wydania` + dysk roboczy budowy Chromium |

Wszystkie: bez `sudo`; `InaccessiblePaths=nexus-<id>/<przedsionek|produkcja> <katalog potoku>`; `nftables` odrzuca z tych kont porty 5436, 5434, 6335–6346, 8000–8999, 9180, 9200–13999 na pętli zwrotnej (porty 4873, 4874, 5435 dostępne); limit przebiegu 45 min (Chromium osobno). Konta i reguły należą do części „Usługi serwera, środowiska, panel operatora” (krok „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć” planu `platforma`) — tu są wymaganiem. `-n` xdist w kontroli jakości: `rdzenie − 8` = 24, jak dziś (`deploy/wydania/README.md` w. 233: pełny przebieg ok. 115 s przy `-n 24`); przy dwóch równoległych kontrolach jakości Pythona zmienna `PYTEST_XDIST_N` dzielona przez liczbę przebiegów w toku.

Kontrola jakości gałęzi kroku nie ma zapisu do rejestru ani sekretów. Podpis wersji powstaje po stronie serwera przy przyjęciu — kontrola jakości nie może wydać artefaktu przyjmowanego bez sprawdzenia pochodzenia z `main` i kontroli jakości.

---

## 7. Kontrola jakości

### 7.1 Polecenie i raport

`nexus-wydania kontrola --profil <profile> [--pelna] [--lokalnie]`. Każda kontrola dopisuje do `raport-kontroli.json` wpis: `nazwa`, `narzedzie`, `wersja_narzedzia`, `wynik` (`ok`/`blad`/`ostrzezenie`), `liczby`, `czas_s`. Skrót raportu trafia do `manifest.json` (`gate`). `--lokalnie` (stanowisko dewelopera) daje `podglad=tak` i artefakt, którego przyjęcie odmawia.

### 7.2 Kontrole (31; pełne progi — `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, rozdział „Lista kontroli”)

| Grupa | Kontrole | Narzędzia | Próg przerywający |
|---|---|---|---|
| Wersje i szablon | 1 wersje narzędzi; 2 dryf szablonu | `python`, `node`, `uv`, `pnpm` wobec `wersje-narzedzi.toml` (Python 3.12.14, Node 26.8.2, uv 0.12.13, pnpm 12.4.2, PostgreSQL 18); `repozytorium sprawdz` | dowolna różnica napisu |
| Sekrety | 3 historia | `gitleaks git --no-banner --redact` 8.30.1, cała historia | ≥ 1 znalezisko |
| Zależności | 4 blokady aktualne; 5 podatności; 6 Free bez AI; 28 źródło pakietów wewnętrznych; 29 niezmienność wersji pakietu | `uv lock --check`, `pnpm install --frozen-lockfile`, `go mod verify`, `cargo metadata --locked`; `osv-scanner scan source -L <każda blokada z git ls-files>`; `nexus-wydania kontrola free-bez-ai` (lista `free-bez-ai.json` w `repozytorium/umowy`, zależności przechodnie, hosty i porty warstwy 3 w konfiguracji); kontrola `resolved`/`source` i sum wobec `rejestr/pakiety/wydane.jsonl` | niezgodność blokady; podatność spoza wyjątku z terminem; trafienie z listy; pakiet `@nexus/*` lub `nexus-*` spoza 4873/4874 albo z inną sumą |
| Analiza statyczna | 7 semgrep; 8 ruff; 9 mypy; 10 vulture; 11 eslint + `tsc --noEmit`; 12 gofmt + `go vet`; 13 `cargo fmt --check` + clippy `-D warnings`; 14 shellcheck (także pliki z `#!…sh` bez rozszerzenia); 15 actionlint + zizmor (tylko gdy repozytorium zawiera przepływy GitHub Actions) | jak w kolumnie | ≥ 1 zgłoszenie; mypy w repozytoriach wydzielonych z Nexus 1.0 — zapadka liczby błędów `kontrola/mypy.prog` |
| Testy | 16 testy (pytest `-n`, `--dist loadgroup`, osobna baza na proces; vitest; `node --test`; `go test`; `cargo test`); 17 liczba testów; 18 pokrycie (zapadka −0,5 pkt wobec `wewnetrzna`) | `kontrola-liczby-testow.py` uogólniony o parsery vitest, `node --test`, `go test` | ≥ 1 niezaliczony; zaliczone + niezaliczone + pominięte + xfail/xpass + błędy ≠ zebrane − odznaczone jawnie |
| Kontrakty i bazy | 19 OpenAPI (generowany = zapisany; `oasdiff breaking` wobec `wewnetrzna`) i schematy zdarzeń; 20 migracje `expand` tylko dodające + test N−1; 30 schematy `app.manifest.json`, `extensions/premium.json`, `extensions.json` i warstwa pliku; 31 wzór środowiska | `oasdiff` (program serwera do instalacji w kroku „Wspólna kontrola jakości”), walidator JSON Schema | zmiana łamiąca bez podniesienia wersji głównej; migracja `expand` usuwająca; test N−1 czerwony |
| Interfejs | 21 dostępność (`axe` przez Playwright, `pa11y-ci --standard WCAG2AA`); 22 Lighthouse (`lhci autorun`); 23 LanguageTool (`127.0.0.1:<port>`) | jak w kolumnie | witryna: każda kategoria Lighthouse < 1,00; aplikacje: wydajność < 0,85, dostępność < 0,95, dobre praktyki < 0,95, SEO < 0,90; na `main` LanguageTool niedostępny = błąd |
| Artefakt | 24 budowa (bez zmian w plikach śledzonych); 25 Trivy (`trivy fs --scanners vuln,secret,misconfig --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1`); 26 SBOM (`syft … -o cyclonedx-json`); 27 sprzątanie | jak w kolumnie | kod ≠ 0; ≥ 1 wynik Trivy; SBOM pusty przy niepustej blokadzie; pozostałość katalogu tymczasowego kontroli jakości |

Kontrole 25 i 26 tylko na `main`; 23 na gałęzi kroku jako ostrzeżenie. Profil `free` (kontrola 6) obowiązuje 16 repozytoriów z `layer ≠ premium`; pakiety opublikowane z repozytoriów warstwy 3 są zakazane automatycznie (`packages.derived` czytane z `wydane.jsonl`).

### 7.3 Testmon

| Przebieg | Testmon | Pełny przebieg, gdy |
|---|---|---|
| gałąź kroku | dozwolony (`.testmondata` w pamięci podręcznej kontroli jakości na repozytorium) | zmiana w `[tests] full_run_paths` (zawsze `deploy/`, `migrations/`, blokady, `pyproject.toml`) od wersji `wewnetrzna`; brak commita tej wersji w historii; ostatni pełny zielony przebieg starszy niż 24 h |
| `main` | zakazany | zawsze; artefakt bez `gate.tests.full_run == true` odrzucany przy przyjęciu |

---

## 8. Artefakt i rejestr produkcji wewnętrznej

### 8.1 Układ katalogów rejestru

```
<katalog wydań>/                                 root:nexus-potok; czytają jednostki i kontrola jakości (nexus-rejestr-odczyt)
  przyjecia/robocze/<repo>--<wersja>/                  konto nexus-wydania zapisuje (umask 0007)
  przyjecia/gotowe/<repo>--<wersja>/                   po rename(2); jednostka rejestr-przyjecie
  skladniki/<id>/wersje/<wersja>/
    pliki/                                             rozpakowany artefakt; root, katalogi 555, pliki 444/555
    manifest.json  manifest.json.bundle  sbom.cdx.json  raport-kontroli.json
    MANIFEST.sha256  SHA256SUMS  kontrola/
  skladniki/<id>/kanaly/przedsionek -> ../wersje/<w>   + przedsionek-poprzednie/1…5
  skladniki/<id>/kanaly/wewnetrzna  -> ../wersje/<w>   + wewnetrzna-poprzednie/1…5
  skladniki/website/akceptacje/<wersja>.json           akceptacje treści witryny (root, 0444)
  ekosystem/wersje/<we>/                               components.lock.json(+.bundle), registry/, caddy/{test,produkcja}/,
                                                       e2e-raport.json, obserwacja.json, SHA256SUMS
  ekosystem/kanaly/test, kanaly/produkcja              + {test,produkcja}-poprzednie/1…5
  npm/                                                 magazyn Verdaccio danaco-nexus-npm
  pakiety/python/simple/<nazwa>/                       indeks PEP 503
  pakiety/wydane.jsonl                                 wykaz pakietów wydanych (tylko dopisywanie)
  dziennik/zdarzenia.jsonl (chattr +a), dziennik/operacje.jsonl
  klucze/rejestr.pub
<katalog potoku>/                                   0700 nexus-potok
  sekrety/ (rejestr.key, verdaccio.npmrc)
  robocze/<id>/<wersja>/obserwacja.json, robocze/ekosystem/<we>/
  robocze/blokady/przedsionek/<id>.blokada, robocze/blokady/test.blokada, robocze/blokady/produkcja.blokada
nexus-<id>/<srod>/aplikacja -> <katalog wydań>/apps/<id>/versions/<w>/files
```

### 8.2 Manifest (`manifest.json`, schemat `danaco-nexus.pl/schematy/nexus-release-manifest/1.json`, `additionalProperties: false`)

Pola (przykład pełny — część „Potok repozytoriów i wydań, budowa główna”, rozdział „Format artefaktu”): `schema`, `component`, `repository`, `layer`, `version`, `client_version`, `commit`, `kinds`, `built_at`, `source` {`ref`, `pull_request` (zawsze `null`), `preview`}, `artifact` {`file`, `sha256`, `size`}, `files_manifest_sha256`, `sbom` {`file`, `sha256`, `components`}, `runtime` {`python`, `node`}, `gate` {`report_sha256`, `tests` {`collected`, `deselected`, `executed`, `failed`, `full_run`}, `osv`, `trivy`, `gitleaks`}, `contracts` {`provides`, `requires`}, `migrations` [{`database`, `id`, `phase`, `sha256`}], `rollback_floor`, `smoke` {`ready`, `login`, `public_probes`, `legacy_health`}, `web` {`accessibility_paths`}, `inputs`, `content_only`, `packages`, `consumes`, `registry_files` {`app_manifest`, `extension_points`, `extensions`}.

Ujednolicenie nazw pól próby dymnej: w `nexus-release.toml [smoke]` i w manifeście obowiązują `ready`, `login`, `public_probes` (+ `legacy_health` tylko dla Nexus 1.0). Pole `health` / `probes` w przykładzie manifestu części „Potok repozytoriów i wydań, budowa główna”, rozdział „Format artefaktu” jest wariantem do zamiany (rozdział „Stan ujednolicenia plików”, pozycja „pola dymu w manifeście”); w zdarzeniu `platform.release.staged` pola `smoke` to `ready`, `login`, `public_probes` z wartościami `ok`/`failed`/`null`.

### 8.3 Przyjęcie (`nexus-wydania przyjmij --wszystkie`)

| Krok | Działanie | Odmowa, gdy |
|---|---|---|
| 1 | walidacja schematu manifestu; para `component`–`repository` w `repozytorium/wydania/config/repositories.toml`; `layer` zgodny | pole spoza schematu; nieznane repozytorium |
| 2 | `source.ref == "refs/heads/main"`, `source.pull_request == null`; `git merge-base --is-ancestor <commit> main` w `<element>/kod` | inna gałąź; PR w manifeście; commit spoza `main` repozytorium wewnętrznego aplikacji |
| 3 | raport kontroli jakości w przesyłce | raport spoza `main` albo z budowy lokalnej; kontrola z wynikiem ≠ `ok` |
| 4 | przeliczenie sum archiwum i `SHA256SUMS`; `preview`; rozmiar; `gate.tests` | inna suma; `preview == true`; > 2 GB (`one` > 4 GB); `full_run != true` lub `executed != collected − deselected` |
| 5 | rozpakowanie do `wersje/<w>.tmp/pliki/`, `MANIFEST.sha256`, porównanie z `files_manifest_sha256`; `.venv` z blokady z `--require-hashes` + `zgodnosc-blokady.py` | niezgodność |
| 6 | `cosign sign-blob --key <katalog sekretów>/release-signing.key --bundle manifest.json.bundle manifest.json` | — |
| 7 | `sudo -n danaco-nexus-rejestr-utrwal <id> <w>`: dowiązania twarde do plików poprzedniej wersji o tej samej sumie (`rsync --link-dest`), `chown -R root:root`, `chmod -R a-w`, `rename(2)` `<w>.tmp` — `<w>` | wolne miejsce na `/danaco` < 20 GB |
| 8 | pakiety: kontrola 29 po stronie serwera, `pnpm publish … --tag next`, koło do indeksu PEP 503 | ten sam numer wersji z inną treścią |
| 9 | `platform.release.accepted` w `dziennik/zdarzenia.jsonl`, wpis `przyjecie` w `operacje.jsonl`, przesyłka do kosza | — |

Odmowa: `platform.release.rejected` (`component`, `run_id`, `reason`), wpis `odmowa`, e-mail na alias `root`, przesyłka do kosza.

---

## 9. Przedsionek repozytorium i promocja do produkcji wewnętrznej

### 9.1 Przedsionek repozytorium (`nexus-wydania przedsionek <id> [<wersja>]`)

| Element | Ustalenie |
|---|---|
| Adres | `https://<id>.przedsionek.danaco-nexus.pl` za hasłem serwera Caddy (`<katalog konfiguracji serwera>/przedsionek-haslo`); rekord wieloznaczny `*.przedsionek.danaco-nexus.pl` A/AAAA i certyfikat HTTP-01 na nazwę (sprawa właściciela „DNS i certyfikaty `*.przedsionek.danaco-nexus.pl`”) |
| Środowisko | `przedsionek`: jednostki `danaco-nexus-<id>[-<rola>]-przedsionek.service`, konto `nexus-<id>-przedsionek` (UID 1300+n), baza `nexus_<id>_przedsionek` (klaster 5434), Valkey `przedsionek:<id>:*`, porty `9205 + 10·n` (HTTP) i `9206 + 10·n` (wewnętrzny); jednostki zatrzymywane po 24 h bez przestawienia |
| Zależności | pozostałe składniki z przedsionka ekosystemu (`test`), który stoi na ostatnim zielonym zamku; wyjątek `nexus-identity` — własny wystawca `identity.przedsionek.danaco-nexus.pl` |
| Dane | syntetyczne (`nexus-platform/dane-testowe` + `[fixtures]`) ładowane na wyczyszczoną bazę przy każdym wdrożeniu; konta testowe `dym-<id>@test.danaco-nexus.pl` z planem `premium` i drugie z planem `free`; hasła w `dym-konto-*.env` (0600) — jedyne pliki środowisk czytelne dla `nexus-potok` |
| Kolejność | blokada `potok/robocze/blokady/przedsionek/<id>.blokada` (limit oczekiwania 900 s) — `cosign verify-blob` i `sha256sum -c MANIFEST.sha256` — kanał `przedsionek` — wersja — `sudo -n nexus-platform uslugi migruj <id> --srodowisko przedsionek --wersja <w> --faza expand` — `sudo -n nexus-platform uslugi przelacz <id> --srodowisko przedsionek --wersja <w>` — test dymny — `platform.release.staged`; kod ≠ 0 z `migruj`/`przelacz` — kanał wraca na poprzednią wersję |
| Test dymny | (1) `nexus-platform uslugi port <id> --srodowisko przedsionek --wewnetrzny` — port `P`; `GET http://127.0.0.1:P/health/live` i `GET …<smoke.ready>` — 200 w 60 s, bez tokenu i bez nagłówków proxy; (2) `smoke.public_probes` przez Caddy — 200; (3) logowanie: kod autoryzacji z PKCE klientem `nexus-potok-dym` (publiczny, `redirect_uri` na pętli zwrotnej, RFC 8252) — token `aud = nexus-<id>` — `GET /api/<id>/v1/me` — 200 z `sub` konta; brak pliku konta = błąd; (4) dla `web`: strona wejściowa 200 i skan `axe` jednej ścieżki |
| Obserwacja | 30 min: co 60 s `smoke.ready` i odsetek 5xx z dziennika serwera Caddy dla hosta; próg: 0 błędów gotowości, 5xx < 1% przy ≥ 20 żądaniach; wynik `potok/robocze/<id>/<w>/obserwacja.json`. Składnik wyłącznie `package`: zamiast środowiska próba instalacji i budowa konsumentów (`pakiet proba <id>`) |
| Porażka | środowisko zostaje na wersji wadliwej do obejrzenia; kanał `wewnetrzna` bez zmian |

### 9.2 Promocja (`nexus-wydania promuj <id>`)

Uruchamiana automatycznie po obserwacji (ręcznie `--teraz` tylko z wpisem `pilne` w dzienniku). Pod blokadą `przedsionek/<id>.blokada` przez cały przebieg.

| Warunek | Kontrola |
|---|---|
| wersja stoi w przedsionku | `readlink -f rejestr/skladniki/<id>/kanaly/przedsionek` = `…/wersje/<w>` i `readlink -f aplikacja/srodowiska/przedsionek/<id>/biezaca` = `…/wersje/<w>/pliki` |
| dym zielony z logowaniem | `platform.release.staged` dla `<w>`: `smoke.ready == "ok"`, `smoke.login == "ok"`, każdy `public_probes` = `ok` |
| obserwacja | `obserwacja.json`: `minutes >= 30`, `health_failures == 0`, `error_rate < 0.01` |
| integralność | `cosign verify-blob`, `sha256sum -c SHA256SUMS`, `sha256sum -c MANIFEST.sha256` |
| pochodzenie z `main` | ponowne sprawdzenie, że commit należy do `main` repozytorium wewnętrznego |
| kontrakty | `requires` kandydata spełnione przez `provides` wersji `wewnetrzna` pozostałych i odwrotnie |
| pakiety | każdy `consumes` w `wydane.jsonl` z tą sumą i `withdrawn == false` |

Skutek: `kanaly/wewnetrzna` — `<w>` (poprzednia do `wewnetrzna-poprzednie/1`); `npm dist-tag add <pakiet>@<wersja> latest`; wiersz w `wydane.jsonl`; `platform.release.promoted`; tag `wydanie-<w>` w repozytorium wewnętrznym aplikacji; `nexus-wydania ekosystem aktualizuj <id> <w>` zmienia wpis aplikacji w zamku ekosystemu (`materialy/potok/wydania/ecosystem/`).

---

## 10. Budowa główna, przedsionek ekosystemu, produkcja publiczna

### 10.1 `components.lock.json`

Zamek ekosystemu w `materialy/potok/wydania/ecosystem/` (poza gitem), zmieniany wyłącznie przez potok; wpisy dotyczą aplikacji (`docs/architecture/overview.md`, rozstrzygnięcie wiążące „Wydanie całej aplikacji”, pkt 6); schemat `danaco-nexus.pl/schematy/components-lock/1.json`. Na składnik: `repository`, `version`, `commit`, `artifact_sha256`, `manifest_sha256`, `migrations_required`, `contracts` {`provides`, `requires`}, `rollback_floor`, `start_order`, `packages`, `consumes`, opcjonalnie `transitional`. Na całość: `ecosystem` {`previous`, `public_url`, `staging_url`}, `package_constraints.same_major`, `registry` {`apps_sha256`, `extensions_sha256`, `urls`}, `compatibility` {`checked_at`, `unsatisfied`, `package_mismatches`, `media_core`}. Przykład pełny: część „Potok repozytoriów i wydań, budowa główna”, rozdział „`components.lock.json`”.

`start_order`: `platform` 5, `identity` 10, `billing` 20, `design` 30, aplikacje Free i usługi Premium 50, `home` 80, `website` 85, przejściowy Nexus 1.0 90; cofnięcie w odwrotnej kolejności.

Kolejność wejścia składników do zamka (plan wykonawczy `overview` (poza repozytorium), rozdział „Kolejność zależności”): Nexus 1.0 (przejściowo) — `identity` — `billing` — `design` — `home` — `website` — `mail`, `cloud`, `one` — `chat`, `calendar`, `contacts`, `wallet`, `photos`, `password` — `search` — `agent`, `memory`, `builder`, `agents`, `video`, `audio`, `studio`, `ai`, `workspace`.

### 10.2 `nexus-wydania ekosystem sprawdz` (aktualizacja zamka i promocja do `wewnetrzna`)

| Reguła | Wynik przy naruszeniu |
|---|---|
| każdy `requires` spełniony przez dokładnie jeden `provides` (SemVer) | wpis w `unsatisfied`, kod 1 |
| `oasdiff breaking` między wersją z bieżącego zamka a kandydatem; zmiana łamiąca dopuszczalna tylko przy podniesionej wersji głównej i nowym zakresie u wszystkich konsumentów | kod 1 |
| każdy `consumes` w `wydane.jsonl` z sumą i `withdrawn == false`; pakiety z `same_major` w jednej wersji głównej; składnik `layer ≠ premium` nie konsumuje pakietu z `free-bez-ai.json` | wpis w `package_mismatches`, kod 1 |
| **zgodność `nexus-media-core` (pozycja „zgodność `nexus-media-core`” w rozdziale „Stan ujednolicenia plików”; `docs/architecture/video.md`, zgłoszenie „Zależność `nexus-audio` od artefaktu `nexus-video`” i decyzja „Schemat `media` ma jedną definicję”)**: wersja pakietu `nexus-media-core` w `consumes` składników `video` i `audio` identyczna; `media_schema_required` w manifeście `audio` ≤ `media_schema_head` w manifeście `video` | wpis `media_core` w `compatibility`, kod 1 |

### 10.3 Składanie (`nexus-wydania ekosystem zloz`, uruchamiane przez potok po aktualizacji zamka)

1. Dla każdego składnika: wersja istnieje w rejestrze, sumy i podpis zgodne, wersja jest lub była w kanale `wewnetrzna` (dowód: `platform.release.promoted` tej wersji w dzienniku), `ekosystem sprawdz` zielony, warunek `website-cennik-zgodny` (`inputs.cennik.sha256` witryny = suma `pliki/catalog/cennik.json` wersji `billing` z zamka).
2. Lista (składnik, wersja, `start_order`) dla `uslugi przelacz`.
3. Kontrola adresów wejścia z `app.manifest.json` wobec tras rejestru składników; brak kolizji tras.
4. `registry/apps.preview.json` i `registry/apps.production.json` (`ekosystem rejestr aplikacje`): wpisy `available` ze składników zamka, `planned` z przykładu w `nexus-platform/contracts/`, adresy z plików adresów etapów `registry/urls.{preview,production}.json`, walidacja schematem i regułami (jeden `kind: home`, `kind: premium` — `layer: premium`, `required_scope` według rozstrzygnięcia wiążącego „Tokeny”, ikona w `@nexus/design-icons` z zamka, nazwa produktu ze słownika zlecenia).
5. `registry/extensions.json` (`ekosystem rejestr rozszerzenia`): punkty z `extensions/premium.json`, działania z `extensions.json` usług Premium; działanie tylko z warstwy 3, `requires.plan == "premium"`, `action.path` pod `/api/<service>/v1/`; hosty i trasy działań trafiają do danych scenariusza E2E „Free bez AI”.
6. Migawki Caddy: `nexus-platform caddy renderuj --srodowisko test|produkcja --zamek <zamek> --do <we>/caddy/<srod>/` z wersji `platform` z zamka; `caddy validate` i `caddy adapt`.
7. Wynik: `rejestr/ekosystem/wersje/<we>.tmp/` (zamek z podpisem, rejestry, migawki); utrwalenie dopiero po przedsionku ekosystemu (raporty E2E i obserwacji podpisane razem z zamkiem).

### 10.4 Przedsionek ekosystemu (`nexus-wydania ekosystem test <we>`)

| Krok | Działanie | Kryterium |
|---|---|---|
| 1 | blokada `potok/robocze/blokady/test.blokada` | wzięta w 900 s |
| 2 | `uslugi migruj <id> --srodowisko test --faza expand` w kolejności `start_order` | kod 0 każdej migracji |
| 3 | `uslugi przelacz <id> --srodowisko test --wersja <w> --zamek …/<we>.tmp/components.lock.json` dla składników ze zmianą (najpierw `platform`), `caddy wdroz --z …/<we>.tmp/caddy/test/`, kanał `ekosystem/kanaly/test` — `<we>` | kod 0; `readlink -f aplikacja/srodowiska/test/<id>/biezaca` = wersja z zamka |
| 4 | dym każdego składnika: `smoke.ready` na porcie `9207 + 10·n`, `public_probes` przez `test.danaco-nexus.pl` (przy poddomenach `<id>.test.danaco-nexus.pl`), logowanie kontem testowym ekosystemu | 100% |
| 10 | E2E przekrojowe `repozytorium/testy-e2e/` (Playwright bez okna): rejestracja Free — panel startowy — każda aplikacja Free bez ponownego logowania; konto Free nie widzi punktów rozszerzeń i dostaje 402 `wymagany-premium` z API Premium; 0 żądań przeglądarki konta Free do hostów i tras warstwy 3; przełącznik pokazuje dokładnie wpisy `available`; konto Premium otwiera Agenta Nexus; zmiana hasła unieważnia sesje wszędzie (`identity.credentials.changed`); usunięcie konta — `identity.account.deleted` — potwierdzenia `receipts/{skladnik}` — `identity.account.purged`; izolacja kont (uogólniony `dym-izolacji.py`); wylogowanie globalne | `collected == passed`, ≥ 8 scenariuszy |
| 6 | kontrakty: Schemathesis wobec `openapi/openapi.json` dostawcy, oczekiwania konsumentów, zdarzenia (walidacja schematów, idempotencja po `id`) | 0 niezgodności |
| 7 | dostępność i Lighthouse panelu Nexus Home i witryny | progi kontroli 21–22 |
| 8 | obserwacja 30 min: `smoke.ready` wszystkich składników, `nexus-doctor --srodowisko test`, 5xx serwera Caddy dla `test.danaco-nexus.pl`, przyrost wpisów `journalctl -u 'danaco-nexus-*-test.service' -p err` ≤ progu z `obserwacja.toml` wersji ekosystemu (`docs/architecture/overview.md`, rozstrzygnięcie wiążące „Nazwy w kodzie i układ wnętrza repozytoriów”, pkt 5; domyślnie 0) | `health_failures == 0`, `error_rate < 0.01` |
| 9 | `e2e-raport.json`, `obserwacja.json` do `<we>.tmp`, `danaco-nexus-rejestr-utrwal --ekosystem <we>`, `platform.ecosystem.staged` | wersja utrwalona, `cosign verify-blob` zamka — 0 |

Porażka kroków 3–8: przedsionek ekosystemu zostaje do obejrzenia, `platform.ecosystem.staged` z wynikami negatywnymi, wersja `<we>.tmp` do kosza po 7 dniach.

### 10.5 Produkcja publiczna (`nexus-wydania ekosystem promuj`)

Warunki: kanał `test` = utrwalona `<we>`; `e2e.passed == e2e.collected`; obserwacja zielona; aplikacje zamka z `main` po zielonej kontroli jakości; podpisy wszystkich składników i ekosystemu; język witryny `sprawdzony`; `website-cennik-zgodny`; sumy `registry/*.json` = `registry.*_sha256` zamka; **akceptacja treści witryny**: gdy wersja `website` różni się od wersji w zamku produkcji i różnica nie jest wyłącznie treścią z eksportu (`content_only` liczone przez potok przy promocji z `MANIFEST.sha256` obu wersji), wymagany plik `rejestr/skladniki/website/akceptacje/<wersja>.json` z sumą `kontrola/porownanie/mapa-pokrycia.csv` tej wersji (zapis: `nexus-wydania akceptacja website <wersja> --cytat "<decyzja właściciela>"`, konto `admin`). Warunek akceptacji nie ma obejścia flagą; pierwsze przełączenie domeny zawsze wymaga akceptacji (pamięć właściciela „Podmiana strony wymaga zgodności treści”, „Rozdział witryny tylko 1:1”).

Kolejność: blokada `produkcja.blokada` na cały przebieg — migracje `expand` na `nexus_<id>` (5436) — `uslugi przelacz … --srodowisko produkcja --zamek …/<we>/components.lock.json` w kolejności `start_order` z dymem składnika — `caddy wdroz --z …/<we>/caddy/produkcja/` — dym całości z logowaniem kontem testowym produkcji — kanał `ekosystem/kanaly/produkcja` — `<we>` — `platform.ecosystem.promoted`. Porażka dowolnego kroku po pierwszym przełączeniu — cofnięcie całości pod tą samą blokadą (deskryptor dziedziczony), e-mail na `root`, kod 1.

---

## 11. Cofnięcie i migracje baz

### 11.1 Cofnięcie

| Rodzaj | Polecenie | Mechanizm | Ograniczenie | Zdarzenie |
|---|---|---|---|---|
| całość produkcji | `nexus-wydania ekosystem cofnij [N]` (także automatycznie) | zamek z `produkcja-poprzednie/N`; `uslugi przelacz` w odwrotnej kolejności `start_order` tylko dla różniących się składników; `caddy wdroz` z migawki docelowej; kanał `produkcja` — wersja docelowa | wersja docelowa każdego składnika ≥ jego `rollback_floor` w bieżącej wersji | `platform.ecosystem.rolled_back` (`from`, `to`, `reason` ∈ {`smoke_test_failed`, `observation_failed`, `operator`}, `initiator`) |
| jeden składnik | `nexus-wydania ekosystem cofnij --skladnik <id> [--do <w>]` | nowa wersja ekosystemu = bieżący zamek z jedną zmianą, złożona i utrwalona jak w rozdziale „Składanie”; `uslugi przelacz <id> --srodowisko produkcja` + dym | `rollback_floor`, kontrakty, `same_major` | `platform.component.rolled_back` (`component`, `from`, `to`, `ecosystem_version`, `reason`) |
| przedsionek repozytorium | `nexus-wydania przedsionek <id> <w>` | kanał `przedsionek` + `uslugi przelacz --srodowisko przedsionek` | — | wpis `cofniecie`; `platform.release.staged` po dymie |
| kanał `wewnetrzna` | `nexus-wydania wewnetrzna cofnij <id> [N]` | kanał — `wewnetrzna-poprzednie/N`; `latest` pakietów na wersję docelową, `npm deprecate`, `data-yanked`, `withdrawn: true` w `wydane.jsonl` | nie zmienia produkcji publicznej | wpis `cofniecie` (zdarzenie `platform.component.rolled_back` z `ecosystem_version: null`, `docs/architecture/platform.md`, decyzja „Cofnięcie kanału `wewnetrzna` ogłasza `platform.component.rolled_back` z `ecosystem_version: null`”) |

Cofnięcie nie jest wydaniem i nie wymaga nowej kontroli jakości przed wykonaniem; potok przywraca zamek ekosystemu do stanu produkcji. Bazy, dane i konfiguracja nie są cofane — dlatego model migracji niżej jest warunkiem cofnięcia w sekundach. Cofnięcie mierzone: od wywołania do zielonego dymu całości ≤ 60 s dla jednego składnika (próg w kryterium kroku „Promocja publiczna i cofnięcie”).

### 11.2 Migracje baz

| Faza | Kiedy | Kto uruchamia | Wymóg |
|---|---|---|---|
| `expand` | w każdej wersji, przed przełączeniem kodu w każdym środowisku | `uslugi migruj … --faza expand` (jednostka `danaco-nexus-<id>-migracje[-przedsionek\|-test].service`, rola `nexus_<id>_migrator`) | tylko dodające: nowa tabela; kolumna z `DEFAULT` lub bez `NOT NULL`; indeks `CONCURRENTLY`; test N−1 (kontrola 20) |
| `data` | po promocji publicznej kodu piszącego w oba miejsca | `nexus-wydania migruj <id> --srodowisko produkcja --faza data` | idempotentna, wsadami, postęp w tabeli migracji składnika |
| `contract` | ≥ 7 dni po `expand` i gdy żadna wersja w `produkcja-poprzednie/1…5` ani `wewnetrzna-poprzednie/1…5` nie czyta usuwanych obiektów | potok po promocji publicznej | manifest z `contract` ma `rollback_floor`; potok skraca listy poprzednich do wersji ≥ `rollback_floor` i zapisuje to w dzienniku; operacja nieodwracalna — wymaga wpisu w rejestrze decyzji wydania |

Narzędzie migracji deklaruje składnik w `nexus-release.toml [migrations] command` (na przykład `alembic upgrade head`). Alembic jest nową zależnością dla repozytoriów wydzielanych z Nexus 1.0 (dziś zasada „tylko dodające” sprawdzana testem `test_schemat_dodajacy.py`, bez narzędzia migracji) — potwierdzenie przez `platforma` w kroku „Wspólna kontrola jakości” (wpis w `wersje-narzedzi.toml`).

---

## 12. Środowiska i sekrety

### 12.1 Środowiska

| Środowisko | Identyfikator | Adres | Wersja z | Jednostki / konto / baza | Porty (`n` z rozdziału „Lista (rejestr `repozytorium/wydania/config/repositories.toml`)”) | Dane |
|---|---|---|---|---|---|---|
| dev | — | stanowisko dewelopera lub kopia robocza na serwerze | gałąź robocza | lokalne; dostęp do pakietów tunelem `ssh -L 4873:<adres rejestru npm> -L 4874:<adres prywatnego indeksu pakietów> Nexus 1.0 | dowolne poza 8930–8999, 9180, 9200–9499 | syntetyczne |
| kontrola jakości | — | serwer (konto `danaco-nexus-ci`) | gałąź kroku / `main` | klaster 5435, baza na proces xdist | — | syntetyczne, tworzone i usuwane w przebiegu |
| przedsionek repozytorium | `przedsionek` | `<id>.przedsionek.danaco-nexus.pl` | `rejestr/skladniki/<id>/kanaly/przedsionek` | `…-przedsionek.service` / `nexus-<id>-przedsionek` / `nexus_<id>_przedsionek` (5434) | `9205/9206 + 10·n`; dodatkowe z puli 9460–9499 | syntetyczne + konta testowe |
| produkcja wewnętrzna | (kanał) | — | `rejestr/skladniki/<id>/kanaly/wewnetrzna` | — | — | — |
| przedsionek ekosystemu | `test` | `test.danaco-nexus.pl` (przy poddomenach `<id>.test.danaco-nexus.pl`) | zamek `rejestr/ekosystem/kanaly/test` | `…-test.service` / `nexus-<id>-test` / `nexus_<id>_test` (5434) | `9207/9208 + 10·n`; dodatkowe z puli 9460–9499 | syntetyczne + konta testowe ekosystemu |
| produkcja publiczna | `produkcja` | `danaco-nexus.pl` i poddomeny (decyzja właściciela „Adresy aplikacji: poddomeny czy ścieżki”) | zamek `rejestr/ekosystem/kanaly/produkcja` | `danaco-nexus-<id>[-<rola>].service` / `nexus-<id>` / `nexus_<id>` (5436) | `9200/9201 + 10·n`, dodatkowe `+2`, `+3` | klientów |

Potok zna wyłącznie trzy identyfikatory `--srodowisko` i nazwy kanałów; nazwy jednostek, kont, baz i portów dostaje z poleceń `nexus-platform uslugi port|przelacz|migruj`, które czytają `nexus-platform/uslugi/skladniki.json`. Zakres 8930–8999 i port 9180 są zajęte (Nexus AI, Nexus One 8960/8970, diagnostyka) i nie są przydzielane.

### 12.2 Konta systemowe potoku

| Konto | Rola | `sudo -n` |
|---|---|---|
| `nexus-ci` | kontrola jakości gałęzi kroku | brak |
| `nexus-wydania` | budowa artefaktu i budowa główna | brak |
| `nexus-build` | budowa Chromium | brak |
| `nexus-potok` | przyjęcie, przedsionki, promocje, cofnięcia | wyłącznie `danaco-nexus-rejestr-utrwal`, `danaco-nexus-rejestr-usun`, `nexus-platform uslugi przelacz`, `nexus-platform uslugi migruj`, `nexus-platform caddy wdroz` |

### 12.3 Sekrety

| Sekret | Miejsce (prawa) | Kto czyta | Rotacja i zasada |
|---|---|---|---|
| sekrety środowisk (bazy, Stripe, OIDC, SMTP, Valkey, Qdrant) | `aplikacja/srodowiska/<srod>/<id>/sekrety/` (0700 root, pliki 0600, `LoadCredential`) | usługi środowiska | nigdy w artefakcie i w kontroli jakości; w repozytorium tylko `*.env.example`; `nexus-potok` bez dostępu; rotacja — runbook rozstrzygnięcia „Wsparcie i eksploatacja” |
| klucz podpisu rejestru | `<katalog sekretów>/release-signing.key` (0600 `nexus-potok`) | `przyjmij` | co 12 miesięcy; okres dwóch kluczy publicznych w `rejestr/klucze/` |
| poświadczenie GitHub (zapis) | `gh auth` konta wykonującego scalenie kroku | `repozytorium/wydania/budowa/wyslij-element.sh` (wypchnięcie `main` `repozytorium danaco-nexus-2.0`) | nigdy w kontroli jakości ani w artefakcie |
| konta testowe dymu i E2E | `dym-konto-*.env` środowiska (0600) | dym, E2E | hasło nie trafia do argumentów procesów ani dzienników |
| klucze podpisu klientów (Authenticode, Android, rozszerzenie) | `<katalog konfiguracji serwera>/nexus-home/runners/release-secrets/` (0700 `nexus-wydania`) | budowa artefaktu klienta | tylko z `main`; brak klucza = klient pominięty z powodem |
| publikacja w Verdaccio | `potok/sekrety/verdaccio.npmrc` (0600) | `przyjmij`, `promuj`, `wewnetrzna cofnij` | kontrola jakości nie ma poświadczenia; `unpublish` nieprzyznany nikomu |
| sekrety GitHuba (`secrets.*`) | — | — | brak; GitHub służy wyłącznie jako zdalne repozytorium |

Obecność sekretów sprawdza `nexus-doctor` bez odczytu wartości (`test -s`, prawa, właściciel).

---

## 13. Interfejsy i model danych

### 13.1 Polecenia `nexus-wydania`

| Polecenie | Wynik / kod |
|---|---|
| `kontrola [--profil …] [--pelna] [--lokalnie]`, `kontrola free-bez-ai` | `raport-kontroli.json`; 0/1 |
| `artefakt zbuduj` | `artefakt.tar.zst`, `pakiety/`, `manifest.json`, `sbom.cdx.json`, `SHA256SUMS` |
| `przyjmij --wszystkie \| <katalog>` | wersja w rejestrze; `platform.release.accepted` / `rejected` |
| `przedsionek <id> [<w>]` | kanał i środowisko `przedsionek`; `platform.release.staged` |
| `promuj <id> [--teraz]` | kanał `wewnetrzna`; `platform.release.promoted`; aktualizacja zamka ekosystemu |
| `wewnetrzna cofnij <id> [N]` | kanał — poprzednia; wycofanie pakietów |
| `pakiet sprawdz-wersje \| indeksuj \| proba <id> \| aktualizuj <nazwa> <wersja>` | kontrola 29 / indeks PEP 503 / próba konsumentów / gałąź `aktualizacja/<nazwa>` w repozytoriach konsumentów |
| `ekosystem sprawdz [<zamek>] \| aktualizuj <id> <w> \| zloz \| rejestr aplikacje\|rozszerzenia \| test <we> \| promuj [--pilne] \| cofnij [N] \| cofnij --skladnik <id> [--do <w>]` | rozdziały „Budowa główna, przedsionek ekosystemu, produkcja publiczna” i „Cofnięcie i migracje baz” |
| `akceptacja website <wersja> --cytat <tekst>` | `rejestr/skladniki/website/akceptacje/<wersja>.json` |
| `migruj <id> --srodowisko <s> --faza expand\|data\|contract` | wywołanie `uslugi migruj`; wpis `migracja` |
| `wersje [--json]` | co gdzie stoi (następca `wersje.sh`) |
| `sprzataj [--wykonaj]` | retencja; usunięcie przez kosz (`danaco-nexus-rejestr-usun`) |
| `repozytorium zaloz <id> \| sprawdz \| aktualizuj-szablon` | repozytorium lokalne / dryf / aktualizacja szablonu w repozytoriach wewnętrznych aplikacji |

Kody wyjścia: 0 sukces, 1 odmowa lub porażka z powodem w `operacje.jsonl`, 2 błąd użycia, 3 blokada niewzięta w limicie.

### 13.2 Zdarzenia `platform.*` (katalog `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”; koperta — załącznik „Koperta zdarzeń i publikacja”)

Koperta: `id` (UUIDv7), `type`, `source` = `nexus-platform/potok` (dla wywołań API operatora `nexus-platform/api`), `subject` = `null`, `time`, `data_version` = 1, `request_id` (`null` dla przebiegów potoku), `data`. Schematy: `nexus-platform/contracts/zdarzenia/<type>.v1.json`. Do czasu szyny (rozstrzygnięcie „Wspólne dane i synchronizacja”) zdarzenia trafiają do `rejestr/dziennik/zdarzenia.jsonl`; po uruchomieniu szyny — dodatkowo przez `event_outbox` usługi `nexus-platform` do strumienia `nexus:events:platform`.

| `type` | `data` | Odbiorcy |
|---|---|---|
| `platform.release.accepted` | `component`, `version`, `commit`, `pull_request`, `artifact_sha256` | `platforma` (panel), rozstrzygnięcie „Obserwowalność ekosystemu Nexus” |
| `platform.release.rejected` | `component`, `run_id`, `reason` | `platforma`, rozstrzygnięcie „Obserwowalność ekosystemu Nexus” |
| `platform.release.staged` | `component`, `version`, `smoke` {`ready`, `login`, `public_probes`}, `url` | `platforma`, `one` (kanał `dev`) |
| `platform.release.promoted` | `component`, `version`, `previous`, `observation_minutes` | potok (aktualizacja zamka), `platforma`, `one` (kanał `beta`), rozstrzygnięcie „Obserwowalność ekosystemu Nexus” |
| `platform.ecosystem.staged` | `ecosystem_version`, `changed_components`, `e2e` {`collected`, `passed`}, `contracts` | `platforma`, `witryna`, `one`, rozstrzygnięcie „Obserwowalność ekosystemu Nexus” |
| `platform.ecosystem.promoted` | `ecosystem_version`, `previous`, `changed_components`, `migrations_applied` | `platforma`, `witryna`, `one` (kanał `stable`), rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”, rozstrzygnięcie „Obserwowalność ekosystemu Nexus” |
| `platform.ecosystem.rolled_back` | `from`, `to`, `reason`, `initiator` | `platforma`, `home`, rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”, rozstrzygnięcie „Obserwowalność ekosystemu Nexus” |
| `platform.component.rolled_back` | `component`, `from`, `to`, `ecosystem_version`, `reason` | `platforma`, `home`, rozstrzygnięcie „Obserwowalność ekosystemu Nexus” |

Fakty bez typu zdarzenia — wyłącznie wiersze `rejestr/dziennik/operacje.jsonl` z polem `rodzaj` ∈ {`przyjecie`, `odmowa`, `dym`, `obserwacja`, `migracja`, `akceptacja`, `cofniecie`, `pilne`}.

### 13.3 API dla panelu operatora (`nexus-platform`, port 9220, `/api/platform/v1/`, zakres `nexus.platform.operate`, rola z RBAC)

| Metoda i trasa | Opis | Błędy (RFC 9457) |
|---|---|---|
| `GET /api/platform/v1/components` | składniki z wersjami w kanałach `przedsionek`, `wewnetrzna`, w zamkach `test` i `produkcja`, dowiązania środowisk | `wymagane-logowanie` 401, `brak-uprawnien` 403 |
| `GET /api/platform/v1/components/{id}/versions` | wersje składnika (manifest bez sum plików) | jak wyżej; 404 |
| `GET /api/platform/v1/ecosystem/versions` | wersje ekosystemu, kanały, wyniki E2E i obserwacji | jak wyżej |
| `GET /api/platform/v1/events?since=<RFC 3339>` | zdarzenia i operacje potoku | jak wyżej |
| `POST /api/platform/v1/ecosystem/rollback` | `{"to": "<we>"}` albo `{"component": "<id>", "to": "<w>"}`; wymaga `Idempotency-Key` i `amr` z MFA | `konflikt` 409 (blokada zajęta), 422 (naruszenie `rollback_floor` lub kontraktów) |

Zakres `nexus.platform.operate` stosuje wzór rozstrzygnięcia wiążącego „Tokeny” (`nexus.<id>.<czynność>`); zapis `nexus.platform` w części „Potok repozytoriów i wydań, budowa główna”, rozdział „API dla panelu operatora” jest wariantem do zamiany (rozdział „Stan ujednolicenia plików”, pozycja „zakresy panelu”).

### 13.4 Model danych potoku (pliki rejestru — źródło prawdy, bez bazy)

| Obiekt | Plik | Klucz |
|---|---|---|
| wpis kontroli jakości i wydania | `repozytorium/wydania/config/repositories.toml` | `id` |
| wersja składnika | `rejestr/skladniki/<id>/wersje/<w>/manifest.json` | (`component`, `version`) |
| kanał składnika | dowiązania `kanaly/{przedsionek,wewnetrzna}` + `*-poprzednie/1…5` | (`component`, `kanal`) |
| wersja w środowisku | dowiązanie `aplikacja/srodowiska/<srod>/<id>/biezaca` | (`srodowisko`, `component`) |
| wersja ekosystemu | `rejestr/ekosystem/wersje/<we>/components.lock.json` | `ecosystem_version` |
| kanał ekosystemu | dowiązania `ekosystem/kanaly/{test,produkcja}` + `*-poprzednie/1…5` | `kanal` |
| pakiet wydany | wiersz `rejestr/pakiety/wydane.jsonl` (`ecosystem`, `name`, `version`, `integrity`/`sha256`, `component`, `component_version`, `layer`, `promoted_at`, `withdrawn`) | (`ecosystem`, `name`, `version`), ostatni wiersz rozstrzyga |
| akceptacja witryny | `rejestr/skladniki/website/akceptacje/<wersja>.json` (`skladnik`, `wersja`, `sha256_mapy_pokrycia`, `sha256_zestawienia`, `data`, `zapisal`, `decyzja_wlasciciela`) | `wersja` |
| zdarzenie / operacja | wiersze `dziennik/zdarzenia.jsonl` / `dziennik/operacje.jsonl` | `id` / (`time`, `rodzaj`) |

Retencja: zostaje każda wersja wskazana przez dowiązanie środowiska, kanał składnika z `*-poprzednie/1…5` albo zamek dowolnej wersji ekosystemu z kanałów `test`, `produkcja` i ich list poprzednich, oraz 5 najnowszych na składnik; resztę usuwa `sprzataj --wykonaj` przez kosz serwera. Pakiety nie są usuwane; wersje pakietów bez wpisu w `wydane.jsonl` po 30 dniach dostają `deprecate` i `data-yanked`. Retencja nie tworzy kopii — wersje w rejestrze są jedynym egzemplarzem artefaktu.

---

## 14. Stan ujednolicenia plików

Ustalenia tego rozwiązania są naniesione w `docs/architecture/platform.md` i plan wykonawczy `platform` (poza repozytorium) (2026-10-04):

| Nr | Sprawa | Wersja obowiązująca |
|---|---|---|
| Sprawa 1 | blokady kanałów | `<katalog potoku>/locks/przedsionek/<id>.blokada` (kanały `przedsionek` i `wewnetrzna` składnika), `…/blokady/test.blokada`, `…/blokady/produkcja.blokada` |
| R2 | pliki kontraktów | `openapi/openapi.json` (generowany z kodu) i `contracts/zdarzenia/<type>.v<data_version>.json` |
| Sprawa 3 | `source` zdarzeń potoku | `nexus-platform/potok` (koperta `nexus-<repo>/<proces>`) |
| Sprawa 4 | dzienniki przedsionka ekosystemu | `journalctl -u 'danaco-nexus-*-test.service'` (przyrostek `-test`) |
| R5 | pola dymu w manifeście | `smoke.ready`, `smoke.login`, `smoke.public_probes` (i `legacy_health`) |
| Sprawa 6 | przepływy CI repozytorium składowego | brak przepływów GitHub Actions; kontrola jakości `repozytorium/wydania/budowa/kontrola-kroku.sh` na serwerze, artefakt `nexus-wydania artefakt zbuduj` z `main` (decyzja „Kontrola jakości i budowa artefaktu bez przepływów GitHub Actions”) |
| Sprawa 7 | zakresy panelu | `nexus.platform` dla operatora z MFA i rolą w `operator_roles`, `nexus.platform.internal` dla usług |
| Sprawa 8 | środowiska | `test` = przedsionek ekosystemu (`-test`, `_test`, `+7/+8`), `przedsionek` = przedsionek repozytorium (`-przedsionek`, `_przedsionek`, `+5/+6`) |
| Sprawa 9 | zgodność `nexus-media-core` | reguła w `ekosystem sprawdz` (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, rozdział „Testy kontraktowe między składnikami”), pole `compatibility.media_core` w zamku; wykonanie w kroku „Rejestr aplikacji i rozszerzeń w budowie głównej” planu `platforma` (+0,5 osd, krok poza ścieżką krytyczną) |
| Sprawa 10 | liczba repozytoriów | 16 aplikacji z repozytoriami wewnętrznymi i jedno repozytorium GitHub `repozytorium danaco-nexus-2.0` (`docs/architecture/overview.md`, rozstrzygnięcia wiążące „Układ projektu i repozytoriów Nexus 2.0” i „Wydanie całej aplikacji”; decyzja „Repozytoriów jest 25” zastąpiona) |
| Sprawa 11 | jednostki systemd | renderuje `nexus-platform` z rejestru składników (krok „Miejsca dla aplikacji Free i usług Premium (19 składników)” planu `platforma`); repozytorium składnika deklaruje role procesów w `nexus-release.toml [processes]` |

## 15. Wpływ na aplikacje i usługi

| Repozytorium | Co musi dostarczyć do potoku | Szczególne ustalenia |
|---|---|---|
| `nexus-home` | `registry/urls.{preview,production}.json`; `app.manifest.json`, `extensions/premium.json` (punkt `home.dashboard.agent`); `[[packages]]` `@nexus/preferences-client` | aplikacja z częściami `strona`, `konta`, `plany-i-platnosci`, `panel-konta`, wydawana w całości (rozstrzygnięcie wiążące „Wydanie całej aplikacji”); zamek ekosystemu i `obserwacja.toml` leżą w `materialy/potok/wydania/ecosystem/`, E2E przekrojowe (≥ 8 scenariuszy) w `repozytorium/testy-e2e`; budowę ekosystemu wyzwala wyłącznie zmiana zamka |
| `nexus-identity` | klient OIDC `nexus-potok-dym` (publiczny, PKCE, `redirect_uri` loopback), konta testowe Free i Premium w każdym środowisku, kontrakty `identity.oidc`, `identity.api`, `events.identity` w SemVer; pakiety `nexus-identity-client`, `@nexus/identity-client` | w przedsionku repozytorium własny wystawca `identity.przedsionek.danaco-nexus.pl`; `start_order` 10 |
| `nexus-platform` | sam potok, szablon, `wersje-narzedzi.toml`, `contracts/` (schematy, `free-bez-ai.json`, katalog zdarzeń), `uslugi/skladniki.json`, `migrations/`; pakiety `nexus-api-contracts`, `@nexus/api-contracts` | przyjęcie, promocję i cofnięcie wykonuje wersja `nexus_wydania` z kanału `wewnetrzna` składnika `platform`, nie kandydat; kandydat sprawdzany na rejestrze próbnym (`DANACO_NEXUS_2_REJESTR_DIR`); `start_order` 5 |
| `nexus-billing` | `pliki/catalog/cennik.json` w artefakcie; kontrakt `billing.entitlements`; nadanie planu `premium` kontu testowemu bez Stripe (tryb testowy); pakiety `nexus-entitlements`, `nexus-billing-client` i odpowiedniki `@nexus/*` | Python 3.12 (nie 3.13); `billing` i `website` są częściami `nexus-home`, więc zmiana `cennik.json` wchodzi do jednego wydania aplikacji z witryną |
| `nexus-design` | pakiety `@nexus/design-*` (Verdaccio), zasoby statyczne `/zasoby/design/<wersja>/`, kontrakt `design.shell`, lista `placement`, ikony `icons/app/<id>.svg` | `same_major` dla `@nexus/design-shell` i `@nexus/design-tokens`; bez release-please (wersję pakietu podnosi krok) |
| `nexus-website` | `nexus-release.toml` z `inputs` (`cennik`, `rejestr-aplikacji`), `kontrola/porownanie/mapa-pokrycia.csv` w wersji, Lighthouse 1,00, LanguageTool | kod w `nexus-home/kod/strona` (bez zmiany nazwy `danaco-nexus-witryna`, krok „Porządek repozytorium” planu `witryna`); skrót 8 znaków; publikacja publiczna tylko z akceptacją treści |
| `nexus-mail` | import 6 repozytoriów `nexus-mail-*` do jednego zdalnego; profile node i rust; `client` dla aplikacji natywnych po decyzji rozstrzygnięcia „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” | Node 24 — 26.8.2 w planie `mail`; do tego czasu wyjątek `node.major = "24"` z terminem w `nexus-release.toml`; `release.yml` (release-please, GHCR) wygaszony; Stalwart nie jest budowany w potoku — wersja przypięta w `[inputs]` |
| `nexus-one` | budowa artefaktu na koncie `nexus-build` po budowie Chromium; rodzaj `client` z `client_version`; serwer aktualizacji (`update-server`) nasłuchuje `platform.release.staged` / `promoted` / `ecosystem.promoted` | artefakt do 4 GB; linia `nexus-one-1` wiążąca, `nexus-one-2/dist` i budowa Windows jako wkład do pakowania; budowa Windows na maszynie `danaco-srodowisko windows` (strefa środowisk) |
| `nexus-cloud`, `nexus-calendar`, `nexus-contacts` | kontrakty z oczekiwaniami wobec magazynów (`mail.jmap`, Nextcloud) | Nextcloud i Stalwart nie są budowane w potoku — ich wersje przypięte w `[inputs]` właściciela magazynu; zmiana wersji = krok w `nexus-cloud/kod` / `nexus-mail/kod` |
| aplikacje Free nowe (`photos`, `password`, `wallet`, `chat`, `search`) | szablon od pierwszego commita; `extensions/premium.json` | profil `free`; `nexus-password` — wydanie publiczne dopiero po raporcie zewnętrznego audytu kryptograficznego (warunek w `nexus-release.toml [publication] requires_report`, sprawdzany w `ekosystem promuj`) |
| `nexus-agent` | `extensions.json`; pakiety `@nexus/agent-*`, `@nexus/sse-client` (zakazane w Free automatycznie) | testy piaskownicy bwrap w kontroli jakości na koncie `nexus-ci` wymagają nieuprzywilejowanych przestrzeni nazw użytkownika dla tego konta (wymaganie do części „Usługi serwera, środowiska, panel operatora”, kontrola w kroku „Runnery własne GitHuba”); `DANACO_NEXUS_2_REQUIRE_SANDBOX=1` w kontroli jakości na `main` |
| `nexus-video`, `nexus-audio` | `nexus-video` publikuje `nexus-media-core` (Python `nexus_media`, npm `@nexus/media-timeline`); oba manifesty z `media_schema_head` / `media_schema_required` | reguła z rozdziału „`nexus-wydania ekosystem sprawdz` (aktualizacja zamka i promocja do `wewnetrzna`)” (pozycja „zgodność `nexus-media-core`”) |
| pozostałe Premium (`ai`, `memory`, `workspace`, `builder`, `studio`, `agents`) | `extensions.json`, `layer = "premium"` | `memory`: Qdrant przedsionków osobny; porty z plan wykonawczy `overview` (poza repozytorium), rozdział „Porty usług Premium” |
| Nexus 1.0 (monolit) | `nexus-wydania artefakt zbuduj` w trybie cienia, potem jedyny potok | `transitional: true`, `smoke.legacy_health = "/api/health"`; wychodzi z zamka po wygaszeniu monolitu (poza planem 2.0) |

---

## 16. Przejście z obecnego stanu bez przerwy wydań

| Nr | Co | Warunek wyjścia |
|---|---|---|
| Warunek 0 | naprawy audytu 06 w obecnym `deploy/wydania` (krok „Naprawy audytu 06” planu `platforma`): osobna baza na proces xdist, `DANACO_NEXUS_2_MIN_OBSERWACJA_MIN=30`, `dym-konto.env` wymagany, `sprawdz_ci`, blokada na cały przebieg, shellcheck wszystkich skryptów, Python 3.12 w CI, `gitleaks git`, osv dla 5 blokad | 3 kolejne przebiegi CI `main` `success`; `grep -c "logowanie pominięte"` dla promocji produkcji po wdrożeniu = 0 |
| Warunek 1 | `repozytorium/wydania` z potokiem i rejestrem (kroki od „Konfiguracja GitHuba na obecnym koncie i planie” do „Promocja publiczna i cofnięcie”, bez runnerów — krok „Runnery własne GitHuba” usunięty) na repozytorium próbnym | pierwszy składnik próbny w kanale `wewnetrzna`, budowa ekosystemu próbnego, cofnięcie przetestowane |
| Warunek 2 | cień: Nexus 1.0 buduje równolegle starym `zbuduj.sh` i nowym `nexus-wydania artefakt zbuduj` (krok „Cień Nexus 1.0”) | 5 kolejnych commitów: `MANIFEST.sha256` obu wersji równe (bez `WYDANIE-*` i `.venv`) |
| Warunek 3 | przełączenie: dowiązania monolitu `aplikacja/produkcja/biezaca` i `aplikacja/przedsionek/wersja` na `rejestr/skladniki<zasób serwera>/<w>/pliki` przez `uslugi przelacz … --monolit`; `zbuduj.sh`/`wypchnij.sh` zastąpione komunikatem (krok „Przełączenie Nexus 1.0”) | 2 wydania produkcyjne przez nowy potok; brak nowych wpisów w `aplikacja/wersje/` |
| Warunek 4 | witryna na wspólnym potoku (krok „Witryna (`nexus-website`) na nowym potoku”); `danaco-nexus-pl/wydania/*.sh` wygaszone | wersja witryny w rejestrze; promocja bez akceptacji — kod 1 |
| Warunek 5 | składniki wydzielane kolejno wchodzą do zamka (rozdział „`components.lock.json`”); każdy wydzielony moduł znika z monolitu w tym samym oknie migracji (migracja z Nexusa 1.0 — poza planem 2.0) | Nexus 1.0 poza zamkiem po wygaszeniu monolitu (poza planem 2.0) |

---

## 17. Kroki wdrożenia, kryteria i nakład

Nakład potoku jest liczony raz, w składniku `platforma` (plan wykonawczy `platform` (poza repozytorium), część „Potok repozytoriów i wydań”, kroki od „Naprawy audytu 06” do „Szybka pętla i standard kodu w szkielecie” = 82,5 osd, w tym 0,5 osd za regułę `nexus-media-core` (krok „Rejestr aplikacji i rozszerzeń w budowie głównej”), 2,5 osd za model wdrożeń Vercel (krok „Model wdrożeń Vercel”) i 1,5 osd za szybką pętlę i standard kodu (krok „Szybka pętla i standard kodu w szkielecie”) z pozycją „zgodność `nexus-media-core`” w kroku „Rejestr aplikacji i rozszerzeń w budowie głównej”; ujednolicenia z pozycji od „blokady kanałów” do „środowiska” mieszczą się w kroku „Szkielet repozytorium”). Kroki części „Usługi serwera, środowiska, panel operatora” (konta i runnery, rejestr pakietów, środowiska) — plan wykonawczy `platform` (poza repozytorium), ta część. Dni — harmonogram plan wykonawczy `overview` (poza repozytorium), wariant zalecany.

| Krok | Zakres | Zależy od | Kryterium ukończenia (maszynowe) | Osd | Dzień (wariant zalecany) |
|---|---|---|---|---|---|
| `platforma.W01` | naprawy audytu 06 w `deploy/wydania` (faza „naprawy audytu 06 w obecnym `deploy/wydania`”) | — | jak w tej fazie (6 błędów z tabeli 4.2 planu platformy, każdy z testem) | 4 | 0–4 |
| `platforma.W02` | konfiguracja GitHuba: sprawa „konto GitHub `DanacoGroup`”; GitHub wyłącznie jako zdalne repozytorium, bez przepływów | decyzja właściciela | przy planie z ochroną — `…/branches/main/protection` — 200; inaczej zapis decyzji „egzekucja tylko po stronie serwera” | 1 | 4–5 |
| `platforma.W03` | `nexus_wydania`: dowiązania, kanały, wersja, blokada (pozycja „blokady kanałów” w rozdziale „Stan ujednolicenia plików”), wersje, sprzątanie | szkielet `nexus-platform` (krok „Szkielet `nexus-platform`” planu `platforma`) | `pytest potok/` zielony; atomowość przestawienia; drugi proces przy zajętej blokadzie — kod 3 po limicie; cofnięcie dziedziczy blokadę; pokrycie ≥ 90% | 5 | 0–5 |
| `platforma.W04` | kontrola jakości (31 kontroli), `wersje-narzedzi.toml`, `free-bez-ai.json`, `oasdiff` jako program serwera | krok „Repozytorium `nexus-platform`, pakiet `nexus_wydania`” | repozytorium próbne z 11 celowymi błędami — 11/11 czerwone właściwą kontrolą; czyste — zielone; dokładnie jeden plik listy Free bez AI | 9 | 5–14 |
| `platforma.W05` | runnery GitHuba `nexus-ci`, `nexus-wydania`, `nexus-build` — **usunięty z planu** decyzją właściciela 06.10.2026 | część „Usługi serwera, środowiska, panel operatora” (sprawa 1) | — (krok usunięty) | 3 | 21,5–24,5 |
| `platforma.W06` | szablon, `repozytorium zaloz\|sprawdz`, `rejestr-repozytoriow.toml` (25 wpisów), bez przepływów GitHub Actions (pozycja „przepływy CI repozytorium składowego”), ujednolicenia z pozycji od „blokady kanałów” do „środowiska” | krok „Wspólna kontrola jakości” | `repozytorium zaloz proba` — pierwsza gałąź kroku zielona, `sprawdz` — 0; po ręcznej zmianie pliku zarządzanego szablonem (`lefthook.yml`) — 1; `rg -n 'kanaly/\.blokada\|openapi\.yaml\|\.schema\.json\|smoke\.health' nexus-platform/potok` — brak | 3 | 14–17 |
| `platforma.W07` | artefakt i przyjęcie: `artefakt zbuduj`, `przyjmij`, podpis, utrwalenie z `--link-dest` | krok „Runnery własne GitHuba”; kroki „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć” i „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki” części „Usługi serwera, środowiska, panel operatora” | commit spoza `main` repozytorium wewnętrznego — `platform.release.rejected`; `preview: true` — odmowa; zmieniony bajt — odmowa; `executed: 2, collected: 2598` — odmowa; poprawny — wersja z `pliki/` i metadanymi, `cosign verify-blob` — 0, `find <w> -perm /222` puste, plik niezmieniony ma `stat -c %h` ≥ 2 | 6 | 24,5–30,5 |
| `platforma.W08` | przedsionek repozytorium, dym z logowaniem, obserwacja | krok „Artefakt i rejestr”; krok „Przedsionek repozytorium (środowisko `przedsionek`)” części „Usługi serwera, środowiska, panel operatora”, DNS `*.przedsionek`; `identity` klient dymu | `platform.release.staged` z `smoke.ready == "ok"`, `smoke.login == "ok"`; brak pliku konta — 1; `/health/ready` 503 — 1; `curl -sI https://<id>.przedsionek.danaco-nexus.pl/` — 401 z HSTS | 5 | 30,5–35,5 |
| `platforma.W09` | promocja do `wewnetrzna`, tag, aktualizacja zamka ekosystemu, zdarzenia ze schematami | krok „Przedsionek repozytorium”; krok „`nexus-platform/contracts/`” planu `platforma` | promocja przed 30 min — 1; po — kanał, tag `wydanie-<w>`, wpis aplikacji w zamku ekosystemu; `jq -r .type zdarzenia.jsonl \| sort -u` ⊆ 8 typów; `jq -r .source` = `nexus-platform/potok` | 3 | 35,5–38,5 |
| `platforma.W18` | pakiety npm i Python (Verdaccio, PEP 503, `wydane.jsonl`, kontrole 28–29) | kroki „Artefakt i rejestr” i „Promocja do produkcji wewnętrznej”; część „Usługi serwera, środowiska, panel operatora” (R2) (zgoda właściciela) | `pnpm add @nexus/api-contracts@1.0.0` i `uv add nexus-api-contracts==1.0.0` na serwerze — 0 z sumami = manifest; ponowne `1.0.0` z inną treścią — odmowa; `unpublish` — odmowa | 3 | 51,5–54,5 |
| `platforma.W10` | budowa główna: schemat zamka, `ekosystem sprawdz\|zloz`, kontrakty, `website-cennik-zgodny`, migawki Caddy | kroki „Wspólna kontrola jakości” i „Promocja do produkcji wewnętrznej”; lista kontraktów `docs/architecture/overview.md`, załącznik „Kontrakty wspólne — treść pełna” | zamek z niespełnionym `requires` — 1 z nazwą kontraktu; podmieniona suma — odmowa; `caddy validate` migawek — 0 | 8 | 38,5–46,5 |
| `platforma.W19` | rejestr aplikacji i rozszerzeń w budowie głównej, kontrola 30 | krok „Budowa główna”; krok „Schemat rejestru aplikacji” planu `platforma`; `home`, `design` | zamek próbny (home, mail, agent) — `apps.preview.json` zgodny ze schematem, 1 wpis `home`; 8 przypadków odmowy — kod 1 każdy | 3,5 | 46,5–50 |
| `platforma.W11` | przedsionek ekosystemu, E2E, obserwacja, utrwalenie | kroki „Budowa główna” i „Rejestr aplikacji i rozszerzeń w budowie głównej”; część „Usługi serwera, środowiska, panel operatora” (środowisko `test`) | `e2e-raport.json`: `collected == passed` ≥ 8; Free — 402 z `type` `…/problemy/wymagany-premium`; kanał `test` = wersja utrwalona | 6 | 46,5–52,5 |
| `platforma.W12` | promocja publiczna i cofnięcie, akceptacja witryny, migracje `data`/`contract` | krok „Przedsionek ekosystemu `test.danaco-nexus.pl`” | wymuszona porażka dymu po 2 z 3 składników — wszystkie 3 na poprzednich wersjach, jedno `platform.ecosystem.rolled_back` z `reason == "smoke_test_failed"`; cofnięcie składnika ≤ 60 s do zielonego dymu; zmiana witryny bez akceptacji — 1; poniżej `rollback_floor` — 1/422; `contract` przy wersji czytającej kolumnę w oknie — odmowa | 6 | 52,5–58,5 |
| `platforma.W13` | **Usunięty z planu** decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0). Pierwotny zakres: cień Nexus 1.0 (faza „cień: Nexus 1.0 buduje równolegle starym `zbuduj.sh` i nowym `nexus-wydania artefakt zbuduj`”) | — | — | — | — |
| `platforma.W14` | **Usunięty z planu** decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0). Pierwotny zakres: przełączenie Nexus 1.0 (faza „przełączenie: dowiązania monolitu na rejestr”) | — | — | — | — |
| `platforma.W15` | witryna na wspólnym potoku (faza „witryna na wspólnym potoku”) | 14 (krok usunięty z planu); krok „Porządek repozytorium” planu `witryna` (kod w `nexus-home/kod/strona`) | `https://website.przedsionek.danaco-nexus.pl/` — 401 bez hasła, 200 z hasłem; Lighthouse 1,00; promocja bez akceptacji — 1 | 2 | 44,5–46,5 |
| `platforma.W16` | kanały klientów `dev`/`beta`/`stable` | 12; `one` serwer aktualizacji; rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” | promocja do `wewnetrzna` wywołuje `update-server catalog publish … --channel beta`; rollout 10 — 50 — 100; niepodpisany pakiet — `pominiete` | 3 | 58,5–61,5 |
| `platforma.W17` | kontrola cykliczna integralności, `sprzataj`, `README.md` rejestru | krok „Promocja publiczna i cofnięcie” | `sprzataj` nie wskazuje wersji z kanałów i zamków okna; zmiana bajtu w wersji wskazanej — kontrola czerwona w ≤ 1 h | 2 | 58,5–60,5 |
| `platforma.W21` | szybka pętla i standard kodu w szkielecie: `.quality-check.toml`, `lefthook.yml`, `turbo.json`, reguły rozmiaru, kontrola 32 (`docs/architecture/platform.md`, rozdział „Wspólna kontrola jakości” w wersji 2.5.0, `docs/architecture/overview.md`, podrozdział „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”) | krok „Wspólna kontrola jakości” | zmiana jednej funkcji — `danaco-quality-check` ≤ 5 s i `danaco-quality-check --quality` ≤ 5 s; plik albo zmiana kroku 401 linii kodu — kontrola 32 kod 1 | 1,5 | 14–15,5 |
| `platforma.W20` | model wdrożeń Vercel: podgląd PR, `cofnij --do`, `wersje`, retencja 90 dni / 20 wersji, ochrona podglądów hasłem, rekordy wieloznaczne przez API OVH (`docs/architecture/overview.md`, rozdziały „Model wdrożeń (zgodność z Vercel)” i „Dostęp do podglądów (`test` i przedsionki)”) | kroki „Przedsionek repozytorium” i „Promocja do produkcji wewnętrznej” | gałąź kroku z interfejsem — adres podglądu w raporcie kontroli jakości; adres bez ciasteczka — 302 na `/_dostep`; `cofnij --do` bez budowy < 2 s | 2,5 | 50–52,5 |
| | **Razem** | | | **82,5** | pasmo 0–61,5 |

Kolejność krytyczna: `platforma.W07` — `W08` — `W09` — `W10` — `W11` — `W12`; przed nimi naprawy audytu `platforma.E01`–`E09` i część E (`E12`, `E10`, `E11`, `E16`, `E29`, `E33`, `E32`; `E31` usunięty) — plan wykonawczy `overview` (poza repozytorium), rozdział „Do testerów z płatnościami live” (okno przełączenia migracji: tożsamość, płatności i profil Home, w dniu 103). Repozytoria składników zakładane z szablonu od `platforma.W06` (dzień 17), pakiety wspólne po `platforma.W18`, wydania do produkcji wewnętrznej po `platforma.W09`.

---

## 18. Ryzyka

| Ryzyko | Skutek | Środek |
|---|---|---|
| konto `User` bez ochrony gałęzi | `main` bez blokady na GitHubie | egzekucja przy przyjęciu (decyzja „wydanie tylko z `main` po zielonej kontroli jakości” egzekwuje przyjęcie do rejestru) — commit spoza `main` repozytorium wewnętrznego nie staje się wersją niezależnie od planu |
| przekształcenie `DanacoGroup` w organizację odbiera logowanie kontu przekształcanemu (`gh` na serwerze zalogowany jako `DanacoGroup`) | utrata dostępu `gh`, kluczy SSH | przed zmianą: konto osobiste właściciela, nowe tokeny fine-grained i klucze wdrożeniowe; krok „Konfiguracja GitHuba na obecnym koncie i planie” dopiero po decyzji |
| kontrola jakości i budowy na serwerze produkcji (loadavg 50–66 przy budowie Chromium) | spowolnienie usług | plastry systemd z kwotami, jedna budowa Chromium naraz (konto `danaco-nexus-build`); programy serwera są tylko na Nexus 1.0 |
| jeden niestabilny test E2E blokuje cały ekosystem | wstrzymane promocje | E2E bez ponowień; test niestabilny wyłączany PR-em do `repozytorium/testy-e2e/WYLACZONE.toml` z terminem (kontrola liczby testów liczy wyłączone jawnie) |
| dysk `/danaco` przy 25 składnikach × ≥ 5 wersji | brak miejsca | dowiązania twarde do poprzedniej wersji, retencja, limit 2 GB, odmowa przyjęcia poniżej 20 GB wolnego |
| Verdaccio wymaga zgody właściciela (straż pakietów) | brak pakietów `@nexus/*` | do zgody: tylko gałęzie próbne z `file:`; kontrola jakości na `main` odrzuca `file:` dla `@nexus/*`; indeks PEP 503 działa bez nowego programu (Caddy `file_server`) |
| brak rekordu `*.przedsionek.danaco-nexus.pl` i certyfikatów | brak adresów przedsionków | nazwa bez DNS nie trafia do Caddy; dym ograniczony do portu wewnętrznego, a brak logowania przez adres przedsionka zatrzymuje promocję (kod 1, bez obejścia) |
| piaskownica agenta wymaga przestrzeni nazw użytkownika na koncie kontroli jakości | testy modułu `agent` nie przejdą w kontroli jakości | wymaganie konta `danaco-nexus-ci` (`unshare -Ur true`; dawne kryterium kroku 5); bez tego testy piaskownicy oznaczane jako wymagające serwera i uruchamiane w przedsionku repozytorium (dym rozszerzony) |
| wersja Node 26 jest gałęzią Current do końca października 2026 | zmiany zachowania | wersja pomocnicza przypięta w `wersje-narzedzi.toml`; pierwsze wydanie publiczne po wejściu 26 w LTS |
| klucz podpisu rejestru na serwerze | przejęcie konta `nexus-potok` pozwala podpisać wersję | klucz niedostępny dla kontroli jakości (`InaccessiblePaths`); przyjęcie sprawdza pochodzenie z `main` i kontrolę jakości niezależnie od podpisu; rotacja 12 miesięcy |
| zewnętrzne: certyfikat Authenticode, klucz Android, identyfikator rozszerzenia, sklepy | klienci natywni pominięci | potok pomija z powodem w `MANIFEST.json`; publikacja w sklepach poza potokiem (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) |

---

## 19. Sprawy do decyzji właściciela

| Nr | Sprawa | Warianty | Rekomendacja | Blokuje |
|---|---|---|---|---|
| Sprawa 02 (plan główny decyzja 1) | konto GitHub `DanacoGroup` (plan główny, decyzja „Konto GitHub i repozytoria”) | (a) użytkownik, egzekucja tylko po stronie serwera; (b) GitHub Pro; (c) organizacja z planem Team | **rozstrzygnięte 04.10.2026:** obecne konto `DanacoGroup` na obecnym planie właściciela, bez organizacji i planu Team | ochrona `main` (krok „Konfiguracja GitHuba na obecnym koncie i planie”); GitHub wyłącznie jako zdalne repozytorium `repozytorium danaco-nexus-2.0` (rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”) |
| sprawa 3 (`docs/architecture/overview.md` 19; plan główny decyzja 3) | DNS i certyfikaty `*.przedsionek.danaco-nexus.pl` (`docs/architecture/overview.md`, rozdział „Sprawy do decyzji właściciela”; plan główny, decyzja „DNS i certyfikaty”) | (a) rekord wieloznaczny + HTTP-01 na nazwę; (b) certyfikat wieloznaczny DNS-01 (klucz API DNS na serwerze) | (a) | krok „Przedsionek repozytorium” |
| sprawa 4 (plan główny decyzja 5) | instalacja Verdaccio `danaco-nexus-npm` (plan główny, decyzja „Instalacja Verdaccio i indeksu PEP 503 (straż pakietów)”) | zgoda / brak | zgoda | krok „Pakiety npm i Python” i pierwsze wydania repozytoriów z frontem |
| DW-05 | scalanie PR `aktualizacja/<id>` w `nexus-home` | (a) automatycznie po zielonych kontrolach; (b) zawsze przegląd właściciela | (a) — składnik przeszedł przegląd, przedsionek i obserwację; nieaktualne od rozstrzygnięć „Układ projektu i repozytoriów Nexus 2.0” i „Wydanie całej aplikacji”: zamek aktualizuje potok bez PR | czas od wydania wewnętrznego do przedsionka ekosystemu |
| Decyzja 26 | tryb pilny `--pilne` | (a) brak; (b) tylko właściciel, omija wyłącznie obserwację, nigdy dymu, E2E, kontroli pochodzenia i kontroli jakości ani akceptacji witryny | (b) | — |
| — | podpisane commity na `main` | wymagane / niewymagane | niewymagane do czasu kluczy właściciela | — |
| — | miejsce kontroli jakości i budowy przy przeciążeniu | Nexus 1.0 / serwer pomocniczy | Nexus 1.0 (programy serwera tylko tam) | — |
| DW-01 | 26. repozytorium `nexus-migration` | tak / nie | nie (migracje w `repozytorium/platforma`; rozstrzygnięcia „Układ projektu i repozytoriów Nexus 2.0” i „Wydanie całej aplikacji”) | — |
| DW-21 (rozstrzygnięta w `docs/architecture/platform.md`) | zdarzenie dla cofnięcia kanału `wewnetrzna` (rozstrzygnięta w `docs/architecture/platform.md`) | (a) `platform.component.rolled_back` z `ecosystem_version: null`; (b) tylko wpis w dzienniku | (a) — `one` cofa kanał `beta` klientów bez czytania rejestru | krok „Kanały klientów” |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

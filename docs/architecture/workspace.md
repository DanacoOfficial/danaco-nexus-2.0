<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/workspace.md -->
<!-- Responsibility:   Documents workspace.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus Workspace (`workspace`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/workspace.md` (para: plan wykonawczy `workspace` (poza repozytorium)) |
| Składnik | `workspace` — Nexus Workspace, usługa Nexus Premium |
| Repozytorium | `nexus-ai/kod`, moduł `packages/workspace` (repozytorium wewnętrzne aplikacji `nexus-ai`; w `repozytorium danaco-nexus-2.0` jako `nexus-ai/` przez git subtree) |
| Pozycja w tabeli składników | `n = 20` (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | usługi Nexus Premium (warstwa 3): Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów (w tym wymianę tokenu RFC 8693 dla usług warstwy 3 — krok „Wymiana tokenu RFC 8693” w plan wykonawczy `identity` (poza repozytorium)), kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), kontrakt kredytów (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Kontrakt kredytów dla usług Premium”) i punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium” w `docs/architecture/overview.md`; rejestracja działań w `extensions.json` usługi). Transport zdarzeń opisuje `docs/adr/0004-shared-data-and-sync.md`, obserwowalność — `docs/adr/0012-observability.md`, bezpieczeństwo i RODO — `docs/adr/0013-security-and-gdpr.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość |
|---|---|
| Identyfikator kodu, pozycja `n` | `workspace`, 20 |
| Repozytorium | `nexus-ai/kod`, moduł `packages/workspace` (gałąź `main`, scalanie lokalne po zielonej kontroli jakości; wydanie z całą aplikacją `nexus-ai`) |
| Konta systemowe | `nexus-workspace` (produkcja), `nexus-workspace-test` (przedsionek ekosystemu), `nexus-workspace-przedsionek` (przedsionek składnika) |
| Baza PostgreSQL | `nexus_workspace` (klaster produkcji 5436), role `nexus_workspace_app` (DML) i `nexus_workspace_migrator` (DDL, tylko jednostka `danaco-nexus-workspace-migracje`); przedsionek ekosystemu `nexus_workspace_test`, przedsionek składnika `nexus_workspace_przedsionek` (klaster 5434) |
| Valkey | użytkownik ACL `nexus_workspace`, klucze `workspace:*`, strumień `nexus:events:workspace`; przedsionek ekosystemu `nexus_workspace_test`, `test:workspace:*`; przedsionek składnika `nexus_workspace_przedsionek`, `przedsionek:workspace:*` |
| Qdrant | — |
| Host i trasy publiczne | `workspace.danaco-nexus.pl` — `/` (moduł interfejsu w powłoce Nexus Home), `/api/workspace/v1/*`; przedsionek ekosystemu `workspace.test.danaco-nexus.pl`, przedsionek składnika `workspace.przedsionek.danaco-nexus.pl` |
| Trasy wewnętrzne | `/api/workspace/v1/internal/*` i `/metrics` na porcie wewnętrznym `+1` (`127.0.0.1`), poza Caddy; `/health/live` i `/health/ready` na porcie HTTP (Caddy odpowiada na nie `404` z zewnątrz) |
| Sekrety | `<katalog sekretów>/` (pliki 0600), do procesu przez `LoadCredential` |
| Inne zasoby | jednostki przejściowe `nexus-workspace-cmd-<id>`, `nexus-workspace-clone-<id>` (biblioteka `nexus_agent_sandbox`) |

Architektura i plan są parą (plan wykonawczy `workspace` (poza repozytorium)). Kroki planu mają identyfikatory `workspace.01` …; kroki innych planów zapisuje się `<składnik>.<numer>`, kroki tematów przekrojowych (szyna i dane wspólne, powiadomienia, obserwowalność, bezpieczeństwo i RODO) mają identyfikatory zapisane w tabelach kroków w `docs/adr/` (`docs/architecture/overview.md`, rozdział „Oznaczenia kroków planów”).

### 0.1 Porty i procesy składnika

| Jednostka | Rola | HTTP / wewn. (produkcja) | Metryki (produkcja) | HTTP / wewn. (przedsionek ekosystemu) | Metryki (przedsionek ekosystemu) | HTTP / wewn. (przedsionek składnika) | Metryki (przedsionek składnika) |
|---|---|---|---|---|---|---|---|
| `danaco-nexus-workspace` | API przestrzeni, członków, zasobów i modułu Kod | 9400 / 9401 | 9401 | 9407 / 9408 | 9408 | 9405 / 9406 | 9406 |
| `danaco-nexus-workspace-events` | konsument zdarzeń i wysyłka `event_outbox` | — | 9403 | — | z puli 9460–9499 | — | z puli 9460–9499 |
| `danaco-nexus-workspace-terminal` | WebSocket terminala modułu Kod | 9402 | 9404 | z puli 9460–9499 | z puli 9460–9499 | z puli 9460–9499 | z puli 9460–9499 |

Jednostki przedsionka ekosystemu mają przyrostek `-test`, przedsionka składnika `-przedsionek`; każda jednostka ma `OnFailure=danaco-powiadom@%n.service` i limity z rejestru.

### 0.2 Ustalenia wspólne z innymi dokumentami

| Sprawa | Ustalenie |
|---|---|
| Pamięć przestrzeni | rozdziały „Cel i miejsce w ekosystemie”, „Podział odpowiedzialności”, „Przestrzenie, członkowie, zasoby”, „Zdarzenia”, „Model danych”, „Nexus Memory — przestrzeń pamięci (uzgodnienie z `docs/architecture/memory.md`)”, krok „Folder w Cloud i przestrzeń pamięci w Memory przy zakładaniu”, decyzja „Pamięć przestrzeni = przestrzeń pamięci `docs/architecture/memory.md`” |
| Za niska rola członka | rozdział „Zasady wspólne tras”, kroki „auth.py i access.py”, „Wykonanie kodu użytkownika w nexus-workspace”, „E2E i izolacja”, decyzja „Nie-członek przestrzeni i członek z za niską rolą → 404” |
| Koperta zdarzeń | rozdział „Zdarzenia”, krok „Przestrzenie i członkowie”, decyzja „Koperta zdarzeń według rozstrzygnięcia wiążącego „Koperta zdarzeń”” |
| Dopłata z opracowania „Obserwowalność ekosystemu Nexus” (`docs/adr/0012-observability.md`) | plan: nakład w planie głównym 57,5 |
| Przeglądarka i BFF | klient poufny `nexus-workspace-web`, proxy do `nexus-agent` i do katalogu szablonów Builder (rozdziały „Zasady wspólne tras” i „Moduł Kod”) |

## 1. Cel i miejsce w ekosystemie


Nexus Workspace to usługa Premium, w której **przestrzeń projektowa** (`workspace`) jest jednostką pracy łączącą w jednym miejscu:

| Element przestrzeni | Gdzie leży prawda | Co trzyma `nexus-workspace` |
|---|---|---|
| członkowie i role | `nexus-workspace` (tabela `members`) | całość |
| pliki | Nexus Cloud (`nexus-cloud`, `docs/architecture/cloud.md`): folder `Nexus/Workspace/<nazwa przestrzeni>/` właściciela, udostępniony członkom | identyfikator folderu i stan udostępnień |
| pamięć przestrzeni | Nexus Memory (`nexus-memory`, `docs/architecture/memory.md`): przestrzeń pamięci (`memory.spaces`, `memory_space_id`) zakładana dla przestrzeni `team` i `project`; dostęp członków z członkostwa (`space_members` uzgadniane ze zdarzeń `workspace.member.*`), także członków spoza organizacji (rejestr decyzji, decyzja „Pamięć przestrzeni = przestrzeń pamięci `docs/architecture/memory.md`”) | identyfikator przestrzeni pamięci (`memory_space_id`) |
| rozmowy i przebiegi agenta | Agent Nexus (`nexus-agent`, `docs/architecture/agent-nexus.md`): `agent.conversations.workspace_id` (kolumna jest w modelu danych `docs/architecture/agent-nexus.md`, tabela `agent.conversations`) | nic dla rozmów prywatnych (lista z `GET /api/agent/v1/conversations?workspace_id=` — wymaganie do `docs/architecture/agent-nexus.md`); odwołanie w `workspace_resources` tylko dla rozmowy jawnie udostępnionej członkom; sesje kodu w `code_sessions.conversation_id` |
| zasoby Builder, Studio, Video, Audio, Agents | repozytoria tych usług (`docs/architecture/agents.md`–`docs/architecture/audio.md`) | wyłącznie odwołania (`workspace_resources`), nigdy kopie |
| projekty kodu (moduł Kod) | `nexus-workspace`: repozytoria git na dysku serwera | całość (`code_projects`, `code_sessions`, katalogi git) |
| zespół (organizacja Business) | organizacja w `nexus-identity` (`docs/architecture/identity.md`), wyłącznie konta planu Business z tej samej domeny (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) | przestrzeń zespołu (`kind = team`), zaproszenia, role w przestrzeniach |

Rodzaje przestrzeni (`workspaces.kind`):

| Rodzaj | Ile | Kto należy | Uwagi |
|---|---|---|---|
| `personal` | dokładnie jedna na konto Premium, zakładana leniwie przy pierwszym wejściu | sam właściciel | tu trafiają projekty kodu migrowane z `kod_dir` |
| `team` | dokładnie jedna na organizację (Grupę) | wszyscy członkowie organizacji, automatycznie | przestrzeń zespołu z `platnosci/grupy.py`; skład synchronizowany z organizacją w `nexus-identity` |
| `project` | dowolnie wiele (limit z planu — opracowanie „Cennik i lejek”, `docs/adr/0014-pricing-and-funnel.md`) | zaproszeni; w organizacji tylko jej członkowie, poza organizacją dowolne konto Premium | właściwa przestrzeń projektowa |

### 1.1 Rola w ekosystemie

Nexus Workspace to przestrzenie projektowe Premium: jedna jednostka pracy, która łączy członków i role, folder plików w Nexus Cloud, przestrzeń pamięci w Nexus Memory, rozmowy Agenta Nexus, odwołania do zasobów Builder, Studio, Video, Audio i Agents oraz projekty kodu (moduł Kod z repozytoriami git, sesjami kodu i terminalem). Workspace prowadzi przestrzeń zespołu (`team`) organizacji Business — kont planu Business z tej samej domeny, z których każde płaci za siebie (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); plan grupowy z miejscami nie istnieje. Nie kopiuje zasobów innych usług — trzyma wyłącznie odwołania i sprawdza dostęp przez trasy `…/resources/{type}/{id}/access` usług.

### 1.2 Zakres funkcji: Free i Premium

| Funkcja | Free | Premium |
|---|---|---|
| Przestrzenie `personal`, `project`, `team` | brak (402 `wymagany-premium`); folder w Cloud konta Free nie jest przestrzenią | jedna `personal` na konto, dowolnie wiele `project` (limit z planu, opracowanie „Cennik i lejek”, `docs/adr/0014-pricing-and-funnel.md`), jedna `team` na organizację |
| Członkowie z rolami `owner`, `admin`, `editor`, `viewer`, zaproszenia | brak | pełne; członkowie spoza organizacji tylko z Premium |
| Moduł Kod: projekty git, sesje `shared`/`worktree`, polecenia, terminal, podgląd w ramce | brak | pełny, wykonanie wyłącznie przez `nexus_agent_sandbox` (bwrap, seccomp, jednostki przejściowe) |
| Pamięć przestrzeni i rozmowy agenta w przestrzeni | brak | przestrzeń pamięci `memory_space_id`, rozmowy z `workspace_id` |

### 1.3 Integracje z Nexus Home i innymi aplikacjami

| Składnik | Interfejs | Cel |
|---|---|---|
| `home` (Nexus Home) | moduł Workspace w powłoce (`app.manifest.json`), trasy powłoki BFF (`/api/workspace/v1/shell/*`, załącznik „Rejestr aplikacji” w `docs/architecture/overview.md`), kontrola wstępna usunięcia konta (`deletion-blockers` — właściciel przestrzeni z innymi członkami blokuje usunięcie) | interfejs, ochrona danych innych członków |
| `tozsamosc` | organizacje i członkostwo (`identity.organization.membership_changed`), OIDC (`aud=nexus-workspace`, zakres `nexus.workspace`), usunięcie konta (`identity.account.deleted` — `receipts/workspace`) i eksport (`identity.account.export_requested` — `parts/workspace`: metadane JSON, repozytoria `git bundle`) | zespół i role, usuwanie, eksport |
| `platnosci` | `billing.entitlements.changed` (`tier=business` warunkiem udziału w organizacji), uprawnienie `workspace.terminals_concurrent`, licznik `storage.bytes` ze składową `workspace_code` | zespół organizacji Business, limity przestrzeni |
| `cloud` | `POST /api/cloud/v1/internal/users/{sub}/folders`, udziały użytkowników `user-shares` (`docs/architecture/cloud.md`, rozdział „Trasy usługowe i wewnętrzne (token usługowy, port wewnętrzny)”) | folder `Nexus/Workspace/<nazwa>/` i dostęp członków |
| `memory` | `POST /api/memory/v1/internal/spaces`, zdarzenia `workspace.member.*` | wspólna pamięć przestrzeni |
| `agent-nexus` | rozmowy z `workspace_id`, przebiegi trybu `code` na ścieżkach z `GET /api/workspace/v1/internal/code-sessions/{id}/mount`, koło `nexus_agent_sandbox`, pakiet `nexus_workspace_agent_tools` (`app_from_template`) | agent w przestrzeni i w module Kod |
| `builder`, `studio`, `video`, `audio`, `agents` | `GET /api/<id>/v1/internal/resources/{type}/{id}/access`, zdarzenia usunięcia zasobów | zasoby przestrzeni jako odwołania |

### 1.4 Co przejmuje z obecnych projektów

| Źródło (Nexus AI) | Miejsce docelowe | Rodzaj |
|---|---|---|
| `platnosci/grupy.py`, `models/grupy.py`, `api/modules/grupy.py`, `frontend/src/platnosci/Grupa.tsx` | przestrzeń `team` organizacji Business, zaproszenia, członkostwo; plan grupowy i miejsca wygasają | wydzielić |
| `api/modules/kod.py`, `agent/przestrzenie.py`, `agent/sesje_kodu.py`, `frontend/src/modules/kod` | moduł Kod (`code/`), magazyn po identyfikatorach | przenieść ze zmianą |
| `api/modules/terminal.py`, `frontend/src/terminal`, `PanelTerminala.tsx` | proces `danaco-nexus-workspace-terminal` z biletami | przenieść |
| `tools/aplikacje.py` (`app_from_template`) | pakiet `nexus_workspace_agent_tools`; szablony z `nexus-builder` | wydzielić |
| — | przestrzenie `project`, zasoby z kontrolą dostępu, outbox zdarzeń | zbudować od nowa |

### 1.5 Stan wyjściowy i źródła ustaleń


Źródła odczytane (narzędziem Read albo `wc`/`grep` po odczycie opisu programu):

| Ścieżka (względem kodu Nexusa AI 1.0) | Co ustalono |
|---|---|
| `backend/nexus/platnosci/grupy.py` (521 w.) | mechanika Grupy: `konto_rozliczeniowe`, `miejsca_grupy` (miejsca z subskrypcji Stripe, zastępczo `limity["konta"]`), `zaloz`, `zapros`, `podglad_zaproszenia`, `przyjmij`, `usun_czlonka`, `przekaz_zalozyciela`, `rozwiaz`, `rozwiaz_po_zmianie_planu`, `konta_wspolnego_limitu_zadan`; `PLAN_GRUPY = "zespol"`; odsyłacz `/m/platnosci#zaproszenie=<token>` |
| `backend/nexus/models/grupy.py` | tabele `grupy`, `grupy_czlonkowie` (unikat `uzytkownik_id` — konto w najwyżej jednej grupie), `grupy_zaproszenia` (PK `token_hash` SHA-256, `wygasa_at`, `przyjete_at`); role `zalozyciel`, `czlonek`; ważność zaproszenia 14 dni; `MIEJSC_DOMYSLNIE = 5` |
| `backend/nexus/api/modules/grupy.py` | trasy `/api/grupa` (GET, POST, DELETE), `/zaproszenia`, `/podglad`, `/przyjmij`, `/czlonkowie/{id}`, `/zalozyciel`; po każdej zmianie składu `_uzgodnij_chmure` (limit Nextcloud); wiadomości przez `platnosci.powiadomienia` |
| `backend/nexus/platnosci/plany.py` w. 144–156 | plan `zespol` („Grupa”): `zadania_rownolegle: 8`, `automatyzacje: 100`, `konta: 5`, `skrzynki: 10`, `kredyty_okresowo: 20 000`; przestrzeń 2 GB na każde konto |
| `backend/nexus/api/modules/kod.py` (1460 w.) | trasy `/api/kod/projekty…`: projekty (git init / klon https), drzewo, plik (odczyt, zapis z `If-Match` i SHA-256), pobieranie, ZIP, git status/diff/log/show, rozmowy w trybie `code` (`wspolne` / `drzewo`), scalanie, terminal (wykaz `DOZWOLONE_PROGRAMY`, bez powłoki, bwrap, 60 poleceń / 300 s, 600 s, 40 000 znaków), operacje na wpisach, wgrywanie (50 plików, 5 MB), wyszukiwanie (`git grep`), podgląd w ramce z podpisanym adresem (12 h, `SITE_CSP` z `api/modules/strony.py`) |
| `backend/nexus/agent/przestrzenie.py` (298 w.) | układ katalogów `<kod_dir>/<nazwa>` i `<kod_dir>/.konta/<konto>/<nazwa>`, wykaz właścicieli `.wlasciciele.json` z blokadą `flock`, `safe_path`, `PROJECT_NAME` |
| `backend/nexus/agent/sesje_kodu.py` (267 w.) | tryby sesji, `git worktree` w `.nexus-sesje/<id>`, gałąź `nexus/sesja-<8 znaków>`, `scal` (`merge --no-ff`, przerwanie przy konflikcie), `BEZPIECZNY_GIT` (bez haków), `blokujaca_sesja` (zapytanie do tabel `Conversation` i `Run`) |
| `backend/nexus/config.py` w. 329–347 | `kod_dir = (uzytkownicy_dir or data_dir)/kod`, `kod_git_name`, `kod_git_email`, `kod_clone_timeout_s = 600`, `kod_file_preview_kb = 1024` |
| `backend/nexus/agent/runner.py` w. 63, 444, 1530, 2040; `worker.py` w. 34, 187 | profil `PROFIL_KOD` dla `mode == "code"`; rozliczanie przebiegów przez `konto_rozliczeniowe` |
| `backend/nexus/api/conversations.py` w. 243–252, 547–552; `agent/polecenia.py` w. 675 | sprzężenia rozmowy z projektem (drzewo sesji, blokada wspólnego drzewa, wiersz „projekt:” w poleceniu systemowym) |
| `frontend/src/modules/kod/` (12 plików źródłowych, 11 testów, razem 3672 w.) | `index.tsx`, `SesjaKodu.tsx`, `DrzewoPlikow.tsx`, `Terminal.tsx`, `SesjeProjektu.tsx`, `PanelSesjiKodu.tsx`, `Potwierdzenie.tsx`, `api.ts`, `drzewo.ts`, `podswietlanie.ts` (highlight.js), `ukladProjektu.ts`, `kod.css`; zależności spoza modułu: `../../ui`, `../../shell/panele`, `../../runState` (`applyRunEvent`), `../../components/Turns`, `../../components/podglad`, `../agenci/api` (`request`) |
| `frontend/src/platnosci/Grupa.tsx` (451 w.), `ZmianaPlanuGrupy.tsx` (188 w.) | interfejs Grupy w module Płatności |
| `backend/tests/test_grupy.py` (882 w.), `test_projekt_kod.py` (964), `test_kod_terminal.py` (251), `test_edycja_plikow_kod.py` (201), `test_przestrzen_konta.py` (380) | testy przenoszone jako specyfikacja zachowania |
| `backend/nexus/api/modules/terminal.py` (971 w.) | `WS /api/terminal/projekty/{nazwa}`: `bash --login` z PTY w piaskownicy (`nexus.agent.piaskownica.polecenie`) w zakresie `systemd-run --user --scope` (`MemoryMax={terminal_pamiec}`, CPU, procesy); ciasteczko sesji i nagłówek `Origin` sprawdzane ręcznie; kody zamknięcia 4401/4403/4404/4408/4409/4429/1011; 2 terminale na konto (Pro: 4); sesja żyje 60 s po zerwaniu, bufor 64 KiB; sesje w pamięci jednego procesu `uvicorn`; `GET /api/terminal/polecenia` (wykaz poleceń); brak naliczania kredytów (brak odwołań do `kredyty` w `terminal.py` i `kod.py`) |
| `frontend/src/terminal/` (12 plików, 1526 w., 6 testów), `frontend/src/shell/panele/PanelTerminala.tsx` | klient terminala (`TerminalPowloki.tsx`, `SesjaTerminala.tsx`, `polaczenie.ts`, `protokol.ts`, `WykazPolecen.tsx`, `Samouczek.tsx`), panel terminala w układzie paneli |
| `backend/nexus/tools/aplikacje.py` (310 w.) | narzędzia agenta `app_templates`, `app_from_template`: kopia szablonu z `web/kit/apps` jako projekt modułu Kod (`przypisz_projekt`), bez `node_modules` i historii gita; po podziale (`docs/architecture/agent-nexus.md`, decyzja „Przypisania sporne”, `docs/architecture/builder.md`, rozdział „Interfejsy”): `app_templates` — `builder`, `app_from_template` — `workspace` (rejestr decyzji, decyzja „Właścicielem kodu narzędzia `app_from_template` jest `workspace`”) |

## 2. Podział odpowiedzialności


| Odpowiedzialność | `nexus-workspace` | `nexus-billing` | `nexus-identity` — organizacje | `nexus-agent` (`docs/architecture/agent-nexus.md`) |
|---|---|---|---|---|
| Rekord organizacji, skład organizacji, rola `owner` w organizacji, oświadczenie `nexus_org`, unikat „konto w najwyżej jednej organizacji”, SSO organizacji | — | — | **tak** | — |
| Przestrzeń zespołu, przestrzenie projektowe, role w przestrzeni (`owner`, `admin`, `editor`, `viewer`) | **tak** | — | — | — |
| Zaproszenia (do zespołu i do przestrzeni): token, skrót, ważność, podgląd, przyjęcie, odwołanie, odsyłacz | **tak** — przy zaproszeniu do zespołu jako koordynator: sprawdza plan `business` i domenę adresu, dopisuje członka w `nexus-identity` | dostarcza migawkę (`tier`) | przyjmuje dopisanie członka (domena organizacji) | — |
| Przekazanie roli założyciela, rozwiązanie organizacji | interfejs i koordynacja | warunek: odbiorca ma plan `business` | zmiana `owner`, usunięcie organizacji | — |
| Projekty kodu: katalogi, drzewo, pliki, rejestr projektów i sesji, worktree i scalanie | **tak** (każda operacja git w piaskownicy, rozdział „Model wykonania terminala, poleceń, klonu i gita”) | — | — | — |
| Wykonanie kodu użytkownika poza przebiegiem agenta: terminal interaktywny (WebSocket, PTY), pojedyncze polecenia, klon repozytorium obcego, operacje git serwera | **tak** — własne procesy w `bwrap` przez bibliotekę `nexus_agent_sandbox` wydawaną z repozytorium `nexus-agent` (rozdział „Model wykonania terminala, poleceń, klonu i gita”, decyzje „Terminal interaktywny, pojedyncze polecenia, klon i wszystkie operacje git serwera na repozytoriach użytkownika wykonuje `nexus-workspace` we własnych procesach” oraz „Jedna biblioteka piaskownicy dla `nexus-workspace`”) | bez naliczania kredytów (stan dzisiejszy); limit terminali z uprawnień | — | dostarcza bibliotekę piaskownicy (`sandbox/bwrap.py`, `network_proxy.py`, `transient_units.py`, profile `git_read` i `git_write`) i jej testy wymagań dla piaskownicy (`docs/adr/0013-security-and-gdpr.md`, rozdział „Piaskownica agenta i izolacja kodu obcego”; krok „Pakiety klienckie i biblioteka piaskownicy” w plan wykonawczy `agent-nexus` (poza repozytorium)) |
| Wykonanie przebiegu agenta w sesji kodu (tryb `code`) | rejestr sesji, blokada wspólnego drzewa (`/lock`), wydanie montowania (`/mount`) | rozliczenie kredytów z `run_id` | — | **tak**: przebieg `POST /api/agent/v1/runs` w piaskownicy przebiegu; git wywoływany przez CLI agenta wewnątrz tej piaskownicy |
| Pliki przestrzeni | folder i udostępnienia użytkownikom przez API wewnętrzne Cloud (wymaganie do `cloud`, rozdział „Nexus Cloud — folder przestrzeni i udostępnienia”) | — | — | — |
| Pamięć przestrzeni | przestrzeń pamięci `memory_space_id` przez API Memory (rozdział „Nexus Memory — przestrzeń pamięci (uzgodnienie z `docs/architecture/memory.md`)”) | — | — | odczyt przez Memory (`/context`, `/search` z `space_id`) |
| Prywatność (opracowanie „Bezpieczeństwo i RODO ekosystemu Nexus”, `docs/adr/0013-security-and-gdpr.md`): usunięcie danych konta, obecność danych, część eksportu, blokady usunięcia konta | **tak** — odbiorca fazy 1 procedury `nexus-identity` (`docs/architecture/overview.md`, rozdział „Cykl życia konta”; w tym dokumencie rozdział „Kontrakt prywatności”) | odbiorca fazy 1 (anulowanie subskrypcji, klient Stripe) | **właściciel procedury** (`deletion/`, `deletion_consumers`, zdarzenie `identity.account.deleted`, trasy `receipts`); rekord konta zostaje jako nagrobek | odbiorca fazy 1 (własne dane przebiegów), `stop-runs` w kroku 2 |

Zasada: `nexus-workspace` nie leży na ścieżce wydawania tokenu ani rozliczania pracy. Gdy `nexus-workspace` nie działa, logowanie, `nexus_org` i rozliczanie kredytów działają dalej.

### 2.1 Model wykonania terminala, poleceń, klonu i gita

Model wykonania przyjęty z `docs/architecture/agent-nexus.md` (koło `nexus_agent_sandbox` z `packages/sandbox/` dla `nexus-workspace`; polecenia terminala i klon poza `nexus-agent`): **cały kod użytkownika uruchamiany poza przebiegiem agenta i każda operacja git serwera na repozytorium użytkownika wykonuje się w procesach `nexus-workspace`, wewnątrz `bwrap`, przez bibliotekę piaskownicy z `nexus-agent`**. Kolejka `nexus-agent` nie ma rodzajów zadań `code.command` ani `code.clone` (`docs/architecture/agent-nexus.md`, rozdział „Rodzaje zadań — zamknięta lista `kind` (rozstrzygnięcie dla wszystkich usług)”: `agent_run`, `program`, `tool`, `vm_session`).

| Operacja | Proces | Piaskownica i limity | Montowania | Rozliczenie |
|---|---|---|---|---|
| Terminal interaktywny (`WS …/terminal`) | `danaco-nexus-workspace-terminal` (jeden proces, PTY w pamięci; sesja żyje 60 s po zerwaniu, bufor 64 KiB — jak `terminal.py`) | `bwrap` z `nexus_agent_sandbox.bwrap.command`, jednostka `systemd-run --user --scope --collect --unit=nexus-workspace-term-<session_id>` w plasterku `nexus-workspace-sandbox.slice`: `MemoryMax` z konfiguracji (`terminal_memory`, dziś `terminal_pamiec`), `MemorySwapMax=0`, `CPUQuota=200%`, `TasksMax=256`; sieć przez `nexus_agent_sandbox.network_proxy`; konto `nexus-sandbox` (osobne konto piaskownicy, gdy `docs/adr/0013-security-and-gdpr.md`, decyzja „Piaskownica: jeden kod `nexus-agent/apps/api/src/nexus_agent/sandbox/`, wydawany jako koło `nexus_agent_sandbox`, używany też przez `nexus-workspace`” potwierdzi wykonalność) | katalog projektu (albo worktree sesji) do zapisu; `.git` przez deskryptor (`--bind-fd`, `O_PATH\|O_NOFOLLOW`; wymaganie „`.git` bez zapisu” z `docs/adr/0013-security-and-gdpr.md`); katalog domowy terminala z `_przygotuj_dom`; pamięć zależności budów konta | bez kredytów (stan dzisiejszy); limit równoczesnych terminali z uprawnień `nexus-billing` (`workspace.terminals_concurrent`: 2, Pro 4 — dziś `limity_uzytkownika`) |
| Pojedyncze polecenie (`POST …/commands`) | `danaco-nexus-workspace` (pula wykonawcza poza pętlą zdarzeń, `asyncio.create_subprocess_exec`) | jak wyżej, jednostka `nexus-workspace-cmd-<command_id>`, `RuntimeMaxSec=600`; walidacja przed startem: `_rozbierz`, `DOZWOLONE_PROGRAMY`, `_poza_projektem`; przepustnica 60 / 300 s na konto w Valkey | jak wyżej | bez kredytów |
| Klon repozytorium (`POST …/code-projects` z `clone_url`) | `danaco-nexus-workspace` (zadanie w tle procesu, stan w `code_projects.status`) | `bwrap`, jednostka `nexus-workspace-clone-<project_id>`, `RuntimeMaxSec=600` (`kod_clone_timeout_s`), sieć tylko przez proxy, `OPCJE_KLONU` z `kod.py` w. 937–948 (`protocol.allow=never`, `protocol.https.allow=always`, `credential.helper=`, `--no-recurse-submodules`) uzupełnione o `-c core.hooksPath=/dev/null` i zmienne `ZMIENNE_GITA` (w. 950); różnica względem dziś: brak ścieżki „bez piaskownicy” (dziś `_klonuj` klonuje w procesie API, gdy `bwrap` nie działa) | pusty katalog projektu do zapisu | bez kredytów |
| Git serwera do odczytu: `status`, `diff`, `log`, `show`, `grep`, `ls-files`, odczyt gałęzi | `danaco-nexus-workspace` | `bwrap` z profilu `nexus_agent_sandbox` `git_read` (bez sieci, `--unshare-all`, `--clearenv`), jednostka `nexus-workspace-git-<request_id>`, `RuntimeMaxSec=30`; środowisko od zera: `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, `HOME=/nonexistent`, `GIT_TERMINAL_PROMPT=0`, `-c core.hooksPath=/dev/null -c core.attributesFile=/dev/null -c core.fsmonitor=false -c diff.external= -c core.pager=cat`, `--no-ext-diff --no-textconv` przy `diff`/`show` | katalog projektu **tylko do odczytu**, `.git` przez deskryptor | — |
| Git serwera do zapisu: `worktree add/remove`, `merge --no-ff`, `branch -D`, `init` z `README.md`, wpis `info/exclude` | `danaco-nexus-workspace` | jak wyżej, profil `git_write` (katalog projektu jedyną ścieżką zapisywalną), `RuntimeMaxSec=120`; blokada pliku projektu (`fcntl` na deskryptorze katalogu) | katalog projektu do zapisu, `.git` przez deskryptor; zapis plików w `.git` (`info/exclude`) wyłącznie przez `git` w piaskownicy albo `openat` z `O_NOFOLLOW` (naprawa: `_wyklucz_katalog_sesji` szedł za dowiązaniem) | — |
| Przebieg agenta w sesji kodu | `nexus-agent` (`docs/architecture/agent-nexus.md`) | piaskownica przebiegu `docs/architecture/agent-nexus.md`; `.git/config`, `.git/hooks`, `.git/info` tylko do odczytu, obiekty i referencje do zapisu (`docs/architecture/agent-nexus.md`, rozdział „Piaskownica bwrap, proxy sieci i most MCP”) | ścieżka z `GET /api/workspace/v1/internal/code-sessions/{id}/mount`; `nexus-agent` otwiera ją sam z `O_PATH\|O_NOFOLLOW` i sprawdza przynależność do katalogu danych kodu | kredyty z `run_id` (`docs/architecture/agent-nexus.md`, opracowanie „Płatności, kredyty i rozliczenia”, `docs/architecture/billing.md`) |

Reguły wspólne:

| Reguła | Ustalenie |
|---|---|
| Biblioteka | **jedna**: koło Pythona `nexus_agent_sandbox` (`bwrap.command`, `network_proxy`, `seccomp`, `transient_units`) budowane w repozytorium `nexus-agent` z katalogu `packages/sandbox/` z jednego kodu źródłowego `apps/api/src/nexus_agent/sandbox/` (`docs/architecture/agent-nexus.md`, rozdział „Repozytorium i moduły”, wydanie w kroku „Pakiety klienckie i biblioteka piaskownicy”); `nexus-workspace` przypina dokładną wersję w `pyproject.toml`; budowa główna odrzuca manifest, w którym `nexus-agent` i `nexus-workspace` mają różne wersje biblioteki (wymaganie do opracowania „Potok repozytoriów i wydań”, `docs/adr/0011-repository-and-release-pipeline.md`, rozdział „Wymagania wobec innych dokumentów”). Lekki `bwrap` dla gita (`docs/adr/0013-security-and-gdpr.md`, rozdział „Wpływ na aplikacje i usługi”: bez sieci, `--clearenv`, repozytorium tylko do odczytu albo jedyną ścieżką zapisywalną) to **profile `git_read` i `git_write` tej samej biblioteki**, nie osobny moduł piaskownicy w pakiecie `nexus-security` (decyzja „Jedna biblioteka piaskownicy dla `nexus-workspace`”; wymaganie do `docs/adr/0013-security-and-gdpr.md`, rozdział „Wymagania wobec innych dokumentów”) |
| Zakaz | żaden moduł `nexus-workspace` nie wywołuje `git` ani programu z katalogu projektu poza `code/sandbox_exec.py`; kontrola jakości: `semgrep` z regułą „`subprocess`/`asyncio.create_subprocess_*` z `git` poza `sandbox_exec.py`” — błąd |
| Gdy piaskownica nie działa | `bwrap` albo `systemd-run --user` niedostępne — terminal, polecenia, klon i wszystkie trasy `git/*` odpowiadają 503 `usluga-niedostepna` (`dependency` = `sandbox`); odczyt plików bez gita działa; `GET /health/ready` odpowiada 503 z kontrolą `sandbox` na liście nieudanych (wzorzec `terminal_dostepny`; `docs/adr/0012-observability.md`, decyzja „Punkty HTTP każdego procesu z portem”) |
| Zgodność z `docs/architecture/agent-nexus.md` | kroki „Zadania w tle” i „Izolacja trybu Kod i przeglądarki” (plan wykonawczy `agent-nexus` (poza repozytorium)) nie dostają nowych rodzajów zadań; krok „Izolacja trybu Kod i przeglądarki” obejmuje montowanie projektu z `mount` i `.git` z deskryptora po stronie przebiegu; `engine/code_sessions.py` w `docs/architecture/agent-nexus.md` nie zakłada ani nie usuwa worktree (robi to `workspace`, rozdział „Moduł Kod”) — wymaganie zapisane w rozdziale „Wymagania wobec innych dokumentów” |
| Testy | wymagania „`.git` bez zapisu” i „git w piaskownicy” z `docs/adr/0013-security-and-gdpr.md`, rozdział „Piaskownica agenta i izolacja kodu obcego”, oraz kryterium kroku „Piaskownica operacji kodu w Workspace” z `docs/adr/0013-security-and-gdpr.md`, rozdział „Wpływ na aplikacje i usługi” (`tests/test_git_piaskownica.py::test_diff_external_nie_wykonuje`, `::test_git_bez_sieci`, p95 `GET …/git/status` < 2 s na repozytorium 10 000 plików) uruchamiane w kontroli jakości przedsionka `nexus-workspace` z `DANACO_NEXUS_2_REQUIRE_SANDBOX=1` (kroki „Kod — magazyn i odczyt/zapis” oraz „Sesje kodu”). Według reguły odliczania `docs/adr/0013-security-and-gdpr.md` (wymaganie wykonywane przez krok składnika jest tylko kryterium tego kroku) krok „Piaskownica operacji kodu w Workspace” jest wyłącznie kryterium tych kroków; nakład wnosi `workspace` (pkt „Wkład do planu głównego”) |

## 3. Repozytorium i moduły


```
nexus-workspace/
├── pyproject.toml                  pakiet nexus_workspace (Python 3.12, FastAPI, SQLAlchemy 2, Alembic)
├── apps/api/nexus_workspace/
│   ├── app.py                      fabryka aplikacji, routery, /health/live, /health/ready (port HTTP), /metrics (port wewnętrzny; `docs/adr/0012-observability.md`, decyzje „Punkty zdrowia `/health/live` i `/health/ready` w każdym procesie z portem” oraz „Punkty HTTP każdego procesu z portem”)
│   ├── health.py                   kontrole gotowości: baza, Valkey, szyna zdarzeń (opracowanie „Wspólne dane i synchronizacja”), JWKS, piaskownica (bwrap, systemd --user)
│   ├── config.py                   ustawienia (adresy usług, katalog danych kodu, limity)
│   ├── bff/                        logowanie nexus-workspace-web, sesja w Valkey, ciasteczko __Host-nexus_workspace_session, shell/*, proxy /agent/* i /code-templates (wymiana tokenu RFC 8693)
│   ├── auth.py                     weryfikacja tokenu OIDC (JWKS nexus-identity), zakres, kontrola planu 402
│   ├── access.py                   rozstrzyganie członkostwa i roli; jedyne miejsce zamiany: nie-członek i za niska rola członka → 404 (decyzja „Nie-członek przestrzeni i członek z za niską rolą → 404”)
│   ├── db/models.py, db/repo.py    tabele schematu workspace, zapytania zawsze z filtrem członkostwa
│   ├── migrations/                 Alembic (expand/contract)
│   ├── workspaces/                 api.py, service.py — przestrzenie, członkowie, role, przekazanie właściciela
│   ├── invitations/                api.py, service.py, tokens.py (token, skrót SHA-256, odsyłacz)
│   ├── team/                       api.py, saga.py — organizacja Business (identity) + przestrzeń zespołu
│   ├── resources/                  api.py, registry.py (katalog typów zasobów), access_check.py
│   ├── integrations/               identity.py, billing.py, cloud.py, memory.py, agent.py — klienci HTTP z X-Request-Id
│   ├── events/                     outbox.py (zapis w transakcji), publisher.py (koperta z nexus-api-contracts), consumers.py
│   ├── audit.py                    wpisy audit_log przez nexus_security.audit (model `docs/adr/0013-security-and-gdpr.md` rozdz. 7.2), audit_forwarder
│   ├── privacy/                    purge.py (konsument identity.account.deleted, potwierdzenie receipts/workspace), residual.py, export.py (konsument identity.account.export_requested, git bundle), blockers.py
│   ├── code/
│   │   ├── storage.py              katalog projektu po UUID, safe_path, nazwa projektu, otwieranie katalogów z O_PATH|O_NOFOLLOW
│   │   ├── sandbox_exec.py         jedyne miejsce uruchamiania git i programów: nexus_agent_sandbox + systemd-run
│   │   ├── git.py                  status, diff, log, show, grep, init, worktree, merge — wywołania przez sandbox_exec
│   │   ├── files.py                drzewo, odczyt, zapis z If-Match, wpisy, wgrywanie, ZIP (bez dowiązań)
│   │   ├── sessions.py             tryby shared/worktree, worktree add/remove, scalanie, blokada
│   │   ├── commands.py             walidacja polecenia, przepustnica w Valkey, wykonanie przez sandbox_exec, strumień wyjścia
│   │   ├── terminal.py             WebSocket z PTY (dawne api/modules/terminal.py), bilety połączenia
│   │   ├── clone.py                walidacja adresu https, klon w tle przez sandbox_exec
│   │   ├── templates.py            projekt z szablonu aplikacji: archiwum z nexus-builder (GET /api/builder/v1/internal/app-templates/{id}/archive), rozpakowanie w sandbox_exec
│   │   ├── preview.py              podpisany adres podglądu, odpowiedź z CSP piaskownicy
│   │   └── api.py                  trasy /code-projects, /code-sessions
│   ├── packages/agent-tools/                pakiet nexus_workspace_agent_tools (punkt wejścia nexus_agent.tools, `docs/architecture/agent-nexus.md`, decyzja „Punkty wejścia pakietów: `nexus_agent.tools`, `nexus_agent.modes`, `nexus_agent.routers`”): app_from_template (app_templates należy do nexus_builder_agent_tools; decyzja „Właścicielem kodu narzędzia `app_from_template` jest `workspace`”)
│   └── internal/api.py             trasy /api/workspace/v1/internal (dla nexus-agent, nexus-memory, nexus-home, usług Premium)
├── apps/web/                       pakiet aplikacji Workspace (React, TypeScript, Vite) osadzany w powłoce Nexus Home
│   └── src/
│       ├── workspaces/             lista, ustawienia, członkowie, zasoby przestrzeni
│       ├── invitations/            karta zaproszenia (podgląd, przyjęcie z fragmentu adresu)
│       ├── team/                   zespół organizacji Business
│       └── code/                   dawny modules/kod
├── tests/                          pytest: jednostkowe, kontraktowe, izolacji
├── tests/e2e/                            Playwright: zaproszenia, dostęp członka, Kod
└── deploy/                         jednostki systemd, opis artefaktu dla nexus-platform
```

Jednostki systemd: `danaco-nexus-workspace` (API), `danaco-nexus-workspace-terminal` (WebSocket terminala, jeden proces trzymający PTY; serwer Caddy kieruje do niego ścieżkę `/api/workspace/v1/code-projects/*/terminal`), `danaco-nexus-workspace-events` (konsument zdarzeń, wysyłka outbox, `audit_forwarder`, przygotowanie części eksportu), warianty `-przedsionek`; plasterek `nexus-workspace-sandbox.slice` z limitem sumarycznym (wartość ustala `platforma` razem z `nexus-agent-runs.slice`, `docs/adr/0013-security-and-gdpr.md`). Porty — rozdział „Porty i procesy składnika”. Procesy usługi działają na koncie `nexus-workspace` z `systemd --user` (delegacja cgroup jak dla `nexus-agent`, krok „Jednostki przejściowe przebiegów i zadań” w plan wykonawczy `agent-nexus` (poza repozytorium)).

Punkty zdrowia (rozstrzygnięcie wiążące „Kontrola stanu i metryki”, `docs/adr/0012-observability.md`):

| Proces | `GET/HEAD /health/live` | `GET/HEAD /health/ready` (kontrole lekkie, wynik z pamięci podręcznej ≤ 30 s; 200 albo 503 z listą nazw nieudanych kontroli, bez `detail`) | Port |
|---|---|---|---|
| `danaco-nexus-workspace` | proces żyje, bez zależności, < 50 ms | `database`, `valkey`, `jwks`, `sandbox` (`bwrap` i `systemd-run --user` dostępne), `data_dir` (katalog danych kodu zapisywalny) | port HTTP 9400 (`/metrics` na 9401) |
| `danaco-nexus-workspace-terminal` | jak wyżej | `valkey` (bilety), `sandbox` | port HTTP terminala 9402 (`/metrics` na 9404) |
| `danaco-nexus-workspace-events` | jak wyżej | `database`, `valkey`, `event_bus` (grupa konsumenta istnieje w Valkey Streams), `event_outbox` (najstarszy niewysłany wpis < 5 min — kontrola typu „zdarzenia”, `docs/adr/0012-observability.md`) | port metryk 9403 |

Metryka `nexus_workspace_dependency_up{dependency}` (metryka wspólna każdego procesu według `docs/adr/0012-observability.md`) odzwierciedla wynik ostatniej kontroli `/health/ready`. Sonda blackbox `job="health"` i reguła `ServiceDown` (`docs/adr/0012-observability.md`) obejmują trzy procesy przez wpis w rejestrze `observability/skladniki.toml`.

Katalog danych kodu: `<katalog danych nexus-workspace>/code/<workspace_id>/<code_project_id>/` — położenie po identyfikatorach, bez nazw. Znika wykaz `.wlasciciele.json`, blokada `flock` i katalog `.konta/` z `agent/przestrzenie.py`: właściciela wyznacza wiersz w bazie, a nazwa projektu jest unikatowa w obrębie przestrzeni. Konkretną ścieżkę na dysku wyznacza `platforma` (`docs/architecture/platform.md` część E, katalog danych usług).

## 4. Interfejsy


### 4.1 Zasady wspólne tras

| Zasada | Ustalenie |
|---|---|
| Prefiks | `/api/workspace/v1` (rozstrzygnięcie wiążące „Prefiks tras”); trasy wewnętrzne `/api/workspace/v1/internal`, tylko na porcie wewnętrznym |
| Uwierzytelnienie | przeglądarka: sesja BFF klienta poufnego `nexus-workspace-web` (ciasteczko `__Host-nexus_workspace_session`, `X-Nexus-Request` i kontrola `Origin` — `docs/architecture/overview.md`, rozdziały „Ustalenia” i „Granice zaufania i zasady”), tokeny wyłącznie po stronie serwera; klienci natywni: token OIDC z PKCE w nagłówku `Authorization`; wywołania innych usług tokenem z wymiany RFC 8693 (`actor_token` klienta `nexus-workspace-service`) |
| Trasy powłoki | `GET /api/workspace/v1/shell/context`, `PATCH …/shell/preferences`, `GET …/shell/suggest`, `GET …/shell/avatar`, `GET …/auth/login`, `GET …/auth/callback`, `POST …/auth/logout` (załącznik „Rejestr aplikacji” w `docs/architecture/overview.md`, `docs/adr/0008-design-system-and-navigation.md`, rozdział „Powłoka Nexus Home — kontrakt”); klient `nexus-workspace-service` z zakresami `nexus.home.internal` i `nexus.search.internal`; zależność od kroków „Kontekst powłoki i API wewnętrzne powłoki” (plan wykonawczy `home` (poza repozytorium)) i „`@nexus/design-shell`” (plan wykonawczy `design` (poza repozytorium)) |
| Proxy do Agenta | `/api/workspace/v1/agent/{ścieżka}` — `/api/agent/v1/{ścieżka}` dla rozmów i przebiegów sesji kodu (lista dozwolonych ścieżek, inne — 404; SSE bez buforowania; `docs/architecture/ai.md` D-ai-1) |
| Zakres | `nexus.workspace` na wszystkie trasy użytkownika, chyba że tabela mówi inaczej; agent czyta przestrzeń zakresem `nexus.workspace.read`, nadanym zgodą w Memory |
| Plan | brak `nexus_plan=premium` lub `nexus_active=true` — 402 `wymagany-premium` z polami `service` (treść RFC 9457 z polem `request_id`, typ `danaco-nexus.pl/problemy/wymagany-premium`); wyjątki: podgląd i przyjęcie zaproszenia do zespołu, eksport danych |
| Brak dostępu | przestrzeń, projekt, sesja, zaproszenie albo zasób, do którego konto nie należy — **404** `nie-znaleziono` z treścią identyczną jak dla nieistniejącego identyfikatora (`docs/adr/0013-security-and-gdpr.md`, rozdział „Zasady”, zasada 1); konto **należy** do przestrzeni, ale jego rola jest niższa niż wymagana — **404** z tą samą treścią (`docs/adr/0013-security-and-gdpr.md`, decyzja „Zasób innego konta, zasób nieistniejący i zasób przestrzeni przy za niskiej roli dają tę samą odpowiedź `404 nie-znaleziono`”; rejestr decyzji, decyzja „Nie-członek przestrzeni i członek z za niską rolą — 404”, po scaleniu). Interfejs nie wysyła takich żądań: `GET /workspaces/{id}` zwraca `my_role` i `allowed_actions[]` |
| Kody odpowiedzi | 401 `wymagane-logowanie` (brak lub nieważna sesja albo token), 401 `konto-nieaktywne` (konto zamrożone albo usunięte); 402 brak Premium (`wymagany-premium`); 403 wyłącznie: (a) brak nagłówka żądania aplikacji lub niezgodny `Origin` przy ciasteczku (CSRF, trasa biletu terminala), (b) brak zakresu `nexus.workspace` (`brak-uprawnien`), (f) podpisany adres podglądu wystawiony dla innego projektu (krok „Podgląd w ramce”); 404 jak wyżej, także dla członka z za niską rolą; 409 `konflikt` (zapis we wspólnym drzewie w trakcie przebiegu, konflikt scalenia, projekt w trakcie przebiegu, właściciel wychodzący bez przekazania); 412 wersja pliku; 422 `walidacja` (polecenie spoza wykazu, ścieżka poza projektem); 429 `zbyt-wiele-zadan` (przepustnica) i `limit-planu` (limit terminali); 503 `usluga-niedostepna` (`dependency` = `sandbox`). Tabela kodów z biblioteki `nexus-security` (`docs/adr/0013-security-and-gdpr.md`, rozdział „Zasady”, pkt 2) |
| Role | `viewer` < `editor` < `admin` < `owner`; kolumna „Rola” podaje minimum |
| Zmiany stanu | `If-Match` przy zapisie pliku; idempotencja tras tworzących przez nagłówek `Idempotency-Key` |

### 4.2 Przestrzenie, członkowie, zasoby

| Metoda | Ścieżka | Rola | Opis |
|---|---|---|---|
| GET | `/workspaces` | członek | przestrzenie konta (z rolą), z filtrem `kind` |
| POST | `/workspaces` | — | nowa przestrzeń `project` (w organizacji, jeśli podano `org_id` i konto jest jej członkiem); zakłada folder w Cloud i przestrzeń pamięci w Memory (rozdziały „Nexus Cloud — folder przestrzeni i udostępnienia” oraz „Nexus Memory — przestrzeń pamięci (uzgodnienie z `docs/architecture/memory.md`)”) — po zatwierdzeniu transakcji, przez konsumenta własnego zdarzenia `workspace.workspace.created` z ponawianiem; do czasu założenia pola `cloud_folder_id`/`memory_space_id` są puste, a interfejs pokazuje stan „przygotowanie” |
| GET | `/workspaces/{workspace_id}` | `viewer` | szczegóły: folder Cloud, przestrzeń pamięci, liczniki, `my_role`, `allowed_actions[]` |
| PATCH | `/workspaces/{workspace_id}` | `admin` | nazwa, opis |
| POST | `/workspaces/{workspace_id}/archive` | `owner` | archiwizacja (tylko odczyt dla członków) |
| POST | `/workspaces/{workspace_id}/restore` | `owner` | przywrócenie z archiwum |
| DELETE | `/workspaces/{workspace_id}` | `owner` | usunięcie; nieodwracalne, wpis w `audit_log`; folder Cloud i przestrzeń pamięci w Memory usuwa (odpina) właściwa usługa po zdarzeniu `workspace.workspace.deleted` |
| GET | `/workspaces/{workspace_id}/export` | `owner` | eksport metadanych jednej przestrzeni na żądanie (JSON: przestrzeń, członkowie, zaproszenia oczekujące, odwołania do zasobów); działa także bez Premium. Pełny eksport danych konta (RODO, art. 15 i 20) idzie przez Nexus Home i część `workspace` z `git bundle` — rozdział „Kontrakt prywatności” |
| GET | `/workspaces/{workspace_id}/members` | `viewer` | członkowie i role |
| PATCH | `/workspaces/{workspace_id}/members/{user_id}` | `admin` | zmiana roli (`owner` tylko przez przekazanie) |
| DELETE | `/workspaces/{workspace_id}/members/{user_id}` | `admin` albo sam członek | usunięcie albo wyjście; właściciel nie wychodzi bez przekazania |
| POST | `/workspaces/{workspace_id}/owner` | `owner` | przekazanie roli właściciela członkowi |
| GET | `/resource-types` | członek dowolnej przestrzeni | katalog typów zasobów, które można dołączyć (tylko usługi z gotową trasą `…/access`, rozdział „Trasa sprawdzenia dostępu do zasobu”) |
| GET | `/workspaces/{workspace_id}/resources` | `viewer` | odwołania do zasobów, filtr `service`, `resource_type` |
| POST | `/workspaces/{workspace_id}/resources` | `editor` | dołączenie odwołania; `nexus-workspace` sprawdza w usłudze źródłowej, czy dołączający ma dostęp do zasobu (trasa `…/access`, rozdział „Trasa sprawdzenia dostępu do zasobu” — zależność blokująca krok „Zasoby”); emituje `workspace.resource.attached` |
| DELETE | `/workspaces/{workspace_id}/resources/{resource_id}` | `editor` | odłączenie odwołania (zasób w usłudze źródłowej zostaje) |

### 4.3 Zaproszenia

| Metoda | Ścieżka | Rola / zakres | Opis |
|---|---|---|---|
| GET | `/workspaces/{workspace_id}/invitations` | `admin` | oczekujące zaproszenia |
| POST | `/workspaces/{workspace_id}/invitations` | `admin` | zaproszenie adresu e-mail z rolą; zwraca odsyłacz `/workspace/zaproszenie#token=<token>`; dla przestrzeni `team` sprawdza miejsca (rozdział „Koordynacja z organizacjami”) |
| DELETE | `/workspaces/{workspace_id}/invitations/{invitation_id}` | `admin` | odwołanie |
| POST | `/invitations/preview` | `openid` + `email` | podgląd (nazwa przestrzeni, zapraszający, ważność); token w treści żądania, nie w adresie; odmowa bez danych przestrzeni, gdy `email` z tokenu ≠ adres zaproszenia |
| POST | `/invitations/accept` | `openid` + `email` | przyjęcie; dla przestrzeni `team` bez wymogu Premium (Premium daje organizacja), dla `project` wymaga Premium albo członkostwa w organizacji przestrzeni |

Reguły przeniesione z `platnosci/grupy.py` (`_zaproszenie_do_przyjecia`, `przyjmij`): token `secrets.token_urlsafe(32)`, w bazie tylko SHA-256; ważność 14 dni; jednorazowe; kolejność sprawdzeń: istnienie — wykorzystanie — ważność — zgodność adresu (`email` z tokenu, wymagane `email_verified=true`) — przynależność do innej organizacji (tylko `team`) — istnienie przestrzeni — wolne miejsce (tylko `team`); ponowne sprawdzenie stanu w transakcji zapisu (`SELECT … FOR UPDATE`).

### 4.4 Zespół (organizacja Business)

| Metoda | Ścieżka | Rola | Opis |
|---|---|---|---|
| GET | `/team` | członek organizacji | przestrzeń zespołu: nazwa, domena, członkowie, zaproszenia, moja rola; bez organizacji `{"team": null}` |
| POST | `/team` | właściciel organizacji Business | założenie przestrzeni `team` dla istniejącej organizacji (organizację zakłada konto Business w Nexus Home — `docs/architecture/identity.md` A.4.4); przestrzeń powstaje też sama po `identity.organization.membership_changed` z `role=owner` |
| DELETE | `/team/members/{user_id}` | właściciel organizacji albo sam członek | usunięcie z organizacji i ze wszystkich jej przestrzeni |
| POST | `/team/owner` | właściciel organizacji | przekazanie roli założyciela; odbiorca musi mieć plan `business` |
| DELETE | `/team` | właściciel organizacji | rozwiązanie organizacji; nieodwracalne, `audit_log` |

Zaproszenia do zespołu idą przez `/workspaces/{team_workspace_id}/invitations` — jeden mechanizm zamiast dwóch. Zaproszenie do zespołu przyjmuje wyłącznie konto z planem `business` i adresem w zweryfikowanej domenie organizacji; inne konto dostaje `402 wymagany-premium` (`reason=plan_not_business`, `upgrade_url` do planu Business) albo `422 walidacja` (`code=domain_mismatch`).

### 4.5 Koordynacja z organizacjami (styk z opracowaniem „Model uprawnień Free/Premium”, `docs/adr/0002-free-premium-entitlements.md`)

Przyjęcie zaproszenia do przestrzeni `team` (saga w `team/saga.py`):

| Krok | Wywołanie | Kompensacja przy błędzie dalszego kroku |
|---|---|---|
| 1 | blokada doradcza `pg_advisory_xact_lock(hashtext(org_id))` w bazie `nexus_workspace` | — |
| 2 | `GET /api/billing/v1/entitlements/{sub}` — `tier = business`; adres konta w domenie organizacji (`GET /api/identity/v1/internal/accounts/{sub}`) | — |
| 3 | `POST /api/identity/v1/internal/organizations/{org_id}/members` `{sub, role: "member"}` tokenem usługi `nexus-workspace-service` (409 `konflikt`, gdy konto jest już w innej organizacji); przyjmujący zaproszenie nie jest administratorem organizacji, więc trasa publiczna nie wystarcza — **wymaganie do `tozsamosc`** (rozdział „Wymagania wobec innych dokumentów”) | `DELETE /api/identity/v1/internal/organizations/{org_id}/members/{sub}` |
| 4 | wiersz `members` w przestrzeni `team`, `accepted_at` zaproszenia, zdarzenia do `event_outbox` — jedna transakcja | — |

Założenie organizacji: konto Business zakłada ją w Nexus Home (`POST /api/identity/v1/organizations`, domena zweryfikowana DNS TXT); Workspace zakłada przestrzeń `team` po `identity.organization.membership_changed` (`role=owner`) albo na `POST /team`. Przekazanie założyciela: `PATCH /api/identity/v1/organizations/{org_id}/members/{sub}` (dwie zmiany ról w jednej transakcji `nexus-identity`) — zamiana ról `owner`/`editor` w przestrzeni `team` po zdarzeniach `membership_changed`.

Trasy innych usług, z których korzysta Workspace (według `docs/architecture/identity.md` i `docs/architecture/billing.md`):

| Usługa | Trasa | Odpowiedź |
|---|---|---|
| `nexus-identity` | `GET /api/identity/v1/organizations/{id}/members` (token właściciela) | członkowie i role |
| `nexus-identity` | `POST` / `PATCH` / `DELETE /api/identity/v1/organizations/{id}/members[/{sub}]` (token właściciela albo samego członka) | zmiana członkostwa; zdarzenie `identity.organization.membership_changed` |
| `nexus-identity` | `POST` / `DELETE /api/identity/v1/internal/organizations/{id}/members[/{sub}]` (wyłącznie `nexus-workspace-service`; **wymaganie do `tozsamosc`**) | dodanie przyjmującego zaproszenie i kompensacja sagi; zdarzenie `identity.organization.membership_changed` |
| `nexus-identity` | `DELETE /api/identity/v1/organizations/{id}` (token właściciela) | rozwiązanie; `membership_changed` z `role=null` dla każdego członka |
| `nexus-billing` | `GET /api/billing/v1/entitlements/{sub}` | migawka konta (`tier`) |

### 4.6 Moduł Kod

| Metoda | Ścieżka | Rola | Opis (źródło w `api/modules/kod.py`) |
|---|---|---|---|
| GET | `/workspaces/{workspace_id}/code-projects` | `viewer` | projekty przestrzeni (`list_projects`) |
| POST | `/workspaces/{workspace_id}/code-projects` | `editor` | treść `{name, source}`; `source.kind` ∈ `init` (`git init` z `README.md`, 201), `clone` (`url` — publiczny https; `create_project`, `validate_clone_url`), `template` (`template_id` z katalogu `nexus-builder`; dawne `app_from_template`; kształt `source` uzgodniony z `docs/architecture/builder.md`, rozdział „Interfejsy”, i tabelą uzgodnień `docs/architecture/builder.md` — pole `archive_ref` z `docs/architecture/builder.md` jest opcjonalne i ignorowane, bo `nexus-workspace` pobiera archiwum sam trasą `GET /api/builder/v1/internal/app-templates/{template_id}/archive` i sprawdza `sha256` z nagłówka `Digest`); klon i szablon w tle przez `sandbox_exec` (rozdział „Model wykonania terminala, poleceń, klonu i gita”), odpowiedź 202 z projektem w stanie `creating`; koniec: `status` = `ready` albo `failed` z `error_code` (`clone_timeout`, `clone_failed`, `template_unavailable`, `sandbox_unavailable`) i zdarzenie `workspace.code_project.created` z `source_kind` |
| DELETE | `/code-projects/{project_id}` | `admin` | usunięcie; 409 `konflikt`, gdy trwa przebieg (`delete_project`); `audit_log` |
| GET | `/code-projects/{project_id}/tree?path=` | `viewer` | katalog (`list_directory`, limit 2000 wpisów, bez `.git` i `.nexus-sesje`) |
| GET | `/code-projects/{project_id}/file?path=` | `viewer` | podgląd z `sha256` (`read_file`) |
| PUT | `/code-projects/{project_id}/file?path=` | `editor` | zapis z `If-Match`, 412 z wersją serwera, 409 przy pracy sesji we wspólnym drzewie, 5 MB (`write_file`) |
| GET | `/code-projects/{project_id}/download?path=` | `viewer` | pobranie pliku |
| GET | `/code-projects/{project_id}/archive?git=` | `viewer` | ZIP projektu |
| POST | `/code-projects/{project_id}/entries` | `editor` | nowy plik lub katalog (`create_entry`) |
| PATCH | `/code-projects/{project_id}/entries` | `editor` | zmiana nazwy lub przeniesienie (`move_entry`) |
| DELETE | `/code-projects/{project_id}/entries?path=` | `editor` | usunięcie wpisu (`delete_entry`) |
| POST | `/code-projects/{project_id}/entries/upload?dir=` | `editor` | wgranie do 50 plików po 5 MB (`upload_files`) |
| GET | `/code-projects/{project_id}/search?q=` | `viewer` | `git grep --fixed-strings`, 200 wyników, 10 s (`search_files`) |
| GET | `/code-projects/{project_id}/git/status` | `viewer` | gałąź i zmiany (git w piaskownicy, rozdział „Model wykonania terminala, poleceń, klonu i gita”) |
| GET | `/code-projects/{project_id}/git/diff?path=` | `viewer` | różnice, 2 MB; `--no-ext-diff --no-textconv` |
| GET | `/code-projects/{project_id}/git/log?limit=` | `viewer` | historia, do 200 |
| GET | `/code-projects/{project_id}/git/commits/{hash}` | `viewer` | jeden commit |
| POST | `/code-projects/{project_id}/commands` | `editor` | pojedyncze polecenie: walidacja (`_rozbierz`, `DOZWOLONE_PROGRAMY`, `_poza_projektem`), przepustnica 60 / 300 s (Valkey, klucz `workspace:<user_id>:commands`), wykonanie w `bwrap` przez `sandbox_exec` w procesie `nexus-workspace`; 202 `{command_id}` |
| GET | `/code-projects/{project_id}/commands/{command_id}/events` | `editor` | SSE: wyjście (do 40 000 znaków), kod wyjścia; źródło: strumień Valkey `workspace:cmd:<command_id>` (TTL 15 min), dzięki czemu odczyt działa z dowolnego procesu API |
| POST | `/code-projects/{project_id}/terminal-tickets` | `editor` | bilet połączenia terminala: jednorazowy, 60 s, w Valkey z `user_id`, `project_id`, `session_id?` (przeglądarka nie wyśle nagłówka `Authorization` w WebSocket; zastępuje ciasteczko sesji z `terminal.py`) |
| WS | `/code-projects/{project_id}/terminal?ticket=&session=` | bilet (rola `editor` sprawdzona przy wydaniu i ponownie przy połączeniu) | terminal interaktywny; protokół ramek i kody zamknięcia jak w `terminal.py` (4401 brak lub zużyty bilet, 4403 niezgodny `Origin` albo za niska rola członka — odpowiednik 403 z rozdziału „Zasady wspólne tras”, 4404 brak projektu albo konto spoza przestrzeni, 4408, 4409, 4429, 1011); `Origin` musi być pochodzeniem Workspace (`workspace.danaco-nexus.pl`) |
| GET | `/terminal/commands` | `viewer` dowolnej przestrzeni | wykaz poleceń terminala (dawne `GET /api/terminal/polecenia`) |
| GET | `/code-projects/{project_id}/sessions` | `viewer` | sesje kodu projektu |
| POST | `/code-projects/{project_id}/sessions` | `editor` | nowa sesja `shared` albo `worktree` (`create_conversation`, `sesje_kodu.utworz_drzewo`; `git worktree add` w piaskownicy); tworzy rozmowę w `nexus-agent`: `POST /api/agent/v1/conversations` z `mode: "code"`, `source_app: "workspace"`, `workspace_id` (pola z `docs/architecture/agent-nexus.md`, rozdział „Trasy REST”) — wywołanie tokenem z wymiany RFC 8693 z `sub` użytkownika (rozmowa należy do użytkownika) |
| POST | `/code-sessions/{session_id}/merge` | `editor` | scalenie gałęzi sesji (`sesje_kodu.scal`, `merge --no-ff` w piaskownicy; konflikt — `merge --abort`, 409 `konflikt` z `conflict=merge_conflict` i listą plików) |
| DELETE | `/code-sessions/{session_id}` | `editor` | zamknięcie sesji, usunięcie worktree i gałęzi (`usun_drzewo`, w piaskownicy) |
| GET | `/code-projects/{project_id}/preview-url` | `viewer` | podpisany adres podglądu, 12 h |
| GET | `/code-preview/{token}/{project_id}/{path}` | brak tokenu OIDC (podpis HMAC) | podgląd w ramce z CSP `sandbox`; ważny podpis wystawiony dla innego projektu — 403 `brak-uprawnien` (`reason` = `preview_token_mismatch`) (`docs/adr/0013-security-and-gdpr.md` zasada 2 lit. f); podpis nieważny, wygasły albo brak pliku — 404 |

Wykaz szablonów aplikacji (dawne narzędzie `app_templates`) należy do `nexus-builder` (`docs/architecture/builder.md`: `GET /api/builder/v1/catalog/app-templates`, narzędzie w pakiecie `nexus_builder_agent_tools`). Okno „Nowy projekt z szablonu” czyta wykaz przez BFF Workspace: `GET /api/workspace/v1/code-templates` przekazuje żądanie do trasy Builder tokenem z wymiany RFC 8693 bez kopiowania danych (jedno źródło wykazu), a do tworzenia projektu wysyła tylko `template_id` (decyzja „Właścicielem kodu narzędzia `app_from_template` jest `workspace`”).

Przebieg agenta w sesji kodu klient uruchamia przez proxy BFF `/api/workspace/v1/agent/runs` (do `POST /api/agent/v1/runs`, token z wymiany RFC 8693; zasada jak `docs/architecture/ai.md` D-ai-1) z `conversation_id` sesji, `source_app: "workspace"`, `mode: "code"` i `context_refs: [{"app":"workspace","type":"code_session","id":"<session_id>"}]` (postać z `docs/architecture/agent-nexus.md`, rozdział „Jedna postać `context_refs`”). Agent rozwiązuje montowanie i blokadę przez trasy wewnętrzne poniżej (rozdział „Trasy wewnętrzne”); `nexus-workspace` nie uruchamia przebiegów i nie zleca zadań do `nexus-agent`.

### 4.7 Trasy wewnętrzne

| Metoda | Ścieżka | Wołający | Opis |
|---|---|---|---|
| GET | `/api/workspace/v1/internal/access?user_id=&workspace_id=` | `nexus-memory`, usługi Premium | rola konta w przestrzeni albo 404 |
| GET | `/api/workspace/v1/internal/users/{user_id}/workspaces` | `nexus-memory`, `nexus-agent` | identyfikatory przestrzeni i role (do zakresu pamięci i kontekstu) |
| GET | `/api/workspace/v1/internal/code-sessions/{session_id}/mount?user_id=` | `nexus-agent` | ścieżka katalogu roboczego (projekt albo worktree, wyłącznie z bazy), ścieżka katalogu `.git` projektu, katalog główny danych kodu (do sprawdzenia przynależności po `resolve`), nazwa projektu, rola; 404 dla obcego konta i dla roli `viewer` (przebieg zapisuje; `docs/adr/0013-security-and-gdpr.md` zasada 2 lit. e) |
| POST | `/api/workspace/v1/internal/code-sessions/{session_id}/lock` | `nexus-agent` przy starcie przebiegu | zajęcie wspólnego drzewa (`{run_id}`); 409 `konflikt`, gdy pisze inna sesja (`blokujaca_sesja`) |
| DELETE | `/api/workspace/v1/internal/code-sessions/{session_id}/lock` | `nexus-agent` przy końcu przebiegu | zwolnienie; zapasowo konsument `agent.run.completed`/`failed`/`cancelled` |
| GET | `/api/workspace/v1/internal/code-projects/{project_id}/mount?user_id=` | `nexus-agent` (narzędzia agenta działające na projekcie bez sesji, na przykład `app_from_template` z pakietu `nexus_workspace_agent_tools` ładowanego przez punkt wejścia `nexus_agent.tools`, zadanie `program` z `project_id` — `docs/architecture/agent-nexus.md`, rozdział „Rodzaje zadań — zamknięta lista `kind` (rozstrzygnięcie dla wszystkich usług)”) | katalog projektu i rola; 404 dla obcego konta |
| GET | `/api/workspace/v1/internal/resources/{resource_type}/{resource_id}/access?user_id=` | usługi `docs/architecture/agents.md`–`docs/architecture/video.md`, `nexus-agent` | ten sam kontrakt, którego `workspace` wymaga od innych (rozdział „Trasa sprawdzenia dostępu do zasobu”); `resource_type` ∈ `workspace`, `code_project`; 200 `{title, role}` albo 404 |
| GET | `/api/workspace/v1/internal/accounts/{sub}/deletion-blockers` | `nexus-home` (kontrola wstępna na ekranie usunięcia konta, przed `POST /api/identity/v1/me/deletion` — krok 1 procedury `docs/architecture/overview.md` 9.4) | `{"blockers":[{"code":"workspace_owner_with_members","workspace_id","name","kind","members":N}]}`: przestrzenie `project` i `team`, w których konto jest jedynym `owner`, a są inni członkowie; pusta lista — brak blokady; Nexus Home pokazuje listę i nie wysyła żądania usunięcia |

Usunięcie danych konta nie ma trasy: Workspace jest konsumentem `identity.account.deleted` (grupa `workspace.events`) i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/workspace` (rozdział „Kontrakt prywatności”).

Uwierzytelnianie tras wewnętrznych: token usługi (OAuth `client_credentials` z `nexus-identity`) z zakresem `nexus.workspace.internal`; każda trasa ma wykaz klientów `x-nexus-clients` (klient spoza wykazu — 403 `brak-uprawnien`); `deletion-blockers` przyjmuje wyłącznie klienta `nexus-home-service`.

### 4.8 Zdarzenia

Koperta według `docs/architecture/overview.md`, rozdział „Zdarzenia”: `id` (UUID), `type`, `data_version`, `source` (`nexus-workspace/api` albo `nexus-workspace/events` — rozstrzygnięcie wiążące „Koperta zdarzeń”), `subject` (`sub` konta albo `null`), `time` (RFC 3339 UTC), `request_id`, `data`; `org_id`, `run_id` i `traceparent` (W3C, `docs/adr/0012-observability.md`) przenoszone w `data`. `workspace_id` jest polem `data`. Kopertę buduje i sprawdza biblioteka `nexus-api-contracts` (`docs/architecture/overview.md`, załącznik „Kontrakty wspólne — treść pełna”). Wysyłka przez tabelę `event_outbox` w tej samej transakcji co zmiana (rozstrzygnięcie wiążące „Tabela wychodząca”); dostarczanie co najmniej raz; odbiorca idempotentny po `id` (tabela `processed_events`); transport szyny zdarzeń (Valkey Streams; opracowanie „Wspólne dane i synchronizacja”, `docs/adr/0004-shared-data-and-sync.md`).

| Zdarzenie emitowane | `data` | Odbiorcy |
|---|---|---|
| `workspace.workspace.created` | `workspace_id`, `kind`, `org_id`, `owner_user_id` | `nexus-memory`, `nexus-cloud`, `nexus-search` (indeks nazw) |
| `workspace.workspace.updated` | `workspace_id`, zmienione pola | `nexus-search` |
| `workspace.workspace.archived`, `workspace.workspace.restored` | `workspace_id` | `nexus-cloud` (udostępnienia tylko do odczytu), `nexus-memory` |
| `workspace.workspace.deleted` | `workspace_id`, `org_id`, `cloud_folder_id`, `memory_space_id` | `nexus-cloud`, `nexus-memory` (usunięcie przestrzeni pamięci), `nexus-agent` (wyczyszczenie `workspace_id` w rozmowach), usługi `docs/architecture/agents.md`–`docs/architecture/audio.md` (wyczyszczenie `workspace_id` w swoich obiektach) |
| `workspace.member.added` | `workspace_id`, `user_id`, `role` | powiadomienia (opracowanie „Powiadomienia w ekosystemie Nexus”, `docs/adr/0007-notifications.md`), usługi `docs/architecture/agents.md`–`docs/architecture/video.md` (zasoby organizacji — `docs/architecture/builder.md` nasłuchuje `workspace.member.removed`) |
| `workspace.member.role_changed` | `workspace_id`, `user_id`, `role_before`, `role` | usługi `docs/architecture/agents.md`–`docs/architecture/video.md` (unieważnienie pamięci podręcznej ról) |
| `workspace.member.removed` | `workspace_id`, `user_id`, `reason` (`removed`, `left`, `org_left`, `account_deleted`) | `nexus-agent` (przerwanie przebiegów w sesjach kodu tej przestrzeni), usługi `docs/architecture/agents.md`–`docs/architecture/video.md` (odebranie dostępu, `docs/architecture/builder.md` rozdz. zdarzeń odbieranych), powiadomienia (opracowanie „Powiadomienia w ekosystemie Nexus”, `docs/adr/0007-notifications.md`) |
| `workspace.invitation.sent` | `invitation_id`, `workspace_id`, `kind` (`team`, `project`), `invitee_sub` (albo `null` dla adresu bez konta — odsyłacz `/workspace/zaproszenie#token=<token>` z odpowiedzi `POST …/invitations` przekazuje zapraszający; `docs/adr/0007-notifications.md`, sprawa „Zaproszenia do przestrzeni Workspace dla adresów bez konta Nexus”); bez adresu e-mail i odsyłacza w zdarzeniu | powiadomienia (powiadomienie dla konta zaproszonego; opracowanie „Powiadomienia w ekosystemie Nexus”, `docs/adr/0007-notifications.md`), lejek z opracowania „Cennik i lejek” (`docs/adr/0014-pricing-and-funnel.md`) (`zaproszenie_wyslane` — nazwa przyjęta z `docs/architecture/wallet.md` zamiast `workspace.invitation.created` z wersji 1) |
| `workspace.invitation.accepted`, `workspace.invitation.revoked` | `invitation_id`, `workspace_id`, `user_id` | powiadomienia (opracowanie „Powiadomienia w ekosystemie Nexus”, `docs/adr/0007-notifications.md`), lejek z opracowania „Cennik i lejek” (`docs/adr/0014-pricing-and-funnel.md`) |
| `workspace.team.created`, `workspace.team.owner_transferred`, `workspace.team.dissolved` | `org_id`, `workspace_id`, `owner_user_id` | powiadomienia (opracowanie „Powiadomienia w ekosystemie Nexus”, `docs/adr/0007-notifications.md`), lejek z opracowania „Cennik i lejek” (`docs/adr/0014-pricing-and-funnel.md`) |
| `workspace.resource.attached`, `workspace.resource.detached` | `workspace_id`, `service`, `resource_type`, `resource_id`, `title` | usługa źródłowa (licznik odwołań), `nexus-agents` (wyzwalacz zdarzeniowy — zamiast `workspace.item.created`, którego `workspace` nie emituje; wymaganie zmiany do `docs/architecture/agents.md` w rozdziale „Wymagania wobec innych dokumentów”) |
| `workspace.code_project.created`, `workspace.code_project.deleted` | `workspace_id`, `project_id`, `size_bytes`, `source_kind` (`init`, `clone`, `template`; tylko `created`) | `nexus-agents` (wyzwalacz), opracowanie „Obserwowalność ekosystemu Nexus” (`docs/adr/0012-observability.md`) |
| `workspace.code_session.created`, `workspace.code_session.merged`, `workspace.code_session.closed` | `project_id`, `session_id`, `conversation_id` | `nexus-agent` |

Rozmiar projektów kodu nie idzie zdarzeniem: `nexus-workspace` raportuje go do licznika `storage.bytes` w `nexus-billing` (`PUT /usage/storage.bytes`, składowa `workspace_code`, `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Liczniki zużycia”) po każdej zmianie > 1 MB i uzgodnieniem dobowym.

| Zdarzenie odbierane | Reakcja |
|---|---|
| `identity.account.deleted` (`subject`, `data.deletion_id`, `data.organization_ids`) | konsument w grupie `workspace.events` (rozstrzygnięcie wiążące „Usunięcie konta”): usunięcie danych konta (rozdział „Kontrakt prywatności”), potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/workspace` z `{"deletion_id","result":"deleted"}` |
| `identity.account.purged` (po komplecie potwierdzeń) | kontrola obronna `privacy/residual.py`: zliczenie wierszy konta w schemacie `workspace` i katalogów kodu konta; wynik > 0 — licznik `nexus_workspace_privacy_residual_total` i alert (dane nie powinny już istnieć: kontrola wstępna zablokowała przestrzenie z innymi członkami, usunięcie usunęło resztę) |
| `identity.account.export_requested` (`subject`, `data.export_id`, `data.required_parts[]` zawiera `workspace`) | przygotowanie i zapis części eksportu (rozdział „Kontrakt prywatności”) |
| `identity.organization.membership_changed` z `role=null` | usunięcie konta z przestrzeni `team` i z przestrzeni `project` organizacji; gdy organizacja nie ma już członków (rozwiązanie) — archiwizacja przestrzeni `team`, przestrzenie `project` organizacji przechodzą do archiwum właściciela organizacji (jedyne zdarzenie organizacji — `docs/architecture/identity.md`, decyzja „Zdarzenia organizacji publikuje wyłącznie `nexus-identity`”) |
| `identity.organization.membership_changed` z `role` ≠ `null` | dodanie konta do przestrzeni `team` albo zmiana roli (`owner` — `owner`, `admin` — `admin`, `member` — `editor`); `role=owner` dla organizacji bez przestrzeni — założenie przestrzeni `team` |
| `billing.entitlements.changed` (konto traci `tier=business`) | `nexus-identity` usuwa członkostwo (zdarzenie `membership_changed` z `role=null`, obsługa wyżej); dane konta we wspólnych zasobach zostają w organizacji |
| `billing.entitlements.changed` (`nexus_active=false`) | brak zmian w danych; trasy odpowiadają 402 |
| `agent.run.completed`, `agent.run.failed`, `agent.run.cancelled` | zwolnienie blokady wspólnego drzewa (zapasowo), `code_sessions.last_run_id` |
| `agent.conversation.deleted` (`docs/architecture/agent-nexus.md`, rozdział „Zdarzenia na szynie — `agent.*`”, `conversation_id`) | `code_sessions` z tą rozmową — `status=closed`, usunięcie worktree; odwołanie `agent/conversation` w `workspace_resources` — `deleted_at` |
| `agents.definition.deleted` (`docs/architecture/agents.md`) | odwołanie `agents/definition` — `deleted_at` |
| `builder.site.deleted`, `builder.instance.deleted` (`docs/architecture/builder.md`) | odwołania `builder/site`, `builder/instance` — `deleted_at` |
| `studio.project.deleted`, `studio.asset.deleted` (`docs/architecture/studio.md`) | odwołania `studio/project`, `studio/asset` — `deleted_at` |
| `video.project.deleted` (`docs/architecture/video.md`) | odwołanie `video/project` — `deleted_at` |
| `audio.project.deleted` (`docs/architecture/audio.md` — **nie istnieje**; `docs/architecture/audio.md` emituje tylko `audio.*.completed`/`failed`) | wymaganie do `docs/architecture/audio.md` (rozdział „Wymagania wobec innych dokumentów”); do tego czasu odwołania `audio/*` sprawdzane leniwie trasą `…/access` przy wyświetleniu (404 — `deleted_at`) |
| `cloud.file.purged` (`docs/architecture/cloud.md`; `node_type` = `file` albo `folder`) | odwołania `cloud/file`, `cloud/folder` — `deleted_at`; usunięcie folderu przestrzeni — `cloud_folder_id = NULL` i ponowne założenie przy następnym wejściu (`cloud.file.deleted` = przeniesienie do kosza, odwołanie zostaje) |
| `memory.space.deleted` (`docs/architecture/memory.md`) | `memory_space_id = NULL` przestrzeni, ponowne założenie na żądanie właściciela |

Rozmowy przestrzeni: rozmowy sesji kodu zakłada `nexus-workspace` (rozdział „Moduł Kod”); pozostałe rozmowy przestrzeni czyta się z `nexus-agent` filtrem `workspace_id` albo dołącza jawnie przez `POST /resources`; zdarzenia utworzenia rozmowy nie ma.

### 4.9 Kontrakt prywatności (`docs/adr/0013-security-and-gdpr.md`, rozdziały „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i „Eksport danych (art. 15 ust. 3 i art. 20 RODO)”)

`workspace` jest odbiorcą fazy 1 procedury usunięcia konta prowadzonej przez `nexus-identity` — wiersz w tabeli **`deletion_consumers`** w `nexus-identity` (`consumer='workspace'`, `required=true`, `phase=1`) — oraz uczestnikiem eksportu koordynowanego przez `nexus-identity` (rozstrzygnięcia wiążące „Usunięcie konta” i „Eksport danych”, `docs/architecture/overview.md`, rozdział „Cykl życia konta”).

| Element kontraktu | Realizacja w `nexus-workspace` |
|---|---|
| Kontrola wstępna (przed krokiem 1) | `GET /api/workspace/v1/internal/accounts/{sub}/deletion-blockers` (rozdział „Trasy wewnętrzne”): przestrzenie `project`/`team`, w których konto jest jedynym `owner`, a mają innych członków. Właściciel przekazuje rolę (`POST /workspaces/{id}/owner`, `POST /team/owner`) albo usuwa przestrzeń; dopiero pusta lista pozwala ekranowi Nexus Home wysłać `POST /api/identity/v1/me/deletion` |
| Zatrzymanie (krok 2) | `workspace` nie ma trasy `stop-runs` (tylko `agent-nexus` i `agents`); przebiegi w sesjach kodu zatrzymuje `nexus-agent`; terminale i polecenia konta kończy cofnięcie sesji w kroku 3 (`identity:cofniete:<sid>` — bilet terminala i każde żądanie 401) oraz pkt (1) usuwania |
| Usunięcie (krok 4, konsument `identity.account.deleted`) | jedna funkcja `privacy/purge.py`, idempotentna po `deletion_id` (tabela `privacy_requests`), w kolejności „dane pochodne — dane główne”: (1) zamknięcie sesji kodu konta (`code_sessions.created_by`) i usunięcie ich worktree i gałęzi; (2) odwołanie zaproszeń wysłanych przez konto i skierowanych na jego adres; (3) usunięcie przestrzeni `personal` i `project`, w których konto jest jedynym członkiem: katalogi `code/<workspace_id>/` (przez kosz platformy, nie `unlink` w procesie), wiersze, wywołanie Cloud o usunięcie folderu tylko gdy konto Cloud jeszcze istnieje (Cloud i tak usuwa folder z kontem); (4) usunięcie wierszy `members` konta; (5) `created_by`/`added_by`/`invited_by` — `NULL` w przestrzeniach innych osób; (6) wpis `account.purged` w `audit_log` i potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/workspace` z `{"deletion_id","result":"deleted"}` |
| Czego nie usuwa | historia git przestrzeni współdzielonych (commity z imieniem i adresem autora) zostaje jako dane przestrzeni jej właściciela — **NIEZNANE — do decyzji w opracowaniu „Bezpieczeństwo i RODO ekosystemu Nexus” (`docs/adr/0013-security-and-gdpr.md`)**: przepisanie autora na „Usunięte konto” wymaga przepisania historii (`git filter-repo`) u wszystkich członków; rekomendacja: zostawić, opisać w polityce prywatności |
| Potwierdzenie | wyłącznie `POST /api/identity/v1/internal/deletions/{sub}/receipts/workspace` (także dla konta, którego składnik nie zna); przy błędzie (`cloud_unavailable`, `sandbox_unavailable`) zdarzenie nie jest potwierdzane w grupie i wraca do ponowienia; brak potwierdzenia w 24 h — `nexus-identity` publikuje zdarzenie ponownie z tym samym `deletion_id` |
| Część eksportu (konsument `identity.account.export_requested`) | pliki składane w katalogu roboczym `$TMPDIR` procesu `danaco-nexus-workspace-events`, zapisywane jako ZIP trasą `PUT /api/identity/v1/internal/exports/{id}/parts/workspace` z nagłówkiem `Repr-Digest: sha-256=…` w terminie 72 h (rozstrzygnięcie wiążące „Eksport danych”); zawartość: `workspaces.json` (przestrzenie konta i członkostwa z rolami, zaproszenia oczekujące, odwołania do zasobów — same identyfikatory i tytuły), dla każdego projektu kodu przestrzeni, której konto jest właścicielem: `code/<workspace_slug>/<project_name>.bundle` (`git bundle create <plik> --all`, wykonane w piaskownicy przez `sandbox_exec`, weryfikacja `git bundle verify`) oraz `code/<workspace_slug>/<project_name>-niezatwierdzone.zip` (pliki zmienione wobec `HEAD`, bez `.git`, bez dowiązań); dla przestrzeni, w których konto jest tylko członkiem — wyłącznie metadane; `manifest-czesci.json` z SHA-256 plików; po przyjęciu części (odpowiedź `201`) pliki robocze usuwane |
| Retencja | przestrzenie `deleted` fizycznie po 30 dniach od `deleted_at` (zadanie `retencja`, metryka `nexus_workspace_retention_deleted_total`); po utracie Premium oś czasu `docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”, wspólna dla usług Premium: 90 dni tylko do odczytu i eksportu, powiadomienia w dniu 0, 60, 76 i 89, usunięcie danych usługi w dniu 90 (zadanie `retencja`, wpis `tenant.purged` w `audit_log`); dotyczy przestrzeni `personal` i `project` bez innych członków z aktywnym Premium — przestrzeń z takimi członkami przechodzi wcześniej przez przekazanie właściciela (powiadomienie w dniu 0 wskazuje kandydatów) |

## 5. Model danych


**Baza i schemat:** osobna baza `nexus_workspace` na instancji PostgreSQL z `platforma` (rozstrzygnięcie wiążące „Porty”, `docs/architecture/overview.md`, rozdział „Konwencja środowisk (jedna dla 26 składników)”; bazy przedsionków `nexus_workspace_test` i `nexus_workspace_przedsionek` bez dostępu do produkcji), w niej schemat `workspace` z tabelą `workspace.audit_log` (`docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)”). Złączenia między składnikami nie występują (`audit_forwarder` przekazuje wpisy do `platform.audit_log` przez API `nexus-platform`). Role: `nexus_workspace_app` (DML, bez DDL, bez `BYPASSRLS`), `nexus_workspace_migrator` (DDL), `nexus_workspace_maintenance` (retencja, usuwanie, pseudonimizacja `audit_log`).

Izolacja w bazie (`docs/adr/0013-security-and-gdpr.md`, rozdział „Zasady”, pkt 4, druga granica obok warunków w `db/repo.py`): RLS na `workspaces`, `members`, `invitations`, `workspace_resources`, `code_projects`, `code_sessions`; na początku transakcji żądania `SET LOCAL app.sub = '<sub>'`; polityka odczytu `EXISTS (SELECT 1 FROM workspace.members m WHERE m.workspace_id = <tabela>.workspace_id AND m.user_id = current_setting('app.sub')::uuid)` (dla `workspaces` po `id`; dla `invitations` dodatkowo dopasowanie `email` z tokenu przy podglądzie — przez funkcję `SECURITY DEFINER` o wąskim zakresie). Tabele bez kolumny `user_id` wpisane do wykazu wyjątków kontroli jakości `docs/adr/0013-security-and-gdpr.md`, rozdział „Zasady”, pkt 3, z uzasadnieniem „dane przestrzeni; właściciel `owner_user_id`, dostęp przez `members`”.

| Tabela | Kolumny (typ) | Klucze i indeksy |
|---|---|---|
| `workspaces` | `id uuid`, `kind text` (`personal`, `team`, `project`), `org_id uuid null`, `owner_user_id uuid`, `name varchar(120)`, `slug varchar(64)`, `description text`, `status text` (`active`, `archived`, `deleted`), `cloud_folder_id text null`, `memory_space_id uuid null` (identyfikator `memory.spaces`), `created_at`, `updated_at`, `archived_at null`, `deleted_at null` | PK `id`; UNIQUE (`owner_user_id`) WHERE `kind='personal'`; UNIQUE (`org_id`) WHERE `kind='team'`; UNIQUE (`org_id`, `slug`) WHERE `org_id IS NOT NULL`; UNIQUE (`owner_user_id`, `slug`) WHERE `org_id IS NULL`; INDEX (`org_id`); CHECK `kind='team'` — `org_id IS NOT NULL` |
| `members` | `workspace_id uuid`, `user_id uuid`, `org_id uuid null` (kopia z przestrzeni do filtrów), `role text` (`owner`, `admin`, `editor`, `viewer`), `source text` (`creator`, `invitation`, `org_sync`, `migration`), `added_by uuid null`, `joined_at` | PK (`workspace_id`, `user_id`); FK `workspace_id` — `workspaces.id` ON DELETE CASCADE; INDEX (`user_id`); UNIQUE (`workspace_id`) WHERE `role='owner'` (dokładnie jeden właściciel) |
| `invitations` | `id uuid`, `token_hash char(64)`, `workspace_id uuid`, `email varchar(320)` (małe litery), `role text`, `invited_by uuid`, `expires_at`, `accepted_at null`, `accepted_by null`, `revoked_at null`, `created_at` | PK `id`; UNIQUE `token_hash`; FK `workspace_id` ON DELETE CASCADE; UNIQUE (`workspace_id`, `email`) WHERE `accepted_at IS NULL AND revoked_at IS NULL`; INDEX (`email`) |
| `workspace_resources` | `id uuid`, `workspace_id uuid`, `service text` (`agent`, `ai`, `memory`, `cloud`, `builder`, `studio`, `video`, `audio`, `agents`), `resource_type text`, `resource_id text`, `title varchar(200)`, `added_by uuid`, `created_at`, `deleted_at null` | PK `id`; FK `workspace_id` ON DELETE CASCADE; UNIQUE (`workspace_id`, `service`, `resource_type`, `resource_id`); INDEX (`service`, `resource_type`, `resource_id`) — wyszukiwanie odwrotne przy zdarzeniach usunięcia |
| `code_projects` | `id uuid`, `workspace_id uuid`, `name varchar(64)` (wzorzec `PROJECT_NAME`), `default_branch varchar(255)`, `origin_url varchar(500) null`, `status text` (`creating`, `ready`, `failed`, `deleted`), `size_bytes bigint`, `created_by uuid`, `created_at`, `updated_at`, `deleted_at null` | PK `id`; FK `workspace_id` ON DELETE CASCADE; UNIQUE (`workspace_id`, `name`) WHERE `deleted_at IS NULL` |
| `code_sessions` | `id uuid`, `code_project_id uuid`, `conversation_id uuid` (rozmowa w `nexus-agent`), `mode text` (`shared`, `worktree`), `branch varchar(255)`, `base_branch varchar(255)`, `worktree_path varchar(255) null` (względna, `.nexus-sesje/<id>`), `status text` (`open`, `merged`, `closed`), `active_run_id uuid null`, `last_run_id uuid null`, `created_by uuid`, `created_at`, `closed_at null` | PK `id`; FK `code_project_id` ON DELETE CASCADE; UNIQUE `conversation_id`; INDEX (`code_project_id`); INDEX (`code_project_id`) WHERE `mode='shared' AND active_run_id IS NOT NULL` (blokada wspólnego drzewa) |
| `audit_log` | model `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)”, bez zmian: `id uuid` (v7), `time timestamptz`, `component text` (= `workspace`), `action text`, `outcome text` (`success`, `denied`, `failed`), `actor_type text` (`user`, `agent_run`, `operator`, `system`), `actor_id text null`, `subject_sub text`, `org_id uuid null`, `run_id uuid null`, `request_id text`, `target_type text`, `target_id text`, `details jsonb` (schemat per `action`), `ip_prefix cidr null`, `auth_context jsonb`, `prev_hash bytea`, `entry_hash bytea`, `forwarded_at timestamptz null` | PK `id`; INDEX (`subject_sub`, `time` DESC); INDEX (`action`, `time`); INDEX (`forwarded_at`) WHERE `forwarded_at IS NULL`; `nexus_workspace_app`: tylko `INSERT`, `SELECT`; wpis w tej samej transakcji co działanie; zapis przez `nexus_security.audit`. `workspace_id` przestrzeni w `target_id` (`target_type='workspace'`) albo w `details.workspace_id` |
| `event_outbox` | `id uuid` (= `id` koperty), `stream text`, `envelope jsonb` (cała koperta według załącznika „Koperta zdarzeń i publikacja” w `docs/architecture/overview.md`, zapis biblioteką szyny `events-*`), `attempts int`, `last_error text null`, `created_at`, `published_at null` (rozstrzygnięcie wiążące „Tabela wychodząca”) | PK `id`; INDEX (`created_at`) WHERE `published_at IS NULL` |
| `processed_events` | `group_name text`, `event_id uuid`, `processed_at` | PK (`group_name`, `event_id`); czyszczenie wpisów starszych niż 30 dni (`docs/architecture/overview.md` 10.4) |
| `privacy_requests` | `id uuid`, `kind text` (`purge`, `export`), `correlation_id uuid` (`deletion_id` albo `export_id`), `user_id uuid`, `status text` (`running`, `done`, `failed`), `counts jsonb`, `error_code text null`, `created_at`, `finished_at null` | PK `id`; UNIQUE (`kind`, `correlation_id`) — idempotencja handlerów; retencja 30 dni po zakończeniu |

Role w przestrzeni:

| Czynność | `viewer` | `editor` | `admin` | `owner` |
|---|---|---|---|---|
| odczyt przestrzeni, zasobów, plików, kodu | tak | tak | tak | tak |
| zapis plików, kod, sesje, polecenia, dołączanie zasobów | — | tak | tak | tak |
| zaproszenia, role (bez `owner`), usuwanie członków, usuwanie projektów kodu | — | — | tak | tak |
| archiwizacja, usunięcie przestrzeni, przekazanie właściciela | — | — | — | tak |

Przestrzeń `team`: właściciel organizacji = `owner`, pozostali członkowie organizacji = `editor` (odpowiednik `czlonek`), rolę może podnieść `owner`.

Katalog `action` w `workspace.audit_log` (`docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)”, plus rozszerzenie do potwierdzenia przez `docs/adr/0013-security-and-gdpr.md`):

| `action` | Kiedy | `target_type` / `target_id` | `details` (bez treści) |
|---|---|---|---|
| `workspace.deleted` | `DELETE /workspaces/{id}`, purge | `workspace` / `workspace_id` | `kind`, `members`, `code_projects` |
| `member.removed` | usunięcie członka, wyjście, `org_left`, `account_deleted` | `workspace` / `workspace_id` | `user_id`, `reason`, `role` |
| `ownership.transferred` | `POST /workspaces/{id}/owner`, `POST /team/owner` | `workspace` / `workspace_id` | `from_user_id`, `to_user_id` |
| `code_project.deleted` (rozszerzenie) | `DELETE /code-projects/{id}` | `code_project` / `project_id` | `workspace_id`, `size_bytes` |
| `team.dissolved` (rozszerzenie) | `DELETE /team`, konsument `billing.subscription.changed` | `organization` / `org_id` | `members`, `reason` (`owner_request`, `plan_changed`) |
| `account.purged` (rozszerzenie) | `purge` | `account` / `user_id` | `deletion_id`, liczby usuniętych wierszy |

`actor_type`: `user` dla tras użytkownika, `system` dla konsumentów zdarzeń i `purge`, `operator` dla tras panelu operatora (brak w tym składniku). Wpisy `outcome=denied` tylko dla odmów działań nieodwracalnych z powodu stanu (na przykład właściciel bez przekazania), nie dla 404.

## 6. Zależności od innych składników


| Składnik | Co dostarcza | Krok `workspace`, który czeka |
|---|---|---|
| `tozsamosc` (`nexus-identity`) | JWKS, zakres `nexus.workspace`, tokeny usług, API organizacji (rozdział „Koordynacja z organizacjami”), procedura usunięcia konta i eksportu (`docs/architecture/overview.md`, rozdział „Cykl życia konta”): wiersz `workspace` w `deletion_consumers`, zdarzenia `identity.account.deleted`, `identity.account.purged`, `identity.account.export_requested`, trasy `receipts/workspace` i `parts/workspace`; zdarzenie organizacji `identity.organization.membership_changed` (jedyne — `docs/architecture/identity.md`, decyzja „Zdarzenia organizacji publikuje wyłącznie `nexus-identity`”) | „auth.py i access.py”, „Zespół organizacji Business”, „Kontrakt prywatności” |
| `platnosci` (`nexus-billing`) | migawka `tier` (plan `business` dla zespołu), `billing.entitlements.changed`, uprawnienie `workspace.terminals_concurrent`, licznik `storage.bytes` ze składową `workspace_code` | „Zespół organizacji Business”, „Kod — magazyn i odczyt/zapis”, „Wykonanie kodu użytkownika w nexus-workspace” |
| `platforma` (`nexus-platform`) | baza `nexus_workspace` i role (`_app`, `_migrator`, `_maintenance`), katalog danych, jednostki i `systemd --user` z delegacją cgroup, plasterek `nexus-workspace-sandbox.slice`, potok `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, pakiety `nexus-security` (`audit`, `isolation`) i `nexus-api-contracts` (tabela kodów, koperta zdarzeń), magazyn `platform.audit_log` | „Repozytorium nexus-ai/kod (moduł packages/workspace)”, „Baza nexus_workspace, schemat workspace”, „Przestrzenie i członkowie”, „Potok wydań” |
| `home` (`nexus-home`) | kontekst powłoki (krok „Kontekst powłoki i API wewnętrzne powłoki” w plan wykonawczy `home` (poza repozytorium)), kontrola wstępna `GET /api/home/v1/account/deletion/preflight` wołająca `deletion-blockers`, `components.lock.json` | „Kontrakt prywatności”, „Potok wydań” |
| `design` (`nexus-design`) | komponenty (`Button`, `Dialog`, `Menu`, `Sheet`, ikony), powłoka z panelami (dziś `shell/panele`) | „Interfejs aplikacji Workspace w powłoce Nexus Home i BFF” |
| `cloud` (`nexus-cloud`) | folder przestrzeni, udostępnienia użytkownikom i trasa dostępu (rozdziały „Trasa sprawdzenia dostępu do zasobu” oraz „Nexus Cloud — folder przestrzeni i udostępnienia”) | „Folder w Cloud i przestrzeń pamięci w Memory przy zakładaniu” |
| `agent-nexus` (`nexus-agent`, `docs/architecture/agent-nexus.md`) | biblioteka `nexus_agent_sandbox` (wymagania dla piaskownicy z `docs/adr/0013-security-and-gdpr.md`), przebiegi i rozmowy (`workspace_id`, filtr listy), wołanie `mount`/`lock`, zdarzenia `agent.run.*`, `agent.conversation.deleted`, komponenty rozmowy (dziś `runState`, `components/Turns`), mechanizm pakietów narzędzi — punkt wejścia `nexus_agent.tools` (`docs/architecture/agent-nexus.md`, decyzja „Punkty wejścia pakietów: `nexus_agent.tools`, `nexus_agent.modes`, `nexus_agent.routers`”, rejestr w kroku „Rejestr narzędzi z pakietów składników”) | „Kod — magazyn i odczyt/zapis” (biblioteka z kroku „Pakiety klienckie i biblioteka piaskownicy”), „Sesje kodu”, „Wykonanie kodu użytkownika w nexus-workspace”, „Interfejs aplikacji Workspace w powłoce Nexus Home i BFF”, „Projekt z szablonu aplikacji i pakiet narzędzi agenta” (rejestr pakietów z kroku „Rejestr narzędzi z pakietów składników”) |
| `memory` (`nexus-memory`, `docs/architecture/memory.md`) | przestrzeń pamięci `memory_space_id` z dostępem z członkostwa i trasa dostępu (rozdziały „Trasa sprawdzenia dostępu do zasobu” oraz „Nexus Memory — przestrzeń pamięci (uzgodnienie z `docs/architecture/memory.md`)”) | „Folder w Cloud i przestrzeń pamięci w Memory przy zakładaniu” |
| `builder`, `studio`, `video`, `audio`, `agents` (`docs/architecture/agents.md`–`docs/architecture/audio.md`) | trasa sprawdzenia dostępu do zasobu (rozdział „Trasa sprawdzenia dostępu do zasobu”) i zdarzenia usunięcia | „Zasoby” (blokująca) |
| `builder` (`docs/architecture/builder.md`) | wykaz szablonów `GET /api/builder/v1/catalog/app-templates`, archiwum `GET /api/builder/v1/internal/app-templates/{template_id}/archive` (`tar.zst`, `Repr-Digest`), zakres `nexus.builder.internal` z klientem `nexus-workspace-service` na liście `x-nexus-clients` | „Projekt z szablonu aplikacji i pakiet narzędzi agenta” |
| `docs/adr/0013-security-and-gdpr.md` („Bezpieczeństwo i RODO ekosystemu Nexus”) | testy wymagań „`.git` bez zapisu” i „git w piaskownicy” oraz kontrakt prywatności; krok „Wymagania dla piaskownicy Agenta Nexus” (piaskownica w `nexus-agent`) jako warunek kroku „Piaskownica operacji kodu w Workspace” | „Kod — magazyn i odczyt/zapis”, „Sesje kodu”, „Kontrakt prywatności” |
| r04 | szyna zdarzeń Valkey Streams | „Przestrzenie i członkowie” |
| r07 | powiadomienia z zaproszeń dla kont istniejących; e-mail do adresu bez konta tylko po decyzji właściciela w sprawie „Zaproszenia do przestrzeni Workspace dla adresów bez konta Nexus” | „Zaproszenia do przestrzeni project” |

### 6.1 Trasa sprawdzenia dostępu do zasobu — zależność blokująca kroku „Zasoby”

Kontrakt wymagany od każdej usługi, której zasoby można dołączyć do przestrzeni: `GET /api/<id>/v1/internal/resources/{resource_type}/{resource_id}/access?user_id=` (token usługi `client_credentials`, zakres `nexus.<id>.internal`) — 200 `{"title":"…","owner_user_id":"…"}`, gdy konto ma dostęp do zasobu, albo 404 (brak zasobu lub brak dostępu, bez rozróżnienia). Usługa źródłowa przy odczycie zasobu przez członka przestrzeni pyta zwrotnie `GET /api/workspace/v1/internal/access?user_id=&workspace_id=` — dostęp do zasobu dołączonego wynika z członkostwa, zasób nie jest kopiowany. Trasę wymienia kontrakt `docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami” (klient `nexus-workspace-service`).

| Usługa | Dokument | `resource_type` | Zdarzenie usunięcia | Trasa `…/access` |
|---|---|---|---|---|
| `nexus-agent` | `docs/architecture/agent-nexus.md` | `conversation` | `agent.conversation.deleted` | `docs/architecture/agent-nexus.md`, rozdział „Trasy REST” |
| `nexus-agents` | `docs/architecture/agents.md` | `definition`, `automation` | `agents.definition.deleted` (jest); `agents.automation.deleted` brak | trasa brak — wymaganie |
| `nexus-builder` | `docs/architecture/builder.md` | `site`, `instance` | `builder.site.deleted`, `builder.instance.deleted` (są) | trasa brak — wymaganie |
| `nexus-studio` | `docs/architecture/studio.md` | `project`, `asset` | `studio.project.deleted`, `studio.asset.deleted` (są) | trasa brak — wymaganie |
| `nexus-video` | `docs/architecture/video.md` | `project` | `video.project.deleted` (jest) | trasa brak — wymaganie |
| `nexus-audio` | `docs/architecture/audio.md` | `project` | brak — wymaganie `audio.project.deleted` | trasa brak — wymaganie |
| `nexus-memory` | `docs/architecture/memory.md` | `project`, `item` | `memory.item.deleted` | `docs/architecture/memory.md`, rozdział „Trasy `/api/memory/v1`” |
| `nexus-cloud` | `docs/architecture/cloud.md` | `file`, `folder` | `cloud.file.purged` | `docs/architecture/cloud.md`, rozdział „Trasy usługowe i wewnętrzne (token usługowy, port wewnętrzny)” |

Postępowanie: krok „Zasoby” dostarcza katalog typów zasobów (`resources/registry.py`) z flagą „usługa gotowa”; typ usługi bez trasy nie jest dostępny w interfejsie dołączania. Kryterium kroku „Zasoby” jest liczone dla każdej usługi osobno; krok uznaje się za zakończony, gdy przechodzi co najmniej dla `cloud` i `nexus-agent`, a pozostałe wchodzą przyrostowo bez zmian w `workspace`.

### 6.2 Nexus Cloud — folder przestrzeni i udostępnienia

Folder `Nexus/Workspace/<nazwa przestrzeni>/` właściciela zakłada `nexus-workspace` istniejącą trasą `POST /api/cloud/v1/internal/users/{sub}/folders` (`docs/architecture/cloud.md`). Udostępnienie folderu członkom: `POST /api/cloud/v1/internal/users/{sub}/user-shares` `{path, share_with_sub, permission: read|edit}` — `{share_id}` oraz `DELETE /api/cloud/v1/internal/users/{sub}/user-shares/{share_id}` (udział Nextcloud typu użytkownik). Odwzorowanie ról: `viewer` — `read`, `editor`/`admin`/`owner` — `edit`. Wywołania z konsumenta własnych zdarzeń `workspace.member.*` (ponawianie, bez blokowania transakcji członkostwa). Trasy w `docs/architecture/cloud.md`, rozdział „Trasy usługowe i wewnętrzne (token usługowy, port wewnętrzny)” (krok „Trasy usługowe dla aplikacji” w plan wykonawczy `cloud` (poza repozytorium)).

### 6.3 Nexus Memory — przestrzeń pamięci (uzgodnienie z `docs/architecture/memory.md`)

| Element | Ustalenie |
|---|---|
| Obiekt | przestrzeń pamięci `memory.spaces` (`memory_space_id`) z `workspace_id`, `kind` (`team`/`project`), `org_id`, `owner_user_id`; elementy i projekty pamięci z `space_id`; kolekcja Qdrant `memory_space_<hex>` (`docs/architecture/memory.md`, rozdziały „PostgreSQL — schemat `memory`” i „Qdrant — kolekcje per użytkownik i przestrzeń”) |
| Kto zakłada | `nexus-workspace` w konsumencie `workspace.workspace.created` wywołuje `POST /api/memory/v1/internal/spaces` `{workspace_id, kind, org_id, owner_user_id}` tokenem usługi (`client_credentials`); trasa idempotentna po `workspace_id`, zwraca `memory_space_id`; przestrzeń `personal` nie ma przestrzeni pamięci (korzysta z pamięci osobistej właściciela) |
| Członkowie | dostęp z członkostwa: Memory odwzorowuje `workspace.member.added`, `workspace.member.role_changed`, `workspace.member.removed` w `space_members` (`owner`/`admin`/`editor` — `write`, `viewer` — `read`; utrata dostępu ≤ 5 s); uzgadnianie dobowe `PUT /api/memory/v1/internal/spaces/{space_id}/members/{user_id}` i `GET /api/workspace/v1/internal/users/{user_id}/workspaces`; członkowie spoza organizacji mają dostęp na tych samych zasadach co członkowie organizacji |
| Usunięcie i archiwizacja | `workspace.workspace.deleted` (`memory_space_id`) — Memory usuwa przestrzeń pamięci z elementami i kolekcją (`memory.space.deleted`); `workspace.workspace.archived` — przestrzeń pamięci tylko do odczytu |

### 6.4 Wymagania wobec innych dokumentów

| Dokument | Wymaganie Workspace | Krok `workspace` |
|---|---|---|
| `docs/architecture/agent-nexus.md` | koło `nexus_agent_sandbox` z `packages/sandbox/` z profilami `git_read` i `git_write` (lekki `bwrap` dla gita: bez sieci, `--clearenv`, repozytorium tylko do odczytu albo jedyną ścieżką zapisywalną, flagi wymagania „git w piaskownicy” z `docs/adr/0013-security-and-gdpr.md`) i testem kontraktowym API w obu repozytoriach (decyzja „Jedna biblioteka piaskownicy dla `nexus-workspace`”); krok „Pakiety klienckie i biblioteka piaskownicy” | „Kod — magazyn i odczyt/zapis” |
| `docs/architecture/agent-nexus.md` | rejestr ładuje `nexus_workspace_agent_tools` (punkt wejścia `nexus_agent.tools`) z narzędziem `app_from_template` (decyzja „Właścicielem kodu narzędzia `app_from_template` jest `workspace`”) | „Projekt z szablonu aplikacji i pakiet narzędzi agenta” |
| `docs/architecture/agent-nexus.md` | przebieg trybu `code` bierze ścieżki z `GET /api/workspace/v1/internal/code-sessions/{id}/mount`, otwiera `.git` przez deskryptor (wymaganie „`.git` bez zapisu” z `docs/adr/0013-security-and-gdpr.md`), woła `…/lock` przy starcie i końcu; worktree zakłada i usuwa wyłącznie `workspace` (krok „Izolacja trybu Kod i przeglądarki”) | „Sesje kodu” |
| `docs/architecture/agent-nexus.md` | filtr `workspace_id` w `GET /api/agent/v1/conversations`; trasa `GET /api/agent/v1/internal/resources/conversation/{id}/access` (`docs/architecture/agent-nexus.md`, rozdział „Trasy REST”) | „Zasoby”, „Interfejs aplikacji Workspace w powłoce Nexus Home i BFF” |
| `docs/architecture/memory.md` | przestrzenie pamięci (rozdział „Nexus Memory — przestrzeń pamięci (uzgodnienie z `docs/architecture/memory.md`)”, krok „Przestrzenie pamięci Workspace” w plan wykonawczy `memory` (poza repozytorium)); trasa `GET /api/memory/v1/internal/resources/{project\|item}/{id}/access` | „Folder w Cloud i przestrzeń pamięci w Memory przy zakładaniu”, „Zasoby” |
| `docs/architecture/cloud.md` | trasy `user-shares` (rozdział „Nexus Cloud — folder przestrzeni i udostępnienia”) i `GET /api/cloud/v1/internal/resources/{file\|folder}/{id}/access` (`docs/architecture/cloud.md`, rozdział „Trasy usługowe i wewnętrzne (token usługowy, port wewnętrzny)”, krok „Trasy usługowe dla aplikacji”) | „Folder w Cloud i przestrzeń pamięci w Memory przy zakładaniu”, „Zasoby” |
| `docs/architecture/agents.md` | wyzwalacze zdarzeniowe `workspace.resource.attached` (filtr `data.service`, `data.resource_type`) i `workspace.code_project.created`; trasa `…/access`; zdarzenie `agents.automation.deleted` | „Zasoby” |
| `docs/architecture/builder.md`, `docs/architecture/studio.md`, `docs/architecture/video.md`, `docs/architecture/audio.md` | trasa `…/access`; zdarzenie usunięcia projektu (`audio.project.deleted`) | „Zasoby” |
| `docs/architecture/builder.md` | narzędzie `app_from_template` wyłącznie w pakiecie `nexus_workspace_agent_tools`; Builder: `app_templates`, katalog `GET /api/builder/v1/catalog/app-templates` i archiwum `GET /api/builder/v1/internal/app-templates/{id}/archive` (decyzja „Właścicielem kodu narzędzia `app_from_template` jest `workspace`”) | „Projekt z szablonu aplikacji i pakiet narzędzi agenta” |
| `docs/adr/0013-security-and-gdpr.md` | kody odpowiedzi (za niska rola członka — 404, decyzja „Nie-członek przestrzeni i członek z za niską rolą — 404”); git w profilach `nexus_agent_sandbox`, bez osobnego modułu piaskownicy w `nexus-security` (decyzja „Jedna biblioteka piaskownicy dla `nexus-workspace`”); krok „Piaskownica operacji kodu w Workspace” wyłącznie kryterium kroków „Kod — magazyn i odczyt/zapis” oraz „Sesje kodu”, nakład netto 0 (decyzja „Nakład pracy opisanej w kroku „Piaskownica operacji kodu w Workspace” wnosi do planu głównego `workspace`”); katalog z rozdziału „Katalog działań rejestrowanych (minimum)” w `docs/adr/0013-security-and-gdpr.md` dla `workspace` rozszerzony o `code_project.deleted`, `team.dissolved`, `account.purged` | „auth.py i access.py”, „Przestrzenie i członkowie”, „Kod — magazyn i odczyt/zapis” |
| `docs/architecture/identity.md` | trasy `POST`, `DELETE /api/identity/v1/internal/organizations/{id}/members[/{sub}]` dla `nexus-workspace-service` (rozdział „Koordynacja z organizacjami”); wymiana tokenu RFC 8693 dla `nexus-workspace-service`; zakres `nexus.workspace.internal`; wiersz `workspace` w `deletion_consumers` (`required=true`, faza 1) | „Zespół organizacji Business”, „Folder w Cloud i przestrzeń pamięci w Memory przy zakładaniu”, „Kontrakt prywatności” |
| `docs/architecture/billing.md` | `GET /api/billing/v1/entitlements/{sub}` (`tier`); cecha `workspace.terminals_concurrent`; składowa `workspace_code` licznika `storage.bytes` | „Zespół organizacji Business”, „Kod — magazyn i odczyt/zapis”, „Wykonanie kodu użytkownika w nexus-workspace” |
| `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna” | baza `nexus_workspace` ze schematem `workspace` (decyzja „Osobna baza `nexus_workspace` na wspólnej instancji PostgreSQL”); plasterek `nexus-workspace-sandbox.slice`; kontrola zgodności wersji `nexus_agent_sandbox` w budowie głównej; `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) jako jedyny plik przypiętych wersji (decyzja „Plik przypiętych wersji składników: `components.lock.json`”) | „Baza nexus_workspace, schemat workspace”, „Potok wydań” |

## 7. Migracja kodu


| Ścieżka źródłowa (`nexus-ai`) | Miejsce docelowe | Rodzaj |
|---|---|---|
| `backend/nexus/models/grupy.py` `Grupa` | — (nie przechodzi: brak płacących Grup, organizacje Business powstają od nowa przez weryfikację domeny; dziś 0 wierszy) | wygasić |
| `models/grupy.py` `CzlonekGrupy` | — (jak wyżej) | wygasić |
| `models/grupy.py` `ZaproszenieGrupy` | — (jak wyżej; odsyłacze `/portal/grupa?zaproszenie=` — 301 na ofertę planu Business) | wygasić |
| `platnosci/grupy.py`: `zaloz`, `zapros`, `podglad_zaproszenia`, `przyjmij`, `_zaproszenie_do_przyjecia`, `usun_czlonka`, `przekaz_zalozyciela`, `rozwiaz`, `czlonkowie`, `czlonkowie_do_odlaczenia`, `odsylacz_zaproszenia`, `zaproszenia_oczekujace` | `nexus-workspace` `team/saga.py`, `invitations/service.py`, `workspaces/service.py` | przenieść (z podziałem zapisu na trzy usługi) |
| `platnosci/grupy.py`: `rozwiaz_po_zmianie_planu` | konsument `billing.subscription.changed` w `nexus-workspace` `events/consumers.py` | przenieść |
| `platnosci/grupy.py`: `konto_rozliczeniowe`, `miejsca_grupy`, `miejsca_planu`, `oplacony_plan_grupy`, `subskrypcja_grupy`, `plan_grupy_czlonka`, `konta_wspolnego_limitu_zadan`, `PLAN_GRUPY` | `nexus-billing` (`docs/architecture/billing.md` część P) | poza zakresem `workspace` |
| `api/modules/grupy.py` | `nexus-workspace` `team/api.py`, `invitations/api.py` | przenieść |
| `api/modules/grupy.py` `_uzgodnij_chmure` | `nexus-cloud` jako konsument `billing.entitlements.changed` | wygasić w `workspace` |
| `platnosci/powiadomienia.py`: `zaproszenie_do_grupy`, `grupa_opuszczona`, `grupa_nowy_zalozyciel` | szablony wiadomości w opracowaniu „Powiadomienia w ekosystemie Nexus” (`docs/adr/0007-notifications.md`), wyzwalane zdarzeniami `workspace.invitation.sent`, `workspace.member.removed`, `workspace.team.owner_transferred` | wydzielić |
| `frontend/src/platnosci/Grupa.tsx` | wzorzec ekranu zespołu dla `nexus-workspace/apps/web/src/team/` | wzorzec |
| `frontend/src/platnosci/ZmianaPlanuGrupy.tsx` | `nexus-billing` (interfejs zmiany planu) | poza zakresem `workspace` |
| `backend/tests/test_grupy.py` | przypadki zaproszeń, składu, przekazania, rozwiązania — `nexus-workspace/tests/test_team.py`, `test_invitations.py`; przypadki miejsc i rozliczeń — `nexus-billing` | wydzielić |
| `api/modules/kod.py` (trasy) | `nexus-workspace` `code/api.py` (adresy po `project_id`, rozdział „Moduł Kod”) | przenieść |
| `api/modules/kod.py`: `run_git`, `parse_status`, `_has_head`, `_branch`, `_limited` | `code/git.py`; wywołanie przez `code/sandbox_exec.py` w `bwrap` ze środowiskiem z rozdziału „Model wykonania terminala, poleceń, klonu i gita” zamiast `dict(os.environ)` (`kod.py` w. 191–205); `_branch` czyta `HEAD` przez `git symbolic-ref` w piaskownicy, nie przez odczyt pliku z podążaniem za dowiązaniem (naprawa) | przenieść i zmienić |
| `api/modules/kod.py`: `_porownaj_i_zapisz`, `_wartosc_if_match`, `_write_zip`, `_wpis`, `_bezpieczna_nazwa`, `_dozwolona_sciezka`, `_zastrzezona` | `code/files.py`; zamek procesowy `_zamek_zapisu` zastąpiony blokadą pliku (`fcntl`) per projekt — działa przy kilku procesach API | przenieść |
| `api/modules/kod.py`: `_rozbierz`, `_znak_powloki_poza_cudzyslowem`, `_poza_projektem`, `DOZWOLONE_PROGRAMY`, `_przepustnica` | `code/commands.py`; przepustnica z pamięci procesu do Valkey (klucz na konto) | przenieść |
| `api/modules/kod.py`: `_w_piaskownicy`, `uruchom_polecenie` (wykonanie), `_klonuj` (wykonanie) | `code/sandbox_exec.py`, `code/commands.py`, `code/clone.py` w `nexus-workspace` na bibliotece `nexus_agent_sandbox` (rozdział „Model wykonania terminala, poleceń, klonu i gita”, decyzje „Terminal interaktywny, pojedyncze polecenia, klon i wszystkie operacje git serwera na repozytoriach użytkownika wykonuje `nexus-workspace` we własnych procesach” oraz „Jedna biblioteka piaskownicy dla `nexus-workspace`”; git przez profile `git_read`/`git_write`); usunięta ścieżka „bez piaskownicy” | przenieść i zmienić |
| `api/health` i `terminal_dostepny` (stan piaskownicy) | `health.py`: `/health/live`, `/health/ready` z kontrolą `sandbox` (`docs/adr/0012-observability.md`) | przenieść i zmienić |
| `api/modules/kod.py`: `validate_clone_url`, `name_from_url`, `OPCJE_KLONU`, `ZMIENNE_GITA` | `code/clone.py` | przenieść |
| `api/modules/terminal.py` (cały moduł: `Sesja`, `Polaczenie`, `_petla_wejscia`, `_przygotuj_dom`, `sciezka_programow`, `_srodowisko_systemd`, `_sprawdz_systemd`, `terminal_dostepny`, `_limit_terminali`, `_origin_dozwolony`, trasa `/polecenia`) | `code/terminal.py` w jednostce `danaco-nexus-workspace-terminal`; `_konto` (ciasteczko sesji) zastąpione biletem z `POST …/terminal-tickets`; `nexus.agent.piaskownica` — `nexus_agent_sandbox`; `_limit_terminali` z uprawnienia `workspace.terminals_concurrent` | przenieść i zmienić (zgodnie z `docs/architecture/agent-nexus.md` i `docs/architecture/ai.md`) |
| `frontend/src/terminal/*` (12 plików, 6 testów), `frontend/src/shell/panele/PanelTerminala.tsx` | `nexus-workspace/apps/web/src/terminal/`; `polaczenie.ts` pobiera bilet przed połączeniem | przenieść |
| `backend/nexus/tools/aplikacje.py` (`app_templates`, `app_from_template`, `_szablony`, `_katalog_szablonu`, `_pomijany`) | `app_templates`, `_szablony`, `_katalog_szablonu` — `nexus-builder` (`catalog.py`, `packages/agent-tools/catalog.py`; `docs/architecture/builder.md`, rozdział „Interfejsy”); `app_from_template` — pakiet `nexus_workspace_agent_tools` (`apps/api/nexus_workspace/agent_tools/`) ładowany przez `nexus-agent` przez punkt wejścia **`nexus_agent.tools`** (`docs/architecture/agent-nexus.md`, rozdział „Repozytorium i moduły”, decyzja „Punkty wejścia pakietów: `nexus_agent.tools`, `nexus_agent.modes`, `nexus_agent.routers`”), wołający `POST /api/workspace/v1/workspaces/{id}/code-projects` z `source={"kind":"template","template_id"}` tokenem przebiegu; kopia plików (`_pomijany`: bez `node_modules` i `.git`) — `code/templates.py`, który rozpakowuje archiwum z Builder w `sandbox_exec` | wydzielić (decyzja „Właścicielem kodu narzędzia `app_from_template` jest `workspace`”; `docs/architecture/agent-nexus.md`, decyzja „Przypisania sporne”) |
| `backend/nexus/tools/srodowisko.py` (maszyny stref) | zostaje w `nexus-agent` (`tools/core/`, `docs/architecture/agent-nexus.md`); `workspace` może zlecać `kind=vm_session` (`docs/architecture/agent-nexus.md`, rozdział „Rodzaje zadań — zamknięta lista `kind` (rozstrzygnięcie dla wszystkich usług)”) — interfejs stref w Workspace poza zakresem pierwszego wydania | poza zakresem `workspace` |
| `api/modules/kod.py`: `token_podgladu`, `_wlasciciel_z_tokenu`, `_klucz_podgladu`, `_odpowiedz_podgladu` | `code/preview.py`; klucz podpisu z pliku `.klucz-podgladu` do menedżera sekretów platformy; podpis obejmuje `project_id` zamiast nazwy | przenieść |
| `api/modules/strony.py`: `SITE_CSP`, `_site_response`, `_not_found` (importowane przez Kod) | NIEZNANE — do decyzji z `docs/architecture/builder.md`: wspólna funkcja podawania plików w piaskownicy CSP; rekomendacja: wydzielenie do `nexus-builder` jako pakiet Pythona używany przez `nexus-workspace` | wydzielić |
| `agent/przestrzenie.py`: `valid_project_name`, `PROJECT_NAME`, `safe_path`, `DRIVE` | `code/storage.py` | przenieść |
| `agent/przestrzenie.py`: wykaz `.wlasciciele.json`, `_pod_blokada`, `.konta/`, `klucz_projektu`, `zarezerwuj_projekt`, `zapomnij_projekt`, `projekt_konta`, `projekty_konta` | zastąpione wierszami `code_projects` i ścieżką po UUID | wygasić |
| `agent/sesje_kodu.py`: `utworz_drzewo`, `usun_drzewo`, `scal`, `galaz_projektu`, `sciezka_drzewa`, `_wyklucz_katalog_sesji`, `BEZPIECZNY_GIT`, `zamek_projektu` | `code/sessions.py`; każde wywołanie git przez `sandbox_exec`; `BEZPIECZNY_GIT` rozszerzony o `core.attributesFile=/dev/null` i zmienne `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null` (wymaganie „git w piaskownicy” z `docs/adr/0013-security-and-gdpr.md`); `_wyklucz_katalog_sesji` pisze `info/exclude` przez `openat` z `O_NOFOLLOW` (naprawa) | przenieść i zmienić |
| `agent/sesje_kodu.py`: `blokujaca_sesja` (zapytanie do `Conversation` i `Run`) | `code_sessions.active_run_id` + trasy `…/lock` | zbudować od nowa |
| `api/conversations.py` w. 243–252, 547–552 | `nexus-agent` woła `/api/workspace/v1/internal/code-sessions/{id}/mount` i `/lock` | wydzielić (strona agenta: `docs/architecture/agent-nexus.md`) |
| `agent/polecenia.py` w. 675, `agent/runner.py` w. 444 (`PROFIL_KOD`) | zostają w `nexus-agent`; nazwa projektu z odpowiedzi `mount` | poza zakresem `workspace` |
| `config.py`: `kod_git_name`, `kod_git_email`, `kod_clone_timeout_s`, `kod_file_preview_kb`, `kod_dir` | `nexus_workspace/config.py` | przenieść |
| `frontend/src/modules/kod/*` (12 plików) | `nexus-workspace/apps/web/src/code/`; `api.ts` przepisany na `/api/workspace/v1` i `project_id`; `request` z `../agenci/api` — wspólny klient HTTP z `nexus-design`; `runState`, `components/Turns` — pakiet komponentów rozmowy z `nexus-agent`/`nexus-ai` (`docs/architecture/agent-nexus.md`) | przenieść |
| `frontend/src/modules/kod/__tests__/*` (11 plików), `backend/tests/test_projekt_kod.py`, `test_kod_terminal.py`, `test_edycja_plikow_kod.py`, `test_przestrzen_konta.py` | `nexus-workspace/apps/web/src/code/__tests__/`, `tests/code/`; testy wykazu właścicieli — zastąpione testem izolacji (krok „E2E i izolacja”) | przenieść |
| przestrzenie projektowe, zasoby, przestrzeń `personal`, interfejs Workspace | — | zbudować od nowa |

## 8. Bezpieczeństwo i limity


| Obszar | Ustalenie |
|---|---|
| Izolacja kont | każde zapytanie przez `db/repo.py` z warunkiem członkostwa (zależność `nexus_security.isolation.owned_resource`) i RLS jako druga granica (rozdział „Model danych”); trasy po identyfikatorze zwracają 404 dla nie-członka (treść jak dla nieistniejącego zasobu) — także dla członka z za niską rolą (`docs/adr/0013-security-and-gdpr.md`, decyzja „Zasób innego konta, zasób nieistniejący i zasób przestrzeni przy za niskiej roli dają tę samą odpowiedź `404 nie-znaleziono`”; decyzja „Nie-członek przestrzeni i członek z za niską rolą → 404”); zestaw `testy-kontraktowe/izolacja` z `docs/adr/0013-security-and-gdpr.md` i test generowany z OpenAPI (krok „E2E i izolacja”); test macierzy ról (właściciel, członek, gość, obcy — `docs/adr/0013-security-and-gdpr.md`, rozdział „Zasady”, pkt 5) |
| Ścieżki | `safe_path` na każdej ścieżce; zakaz `.git` i `.nexus-sesje` w operacjach na wpisach; dowiązania na zewnątrz odrzucane; katalogi projektu otwierane z `O_PATH\|O_NOFOLLOW` i sprawdzane po `resolve` przed montowaniem |
| Git (wymaganie „git w piaskownicy” z `docs/adr/0013-security-and-gdpr.md`; błąd „git poza piaskownicą na repozytorium agenta” z audytu 06, KRYTYCZNY) | każda operacja git na repozytorium użytkownika — także `status`, `diff`, `log`, `show`, `grep`, `ls-files`, worktree, scalanie, `init`, `bundle` — wyłącznie w `bwrap` przez `sandbox_exec` (rozdział „Model wykonania terminala, poleceń, klonu i gita”) ze środowiskiem od zera, `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, `core.hooksPath=/dev/null`, `core.attributesFile=/dev/null`, `core.fsmonitor=false`, `--no-ext-diff --no-textconv`; zapis i odczyt plików w `.git` przez serwer tylko z `O_NOFOLLOW`; reguła `semgrep` w kontroli jakości zakazuje `git` poza `sandbox_exec.py`; testy: `test_git_diff_external_nie_wykonuje` (`docs/adr/0013-security-and-gdpr.md`), `test_git_serwera_nie_uruchamia_programu_z_konfiguracji_projektu`, `test_wykluczenie_sesji_nie_pisze_przez_dowiazanie`, `test_galaz_projektu_nie_czyta_pliku_spoza_repozytorium` (łatka z planu naprawy) |
| `.git` w montowaniach (wymaganie „`.git` bez zapisu” z `docs/adr/0013-security-and-gdpr.md`; błąd „`.git` zapisywalny, wpływa na montowania” z audytu 06, KRYTYCZNY) | `.git` projektu montowany do piaskownicy terminala, polecenia i gita wyłącznie jako katalog przez deskryptor (`--bind-fd` z `O_PATH\|O_NOFOLLOW`); ścieżki worktree wyłącznie z bazy (`code_sessions.worktree_path`); testy: `test_git_podmiana_dowiazaniem` (`docs/adr/0013-security-and-gdpr.md`), `test_drzewo_odrzuca_git_projektu_bedacy_dowiazaniem`, `test_katalog_sesji_otwierany_bez_dowiazan`, `test_katalog_zapisu_z_deskryptora_nie_idzie_za_podmiana` (łatka z planu naprawy) |
| Montowania piaskownicy | terminal i polecenie widzą wyłącznie katalog projektu (albo worktree sesji z `.git` projektu), katalog domowy terminala i pamięć zależności budów konta; klon — wyłącznie pusty katalog nowego projektu; git do odczytu — projekt tylko do odczytu; bez sieci hosta, internet przez proxy (wymagania „brak sieci hosta” i „internet tylko przez proxy” z `docs/adr/0013-security-and-gdpr.md`); bez zmiennych serwera (wymaganie „środowisko od zera”); limity jednostki przejściowej (wymaganie „limity per przebieg i zadanie” w wersji dla `workspace`) |
| Archiwum ZIP | `_write_zip` pomija dowiązania (także w `.git`) i nie wychodzi poza katalog projektu — test: dowiązanie w `.git` do pliku spoza projektu nie trafia do ZIP (`docs/adr/0013-security-and-gdpr.md`, obserwacja planu naprawy) |
| Przestrzeń dyskowa | zapis pliku, wgranie, klon i polecenie odrzucane 429 `limit-planu` (kod z `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Liczniki zużycia”) po przekroczeniu `storage.bytes` (rezerwacja w `nexus-billing`, składowa `workspace_code`); test: projekt ponad limit — odmowa zapisu (`docs/adr/0013-security-and-gdpr.md`, krok „Piaskownica operacji kodu w Workspace”) |
| Zaproszenia | token tylko we fragmencie adresu i w treści POST; w bazie SHA-256; 14 dni; dopasowanie po `email` z tokenu z `email_verified` |
| Operacje nieodwracalne w `audit_log` | katalog z rozdziału „Model danych” (model `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)”, łańcuch skrótów, `audit_forwarder` do `platform.audit_log`) |
| Prywatność | kontrakt z rozdziału „Kontrakt prywatności”: blokady, usunięcie jako konsument `identity.account.deleted` z potwierdzeniem `receipts/workspace`, część eksportu z `git bundle` |
| Retencja | przestrzenie `deleted` usuwane fizycznie po 30 dniach (rozdział „Kontrakt prywatności”); po utracie Premium trasy zwracają 402 poza eksportem, a dane znikają po 90 dniach według osi czasu `docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu” (rozdział „Kontrakt prywatności”) |
| Limity (z obecnego kodu) | drzewo 2000 wpisów; różnice 2 MB; historia 200; zapis i wgrywanie 5 MB, 50 plików; polecenia 60 / 300 s na konto, 600 s, 40 000 znaków; wyszukiwanie 200 wyników, 10 s; podgląd 12 h; klon 600 s; zaproszenie 14 dni; liczba członków organizacji bez limitu (każdy płaci własny plan Business) |
| Limity nowe | liczba przestrzeni `project` i członków przestrzeni poza organizacją — NIEZNANE — do decyzji (opracowanie „Cennik i lejek”, `docs/adr/0014-pricing-and-funnel.md`); rozmiar projektów kodu wliczany do jednego licznika `storage.bytes` (`nexus-billing`, składowa `workspace_code`); terminale równoczesne z uprawnienia `workspace.terminals_concurrent` (dziś 2, Pro 4) |

## 9. Obserwowalność


| Metryka | Typ | Etykiety |
|---|---|---|
| `nexus_workspace_http_requests_total` | licznik | `route`, `method`, `status_class` |
| `nexus_workspace_http_request_duration_seconds` | histogram | `route`, `method` |
| `nexus_workspace_invitations_total` | licznik | `kind` (`team`, `project`), `result` (`created`, `accepted`, `rejected_email`, `rejected_plan`, `rejected_domain`, `expired`, `revoked`) |
| `nexus_workspace_team_saga_compensations_total` | licznik | `step` |
| `nexus_workspace_git_operation_duration_seconds` | histogram | `operation` |
| `nexus_workspace_code_commands_total` | licznik | `result` (`ok`, `rejected`, `timeout`, `throttled`) |
| `nexus_workspace_terminal_sessions` | wskaźnik | — |
| `nexus_workspace_sandbox_exec_total` | licznik | `operation` (`git_read`, `git_write`, `command`, `clone`, `terminal`, `bundle`), `result` (`ok`, `failed`, `timeout`, `oom`, `sandbox_unavailable`) |
| `nexus_workspace_privacy_requests_total` | licznik | `kind` (`purge`, `export`), `result` |
| `nexus_workspace_privacy_residual_total` | licznik | — (dane po `identity.account.deleted`) |
| `nexus_workspace_retention_deleted_total` | licznik | — |
| `nexus_workspace_account_purges_total` | licznik | `result` |
| `nexus_workspace_outbox_pending` | wskaźnik | — |
| `nexus_workspace_event_consumer_lag_seconds` | wskaźnik | `type` |

SLO: dostępność API użytkownika 99,5% w miesiącu; p95 tras bez gita < 300 ms; p95 operacji git do odczytu < 2 s; outbox opróżniony w p99 < 30 s. Dzienniki JSON z `request_id`, `run_id` i `workspace_id` (standard `docs/adr/0012-observability.md`).

## 10. Bezpieczeństwo i dane osobowe — wymagania `docs/adr/0013-security-and-gdpr.md` dla składnika

Wymagania z opracowania „Bezpieczeństwo i RODO ekosystemu Nexus” (`docs/adr/0013-security-and-gdpr.md`), odfiltrowane do wierszy dotyczących składnika. Zasady wspólne dla wszystkich usług (izolacja kont, `audit_log`, retencja, procedura usunięcia konta i eksportu) — `docs/architecture/overview.md`, załącznik „Kontrakty wspólne — treść pełna”, i `docs/adr/0013-security-and-gdpr.md`.

### 10.1 Model zagrożeń STRIDE (`docs/adr/0013-security-and-gdpr.md`, rozdział „Model zagrożeń STRIDE”)

| Nr | Granica | S/T/R/I/D/E | Zagrożenie | Przeciwdziałanie | Składnik odpowiedzialny | Sprawdzenie | Audyt |
|---|---|---|---|---|---|---|---|
| 21 | worker — piaskownica (granica zaufania, `docs/adr/0013-security-and-gdpr.md`) | E | ucieczka z piaskownicy przez metadane `.git` decydujące o montowaniach | `.git` montowany tylko jako katalog przez `--bind-fd` z `O_PATH\|O_NOFOLLOW`; ścieżki drzew roboczych wyłącznie z bazy | `agent-nexus`, `workspace` | test podmiany dowiązaniem (test z planu naprawy) | błąd „`.git` zapisywalny, wpływa na montowania” z audytu 06 |
| 22 | worker — piaskownica (granica zaufania, `docs/adr/0013-security-and-gdpr.md`) | E | wykonanie poleceń z prawami usługi przez konfigurację git (`diff.external`, filtry, haki) | wszystkie operacje git na repozytoriach użytkownika wewnątrz `bwrap`, środowisko od zera, `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, `core.hooksPath=/dev/null`; wszystkie operacje git serwera, polecenia, klon i terminal w procesach `nexus-workspace` przez bibliotekę `nexus_agent_sandbox` (profil odczytu bez sieci z repozytorium tylko do odczytu; decyzja „Terminal interaktywny, pojedyncze polecenia, klon i wszystkie operacje git serwera na repozytoriach użytkownika wykonuje `nexus-workspace` we własnych procesach” w wersji drugiej w `docs/architecture/workspace.md`; decyzja „`kind` to zamknięta lista `agent_run`, `program`, `tool`, `vm_session`” w `docs/architecture/agent-nexus.md`, rozdział „Dzienniki”) | `workspace`, `agent-nexus` (biblioteka) | test: `.git/config` z `diff.external` — program nie wykonany poza piaskownicą | błąd „git poza piaskownicą na repozytorium agenta” z audytu 06 |

### 10.2 Izolacja kont (`docs/adr/0013-security-and-gdpr.md`, rozdział „Zasady”)

| Nr | Zasada | Realizacja | Test |
|---|---|---|---|
| 2 | 403 wyłącznie dla: (a) braku nagłówka żądania aplikacji lub niezgodnego `Origin` (CSRF); (b) braku zakresu w tokenie (`nexus.<id>`, `brak-uprawnien`); (c) braku roli operatora; (d) braku albo cofnięcia zgody agenta na dane aplikacji (`wymagana-zgoda`). Rola organizacji niesiona w oświadczeniach tokenu (na przykład `org_admin` w `docs/architecture/agents.md`) jest sprawdzana jak zakres, bez odczytu zasobu — przypadek (b), 403 `brak-uprawnien`. **Za niska rola w przestrzeni** sprawdzana po stronie zasobu i **podpisany adres podglądu wystawiony dla innego zasobu** dają 404 z treścią identyczną jak dla nie-członka i zasobu nieistniejącego (`docs/architecture/workspace.md`, decyzja „Nie-członek przestrzeni i członek z za niską rolą — 404”; krok „Podgląd w ramce”). 402 dla braku Premium; 401 dla nieaktywnego, usuniętego lub zamrożonego konta (także po procedurze usunięcia — nie 404) | jedna tabela kodów w bibliotece wspólnej (`nexus_api_contracts` (problem+json)); interfejs ukrywa działania niedozwolone według `allowed_actions[]` z odpowiedzi zasobu (`docs/architecture/workspace.md` 4.1), więc 404 przy za niskiej roli nie pogarsza obsługi | test kontraktowy kodów: dla każdej trasy z parametrem identyfikatora zasobu przestrzeni — obcy — 404, `viewer` przy trasie `editor` — 404 z treścią bajt w bajt równą odpowiedzi dla nieistniejącego, token bez zakresu — 403 `brak-uprawnien` |

### 10.3 Katalog działań rejestrowanych (minimum) (`docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)”)

| Składnik | `action` |
|---|---|
| `workspace` | `workspace.deleted`, `member.removed`, `ownership.transferred`, `code_project.deleted` |

### 10.4 Retencja danych na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”)

| Składnik | Dane | Okres | Mechanizm / podstawa |
|---|---|---|---|
| `workspace` | projekty, repozytoria Kod | do usunięcia; przestrzeń organizacji — do usunięcia przez właściciela | — |
| `workspace` | projekty kodu na dysku serwera (`code/<workspace_id>/<project_id>/`) | do usunięcia; po utracie Premium według `docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu” | `docs/architecture/workspace.md`, decyzja „Projekty kodu zostają na dysku serwera” |

### 10.5 Utrata Premium — jedna oś czasu dla wszystkich usług Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”)

| Dzień | Stan | Powiadomienie (opracowanie „Powiadomienia w ekosystemie Nexus”, `docs/adr/0007-notifications.md`) | Dotyczy |
|---|---|---|---|
| 0 | dane tylko do odczytu, eksport i usuwanie dostępne; przetwarzanie zatrzymane (indeksowanie, automatyzacje `paused`/`plan_inactive`, przebiegi odrzucane 402); publikacje Builder wycofane po karencji z opracowania „Cennik i lejek” (`docs/adr/0014-pricing-and-funnel.md`), instancje `suspended` | e-mail i centrum powiadomień: termin usunięcia, odnośnik do eksportu | `memory`, `agents`, `agent-nexus`, `builder`, `workspace`, `studio`, `video`, `audio`, `ai` |

### 10.6 Kontrakt prywatności — trasy i zdarzenia na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Co usuwa każdy odbiorca”)

| Trasa / zdarzenie | Wołający | Odpowiedź |
|---|---|---|
| `POST /api/<id>/v1/internal/accounts/{sub}/stop-runs` | `nexus-identity` (krok 2 procedury z `docs/architecture/overview.md` 9.4) | tylko `agent-nexus` i `agents` |
| zdarzenie `identity.account.deleted` — `POST /api/identity/v1/internal/deletions/{sub}/receipts/<id>` | każdy składnik jako konsument (krok 4) | potwierdzenie `{"deletion_id","result":"deleted"}` |

| Składnik | Odbiorca usunięcia | usuwa (konsument `identity.account.deleted`) | `stop-runs` | Część eksportu (zawartość, formaty) | Trasa użytkownika w opracowaniu (zostaje) | Potwierdzenie informacyjne |
|---|---|---|---|---|---|---|
| `workspace` | faza 1 | członkostwa; przestrzenie `personal` i `project` bez innych członków; projekty kodu na dysku; zaproszenia od konta; potwierdzenie `receipts/workspace` | — | metadane przestrzeni JSON, repozytoria `git bundle` (ZIP, `parts/workspace`) | `GET /api/workspace/v1/workspaces/{workspace_id}/export` (rozdział „Przestrzenie, członkowie, zasoby”) | — |

### 10.7 Rejestr czynności — nowy układ (`docs/adr/0013-security-and-gdpr.md`, rozdział „Rejestr czynności”)

| Czynność (dziś) | Nowa czynność | Składnik | Zmiana |
|---|---|---|---|
| — | **nowe**: Przestrzenie zespołowe | `workspace` | dane członków organizacji |

### 10.8 Naprawy z audytu 06 przypisane do składników (`docs/adr/0013-security-and-gdpr.md`, rozdział „Naprawy z audytu 06”)

| Audyt | Błąd (skrót) | Waga po weryf. | Składnik docelowy | Kryterium ukończenia w składniku (maszynowe) |
|---|---|---|---|---|
| `06/§4.1` | `.git` zapisywalny, wpływa na montowania | KRYTYCZNY | `agent-nexus`, `workspace` | wymaganie „`.git` bez zapisu” z `docs/adr/0013-security-and-gdpr.md` |
| `06/§4.2` | git poza piaskownicą na repozytorium agenta | KRYTYCZNY | `workspace`, `agent-nexus` | wymaganie „git w piaskownicy” z `docs/adr/0013-security-and-gdpr.md` |
| `PLAN-NAPRAWY` obs. poza zakresem | archiwum ZIP projektu z `.git` — możliwe pakowanie przez dowiązania | — | `workspace` | test: dowiązanie w `.git` do pliku spoza projektu — nie trafia do ZIP |
| `PLAN-NAPRAWY` obs. poza zakresem | projekty Kod poza limitem przestrzeni | — | `workspace`, `cloud` | test: projekt ponad limit — odmowa zapisu |

| Punkty audytu | Krok realizujący | Opracowanie |
|---|---|---|
| błędy z audytu 06: „`.git` zapisywalny, wpływa na montowania”, „git poza piaskownicą na repozytorium agenta”, „przeglądarka agenta poza piaskownicą” | krok „Izolacja trybu Kod i przeglądarki” (+ kroki „Kod — magazyn i odczyt/zapis”, „Sesje kodu”, „Wykonanie kodu użytkownika w nexus-workspace”: git, polecenia, klon i terminal przez `nexus_agent_sandbox`; kryterium kroku „Piaskownica operacji kodu w Workspace”) | `docs/architecture/agent-nexus.md`, `docs/architecture/workspace.md` |

## 11. Obserwowalność — standard `docs/adr/0012-observability.md` dla składnika

Wymagania z opracowania „Obserwowalność ekosystemu Nexus” (`docs/adr/0012-observability.md`), odfiltrowane do wierszy dotyczących składnika; porty metryk według rozdziału „Porty i procesy składnika”, punkty gotowości `/health/live` i `/health/ready` na porcie HTTP, `/metrics` na porcie wewnętrznym (rozstrzygnięcie wiążące „Kontrola stanu i metryki”).

### 11.1 Rejestr składników, procesów, typów i portów metryk (`docs/adr/0012-observability.md`, rozdział „Rejestr składników, procesów, typów i portów metryk”)

| `n` | Id | Repozytorium | Prefiks metryk | Procesy (jednostka) — typ — port metryk produkcji | Pulpit |
|---|---|---|---|---|---|
| 20 | `workspace` | `nexus-workspace` | `nexus_workspace_` | `danaco-nexus-workspace` — API — 9401; `danaco-nexus-workspace-events` — zdarzenia — 9403; `danaco-nexus-workspace-terminal` (WebSocket terminala, PTY w pamięci) — API (WebSocket) — 9404; jednostki przejściowe poleceń i klonów — bez portu | Workspace |

### 11.2 Metryki procesów usług Premium (zgodność z opracowaniami `docs/architecture/ai.md`–`docs/architecture/video.md`) (`docs/adr/0012-observability.md`, rozdział „Metryki procesów usług Premium (zgodność z architekturami usług Premium)”)

| Składnik | Proces — port | Metryki własne z opracowania (zachowane) | Dopisane przez standard obserwowalności (opracowanie „Obserwowalność ekosystemu Nexus”, `docs/adr/0012-observability.md`) | Zmiana w opracowaniu |
|---|---|---|---|---|
| `workspace` | API — 9401 | `invitations_total{kind,result}`, `team_saga_compensations_total{step}`, `git_operation_duration_seconds{operation}`, `code_commands_total{result}` | zestaw API | — |
| `workspace` | `danaco-nexus-workspace-terminal` — 9404 | — (w `docs/architecture/workspace.md`, rozdział „Obserwowalność”, brak metryk procesu terminala) | zestaw API (WebSocket): `stream_connections{kind="websocket"}`, `http_requests_total` dla wejścia WebSocket; `terminal_sessions` (gauge, sesje PTY żywe, w tym w 60-sekundowym oknie po zerwaniu) | — (rozdziały „Porty i procesy składnika” i „Obserwowalność”) |
| `workspace` | `danaco-nexus-workspace-events` — 9403 | `outbox_pending`, `event_consumer_lag_seconds{type}` | `events_published_total{type}`, `outbox_oldest_age_seconds`, `events_consumed_total{type,result}`, `event_consumer_pending{group}` | brak (nazwy `docs/architecture/workspace.md` przyjęte jako standard) |

### 11.3 SLO (`docs/adr/0012-observability.md`, rozdział „SLO”)

| Usługa | Wskaźnik (SLI) | Cel | Budżet błędów (30 dni) | Źródło metryki |
|---|---|---|---|---|
| API usług Premium (`ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents`, API `nexus-agent`) | odsetek odpowiedzi nie-5xx | 99,5% | 3 h 36 min | `nexus_<x>_http_requests_total` |

### 11.4 Alerty (`docs/adr/0012-observability.md`, rozdział „Alerty”)

| Alert | Wyrażenie / próg | Czas trwania | Ważność | Adresat |
|---|---|---|---|---|
| `EventConsumerLag` | `nexus_<x>_event_consumer_lag_seconds > 60` (próg z `docs/architecture/workspace.md`, krok „Obserwowalność” w plan wykonawczy `workspace` (poza repozytorium)) | 10 min | ostrzeżenie | raport zbiorczy |

## 12. Rejestr decyzji

| Nr | Decyzja | Uzasadnienie | Odwracalna | Do uzgodnienia z |
|---|---|---|---|---|
| Decyzja 1 | Rekord i skład organizacji Business trzyma `nexus-identity`; `nexus-workspace` trzyma przestrzeń zespołu, role w przestrzeniach i zaproszenia, a przy zaproszeniu do zespołu koordynuje dopisanie członka do organizacji | oświadczenie `nexus_org` i SSO organizacji (opracowania „Jednolite logowanie i tożsamość”, `docs/adr/0001-single-sign-on-and-identity.md`, oraz „Model uprawnień Free/Premium”, `docs/adr/0002-free-premium-entitlements.md`) muszą powstawać bez usługi Premium na ścieżce tokenu; jedno źródło prawdy o składzie organizacji; zlecenie zadania („członkostwo i role do workspace”) realizowane na poziomie przestrzeni | tak (przed krokiem „Zespół organizacji Business”) | `docs/architecture/identity.md`, `docs/architecture/billing.md` część U |
| D2 | Jeden mechanizm zaproszeń dla przestrzeni `team` i `project`; zaproszenie `team` wymaga wolnego miejsca | jedna implementacja reguł z `_zaproszenie_do_przyjecia` zamiast dwóch | tak | — |
| Decyzja 3 | Podgląd i przyjęcie zaproszenia do zespołu oraz eksport bez wymogu Premium (wyjątek od 402) | podgląd zaproszenia pokazuje ofertę planu Business kontu bez tego planu; eksport — RODO | tak | `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, opracowanie „Cennik i lejek” (`docs/adr/0014-pricing-and-funnel.md`) |
| Decyzja 4 | Projekty kodu zostają na dysku serwera (`code/<workspace_id>/<project_id>/`), nie w Nexus Cloud; pliki pozostałych usług — w Cloud | repozytorium git z worktree montowane w bwrap wymaga lokalnego systemu plików; WebDAV Nextcloud nie obsługuje `git worktree` ani blokad gita; świadome odstępstwo od zasady „pliki użytkownika w Nexus Cloud” (`docs/architecture/overview.md`, rozdział „Magazyny prawdy”) | tak | `docs/architecture/cloud.md` |
| Decyzja 5 | Terminal interaktywny, pojedyncze polecenia, klon i **wszystkie** operacje git serwera na repozytoriach użytkownika wykonuje `nexus-workspace` we własnych procesach, wewnątrz `bwrap` i jednostek przejściowych, przez koło `nexus_agent_sandbox` z `nexus-agent`; zadań `code.command`/`code.clone` nie ma. Przebieg agenta w sesji kodu wykonuje `nexus-agent` na ścieżkach z `mount` | jeden model zgodny z `docs/architecture/agent-nexus.md` (rozdziały „Repozytorium i moduły” oraz „Zadania w tle i programy serwera”, przypisanie `terminal.py`); terminal interaktywny z PTY nie da się sensownie prowadzić jako zadania w tle; `docs/adr/0013-security-and-gdpr.md` i audyt 06 (błąd „git poza piaskownicą na repozytorium agenta”, KRYTYCZNY) wykluczają git poza piaskownicą; `diff.external`, filtry i `textconv` uruchamiają programy mimo wyłączonych haków (łatka z planu naprawy). Świadome odstępstwo od zasady „programy serwera wyłącznie jako zadania `nexus-agent`” (`docs/architecture/overview.md`, rozdział „Warstwa Premium z Agentem Nexus”): kod użytkownika w module Kod nie jest programem serwera z `<katalog programów>` w rozumieniu kontraktu, a granica bezpieczeństwa (ta sama piaskownica i te same testy wymagań dla piaskownicy z `docs/adr/0013-security-and-gdpr.md`) jest zachowana | tak | `docs/architecture/agent-nexus.md`, `docs/adr/0013-security-and-gdpr.md` |
| Decyzja 6 | (zmienione 2026-10-04) Prefiks `/api/workspace/v1`, trasy wewnętrzne `/api/workspace/v1/internal` | rozstrzygnięcie wiążące „Prefiks tras” | tak (serwer Caddy może mapować oba) | — |
| Decyzja 7 | Koperta zdarzeń według rozstrzygnięcia wiążącego „Koperta zdarzeń” (`docs/architecture/overview.md`, rozdział „Zdarzenia”: `id`, `type`, `data_version`, `source`, `subject`, `time`, `request_id`, `data`); `org_id`, `run_id`, `traceparent`, `workspace_id` w `data`; budowa przez `nexus-api-contracts` | jedna koperta dla 26 składników; biblioteka izoluje kod składnika od kształtu koperty | tak | `docs/architecture/overview.md`, `docs/adr/0004-shared-data-and-sync.md` |
| Decyzja 8 | Osobna baza `nexus_workspace` na wspólnej instancji PostgreSQL, w niej schemat `workspace`; role `_app`, `_migrator`, `_maintenance`; RLS po członkostwie | baza na składnik i izolacja przedsionka (rozstrzygnięcie wiążące „Porty”), schemat nazwany składnikiem i `<schemat>.audit_log` (`docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)”); złączenia między składnikami nie występują (`audit_forwarder` przez API) | tak | `docs/architecture/platform.md` część W |
| Decyzja 9 | Położenie projektu po UUID; wygaszenie `.wlasciciele.json` i `.konta/` | właściciel z bazy w transakcji zamiast pliku z `flock`; znika klasa błędów „wykaz nieczytelny” (`WykazNieczytelny`) | nie po migracji (krok „Skrypty migracji” przenosi katalogi) | opracowanie „Start bez migracji danych z Nexusa 1.0” (`docs/adr/0010-start-without-data-migration.md`) |
| Decyzja 10 | Role przestrzeni `owner`/`admin`/`editor`/`viewer`; członek organizacji Business w przestrzeni `team` = `editor` | dzisiejsze role `zalozyciel`/`czlonek` nie pozwalają oddzielić odczytu od zapisu w projektach | tak | — |
| Decyzja 11 | Blokada wspólnego drzewa w `code_sessions.active_run_id`, zajmowana przez `nexus-agent` trasą `/lock`, zwalniana trasą i zapasowo zdarzeniem `agent.run.*` | `blokujaca_sesja` czyta dziś tabele `Run` i `Conversation`, które przechodzą do `nexus-agent` | tak | `docs/architecture/agent-nexus.md` |
| Decyzja 12 | (zmienione 2026-10-04) Zakres usługowy `nexus.workspace.internal` z listą klientów `x-nexus-clients` dla tras `/api/workspace/v1/internal` | trasy wewnętrzne nie mogą przyjmować tokenu użytkownika; jeden zakres na usługę (rozstrzygnięcie wiążące „Tokeny”) | tak | — |
| Decyzja 13 | Rozmowy przestrzeni nie są kopiowane do `workspace_resources`: lista z `docs/architecture/agent-nexus.md` filtrem `workspace_id`, sesje kodu w `code_sessions`, odwołanie tylko przy jawnym udostępnieniu; odbiór `agent.conversation.deleted`; zdarzenia utworzenia rozmowy nie ma | `docs/architecture/agent-nexus.md` nie emituje zdarzenia utworzenia rozmowy; „odwołania, nie kopie”; mniej synchronizacji | tak | `docs/architecture/agent-nexus.md` |
| Decyzja 14 | Pamięć przestrzeni = przestrzeń pamięci `docs/architecture/memory.md` (`memory.spaces`, `memory_space_id`, `POST /api/memory/v1/internal/spaces`, krok „Przestrzenie pamięci Workspace” w plan wykonawczy `memory` (poza repozytorium)) z dostępem z członkostwa, także dla członków spoza organizacji | `docs/architecture/memory.md` prowadzi przestrzenie pamięci z członkostwem (`docs/architecture/memory.md`, decyzja „Przestrzenie pamięci Workspace (`spaces`, `space_members`, `memory_space_id`) jako osobny rodzaj najemcy”); zamyka sprawę otwartą „członkowie spoza organizacji bez pamięci”; projekt pamięci z `workspace_id` z poprzedniej wersji wycofany | tak | `docs/architecture/memory.md` |
| Decyzja 15 | Nie-członek przestrzeni i członek z za niską rolą — 404 z treścią identyczną jak dla nieistniejącego zasobu (WebSocket terminala: 4404); brak zakresu `nexus.workspace` — 403 `brak-uprawnien`; podpis podglądu wystawiony dla innego projektu — 403; interfejs ukrywa działania według `allowed_actions[]` | katalog błędów (`docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”) dopuszcza 403 wyłącznie dla braku zakresu i braku zgody; `docs/adr/0013-security-and-gdpr.md`, decyzja „Zasób innego konta, zasób nieistniejący i zasób przestrzeni przy za niskiej roli dają tę samą odpowiedź `404 nie-znaleziono`”, i pozostałe usługi Premium (Studio, Video, Audio) zwracają 404 dla roli `viewer`; jedna reguła dla wszystkich usług | tak | `docs/adr/0013-security-and-gdpr.md` |
| Decyzja 16 | Plik przypiętych wersji składników: `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) — jedna nazwa dla wszystkich składników | `docs/architecture/overview.md` i dokumenty fundamentu, które go wymieniają; `observability/skladniki.toml` (`docs/adr/0012-observability.md`) jest rejestrem monitoringu, nie manifestem wersji | tak | `docs/architecture/platform.md` część W |
| Decyzja 17 | (zmienione 2026-10-04 według rozstrzygnięć wiążących „Usunięcie konta” i „Eksport danych”) Kontrakt prywatności: `deletion-blockers` (kontrola wstępna `nexus-home` przed żądaniem usunięcia); usunięcie jako konsument `identity.account.deleted` (grupa `workspace.events`) z potwierdzeniem `POST /api/identity/v1/internal/deletions/{sub}/receipts/workspace`, odbiorca fazy 1 z wierszem w `deletion_consumers`; część eksportu po `identity.account.export_requested` z `git bundle --all` i ZIP zmian niezatwierdzonych zapisywana `PUT /api/identity/v1/internal/exports/{id}/parts/workspace`; repozytoria przestrzeni, w których konto jest tylko członkiem — w eksporcie same metadane | jeden koordynator (`nexus-identity`) i jeden sygnał usunięcia (`identity.account.deleted`); repozytorium należy do właściciela przestrzeni; `git bundle` odtwarza pełną historię i wszystkie gałęzie | tak | `docs/adr/0013-security-and-gdpr.md`, `docs/architecture/identity.md`, `docs/architecture/home.md` |
| Decyzja 18 | Nazwy zdarzeń: `workspace.invitation.sent` (zamiast `workspace.invitation.created`), `workspace.workspace.deleted` (`docs/architecture/memory.md` nasłuchuje `workspace.project.deleted`), `workspace.resource.attached` (`docs/architecture/agents.md` oczekuje `workspace.item.created`) | `sent` przyjęte z lejka `docs/architecture/wallet.md`; `project` w `workspace` oznacza rodzaj przestrzeni i myli się z projektem kodu; obiektu „item” w `workspace` nie ma | tak | `docs/architecture/memory.md`, `docs/architecture/agents.md`, `docs/architecture/wallet.md` |
| Decyzja 19 | Ochrona `.git` przed podmianą (wymaganie „`.git` bez zapisu” z `docs/adr/0013-security-and-gdpr.md`) obowiązuje także w terminalu i poleceniach użytkownika: `.git` montowany przez deskryptor; w terminalu `.git` zapisywalny (użytkownik robi `commit`, `config`), bo każda operacja git serwera i tak działa w piaskownicy z `GIT_CONFIG_*` — złośliwa konfiguracja nie wychodzi poza piaskownicę | wymagania „`.git` bez zapisu” i „git w piaskownicy” z `docs/adr/0013-security-and-gdpr.md`; `docs/architecture/agent-nexus.md` ogranicza zapis `.git/config` tylko dla przebiegu agenta | tak | `docs/adr/0013-security-and-gdpr.md` |
| Decyzja 20 | Bilet terminala (`POST …/terminal-tickets`, 60 s, jednorazowy) wydawany przez API po sprawdzeniu sesji BFF i roli; proces terminala przyjmuje wyłącznie bilet | proces terminala nie obsługuje logowania ani odświeżania tokenów; rola sprawdzana w jednym miejscu (API) i ponownie przy połączeniu; WebSocket nie przenosi nagłówka `Authorization` | tak | `docs/architecture/identity.md` |
| Decyzja 21 | Jedna biblioteka piaskownicy dla `nexus-workspace`: koło `nexus_agent_sandbox` z `nexus-agent` (krok „Pakiety klienckie i biblioteka piaskownicy”) — terminal, polecenia i klon w profilu pełnym z proxy sieci, git w lekkich profilach `git_read` (repozytorium tylko do odczytu) i `git_write` (repozytorium jedyną ścieżką zapisywalną), oba bez sieci i z `--clearenv`; osobny moduł piaskownicy w pakiecie `nexus-security` (krok „Pakiet nexus-security / @nexus/security”) nie powstaje | terminal, polecenia i klon i tak wymagają `nexus_agent_sandbox` (proxy sieci, jednostki przejściowe, seccomp), więc druga biblioteka budowałaby drugi raz to samo polecenie `bwrap`; jedno miejsce poprawek bezpieczeństwa i jeden zestaw testów wymagań „`.git` bez zapisu” i „git w piaskownicy” dla agenta i dla Workspace; `docs/architecture/agent-nexus.md` już wydaje koło dla `workspace`; wymagania `docs/adr/0013-security-and-gdpr.md` (bez sieci, `--clearenv`, tylko odczyt dla `status`/`diff`/`log`/`show`/`grep`, flagi wymagania „git w piaskownicy”) spełnione przez profile | tak (zmiana importu w `sandbox_exec.py`) | `docs/adr/0013-security-and-gdpr.md`, `docs/architecture/agent-nexus.md` |
| Decyzja 22 | Właścicielem kodu narzędzia `app_from_template` jest `workspace` (pakiet `nexus_workspace_agent_tools`, punkt wejścia `nexus_agent.tools`); `app_templates` i katalog szablonów należą do `builder`; `nexus-workspace` pobiera archiwum szablonu z Builder i tworzy projekt kodu; trasa `GET /workspaces/{id}/code-templates` z wersji 2 usunięta | `docs/architecture/agent-nexus.md`, decyzja „Przypisania sporne”, i rejestr narzędzi (poz. 2: `workspace`), `docs/architecture/builder.md`, rozdział „Interfejsy”, i drzewo w rozdziale „Repozytorium i moduły” („poza pakietem Builder”, 18 narzędzi) już tak stanowią; sprzeczne są tylko `docs/architecture/builder.md`, decyzja „Właścicielem kodu `app_from_template` jest `workspace`” (wyd. 2), wiersz uzgodnień „`docs/architecture/workspace.md`” i krok „Pakiet `nexus_builder_agent_tools`” (19 narzędzi) — do poprawy w `docs/architecture/builder.md`; narzędzie tworzy obiekt Workspace (projekt kodu), więc jego kod i testy leżą w repozytorium właściciela obiektu; jedno źródło wykazu szablonów | tak | `docs/architecture/builder.md`, `docs/architecture/agent-nexus.md` |
| Decyzja 23 | Nakład pracy opisanej w kroku „Piaskownica operacji kodu w Workspace” wnosi do planu głównego `workspace` (kroki „Kod — magazyn i odczyt/zapis” oraz „Sesje kodu”; suma 56); krok „Piaskownica operacji kodu w Workspace” zostaje w planie głównym wyłącznie jako kryterium z nakładem 0 | reguła odliczania `docs/adr/0013-security-and-gdpr.md` (wymaganie wykonywane przez krok składnika jest tylko kryterium tego kroku); `docs/adr/0013-security-and-gdpr.md` liczy dziś krok „Piaskownica operacji kodu w Workspace” netto 3 mimo wskazania kroków `docs/architecture/workspace.md` jako realizujących — podwójne liczenie 3 osobodni | tak | `docs/adr/0013-security-and-gdpr.md`, plan wykonawczy `overview` (poza repozytorium) |

Sprawy otwarte (NIEZNANE — do decyzji): podawanie plików z CSP `sandbox` wspólne z `nexus-builder` (`docs/architecture/builder.md`); limity liczby przestrzeni i członków spoza organizacji (opracowanie „Cennik i lejek”, `docs/adr/0014-pricing-and-funnel.md`); autor commitów usuniętego konta w repozytoriach współdzielonych (`docs/adr/0013-security-and-gdpr.md`, rozdział „Kontrakt prywatności” w tym dokumencie); wykonalność konta `nexus-sandbox` (`docs/adr/0013-security-and-gdpr.md`, decyzja „Piaskownica: jeden kod `nexus-agent/apps/api/src/nexus_agent/sandbox/`, wydawany jako koło `nexus_agent_sandbox`, używany też przez `nexus-workspace`”).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

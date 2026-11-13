# Architektura — platforma (`platforma`, repozytorium `nexus-platform`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `architektura-platforma.md` (para: `plan-wykonawczy-platforma.md`) |
| Składnik | `platforma` (identyfikator techniczny `platform`) — usługi serwera, środowiska, izolacja, sekrety, Caddy, obserwowalność, panel operatora (część „Usługi serwera, środowiska, izolacja, panel operatora”) oraz potok repozytoriów i wydań, rejestr artefaktów i pakietów, budowa główna (część „Potok repozytoriów i wydań, budowa główna”, temat „Potok repozytoriów i wydań” z `solutions/11-r11.md`) |
| Repozytorium | `repozytorium/platforma` (katalogi `uslugi/`, `panel/`, `migrations/`, `dns/`); potok wydań i szablon repozytorium — `repozytorium/wydania`; kontrakty (`contracts/`) — `repozytorium/umowy` |
| Pozycja w tabeli składników | `n = 2` (`architektura-nexus.md`, rozdział „Identyfikatory składników”); porty i nazwy środowisk — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | fundament (warstwa 1): Nexus Home, tożsamość, platforma, płatności, system projektowy, witryna, migracja |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”). `nexus-platform` jest właścicielem konwencji środowisk (załącznik „Konwencja środowisk”), kontraktu gotowości i kolejek (załącznik „Kontrola stanu, metryki i trasy operacyjne”), rejestru pakietów (załącznik „Rejestr pakietów”) i potoku wydań; ten plik opisuje ich realizację. Tabela podaje wartości tego składnika.

| Element | Wartość dla `platforma` |
|---|---|
| Identyfikator kodu, pozycja `n` | `platform`, 2 |
| Repozytorium | `repozytorium/platforma` (katalogi `uslugi/`, `serwer/`, `doctor/`, `operator/`, `obserwowalnosc/`, `migrations/`, `dns/`); potok wydań i szablon repozytorium — `repozytorium/wydania`; kontrakty i pakiety kontraktowe (`contracts/`, `pakiety/`) — `repozytorium/umowy` |
| Porty produkcji | 9220 HTTP (panel operatora, `/api/platform/v1/operator/*`, `/api/platform/v1/*`, `/health/*`), 9221 wewnętrzny (`/api/platform/v1/internal/*`, `/metrics`), 9222 HTTP i 9223 wewnętrzny — proces `danaco-nexus-platform-support` (moduły `support` i `help`, `solutions/15-r15.md`, decyzja „Publiczne trasy wsparcia obsługuje osobny proces”); usługi wspólne — rozdział „Usługi wspólne (w posiadaniu `platforma`)” (PostgreSQL 5434/5435/5436, Valkey, Qdrant 6355/6356 i 6345/6346, LanguageTool 13010, obserwowalność 13000–13008, rejestr pakietów 4873/4874) |
| Porty przedsionków | przedsionek składnika 9225 / 9226, przedsionek ekosystemu 9227 / 9228; proces `support` w obu przedsionkach z puli 9460–9499 |
| Konta, bazy, Valkey | `nexus-platform` (właściciel usług wspólnych), `nexus-platform-test`, `nexus-platform-przedsionek`; bazy `nexus_platform`, `nexus_platform_test`, `nexus_platform_przedsionek`; role `nexus_platform_app`, `nexus_platform_migrator`; klucze `platform:*`; konta potoku i runnerów `nexus-ci`, `nexus-wydania`, `nexus-build`, `nexus-potok`, `nexus-npm`, `nexus-postgres-ci` (UID 1400–1405, rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) |
| Jednostki | `danaco-nexus-platform`, `danaco-nexus-platform-support`, `danaco-nexus-platform-support-import`, `danaco-nexus-platform-support-sla.{service,timer}`, `danaco-nexus-platform-status.{service,timer}` (temat „Wsparcie i eksploatacja”), `danaco-nexus-platform-doctor@<srod>.{service,timer}`, `danaco-nexus-platform-doctor-ostrzezenia.{service,timer}`, `danaco-nexus-platform-przedsionek-sprzatanie.{service,timer}`, `danaco-nexus-platform-migracje`, usługi wspólne (rozdział „Usługi wspólne (w posiadaniu `platforma`)”), jednostki potoku i runnerów (rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) |
| Hosty | panel bez hosta publicznego: etap 1 — tunel SSH do `127.0.0.1:9220`; etap 2 — `operator.danaco-nexus.internal` w sieci prywatnej (rozdział „Sieć prywatna i dostępność panelu operatora”); strona stanu `status.danaco-nexus.pl` (pliki statyczne); fragment hosta wspólnego `danaco-nexus.pl`: `POST /api/platform/v1/support/kontakt` → 9222 |
| Tokeny | `aud` = `nexus-platform`; zakres `nexus.platform` (klient użytkownika `nexus-platform-operator`, z MFA i rolą w `operator_roles`); zakres wewnętrzny `nexus.platform.internal`; klienci usług `nexus-platform-service` (panel i moduł `support`), `nexus-platform-pipeline-service` (potok), `nexus-platform-migrations-service` (okna migracji); trasy wewnętrzne wsparcia wywołuje `nexus-home-service` |
| Zdarzenia | wydawca `platform.*` (strumień `nexus:events:platform`; katalog `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu”); grupy odbiorcze `platform.audit` (`identity.account.deleted`, `identity.account.purged` — dziennik audytu) i `platform.support` (`identity.account.deleted` z potwierdzeniem `…/receipts/platform`, `identity.account.export_requested` z częścią `…/parts/platform`, `chat.report.created`) |

Plik ma dwie części z własną numeracją rozdziałów: **część „Usługi serwera, środowiska, izolacja, panel operatora”** (rozdziały od „Cel i miejsce w ekosystemie” do „Styki części „Usługi serwera, środowiska, izolacja, panel operatora” z innymi składnikami”) i **część „Potok repozytoriów i wydań, budowa główna”** (temat „Potok repozytoriów i wydań”, rozdziały od „Architektura” do „Styki części „Potok repozytoriów i wydań, budowa główna” z innymi składnikami”; rozwiązanie `solutions/11-r11.md`). Plan wykonawczy obu części jest w `plan-wykonawczy-platforma.md`; kroki są tam opisane tytułami, od „Serwer Caddy i diagnostyka” do „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)”, od „Naprawy audytu 06 w obecnym potoku danaco-nexus” do „Rejestr aplikacji i rozszerzeń w budowie głównej” oraz „Kontrakty wspólne w nexus-platform/contracts” i „Schemat rejestru aplikacji i szablony manifestów” (kontrakty wspólne fundamentu); kroki innych planów zapisuje się `<składnik>.<numer>` (`architektura-nexus.md`, rozdział „Oznaczenia kroków planów”). Decyzje części „Potok repozytoriów i wydań, budowa główna” mają w rejestrze decyzji kolejne oznaczenia z przedrostkiem `DW`.

## 1. Rola, zakres Free/Premium i ochrona danych

### 1.1 Rola

Platforma jest warstwą uruchomieniową i wydawniczą wszystkich 26 składników. Część „Usługi serwera, środowiska, izolacja, panel operatora” (eksploatacja): konwencja środowisk, katalogi, jednostki systemd, konta i izolacja, usługi wspólne (PostgreSQL, Valkey, Qdrant, LanguageTool, obserwowalność — `solutions/12-r12.md`), sekrety, Caddy z jednego źródła (`uslugi/skladniki.json`), `nexus-doctor`, panel operatora z RBAC i kolejki operacyjne, a także moduły wsparcia `support` (zgłoszenia), `status` (strona stanu) i `help` (centrum pomocy) z `solutions/15-r15.md` (rozdział „Wsparcie, strona stanu i centrum pomocy (moduły wsparcia)”). Część „Potok repozytoriów i wydań, budowa główna” (potok): szablon repozytorium, kontrola jakości złożona z 31 kontroli na runnerach własnych, artefakty niezmienne w `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/versions/<w>/`, kanały, rejestr pakietów (Verdaccio 127.0.0.1:4873, PEP 503 127.0.0.1:4874), budowa główna z `components.lock.json`, promocja i cofnięcie.

### 1.2 Zakres Free i Premium

Platforma nie ma funkcji dla klienta końcowego. Rozdział Free/Premium egzekwuje w potoku: profil kontroli jakości `free` i lista `nexus-platform/contracts/free-bez-ai.json` (pakiety warstwy 3 i adresy usług AI zakazane w repozytoriach `layer = "free"`), test E2E „konto Free → API Premium = 402” w przedsionku ekosystemu oraz reguły rejestru rozszerzeń (`extensions.json` tylko w usługach Premium).

### 1.3 Bezpieczeństwo i RODO w skrócie

- Panel operatora wyłącznie przez tunel SSH do 127.0.0.1:9220 (po potwierdzeniu sieci prywatnej: `operator.danaco-nexus.internal`, `bind`, `tls internal`); wariant publiczny wycofany. Użytkownik panelu `nexus-platform-operator` z zakresem `nexus.platform`, rola z `GET /api/platform/v1/internal/operator-roles/{sub}`, zmiany ról ogłasza `platform.operator_role.changed`.
- Moduł `support` przechowuje zgłoszenia z danymi osobowymi, więc `platform` jest odbiorcą `identity.account.deleted`: anonimizuje zgłoszenia konta i potwierdza `…/receipts/platform`, a na `identity.account.export_requested` zapisuje część `…/parts/platform` (`support-tickets.json`; `solutions/15-r15.md`, decyzja „Moduł `support` jest odbiorcą usunięcia konta i częścią eksportu”). Oprócz tego zdarzenia usunięcia trafiają do dziennika audytu; `operator_audit` nie zawiera treści danych klientów.
- Sekrety w plikach 0600 poza repozytoriami (część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Sekrety: miejsca i rotacja”; część „Potok repozytoriów i wydań, budowa główna”, rozdział „Sekrety potoku i środowisk, uprawnienia kont potoku”); runnery bez dostępu do środowisk, `nftables` blokuje 9200–9499 i 13000–13999 dla kont runnerów.

Co platforma przejmuje z `nexus-ai/deploy` (wydania, Caddy, jednostki, diagnostyka) — część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Przechodzi / wydzielić / zbudować / wygasić” i część „Potok repozytoriów i wydań, budowa główna”, rozdziały „Analiza obecnego wzorca `deploy/wydania` i ocena przeniesienia” oraz „Przechodzi / wydzielić / zbudować / wygasić”.

# Część „Usługi serwera, środowiska, izolacja, panel operatora”

## 2. Cel i miejsce w ekosystemie

`nexus-platform` (część eksploatacyjna) odpowiada na pytanie **gdzie i jak działa każdy z 26 składników**: jednostka systemd, konto systemowe, katalogi, baza i rola PostgreSQL, użytkownik Valkey, token Qdranta, plik tras Caddy, limity zasobów, sekrety, kontrole gotowości, panel operatora i miejsce zbierania dzienników, metryk i śladów. Jak artefakt dociera do środowiska (CI, kontrola jakości, rejestr produkcji wewnętrznej, budowa główna, promocja, cofnięcie) opisuje część „Potok repozytoriów i wydań, budowa główna”; część „Usługi serwera, środowiska, izolacja, panel operatora” podaje wyłącznie styk (rozdział „Styk z potokiem (część „Potok repozytoriów i wydań, budowa główna”)”).

Zasada przewodnia: **jeden rejestr składników** (`nexus-platform/uslugi/skladniki.json`) jest jedynym źródłem nazw jednostek, kont, portów, baz, użytkowników Valkey, tokenów Qdranta, hostów i tras Caddy oraz limitów. Renderer jednostek, renderer konfiguracji usług, renderer plików tras Caddy (jedyne źródło konfiguracji serwera Caddy — rozdział „Caddy: jedno źródło konfiguracji”), `doctor`, panel operatora i polecenia wołane przez potok (część „Potok repozytoriów i wydań, budowa główna”) czytają ten sam rejestr; testy pilnują, że rejestr ma 26 wpisów i że nic na serwerze nie działa poza nim (naprawa klasy błędu „diagnostyka pod portem Sync”).

## 3. Inwentarz stanu obecnego (serwer danaco-nexus, ns341156)

Serwer: 32 rdzenie, 125 GiB RAM (`/proc/meminfo` 131 492 028 kB), `/` 30 GB (51%), `/danaco` 1,7 TB (82% zajęte, 294 GB wolne).

### 3.1 Jednostki systemd i porty Nexusa

| Jednostka | Konto | Nasłuch | Kod / plik konfiguracji | `MemoryMax` / `TasksMax` (odczyt 03.10) | Stan z audytu 06 |
|---|---|---|---|---|---|
| `danaco-nexus-api` | `danaco-nexus` (999) | `127.0.0.1:8930` | `produkcja/biezaca` → `wersje/20261003-113837-1166b63a`, uvicorn `nexus.api.app` | 8 GiB / 142937 | brak `TasksMax` (NISKI „limity usług”) |
| `danaco-nexus-worker` | `danaco-nexus` | — | `python -m nexus.worker` | infinity / 142937 | jednostka z 28.09 zamiast szablonu z utwardzeniem jednostek zgodnym z bwrap (łatka audytu), brak `After=valkey` (WYSOKI) |
| `danaco-nexus-przedsionek` | `danaco-nexus` | `127.0.0.1:8950` | `przedsionek/wersja` | 4 GiB / 142937 | to samo konto co produkcja (WYSOKI „przedsionek bez izolacji”) |
| `danaco-nexus-worker-przedsionek` | `danaco-nexus` | — | jw. | infinity / 142937 | jw. + WYSOKI „workery bez limitów” |
| `danaco-nexus-postgres` | `danaco-nexus` | gniazdo `produkcja/dane/run/.s.PGSQL.5433` (`listen_addresses=` puste) | `/danaco-nexus/danaco-services/postgresql/…/18/bin/postgres` | infinity / 142937 | rola `danaco-nexus` z `rolsuper=t` dla produkcji i przedsionka, brak `pg_ident.conf` (WYSOKI) |
| `danaco-nexus-valkey` | `danaco-nexus` | gniazdo `produkcja/dane/run/valkey.sock` 770, `port 0`, `databases 4` | `konfiguracja/valkey/valkey.conf` | infinity / 142937 | brak hasła i ACL; przedsionek używa `db=2` (WYSOKI) |
| `danaco-nexus-qdrant` | `danaco-nexus` | `127.0.0.1:6335` (HTTP), `6336` (gRPC) | `konfiguracja/qdrant/config.yaml` | infinity / 142937 | bez klucza API, wspólny z przedsionkiem (WYSOKI) |
| `danaco-nexus-languagetool` | `danaco-nexus` | `127.0.0.1:8010` (Java `-Xmx1536m`) | `/danaco-nexus/danaco-services/languagetool` | infinity / 142937 | brak `SuccessExitStatus=143` → fałszywe `failed` (NISKI) |
| `danaco-nexus-chmura` | `danaco-nexus` | `127.0.0.1:8940` | FrankenPHP `/danaco-nexus/danaco-services/frankenphp`, `konfiguracja/chmura/Caddyfile` | infinity / 142937 | binarium bez potwierdzonej sumy wydawcy (NISKI „sumy w instalacja.sh”) |
| `danaco-nexus-chmura-cron` (+ `.timer`) | `danaco-nexus` | — | Nextcloud `cron.php` | infinity / 142937 | limity (NISKI) |
| `danaco-nexus-chmura-test` | `danaco-nexus` | `127.0.0.1:8945` | `przedsionek/konfiguracja/chmura/Caddyfile` | 2 GiB / 142937 | konto produkcji |
| `danaco-nexus-chmura-cron-test` (+ `.timer`) | `danaco-nexus` | — | jw. | — | jw. |
| `danaco-nexus.target` | — | — | `Wants=` wszystkich powyższych | — | `inactive dead` (usługi startowane wprost) |
| `danaco-nexus-kontrola.service/.timer`, `danaco-nexus-raport-marzy.service/.timer`, `danaco-nexus-valkey-test` | — | — | szablony istnieją | **brak na serwerze** (`list-timers` bez nich) | WYSOKI „kontrola cykliczna niezainstalowana” |
| `danaco-nexus-seo-agregaty` (+ `.timer`) | `caddy` | — | `/usr/local/lib/danaco-nexus-seo/agregaty_dziennika.py` | — | kod poza dozwolonymi miejscami, jednostka w repozytorium wskazuje drzewo robocze (NISKI) |
| `danaco-powiadom@<jednostka>.service` | root | — | `deploy/serwer/danaco-powiadom` | — | `OnFailure=` wszystkich usług Nexusa |

### 3.2 Usługi obok Nexusa, które wchodzą do ekosystemu

| Jednostka / kontener | Konto | Nasłuch | Ścieżki | Stan z audytu 06 / odczytu |
|---|---|---|---|---|
| `danaco-poczta` (Stalwart 0.16.24) | `danaco-poczta` (997) | `*:25, 465, 587, 993`, `127.0.0.1:8080` (HTTP/JMAP/zarządzanie) | `/danaco-nexus/danaco-mail/server/app/0.16.24`, `/danaco-nexus/danaco-mail/server/{konfiguracja,dane,logi}` 0700 | brak `danaco-poczta-cert.timer`, `danaco-poczta-logi.*`, puste `OnFailure` (ŚREDNI „jednostki poczty”) |
| `danaco-poczta-cert.path` / `.service` | root | — | `/usr/local/sbin/danaco-poczta-cert` | zainstalowana wersja bez `--kontrola` |
| `nexus-one-sync-przedsionek` (Sync pierwszego toru) | `nexus-one-sync` (992), **w grupie `danaco-nexus` (986)** | `127.0.0.1:8970` | `/danaco/uslugi/nexus-one/sync/przedsionek`, `/etc/danaco/nexus-one/sync-*.env`; baza `nexus_one_sync_test` w klastrze 5433 | WYSOKI „konto obcej usługi w grupie `danaco-nexus`” — potwierdzone odczytem `id nexus-one-sync` 03.10 |
| `nexus-one2@produkcja` / `@przedsionek` (Docker Compose, `oneshot`) | root (docker) | produkcja `127.0.0.1:8990` konto/Gaia, `8991` Sync, `8992` aktualizacje; przedsionek `8980/8981/8982` | katalog wdrożenia `infrastruktura/deploy/stos` w kodzie Nexus One linii 2 (`zrodla-z-nexus-1-0.md`), `/etc/danaco/nexus-one2/<etap>.env`; własne kontenery `postgres` i `valkey` na etap | poza `systemd`-owymi limitami; brak trasy usuwania danych konta (plan naprawy, „Wykonane”) |
| `nexus-one2-zagrozenia@<etap>.timer` | root | — | jw. | aktywne |
| `danaco-caddy` (Caddy 2.11.4) | `caddy` (994) | `*:80, *:443`, `127.0.0.1:8079` (zdrowie), API administracyjne `unix//run/caddy/admin.sock` | `/etc/caddy/Caddyfile`, `/etc/caddy/witryny/{00-domyslna,danaco-nexus,danaco-nexus.rozdzial-app,poczta}.caddy` | `danaco-nexus.caddy:267` nadal `import danaco-nexus-one 127.0.0.1:8960 127.0.0.1:8961` (dziś nikt nie słucha na 8960); `poczta.caddy:28,42` nazwy bez DNS; brak CSP na `nexus.mail.pl`, 401 przedsionka bez HSTS |
| `danaco-diagnostyka` | root | `127.0.0.1:9180`, `10.77.0.2:9180` | `/usr/local/sbin/danaco-diagnostyka`, kod w `/danaco-nexus/danaco-cloud/admin/diagnostyka` (katalog czyszczony po 7 dniach) | KRYTYCZNY z audytu częściowo wykonany 03.10 23:03 (port 8960 → 9180); otwarte: import Caddy, rotacja sekretu Sync, miejsce kodu |
| `danaco-diagnostyka-proba`, `danaco-diagnostyka-proba-akcji` | root | `127.0.0.1:18971` | — | usługi próbne diagnostyki; NIEZNANE — do decyzji właściciela, czy mają zostać |
| Kontenery deweloperskie | root (docker) | Nexus One linia 1 (`nexus-*`): `47300–47304`, `8443` portal, `8025` mailpit; Nexus Mail: `15432` PostgreSQL, `16379` Valkey, `11434` i `47434` Ollama | `nexus-one-1`, `nexus-mail-infra/compose` | stosy deweloperskie, nie produkcja; nie wchodzą do platformy |

### 3.3 PostgreSQL 5433 (odczyt `BEGIN READ ONLY`)

| Baza | Właściciel | Rola | `rolsuper` |
|---|---|---|---|
| `nexus`, `nexus_przedsionek`, `nexus_test`, `nexus_audyt`, `postgres` | `danaco-nexus` | `danaco-nexus` | **t** |
| `nextcloud` / `nextcloud_test` | `nextcloud` / `nextcloud_test` | hasło | f |
| `nexus_one_sync` / `nexus_one_sync_test` | `nexus_one_sync` / `nexus_one_sync_test` | hasło | f |

Ról `nexus_app` (łatka audytu o roli produkcji) i `nexus_test_app` (łatka audytu o oddzieleniu przedsionka od produkcji) nie ma.

### 3.4 Konta systemowe

| Konto | UID | Grupy | Uwagi |
|---|---|---|---|
| `danaco-nexus` | 999 | `danaco-nexus`(986), `ekran`, `srodowiska-klienci` | wszystkie usługi Nexusa produkcji i przedsionka |
| `danaco-poczta` | 997 | `danaco-poczta` | Stalwart |
| `nexus-one-sync` | 992 | `nexus-one-sync`, **`danaco-nexus`** | do usunięcia z grupy (audyt) |
| `caddy` | 994 | `caddy` | serwer Caddy, agregaty SEO |
| `danaco-nexus-test` | — | — | **nie istnieje** (łatka audytu o oddzieleniu przedsionka od produkcji niewykonana) |

### 3.5 Układ monolitu Nexusa 1.0 (dziś; ścieżki w `zrodla-z-nexus-1-0.md`)

`wersje/<RRRRMMDD-GGMMSS-commit>/` (root, niezmienne), `produkcja/{biezaca→wersja, poprzednie/1…5, konfiguracja/ 0700, dane/ 0750, logi/, uzytkownicy/ 0750}`, `przedsionek/{wersja→wersja, konfiguracja/, dane/, logi/}`. W `produkcja/dane`: `postgres/`, `qdrant/`, `valkey/`, `nextcloud/`, `run/` (gniazda), `claude-profil/`, `praca/`, `tmp/`; w `produkcja/uzytkownicy`: `chmura/`, `chmura-konta/`, `kod/`, `pliki/`, `poczta-konta/`, `strony/`. Sekrety w `produkcja/konfiguracja` (pliki 0600: `chmura-sso-sekret`, `chmura-token`, `google-api-key`, `nexus-one-sync-sekret`, `stripe-klucz`, `stripe-webhook`, `vapid`, `oidc-klucze/`, `nexus.env`, `produkcja.env`).

### 3.6 Diagnostyka, dzienniki, metryki

- `doctor` (`backend/nexus/doctor.py`, 725 wierszy): 21 kontroli wbudowanych (kolejność co 10) i moduły `backend/nexus/kontrole/*.py` rejestrowane dekoratorem `@kontrola(rodzaj, kolejnosc)` (`kopia`, `indeksy`, `ptrace`, `rola_bazy`, `konta_probne`, `sumy_programow`, `konfiguracja`, `przedsionek`, `integralnosc_wydania`, `limit_czasu`, `pulapy`, `poczta`, `poczta_logi`, `licencje`, `platnosci`, …); rodzaje `lekka` / `ciezka` / `online`; tryb `--cykliczny` = tylko lekkie. Kontrola cykliczna nie działa (brak timera).
- Dzienniki: format tekstowy (`logging_setup.py`, `FormatBezAdresow`), do journald i pliku w `dane/logs`; bez JSON, bez `request_id` w każdym wierszu.
- Metryki Prometheus i ślady: w Nexus AI brak (`grep prometheus|/metrics` w `backend/nexus` bez wyników). Wzorzec istnieje w `nexus-mail-infra/compose/compose.observability.yaml`: Prometheus 3.7.3, blackbox 0.27.0, Loki 3.5.8, Alloy 1.11.3, Tempo 2.9.0, Grafana 12.2.1; alerty `ServiceDown`, `MailPortDown`, `CertificateExpiresSoon`, `ScrapeFailing`, `SlowHealth`.
- Powiadomienia: `danaco-powiadom@` (e-mail, ograniczenie 1/h), `deploy/serwer/POWIADOMIENIA.md`.

### 3.7 Sieć prywatna

| Element | Stan |
|---|---|
| vRack OVH `10.10.0.0/24` (danaco-nexus `10.10.0.2`, danaco-server `10.10.0.1`) | wg wiedzy właściciela: docelowa sieć prywatna; na danaco-server interfejs wyłączony po restarcie 03.10 — **NIEZNANE, do potwierdzenia** |
| WireGuard dla komputera właściciela | wg pamięci właściciela: brak `wg-danaco` i `/etc/wireguard` na danaco-nexus; jednocześnie `ss` 03.10 ok. 23:15 pokazuje nasłuch `10.77.0.2:9180` (`danaco-diagnostyka`) — **NIEZNANE, sprzeczność do wyjaśnienia** |
| WireGuard `10.66.0.0/24` VPS | do likwidacji z VPS; platforma się do niego nie wpina |

---

## 4. Repozytorium i moduły `nexus-platform` (część eksploatacyjna)

Język: Python 3.12 (zgodnie z produkcją Nexus AI, `instalacja.sh:93` cpython-3.12.14) dla rendererów, `doctor` i API operatora (FastAPI, jak `nexus-identity`); interfejs panelu operatora w React na pakiecie `nexus-design` (powłoka Nexus Home). Katalogi potoku (`potok/`, `wydania/`, `budowa/`) opisuje część „Potok repozytoriów i wydań, budowa główna”, a `migrations/` — (migracja z Nexusa 1.0 – poza planem 2.0).

| Moduł | Zawartość | Źródło istniejące |
|---|---|---|
| `uslugi/skladniki.json` | rejestr 26 składników: `id`, `id_kodu`, role usług (`api`, `worker`, `webhooks`, …), porty bazowe, konta na środowisko, bazy, użytkownik Valkey, token Qdranta, plik Caddy, limity, trwałe katalogi danych, sekrety (nazwy) | nowy; wartości z rozdziału „Tabela docelowa: 26 składników” |
| `uslugi/szablony/` | szablony jednostek: `uslugi/szablony/aplikacja-api.service.szablon`, `aplikacja-worker.service.szablon`, `aplikacja-timer.{service,timer}.szablon`, `aplikacja-migracje.service.szablon`, `postgres.service.szablon`, `valkey.service.szablon`, `qdrant.service.szablon`, `languagetool.service.szablon`, `npm.service.szablon` (Verdaccio, rozdział „Usługi wspólne (w posiadaniu `platforma`)”), `powiadom@.service.szablon`, `srodowisko.target.szablon` (jeden `target` na środowisko i składnik) | `nexus-ai/deploy/systemd/szablony/*.szablon` (utwardzenie zgodne z bwrap z łatki audytu, `OnFailure`, `RequiresMountsFor`) |
| `uslugi/renderuj.py` | render jednostek i plików usług (`pg_hba.conf`, `pg_ident.conf`, `valkey.conf` + `users.acl`, `qdrant/config.yaml`, pliki Caddy) z rejestru i pliku wartości serwera; `--sprawdz` porównuje z zainstalowanymi (kod 1 przy różnicy) | scalenie `nexus-ai/deploy/systemd/renderuj.py` i `deploy/serwer/renderuj.py` |
| `uslugi/zainstaluj.py` | `nexus-platform uslugi przelacz <id> --srodowisko <srod> [--wersja <w>] [--zamek <plik>]` — jedyne polecenie przestawiające dowiązanie środowiska (`architektura-nexus.md`, załącznik „Konwencja środowisk”; rozdział „Kto przestawia dowiązanie środowiska”): z `--wersja` weryfikacja, przestawienie `biezaca`, potem zawsze render, `install -m 0644`, `daemon-reload`, restart `target` składnika, `nexus-doctor --skladnik <id>`; z `--zamek <components.lock.json>` sprawdzenie wpisu `<id>` w zamku (środowiska `test` i `produkcja`); `nexus-platform caddy wdroz --srodowisko <srod>` (rozdział „Caddy: jedno źródło konfiguracji”); `nexus-platform uslugi migruj <id> --srodowisko <srod> --wersja <w> --faza expand\|data\|contract` — start jednostki migracji rolą `_migrator`; `nexus-platform uslugi port <id> --srodowisko <srod> --wewnetrzny` | logika `wypchnij.sh przeladuj`, `porownaj_jednostki` (łatka audytu) i `uklad.sh przestaw` (`rename(2)` dowiązania) |
| `uslugi/caddy.py` | `nexus-platform caddy renderuj --srodowisko <srod> [--zamek <plik>] [--skladnik <id>] --wyjscie <katalog>` (render bez instalacji) i część instalacyjna wołana przez `caddy wdroz` (rozdział „Caddy: jedno źródło konfiguracji”) | `deploy/caddy/*.caddy` (treść), `wypchnij.sh` (porównanie z `/etc/caddy/witryny`) |
| `serwer/values-*.env` | wartości jednostek 2.0 bez sekretów, jeden plik na grupę szablonów (`values-postgres-production.env`, `values-postgres-staging.env`, `values-indeks-python.env` i pozostałe) | nowe; wartości serwera 1.0 (`nexus-ai/deploy/serwer/wartosci-ns341156.env`) nie przechodzą |
| `serwer/programy.lock.json` | przypięte programy usług: nazwa, wersja, adres, **SHA-256**, katalog `/danaco-nexus/danaco-services/<program>/<wersja>` | sumy z `instalacja.sh:329-357` (Valkey, Nextcloud) + nowe dla Qdranta, FrankenPHP, Stalwarta, Caddy, LanguageTool, JDK, Prometheus, Alertmanager, Loki, Alloy, Tempo, Grafana, blackbox, programu runnera GitHub, Node 26.8.2 i Verdaccio (po zgodzie właściciela, sprawa 11) |
| `serwer/instaluj.py` | instalacja programów z `programy.lock.json` (odmowa przy złej sumie przed rozpakowaniem), konta i grupy (`serwer/konta.py`), katalogi środowisk, `tmpfiles.d`, `sysctl` (`90-danaco-nexus.conf`) | `nexus-ai/deploy/instalacja.sh`, `deploy/serwer/sysctl-danaco-nexus.conf` |
| `serwer/sekrety.py` | `zaloz|rotuj|sprawdz <id> <nazwa>`: zapis atomowy 0600 root, `umask 077`, bez wypisywania wartości; manifest nazw w rejestrze | `nexus-ai/deploy/zapisz-*.sh`, `ROTACJA-SEKRETOW.md` |
| `serwer/caddy/` | `00-nexus-wspolne.caddy` (fragmenty: nagłówki bezpieczeństwa, `handle_errors`, dziennik bez kodu, bez indeksu, `X-Request-Id`) — wyłącznie stałe fragmenty; pliki `nexus-<id>.caddy` nie leżą w repozytorium, renderuje je `uslugi/caddy.py` z rejestru | `deploy/caddy/danaco-nexus.caddy`, `poczta.caddy`, `deploy/chmura/sso-sekret.caddy` |
| `serwer/potok/` | konta, grupy, katalogi i jednostki dla potoku (rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”): `konta-potoku.json` (`nexus-ci`, `nexus-wydania`, `nexus-build`, `nexus-potok`, `nexus-npm`, `nexus-postgres-ci`), szablony `danaco-nexus-runner@.service`, `danaco-nexus-runnery.slice`, `danaco-nexus-rejestr-przyjecie.{path,service,timer}`, `danaco-nexus-2-postgres-ci.service`, `sudoers.d/danaco-nexus-potok`, `nftables.d/danaco-nexus-runnery.nft` | nowy; wymagania części „Potok repozytoriów i wydań, budowa główna”, rozdziałów „Izolacja kontroli jakości i budowy”, „Rejestr produkcji wewnętrznej, kanały i środowiska” oraz „Sekrety potoku i środowisk, uprawnienia kont potoku” |
| `serwer/dokumenty/` | `ZIMNY-START.md`, `ROTACJA-SEKRETOW.md`, `POWIADOMIENIA.md`, `ODDZIELENIE-SRODOWISK.md` (następca łatki audytu o oddzieleniu przedsionka od produkcji) | `nexus-ai/deploy/serwer/*.md` |
| `doctor/` | pakiet `nexus_platform.doctor`: rejestr kontroli dekoratorem (wzorzec `nexus/kontrole/__init__.py`), kontrole platformy (rozdział „Kontrakt gotowości i kontrole `doctor`”), klient kontraktu gotowości składników `GET /health/ready` (port HTTP `+0`, tylko `127.0.0.1`, bez tokenu — rozdział „Kontrakt gotowości i kontrole `doctor`”), CLI `nexus-doctor`, zapis wyników do bazy `nexus_platform`, metryka `nexus_doctor_check_ok` | `nexus-ai/backend/nexus/doctor.py`, `kontrole/` (kontrole infrastruktury przechodzą tu; kontrole dziedzinowe — do składników) |
| `operator/api/` | FastAPI pod `/api/platform/v1/operator/…` (działania operatora) i `/api/platform/v1/…` (stan potoku i cofnięcie, trasy części „Potok repozytoriów i wydań, budowa główna”, rozdział „API dla panelu operatora”) w jednym procesie `danaco-nexus-platform`, jeden RBAC, dziennik działań, ograniczenie 60 żądań/min (Valkey), adaptery do tras składników wywoływanych tokenem `client_credentials` klienta `nexus-platform-service` (`architektura-nexus.md`, załącznik „Uwierzytelnianie między usługami”) z nagłówkiem `X-Nexus-Operator`; trasa wewnętrzna `GET /api/platform/v1/internal/operator-roles/{sub}` dla `nexus-identity` | `nexus-mail-admin/packages/rbac/src/rbac.ts` (macierz), `apps/admin-api/src/{auth,stores,portal.controller}.ts` (trasy, dziennik) |
| `operator/web/` | moduł panelu w powłoce Nexus Home (`nexus-design`) | nowy; wzorzec ekranów `nexus-mail/apps/admin` |
| `obserwowalnosc/` | jednostki i konfiguracja Prometheus, Alertmanager, blackbox, Loki, Alloy, Tempo, Grafana; reguły alertów; pulpity na składnik (treść pulpitów i SLO — `solutions/12-r12.md`) | `nexus-mail-infra/compose/observability/*` |
| `dane-testowe/` | generator danych syntetycznych środowisk testowych (konta, skrzynki, pliki) — wspólny szkielet; dane dziedzinowe w repozytoriach składników | nowy |
| `testy/` | testy rejestru, rendererów, `caddy adapt`, RBAC, kontroli `doctor` | `nexus-ai/backend/tests/test_jednostki_systemd.py`, `test_kontrole_*.py`, `rbac.test.ts` |

---

## 5. Architektura uruchomieniowa

### 5.1 Konwencje (wiążące dla 26 składników)

#### 5.1.1 Konwencja środowisk (wiążąca: `architektura-nexus.md`, załącznik „Konwencja środowisk”, rozstrzygnięcie „Środowiska”)

| Element | Produkcja | Przedsionek ekosystemu | Przedsionek składnika (repozytorium) |
|---|---|---|---|
| Identyfikator środowiska (`--srodowisko`, `<srod>` w ścieżkach, etykieta `srodowisko` metryk i dzienników) | `produkcja` | `test` | `przedsionek` |
| Jednostka (rola — opcjonalna) | `danaco-nexus-<id kodu>[-<rola>]` | `danaco-nexus-<id kodu>[-<rola>]-test` | `danaco-nexus-<id kodu>[-<rola>]-przedsionek` |
| Jednostka migracji | `danaco-nexus-<id kodu>-migracje.service` | `danaco-nexus-<id kodu>-migracje-test.service` | `danaco-nexus-<id kodu>-migracje-przedsionek.service` |
| `target` składnika | `danaco-nexus-<id kodu>.target` | `danaco-nexus-<id kodu>-test.target` | `danaco-nexus-<id kodu>-przedsionek.target` |
| `target` środowiska | `danaco-nexus-produkcja.target` | `danaco-nexus-test.target` | — (składniki uruchamiane na żądanie potoku) |
| Konto systemowe (UID) | `nexus-<id kodu>` (`1100+n`) | `nexus-<id kodu>-test` (`1200+n`) | `nexus-<id kodu>-przedsionek` (`1300+n`) |
| Grupa gniazd wspólnych | `danaco-nexus-gniazda-produkcja` | `danaco-nexus-gniazda-przedsionki` | `danaco-nexus-gniazda-przedsionki` |
| Baza PostgreSQL | `nexus_<id kodu>` (klaster 5436) | `nexus_<id kodu>_test` (klaster 5434) | `nexus_<id kodu>_przedsionek` (klaster 5434) |
| Rola aplikacji (DML) | `nexus_<id kodu>_app` | `nexus_<id kodu>_test_app` | `nexus_<id kodu>_przedsionek_app` |
| Rola migracji (DDL, tylko jednostka migracji) | `nexus_<id kodu>_migrator` | `nexus_<id kodu>_test_migrator` | `nexus_<id kodu>_przedsionek_migrator` |
| Valkey: instancja | produkcji | przedsionków | przedsionków |
| Valkey: użytkownik ACL, prefiks kluczy, prefiks kanałów | `nexus_<id kodu>`, `<id kodu>:*`, `&<id kodu>.*` | `nexus_<id kodu>_test`, `test:<id kodu>:*`, `&test.<id kodu>.*` | `nexus_<id kodu>_przedsionek`, `przedsionek:<id kodu>:*`, `&przedsionek.<id kodu>.*` |
| Qdrant: instancja, kolekcje (`memory`) | produkcji 6355; `nexus_memory_*` | przedsionków 6345; `test_memory_*` | przedsionków 6345; `przedsionek_memory_*` |
| Porty: HTTP (API, `/health/*`) / wewnętrzny (`/metrics`, trasy usług) | `9200+10·n` / `+1` | `+7` / `+8` | `+5` / `+6` |
| Host (wariant poddomen — decyzja właściciela, rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji”) | `<id>.danaco-nexus.pl`; `home.danaco-nexus.pl`; `danaco-nexus.pl` (witryna, wystawca OIDC, `/zaloguj*`) | `<id>.test.danaco-nexus.pl`; `home.test.danaco-nexus.pl`; `test.danaco-nexus.pl` (witryna i wystawca przedsionka) | `<id>.przedsionek.danaco-nexus.pl` (hasło `basic_auth`, `noindex`) |
| Katalog środowiska składnika | `/danaco-nexus/danaco-projects/danaco-nexus-2.0/nexus-<id kodu>/produkcja/` | wstrzymane (rozstrzygnięcie „Wydanie całej aplikacji”, punkt dziewiąty; `nexus-<id kodu>/test/` powstaje po wskazaniu adresu przez właściciela) | `/danaco-nexus/danaco-projects/danaco-nexus-2.0/nexus-<id kodu>/przedsionek/` |
| Skąd środowisko bierze wersję | wpis `<id>` w `rejestr/ekosystem/kanaly/produkcja/components.lock.json` | wpis `<id>` w `rejestr/ekosystem/kanaly/test/components.lock.json` | kanał `rejestr/skladniki/<id>/kanaly/przedsionek` (ustawia `nexus-wydania przedsionek`) |
| Dowiązanie | `aplikacja` → `../wersje/<w>/files` (to samo co `materialy/potok/wydania/apps/<id>/versions/<w>/files`; dawniej `biezaca`); przestawia wyłącznie `nexus-platform uslugi przelacz <id> --srodowisko <srod> --wersja <w> [--zamek]` | jw. | jw. |
| Uruchomienie | stałe (`multi-user.target` → `danaco-nexus-produkcja.target`) | stałe (`danaco-nexus-test.target`) | na żądanie potoku; zatrzymanie `danaco-nexus-platform-przedsionek-sprzatanie.timer` po 24 h bez przestawienia |

Limity długości (test `testy/test_rejestr.py` dla 26 wpisów): najdłuższe konto `nexus-workspace-przedsionek` — 27 znaków (Linux: 32); najdłuższa rola `nexus_workspace_przedsionek_migrator` — 36 znaków (PostgreSQL: 63).

Dzisiejsze nazwy monolitu Nexus AI zostają do jego wygaszenia (poza planem 2.0) i nie podlegają tej konwencji: jednostka `danaco-nexus-przedsionek` (dzisiejszy przedsionek pod `test.danaco-nexus.pl`), konto `danaco-nexus-test`, rola `nexus_test_app`, katalogi `aplikacja/produkcja/` i `aplikacja/przedsionek/`.


#### 5.1.2 Pozostałe konwencje

| Element | Konwencja | Uzasadnienie |
|---|---|---|
| Jednostka | jak 5.1.1; `PartOf=danaco-nexus-<id>[-test|-przedsionek].target` w każdej jednostce składnika | `architektura-nexus.md`, załącznik „Konwencja środowisk”; `target` pozwala restartować składnik jednym poleceniem |
| Konto systemowe | jak 5.1.1; `--system`, powłoka `/usr/sbin/nologin`, stały UID z rejestru; konta potoku, runnerów i rejestru pakietów `1400–1409` (rozdziały „Usługi wspólne (w posiadaniu `platforma`)” i „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) | stałe UID — `ReadWritePaths` i `chown` odtwarzalne; przed założeniem kontrola `getent passwd <uid>` → brak |
| Grupa | własna grupa konta; **żadne obce konto nie jest członkiem grupy składnika** (kontrola `grupa usług bez innych kont`) | audyt: `nexus-one-sync` w `danaco-nexus` |
| Grupy dostępu wspólnego | `danaco-nexus-gniazda-produkcja`, `danaco-nexus-gniazda-przedsionki` (przedsionek ekosystemu i przedsionek repozytorium dzielą klaster i instancję Valkey; rozdział robią role, `pg_hba` i ACL) oraz `danaco-nexus-gniazda-ci` (rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”); członkami są wyłącznie konta z bazą lub użytkownikiem Valkey | zamiast członkostwa w grupie usług (naprawa audytu) |
| Katalog gniazd wspólnych | `/run/danaco-nexus-gniazda/{produkcja,przedsionki,ci}/` (0750, `root:danaco-nexus-gniazda-<…>`, `tmpfiles.d`): `.s.PGSQL.<port>`, `valkey.sock` (0770) | następca `/run/danaco-nexus-gniazda` z łatki audytu o oddzieleniu przedsionka od produkcji |
| Baza i rola PostgreSQL | jak 5.1.1; rola aplikacji `NOSUPERUSER NOCREATEDB NOCREATEROLE`; logowanie `peer` przez mapę `pg_ident` (konto → rola), `pg_hba` dopuszcza tylko parę baza–rola składnika i środowiska | `architektura-nexus.md`, załącznik „Konwencja środowisk”; audyt: superużytkownik |
| Migracje schematu | rola `nexus_<id>[_test|_przedsionek]_migrator` (właściciel schematu `app` i obiektów), używana tylko przez jednostkę `danaco-nexus-<id>-migracje[-test|-przedsionek].service` (`Type=oneshot`, konto składnika, `Environment=PGUSER=<rola migracji>`, mapa `pg_ident` konto → rola migracji), startowaną poleceniem `nexus-platform uslugi migruj` wołanym przez potok (część „Potok repozytoriów i wydań, budowa główna”); rola aplikacji ma `SELECT/INSERT/UPDATE/DELETE` | rozdział uprawnień DDL i DML; nazwa z `architektura-nexus.md`, załącznik „Konwencja środowisk” |
| Valkey | jedna instancja produkcji i jedna wspólna dla przedsionków; `user default off`; użytkownicy z 5.1.1 z poleceniami `+@all -@admin -@dangerous`; hasło w sekrecie składnika; kanały szyny zdarzeń (`solutions/04-r04.md`) dopisuje rejestr | audyt: Valkey bez hasła |
| Qdrant | jedna instancja produkcji i jedna przedsionków, klucz API administratora (tylko `nexus-platform`), `jwt_rbac: true`; token JWT tylko dla składników z rejestru (`memory`) z dostępem `rw` do kolekcji swojego środowiska (5.1.1) | audyt: Qdrant bez klucza |
| Porty | wyłącznie `127.0.0.1`; wartości z rozdziału „Konwencja środowisk” (n — pozycja składnika w `architektura-nexus.md`, rozdział „Identyfikatory składników”, 0–25): `+0` HTTP podawane przez Caddy (w tym `/health/live`, `/health/ready`); `+1` port wewnętrzny: trasy `/api/<prefiks>/v1/internal/*`, `/api/identity/v1/internal/admin/*`, kolejki `/api/<prefiks>/v1/internal/queues*` i `/metrics`; `+2`, `+3` procesy dodatkowe produkcji (webhooki `billing` 9232, Stalwart, Nextcloud, Sync, aktualizacje); `+5`/`+6` przedsionek składnika, `+7`/`+8` przedsionek ekosystemu; `+4` trzeci port procesów dodatkowych (tylko `mail`, `workspace`, `builder`, `agents` — reguła 11 `architektura-nexus.md`), `+9` rezerwa; procesy dodatkowe przedsionków z puli 9460–9499; porty usług wspólnych w tabeli z rozdziału „Usługi wspólne (w posiadaniu `platforma`)” | rejestr portów sprawdzany kontrolą `port bez właściciela`; zakresy wolne na serwerze (odczyt `ss` 03.10) |
| Caddy | jedno źródło: render z rejestru (rozdział „Caddy: jedno źródło konfiguracji”); jeden plik `/etc/caddy/witryny/nexus-<id kodu>.caddy` na składnik (hosty wyłączne składnika we wszystkich środowiskach + fragmenty tras dla hostów wspólnych) + `00-nexus-wspolne.caddy` + `zz-nexus-hosty-wspolne.caddy`; każdy blok `import nexus-naglowki`, `handle_errors { import nexus-naglowki }`, `reverse_proxy` tylko na port HTTP (`+0`) albo dodatkowy z rejestru (`+2`, `+3` albo port z puli przedsionków), nigdy na `+1` | audyt: nagłówki, 401 bez HSTS, trasy na wolne porty |
| Limity | `MemoryHigh`, `MemoryMax`, `TasksMax`, `CPUWeight`, `MemorySwapMax=0`, `OOMPolicy=continue` w każdej jednostce długo działającej; wartości w rejestrze | audyt: limity usług |
| Utwardzenie | blok utwardzenia zgodnego z bwrap (łatka audytu) z szablonu API (`CapabilityBoundingSet=`, `PrivateDevices`, `ProtectProc=invisible`, `SystemCallFilter`, `RestrictAddressFamilies`, `ProtectSystem=strict`, `ReadWritePaths` tylko katalogi składnika), `UMask=0077`; wyjątki (bwrap agenta) w rejestrze z uzasadnieniem | `danaco-nexus-api.service.szablon` |
| Sekrety | `/etc/danaco/secrets/danaco-nexus-2.0/<srodowisko>/<id>/secrets/` (0700 root, pliki 0600 root; `architektura-nexus.md`, załącznik „Konwencja środowisk”), przekazywane jednostce przez `LoadCredential=<nazwa>:<ścieżka>`; aplikacja czyta `$CREDENTIALS_DIRECTORY/<nazwa>`; w plikach `.env` tylko nazwy plików, nie wartości (`architektura-platnosci.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Bezpieczeństwo i limity”) | konto usługi nie czyta sekretów innych składników ani innych środowisk |
| Uwierzytelnianie wywołań wewnętrznych | `client_credentials` z `private_key_jwt` wg `architektura-nexus.md`, załącznik „Uwierzytelnianie między usługami”, dla każdej trasy na porcie `+1` poza `/health/live` i `/health/ready`; klucz prywatny klienta `nexus-<id>-service` (i `nexus-<id>-<rola>-service`) w `sekrety/` składnika i środowiska | jeden sposób uwierzytelnienia (zastępuje `X-Nexus-Wewnetrzny`, HMAC Sync i `X-Nexus-Sekret`) |
| Dzienniki | JSON w jednym wierszu na stdout → journald (`SyslogIdentifier=nexus-<id>`), pola `ts`, `poziom`, `skladnik`, `srodowisko`, `request_id`, `run_id`, `komunikat`; standard pól — `solutions/12-r12.md` | dziś tekst (`logging_setup.py`) |

### 5.2 Układ katalogów docelowy

**Układ obowiązujący (rozstrzygnięcia „Układ projektu i repozytoriów Nexus 2.0” i „Wydanie całej aplikacji” z `architektura-nexus.md`, stan 07.10.2026).** Dawny katalog `/danaco/nexus/` nie istnieje: Nexus 2.0 leży w `/danaco-nexus/danaco-projects/danaco-nexus-2.0`, sekrety poza projektem w `/etc/danaco/secrets/danaco-nexus-2.0/` (rozstrzygnięcie „Zasoby systemowe Nexus 2.0”).

```
/danaco-nexus/danaco-projects/danaco-nexus-2.0/
├── nexus-<aplikacja>/                    16 aplikacji (rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”)
│   ├── kod/                              repozytorium wewnętrzne (git, bez zdalnego)
│   ├── wersje/<wersja>/                  wydania przyjęte przez potok: files/, manifest.json, MANIFEST.sha256
│   ├── przedsionek/                      aplikacja → ../wersje/<wersja>/files, konfiguracja/, dane/
│   ├── produkcja/                        aplikacja → ../wersje/<wersja>/files, konfiguracja/, dane/
│   └── przywracanie/                     punkty cofnięcia 1…20 i bazowy (dowiązania na ../wersje/)
├── repozytorium/                         jedyne repozytorium GitHub (platforma, umowy, wydania, testy-e2e, dokumentacja)
└── materialy/
    ├── potok/
    │   ├── wydania/                      rejestr wydań: incoming/{work,ready}, apps/<aplikacja>/{versions,channels},
    │   │                                 ecosystem/<wersja>/ i ecosystem/channels/, keys/, log/
    │   ├── rejestry/                     npm/, python/simple/ (PEP 503), models/, published.jsonl
    │   ├── locks/  runs/  reports/       blokady, przebiegi i raporty potoku
    │   ├── runners/{ci,build,releases}/  domy kont nexus-ci, nexus-build, nexus-releases
    │   └── postgres-ci/                  klaster baz testowych
    └── budowa/                           warsztat budowy (stan, dzienniki, drzewa robocze)
/etc/danaco/secrets/danaco-nexus-2.0/
├── <production|test|staging>/<id>/secrets/   sekrety składników (manifest `secrets_manifest.py`)
├── pipeline/{secrets,release-signing.pub}    klucz podpisu wydań, tokeny GitHub
└── runners/{secrets,release-secrets}/        sekrety runnerów, klucze podpisu klientów
```

Nazwy dawnego układu w dalszej części dokumentu i w innych dokumentach czyta się według tabeli:

| Dawna nazwa | Obecne miejsce |
|---|---|
| `rejestr/skladniki/<id>/wersje/<w>/pliki` | `materialy/potok/wydania/apps/<id>/versions/<w>/files` (dowiązanie `versions` → `nexus-<id>/wersje`) |
| `rejestr/skladniki/<id>/kanaly/*` | `materialy/potok/wydania/apps/<id>/channels/*` |
| `rejestr/ekosystem/wersje/<we>`, `rejestr/ekosystem/kanaly/*` | `materialy/potok/wydania/ecosystem/<we>`, `materialy/potok/wydania/ecosystem/channels/*` |
| `rejestr/przyjecia/{robocze,gotowe}` | `materialy/potok/wydania/incoming/{work,ready}` |
| `rejestr/klucze/rejestr.pub`, `rejestr/dziennik/zdarzenia.jsonl` | `materialy/potok/wydania/keys/release-signing.pub` (kopia klucza `/etc/danaco/secrets/danaco-nexus-2.0/pipeline/release-signing.pub`, zakładana przy instalacji narzędzia potoku), `materialy/potok/wydania/log/events.jsonl` |
| `wykonanie/` | `materialy/budowa/` (warsztat budowy) |
| `rejestr/npm`, `rejestr/pakiety/python`, `rejestr/pakiety/wydane.jsonl` | `materialy/potok/rejestry/npm`, `materialy/potok/rejestry/python`, `materialy/potok/rejestry/published.jsonl` |
| `aplikacja/srodowiska/<srod>/<id>/` (`biezaca`, `konfiguracja/`, `dane/`) | `nexus-<id>/<przedsionek|produkcja>/` (`aplikacja`, `konfiguracja/`, `dane/`); środowisko `test` wstrzymane (rozstrzygnięcie „Wydanie całej aplikacji”, punkt dziewiąty) |
| `aplikacja/srodowiska/<srod>/<id>/sekrety/` | `/etc/danaco/secrets/danaco-nexus-2.0/<production|test|staging>/<id>/secrets/` |
| `aplikacja/wspolne/{produkcja,przedsionki}/` | dane usług wspólnych: `nexus-home/<produkcja|przedsionek>/dane/` (klaster PostgreSQL, Qdrant; rozstrzygnięcie „Zasoby systemowe Nexus 2.0”, punkt drugi) |
| `aplikacja/wspolne/ci/postgres` | `materialy/potok/postgres-ci` |
| `potok/sekrety/` | `/etc/danaco/secrets/danaco-nexus-2.0/pipeline/secrets/` |
| `potok/robocze/blokady/`, `potok/robocze/` | `materialy/potok/locks/`, `materialy/potok/runs/` |
| `runnery/<grupa>/`, `runnery/sekrety/`, `runnery/wydania-sekrety/` | `materialy/potok/runners/<grupa>/`, `/etc/danaco/secrets/danaco-nexus-2.0/runners/secrets/`, `/etc/danaco/secrets/danaco-nexus-2.0/runners/release-secrets/` |
| `aplikacja/{produkcja,przedsionek,wersje}` (monolit) | układ Nexusa 1.0 — pochodzenie w `zrodla-z-nexus-1-0.md`; nie jest zależnością 2.0 |

Ścieżki względne `materialy/…` i `nexus-<id>/…` liczy się od `/danaco-nexus/danaco-projects/danaco-nexus-2.0`; dla części i modułów `nexus-<id>` oznacza aplikację, do której należą (`website`, `identity`, `billing`, `home-app` → `nexus-home`; `agent`, `memory`, `agents`, `workspace`, `builder`, `studio`, `video`, `audio` → `nexus-ai`; rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”, punkt pierwszy) — tak samo w rejestrze wydań `materialy/potok/wydania/apps/<aplikacja>` (`home`, `ai`, …), a usługi wspólne platformy trzymają dane w `nexus-home/<przedsionek|produkcja>/dane/`. Poniższy schemat to projekt sprzed rozstrzygnięcia „Układ projektu i repozytoriów Nexus 2.0”, zostawiony jako opis zasad (jedno miejsce artefaktów, jedno dowiązanie środowiska, kanały w rejestrze).

Jedno miejsce artefaktów: **rejestr** (`/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/versions/<wersja>/files/`, root, bez zapisu; `architektura-nexus.md`, załącznik „Konwencja środowisk”). Katalog środowiska składnika `aplikacja/srodowiska/<srod>/<id>/` ma jedno dowiązanie `biezaca`, przestawiane wyłącznie przez `nexus-platform uslugi przelacz`; historia wersji i cofnięcie są w kanałach rejestru (`rejestr/skladniki/<id>/kanaly/*-poprzednie/1…5`, `rejestr/ekosystem/kanaly/{test,produkcja}-poprzednie/1…5`), nie w środowisku.

```
(dawny /danaco/nexus/)
├── rejestr/                                          część „Potok repozytoriów i wydań, budowa główna”, rozdział „Rejestr produkcji wewnętrznej, kanały i środowiska” (katalog i prawa: krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki”)
│   ├── przyjecia/{robocze,gotowe}/<repozytorium>--<run_id>/
│   ├── skladniki/<id>/wersje/<wersja>/pliki/         niezmienne artefakty, root, 555/444
│   ├── skladniki/<id>/kanaly/{przedsionek,wewnetrzna}[-poprzednie/1…5]   kanały składnika (potok)
│   ├── ekosystem/wersje/<wersja>/                    zamek components.lock.json, migawka caddy/<srod>/
│   ├── ekosystem/kanaly/{test,produkcja}[-poprzednie/1…5]          kanały ekosystemu (potok)
│   ├── npm/                                          magazyn Verdaccio (konto danaco-nexus-npm, krok „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)”)
│   └── pakiety/python/simple/                        indeks PEP 503 (zapis nexus-potok, odczyt caddy; krok „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)”)
├── aplikacja/
│   ├── README.md
│   ├── srodowiska/                                   root 0755 (`architektura-nexus.md`, załącznik „Konwencja środowisk”)
│   │   ├── produkcja/<id kodu>/
│   │   │   ├── biezaca → /danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/versions/<wersja>/files   jedyne dowiązanie środowiska
│   │   │   ├── konfiguracja/  0750 root:nexus-<id>   pliki .env bez sekretów, konfiguracja usługi
│   │   │   ├── sekrety/       0700 root              pliki 0600, LoadCredential
│   │   │   ├── dane/          0700 nexus-<id>        stan usługi, HOME, tmp
│   │   │   ├── uzytkownicy/   0700 nexus-<id>        dane klientów składnika (pliki, strony, kod…)
│   │   │   └── logi/          0700 nexus-<id>        dzienniki plikowe, jeśli usługa ich wymaga
│   │   ├── test/<id kodu>/                           ten sam układ, konta nexus-<id>-test (przedsionek ekosystemu)
│   │   └── przedsionek/<id kodu>/                    ten sam układ, konta nexus-<id>-przedsionek (przedsionek składnika)
│   ├── wspolne/
│   │   ├── produkcja/{postgres,valkey,qdrant}/       dane usług wspólnych produkcji (konto nexus-platform)
│   │   ├── przedsionki/{postgres,valkey,qdrant}/     dane usług wspólnych przedsionków (konto danaco-nexus-platform-test)
│   │   ├── ci/postgres/                              klaster testowy CI (konto danaco-nexus-postgres-ci, rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”)
│   │   ├── languagetool/
│   │   ├── obserwowalnosc/{prometheus,alertmanager,loki,tempo,grafana}/
│   │   └── sekrety/                                  0700 root: klucz administratora Qdranta, hasła ACL (źródło users.acl)
│   └── produkcja/, przedsionek/, wersje/             układ monolitu Nexus AI (dzisiejszy) — do jego wygaszenia (poza planem 2.0)
├── potok/                                            konto nexus-potok (rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”)
│   ├── README.md
│   ├── sekrety/      0700 nexus-potok                klucz podpisu, tokeny GitHub, token publikacji npm (pliki 0600)
│   └── robocze/      0700 nexus-potok                obserwacja.json, blokady/<srod>.blokada, blokady/przedsionek/<id>.blokada
└── runnery/                                          rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”
    ├── README.md
    ├── sekrety/      0700 root                       token do rejestracji runnerów (0600) — usunięty z planem (krok „Jednostki runnerów jednorazowych z limitami”)
    ├── ci/<n>/  wydania/<n>/  build/<n>/             katalogi robocze jednorazowe (właściciel: konto grupy runnera)
    └── wydania-sekrety/  0700 nexus-wydania          klucze podpisu klientów (Authenticode, Android), 0600
```

Każdy katalog ma `README.md` z wykazem (zlecenie: opis katalogu to `README.md`; dziś `aplikacja/README.md`). Monolit (`aplikacja/produkcja/`, `aplikacja/przedsionek/`) i składniki (`aplikacja/srodowiska/`) współistnieją do jego wygaszenia (poza planem 2.0) — kolizji nazw pilnuje test z 5.1.1. Przejście z dzisiejszego układu (`produkcja/{dane,uzytkownicy}` wspólne dla monolitu) na układ per składnik wykonuje (migracja z Nexusa 1.0 – poza planem 2.0) (migracja danych) z rejestrem ścieżek źródłowych z tego dokumentu (rozdział „Model danych (baza `nexus_platform`)”, pole `zrodla_migracji`).

#### 5.2.1 Kto przestawia dowiązanie środowiska

| Krok | Kto | Co |
|---|---|---|
| Decyzja, która wersja ma stać w środowisku | potok (część „Potok repozytoriów i wydań, budowa główna”: `nexus-wydania przedsionek`, `ekosystem test`, `ekosystem promuj`, `ekosystem cofnij`) | wybór wersji z rejestru albo z zamka wersji ekosystemu |
| Przestawienie dowiązania składnika i przeładowanie | `nexus-platform uslugi przelacz <id> --srodowisko <srod> --wersja <w> [--zamek <plik>]`, uruchamiane przez konto `nexus-potok` przez `sudo -n` (dopuszczone w `sudoers.d/danaco-nexus-potok`, rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) | 1) sprawdza: katalog `rejestr/skladniki/<id>/wersje/<w>/pliki` istnieje i jest własnością root bez prawa zapisu; `cosign verify-blob --key rejestr/klucze/rejestr.pub` manifestu; dla `test` i `produkcja`: `--zamek` leży w `rejestr/ekosystem/wersje/*/` i ma wpis `<id>` = `<w>`; dla `przedsionek`: wersja ma status przyjętej w dzienniku rejestru; 2) `ln -s` do pliku tymczasowego + `rename(2)` na `biezaca` (atomowo); 3) render i instalacja jednostek, restart `danaco-nexus-<id>[-test|-przedsionek].target`; 4) `nexus-doctor --srodowisko <srod> --skladnik <id>`; kod ≠ 0 przy którymkolwiek błędzie (potok decyduje o cofnięciu tym samym poleceniem z wersją z kanału `*-poprzednie/1`) |
| Serwer Caddy | `nexus-platform caddy wdroz --srodowisko <srod>` (jw.) | rozdział „Caddy: jedno źródło konfiguracji” |
| Migracje | `nexus-platform uslugi migruj` (`sudo -n`, jw.) | start `danaco-nexus-<id>-migracje[-test|-przedsionek].service` z `Environment=NEXUS_WERSJA=<w>`; jednostka wykonuje `[migrations] command` z `nexus-release.toml` wersji rolą `_migrator` |
| Pilnowanie zgodności | kontrola `doctor` `dowiązania zgodne z kanałami` (rozdział „Kontrakt gotowości i kontrole `doctor`”) | `biezaca` każdego składnika w `produkcja` i `test` = wpis w `aplikacja/srodowiska/<srod>/ekosystem/components.lock.json`; w `przedsionek` — ścieżka w `rejestr/skladniki/<id>/wersje/` |

Kanały rejestru (`wewnetrzna`) przestawia wyłącznie potok; dowiązania środowisk wyłącznie powyższe polecenie (`architektura-nexus.md`, załącznik „Konwencja środowisk”). Monolit Nexusa 1.0 działa po staremu (`aplikacja/produkcja/biezaca`); przeniesienie go na rejestr jest poza planem 2.0 (decyzja właściciela 07.10.2026).

### 5.3 Tabela docelowa: 26 składników

Kolumny: n — pozycja (porty), jednostki produkcji (przedsionek ekosystemu i przedsionek repozytorium: ten sam zestaw z przyrostkiem `-przedsionek` z 5.1.1), konto produkcji (`-test`, `-przedsionek` analogicznie), baza/rola produkcji (przedsionki wg 5.1.1), Valkey (użytkownik ACL produkcji), Qdrant, plik Caddy z hostami i trasami produkcji. Adresy według rekomendacji `architektura-nexus.md`, rozdział „Adresy” (wariant poddomen = `architektura-design.md`, rozdział „Adresy aplikacji — decyzja”, wariant C; decyzja właściciela — rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji”): `danaco-nexus.pl` należy do witryny (obsługa domyślna, ostatni `handle` — `architektura-witryna.md`, rozdział „Prefiksy adresów i podział hosta”), do dostawcy OIDC i do ekranów `/zaloguj*` z artefaktu `nexus-home`; Nexus Home stoi pod `home.danaco-nexus.pl`; każda aplikacja i usługa Premium pod `<id>.danaco-nexus.pl`. W przedsionku ekosystemu hosty mają człon `.test.` (`home.test.danaco-nexus.pl`, `<id>.test.danaco-nexus.pl`, `test.danaco-nexus.pl` dla witryny, wystawcy przedsionka i `/zaloguj*`), w przedsionku repozytorium — `<id>.przedsionek.danaco-nexus.pl`. Dla aplikacji Free i usług Premium tabela wyznacza **miejsce** (konto, port, baza, plik tras); role usług podaje rejestr zgodnie z architekturą składnika. Port wewnętrzny (`+1`, także `/metrics`) nigdy nie jest celem Caddy; kolumna ostatnia podaje porty HTTP i wewnętrzny.

| n | Składnik (`id`) | Repozytorium | Jednostki produkcji | Konto | Baza / rola PG | Valkey | Qdrant | Caddy (`/etc/caddy/witryny/…`): host i trasy produkcji | Port HTTP / wewn. |
|---|---|---|---|---|---|---|---|---|---|
| 0 | `home` | `nexus-home` | `danaco-nexus-home` (BFF i SPA; `architektura-home.md`, rozdział „Z usługami Nexus Premium”), `danaco-nexus-home-events` (outbox, konsumenci zdarzeń, sprzątanie; `architektura-home.md`, rozdział „Repozytorium i moduły”) | `nexus-home` | `nexus_home` / `nexus_home_app`, `nexus_home_migrator` | `nexus_home` | — | `nexus-home.caddy`: `home.danaco-nexus.pl` — `/` (SPA, `file_server` `web/app` z `try_files` na `/index.html`), `/api/home/v1/*` → 9200 (w tym powrót OIDC klienta `nexus-home-web` `/api/home/v1/auth/callback` oraz `/api/home/v1/auth/login`, `…/logout`); `/api/home/v1/internal/*` → `respond 404`; fragment `(nexus-home-logowanie)` dla hosta wspólnego wystawcy `danaco-nexus.pl` — `/zaloguj`, `/zaloguj/*` → `file_server` `web/auth` z `try_files {path} /zaloguj/index.html` (`architektura-home.md`, rozdział „Z usługami Nexus Premium”); poza `/zaloguj*` **nie** zajmuje `danaco-nexus.pl` | 9200 / 9201 |
| 1 | `tozsamosc` | `nexus-identity` | `danaco-nexus-identity` (API), `danaco-nexus-identity-worker` (outbox, wysyłka poczty, sprzątanie; `architektura-tozsamosc.md` rozdz. A.3) | `nexus-identity` | `nexus_identity` / `nexus_identity_app`, `nexus_identity_migrator` | `nexus_identity` (liczniki logowań, sesje) | — | `nexus-identity.caddy`: fragment dla hosta wspólnego `danaco-nexus.pl` — `/.well-known/openid-configuration`, `/.well-known/oauth-authorization-server`, `/.well-known/jwks.json`, `/.well-known/apple-developer-domain-association.txt` (`architektura-tozsamosc.md` D.1), `/oauth/*` (w tym `/oauth/userinfo`), `/api/identity/v1/*` → 9210; `/api/identity/v1/internal/*` i `/api/identity/v1/internal/admin/*` → `respond 404` (dostępne tylko na porcie wewnętrznym 9211); **bez** `/logowanie*` i `/userinfo` (ekrany logowania pod `/zaloguj*` należą do `home`) | 9210 / 9211 |
| 2 | `platforma` | `nexus-platform` | `danaco-nexus-platform` (API `/api/platform/v1/operator/*` i `/api/platform/v1/components`, pliki panelu), `danaco-nexus-platform-support` (moduły `support` i `help`, 9222/9223), `danaco-nexus-platform-support-import`, `danaco-nexus-platform-support-sla.service/.timer`, `danaco-nexus-platform-status.service/.timer` (temat „Wsparcie i eksploatacja”, rozdział „Wsparcie, strona stanu i centrum pomocy (moduły wsparcia)”), `danaco-nexus-platform-doctor@<srod>.service/.timer`, `danaco-nexus-platform-doctor-ostrzezenia.service/.timer`, `danaco-nexus-platform-przedsionek-sprzatanie.service/.timer`, usługi wspólne (5.4), jednostki potoku i runnerów (5.8) | `nexus-platform` | `nexus_platform` / `nexus_platform_app`, `nexus_platform_migrator` | `nexus_platform` (limit żądań panelu) | klucz administratora | `nexus-platform.caddy`: etap 1 — brak bloku panelu (dostęp tunelem SSH do 9220, rozdział „Sieć prywatna i dostępność panelu operatora”); etap 2 — blok `operator.danaco-nexus.internal` z `bind` na adresie sieci prywatnej: `/` (panel), `/api/platform/v1/operator/*` (w tym powrót OIDC `/api/platform/v1/operator/auth/callback`), `/api/platform/v1/*` → 9220, `/operator/grafana/*` (przez panel), `^/api/platform/v1/internal/` i `/health/*` → `respond 404`; blok `127.0.0.1:4874` indeksu Python (rozdział „Usługi wspólne (w posiadaniu `platforma`)”); fragment hosta wspólnego `danaco-nexus.pl` — `POST /api/platform/v1/support/kontakt` → 9222 (`request_body { max_size 32KB }`); `status.danaco-nexus.pl` (`status.test.` z hasłem przedsionka) — `file_server` z `…/<srod>/platform/dane/status/` | 9220 / 9221; wsparcie 9222 / 9223 |
| 3 | `platnosci` | `nexus-billing` | `danaco-nexus-billing` (API: trasy klienta na 9230, trasy usług, importu i operacyjne na 9231, `/metrics` 9231), `danaco-nexus-billing-webhooks` (przyjmowanie webhooków Stripe na 9232 i pętle w tle: ponawianie zdarzeń, wygaszanie rezerwacji, publikacja `event_outbox`, alarm przydziału — `architektura-platnosci.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Cel i miejsce w ekosystemie”, decyzja „Jednostka webhooków prowadzi też pętle w tle”), `danaco-nexus-billing-raport-marzy.service/.timer` (`architektura-platnosci.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Repozytorium i moduły”) | `nexus-billing` | `nexus_billing` / `nexus_billing_app`, `nexus_billing_migrator` | `nexus_billing` (sygnał `billing:webhooks:wake`, liczniki częstotliwości) | — | `nexus-billing.caddy`: `billing.danaco-nexus.pl` — `/api/billing/v1/*` → 9230 (`architektura-platnosci.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Repozytorium i moduły”); `/api/billing/v1/webhooks/stripe` → 9232 (bez tokenu — podpis `Stripe-Signature`, `request_body { max_size 1MB }`, w przedsionku ekosystemu wyjątek od hasła przedsionka); `^/api/billing/v1/internal/` i `/health/*` → `respond 404` (trasy usług i `GET /api/billing/v1/entitlements/{sub}` tylko na porcie wewnętrznym 9231); zmiana adresu webhooka w panelu Stripe — krok „Przełączenie produkcji” planu `plan-wykonawczy-platnosci.md` w oknie przełączenia „tożsamość, płatności, profil Home” | 9230 / 9231; webhooki 9232 |
| 4 | `design` | `nexus-design` | brak usługi (pakiety wbudowywane w budowy aplikacji, rodzaj `package` — część „Potok repozytoriów i wydań, budowa główna”, rozdział „`components.lock.json`”; publikacja do rejestru pakietów, krok „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)”) | — | — | — | — | brak pliku w produkcji; przedsionek składnika `design.przedsionek.danaco-nexus.pl` — dokumentacja komponentów (`file_server`, `noindex`, `architektura-design.md`, rozdział „Kontrakty wspólne, wartości składnika i oznaczenia”) | — |
| 5 | `witryna` | `nexus-website` | brak usługi HTTP (pliki statyczne); `danaco-nexus-website-seo-agregaty.service/.timer` (agregaty dziennika serwera Caddy), `danaco-nexus-website-seo-zgloszenie.service` (IndexNow i mapa po promocji publicznej) — tylko produkcja | `nexus-website` (tylko jednostki SEO) | — | — | — | wpis `website` (`architektura-witryna.md`, rozdział „Wpis witryny w rejestrze składników `nexus-platform/uslugi/skladniki.json`”): fragment hosta wspólnego `danaco-nexus.pl` — obsługa domyślna (ostatni `handle`, `domyslna: true`): `file_server` z `aplikacja/srodowiska/produkcja/website/biezaca/strona-produkcja` (w `test` i `przedsionek` — `strona-przedsionek`) z polami `pliki.*` (`try_files`, adres kanoniczny, pamięć podręczna, 404, `noindex` przedsionków) dla każdej ścieżki niezajętej przez inne składniki; `www.danaco-nexus.pl` → 301; ścieżki zarezerwowane z `architektura-witryna.md`, rozdział „Prefiksy adresów i podział hosta”, sprawdzane testem renderu | — |
| 6 | `migracja` | `nexus-platform/migracje` | brak stałej; `danaco-nexus-platform-migracja@<krok>.service` (`oneshot`, konto składnika docelowego) | konto składnika docelowego | dostęp tymczasowy rolą `_migrator` składnika (np. `nexus_identity_migrator`, `architektura-tozsamosc.md`, rozdział „Model danych (baza `nexus_identity`)”) | — | — | — (reguły przejściowe i przekierowania 301 migracja z Nexusa 1.0 – poza planem 2.0 jako fragment `nexus-migracja.caddy` dla hostów wspólnych `danaco-nexus.pl`, `api.danaco-nexus.pl`, `app.danaco-nexus.pl`, usuwany po oknie przejściowym) | — |
| 7 | `mail` | `nexus-mail` | `danaco-nexus-mail` (webmail/BFF), `danaco-nexus-mail-control` (control-plane), `danaco-nexus-mail-stalwart` (dziś `danaco-poczta`), `danaco-nexus-mail-stalwart-cert.service/.timer/.path`, `danaco-nexus-mail-stalwart-logi.service/.timer` | `nexus-mail` (Stalwart dziś `danaco-poczta`) | `nexus_mail` / `nexus_mail_app` (control-plane); magazyn Stalwarta RocksDB w `dane/` | `nexus_mail` | — | `nexus-mail.caddy`: `mail.danaco-nexus.pl` — `/` (webmail), `/api/mail/v1/*`, `/jmap/*` i `/.well-known/jmap` → Stalwart; `nexus.mail.pl`, `www.nexus.mail.pl` (z dzisiejszego `poczta.caddy`); `mta-sts.nexus.mail.pl`, `autoconfig.nexus.mail.pl` dopiero po rekordach DNS (D30) | 9270 / 9271; Stalwart HTTP 9272; SMTP/IMAP `25, 465, 587, 993` publicznie |
| 8 | `one` | `nexus-one` | `danaco-nexus-one-sync`, `danaco-nexus-one-update` (dziś `nexus-one2@` w Docker i `nexus-one-sync-przedsionek`) | `nexus-one` | `nexus_one` / `nexus_one_app` (dziś `nexus_one_sync*` i kontenery `postgres`) | `nexus_one` | — | `nexus-one.caddy`: `one.danaco-nexus.pl` — `/`, `/api/one/v1/*`; fragment dla hostów wspólnych `danaco-nexus.pl` i `api.danaco-nexus.pl` — `/nexus-one/sync/*` → Sync, `/nexus-one/update/*` → aktualizacje (dzisiejsze adresy klientów do migracji klienta, `architektura-design.md`, rozdział „Adresy aplikacji — decyzja”, migracja z Nexusa 1.0 – poza planem 2.0) | 9280 / 9281; Sync 9282, aktualizacje 9283 |
| 9 | `cloud` | `nexus-cloud` | `danaco-nexus-cloud` (API), `danaco-nexus-cloud-nextcloud` (FrankenPHP, dziś `danaco-nexus-chmura`), `danaco-nexus-cloud-nextcloud-cron.service/.timer` | `nexus-cloud` | `nexus_cloud` / `nexus_cloud_app`; Nextcloud: `nexus_cloud_nextcloud` / `nexus_cloud_nextcloud_app` (dziś `nextcloud` z hasłem) | `nexus_cloud` (blokady plików Nextcloud) | — | `nexus-cloud.caddy`: `cloud.danaco-nexus.pl` — `/api/cloud/v1/*` → API, reszta → Nextcloud (SSO `forward_auth` do `nexus-identity` `GET /api/identity/v1/sso/forward-auth` na `127.0.0.1:9210`, trasa niepublikowana, do czasu `user_oidc` — `architektura-tozsamosc.md`, rozdział „Nextcloud (Nexus Cloud)”) | 9290 / 9291; Nextcloud 9292 |
| 10 | `photos` | `nexus-photos` | `danaco-nexus-photos`, `danaco-nexus-photos-worker` (miniatury) | `nexus-photos` | `nexus_photos` / `nexus_photos_app` | `nexus_photos` | — | `nexus-photos.caddy`: `photos.danaco-nexus.pl` — `/`, `/api/photos/v1/*` | 9300 / 9301 |
| 11 | `calendar` (z notatkami) | `nexus-calendar` | `danaco-nexus-calendar` | `nexus-calendar` | `nexus_calendar` / `nexus_calendar_app` (dane w Stalwarcie — JMAP) | `nexus_calendar` | — | `nexus-calendar.caddy`: `calendar.danaco-nexus.pl` — `/`, `/api/calendar/v1/*` | 9310 / 9311 |
| 12 | `contacts` | `nexus-contacts` | `danaco-nexus-contacts` | `nexus-contacts` | `nexus_contacts` / `nexus_contacts_app` | `nexus_contacts` | — | `nexus-contacts.caddy`: `contacts.danaco-nexus.pl` — `/`, `/api/contacts/v1/*` | 9320 / 9321 |
| 13 | `password` | `nexus-password` | `danaco-nexus-password` | `nexus-password` | `nexus_password` / `nexus_password_app` | `nexus_password` | — | `nexus-password.caddy`: `password.danaco-nexus.pl` — `/`, `/api/password/v1/*` | 9330 / 9331 |
| 14 | `wallet` | `nexus-wallet` | `danaco-nexus-wallet` | `nexus-wallet` | `nexus_wallet` / `nexus_wallet_app` | `nexus_wallet` | — | `nexus-wallet.caddy`: `wallet.danaco-nexus.pl` — `/`, `/api/wallet/v1/*` | 9340 / 9341 |
| 15 | `chat` | `nexus-chat` | `danaco-nexus-chat` (WebSocket) | `nexus-chat` | `nexus_chat` / `nexus_chat_app` | `nexus_chat` (pub/sub) | — | `nexus-chat.caddy`: `chat.danaco-nexus.pl` — `/`, `/api/chat/v1/*` (WebSocket) | 9350 / 9351 |
| 16 | `search` | `nexus-search` | `danaco-nexus-search`, `danaco-nexus-search-indexer` | `nexus-search` | `nexus_search` / `nexus_search_app` (silnik indeksu — `solutions/06-r06.md`) | `nexus_search` | — (semantyka przez API `memory`) | `nexus-search.caddy`: `search.danaco-nexus.pl` — `/`, `/api/search/v1/*` | 9360 / 9361 |
| 17 | `agent-nexus` | `nexus-agent` | `danaco-nexus-agent` (API przebiegów, SSE), `danaco-nexus-agent-worker` (start przebiegów i zadań, runner, most MCP) | `nexus-agent` | `nexus_agent` / `nexus_agent_app` | `nexus_agent` | — | `nexus-agent.caddy`: `agent.danaco-nexus.pl` — `/`, `/api/agent/v1/*` | 9370 / 9371 |
| 18 | `ai` | `nexus-ai` | `danaco-nexus-ai` | `nexus-ai` | `nexus_ai` / `nexus_ai_app` | `nexus_ai` | — | `nexus-ai.caddy`: `ai.danaco-nexus.pl` — `/`, `/api/ai/v1/*` | 9380 / 9381 |
| 19 | `memory` | `nexus-memory` | `danaco-nexus-memory`, `danaco-nexus-memory-indexer` | `nexus-memory` | `nexus_memory` / `nexus_memory_app` | `nexus_memory` | token JWT `rw` na kolekcje środowiska | `nexus-memory.caddy`: `memory.danaco-nexus.pl` — `/`, `/api/memory/v1/*` (host z listy `architektura-design.md`, rozdział „Adresy aplikacji — decyzja”; `architektura-memory.md` rozstrzyga, czy host publiczny jest potrzebny — jeśli nie, brak pliku) | 9390 / 9391 |
| 20 | `workspace` | `nexus-workspace` | `danaco-nexus-workspace` (+ terminal modułu Kod jako zakres `systemd-run --user` konta) | `nexus-workspace` | `nexus_workspace` / `nexus_workspace_app` | `nexus_workspace` | — | `nexus-workspace.caddy`: `workspace.danaco-nexus.pl` — `/`, `/api/workspace/v1/*` | 9400 / 9401 |
| 21 | `builder` | `nexus-builder` | `danaco-nexus-builder` | `nexus-builder` | `nexus_builder` / `nexus_builder_app` | `nexus_builder` | — | `nexus-builder.caddy`: `builder.danaco-nexus.pl` — `/`, `/api/builder/v1/*`, strony klientów `/s/*` (dzisiejsze `danaco-nexus.pl/s/*` — przekierowanie migracja z Nexusa 1.0 – poza planem 2.0) | 9410 / 9411 |
| 22 | `studio` | `nexus-studio` | `danaco-nexus-studio`, `danaco-nexus-studio-worker` | `nexus-studio` | `nexus_studio` / `nexus_studio_app` | `nexus_studio` | — | `nexus-studio.caddy`: `studio.danaco-nexus.pl` — `/`, `/api/studio/v1/*` | 9420 / 9421 |
| 23 | `video` | `nexus-video` | `danaco-nexus-video`, `danaco-nexus-video-worker` | `nexus-video` | `nexus_video` / `nexus_video_app` | `nexus_video` | — | `nexus-video.caddy`: `video.danaco-nexus.pl` — `/`, `/api/video/v1/*` | 9430 / 9431 |
| 24 | `audio` | `nexus-audio` | `danaco-nexus-audio`, `danaco-nexus-audio-worker` | `nexus-audio` | `nexus_audio` / `nexus_audio_app` | `nexus_audio` | — | `nexus-audio.caddy`: `audio.danaco-nexus.pl` — `/`, `/api/audio/v1/*` | 9440 / 9441 |
| 25 | `agents` | `nexus-agents` | `danaco-nexus-agents` | `nexus-agents` | `nexus_agents` / `nexus_agents_app` | `nexus_agents` | — | `nexus-agents.caddy`: `agents.danaco-nexus.pl` — `/`, `/api/agents/v1/*` | 9450 / 9451 |

Każdy składnik z bazą ma też rolę `nexus_<id>_migrator` (w tabeli wypisana tylko dla fundamentu). Każdy plik składnika odrzuca na serwerze Caddy `/api/<prefiks>/v1/internal/*` (`respond 404`) — trasy usług są wyłącznie na porcie wewnętrznym. Przedsionek ekosystemu: te same pliki Caddy, hosty z członem `.test.` (panel przedsionka bez hosta — tunelem SSH do 9227), każdy blok z hasłem przedsionka (`import /etc/danaco/caddy/przedsionek-haslo`, wyjątki jak dziś dla tras OIDC, `/zaloguj*` i webhooka Stripe trybu testowego) i z `handle_errors` z nagłówkami, porty `9207+10·n`. Przedsionek repozytorium: hosty `<id>.przedsionek.danaco-nexus.pl` (rekordy DNS przed wpisaniem nazwy do Caddy — kontrola `certyfikaty serwera Caddy`; wariant certyfikatu — sprawa 6), hasło przedsionka, porty `9205+10·n`; blok renderowany tylko dla składników, których przedsionek repozytorium jest uruchomiony.

Hosty wspólne kilku składników (`danaco-nexus.pl`, `test.danaco-nexus.pl`, `api.danaco-nexus.pl` w okresie przejściowym) mają jeden blok w `zz-nexus-hosty-wspolne.caddy`, który importuje fragmenty tras zdefiniowane w plikach składników w stałej kolejności: `identity` → `home` (`/zaloguj*`) → `platform` (`POST /api/platform/v1/support/kontakt`) → `one` (przejściowe `/nexus-one/*`) → `migracja` (przekierowania) → `website` (obsługa domyślna, zawsze ostatnia). Plik ładowany jest po plikach składników (kolejność alfabetyczna `import /etc/caddy/witryny/*.caddy`), co test `caddy adapt` potwierdza.

### 5.4 Usługi wspólne (w posiadaniu `platforma`)

| Usługa | Produkcja | Przedsionki (`test` i `przedsionek`) | Konto | Limity (`MemoryHigh` / `MemoryMax` / `TasksMax`) |
|---|---|---|---|---|
| PostgreSQL 18 | `danaco-nexus-2-postgres-production`, port 5436, tylko gniazdo `/run/danaco-nexus-sockets/production/` (dane w `nexus-home/produkcja/dane/postgres`; port 5433 i jednostka `danaco-nexus-postgres` należą do Nexusa 1.0) | `danaco-nexus-2-postgres-staging`, port 5434, gniazdo `/run/danaco-nexus-sockets/staging/`; bazy `nexus_<id>_test` i `nexus_<id>_przedsionek` | `nexus-platform` / `nexus-platform-test` | 6G / 8G / 512 (produkcja, z łatki audytu); przedsionki 2G / 3G / 256 |
| PostgreSQL 18 — klaster testowy CI | — | `danaco-nexus-2-postgres-ci`, port 5435, gniazdo `/run/danaco-nexus-sockets/ci/` (rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) | `nexus-postgres-ci` | 3G / 4G / 512 |
| Valkey | `danaco-nexus-valkey`, gniazdo `…/produkcja/valkey.sock`, ACL, `maxmemory 768mb` | `danaco-nexus-valkey-przedsionki` (wzorzec gotowy w szablonach), bez baz logicznych — użytkownicy `nexus_<id>_test` i `nexus_<id>_przedsionek` z prefiksami z 5.1.1 | `nexus-platform` / `nexus-platform-test` | 1G / 1536M / 128; przedsionki 384M / 512M / 64 |
| Qdrant | `danaco-nexus-qdrant`, `127.0.0.1:6355/6356`, klucz API, `jwt_rbac: true` | `danaco-nexus-qdrant-przedsionki`, `127.0.0.1:6345/6346`, osobny klucz API | jw. | 3G / 4G / 1024; przedsionki 1G / 2G / 512 |
| LanguageTool | `danaco-nexus-2-languagetool`, `127.0.0.1:13010`, `SuccessExitStatus=143` | wspólny (bez danych klientów w stanie; używa go też kontrola jakości potoku, kontrola 23) | `nexus-platform` | 2G / 3G / 256 |
| Rejestr pakietów npm (`architektura-nexus.md`, załącznik „Rejestr pakietów”, krok „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)”) | `danaco-nexus-npm` — Verdaccio z `/danaco-nexus/danaco-services/npm-rejestr/<wersja>` (Node 26.8.2 z `programy.lock.json`), `listen: 127.0.0.1:4873`, `storage: /danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/rejestry/npm`, `uplinks` puste; `packages`: `'@nexus/*'` — `access: $all`, `publish: nexus-wydania`; `'**'` — `access: $nobody` (pozostałe pakiety pnpm pobiera wprost z npmjs.org wg `.npmrc`); `auth.htpasswd` z jednym użytkownikiem `nexus-wydania`, `max_users: -1`; bez wystawienia w Caddy | jedna instancja (kandydaci i wydane rozróżniane znacznikami `next` / `latest` wg kroku „Pakiety npm i Python (rodzaj package) w rejestrze pakietów”) | `nexus-npm` (UID 1404) | 512M / 1G / 256 |
| Indeks pakietów Python (PEP 503, `architektura-nexus.md`, załącznik „Rejestr pakietów”) | blok Caddy `http://127.0.0.1:4874` (`bind 127.0.0.1`, `file_server` z `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/rejestry/python`, bez `browse`), zapis indeksu wyłącznie przez `nexus-wydania przyjmij` (konto `nexus-potok`) | jw. | `caddy` (odczyt), `nexus-potok` (zapis) | w limicie Caddy |
| Obserwowalność | Prometheus 13000, Alertmanager 13001, Loki 13002, Tempo 13003 (OTLP gRPC 13004, HTTP 13005), Grafana 13006, blackbox 13007, Alloy 13008 | jedna instancja dla wszystkich środowisk, etykieta `srodowisko` | `nexus-platform` | Prometheus 2G/3G, Loki 2G/3G, Tempo 1G/2G, Grafana 512M/1G, pozostałe 256M/512M; `TasksMax` 512 |
| Caddy | `danaco-caddy` bez zmian konta; pliki tras renderowane z rejestru (rozdział „Caddy: jedno źródło konfiguracji”) | — | `caddy` | 1G / 2G / 1024 |
| Runnery CI i potok | rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy” | — | `nexus-ci`, `nexus-wydania`, `nexus-build`, `nexus-potok` | rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy” |

Limity składników (domyślne z rejestru, korekta po pomiarze `MemoryPeak` w przedsionku): API 1G/2G/512, worker 2G/4G/1024; wartości podane przez właścicieli składników: `danaco-nexus-home` 512M (`MemoryMax`) / 256 zadań, `danaco-nexus-home-events` 256M / 64 (`architektura-home.md`, rozdział „Z usługami Nexus Premium”); wyjątki z audytu przenoszone 1:1 do `agent-nexus` (`danaco-nexus-agent-worker`: `MemoryHigh=32%`, `MemoryMax=40%`, `TasksMax=4096`, `CPUWeight=50`; przedsionki `16%`/2048), `workspace` (terminal modułu Kod: 6G/8G jak dziś API), `cloud-nextcloud` (3G/4G/1024), `mail-stalwart` (2G/3G/1024). Wszystkie wartości przedsionków ≤ połowy produkcji; suma `MemoryMax` produkcji ≤ 70% RAM — kontrola `budżet pamięci` w `doctor`; plaster `danaco-nexus-runnery.slice` ma osobny budżet (rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) wliczany do kontroli.

### 5.5 Sekrety: miejsca i rotacja

Skrót `<srod>/<id>` = `/danaco-nexus/danaco-projects/danaco-nexus-2.0/nexus-<id kodu>/<srod>`.

| Sekret | Miejsce docelowe | Właściciel | Rotacja |
|---|---|---|---|
| hasło użytkownika Valkey składnika | `<srod>/<id>/sekrety/valkey-haslo` + skrót w `wspolne/<produkcja\|przedsionki>/valkey/users.acl` | `platforma` | `nexus-platform serwer sekrety rotuj <id> valkey-haslo --srodowisko <srod>` → `ACL LOAD` → restart `target` składnika; co 180 dni |
| klucz prywatny klienta usługi (`private_key_jwt`, `architektura-nexus.md`, załącznik „Uwierzytelnianie między usługami”) — `nexus-<id>-service` i klienci ról (`nexus-platform-service`, `nexus-platform-pipeline-service`, `nexus-platform-migrations-service`) | `<srod>/<id>/sekrety/klucz-uslugi.pem` (klienci ról: `klucz-<rola>-uslugi.pem`); klucz publiczny w rejestrze klientów `nexus-identity` środowiska | składnik (wystawia `sekrety zaloz <id> klucz-uslugi`) | dwa aktywne klucze, co 12 miesięcy |
| token Qdranta (`memory`) | `<srod>/memory/sekrety/qdrant-token` | `platforma` | co 90 dni, wystawia `nexus-platform` kluczem administratora |
| klucz administratora Qdranta | `wspolne/sekrety/qdrant-api-key-<produkcja\|przedsionki>` | `platforma` | przy zmianie składu osób z dostępem root |
| klucze OIDC, sekrety klientów OIDC | `<srod>/identity/sekrety/` | `tozsamosc` (`architektura-tozsamosc.md`) | procedura w `nexus-identity` (podwójny JWKS) |
| Stripe, webhook Stripe | `<srod>/billing/sekrety/` (`stripe-secret-key`, `stripe-webhook-secret`, `stripe-webhook-secret-previous` — `architektura-platnosci.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Bezpieczeństwo i limity”), przekazywane do `danaco-nexus-billing` i `danaco-nexus-billing-webhooks` | `platnosci` (manifest `deploy/sekrety.json`) | `sekrety.py zaloz\|rotuj billing <nazwa>`; `sekrety sprawdz` kontroluje prawa i wiek |
| SSO Nextcloud, token chmury | `<srod>/cloud/sekrety/` | `cloud` | jw. |
| sekret Sync Nexus One | `<srod>/one/sekrety/sync-sekret` i `<srod>/identity/sekrety/one-sync-sekret` (do zastąpienia tokenem `nexus-one-service`, `architektura-nexus.md`, załącznik „Uwierzytelnianie między usługami”) | `one` | **rotacja natychmiastowa** (audyt: sekret trafił do diagnostyki) |
| konta testowe dymu i E2E (część „Potok repozytoriów i wydań, budowa główna”, rozdział „Sekrety potoku i środowisk, uprawnienia kont potoku”) | `<srod>/home/sekrety/dym-konto-free.env`, `dym-konto-premium.env` (0600, właściciel `nexus-potok` — czyta je test dymny) | `platforma` (miejsce), `architektura-tozsamosc.md` (konta) | przy każdej zmianie hasła konta testowego |
| klucz prywatny podpisu rejestru | `/etc/danaco/secrets/danaco-nexus-2.0/pipeline/secrets/release-signing.key` (0600 `nexus-potok`) | potok (część „Potok repozytoriów i wydań, budowa główna”) | co 12 miesięcy, dwa klucze publiczne w `rejestr/klucze/` |
| tokeny GitHub potoku (odczyt, zapis) | `/etc/danaco/secrets/danaco-nexus-2.0/pipeline/secrets/github-read.token`, `github-token-zapis` (0600 `nexus-potok`) | potok (część „Potok repozytoriów i wydań, budowa główna”) | co 90 dni (ważność tokenów fine-grained) |
| token publikacji do Verdaccio (użytkownik `nexus-wydania`) | `/etc/danaco/secrets/danaco-nexus-2.0/pipeline/secrets/npm-publikacja` (0600 `nexus-potok`); skrót hasła w `wspolne/sekrety/npm-htpasswd` (0600 `nexus-npm`) | `platforma` | co 180 dni; odczyt pakietów bez tokenu (pętla zwrotna, `architektura-nexus.md`, załącznik „Rejestr pakietów”) |
| token do rejestracji runnerów | **usunięte z planu** decyzją właściciela 06.10.2026 (kroki „Runnery własne GitHuba” i „Jednostki runnerów jednorazowych z limitami”; runnery GitHuba nie powstają, kontrola jakości działa na serwerze) | — | — |
| klucze podpisu klientów (Authenticode, Android) | `/etc/danaco/secrets/danaco-nexus-2.0/runners/release-secrets/` (0700/0600 `nexus-wydania`) | potok (część „Potok repozytoriów i wydań, budowa główna”) | wg decyzji o certyfikacie Authenticode i kluczu Android |
| hasło przedsionka (Caddy) | `/etc/danaco/caddy/przedsionek-haslo` — od 04.10.2026 skrót argon2id hasła właściciela dla ochrony hasłem podglądów (`architektura-nexus.md`, rozdział „Dostęp do podglądów (`test` i przedsionki)”) | `platforma` | `nexus-platform podglad haslo` |

Zasady: wartości nigdy na ekranie i w dziennikach; kontrola `sekrety` sprawdza właściciela (`root` albo konto wskazane w manifeście), prawa 0600, wiek pliku względem okresu rotacji (ostrzeżenie), obecność każdej nazwy z manifestu rejestru i brak sekretów w `.env` (wzorce gitleaks z `deploy/serwer/sekrety-programow.gitleaks.toml`).

### 5.6 Sieć prywatna i dostępność panelu operatora

Platforma nie wymaga sieci prywatnej do działania ekosystemu (wszystko na danaco-nexus, porty pętli zwrotnej). Sieć prywatna jest potrzebna do: docelowego dostępu właściciela i operatorów do panelu operatora i Grafany bez publikacji, wymiany diagnostyki z danaco-server. Stan vRack i WireGuard: **NIEZNANE — do potwierdzenia przez właściciela** (rozdział „Sieć prywatna”; `architektura-nexus.md`, rozdział „Serwery”: na danaco-nexus brak `wg-danaco` i `/etc/wireguard`).

**Panel nie jest wystawiany publicznie** (`architektura-nexus.md`, rozdział „Serwery”). Do potwierdzenia sieci prywatnej operator dochodzi do panelu wyłącznie tunelem SSH do `127.0.0.1:9220`; po potwierdzeniu vRack/WireGuard — przez blok `operator.danaco-nexus.internal` z `bind` na adresie prywatnym.

| Etap | Jak operator dochodzi do panelu | Adres powrotu klienta OIDC `nexus-platform-operator` (`architektura-tozsamosc.md`, rozdział „Rejestr klientów OIDC (25 repozytoriów)”) | Kontrola `doctor` |
|---|---|---|---|
| 1. Do potwierdzenia sieci prywatnej (sprawa 5) | tunel SSH `ssh -L 9220:127.0.0.1:9220 danaco-nexus` i przeglądarka na `http://127.0.0.1:9220/`; Caddy nie ma bloku panelu; ograniczenie 60 żądań/min w procesie panelu (Valkey `nexus_platform`, klucz `platform:limit:<sub>`) → 429 `zbyt-wiele-zadan`; Grafana tunelem `ssh -L 13006:127.0.0.1:13006 danaco-nexus` | `http://127.0.0.1:9220/api/platform/v1/operator/auth/callback` (adres pętli zwrotnej dopuszczony w rejestrze klientów `nexus-identity` dla klienta `nexus-platform-operator`) | `panel tylko lokalnie`: proces panelu słucha wyłącznie na `127.0.0.1`, render Caddy nie zawiera hosta panelu |
| 2. Po potwierdzeniu vRack/WireGuard | ten sam blok renderowany z `bind <adres sieci prywatnej danaco-nexus>`, `tls internal` (urząd certyfikacji Caddy, certyfikat główny instalowany na komputerze właściciela — certyfikat publiczny wymaga dostępu ACME z internetu), `@obcy not remote_ip <podsieć prywatna>` → `abort`; nazwa `operator.danaco-nexus.internal` (domena `.internal` zarezerwowana do użytku prywatnego) rozwiązywana wpisem w `hosts` komputera właściciela; Grafana przez panel (`/operator/grafana/*`, `auth.proxy` z nagłówkiem nadawanym przez panel) | `https://operator.danaco-nexus.internal/api/platform/v1/operator/auth/callback` (stary adres usunięty z rejestru klientów w tym samym kroku) | `panel tylko w sieci prywatnej`: blok `operator.danaco-nexus.internal` ma `bind` na adresie prywatnym, a żądanie z adresu publicznego nie dochodzi do panelu |

W obu etapach logowanie jest przez `nexus-identity` z MFA (rozdział „Panel operatora: model RBAC”), a proces `danaco-nexus-platform` słucha wyłącznie na `127.0.0.1:9220` (HTTP) i `9221` (wewnętrzny z `/metrics`). API wewnętrzne składników i metryki (`+1`) nigdy nie są wystawiane ani publicznie, ani w sieci prywatnej.

### 5.7 Caddy: jedno źródło konfiguracji

**Jedynym źródłem konfiguracji serwera Caddy jest rejestr `nexus-platform/uslugi/skladniki.json`** (`architektura-nexus.md`, załącznik „Konwencja środowisk”), z którego `nexus-platform caddy renderuj` tworzy pliki tras. Manifest artefaktu nie zawiera fragmentu Caddy (część „Potok repozytoriów i wydań, budowa główna”, rozdział „Format artefaktu”). Uzasadnienie: host, port i środowisko znane są dopiero w środowisku uruchomienia (porty i hosty należą do rejestru składników), więc fragment w artefakcie musiałby powielać rejestr; jedno źródło usuwa klasę błędu audytu „trasy na port, na którym nic nie słucha”.

| Element | Ustalenie |
|---|---|
| Dane w rejestrze (pole `caddy` wpisu) | `hosty` (prefiks hosta albo `wspolny:<nazwa>`), `trasy`: lista `{sciezka, cel: http\|port_dodatkowy:<+k>\|stalwart\|nextcloud\|plik, limit_tresci, websocket, bez_hasla_przedsionka}`, `odrzuc` (np. `/internal/*`, `/api/<prefiks>/v1/internal/*`, `/api/identity/v1/internal/admin/*`), `domyslna` (tylko `website`), `pliki` (dla `cel: plik`: `korzen` na środowisko, `try_files`, `kanoniczny`, `pamiec_podreczna`, `blad_404`, `noindex`; kształt — `architektura-witryna.md`, rozdział „Wpis witryny w rejestrze składników `nexus-platform/uslugi/skladniki.json`”), `trasy_zarezerwowane` (odsyłacz do `contracts/trasy-zarezerwowane.json`), `csp` (dla `file_server`), `bind` (tylko `platform` w etapie 2 z 5.6) |
| Zmiana tras składnika | PR do `nexus-platform` zmieniający wpis rejestru; nowa trasa jest wstecznie zgodna (trasa na ścieżkę, której stara wersja składnika nie obsługuje, zwraca 404 składnika) — więc zmiana rejestru może wyprzedzać wydanie składnika |
| Render | `nexus-platform caddy renderuj --srodowisko <srod> [--zamek <components.lock.json>] [--skladnik <id>] --wyjscie <katalog>` → `nexus-<id>.caddy` dla składników z zamka (albo jednego), `zz-nexus-hosty-wspolne.caddy`, kopia `00-nexus-wspolne.caddy`; wynik deterministyczny (sortowanie, bez dat) |
| Użycie przez potok (część „Potok repozytoriów i wydań, budowa główna”) | `ekosystem zloz` wywołuje render z wersji `platform` przypiętej w zamku dla środowisk `test` i `produkcja` i zapisuje wynik w `rejestr/ekosystem/wersje/<w>/caddy/{test,produkcja}/` (podpisany razem z wersją); `caddy validate --config` i `caddy adapt` na migawce; przedsionek repozytorium: render `--srodowisko przedsionek --skladnik <id>` przy przestawieniu |
| Wdrożenie | `nexus-platform caddy wdroz --srodowisko <srod>` (przez `sudo -n` z konta `nexus-potok`): render z rejestru wersji `platform` stojącej w środowisku, porównanie z migawką wersji ekosystemu (różnica → kod 1), `caddy validate` na `/etc/caddy/Caddyfile` z podmienionymi plikami w katalogu tymczasowym, `install -m 0644` plików `nexus-*.caddy` i `zz-nexus-hosty-wspolne.caddy` przez `rename(2)`, `systemctl reload danaco-caddy`, sprawdzenie `curl -sI` każdego hosta środowiska, kontrola `trasy serwera Caddy`; przy błędzie przywrócenie plików z migawki wersji ekosystemu z kanału `*-poprzednie/1` (źródło w rejestrze, nie kopia zapasowa) i kod 1 |
| Kontrole | test `testy/test_caddy.py` (każdy blok: `import nexus-naglowki`, `handle_errors`, `reverse_proxy` tylko na port HTTP albo dodatkowy z rejestru, żaden na port `+1`, `website` ostatnia na hostach wspólnych, ścieżki zarezerwowane z `architektura-witryna.md`, rozdział „Prefiksy adresów i podział hosta”, zajęte przez właściwy składnik); `doctor`: `trasy serwera Caddy`, `nagłówki serwera Caddy`, `certyfikaty serwera Caddy`, `konfiguracja serwera Caddy zgodna` (pliki w `/etc/caddy/witryny/nexus-*` = render z rejestru dla zamka z `aplikacja/produkcja/ekosystem`) |

### 5.8 Potok i runnery: konta, jednostki, rejestr, klaster testowy (wymagania części „Potok repozytoriów i wydań, budowa główna”, rozdziałów „Izolacja kontroli jakości i budowy”, „Rejestr produkcji wewnętrznej, kanały i środowiska” i „Sekrety potoku i środowisk, uprawnienia kont potoku”; kroki od „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć” do „Miejsca klucza podpisu i tokenów”)

| Element | Ustalenie |
|---|---|
| Konta runnerów | `nexus-ci` (UID 1400), `nexus-wydania` (1401), `nexus-build` (1402): `--system`, `/usr/sbin/nologin`, katalog domowy = katalog roboczy jednostki; brak `sudo`; brak członkostwa w grupach składników i `danaco-nexus-gniazda-{produkcja,przedsionki}`; członkostwo w `danaco-nexus-gniazda-ci` (klaster testowy) i `nexus-rejestr-odczyt` (odczyt `rejestr/skladniki/*/wersje/`); `nexus-wydania` i `nexus-build` dodatkowo w `nexus-przyjecia` (zapis do skrzynki przyjęć) |
| Konto potoku | `nexus-potok` (UID 1403): właściciel kanałów rejestru, `potok/sekrety/`, `potok/robocze/` (w tym blokady środowisk), zapisu `rejestr/pakiety/python/`; członek `nexus-przyjecia`, `nexus-rejestr-odczyt`; bez prawa zapisu w `aplikacja/` (dowiązania wyłącznie przez `uslugi przelacz`) i bez odczytu `aplikacja/*/*/` poza plikami `dym-konto-*.env` |
| Konto rejestru pakietów | `nexus-npm` (UID 1404): wyłącznie jednostka `danaco-nexus-npm`, katalog `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/rejestry/npm/` (0750) |
| Konto klastra testowego | `nexus-postgres-ci` (UID 1405) |
| Sudoers potoku | `/etc/sudoers.d/danaco-nexus-potok` (0440, `visudo -c`): `nexus-potok ALL=(root) NOPASSWD:` wyłącznie: `/usr/local/sbin/danaco-nexus-rejestr-utrwal` (`chown -R root:root`, `chmod -R a-w` i `rename(2)` jednej wersji wskazanej argumentem, z walidacją ścieżki `rejestr/skladniki/<id>/wersje/<wersja>.tmp`), `/usr/local/bin/nexus-platform uslugi przelacz *`, `/usr/local/bin/nexus-platform uslugi migruj *`, `/usr/local/sbin/danaco-nexus-rejestr-usun` (usunięcie wersji przez kosz po kontroli retencji z rozdziału „Model danych”); `Defaults!… env_reset, !setenv`; nakładki i `nexus-platform` sprawdzają argumenty wyrażeniem regularnym (`<id>` z rejestru, `<srod>` ∈ {`produkcja`, `test`, `przedsionek`}, wersja `^[0-9]{8}-[0-9]{6}-[0-9a-f]{8}$`) przed działaniem |
| Jednostki runnerów | **usunięte z planu** decyzją właściciela 06.10.2026 (kroki „Runnery własne GitHuba” i „Jednostki runnerów jednorazowych z limitami”; runnery GitHuba nie powstają, kontrola jakości działa na serwerze). Pierwotny zakres: szablon `danaco-nexus-runner@.service`, instancje `danaco-nexus-runner@ci-1…4`, `@wydania-1…2`, `@build-1`; `User=` konta grupy, `ExecStartPre=+/usr/local/sbin/danaco-nexus-runner-zarejestruj %i` (pobiera token rejestracyjny tokenem z `runnery/sekrety/`, `config.sh --unattended --ephemeral --labels self-hosted,linux,x64,nexus-<grupa> --work <katalog>`; token tylko w `$RUNTIME_DIRECTORY`), `ExecStart=run.sh`, `ExecStopPost=+` usuwa katalog roboczy (`/danaco-nexus/danaco-programs/bin/rm -rf` — przez kosz) i wyrejestrowuje runner, `Restart=always`, `RestartSec=5` (nowy runner po każdym zadaniu); program runnera z `programy.lock.json` (wersja i SHA-256) |
| Limity runnerów | plaster `danaco-nexus-runnery.slice`: `MemoryHigh=40G`, `MemoryMax=48G`, `CPUWeight=20`, `AllowedCPUs=8-31` (rdzenie 0–7 zostają usługom); `nexus-ci`: `MemoryHigh=6G`, `MemoryMax=8G`, `TasksMax=4096`; `nexus-wydania`: 8G/12G/4096; `nexus-build` (Chromium): `MemoryHigh=24G`, `MemoryMax=32G`, `TasksMax=8192`, `CPUWeight=10`; wszystkie `MemorySwapMax=0`, `OOMPolicy=kill`; czas zadania 45 min egzekwuje przepływ (`timeout-minutes`), jednostka ma `RuntimeMaxSec=4h` jako zabezpieczenie (Chromium 8h) |
| Utwardzenie runnerów | `ProtectSystem=strict`, `ReadWritePaths=/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/runners/<grupa>/%i /danaco-nexus/danaco-cache/konta/<konto>`, dla `nexus-wydania` i `nexus-build` dodatkowo `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/incoming/work /danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/incoming/ready`; `InaccessiblePaths=` katalog monolitu 1.0 (ścieżka w `zrodla-z-nexus-1-0.md`) oraz `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline /etc/danaco/secrets/danaco-nexus-2.0/runners/secrets` (dla `nexus-ci` także `/etc/danaco/secrets/danaco-nexus-2.0/runners/release-secrets`); `ReadOnlyPaths=/danaco-nexus/danaco-programs`; `NoNewPrivileges=yes`, `PrivateTmp=yes` |
| Sieć runnerów | `nftables` (`/etc/nftables.d/danaco-nexus-runnery.nft`, łańcuch `output`): `meta skuid { nexus-ci, nexus-wydania, nexus-build } ip daddr 127.0.0.0/8 tcp dport { 5433, 5434, 5436, 6335-6356, 8000-8999, 9180, 9200-13999 } reject`; porty rejestru pakietów 4873 i 4874 dozwolone (odczyt pakietów bez tokenu, `architektura-nexus.md`, załącznik „Rejestr pakietów”); gniazda uniksowe produkcji i przedsionków niedostępne przez prawa grup; wychodzące HTTPS dozwolone |
| Rejestr — katalog i prawa | `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania` (root 0755); `przyjecia/` (root:`nexus-przyjecia` 0750), `przyjecia/robocze/` i `przyjecia/gotowe/` (`nexus-potok:nexus-przyjecia` 2770, potok zapisuje z `umask 0007`); `skladniki/`, `ekosystem/` (root 0755, wersje root bez zapisu, `kanaly/` własność `nexus-potok`); `npm/` (`nexus-npm` 0750); `pakiety/python/` (`nexus-potok` 0755); `dziennik/` (`nexus-potok` 0750, `chattr +a` na `zdarzenia.jsonl`); `klucze/` (root 0755, pliki 0644); grupa `nexus-rejestr-odczyt` z odczytem `skladniki/*/wersje/` |
| Skrzynka przyjęć i jednostka ścieżki | potok zapisuje do `przyjecia/robocze/<repozytorium>--<wersja>/`, a po zapisaniu wszystkich plików przenosi katalog `rename(2)` do `przyjecia/gotowe/` (jednostka ścieżki widzi tylko kompletne przyjęcia); `danaco-nexus-rejestr-przyjecie.path` (`DirectoryNotEmpty=/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/incoming/ready`) → `danaco-nexus-rejestr-przyjecie.service` (`User=nexus-potok`, `ExecStart=nexus-wydania przyjmij --wszystkie`, `Type=oneshot`, limity 2G/4G/512); zapasowo `danaco-nexus-rejestr-przyjecie.timer` co 15 min; wpisy `robocze/` starsze niż 6 h usuwa timer sprzątania |
| Klaster PostgreSQL testowy CI | `danaco-nexus-2-postgres-ci` (PostgreSQL 18 z `/danaco-nexus/danaco-services/postgresql`, port 5435, tylko gniazdo `/run/danaco-nexus-sockets/ci/`, dane `aplikacja/wspolne/ci/postgres`, `fsync=off`, `synchronous_commit=off`, `full_page_writes=off` — dane jednorazowe); rola `nexus_ci` z `LOGIN CREATEDB NOSUPERUSER NOCREATEROLE`, `pg_ident`: konta `danaco-nexus-ci`, `nexus-wydania`, `nexus-build` → `nexus_ci`; `danaco-nexus-2-postgres-ci-sprzatanie.timer` (co godzinę) usuwa bazy starsze niż 6 h; bez danych produkcji i przedsionków |
| Miejsce klucza podpisu i tokenów GitHub | rozdział „Sekrety: miejsca i rotacja” (`/etc/danaco/secrets/danaco-nexus-2.0/pipeline/secrets/`, `/etc/danaco/secrets/danaco-nexus-2.0/runners/secrets/`, `/etc/danaco/secrets/danaco-nexus-2.0/runners/release-secrets/`) |

## 6. Interfejsy

### 6.1 Panel operatora: model RBAC

Przeniesienie `nexus-mail-admin/packages/rbac/src/rbac.ts` do `nexus-platform/operator/api/rbac.py` z zachowaniem semantyki (macierz jako jedyne źródło prawdy, `authorize`, `authorizeGrant` bez eskalacji, bez zmiany własnej roli, granica organizacji) i rozszerzeniem operacji na cały ekosystem. Test `rbac.test.ts` (macierz wypisana niezależnie, każda rola × każda operacja) przechodzi do `testy/test_rbac.py` 1:1.

| Rola | Zakres |
|---|---|
| `owner` | wszystkie operacje, w tym `operators.manage` |
| `admin` | wszystkie poza `operators.manage` |
| `helpdesk` | odczyt kont, blokada/odblokowanie, reset MFA, unieważnienie sesji, odczyt kolejek i ponowienie, odczyt poczty (kwarantanna: odczyt i zwolnienie), śledzenie wiadomości, odczyt stanu usług i `doctor` |
| `auditor` | wyłącznie operacje `*.read` oraz `audit.read` |

| Operacja | owner | admin | helpdesk | auditor |
|---|---|---|---|---|
| `accounts.read` | ✓ | ✓ | ✓ | ✓ |
| `accounts.lock`, `accounts.unlock` | ✓ | ✓ | ✓ | — |
| `accounts.reset-mfa`, `sessions.revoke` | ✓ | ✓ | ✓ | — |
| `billing.read` | ✓ | ✓ | ✓ | ✓ |
| `billing.grant` (przydział ręczny kredytów, `architektura-platnosci.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Trasy usług `/api/billing/v1/internal/...` (port wewnętrzny)”) | ✓ | ✓ | — | — |
| `queues.read` | ✓ | ✓ | ✓ | ✓ |
| `queues.retry` | ✓ | ✓ | ✓ | — |
| `queues.discard` | ✓ | ✓ | — | — |
| `apps.maintenance` (przerwa techniczna aplikacji, `architektura-nexus.md`, załącznik „Uwierzytelnianie między usługami”, zakres `nexus.home.internal`) | ✓ | ✓ | — | — |
| `releases.read` | ✓ | ✓ | ✓ | ✓ |
| `releases.rollback` (trasa części „Potok repozytoriów i wydań, budowa główna”, rozdział „API dla panelu operatora”) | ✓ | ✓ | — | — |
| `services.read`, `doctor.read` | ✓ | ✓ | ✓ | ✓ |
| `doctor.run` | ✓ | ✓ | — | — |
| `audit.read` | ✓ | ✓ | — | ✓ |
| `operators.manage` | ✓ | — | — | — |
| operacje poczty z `nexus-mail-admin` (`domains.*`, `mailboxes.*`, `aliases.write`, `groups.write`, `shared.write`, `quotas.write`, `quarantine.*`, `policies.*`, `legal-hold.write`, `trace.read`, `users.*`) | macierz `nexus-mail-admin` bez zmian | | | |

Uwierzytelnianie operatora (`architektura-tozsamosc.md`, rozdział „Rejestr klientów OIDC (25 repozytoriów)”, `architektura-nexus.md`, załącznik „Tokeny użytkownika i oświadczenia planu”): klient OIDC `nexus-platform-operator` (poufny, kod + PKCE, `private_key_jwt`; powrót wg etapu z 5.6: `http://127.0.0.1:9220/api/platform/v1/operator/auth/callback`, później `https://operator.danaco-nexus.internal/api/platform/v1/operator/auth/callback`; przedsionek ekosystemu `http://127.0.0.1:9227/api/platform/v1/operator/auth/callback`), zakres `openid profile nexus.platform`, odbiorca `aud` = `nexus-platform`; token ES256 `typ: at+jwt` (wzorzec `nexus-mail-admin/apps/admin-api/src/auth.ts`) trzymany po stronie procesu panelu, przeglądarka dostaje ciasteczko `__Host-nexus_platform_session` (`HttpOnly`, `Secure`, `SameSite=Strict`), żądania zmieniające wymagają `X-Nexus-Request: 1` i zgodnego `Origin`. Panel przyjmuje token tylko z uwierzytelnieniem wieloskładnikowym (`amr` zawiera `mfa` albo `hwk`; brak → 401 `wymagane-logowanie` z `reason=mfa` i `login_url` z `acr_values=urn:nexus:acr:mfa` — `architektura-nexus.md`, załącznik „Katalog typów błędów (RFC 9457)”). Operacje zmieniające (`lock`, `unlock`, `mfa/reset`, `sessions/revoke`, `grants`, `discard`, `rollback`, `operators.manage`) wymagają uwierzytelnienia nie starszego niż 600 s (`auth_time`; inaczej 401 `wymagane-logowanie` z `max_age` 600 — `architektura-nexus.md`, załącznik „Katalog typów błędów (RFC 9457)”). Rola **nie** jest oświadczeniem tokenu — panel czyta ją z `operator_roles` przy każdym żądaniu (natychmiastowe odebranie uprawnień); `nexus-identity` wydaje zakres `nexus.platform` wyłącznie kontom, dla których `GET /api/platform/v1/internal/operator-roles/{sub}` panelu (port wewnętrzny 9221, `client_credentials` klienta `nexus-identity-service`, zakres `nexus.platform.internal`) zwraca rolę. `organization_id = NULL` = operator Danaco (cały ekosystem); role z organizacją służą administratorom organizacji klientów w module poczty (zachowanie `nexus-mail-admin`); administracja organizacją w Nexus Home należy do tematu „Model uprawnień Free/Premium” (`architektura-platnosci.md`, część „Model uprawnień Free/Premium”). Dostęp sieciowy do panelu i ograniczenie 60 żądań/min — rozdział „Sieć prywatna i dostępność panelu operatora”.

### 6.2 Trasy panelu operatora (`danaco-nexus-platform`, port 9220)

Wszystkie odpowiedzi błędów RFC 9457 z `request_id`; każda operacja zapisuje wpis `operator_audit` (`allowed` / `denied` / `failed`); operacje zmieniające wymagają pola `powod` (tekst, 10–500 znaków). Panel jest punktem decyzji RBAC; do składników woła na ich porcie wewnętrznym (`+1`) tokenem `client_credentials` klienta **`nexus-platform-service`** (`architektura-nexus.md`, załącznik „Uwierzytelnianie między usługami”) z odbiorcą usługi docelowej, przekazując `X-Request-Id` i nagłówek `X-Nexus-Operator: <sub operatora>` (składnik zapisuje go w swoim dzienniku bezpieczeństwa — `nexus-identity` w `security_events`).

| Metoda i trasa | Operacja RBAC | Działanie | Wywołuje (trasa składnika na porcie wewnętrznym, zakres tokenu `nexus-platform-service`) |
|---|---|---|---|
| `GET /api/platform/v1/operator/auth/login`, `GET /api/platform/v1/operator/auth/callback`, `POST /api/platform/v1/operator/auth/logout` | — | logowanie OIDC (5.6, 6.1) | `nexus-identity` `/oauth/authorize`, `/oauth/token` |
| `GET /api/platform/v1/operator/me` | — | rola i zakres bieżącego operatora | — |
| `GET /api/platform/v1/operator/operators` | `operators.manage` | lista operatorów | baza `nexus_platform` |
| `PUT /api/platform/v1/operator/operators/{sub}` `{rola, organizacja?, powod}` | `operators.manage` (`authorizeGrant`) | nadanie roli | jw.; zdarzenie `platform.operator_role.changed` |
| `DELETE /api/platform/v1/operator/operators/{sub}` `{powod}` | `operators.manage` | odebranie roli | jw.; zdarzenie `platform.operator_role.changed` z `role: null` |
| `GET /api/platform/v1/operator/accounts?q=&cursor=` | `accounts.read` | wyszukiwanie kont (e-mail, `sub`) | `nexus-identity` `GET /api/identity/v1/internal/admin/accounts?q=` (`architektura-tozsamosc.md`, rozdział „API organizacji (publiczne), API wewnętrzne, trasy operatora i trasy operacyjne”), `nexus.identity.internal` |
| `GET /api/platform/v1/operator/accounts/{sub}` | `accounts.read`, `billing.read` | konto, stan, ostatnie zdarzenia bezpieczeństwa, plan, subskrypcja, kredyty | `nexus-identity` `GET /api/identity/v1/internal/admin/accounts/{sub}` i `…/{sub}/security-events` (`nexus.identity.internal`); `nexus-billing` `GET /api/billing/v1/internal/accounts/{sub}` na 9231 (`architektura-platnosci.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Trasy operacyjne `/health/*` i `/api/billing/v1/internal/queues*`”, `nexus.billing.internal`) — bez danych karty |
| `POST /api/platform/v1/operator/accounts/{sub}/lock` `{powod}` | `accounts.lock` | blokada konta (cofa rodziny tokenów i sesje) | `nexus-identity` `POST /api/identity/v1/internal/admin/accounts/{sub}/disable` (publikuje `identity.account.disabled`), `nexus.identity.internal` |
| `POST /api/platform/v1/operator/accounts/{sub}/unlock` `{powod}` | `accounts.unlock` | odblokowanie | `nexus-identity` `POST /api/identity/v1/internal/admin/accounts/{sub}/enable` (`identity.account.enabled`), jw. |
| `POST /api/platform/v1/operator/accounts/{sub}/sessions/revoke` `{powod}` | `sessions.revoke` | wylogowanie wszędzie | `nexus-identity` `POST /api/identity/v1/internal/admin/accounts/{sub}/revoke-sessions` (`identity.session.revoked`, `reason=operator`), jw. |
| `POST /api/platform/v1/operator/accounts/{sub}/mfa/reset` `{powod}` | `accounts.reset-mfa` | reset MFA | `nexus-identity` `POST /api/identity/v1/internal/admin/accounts/{sub}/mfa/reset` (usuwa TOTP, kody zapasowe i passkeys, cofa sesje; krok składnika tozsamosc o resecie MFA), jw. |
| `POST /api/platform/v1/operator/accounts/{sub}/credits/grants` `{kwota, rodzaj: test_account\|correction, powod}` | `billing.grant` | przydział ręczny kredytów | `nexus-billing` `POST /api/billing/v1/internal/credit-grants` na 9231 z `Idempotency-Key` (`architektura-platnosci.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Trasy usług `/api/billing/v1/internal/...` (port wewnętrzny)”), `nexus.billing.internal` |
| `PUT /api/platform/v1/operator/apps/{app_id}/maintenance` `{wlaczona, powod}` | `apps.maintenance` | przerwa techniczna aplikacji widoczna w powłoce | `nexus-home` `PUT /api/home/v1/internal/apps/{app_id}/maintenance` (`architektura-home.md`), `nexus.home.internal` |
| `GET /api/platform/v1/operator/queues` | `queues.read` | wszystkie kolejki ekosystemu: składnik, nazwa, liczba oczekujących / w toku / nieudanych, wiek najstarszego wpisu | kontrakt kolejek każdego składnika (6.4), `nexus.<id>.internal` |
| `GET /api/platform/v1/operator/queues/{skladnik}/{kolejka}/items?stan=failed` | `queues.read` | wpisy kolejki (bez treści klientów: identyfikator, typ, liczba prób, ostatni błąd skrócony) | jw. |
| `POST /api/platform/v1/operator/queues/{skladnik}/{kolejka}/items/{id}/retry` `{powod}` | `queues.retry` | ponowienie | jw. |
| `POST /api/platform/v1/operator/queues/{skladnik}/{kolejka}/items/{id}/discard` `{powod}` | `queues.discard` | porzucenie z wpisem w dzienniku (np. usunięcie danych Sync po decyzji) | jw. |
| `GET /api/platform/v1/components`, `…/components/{id}/versions`, `…/ecosystem/versions`, `…/events?since=` | `releases.read` | stan potoku: kanały, wersje w środowiskach, wyniki E2E i obserwacji, dziennik zdarzeń | trasy części „Potok repozytoriów i wydań, budowa główna”, rozdział „API dla panelu operatora”, w tym samym procesie (odczyt plików rejestru grupą `nexus-rejestr-odczyt`, zamki z `aplikacja/srodowiska/<srod>/ekosystem/components.lock.json`) |
| `POST /api/platform/v1/ecosystem/rollback` `{to}` / `{component, to}` + `powod` | `releases.rollback` | cofnięcie całości albo składnika | trasa części „Potok repozytoriów i wydań, budowa główna”, rozdział „API dla panelu operatora”; proces panelu nie wykonuje cofnięcia sam — zleca je potokowi (`systemctl start danaco-nexus-potok-cofnij@<id>.service` przez regułę polkit, wykonanie jako `nexus-potok` poleceniem `nexus-wydania ekosystem cofnij`), 409/422 jak w części „Potok repozytoriów i wydań, budowa główna” |
| `GET /api/platform/v1/operator/services?srodowisko=` | `services.read` | stan jednostek z rejestru: `ActiveState`, `Result`, `MemoryCurrent`/`MemoryMax`, `TasksCurrent`/`TasksMax`, ostatni restart, wersja w `biezaca` | D-Bus `org.freedesktop.systemd1` (odczyt bez uprawnień), `readlink` dowiązań środowisk |
| `GET /api/platform/v1/operator/doctor?srodowisko=&skladnik=` | `doctor.read` | ostatnie wyniki kontroli | tabela `doctor_results` |
| `POST /api/platform/v1/operator/doctor/run` `{srodowisko, skladnik?, powod}` | `doctor.run` | uruchomienie `danaco-nexus-platform-doctor@<srodowisko>.service` | reguła polkit: konto `nexus-platform` może wyłącznie `start` tej jednostki i `danaco-nexus-potok-cofnij@*.service` |
| `GET /api/platform/v1/operator/audit?od=&do=&operator=` | `audit.read` | dziennik działań operatorów | `operator_audit` |
| `/api/platform/v1/operator/mail/organizations/{org}/…` | macierz poczty | 30 tras z `nexus-mail-admin/apps/admin-api/src/portal.controller.ts` (`admins`, `domains`, `users`, `trace`, `lists`, `policy`, `overview`, `retention`, `quarantine`, `shared-mailboxes`, `mailboxes/{id}/{quota,aliases,legal-hold,suspended}`, `users/{id}/disable`) z prefiksem `/mail` | warstwa sterująca `nexus-mail`, `nexus.mail.internal` |

Trasy potoku `/api/platform/v1/*` działają w tym samym procesie co trasy operatora (jedna implementacja, jeden RBAC). Panel celowo **nie ma** operacji na danych treści klientów (podgląd plików, wiadomości, rozmów) ani promocji; cofnięcie wykonuje potok na zlecenie z panelu.

Zakresy klienta `nexus-platform-service` (jeden zakres wewnętrzny na usługę docelową, dostęp do tras według `x-nexus-clients` — `architektura-nexus.md`, załącznik „Uwierzytelnianie między usługami”):

| Zakres | Usługa | Trasy wołane przez panel |
|---|---|---|
| `nexus.identity.internal` | `nexus-identity` | `/api/identity/v1/internal/admin/*` (wyszukiwanie, `disable`/`enable`, `revoke-sessions`, `mfa/reset`, `security-events`, `deletions?status=pending`), `GET /api/identity/v1/internal/accounts/{sub}` (adres e-mail przy wpisach kolejek), `/api/identity/v1/internal/queues*`; token użytkownika z `nexus.platform` ich nie otwiera, więc rola `auditor` nie ominie RBAC panelu |
| `nexus.billing.internal` | `nexus-billing` | `GET /api/billing/v1/internal/accounts/{sub}`, `POST /api/billing/v1/internal/credit-grants`, `PUT`/`DELETE /api/billing/v1/internal/entitlements/{sub}/overrides/{feature}`, `/api/billing/v1/internal/queues*` (`stripe-webhooks`, `outbox`) |
| `nexus.home.internal` | `nexus-home` | `PUT /api/home/v1/internal/apps/{app_id}/maintenance` |
| `nexus.mail.internal` | `nexus-mail` | trasy warstwy sterującej poczty (moduł `/api/platform/v1/operator/mail/…`) |
| `nexus.<id>.internal` | każdy składnik z kolejką trwałą | `/api/<id>/v1/internal/queues*` (6.4) i widoki operatora składnika |

Zakres `nexus.platform.internal` (usługa `nexus-platform`) otrzymują: `nexus-identity-service` (`GET /api/platform/v1/internal/operator-roles/{sub}`), `nexus-platform-pipeline-service` (`PUT /api/platform/v1/internal/releases`) oraz `nexus-home-service` i `nexus-platform-service` (`GET /api/platform/v1/internal/releases*`).

### 6.3 Kontrakt gotowości i kontrole `doctor`

Jeden kontrakt dla 26 składników — `architektura-nexus.md`, załącznik „Kontrola stanu, metryki i trasy operacyjne” (rozstrzygnięcie „Kontrola stanu i metryki”). Każdy składnik z procesem HTTP udostępnia:

| Trasa | Port | Uwierzytelnienie | Odpowiedź |
|---|---|---|---|
| `GET /health/live` | HTTP `+0`, `127.0.0.1` (Caddy odpowiada 404 na `/health/*`) | brak; żądanie z nagłówkami proxy (`X-Forwarded-For`, `Forwarded`, `Via`) → 403 | `200 {"ok": true}` (`architektura-nexus.md`, załącznik „Kontrola stanu, metryki i trasy operacyjne”) — proces żyje (systemd `ExecStartPost` czeka na 200) |
| `GET /health/ready?rodzaj=lekka\|ciezka` | jw. | jw. | `200\|503 {"status": "ok"\|"error", "skladnik": "<id>", "srodowisko": "<srod>", "wersja": "<wersja>", "kontrole": [{"nazwa", "ok", "ostrzezenie", "szczegoly"}]}` — kształt `Check` z `nexus/kontrole/__init__.py`; `503`, gdy którakolwiek `ok=false`; `szczegoly` bez ścieżek, adresów i treści wyjątków |
| `GET /metrics` | wewnętrzny `+1`, `127.0.0.1` | brak | format Prometheus (`solutions/12-r12.md`) |
| `/api/<id>/v1/internal/queues*`, widoki operatora (`/api/<prefiks>/v1/internal/…`), trasy usług `/api/<prefiks>/v1/…` | wewnętrzny `+1` | `client_credentials` (`architektura-nexus.md`, załącznik „Uwierzytelnianie między usługami”), odbiorca `nexus-<id>`, zakres `nexus.<id>.internal`, klient z listy `x-nexus-clients` | wg kontraktu trasy |

Dlaczego gotowość bez tokenu: `doctor` musi wykryć niedostępność `nexus-identity` — gdyby gotowość wymagała tokenu wydawanego przez `nexus-identity`, awaria dostawcy OIDC dawałaby fałszywą czerwień wszystkich 26 składników, a sam `nexus-identity` nie mógłby zgłosić gotowości. Ochrona zamiast tokenu: nasłuch tylko na `127.0.0.1`, Caddy odpowiada 404 na `/health/*`, port `+1` nigdy w Caddy (test renderu), odrzucenie żądań z nagłówkami proxy (wzorzec łatki diagnostyki z audytu), blokada portów usług dla kont runnerów w `nftables` (5.8), odpowiedź bez danych wrażliwych.

Test dymny potoku (`smoke.ready`) to `nexus-doctor --srodowisko <srod> --skladnik <id>`: gotowość na porcie HTTP `+0` od strony pętli zwrotnej; osiągalność publiczną sprawdzają próby `smoke.public_probes` przez Caddy (np. `/.well-known/jwks.json`, `/`).

Kontrole platformy (`nexus_platform.doctor.kontrole`, rodzaj `lekka`, tryb cykliczny co 5 min):

| Kontrola | Warunek błędu | Źródło |
|---|---|---|
| `rejestr kompletny` | rejestr ≠ 26 składników albo brak wpisu dla jednostki `danaco-nexus-*` istniejącej na serwerze | nowa |
| `port bez właściciela` | nasłuch na `127.0.0.1` w zakresach 4873–4874, 8000–8999, 9200–13999 albo 5433–6356 nienależący do jednostki z rejestru (lista dopuszczonych usług spoza ekosystemu w rejestrze) | audyt KRYTYCZNY (diagnostyka na porcie Sync) |
| `trasy serwera Caddy` | `reverse_proxy` w `/etc/caddy/witryny/nexus-*.caddy` na port spoza rejestru, na port `+1` albo na port, na którym nic nie słucha; brak `respond 404` dla `/health/*` | jw. |
| `konfiguracja serwera Caddy zgodna` | pliki `/etc/caddy/witryny/nexus-*.caddy` ≠ render z rejestru dla zamków w `rejestr/ekosystem/kanaly/produkcja` i `rejestr/ekosystem/kanaly/test` | rozdział „Caddy: jedno źródło konfiguracji” |
| `dowiązania zgodne z kanałami` | `aplikacja/srodowiska/<srod>/<id>/biezaca` ≠ wersja z zamka środowiska (5.2.1) albo wskazuje ścieżkę spoza `rejestr/skladniki/<id>/wersje/` | rozdział „Kto przestawia dowiązanie środowiska” |
| `jednostki zgodne` | `uslugi/renderuj.py --sprawdz` ≠ 0 | audyt WYSOKI „workery” (`porownaj_jednostki`) |
| `limity jednostek` | `systemctl show -p MemoryMax,MemoryHigh,TasksMax` ≠ rejestr dla dowolnej jednostki długo działającej (także runnerów i `danaco-nexus-npm`) | audyt NISKI „limity usług”, WYSOKI „workery” |
| `budżet pamięci` | suma `MemoryMax` produkcji + `MemoryMax` plastra runnerów > 70% RAM | nowa |
| `timery obowiązkowe` | nieaktywny którykolwiek: `danaco-nexus-platform-doctor@produkcja.timer`, `danaco-nexus-platform-doctor-ostrzezenia.timer`, `danaco-nexus-billing-raport-marzy.timer`, `danaco-nexus-mail-stalwart-cert.timer`, `danaco-nexus-mail-stalwart-logi.timer`, `danaco-nexus-rejestr-przyjecie.timer`, `danaco-nexus-2-postgres-ci-sprzatanie.timer` | audyt WYSOKI „kontrola cykliczna”, ŚREDNI „poczta” |
| `konto usługi` | jednostka składnika działa na koncie innym niż w rejestrze (np. przedsionek na koncie produkcji) | audyt WYSOKI „przedsionek” |
| `grupa usług bez innych kont` | grupa `nexus-<id>*`, `danaco-nexus` albo `danaco-nexus-gniazda-*` ma członka spoza rejestru | audyt WYSOKI `nexus-one-sync` (moduł `oddzielenie_etapow.py` z łatki) |
| `środowisko bez dostępu do produkcji` | proces konta `-test`/`-przedsionek` albo runnera otwiera ścieżkę `aplikacja/produkcja/` (próba `open` jako to konto przez `systemd-run --uid`) | audyt WYSOKI „przedsionek” (kontrola z łatki) |
| `runnery odcięte` | konto runnera łączy się z `127.0.0.1:5436`, `:9210` albo `:6355` (próba `systemd-run --uid danaco-nexus-ci`), ma `sudo -n true` = 0 albo czyta `/etc/danaco/secrets/danaco-nexus-2.0/pipeline/secrets` | wymaganie części „Potok repozytoriów i wydań, budowa główna”, rozdziału „Sekrety potoku i środowisk, uprawnienia kont potoku” |
| `rola bazy` | rola logowania składnika z `rolsuper`, `rolcreaterole` albo `rolcreatedb` (wyjątek: `nexus_ci` w klastrze 5435 z `rolcreatedb`); `pg_hba` dopuszcza parę spoza rejestru | `kontrole/rola_bazy.py` + audyt |
| `valkey acl` | `default` włączony; użytkownik bez ograniczenia kluczy; gniazdo z prawami szerszymi niż 0770 | audyt WYSOKI |
| `qdrant` | `/collections` bez klucza ≠ 401; token składnika ma dostęp do kolekcji innego środowiska | audyt WYSOKI (zmiana kontroli `doctor.py:260`) |
| `sekrety` | rozdział „Sekrety: miejsca i rotacja” | nowa |
| `sumy programów` | `sha256sum` binariów w `/danaco-nexus/danaco-services/*` (w tym programu runnera, Node i Verdaccio) ≠ `programy.lock.json` | audyt NISKI „sumy” (`kontrole/sumy_programow.py`) |
| `rejestr pakietów` | `danaco-nexus-npm` nieaktywna; `GET http://127.0.0.1:4873/-/ping` ≠ 200; konfiguracja Verdaccio ma `uplinks` albo `proxy` dla `@nexus/*`; `http://127.0.0.1:4874/simple/` ≠ 200 | `architektura-nexus.md`, załącznik „Rejestr pakietów” (krok „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)”) |
| `certyfikat poczty` | `danaco-nexus-mail-stalwart-cert.timer` nieaktywny albo certyfikat portów poczty ważny < 14 dni | audyt ŚREDNI (kontrola z łatki) |
| `certyfikaty serwera Caddy` | dowolna nazwa z plików Caddy bez rekordu A/AAAA albo z błędem `tls.obtain` w ostatniej dobie | audyt NISKI „nazwy bez DNS” |
| `nagłówki serwera Caddy` | odpowiedź `HEAD` każdego hosta (także 401/404/502) bez HSTS, `X-Content-Type-Options`, CSP (strony statyczne i panel) albo z nagłówkiem `Server` | audyt NISKI „nagłówki” |
| `panel tylko lokalnie` | proces `danaco-nexus-platform` słucha na adresie innym niż `127.0.0.1` albo render Caddy zawiera publiczny blok panelu (przed etapem 2 z 5.6) | `architektura-nexus.md` |
| `panel tylko w sieci prywatnej` (aktywna od etapu 2) | odpowiedź panelu przez adres publiczny serwera | `architektura-nexus.md`, rozdział „Serwery” |
| `kod usług w miejscach dozwolonych` | `ExecStart` jednostki wskazuje ścieżkę spoza `/danaco-nexus/danaco-projects/danaco-nexus-2.0/nexus-*/*/aplikacja`, `/danaco-nexus/danaco-services`, `/usr/local/sbin`, `/usr/local/bin` (np. drzewo robocze, `/usr/local/lib`, `/danaco-nexus/danaco-cloud`); jednostki Nexusa 1.0 (katalogi `produkcja/biezaca` i `przedsionek/wersja` monolitu, ścieżka w `zrodla-z-nexus-1-0.md`) są wyjątkiem, którego kontrola nie obejmuje | audyt NISKI „SEO”, obserwacja „diagnostyka w `/danaco-nexus/danaco-cloud`” |
| `wzór środowiska` | zmienna wczytywana przez składnik (manifest `srodowisko.json` w artefakcie) bez wpisu we wzorze `.env.example` składnika | audyt NISKI `.env.example` |
| `kopia zapasowa` | stan automatyzacji kopii zatwierdzonej przez właściciela starszy niż próg z jej konfiguracji (tylko odczyt znacznika; rozdział „Bezpieczeństwo i limity”) | `kontrole/kopia.py` |
| `gotowość składników` | `GET /health/ready?rodzaj=lekka` ≠ 200 dla dowolnego składnika z rejestru w środowisku | nowa |

Wyniki: kod wyjścia 1 przy błędzie (→ `OnFailure=danaco-powiadom@` → e-mail, ograniczenie 1/h), ostrzeżenia bez kodu 1 (e-mail zbiorczy raz dziennie), wiersz w `doctor_results`, metryka `nexus_doctor_check_ok{srodowisko,skladnik,kontrola}` na `/metrics` portu `9221` (`danaco-nexus-platform`), alert `DoctorCzerwony` w Alertmanagerze.

### 6.4 Kontrakt kolejek (dla panelu operatora)

Każdy składnik z kolejką trwałą udostępnia na porcie wewnętrznym (uwierzytelnienie `client_credentials`, zakres `nexus.<id>.internal` — `architektura-nexus.md`, załączniki „Kontrola stanu, metryki i trasy operacyjne” i „Uwierzytelnianie między usługami”; wywołujący wyłącznie `nexus-platform-service`): `GET /api/<id>/v1/internal/queues` → `[{"kolejka", "oczekujace", "w_toku", "nieudane", "najstarszy_s"}]`; `GET /api/<id>/v1/internal/queues/{kolejka}/items?stan=&cursor=` → lista bez treści klientów; `POST /api/<id>/v1/internal/queues/{kolejka}/items/{id}/retry`; `POST …/discard` `{"powod"}` (operator w nagłówku `X-Nexus-Operator`). Bez tokenu → 401, klient spoza listy → 403 `brak-uprawnien`. Kolejki składników:

| Składnik | Kolejki (`/api/<id>/v1/internal/queues`) |
|---|---|
| `tozsamosc` (`architektura-tozsamosc.md`, rozdział „API organizacji (publiczne), API wewnętrzne, trasy operatora i trasy operacyjne”) | `deletion_receipts` (potwierdzenia usunięć kont od odbiorców; dziś `nexus_one_usuniecia_sync`), `event_outbox` |
| `platnosci` (`architektura-platnosci.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Trasy operacyjne `/health/*` i `/api/billing/v1/internal/queues*`”) | `stripe-webhooks` (dziennik `stripe_events`, ponawianie 8 prób w `danaco-nexus-billing-webhooks`), `outbox` |
| `home` (`architektura-home.md`) | `outbox`, `exports` (części eksportu konta) |
| `agent-nexus` (`architektura-agent-nexus.md`) | `runs`, `tasks` — tylko prace nieudane do wglądu i ponowienia przez operatora; oczekujących nie ma (start bez kolejki, rozdział „Środowiska jako miejsca uruchomienia”) |
| `mail` (`architektura-mail.md`) | kolejka wychodząca Stalwarta (przez warstwę sterującą) |
| `photos`, `search`, `memory` | kolejki indeksowania (architektury tych składników) |

### 6.5 Zdarzenia publikowane przez platformę

Koperta i transport wg `architektura-nexus.md`, załącznik „Koperta zdarzeń i publikacja” (transport — `solutions/04-r04.md`); nazwy i pola wg `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu” (nazwy trzyczłonowe, pola po angielsku w `snake_case`).

| Zdarzenie | `data` | Kiedy |
|---|---|---|
| `platform.operator_role.changed` | `{"operator": "<sub nadającego>", "target": "<sub operatora, któremu zmieniono rolę>", "role_before": "owner"\|"admin"\|"helpdesk"\|"auditor"\|null, "role": …\|null, "organization_id": "<id>"\|null}` | nadanie, zmiana albo odebranie roli (`role: null`) |
| `platform.doctor.failed` | `{"environment", "component", "check", "details"}` | przejście kontroli z `ok` na błąd |
| `platform.doctor.recovered` | jw. | powrót do `ok` |
| `platform.release.*`, `platform.ecosystem.*`, `platform.component.rolled_back`, `platform.migration_step.completed` | definiują część „Potok repozytoriów i wydań, budowa główna”, rozdział „Zdarzenia”, i (migracja z Nexusa 1.0 – poza planem 2.0) (katalog `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu”) | — |
| `platform.support_ticket.created`, `.answered`, `.sla_breached`, `platform.incident.opened`, `.updated`, `.resolved`, `platform.maintenance.scheduled`, `platform.alert.fired`, `platform.help_export.published` | moduły `support`, `status`, `help` (rozdział „Wsparcie, strona stanu i centrum pomocy (moduły wsparcia)”; pola — `solutions/15-r15.md`, rozdział o zdarzeniach wsparcia, katalog `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu”); `source` = `nexus-platform/support`, `nexus-platform/status`, `nexus-platform/help` | zgłoszenia, incydenty, alerty, eksport pomocy |

Pola zdarzeń są po angielsku; wartość `environment` ∈ {`produkcja`, `test`, `przedsionek`} (identyfikatory 5.1.1).

### 6.6 Zakresy OIDC

`nexus.platform` — zakres klienta `nexus-platform-operator` (`architektura-tozsamosc.md`, rozdział „Rejestr klientów OIDC (25 repozytoriów)”), przyznawany przez `nexus-identity` wyłącznie kontom z rolą w `operator_roles` (sprawdzenie przez `GET /api/platform/v1/internal/operator-roles/{sub}`) i z MFA; nie należy do planów Free/Premium (`architektura-platnosci.md`, część „Model uprawnień Free/Premium”). Zakresy wewnętrzne klienta `nexus-platform-service` — tabela w 6.2.

### 6.7 Wsparcie, strona stanu i centrum pomocy (moduły tematu „Wsparcie i eksploatacja”)

Rozwiązanie `solutions/15-r15.md` umieszcza wsparcie w składniku `platform` (bez nowego repozytorium i identyfikatora, decyzja „Publiczne trasy wsparcia obsługuje osobny proces” — pierwsza decyzja tematu). Ten plik przyjmuje je w całości; szczegóły (trasy, model danych, terminy odpowiedzi, runbooki, kroki planu tematu (`solutions/15-r15.md`, od `r15.01` do `r15.18`; identyfikatory kroków — klucze, wymaga decyzji) z nakładem 60,5 osobodnia) są w rozwiązaniu.

| Moduł | Proces i miejsce | Co robi |
|---|---|---|
| `support` | `danaco-nexus-platform-support` (127.0.0.1:9222 HTTP, 9223 wewnętrzny), `danaco-nexus-platform-support-import` (import `support@` przez JMAP Stalwarta, klucz `svc-support-import`), `danaco-nexus-platform-support-sla.timer` (co 15 min) | zgłoszenia z formularza witryny (`POST /api/platform/v1/support/kontakt`), z Nexus Home przez BFF (`POST /api/platform/v1/internal/support/tickets`, klient `nexus-home-service`), z e-maila i z czatu (`chat.report.created`); kolejka w panelu operatora; odbiorca usunięcia konta i część eksportu (`platform`, rozdział „Bezpieczeństwo i RODO w skrócie”); webhook Alertmanagera `127.0.0.1:9223/api/platform/v1/internal/alerts` |
| `status` | `danaco-nexus-platform-status.timer` (co 1 min) | strona stanu z kontraktu gotowości i sond blackbox, pliki w `…/<srod>/platform/dane/status/` podawane pod `status.danaco-nexus.pl`; incydenty i prace serwisowe z panelu |
| `help` | `danaco-nexus-platform-support` | redakcja wiedzy, bloga i stron (przejęcie `portal_content`), eksport `tresci.json` `wersja: 2` składany w budowie głównej z artykułów `docs/pomoc/` repozytoriów, zdarzenie `platform.help_export.published` |

Tabele modułów (`support_*`, `status_*`, `help_*`, `oncall_shifts`) leżą w bazie `nexus_platform` (`solutions/15-r15.md`, rozdział o modelu danych). Kontrola `doctor` `timery obowiązkowe` obejmuje `danaco-nexus-platform-status.timer` i `danaco-nexus-platform-support-sla.timer`. Panel operatora dostaje operacje RBAC wsparcia (`solutions/15-r15.md`, rozdział o uprawnieniach operatora). Wsparcie nie używa AI (profil kontroli jakości `free` obowiązuje `nexus-platform`).

---

## 7. Model danych (baza `nexus_platform`)

| Tabela | Kolumny | Klucze i indeksy |
|---|---|---|
| `operator_roles` | `subject uuid`, `organization_id text NULL`, `role text CHECK (role IN ('owner','admin','helpdesk','auditor'))`, `granted_by uuid`, `granted_at timestamptz` | `UNIQUE (subject, coalesce(organization_id,''))` (wzorzec `portal_roles`) |
| `operator_audit` | `id bigserial`, `at timestamptz`, `actor uuid`, `role text`, `operation text`, `organization_id text`, `target text`, `powod text`, `outcome text CHECK (outcome IN ('allowed','denied','failed'))`, `reason text`, `request_id text`, `client_ip inet` | PK `id`; `(organization_id, at DESC)`, `(actor, at DESC)`; bez `UPDATE`/`DELETE` dla roli aplikacji |
| `doctor_results` | `id bigserial`, `at timestamptz`, `srodowisko text`, `skladnik text`, `kontrola text`, `ok bool`, `ostrzezenie bool`, `szczegoly text` | PK `id`; `(srodowisko, skladnik, kontrola, at DESC)`; retencja 30 dni (zadanie w `doctor`) |
| `doctor_state` | `srodowisko`, `skladnik`, `kontrola`, `ok`, `od timestamptz` | PK `(srodowisko, skladnik, kontrola)` — do zdarzeń przejścia |
| `support_tickets`, `support_ticket_messages`, `support_ticket_events`, `support_mailbox_state`, `status_components`, `status_measurements`, `status_incidents`, `status_incident_updates`, `status_incident_components`, `help_items`, `help_exports`, `oncall_shifts`, `event_outbox`, `processed_events` | moduły tematu „Wsparcie i eksploatacja” — kolumny w `solutions/15-r15.md`, rozdział o modelu danych | jw. |

Rejestr `uslugi/skladniki.json` (plik w repozytorium, nie tabela): `{"id", "id_kodu", "n", "repozytorium", "role": [{"nazwa", "typ": "api|worker|timer|oneshot", "port_dodatkowy": <k>|null, "limity": {...}}], "porty": {...}, "konta": {...}, "postgres": {...} | null, "valkey": bool, "qdrant": {...} | null, "caddy": {"hosty", "trasy", "odrzuc", "domyslna", "pliki", "trasy_zarezerwowane", "csp", "bind"} (rozdział „Caddy: jedno źródło konfiguracji”), "sekrety": [nazwy], "kolejki": [nazwy] (rozdział „Kontrakt kolejek (dla panelu operatora)”), "dane_trwale": [ścieżki względne], "zrodla_migracji": [ścieżki dziś]}`. Nazwy kont, jednostek, baz, ról, użytkowników Valkey, hostów i portów dla środowisk `test` i `przedsionek` **nie są zapisywane** — wylicza je renderer z `id_kodu`, `n` i konwencji 5.1.1 (test `test_rejestr.py -k konwencja` porównuje wynik z tabelą 5.1.1). Konta potoku, runnerów i rejestru pakietów są w osobnym pliku `serwer/potok/konta-potoku.json` (`{"konto", "uid", "grupy", "jednostki", "limity"}`).

---

## 8. Środowiska jako miejsca uruchomienia

Nazwy według konwencji środowisk (`architektura-nexus.md`, załącznik „Konwencja środowisk”).

| Środowisko | Gdzie | Konta | PostgreSQL | Valkey | Qdrant | Adres | Dane |
|---|---|---|---|---|---|---|---|
| `dev` | komputer programisty albo worktree na serwerze (wzorzec skilla `verify`: SQLite, port 18931); stos zależności `nexus-platform/dev/compose.yaml` (PostgreSQL, Valkey, Qdrant, Stalwart, wzorzec `nexus-mail-infra/compose/compose.dev.yaml`); pakiety `@nexus/*` i `nexus-*` przez tunel SSH do 4873/4874 (`architektura-nexus.md`, załącznik „Rejestr pakietów”) | konto programisty | kontener, port losowy | kontener | kontener | `localhost` | wyłącznie syntetyczne (`dane-testowe/`) |
| CI (nie jest środowiskiem uruchomienia składnika, wymienione dla izolacji) | danaco-nexus, runnery jednorazowe (5.8) | `nexus-ci`, `nexus-wydania`, `nexus-build` | klaster 5435, bazy tworzone przez testy rolą `nexus_ci` (`CREATEDB`) | — (testy używają kontenera albo atrapy) | — | — | wyłącznie syntetyczne; usuwane po 6 h |
| przedsionek repozytorium (`przedsionek`) | danaco-nexus, `/danaco-nexus/danaco-projects/danaco-nexus-2.0/nexus-<id>/przedsionek`; uruchamiany na żądanie przez potok (`nexus-platform uslugi przelacz <id> --srodowisko przedsionek --wersja <w>` startuje `danaco-nexus-<id>-przedsionek.target`), zatrzymywany `danaco-nexus-platform-przedsionek-sprzatanie.timer` po 24 h bez przestawienia | `nexus-<id>-przedsionek` | klaster przedsionków 5434, `nexus_<id>_przedsionek` | instancja przedsionków, `nexus_<id>_przedsionek`, prefiks `przedsionek:<id>:` | instancja przedsionków, kolekcje `repo_<id>_*` | `<id>.przedsionek.danaco-nexus.pl` (hasło przedsionka) | syntetyczne, ładowane przez `dane-testowe` i `[fixtures]` składnika przy każdym przestawieniu (idempotentnie); konta testowe `dym-<id>@przedsionek.danaco-nexus.pl` (część „Potok repozytoriów i wydań, budowa główna”, rozdział „Przedsionek repozytorium”) |
| przedsionek ekosystemu (`test`) | danaco-nexus, `/danaco-nexus/danaco-projects/danaco-nexus-2.0/nexus-<id>/test`, wersja ekosystemu w `rejestr/ekosystem/kanaly/test` | `nexus-<id>-test` | klaster przedsionków 5434, `nexus_<id>_test` | instancja przedsionków, `nexus_<id>_test`, prefiks `test:<id>:` | instancja przedsionków, kolekcje `test_<id>_*` | `test.danaco-nexus.pl` (witryna, wystawca przedsionka, `/zaloguj*`), `home.test.danaco-nexus.pl`, `<id>.test.danaco-nexus.pl`, `operator.test.danaco-nexus.pl` | syntetyczne + konta dymne i E2E potoku (część „Potok repozytoriów i wydań, budowa główna”, rozdział „Przedsionek ekosystemu i E2E przekrojowe”); **zakaz kopiowania danych produkcji** |
| produkcja końcowa publiczna (`produkcja`) | danaco-nexus, `/danaco-nexus/danaco-projects/danaco-nexus-2.0/nexus-<id>/produkcja`, wersja ekosystemu w `rejestr/ekosystem/kanaly/produkcja` | `nexus-<id>` | klaster 5436, `nexus_<id>` | instancja produkcji, `nexus_<id>` | instancja produkcji | `danaco-nexus.pl`, `home.danaco-nexus.pl`, `<id>.danaco-nexus.pl` (+ hosty z rozdziału „Tabela docelowa: 26 składników”) | dane klientów; konto testowe dymu produkcji (część „Potok repozytoriów i wydań, budowa główna”, rozdział „Promocja do produkcji publicznej”) |

Przedsionek repozytorium składnika łączy się z zależnościami przedsionka ekosystemu (np. `nexus-identity` środowiska `test` jako wystawca OIDC — wzorzec `nexus-one-sync-przedsionek`: `NEXUS_ISSUER=https://test.danaco-nexus.pl`) przez ich porty `9207+10·n`; nie ma własnych kopii pozostałych 25 składników. Wyjątek (część „Potok repozytoriów i wydań, budowa główna”, rozdział „Przedsionek repozytorium”): przedsionek repozytorium `identity` ma własnego wystawcę `https://identity.przedsionek.danaco-nexus.pl` i własne konto testowe. Dostęp konta `nexus-<id>-przedsionek` do portów wewnętrznych środowiska `test` wynika z pętli zwrotnej; trasy wewnętrzne tych składników wymagają tokenu `client_credentials` wydanego przez `nexus-identity` środowiska `test` dla klienta przedsionka repozytorium (rejestr klientów przedsionka zawiera klientów `nexus-<id>-service` obu przedsionków). Produkcja wewnętrzna (kanał `wewnetrzna` rejestru) nie jest miejscem uruchomienia — należy do potoku (część „Potok repozytoriów i wydań, budowa główna”).

Izolacja między środowiskami — kryteria (kontrole `doctor`): konto `-test`/`-przedsionek` nie czyta `aplikacja/produkcja/` (`Permission denied`); rola przedsionka nie łączy się z bazą produkcji (inny klaster, inne gniazdo, `no pg_hba.conf entry`); rola `nexus_<id>_przedsionek_app` nie łączy się z bazą `nexus_<id>_test` i odwrotnie (`pg_hba` para baza–rola); użytkownik Valkey przedsionków nie ma dostępu do instancji produkcji (inne gniazdo, inna grupa), a w instancji przedsionków `nexus_<id>_przedsionek` dostaje `NOPERM` na kluczach `test:*`; token Qdranta przedsionków → 401 na instancji produkcji (inny klucz); restart klastra przedsionków nie dotyka produkcji (osobne jednostki); runnery nie dochodzą do żadnego z trzech środowisk (`runnery odcięte`).

---

## 9. Zależności

### 9.1 Od innych składników

| Składnik | Czego potrzebuje platforma |
|---|---|
| `tozsamosc` (`architektura-tozsamosc.md`) | klient `nexus-platform-operator` z zakresem `nexus.platform`, oświadczeniami `amr` i `auth_time`, adresami powrotu z 5.6; klient `nexus-platform-service` z zakresem `nexus.identity.internal` na liście `x-nexus-clients` tras operatora; trasy z rozdziału „API organizacji (publiczne), API wewnętrzne, trasy operatora i trasy operacyjne” `/api/identity/v1/internal/admin/accounts…` (`disable`, `enable`, `revoke-sessions`, `security-events`, `mfa/reset` — krok składnika tozsamosc o resecie MFA) na porcie 9211; zdarzenia `identity.account.disabled`, `identity.account.enabled`, `identity.session.revoked`; kontrakt kolejek dla `deletion_receipts` i `event_outbox`; gotowość `/health/live|ready`; zapytanie o rolę przez `GET /api/platform/v1/internal/operator-roles/{sub}` przy wydawaniu `nexus.platform` |
| `platnosci` (`architektura-platnosci.md`, część „Płatności, kredyty i rozliczenia”) | `GET /api/billing/v1/internal/accounts/{sub}`, `POST /api/billing/v1/internal/credit-grants` na 9231; kontrakt kolejek dla `stripe-webhooks` i `outbox`; gotowość w `/health/ready`; jednostki `danaco-nexus-billing`, `danaco-nexus-billing-webhooks`, timer raportu marży; manifest `deploy/sekrety.json` i zapis sekretów do `aplikacja/srodowiska/<srod>/billing/sekrety/` |
| `home` (`architektura-home.md`) | gotowość `/health/live|ready`; kontrakt kolejek `outbox`, `exports`; host `home.danaco-nexus.pl`; artefakt `dist/auth/` dla `/zaloguj*`; trasa `PUT /api/home/v1/internal/apps/{app_id}/maintenance` |
| `design` (`architektura-design.md`) | powłoka i komponenty dla `operator/web`; decyzja, czy kroje i ikony mają wspólny host; pakiety `@nexus/*` publikowane do Verdaccio (krok „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)”) |
| wszystkie | wpis w rejestrze (w tym pole `caddy`), `/health/live`, `/health/ready` na porcie `+0`, `/metrics` na porcie `+1`, dzienniki JSON, manifest zmiennych środowiska, kontrakt kolejek (jeśli mają kolejki), klucz klienta usługi |

### 9.2 Styk z potokiem (część „Potok repozytoriów i wydań, budowa główna”)

| Część „Usługi serwera, środowiska, izolacja, panel operatora” oddaje | Część „Potok repozytoriów i wydań, budowa główna” oddaje |
|---|---|
| układ katalogów środowisk `aplikacja/srodowiska/<srod>/<id>/` z dowiązaniem `biezaca` → `rejestr/skladniki/<id>/wersje/<w>/pliki` (5.2) | artefakt w `rejestr/skladniki/<id>/wersje/<w>/`, wersja ekosystemu w `rejestr/ekosystem/wersje/<w>/`, kanał `wewnetrzna` |
| `nexus-platform uslugi przelacz <id> --srodowisko <srod> --wersja <w> [--zamek <plik>]` (weryfikacja, przestawienie, render jednostek, restart `target`, `doctor --skladnik`) i `uslugi przelacz --ekosystem <srod>` — jedyny sposób zmiany dowiązań środowiska (rozdział „Kto przestawia dowiązanie środowiska”, `architektura-nexus.md`, załącznik „Konwencja środowisk”) | wywołanie w `test`, `ekosystem test`, `ekosystem promuj`, `ekosystem cofnij` pod blokadą; obserwacja, test dymny, decyzja o cofnięciu |
| `nexus-platform uslugi migruj <id> --srodowisko <srod> --wersja <w> --faza …` (jednostka migracji rolą `_migrator`) | kolejność: migracje → przełączenie → test dymny; reguły expand/contract |
| `nexus-platform caddy renderuj` i `caddy wdroz` — jedyne źródło konfiguracji serwera Caddy (5.7) | wywołanie renderu w `ekosystem zloz`, zapis wyniku w wersji ekosystemu, `caddy wdroz` przy przełączeniu; manifest bez fragmentu Caddy |
| `uslugi/renderuj.py --sprawdz` (odmowa promocji na produkcję przy rozjeździe) | wywołanie w promocji, obejście tylko jawną zmienną |
| gotowość `/health/ready`, `nexus-doctor --srodowisko <srod> --skladnik <id>` z kodem 0/1 i polecenie `nexus-platform uslugi port <id> --srodowisko <srod> [--wewnetrzny]` | `smoke.ready` = `nexus-doctor --skladnik`; `smoke.public_probes` przez Caddy |
| uruchomienie i sprzątanie przedsionka repozytorium (timer 24 h) | decyzja, kiedy wdrożyć |
| konta `danaco-nexus-ci`, `nexus-wydania`, `nexus-build`, `nexus-potok`, `nexus-npm`; sudoers; jednostki runnerów z limitami; `nftables`; katalog `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania` z prawami; skrzynka przyjęć `przyjecia/{robocze,gotowe}` i jednostka ścieżki; klaster PostgreSQL testowy 5435 z rolą `CREATEDB`; miejsca kluczy i tokenów (5.5, 5.8); blokady środowisk w `potok/robocze/blokady/` | wymagania części „Potok repozytoriów i wydań, budowa główna”, rozdziałów „Izolacja kontroli jakości i budowy”, „Rejestr produkcji wewnętrznej, kanały i środowiska” oraz „Sekrety potoku i środowisk, uprawnienia kont potoku”; zapis skrzynki przyjęć do `robocze/` → `rename` do `gotowe/`; polecenie `nexus-wydania przyjmij --wszystkie` |
| rejestr pakietów: Verdaccio `127.0.0.1:4873` i indeks PEP 503 `127.0.0.1:4874` z miejscami magazynu i tokenem publikacji (krok „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)”, `architektura-nexus.md`, załącznik „Rejestr pakietów”) | publikacja pakietów rodzaju `package` wyłącznie przez `nexus-wydania przyjmij` (krok „Pakiety npm i Python (rodzaj package) w rejestrze pakietów”) |
| API panelu w procesie `danaco-nexus-platform` (trasy `/api/platform/v1/*` z 2.10.3 obsługiwane wspólnie z `/api/platform/v1/operator/*`, RBAC z 6.1) | logika tras `/api/platform/v1/*` (pakiet `nexus_wydania` jako biblioteka odczytu rejestru) |
| `components.lock.json` i dziennik zdarzeń jako dane dla panelu (odczyt grupą `nexus-rejestr-odczyt`) | format i zapis plików |

---

## 10. Przechodzi / wydzielić / zbudować / wygasić

| Źródło | Miejsce docelowe | Rodzaj |
|---|---|---|
| `nexus-ai/deploy/systemd/szablony/*.szablon` (21) | `nexus-platform/uslugi/szablony/` (uogólnione na składnik i środowisko) | przechodzi z przeróbką |
| `nexus-ai/deploy/systemd/renderuj.py`, `deploy/serwer/renderuj.py` | `uslugi/renderuj.py` | scalić |
| `nexus-ai/deploy/serwer/wartosci-ns341156.env` | — (wartości 2.0 leżą w `serwer/values-*.env`, po jednym pliku na grupę szablonów) | nie przechodzi |
| `nexus-ai/deploy/instalacja.sh` | `serwer/instaluj.py` + `programy.lock.json` | przepisać (Python, sumy przypięte) |
| `nexus-ai/deploy/postgres/*`, `deploy/valkey/*`, `deploy/qdrant/*` | `uslugi/szablony/` (render z rejestru) | przechodzi |
| `nexus-ai/deploy/caddy/danaco-nexus.caddy`, `poczta.caddy`, `deploy/chmura/sso-sekret.caddy` | `serwer/caddy/00-nexus-wspolne.caddy` (stałe fragmenty) + pola `caddy` wpisów rejestru (hosty i trasy) renderowane do `nexus-<id>.caddy` i `zz-nexus-hosty-wspolne.caddy` | wydzielić: treść tras do rejestru, fragmenty wspólne do pliku |
| `nexus-ai/deploy/wydania/uklad.sh` (`przestaw`: `ln -s` + `rename`) | `uslugi/zainstaluj.py` (dowiązania środowisk) | przechodzi (część dotycząca środowisk) |
| `nexus-ai/deploy/wydania/przedsionek-zaloz.sh`, `*.env.example` (część „Potok repozytoriów i wydań, budowa główna”, rozdział „Przechodzi / wydzielić / zbudować / wygasić”) | `uslugi/zainstaluj.py` (zakładanie środowiska `przedsionek` składnika przy pierwszym przestawieniu) + wzory `.env.example` w repozytoriach składników | przechodzi |
| przepływ GitHub Actions `release-linux.yml` z `nexus-one-1` (runner `nexus-build`, wzorzec) | `serwer/potok/` (konto `danaco-nexus-build`; budowa na serwerze, bez runnera GitHuba) | zbudować na wzorcu |
| `nexus-ai/deploy/serwer/{ZIMNY-START,ROTACJA-SEKRETOW,POWIADOMIENIA,ODDZIELENIE-PRZEDSIONKA}.md`, `danaco-powiadom`, `po-starcie.sh`, `sysctl-danaco-nexus.conf` | `serwer/dokumenty/`, `serwer/` | przechodzi |
| `nexus-ai/deploy/zapisz-*.sh` (Qdrant, Stripe, token, poczta, Google, Semantic Scholar) | `serwer/sekrety.py` | zastąpić |
| `nexus-ai/backend/nexus/doctor.py` (kontrole infrastruktury: baza, kolejka, Valkey, Qdrant, miejsce, LanguageTool, programy) i `kontrole/{rola_bazy,przedsionek,sumy_programow,integralnosc_wydania,kopia,konfiguracja,poczta,poczta_logi}.py` | `nexus-platform/doctor/` | wydzielić |
| `nexus-ai/backend/nexus/kontrole/{licencje,platnosci,pulapy,limit_czasu,konta_probne,indeksy,ptrace}.py`, kontrole Claude CLI/MCP/Whisper/Real-ESRGAN | kontrole gotowości w składnikach (`agent-nexus`, `platnosci`, `tozsamosc`, `studio`, `audio`) przez `/health/ready`; w `agent-nexus` kontrolę Claude CLI zastępuje kontrola klucza API i limitu wydatków Agent SDK | wydzielić do składników |
| `nexus-ai/deploy/seo/danaco-nexus-seo-agregaty.*`, `agregaty_dziennika.py` | `nexus-website` (`danaco-nexus-website-seo-agregaty`), skrypt w artefakcie, nie w `/usr/local/lib` | przechodzi z naprawą |
| `nexus-ai/deploy/poczta/danaco-poczta*.{service,timer,path}`, `instaluj.sh` | `nexus-mail` — jednostki `danaco-nexus-mail-stalwart*` na szablonach platformy | przekazać do planu `mail` |
| `nexus-mail-admin/packages/rbac`, `apps/admin-api` (`auth`, `stores`, `portal.controller`, tabele `portal_roles`, `portal_audit`) | `nexus-platform/operator/api` (Python), testy 1:1 | przenieść; `nexus-mail-admin` wygasić |
| `nexus-mail-infra/compose/observability/*` (Prometheus, alerty, blackbox, Loki, Alloy, Tempo, Grafana, pulpit `nexus-mail.json`) | `nexus-platform/obserwowalnosc/` jako jednostki systemd | przenieść (z Docker Compose na systemd) |
| `nexus-mail-infra/{helm,terraform}` | — | wygasić (ekosystem na jednym serwerze dedykowanym; ponowna ocena przy drugim serwerze) |
| `nexus-mail-infra/backup/{backup,restore}.sh` | — | **nie przenosić** — kopie wyłącznie w automatyzacji zatwierdzonej przez właściciela (rozdział „Bezpieczeństwo i limity”) |
| `nexus-one-1/nexus-infra/update-server` | `nexus-one`, jednostka `danaco-nexus-one-update` | przekazać do planu `one` |
| `nexus-one-2/nexus-infra/deploy/stos` (`nexus-one2@`, Docker) | `nexus-one` na jednostkach platformy; bazy do klastra 5436 jako `nexus_one` | przekazać do planu `one` |
| `danaco-diagnostyka` (`/danaco-nexus/danaco-cloud/admin/diagnostyka`) | poza ekosystemem Nexus (narzędzie serwera); miejsce `/danaco-nexus/danaco-services/danaco-diagnostic` | przenieść (obserwacja audytu) |
| `danaco-nexus-api` (monolit, port 8930) | rozpad na jednostki składników (tabela 5.3) | wygasić po wydzieleniu ostatniego składnika |
| `danaco-nexus.target` | `danaco-nexus-<id>[-test|-przedsionek].target` na składnik + `danaco-nexus-produkcja.target`, `danaco-nexus-test.target` | zastąpić |
| wersje i `produkcja/poprzednie/1…5` monolitu Nexusa 1.0 (`zrodla-z-nexus-1-0.md`) | — | poza planem 2.0: Nexus 1.0 działa dalej bez zmian (decyzja właściciela 07.10.2026) |
| konto `danaco-nexus` | konta `nexus-<id>` | wygasić po migracji danych (migracja z Nexusa 1.0 — poza planem 2.0) |

Zbudować od nowa: rejestr składników, kontrole platformy z rozdziału „Kontrakt gotowości i kontrole `doctor`”, kontrakt `/health/*` i `/api/<id>/v1/internal/queues*`, panel operatora (`operator/web`), klaster i instancje przedsionków (PostgreSQL 5434, Valkey, Qdrant 6345), ACL Valkey, środowisko `przedsionek`, `LoadCredential` i `sekrety.py`, renderer Caddy, polecenie `uslugi przelacz`, konta i jednostki potoku i runnerów, katalog rejestru z jednostką ścieżki, klaster PostgreSQL testowy CI 5435, reguły `nftables` runnerów, rejestr pakietów (Verdaccio i indeks PEP 503), pulpity na składnik (treść — `solutions/12-r12.md`).

---

## 11. Bezpieczeństwo i limity

- Każda usługa: konto własne, `ProtectSystem=strict`, `ReadWritePaths` wyłącznie `aplikacja/srodowiska/<srod>/<id>/{dane,uzytkownicy,logi}`, `InaccessiblePaths=` katalog produkcji monolitu 1.0 (ścieżka w `zrodla-z-nexus-1-0.md`) oraz `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline /danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/runners` w jednostkach środowisk `test` i `przedsionek`, `UMask=0077`, limity z rejestru, nasłuch tylko `127.0.0.1`.
- Serwer Caddy: jedyny publiczny punkt HTTP; jedno źródło konfiguracji (rejestr, rozdział „Caddy: jedno źródło konfiguracji”); `handle_errors` z nagłówkami w każdym bloku; CSP dla stron statycznych (`default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'` jak w łatce `poczta.caddy`); żadnej trasy na port spoza rejestru ani na port `+1`; `/health/*` odrzucane; trasy `/api/<prefiks>/v1/internal/*` i `/api/identity/v1/internal/admin/*` odrzucane; nazwy hostów tylko z rekordem DNS.
- Gotowość (`/health/*` na porcie `+0`) i metryki (port `+1`): bez tokenu, ale tylko na `127.0.0.1`, z odrzuceniem nagłówków proxy i blokadą runnerów w `nftables`; pozostałe trasy wyłącznie z tokenem `client_credentials` (`architektura-nexus.md`, załącznik „Uwierzytelnianie między usługami”); nigdy przez Caddy.
- Panel operatora: do potwierdzenia sieci prywatnej wyłącznie tunel SSH do `127.0.0.1:9220`, potem `operator.danaco-nexus.internal` w sieci prywatnej (rozdział „Sieć prywatna i dostępność panelu operatora”); OIDC z MFA i świeżym uwierzytelnieniem (600 s) dla operacji zmieniających, RBAC z bazy przy każdym żądaniu, dziennik działań bez prawa zmiany (z adresem IP), `powod` przy każdej zmianie, brak dostępu do treści klientów, ograniczenie 60 żądań/min na operatora (Valkey `nexus_platform`), Grafana bez wystawienia publicznego.
- Potok i runnery: runnery bez `sudo`, bez dostępu do środowisk, sekretów potoku i portów usług (poza rejestrem pakietów 4873/4874); konto `nexus-potok` z `sudo` ograniczonym do czterech poleceń z walidacją argumentów (rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) i bez prawa zapisu w `aplikacja/`; klucz podpisu rejestru niedostępny dla runnerów.
- Rejestr pakietów: tylko pętla zwrotna, publikacja wyłącznie użytkownikiem `nexus-wydania` tokenem z `potok/sekrety/`, `@nexus/*` bez łącza do npmjs.org (ochrona przed podstawieniem nazwy), pozostałe nazwy odrzucane przez Verdaccio (`access: $nobody`).
- Kopie zapasowe: platforma **nie projektuje ani nie wykonuje kopii**. Styk z automatyzacją zatwierdzoną przez właściciela: rejestr podaje `dane_trwale` każdego składnika (ścieżki i bazy), kontrola `kopia zapasowa` tylko odczytuje znacznik stanu tej automatyzacji; brak automatyzacji dla zasobu nie jest błędem platformy.
- Programy usług: tylko z `programy.lock.json` (SHA-256 przed rozpakowaniem); wymiana wersji = zmiana pliku blokady przez PR.

### 11.1 Wymagania `solutions/13-r13.md` wykonywane w `nexus-platform`

Kroki tematu „Bezpieczeństwo i RODO ekosystemu Nexus” (nakład w temacie przekrojowym planu głównego, `solutions/13-r13.md`, rozdział o nakładzie tematu):

| Krok | Element w `nexus-platform` |
|---|---|
| `r13.01` | kontrola jakości 7 z migawką reguł Semgrep (bez pobierania w czasie kontroli jakości), kontrole 32, 35, 36; sekcja `[bezpieczenstwo]` w `wersje-narzedzi.toml`; SARIF w artefakcie; wyjątki skanerów tylko z terminem |
| `r13.02` | kontrola 33 (ZAP na przedsionku repozytorium, plany `kontrola/zap/*.yaml`); jednostka `danaco-nexus-platform-skany.service`/`.timer` (ZAP pełny na `test`, `testssl.sh`, `nuclei`, osv dobowy, CodeQL tygodniowy) z blokadą promocji |
| `r13.03` | pakiet `nexus-security` / `@nexus/security` w `pakiety/security-*` (moduły `isolation`, `audit`, `crypto`, `egress`, `retention`, `privacy`, `static_sandbox` dla `nexus-builder`), migracja wzorcowa `audit_log`; bez kodu `bwrap` |
| `r13.04` | `testy-kontraktowe/{izolacja,kody-odpowiedzi,prywatnosc,wstrzykniecia}` i kontrola jakości 34 |
| `r13.05` | rola `nexus_<id>_maintenance` (`BYPASSRLS`, retencja, pseudonimizacja) i jednostka `danaco-nexus-<id>-retencja` w rejestrze składników; RLS w migracji wzorcowej; `UMask=0077` |
| `r13.06` | `hidepid=invisible`, `ProtectProc=invisible`, kontrola budżetu pamięci `nexus-agent-runs.slice`, sumy SHA-256 pobrań |
| `r13.07` | sekrety `szyfrowanie-danych`, `pseudonimizacja-klucz` (wspólna wartość w środowisku), `sekrety zaloz\|rotuj` z filtrem znaków, klucz OVH ograniczony do `_acme-challenge` |
| `r13.08` | magazyn centralny `nexus_platform.app.audit_log`, trasy `POST /api/platform/v1/internal/audit-entries` (wszyscy `nexus-<id>-service`) i `GET /api/platform/v1/internal/audit/accounts/{sub}` (`nexus-home-service`), widok w panelu, `doctor audit`, konsument `identity.account.purged` (pseudonimizacja) |
| `r13.24` | test penetracyjny przed produkcją publiczną (ZAP pełny i przegląd ręczny granic) |

---


## 15. Decyzje przyjęte w części „Usługi serwera, środowiska, izolacja, panel operatora”

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| 1 | Jeden rejestr `uslugi/skladniki.json` źródłem nazw, portów, kont, baz, ACL, hostów i tras, limitów i sekretów | klasa błędów audytu wynika z rozjazdu stanu serwera i repozytorium | tak |
| 2 | Konwencja środowisk według `architektura-nexus.md`, załącznika „Konwencja środowisk”: identyfikatory `produkcja`, `test`, `przedsionek`; konta `nexus-<id>`, `-test`, `-przedsionek`; jednostki z przyrostkami `-test`, `-przedsionek`; bazy `nexus_<id>`, `_test`, `_przedsionek`; role `_app`, `_migrator`; katalogi `aplikacja/srodowiska/<srod>/<id>/` | rozstrzygnięcie wiążące „Środowiska” | tak (przed założeniem kont, krok „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)”) |
| 3 | Porty `9200/9207/9205 + 10·n`; `+0` HTTP (API, `/health/*`), `+1` wewnętrzny (trasy usług, `/api/<id>/v1/internal/queues*`, `/metrics`); obserwowalność 13000–13008; rejestr pakietów 4873/4874 | rozstrzygnięcia wiążące „Kontrola stanu i metryki” i „Porty”, `architektura-nexus.md`, załącznik „Konwencja środowisk” | tak |
| 4 | Osobny klaster PostgreSQL przedsionków (5434) i osobne instancje Valkey/Qdrant przedsionków, wspólne dla obu przedsionków | restart i obciążenie przedsionków bez wpływu na produkcję; łatka audytu o oddzieleniu przedsionka od produkcji (jeden klaster, drugi katalog gniazd) jako etap pośredni | tak |
| 5 | Rola operatora w bazie `nexus_platform`, nie w tokenie; zakres `nexus.platform` (klient `nexus-platform-operator`) z MFA | natychmiastowe odebranie uprawnień; zgodność z `architektura-tozsamosc.md`, rozdziałami „Rejestr klientów OIDC (25 repozytoriów)” i „Oświadczenia i zakresy — mechanika wydawania” | tak |
| 6 | Panel operatora bez promocji i bez dostępu do treści klientów; cofnięcie tylko jako zlecenie dla potoku (`releases.rollback`, trasa części „Potok repozytoriów i wydań, budowa główna”) | podział odpowiedzialności z potokiem; RODO | tak |
| 7 | Sekrety przez `LoadCredential` z katalogu root 0600 | konto usługi nie odczyta sekretów innych składników | tak |
| 8 | Obserwowalność jako jednostki systemd zamiast Docker Compose z `nexus-mail-infra` | jedna konwencja usług, limity i `OnFailure` | tak |
| 9 | `helm/`, `terraform/`, `backup/` z `nexus-mail-infra` nie przechodzą | jeden serwer; kopie wyłącznie w automatyzacji właściciela | tak |
| 10 | Przedsionek repozytorium na żądanie z timerem sprzątania | pamięć serwera | tak |
| 11 | Dane testowe wyłącznie syntetyczne we wszystkich środowiskach poza produkcją | RODO; izolacja | tak |
| 12 | Jedno miejsce artefaktów: rejestr (`architektura-nexus.md`, załącznik „Konwencja środowisk”); środowisko ma jedno dowiązanie `biezaca`, historia w kanałach rejestru; przestawia je wyłącznie `nexus-platform uslugi przelacz` (wołane przez potok), kanał `wewnetrzna` — wyłącznie potok | brak dwóch kopii wersji; podział odpowiedzialności części „Usługi serwera, środowiska, izolacja, panel operatora” i „Potok repozytoriów i wydań, budowa główna” | tak |
| 13 | Jedno źródło konfiguracji Caddy: render z rejestru; manifest artefaktu bez fragmentu Caddy | porty i hosty należą do środowiska, nie do artefaktu | tak |
| 14 | Adresy wg rekomendacji `architektura-nexus.md`, rozdział „Adresy” (poddomeny, decyzja właściciela — rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji”): `home.danaco-nexus.pl`, `<id>.danaco-nexus.pl`; `danaco-nexus.pl` = witryna (obsługa domyślna) + trasy OIDC + `/zaloguj*` z artefaktu `nexus-home`; `identity` bez `/logowanie*` i `/userinfo`; powrót Home `/api/home/v1/auth/callback` | `architektura-home.md`, rozdział „Z usługami Nexus Premium”, `architektura-witryna.md`, rozdział „Prefiksy adresów i podział hosta” | tak |
| 15 | Gotowość `/health/live` i `/health/ready` na porcie HTTP `+0` bez tokenu, tylko z pętli zwrotnej (Caddy 404); wszystkie trasy portu wewnętrznego poza `/metrics` przez `client_credentials` | `doctor` musi działać przy awarii dostawcy OIDC; `architektura-nexus.md`, załącznik „Kontrola stanu, metryki i trasy operacyjne” | tak |
| 16 | Panel operatora wyłącznie przez tunel SSH do `127.0.0.1:9220`, po potwierdzeniu sieci prywatnej — blok `operator.danaco-nexus.internal` z `bind`; bez wystawienia publicznego | `architektura-nexus.md`, rozdział „Serwery” | tak |
| 17 | Panel woła trasy administracyjne i operatorskie składników tokenem `client_credentials` klienta `nexus-platform-service` (z `X-Nexus-Operator`), nie tokenem operatora | RBAC panelu nie da się obejść bezpośrednim wywołaniem składnika; `architektura-nexus.md`, załącznik „Uwierzytelnianie między usługami” | tak |
| 18 | Konta potoku, runnerów i rejestru pakietów `nexus-ci`, `nexus-wydania`, `nexus-build`, `nexus-potok`, `nexus-npm` (UID 1400–1404) i `nexus-postgres-ci` (1405); `sudo` tylko dla `nexus-potok` przez cztery polecenia | wymagania części „Potok repozytoriów i wydań, budowa główna”, rozdziału „Sekrety potoku i środowisk, uprawnienia kont potoku”; najmniejsze uprawnienia | tak |
| 19 | Skrzynka przyjęć `przyjecia/{robocze,gotowe}` z przeniesieniem `rename(2)` po zapisie | jednostka ścieżki `DirectoryNotEmpty` uruchamia przyjęcie tylko dla kompletnych katalogów | tak |
| 20 | Klaster PostgreSQL testowy CI osobny (5435, `fsync=off`, rola `nexus_ci` z `CREATEDB`) | testy nie dotykają klastrów produkcji i przedsionków; `CREATEDB` tylko tam | tak |
| 21 | Rejestr pakietów wg `architektura-nexus.md`, załącznika „Rejestr pakietów”: Verdaccio `danaco-nexus-npm` na `127.0.0.1:4873` (`@nexus/*` bez łącza do npmjs.org) i indeks PEP 503 przez Caddy na `127.0.0.1:4874`; publikacja tylko przez potok | jedno miejsce pakietów bez łącza do rejestrów publicznych dla `@nexus/*` | tak |
| 22 | Nazwy, których `architektura-nexus.md`, załącznik „Konwencja środowisk”, nie podaje, wywiedzione regułą: rola migracji przedsionków jak rola aplikacji z `_migrator`; użytkownicy Valkey i prefiksy kolekcji Qdranta wg przyrostka konta (`_test`, `_przedsionek`) | jedna reguła zamiast nazw ad hoc | tak (przed krokiem „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)”) |
| 23 | Blokady środowisk potoku w `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/locks/`; konto `nexus-potok` bez prawa zapisu w `aplikacja/` | dowiązania wyłącznie przez polecenie `uslugi przelacz` (`architektura-nexus.md`, załącznik „Konwencja środowisk”) | tak |
| 24 | Pola zdarzeń platformy po angielsku: `platform.operator_role.changed` (`operator`, `target`, `role_before`, `role`, `organization_id`), `platform.doctor.*` (`environment`, `component`, `check`, `details`) | nazwy techniczne po angielsku (`architektura-nexus.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”) | tak (przed pierwszym wydaniem) |
| 25 | Trasa sprawdzenia roli dla `nexus-identity`: `GET /api/platform/v1/internal/operator-roles/{sub}` | `architektura-tozsamosc.md`, rozdział „Oświadczenia i zakresy — mechanika wydawania”; jeden prefiks `/api/platform/v1/internal/*` | tak |

## 16. Sprawy do decyzji właściciela (część „Usługi serwera, środowiska, izolacja, panel operatora”)

1. Kontrola „licencje narzędzi” przed włączeniem timera kontroli (wyłączyć `run_program` przy sprzedaży albo przyjąć alarmy) — blokuje krok „Kontrola cykliczna i raport marży”.
2. Osobny klucz API Anthropic z własnym limitem wydatków dla przedsionka czy świadomie wspólny z produkcją — blokuje krok „Izolacja przedsionka i role PostgreSQL oraz nexus-one-sync poza grupą”.
3. Wymiana działającego FrankenPHP na plik zweryfikowany sumą wydawcy — krok „Sumy SHA-256 w instalacji”.
4. Zmiany w `.tmp/filmy` (`zasoby.py`, `filmy.json`): nowa gałąź z PR czy porzucenie — krok „Porządek”.
5. Stan sieci prywatnej: vRack `10.10.0.0/24` i WireGuard dla komputera właściciela (sprzeczność: nasłuch `10.77.0.2:9180` przy braku `wg-danaco` w pamięci właściciela) — od odpowiedzi zależy etap 2 kroku „Dostęp do panelu operatora” (panel w sieci prywatnej).
6. Rekordy DNS hostów wariantu poddomen i przedsionków repozytoriów (`<id>.przedsionek.danaco-nexus.pl`) oraz sposób certyfikatów: wieloznaczny (DNS-01 — wymaga klucza API dostawcy DNS na serwerze) albo na nazwę (HTTP-01) — wspólne ze sprawą 8 `architektura-nexus.md`. Rekomendacja: rekord wieloznaczny A/AAAA i certyfikat na nazwę, bez klucza API DNS na serwerze.
7. Usługi `danaco-diagnostyka-proba` i `danaco-diagnostyka-proba-akcji` (`127.0.0.1:18971`): zostają czy do usunięcia.
8. Docelowy serwer Sync produkcji dla usuwania danych kont (z audytu; wykonanie `architektura-tozsamosc.md`/migracja z Nexusa 1.0 – poza planem 2.0, tu tylko kolejka w panelu).
9. Klaster PostgreSQL przedsionków 5434 (decyzja 4) — akceptacja kosztu pamięci (ok. 3 GiB) zamiast pozostania przy łatce audytu o oddzieleniu przedsionka od produkcji.
10. Wystawienie poświadczenia GitHub do wypychania `DanacoGroup/danaco-nexus-2.0`, klucza podpisu rejestru i tokenu publikacji pakietów (kroki „Miejsca klucza podpisu i tokenów” i „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)”) — wartości wprowadza właściciel przez `sekrety.py zaloz`.
11. Instalacja Verdaccio jako usługi `danaco-nexus-npm` (nowy program na serwerze) — blokuje krok „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)”, a przez niego kroki „Repozytorium nexus-design/kod z szablonu” i „Pakiety npm i Python (rodzaj package) w rejestrze pakietów”. Rekomendacja (`architektura-nexus.md`, załącznik „Rejestr pakietów”): Verdaccio.
12. Potwierdzenie sieci prywatnej (vRack, WireGuard) — warunek etapu 2 kroku „Dostęp do panelu operatora”; do tego czasu panel wyłącznie przez tunel SSH.

---

## 17. Styki części „Usługi serwera, środowiska, izolacja, panel operatora” z innymi składnikami

| Z kim | Część „Usługi serwera, środowiska, izolacja, panel operatora” oddaje | Część „Usługi serwera, środowiska, izolacja, panel operatora” oczekuje |
|---|---|---|
| `home` (`architektura-home.md`) | miejsce `home` (tabela 5.3: `danaco-nexus-home`, `danaco-nexus-home-events`, `notifier@1`, `@2`, host `home.danaco-nexus.pl`, `/zaloguj*` na hoście wystawcy, powrót `/api/home/v1/auth/callback`), bazy `nexus_home`, `nexus_home_test`, `nexus_home_przedsionek`, rola `nexus_home_migrator`, panel operatora jako moduł powłoki | role usług `home`; gotowość `/health/live|ready`; kontrakt kolejek `outbox`, `exports`; trasa `PUT /api/home/v1/internal/apps/{app_id}/maintenance` |
| `tozsamosc` (`architektura-tozsamosc.md`) | miejsce `identity` (`danaco-nexus-identity`, `-worker`; trasy na `danaco-nexus.pl` bez `/logowanie*`, odrzucenie `^/api/identity/v1/internal/` na serwerze Caddy), sekrety `LoadCredential`, Valkey `nexus_identity` z odczytem `identity:cofniete:*` dla składników, `GET /api/platform/v1/internal/operator-roles/{sub}`, rola `nexus_identity_migrator` z dostępem do bazy `nexus` w oknie przełączenia migracji (tożsamość, płatności i profil Home) | klient `nexus-platform-operator` (MFA, adresy powrotu z 5.6), trasy operatora z rozdziału „API organizacji (publiczne), API wewnętrzne, trasy operatora i trasy operacyjne”, zdarzenia `identity.account.disabled`/`enabled`, kontrakt kolejek |
| `platnosci` (`architektura-platnosci.md`, części „Płatności, kredyty i rozliczenia” i „Model uprawnień Free/Premium”) | miejsce `billing` (`danaco-nexus-billing` 9230/9231, `danaco-nexus-billing-webhooks` 9232, timer raportu marży; Caddy `billing.danaco-nexus.pl`); katalog sekretów `aplikacja/srodowiska/<srod>/billing/sekrety/` | widok konta i przydziały dla panelu, kontrakt kolejek, manifest `deploy/sekrety.json`; potwierdzenie, że `nexus.platform` i zakresy `nexus.<id>.internal` są poza modelem Free/Premium |
| `design` (`architektura-design.md`) | adresy z 5.3 zgodne z wariantem poddomen; rejestr pakietów dla `@nexus/design-*` (krok „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)”) | komponenty dla panelu; decyzja o wspólnym hoście krojów i ikon |
| `witryna` (`architektura-witryna.md`) | plik `nexus-website.caddy` (obsługa domyślna `danaco-nexus.pl`), jednostka agregatów SEO | układ statyczny artefaktu; lista ścieżek zarezerwowanych zgodna z 5.3 (`/zaloguj*` — `home`; `/oauth/*`, `/.well-known/*`, `/api/identity/v1/*` — `identity`) |
| potok (część „Potok repozytoriów i wydań, budowa główna”) | rozdziały „Styk z potokiem (część „Potok repozytoriów i wydań, budowa główna”)” i „Potok i runnery: konta, jednostki, rejestr, klaster testowy” | rozdział „Styk z potokiem (część „Potok repozytoriów i wydań, budowa główna”)” |
| `architektura-nexus.md` (kontrakty wspólne) | konwencja środowisk (załącznik „Konwencja środowisk”), porty, zdarzenia `platform.*`, kontrakt gotowości i kolejek (załącznik „Kontrola stanu, metryki i trasy operacyjne”), zakres `nexus.platform.internal`, rejestr pakietów (załącznik „Rejestr pakietów”) | konwencje z załącznika „Kontrakty wspólne — treść pełna” bez zmian w trakcie wykonania |
| aplikacje Free (`mail`, `one`, `cloud`, …) | miejsca z tabeli 5.3, szablony, kontrakt gotowości i kolejek | role usług i limity każdej aplikacji; przeniesienie Stalwarta i Nexus One na jednostki; temat „Wspólne dane i synchronizacja” — kanały Valkey dla ACL; temat „Wsparcie i eksploatacja” — runbooki na szablonie `ZIMNY-START.md` |
| usługi Premium (`agent-nexus`, `memory`, …) oraz tematy „Obserwowalność ekosystemu Nexus” i „Bezpieczeństwo i RODO ekosystemu Nexus” | miejsca, limity workera agenta z audytu, token Qdranta dla `memory`, miejsce zbierania dzienników, metryk i śladów (port `+1`, Loki, Tempo) | temat „Obserwowalność ekosystemu Nexus”: standard pól dziennika, metryki i pulpity, SLO; temat „Bezpieczeństwo i RODO ekosystemu Nexus”: wymagania piaskownicy względem `SystemCallFilter` i `RestrictNamespaces` jednostek agenta; decyzja, czy `memory` ma host publiczny |

# Część „Potok repozytoriów i wydań, budowa główna” (temat „Potok repozytoriów i wydań”)

## 2. Architektura

### 2.1 Cel i miejsce w ekosystemie

Potok odpowiada na wymaganie zlecenia: każdy z elementów ekosystemu jest osobnym repozytorium, przechodzi własną kontrolę jakości i przedsionek, trafia do **produkcji wewnętrznej** jako gotowy składnik, a `nexus-home` składa z tych składników **budowę główną**, która przez **przedsionek ekosystemu** (`test.danaco-nexus.pl`) trafia na **produkcję końcową publiczną** (`danaco-nexus.pl`).

Potok jest częścią składnika `platforma` (repozytorium `nexus-platform`). Dostarcza:

1. wspólną kontrolę jakości (polecenie `nexus-wydania kontrola` uruchamiane na serwerze),
2. szablon repozytorium,
3. format artefaktu i rejestr produkcji wewnętrznej,
4. kanały rejestru (niezmienne wersje, dowiązania kanałów, `rename(2)`) i decyzję, która wersja ma stać w środowisku — samo przestawienie dowiązania środowiska wykonuje polecenie `platforma` `nexus-platform uslugi przelacz` (rozdział „Rejestr produkcji wewnętrznej, kanały i środowiska”),
5. budowę główną ekosystemu (`components.lock.json`, testy kontraktowe, E2E, obserwacja, promocja, cofnięcie),
6. miejsce w potoku dla klientów natywnych (kanały aktualizacji),
7. publikację pakietów npm i Python bibliotek wspólnych do rejestru pakietów `architektura-nexus.md`, załącznik „Rejestr pakietów” (Verdaccio `danaco-nexus-npm` na `127.0.0.1:4873`, indeks PEP 503 na `127.0.0.1:4874`; rodzaj artefaktu `package`, rozdział „Pakiety npm i Python (rodzaj artefaktu `package`)”),
8. składanie rejestru aplikacji (`registry/apps.json`) i rejestru rozszerzeń Premium (`registry/extensions.json`) w budowie głównej (rozdział „Składanie ekosystemu”).

Przepływ całości:

```mermaid
flowchart LR
  PR["gałąź kroku<br/>(nexus-&lt;aplikacja&gt;/kod)"] -->|kontrola jakości na serwerze zielona<br/>+ scalenie lokalne| MAIN["main"]
  MAIN -->|pełna kontrola jakości wydania<br/>+ artefakt + SBOM| PRZ["przyjęcie do rejestru<br/>(weryfikacja pochodzenia z main, podpis)<br/>platform.release.accepted"]
  PRZ --> PREP["przedsionek repozytorium<br/>&lt;id&gt;.przedsionek.danaco-nexus.pl<br/>kanał kanaly/przedsionek"]
  PREP -->|gotowość + dym z logowaniem<br/>platform.release.staged<br/>+ 30 min obserwacji| WEW["produkcja wewnętrzna<br/>(kanał kanaly/wewnetrzna w rejestrze)"]
  WEW -->|platform.release.promoted<br/>→ wpis aplikacji w zamku| HOME["budowa główna<br/>(zamek ekosystemu)"]
  HOME -->|kontrakty + składanie<br/>(Caddy z rejestru składników,<br/>apps.json, extensions.json)| PEKO["przedsionek ekosystemu<br/>test.danaco-nexus.pl<br/>ekosystem/kanaly/test"]
  PEKO -->|E2E przekrojowe + dym<br/>platform.ecosystem.staged<br/>+ 30 min obserwacji<br/>+ akceptacja witryny| PUB["produkcja publiczna<br/>danaco-nexus.pl<br/>ekosystem/kanaly/produkcja<br/>platform.ecosystem.promoted"]
  PREP -. "cofnięcie: kanaly/przedsionek<br/>na poprzednią + uslugi przelacz" .-> PREP
  WEW -. "cofnięcie kanału<br/>wewnetrzna-poprzednie/1" .-> WEW
  PUB -. "cofnięcie całości: zamek poprzedni (platform.ecosystem.rolled_back)<br/>cofnięcie składnika: zamek z jedną zmianą (platform.component.rolled_back)" .-> PUB
```

### 2.2 Analiza obecnego wzorca `deploy/wydania` i ocena przeniesienia

#### 2.2.1 Co dziś istnieje (fakty)

| Mechanizm | Gdzie (ścieżka) | Jak działa | Ocena | Do `nexus-platform` |
|---|---|---|---|---|
| Niezmienne wersje | `deploy/wydania/zbuduj.sh` (kroki „manifest sum SHA-256”, „utwardzenie wersji”), `README.md` w. 508–543 | wersja `aplikacja/wersje/<RRRRMMDD>-<GGMMSS>-<commit 8>`, `MANIFEST.sha256` każdego pliku, `chown -R root:root`, `chmod -R a-w`; przemianowanie `<znacznik>.tmp` → `<znacznik>` po utwardzeniu | sprawdzone na produkcji od 29.09; kontrola cykliczna `integralnosc_wydania.py` | **przechodzi** jako `nexus_wydania.wersja` (manifest, weryfikacja) — wspólne dla wszystkich składników; wersja leży w `rejestr/skladniki/<id>/wersje/<wersja>/pliki/`, utwardzenie i `rename(2)` wykonuje nakładka `platforma` `danaco-nexus-rejestr-utrwal` (sudoers konta `nexus-potok`) |
| Dowiązania etapów | `uklad.sh` w. 4–15, 62–68 (`przestaw`) | `produkcja/biezaca`, `przedsionek/wersja`, `produkcja/poprzednie/1…5`; przestawienie = `ln -sfn` obok + `mv -T` (jeden `rename(2)`) | atomowe; usługa nigdy nie trafia na brak dowiązania | **przechodzi rozdzielone**: kanały rejestru (`rejestr/skladniki/<id>/kanaly/*`, `rejestr/ekosystem/kanaly/*` z listami `*-poprzednie/1…5`) przestawia `nexus_wydania.dowiazania` (w Pythonie: `os.symlink` do nazwy tymczasowej + `os.replace`); dowiązanie środowiska `aplikacja/srodowiska/<s>/<id>/biezaca` przestawia wyłącznie `nexus-platform uslugi przelacz` (rozdział „Kto przestawia dowiązanie środowiska”) tym samym wzorcem |
| Cofnięcie przez przestawienie | `cofnij.sh` w. 21–55 | `biezaca` ← `poprzednie/N`, wycofana i nowsze wypadają z listy, restart dwóch jednostek | sekundy, bez budowania; nie cofa bazy, konfiguracji, jednostek (`README.md` w. 545–561) | **przechodzi**; lista poprzednich żyje w kanale rejestru, nie w środowisku; restart jednostek i `doctor` wykonuje `nexus-platform uslugi przelacz <id> --srodowisko <s> --wersja <poprzednia>` |
| Blokada etapów | `wypchnij.sh` w. 378–386, `cofnij.sh` w. 37–38 | `flock` na `produkcja/poprzednie/.blokada`, **zwalniany przed testem dymnym i cofnięciem**; gałąź przedsionka bez blokady | błąd audytu 06 (w. 5101) | **przechodzi poprawione**: blokada na cały przebieg, dziedziczona przez cofnięcie automatyczne, ograniczone oczekiwanie (rozdział „Tabela błędów, kroków i kryteriów” z `plan-wykonawczy-platforma.md`, błąd o blokadzie promocji zwalnianej przed testem dymnym) |
| Test dymny | `dym.sh` | do 60 s na aktywne jednostki i `GET /api/health`, strona główna, logowanie kontem z `dym-konto.env` (prawa 600) i `GET /api/auth/me`; **bez pliku konta logowanie pomijane** | 64 z 65 przebiegów bez logowania (audyt w. 4222) | **przechodzi uogólniony**: każdy składnik deklaruje swoje próby w `nexus-release.toml [smoke]` (`health`, `login`, `probes` — nazwy pól `architektura-nexus.md`, załącznik „Kontrola stanu, metryki i trasy operacyjne”, i odwołanie „3.4.2” bez rozpoznanego źródła, wpis w raporcie); logowanie kontem testowym obowiązkowe w każdym przedsionku i na produkcji |
| Test dymny izolacji | `dym-izolacji.py` | dwa konta `@example.com`, B nie widzi danych A, usunięcie obu przez portal; piaskownica terminala | wartościowy test przekrojowy | **przechodzi** do E2E przekrojowych budowy głównej (`repozytorium/testy-e2e/izolacja`) — po rozpadzie dotyczy wielu aplikacji naraz |
| Kontrola liczby testów | `kontrola-liczby-testow.py` | zaliczone + niezaliczone + pominięte + xfail/xpass + błędy = zebrane − odznaczone jawnie | dobra, ale **pomijana przy testmon** (`zbuduj.sh:344-372`) | **przechodzi** i obejmuje także vitest, `node --test`, `go test` (parsery wyników) |
| Zgodność środowiska z blokadą | `zgodnosc-blokady.py` | `uv pip freeze` wersji = eksport `uv.lock` (znaczniki platformy ocenione) | działa | **przechodzi** bez zmian dla repozytoriów Pythona |
| Czysta kopia z `origin/main` | `kopia-budowy.sh` | `git worktree` z odłączonym HEAD, `npm ci --prefer-offline`, dowiązanie `.venv` | potrzebna, bo budowa szła na serwerze z drzewa wspólnego | **wygasa**: kontrola jakości biegnie w osobnym drzewie roboczym gałęzi kroku (`git worktree`); `.venv` budowane z blokady w przebiegu |
| Wydanie tylko ze stanu zatwierdzonego (łatka audytu o wydaniu tylko ze stanu zatwierdzonego) | `zbuduj.sh` w. 198–220 | odmowa przy brudnym drzewie, plikach nieśledzonych, commicie spoza gałęzi zdalnych; `--podglad` | konieczne przy budowie z drzewa wspólnego | **przechodzi w innej postaci**: artefakt do rejestru wyłącznie z commita `main` repozytorium wewnętrznego aplikacji; `--podglad` zostaje tylko lokalnie (`podglad=tak` w manifeście, rejestr odmawia) |
| Odcisk źródeł | `zbuduj.sh` w. 111–126 | suma treści źródeł na starcie i przed kopiowaniem | chronił przed zmianą drzewa wspólnego w trakcie kontroli jakości | **wygasa** w drzewie roboczym gałęzi kroku (nikt inny w nim nie pisze); zostaje w trybie lokalnym |
| Kontrola jakości | `zbuduj.sh` (20 kroków, tabela `README.md` w. 125–149) | dryf `node_modules`, gitleaks, `uv lock --check`, osv-scanner (tylko `backend/uv.lock`), ruff, vulture, pytest (xdist, testmon), tsc/vitest, testy klientów, zapadka komentarzy, programy narzędzi, budowa, prerender, LanguageTool, klienci natywni | szeroka, ale z lukami z audytu 06 | **przechodzi** jako wspólna kontrola jakości z profilami (rozdział „Wspólna kontrola jakości”) |
| Blokada przebiegu testów | blokada przebiegu w `zbuduj.sh` w. 63–77 | jeden przebieg testów naraz (zakleszczenia atrapy CLI) | potrzebna na wspólnym serwerze | **przechodzi** jako osobne drzewo robocze i środowisko kontroli jakości na gałąź kroku (rozdział „Równoległość”) |
| Klienci natywni | `klienci.sh`, `README.md` w. 338–383 | rozszerzenie zawsze, pulpit z Authenticode (decyzja o certyfikacie Authenticode), Android z kluczem (decyzja o kluczu Android); `pobieranie/MANIFEST.json` | dobry wzorzec „bez podpisu — pominięty z powodem” | **przechodzi** jako rodzaj artefaktu `client` (rozdział „Klienci natywni i rozszerzenie — miejsce w potoku”) |
| Promocja | `wypchnij.sh` w. 336–412 | podgląd nigdzie, język witryny, `origin/main` (tylko przodek), obserwacja (`NEXUS_MIN_OBSERWACJA_MIN:-0`), porównanie Caddy, indeksy schematu, przełączenie, dym, cofnięcie automatyczne, powiadomienie, tag `wydanie-<znacznik>` | brak kontroli PR i CI, obserwacja wyłączona | **przechodzi poprawiona** jako `nexus-wydania promuj` (rozdział „Budowa główna” i rozdział „Tabela błędów, kroków i kryteriów” z `plan-wykonawczy-platforma.md`) |
| Przedsionek | `przedsionek-zaloz.sh` | własna baza, dane, kolekcja Qdrant, baza Valkey, profil Claude; odmowa przy zasobie produkcji | izolacja niepełna (audyt: to samo konto, superużytkownik) — naprawa należy do `platforma` | **nie przechodzi do potoku**: zakładanie zasobów środowiska to `platforma`; potok tylko przestawia wersję i uruchamia próby |
| Sprzątanie | `sprzataj.sh` | zostawia 5 najnowszych i wskazane dowiązaniami; `--wykonaj` przez `sudo … rm` do kosza | działa | **przechodzi**: rejestr chroni wersje wskazane przez dowolny kanał i dowolny `components.lock.json` z okna cofnięcia; usunięcie wersji root wykonuje nakładka `platforma` `danaco-nexus-rejestr-usun` (przez kosz) |
| CI | przepływ GitHub Actions `ci.yml` | runnery GitHub `ubuntu-24.04`, Python **3.13** (w. 93), shellcheck 4 wzorców (w. 54), `gitleaks detect` (w. 48), pytest `-n auto` na wspólnej bazie PostgreSQL → stale czerwony | błędy audytu 06 | **zastępuje go** kontrola jakości na serwerze (`repozytorium/wydania/budowa/kontrola-kroku.sh`) |
| Sygnał „main tylko przez PR” | przepływ GitHub Actions `main-z-pr.yml` | `gh api …/commits/<sha>/pulls`, czerwony przebieg bez scalonego PR | sygnał, nie blokada (konto bez ochrony gałęzi, decyzja o koncie GitHub bez ochrony gałęzi) | **wygasa**: aplikacje nie mają PR; pochodzenie commita z `main` repozytorium wewnętrznego sprawdza przyjęcie do rejestru (rozdział „Rejestr produkcji wewnętrznej, kanały i środowiska”) |
| Drugi układ: witryna | `danaco-nexus-pl/wydania/uklad.sh`, układ witryny Nexusa 1.0 (`zrodla-z-nexus-1-0.md`) | ten sam wzorzec dowiązań, wersja z 7-znakowym skrótem, raporty axe/pa11y/Lighthouse w `kontrola/<znacznik>` | dwa kody tego samego wzorca | **scalony**: witryna (`nexus-website`) używa tego samego `nexus_wydania` |

#### 2.2.2 Ocena

- Wzorzec jest dojrzały i sprawdzony na produkcji: niezmienne wersje, `rename(2)`, manifest SHA-256, utwardzenie root, pięć poprzednich, cofnięcie w sekundach. Przenosi się w całości, zmienia się tylko jednostka: zamiast jednej aplikacji — **składnik** w rejestrze i **ekosystem** jako zestaw wersji składników.
- Słabości wynikają z tego, że kontrola jakości biegnie na drzewie wspólnym serwera, a CI na runnerach GitHub bez narzędzi serwera: dwie różne kontrole jakości (różny Python, inny zakres shellcheck, osv tylko w jednej), testmon skracający wydanie do 2 testów, brak powiązania promocji z PR i CI. Nowy potok ma **jedną** kontrolę jakości uruchamianą na serwerze danaco-nexus (te same programy co produkcja), a przejście na produkcję zależy od sprawdzenia pochodzenia z `main` i kontroli jakości po stronie serwera.
- Logika jest dziś w Bashu (3454 wiersze skryptów). W `repozytorium/wydania` część wspólna powstaje jako pakiet Pythona 3.12 `nexus_wydania` z testami pytest (logika dowiązań, list poprzednich, blokad, manifestów, rejestru), a Bash zostaje tylko w cienkich nakładkach poleceń. Uzasadnienie: 16 aplikacji korzysta z tej samej logiki, a jej błędy (np. blokada) wymagają testów jednostkowych, które w Bashu były atrapami.

### 2.3 Repozytoria (`architektura-nexus.md` rozstrzygnięcia 28 i 29)

#### 2.3.1 Aplikacje i miejsce kodu składników

Ekosystem ma 26 **składników** (`architektura-nexus.md`, rozdział „Identyfikatory składników”) i 16 **aplikacji** (rozstrzygnięcie „Wydanie całej aplikacji”). Każda aplikacja ma repozytorium wewnętrzne `nexus-<aplikacja>/kod` bez zdalnego; składniki będące częściami albo modułami aplikacji leżą w jej repozytorium. Jedynym repozytorium GitHub jest `DanacoGroup/danaco-nexus-2.0` (`/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/`): stan `main` każdej aplikacji trafia do `repozytorium/<element>/` przez git subtree, a `platforma/`, `umowy/`, `wydania/`, `testy-e2e/` i `dokumentacja/` leżą w nim bezpośrednio. Dawne repozytoria `DanacoGroup/nexus-<id>` są zarchiwizowane. Jednostką wydania jest aplikacja: wpisy części w `repozytorium/wydania/config/repositories.toml` służą kontroli jakości, wydawalny jest tylko wpis o identyfikatorze aplikacji. Składnik `migracja` nie ma własnego miejsca (decyzja „Repozytoriów jest 25 (`nexus-home` + 24), nie 26”).

| Nr | Składnik (id) | Miejsce kodu | Grupa | Rodzaj artefaktu | Profil kontroli jakości | Źródło |
|---|---|---|---|---|---|---|
| 1 | `home` | `nexus-home/kod/panel-konta` | fundament | `ecosystem` + `service` + `web` + `package` (`@nexus/preferences-client`) | python, node, e2e, free | nowe |
| 2 | `tozsamosc` | `nexus-home/kod/konta` | fundament | `service` + `package` (`nexus-identity-client`, `@nexus/identity-client`) | python, node, free | wydzielenie z `danaco-nexus` |
| 3 | `platforma` | `repozytorium/platforma` (potok i szablon: `repozytorium/wydania`; kontrakty: `repozytorium/umowy`) | fundament | `tool` (potok, migracje, szablony usług) + `service` (operator, `doctor`) + `package` (`nexus-api-contracts`, `@nexus/api-contracts` — krok „Kontrakty wspólne w nexus-platform/contracts”) | python, node, shell, free | wydzielenie `deploy/` z `danaco-nexus` |
| 4 | `platnosci` | `nexus-home/kod/plany-i-platnosci` | fundament | `service` + `web` + `package` (`nexus-entitlements`, `@nexus/entitlements`, `nexus-billing-client`, `@nexus/billing-client`) | python, node, free | wydzielenie z `danaco-nexus` |
| 5 | `design` | `nexus-design/kod` | fundament | `package` (npm `@nexus/design-*`) + `web` (zasoby statyczne `/zasoby/design/<wersja>/`, dokumentacja) | node, web, free | scalenie trzech systemów |
| 6 | `witryna` | `nexus-home/kod/strona` | fundament | `web` (statyczny) | node, static | `danaco-nexus-pl` |
| 7 | `migracja` | — (migracje w `repozytorium/platforma`) | fundament | część artefaktu `nexus-platform` | python | — |
| 8 | `mail` | `nexus-mail/kod` | Free | `service` + `web` + `client` | node, rust | 6 repozytoriów `nexus-mail-*` |
| 9 | `one` | `nexus-one/kod` | Free | `client` + `service` (Sync, serwer aktualizacji) | go, node, chromium | `nexus-one-1` |
| 10 | `cloud` | `nexus-cloud/kod` | Free | `service` + `web` | python, php | wydzielenie z `danaco-nexus` |
| 11 | `photos` | `nexus-photos/kod` | Free | `service` + `web` | wg architektury aplikacji | nowe |
| 12 | `calendar` | `nexus-calendar/kod` | Free | `service` + `web` | wg architektury aplikacji | Nexus Mail F8 + `danaco-nexus` |
| 13 | `contacts` | `nexus-contacts/kod` | Free | `service` + `web` | wg architektury aplikacji | Nexus Mail F8 |
| 14 | `password` | `nexus-password/kod` | Free | `service` + `web` | wg architektury aplikacji | nowe |
| 15 | `wallet` | `nexus-wallet/kod` | Free | `web` | wg architektury aplikacji | nowe |
| 16 | `chat` | `nexus-chat/kod` | Free | `service` + `web` | wg architektury aplikacji | nowe |
| 17 | `search` | `nexus-search/kod` | Free | `service` + `web` | wg architektury aplikacji | nowe |
| 18 | `agent-nexus` | `nexus-ai/kod/packages/agent` | Premium | `service` | python | wydzielenie z `danaco-nexus` |
| 19 | `ai` | `nexus-ai/kod` | Premium | `service` + `web` + `client` | python, node | wydzielenie z `danaco-nexus` |
| 20 | `memory` | `nexus-ai/kod/packages/memory` | Premium | `service` | python | wydzielenie + nowe |
| 21 | `workspace` | `nexus-ai/kod/packages/workspace` | Premium | `service` + `web` | python, node | wydzielenie |
| 22 | `builder` | `nexus-ai/kod/packages/builder` | Premium | `service` + `web` | python, node | wydzielenie |
| 23 | `studio` | `nexus-ai/kod/packages/studio` | Premium | `service` + `web` | python, node | wydzielenie |
| 24 | `video` | `nexus-ai/kod/packages/video` | Premium | `service` + `web` | python, node | wydzielenie |
| 25 | `audio` | `nexus-ai/kod/packages/audio` | Premium | `service` + `web` | python, node | wydzielenie |
| 26 | `agents` | `nexus-ai/kod/packages/agents` | Premium | `service` + `web` | python, node | wydzielenie |

Profil `free` (kontrola „Zależności Free bez AI”, rozdział „Lista „Free bez AI” — jeden plik”) dostają automatycznie wszystkie wpisy z polem `layer` ≠ `premium` w `repozytorium/wydania/config/repositories.toml` — 16 składników fundamentu i aplikacji Free (wiersze 1–6 i 8–17); 9 składników usług Premium (wiersze 18–26) ma `layer = "premium"`. Rodzaj `package` mają dziś składniki 1–5 oraz pakiety Premium (`@nexus/agent-embed`, `@nexus/agent-conversation`, `@nexus/sse-client` z modułu `agent` — `architektura-agent-nexus.md`, rozdział „Pakiety klienckie `clients/js`”). Profil `free` obejmuje także `repozytorium/platforma`.

Repozytoria wygaszane (archiwizacja na GitHubie po przeniesieniu ostatniego składnika; kroki w planach składników i migracja z Nexusa 1.0 – poza planem 2.0): `danaco-nexus` (po rozpadzie), `nexus-mail-accounts`, `nexus-mail-copilot` (lokalne, bez zdalnego). Repozytorium przejściowe w `components.lock.json`: `danaco-nexus` jako składnik `danaco-nexus` z flagą `transitional: true`, dopóki usługi nie są wydzielone (rozdział „`components.lock.json`”).

Witryna: kod przenosi się do `nexus-home/kod/strona` (krok „Porządek repozytorium” planu `plan-wykonawczy-witryna.md`); repozytorium `danaco-nexus-witryna` i kod witryny 1.0 (`zrodla-z-nexus-1-0.md`) zostają tylko do odczytu, bez zmiany nazwy.

#### 2.3.2 GitHub i scalanie zmian

GitHub służy wyłącznie jako zdalne repozytorium `DanacoGroup/danaco-nexus-2.0` (`architektura-nexus.md`, rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”): bez przepływów GitHub Actions i runnerów GitHuba; ochrona gałęzi nie jest warunkiem wydania. Konto `DanacoGroup` zostaje kontem użytkownika na obecnym planie właściciela (decyzja „Konto GitHub `DanacoGroup`”).

| Zmiana | Gdzie powstaje | Jak trafia do `main` |
|---|---|---|
| kod aplikacji | gałąź kroku w `nexus-<aplikacja>/kod` (drzewo robocze `materialy/budowa/drzewa/<krok>`) | `repozytorium/wydania/budowa/scal-krok.sh`: zielona kontrola jakości `kontrola-kroku.sh` każdej części z pola `parts` w `kod/nexus-release.toml` → scalenie lokalne do `main` (bez PR i bez GitHuba) → `wyslij-element.sh` (git subtree do `repozytorium/<element>/` i wypchnięcie `main`) |
| `platforma/`, `umowy/`, `wydania/`, `testy-e2e/`, `dokumentacja/` | gałąź w `repozytorium/` | PR w `DanacoGroup/danaco-nexus-2.0` |

Regułę „wydanie tylko z `main` po zielonej kontroli jakości” egzekwuje serwer: przyjęcie artefaktu (rozdział „Rejestr produkcji wewnętrznej, kanały i środowiska”) odmawia commitu spoza `main` repozytorium wewnętrznego aplikacji (`git merge-base --is-ancestor`), przesyłki z `source.pull_request` ≠ `null` i raportu kontroli jakości z budowy lokalnej.

### 2.4 Szablon repozytorium i kontrola jakości na serwerze

#### 2.4.1 Szablon (`repozytorium/wydania/repository-template/`)

Szablon repozytorium to **szkielet techniczny** budowany od zera dla Nexusa: układ katalogów z załącznika „Układ repozytorium i struktura kodu (model Vercel / Turborepo)” w `architektura-nexus.md`, konfiguracja narzędzi (lint, typy, testy, Turborepo, `uv`) i pliki zasad. Nie zawiera kodu interfejsu ani gotowych motywów — interfejsy powstają z komponentów `nexus-design` — ani przepływów GitHub Actions. Polecenie `nexus-wydania repozytorium zaloz <id>` zakłada repozytorium lokalnie (bez GitHuba), wypełnia je szkieletem i rejestruje w `repozytorium/wydania/config/repositories.toml`. Polecenie `nexus-wydania repozytorium sprawdz` porównuje pliki zarządzane szablonem z wersją szablonu i zgłasza dryf (kontrola jakości); `repozytorium sprawdz --napraw` dogrywa pliki do repozytoriów założonych wcześniej i usuwa przepływy GitHub Actions dawnego szkieletu.

| Plik w repozytorium składowym | Rola | Zarządzany szablonem |
|---|---|---|
| `nexus-release.toml` | deklaracja składnika: id, rodzaj, profile kontroli jakości, polecenia budowy, ścieżki w artefakcie, próby dymne, kontrakty, migracje, ścieżki dostępności | nie (treść składnika), schemat sprawdzany |
| `openapi/openapi.json` i `contracts/` | `openapi/openapi.json` (OpenAPI 3.1, generowany z kodu), `contracts/zdarzenia/<type>.v<data_version>.json` (JSON Schema 2020-12), `contracts/oczekiwania/*.json` (czego składnik oczekuje od innych) | nie |
| `migrations/` | migracje baz z nagłówkiem fazy (`expand`, `contract`, `data`) | nie |
| `.gitleaks.toml`, `osv-scanner.toml`, `.semgrepignore` | wyjątki skanerów; każdy wyjątek osv z `ignoreUntil` i `reason` | nie (schemat sprawdzany) |
| `.python-version` / `.nvmrc` | wersja interpretera równa `nexus-platform/wersje-narzedzi.toml`: `.python-version` = `3.12`, `.nvmrc` = `26.8.2` (rozdział „`nexus-platform/wersje-narzedzi.toml` — wersje wiążące”, `architektura-nexus.md`, załącznik „Wersje narzędzi”) | tak |
| `requires-python` w `pyproject.toml`, `engines.node` w `package.json` | `requires-python = "==3.12.*"` (`architektura-nexus.md`, załącznik „Wersje narzędzi”), `"engines": { "node": ">=26 <27" }` | tak (pole wypełniane i sprawdzane przez `repozytorium sprawdz`) |
| `.npmrc`, sekcje `[[tool.uv.index]]` i `[tool.uv.sources]` w `pyproject.toml` | źródło pakietów wewnętrznych `@nexus/*` i `nexus-*` wyłącznie z rejestru pakietów `architektura-nexus.md`, załącznik „Rejestr pakietów”: `.npmrc` = jeden wiersz `@nexus:registry=http://127.0.0.1:4873/`; indeks `nexus` = `http://127.0.0.1:4874/simple/`, `explicit = true` (rozdział „Pakiety npm i Python (rodzaj artefaktu `package`)”) | tak |
| `app.manifest.json` | wpis rejestru aplikacji (`architektura-nexus.md`, załącznik „Rejestr aplikacji”) — repozytoria z interfejsem | nie (schemat sprawdzany) |
| `extensions/premium.json` / `extensions.json` | punkty rozszerzeń (aplikacje Free i Nexus Home) / działania Premium (usługi Premium) — `architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium” | nie (schemat sprawdzany) |
| `README.md` | opis repozytorium (zlecenie: opis katalogu to `README.md`) | szkielet |
| układ katalogów | `apps/`, `packages/`, `openapi/`, `contracts/`, `migrations/`, `config/`, `tests/`, `tools/`, `deploy/`, `docs/` (`architektura-nexus.md`, załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”) | tak (kontrola katalogów niedozwolonych) |
| `package.json`, `pnpm-workspace.yaml`, `turbo.json`, obszar roboczy `uv` w `pyproject.toml` | zadania `build`, `lint`, `typecheck`, `test` z pamięcią wyników Turborepo; obszar roboczy obejmuje `apps/*` i `packages/*` | tak (szkielet), treść zadań składnika |
| `.quality-check.toml` | konfiguracja szybkiej kontroli jakości serwera (`danaco-quality-check`, rozdział „Trzy poziomy kontroli (decyzja właściciela 04.10.2026)”): progi `coverage_min = 100`, `mutation_score_min = 80`, korzenie źródeł `apps/*`, `packages/*` | tak |
| `lefthook.yml` | `pre-commit`: `danaco-quality-check` (tryb szybki); `pre-push`: `danaco-quality-check --quality` | tak |
| reguły rozmiaru kodu | konfiguracja ruff (`C901`, `PLR0915`), ESLint (`max-lines`, `max-lines-per-function`, `complexity`, `react/no-multi-comp`), `import-linter` / `eslint-plugin-boundaries` (załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”) | tak |

Przykład `nexus-release.toml` (składnik usługowy):

```toml
id = "identity"
component = "tozsamosc"
layer = "foundation"          # foundation | free | premium; premium wyłącza profil free
kinds = ["service", "package"]
profiles = ["python", "node", "shell", "free"]

[build]
command = "uv build --wheel"
include = ["backend/", "migrations/", "contracts/", "uv.lock"]
python_venv = true            # .venv wersji z blokady z --require-hashes (wzorzec zbuduj.sh)

[smoke]                       # pola manifestu: smoke.ready, smoke.login, smoke.public_probes
ready = "/health/ready?rodzaj=lekka"    # port HTTP usługi (+0), 127.0.0.1, bez tokenu (rozdział „Kontrakt gotowości i kontrole `doctor`”)
login = true                  # logowanie kontem testowym środowiska obowiązkowe
public_probes = ["/.well-known/openid-configuration", "/.well-known/jwks.json"]   # przez Caddy, oczekiwane 200

[[packages]]                  # rodzaj package (rozdział „Pakiety npm i Python (rodzaj artefaktu `package`)”)
ecosystem = "python"
path = "packages/nexus-identity-client"
name = "nexus-identity-client"
smoke_import = "nexus_identity_client"

[[packages]]
ecosystem = "npm"
path = "packages/identity-client-ts"
name = "@nexus/identity-client"
smoke_import = "@nexus/identity-client"
consumers_smoke = ["nexus-home"]   # repozytorium, którego budowa idzie na kandydacie w przedsionku pakietu

[contracts]
provides = { "identity.oidc" = "1.4.0", "identity.api" = "1.2.0", "events.identity" = "1.1.0" }
requires = { "billing.entitlements" = ">=1.0.0,<2.0.0" }

[accessibility]               # tylko składniki z rodzajem "web"
paths = []

[tests]
full_run_paths = ["migrations/", "uv.lock", "pyproject.toml"]
```

#### 2.4.2 Uruchamianie kontroli jakości

Kontrola jakości biegnie na serwerze danaco-nexus, na tych samych programach co produkcja (`/danaco-nexus/danaco-programs`):

| Kiedy | Polecenie | Wynik |
|---|---|---|
| gałąź kroku przed scaleniem | `repozytorium/wydania/budowa/kontrola-kroku.sh <katalog części> <krok>` → `nexus-wydania kontrola` narzędziem z `main` `repozytorium/wydania` | `materialy/budowa/dzienniki/<krok>/gate.txt` i `gate.json`; kod 0 = zielona |
| scalenie kroku | `repozytorium/wydania/budowa/scal-krok.sh <element> <krok>`: kontrola jakości każdej części z `parts`, scalenie lokalne, git subtree, wypchnięcie `DanacoGroup/danaco-nexus-2.0` | nowy commit `main` repozytorium wewnętrznego; czerwona kontrola jakości = brak scalenia |
| wydanie aplikacji | `nexus-wydania artefakt zbuduj` z commita `main` po zielonej kontroli jakości wszystkich części (`architektura-nexus.md`, rozstrzygnięcie „Wydanie całej aplikacji”, punkt 2) | przesyłka `<repozytorium>--<wersja>` w skrzynce przyjęć (2.6.2) |

#### 2.4.3 Izolacja kontroli jakości i budowy

Kontrola jakości nie ma dostępu do środowisk uruchomieniowych, sekretów ani zapisu do rejestru; wymagania kont potoku (`nexus-ci` — kontrola jakości, `nexus-wydania` — budowa i podpis artefaktu, `nexus-build` — budowa Chromium) podaje rozdział „Sekrety potoku i środowisk, uprawnienia kont potoku”, a konta i reguły `nftables` — część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”. Runnery GitHuba i jednostki `danaco-nexus-runner@` nie powstają (decyzja właściciela 06.10.2026: kroki „Runnery własne GitHuba” i „Jednostki runnerów jednorazowych z limitami” usunięte z planu).

#### 2.4.4 Równoległość

Każda gałąź kroku ma własne drzewo robocze (`materialy/budowa/drzewa/<krok>`) i własne środowisko kontroli jakości (`$TMPDIR/venv-<krok>`), więc kontrole jakości kroków biegną równolegle. Zasoby dzielone przez testy (np. zakresy systemd terminala, `WSPOLNE_ZASOBY` w `backend/tests/conftest.py`) zostają w gestii testów repozytorium.

### 2.5 Wspólna kontrola jakości

Kontrola jakości (poziom trzeci z rozdziału „Trzy poziomy kontroli (decyzja właściciela 04.10.2026)”) to polecenie `nexus-wydania kontrola --profil <profile z nexus-release.toml>` uruchamiane na serwerze przez `repozytorium/wydania/budowa/kontrola-kroku.sh`. Każda kontrola zapisuje wynik do `raport-kontroli.json` (nazwa, narzędzie, wersja narzędzia, wynik, liczby, czas). Ten sam raport trafia do manifestu artefaktu (`gate`). Lokalnie (stanowisko dewelopera) to samo polecenie z `--lokalnie` (bez wymogu czystego klonu, wynik oznaczony `podglad=tak`).

#### 2.5.0 Trzy poziomy kontroli (decyzja właściciela 04.10.2026)

Zasada: kod sprawdza się na bieżąco małymi krokami, żeby błędy nie narastały. Duża kontrola jakości (kontrole 1–33) nie jest pętlą pracy — uruchamia się raz na gałąź kroku przed scaleniem i raz na commit `main`.

| Poziom | Kiedy | Co | Limit czasu | Narzędzie |
|---|---|---|---|---|
| 1. Pętla zmiany | po każdej małej zmianie (jedna funkcja, komponent albo moduł; zwykle ≤ 50 zmienionych linii) | lint i typy zmienionych plików, testy dotknięte zmianą (mapa importów, graf modułów vite, pakiety Go/Rust), wyniki niezmienionych testów z pamięci | **≤ 5 s** | `danaco-quality-check` (program serwera `/danaco-nexus/danaco-programs/bin/danaco-quality-check`, tryb szybki) albo `danaco-quality-check --watch` |
| 2. Commit etapu | przy każdym commicie etapu (≤ 150 zmienionych linii kodu poza testami) | poziom 1 + **wszystkie testy jednostkowe repozytorium** (`danaco-quality-check --full`; program serwera wykonuje ok. 2000 testów w ok. 4 s, więc pełny zestaw mieści się w limicie i wyłapuje błędy, których mapa importów nie widzi — pliki danych, importy dynamiczne) + pokrycie zmienionych linii 100 %, testy mutacyjne zmienionych linii ≥ 80 %, wykrywanie testów-wydmuszek, rozmiar plików i funkcji (załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”) | **≤ 5 s** | `danaco-quality-check --full` i `danaco-quality-check --quality` (hook `pre-commit` z `lefthook.yml`) |
| 3. Gałąź kroku i `main` | raz na gałąź kroku przed scaleniem (krok albo jego część ≤ 400 zmienionych linii kodu) i raz na commit `main` | wszystkie kontrole z rozdziału „Lista kontroli”, pełne testy na `push` | jak w rozdziale „Lista kontroli” | `nexus-wydania kontrola` przez `repozytorium/wydania/budowa/kontrola-kroku.sh` |

Reguły pracy:
- Przekroczenie 5 s na poziomie 1 albo 2 oznacza za dużą zmianę albo wolny test: zmianę dzieli się na mniejsze, a test wolniejszy niż 0,5 s przenosi do `tests/integration/` (poziom 3); limitu nie podnosi się w konfiguracji.
- Limity 150 i 400 linii dotyczą wielkości zmiany, nie czasu testów: mała zmiana daje czytelny commit, zmianę do przejrzenia w kilka minut i łatwe cofnięcie, gdy coś się zepsuje.
- Na poziomie 1 i 2 nie uruchamia się E2E, skanów bezpieczeństwa, Lighthouse ani budowy artefaktu — należą do poziomu 3.
- Commit wolno zrobić tylko przy zielonym poziomie 2; czerwony wynik naprawia się przed następną zmianą.
- Zmianę kroku większą niż 400 zmienionych linii kodu (bez testów, plików generowanych i blokad) kontrola jakości odrzuca (kontrola 32); krok dłuższy dzieli się na kilka części scalanych osobno.

#### 2.5.1 Lista kontroli

| Nr | Kontrola | Narzędzie i wywołanie | Próg (przerywa przy) | Profil | gałąź kroku | `main` |
|---|---|---|---|---|---|---|
| 1 | Wersja interpretera i narzędzi | `python --version`, `node --version`, `uv --version`, `pnpm --version` wobec `nexus-platform/wersje-narzedzi.toml` (rozdział „`nexus-platform/wersje-narzedzi.toml` — wersje wiążące” = `architektura-nexus.md`, załącznik „Wersje narzędzi”: Python `3.12.14` — `deploy/instalacja.sh:93`; Node `26.8.2`; `uv` `0.12.13`; `pnpm` `12.4.2`); `.python-version` = `3.12`, `.nvmrc` = `26.8.2`, `requires-python` = `==3.12.*` (dokładnie ten napis), `engines.node` = `>=26 <27` | jakakolwiek różnica wersji interpretera na serwerze wobec pliku; `.python-version` ≠ `3.12`; `requires-python` ≠ `==3.12.*`; `.nvmrc` ≠ `26.8.2`; `engines.node` ≠ `>=26 <27` | python, node | tak | tak |
| 2 | Pliki szablonu | `nexus-wydania repozytorium sprawdz` | dryf pliku zarządzanego szablonem | wszystkie | tak | tak |
| 3 | Sekrety w historii | `gitleaks git --no-banner --redact` (8.30.1, cała historia), wyjątki `.gitleaks.toml` tylko dla reguły `generic-api-key` | ≥ 1 znalezisko | wszystkie | tak | tak |
| 4 | Blokady zależności aktualne | `uv lock --check`; `npm ci --no-audit --no-fund`; `pnpm install --frozen-lockfile`; `go mod verify`; `cargo metadata --locked` | niezgodność blokady | wg profilu | tak | tak |
| 5 | Podatności zależności | `osv-scanner scan source` z `-L` dla **każdego** śledzonego pliku blokady: `git ls-files '*uv.lock' '*package-lock.json' '*pnpm-lock.yaml' '*go.sum' '*Cargo.lock'` | ≥ 1 podatność spoza `osv-scanner.toml`; wyjątek bez `ignoreUntil` albo po terminie; liczba `-L` ≠ liczba blokad | wszystkie | tak | tak |
| 6 | Zależności Free bez AI | `nexus-wydania kontrola free-bez-ai` — **jedna lista**: `nexus-platform/contracts/free-bez-ai.json` (rozdział „Lista „Free bez AI” — jeden plik”; ta sama, którą wskazują `architektura-nexus.md`, rozdział „Reguła „Free bez AI””, i `architektura-platnosci.md`, część „Model uprawnień Free/Premium”, rozdział „Punkty rozszerzeń Premium w aplikacjach Free”; plik `forbidden-free-deps.txt` z `architektura-agent-nexus.md`, rozdział „Pakiety klienckie `clients/js`”, nie powstaje — jego wpisy są w tej liście); sprawdzane wszystkie pakiety (także przechodnie) ze wszystkich blokad repozytorium, adresy i porty usług warstwy 3 w plikach konfiguracji i `*.env.example`; wersja listy przypięta w raporcie kontroli jakości | ≥ 1 trafienie pakietu, wzorca nazwy, hosta albo portu z listy | free (wszystkie repozytoria z `layer` ≠ `premium`) | tak | tak |
| 7 | Analiza statyczna bezpieczeństwa | `semgrep scan --config p/ci --config p/owasp-top-ten` + język, `--severity ERROR --metrics off --error` (wzorzec: przepływ `security.yml` z `nexus-one-1`) | ≥ 1 wynik ERROR | wszystkie | tak | tak |
| 8 | Lint Pythona | `ruff check .` | ≥ 1 zgłoszenie | python | tak | tak |
| 9 | Typy Pythona | `mypy --strict` w nowych repozytoriach; w repozytoriach wydzielonych z `danaco-nexus` zapadka: liczba błędów `mypy` ≤ zapisanej w `kontrola/mypy.prog` | błąd (nowe) / wzrost liczby (wydzielone) | python | tak | tak |
| 10 | Martwy kod Pythona | `vulture <pakiet> vulture_wyjatki.py --min-confidence 80` | ≥ 1 zgłoszenie | python | tak | tak |
| 11 | Lint i typy TS | `eslint .` (0 błędów), `tsc --noEmit` | ≥ 1 błąd | node | tak | tak |
| 12 | Go | `gofmt -l .` puste, `go vet ./...` | wyjście niepuste / kod ≠ 0 | go | tak | tak |
| 13 | Rust | `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` (wzorzec: przepływ `ci.yml` z `nexus-mail`) | kod ≠ 0 | rust | tak | tak |
| 14 | Skrypty powłoki | `git ls-files -z '*.sh' \| xargs -0 shellcheck -x` oraz pliki śledzone bez rozszerzenia z linią `#!` wskazującą `sh`/`bash` (wykrywane `git ls-files` + odczyt pierwszego wiersza) | ≥ 1 zgłoszenie; skrypt z `#!…sh` spoza listy | wszystkie | tak | tak |
| 15 | Przepływy GitHub Actions | `actionlint`, `zizmor --persona pedantic` na plikach przepływów GitHub Actions, jeżeli repozytorium je zawiera (szkielet ich nie ma — GitHub służy wyłącznie jako zdalne repozytorium); bez plików — zielona | ≥ 1 zgłoszenie | wszystkie | tak | tak |
| 16 | Testy jednostkowe i integracyjne | pytest (`-n <rdzenie−8>`, `--dist loadgroup`, osobna baza PostgreSQL na proces xdist), vitest, `node --test`, `go test ./...`, `cargo test` | ≥ 1 niezaliczony; przekroczenie limitu czasu (`LIMIT_TESTOW_S`, domyślnie 900 s) | wg profilu | tak (z testmon — rozdział „Testmon — warunki”) | tak (**zawsze pełny**) |
| 17 | Liczba testów | `kontrola-liczby-testow.py` uogólniony: zaliczone + niezaliczone + pominięte + xfail/xpass + błędy = zebrane − odznaczone jawnie (`nexus-release.toml [tests] deselect`) | jakakolwiek różnica | wg profilu | tylko przebieg pełny | tak |
| 18 | Pokrycie | `pytest --cov` / `vitest --coverage` / `go test -cover`; zapadka wobec wersji z kanału `wewnetrzna` | spadek > 0,5 pkt proc. | wg profilu | tak | tak |
| 19 | Schematy kontraktów | walidacja `openapi/openapi.json` (OpenAPI 3.1) i `contracts/zdarzenia/<type>.v<data_version>.json`; zgodność wsteczna wobec wersji `wewnetrzna`: `oasdiff breaking` (do zainstalowania jako program serwera, krok „Wspólna kontrola jakości”) | zmiana łamiąca bez podniesienia wersji głównej kontraktu | service | tak | tak |
| 20 | Migracje wstecznie zgodne | migracje `expand` tylko dodające (nowa tabela; kolumna z `DEFAULT` albo bez `NOT NULL`; indeks `CONCURRENTLY`) — uogólnienie `backend/tests/test_schemat_dodajacy.py`; test N−1: testy integracyjne wersji z kanału `wewnetrzna` na schemacie po migracjach kandydata | migracja `expand` niedodająca; niezaliczony test N−1 | service z bazą | tak | tak |
| 21 | Dostępność | Playwright + `axe` na ścieżkach z `[accessibility] paths`; `pa11y-ci --standard WCAG2AA` | ≥ 1 naruszenie `serious`/`critical` (axe); ≥ 1 błąd (pa11y) | web | tak | tak |
| 22 | Lighthouse | `lhci autorun` na tych samych ścieżkach (emulacja mobilna) | witryna: każda kategoria < 1,00 (stan dziś 100/100); aplikacje: wydajność < 0,85, dostępność < 0,95, dobre praktyki < 0,95, SEO < 0,90 (tylko strony publiczne) | web | tak | tak |
| 23 | Język tekstów publicznych | LanguageTool (`deploy/seo/languagetool_witryny.py`, usługa `127.0.0.1:13010`) | ≥ 1 błąd; usługa niedostępna na `main` = błąd (wynik musi być `sprawdzony`) | web | ostrzeżenie | tak |
| 24 | Budowa | polecenie `[build] command` | kod ≠ 0; zmiana pliku śledzonego przez budowę (`git status --porcelain` niepusty — wzorzec z łatki audytu o wydaniu tylko ze stanu zatwierdzonego) | wszystkie | tak | tak |
| 25 | Skan artefaktu | `trivy fs --scanners vuln,secret,misconfig --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1` na rozpakowanym artefakcie (wzorzec Trivy z przepływu `release.yml` w `nexus-mail`) | ≥ 1 wynik | wszystkie | nie | tak |
| 26 | SBOM | `syft dir:<artefakt> -o cyclonedx-json` | brak pliku albo 0 komponentów przy niepustej blokadzie | wszystkie | nie | tak |
| 27 | Sprzątanie | pułapka `EXIT` usuwa katalogi tymczasowe kontroli jakości (`nexus-gate-*`) i kończy procesy testów w tle (łatka audytu w. 5958) | pozostałość katalogu tymczasowego kontroli jakości po przebiegu (kontrola w kroku końcowym) | wszystkie | tak | tak |
| 28 | Źródło pakietów wewnętrznych (`architektura-nexus.md`, załącznik „Rejestr pakietów”, część „Kontrola jakości”) | profil `node`: `.npmrc` zawiera wiersz `@nexus:registry=http://127.0.0.1:4873/`; `pnpm-lock.yaml` i `package-lock.json` bez `registry.npmjs.org/@nexus` (w `package-lock.json` każdy `@nexus/*` ma `resolved` z prefiksem `http://127.0.0.1:4873/`); `integrity` każdego `@nexus/*` w blokadzie = `integrity` tej wersji w `rejestr/pakiety/wydane.jsonl` (rozdział „Pakiety npm i Python (rodzaj artefaktu `package`)”). Profil `python`: `pyproject.toml` ma `[[tool.uv.index]] name = "nexus"`, `url = "http://127.0.0.1:4874/simple/"`, `explicit = true` i `[tool.uv.sources]` z `index = "nexus"` dla każdego `nexus-*` z indeksu; w `uv.lock` każdy taki pakiet ma `source = { registry = "http://127.0.0.1:4874/simple/" }` i sumę = `wydane.jsonl` | pakiet wewnętrzny z innego źródła albo z inną sumą (ochrona przed podstawieniem nazwy z publicznego rejestru); na `main` także wersja nieobecna w `wydane.jsonl` (kandydat, który nie przeszedł promocji); na gałęzi kroku kandydat = ostrzeżenie | python, node | tak | tak |
| 29 | Niezmienność wersji pakietu | dla każdego `[[packages]]`: zbudowany `.tgz` porównany z `npm view <nazwa>@<wersja> dist.integrity --registry http://127.0.0.1:4873/`, koło `.whl` — z sumą `#sha256=` w `http://127.0.0.1:4874/simple/<nazwa>/` (`nexus-wydania pakiet sprawdz-wersje`) | ten sam numer wersji z inną sumą treści (zmiana bez podniesienia wersji); wersja niższa niż najwyższa opublikowana w tej samej gałęzi głównej | package | tak | tak |
| 30 | Schematy rejestru aplikacji i rozszerzeń | walidacja `app.manifest.json`, `extensions/premium.json`, `extensions.json` schematami z przypiętej wersji `nexus-platform/contracts/` (`rejestr-aplikacji.schema.json`, `premium-extensions.schema.json`, `rozszerzenia.schema.json`); `extensions.json` dozwolony wyłącznie przy `layer = "premium"`, `extensions/premium.json` wyłącznie przy `layer` ≠ `premium` | błąd schematu; plik w repozytorium niewłaściwej warstwy | web, service | tak | tak |
| 31 | Wzór środowiska | każda zmienna czytana przez kod (manifest `srodowisko.json` w artefakcie, rozdział „Kontrakt gotowości i kontrole `doctor`”, kontrola „wzór środowiska”) ma wpis w `*.env.example` repozytorium (audyt 06, błąd 35) | zmienna bez wpisu | service | tak | tak |
| 32 | Układ i rozmiar kodu | `nexus-wydania repozytorium sprawdz` (katalogi niedozwolone, załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”), `nexus-wydania repozytorium rozmiar` (pliki ≤ 400 linii, testy ≤ 600, pliki zbiorcze ≤ 150), reguły ruff `C901`/`PLR0915` i ESLint `max-lines-per-function`/`complexity`/`react/no-multi-comp`, granice warstw (`import-linter`, `eslint-plugin-boundaries`); rozmiar zmiany kroku ≤ 400 zmienionych linii kodu | ≥ 1 przekroczenie | wszystkie | tak | tak |
| 33 | Działa i wygląda (rozstrzygnięcie wiążące 22) | Playwright na podglądzie PR (`pr-<n>.<id>.przedsionek…`, rozdział „Podgląd PR, przechowywanie wersji i lista wdrożeń”) przechodzi przez każdy ekran z `screens/screens.json` aplikacji: logowanie kontem testowym, otwarcie ekranu, główne działania ekranu (kliknięcia i formularze opisane w `screens.json`), stany: pusty, ładowanie, błąd, pełny; zrzuty 360 i 1280 px w motywie jasnym i ciemnym porównane ze wzorcem (`pixelmatch`, próg 0,5% różnych pikseli; zmiana zamierzona = nowy wzorzec w tym samym kroku); w konsoli przeglądarki 0 błędów; 0 odpowiedzi 5xx i 0 nieoczekiwanych 4xx; 0 tekstów zastępczych i kluczy tłumaczeń widocznych na ekranie (`lorem`, `TODO`, `undefined`, `null`, `[object Object]`, klucz `app.*`); brak przewijania w poziomie na 360 px; elementy dotykowe ≥ 44 px; zrzuty dołączane do PR jako artefakt | ≥ 1 ekran niezgodny ze wzorcem, błąd konsoli, 5xx, tekst zastępczy albo przewijanie w poziomie | web | tak | tak |

#### 2.5.2 Testmon — warunki

Audyt 06 (w. 3973) pokazał wydanie po 2 testach z 2598. Ustalenie:

| Przebieg | Testmon | Warunek pełnego przebiegu |
|---|---|---|
| gałąź kroku | dozwolony (`pytest-testmon`, baza `.testmondata` w pamięci podręcznej kontroli jakości na repozytorium) | pełny (`--testmon-noselect`), gdy: zmiana w ścieżkach `[tests] full_run_paths` (zawsze `deploy/`, `migrations/`, pliki blokad i `pyproject.toml`) od ostatniej wersji kanału `wewnetrzna`; brak commita tej wersji w historii; ostatni pełny zielony przebieg starszy niż `NEXUS_KONTROLA_PELNA_CO_H` (24 h) — warunki z audytu |
| `main` (wydanie) | **zakazany** | zawsze pełny + kontrola liczby testów; artefakt bez kontroli 17 nie przechodzi przyjęcia |

Uzasadnienie: cel właściciela „wydanie w około minutę” (`deploy/wydania/README.md` w. 225) dotyczy pętli gałęzi kroku; wydanie trafiające do produkcji wewnętrznej ma pełny przebieg (dziś ok. 115 s przy `-n 24`, `README.md` w. 233).

#### 2.5.3 `nexus-platform/wersje-narzedzi.toml` — wersje wiążące

Jeden plik wersji (dziś `repozytorium/wydania/config/tool-versions.toml`) dla wszystkich repozytoriów, kontroli jakości (kontrola 1), szablonu (`.python-version`, `.nvmrc`) i środowisk uruchomieniowych `platforma`. Zmiana pliku = PR w `DanacoGroup/danaco-nexus-2.0` + aktualizacja szablonu w repozytoriach wewnętrznych aplikacji (`nexus-wydania repozytorium aktualizuj-szablon`, kroki scalane lokalnie).

```toml
schema = 1

[python]
version = "3.12.14"          # .python-version w każdym repozytorium; produkcja: deploy/instalacja.sh:93 (cpython-3.12.14)
requires_python = "==3.12.*" # napis wpisywany do pyproject.toml przez szablon (`architektura-nexus.md`, załącznik „Wersje narzędzi”); dotyczy także nexus-billing (`architektura-platnosci.md`, część „Płatności, kredyty i rozliczenia”) i nexus-platform/migracje (migracja z Nexusa 1.0 — poza planem 2.0)
program = "/danaco-nexus/danaco-programs/kod/python/uv/wersje"   # źródło interpretera dla uv na serwerze

[node]
version = "26.8.2"           # .nvmrc w każdym repozytorium (`architektura-nexus.md`, załącznik „Wersje narzędzi”); wiążąca dla wszystkich frontów i pakietów npm
engines = ">=26 <27"         # package.json "engines.node"
program = "/danaco-nexus/danaco-programs/bin/node"

[narzedzia]
uv = "0.12.13"
pnpm = "12.4.2"              # menedżer wszystkich nowych repozytoriów JS/TS (pnpm-lock.yaml); npm z package-lock.json tylko w repozytoriach przenoszonych do kroku migracji w ich planie (`architektura-nexus.md`, załącznik „Wersje narzędzi”)
postgresql = "18"            # klaster testowy CI 5435 tej samej wersji co produkcja 5436 (rozdział „Usługi wspólne (w posiadaniu `platforma`)”)
```

Zapis wersji jest jeden w trzech miejscach: `wersje-narzedzi.toml` (`version`, `requires_python`), szablon (`.python-version` = `3.12`, `pyproject.toml` `requires-python = "==3.12.*"`, `.nvmrc` = `26.8.2`) i kontrola 1 (porównanie napisów, nie zakresów). Zakres w rodzaju `>=3.12,<3.13` nie jest dopuszczony: pozwalałby `uv` rozwiązać blokadę dla 3.12.0, a kontrola porównuje napisy z `architektura-nexus.md`, załącznik „Wersje narzędzi”.

Wersje obowiązujące wszystkie repozytoria:

| Narzędzie | Wersja | Uzasadnienie (fakt) |
|---|---|---|
| Python (także `nexus-billing` i `nexus-platform/migracje`) | **3.12** (`requires-python = "==3.12.*"`, `.python-version` = `3.12`, `uv.lock` dla 3.12; interpreter 3.12.14) | produkcja działa na 3.12.14 (`deploy/instalacja.sh:93`); audyt 06 (w. 5835) wymaga tej samej wersji w CI i na produkcji; kod przenoszony z `backend/nexus` jest dziś uruchamiany na 3.12; `migrations/` należy do repozytorium `nexus-platform` z jedną blokadą |
| Node | **26.8.2** (`.nvmrc`; `engines.node ">=26 <27"`; `architektura-nexus.md`, załącznik „Wersje narzędzi”) | `node` serwera to 26.8.2, CI Nexus AI i produkcyjne fronty Nexus AI budowane są na 26; deklaracje `>=24` (`nexus-design-system`, `nexus-mail`, witryna) są spełnione przez 26; gałąź 26 przechodzi w LTS w październiku 2026. Nexus Mail przechodzi z 24 na 26 w planie `mail`; do tego czasu jego repozytorium ma w kontroli jakości wyjątek `node.major = "24"` w `nexus-release.toml` z terminem (kontrola 1 traktuje wyjątek bez terminu jak błąd) |

#### 2.5.4 Lista „Free bez AI” — jeden plik

Plik `nexus-platform/contracts/free-bez-ai.json` jest jedynym źródłem dla: kontroli jakości 6 (zależności i konfiguracja), budowy głównej (kontrola, że żaden składnik warstw innych niż 3 nie ma w manifeście `consumes` pakietu z listy), scenariusza E2E „Free bez AI” (hosty i trasy warstwy 3 — krok „Przypadki „Free bez AI” dla scenariusza E2E przedsionka ekosystemu”) oraz kontroli `doctor` `platforma` (porty warstwy 3). Treść ustalają `architektura-nexus.md` (reguła, rozdział „Bezpieczeństwo i RODO w skrócie”) i `architektura-platnosci.md`, część „Model uprawnień Free/Premium” (przypadki); potok ją wykonuje. Nazwa `forbidden-free-deps.txt` nie jest używana; `architektura-agent-nexus.md`, rozdział „Pakiety klienckie `clients/js`”, wskazuje ten plik.

```json
{
  "schema": "https://danaco-nexus.pl/schematy/free-bez-ai/1.json",
  "version": 1,
  "applies_to": { "layer_not": "premium" },
  "packages": {
    "python": [
      "anthropic", "openai", "google-generativeai", "google-genai", "mistralai", "cohere",
      "ollama", "litellm", "langchain", "langchain-*", "llama-index", "llama-index-*",
      "fastembed", "qdrant-client", "claude-agent-sdk"
    ],
    "npm": [
      "@anthropic-ai/*", "openai", "@google/genai", "@google/generative-ai", "@mistralai/*",
      "cohere-ai", "ollama", "langchain", "@langchain/*", "llamaindex", "@qdrant/*",
      "@nexus/agent-*", "@nexus/sse-client"
    ],
    "derived": "packages published from repositories with layer = premium (read from rejestr/pakiety/wydane.jsonl)"
  },
  "layer3": {
    "hosts": ["agent", "ai", "memory", "workspace", "builder", "studio", "video", "audio", "agents"],
    "path_prefixes": ["/api/agent/v1", "/api/ai/v1", "/api/memory/v1", "/api/workspace/v1", "/api/builder/v1", "/api/studio/v1", "/api/video/v1", "/api/audio/v1", "/api/agents/v1", "/premium/"],
    "ports": { "from_component_registry": "nexus-platform/uslugi/skladniki.json", "components": ["agent-nexus", "ai", "memory", "workspace", "builder", "studio", "video", "audio", "agents"] }
  },
  "exceptions": []
}
```

| Pole | Znaczenie | Kto zmienia |
|---|---|---|
| `packages.python`, `packages.npm` | nazwy i wzorce (`*`) pakietów zakazanych w repozytoriach z `layer` ≠ `premium`; sprawdzane wszystkie wpisy blokad (zależności przechodnie) | PR w `DanacoGroup/danaco-nexus-2.0` (`repozytorium/umowy`) z przeglądem właściciela; regułę utrzymuje `architektura-nexus.md`, rozdział „Reguła „Free bez AI”” |
| `packages.derived` | pakiety opublikowane z repozytoriów warstwy 3 są zakazane automatycznie — lista nie wymaga dopisywania nowych pakietów Premium | potok (z `rejestr/pakiety/wydane.jsonl`, pole `layer`) |
| `layer3.hosts`, `path_prefixes` | adresy warstwy 3 w obu wariantach adresów z tematu „System projektowy i nawigacja między aplikacjami” (`architektura-nexus.md`, rozdział „Adresy”); zakazane w konfiguracji i `*.env.example` repozytoriów Free; lista żądań w E2E | `architektura-nexus.md`, rozdział „Adresy”, i temat „System projektowy i nawigacja między aplikacjami” |
| `layer3.ports` | porty z rejestru składników `platforma` (`9200 + 10·n`, n = 17–25) | wyliczane |
| `exceptions` | wyjątek: `{ "repository", "package", "reason", "until" }`; bez `until` albo po terminie = błąd | właściciel |

### 2.6 Artefakt i produkcja wewnętrzna

#### 2.6.1 Wersja

Wersja składnika: `<RRRRMMDD>-<GGMMSS>-<commit 8 znaków>` w UTC (`architektura-nexus.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”; wzorzec: wersje płaskie monolitu 1.0, `zrodla-z-nexus-1-0.md`, np. `20261003-113837-1166b63a`). Czas = czas zakończenia kontroli jakości na `main`. Witryna przechodzi z 7 na 8 znaków skrótu. Wersja klientów natywnych dla sklepów i Omahy: `1.<wersja główna kontraktu>.<liczba commitów main>` (wzorzec `klienci.sh`: `1.0.<git rev-list --count>`), zapisywana w manifeście obok wersji składnika.

#### 2.6.2 Format artefaktu

Artefakt ma dwie postaci: **przesyłkę** (to, co potok składa w skrzynce przyjęć) i **wersję** (to, co po przyjęciu leży w rejestrze — jedynym miejscu artefaktów, `architektura-nexus.md`, załącznik „Konwencja środowisk”, i rozdział „Układ katalogów docelowy”).

Przesyłka w skrzynce przyjęć (zapis i przeniesienie wg rozdziału „Potok i runnery: konta, jednostki, rejestr, klaster testowy”):

```
/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/incoming/work/<repozytorium>--<wersja>/     potok zapisuje pliki (umask 0007)
/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/incoming/ready/<repozytorium>--<wersja>/      ten sam katalog po rename(2) — widzi go jednostka ścieżki (część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”)
  artefakt.tar.zst          archiwum plików składnika (tar --sort=name --mtime=@<czas commita> --owner=0 --group=0, zstd -19)
  pakiety/                  *.tgz (pnpm pack / npm pack) i *.whl (uv build) pakietów z [[packages]] — tylko rodzaj package
  manifest.json             opis wersji (niżej)
  sbom.cdx.json             SBOM CycloneDX (syft) — archiwum i pakiety
  raport-kontroli.json      raport kontroli jakości
  SHA256SUMS                sumy wszystkich plików przesyłki
```

Wersja po przyjęciu (`<id>` = identyfikator aplikacji w kodzie, np. `identity`, `platform`, `website`):

```
/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/versions/<wersja>/
  pliki/                    rozpakowane archiwum (root, katalogi 555, pliki 444/555); na ten katalog wskazuje
                            aplikacja/srodowiska/<srodowisko>/<id>/biezaca i z niego startują jednostki składnika
  manifest.json             opis wersji
  manifest.json.bundle      podpis manifestu (cosign sign-blob --bundle), nadany przy przyjęciu
  sbom.cdx.json
  raport-kontroli.json
  MANIFEST.sha256           suma każdego pliku w pliki/ (wzorzec Z52; suma tego pliku = files_manifest_sha256)
  kontrola/                 raporty kontroli składnika dołączone do wersji (np. witryna: lhci, axe,
                            porownanie/mapa-pokrycia.csv — `architektura-witryna.md`, rozdział „Porównanie treści 1:1 i akceptacja właściciela (krok obowiązkowy)”)
  SHA256SUMS                sumy plików metadanych (wszystko poza pliki/)
```

Metadane leżą obok `pliki/`, a nie wewnątrz: usługa widzi tylko drzewo `pliki/`, a podpis i manifest nie trafiają do katalogu roboczego jednostki. Archiwum przesyłki nie jest przechowywane po przyjęciu (integralność zapewniają `MANIFEST.sha256` i podpisany `manifest.json`, który zawiera jego sumę). Pakiety `.tgz` i `.whl` trafiają do rejestru pakietów (rozdział „Pakiety npm i Python (rodzaj artefaktu `package`)”).

Manifest (`manifest.json`, klucze po angielsku — plik czytany przez kod wielu repozytoriów; schemat `nexus-release-manifest/1.json` z `additionalProperties: false`):

```json
{
  "schema": "https://danaco-nexus.pl/schematy/nexus-release-manifest/1.json",
  "component": "identity",
  "repository": "nexus-home",
  "layer": "foundation",
  "version": "20261118-142233-9c0d11aa",
  "client_version": null,
  "commit": "9c0d11aa5e3f7c2b8d41a0e6f1c2d3e4f5a6b7c8",
  "kinds": ["service", "package"],
  "built_at": "2026-11-18T14:22:33Z",
  "source": {
    "ref": "refs/heads/main",
    "pull_request": null,
    "preview": false
  },
  "artifact": { "file": "artefakt.tar.zst", "sha256": "4f1c…e09a", "size": 48211234 },
  "files_manifest_sha256": "a8d2…77c1",
  "sbom": { "file": "sbom.cdx.json", "sha256": "0b9e…12fd", "components": 214 },
  "runtime": { "python": "3.12.14", "node": null },
  "gate": {
    "report_sha256": "77aa…0c31",
    "tests": { "collected": 612, "deselected": 0, "executed": 612, "failed": 0, "full_run": true },
    "osv": { "lockfiles": 1, "findings": 0, "ignored": [] },
    "trivy": { "high": 0, "critical": 0 },
    "gitleaks": { "findings": 0 }
  },
  "contracts": {
    "provides": { "identity.oidc": "1.4.0", "identity.api": "1.2.0", "events.identity": "1.1.0" },
    "requires": { "billing.entitlements": ">=1.0.0,<2.0.0" }
  },
  "migrations": [
    { "database": "nexus_identity", "id": "0012_mfa_totp", "phase": "expand", "sha256": "c3d1…99e0" }
  ],
  "rollback_floor": "20261101-090000-11aa22bb",
  "smoke": {
    "health": "/health/ready?rodzaj=lekka",
    "login": true,
    "probes": ["/.well-known/openid-configuration", "/.well-known/jwks.json"],
    "legacy_health": null
  },
  "web": null,
  "inputs": {},
  "content_only": null,
  "packages": [
    { "ecosystem": "python", "name": "nexus-identity-client", "version": "1.2.0",
      "file": "pakiety/nexus_identity_client-1.2.0-py3-none-any.whl", "sha256": "5d1e…a0b2" },
    { "ecosystem": "npm", "name": "@nexus/identity-client", "version": "1.2.0",
      "file": "pakiety/nexus-identity-client-1.2.0.tgz", "integrity": "sha512-Qm9…==" }
  ],
  "consumes": [
    { "ecosystem": "python", "name": "nexus-api-contracts", "version": "1.0.3", "sha256": "9c4f…1e7d" },
    { "ecosystem": "python", "name": "nexus-entitlements", "version": "1.1.0", "sha256": "e1a0…77b3" }
  ],
  "registry_files": { "app_manifest": null, "extension_points": null, "extensions": null }
}
```

Przykład pól `web`, `inputs`, `content_only` dla witryny (`architektura-witryna.md`, rozdział „Kontrakt artefaktu”):

```json
{
  "web": {
    "accessibility_paths": ["/", "/cennik", "/aplikacje/mail", "/premium"]
  },
  "inputs": {
    "cennik": { "component": "billing", "version": "20261117-091502-5e7d3b21", "sha256": "aa01…3f9c" },
    "rejestr-aplikacji": { "ecosystem_version": "20261119-180210-a81d77b0", "sha256": "41d2…c0aa" }
  },
  "content_only": false
}
```

| Pole | Znaczenie | Kontrola przy przyjęciu |
|---|---|---|
| `component`, `repository` | id składnika i element aplikacji z `repozytorium/wydania/config/repositories.toml` | para musi istnieć w rejestrze repozytoriów |
| `version`, `commit` | wersja wg 2.6.1; pełny SHA | 8 znaków `version` = prefiks `commit` |
| `source.pull_request` | zawsze `null` — aplikacje nie mają PR (repozytorium wewnętrzne) | `null`; `source.ref == "refs/heads/main"`, a `commit` należy do `main` w `<element>/kod` (`git merge-base --is-ancestor`); raport kontroli jakości z `main`, nie z budowy lokalnej |
| `source.preview` | budowa lokalna | `true` = odmowa |
| `artifact.sha256`, `files_manifest_sha256` | suma archiwum i suma listy plików (`sha256sum` każdego pliku, wzorzec `MANIFEST.sha256` Z52) | przeliczone przez przyjęcie |
| `gate` | skrót raportu kontroli jakości | `tests.full_run == true`, `executed == collected − deselected`, `failed == 0`, liczba blokad `osv.lockfiles` = liczba blokad w archiwum |
| `contracts` | wersje kontraktów udostępnianych i zakresy wymaganych (SemVer) | składnia; zgodność sprawdza budowa główna |
| `migrations` | migracje wnoszone przez wersję z fazą | `contract` wymaga `rollback_floor` |
| `rollback_floor` | najstarsza wersja składnika, do której wolno cofnąć po tej wersji (po migracji `contract` — wersja, która działa na nowym schemacie) | wersja istnieje w rejestrze |
| `layer` | `foundation` / `free` / `premium` — z `repozytorium/wydania/config/repositories.toml` | zgodne z rejestrem repozytoriów; `premium` nie może mieć `extension_points`, inne warstwy nie mogą mieć `extensions` |
| `smoke.ready` | ścieżka gotowości na porcie HTTP usługi `+0` (`/health/ready`, tylko `127.0.0.1`, **bez tokenu**); potok woła ją bezpośrednio na porcie HTTP podanym przez `nexus-platform uslugi port <id> --srodowisko <s>` (część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Styk z potokiem (część „Potok repozytoriów i wydań, budowa główna”)”), bez nagłówków proxy | dla rodzaju `service` napis zaczyna się od `/health/ready` |
| `smoke.login` | logowanie kontem testowym środowiska | `true` dla składników z interfejsem logowania |
| `smoke.public_probes` | ścieżki publiczne sprawdzane przez Caddy (oczekiwane 200) | ścieżki względne, bez hosta |
| `smoke.legacy_health` | tylko składnik przejściowy `danaco-nexus`: `/api/health` (dzisiejszy `dym.sh`) | `null` dla nowych składników |
| `web.accessibility_paths` | ścieżki skanów dostępności i Lighthouse (kontrole 21–22) | tylko rodzaj `web` |
| `inputs` | wersje i sumy danych wejściowych budowy (witryna: `cennik` z artefaktu `billing`, `rejestr-aplikacji`) | podstawa warunku `website-cennik-zgodny` w budowie głównej (2.7.3 krok 1) |
| `content_only` | wersja różni się od wersji `website` w kanale `ekosystem/kanaly/produkcja` wyłącznie plikami stron z eksportu treści (`architektura-witryna.md`, rozdział „Kontrakt artefaktu”) | wartość informacyjna; promocja publiczna liczy ją ponownie z `MANIFEST.sha256` wobec wersji w kanale `produkcja` w chwili promocji (2.7.6) |
| `packages` | pakiety rodzaju `package` z sumami (`sha256` koła, `integrity` npm SHA-512) | każdy plik w przesyłce, suma zgodna, kontrola 29 |
| `consumes` | pakiety wewnętrzne użyte przez składnik (z blokad; wersje dokładne i sumy) | każdy wpis istnieje w `rejestr/pakiety/wydane.jsonl` z tą sumą i `withdrawn == false` (pakiet przeszedł promocję, rozdział „Pakiety npm i Python (rodzaj artefaktu `package`)”) |
| `registry_files` | ścieżki w `pliki/` do `app.manifest.json`, `extensions/premium.json`, `extensions.json` albo `null` | pliki zgodne ze schematami (kontrola 30) |

Manifest z polem spoza schematu 1 jest odrzucany przy przyjęciu. Konfiguracja serwera Caddy **nie** jest częścią artefaktu składnika: jedynym źródłem tras Caddy jest rejestr składników (`nexus-platform/uslugi/skladniki.json`), renderowany poleceniem `nexus-platform caddy renderuj` (część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Caddy: jedno źródło konfiguracji”; rozdział „Składanie ekosystemu”, krok 6).

#### 2.6.3 Rejestr produkcji wewnętrznej, kanały i środowiska

**Wybór miejsca rejestru:**

| Kryterium | Katalog na serwerze (`/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania`) | GitHub Packages / OCI (`ghcr.io`) |
|---|---|---|
| Rozmiar | bez limitu poza dyskiem `/danaco` | 500 MB łącznie dla prywatnych pakietów na planie bezpłatnym; jedno wydanie Nexus AI z nagraniami marki ma ok. 652 MB `dist` (`README.md` w. 253–256) |
| Uruchamianie | produkcja działa na systemd z katalogów wersji (`WorkingDirectory` w `pliki/`); katalog jest gotowy do użycia | trzeba ściągnąć i rozpakować obraz na serwerze — dodatkowy krok i zależność od sieci przy cofnięciu |
| Cofnięcie | przestawienie dowiązania (sekundy) | jak wyżej + pobranie |
| Współdzielenie plików między wersjami | dowiązania twarde do poprzedniej wersji (`rsync --link-dest`; nagrania 589 MB współdzielone) | warstwy OCI, ale bez współdzielenia z katalogiem roboczym usług |
| Poufność | dane zostają na serwerze właściciela | kod i SBOM u zewnętrznego dostawcy (dopuszczalne, ale bez korzyści) |
| Istniejące narzędzia | manifest Z52, utwardzenie root, kontrola cykliczna integralności, `sprzataj.sh` | Nexus Mail ma przepływ GHCR + cosign, ale dla obrazów Docker, których produkcja Nexusa nie używa |
| Dostępność przy awarii GitHuba | promocja i cofnięcie działają | promocja stoi |

**Wybór: katalog na serwerze.** GitHub jest wyłącznie zdalnym repozytorium (`DanacoGroup/danaco-nexus-2.0`), bez CI; rejestrem prawdy o wersjach jest serwer. Obrazy OCI nie są potrzebne, bo usługi nie działają w kontenerach (jednostki systemd `danaco-nexus-*`).

**Jedno miejsce wersji, kanały i dowiązania środowisk (`architektura-nexus.md` załącznik „Konwencja środowisk”, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Układ katalogów docelowy”).** Artefakty wyłącznie w `rejestr/skladniki/<id>/wersje/<wersja>/pliki/`, historia wersji i cofnięcie w kanałach rejestru (`*-poprzednie/1…5`), środowisko ma wyłącznie dowiązanie `biezaca`. Katalog `aplikacja/wersje/` obsługuje tylko monolit do przeniesienia monolitu (poza planem 2.0).

| Co | Jedyne miejsce | Kto pisze | Kto czyta |
|---|---|---|---|
| Wersje składników (niezmienne) | `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/versions/<wersja>/` (`pliki/` + metadane 2.6.2) | `nexus-wydania przyjmij` (konto `nexus-potok`); utwardzenie i `rename(2)` `<wersja>.tmp` → `<wersja>` przez `sudo -n /usr/local/sbin/danaco-nexus-rejestr-utrwal` (rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) | jednostki `platforma` (przez `biezaca`), potok, kontrola jakości (grupa `nexus-rejestr-odczyt`), kontrola integralności |
| Kanał przedsionka repozytorium | `rejestr/skladniki/<id>/kanaly/przedsionek` → `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/versions/<wersja>`; `kanaly/przedsionek-poprzednie/1…5` | potok (`nexus-wydania przedsionek`) | `uslugi przelacz --srodowisko przedsionek` (sprawdza, że kanał wskazuje wersję), `doctor` |
| Kanał produkcji wewnętrznej | `rejestr/skladniki/<id>/kanaly/wewnetrzna`, `kanaly/wewnetrzna-poprzednie/1…5` | potok (`nexus-wydania promuj`, `wewnetrzna cofnij`) | budowa główna, kontrola jakości (testy N−1, `oasdiff`), witryna (`cennik.json` z `billing` — `architektura-witryna.md`, rozdział „Rola `cennik.json`”) |
| Blokada kanałów składnika | `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/locks/przedsionek/<id>.blokada` (kanały `przedsionek` i `wewnetrzna` składnika) | potok | potok |
| Wersje ekosystemu | `rejestr/ekosystem/wersje/<wersja ekosystemu>/` (zamek, rejestry, migawki Caddy, raporty — 2.7.3 krok 7) | `nexus-wydania przyjmij` (+ `danaco-nexus-rejestr-utrwal`) | potok, `uslugi przelacz --zamek`, `caddy wdroz` |
| Kanały ekosystemu | `rejestr/ekosystem/kanaly/test` (przedsionek ekosystemu), `kanaly/produkcja` (produkcja publiczna), `kanaly/{test,produkcja}-poprzednie/1…5` | potok (`ekosystem test`, `promuj`, `cofnij`) | panel operatora (`kanaly/produkcja/components.lock.json`), `nexus-home` i powłoka (`kanaly/<kanał>/registry/`), witryna (`kanaly/test/registry/apps.preview.json` — `architektura-witryna.md`, rozdział „Rola `cennik.json`”), `doctor` |
| Blokady kanałów ekosystemu | `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/locks/test.blokada`, `…/blokady/produkcja.blokada` | potok | potok, `doctor` (rozdz. niżej) |
| Dowiązanie środowiska | `/danaco-nexus/danaco-projects/danaco-nexus-2.0/nexus-<id>/<srodowisko>/aplikacja` → `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/versions/<wersja>/files` | **wyłącznie** `nexus-platform uslugi przelacz` (rozdział „Kto przestawia dowiązanie środowiska”), wołane przez potok przez `sudo -n` z konta `nexus-potok` | jednostki `platforma` |
| Pakiety | Verdaccio `danaco-nexus-npm` (magazyn `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/rejestry/npm/`), indeks PEP 503 `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/rejestry/python/simple/`, wykaz `rejestr/pakiety/wydane.jsonl` (rozdział „Pakiety npm i Python (rodzaj artefaktu `package`)”) | potok (publikacja w przyjęciu, promocja w `promuj`) | kontrola jakości i deweloperzy przez `127.0.0.1:4873` i `127.0.0.1:4874` |
| Akceptacje witryny | `rejestr/skladniki/website/akceptacje/<wersja>.json` (`architektura-witryna.md`, rozdział „Blokada promocji publicznej bez akceptacji”) | `nexus-wydania akceptacja website` (konto `admin`) | potok (2.7.6) |
| Dzienniki | `rejestr/dziennik/zdarzenia.jsonl` (`chattr +a`), `rejestr/dziennik/operacje.jsonl` | potok | panel operatora, szyna zdarzeń tematu „Wspólne dane i synchronizacja” |
| Klucz publiczny podpisu | `rejestr/klucze/rejestr.pub` | root | wszyscy |
| Pliki robocze potoku | `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/runs/<id>/<wersja>/obserwacja.json`, `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/runs/ekosystem/<wersja>/` | potok | potok |

**Środowiska uruchomieniowe** — identyfikatory i nazwy wg `architektura-nexus.md`, załącznika „Konwencja środowisk” (rozstrzygnięcie „Środowiska”); katalog nadrzędny `aplikacja/srodowiska/` wg części „Usługi serwera, środowiska, izolacja, panel operatora”, rozdziału „Układ katalogów docelowy”:

| Środowisko | `--srodowisko` | Dowiązanie | Jednostki (`target`) | Konto | Baza | Porty | Host | Skąd wersja |
|---|---|---|---|---|---|---|---|---|
| produkcja publiczna | `produkcja` | `aplikacja/srodowiska/produkcja/<id>/biezaca` | `danaco-nexus-<id>[-<rola>]` (`danaco-nexus-<id>.target`) | `nexus-<id>` | `nexus_<id>` (klaster 5436) | `9200 + 10·n` | `danaco-nexus.pl` / `<id>.danaco-nexus.pl` (wariant adresów z tematu „System projektowy i nawigacja między aplikacjami”) | wpis `<id>` w zamku `rejestr/ekosystem/kanaly/produkcja` |
| przedsionek ekosystemu | `test` | `aplikacja/srodowiska/test/<id>/biezaca` | `…-test` (`danaco-nexus-<id>-test.target`) | `nexus-<id>-test` | `nexus_<id>_test` (klaster 5434) | `9207 + 10·n` | `test.danaco-nexus.pl` / `<id>.test.danaco-nexus.pl` (wariant adresów z tematu „System projektowy i nawigacja między aplikacjami”) | wpis `<id>` w zamku `rejestr/ekosystem/kanaly/test` |
| przedsionek repozytorium | `przedsionek` | `aplikacja/srodowiska/przedsionek/<id>/biezaca` | `…-przedsionek` (`danaco-nexus-<id>-przedsionek.target`) | `nexus-<id>-przedsionek` | `nexus_<id>_przedsionek` (klaster 5434) | `9205 + 10·n` | `<id>.przedsionek.danaco-nexus.pl` | `rejestr/skladniki/<id>/kanaly/przedsionek` |

Potok nie składa nazw jednostek, kont, baz ani portów — dostaje je od poleceń części „Usługi serwera, środowiska, izolacja, panel operatora” (`uslugi port`, `uslugi przelacz`, `uslugi migruj`), które czytają rejestr składników `nexus-platform/uslugi/skladniki.json`. W kodzie potoku z konwencji środowisk występują wyłącznie trzy identyfikatory `--srodowisko` i nazwy kanałów; katalog nadrzędny środowisk jest parametrem (`NEXUS_SRODOWISKA_DIR`, domyślnie `/danaco-nexus/danaco-projects/danaco-nexus-2.0/nexus-<id>/<przedsionek|produkcja>`). Katalog `srodowiska/` jest osobny, bo `aplikacja/produkcja/` i `aplikacja/przedsionek/` należą do monolitu do jego wygaszenia (poza planem 2.0).

**Kto przestawia dowiązanie** (podział z rozdziału „Kto przestawia dowiązanie środowiska”, przyjęty bez zmian):

| Krok | Kto | Polecenie | Kryterium |
|---|---|---|---|
| 1. Wybór wersji dla środowiska | potok | `nexus-wydania przedsionek`, `ekosystem test`, `ekosystem promuj`, `ekosystem cofnij` | blokada kanału wzięta (`flock`, limit `NEXUS_PROMOCJA_CZEKAJ_S` = 900 s) |
| 2. Kanał przedsionka repozytorium (przed przełączeniem) | potok | `kanaly/przedsionek` → `<wersja>` (poprzednia do `przedsionek-poprzednie/1`) | `uslugi przelacz --srodowisko przedsionek` sprawdza, że kanał wskazuje `<wersja>` |
| 3. Migracje `expand` | `platforma` (wołane przez potok) | `sudo -n nexus-platform uslugi migruj <id> --srodowisko <s> --wersja <w> --faza expand` | kod 0 |
| 4. Przestawienie dowiązania, render i instalacja jednostek, restart `target`, `doctor --skladnik` | `platforma` (wołane przez potok) | `sudo -n nexus-platform uslugi przelacz <id> --srodowisko <s> --wersja <w> [--zamek /danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/ecosystem/<we>/components.lock.json]` | kod 0; `readlink -f aplikacja/srodowiska/<s>/<id>/biezaca` = `…/wersje/<w>/pliki` |
| 5. Serwer Caddy | `platforma` (wołane przez potok) | przedsionek repozytorium: render bloku hosta `<id>.przedsionek.` w ramach `uslugi przelacz` (rozdział „Caddy: jedno źródło konfiguracji”); przedsionek ekosystemu i produkcja: `sudo -n nexus-platform caddy wdroz --z /danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/ecosystem/<we>/caddy/<s>/` | kod 0 |
| 6. Test dymny i obserwacja | potok | `nexus_wydania.dym`, `obserwacja` | 2.6.4, 2.7.5 |
| 7. Kanał ekosystemu (po przełączeniu wszystkich składników) | potok | `rejestr/ekosystem/kanaly/<kanał>` → `<we>` (poprzednia do `<kanał>-poprzednie/1`) | po krokach 3–6 zielonych |
| 8. Cofnięcie | potok decyduje, `platforma` wykonuje | krok 4 z wersją poprzednią (z kanału `*-poprzednie/N` albo zamka poprzedniego) | jak krok 4 |
| 9. Pilnowanie zgodności | `platforma` | kontrola `doctor` „dowiązania zgodne z kanałami” | przy zajętej blokadzie kanału kontrola zgłasza „w toku”, nie błąd |

Kanały rejestru przestawia wyłącznie potok, dowiązania środowisk wyłącznie `uslugi przelacz`. Przy porażce kroku 4 w przedsionku repozytorium potok przywraca `kanaly/przedsionek` na wersję sprzed kroku 2, więc kanał i środowisko nie rozjeżdżają się.

Klucz prywatny podpisu leży w `/etc/danaco/secrets/danaco-nexus-2.0/pipeline/secrets/` (0600, `nexus-potok`; rozdział „Sekrety: miejsca i rotacja”), nigdy w rejestrze ani w kontroli jakości.

**Przyjęcie do rejestru** (`nexus-wydania przyjmij --wszystkie`, uruchamiane przez `danaco-nexus-rejestr-przyjecie.service` po pojawieniu się katalogu w `przyjecia/gotowe/` — rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”):

1. Kontrola manifestu wg tabeli 2.6.2 (w tym commit na `main` repozytorium wewnętrznego aplikacji, `source.pull_request == null` i zielona kontrola jakości; schemat 1 bez pól dodatkowych).
2. Przeliczenie sum, rozpakowanie do `rejestr/skladniki/<id>/wersje/<wersja>.tmp/pliki/`, zapis metadanych obok `pliki/`, zapis `MANIFEST.sha256` i porównanie jego sumy z `files_manifest_sha256`.
3. Dla `python_venv`: `.venv` w `pliki/` z blokady z `--require-hashes` + `zgodnosc-blokady.py` (wzorzec `zbuduj.sh`).
4. Podpis: `cosign sign-blob --key /etc/danaco/secrets/danaco-nexus-2.0/pipeline/secrets/release-signing.key --bundle manifest.json.bundle manifest.json`; weryfikacja przy każdym przestawieniu: `cosign verify-blob --key /danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/keys/release-signing.pub --bundle … manifest.json` oraz `sha256sum -c MANIFEST.sha256` (w `pliki/`).
5. `sudo -n /usr/local/sbin/danaco-nexus-rejestr-utrwal <id> <wersja>`: dowiązania twarde do plików poprzedniej wersji składnika o tej samej sumie (`rsync --link-dest` wykonywany przez nakładkę jako root — konto `nexus-potok` nie może tworzyć dowiązań twardych do plików root przy `fs.protected_hardlinks=1`; nakładka z części „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”), `chown -R root:root`, `chmod -R a-w`, `rename(2)` `<wersja>.tmp` → `<wersja>`.
6. Pakiety z `packages` (po utrwaleniu, żeby nie opublikować pakietu wersji odrzuconej): kontrola 29 ponownie po stronie serwera, publikacja do rejestru pakietów (rozdział „Pakiety npm i Python (rodzaj artefaktu `package`)”).
7. Zdarzenie `platform.release.accepted` (`component`, `version`, `commit`, `pull_request`, `artifact_sha256` — `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu”) w `dziennik/zdarzenia.jsonl`, wpis `przyjecie` w `operacje.jsonl`, usunięcie katalogu z `przyjecia/gotowe/`. Odmowa = zdarzenie `platform.release.rejected` (`component`, `run_id`, `reason`), wpis `odmowa` w `operacje.jsonl` i e-mail (alias `root`); katalog przesyłki przeniesiony do kosza.

Podpis potwierdza „przyjęte do rejestru po sprawdzeniu pochodzenia z `main`, kontroli jakości i sum”, a nie tożsamość budującego; klucz nie jest dostępny dla kontroli jakości.

#### 2.6.4 Przedsionek repozytorium

| Element | Ustalenie |
|---|---|
| Adres (`architektura-nexus.md`, załącznik „Konwencja środowisk”; `architektura-witryna.md`: `website.przedsionek.danaco-nexus.pl`) | `https://<id aplikacji>.przedsionek.danaco-nexus.pl` (np. `identity.przedsionek.danaco-nexus.pl`); rekord wieloznaczny `*.przedsionek.danaco-nexus.pl` A/AAAA i certyfikat na nazwę (HTTP-01) — rekomendacja (decyzja „Certyfikaty przedsionków repozytoriów”), bez klucza API DNS na serwerze; wariant: certyfikat wieloznaczny DNS-01. Hasło dostępu do podglądów jak dziś (`/etc/danaco/przedsionek-haslo`, `README.md` w. 597–606). Rekord DNS musi istnieć, zanim nazwa trafi do Caddy (audyt 06: „Caddy i nazwy bez DNS” — kontrola `certyfikaty serwera Caddy` części „Usługi serwera, środowiska, izolacja, panel operatora”) |
| Co działa | kandydat z kanału `rejestr/skladniki/<id>/kanaly/przedsionek` w środowisku `przedsionek` (tabela 2.6.3: konto `nexus-<id>-przedsionek`, baza `nexus_<id>_przedsionek` w klastrze 5434, użytkownik Valkey `nexus_<id>_przedsionek` z prefiksem `przedsionek:<id>:`, porty `9205 + 10·n`, `danaco-nexus-<id>-przedsionek.target`); środowisko uruchamia `uslugi przelacz`, zatrzymuje timer `platforma` po 24 h bez przestawienia |
| Zależności | pozostałe składniki z **przedsionka ekosystemu** (`test.danaco-nexus.pl`, porty `9207 + 10·n`), który zawsze stoi na ostatniej zielonej budowie głównej (≥ produkcja wewnętrzna). Wyjątek: `nexus-identity` w swoim przedsionku ma własnego wystawcę OIDC (`identity.przedsionek.danaco-nexus.pl`) i własne konto testowe |
| Dane testowe | dane syntetyczne `nexus-platform/dane-testowe` + `nexus-release.toml [fixtures]`, ładowane przy każdym wdrożeniu na wyczyszczonej bazie (rozdział „Środowiska jako miejsca uruchomienia”); konto testowe `dym-<id>@test.danaco-nexus.pl` w dostawcy OIDC przedsionka ekosystemu, plan `premium` (by próby Premium działały) i drugie konto `free`; hasła w plikach `dym-konto-*.env` (0600) środowiska — jedyne pliki środowisk czytelne dla `nexus-potok` (rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) |
| Przestawienie | `nexus-wydania przedsionek <id> [<wersja>]` pod blokadą `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/locks/przedsionek/<id>.blokada`: weryfikacja podpisu i `MANIFEST.sha256`; `kanaly/przedsionek` → wersja; `sudo -n nexus-platform uslugi migruj <id> --srodowisko przedsionek --wersja <w> --faza expand`; `sudo -n nexus-platform uslugi przelacz <id> --srodowisko przedsionek --wersja <w>` (przestawienie `biezaca`, render jednostek i bloku Caddy hosta, restart `target`, `doctor --skladnik`); test dymny. Kod ≠ 0 z `migruj` albo `przelacz` → `kanaly/przedsionek` wraca na wersję poprzednią, wpis `odmowa`, kod 1 |
| Test dymny (trasy `architektura-nexus.md`, załącznik „Kontrola stanu, metryki i trasy operacyjne”, rozdział „Kontrakt gotowości i kontrole `doctor`”) | (1) gotowość: `nexus-platform uslugi port <id> --srodowisko przedsionek` → port HTTP `P`; `GET http://127.0.0.1:P/health/live` → 200 i `GET http://127.0.0.1:P<smoke.ready>` → 200 w ciągu 60 s; trasy gotowości działają bez tokenu, potok nie wysyła nagłówków proxy (`X-Forwarded-For`, `Forwarded`, `Via` → 403); (2) `smoke.public_probes` przez Caddy pod adresem przedsionka → 200; (3) **logowanie kontem testowym obowiązkowe**: kod autoryzacji z PKCE klientem testu dymnego (`redirect_uri` na pętli zwrotnej potoku, RFC 8252) → token z odbiorcą składnika → `GET /api/<prefiks>/v1/me` (`architektura-nexus.md`, załącznik „Adresy, format, opis”) 200 z `sub` konta testowego; brak pliku konta = błąd, nie ostrzeżenie; (4) dla `web`: strona wejściowa 200 z HTML i ten sam skan `axe` co w kontroli jakości na 1 ścieżce. Wynik: zdarzenie `platform.release.staged` (`component`, `version`, `smoke` {`health`, `login`, `probes`} z wartościami `ok`/`failed`, `url`) i wpis `dym` w `operacje.jsonl` |
| Porażka | przedsionek repozytorium nie cofa się sam (zepsutą wersję trzeba móc obejrzeć — `README.md` w. 499–501); kanał `wewnetrzna` niezmieniony |
| Obserwacja | 30 min od przestawienia: co 60 s `smoke.ready` na porcie HTTP usługi i odsetek odpowiedzi 5xx z dziennika serwera Caddy dla nazwy przedsionka (próg: 0 błędów gotowości, 5xx < 1% przy ≥ 20 żądaniach); wynik `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/runs/<id>/<wersja>/obserwacja.json`. Składnik wyłącznie rodzaju `package` nie ma środowiska uruchomieniowego — zamiast obserwacji przechodzi próbę konsumentów (2.6.6) |

#### 2.6.5 Promocja do produkcji wewnętrznej

`nexus-wydania promuj <id>` (automatycznie po obserwacji; ręcznie z `--teraz` tylko z wpisem w dzienniku), pod blokadą `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/locks/przedsionek/<id>.blokada` przez cały przebieg:

| Warunek | Kontrola maszynowa |
|---|---|
| wersja stoi w przedsionku repozytorium | `readlink -f /danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/channels/przedsionek` = `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/versions/<wersja>` i `readlink -f /danaco-nexus/danaco-projects/danaco-nexus-2.0/nexus-<id>/przedsionek/aplikacja` = `…/wersje/<wersja>/pliki` |
| test dymny przedsionka zielony, z logowaniem | zdarzenie `platform.release.staged` dla tej wersji z `smoke.ready == "ok"`, `smoke.login == "ok"`, każdy wpis `smoke.public_probes` = `ok` |
| obserwacja ≥ 30 min zielona | `obserwacja.json`: `minutes >= 30`, `health_failures == 0`, `error_rate < 0.01` |
| podpis i sumy | `cosign verify-blob`, `sha256sum -c SHA256SUMS`, `sha256sum -c MANIFEST.sha256` |
| pochodzenie z `main` | ponowne sprawdzenie, że commit należy do `main` repozytorium wewnętrznego aplikacji (stan mógł się zmienić — np. cofnięty commit) |
| zgodność kontraktów z kanałem `wewnetrzna` pozostałych składników | zakresy `requires` kandydata spełnione przez `provides` wersji `wewnetrzna` pozostałych; `provides` kandydata spełnia `requires` pozostałych (ten sam algorytm co 2.7.2) |
| pakiety konsumowane wydane | każdy wpis `consumes` jest w `rejestr/pakiety/wydane.jsonl` z tą sumą i `withdrawn == false` |

Skutek: `kanaly/wewnetrzna` → wersja, poprzednia do `wewnetrzna-poprzednie/1`; promocja pakietów wersji (rozdział „Pakiety npm i Python (rodzaj artefaktu `package`)”: `latest` w Verdaccio, wpis w `wydane.jsonl`); zdarzenie `platform.release.promoted` (`component`, `version`, `previous`, `observation_minutes` — `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu”); tag `wydanie-<wersja>` w repozytorium wewnętrznym aplikacji; aktualizacja wpisu aplikacji w zamku ekosystemu (2.7.4). Produkcja wewnętrzna **nie jest** środowiskiem uruchomieniowym — to kanał w rejestrze, z którego bierze budowa główna.

#### 2.6.6 Pakiety npm i Python (rodzaj artefaktu `package`)

Biblioteki wspólne, które instalują inne repozytoria (zależność w blokadzie, nie usługa w sieci). Nazwy i rejestr wg `architektura-nexus.md`, załącznika „Rejestr pakietów”:

| Pakiet | Ekosystem | Repozytorium i ścieżka | Konsumenci |
|---|---|---|---|
| `@nexus/design-*` (`design-tokens`, `design-shell`, `design-react`, `design-lit`, `design-brand`, `design-icons` i pozostałe z `architektura-design.md`) | npm | `nexus-design/kod/packages/*` | wszystkie fronty (16 repozytoriów z `web`), WebUI Nexus One |
| `@nexus/preferences-client` | npm | `nexus-home/kod/panel-konta/packages/preferences-client` | wszystkie fronty |
| `nexus-identity-client` / `@nexus/identity-client` | Python / npm | `nexus-home/kod/konta/packages/nexus-identity-client`, `packages/identity-client-ts` | każdy serwer zasobów (25 repozytoriów poza `design`, `website`) |
| `nexus-entitlements` / `@nexus/entitlements` | Python / npm | `nexus-home/kod/plany-i-platnosci/packages/entitlements-python`, `packages/entitlements-ts` | `home`, `identity`, 9 usług Premium, aplikacje Free z limitami |
| `nexus-billing-client` / `@nexus/billing-client` | Python / npm | `nexus-home/kod/plany-i-platnosci/packages/billing-client-*` | `home`, usługi Premium (rezerwacje kredytów) |
| `nexus-api-contracts` / `@nexus/api-contracts` | Python / npm | `repozytorium/umowy` (`pakiety/api-contracts-python`, `pakiety/api-contracts-ts`; krok „Kontrakty wspólne w nexus-platform/contracts”: błędy RFC 9457, `X-Request-Id`, koperta zdarzeń, token usługi, `Idempotency-Key`, test kontraktowy wspólny) | wszystkie 25 repozytoriów |
| `@nexus/agent-embed`, `@nexus/agent-conversation`, `@nexus/sse-client` | npm | `nexus-ai/kod/packages/agent` | tylko usługi Premium (zakazane w Free — 2.5.4) |

**Rejestr pakietów (`architektura-nexus.md`, załącznik „Rejestr pakietów”) i rola potoku:**

| Element | Ustalenie `architektura-nexus.md`, załącznik „Rejestr pakietów” | Co robi potok |
|---|---|---|
| npm | Verdaccio jako usługa `danaco-nexus-npm` (`/danaco-nexus/danaco-services/npm-rejestr`, magazyn `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/rejestry/npm/`), `http://127.0.0.1:4873/`, bez wystawienia w Caddy; zakres `@nexus` (`access: $all`, `publish: nexus-wydania`), **bez** łącza do npmjs.org dla `@nexus/*`; instalacja przez krok „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)” po zgodzie właściciela | przyjęcie: `pnpm publish <plik>.tgz --registry http://127.0.0.1:4873/ --tag next --no-git-checks` poświadczeniem użytkownika Verdaccio `nexus-wydania` z pliku `/etc/danaco/secrets/danaco-nexus-2.0/pipeline/secrets/verdaccio.npmrc` (0600, `nexus-potok`); promocja: `npm dist-tag add <nazwa>@<wersja> latest --registry http://127.0.0.1:4873/`; uprawnienie `unpublish` w konfiguracji Verdaccio nie przyznane nikomu (krok „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)” sprawdza obsługę tego klucza w instalowanej wersji Verdaccio) |
| Python | statyczny indeks PEP 503 `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/rejestry/python/simple/` budowany przez przyjęcie, podawany przez Caddy `file_server` na `http://127.0.0.1:4874/simple/` | przyjęcie: kopia `.whl` do `python/simple/<nazwa>/`, przebudowa `index.html` nazwy (odnośniki z `#sha256=`) i indeksu głównego (`nexus-wydania pakiet indeksuj`); wycofanie: atrybut `data-yanked` w odnośniku (PEP 592), plik zostaje |
| Instalacja w repozytoriach | `.npmrc` z wierszem `@nexus:registry=http://127.0.0.1:4873/`; `[[tool.uv.index]] name = "nexus"`, `url = "http://127.0.0.1:4874/simple/"`, `explicit = true`, `[tool.uv.sources]`; bez tokenów przy odczycie; dostęp spoza serwera tunelem SSH | pliki zarządzane szablonem (2.4.1), kontrola 28 |
| Wersje | semver w pakiecie (podnoszony w kroku), wersja artefaktu w rejestrze; manifest łączy obie | kontrola 29 (niezmienność numeru) |

**Wykaz pakietów wydanych** `rejestr/pakiety/wydane.jsonl` (tylko dopisywanie, konto `nexus-potok`). Verdaccio publikuje kandydata już w przyjęciu (`architektura-nexus.md`, załącznik „Rejestr pakietów”: „publikacja wyłącznie przez przyjęcie”), więc samo istnienie wersji w rejestrze nie znaczy, że przeszła przedsionek; o tym rozstrzyga wykaz. Wiersz:

```json
{"ecosystem": "npm", "name": "@nexus/identity-client", "version": "1.2.0", "integrity": "sha512-Qm9…==", "sha256": null,
 "component": "identity", "component_version": "20261118-142233-9c0d11aa", "layer": "foundation",
 "promoted_at": "2026-11-19T09:12:03Z", "withdrawn": false}
```

Wycofanie dopisuje wiersz z `withdrawn: true` (ostatni wiersz dla pary nazwa–wersja rozstrzyga). Z wykazu korzystają: kontrola 28 (na `main` blokady wskazują wyłącznie wersje wydane), przyjęcie (`consumes`), `ekosystem sprawdz` (2.7.1) i lista `packages.derived` „Free bez AI” (pole `layer`).

Konfiguracja w repozytorium konsumenta (zarządzana szablonem):

```ini
# .npmrc
@nexus:registry=http://127.0.0.1:4873/
```

```toml
# pyproject.toml
[[tool.uv.index]]
name = "nexus"
url = "http://127.0.0.1:4874/simple/"
explicit = true

[tool.uv.sources]
nexus-api-contracts = { index = "nexus" }
nexus-identity-client = { index = "nexus" }
nexus-entitlements = { index = "nexus" }
nexus-billing-client = { index = "nexus" }
```

Kontrola jakości instaluje bez poświadczeń (rejestry na pętli zwrotnej, kontrola jakości na danaco-nexus); deweloper — przez `ssh -L 4873:127.0.0.1:4873 -L 4874:127.0.0.1:4874 nexus`. Zapis do rejestru ma wyłącznie konto `nexus-potok`.

Przebieg pakietu w potoku:

| Etap | Co się dzieje | Kryterium przejścia |
|---|---|---|
| Kontrola jakości (gałąź kroku, `main`) | budowa `.tgz`/`.whl`, testy pakietu, kontrole 28–29 | zielone |
| Przyjęcie | publikacja `.tgz` w Verdaccio z dist-tagiem `next`, koło w indeksie PEP 503 | sumy zgodne z manifestem, wersja nieopublikowana wcześniej z inną treścią |
| Przedsionek pakietu (zamiast środowiska uruchomieniowego) | `nexus-wydania pakiet proba <id>`: w czystym katalogu na serwerze `pnpm add <nazwa>@<wersja>` / `uv pip install --index-url http://127.0.0.1:4874/simple/ <nazwa>==<wersja>`, import `smoke_import`, `tsc --noEmit` na pliku próbnym z typami; budowa repozytoriów z `consumers_smoke` (domyślnie `nexus-home`) z podmienioną wersją pakietu i ich testami jednostkowymi | wszystkie kody 0; zdarzenie `platform.release.staged` z `smoke.ready = null`, `smoke.login = null`, `smoke.public_probes` = wyniki próby instalacji i konsumentów |
| Produkcja wewnętrzna | `latest` w Verdaccio, wiersz w `wydane.jsonl` | warunki 2.6.5 (bez obserwacji 30 min dla składnika wyłącznie `package`; składnik mieszany przechodzi obserwację usługi) |
| Konsumenci | gałąź `aktualizacja/<nazwa>` podnoszącą wersję w repozytoriach wewnętrznych konsumentów zakłada `nexus-wydania pakiet aktualizuj <nazwa> <wersja>`; zwykła kontrola jakości, scalenie lokalne i potok konsumenta | — |
| Budowa główna | wersje pakietów przypięte w `components.lock.json` (2.7.1), kontrola spójności | 2.7.1 `package_constraints` |

#### 2.6.7 Podgląd PR, przechowywanie wersji i lista wdrożeń (model Vercel, `architektura-nexus.md`, rozdział „Model wdrożeń (zgodność z Vercel)”)

| Element | Ustalenie |
|---|---|
| Podgląd PR | zadanie `podglad` kontroli jakości na serwerze dla gałęzi kroku w repozytoriach z interfejsem: budowa `apps/web` (i `apps/home-web`, `apps/home-login` w `nexus-home/kod/panel-konta`) z bazą API przedsionka składnika, zapis do `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/runs/podglady/<id>/pr-<numer>/` (podglądy na adresach domeny wstrzymane — rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”, punkt 6) (konto `nexus-potok`), host `pr-<numer>.<id>.przedsionek.danaco-nexus.pl` z rejestru składników, adres w raporcie kontroli jakości kroku; usuwanie po scaleniu albo porzuceniu gałęzi kroku i po 14 dniach |
| Przechowywanie wersji | wersje z kanału `wewnetrzna` albo z produkcji ekosystemu w ostatnich 90 dniach + zawsze 20 ostatnich wersji kanału; wersje wyłącznie przedsionkowe 14 dni; `nexus-wydania sprzataj --wykonaj` z `danaco-nexus-rejestr-sprzataj.timer` raz na dobę, usuwanie przez kosz; wersja wskazana przez którekolwiek dowiązanie albo zamek nie jest usuwana |
| Lista wdrożeń | `nexus-wydania wersje <id> [--json]`: wersja, kanały (bieżąca i poprzednie), commit, data przyjęcia, `rollback_floor`, czy dostępna do cofnięcia; ten sam widok w panelu operatora |
| Dostęp do podglądów | ochrona hasłem `architektura-nexus.md`, rozdział „Dostęp do podglądów (`test` i przedsionki)”: `forward_auth` w Caddy dla hostów `*.test.danaco-nexus.pl`, `*.przedsionek.danaco-nexus.pl`, formularz `/_dostep`, polecenie `nexus-platform podglad haslo` |

### 2.7 Budowa główna

#### 2.7.1 `components.lock.json`

Zamek ekosystemu leży w `materialy/potok/wydania/ecosystem/` (poza gitem; `architektura-nexus.md` rozstrzygnięcia 28 i 29); zmienia go wyłącznie potok (`nexus-wydania ekosystem aktualizuj`, 2.7.4). Wpisy w `components` dotyczą aplikacji, nie ich części (rozstrzygnięcie „Wydanie całej aplikacji”, punkt 6); przykład niżej pokazuje format wpisu. Przykład:

```json
{
  "schema": "https://danaco-nexus.pl/schematy/components-lock/1.json",
  "ecosystem": {
    "previous": "20261119-180210-a81d77b0",
    "public_url": "https://danaco-nexus.pl",
    "staging_url": "https://test.danaco-nexus.pl"
  },
  "components": {
    "identity": {
      "repository": "nexus-home",
      "version": "20261118-142233-9c0d11aa",
      "commit": "9c0d11aa5e3f7c2b8d41a0e6f1c2d3e4f5a6b7c8",
      "artifact_sha256": "4f1c…e09a",
      "manifest_sha256": "d02b…5a10",
      "migrations_required": [
        { "database": "nexus_identity", "id": "0012_mfa_totp", "phase": "expand" }
      ],
      "contracts": {
        "provides": { "identity.oidc": "1.4.0", "identity.api": "1.2.0", "events.identity": "1.1.0" },
        "requires": { "billing.entitlements": ">=1.0.0,<2.0.0" }
      },
      "rollback_floor": "20261101-090000-11aa22bb",
      "start_order": 10,
      "packages": [
        { "ecosystem": "python", "name": "nexus-identity-client", "version": "1.2.0", "sha256": "5d1e…a0b2" },
        { "ecosystem": "npm", "name": "@nexus/identity-client", "version": "1.2.0", "integrity": "sha512-Qm9…==" }
      ],
      "consumes": [
        { "ecosystem": "python", "name": "nexus-api-contracts", "version": "1.0.3", "sha256": "9c4f…1e7d" },
        { "ecosystem": "python", "name": "nexus-entitlements", "version": "1.1.0", "sha256": "e1a0…77b3" }
      ]
    },
    "platform": {
      "repository": "repozytorium/platforma",
      "version": "20261116-081500-77ab12cd",
      "commit": "77ab12cd…",
      "artifact_sha256": "e3b0…44a1",
      "manifest_sha256": "aa10…9f02",
      "migrations_required": [],
      "contracts": { "provides": { "platform.components": "1.0.0", "platform.ready": "1.0.0" }, "requires": {} },
      "rollback_floor": "20261101-000000-00aa11bb",
      "start_order": 5,
      "packages": [
        { "ecosystem": "python", "name": "nexus-api-contracts", "version": "1.0.3", "sha256": "9c4f…1e7d" },
        { "ecosystem": "npm", "name": "@nexus/api-contracts", "version": "1.0.3", "integrity": "sha512-Zx1…==" }
      ],
      "consumes": []
    },
    "design": {
      "repository": "nexus-design",
      "version": "20261115-101010-3e4f5a6b",
      "commit": "3e4f5a6b…",
      "artifact_sha256": "b7c8…d9e0",
      "manifest_sha256": "0a1b…2c3d",
      "migrations_required": [],
      "contracts": { "provides": { "design.shell": "2.1.0" }, "requires": {} },
      "rollback_floor": "20261020-000000-1a2b3c4d",
      "start_order": 30,
      "packages": [
        { "ecosystem": "npm", "name": "@nexus/design-shell", "version": "2.1.0", "integrity": "sha512-Lp0…==" },
        { "ecosystem": "npm", "name": "@nexus/design-tokens", "version": "2.1.0", "integrity": "sha512-Tk7…==" }
      ],
      "consumes": []
    },
    "billing": {
      "repository": "nexus-home",
      "version": "20261117-091502-5e7d3b21",
      "commit": "5e7d3b21…",
      "artifact_sha256": "91aa…3c4d",
      "manifest_sha256": "1f2e…8a9b",
      "migrations_required": [],
      "contracts": {
        "provides": { "billing.entitlements": "1.3.0", "events.billing": "1.0.0" },
        "requires": { "identity.oidc": ">=1.2.0,<2.0.0", "events.identity": ">=1.0.0,<2.0.0" }
      },
      "rollback_floor": "20261020-120000-0a1b2c3d",
      "start_order": 20
    },
    "danaco-nexus": {
      "repository": "DanacoGroup/danaco-nexus",
      "transitional": true,
      "version": "20261003-113837-1166b63a",
      "commit": "1166b63a…",
      "artifact_sha256": "…",
      "manifest_sha256": "…",
      "migrations_required": [],
      "contracts": { "provides": {}, "requires": {} },
      "rollback_floor": "20261001-111447-3b3fdee0",
      "start_order": 90
    }
  },
  "package_constraints": {
    "same_major": ["@nexus/design-shell", "@nexus/design-tokens", "@nexus/identity-client", "nexus-identity-client", "nexus-api-contracts", "@nexus/api-contracts"]
  },
  "registry": {
    "apps_sha256": "41d2…c0aa",
    "extensions_sha256": "7e19…02bf",
    "urls": { "preview": "registry/urls.preview.json", "production": "registry/urls.production.json" }
  },
  "compatibility": {
    "checked_at": "2026-11-20T10:12:44Z",
    "unsatisfied": [],
    "package_mismatches": []
  }
}
```

| Pole | Znaczenie |
|---|---|
| `schema` | wersja formatu pliku |
| `ecosystem.previous` | wersja ekosystemu, na której stała produkcja publiczna, gdy zamek był aktualizowany (cel cofnięcia całości) |
| `components.<id>` | jeden wpis na składnik w ekosystemie; klucz = identyfikator kodu składnika (`architektura-nexus.md`, rozdział „Identyfikatory składników”) |
| `repository`, `version`, `commit` | przypięta wersja z kanału `wewnetrzna` |
| `artifact_sha256`, `manifest_sha256` | sumy z rejestru — budowa odmawia, gdy rejestr ma inną sumę (podmiana wersji) |
| `migrations_required` | migracje, które muszą być wykonane na bazach przed przełączeniem kodu tej wersji (kopiowane z manifestu) |
| `contracts.provides` / `requires` | kopia z manifestu; podstawa sprawdzenia zgodności |
| `rollback_floor` | z manifestu; ogranicza cofnięcie pojedynczego składnika |
| `start_order` | kolejność przełączania (najpierw usługi, od których zależą inne: `platform` 5 (operator, `doctor`, render Caddy), `identity` 10, `billing` 20, `design` 30 (zasoby statyczne), aplikacje 50, `home` 80, `website` 85, przejściowy `danaco-nexus` 90); cofnięcie w odwrotnej kolejności |
| `transitional` | składnik przejściowy (monolit `danaco-nexus` do czasu rozpadu) |
| `components.platform` | wersja `nexus-platform` przypięta w ekosystemie — z niej pochodzi rejestr składników `platforma` (`uslugi/skladniki.json`), więc **trasy Caddy całego ekosystemu** i schematy z `contracts/` (w tym `free-bez-ai.json`, schematy rejestru aplikacji i rozszerzeń) |
| `components.<id>.packages` | pakiety opublikowane przez wersję składnika (kopia z manifestu: nazwa, wersja, suma) — przypięcie pakietów w ekosystemie |
| `components.<id>.consumes` | pakiety wewnętrzne, z którymi zbudowano wersję składnika (z jego blokad) |
| `package_constraints.same_major` | pakiety, których wszyscy konsumenci w jednym ekosystemie muszą używać tej samej wersji głównej co wersja opublikowana przez składnik z zamka (wymóg `architektura-design.md` i `architektura-nexus.md` ADR 2: jedna wersja główna `nexus-design` w budowie głównej; tożsamość i `nexus-api-contracts` — jeden kształt tokenu i błędów) |
| `registry` | sumy `registry/apps.json` i `registry/extensions.json` złożonych z tej wersji zamka (2.7.3) i pliki adresów etapów (`architektura-nexus.md`, załącznik „Rejestr aplikacji”) |
| `compatibility` | wynik `nexus-wydania ekosystem sprawdz` zapisany przy aktualizacji pliku; `unsatisfied` i `package_mismatches` muszą być puste |

Kontrola spójności pakietów (`ekosystem sprawdz`, część „pakiety”): dla każdego wpisu `consumes` (1) pakiet jest w `rejestr/pakiety/wydane.jsonl` z tą sumą i `withdrawn == false`; (2) jeżeli pakiet jest na liście `same_major`, jego wersja główna = wersja główna pakietu w `packages` składnika-wydawcy w tym zamku; (3) składnik z `layer` ≠ `premium` nie konsumuje pakietu z `free-bez-ai.json`. Naruszenie → wpis w `package_mismatches` i kod 1. Wersja pomocnicza i poprawkowa mogą się różnić (zgodność wsteczna w obrębie wersji głównej jest kontraktem pakietu, sprawdzanym przez próbę konsumentów w 2.6.6).

Wersja ekosystemu: `<RRRRMMDD>-<GGMMSS>-<8 znaków>`, nadawana przy budowie głównej. Osiem znaków to skrót commita `main` repozytorium `danaco-nexus-2.0`, na którym potok składa zamek ekosystemu (decyzja admina 07.10.2026, decyzja „Wersja ekosystemu”; dawny przyrostek z commita `nexus-home` przestał istnieć).

#### 2.7.2 Testy kontraktowe między składnikami

| Poziom | Kiedy | Narzędzie | Kryterium |
|---|---|---|---|
| Zgodność zakresów | aktualizacja zamka, promocja do `wewnetrzna` | `nexus-wydania ekosystem sprawdz` (SemVer: każdy `requires` spełniony przez dokładnie jeden `provides`) | `unsatisfied == []` |
| Zmiany łamiące OpenAPI | kontrola jakości składnika (kontrola 19), aktualizacja zamka | `oasdiff breaking <openapi wewnetrzna> <openapi kandydata>` | brak zmian łamiących albo podniesiona wersja główna kontraktu i wszyscy konsumenci mają nowy zakres |
| Zgodność dostawcy z OpenAPI | przedsionek ekosystemu | `schemathesis run openapi/openapi.json --base-url https://test.danaco-nexus.pl/<ścieżka>` z tokenem konta testowego | 0 niezgodności statusu i schematu odpowiedzi |
| Zgodność `nexus-media-core` (`architektura-video.md` D-V1, D-V2) | aktualizacja zamka, promocja do `wewnetrzna` | `nexus-wydania ekosystem sprawdz` czyta `deploy/artifact.json` artefaktów `nexus-video` i `nexus-audio` z zamka (pole `compatibility.media_core`) | `nexus-video.nexus_media_core` = `nexus-audio.nexus_media_core` i `nexus-audio.media_schema_required` ≤ `nexus-video.media_schema_head`; inaczej kod 1 z nazwami obu składników |
| Oczekiwania konsumentów | przedsionek ekosystemu | `nexus-wydania ekosystem oczekiwania` — odtwarza `contracts/oczekiwania/*.json` konsumentów (trasa, metoda, schemat fragmentu odpowiedzi) wobec dostawcy | 100% oczekiwań spełnionych |
| Zdarzenia | przedsionek ekosystemu | wydawca publikuje przykład każdego zdarzenia z `contracts/zdarzenia/`; odbiorca waliduje JSON Schema i potwierdza idempotencję po `id` (koperta `architektura-nexus.md`, załącznik „Koperta zdarzeń i publikacja”) | 0 odrzuceń; powtórzone `id` nie zmienia stanu |

Kontrakty minimalne do testów od pierwszego dnia (`architektura-nexus.md`, załącznik „Kontrakty wspólne — treść pełna”): `identity.oidc` (odkrywanie, JWKS, kod z PKCE, oświadczenia `nexus_plan`, `nexus_active`, `nexus_tier`, `nexus_org`), `billing.entitlements`, `events.identity` (`identity.account.created|deleted`, `identity.session.revoked`, `identity.credentials.changed`), `events.billing`, `design.shell` (wersja pakietu powłoki), odpowiedź 402 z `type` `https://danaco-nexus.pl/problemy/wymagany-premium`.

#### 2.7.3 Składanie ekosystemu

`nexus-wydania ekosystem zloz` (uruchamiany przez potok na serwerze po aktualizacji zamka, wynik do skrzynki przyjęć, przyjęcie jak 2.6.3):

1. Dla każdego składnika z pliku: wersja istnieje w `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/versions/`, `manifest_sha256` i `artifact_sha256` zgodne, podpis ważny, wersja jest lub była w kanale `kanaly/wewnetrzna` (nie wolno przypiąć wersji, która nie przeszła przedsionka repozytorium; dowód: zdarzenie `platform.release.promoted` tej wersji w `dziennik/zdarzenia.jsonl`); `ekosystem sprawdz` (kontrakty i pakiety, 2.7.1) zielony; warunek `website-cennik-zgodny` (`architektura-witryna.md`, rozdział „Rola `cennik.json`”): `inputs.cennik.sha256` w manifeście `website` = suma `pliki/catalog/cennik.json` wersji `billing` z tego samego zamka, a `inputs.cennik.version` = ta wersja `billing`.
2. Usługi: lista par (składnik, wersja, `start_order`) dla `platforma` — bez jednostek w ekosystemie; jednostki wynikają z szablonów `nexus-platform` (wersja `components.platform`) i środowiska.
3. Fronty i witryna: składniki `web` i `nexus-website` (pliki statyczne) — miejsca montowania wynikają z rejestru składników `platforma` (pole `caddy`), nie z artefaktów; kontrola, że każdy adres wejścia z `app.manifest.json` (po podstawieniu pliku adresów etapu) ma trasę w rejestrze składników i że trasy nie kolidują; składnik z `caddy.domyslna` w rejestrze (witryna) jest pomijany w kontroli kolizji, a na host przypada najwyżej jeden taki składnik.
4. **Rejestr aplikacji** `registry/apps.json` (`architektura-nexus.md`, załącznik „Rejestr aplikacji”, oraz odwołanie „3.6.2” bez rozpoznanego źródła): `nexus-wydania ekosystem rejestr aplikacje`:
   1. zbiera `app.manifest.json` z wersji wszystkich składników zamka (`registry_files.app_manifest` w manifeście);
   2. ustawia `status: "available"` dla składników obecnych w zamku; wpisy składników bez wersji w zamku bierze z `nexus-platform/contracts/rejestr-aplikacji.przyklad.json` (wersja `components.platform`) ze `status: "planned"`;
   3. wypełnia `url` z pliku adresów etapu `registry/urls.preview.json` (przedsionek ekosystemu) albo `urls.production.json` (produkcja) — dwa pliki wynikowe `apps.preview.json`, `apps.production.json`;
   4. ustawia `generated_from_lock` = `sha256` pliku `components.lock.json`;
   5. waliduje schematem `nexus-platform/contracts/rejestr-aplikacji.schema.json` (JSON Schema 2020-12) oraz regułami spoza schematu: jeden wpis `kind: "home"`; `id` unikalne i równe kluczowi składnika w zamku; `repository` = `repository` z zamka; `kind: "premium"` ⇔ `layer: "premium"` w manifeście; `plan: "premium"` ⇔ `kind: "premium"`; `required_scope` = `nexus.<id>` (wyjątek `home`: `openid`); `icon` istnieje w pakiecie `@nexus/design-icons` (ikony `icons/app/<id>.svg`) w wersji `design` z zamka; `product_name` z listy nazw zlecenia (`architektura-nexus.md`, rozdział „Słownik i identyfikatory”); `order` unikalne. Błąd → kod 1, budowa przerwana.
5. **Rejestr rozszerzeń** `registry/extensions.json` (`architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”, oraz odwołanie „3.5.3” bez rozpoznanego źródła): `nexus-wydania ekosystem rejestr rozszerzenia`:
   1. zbiera `extensions/premium.json` składników z `layer` ≠ `premium` i `extensions.json` składników z `layer = "premium"`;
   2. waliduje każdy plik schematem (`premium-extensions.schema.json`, `rozszerzenia.schema.json` z `nexus-platform/contracts/`);
   3. reguły warunku budowy z `architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”: każdy `extensions[].point` wskazuje istniejący punkt; składnik rejestrujący jest warstwy 3; `requires.plan == "premium"`; `requires.service` = `service` pliku i istnieje we wpisach `kind: "premium"` rejestru aplikacji; `requires.scopes` ⊆ {`nexus.<service>`}; `action.path` zaczyna się od `/api/<service>/v1/`; identyfikatory punktów i działań unikalne w ekosystemie; `placement` z listy komponentu slotu w wersji `design` z zamka; `context_types` punktu niepuste; `icon` istnieje w pakiecie ikon;
   4. łączy w jeden plik `{ "schema_version": 1, "generated_from_lock": "sha256:…", "points": [...], "extensions": [...] }` (punkty bez zarejestrowanych działań zostają — powłoka pokazuje pusty slot tylko w Premium);
   5. dopisuje hosty i trasy `action.path` do listy żądań warstwy 3 w danych scenariusza E2E „Free bez AI” (krok „Przypadki „Free bez AI” dla scenariusza E2E przedsionka ekosystemu”).
6. Konfiguracja Caddy (**jedno źródło: rejestr składników `platforma`**, rozdział „Caddy: jedno źródło konfiguracji”): `nexus-platform caddy renderuj --srodowisko test --zamek <components.lock.json> --do <wynik>/caddy/test/` i to samo dla `--srodowisko produkcja` — z wersji `components.platform` zamka; katalog podawany dla składnika `web` bierze render z pola `pliki.korzen` wpisu składnika w rejestrze. Potok wykonuje `caddy validate --config` i `caddy adapt` na migawce z `00-nexus-wspolne.caddy`; różnica wobec `/etc/caddy/witryny/nexus-*.caddy` trafia do `e2e-raport.json`. Potok nie składa Caddy z fragmentów artefaktów i nie pisze do `/etc/caddy`: wdrożenie wykonuje `sudo -n nexus-platform caddy wdroz --z /danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/ecosystem/<we>/caddy/<s>/` (rozdział „Caddy: jedno źródło konfiguracji”: `caddy validate`, `install` przez `rename(2)`, `systemctl reload danaco-caddy`, `curl -sI` każdego hosta, przy błędzie przywrócenie plików z wersji ekosystemu w kanale sprzed zmiany), wołane przez potok w kroku przełączenia; kod ≠ 0 przerywa przełączenie.
7. Wynik: `rejestr/ekosystem/wersje/<wersja>/` z `components.lock.json`, `components.lock.json.bundle`, `registry/apps.preview.json`, `registry/apps.production.json`, `registry/extensions.json`, `caddy/test/`, `caddy/produkcja/`, `e2e-raport.json` i `obserwacja.json` (dopisywane przez przedsionek ekosystemu przed utrwaleniem — rozdz. niżej), `SHA256SUMS`, podpis. Sumy `apps.*.json` i `extensions.json` zapisuje też `registry` w zamku (2.7.4), więc różnica rejestru jest widoczna między wersjami zamka.

Wersja ekosystemu przechodzi przyjęcie dwuetapowo: po złożeniu katalog `rejestr/ekosystem/wersje/<we>.tmp/` (zapis `nexus-potok`) dostaje zamek, rejestry i migawki Caddy; po przedsionku ekosystemu potok dopisuje `e2e-raport.json` i `obserwacja.json` i dopiero wtedy `danaco-nexus-rejestr-utrwal --ekosystem <we>` utwardza katalog i nadaje mu nazwę końcową. Promocja publiczna przyjmuje wyłącznie wersję utrwaloną (raporty podpisane razem z zamkiem). Przełączenie przedsionka ekosystemu używa `--zamek` z katalogu `<we>.tmp` — `uslugi przelacz` (część „Usługi serwera, środowiska, izolacja, panel operatora”) dopuszcza zamek z `rejestr/ekosystem/wersje/*.tmp/` wyłącznie dla `--srodowisko test`.

Publikacja rejestrów aplikacji: `nexus-home` (`app_registry/loader.py`, `architektura-home.md`) i powłoka czytają je z kanału ekosystemu środowiska: produkcja — `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/ecosystem/channels/produkcja/registry/apps.production.json`, przedsionek ekosystemu — `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/ecosystem/channels/test/registry/apps.preview.json` (ścieżka w zmiennej środowiska usługi, którą ustawia rejestr składników; Caddy podaje plik jako zasób statyczny powłoki pod trasą `nexus-home` z rejestru składników); witryna (`architektura-witryna.md`, rozdział „Rola `cennik.json`”) czyta `apps.preview.json` z `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/ecosystem/channels/test/registry/` — ścieżka `architektura-witryna.md` obowiązuje bez zmian.

#### 2.7.4 Aktualizacja zamka

Zdarzenie `platform.release.promoted` (wersja aplikacji w kanale `wewnetrzna`; `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu”) uruchamia `nexus-wydania ekosystem aktualizuj <id> <wersja>`: potok zmienia wpis aplikacji w zamku ekosystemu (`materialy/potok/wydania/ecosystem/`), przelicza `compatibility` i uruchamia budowę główną (2.7.3). Zamek nie ma gałęzi `aktualizacja/*` ani PR (`architektura-nexus.md` rozstrzygnięcia 28 i 29). Kilka aplikacji w krótkim czasie: osobne aktualizacje wykonywane kolejno (każda = osobna budowa ekosystemu; brak zbiorczych zmian ukrywających winowajcę). Warunek `website-cennik-zgodny` (`architektura-witryna.md`, rozdział „Rola `cennik.json`”) dotyczy dwóch części tej samej aplikacji: `billing` i `website` wchodzą do jednego wydania `nexus-home` (rozstrzygnięcie „Wydanie całej aplikacji”, punkt 1), więc zamek dostaje obie wersje w jednej zmianie.

#### 2.7.5 Przedsionek ekosystemu i E2E przekrojowe

| Krok | Co | Kryterium |
|---|---|---|
| 1 | `nexus-wydania ekosystem test <wersja>` pod blokadą `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/locks/test.blokada` | blokada wzięta lub odmowa po `NEXUS_PROMOCJA_CZEKAJ_S` (900 s) |
| 2 | migracje `expand` wszystkich składników z `migrations_required` na bazach przedsionka ekosystemu (`nexus_<id>_test`, klaster 5434 — `architektura-nexus.md`, załącznik „Konwencja środowisk”): `sudo -n nexus-platform uslugi migruj <id> --srodowisko test --wersja <w> --faza expand`, w kolejności `start_order` | każda migracja kod 0; wpis `migracja` w `dziennik/operacje.jsonl` |
| 3 | przełączenie składników ze zmianą (najpierw `platform`, gdy się zmienia): `sudo -n nexus-platform uslugi przelacz <id> --srodowisko test --wersja <w> --zamek /danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/ecosystem/<we>.tmp/components.lock.json`; potem `sudo -n nexus-platform caddy wdroz --z /danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/ecosystem/<we>.tmp/caddy/test/`; na końcu `rejestr/ekosystem/kanaly/test` → nowa wersja ekosystemu (rejestry aplikacji i rozszerzeń widoczne dla powłoki) | kod 0 każdego wywołania (`uslugi przelacz` kończy się `doctor --skladnik`); `readlink -f aplikacja/srodowiska/test/<id>/biezaca` = wersja z zamka |
| 4 | test dymny każdego składnika: `smoke.ready` na porcie HTTP usługi (`uslugi port <id> --srodowisko test`), `smoke.public_probes` przez `test.danaco-nexus.pl` (albo `<id>.test.danaco-nexus.pl` w wariancie B tematu „System projektowy i nawigacja między aplikacjami”), logowanie kontem testowym ekosystemu | 100% prób zielonych |
| 5 | E2E przekrojowe (`repozytorium/testy-e2e/`, Playwright, przeglądarka bez okna): rejestracja konta Free → panel startowy → przełącznik aplikacji otwiera każdą aplikację Free bez ponownego logowania; konto Free nie widzi punktów rozszerzeń Premium i dostaje 402 z API Premium; rejestr żądań przeglądarki konta Free przez 10 aplikacji ma 0 żądań do hostów i tras z `free-bez-ai.json` (`layer3`) i z `action.path` w `registry/extensions.json` (`architektura-nexus.md`, rozdział „Reguła „Free bez AI””, krok „Przypadki „Free bez AI” dla scenariusza E2E przedsionka ekosystemu”); przełącznik aplikacji pokazuje dokładnie wpisy `available` z `registry/apps.preview.json`; konto Premium otwiera Agenta Nexus; zmiana hasła unieważnia sesje we wszystkich aplikacjach (`identity.credentials.changed`); usunięcie konta usuwa dane we wszystkich aplikacjach (`identity.account.deleted` + potwierdzenia odbiorców); izolacja kont (uogólniony `dym-izolacji.py`); wylogowanie globalne | 0 niezaliczonych; liczba wykonanych = zebranych |
| 6 | testy kontraktowe 2.7.2 (Schemathesis, oczekiwania, zdarzenia) | jak w tabeli 2.7.2 |
| 7 | dostępność i Lighthouse na ścieżkach panelu Nexus Home i witryny (progi z kontroli 21–22) | progi spełnione |
| 8 | obserwacja 30 min: co 60 s `smoke.ready` wszystkich składników na portach HTTP środowiska `test` i `nexus-doctor --srodowisko test` (kontrola `platforma` „gotowość składników”), odsetek 5xx z dziennika serwera Caddy dla `test.danaco-nexus.pl`, liczba wpisów błędów w dziennikach usług przedsionka ekosystemu (źródło dzienników — temat „Obserwowalność ekosystemu Nexus”; do tego czasu `journalctl -u 'danaco-nexus-*-test.service' -p err` — przyrostek `-test` = przedsionek ekosystemu wg `architektura-nexus.md`, rozdziału „Konwencja środowisk (jedna dla 26 składników)” i załącznika „Konwencja środowisk”; wzorzec nie obejmuje jednostek `…-przedsionek.service`) | `health_failures == 0`, `error_rate < 0.01`, przyrost wpisów `err` ≤ próg z `obserwacja.toml` wersji ekosystemu (`architektura-nexus.md`, rozstrzygnięcie „Nazwy w kodzie i układ wnętrza repozytoriów (05.10.2026, standard katalogów)”, punkt 5; domyślnie 0) |
| 9 | wyniki E2E, kontraktów i obserwacji zapisane w `e2e-raport.json` i `obserwacja.json` wersji ekosystemu, utrwalenie wersji ekosystemu (`danaco-nexus-rejestr-utrwal --ekosystem <we>`); zdarzenie `platform.ecosystem.staged` (`ecosystem_version`, `changed_components`, `e2e` {`collected`, `passed`}, `contracts` — `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu”) | wersja utrwalona; `cosign verify-blob` zamka → 0 |

Porażka kroku 3–8: przedsionek ekosystemu nie cofa się sam (jak przedsionek repozytorium — do obejrzenia); zdarzenie `platform.ecosystem.staged` z wynikami (`e2e.passed < e2e.collected` albo `contracts` z błędami) i wpis `odmowa`; wersja ekosystemu zostaje nieutrwalona (`<we>.tmp`, sprzątanie po 7 dniach). Kolejna zielona budowa główna nadpisuje stan przedsionka ekosystemu.

#### 2.7.6 Promocja do produkcji publicznej

`nexus-wydania ekosystem promuj` (automatycznie po kroku 9 przedsionka ekosystemu; `--pilne` tylko z wpisem w dzienniku i nazwą zlecającego):

| Warunek | Kontrola maszynowa |
|---|---|
| wersja ekosystemu stoi w przedsionku ekosystemu | `readlink -f /danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/ecosystem/channels/test` = `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/ecosystem/<wersja>` (wersja utrwalona, bez `.tmp`) |
| E2E, kontrakty, dym z logowaniem, obserwacja ≥ 30 min zielone | `e2e-raport.json`, `obserwacja.json` w wersji ekosystemu (podpisane razem z wersją); zdarzenie `platform.ecosystem.staged` z `e2e.passed == e2e.collected` |
| każda aplikacja zamka z commita `main` repozytorium wewnętrznego i z zieloną kontrolą jakości | manifest wersji: `source.ref == "refs/heads/main"`, `source.pull_request == null`, `gate.tests.full_run == true` (sprawdzone przy przyjęciu, powtórzone przed przełączeniem) |
| podpisy wszystkich składników i ekosystemu | `cosign verify-blob` |
| język witryny `sprawdzony` | raport kontroli jakości `nexus-website` (wzorzec `WYDANIE-JEZYK`, `README.md` w. 163–179) |
| cennik witryny zgodny z przypiętym `billing` (`website-cennik-zgodny`, `architektura-witryna.md`, rozdział „Rola `cennik.json`”) | `inputs.cennik.sha256` manifestu `website` = suma `pliki/catalog/cennik.json` wersji `billing` z tego samego zamka (sprawdzane już w 2.7.3 krok 1, powtórzone przed przełączeniem) |
| **akceptacja właściciela witryny** (`architektura-witryna.md`, rozdział „Blokada promocji publicznej bez akceptacji”) — zmiana widoczna dla klienta | gdy wersja `website` w zamku kandydata ≠ wersja `website` w zamku `rejestr/ekosystem/kanaly/produkcja/components.lock.json`: (a) `content_only` policzone przez potok w chwili promocji (porównanie `MANIFEST.sha256` obu wersji: różnią się wyłącznie pliki stron z eksportu treści — `/pomoc/**`, `/wiedza/**`, `/blog/**`, `/strony/**`, mapa i kanały) jest `true` i decyzja „Przebudowa witryny po publikacji artykułu pomocy” (`architektura-witryna.md`) = b) → warunek spełniony; (b) w przeciwnym razie musi istnieć `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/home/akceptacje/<wersja>.json` z `sha256_mapy_pokrycia` = `sha256sum` pliku `rejestr/skladniki/website/wersje/<wersja>/kontrola/porownanie/mapa-pokrycia.csv`; brak pliku, inna suma albo wersja → odmowa z kodem 1, komunikatem „Brak akceptacji treści witryny <wersja> przez właściciela” i wpisem `odmowa` w `operacje.jsonl`. Warunek nie ma obejścia flagą (także `--pilne`). Pierwsze przełączenie domeny (okno przełączenia „chmura, AI, strony, witryna” (migracja z Nexusa 1.0 – poza planem 2.0)) zawsze wymaga wariantu (b). Do pierwszej akceptacji strona publiczna zostaje w aplikacji Nexus AI, a wersje witryny trafiają najwyżej do przedsionka ekosystemu |
| zgodność rejestru aplikacji z zamkiem | `sha256` plików `registry/*.json` w wersji ekosystemu = `registry.*_sha256` w zamku |

Akceptację zapisuje operator po decyzji właściciela w rozmowie: `nexus-wydania akceptacja website <wersja> --cytat "<decyzja właściciela>"` (konto `admin`; polecenie i pola wg `architektura-witryna.md`, rozdział „Porównanie treści 1:1 i akceptacja właściciela (krok obowiązkowy)”: `skladnik`, `wersja`, `sha256_mapy_pokrycia`, `sha256_zestawienia`, `data`, `zapisal`, `decyzja_wlasciciela`; sumy liczy z plików wersji witryny w rejestrze, nie z pliku wskazanego ręcznie; odmawia, gdy wersja nie istnieje). Plik jest niezmienny (root, 0444); ponowna akceptacja tej samej wersji = nowy plik z przyrostkiem `-2`. Zapis akceptacji to wpis `akceptacja` w `operacje.jsonl` — nie zdarzenie na szynie (katalog `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu”, nie ma typu akceptacji).

Kolejność: blokada `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/locks/produkcja.blokada` na cały przebieg → migracje `expand` na bazach produkcji (`uslugi migruj … --srodowisko produkcja`) → przełączenie składników ze zmianą w kolejności `start_order` (każdy: `sudo -n nexus-platform uslugi przelacz <id> --srodowisko produkcja --wersja <w> --zamek /danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/ecosystem/<we>/components.lock.json` + `uslugi/renderuj.py --sprawdz` po stronie `platforma` + test dymny składnika) → `sudo -n nexus-platform caddy wdroz --z /danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/ecosystem/<we>/caddy/produkcja/` → test dymny całości z logowaniem kontem testowym produkcji (obowiązkowe) → `rejestr/ekosystem/kanaly/produkcja` → nowa wersja ekosystemu, poprzednia do `produkcja-poprzednie/1` → zdarzenie `platform.ecosystem.promoted` (`ecosystem_version`, `previous`, `changed_components`, `migrations_applied`). Porażka dowolnego kroku po pierwszym przełączeniu → cofnięcie całości (2.7.7) pod tą samą blokadą (dziedziczony deskryptor — wzorzec łatki audytu w. 5101), powiadomienie e-mail (wzorzec `wypchnij.sh`: sendmail → alias `root`), kod 1.

#### 2.7.7 Cofnięcie

| Rodzaj | Polecenie | Mechanizm | Ograniczenia | Zdarzenie i skutki |
|---|---|---|---|---|
| Całość ekosystemu | `nexus-wydania ekosystem cofnij [N]` (także automatycznie przy porażce promocji) | zamek z `rejestr/ekosystem/kanaly/produkcja-poprzednie/N`; `uslugi przelacz … --srodowisko produkcja --zamek <zamek docelowy>` w odwrotnej kolejności `start_order` tylko dla składników, które się różnią; Caddy przez `caddy wdroz --z rejestr/ekosystem/wersje/<docelowa>/caddy/produkcja/`; na końcu `rejestr/ekosystem/kanaly/produkcja` → wersja docelowa (rejestry aplikacji i rozszerzeń wracają razem z zamkiem) | wersja docelowa każdego składnika ≥ jego `rollback_floor` w bieżącej wersji (inaczej odmowa z listą składników) | **`platform.ecosystem.rolled_back`** (`from`, `to` — wersje ekosystemu, `reason` ∈ {`smoke_test_failed`, `observation_failed`, `operator`}, `initiator` — `pipeline` albo konto operatora); wpis `cofniecie`; potok przywraca zamek ekosystemu (`materialy/potok/wydania/ecosystem/`) do stanu produkcji |
| Jeden składnik | `nexus-wydania ekosystem cofnij --skladnik <id> [--do <wersja>]` (domyślnie wersja z poprzedniej wersji ekosystemu) | zamek = bieżący z jedną zmianą; `ekosystem sprawdz` (kontrakty i pakiety) musi przejść; nowa wersja ekosystemu złożona jak 2.7.3 (zamek zapisany w wersji ekosystemu) i utrwalona; `uslugi przelacz <id> --srodowisko produkcja` + dym; kanał `produkcja` → nowa wersja ekosystemu | `rollback_floor`; zgodność kontraktów z pozostałymi; pakiety `same_major` | **`platform.component.rolled_back`** (`component`, `from`, `to` — wersje składnika, `ecosystem_version` — nowa wersja ekosystemu z cofniętym składnikiem, `reason`); wpis `cofniecie`; zamek jak wyżej |
| Przedsionek repozytorium | `nexus-wydania przedsionek <id> <wersja>` | `kanaly/przedsionek` na wersję wskazaną + `uslugi przelacz <id> --srodowisko przedsionek` | — | brak zdarzenia na szynie (katalog `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu”, go nie przewiduje); `platform.release.staged` dla wersji wskazanej po teście dymnym; wpis `cofniecie` |
| Kanał `wewnetrzna` | `nexus-wydania wewnetrzna cofnij <id> [N]` | `kanaly/wewnetrzna` ← `wewnetrzna-poprzednie/N`; pakiety: `latest` w Verdaccio → wersja pakietu z wersji docelowej, `npm deprecate` wersji wycofanej, `data-yanked` w indeksie PEP 503, wiersz `withdrawn: true` w `wydane.jsonl` (pliki zostają) | nie zmienia produkcji publicznej | wpis `cofniecie`; zdarzenie `platform.component.rolled_back` z `ecosystem_version: null` (cofnięcie kanału `wewnetrzna`; odbiorca `one` cofa kanał `beta` klientów; decyzja „Cofnięcie kanału `wewnetrzna` ogłasza `platform.component.rolled_back`”); aktualizacja zamka tylko gdy wskazuje wycofaną wersję |

Cofnięcie nie jest wydaniem: wraca do stanu już wydanego z `main`, więc nie wymaga nowej kontroli jakości przed wykonaniem; zamek ekosystemu wraca do stanu produkcji automatycznie po wykonaniu. Bazy, dane i konfiguracja nie są cofane (jak dziś — `README.md` w. 547–552).

#### 2.7.8 Migracje baz: expand/contract

| Faza | Kiedy wolno | Kto uruchamia | Wymóg |
|---|---|---|---|
| `expand` (dodające) | w każdej wersji | potok przed przełączeniem kodu (przedsionek repozytorium, przedsionek ekosystemu, produkcja) przez `nexus-platform uslugi migruj … --faza expand` | kod z kanału `wewnetrzna` przechodzi testy integracyjne na nowym schemacie (kontrola 20, test N−1) |
| `data` (przeniesienie danych, idempotentne, wsadami) | po wdrożeniu kodu piszącego w oba miejsca | potok po promocji publicznej (`nexus-wydania migruj <id> --srodowisko produkcja --faza data` → `uslugi migruj`) | zapis postępu w tabeli migracji składnika; przerwanie i wznowienie bez skutków |
| `contract` (usuwające) | dopiero gdy **żadna** wersja w zamkach `rejestr/ekosystem/kanaly/produkcja-poprzednie/1…5` ani w `rejestr/skladniki/<id>/kanaly/wewnetrzna-poprzednie/1…5` nie czyta usuwanych obiektów | potok po promocji publicznej wersji, która ją niesie, nie wcześniej niż po 7 dniach od wersji `expand` | manifest z migracją `contract` ma `rollback_floor` = pierwsza wersja niezależna od usuwanych obiektów; potok skraca listy poprzednich do wersji ≥ `rollback_floor` i zapisuje to w dzienniku |

Wykonanie migracji to polecenie składnika zadeklarowane w `nexus-release.toml [migrations] command` (np. `alembic upgrade <id>` albo własne narzędzie składnika), uruchamiane przez jednostkę `platforma` `danaco-nexus-<id>-migracje[-<przyrostek środowiska>].service` z `NEXUS_WERSJA=<w>` (rolą migracji składnika — rozdziały „Pozostałe konwencje” i „Kto przestawia dowiązanie środowiska”), z katalogu `pliki/` wersji (wzorzec `deploy/nexus-cli.sh schemat --indeksy`, `README.md` w. 489–491).

### 2.8 Klienci natywni i rozszerzenie — miejsce w potoku

Decyzja o stosie klientów należy do tematu „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” (`solutions/09-r09.md`). Potok daje miejsce niezależne od tej decyzji:

| Element | Ustalenie potoku |
|---|---|
| Rodzaj artefaktu | `client` z polem `client_version` (2.6.1) i plikami pakietów w `pliki/pobieranie/` + `MANIFEST.json` (wzorzec `klienci.sh`: nazwa, rozmiar, sha256, `pominiete` z powodem) |
| Podpis pakietów | podpis platformy (certyfikat Authenticode, klucz Android, podpis rozszerzenia — decyzje właściciela) w potoku wydań na serwerze (konto `nexus-wydania`); bez podpisu — klient pominięty z powodem, niepodpisany pakiet nie trafia do rejestru (wzorzec `README.md` w. 349–353) |
| Kanały aktualizacji | serwer Omaha Nexus One (`nexus-infra/update-server`, kanały `stable`, `beta`, `dev`, rollout 0–100%, rollback — `catalog.go` w. 56, `publish.go`) jako wzór dla wszystkich klientów aktualizowanych przez Nexus |
| Odwzorowanie etapów na kanały | przedsionek repozytorium → `dev` (po `platform.release.staged` z zielonym dymem); produkcja wewnętrzna → `beta` (po `platform.release.promoted`; `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu”: odbiorca `one`); produkcja publiczna → `stable` (po `platform.ecosystem.promoted`, gdy składnik klienta jest w `changed_components`) z rolloutem 10% → 50% (po 24 h) → 100% (po kolejnych 24 h) przez `update-server catalog rollout --catalog <plik> --app <appId> --channel stable --version <wersja> …` |
| Cofnięcie klienta | `rollback_allowed` Omahy + `targetversionprefix`; cofnięcie ekosystemu nie cofa klientów zainstalowanych — zamek przechowuje `clients.<id>.min_api_contract`, a usługi zachowują zgodność z najstarszym klientem w kanale `stable` (kontrola: `requires` klienta spełnione przez `provides` usług docelowych) |
| `/pobierz` | serwowanie paczek z wersji (wzorzec `NEXUS_POBIERANIE_Z_WYDANIA`, `README.md` w. 368–376) |
| Sklepy (Google Play, App Store, Microsoft Store) | poza potokiem do decyzji tematu „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”; potok udostępnia podpisany pakiet w rejestrze |

### 2.9 Sekrety potoku i środowisk, uprawnienia kont potoku

| Sekret | Gdzie | Kto czyta | Zasada |
|---|---|---|---|
| Sekrety środowisk (bazy, Stripe, OIDC, SMTP, Valkey, Qdrant) | `aplikacja/srodowiska/<s>/<id>/sekrety/` (0700 root, pliki 0600, `LoadCredential` — rozdział „Sekrety: miejsca i rotacja”) | usługi środowiska | nigdy w artefakcie (w repozytorium tylko `*.env.example`), nigdy w kontroli jakości; konto `nexus-potok` nie ma do nich dostępu |
| Klucz prywatny podpisu rejestru | `/etc/danaco/secrets/danaco-nexus-2.0/pipeline/secrets/release-signing.key` (0600, `nexus-potok`; rozdziały „Sekrety: miejsca i rotacja” i „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) | `nexus-wydania przyjmij` | nigdy dostępny dla kontroli jakości (`InaccessiblePaths=/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline`); rotacja co 12 miesięcy z okresem dwóch kluczy publicznych w `rejestr/klucze/` |
| Poświadczenie GitHub (zapis) | `gh auth` konta wykonującego scalenie kroku | `repozytorium/wydania/budowa/wyslij-element.sh` (wypchnięcie `main` `DanacoGroup/danaco-nexus-2.0`) | nigdy w kontroli jakości ani w artefakcie |
| Konta testowe dymu i E2E | pliki `dym-konto-*.env` środowiska (0600), jedyne pliki środowisk czytelne dla `nexus-potok` (rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) | test dymny, E2E | hasło nie trafia do argumentów procesów ani dzienników (wzorzec `dym.sh` w. 14) |
| Klucze podpisu klientów (Authenticode, Android) | `/etc/danaco/secrets/danaco-nexus-2.0/runners/release-secrets/` (0700 `nexus-wydania`, pliki 0600; niedostępne dla `nexus-ci` — rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) | podpis klienta w potoku wydań | tylko przy budowie artefaktu z `main`; nigdy w kontroli jakości gałęzi kroku |
| Odczyt rejestru pakietów | brak sekretu: Verdaccio `127.0.0.1:4873` i indeks `127.0.0.1:4874` słuchają tylko na pętli zwrotnej, odczyt bez poświadczeń (`architektura-nexus.md`, załącznik „Rejestr pakietów”) | `pnpm`, `npm`, `uv` w kontroli jakości i budowie | dostęp spoza serwera wyłącznie tunelem SSH |
| Publikacja w rejestrze pakietów | poświadczenie użytkownika Verdaccio `nexus-wydania` w `/etc/danaco/secrets/danaco-nexus-2.0/pipeline/secrets/verdaccio.npmrc` (0600, `nexus-potok`); indeks PEP 503 — zapis plików przez `nexus-potok` | `nexus-wydania przyjmij`, `promuj`, `wewnetrzna cofnij` | kontrola jakości nie ma poświadczenia publikacji i nie może opublikować pakietu |
| Sekrety GitHuba | — | — | **brak**; GitHub służy wyłącznie jako zdalne repozytorium, bez przepływów i sekretów `secrets.*` (wszystko po stronie serwera) |

Uprawnienia kont, na których działają kontrola jakości i budowa (wymagania do `platforma`, który projektuje konta i jednostki):

| Uprawnienie | `nexus-ci` | `nexus-wydania` |
|---|---|---|
| `sudo` | nie | nie |
| odczyt `/danaco-nexus/danaco-programs` | tak | tak |
| dostęp do `/danaco-nexus/danaco-projects/danaco-nexus-2.0/nexus-<id>/<przedsionek|produkcja>` (środowiska, konfiguracja, sekrety, dane), `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline` (`InaccessiblePaths` — rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) | nie | nie |
| zapis `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/incoming/{robocze,gotowe}/` (grupa `nexus-przyjecia`) | nie | tak |
| odczyt wersji składników `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/*/versions/` (grupa `nexus-rejestr-odczyt`; testy N−1 i porównanie OpenAPI na wersji wskazanej przez `kanaly/wewnetrzna`) | tak | tak |
| odczyt rejestru pakietów `http://127.0.0.1:4873/` i `http://127.0.0.1:4874/simple/` (porty poza zakresami blokowanymi przez reguły `nftables` z rozdziału „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) | tak | tak |
| PostgreSQL | klaster testowy CI `danaco-nexus-2-postgres-ci` (port 5435, rola `nexus_ci` z `CREATEDB`; osobna baza na proces xdist) | jak `nexus-ci` |
| sieć | wychodząca HTTPS do rejestrów pakietów; na pętli zwrotnej odrzucone porty usług i baz (`nftables`: 5433, 5434, 5436, 6335–6356, 8000–8999, 9180, 9200–13999 — rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) | jak `nexus-ci` |
| limity | pamięć i CPU na zadanie (wartości `platforma`), czas zadania 45 min (Chromium: osobno) | jak `nexus-ci` |
| katalog roboczy | jednorazowy na zadanie, usuwany po zadaniu | jak `nexus-ci` |

Uprawnienia konta potoku `nexus-potok` (wykonuje przyjęcie, przedsionki, promocje; zaprojektowane w rozdziale „Potok i runnery: konta, jednostki, rejestr, klaster testowy”): zapis kanałów rejestru, `potok/sekrety/`, `potok/robocze/`; `sudo -n` wyłącznie dla `danaco-nexus-rejestr-utrwal`, `nexus-platform uslugi przelacz`, `nexus-platform uslugi migruj`, `nexus-platform caddy wdroz`, `danaco-nexus-rejestr-usun`; bez dostępu do katalogów środowisk poza plikami `dym-konto-*.env`. Nakładka `danaco-nexus-rejestr-utrwal` (część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”) wykonuje także dowiązania twarde do poprzedniej wersji (`--link-dest`) i utrwalenie wersji ekosystemu (`--ekosystem <we>`).

### 2.10 Interfejsy

#### 2.10.1 Polecenia (`nexus-wydania`, pakiet `nexus_wydania` w `repozytorium/wydania/pipeline`)

| Polecenie | Wejście | Wyjście / kod |
|---|---|---|
| `kontrola [--profil …] [--lokalnie]` | katalog repozytorium | `raport-kontroli.json`; 0 zielona, 1 czerwona |
| `kontrola free-bez-ai` | blokady i konfiguracja repozytorium, `free-bez-ai.json` z wersji `wewnetrzna` składnika `platform` | lista trafień; 0/1 |
| `pakiet sprawdz-wersje` / `pakiet indeksuj` / `pakiet proba <id>` / `pakiet aktualizuj <nazwa> <wersja>` | pakiety z `[[packages]]`, Verdaccio `127.0.0.1:4873`, indeks `127.0.0.1:4874`, `wydane.jsonl` | kontrola 29 / indeks PEP 503 (`index.html` z `#sha256=`, `data-yanked`) / próba instalacji i konsumentów / gałąź `aktualizacja/<nazwa>` w repozytoriach konsumentów |
| `ekosystem rejestr aplikacje\|rozszerzenia` | zamek, wersje składników, schematy `nexus-platform/contracts/` | `registry/apps.{preview,production}.json`, `registry/extensions.json`; 0/1 |
| `akceptacja website <wersja> --cytat <tekst>` (`architektura-witryna.md`, rozdział „Porównanie treści 1:1 i akceptacja właściciela (krok obowiązkowy)”) | wersja witryny, decyzja właściciela | `rejestr/skladniki/website/akceptacje/<wersja>.json`; wpis `akceptacja` w `operacje.jsonl`; 1 gdy wersja nie istnieje |
| `artefakt zbuduj` | repozytorium po kontroli jakości | `artefakt.tar.zst`, `manifest.json`, `sbom.cdx.json` |
| `przyjmij --wszystkie` / `przyjmij <katalog>` | `rejestr/przyjecia/gotowe/` | wersja w `rejestr/skladniki/<id>/wersje/<wersja>/`; `platform.release.accepted`; 1 odmowa z powodem (`platform.release.rejected`) |
| `przedsionek <id> [<wersja>]` | wersja | `kanaly/przedsionek` + `uslugi przelacz --srodowisko przedsionek`; `platform.release.staged` |
| `promuj <id> [--teraz]` | przedsionek repozytorium | `kanaly/wewnetrzna`, `latest` pakietów, `wydane.jsonl`; `platform.release.promoted`; aktualizacja zamka ekosystemu |
| `wewnetrzna cofnij <id> [N \| --do <wersja>]` | rejestr | `kanaly/wewnetrzna` ← `wewnetrzna-poprzednie/N` albo dowolna przechowywana wersja (`architektura-nexus.md`, rozdział „Model wdrożeń (zgodność z Vercel)”), nie starsza niż `rollback_floor`; wycofanie pakietów; wpis `cofniecie` (zdarzenie — 2.10.2) |
| `ekosystem sprawdz [<zamek>]` | `components.lock.json` | `unsatisfied`, `package_mismatches`; 0/1 |
| `ekosystem aktualizuj <id> <wersja>` | zdarzenie `platform.release.promoted` | wpis aplikacji w zamku ekosystemu (`materialy/potok/wydania/ecosystem/`) |
| `ekosystem zloz` | zamek ekosystemu | `rejestr/ekosystem/wersje/<we>.tmp/` |
| `ekosystem test <we>` | wersja ekosystemu | `rejestr/ekosystem/kanaly/test`; `platform.ecosystem.staged` |
| `ekosystem promuj` | `kanaly/przedsionek` ekosystemu | `rejestr/ekosystem/kanaly/produkcja`; `platform.ecosystem.promoted` |
| `ekosystem cofnij [N]` / `ekosystem cofnij --skladnik <id> [--do <wersja>]` | rejestr | `kanaly/produkcja`; `platform.ecosystem.rolled_back` / `platform.component.rolled_back` |
| `migruj <id> --srodowisko <s> --faza expand\|data\|contract` | wersja | wywołanie `nexus-platform uslugi migruj`; wpis `migracja` |
| `wersje [--json]` | rejestr | co gdzie stoi: kanały składników i ekosystemu, dowiązania środowisk (następca `wersje.sh`) |
| `sprzataj [--wykonaj]` | rejestr | lista / usunięcie przez kosz (`sudo -n /usr/local/sbin/danaco-nexus-rejestr-usun`) |
| `repozytorium zaloz <id>` / `sprawdz` / `aktualizuj-szablon` | szablon | repozytorium lokalne / dryf / aktualizacja szablonu w repozytoriach wewnętrznych aplikacji |

#### 2.10.2 Zdarzenia (katalog `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu”; koperta — załącznik „Koperta zdarzeń i publikacja”; transport — temat „Wspólne dane i synchronizacja”; do czasu szyny — skrzynka `rejestr/dziennik/zdarzenia.jsonl`)

Potok publikuje zdarzenia `platform.*` **wyłącznie z katalogu `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu”** — osobny typ na etap; pola `stage`, `previous_version`, `lock_digest` nie występują. Schematy `data`: `nexus-platform/contracts/zdarzenia/<type>.v1.json` (krok „Kontrakty wspólne w nexus-platform/contracts”).

| `type` | Kiedy (potok) | `data` (v1, pola `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu”) | Polecenie | Odbiorcy (`architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu”) |
|---|---|---|---|---|
| `platform.release.accepted` | wersja przyjęta do rejestru (2.6.3 krok 7) | `component`, `version`, `commit`, `pull_request`, `artifact_sha256` | `przyjmij` | `platforma` (panel), obserwowalność ekosystemu Nexus |
| `platform.release.rejected` | przesyłka odrzucona przy przyjęciu | `component`, `run_id`, `reason` | `przyjmij` | `platforma`, obserwowalność ekosystemu Nexus |
| `platform.release.staged` | wersja w przedsionku repozytorium, test dymny wykonany (także nieudany) | `component`, `version`, `smoke` {`health`, `login`, `probes`} z wartościami `ok`/`failed` (dla składnika wyłącznie `package`: `health` i `login` = `null`, `probes` = wyniki próby instalacji i konsumentów), `url` | `przedsionek` | `platforma` |
| `platform.release.promoted` | wersja w kanale `wewnetrzna` | `component`, `version`, `previous`, `observation_minutes` | `promuj` | potok (aktualizacja zamka), `platforma`, `one` (kanał `beta`), obserwowalność ekosystemu Nexus |
| `platform.ecosystem.staged` | wersja ekosystemu w przedsionku ekosystemu, E2E i kontrakty wykonane | `ecosystem_version`, `changed_components`, `e2e` {`collected`, `passed`}, `contracts` | `ekosystem test` | `platforma`, `witryna`, `one`, obserwowalność ekosystemu Nexus |
| `platform.ecosystem.promoted` | wersja ekosystemu w produkcji publicznej | `ecosystem_version`, `previous`, `changed_components`, `migrations_applied` | `ekosystem promuj` | `platforma`, `witryna` (operacje SEO), `one` (kanał `stable` z rolloutem), obserwowalność ekosystemu Nexus |
| `platform.ecosystem.rolled_back` | cofnięcie całości produkcji publicznej | `from`, `to`, `reason`, `initiator` | `ekosystem cofnij [N]`, cofnięcie automatyczne w `ekosystem promuj` | `platforma`, `home`, temat „Obserwowalność ekosystemu Nexus” |
| `platform.component.rolled_back` | cofnięcie jednego składnika w produkcji publicznej | `component`, `from`, `to`, `ecosystem_version`, `reason` | `ekosystem cofnij --skladnik` | `platforma`, `home`, temat „Obserwowalność ekosystemu Nexus” |

Wartości `reason` w zdarzeniach cofnięcia (`architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu”): `smoke_test_failed`, `observation_failed`, `operator`. Wartości `initiator`: `pipeline` albo identyfikator konta operatora z RBAC części „Usługi serwera, środowiska, izolacja, panel operatora”. Koperta: `source` = `nexus-platform/<proces>`, `subject` = `null`, `request_id` = `null` dla przebiegów potoku albo `X-Request-Id` wywołania API operatora (2.10.3).

Przykład (cofnięcie jednego składnika):

```json
{
  "id": "0193a1b2-c3d4-7e5f-8a9b-0c1d2e3f4a5b",
  "type": "platform.component.rolled_back",
  "data_version": 1,
  "source": "nexus-platform/potok",
  "subject": null,
  "time": "2026-11-20T11:02:41Z",
  "request_id": "5b7c2d10-8e4f-4a1b-9c3d-2e1f0a9b8c7d",
  "data": {
    "component": "identity",
    "from": "20261118-142233-9c0d11aa",
    "to": "20261101-090000-11aa22bb",
    "ecosystem_version": "20261120-110241-a81d77b0",
    "reason": "operator"
  }
}
```

Fakty potoku bez typu w katalogu — wyłącznie wpisy `rejestr/dziennik/operacje.jsonl` (panel `platforma` czyta je przez API 2.10.3):

| Fakt | Wpis `operacje.jsonl` | Uwagi |
|---|---|---|
| test dymny (każdy) | `dym` (`component`, `version`, `srodowisko`, `health`, `login`, `probes`, `url`) | dla `przedsionek` ta sama treść co `staged`; dla `test` i `produkcja` jedyny zapis wyniku dymu pojedynczego składnika |
| obserwacja | `obserwacja` (`component` albo `ecosystem_version`, `minutes`, `health_failures`, `error_rate`) | — |
| migracja | `migracja` (`component`, `version`, `srodowisko`, `phase`, `id`) | — |
| odmowa promocji (nie przyjęcia) | `odmowa` (`component`, `version`, `stage`, `reason`) | pole `stage` w dzienniku operacji zostaje — dziennik nie jest kontraktem szyny |
| akceptacja witryny | `akceptacja` (`wersja`, `sha256_mapy_pokrycia`, `zapisal`) | — |
| cofnięcie przedsionka repozytorium | `cofniecie` (`component`, `from`, `to`, `srodowisko`) | katalog nie przewiduje zdarzenia |
| cofnięcie kanału `wewnetrzna` | `cofniecie` (`component`, `from`, `to`, `kanal`) | `platform.component.rolled_back` z `ecosystem_version: null` (decyzja „Cofnięcie kanału `wewnetrzna` ogłasza `platform.component.rolled_back`”) |
| tryb pilny, obejście | `pilne` (`kto`, `powod`) | — |

#### 2.10.3 API dla panelu operatora

Panel operatora (`platforma`) czyta stan potoku przez API usługi `nexus-platform` (prefiks `/api/platform/v1/`, błędy RFC 9457, `X-Request-Id`; zakres OIDC `nexus.platform` i rola operatora z RBAC `platforma`):

| Metoda i trasa | Opis |
|---|---|
| `GET /api/platform/v1/components` | składniki z wersjami w kanałach `przedsionek`, `wewnetrzna`, w zamkach kanałów ekosystemu `test` i `produkcja` oraz dowiązania środowisk |
| `GET /api/platform/v1/components/{id}/versions` | wersje składnika (manifest bez sum plików) |
| `GET /api/platform/v1/ecosystem/versions` | wersje ekosystemu, kanały, wyniki E2E i obserwacji |
| `GET /api/platform/v1/events?since=` | dziennik zdarzeń i operacji potoku |
| `POST /api/platform/v1/ecosystem/rollback` | cofnięcie całości (`{"to": "<wersja>"}`) albo składnika (`{"component": "<id>", "to": "<wersja>"}`); 409 przy zajętej blokadzie, 422 przy naruszeniu `rollback_floor` lub kontraktów |

### 2.11 Model danych

Potok przechowuje stan w plikach rejestru (źródło prawdy) — bez bazy. Klucze:

| Obiekt | Plik | Klucz | Pola kluczowe |
|---|---|---|---|
| Wpis kontroli jakości i wydania | `repozytorium/wydania/config/repositories.toml` | `id` | `repository` (element aplikacji), `layer`, `kinds`, `profiles`, `runner_group` |
| Wersja składnika | `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/versions/<wersja>/manifest.json` (obok `pliki/`) | (`component`, `version`) | 2.6.2 |
| Wersja w środowisku | dowiązanie `/danaco-nexus/danaco-projects/danaco-nexus-2.0/nexus-<id>/<srodowisko>/aplikacja` (bez list poprzednich — historia w kanałach) | (`srodowisko`, `component`) | cel dowiązania; zapis wyłącznie `uslugi przelacz` (`platforma`) |
| Kanały składnika | dowiązania `rejestr/skladniki/<id>/kanaly/{przedsionek,wewnetrzna}`, `kanaly/{przedsionek,wewnetrzna}-poprzednie/1…5`, blokada `potok/robocze/blokady/przedsionek/<id>.blokada` | (`component`, `kanal`) | cel dowiązania |
| Wersja ekosystemu | `rejestr/ekosystem/wersje/<wersja>/components.lock.json` | `ecosystem_version` | 2.7.1 |
| Kanały ekosystemu | dowiązania `rejestr/ekosystem/kanaly/{test,produkcja}`, `kanaly/{test,produkcja}-poprzednie/1…5`, blokady `potok/robocze/blokady/{test,produkcja}.blokada` | `kanal` | cel dowiązania |
| Pakiet | Verdaccio (`/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/rejestry/npm/`), indeks `rejestr/pakiety/python/simple/<nazwa>/`, wykaz `rejestr/pakiety/wydane.jsonl` | (`ecosystem`, `name`, `version`) | suma, `component_version`, `layer`, `withdrawn` |
| Akceptacja witryny | `rejestr/skladniki/website/akceptacje/<wersja>.json` | `wersja` | `skladnik`, `sha256_mapy_pokrycia`, `sha256_zestawienia`, `data`, `zapisal`, `decyzja_wlasciciela` (`architektura-witryna.md`, rozdział „Porównanie treści 1:1 i akceptacja właściciela (krok obowiązkowy)”) |
| Zdarzenie | wiersz `rejestr/dziennik/zdarzenia.jsonl` | `id` (UUID) | koperta `architektura-nexus.md`, załącznik „Koperta zdarzeń i publikacja” |
| Operacja | wiersz `rejestr/dziennik/operacje.jsonl` | (`time`, `rodzaj`) | rodzaje z 2.10.2 |
| Wyjątek skanera | `osv-scanner.toml` w repozytorium | `id` podatności | `ignoreUntil`, `reason` |

Retencja (model Vercel, `architektura-nexus.md` rozdz. 15.6): zostaje każda wersja wskazana przez dowiązanie środowiska, dowolny kanał składnika i jego `*-poprzednie/1…5` albo przez zamek dowolnej wersji ekosystemu z kanałów `test`, `produkcja` i ich `*-poprzednie/1…5`; ponadto każda wersja, która była w kanale `wewnetrzna` albo w produkcji ekosystemu w ostatnich 90 dniach, i zawsze 20 ostatnich wersji kanału `wewnetrzna` — wszystkie dostępne dla `wewnetrzna cofnij --do`; wersje wyłącznie przedsionkowe i podglądy PR — 14 dni; reszta — `sprzataj --wykonaj` (jednostka `danaco-nexus-rejestr-sprzataj.timer`, raz na dobę) przez nakładkę `danaco-nexus-rejestr-usun` (kosz serwera). Pakiety w Verdaccio i indeksie PEP 503 nie są usuwane (konsumenci z blokadami); wersje pakietów, które nie trafiły do `wydane.jsonl` w 30 dni od przyjęcia, dostają `npm deprecate` i `data-yanked`. Wersje ekosystemu `<we>.tmp` starsze niż 7 dni — do kosza.

### 2.12 Zależności

| Od | Co | Kierunek |
|---|---|---|
| `platforma` (platforma eksploatacyjna) | środowiska uruchomieniowe (przedsionek repozytorium, przedsionek ekosystemu, produkcja), jednostki, konta (`nexus-ci`, `nexus-wydania`, `nexus-build`, `nexus-potok`), bazy przedsionków, polecenia `nexus-platform uslugi przelacz`, `uslugi migruj`, `uslugi port`, `caddy renderuj`, `caddy wdroz`, nakładki `danaco-nexus-rejestr-utrwal` i `danaco-nexus-rejestr-usun`, usługa Verdaccio `danaco-nexus-npm` i `file_server` indeksu PEP 503 na 4874 (krok „Rejestr pakietów” planu `plan-wykonawczy-platforma.md`), DNS | potok wymaga |
| `architektura-home.md` (`nexus-home`) | układ `nexus-home/kod/panel-konta`; zamek ekosystemu, `obserwacja.toml` i wynik budowy w `materialy/potok/wydania/ecosystem/`, E2E przekrojowe w `repozytorium/testy-e2e` (poza `nexus-home/kod`) | potok wymaga |
| `architektura-tozsamosc.md` (`nexus-identity`) | konta testowe środowisk, przepływ OIDC z PKCE dla testu dymnego, kontrakt `identity.oidc`, zdarzenia `identity.*` w E2E | potok wymaga |
| `architektura-platnosci.md`, części „Model uprawnień Free/Premium” i „Płatności, kredyty i rozliczenia” | kontrakt `billing.entitlements`, odpowiedź 402, plan konta testowego | potok wymaga |
| `architektura-design.md` (`nexus-design`) | rodzaj `package`: pakiety `@nexus/design-*` w Verdaccio (2.6.6), wersja główna powłoki jednakowa w ekosystemie (`same_major`), kontrakt `design.shell`; ikony i lista `placement` dla walidacji rejestrów | potok obsługuje |
| `architektura-witryna.md` (`nexus-website`) | witryna jako składnik `web` (`inputs`, `content_only`), LanguageTool, Lighthouse 100, `mapa-pokrycia.csv` w `kontrola/porownanie/` wersji, akceptacja w `rejestr/skladniki/website/akceptacje/` i `website-cennik-zgodny` jako warunki | potok obsługuje i egzekwuje |
| `architektura-home.md`, `architektura-tozsamosc.md`, `architektura-platnosci.md` części „Model uprawnień Free/Premium” i „Płatności, kredyty i rozliczenia”, krok „Kontrakty wspólne w nexus-platform/contracts” (pakiety kontraktów) | pakiety `@nexus/preferences-client`, `nexus-identity-client`, `nexus-entitlements`, `nexus-billing-client`, `nexus-api-contracts` i ich odpowiedniki `@nexus/*` | potok publikuje i przypina |
| `architektura-nexus.md` (rejestry, lista Free bez AI, rejestr pakietów) | schematy `rejestr-aplikacji.schema.json`, `premium-extensions.schema.json`, `rozszerzenia.schema.json`, `free-bez-ai.json`, katalog zdarzeń `platform.*` (załącznik „Katalog zdarzeń fundamentu”), wersje narzędzi (załącznik „Wersje narzędzi”), rejestr pakietów (załącznik „Rejestr pakietów”), konwencja środowisk (załącznik „Konwencja środowisk”) | potok waliduje, publikuje i stosuje |
| (migracja z Nexusa 1.0 – poza planem 2.0) (migracja) | przełączenie Caddy ze starej witryny i okna migracji danych zsynchronizowane z promocją ekosystemu | potok udostępnia polecenia i blokadę |
| `architektura-nexus.md`, załącznik „Kontrakty wspólne — treść pełna” | kontrakty wspólne i ich wersje | potok testuje |
| temat „Wspólne dane i synchronizacja” | szyna zdarzeń | potok publikuje |
| temat „System projektowy i nawigacja między aplikacjami” | adresy aplikacji (ścieżki albo poddomeny) | wpływa na `web.mount` i adresy przedsionków repozytoriów |
| temat „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” | stos klientów, sklepy | wpływa na rodzaj `client` |
| temat „Obserwowalność ekosystemu Nexus” | metryki i dzienniki dla obserwacji | do czasu wdrożenia tego tematu — gotowość `smoke.ready` (`/health/ready`), `nexus-doctor` i dziennik serwera Caddy |
| GitHub | zdalne repozytorium `DanacoGroup/danaco-nexus-2.0` (kopia kodu poza serwerem; PR tylko dla `platforma/`, `umowy/`, `wydania/`, `testy-e2e/`, `dokumentacja/`) | zewnętrzne |

### 2.13 Przechodzi / wydzielić / zbudować / wygasić

| Źródło | Docelowo | Działanie |
|---|---|---|
| `danaco-nexus/deploy/wydania/uklad.sh` (`przestaw`, `poprzednie`, `zapisz_poprzednie`, `bez_powtorzen`) | `nexus-platform/potok/nexus_wydania/dowiazania.py` | przechodzi (przepisanie na Pythona z testami) |
| `deploy/wydania/cofnij.sh` | `nexus_wydania/kanaly.py` (`cofnij`) | przechodzi |
| `deploy/wydania/wypchnij.sh` (warunki promocji, test dymny, cofnięcie automatyczne, tag, powiadomienie) | `nexus_wydania/promocja.py` | przechodzi z poprawkami audytu |
| `deploy/wydania/zbuduj.sh` (kroki kontroli jakości, manifest, utwardzenie, `.venv` z blokady) | `nexus_wydania/kontrola/`, `nexus_wydania/artefakt.py`, `nexus_wydania/rejestr.py` | wydzielić: część wspólna do `nexus-platform`, część specyficzna Nexus AI (programy narzędzi, prerender, katalog narzędzi) zostaje w repozytoriach składników jako kontrole własne w `nexus-release.toml` |
| `deploy/wydania/kontrola-liczby-testow.py`, `zgodnosc-blokady.py` | `nexus_wydania/kontrola/liczba_testow.py`, `zgodnosc_blokady.py` | przechodzi (+ parsery vitest, `node --test`, `go test`) |
| `deploy/wydania/dym.sh` | `nexus_wydania/dym.py` | przechodzi uogólniony (próby z manifestu, logowanie OIDC obowiązkowe) |
| `deploy/wydania/dym-izolacji.py` | `repozytorium/testy-e2e/izolacja/` | przechodzi jako E2E przekrojowe |
| `deploy/wydania/klienci.sh`, `testy-klientow.sh` | `nexus_wydania/klienci.py` + kontrole profilu node | przechodzi |
| `deploy/wydania/sprzataj.sh`, `wersje.sh` | `nexus_wydania` (`sprzataj`, `wersje`) | przechodzi |
| `deploy/wydania/kopia-budowy.sh` | — | wygasić po przeniesieniu (kontrola jakości biegnie w drzewie roboczym gałęzi kroku) |
| `deploy/wydania/przedsionek-zaloz.sh`, `*.env.example` | `platforma` | nie należy do potoku |
| `deploy/wydania/witryna/*.patch`, `danaco-nexus-pl/wydania/*.sh` | `nexus_wydania` (witryna jako składnik `web`) | wygasić po przeniesieniu witryny |
| przepływ GitHub Actions `ci.yml` (Nexus AI) | kontrola jakości na serwerze (`repozytorium/wydania/budowa/kontrola-kroku.sh`) | zastąpić |
| przepływ GitHub Actions `main-z-pr.yml` | — | wygasić (aplikacje nie mają PR; pochodzenie z `main` sprawdza przyjęcie) |
| Nexus Mail `release.yml` (release-please, GHCR, Trivy, cosign) | — | wygasić; zostaje wzorzec Trivy i podpisu |
| Plan `architektura-design.md` „publikacja `@nexus/nexus-*` do GitHub Packages z CI (`--provenance`, `NPM_TOKEN`)” | Verdaccio `danaco-nexus-npm` (`architektura-nexus.md`, załącznik „Rejestr pakietów”, `architektura-design.md`), publikacja wyłącznie przez `nexus-wydania przyjmij`, `latest` po promocji do `wewnetrzna` | zastąpić; release-please wygasa razem z GitHub Actions, wersję pakietu podnosi krok |
| `nexus-ai/deploy/caddy/danaco-nexus.caddy`, fragmenty Caddy w artefaktach (pierwsza wersja `platforma`: `caddy_fragment`) | rejestr składników `platforma` + `nexus-platform caddy renderuj`/`caddy wdroz` | nie przechodzi do potoku — jedno źródło tras po stronie `platforma` |
| Nexus Mail `ci.yml` (pnpm, Rust, `openapi:check`) | profil node/rust kontroli jakości; `openapi:check` → kontrola 19 | przechodzi |
| Nexus One `security.yml` (semgrep, gitleaks) | kontrole 3 i 7 | przechodzi |
| Nexus One `release-linux.yml` (runner `nexus-build`) | budowa Chromium w potoku wydań na serwerze (konto `danaco-nexus-build`) | przechodzi bez GitHub Actions |
| Nexus One `nexus-infra/update-server` | składnik `one` (usługa) + kanały klientów 2.8 | przechodzi (własność `one`, użycie przez potok) |
| wersje płaskie monolitu Nexusa 1.0 (`zrodla-z-nexus-1-0.md`) | — | poza planem 2.0: przeniesienie Nexus AI na nowy potok usunięte decyzją właściciela 07.10.2026 |
| — | rejestr, przyjęcie z podpisem, kontrakty, budowa główna, E2E przekrojowe, obserwacja, cofnięcie składnika | zbudować od nowa |

### 2.14 Bezpieczeństwo i limity

| Obszar | Ustalenie |
|---|---|
| Łańcuch dostaw | artefakt tylko z commita `main` repozytorium wewnętrznego aplikacji po zielonej kontroli jakości wszystkich części, sprawdzone po stronie serwera; sumy i podpis sprawdzane przy każdym przestawieniu; wersje root bez zapisu; kontrola cykliczna integralności (wzorzec `integralnosc_wydania.py`) obejmuje wszystkie wersje wskazane przez kanały |
| GitHub | wyłącznie zdalne repozytorium; bez przepływów GitHub Actions i sekretów GitHuba; kontrola 15 sprawdza przepływy, gdyby się pojawiły |
| Narzędzia kontroli jakości | kontrola jakości korzysta z programów serwera (`/danaco-nexus/danaco-programs`); pobieranie binarek tylko z sumą SHA-256 (wzorzec gitleaks i osv w łatkach audytu) |
| Izolacja kontroli jakości | kontrola jakości bez sudo, bez dostępu do środowisk i sekretów; gałąź kroku bez zapisu do rejestru |
| Free bez AI | kontrola jakości 6 we wszystkich repozytoriach spoza warstwy 3 z jedną listą `free-bez-ai.json`; kontrola `consumes` w budowie głównej; E2E: konto Free dostaje 402 z API Premium, nie widzi punktów rozszerzeń i nie wysyła żądań do warstwy 3 |
| Podstawienie pakietu (dependency confusion) | Verdaccio bez łącza do npmjs.org dla `@nexus/*` (`architektura-nexus.md`, załącznik „Rejestr pakietów”), `.npmrc` kierujący zakres `@nexus` na `127.0.0.1:4873`, indeks Pythona `explicit = true` z `[tool.uv.sources]`; kontrola 28: brak `registry.npmjs.org/@nexus` w blokadach i suma każdego pakietu wewnętrznego = `wydane.jsonl`; publikacja wyłącznie z konta `nexus-potok` |
| Rejestry aplikacji i rozszerzeń | wyłącznie z wersji składników przypiętych w zamku, walidacja schematem i regułami `architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”; działanie Premium zarejestrowane przez składnik spoza warstwy 3 = kontrola jakości czerwona |
| Limity | artefakt ≤ 2 GB (odmowa przyjęcia powyżej; wyjątek `one` — pakiety Chromium ≤ 4 GB); kontrola jakości gałęzi kroku ≤ 15 min (cel), limit 30 min; wydanie ≤ 45 min; obserwacja 30 min; oczekiwanie na blokadę 900 s; równoległe zadania: 4 `nexus-ci`, 2 `nexus-wydania`, 1 `nexus-build` |
| Dziennik | każda odmowa, tryb pilny, obejście, akceptacja, cofnięcie — wpis w `dziennik/operacje.jsonl` z nazwą zlecającego; cofnięcia produkcji publicznej także jako zdarzenia `platform.ecosystem.rolled_back` / `platform.component.rolled_back` |

## 5. Rozwiązanie — potok repozytoriów i wydań

### 5.1 Problem

Dziś istnieją trzy niezależne sposoby wydawania: Nexus AI (`deploy/wydania`, kontrola jakości na serwerze + CI na runnerach GitHub o innym zakresie), witryna (`danaco-nexus-pl/wydania`, ten sam wzorzec skopiowany), Nexus Mail i Nexus One (CI na GitHubie, wydania jako obrazy GHCR albo pakiety Chromium, bez przedsionka na serwerze). Nexus 2.0 ma 16 aplikacji (26 składników) i jeden ekosystem; bez wspólnego potoku powstałoby 16 odmian, a jakość ekosystemu zależałaby od najsłabszej.

### 5.2 Rozwiązanie w skrócie

1. **Jedno narzędzie**: `nexus-wydania` (`repozytorium/wydania`) — wzorzec `deploy/wydania` przeniesiony na Pythona z testami, z poprawkami audytu 06.
2. **Jedna kontrola jakości** na serwerze danaco-nexus (te same programy i ten sam Python 3.12.14 co produkcja, `requires-python = "==3.12.*"`, Node 26.8.2 — `wersje-narzedzi.toml` = `architektura-nexus.md`, załącznik „Wersje narzędzi”), uruchamiana dla każdej gałęzi kroku przez `repozytorium/wydania/budowa/kontrola-kroku.sh`; 32 kontrole z progami, w tym „Free bez AI” z jedną listą `free-bez-ai.json`; na `main` zawsze pełne testy z kontrolą liczby.
3. **Produkcja wewnętrzna na serwerze**: niezmienne, podpisane wersje składników w jedynym miejscu artefaktów `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/versions/<wersja>/files/` (`architektura-nexus.md`, załącznik „Konwencja środowisk”, rozdz. 5.2), kanały `kanaly/przedsionek` i `kanaly/wewnetrzna` z listami poprzednich; środowiska mają tylko dowiązanie `biezaca`, które przestawia `nexus-platform uslugi przelacz` (`platforma`) na polecenie potoku; przyjęcie sprawdza pochodzenie z `main`, kontrolę jakości i sumy.
4. **Rejestr pakietów** `architektura-nexus.md`, załącznik „Rejestr pakietów”: Verdaccio `danaco-nexus-npm` (`127.0.0.1:4873`, zakres `@nexus`, bez łącza do npmjs.org) i indeks PEP 503 (`127.0.0.1:4874`); publikacja tylko w przyjęciu, wydanie pakietu (`latest`, `wydane.jsonl`) tylko w promocji; pakiety przypięte w zamku ekosystemu.
5. **Dwa poziomy przedsionka**: przedsionek repozytorium (`<id>.przedsionek.danaco-nexus.pl`, środowisko `przedsionek`, kandydat na tle ekosystemu) i przedsionek ekosystemu (`test.danaco-nexus.pl`, środowisko `test`, cały zamek); oba z gotowością `smoke.ready` (`/health/ready` bez tokenu), testem dymnym z logowaniem i 30 min obserwacji.
6. **Budowa główna** z zamka ekosystemu `components.lock.json` w `materialy/potok/wydania/ecosystem/` (wpisy aplikacji), aktualizowanego wyłącznie przez potok, z testami kontraktowymi i E2E przekrojowymi; składa rejestr aplikacji i rejestr rozszerzeń Premium; trasy Caddy z jednego źródła (rejestr składników `platforma`); publikacja publiczna zmiany witryny tylko z akceptacją właściciela.
7. **Cofnięcie w sekundach** — całości (poprzedni zamek, `platform.ecosystem.rolled_back`) albo jednego składnika (zamek z jedną zmianą, `platform.component.rolled_back`), ograniczone `rollback_floor` i zgodnością kontraktów; migracje tylko expand/contract.

### 5.3 Tabela przepływu z warunkami przejścia i cofnięciem

| Etap | Wejście | Warunek przejścia dalej (maszynowy) | Kto/co wykonuje | Cofnięcie |
|---|---|---|---|---|
| 1. Gałąź kroku | gałąź kroku w `nexus-<aplikacja>/kod` | kontrola jakości zielona dla każdej części aplikacji (kontrole 1–24, 28–31 i 33, testmon wg 2.5.2) | `repozytorium/wydania/budowa/kontrola-kroku.sh` na serwerze | porzucenie gałęzi |
| 2. `main` | gałąź kroku po zielonej kontroli jakości | scalenie lokalne (bez PR); pełna kontrola jakości zielona (pełne testy, kontrola liczby, 25–27) | `repozytorium/wydania/budowa/scal-krok.sh`, potem `nexus-wydania artefakt zbuduj` | `git revert` w repozytorium wewnętrznym |
| 3. Przyjęcie | `rejestr/przyjecia/gotowe/` | commit na `main` repozytorium wewnętrznego aplikacji (`source.pull_request == null`), kontrola jakości `success` dla commita, sumy, `preview == false`, schemat manifestu 1, rozmiar ≤ limit, pakiety bez nadpisania wersji; podpis | `nexus-wydania przyjmij` (konto `nexus-potok`) → `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/versions/<wersja>/`; pakiety do Verdaccio (`next`) i indeksu PEP 503; `platform.release.accepted` | wersja nieprzyjęta (`platform.release.rejected`); nic nie zmienia się w środowiskach i kanałach |
| 4. Przedsionek repozytorium (`<id>.przedsionek.danaco-nexus.pl`, środowisko `przedsionek`) | wersja przyjęta | migracje `expand` kod 0, `uslugi przelacz` kod 0, `smoke.ready` 200 na porcie HTTP usługi (bez tokenu), `smoke.public_probes` 200, logowanie kontem testowym OK, obserwacja ≥ 30 min zielona; dla samego `package` — próba instalacji i konsumentów | `nexus-wydania przedsionek`: `kanaly/przedsionek` → wersja, `sudo -n nexus-platform uslugi migruj` i `uslugi przelacz` (`platforma`); `platform.release.staged` | `nexus-wydania przedsionek <id> <poprzednia>` (bez samoczynnego cofania — do obejrzenia); wpis `cofniecie` |
| 5. Produkcja wewnętrzna (kanał `rejestr/skladniki/<id>/kanaly/wewnetrzna`) | `kanaly/przedsionek` = `aplikacja/srodowiska/przedsionek/<id>/biezaca` | warunki 4 + podpis + ponowne sprawdzenie pochodzenia z `main` + zgodność kontraktów z kanałem `wewnetrzna` pozostałych + `consumes` w `wydane.jsonl` | `nexus-wydania promuj`; `latest` pakietów, `wydane.jsonl`; `platform.release.promoted` | `nexus-wydania wewnetrzna cofnij <id> [N]`; wpis `cofniecie`; `platform.component.rolled_back` z `ecosystem_version: null` |
| 6. Budowa główna | zmiana wpisu aplikacji w zamku ekosystemu | `ekosystem sprawdz` (zakresy, `oasdiff`, pakiety `same_major`, `consumes` bez `free-bez-ai`); złożenie: sumy i podpisy składników, `website-cennik-zgodny`, `registry/apps.*.json` i `registry/extensions.json` zgodne ze schematami i regułami `architektura-nexus.md`, załączniki „Punkty rozszerzeń Premium” i „Rejestr aplikacji”, migawki Caddy (`caddy renderuj` dla `test` i `produkcja`) przechodzą `caddy validate` | `nexus-wydania ekosystem aktualizuj`, `ekosystem zloz` → `rejestr/ekosystem/wersje/<we>.tmp/` | poprzednia wersja zamka |
| 7. Przedsionek ekosystemu (`test.danaco-nexus.pl`, środowisko `test`, kanał `rejestr/ekosystem/kanaly/test`) | wersja ekosystemu | migracje `expand`, `uslugi przelacz --zamek` każdego składnika ze zmianą, `caddy wdroz`, gotowość i dym wszystkich składników z logowaniem, E2E przekrojowe 100% (w tym „Free bez AI”: 0 żądań do warstwy 3), kontrakty (Schemathesis, oczekiwania, zdarzenia), dostępność, Lighthouse, obserwacja ≥ 30 min; utrwalenie wersji ekosystemu | `nexus-wydania ekosystem test`; `platform.ecosystem.staged` | kanał `test` ekosystemu i `uslugi przelacz` na poprzednią wersję ekosystemu (ręcznie) |
| 8. Produkcja publiczna (`danaco-nexus.pl`, środowisko `produkcja`, kanał `rejestr/ekosystem/kanaly/produkcja`) | `rejestr/ekosystem/kanaly/test` | warunki 7 + aplikacje zamka z `main` po zielonej kontroli jakości + podpisy + język witryny `sprawdzony` + `website-cennik-zgodny` + akceptacja witryny (`content_only` albo `rejestr/skladniki/website/akceptacje/<wersja>.json` z sumą mapy pokrycia); po przełączeniu dym całości z logowaniem | `nexus-wydania ekosystem promuj` (`uslugi przelacz --srodowisko produkcja`, `caddy wdroz`); `platform.ecosystem.promoted` | automatycznie przy porażce dymu: cofnięcie całości (`platform.ecosystem.rolled_back`, `reason=smoke_test_failed`); ręcznie: `ekosystem cofnij [N]` albo `--skladnik <id>` (`platform.component.rolled_back`); potem zamek ekosystemu wraca do stanu produkcji |
| 9. Klienci natywni | wersja `client` | kanał `dev` (etap 4, `platform.release.staged`), `beta` (etap 5, `platform.release.promoted`), `stable` z rolloutem 10→50→100% (etap 8, `platform.ecosystem.promoted`, po 24 h każdy krok) | `update-server catalog publish\|rollout` | `rollback_allowed` + `targetversionprefix`; wstrzymanie rolloutu |

### 5.4 Środowiska w potoku

| Środowisko | Adres | Co stoi | Dane | Właściciel uruchomienia |
|---|---|---|---|---|
| `dev` | lokalnie | gałąź robocza; `nexus-wydania kontrola --lokalnie` | lokalne | deweloper |
| przedsionek repozytorium (`--srodowisko przedsionek`) | `<id>.przedsionek.danaco-nexus.pl` | `rejestr/skladniki/<id>/kanaly/przedsionek` = `aplikacja/srodowiska/przedsionek/<id>/biezaca` | `nexus_<id>_przedsionek` (klaster 5434), konto `nexus-<id>-przedsionek`, dane syntetyczne, konta testowe | `platforma` (środowisko, `uslugi przelacz`), `platforma` (wersja, kanał) |
| produkcja wewnętrzna | — (kanał w rejestrze); pakiety: Verdaccio `127.0.0.1:4873`, indeks `127.0.0.1:4874` | `rejestr/skladniki/<id>/kanaly/wewnetrzna` | — | `platforma` |
| przedsionek ekosystemu (`--srodowisko test`) | `test.danaco-nexus.pl` (wariant B adresów aplikacji: `<id>.test.danaco-nexus.pl`) | `rejestr/ekosystem/kanaly/test` (zamek) + `aplikacja/srodowiska/test/<id>/biezaca` | `nexus_<id>_test`, konto `nexus-<id>-test`, konta testowe | `platforma` (środowisko) / `platforma` (wersja, kanał) |
| produkcja publiczna (`--srodowisko produkcja`) | `danaco-nexus.pl` | `rejestr/ekosystem/kanaly/produkcja` (zamek) + `aplikacja/srodowiska/produkcja/<id>/biezaca` | `nexus_<id>`, konto `nexus-<id>`, dane klientów | `platforma` (środowisko) / `platforma` (wersja, kanał) |

### 5.5 Dlaczego tak (decyzje kluczowe)

| Decyzja | Uzasadnienie (fakt) |
|---|---|
| Kontrola jakości na serwerze zamiast runnerów GitHub | dzisiejsze CI i kontrola jakości różnią się Pythonem (3.13 vs 3.12.14) i zakresem (osv, shellcheck, programy serwera) — audyt w. 5835, `README.md` w. 402–411; jedna kontrola jakości na tych samych programach usuwa rozjazd; GitHub służy wyłącznie jako zdalne repozytorium (decyzja właściciela 06.10.2026) |
| Rejestr na serwerze zamiast GHCR | rozmiar wersji (nagrania ~589 MB), uruchamianie z katalogu wersji przez systemd, cofnięcie bez sieci, limit 500 MB pakietów prywatnych |
| Egzekucja pochodzenia z `main` po stronie serwera | konto `DanacoGroup` (User, plan bezpłatny) nie ma ochrony gałęzi (D25); commit `59088c9f` spoza PR był na produkcji (audyt w. 4222); repozytoria wewnętrzne aplikacji nie mają zdalnego |
| Pełne testy na `main` | wydanie po 2 testach z 2598 (audyt w. 3973) |
| Obserwacja 30 min i logowanie w dymie obowiązkowe | przedsionek → produkcja w 10 s, 64/65 dymów bez logowania (audyt w. 4222) |
| Zamek aktualizowany przez potok | zamek leży poza gitem (`materialy/potok/wydania/ecosystem/`, `architektura-nexus.md` rozstrzygnięcia 28 i 29); każda zmiana to nowa podpisana wersja ekosystemu |
| Cofnięcie bez nowej kontroli jakości | cofnięcie musi trwać sekundy (dziś `cofnij.sh`); zamek przywracany do stanu produkcji automatycznie |
| expand/contract | wydanie nie cofa bazy (`README.md` w. 557–561); dziś zasada „tylko dodające” sprawdzana `test_schemat_dodajacy.py` — uogólniona na wszystkie składniki i fazę usuwającą |
| Wersje wyłącznie w rejestrze, kanały w rejestrze, w środowisku tylko `biezaca` | jedno miejsce artefaktów dla potoku i części „Usługi serwera, środowiska, izolacja, panel operatora” (`architektura-nexus.md`, załącznik „Konwencja środowisk”, część „Usługi serwera, środowiska, izolacja, panel operatora” rozdz. 5.2); historia i cofnięcie w kanałach rejestru, więc środowisko nie prowadzi drugiej listy poprzednich; podział „kanał przestawia potok, środowisko przestawia `uslugi przelacz`” daje jedno polecenie z prawem `sudo` dla konta `nexus-potok` |
| Caddy tylko z rejestru składników `platforma` | dwa źródła tras (fragmenty w artefaktach i render `platforma`) dawałyby rozjazd, który audyt 06 opisał jako „trasy na wolne porty” i „nazwy bez DNS” |
| Pakiety w Verdaccio i indeksie PEP 503 na pętli zwrotnej (`architektura-nexus.md`, załącznik „Rejestr pakietów”), nie w GitHub Packages | GitHub Packages nie ma rejestru Pythona, wymaga tokenu klasycznego i ma limit 500 MB; Verdaccio bez łącza do npmjs.org dla `@nexus/*` chroni przed podstawieniem nazwy; odczyt bez poświadczeń, bo kontrola jakości działa na tym samym serwerze |
| Osiem typów zdarzeń `platform.*` z katalogu `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu” v2 | katalog jest wiążący dla wszystkich odbiorców; osobny typ na etap pozwala odbiorcy (`one`, `witryna`, `home`, obserwowalność ekosystemu Nexus) subskrybować tylko potrzebny etap bez filtrowania po polu |

---

## 6. Rejestr decyzji i sprawy do decyzji właściciela

### 6.1 Decyzje przyjęte w zadaniu

| Nr | Decyzja | Odwracalna |
|---|---|---|
| DW-01 | Repozytoriów jest 25 (`nexus-home` + 24), nie 26: składnik `migracja` żyje w `nexus-platform/migracje` (`architektura-nexus.md` rozdz. 2). Lista ma 26 wierszy składników. Jeżeli właściciel chce 26 repozytoriów, wariant: `nexus-migration` (rodzaj `tool`, przejściowe, archiwizowane po migracji) — zmiana w tabeli 2.3.1 i `rejestr-repozytoriow.toml`; zastąpione przez `architektura-nexus.md` rozstrzygnięcia 28 i 29 (16 aplikacji, jedno repozytorium GitHub) | tak |
| DW-03 | Rejestr produkcji wewnętrznej na serwerze wg `architektura-nexus.md`, załącznik „Konwencja środowisk”, i części „Usługi serwera, środowiska, izolacja, panel operatora” rozdz. 5.2: wersje wyłącznie w `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/<id>/versions/<wersja>/files/` z metadanymi obok, kanały składników i ekosystemu w rejestrze, w środowisku tylko `aplikacja/srodowiska/<s>/<id>/biezaca` przestawiane `uslugi przelacz` (2.6.3) | tak (format manifestu niezależny od miejsca) |
| DW-12 | Host przedsionka repozytorium `<id>.przedsionek.danaco-nexus.pl` (`architektura-nexus.md`, załącznik „Konwencja środowisk”) | tak |
| DW-13 | Jedno źródło tras Caddy: rejestr składników z wersji `platform` przypiętej w zamku; artefakty nie niosą konfiguracji serwera Caddy | tak |
| DW-14 | Test dymny i obserwacja korzystają z kontraktu gotowości `architektura-nexus.md`, załącznik „Kontrola stanu, metryki i trasy operacyjne” (`/health/live`, `smoke.ready` = `/health/ready`) na porcie HTTP usługi bez tokenu; pola `smoke.ready`, `smoke.login`, `smoke.public_probes` | tak |
| DW-15 | Zdarzenia potoku wyłącznie z katalogu `architektura-nexus.md`, załącznik „Katalog zdarzeń fundamentu” (osiem typów `platform.release.*`, `platform.ecosystem.*`, `platform.component.rolled_back`), bez pola `stage`; pozostałe fakty w `dziennik/operacje.jsonl` | tak (przed pierwszym wydaniem) |
| DW-16 | Pakiety wg `architektura-nexus.md`, załącznik „Rejestr pakietów”: Verdaccio `danaco-nexus-npm` (`127.0.0.1:4873`, `@nexus`), indeks PEP 503 (`127.0.0.1:4874`), publikacja tylko w przyjęciu, wydanie w promocji | tak (pliki `.tgz`/`.whl` przenośne do dowolnego rejestru) |
| DW-17 | Budowa główna składa `registry/apps.{preview,production}.json` i `registry/extensions.json` z przypiętych wersji i waliduje je schematami i regułami `architektura-nexus.md`, załączniki „Punkty rozszerzeń Premium” i „Rejestr aplikacji” | tak |
| DW-18 | Promocja publiczna wymaga akceptacji witryny wg `architektura-witryna.md` rozdz. 11.1 (`content_only` liczone przy promocji albo `rejestr/skladniki/website/akceptacje/<wersja>.json`), bez obejścia flagą | tak (decyzja właściciela z 29.09 — nie odwracać bez jego polecenia) |
| DW-19 | Jedna lista „Free bez AI”: `nexus-platform/contracts/free-bez-ai.json`; pakiety warstwy 3 zakazane automatycznie | tak |
| DW-20 | Wersje wiążące wg `architektura-nexus.md`, załącznik „Wersje narzędzi”: Python 3.12.14 (`requires-python = "==3.12.*"`) dla wszystkich repozytoriów, w tym `nexus-billing` i `nexus-platform/migracje`; Node 26.8.2 dla wszystkich frontów i pakietów npm | tak (PR w `wersje-narzedzi.toml`) |
| DW-06 | Klucze plików potoku (`manifest.json`, `components.lock.json`) po angielsku — pliki czytane przez kod wielu repozytoriów (`architektura-nexus.md` rozdz. 0.4: nazwy techniczne po angielsku w kodzie); katalogi na serwerze po polsku jak dziś | tak |
| DW-07 | Na `main` zawsze pełny przebieg testów; testmon tylko na gałęzi kroku z warunkami audytu | tak |
| DW-08 | Podpis `cosign sign-blob` kluczem potoku (nie bezkluczowy): atestacje GitHuba dla repozytoriów prywatnych wymagają planu Enterprise | tak |
| DW-09 | Obserwacja 30 min w obu przedsionkach; logowanie kontem testowym obowiązkowe wszędzie | tak (wartość w konfiguracji potoku) |
| DW-10 | Logika potoku w Pythonie 3.12 (`nexus_wydania`), Bash tylko w nakładkach | tak |
| DW-11 | Wersja ekosystemu = `<RRRRMMDD>-<GGMMSS>-<commit nexus-home 8 znaków>`; wersje w UTC (przyrostek z commita `nexus-home` przestał istnieć — rozdz. 2.7.1) | tak |
| DW-22 | Wykaz `rejestr/pakiety/wydane.jsonl` rozstrzyga, która wersja pakietu przeszła promocję (Verdaccio publikuje kandydata już w przyjęciu); kontrola 28 na `main`, przyjęcie (`consumes`) i `ekosystem sprawdz` przyjmują tylko wersje z wykazu | tak |
| DW-23 | Metadane wersji (manifest, podpis, SBOM, raport kontroli jakości, `MANIFEST.sha256`, `kontrola/`) obok `pliki/`, nie wewnątrz; wersja ekosystemu utrwalana dopiero po przedsionku ekosystemu, z raportami E2E i obserwacji w podpisanym katalogu | tak |
| DW-24 | Konwencja środowisk w potoku wg `architektura-nexus.md`, załącznik „Konwencja środowisk”: `--srodowisko` ∈ {`produkcja`, `test`, `przedsionek`}, katalog nadrzędny `aplikacja/srodowiska/` jako parametr; nazwy jednostek, kont, baz i portów wyłącznie z poleceń części „Usługi serwera, środowiska, izolacja, panel operatora” | tak (trzy identyfikatory w konfiguracji) |
| DW-21 | Cofnięcie kanału `wewnetrzna` ogłasza `platform.component.rolled_back` z `ecosystem_version: null` (odbiorca `one` cofa kanał `beta` klientów bez czytania rejestru) | tak |

### 6.2 Sprawy do decyzji właściciela

| Nr | Sprawa | Warianty | Rekomendacja |
|---|---|---|---|
| DW-02 | Konto GitHub `DanacoGroup` | (a) zostaje użytkownikiem, egzekucja tylko po stronie serwera; (b) GitHub Pro; (c) organizacja + plan Team | **rozstrzygnięte 04.10.2026:** obecne konto `DanacoGroup` na obecnym planie właściciela, bez organizacji i planu Team (wariant a, a jeśli plan konta daje ochronę gałęzi — także ochrona `main`); GitHub wyłącznie jako zdalne repozytorium `DanacoGroup/danaco-nexus-2.0` (`architektura-nexus.md` rozstrzygnięcie 28) |
| DW-04 | Certyfikaty przedsionków repozytoriów (`*.przedsionek.danaco-nexus.pl`) | (a) rekord wieloznaczny A/AAAA + certyfikat na nazwę HTTP-01; (b) certyfikat wieloznaczny DNS-01 | **rozstrzygnięte 04.10.2026:** (a); rekordy wieloznaczne zakłada potok przez API OVH (`nexus-platform/dns/`), podglądy chronione hasłem (`architektura-nexus.md` rozdz. 15.7) |
| DW-05 | Scalanie PR aktualizacji zamka (`aktualizacja/<id>`) w `nexus-home` | (a) automatycznie po zielonych kontrolach; (b) zawsze przegląd właściciela | (a) — składnik przeszedł już przegląd w swoim repozytorium, przedsionek i obserwację; nieaktualne od rozstrzygnięć 28 i 29: zamek aktualizuje potok bez PR |
| —  | Instalacja Verdaccio jako usługi `danaco-nexus-npm` (nowy program, straż pakietów) | zgoda / brak zgody (pakiety `@nexus/*` tylko na gałęziach próbnych z `file:`) | zgoda — warunek kroku „Pakiety npm i Python (rodzaj package) w rejestrze pakietów” i pierwszych wydań repozytoriów z frontem |
| D26 (otwarta, `README.md` w. 481–485) | Tryb pilny `--pilne` | (a) brak trybu pilnego; (b) tylko właściciel, omija wyłącznie obserwację, nigdy dymu, E2E i kontroli pochodzenia i kontroli jakości | (b) |
| — | Podpisane commity na `main` | wymagane / niewymagane | niewymagane do czasu kluczy właściciela |
| — | Miejsce kontroli jakości i budowy przy przeciążeniu danaco-nexus | danaco-nexus / danaco-server | danaco-nexus (programy serwera tylko tam — zasady serwera) |

---

## 7. Styki części „Potok repozytoriów i wydań, budowa główna” z innymi składnikami

| Z kim | Oddaje `platforma` | Oczekuje `platforma` |
|---|---|---|
| `platforma` (platforma eksploatacyjna) | kanały rejestru i decyzja, która wersja stoi w środowisku; wywołania `sudo -n nexus-platform uslugi przelacz`, `uslugi migruj`, `caddy wdroz` pod blokadą kanału; kolejność (`start_order`); wymagania uprawnień kont kontroli jakości i budowy oraz konta `nexus-potok` (2.9); zdarzenia `platform.*` i dziennik operacji dla panelu operatora; API 2.10.3 | konta `danaco-nexus-ci`, `nexus-wydania`, `nexus-build`, `nexus-potok` z sudoers z 5.8; `nftables`; jednostka ścieżki `przyjecia/gotowe/`; `danaco-nexus-rejestr-utrwal` z `--link-dest` i `--ekosystem`; `danaco-nexus-rejestr-usun`; środowiska `przedsionek` (×25, host `<id>.przedsionek.danaco-nexus.pl`), `test` i `produkcja` wg `architektura-nexus.md`, załącznik „Konwencja środowisk”; `uslugi przelacz` (z zamkiem `*.tmp` dla `test`), `uslugi migruj`, `uslugi port [--wewnetrzny]`, `caddy renderuj --zamek --do`, `caddy wdroz`; `doctor` „dowiązania zgodne z kanałami” z obsługą zajętej blokady; klaster PostgreSQL testowy CI 5435; krok „Rejestr pakietów”: Verdaccio `danaco-nexus-npm` i `file_server` na `127.0.0.1:4874`; DNS i certyfikaty `*.przedsionek.danaco-nexus.pl`; pliki kluczy w `potok/sekrety/`, `runnery/wydania-sekrety/` |
| `architektura-home.md` (`nexus-home`) | zamek ekosystemu, `obserwacja.toml` i wynik budowy w `materialy/potok/wydania/ecosystem/`, E2E przekrojowe w `repozytorium/testy-e2e`, pliki adresów etapów `registry/urls.preview.json` i `registry/urls.production.json`; złożone `registry/apps.<etap>.json` i `registry/extensions.json` w `rejestr/ekosystem/kanaly/<kanał>/registry/`; publikacja `@nexus/preferences-client` | układ katalogów repozytorium poza budową; ekrany i trasy używane w E2E (rejestracja, panel startowy, przełącznik aplikacji); `app_registry/loader.py` czytający `apps.<etap>.json` ze ścieżki kanału ekosystemu (zmienna środowiska usługi); `app.manifest.json` i `extensions/premium.json` (`home.dashboard.agent`) w repozytorium; `[[packages]]` dla `@nexus/preferences-client` |
| `architektura-tozsamosc.md` (`nexus-identity`) | test dymny OIDC z PKCE, E2E zmiany hasła i usunięcia konta; publikacja `nexus-identity-client` i `@nexus/identity-client` | klient OIDC testu dymnego (bez sekretu, PKCE, `redirect_uri` na pętli zwrotnej), konta testowe środowisk (Free i Premium), wystawca przedsionka repozytorium `identity.przedsionek.danaco-nexus.pl`, kontrakt `identity.oidc` i `events.identity` z wersjami SemVer, idempotentni odbiorcy `identity.account.deleted` w E2E; nazwa pakietu TS `@nexus/identity-client` bez zmian (`architektura-nexus.md`, załącznik „Rejestr pakietów”) |
| `architektura-platnosci.md`, części „Model uprawnień Free/Premium” i „Płatności, kredyty i rozliczenia” | E2E: Free → 402, Premium → dostęp; publikacja `nexus-entitlements`, `@nexus/entitlements`, `nexus-billing-client`, `@nexus/billing-client`; wykonanie listy `free-bez-ai.json` w kontroli jakości i E2E; warunek `website-cennik-zgodny` na `catalog/cennik.json` | kontrakt `billing.entitlements`, sposób nadania planu `premium` kontu testowemu przedsionka bez Stripe (tryb testowy); przypadki „Free bez AI” (krok „Przypadki Free bez AI” planu `plan-wykonawczy-platnosci.md`); usunięcie `forbidden-free-deps.txt`; `architektura-platnosci.md`, część „Płatności, kredyty i rozliczenia”: Python 3.12 (`==3.12.*`) w `nexus-billing` (2.5.3), `pliki/catalog/cennik.json` w artefakcie `billing` |
| `architektura-design.md` (`nexus-design`) | publikacja `@nexus/design-*` do Verdaccio przez przyjęcie, `latest` po promocji, kontrola jednej wersji głównej (`same_major`), wersja pakietu w zamku; walidacja ikon (`@nexus/design-icons`) i `placement` w rejestrach | kontrakt `design.shell` z wersją; ścieżki do testów dostępności powłoki; plan publikacji bez GitHub Packages i `NPM_TOKEN` (wariant C `architektura-design.md` = `architektura-nexus.md`, załącznik „Rejestr pakietów”; bez release-please); Node 26.8.2 (`engines.node ">=26 <27"`) |
| `architektura-witryna.md` (`nexus-website`) | potok witryny (krok „Witryna (nexus-website) na nowym potoku”), progi Lighthouse 1,00, LanguageTool; pola `inputs`, `content_only`; warunki `website-cennik-zgodny` i akceptacji (2.7.6); polecenie `nexus-wydania akceptacja website`; `apps.preview.json` z `rejestr/ekosystem/kanaly/test/registry/` (ścieżka `architektura-witryna.md` bez zmian) | kod w `nexus-home/kod/strona`, deklaracja wydania aplikacji `nexus-home/kod/nexus-release.toml`; `mapa-pokrycia.csv` jako `kontrola/porownanie/mapa-pokrycia.csv` wersji witryny w rejestrze; zapis akceptacji w `operacje.jsonl`; artefakt bez fragmentu Caddy |
| (migracja z Nexusa 1.0 – poza planem 2.0) (migracja) | blokada `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/locks/produkcja.blokada` i polecenia migracji (`migruj`), zdarzenie `platform.ecosystem.promoted` dla okien przełączenia | harmonogram okien migracji wobec promocji publicznych (okno przełączenia „tożsamość, płatności, profil Home” po kroku „Promocja publiczna i cofnięcie” — `plan-wykonawczy-nexus.md`); skrypty `nexus-platform/migracje` przechodzą tę samą kontrolę jakości i działają na Pythonie 3.12.14 (`==3.12.*`, jedna blokada `repozytorium/platforma`) zamiast 3.13 |
| `architektura-nexus.md` (kontrakty wspólne) | katalog kontraktów testowanych w budowie głównej; format zamka; wykonanie reguł załączników „Punkty rozszerzeń Premium” i „Rejestr aplikacji” w budowie; zdarzenia wyłącznie z katalogu załącznika „Katalog zdarzeń fundamentu” | lista kontraktów wspólnych i ich wersji; schematy (kroki „Kontrakty wspólne w nexus-platform/contracts” i „Schemat rejestru aplikacji i szablony manifestów”), w tym `zdarzenia/*.v1.json` z wyliczeniem `reason`; konwencja środowisk (załącznik „Konwencja środowisk”) z katalogiem `aplikacja/srodowiska/` |
| aplikacje Free, tematy „Wspólne dane i synchronizacja”, „Powiadomienia w ekosystemie Nexus” i „Wsparcie i eksploatacja” | szablon repozytorium, kontrola jakości z profilem `free` (lista `free-bez-ai.json`), przedsionek repozytorium, rejestr pakietów, kanały klientów dla `one` i `mail`; zdarzenia `platform.*` dla powiadomień (temat „Powiadomienia w ekosystemie Nexus”) i runbooków cofnięcia (temat „Wsparcie i eksploatacja”) | `nexus-release.toml`, `app.manifest.json` i `extensions/premium.json` każdej aplikacji (kontrakty, próby, ścieżki dostępności); transport zdarzeń (temat „Wspólne dane i synchronizacja”); serwer aktualizacji Omaha na produkcji (`one`) nasłuchujący `platform.release.promoted` i `platform.ecosystem.promoted`; migracja Nexus Mail na Node 26.8.2 (wyjątek terminowy w kontroli jakości) |
| usługi Premium, tematy „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, „Obserwowalność ekosystemu Nexus” i „Bezpieczeństwo i RODO ekosystemu Nexus” | ten sam potok; miejsce dla klientów natywnych (2.8); publikacja `@nexus/agent-embed`, `@nexus/agent-conversation`, `@nexus/sse-client` (zakazane w Free automatycznie przez `packages.derived`); skany kontroli jakości (gitleaks, semgrep, osv, Trivy) dla tematu „Bezpieczeństwo i RODO ekosystemu Nexus” | `extensions.json` każdej usługi Premium; `architektura-agent-nexus.md`: odwołanie do `free-bez-ai.json` zamiast `forbidden-free-deps.txt`; decyzja o stosie klientów i sklepach (temat „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”); metryki i dzienniki do obserwacji (temat „Obserwowalność ekosystemu Nexus”) — do tego czasu `smoke.ready` i dziennik serwera Caddy; wymagania skanów dodatkowych (np. ZAP) z tematu „Bezpieczeństwo i RODO ekosystemu Nexus” jako nowe kontrole jakości |

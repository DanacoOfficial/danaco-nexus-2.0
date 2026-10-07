# Plan wykonawczy — Nexus Builder (`builder`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy okien O1–O3, kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `plan-wykonawczy-builder.md` (para: `architektura-builder.md`) |
| Składnik | `builder` — Nexus Builder, usługa Nexus Premium |
| Repozytorium | `nexus-ai/kod`, moduł `packages/builder` (repozytorium wewnętrzne aplikacji `nexus-ai`; w `DanacoGroup/danaco-nexus-2.0` jako `nexus-ai/` przez git subtree) |
| Pozycja w tabeli składników | `n = 21` (`architektura-nexus.md` rozdz. 0.3); wartości — `architektura-builder.md` rozdz. 0 |
| Warstwa | usługi Nexus Premium (warstwa 3): Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne i oznaczenia

Plan stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A); wartości składnika podaje `architektura-builder.md` rozdz. 0. Kroki mają identyfikatory `builder.01` …; zależności od innych planów zapisano identyfikatorami ich kroków, kroki rozwiązań przekrojowych — `r04.R01`, `r12.01`, `r13.01` … (`architektura-nexus.md` rozdz. 0.5).

## 1. Podsumowanie, etapy i kamienie milowe

| Pole | Wartość |
|---|---|
| Nakład składnika | **95,5 osobodnia** (kroki `builder.01`–`builder.22`) |
| Nakład r13 przypisany do składnika | 3 osobodni netto (r13.13 0,5, r13.22 0,5, r13.25 2 — izolacja instancji B1–B6 przed udostępnieniem instancji klientom) |
| Ścieżka krytyczna składnika | `builder.01` → `.02` → `.03` → `.04` → `.05` → `.06` → `.10` → `.11` → `.18` → `.21` → `.20` (42,5 osobodnia); równolegle po `.05`: `.08` → `.09` (domeny), `.22`, oraz `.08` → `.12` → `.13`/`.14`/`.15` → `.16` (instancje) |
| Wejście | kamienie fundamentu 1–3; `agent-nexus.06`, `.09`, `.12`; `platforma` (Caddy z DNS-01, `sudoers` pomocnika); zakup domeny hostingu (decyzja właściciela) |

### 1.1 Etapy

| Etap | Kroki | Nakład (od) | Wynik etapu (kryterium) |
|---|---|---|---|
| E1. Repozytorium, dane, magazyn | `builder.01`, `.02`, `.03` | 9 | schemat `builder` (17 tabel), magazyn blobów, wersje i szkice |
| E2. Strony | `builder.04`, `.05`, `.06`, `.07` | 19 | API stron i podglądu; proces hostingu; pakiet narzędzi agenta; budowa Web Kit jako zadanie `nexus-agent` |
| E3. Domeny | `builder.08`, `.09` | 9 | subdomena hostingu z certyfikatem wieloznacznym; domeny własne z weryfikacją i `tls/ask` |
| E4. Interfejs i E2E stron | `builder.10`, `.11` | 9 | moduł Builder w powłoce; E2E utworzenie → podgląd → publikacja → cofnięcie |
| E5. Instancje aplikacji | `builder.12`, `.13`, `.14`, `.15`, `.16` | 30 | pomocnik instancji, recepty sklepu, CRM, PMS, aktualizacje z punktem cofnięcia |
| E6. Limity, obserwowalność, migracja, prywatność, dostęp | `builder.17`, `.18`, `.19`, `.21`, `.22` | 15 | limity i zużycie; metryki hostingu i certyfikatów; migracja stron z Nexus AI; konsument `identity.account.deleted` z usunięciem instancji i potwierdzeniem `receipts/builder`; dostęp z przestrzeni |
| E7. Wydanie | `builder.20` | 3 | artefakt w kanale `wewnetrzna`, wpis w `components.lock.json`, wygaszenie modułu Strony w `nexus-ai` |

### 1.2 Kamienie milowe składnika

| Kamień | Warunek | Co odblokowuje |
|---|---|---|
| B1. Strony z podglądem, publikacją i cofnięciem | `builder.11`, `builder.08` | publikacja pod `/s/` i subdomeną hostingu |
| B2. Domeny własne z TLS | `builder.09` | strony klientów pod ich domenami |
| B3. Builder na produkcji wewnętrznej | `builder.20` | wpis w `components.lock.json`; okno migracji O3 (strony) |
| B4. Sklep i CRM dla klientów | `builder.12` po `r13.25`, `builder.13`, `.14`, `.16`, `.21` | instancje aplikacji biznesowych |

## 2. Kroki wykonawcze

Nakład w osobodniach (osd). Kryteria sprawdzane w bramce `r11` (CI na runnerze własnym) albo poleceniem wskazanym w kolumnie.

| Krok | Opis | Zależności | Kryterium ukończenia (maszynowe) | Nakład |
|---|---|---|---|---|
| `builder.01` | Repozytorium `nexus-builder`, szkielet FastAPI, Alembic, bramka jakości (ruff, mypy, pytest, gitleaks, osv, Trivy), budowa artefaktu (koło Pythona + paczka frontendu + jednostki systemd) | `platforma` (szablon potoku `r11`) | CI na `main` zielone; artefakt `nexus-builder-<wersja>` w rejestrze produkcji wewnętrznej; na przedsionku składnika `curl -fsS http://127.0.0.1:9415/health/live` i `…/health/ready` = 200 (API), to samo dla hostingu i procesu roboczego (porty z puli 9460–9499 według rejestru), `/metrics` na 9416; akcja `obserwowalnosc-bramka` (`solutions/12-r12.md`) zielona | 2 |
| `builder.02` | Schemat `builder`: 17 tabel z rozdz. 7 (w tym `audit_log` wg `solutions/13-r13.md`, `event_outbox`, `processed_events`, `workspace_links`, `privacy_requests`), ograniczenia, indeksy, RLS i role `builder_app`, `builder_hosting`, `nexus_builder_maintenance`, `builder_helper` | `builder.01`, `platforma` (role PostgreSQL bez superużytkownika) | `alembic upgrade head` i `downgrade base` na pustej bazie bez błędów; test schematu sprawdza UNIQUE częściowe `deployments`, `domains`, `builds`; test RLS: zapytanie bez `SET LOCAL app.sub` zwraca 0 wierszy; `builder_app` nie ma `UPDATE`/`DELETE` na `audit_log` (`has_table_privilege` = false) | 3 |
| `builder.03` | Magazyn: `paths.py` (przeniesione walidacje), `blobs.py`, `drafts.py`, `versions.py` (manifesty, limit 50, wersje wdrożone chronione), sprzątanie blobów | `builder.02` | przeniesione testy walidacji ścieżek i limitów z `test_tools.py`/`test_bezpieczenstwo.py` przechodzą; test: 50 wersji strony 200 MB zajmuje < 1,1× rozmiar unikalnych plików | 4 |
| `builder.04` | API stron, plików, wersji, podglądu (token HMAC, osobne pochodzenie), prośby o publikację z `findings`; OIDC, 402, 404 | `builder.03`, `tozsamosc` (JWKS, zakres `nexus.builder`), `platnosci` (oświadczenia planu `r02`) | testy kontraktowe wszystkich tras z rozdz. 6.1 (strony, pliki, wersje); token bez Premium → 402 z treścią kontraktu; obiekt innego konta → 404 (test parametryczny po trasach) | 5 |
| `builder.05` | Proces hostingu: rozwiązywanie `Host`, serwowanie z blobów, nagłówki `SITE_CSP`, 308 katalogów, `404.html`; publikacja, cofnięcie i wycofanie jako transakcje (`deployments`) | `builder.04` | przeniesione `test_podglad_www.py` przechodzą; test: publikacja → GET zwraca nową treść < 3 s; cofnięcie → GET zwraca treść wersji wskazanej; równoległe 50 publikacji tej samej strony zostawia dokładnie jedno wdrożenie `active` | 4 |
| `builder.06` | Pakiet `nexus_builder_agent_tools` (punkt wejścia `nexus_agent.tools`, `architektura-agent-nexus.md` D28): 18 narzędzi — 8 `site_*`, `site_kit_catalog`, `app_templates`, `asset_to_site` (biblioteka Studio), `site_vendor_assets` (kontrola adresu `nexus-platform`), nowe `site_rollback`, `site_build`, `site_deploy_build`, `instance_request`, `instance_status`, `domain_status`; trasa `GET /api/builder/v1/internal/app-templates/{template_id}/archive` dla `nexus-workspace` (narzędzie `app_from_template` wydaje `workspace` — `architektura-agent-nexus.md` D31, `architektura-workspace.md`); tryb `strona` | `builder.05`, `agent-nexus.12` (rejestr pakietów, pozycje 72–77 już w `architektura-agent-nexus.md`), `workspace` (obsługa `template_id` w `POST …/code-projects`), `studio` (trasa biblioteki, `architektura-studio.md`) | `GET /api/agent/v1/tools` na przedsionku zawiera dokładnie 18 narzędzi z właścicielem `builder`, a `app_from_template` ma właściciela `workspace`; `importlib.metadata.entry_points(group="nexus_agent.tools")` w środowisku `nexus-agent` zawiera wpis `builder`; test integracyjny z atrapą przebiegu: każde narzędzie woła właściwą trasę; `site_publish`, `site_rollback`, `instance_request` nie tworzą wdrożenia ani instancji (tylko prośby, `awaiting_confirmation`); `GET …/app-templates/{template_id}/archive` tokenem `nexus-workspace` → 200 z `Repr-Digest` zgodnym z SHA-256 archiwum, bez tokenu usługi → 401; `site_vendor_assets` na adres `http://127.0.0.1/…` i `http://169.254.169.254/` → odmowa bez pobrania | 5 |
| `builder.07` | Budowa Web Kit przez zadanie `kind=program` (rozdz. 8.1): `program=pnpm`, `args=["run","build"]`, `site_mode=build`, `package.json` ze skryptem `build` ustawionym przez Builder (`pnpm install --offline --frozen-lockfile && astro build && pagefind --site dist --silent`), wpis listy dozwolonej `builder → pnpm`, odbiór wyniku `PUT /api/builder/v1/internal/builds/{id}/artifact` | `builder.06`, `agent-nexus.09` (zadania `kind=program`, lista dozwolona usług, pola `site_mode`/`site_output_dir` — zgłoszenie z rozdz. 8.1) | test: `POST /sites/{id}/builds` dla presetu `restaurant` → w `agent.tasks` zadanie `kind=program`, `source_service=builder`, `payload.program=pnpm` (brak rodzaju spoza `architektura-agent-nexus.md`: `SELECT count(*) FROM agent.tasks WHERE kind NOT IN ('agent_run','program','tool','vm_session')` = 0); budowa kończy się < 5 min w piaskownicy bez sieci; wersja wyjściowa zawiera `index.html` i `pagefind/pagefind.js`; szkic z `package.json` zmienionym przez agenta (`"build":"curl …"`) buduje się skryptem Buildera (dziennik zadania bez `curl`); zadanie z `program=node` od usługi `builder` → 403 (lista dozwolona) | 5 |
| `builder.08` | Domena hostingu: Caddy z `caddy-dns/ovh`, certyfikaty wieloznaczne `*.<domena-hostingu>`, `*.app.<domena-hostingu>`, `preview.`; 301 z `danaco-nexus.pl/s/<adres>/` | `builder.05`, `platforma` (przebudowa Caddy, zmiana Caddyfile za zgodą), decyzja i zakup domeny hostingu | `curl -sI https://<adres>.<domena-hostingu>/` → 200 z ważnym certyfikatem wieloznacznym; `curl -sI https://danaco-nexus.pl/s/<adres>/x` → 301 na nowy adres z zachowaniem ścieżki; `testssl.sh` bez ocen poniżej A | 3 |
| `builder.09` | Domeny własne: `POST /domains`, weryfikacja TXT/CNAME/A/CAA, `tls/ask`, rewizja dobowa, `redirect_www`, zdarzenia | `builder.08` | test z lokalnym serwerem DNS (strefa testowa): domena bez TXT → `ask` 404; po dodaniu TXT i CNAME → `verified`, `ask` 200; usunięcie CNAME przez 3 rewizje → `failed` i `ask` 404; E2E na przedsionku z domeną testową właściciela → certyfikat wystawiony (Let's Encrypt staging) | 6 |
| `builder.10` | Interfejs modułu Builder w powłoce Nexus Home i BFF: logowanie klienta poufnego `nexus-builder-web`, sesja w Valkey, ciasteczko `__Host-nexus_builder_session`, trasy powłoki (zał. A.9), pośrednik `/api/builder/v1/agent/*` do rozmowy edytora (wymiana tokenu RFC 8693, SSE bez buforowania); lista, edytor z rozmową i podglądem, wersje, wdrożenia z cofnięciem, katalog szablonów, domeny z instrukcją rekordów DNS | `builder.05`, `design.10`, `home.15`, `tozsamosc.20` | przeniesione testy `SiteList.test.tsx`, `SiteEditor.test.tsx` przechodzą; żadne żądanie przeglądarki nie zawiera nagłówka `Authorization`; `shell/context` zgodny ze schematem; axe-core bez naruszeń WCAG 2.2 AA na 5 ekranach; Lighthouse dostępność ≥ 95 | 7,5 |
| `builder.11` | E2E stron (Playwright, bramka przedsionka): **utworzenie → podgląd → publikacja → cofnięcie wersji** | `builder.06`, `builder.10` | scenariusz zielony 3 razy z rzędu: (1) `POST /sites` + przebieg agenta z poleceniem testowym zapisuje `index.html` z tekstem „Wersja 1”; (2) ramka podglądu pokazuje „Wersja 1”; (3) zatwierdzenie publikacji → adres publiczny zwraca „Wersja 1”; (4) zmiana na „Wersja 2” i publikacja → adres zwraca „Wersja 2”; (5) cofnięcie do wersji 1 → adres zwraca „Wersja 1” < 3 s, `deployments` ma jedno `active` | 3 |
| `builder.12` | Pomocnik `danaco-builder-instancja` (walidacja argumentów, parametry z bazy rolą `builder_helper`, sumy wydań), wpis `deploy/sudoers/nexus-builder`, filtr `deploy/nftables/builder-instances.nft`, szablon `danaco-nexus-builder-instance@.service`, przydział portów z `porty.yaml`, bazy PostgreSQL/MariaDB przez gniazda, ACL Valkey, fragmenty Caddy, `admin-link`; receptura `app_pocketbase` jako pierwsza (najprostsza) | `builder.08`; `platforma` (wpis sudo, katalog `/etc/caddy/builder`, ładowanie reguł nftables, automatyzacja kopii włączona); **r13 (`solutions/13-r13.md`): wiersze STRIDE z rozdz. 15.3 przyjęte do modelu zagrożeń i krok `r13.13` obejmujący pomocnik i instancje; przegląd bezpieczeństwa pomocnika przez `solutions/13-r13.md` przed wydaniem na przedsionek** | test na maszynie `linux` (strefa środowisk): założenie 2 instancji → konto A nie czyta plików, bazy, kluczy Valkey ani portu HTTP konta B (`EACCES`, `permission denied`, `NOPERM`, odmowa połączenia); `systemd-analyze security danaco-nexus-builder-instance@<id>` ≤ 3,0; z konta instancji połączenie TCP do `127.0.0.1:<port API Nexus>` i do `10.0.0.0/8` odrzucone; `tests/security/test_pomocnik.py` zielony: `sudo -l -U nexus-builder` = 1 wpis, `visudo -cf` kod 0, `instance_id` z `;`, `$(id)`, `../`, znakiem nowej linii, 37 znakami, nieistniejący UUID → kod 2 i zero zmian w systemie (`getent passwd`, lista baz, `/etc/caddy/builder/` bez różnic), wpis `audit_log` `helper.denied`; zmienne `PATH`, `LD_PRELOAD` wołającego nie docierają do procesów potomnych; zmieniony plik wydania wzorcowego → `create` kod 3; usunięcie instancji zostawia zero procesów, kont, baz i fragmentów Caddy | 9 |
| `builder.13` | Receptura sklepu `shop_woocommerce` (WP-CLI, pl_PL, WooCommerce, FrankenPHP) i `shop_medusa` (Medusa + front Web Kit `ecommerce-showcase`) | `builder.12`; dla WooCommerce na produkcji: zrzuty MariaDB w automatyzacji kopii | E2E: założenie → strona sklepu 200 → produkt testowy dodany przez REST WooCommerce → koszyk i zamówienie w trybie płatności „przelew” → zamówienie widoczne w panelu; to samo dla Medusa przez Store API | 6 |
| `builder.14` | Receptura CRM `crm_espocrm` (PostgreSQL, pl_PL, OIDC Nexus Home) | `builder.12`, `tozsamosc` (rejestracja klienta OIDC) | E2E: założenie → logowanie OIDC administratora → zapis leada przez REST EspoCRM zwraca 200 → lead widoczny na liście | 4 |
| `builder.15` | Receptury PMS: `pms_qloapps` (domyślny) i `pms_odoo` (Odoo 19 + `pms_base`, `pms_contract`, `pms_sale`, `pms_website`) | `builder.12`, decyzja właściciela o znaczeniu PMS; dla QloApps: zrzuty MariaDB | E2E QloApps: założenie → hotel z 1 typem pokoju → rezerwacja przez front → rezerwacja w panelu recepcji; E2E Odoo: obiekt i umowa przez JSON-RPC; zgodność QloApps z PHP 8.5 sprawdzona testem instalacji (NIEZNANE do wyniku testu) | 6 |
| `builder.16` | Aktualizacje instancji: kanały, okna, migracje receptur, test zdrowia, powrót kodu, punkt cofnięcia przez automatyzację kopii (gdy zatwierdzona) | `builder.13`–`builder.15`, `platforma` (hak zrzutu bazy — do decyzji) | test: aktualizacja `patch` każdej receptury na instancji testowej kończy się `succeeded`; wymuszony błąd testu zdrowia przed migracją → `reverted` i stara wersja serwuje 200 | 5 |
| `builder.17` | Limity i zużycie: `limits.py` (z `publikacja.py`), karencje, zawieszanie instancji, `usage_reports` do `nexus-billing`, `GET /usage`; konsument `billing.entitlements.changed` | `builder.05`, `builder.12`, `platnosci` (API uprawnień, `billing.entitlements.changed` `architektura-platnosci.md` część U, przyjmowanie zużycia `r03`) | przeniesione `test_publikacja_stron.py` przechodzą na nowym API; test: zdarzenie `billing.entitlements.changed` z `active=false` → `retire_after` ustawione, po karencji strona 404 i instancja `suspended`; zdarzenie z niższą `version` pominięte; raport zużycia wysłany dwukrotnie daje jeden wpis w `nexus-billing` | 4 |
| `builder.18` | Obserwowalność i audyt: moduł `observability` pakietu `nexus-api-contracts`, metryki z rozdz. 14, `/health/live` i `/health/ready` trzech procesów, kontrole `doctor`, `observability/alerts.yml`, `slo.yml`, `dashboard.json`, wpis w `uslugi/skladniki.json` (rozdz. 14.1); `audit_log` wg `solutions/13-r13.md` z łańcuchem skrótów i `audit_forwarder` | `builder.05`, `r12.05` i `r12.32` (`solutions/12-r12.md`, z korektą typów), `r13` (`nexus_security.audit`, `solutions/13-r13.md`) | `curl 127.0.0.1:9411/metrics`, `:9414/metrics`, `:9413/metrics` zawierają metryki z rozdz. 14 (`promtool check metrics` bez błędów); `promtool check rules` i `promtool test rules` zielone; `doctor --json` zgodny ze schematem `solutions/12-r12.md`; test: każde działanie z tabeli 7.1 (`site.published`, `site.unpublished`, `site.deleted`, `domain.attached`, `instance.deleted`) tworzy dokładnie jeden wpis w tej samej transakcji (wycofanie transakcji → 0 wpisów); `doctor audit` przelicza łańcuch `entry_hash` bez przerw; wpis przekazany do `platform.audit_log` (`forwarded_at` ustawione w < 60 s) | 3 |
| `builder.19` | Migracja stron z Nexus AI: `<dane>/strony/.meta/*.json` → `sites`, szkice → `site_files`, `.wersje` → `site_versions`, `.opublikowane` → `deployments` (wersja zgodna sumami), właściciel z `owner_id` (konta wg `r10`), rozmowy z `conversation_id` wg mapowania `agent-nexus` | `builder.05`, `migracja` (mapowanie kont `r10`) | skrypt w `nexus-platform/migrations/builder`: liczba stron, plików i sum SHA-256 opublikowanych plików zgodna 1:1 (raport porównania bez różnic); każdy dotychczasowy adres `/s/<adres>/` zwraca tę samą treść (porównanie `sha256` odpowiedzi) | 3 |
| `builder.20` | Wydanie: przedsionek składnika → produkcja wewnętrzna; składnik w budowie głównej; wygaszenie modułu Strony i narzędzi `site_*` w Nexus AI | `builder.01`–`builder.19`, `builder.21`, `builder.22`, `home` (budowa główna), `platforma` (`r11`) | bramka przedsionka: E2E `builder.11`, `builder.13`, `builder.14` zielone, `testy-kontraktowe/prywatnosc` i `izolacja` zielone, `tests/security/` zielone; artefakt w produkcji wewnętrznej; wpis aplikacji `nexus-ai` (z modułem `builder` i `nexus_builder_agent_tools`) w zamku ekosystemu `components.lock.json` przechodzi walidację schematu pliku i budowę główną; cofnięcie wpisu do poprzedniej wersji przywraca działanie w < 60 s (test dymny zielony); w Nexus AI `grep -r "tworczy.strony"` bez trafień poza testami migracji | 3 |
| `builder.21` | Kontrakt prywatności (rozdz. 15.2, rozstrzygnięcia wiążące 4 i 5): konsument `identity.account.deleted` (grupa `builder.events`, jedyny wyzwalacz) z potwierdzeniem `POST /api/identity/v1/internal/deletions/{sub}/receipts/builder`, informacyjne `builder.account.purge_failed` przy błędzie, metryka `nexus_builder_account_purges_total`, konsument `identity.account.export_requested` z częścią eksportu `PUT /api/identity/v1/internal/exports/{id}/parts/builder` (`strony.zip`, `instancje.json`, zrzut instancji poleceniem `export` po decyzji `r13`); wiersz `builder` w `deletion_consumers` `nexus-identity` (`phase=1`, `required=true`) | `builder.12`, `builder.18`; `tozsamosc` (moduł `deletion/`, trasy `receipts` i `parts`), `r13.13` (`solutions/13-r13.md`) | `testy-kontraktowe/prywatnosc` zielone; konto ze stroną opublikowaną, domeną `active` i instancją → zdarzenie `identity.account.deleted` → strona 404 w ≤ 60 s, `ask` 404, instancja usunięta (zero procesów, kont, baz), potwierdzenie `receipts/builder` z `result=deleted`, 0 wierszy konta w tabelach schematu `builder`, katalog `blobs/<user_id>/` nie istnieje; to samo zdarzenie drugi raz → jedno potwierdzenie, bez zmian; eksport → `strony.zip` z plikami szkicu i publikacji zgodnymi sumami SHA-256, nagłówek `Repr-Digest` zgodny z treścią | 3 |
| `builder.22` | Dostęp z przestrzeni Workspace: `GET /api/builder/v1/internal/resources/{type}/{id}/access`, `workspace_links` z zdarzeń `workspace.resource.*`, role `architektura-workspace.md` na trasach Builder, zdarzenia `builder.site.deleted`/`builder.instance.deleted` z `resource_type`, `resource_id`, `workspace_ids[]`; token usługi z zakresem `nexus.builder.internal` (klient `nexus-workspace-service` w `x-nexus-clients`) | `builder.04`, `builder.12`; `workspace.08` (`architektura-workspace.md`), `tozsamosc` (zakres usługowy) | test kontraktowy `architektura-workspace.md`: dostęp właściciela → 200 `{title}`; członek przestrzeni z odwołaniem → 200; konto obce i zasób usunięty → 404; wywołanie bez tokenu usługi → 401; po `DELETE /sites/{id}` w `nexus-workspace` `workspace_resources.deleted_at` ustawione w < 5 s (test z szyną); `viewer` przestrzeni dostaje 404 na `POST /deployments`, `editor` 200 na `PUT /files/{path}` | 2 |

Razem: **95,5 osobodnia** (w tym BFF i pośrednik w `builder.10`). Kroki `builder.21` i `builder.22` są numerowane po `builder.20`, ale poprzedzają wydanie.

### 2.1 Ryzyka i blokady zewnętrzne

| Pozycja | Rodzaj | Wpływ | Postępowanie |
|---|---|---|---|
| DNS klienta (rekordy TXT, CNAME, A, CAA ustawia klient u swojego rejestratora) | blokada zewnętrzna | domena własna nie wejdzie bez działania klienta; propagacja do 48 h | instrukcja rekordów w interfejsie i w `domain_status` agenta; rewizja automatyczna; strona działa wcześniej pod subdomeną hostingu |
| Domena hostingu (zakup, strefa w OVH) | blokada zewnętrzna, decyzja właściciela | `builder.08`, `builder.09` | rozwiązanie przejściowe `*.s.danaco-nexus.pl` po potwierdzeniu w `r01` |
| Moduł `caddy-dns/ovh` i zmiana Caddyfile produkcji | zgoda właściciela („nowa domena wymaga zgody Operatora”) | certyfikaty wieloznaczne, TLS na żądanie | jedna zmiana konfiguracji (import katalogu + blok `on_demand`) uzgodniona w `nexus-platform` |
| Limity Let's Encrypt (wystawienia na domenę rejestrowalną, nieudane walidacje) | zewnętrzne | masowe dodawanie domen | `ask` tylko dla zweryfikowanych, limit 10/min na konto, zapasowy wystawca ZeroSSL |
| Kopie wyłączone; MariaDB poza zrzutami | decyzja właściciela | instancje z danymi klientów bez kopii | instancje klientom dopiero po włączeniu kopii; WooCommerce i QloApps po dodaniu zrzutów MariaDB |
| Bramki płatności sklepów (Stripe, Przelewy24, PayU), kurierzy (InPost) | zewnętrzne, konto klienta | sklep bez płatności online | klucze wprowadza klient w panelu sklepu; Builder ich nie przechowuje poza instancją |
| Wydajność jednego serwera (instancje Node/PHP) | techniczne | pamięć i CPU danaco-nexus | profile zasobów w cgroups; limit instancji na plan; miernik `nexus_builder_instances`; skalowanie na inny serwer — NIEZNANE, do decyzji `platforma` |
| Zgodność QloApps 1.7.0 (PrestaShop 1.6) z PHP 8.5 | techniczne | PMS hotelowy | test instalacji w `builder.15`; w razie niezgodności osobna wersja PHP przez FrankenPHP — do decyzji |
| Licencje AGPL (EspoCRM, moduły OCA) | prawne | obowiązek udostępnienia źródeł zmian | brak łatek w kodzie aplikacji; konfiguracja wyłącznie przez rozszerzenia i ustawienia |
| Nadużycia (phishing na domenie hostingu) | operacyjne | reputacja domeny hostingu | zgłoszenia, zawieszanie, osobna domena hostingu chroni `danaco-nexus.pl` |
| Pomocnik z sudo i kod obcy instancji (D8) | bezpieczeństwo | eskalacja do roota przez błąd pomocnika; przejęta instancja w sieci wewnętrznej | wymagania rozdz. 15.3, testy `tests/security/`, przegląd `solutions/13-r13.md` przed `builder.12`; bez akceptacji `solutions/13-r13.md` instancje nie trafiają do klientów (kamień milowy „sklep i CRM dla klientów” przesunięty) |
| Uzgodnienia z `architektura-agent-nexus.md`, `architektura-workspace.md`, `architektura-studio.md`, `solutions/12-r12.md`, `solutions/13-r13.md` (rozdz. „Uzgodnienia”) | zależność między usługami Premium | `builder.06`, `.07`, `.18`, `.21`, `.22` | ustalenia w rozdz. 4.1 i w `architektura-builder.md`; stan sprawdzany w kontroli dokumentacji (`architektura-nexus.md` rozdz. 18) |

### 2.2 Wydanie przez przedsionek do produkcji wewnętrznej

| Element | Ustalenie |
|---|---|
| Artefakt | koło Pythona `nexus_builder-<wersja>.whl`, koło pakietu narzędzi `nexus_builder_agent_tools-<wersja>.whl` (instalowane w `nexus-agent`, wersja przypięta w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`)), reguły `deploy/sudoers/nexus-builder` i `deploy/nftables/builder-instances.nft`, katalog `observability/`, paczka frontendu `builder-frontend-<wersja>.tar.zst` (moduł powłoki), jednostki systemd z prefiksem `danaco-` (`solutions/12-r12.md` R5, wzorzec `danaco-nexus-<repo>-<proces>`): `danaco-nexus-builder.service`, `danaco-nexus-builder-hosting.service`, `danaco-nexus-builder-worker.service`, szablon `danaco-nexus-builder-instance@.service`, pomocnik `danaco-builder-instancja`, fragment `builder.caddy`, migracje Alembic |
| Wzorzec | `deploy/wydania` Nexus AI: `kopia-budowy.sh` → `zbuduj.sh` → `wypchnij.sh przedsionek\|produkcja`, `cofnij.sh` (niezmienne wersje, dowiązania, cofnięcie przez `rename`) |
| Bramka przedsionka | testy jednostkowe i kontraktowe, E2E `builder.11` (strony), `builder.13`/`builder.14` (sklep, CRM) na przedsionku składnika z bazą testową; Let's Encrypt staging |
| Cofnięcie | dowiązanie `current` na poprzedni artefakt; migracje schematu tylko addytywne w ramach jednej wersji głównej (kolumny usuwane w kolejnym wydaniu) |
| Produkcja wewnętrzna | artefakt w rejestrze artefaktów `platforma`; budowa główna włącza moduł Builder do powłoki |
| Wpis wersji | zmiana wpisu aplikacji `nexus-ai` w pliku przypiętych wersji — zamek ekosystemu `components.lock.json` w `materialy/potok/wydania/ecosystem/` (jedna nazwa dla wszystkich składników — `architektura-nexus.md`, `architektura-workspace.md` D16; format `architektura-platforma.md` część W): wpis `builder` z wersją artefaktu `nexus_builder` i paczki frontendu oraz wpis pakietu `nexus_builder_agent_tools` (wersja instalowana w `nexus-agent`); budowa główna odrzuca manifest, w którym wersja `nexus_builder_agent_tools` nie odpowiada wersji `nexus_builder`; cofnięcie = przywrócenie poprzedniego wpisu zamka (krok `builder.20`). `observability/skladniki.toml` (`solutions/12-r12.md`) jest rejestrem monitoringu, nie manifestem wersji |

### 2.3 Dane do migracji przekazywane do `r10`

| Dane | Źródło | Cel | Uwagi |
|---|---|---|---|
| metadane stron | `<NEXUS_DATA_DIR lub uzytkownicy_dir>/strony/.meta/<adres>.json` | `builder.sites` | `owner_id` → `user_id` przez mapowanie kont `r10`; strony bez `owner_id` należą do `ADMIN_OWNER` |
| szkice | `strony/<adres>/` | `site_files` + `blobs` | — |
| wersje | `strony/.wersje/<adres>/v0001…` | `site_versions` + `site_version_files` | numeracja zachowana |
| publikacje | `strony/.opublikowane/<adres>/` + `published_version` | `deployments` (`active`) | treść porównywana sumami |
| prośby o publikację, `wycofanie_po` | `.meta` | `publish_requests`, `sites.retire_after` | — |
| rozmowy stron | `conversation_id` w `.meta` | rozmowy `nexus-agent` | mapowanie identyfikatorów od `architektura-agent-nexus.md` |
| projekty z `app_from_template` | projekty modułu Kod | `nexus-workspace` | `architektura-workspace.md` |
| klucz podglądu | `strony/.klucz` | nie migruje (nowy klucz; stare podglądy wygasają w 12 h) | — |
| adresy `/s/<adres>/` | Caddy, aplikacja | 301 na `<adres>.<domena-hostingu>` | trwałe przekierowania, wpis do planu przekierowań witryny `r10` |

## 3. Repozytorium i potok wydań

Potok według `r11` (`architektura-platforma.md` część W): moduł `packages/builder` aplikacji `nexus-ai` przechodzi bramkę na serwerze profilem swojej części i wchodzi do wydania całej aplikacji `nexus-ai` (`architektura-nexus.md` rozstrzygnięcie 29); wersję aplikacji przypina `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`).

| Etap | Co się dzieje | Kryterium przejścia (maszynowe) |
|---|---|---|
| 1. Gałąź kroku w `nexus-ai/kod` (moduł `packages/builder`) | bramka na serwerze (`repozytorium/wydania/budowa/bramka-kroku.sh`) → `nexus-wydania bramka --profil premium`: lint, typy, testy jednostkowe i kontraktowe (`nexus-platform/pakiety`: problem+json, `X-Request-Id`, 404 dla cudzego zasobu, 402 `wymagany-premium` dla konta `free`), gitleaks, osv-scanner, Trivy, semgrep, kontrola schematów `app.manifest.json` i `extensions.json`, akcja `obserwowalnosc-bramka` (r12), testy kontraktowe `izolacja`, `kody-odpowiedzi`, `prywatnosc` (r13) | `bramka-raport.json` bez błędów; bramka czerwona blokuje scalenie |
| 2. Scalenie do `main` | scalenie lokalne do `main` w `nexus-ai/kod` po zielonej bramce wszystkich części aplikacji (`repozytorium/wydania/budowa/scal-krok.sh`, bez PR); budowa artefaktu całej aplikacji `nexus-ai` wersji `<RRRRMMDD>-<GGMMSS>-<commit 8 znaków>` z `manifest.json`, `MANIFEST.sha256`, SBOM; przesyłka `nexus-ai--<wersja>` do skrzynki przyjęć `/danaco-projects/danaco-nexus-2.0/materialy/potok/wydania/incoming/` | przyjęcie podpisuje manifest; zdarzenie `platform.release.accepted` |
| 3. Przedsionek składnika | `nexus-wydania przedsionek builder <wersja>` → `nexus-platform uslugi migruj` i `uslugi przelacz --srodowisko przedsionek` (`builder.przedsionek.danaco-nexus.pl`, porty 9415 / 9416), migracje rolą `nexus_builder_migrator`, test dymny `smoke.ready` (`GET /health/ready`) i logowanie kontem testowym (`smoke.login`, sondy `smoke.public_probes`), obserwacja co najmniej 30 min, E2E składnika z atrapami sąsiadów | `platform.release.staged` z wynikiem dymu; E2E zielone |
| 4. Produkcja wewnętrzna | `nexus-wydania promuj` do kanału `wewnetrzna` rejestru (`/danaco-projects/danaco-nexus-2.0/materialy/potok/wydania/apps/ai/versions/<wersja>/files`), obserwacja po promocji | `platform.release.promoted`; potok aktualizuje wpis aplikacji w zamku ekosystemu |
| 5. Aplikacja w budowie głównej | potok zmienia wpis aplikacji `nexus-ai` w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`); `nexus-wydania ekosystem sprawdz` weryfikuje zamek, kontrakty, `registry/apps.json` i `registry/extensions.json`; potem złożenie ekosystemu i przedsionek ekosystemu (`test.danaco-nexus.pl`, E2E przekrojowe), potem promocja publiczna | `platform.ecosystem.staged`, E2E przekrojowe zielone; `platform.ecosystem.promoted` |
| Cofnięcie | składnik: przełączenie dowiązania `aplikacja/srodowiska/<srod>/builder/biezaca` na poprzednią wersję z rejestru (`platform.component.rolled_back`); ekosystem: poprzednia wersja zamka (`platform.ecosystem.rolled_back`); migracje wyłącznie addytywne w obrębie jednego wydania | czas cofnięcia < 2 min, test dymny zielony po cofnięciu |

Szczegóły artefaktów, testów E2E bramki i cofnięcia właściwe dla składnika podaje rozdział „Kroki wykonawcze” (podrozdziały o wydaniu).

Wartości z rejestru składników `nexus-platform/uslugi/skladniki.json` według `architektura-nexus.md` rozdz. 8.2–8.3 i rozstrzygnięć wiążących 11 i 12; pozycja w rejestrze `n` = 21. Blok portów `9200 + 10·n` = 9410–9419: produkcja `+0` (HTTP) i `+1` (port wewnętrzny z `/metrics`), `+2` drugi nasłuch HTTP (hosting), `+3` metryki procesu roboczego, `+4` metryki hostingu; przedsionek składnika `+5` / `+6`, przedsionek ekosystemu (`test`) `+7` / `+8`; procesy dodatkowe przedsionków z puli 9460–9499 (przydział w rejestrze, krok `platforma.E24`).

| Element | Wartość |
|---|---|
| Repozytorium | `nexus-ai/kod`, moduł `packages/builder` (gałąź `main`, scalanie lokalne po zielonej bramce; wydanie z całą aplikacją `nexus-ai`) |
| Konta systemowe | `nexus-builder` (produkcja), `nexus-builder-test` (przedsionek ekosystemu), `nexus-builder-przedsionek` (przedsionek składnika) |
| Baza PostgreSQL | `nexus_builder` (klaster produkcji 5433), role `nexus_builder_app` (DML) i `nexus_builder_migrator` (DDL, tylko jednostka `danaco-nexus-builder-migracje`); przedsionek ekosystemu `nexus_builder_test`, przedsionek składnika `nexus_builder_przedsionek` (klaster 5434) |
| Valkey | użytkownik ACL `nexus_builder`, klucze `builder:*`, strumień `nexus:events:builder`; przedsionek ekosystemu `nexus_builder_test`, `test:builder:*`; przedsionek składnika `nexus_builder_przedsionek`, `przedsionek:builder:*` |
| Qdrant | — |
| Host i trasy publiczne | `builder.danaco-nexus.pl` — `/` (moduł interfejsu w powłoce Nexus Home), `/api/builder/v1/*` (wariant poddomen; w wariancie ścieżek `https://danaco-nexus.pl/builder/` i ten sam prefiks API — decyzja właściciela, rozstrzygnięcie 18); przedsionek ekosystemu `builder.test.danaco-nexus.pl`, przedsionek składnika `builder.przedsionek.danaco-nexus.pl` |
| Trasy wewnętrzne | `/api/builder/v1/internal/*` i `/metrics` na porcie wewnętrznym `+1` (`127.0.0.1`), poza Caddy; `/health/live` i `/health/ready` na porcie HTTP (Caddy odpowiada na nie `404` z zewnątrz) |
| Sekrety | `/etc/danaco/nexus-home/<srodowisko>/builder/secrets/` (pliki 0600), do procesu przez `LoadCredential` |
| Inne zasoby | instancje aplikacji klientów `danaco-nexus-builder-instance@<id>` (bez portu publicznego, stan zbiorczo z procesu roboczego) |

| Jednostka | Rola | HTTP / wewn. (produkcja) | Metryki (produkcja) | HTTP / wewn. (przedsionek ekosystemu) | Metryki (przedsionek ekosystemu) | HTTP / wewn. (przedsionek składnika) | Metryki (przedsionek składnika) |
|---|---|---|---|---|---|---|---|
| `danaco-nexus-builder` | API stron, wersji, domen i instancji | 9410 / 9411 | 9411 | 9417 / 9418 | 9418 | 9415 / 9416 | 9416 |
| `danaco-nexus-builder-worker` | domeny, certyfikaty, aktualizacje instancji, zużycie, sprzątanie magazynu, wysyłka `event_outbox` | — | 9413 | — | z puli 9460–9499 | — | z puli 9460–9499 |
| `danaco-nexus-builder-hosting` | serwowanie opublikowanych stron po nagłówku `Host` | 9412 | 9414 | z puli 9460–9499 | z puli 9460–9499 | z puli 9460–9499 | z puli 9460–9499 |

Jednostki przedsionka ekosystemu mają przyrostek `-test`, przedsionka składnika `-przedsionek`; każda jednostka ma `OnFailure=danaco-powiadom@%n.service` i limity z rejestru.

## 4. Wkład do planu głównego i zależności między składnikami

| Składnik | Łączny nakład (osd) | Kroki na ścieżce krytycznej | Kamień milowy „składnik na produkcji wewnętrznej” | Zależności wejściowe |
|---|---|---|---|---|
| `builder` | 95,5 | `builder.01` → `.02` → `.03` → `.04` → `.05` → `.06` → `.10` → `.11` → `.18` → `.21` → `.20` (strony z kontraktem prywatności, 42,5 osd); równolegle po `.05`: `.08` → `.09` (domeny), `.22` (dostęp z przestrzeni) i `.08` → `.12` → `.13`/`.14`/`.15` → `.16` (instancje) | kamień „strony z podglądem, publikacją i cofnięciem” — pod `/s/` i subdomeną hostingu (po `builder.11` + `builder.08`); kamień „domeny własne klienta z TLS” (po `builder.09`); kamień „sklep i CRM dla klientów” (po `builder.12` z akceptacją `solutions/13-r13.md`, `builder.13`, `builder.14`, `builder.16`, `builder.21`, włączonych kopiach); kamień „składnik na produkcji wewnętrznej” — po `builder.20`: wpis `builder` w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) | fundament: `tozsamosc` (JWKS, zakres `nexus.builder`, zakres usługowy `nexus.builder.internal`, klienci OIDC instancji, procedura usunięcia konta: zdarzenie `identity.account.deleted`, trasa `receipts/builder`, wiersz w `deletion_consumers`), `platnosci` (oświadczenia planu, API uprawnień, `billing.entitlements.changed`, przyjmowanie zużycia), `platforma` (potok `r11`, Caddy z `caddy-dns/ovh`, Caddyfile, sudo pomocnika, nftables, `porty.yaml`, `nexus_security.audit`/`izolacja`/`static_sandbox`, kopie z MariaDB), `design`, `home` (powłoka, koordynator eksportu, `components.lock.json`), `migracja` (`r10`); aplikacje Free: `cloud` (import i eksport plików), `mail` (konto nadawcze instancji), `r04` (szyna zdarzeń), `r07` (powiadomienia); usługi Premium: `agent-nexus` (`agent-nexus.09`, `.12`: rejestr pakietów, `kind=program` z `site_mode`), `workspace` (`workspace.08`, `app_from_template` i `template_id` w `POST …/code-projects`), `studio` (biblioteka zasobów), `memory`, r12 (`r12.32` z korektą), r13 (`r13.13`, STRIDE pomocnika) |

### 4.1 Ustalenia z innymi dokumentami

| Opracowanie | Rozbieżność | Ustalenie `architektura-builder.md` | Zmiana wymagana w opracowaniu |
|---|---|---|---|
| `architektura-agent-nexus.md` | wcześniejsza wersja używała `kind=builder.site.build`, którego nie ma w `architektura-agent-nexus.md` rozdz. 8.1 | budowa jako `kind=program` (`program=pnpm`) z listą dozwoloną `builder` | `architektura-agent-nexus.md` 8.1: pola `site_mode` (`edit`/`build`) i `site_output_dir` w `payload` zadania `program`, wywołanie zwrotne `PUT /api/builder/v1/internal/builds/{id}/artifact`; tabela `agent.service_program_allowlist`: wiersz `builder → pnpm` |
| `architektura-agent-nexus.md` | (wcześniejsza wersja) rejestr narzędzi bez nowych narzędzi Builder | 6 nowych pozycji (rozdz. 4.1) | **zamknięte** — `architektura-agent-nexus.md` rozdz. 6 ma poz. 72–77, `builder` 18, razem 88 (74 widoczne, 14 ukrytych); `architektura-builder.md` przyjmuje te liczby, bez zmian w `architektura-agent-nexus.md` |
| `architektura-agent-nexus.md` | (wcześniejsza wersja) punkt wejścia `nexus.agent_tools` | `nexus_agent.tools` (`architektura-agent-nexus.md` D28) | **zamknięte** — zmiana po stronie `architektura-builder.md` (rozdz. 3, 4, `builder.06`) |
| `architektura-agent-nexus.md`, `architektura-workspace.md` | właściciel `app_from_template`: wcześniejsza wersja — `builder` z błędnym powołaniem na `architektura-agent-nexus.md`; `architektura-agent-nexus.md` poz. 2 i D31 oraz `architektura-workspace.md` — `workspace` | **`workspace`** (pakiet `nexus_workspace_agent_tools`); `app_templates` i archiwum szablonów zostają w `builder` (D13) | brak zmian w `architektura-agent-nexus.md`; `architektura-workspace.md` 4.6: przy `template_id` `nexus-workspace` pobiera archiwum z `GET /api/builder/v1/internal/app-templates/{template_id}/archive` tokenem usługi z zakresem `nexus.builder.internal` i sprawdza `Digest` |
| `solutions/13-r13.md` | wcześniejsza wersja: inny wyzwalacz usuwania i zależność od wycofanego modułu w `nexus-home` | jedyny wyzwalacz: zdarzenie `identity.account.deleted` z potwierdzeniem `receipts/builder` (rozstrzygnięcie wiążące 4); `builder` w `deletion_consumers` | **zamknięte** po stronie `architektura-builder.md` (rozdz. 6.1, 6.2, 12, 15.2, `builder.21`, D17, D24) |
| `solutions/12-r12.md` | R5: jednostki `nexus-builder-*` bez prefiksu `danaco-` | `danaco-nexus-builder`, `-hosting`, `-worker`, `danaco-nexus-builder-instance@` | **zamknięte** po stronie `architektura-builder.md` (rozdz. 3, 10, 14, wydanie, D23); `solutions/12-r12.md` może usunąć `architektura-builder.md` z wiersza R5 |
| `architektura-workspace.md` | kontrakt sprawdzenia zasobu i nazwy zdarzeń usunięcia „do uzgodnienia z `architektura-agents.md`–`architektura-video.md`” | `GET /api/builder/v1/internal/resources/{site\|app_instance}/{id}/access?user_id=`; zdarzenia `builder.site.deleted`, `builder.instance.deleted` z `resource_type`, `resource_id` | `architektura-workspace.md` 4.8: wpisać nazwy zdarzeń Builder do tabeli zdarzeń odbieranych |
| `architektura-workspace.md` | `SITE_CSP`/`_site_response` wspólne z modułem Kod — sprawa otwarta | wydzielenie do modułu `static_sandbox` pakietu `nexus-security` (`nexus-platform`), D19 | `architektura-workspace.md` rozdz. 7: zamiana rekomendacji „pakiet `nexus-builder`” na moduł `static_sandbox` pakietu `nexus-security` |
| `architektura-studio.md` | — (zgodne: D-06) | `asset_to_site` w Builder, odczyt przez trasę biblioteki Studio | brak; potwierdzić dokładną ścieżkę trasy biblioteki |
| `solutions/12-r12.md` | `builder` jako typ „API”, „usługi twórcze nie mają workerów” | typy API + API publiczne hostingu + worker + wsadowy; porty metryk 9411/9414/9413 | **zamknięte**: `solutions/12-r12.md` rozdz. 3 (wiersz 21), krok `r12.32` (2,5 osd, wykonanie w `builder.18`) |
| `solutions/13-r13.md` | brak w STRIDE: przejęcie domeny, nadużycie TLS na żądanie, wstrzyknięcie do pomocnika, izolacja instancji, podmiana wydania, AGPL; katalog 7.3 bez `instance.deleted` | wiersze z rozdz. 15.3; działania z rozdz. 7.1 | `solutions/13-r13.md` rozdz. 4: nowe wiersze; 7.3: `instance.deleted` (wymagane) oraz `domain.detached`, `instance.created`, `instance.suspended`, `account.purged`, `helper.denied` (proponowane); 8: okres retencji `builder` po utracie Premium; `r13.13`: przegląd pomocnika |

## 5. Wymagania obserwowalności i bezpieczeństwa w krokach składnika (`solutions/12-r12.md`, `solutions/13-r13.md`)

Reguła odliczania nakładu (polecenie właściciela 2026-10-04: piaskownica, obserwowalność i bezpieczeństwo liczone raz): do planu głównego wchodzi nakład kroków tego planu; kroki r12 i r13 przypisane do składnika są dla nich kryteriami odbioru, a do nakładu dolicza się wyłącznie „dopłatę r12” i „nakład netto r13” wskazane poniżej.

### 5.1 Obserwowalność (r12)

### 5.2 Kroki w repozytoriach składników (`solutions/12-r12.md`)

| Krok | Składnik | Zakres szczególny | Zależności | Kryterium szczegółowe | Nakład |
|---|---|---|---|---|---|
| `r12.32` | `builder` | `danaco-nexus-builder` (9411) + `danaco-nexus-builder-hosting` (9414: typ hosting, histogram TTFB) + `danaco-nexus-builder-worker` (9413: domeny, certyfikaty, instancje, zużycie); sonda instancji; sondy `tls_connect` hostingu; alerty `BuilderHostingErrors`, `BuilderCertificateExpiring`, `BuilderInstanceFailed`; budowy stron jako zadania agenta (`kind="program"`, `job_type="builder.site.build"`, `source_service="builder"`); rozbieżności R5, R8, R9 (R3, R6 usunięte) | `r12.14`; wykonanie w kroku `builder.18` | cele `:9411`, `:9413`, `:9414` (produkcja) `up == 1`, dawny port metryk hostingu 9447 nieużywany; instancja zatrzymana na przedsionku daje `BuilderInstanceFailed` w ≤ 15 min; SLO TTFB liczone na pulpicie SLO | 2,5 |

### 5.3 Reguła odliczania nakładu (pokrycie z planami `architektura-agent-nexus.md`–`architektura-video.md`) (`solutions/12-r12.md`)

| Krok r12 | Nakład r12 | Krok planu składnika (wiersz) | Nakład planu składnika | Dopłata r12 | Uzasadnienie dopłaty |
|---|---|---|---|---|---|
| `r12.32` | 2,5 | `builder.18` (`architektura-builder.md`) | 3 | 0 | — (jw.) |


### 5.4 Bezpieczeństwo i RODO (r13)

### 5.5 Reguła odliczania nakładu (`solutions/13-r13.md`)

| Krok r13 | Nakład przed odliczeniem | Krok realizujący (nakład w planie składnika) | Co jest tylko kryterium | Nakład netto r13 (do planu głównego) |
|---|---|---|---|---|
| r13.13 | 22 | `agent-nexus.03` (5), `.05` (3), `.12` (5), `.13` (7), `.27` (3); `ai.12` (3); `memory.10` (5), `memory.11`; `workspace.03`, `workspace.18`; `agents.13` (4); kroki bezpieczeństwa i retencji `builder`, `studio`, `video`, `audio` (`architektura-builder.md`–`architektura-audio.md`) | naprawy `§2.2`, `§4.5`–`§4.7`, `§4.10`–`§4.14`, `§4.17`, `§4.19`, `§5.1`, `§5.3`, `§5.5`; 404/402; testy izolacji każdego składnika; retencja; trasa `stop-runs`, konsument `identity.account.deleted` z potwierdzeniem `receipts` | 4,5 — dostosowanie 9 usług do zmian z 9.5 (wyzwalacz z `nexus-identity`, lista odbiorców `deletion_consumers` (`clients/deletion-consumers.json`), manifest części eksportu, testy kontraktowe `prywatnosc`; 0,5 na usługę) |

### 5.6 Kroki wdrożenia r13 (`solutions/13-r13.md`)

| Krok | Składnik | Opis | Zależności | Kryterium ukończenia (maszynowe) | Nakład |
|---|---|---|---|---|---|
| r13.25 | `builder` | zestaw `tests/instances/test_izolacja.py` (B1–B6) w bramce serwerowej, `IPAddressDeny` i gniazda uniksowe w szablonie jednostki instancji, wzorzec `sudoers`; reszta — kryteria kroków instancji i domen `architektura-builder.md` | kroki instancji i domen `architektura-builder.md`, r13.05 | B1–B6 zielone; `systemd-analyze security nexus-builder-instance@test` ≤ 4,0 | 2 |

### 5.7 Wkład na składnik (`solutions/13-r13.md`)

| Składnik | Nakład netto r13 (osobodni) | Kroki r13 na ścieżce krytycznej | Kamień milowy | Zależności wejściowe od fundamentu i aplikacji Free |
|---|---|---|---|---|
| `builder` | 3 (r13.13 0,5, r13.22 0,5, r13.25 2) | r13.25 przed instancjami klientów | instancje Builder wydane dopiero po B1–B6 | `architektura-builder.md` |


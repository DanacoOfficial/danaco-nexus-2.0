<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/builder.md -->
<!-- Responsibility:   Documents builder.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus Builder (`builder`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/builder.md` (para: plan wykonawczy `builder` (poza repozytorium)) |
| Składnik | `builder` — Nexus Builder, usługa Nexus Premium |
| Repozytorium | `nexus-ai/kod`, moduł `packages/builder` (repozytorium wewnętrzne aplikacji `nexus-ai`; w `repozytorium danaco-nexus-2.0` jako `nexus-ai/` przez git subtree) |
| Pozycja w tabeli składników | `n = 21` (rozdział „Identyfikatory składników” w `docs/architecture/overview.md`); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | usługi Nexus Premium (warstwa 3): Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów (w tym wymianę tokenu RFC 8693 dla usług warstwy 3 — krok „Wymiana tokenu RFC 8693”), kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), kontrakt kredytów (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Kontrakt kredytów dla usług Premium (rezerwacja, obciążenie, idempotencja, limity w toku)”) i punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium”; rejestracja działań w `extensions.json` usługi). Transport zdarzeń opisuje `docs/adr/0004-shared-data-and-sync.md`, obserwowalność — `docs/adr/0012-observability.md`, bezpieczeństwo i RODO — `docs/adr/0013-security-and-gdpr.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość |
|---|---|
| Identyfikator kodu, pozycja `n` | `builder`, 21 |
| Repozytorium | `nexus-ai/kod`, moduł `packages/builder` (gałąź `main`, scalanie lokalne po zielonej kontroli jakości; wydanie z całą aplikacją `nexus-ai`) |
| Konta systemowe | `nexus-builder` (produkcja), `nexus-builder-test` (przedsionek ekosystemu), `nexus-builder-przedsionek` (przedsionek składnika) |
| Baza PostgreSQL | `nexus_builder` (klaster produkcji 5436), role `nexus_builder_app` (DML) i `nexus_builder_migrator` (DDL, tylko jednostka `danaco-nexus-builder-migracje`); przedsionek ekosystemu `nexus_builder_test`, przedsionek składnika `nexus_builder_przedsionek` (klaster 5434) |
| Valkey | użytkownik ACL `nexus_builder`, klucze `builder:*`, strumień `nexus:events:builder`; przedsionek ekosystemu `nexus_builder_test`, `test:builder:*`; przedsionek składnika `nexus_builder_przedsionek`, `przedsionek:builder:*` |
| Qdrant | — |
| Host i trasy publiczne | `builder.danaco-nexus.pl` — `/` (moduł interfejsu w powłoce Nexus Home), `/api/builder/v1/*`; przedsionek ekosystemu `builder.test.danaco-nexus.pl`, przedsionek składnika `builder.przedsionek.danaco-nexus.pl` |
| Trasy wewnętrzne | `/api/builder/v1/internal/*` i `/metrics` na porcie wewnętrznym `+1` (`127.0.0.1`), poza Caddy; `/health/live` i `/health/ready` na porcie HTTP (Caddy odpowiada na nie `404` z zewnątrz) |
| Sekrety | `<katalog sekretów>/` (pliki 0600), do procesu przez `LoadCredential` |
| Inne zasoby | instancje aplikacji klientów `danaco-nexus-builder-instance@<id>` (bez portu publicznego, stan zbiorczo z procesu roboczego) |

Architektura i plan są parą (plan wykonawczy `builder` (poza repozytorium)). Kroki planu mają identyfikatory `builder.01` …; kroki innych planów zapisuje się `<składnik>.<numer>`, kroki rozwiązań przekrojowych — krok „Schematy: envelope.schema.json, registry.schema.json, forbidden-fields.json”, krok „Warunek wejścia: naprawy audytu 06 dotyczące kontroli cyklicznej i powiadomień w obecnym układzie”, krok „Kontrola 7 z migawką reguł i regułami własnymi” … (rozdział „Oznaczenia kroków planów” w `docs/architecture/overview.md`).

### 0.1 Porty i procesy składnika

| Jednostka | Rola | HTTP / wewn. (produkcja) | Metryki (produkcja) | HTTP / wewn. (przedsionek ekosystemu) | Metryki (przedsionek ekosystemu) | HTTP / wewn. (przedsionek składnika) | Metryki (przedsionek składnika) |
|---|---|---|---|---|---|---|---|
| `danaco-nexus-builder` | API stron, wersji, domen i instancji | 9410 / 9411 | 9411 | 9417 / 9418 | 9418 | 9415 / 9416 | 9416 |
| `danaco-nexus-builder-worker` | domeny, certyfikaty, aktualizacje instancji, zużycie, sprzątanie magazynu, wysyłka `event_outbox` | — | 9413 | — | z puli 9460–9499 | — | z puli 9460–9499 |
| `danaco-nexus-builder-hosting` | serwowanie opublikowanych stron po nagłówku `Host` | 9412 | 9414 | z puli 9460–9499 | z puli 9460–9499 | z puli 9460–9499 | z puli 9460–9499 |

Jednostki przedsionka ekosystemu mają przyrostek `-test`, przedsionka składnika `-przedsionek`; każda jednostka ma `OnFailure=danaco-powiadom@%n.service` i limity z rejestru.

### 0.2 Ustalenia wspólne z innymi dokumentami

| Sprawa | Ustalenie |
|---|---|
| Procesy i porty | rozdziały „Porty i procesy składnika”, „Repozytorium i moduły”, „Obserwowalność”; wiersz `builder` w rejestrze `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Tabela docelowa: 26 składników” z procesami roboczym i hostingu |
| Przeglądarka i BFF | klient poufny `nexus-builder-web`, proxy do `nexus-agent` (rozdział „REST /api/builder/v1”) |
| Strony klientów | rozdział „Publikacja, adresy docelowe i domeny własne” |
| Budowa strony | rozdział „Generowanie, edycja i podgląd”, krok „Budowa Web Kit przez zadanie kind=program” |

## 1. Cel i miejsce w ekosystemie


Nexus Builder to usługa Premium, w której Agent Nexus buduje dla klienta strony WWW i uruchamia gotowe aplikacje biznesowe (sklep, CRM, PMS), a klient je podgląda, poprawia, publikuje pod własną domeną i utrzymuje. Builder:

- przechowuje projekty stron (szkic, wersje, publikacje) i instancje aplikacji klienta;
- nie ma własnego modelu językowego ani proxy modeli — generowanie i edycja treści idą wyłącznie przez przebieg Agenta Nexus (`POST /api/agent/v1/runs`, `source_app=builder`);
- nie uruchamia programów serwera samodzielnie przy budowie stron — budowa (Astro, Pagefind, obróbka obrazów) idzie do `nexus-agent` jako zadanie `kind=program` (start od razu, bez kolejki) z listy dozwolonej usługi `builder` (rozdział „Budowa Web Kit jako zadanie kind=program (uzgodnienie z docs/architecture/agent-nexus.md)”), w piaskownicy bwrap;
- hostuje opublikowane strony (dziś `/s/<adres>/`, docelowo subdomena hostingu i domeny własne z TLS);
- zakłada, aktualizuje i usuwa izolowane instancje wzorcowych aplikacji z dziedziny `web` programów serwera;
- raportuje zużycie (miejsce, instancje, ruch, budowy) do `nexus-billing`.

Builder jest w całości Premium: nie ma punktu rozszerzeń w aplikacjach Free. Jedyny styk z Free: wyniki eksportowane do Nexus Cloud (`Nexus/Builder/`) i odnośniki do opublikowanych stron, które działają publicznie bez konta.

### 1.1 Rola w ekosystemie

Nexus Builder to usługa Premium, w której Agent Nexus buduje dla klienta strony WWW i uruchamia gotowe aplikacje biznesowe (sklep, CRM, PMS), a klient je podgląda, poprawia, publikuje pod subdomeną hostingu albo własną domeną z TLS i utrzymuje (wersje, cofnięcia, aktualizacje instancji). Builder nie ma własnego modelu: treść tworzy przebieg Agenta Nexus (`source_app=builder`, tryb `site`), budowy stron idą do `nexus-agent` jako `kind=program`, a instancje aplikacji klientów zakłada pomocnik `danaco-builder-instancja` z recept opartych na programach serwera dziedziny `web`. Builder hostuje opublikowane strony i raportuje zużycie (miejsce, instancje, ruch, budowy).

### 1.2 Zakres funkcji: Free i Premium

| Funkcja | Free | Premium |
|---|---|---|
| Projekty stron, edytor z rozmową, podgląd, wersje | brak (402); Builder nie ma punktów rozszerzeń w aplikacjach Free | pełne |
| Publikacja i hosting | strony opublikowane przez klienta Premium działają publicznie bez konta (odwiedzający nie potrzebują Nexusa) | subdomena hostingu, domeny własne z TLS na żądanie, limit `builder.published_sites` |
| Instancje aplikacji (sklep WooCommerce/Medusa, CRM EspoCRM, PMS QloApps/Odoo) | brak | izolowane instancje z kanałami aktualizacji i oknami serwisowymi |
| Szablony aplikacji dla modułu Kod | brak | archiwum szablonu dla `nexus-workspace` (`app_from_template`) |

### 1.3 Integracje z Nexus Home i innymi aplikacjami

| Składnik | Interfejs | Cel |
|---|---|---|
| `home` (Nexus Home) | moduł Builder w powłoce, trasy powłoki BFF (`/api/builder/v1/shell/*`, załącznik „Rejestr aplikacji”) | interfejs |
| `agent-nexus` | `POST /api/agent/v1/runs` (`source_app=builder`, tryb `site`), zadania `kind=program` (`job_type=builder.site.build`, wywołanie zwrotne `PUT /api/builder/v1/internal/builds/{build_id}/artifact`), pakiet `nexus_builder_agent_tools` (18 narzędzi), `allowlist/builder.yaml` (`pnpm`) | generowanie, edycja i budowa stron |
| `workspace` | `GET /api/builder/v1/internal/resources/{type}/{id}/access`, `GET /api/builder/v1/internal/app-templates/{template_id}/archive` | strony i instancje jako zasoby przestrzeni; szablony projektów kodu |
| `studio` | zasoby graficzne (`asset_to_site`), biblioteka | grafika na stronach |
| `cloud` | eksport stron do `Nexus/Builder/` | pliki klienta |
| `platnosci` | rezerwacje kredytów za budowy, liczniki `builder.published_sites`, zużycie miejsca i instancji | limity i rozliczenie |
| `platforma` | Caddy (subdomena hostingu, `tls/ask` dla domen własnych), jednostki `danaco-nexus-builder-instance@`, pomocnik z ograniczonym `sudoers` | hosting i izolacja instancji |

### 1.4 Co przejmuje z obecnych projektów

| Źródło (Nexus AI) | Miejsce docelowe | Rodzaj |
|---|---|---|
| `tworczy/strony.py`, `tools/strony.py` (`site_*`), `tools/kit_www.py`, `tools/zewnetrzne.py`, `tools/zasoby.py` (`asset_to_site`), `tools/aplikacje.py` (`app_templates`) | pakiet `nexus_builder_agent_tools` i magazyn stron | przenieść |
| `api/modules/strony.py` (`/s/…`), `publikacja.py` | proces hostingu i API publikacji | przenieść ze zmianą |
| `frontend/src/modules/strony`, `PanelPodgladuWww` | moduł Builder w powłoce | przenieść |
| dane `<dane>/pages/.meta`, szkice, `.wersje` | `sites`, `site_files`, `site_versions` (krok „Migracja stron z Nexus AI”) | migracja danych (`docs/adr/0010-start-without-data-migration.md`) |
| programy serwera dziedziny `web` (wzorcowe CRM, ERP, sklepy) | recepty instancji | zbudować od nowa |

### 1.5 Stan wyjściowy i źródła ustaleń

Źródła odczytane (Nexus AI, `main` `1166b63a`, tylko odczyt): `backend/nexus/tworczy/strony.py` (443 w.), `backend/nexus/tools/strony.py` (223 w.), `backend/nexus/tools/kit_www.py` (240 w.), `backend/nexus/api/modules/strony.py` (576 w.), `backend/nexus/tools/aplikacje.py` (310 w.), `backend/nexus/platnosci/publikacja.py` (231 w.), `backend/nexus/tworczy/uwagi_witryny.py`, `backend/nexus/sciezki_programow.py`, `backend/nexus/tools/programy.py` (parametr `strona`, w. 146–147, 678–682, 792–880), `backend/nexus/agent/tryby/strona.md`, `backend/nexus/config.py` (`strony_dir`, `tworczy_site_max_mb`), `backend/nexus/usuwanie_konta.py` (`_usun_strony`), `backend/nexus/platnosci/uprawnienia.py` (`Limity.strony`), `frontend/src/modules/strony/` (`api.ts`, `SiteList.tsx`, `SiteEditor.tsx`, testy), `docs/moduly/tworczy.md`, `deploy/caddy/przelaczenie-domeny.caddy.projekt`, `deploy/dns/ustaw-dns.py`, `backend/tests/test_publikacja_stron.py`, `test_aplikacje.py`, `test_podglad_www.py`, `backend/nexus/tools/zasoby.py` (`asset_to_site`, w. 206–241), `backend/nexus/tools/zewnetrzne.py` (`site_vendor_assets`, w. 1–14, 118–199)

## 2. Stan wyjściowy (fakty z kodu)


| Obszar | Stan w Nexus AI | Źródło |
|---|---|---|
| Magazyn | pliki na dysku `<dane>/pages/`: szkic `<adres>/`, publikacja `.opublikowane/<adres>/`, wersje `.wersje/<adres>/v0001…` (pełne kopie katalogu, najwyżej 50), metadane `.meta/<adres>.json` (bez bazy danych) | `tworczy/strony.py` w. 1–12, 58, 356–378 |
| Walidacja | adres `^[a-z0-9](?:[a-z0-9-]{0,46}[a-z0-9])?$` (globalny, 48 znaków), ścieżki bez `..`, ukrytych segmentów i ścieżek bezwzględnych, do 8 poziomów; 28 dozwolonych rozszerzeń; plik tekstowy 2 MB, plik 50 MB, 2000 plików, strona 200 MB (`DANACO_NEXUS_2_CREATIVE_SITE_MAX_MB`) | `tworczy/strony.py` w. 28–58, 87–126, 278–284 |
| Izolacja kont | `owner` w metadanych; cudza strona zwraca „nie istnieje” (404) | `tworczy/strony.py` w. 151–190 |
| Publikacja | agent tylko prosi (`publish_request`), publikuje użytkownik przyciskiem; publikacja = kopia szkicu przez katalog `.nowa` i podmianę `rename`, potem migawka „Publikacja” | `tworczy/strony.py` w. 399–427, `tools/strony.py` w. 166–206 |
| Cofnięcie | przywrócenie wersji do **szkicu** (z migawką „Przed przywróceniem”); cofnięcie publikacji wymaga ponownej publikacji | `tworczy/strony.py` w. 380–395 |
| Podgląd | token HMAC-SHA256 ważny 12 h, klucz `strony/.klucz` (0600), adres `/api/strony/<adres>/podglad/<token>/…`, ramka `iframe sandbox` bez `allow-same-origin`, opcjonalny skrypt narzędzi inspekcji | `api/modules/strony.py` w. 1–8, 100–133, 421–451, 556–571 |
| Serwowanie | `/s/<adres>/…` z CSP `sandbox` (pochodzenie „null”), `Cache-Control: public, max-age=300`, przekierowanie 308 katalogów bez ukośnika, własne `404.html` | `api/modules/strony.py` w. 37–46, 454–553 |
| Limity planu | `DANACO_NEXUS_2_SITES_LIMITS` (liczba opublikowanych stron na plan, okres próbny 0), 402 przy przekroczeniu; pętla `wycofaj_ponad_limit` z karencją `DANACO_NEXUS_2_SITES_GRACE_DAYS` i wiadomością `strony-wycofanie` | `platnosci/publikacja.py` |
| Uwagi przed publikacją | wykrywanie zasobów z cudzych serwerów i cudzego `canonical` (`do_sprzatniecia`) | `tworczy/uwagi_witryny.py`, `tools/strony.py` w. 189–205 |
| Katalog szablonów | Danaco Web Kit (Astro + Tailwind 4): 12 presetów branżowych, 52 motywy, 261 sekcji w 34 rodzinach, 2 aplikacje (`landing-single`, `next-dashboard`); kolekcja 1032 szablonów otwartych, 79 z gotową witryną | `tools/kit_www.py`, `<zestaw narzędzi web>`, `…/kolekcja/szablony` (odczyt 2026-10-03) |
| Szablony aplikacji | `app_templates`, `app_from_template` — kopia do projektu modułu Kod (zestaw Danaco + pozycje kolekcji z `charakter` ∈ {aplikacja, panel}); docelowo `app_templates` w `builder`, `app_from_template` w `workspace` (`docs/architecture/agent-nexus.md`, decyzja „Przypisania sporne”, `docs/architecture/workspace.md`) | `tools/aplikacje.py` |
| Programy na stronie | `run_program` z parametrem `strona`: szkic kopiowany do `strona/` katalogu roboczego, zmiany wracają przez magazyn z kontrolą limitów | `tools/programy.py` w. 678–682, 792–880 |
| Tryb rozmowy | `agent/tryby/strona.md`: strona statyczna bez kroku budowy, CDN skryptów z listy CSP, zakaz `localStorage` (piaskownica) | `agent/tryby/strona.md` |
| Sieć | `/s/*` obsługuje aplikacja (Caddy `@aplikacja`), `noindex, nofollow`; decyzja o `/s/*` przy rozdziale witryny otwarta | `deploy/caddy/przelaczenie-domeny.caddy.projekt` w. 52–60 |
| Caddy | 2.11.4, moduł `tls.permission.http` jest (TLS na żądanie z zapytaniem `ask`), **brak modułu `dns.providers.ovh`** (certyfikat wieloznaczny przez DNS-01 wymaga przebudowy Caddy) | `caddy list-modules` |
| Instancje aplikacji | **nie istnieją**; w `<katalog programów>/web` leżą wyłącznie wydania wzorcowe („nie działa stale — instancja w katalogu projektu z własną bazą”) | README programów |
| Kopie | Veeam OVH (cały serwer co noc) + zrzuty `danaco-kopia-przed.sh`: PostgreSQL Nexusa, PostgreSQL w kontenerach, Qdrant, Valkey — **bez MariaDB**; stan 2026-10-03: kopie wyłączone, czekają na zatwierdzenie pakietów przez właściciela | `<katalog usług>/backup/README.md` |

## 3. Repozytorium i moduły


Repozytorium `nexus-builder` (GitHub `DanacoGroup`), Python 3.12 + FastAPI (jak Nexus AI), interfejs React jako moduł powłoki Nexus Home (`nexus-design`).

```
nexus-builder/
  apps/api/nexus_builder/
    api/
      sites.py            # /api/builder/v1/sites, files, versions, preview, publish-requests
      deployments.py      # publikacje i cofnięcia
      domains.py          # domeny własne, weryfikacja
      instances.py        # instancje aplikacji
      catalog.py          # szablony, sekcje, presety, typy aplikacji
      usage.py            # stan limitów i zużycia
      internal.py         # /api/builder/v1/internal: tls/ask, hosts, resources/.../access, builds/.../artifact,
                          # app-templates/.../archive
      bff.py              # logowanie nexus-builder-web, sesja w Valkey, ciasteczko __Host-nexus_builder_session, shell/*, proxy /agent/*
      health.py           # /health/live, /health/ready (standard `docs/adr/0012-observability.md`, decyzja „punkty HTTP każdego procesu z portem”, rozstrzygnięcie wiążące „Kontrola stanu i metryki”)
    privacy/
      purge.py            # konsument identity.account.deleted: wycofanie, domeny, instancje, strony, bloby; potwierdzenie receipts/builder
      export.py           # konsument identity.account.export_requested: część eksportu (strony ZIP, metadane instancji), PUT do nexus-identity
    access/
      workspace_links.py  # odwołania z przestrzeni (zdarzenia workspace.resource.*), sprawdzenie roli w `docs/architecture/workspace.md`
    audit.py              # zapis builder.audit_log w transakcji działania (nexus_security.audit)
    outbox.py             # zdarzenia builder.* przez tabelę event_outbox (jak agent.event_outbox w `docs/architecture/agent-nexus.md`)
    storage/
      paths.py            # walidacja adresów i ścieżek (z tworczy/strony.py)
      blobs.py            # magazyn plików adresowany treścią (sha256)
      drafts.py           # szkic jako drzewo site_files
      versions.py         # migawki jako manifesty
      findings.py         # uwagi przed publikacją (z tworczy/uwagi_witryny.py)
    hosting/
      app.py              # proces serwujący strony: Host → wdrożenie aktywne → plik
      headers.py          # CSP i nagłówki (z api/modules/strony.py)
      preview.py          # tokeny HMAC podglądu
    domains/
      verify.py           # TXT, CNAME/A/AAAA, CAA
      monitor.py          # okresowa rewizja domen i wygasania certyfikatów
    instances/
      catalog.py          # receptury typów aplikacji (program, wersja, silnik bazy, profil zasobów)
      recipes/            # woocommerce.py, medusa.py, espocrm.py, qloapps.py, odoo_pms.py, pocketbase.py
      provisioner.py      # zlecenia do pomocnika uprzywilejowanego
      updates.py          # aktualizacje instancji
    packages/agent-tools/          # pakiet nexus_builder_agent_tools (punkt wejścia nexus_agent.tools, `docs/architecture/agent-nexus.md`, rozdziały „Repozytorium i moduły” i „Rejestr narzędzi i ich składniki docelowe”, decyzja „Punkty wejścia pakietów”):
                          # 18 narzędzi: site_*, site_kit_catalog, app_templates, asset_to_site, instance_*, domain_status
    limits.py             # limity planu (z platnosci/publikacja.py)
    usage.py              # raporty zużycia do nexus-billing
    events.py             # publikacja i odbiór zdarzeń r04
    migrations/           # Alembic, schemat builder
  frontend/src/builder/   # SiteList, SiteEditor, Deployments, Domains, Instances, Catalog
  deploy/
    systemd/              # builder, builder-hosting,
                          # builder-worker, danaco-nexus-builder-instance@.service
    sbin/danaco-builder-instancja   # pomocnik uprzywilejowany (useradd, baza, jednostka, Caddy)
    sudoers/nexus-builder # jedyny wpis sudo konta usługi (rozdział „Pomocnik danaco-builder-instancja i instancje klientów — wymagania bezpieczeństwa”)
    nftables/builder-instances.nft  # filtr ruchu wychodzącego grupy kont instancji
    caddy/builder.caddy   # blok TLS na żądanie i import fragmentów instancji
  observability/          # alerts.yml, slo.yml, dashboard.json (standard `docs/adr/0012-observability.md`)
  tests/ e2e/ tests/security/   # testy pomocnika, izolacji instancji, kontraktu prywatności
```

Procesy:

| Proces | Jednostka | Rola | Typ według `docs/adr/0012-observability.md` | Port metryk (produkcja / przedsionek) | Punkty zdrowia |
|---|---|---|---|---|---|
| API | `builder` | REST i BFF `/api/builder/v1`, trasy `/api/builder/v1/internal` | API | 9411 / 9416 (przedsionek składnika) | `/health/live`, `/health/ready` (baza, Valkey, JWKS, magazyn blobów zapisywalny) |
| Hosting | `builder-hosting` | serwowanie opublikowanych stron po nagłówku `Host`; bez sesji, rola bazy tylko do odczytu | API (publiczny ruch stron) | 9414 / z puli 9460–9499 (nasłuch HTTP 9412) | `/health/live`, `/health/ready` (baza w trybie odczytu, magazyn blobów czytelny, Valkey) — z zewnątrz Caddy odpowiada `404` |
| Proces roboczy | `builder-worker` | rewizja domen, karencje limitów, aktualizacje instancji (przez pomocnik), kontrola zdrowia instancji, zbieranie zużycia, sprzątanie blobów, `audit_forwarder`, wysyłka `event_outbox` | worker | 9413 / z puli 9460–9499 | `/health/live`, `/health/ready` (baza, Valkey, `sudo -n -l` pomocnika, ostatni sukces zadań cyklicznych) |
| Instancja klienta | `builder-instance@<id>` | jedna aplikacja klienta (sklep, CRM, PMS) | poza rejestrem `docs/adr/0012-observability.md` (kod obcy) | brak `/metrics`; zużycie z cgroup czyta proces roboczy | test zdrowia receptury (HTTP 200 strony głównej i panelu) wykonywany przez proces roboczy co 60 s |
| Pomocnik uprzywilejowany | `danaco-builder-instancja` (sudo tylko dla konta usługi i tylko ten plik) | konto systemowe instancji, baza, jednostka, fragment Caddy, `caddy reload` | wsadowy | kolektor plików tekstowych node_exportera (`nexus_builder_helper_runs_total`) | — |

## 4. Narzędzia agenta site_* i kit_www — miejsce docelowe


Mechanizm zgodny z `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”: Builder jest **właścicielem kodu** narzędzi i wydaje pakiet Pythona `nexus_builder_agent_tools` (katalog `apps/api/nexus_builder/agent_tools/`, punkt wejścia `nexus_agent.tools` — `docs/architecture/agent-nexus.md`, rozdział „Repozytorium i moduły”, decyzja „Punkty wejścia pakietów”; nazwa `nexus.agent_tools` z wydania 1 wycofana); **miejscem wykonania** jest zawsze serwer narzędzi `nexus-agent` w kontekście przebiegu (piaskownica, kredyty, `run_id`, `owner_id` obowiązkowy). Narzędzie woła API Builder tokenem delegowanym przebiegu z zakresem `nexus.builder`. Wersja pakietu jest przypięta w budowie głównej (plik `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`)). Nazwy narzędzi zostają (model ich używa, tryb `strona.md` je wymienia; stały prefiks pamięci podręcznej promptu według `docs/architecture/agent-nexus.md`).

| Narzędzie (dziś) | Plik źródłowy | Zachowanie dziś | Miejsce docelowe | Wywołuje w Builder | Zmiana |
|---|---|---|---|---|---|
| `site_list` | `tools/strony.py` | lista stron albo plików szkicu, 10 ostatnich wersji | `packages/agent-tools/sites.py` | `GET /sites`, `GET /sites/{site_id}/files` | `site` przyjmuje adres albo `site_id` |
| `site_read_file` | `tools/strony.py` | odczyt pliku tekstowego szkicu | `packages/agent-tools/sites.py` | `GET /sites/{site_id}/files/{path}` | bez zmian |
| `site_write_file` | `tools/strony.py` | zapis całego pliku, limity | `packages/agent-tools/sites.py` | `PUT /sites/{site_id}/files/{path}` | po zapisie zdarzenie `builder.draft.changed` (odświeża podgląd zamiast nasłuchu `tool.finished`) |
| `site_import_file` | `tools/strony.py` | plik z rozmowy do strony | `packages/agent-tools/sites.py` | `POST /sites/{site_id}/files:import` | źródło: plik rozmowy (`nexus-agent`) albo plik Nexus Cloud (`cloud_path`) |
| `site_delete_file` | `tools/strony.py` | usunięcie pliku szkicu | `packages/agent-tools/sites.py` | `DELETE /sites/{site_id}/files/{path}` | bez zmian |
| `site_save_version` | `tools/strony.py` | migawka szkicu | `packages/agent-tools/sites.py` | `POST /sites/{site_id}/versions` | migawka jako manifest (bez kopii plików) |
| `site_publish` | `tools/strony.py` | tylko prośba o publikację, sprawdzenie limitu, `do_sprzatniecia` | `packages/agent-tools/sites.py` | `POST /sites/{site_id}/publish-requests` | bez zmian zasady: publikuje wyłącznie użytkownik |
| `site_unpublish` | `tools/strony.py` | wycofanie publikacji od razu | `packages/agent-tools/sites.py` | `POST /sites/{site_id}/unpublish` | operacja odwracalna, zapis w `audit_log` |
| `site_kit_catalog` | `tools/kit_www.py` | katalog Web Kit i kolekcji, wyszukiwanie szablonów i sekcji | `packages/agent-tools/catalog.py` + `catalog.py` | `GET /catalog/templates`, `/catalog/sections`, `/catalog/presets` | ścieżki z `sciezki_programow` przechodzą jako konfiguracja `BUILDER_KIT_DIR`, `BUILDER_COLLECTION_DIR` |
| `app_templates` | `tools/aplikacje.py` | spis szablonów aplikacji | `packages/agent-tools/catalog.py` | `GET /catalog/app-templates` | — |
| `app_from_template` | `tools/aplikacje.py` | kopia szablonu do projektu modułu Kod | **poza pakietem Builder**: pakiet `nexus_workspace_agent_tools` repozytorium `nexus-workspace` (właściciel kodu `workspace` — `docs/architecture/agent-nexus.md` poz. 2 i decyzja „Przypisania sporne”, `docs/architecture/workspace.md`, rozdział „Repozytorium i moduły” i tabela migracji) | nic w API publicznym Builder; `nexus-workspace` pobiera szablon trasą `GET /api/builder/v1/internal/app-templates/{template_id}/archive` przy obsłudze `POST /api/workspace/v1/workspaces/{workspace_id}/code-projects` z `template_id` | projekt kodu powstaje i należy do `nexus-workspace`; Builder dostarcza wyłącznie katalog i archiwum szablonu; wynik budowy wraca przez `site_deploy_build` |
| `asset_to_site` | `tools/zasoby.py` w. 206–241 | materiał z biblioteki serwera (`grafika`, `ruch`, `media`) do szkicu | `packages/agent-tools/sites.py` (`docs/architecture/studio.md`, decyzja „asset_to_site i zapis do_strony wygaszone w Studio”: wygaszone w Studio, właściciel `builder`) | odczyt materiału z biblioteki Studio (trasa biblioteki `docs/architecture/studio.md`, `GET /api/studio/v1/library/...`), zapis `PUT /sites/{site_id}/files/{path}` | sprawdzenie typu i rozmiaru po stronie Builder (`check_file_path`) |
| `site_vendor_assets` | `tools/zewnetrzne.py` w. 118–199 | pobranie skryptów, arkuszy i zdjęć z cudzych serwerów do szkicu, podmiana odwołań | `packages/agent-tools/sites.py` | `GET /sites/{site_id}/files`, `GET`/`PUT /sites/{site_id}/files/{path}` | pobieranie w `nexus-agent` przez wspólną kontrolę adresu `nexus-platform` (`docs/adr/0013-security-and-gdpr.md` STRIDE nr 28, zastępuje `check_url` z `research/web.py`); limit rozmiaru i liczby plików bez zmian |
| `run_program` z `strona` | `tools/programy.py` | szkic do `strona/`, zmiany wracają do szkicu | zostaje w `nexus-agent` (`docs/architecture/agent-nexus.md`) | `GET /sites/{site_id}/archive`, `PUT /sites/{site_id}/files:batch` | wymiana przez API zamiast bezpośredniego `site_store` |
| — (nowe) `site_build` | — | — | `packages/agent-tools/sites.py` | `POST /sites/{site_id}/builds` | budowa strony z Web Kit (Astro + Pagefind) jako zadanie `kind=program` (`program=pnpm`) z listy dozwolonej usługi `builder` — rozdział „Budowa Web Kit jako zadanie kind=program (uzgodnienie z docs/architecture/agent-nexus.md)” |
| — (nowe) `site_deploy_build` | — | — | `packages/agent-tools/sites.py` | `POST /sites/{site_id}/files:batch` z katalogu wyniku projektu Workspace (`GET /api/workspace/v1/code-projects/{project_id}/archive`) | statyczny wynik aplikacji (`dist/`) jako szkic strony typu `app_static` |
| — (nowe) `site_rollback` | — | — | `packages/agent-tools/sites.py` | `POST /sites/{site_id}/rollback-requests` | tylko prośba; cofa użytkownik |
| — (nowe) `instance_request` | — | — | `packages/agent-tools/instances.py` | `POST /instances` z `status=awaiting_confirmation` | agent proponuje instancję, zakłada użytkownik |
| — (nowe) `instance_status` | — | — | `packages/agent-tools/instances.py` | `GET /instances/{id}` | tylko odczyt |
| — (nowe) `domain_status` | — | — | `packages/agent-tools/domains.py` | `GET /domains/{id}` | tylko odczyt; zwraca brakujące rekordy DNS do przekazania klientowi |

### 4.1 Wpis do rejestru narzędzi `docs/architecture/agent-nexus.md` (zgłoszenie korekty)

Rejestr `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe” przypisuje do `builder` 12 narzędzi dzisiejszego rejestru (poz. 1, 22, 59–66, 69, 71); poz. 2 `app_from_template` należy do `workspace` (`docs/architecture/agent-nexus.md`, decyzja „Przypisania sporne”, `docs/architecture/workspace.md`). Nowe pozycje rejestru (widoczne dla agenta, składnik `builder`, sposób „pakiet”) są już w `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”, pod numerami 72–77 — tabela niżej potwierdza ich zakres:

| Nowa pozycja | Narzędzie | Widoczne | Składnik | Sposób | Działanie nieodwracalne |
|---|---|---|---|---|---|
| 72 | `site_build` | tak | `builder` | pakiet; zleca zadanie `kind=program` w imieniu usługi `builder` | nie |
| 73 | `site_deploy_build` | tak | `builder` | pakiet | nie (zapis do szkicu) |
| 74 | `site_rollback` | tak | `builder` | pakiet; tylko prośba (`rollback-requests`), zatwierdza użytkownik | nie |
| 75 | `instance_request` | tak | `builder` | pakiet; tylko propozycja `awaiting_confirmation`, zakłada użytkownik | nie |
| 76 | `instance_status` | tak | `builder` | pakiet; odczyt | nie |
| 77 | `domain_status` | tak | `builder` | pakiet; odczyt | nie |

Stan zgodny z `docs/architecture/agent-nexus.md`: pakiet `nexus_builder_agent_tools` ma **18 narzędzi** (12 przeniesionych + 6 nowych); rejestr docelowy całości liczy 88 narzędzi (74 widoczne, 14 ukrytych) i to kryterium kroku „Rejestr narzędzi z pakietów składników” zostaje bez zmian — `docs/architecture/builder.md` nie zgłasza do niego korekty. Żadne narzędzie Builder nie publikuje, nie cofa publikacji, nie zakłada ani nie usuwa instancji bez akcji użytkownika — wyjątkiem pozostaje `site_unpublish` (działanie odwracalne, wpis `audit_log` z `actor_type=agent_run`), zgodnie z dzisiejszym zachowaniem.

## 5. Typy projektów i program serwera bazowy


Wybór oparty na odczytanych README wydań wzorcowych. Kryteria: zgodność z kopiami (PostgreSQL objęty zrzutami, MariaDB nie), lekkość (PHP przez FrankenPHP zamiast stosu Node 3 GB), język polski i lokalne integracje, licencja pozwalająca na hosting dla klientów.

| Typ (`app_type`) | Program bazowy (wersja) | Silnik i baza | Uzasadnienie | Warianty odrzucone w pierwszym wydaniu |
|---|---|---|---|---|
| strona (`site_static`) | od nowa w `nexus-builder` na bazie istniejącego magazynu stron Nexus AI; treść ze zbiorów Danaco Web Kit i kolekcji szablonów | pliki statyczne (magazyn Builder), bez bazy | działa produkcyjnie; brak kroku budowy | — |
| strona z Web Kit (`site_kit`) | Danaco Web Kit (Astro, Tailwind 4, Pagefind), `<zestaw narzędzi web>` | budowa jako zadanie agenta; wynik statyczny | strony wielostronicowe (200+ podstron) z kolekcji treści | Hugo, Zola (zostają dostępne agentowi przez `run_program`) |
| sklep (`shop_woocommerce`) — domyślny | WordPress 7.1.2 pl_PL + WooCommerce 11.1.2 (`web/woocommerce`, WP-CLI `wp`) | FrankenPHP (PHP 8.5) + MariaDB | najwięcej wtyczek PL (faktury, InPost, Przelewy24), panel znany klientom | PrestaShop 9.1.5, Shopware 6.7, Sylius 2, Bagisto 2 |
| sklep bez szablonu (`shop_medusa`) | Medusa 2.18 (`web/medusa`) + front z Web Kit (preset `ecommerce-showcase`) | Node 26 + PostgreSQL + Valkey | pełne kopie (PostgreSQL), front budowany przez agenta jak strona | Saleor 3.23, Vendure 3.7 |
| CRM (`crm_espocrm`) | EspoCRM 10.0.8 (`web/espocrm`) | FrankenPHP + PostgreSQL | lekki, `user-lang=pl_PL`, pełne REST API, logowanie OIDC | Twenty 2.41 (Node, ciężka budowa), Frappe CRM 1.85 (MariaDB + bench), SuiteCRM 8, Krayin 2.2 |
| PMS hotelowy (`pms_qloapps`) | QloApps 1.7.0 (`web/qloapps`) | FrankenPHP + MariaDB | jedyny gotowy system rezerwacji hotelowych z recepcją i płatnością online | moduł `pms` Odoo istnieje tylko w gałęziach 14.0/16.0 |
| PMS nieruchomości (`pms_odoo`) | Odoo 19 Community + OCA pms 19.0 (`web/odoo`, `web/oca-pms`; moduły `pms_base`, `pms_contract`, `pms_sale`, `pms_website`) | Python 3.12 + PostgreSQL | zarządzanie obiektami, lokalami, umowami; PostgreSQL | — |
| aplikacja (`app_static`) | szablony `app_templates` (2 z Web Kit + aplikacje kolekcji; katalog w Builder), projekt kodu zakładany i budowany w Workspace (`app_from_template`, pakiet `nexus_workspace_agent_tools`) | wynik statyczny w magazynie Builder | panele, pulpity, PWA bez własnego serwera | — |
| aplikacja z zapleczem (`app_pocketbase`) | PocketBase (`serwery/pocketbase`, program `pocketbase`) + front `app_static` | jedna binarka + SQLite w katalogu instancji | konta, kolekcje z regułami, pliki, REST — zaplecze bez pisania serwera | Directus 12, Strapi 5, Payload 3 (cięższe; do drugiego wydania) |
| poza pierwszym wydaniem | Odoo 19 (ERP), Cal.com, Easy!Appointments (rezerwacje wizyt), InvoiceShelf (faktury), Ghost 6 (blog i newsletter), Vikunja/Plane/OpenProject (projekty) | — | katalog receptur rozszerzalny bez zmiany schematu (`app_type` jako tekst sprawdzany z `instances/catalog.py`) | — |

Znaczenie „PMS” w zleceniu jest niejednoznaczne (hotel albo nieruchomości) — **NIEZNANE — do decyzji właściciela**; plan zakłada QloApps jako domyślny, Odoo + OCA pms jako drugi wariant (krok „Receptury PMS”).

## 6. Interfejsy


### 6.1 REST `/api/builder/v1`

Przeglądarka uwierzytelnia się sesją BFF: klient poufny `nexus-builder-web`, ciasteczko `__Host-nexus_builder_session`, `X-Nexus-Request` i kontrola `Origin` (`docs/architecture/overview.md`, rozdziały „Ustalenia” i „Granice zaufania i zasady”); tokeny wyłącznie po stronie serwera. Klienci natywni wołają te same trasy tokenem OIDC z PKCE w nagłówku `Authorization`. Każda trasa wymaga zakresu `nexus.builder` i oświadczeń `nexus_plan=premium`, `nexus_active=true`; brak Premium — 402 `wymagany-premium` (`service=builder`); obiekt innego konta — 404 `nie-znaleziono`; błędy według katalogu `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”. Rozmowa edytora z agentem (panel `@nexus/agent-embed`) idzie przez proxy BFF `/api/builder/v1/agent/*` do `/api/agent/v1/*` (token z wymiany RFC 8693, SSE bez buforowania; zasada `docs/architecture/ai.md`, decyzja „Klient czatu łączy się ze strumieniem SSE nexus-agent przez proxy BFF nexus-ai”). Trasy powłoki w BFF (załącznik „Rejestr aplikacji”): `GET /api/builder/v1/shell/context`, `PATCH …/shell/preferences`, `GET …/shell/suggest`, `GET …/shell/avatar`, `GET …/auth/login`, `GET …/auth/callback`, `POST …/auth/logout`; klient `nexus-builder-service` z zakresami `nexus.home.internal` i `nexus.search.internal`; zależność: krok „Kontekst powłoki i API wewnętrzne powłoki”, krok „@nexus/design-shell”.

| Metoda | Ścieżka | Zakres | Opis |
|---|---|---|---|
| GET | `/api/builder/v1/sites` | `nexus.builder` | lista stron konta (filtr `workspace_id`, `kind`), od ostatnio zmienianej |
| POST | `/api/builder/v1/sites` | `nexus.builder` | założenie strony (`title`, `address?`, `description`, `kind`, `template_ref?`); adres z tytułu jak `slugify`; 409 przy zajętym adresie |
| GET | `/api/builder/v1/sites/{site_id}` | `nexus.builder` | szczegóły, aktywne wdrożenie, prośba o publikację, `preview_url` |
| PATCH | `/api/builder/v1/sites/{site_id}` | `nexus.builder` | tytuł, opis |
| DELETE | `/api/builder/v1/sites/{site_id}` | `nexus.builder` | usunięcie strony z wersjami i publikacją (nieodwracalne, `audit_log`, wymaga `confirm=address`) |
| POST | `/api/builder/v1/sites/{site_id}/conversation` | `nexus.builder` | rozmowa edycji: istniejąca albo nowa (`POST /api/agent/v1/runs` z `source_app=builder`, `context_refs=[builder:site:<id>]`, `mode=strona`) |
| GET | `/api/builder/v1/sites/{site_id}/files` | `nexus.builder` | pliki szkicu (ścieżka, rozmiar, `sha256`, czas) |
| GET | `/api/builder/v1/sites/{site_id}/files/{path}` | `nexus.builder` | treść pliku tekstowego |
| PUT | `/api/builder/v1/sites/{site_id}/files/{path}` | `nexus.builder` | zapis pliku (tekst albo binarny), limity rozmiaru i liczby plików |
| DELETE | `/api/builder/v1/sites/{site_id}/files/{path}` | `nexus.builder` | usunięcie pliku |
| POST | `/api/builder/v1/sites/{site_id}/files:import` | `nexus.builder` + `nexus.cloud.read` dla `cloud_path` | import pliku z rozmowy albo z Nexus Cloud |
| PUT | `/api/builder/v1/sites/{site_id}/files:batch` | `nexus.builder` | zamiana zestawu plików jedną operacją (wynik `run_program`, budowy, `site_deploy_build`); wszystko albo nic |
| GET | `/api/builder/v1/sites/{site_id}/archive` | `nexus.builder` | szkic jako `tar.zst` (dla `run_program` i eksportu) |
| POST | `/api/builder/v1/sites/{site_id}/export` | `nexus.builder` + `nexus.cloud.write` | zapis wersji do Nexus Cloud `Nexus/Builder/<adres>/<wersja>.zip` |
| GET | `/api/builder/v1/sites/{site_id}/preview` | `nexus.builder` | nowy podpisany `preview_url` (TTL 12 h) |
| GET | `/api/builder/v1/sites/{site_id}/versions` | `nexus.builder` | wersje od najnowszej |
| POST | `/api/builder/v1/sites/{site_id}/versions` | `nexus.builder` | migawka szkicu (`note`) |
| POST | `/api/builder/v1/sites/{site_id}/versions/{version_id}/restore` | `nexus.builder` | przywrócenie wersji do szkicu (bieżący szkic zapisany jako wersja) |
| POST | `/api/builder/v1/sites/{site_id}/publish-requests` | `nexus.builder` | prośba agenta o publikację; zwraca `findings` (`do_sprzatniecia`) |
| DELETE | `/api/builder/v1/sites/{site_id}/publish-requests` | `nexus.builder` | odrzucenie prośby |
| POST | `/api/builder/v1/sites/{site_id}/deployments` | `nexus.builder` | publikacja: `version_id?` (domyślnie migawka bieżącego szkicu); limit planu — 402 |
| GET | `/api/builder/v1/sites/{site_id}/deployments` | `nexus.builder` | historia wdrożeń |
| POST | `/api/builder/v1/sites/{site_id}/rollback` | `nexus.builder` | cofnięcie publikacji do wskazanej wersji (`version_id`) albo poprzedniego wdrożenia; zmiana wskaźnika, bez kopiowania plików |
| POST | `/api/builder/v1/sites/{site_id}/rollback-requests` | `nexus.builder` | prośba agenta o cofnięcie (zatwierdza użytkownik) |
| POST | `/api/builder/v1/sites/{site_id}/unpublish` | `nexus.builder` | wycofanie publikacji (szkic i wersje zostają) |
| POST | `/api/builder/v1/sites/{site_id}/builds` | `nexus.builder` | budowa Web Kit: `POST /api/agent/v1/tasks` z `kind=program` (rozdział „Budowa Web Kit jako zadanie kind=program (uzgodnienie z docs/architecture/agent-nexus.md)”); zwraca `build_id`, `task_id`, `run_id?`; 409, gdy trwa inna budowa strony |
| GET | `/api/builder/v1/builds/{build_id}` | `nexus.builder` | stan budowy, dziennik (z `GET /api/agent/v1/tasks/{task_id}`), `output_version_id` |
| POST | `/api/builder/v1/builds/{build_id}/cancel` | `nexus.builder` | anulowanie (`POST /api/agent/v1/tasks/{task_id}/cancel`) |
| GET | `/api/builder/v1/catalog/templates` | `nexus.builder` | szablony kolekcji (`q`, `ready_only`, `limit`) |
| GET | `/api/builder/v1/catalog/sections` | `nexus.builder` | sekcje Web Kit (`q`, `limit`) |
| GET | `/api/builder/v1/catalog/presets` | `nexus.builder` | presety branżowe i motywy (nazwy polskie z `NAZWY_PRESETOW`) |
| GET | `/api/builder/v1/catalog/app-templates` | `nexus.builder` | szablony aplikacji |
| GET | `/api/builder/v1/catalog/app-types` | `nexus.builder` | typy instancji z tabeli rozdziału „Typy projektów i program serwera bazowy”, wymagania planu, profil zasobów |
| GET | `/api/builder/v1/domains` | `nexus.builder` | domeny konta |
| POST | `/api/builder/v1/domains` | `nexus.builder` | dodanie domeny (`hostname`, `target_kind`, `site_id`/`instance_id`, `redirect_www`); zwraca wymagane rekordy DNS |
| GET | `/api/builder/v1/domains/{domain_id}` | `nexus.builder` | stan DNS, certyfikatu, brakujące rekordy |
| POST | `/api/builder/v1/domains/{domain_id}/verify` | `nexus.builder` | natychmiastowe sprawdzenie DNS |
| PATCH | `/api/builder/v1/domains/{domain_id}` | `nexus.builder` | zmiana celu (strona albo instancja), `redirect_www` |
| DELETE | `/api/builder/v1/domains/{domain_id}` | `nexus.builder` | odłączenie domeny (`audit_log`) |
| GET | `/api/builder/v1/instances` | `nexus.builder` | instancje konta |
| POST | `/api/builder/v1/instances` | `nexus.builder` | założenie instancji (`app_type`, `name`, `admin_email`); limit planu — 402 |
| GET | `/api/builder/v1/instances/{instance_id}` | `nexus.builder` | stan, wersja, adres, zużycie zasobów |
| PATCH | `/api/builder/v1/instances/{instance_id}` | `nexus.builder` | nazwa, okno aktualizacji, kanał wersji |
| POST | `/api/builder/v1/instances/{instance_id}/confirm` | `nexus.builder` | zatwierdzenie instancji zaproponowanej przez agenta |
| POST | `/api/builder/v1/instances/{instance_id}/actions/{action}` | `nexus.builder` | `start`, `stop`, `restart` |
| POST | `/api/builder/v1/instances/{instance_id}/admin-link` | `nexus.builder` | jednorazowy link logowania do panelu aplikacji (ważny 5 min) albo przekierowanie OIDC, gdy aplikacja je obsługuje |
| GET | `/api/builder/v1/instances/{instance_id}/updates` | `nexus.builder` | dostępne i wykonane aktualizacje |
| POST | `/api/builder/v1/instances/{instance_id}/updates` | `nexus.builder` | aktualizacja teraz (`to_version`) |
| GET | `/api/builder/v1/instances/{instance_id}/logs` | `nexus.builder` | ostatnie wpisy dziennika jednostki (bez sekretów) |
| DELETE | `/api/builder/v1/instances/{instance_id}` | `nexus.builder` | usunięcie instancji z bazą i danymi (nieodwracalne, `confirm=name`, `audit_log`) |
| GET | `/api/builder/v1/usage` | `nexus.builder` | limity planu i bieżące zużycie |

Uprawnienia w przestrzeniach (zasoby dołączone w `nexus-workspace`): właściciel (`user_id`) ma pełny dostęp; członek przestrzeni, do której zasób dołączono (`workspace_links`, rozdział „Model danych — schemat builder (PostgreSQL)”), dostaje uprawnienia z roli `docs/architecture/workspace.md`: `viewer` — odczyt strony, plików, wersji, wdrożeń, stanu instancji; `editor` — dodatkowo zapis szkicu, wersje, prośby agenta, budowy; `admin`/`owner` przestrzeni — dodatkowo publikacja, cofnięcie, wycofanie, domeny i działania instancji. Usunięcie strony lub instancji wyłącznie właściciel zasobu. Rolę Builder pobiera z `GET /api/workspace/v1/internal/access?user_id=&workspace_id=` (pamięć podręczna 60 s, unieważniana zdarzeniami `workspace.member.*`); brak roli — 404.

Trasy wewnętrzne — dwie grupy. Trasy hostingu (`tls/ask`, `hosts`) przyjmują wyłącznie połączenia z `127.0.0.1` bez tokenu (Caddy nie przesyła tokenu w zapytaniu `ask`). Pozostałe trasy wymagają tokenu usługi (OAuth `client_credentials` z `nexus-identity`) z zakresem `nexus.builder.internal` i wykazem klientów `x-nexus-clients` na każdej trasie (klient spoza wykazu — 403 `brak-uprawnien`); są tylko na porcie wewnętrznym, poza Caddy.

| Metoda | Ścieżka | Wołający | Zakres | Opis |
|---|---|---|---|---|
| GET | `/api/builder/v1/internal/tls/ask?domain=<host>` | Caddy (`on_demand_tls ask`) | tylko pętla zwrotna | 200 tylko dla subdomeny hostingu z aktywną stroną albo domeny w stanie `verified`/`active`; inaczej 404 |
| GET | `/api/builder/v1/internal/hosts/{host}` | proces hostingu | tylko pętla zwrotna | rozwiązanie `Host` — `deployment_id` + manifest (pamięć podręczna w Valkey, 60 s) |
| GET | `/api/builder/v1/internal/resources/{resource_type}/{resource_id}/access?user_id=` | `nexus-workspace` (`docs/architecture/workspace.md`, rozdział „Zależności od innych składników”, krok „Zasoby”) | `nexus.builder.internal` | kontrakt sprawdzenia zasobu `docs/architecture/workspace.md`; `resource_type` ∈ {`site`, `app_instance`}; 200 `{"title","owner_user_id","role":"owner"\|"workspace"}`, gdy `user_id` jest właścicielem albo ma dostęp przez inną przestrzeń; inaczej 404 (także dla nieistniejącego i usuniętego zasobu) |
| GET | `/api/builder/v1/internal/app-templates/{template_id}/archive` | `nexus-workspace` (obsługa `POST …/code-projects` z `template_id`, wołana także przez narzędzie `app_from_template` pakietu `nexus_workspace_agent_tools`) | `nexus.builder.internal` | archiwum `tar.zst` szablonu aplikacji (zestaw Danaco albo pozycja kolekcji), `sha256` w nagłówku `Repr-Digest` |
| PUT | `/api/builder/v1/internal/builds/{build_id}/artifact` | `nexus-agent` (koniec zadania `kind=program` z `site_mode=build`) | `nexus.builder.internal` | wynik `dist/` jako `tar.zst`; Builder zapisuje bloby i tworzy wersję wyjściową; idempotentne po `build_id` |
| GET | `/api/builder/v1/internal/observability/instances` | proces roboczy (lokalnie), `doctor` | `nexus.builder.internal` | stan zdrowia instancji zbiorczo (`app_type`, `status`, liczba porażek testu zdrowia) — bez adresów i identyfikatorów kont |

Trasy publiczne procesu hostingu (bez sesji):

| Metoda | Ścieżka | Opis |
|---|---|---|
| GET | `https://<adres>.<domena-hostingu>/<path>` | strona opublikowana |
| GET | `https://<domena-klienta>/<path>` | strona opublikowana pod domeną własną |
| GET | `danaco-nexus.pl/s/<adres>/<path>` | 301 na `https://<adres>.<domena-hostingu>/<path>` po kroku „Domena hostingu”; do tego czasu serwowanie jak dziś |
| GET | `https://preview.<domena-hostingu>/<site_id>/<token>/<path>` | podgląd szkicu (token HMAC) |

### 6.2 Zdarzenia

Szyna z `docs/adr/0004-shared-data-and-sync.md` (Valkey). Koperta według `docs/architecture/overview.md`, rozdział „Zdarzenia”: `id` (UUID), `type`, `data_version`, `source` (repozytorium wydawcy), `subject` (`sub` konta albo `null`), `time` (RFC 3339 UTC), `request_id`, `data`; `org_id`, `run_id` i `traceparent` (W3C, `docs/adr/0012-observability.md`) przenoszone w `data`. Wysyłka przez tabelę `builder.event_outbox` (rozstrzygnięcie wiążące 2) zapisywaną w tej samej transakcji co zmiana stanu; dostarczanie co najmniej raz; odbiór idempotentny po `id` (tabela `builder.processed_events`).

| Zdarzenie emitowane | `data` | Odbiorcy |
|---|---|---|
| `builder.site.created` | `site_id`, `address`, `kind` | `nexus-memory` (projekt), `nexus-search` (Premium) |
| `builder.site.deleted` | `resource_type="site"`, `resource_id`, `site_id`, `address`, `workspace_ids[]` | `nexus-workspace` (odwołania `workspace_resources.deleted_at`, krok „Zasoby”), `nexus-memory`, `nexus-search` |
| `builder.instance.deleted` | `resource_type="app_instance"`, `resource_id`, `instance_id`, `app_type`, `workspace_ids[]`, `reason` (`user`, `retention`, `account_purge`) | `nexus-workspace`, `nexus-billing`, powiadomienia |
| `builder.account.purge_failed` | `deletion_id`, `error_code` (`instance_delete_failed`, `caddy_sync_failed`, `storage_error`), `retryable` | obserwowalność (alert `BuilderPurgeIncomplete`); zdarzenie `identity.account.deleted` nie jest potwierdzane w grupie i wraca do ponowienia; po 24 h bez potwierdzenia `nexus-identity` publikuje je ponownie |
| `builder.draft.changed` | `site_id`, `paths[]` | interfejs Builder (odświeżenie podglądu przez SSE powłoki) |
| `builder.version.created` | `site_id`, `version_id`, `number`, `created_by` | interfejs |
| `builder.version.restored` | `site_id`, `version_id` | interfejs |
| `builder.publish.requested` | `site_id`, `findings_count` | powiadomienia (`r07`) |
| `builder.deployment.completed` | `site_id`, `deployment_id`, `version_id`, `urls[]` | powiadomienia, `nexus-memory` |
| `builder.deployment.failed` | `site_id`, `reason` | powiadomienia, obserwowalność |
| `builder.deployment.rolled_back` | `site_id`, `from_version_id`, `to_version_id` | powiadomienia |
| `builder.site.unpublished` | `site_id`, `reason` (`user`, `plan_limit`, `abuse`) | powiadomienia |
| `builder.build.completed` / `builder.build.failed` | `build_id`, `site_id`, `output_version_id`/`reason` | interfejs |
| `builder.domain.added` / `builder.domain.verified` / `builder.domain.failed` / `builder.domain.removed` | `domain_id`, `hostname`, `missing_records[]` | powiadomienia |
| `builder.domain.certificate_issued` / `builder.domain.certificate_expiring` | `domain_id`, `expires_at` | powiadomienia, obserwowalność |
| `builder.instance.provisioned` / `builder.instance.failed` | `instance_id`, `app_type`, `url` / `reason` | powiadomienia |
| `builder.instance.updated` / `builder.instance.update_failed` | `instance_id`, `from_version`, `to_version` | powiadomienia |
| `builder.instance.suspended` | `instance_id`, `reason` (`plan_limit`, `abuse`, `retention`) | powiadomienia, `nexus-billing` |

Nazwy zdarzeń odbieranych według `docs/architecture/overview.md`, rozdział „Zdarzenia”, `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, `docs/architecture/agent-nexus.md`, rozdział „Zdarzenia na szynie (r04) — agent.*” i `docs/architecture/workspace.md`, rozdział „Zdarzenia”.

| Zdarzenie odbierane | Źródło | Reakcja |
|---|---|---|
| `agent.task.completed`, `agent.task.failed` (filtr `source_service="builder"`) | `nexus-agent` | zamknięcie budowy (`builds.status`); przy `completed` bez wcześniejszego `PUT …/artifact` — `failed` z `reason=artifact_missing` |
| `billing.entitlements.changed` (`plan`, `active`, `previous`, `changed_features`, `version`) | `nexus-billing` (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”) | odświeżenie limitów z API uprawnień; `active=false` albo plan bez Builder — `retire_after` z karencją dla publikacji i instancji; powrót Premium przed upływem karencji — `retire_after = null`; zdarzenie o `version` niższej niż zapamiętana pomijane |
| `identity.account.deleted` (`id`, `subject`, `data.deletion_id`, `data.organization_ids`) | `nexus-identity` — konsument w grupie `builder.events` (rozstrzygnięcie wiążące „Usunięcie konta”) | procedura `privacy/purge.py` (rozdział „Kontrakt prywatności”), potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/builder` z `{"deletion_id","result":"deleted"}`; przy błędzie informacyjne `builder.account.purge_failed` (zastępuje `usuwanie_konta._usun_strony`) |
| `identity.account.export_requested` (`subject`, `data.export_id`, `data.required_parts[]` zawiera `builder`) | `nexus-identity` (rozstrzygnięcie wiążące „Eksport danych”) | część eksportu (rozdział „Kontrakt prywatności”) zapisana `PUT /api/identity/v1/internal/exports/{id}/parts/builder` |
| `workspace.resource.attached` / `workspace.resource.detached` (`service="builder"`) | `nexus-workspace` | wpis albo usunięcie w `workspace_links` |
| `workspace.workspace.deleted` | `nexus-workspace` | usunięcie wszystkich `workspace_links` przestrzeni (zasoby zostają u właściciela) |
| `workspace.member.removed`, `workspace.member.role_changed` | `nexus-workspace` | unieważnienie pamięci podręcznej ról; kolejne żądania członka usuniętego — 404 |

## 7. Model danych — schemat `builder` (PostgreSQL)


Każda tabela z danymi użytkownika ma `user_id` (właściciel) i `org_id` (opcjonalnie, przestrzeń zespołu z `nexus-workspace`). Pliki stron nie leżą w bazie: magazyn adresowany treścią **w obrębie konta** `<BUILDER_DATA_DIR>/blobs/<user_id>/<sha[0:2]>/<sha[2:4]>/<sha256>` (zapis atomowy jak `_write_atomic`). Deduplikacja tylko w ramach jednego konta: brak kanału bocznego „czy taki plik istnieje u kogoś” i proste usunięcie danych konta (katalog konta). Druga linia izolacji: RLS PostgreSQL na wszystkich tabelach z `user_id` (`docs/adr/0013-security-and-gdpr.md`, rozdział „Zasady”, pozycja 4), rola aplikacji `builder_app` bez `BYPASSRLS`, zadania systemowe (sprzątanie, usuwanie konta, retencja) przez `nexus_builder_maintenance`; proces hostingu przez `builder_hosting` z `SELECT` wyłącznie na `sites`, `deployments`, `site_version_files`, `domains`.

| Tabela | Kolumny (typ) | Klucze i ograniczenia | Indeksy |
|---|---|---|---|
| `sites` | `id uuid`, `user_id uuid`, `org_id uuid null`, `address text`, `title text`, `description text`, `kind text` (`site_static`, `site_kit`, `app_static`), `template_ref text null`, `conversation_id uuid null`, `active_deployment_id uuid null`, `retire_after timestamptz null`, `suspended_reason text null`, `created_at`, `updated_at` | PK `id`; UNIQUE `address` (globalny — subdomena); CHECK `address ~ '^[a-z0-9](?:[a-z0-9-]{0,46}[a-z0-9])?$'`; FK `active_deployment_id` — `deployments.id` DEFERRABLE | `(user_id, updated_at desc)`, `(org_id)` |
| `blobs` | `user_id uuid`, `sha256 bytea`, `size bigint`, `media_type text`, `created_at`, `orphaned_at timestamptz null` | PK `(user_id, sha256)` | `(orphaned_at) WHERE orphaned_at IS NOT NULL` |
| `site_files` (szkic) | `site_id uuid`, `user_id uuid`, `path text`, `blob_sha256 bytea`, `size bigint`, `updated_at` | PK `(site_id, path)`; FK `site_id` — `sites` ON DELETE CASCADE; FK `(user_id, blob_sha256)` — `blobs` | `(user_id, blob_sha256)` |
| `site_versions` | `id uuid`, `site_id uuid`, `number int`, `note text`, `created_by text` (`user`, `agent`, `system`), `run_id uuid null`, `file_count int`, `total_size bigint`, `created_at` | PK `id`; UNIQUE `(site_id, number)`; FK `site_id` — `sites` ON DELETE CASCADE | `(site_id, number desc)` |
| `site_version_files` | `version_id uuid`, `user_id uuid`, `path text`, `blob_sha256 bytea`, `size bigint` | PK `(version_id, path)`; FK `version_id` — `site_versions` ON DELETE CASCADE; FK `(user_id, blob_sha256)` — `blobs` | `(user_id, blob_sha256)` |
| `publish_requests` | `site_id uuid`, `kind text` (`publish`, `rollback`), `target_version_id uuid null`, `run_id uuid null`, `note text`, `findings jsonb`, `requested_at` | PK `(site_id, kind)`; FK `site_id` — `sites` ON DELETE CASCADE | — |
| `deployments` | `id uuid`, `site_id uuid`, `version_id uuid`, `status text` (`active`, `superseded`, `rolled_back`, `unpublished`, `failed`), `created_by text`, `user_id uuid`, `created_at`, `activated_at`, `ended_at null` | PK `id`; FK `site_id` — `sites` ON DELETE CASCADE; FK `version_id` — `site_versions` (RESTRICT — wersji wdrożonej nie usuwa limit wersji); UNIQUE częściowy `(site_id) WHERE status='active'` | `(site_id, created_at desc)` |
| `builds` | `id uuid`, `site_id uuid`, `user_id uuid`, `task_id uuid` (zadanie `kind=program` w `agent.tasks`), `run_id uuid null` (przebieg, gdy budowę zlecił agent), `status text` (`starting`, `running`, `succeeded`, `failed`, `cancelled`), `input_version_id uuid`, `output_version_id uuid null`, `duration_ms int null`, `log_ref text null`, `created_at`, `finished_at` | PK `id`; FK `site_id` — `sites` ON DELETE CASCADE; UNIQUE `task_id`; UNIQUE częściowy `(site_id) WHERE status IN ('queued','running')` (jedna budowa naraz) | `(site_id, created_at desc)`, `(status)` |
| `domains` | `id uuid`, `user_id uuid`, `org_id uuid null`, `hostname text` (małe litery, IDNA), `target_kind text` (`site`, `instance`), `site_id uuid null`, `instance_id uuid null`, `verification_token text`, `status text` (`pending_dns`, `verified`, `active`, `failed`, `removed`), `missing_records jsonb`, `redirect_www bool`, `dns_checked_at`, `cert_status text`, `cert_expires_at timestamptz null`, `failure_count int`, `created_at`, `removed_at null` | PK `id`; UNIQUE `hostname` WHERE `status <> 'removed'`; CHECK dokładnie jeden z `site_id`, `instance_id` zgodny z `target_kind`; FK do `sites`/`app_instances` ON DELETE SET NULL + status `failed` | `(status, dns_checked_at)`, `(user_id)` |
| `app_instances` | `id uuid`, `user_id uuid`, `org_id uuid null`, `name text`, `app_type text`, `program_name text`, `program_version text`, `status text` (`awaiting_confirmation`, `provisioning`, `running`, `stopped`, `updating`, `suspended`, `failed`, `deleting`, `deleted`), `system_user text`, `port int`, `db_engine text` (`postgresql`, `mariadb`, `sqlite`), `db_name text`, `data_path text`, `default_hostname text`, `resource_profile text`, `update_channel text` (`patch`, `minor`, `manual`), `update_window text`, `oidc_client_id text null`, `retire_after null`, `created_at`, `updated_at`, `deleted_at null` | PK `id`; UNIQUE `port` WHERE `status <> 'deleted'`; UNIQUE `system_user`; UNIQUE `default_hostname` | `(user_id)`, `(status)` |
| `app_instance_updates` | `id uuid`, `instance_id uuid`, `from_version text`, `to_version text`, `status text` (`scheduled`, `running`, `succeeded`, `failed`, `reverted`), `rollback_point_ref text null`, `log_ref text`, `scheduled_for`, `started_at`, `finished_at` | PK `id`; FK `instance_id` — `app_instances` ON DELETE CASCADE | `(instance_id, scheduled_for desc)` |
| `usage_reports` | `id uuid`, `user_id uuid`, `org_id uuid null`, `metric text`, `quantity numeric`, `period_start`, `period_end`, `billing_ref text null`, `reported_at null` | PK `id`; UNIQUE `(user_id, metric, period_start)` (idempotencja raportu do `nexus-billing`) | `(reported_at) WHERE reported_at IS NULL` |
| `workspace_links` | `workspace_id uuid`, `resource_type text` (`site`, `app_instance`), `resource_id uuid`, `user_id uuid` (właściciel zasobu), `attached_by uuid`, `attached_at` | PK `(workspace_id, resource_type, resource_id)`; CHECK `resource_type IN ('site','app_instance')`; brak FK między typami — usunięcie zasobu kasuje wiersze w tej samej transakcji | `(resource_type, resource_id)` |
| `audit_log` | model `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w nexus-security)” bez zmian: `id uuid` (v7), `time`, `component` (=`builder`), `action`, `outcome` (`success`, `denied`, `failed`), `actor_type` (`user`, `agent_run`, `operator`, `system`), `actor_id uuid null`, `subject_sub uuid`, `org_id uuid null`, `run_id uuid null`, `request_id text`, `target_type text`, `target_id text`, `details jsonb`, `ip_prefix cidr null`, `auth_context jsonb`, `prev_hash bytea`, `entry_hash bytea`, `forwarded_at null` | PK `id`; rola `builder_app`: wyłącznie `INSERT`, `SELECT`; pseudonimizacja i retencja przez `nexus_builder_maintenance` | `(subject_sub, time desc)`, `(action, time)`, `(forwarded_at) WHERE forwarded_at IS NULL` |
| `event_outbox` | `id uuid` (= `id` koperty), `stream text`, `envelope jsonb`, `attempts int`, `last_error text null`, `created_at`, `published_at null` (rozstrzygnięcie wiążące 2) | PK `id` | `(created_at) WHERE published_at IS NULL` |
| `processed_events` | `group_name text`, `event_id uuid`, `processed_at` | PK `(group_name, event_id)` (idempotencja odbiorcy, `docs/architecture/overview.md` 10.4; usunięcie konta dodatkowo po `deletion_id` w `privacy_requests`) | `(processed_at)` (czyszczenie po 30 dniach) |
| `privacy_requests` | `id uuid` (= `deletion_id` albo `export_id`), `kind text` (`purge`, `export`), `user_id uuid`, `status text` (`running`, `completed`, `failed`), `counts jsonb`, `error_code text null`, `started_at`, `finished_at null` | PK `id` | `(user_id)`, `(status)` |

Schemat ma 17 tabel. Sprzątanie magazynu: proces roboczy raz na dobę oznacza `blobs.orphaned_at` dla blobów bez odwołań w `site_files` i `site_version_files`, a po 24 h kasuje plik i wiersz.

### 7.1 `audit_log` — działania rejestrowane

Wpis powstaje w tej samej transakcji co działanie (biblioteka `nexus_security.audit`), `audit_forwarder` w procesie roboczym przekazuje go do `platform.audit_log`. `details` bez treści (walidowane schematem per `action`).

| `action` | Kiedy | `actor_type` | `target_type` / `target_id` | `details` | W katalogu `docs/adr/0013-security-and-gdpr.md` |
|---|---|---|---|---|---|
| `site.published` | `POST /deployments` (także publikacja przez cofnięcie: `details.via="rollback"`) | `user` | `site` / `site_id` | `deployment_id`, `version_number`, `file_count`, `total_size`, `via` (`publish`, `rollback`) | tak |
| `site.unpublished` | `POST /unpublish`, `site_unpublish` agenta, wycofanie po karencji, zawieszenie za nadużycie | `user`, `agent_run`, `system`, `operator` | `site` / `site_id` | `reason` (`user`, `plan_limit`, `abuse`, `account_purge`) | tak |
| `site.deleted` | `DELETE /sites/{id}`, `purge`, retencja | `user`, `system` | `site` / `site_id` | `version_count`, `file_count`, `reason` | tak |
| `domain.attached` | przejście domeny w `active` (certyfikat wystawiony) | `user` (żądający), `system` (aktywacja) | `domain` / `domain_id` | `hostname_hash` (SHA-256 nazwy — nazwa domeny klienta nie trafia do magazynu centralnego), `target_kind` | tak |
| `instance.deleted` | `DELETE /instances/{id}`, `purge`, retencja | `user`, `system` | `app_instance` / `instance_id` | `app_type`, `program_version`, `db_engine`, `reason` | **nowe — do dopisania w `docs/adr/0013-security-and-gdpr.md`** |
| `domain.detached` | `DELETE /domains/{id}`, 3 nieudane rewizje DNS | `user`, `system` | `domain` / `domain_id` | `reason` (`user`, `dns_failed`, `account_purge`) | nowe — propozycja |
| `instance.created` | zatwierdzenie instancji (`confirm`) | `user` | `app_instance` / `instance_id` | `app_type`, `program_version`, `resource_profile` | nowe — propozycja |
| `instance.suspended` | utrata Premium po karencji, nadużycie | `system`, `operator` | `app_instance` / `instance_id` | `reason` | nowe — propozycja |
| `account.purged` | koniec `purge` | `system` | `account` / `user_id` | `deletion_id`, `counts` | nowe — propozycja |
| `helper.denied` | pomocnik odrzucił wywołanie (zła składnia, niezgodny stan) | `system` | `app_instance` / argument po walidacji albo `invalid` | `command`, `exit_code` | nowe — propozycja |

## 8. Generowanie, edycja i podgląd


1. Użytkownik zakłada stronę w module Builder (tytuł, opis, opcjonalnie preset, motyw albo szablon z katalogu) — `POST /sites` — `POST /sites/{id}/conversation` — przebieg Agenta Nexus w trybie `strona` z `context_refs=[builder:site:<id>, builder:template:<ref>]` (zastępuje dzisiejszy znacznik `[Strona: …]`/`[Wzorzec: …]`).
2. Agent pisze pliki narzędziami `site_*`; każdy zapis emituje `builder.draft.changed`; interfejs przeładowuje ramkę podglądu.
3. Strona `site_kit`: agent kopiuje preset i sekcje do szkicu (źródła Astro), `site_build` (albo przycisk „Zbuduj”) woła `POST /sites/{id}/builds`; podgląd pokazuje wersję wyjściową, edycja dotyczy źródeł. Przebieg budowy opisuje rozdział „Budowa Web Kit jako zadanie kind=program (uzgodnienie z docs/architecture/agent-nexus.md)”.
4. Podgląd: podpisany token HMAC (klucz w menedżerze sekretów usługi zamiast pliku `strony/.klucz`), TTL 12 h, osobne pochodzenie `preview.<domena-hostingu>` — ramka podglądu nie dzieli pochodzenia z powłoką Nexus Home. Skrypt narzędzi inspekcji (`?narzedzia=1`) przechodzi bez zmian, tylko w podglądzie.
5. Wersje: `site_save_version` i każda publikacja tworzą manifest (`site_version_files`) bez kopiowania plików; limit 50 wersji na stronę (jak `MAX_VERSIONS`), wersje z wdrożeniami nie są usuwane.

### 8.1 Budowa Web Kit jako zadanie `kind=program` (uzgodnienie z `docs/architecture/agent-nexus.md`)

Builder **nie wprowadza nowego rodzaju zadania** — korzysta z `kind=program` z `docs/architecture/agent-nexus.md`, rozdział „Rodzaje zadań — zamknięta lista kind (rozstrzygnięcie dla wszystkich usług)” (decyzja „budowa stron Web Kit jako zadanie kind=program” w wydaniu 2). Uzasadnienie: `docs/architecture/agent-nexus.md` przewiduje dokładnie cztery rodzaje (`agent_run`, `program`, `tool`, `vm_session`), `program` już przyjmuje `site_id` i ma listę dozwoloną na usługę; budowa to jedno wywołanie programu w piaskownicy.

| Element | Ustalenie |
|---|---|
| Wywołanie | `POST /api/agent/v1/tasks` tokenem użytkownika (wymiana RFC 8693 z zachowaniem `sub`), `Idempotency-Key: build:<build_id>` |
| `payload` | `{"program":"pnpm","args":["run","build"],"site_id":"<id>","site_mode":"build","site_output_dir":"dist","text_files":{"package.json":"<plik z kluczem scripts.build ustawionym przez Builder>"},"limit_s":900}`; `source_service="builder"` |
| Skrypt `build` | ustawia Builder (nie agent): `pnpm install --offline --frozen-lockfile && astro build && pagefind --site dist --silent` — zgodny z `kit/core/package.json`, poprzedzony instalacją z magazynu `<magazyn pakietów pnpm>` (KONTRAKT Web Kit: zależności wyłącznie z magazynu, instalacja offline); nadpisanie `package.json` przez `text_files` uniemożliwia podmianę skryptu przez treść szkicu |
| Lista dozwolona | wiersz `agent.service_program_allowlist`: `service='builder'`, `pattern='pnpm'`, `heavy_allowed=false`; `astro` i `pagefind` są wywoływane przez `pnpm` z `node_modules` wewnątrz piaskownicy i nie wymagają osobnych wpisów |
| Sieć | piaskownica bez sieci (`--unshare-net`, bez proxy) — instalacja offline z magazynu; brak pobrań w czasie budowy |
| Limity | jednostka przejściowa „zadanie `program` lekkie” z `docs/architecture/agent-nexus.md`, rozdział „Start bez kolejki i pojemność serwera (decyzja właściciela 04.10.2026)” (4G, 200%, 256 zadań), `limit_s=900`; bez limitu równoczesnych budów konta (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”), start od razu (`docs/architecture/agent-nexus.md`, rozdział „Start bez kolejki i pojemność serwera (decyzja właściciela 04.10.2026)”) |
| Wynik | `site_mode="build"`: `nexus-agent` nie zapisuje `dist/` do Cloud ani do szkicu, tylko wysyła archiwum `tar.zst` na `PUT /api/builder/v1/internal/builds/{build_id}/artifact`; Builder tworzy wersję wyjściową (`site_versions.created_by='system'`, `note='build <build_id>'`) |
| Zakończenie | `agent.task.completed` / `agent.task.failed` z `source_service="builder"` — `builds.status`, zdarzenie `builder.build.completed` / `builder.build.failed` |
| Rozliczenie | kredyty za czas maszyny rozlicza `nexus-agent` (`service=builder`, `task_id`) — Builder niczego nie liczy |

Zgłoszenie do `docs/architecture/agent-nexus.md` (rozszerzenie `payload` zadania `program`, bez nowego rodzaju): pola `site_mode` (`edit` — dzisiejsze zachowanie `run_program` z `strona`, domyślne; `build` — wynik tylko do Builder) i `site_output_dir` (katalog wyniku, domyślnie `dist`), wywołanie zwrotne `PUT /api/builder/v1/internal/builds/{build_id}/artifact` z tokenem usługi `nexus.builder.internal`, wpis listy dozwolonej `builder → pnpm`.

## 9. Publikacja, adresy docelowe i domeny własne


### 9.1 Publikacja i cofnięcie

| Krok | Działanie | Atomowość |
|---|---|---|
| prośba | agent `site_publish` — `publish_requests` + `findings` z `storage/findings.py` | — |
| zatwierdzenie | użytkownik — `POST /deployments` — sprawdzenie limitu (`limits.py`, dawne `sprawdz_publikacje`) — migawka szkicu (`site_versions`) | transakcja |
| aktywacja | `deployments` nowe `active`, poprzednie `superseded`, `sites.active_deployment_id` w tej samej transakcji; unieważnienie wpisu `Host` w Valkey | jedna transakcja PostgreSQL zamiast `rename` katalogów |
| cofnięcie | `POST /rollback {version_id}` — nowe wdrożenie wskazujące starszą wersję, bieżące `rolled_back` | jedna transakcja; bez kopiowania plików (pliki są w `blobs`) |
| wycofanie | `POST /unpublish` — wdrożenie `unpublished`, `active_deployment_id = null` | transakcja |

Proces hostingu czyta manifest wdrożenia aktywnego i serwuje plik z `blobs` (`sendfile`), nagłówki z `hosting/headers.py`: `ETag = sha256`, `Cache-Control: public, max-age=300` dla HTML, `immutable` dla zasobów z `sha256` w nazwie, CSP jak `SITE_CSP`. Po przeniesieniu na osobną domenę hostingu (pkt 9.2) dyrektywa `sandbox` w CSP przestaje być konieczna do ochrony ciasteczek aplikacji — **decyzja „CSP strony z sandbox allow-same-origin na domenie hostingu”**: zostaje `sandbox allow-same-origin allow-scripts allow-forms allow-popups`, co odblokowuje `localStorage` i Service Worker stron klientów, a tryb `strona.md` dostaje odpowiednią zmianę zasad.

### 9.2 Adresy docelowe

| Adres | Kiedy | TLS |
|---|---|---|
| `danaco-nexus.pl/s/<adres>/` | dziś; po kroku „Domena hostingu” tylko 301 na nowy adres | certyfikat domeny głównej (istniejący) |
| `<adres>.<domena-hostingu>` | od kroku „Domena hostingu” — adres domyślny każdej publikacji | jeden certyfikat wieloznaczny `*.<domena-hostingu>` przez ACME DNS-01 |
| `preview.<domena-hostingu>` | od kroku „Domena hostingu” — podgląd szkiców | ten sam certyfikat |
| `<instancja>.app.<domena-hostingu>` | domyślny adres instancji aplikacji | certyfikat wieloznaczny `*.app.<domena-hostingu>` (DNS-01) |
| domena klienta (`www.firma.pl`, `firma.pl`) | po weryfikacji (pkt 9.3) | certyfikat na żądanie (HTTP-01/TLS-ALPN-01) |

`<domena-hostingu>` to osobna domena rejestrowalna, nie poddomena `danaco-nexus.pl` — strony klientów nie mogą być „same-site” z kontem Nexus Home (ciasteczka sesji, ochrona CSRF oparta na `SameSite`). Nazwa domeny: **NIEZNANE — do decyzji właściciela** (zakup). Do czasu zakupu krok „Domena hostingu” może ruszyć na `*.s.danaco-nexus.pl` jako rozwiązanie przejściowe tylko po potwierdzeniu w `r01`, że żadne ciasteczko Nexus Home nie ma atrybutu `Domain=danaco-nexus.pl`.

Wymagania TLS:

- certyfikat wieloznaczny wymaga ACME DNS-01 w strefie OVH (`deploy/dns/ustaw-dns.py` używa API OVH z `<katalog konfiguracji serwera>/ovh.env`); produkcyjny Caddy 2.11.4 **nie ma** modułu `dns.providers.ovh` — przebudowa Caddy z `caddy-dns/ovh` (`xcaddy`) w `nexus-platform`, z ograniczonym kluczem OVH (prawa tylko do rekordów `_acme-challenge` strefy hostingu);
- TLS 1.2+ (domyślne Caddy), HTTP — HTTPS 308, HSTS `max-age=31536000` na subdomenach hostingu od razu; na domenach klienta dopiero po 7 dniach poprawnego odnawiania i bez `includeSubDomains` (nie zarządzamy resztą strefy klienta);
- OCSP stapling i odnawianie automatyczne Caddy; metryka `nexus_builder_certificate_expiry_seconds` i zdarzenie `builder.domain.certificate_expiring` przy < 14 dniach;
- wystawca: Let's Encrypt, zapasowo ZeroSSL (Caddy `issuers` — kolejność ustala `nexus-platform`).

### 9.3 Domeny własne klienta

| Etap | Wymaganie | Sprawdzenie (proces roboczy `domains/verify.py`) |
|---|---|---|
| 1. dodanie | `hostname` w IDNA, nie poddomena domen Nexus, nie na liście zablokowanych | walidacja przy `POST /domains` |
| 2. dowód własności | TXT `_nexus-builder.<hostname>` = `verification_token` (losowe 32 bajty, base32) | zapytanie DNS przez dwa niezależne resolwery |
| 3. wskazanie | poddomena: CNAME — `hosting.<domena-hostingu>`; domena główna (apex): A — IPv4 serwera (dziś `5.39.69.152`), AAAA tylko gdy serwer ma IPv6 | porównanie odpowiedzi; `missing_records` dla interfejsu |
| 4. CAA | brak rekordu CAA albo CAA dopuszczające `letsencrypt.org` (i `sectigo.com` dla ZeroSSL) | odczyt CAA w drzewie nazwy |
| 5. certyfikat | Caddy `on_demand_tls { ask http://127.0.0.1:<port>/api/builder/v1/internal/tls/ask }` wystawia certyfikat przy pierwszym żądaniu; Builder wysyła żądanie rozgrzewające | `ask` zwraca 200 tylko dla `verified`/`active`; status `active` po udanym uzgodnieniu TLS |
| 6. rewizja | co 24 h DNS i TXT; 3 kolejne porażki — `failed`, `ask` zwraca 404 (ochrona przed przejęciem domeny po zmianie DNS przez klienta) | `failure_count`, zdarzenia `builder.domain.failed` |
| 7. `www` | `redirect_www=true` — druga nazwa w tej samej domenie z 308 na nazwę główną | — |

Konfiguracja Caddy (jedna zmiana za zgodą właściciela, potem bez ręcznych edycji): `import <katalog konfiguracji Caddy>/builder/*.caddy`; blok domyślny `https:// { tls { on_demand } reverse_proxy 127.0.0.1:<port hostingu> }` obsługuje wszystkie strony; fragment na instancję (`<katalog konfiguracji Caddy>/builder/instance-<id>.caddy`, `reverse_proxy 127.0.0.1:<port instancji>`) zapisuje pomocnik `danaco-builder-instancja` i wykonuje `caddy reload` (bez przerwy połączeń). Limit szybkości `ask`: 10 nowych domen na minutę na konto (ochrona limitów wystawcy).

## 10. Instancje aplikacji: izolacja, aktualizacje, kopie


### 10.1 Izolacja na klienta

| Warstwa | Rozwiązanie |
|---|---|
| konto systemowe | `bi-<8 znaków id>` bez powłoki i bez sudo, katalog `<BUILDER_DATA_DIR>/instances/<id>` 0750 |
| proces | `builder-instance@<id>`: `User=bi-…`, `ProtectSystem=strict`, `ReadWritePaths=` tylko katalog instancji, `PrivateTmp`, `NoNewPrivileges`, `ProtectHome`, `RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX`, `MemoryMax`, `CPUQuota`, `TasksMax`, `IOWeight` z `resource_profile` |
| sieć | nasłuch tylko `127.0.0.1:<port>` (zakres 30000–39999 przydzielany w `app_instances.port`, wpisany do wykazu portów `porty.yaml` platformy — `docs/adr/0013-security-and-gdpr.md` STRIDE nr 1); ruch wychodzący do internetu dozwolony (operatorzy płatności, kurierzy), ale filtr `nftables` (`deploy/nftables/builder-instances.nft`, dopasowanie `meta skgid` grupy `nexus-builder-instances`) odrzuca połączenia wychodzące do `127.0.0.0/8`, `::1`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.0.0/16`, `fc00::/7` i publicznych adresów serwera — instancja nie dosięgnie API Nexusa, Qdranta, Valkey ani innej instancji po TCP |
| baza | wyłącznie przez gniazda uniksowe (filtr TCP wyżej): PostgreSQL — baza `bi_<id>` i rola `bi_<id>` z `CONNECT` tylko do własnej bazy, `REVOKE ALL ON DATABASE … FROM PUBLIC`, wpis `pg_hba.conf` `local bi_<id> bi_<id> peer`; MariaDB — baza i użytkownik `bi_<id>@localhost` (`unix_socket`) z `GRANT ALL` tylko na własną bazę; Valkey — użytkownik ACL z prefiksem kluczy `bi:<id>:*` i bez poleceń `CONFIG`, `KEYS`, `FLUSHALL`, `MODULE` |
| sekrety | hasła bazy, klucze aplikacji (`APP_KEYS`, `JWT_SECRET`, `COOKIE_SECRET`) w `<katalog instancji>/secrets.env` 0600 właściciela instancji; nigdy w odpowiedzi API ani w dzienniku |
| kod | kopia wydania wzorcowego z `<katalog programów>/web/<program>` do `<katalog instancji>/app/<wersja>` (wydania wzorcowe są tylko do odczytu i część aplikacji zapisuje w katalogu kodu — README Saleor, Plane); dowiązanie `current` |
| poczta wychodząca | konto nadawcze w Nexus Mail dla domeny instancji albo SMTP klienta — zależność od `mail`, do uzgodnienia |
| logowanie administratora | jednorazowy link (`admin-link`); OIDC Nexus Home tam, gdzie aplikacja je obsługuje (EspoCRM, WordPress przez wtyczkę, Odoo) — klient OIDC rejestrowany w `nexus-identity` na instancję |

Tworzenie, aktualizację i usuwanie wykonuje pomocnik `danaco-builder-instancja <polecenie> <instance_id>` (polecenia: `create`, `start`, `stop`, `update`, `delete`, `caddy-sync`, `export`), jedyny wpis sudo konta usługi Builder; pomocnik czyta parametry z bazy po `instance_id`, nie z argumentów. Wymagania bezpieczeństwa pomocnika i instancji — rozdział „Pomocnik danaco-builder-instancja i instancje klientów — wymagania bezpieczeństwa”.

### 10.2 Aktualizacje

| Element | Zasada |
|---|---|
| źródło wersji | wydanie wzorcowe w `<katalog programów>/web/<program>` (aktualizuje je administrator serwera); `instances/catalog.py` zna wersję bieżącą i dozwolone przejścia |
| kanały | `patch` (domyślny: łatki bezpieczeństwa automatycznie w oknie klienta), `minor` (po akceptacji klienta), `manual` |
| procedura | zatrzymanie zapisu (tryb konserwacji aplikacji) — nowa wersja kodu obok (`app/<nowa>`) — migracje receptury (`wp core update-db` + `wp wc update`, `php command.php upgrade` EspoCRM, `odoo -u`, `npx medusa db:migrate`) — przełączenie `current` — test zdrowia receptury (HTTP 200 strony głównej i panelu) — koniec konserwacji |
| cofnięcie | błąd przed migracją: powrót `current` na starą wersję; błąd po migracji bazy: przywrócenie bazy z punktu cofnięcia **wyłącznie** gdy zapewnia go zatwierdzona automatyzacja kopii (`rollback_point_ref`); bez niej aktualizacja `minor` nie rusza, a `patch` ogranicza się do wersji bez migracji schematu |
| zgłaszanie | `builder.instance.updated` / `builder.instance.update_failed`, wpis w `app_instance_updates` |

### 10.3 Kopie

Builder **nie tworzy własnych kopii** (zasada właściciela). Instancje i magazyn stron są objęte automatyzacją zatwierdzoną przez właściciela w `<katalog usług>/backup` (Veeam OVH całego serwera co noc + zrzuty `danaco-kopia-przed.sh`). Wymagania Buildera wobec tej automatyzacji (do `nexus-platform` i `r15`):

| Wymaganie | Stan | Działanie |
|---|---|---|
| zrzut PostgreSQL obejmuje bazy `bi_*` | zrzuty obejmują PostgreSQL Nexusa — bazy instancji na tej samej instancji PostgreSQL wejdą, gdy zrzut obejmuje wszystkie bazy | potwierdzić zakres `danaco-kopia-przed.sh` |
| zrzut MariaDB | **brak** w `danaco-kopia-przed.sh` | blokada typów `shop_woocommerce` i `pms_qloapps` na produkcji do decyzji właściciela o rozszerzeniu automatyzacji |
| katalogi `<BUILDER_DATA_DIR>/blobs` i `instances` | kopia całego serwera (Veeam) | potwierdzić brak wykluczeń |
| punkt cofnięcia przed aktualizacją instancji | nie istnieje | propozycja dla właściciela: wywołanie zrzutu jednej bazy przez automatyzację kopii (hak w `nexus-platform`); do decyzji |
| stan kopii | 2026-10-03: kopie wyłączone, czekają na pakiety | blokada wydania instancji klientom (krok „Pomocnik danaco-builder-instancja”) |

## 11. Limity i rozliczenie zużycia


| Limit | Dziś | Docelowo (wartości ustala `r14`) | Egzekwowanie |
|---|---|---|---|
| opublikowane strony | `DANACO_NEXUS_2_SITES_LIMITS` na plan, próbny 0, karencja `DANACO_NEXUS_2_SITES_GRACE_DAYS` | limit planu Premium z API uprawnień (`r02`) | `POST /deployments` — 402; proces roboczy: `retire_after` + wycofanie po karencji (logika `wycofaj_ponad_limit`) |
| rozmiar strony | 200 MB (`tworczy_site_max_mb`), 2000 plików, plik 50 MB, tekst 2 MB | bez zmian, z konfiguracji | `storage/drafts.py` |
| wersje | 50 na stronę | bez zmian | `storage/versions.py` |
| domeny własne | brak funkcji | NIEZNANE — do decyzji (`r14`) | `POST /domains` — 402 |
| instancje | brak funkcji | NIEZNANE — do decyzji (`r14`); profil zasobów na plan | `POST /instances` — 402 |
| ruch wychodzący | brak pomiaru | miernik z dziennika procesu hostingu i Caddy | raport dobowy |
| budowy | brak (strony bez budowy) | czas budowy w kredytach przez `nexus-agent` | rozlicza `nexus-agent` (`run_id`) |

Raport zużycia do `nexus-billing` (`r03`): proces roboczy co godzinę wylicza i wysyła idempotentnie (`usage_reports`): `builder.storage.gb_hours` (bloby unikalne konta), `builder.instance.hours` z `resource_profile`, `builder.egress.gb`, `builder.domains.active`. Praca agenta i budowy są raportowane przez `nexus-agent` z `service=builder` i `run_id` (`docs/architecture/overview.md`, rozdział „Kredyty (kontrakt dla warstwy 3)”). Utrata Premium (zdarzenie `billing.entitlements.changed` z `active=false` albo planem bez usługi Builder): publikacje i instancje dostają `retire_after` (karencja), potem strony są wycofywane, instancje zatrzymywane (`suspended`), a po okresie retencji (NIEZNANE — do decyzji, rozwiązanie bezpieczeństwa i RODO; `docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych” podaje dla `builder` „do wycofania publikacji / usunięcia” bez okresu po utracie planu) usuwane z zapowiedzią e-mail (`instance.deleted` i `site.deleted` z `reason=retention` w `audit_log`).

## 12. Zależności od innych składników


| Składnik | Co Builder bierze | Kierunek |
|---|---|---|
| `tozsamosc` (`nexus-identity`) | token OIDC, zakres `nexus.builder`, token usługi z zakresem `nexus.builder.internal`, rejestracja klientów OIDC instancji, zdarzenie `identity.account.deleted` | wejście |
| `tozsamosc` (`nexus-identity`, moduł `deletion/`) | procedura usunięcia konta i eksportu (`docs/architecture/overview.md` 9.4): zdarzenia `identity.account.deleted` i `identity.account.export_requested`, potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/builder`, część eksportu `PUT /api/identity/v1/internal/exports/{id}/parts/builder`; wpis `builder` w `deletion_consumers` (`phase=1`, `required=true`) | oba |
| `home` (`nexus-home`) | ekran eksportu i usunięcia konta (koordynatorem jest `nexus-identity`; moduł `privacy` i `uczestnicy.yaml` wycofane) | oba |
| `platnosci` (`nexus-billing`) | uprawnienie planu, limity, `billing.entitlements.changed`, przyjęcie zużycia | oba |
| `platforma` (`nexus-platform`) | potok wydań, Caddy z `caddy-dns/ovh`, zmiana Caddyfile (import), pomocnik sudo, automatyzacja kopii, strefa DNS domeny hostingu | wejście |
| `design` (`nexus-design`) | komponenty interfejsu, powłoka | wejście |
| `home` (`nexus-home`) | moduł Builder w powłoce, przełącznik aplikacji | wyjście (składnik budowy głównej) |
| `agent-nexus` (`nexus-agent`) | przebiegi, zadania `kind=program` (lista dozwolona `builder → pnpm`, `site_mode=build`), rejestr narzędzi (pakiet `nexus_builder_agent_tools`), `run_program` z parametrem strony | oba |
| `memory` (`nexus-memory`) | kontekst projektu strony (marka, preferencje klienta) przez API pamięci | wejście |
| `workspace` (`nexus-workspace`) | przestrzenie zespołu (`org_id`, role), `GET /api/workspace/v1/internal/access`, zdarzenia `workspace.resource.*`, `workspace.member.*`, projekty kodu z szablonu (`template_id`; narzędzie `app_from_template` w pakiecie `nexus_workspace_agent_tools`); Builder dostarcza trasę `…/resources/{type}/{id}/access`, archiwum szablonu `…/app-templates/{template_id}/archive` i zdarzenia usunięcia | oba |
| `studio` (`nexus-studio`) | logo, grafiki, ikony do stron, biblioteka zasobów dla `asset_to_site` (`docs/architecture/studio.md`, decyzja „wstawianie do stron należy do Builder, wygaszenie `asset_to_site` w Studio”) | wejście |
| r12 (`docs/adr/0012-observability.md`) | moduł `observability` pakietu `nexus-api-contracts`, wpis w `uslugi/skladniki.json`, standard punktów `/health/live`, `/health/ready` i metryk | wejście |
| r13 (`docs/adr/0013-security-and-gdpr.md`) | `nexus_security.audit`, `nexus_security.isolation`, kontrola adresu wychodzącego, model zagrożeń i wymagania dla pomocnika i instancji (rozdział „Pomocnik danaco-builder-instancja i instancje klientów — wymagania bezpieczeństwa”), przegląd bezpieczeństwa przed krokiem „Pomocnik danaco-builder-instancja” | wejście |
| `cloud` (`nexus-cloud`) | import plików, eksport wersji `Nexus/Builder/` | oba |
| `mail` (`nexus-mail`) | konto nadawcze instancji, wiadomości o wycofaniu | wejście |
| `witryna` (`nexus-website`) | rozstrzygnięcie losu `/s/*` przy rozdziale witryny (dziś „decyzja otwarta”) | uzgodnienie |

## 13. Migracja kodu


| Ścieżka źródłowa (Nexus AI) | Miejsce docelowe (`nexus-builder`) | Rodzaj |
|---|---|---|
| `backend/nexus/tworczy/strony.py` — `check_address`, `check_path`, `check_file_path`, stałe limitów, `SiteError` | `storage/paths.py` | przenieść |
| `tworczy/strony.py` — `SiteStore` (katalogi, `.meta` JSON, pełne kopie wersji) | `storage/drafts.py`, `versions.py`, `blobs.py` na PostgreSQL + magazyn treści | wydzielić i przebudować |
| `tworczy/strony.py` — `publish`, `unpublish` (kopie katalogów, `rename`) | `api/deployments.py` (wskaźnik w bazie) | zbudować od nowa |
| `tworczy/uwagi_witryny.py` | `storage/findings.py` | przenieść |
| `tools/strony.py` (8 narzędzi `site_*`) | `packages/agent-tools/sites.py` | przenieść (wywołania przez API) |
| `tools/kit_www.py` (`site_kit_catalog`) | `catalog.py` + `packages/agent-tools/catalog.py` | przenieść |
| `tools/aplikacje.py` — `app_templates` | `catalog.py` + `packages/agent-tools/catalog.py` | przenieść |
| `tools/aplikacje.py` — `app_from_template` | poza Builder: `nexus-workspace` (`code/templates.py` i pakiet `nexus_workspace_agent_tools`, `docs/architecture/workspace.md` tabela migracji); Builder przejmuje z tego pliku tylko `_szablony` (katalog dla `app_templates`) i dostarcza archiwum szablonu trasą wewnętrzną | przenosi `docs/architecture/workspace.md` (Builder: wyłącznie katalog i archiwum) |
| `tools/zasoby.py` — `asset_to_site` | `packages/agent-tools/sites.py` (odczyt materiału przez API biblioteki Studio) | przenieść (`docs/architecture/studio.md`, decyzja „wstawianie do stron należy do Builder, wygaszenie `asset_to_site` w Studio”) |
| `tools/zewnetrzne.py` — `site_vendor_assets`, `_adresy`, `_nazwa_lokalna`, `_pobierz` | `packages/agent-tools/sites.py`; `check_url`/`safe_client` zastąpione kontrolą adresu z `nexus-platform` | przenieść |
| `api/modules/strony.py` — `SITE_CSP`, `_site_response`, `_not_found` importowane przez moduł Kod (`docs/architecture/workspace.md`, rozdział „Migracja kodu”, sprawa otwarta) | moduł `static_sandbox` pakietu `nexus-security` w `nexus-platform` (używają `nexus-builder` i `nexus-workspace`) | wydzielić (decyzja „moduł static_sandbox pakietu nexus-security”) |
| `tools/programy.py` — `_strona_do_katalogu`, `_strona_z_katalogu` | zostają w `nexus-agent`, wołają `archive` i `files:batch` | wydzielić (zamiana `site_store` na klienta API) |
| `api/modules/strony.py` — trasy `/api/strony/*` | `api/sites.py`, `deployments.py`, `catalog.py` (`/api/builder/v1`) | przenieść ze zmianą adresów |
| `api/modules/strony.py` — `SITE_CSP`, `_site_response`, `_serve`, `_katalog_bez_kreski`, `_z_narzedziami`, tokeny podglądu | `hosting/headers.py`, `hosting/app.py`, `hosting/preview.py` | przenieść |
| `api/modules/strony.py` — `NAZWY_PRESETOW`, `kit_catalog` | `catalog.py` | przenieść |
| `platnosci/publikacja.py` — `sprawdz_publikacje`, `stan_publikacji`, `wycofaj_ponad_limit`, `PublikacjaPonadLimit` | `limits.py` (limity z API uprawnień `nexus-billing`) | wydzielić |
| `platnosci/uprawnienia.py` — `Limity.strony`, `limit_stron` | `nexus-billing` | przenieść do innego składnika |
| `usuwanie_konta.py` — `_usun_strony` | `privacy/purge.py` (konsument `identity.account.deleted` z potwierdzeniem `receipts/builder`) | zbudować od nowa |
| `agent/tryby/strona.md` | tryb `strona` w `nexus-agent`, treść utrzymuje Builder (`packages/agent-tools/mode_site.md`) | przenieść |
| `frontend/src/modules/strony/` (`SiteList.tsx`, `SiteEditor.tsx`, `api.ts`, testy) | `frontend/src/builder/` na komponentach `nexus-design` | przenieść i przebudować interfejs |
| `docs/moduly/tworczy.md` (część „Strony”) | `nexus-builder/docs/` | przenieść |
| `backend/tests/test_publikacja_stron.py`, `test_aplikacje.py`, `test_podglad_www.py`, przypadki stron w `test_tools.py`, `test_bezpieczenstwo.py` | `tests/` | przenieść jako specyfikację zachowania |
| `deploy/caddy/…` — `/s/*` w `@aplikacja` | blok hostingu w `nexus-platform`, 301 z `/s/*` | zbudować od nowa |
| — | `domains/`, `instances/`, `deploy/sbin/danaco-builder-instancja`, `deploy/sudoers/`, `deploy/nftables/`, `usage.py`, `builds`, `privacy/`, `access/`, `audit.py`, `outbox.py`, `api/health.py` | zbudować od nowa |
| moduł Strony w Nexus AI | — | wygasić po kroku „Limity i zużycie” |

## 14. Obserwowalność


Moduł `observability` pakietu `nexus-api-contracts` (`docs/adr/0012-observability.md`), metryki obowiązkowe typów API i worker z `docs/adr/0012-observability.md`, rozdział „Metryki obowiązkowe” (`nexus_builder_http_requests_total{method,route,status_class}`, `…_http_request_duration_seconds`, `…_http_requests_in_flight`, `…_auth_failures_total`, `…_premium_denied_total`, `…_db_pool_connections`, `…_jobs_total{kind,status}`, `…_job_duration_seconds`, `…_queue_depth`, `…_queue_oldest_age_seconds`, `…_last_success_timestamp_seconds{kind}`, `…_build_info`, `…_dependency_up`) oraz metryki własne niżej. Etykiety bez `user_id`, `org_id`, adresów, nazw domen i identyfikatorów instancji (`docs/adr/0012-observability.md`, rozdział „Metryki obowiązkowe”).

| Metryka własna | Typ | Etykiety |
|---|---|---|
| `nexus_builder_hosting_requests_total` | licznik | `kind` (`subdomain`, `custom`, `preview`), `status_class` |
| `nexus_builder_hosting_ttfb_seconds` | histogram | `kind` |
| `nexus_builder_hosting_egress_bytes_total` | licznik | — (konto tylko w raporcie zużycia, nie w etykiecie) |
| `nexus_builder_deployments_total` | licznik | `result` |
| `nexus_builder_builds_duration_seconds` | histogram | `result` |
| `nexus_builder_domains` | miernik | `status` |
| `nexus_builder_certificate_expiry_seconds` | miernik | (najbliższe wygaśnięcie) |
| `nexus_builder_instances` | miernik | `app_type`, `status` |
| `nexus_builder_instance_updates_total` | licznik | `app_type`, `result` |
| `nexus_builder_blob_store_bytes` | miernik | — |
| `nexus_builder_instance_memory_bytes`, `nexus_builder_instance_cpu_seconds_total` | miernik, licznik | `app_type` (suma z cgroup `danaco-nexus-builder-instance@*.service`; wartości na instancję tylko w `usage_reports`) |
| `nexus_builder_instance_health_failures_total` | licznik | `app_type` |
| `nexus_builder_helper_runs_total` | licznik (kolektor plików tekstowych) | `command`, `result` (`ok`, `denied`, `failed`) |
| `nexus_builder_privacy_requests_total` | licznik | `kind` (`purge`, `export`), `result` |
| `nexus_builder_retention_deleted_total` | licznik | `object` (`site`, `instance`) — wymóg `docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych” |

SLO: API `/api/builder/v1` — 99,5% odpowiedzi nie-5xx (`docs/adr/0012-observability.md`: wartość dla API usług Premium) i p95 < 500 ms; hosting stron — 99,9% dostępności, p95 TTFB < 200 ms z serwera; publikacja i cofnięcie — 99% < 3 s od żądania do serwowania nowej wersji. Dzienniki JSON z `request_id`, `run_id`, `task_id`; `site_id` i `instance_id` tylko w polach dziennika, nigdy w etykietach metryk.

Punkty zdrowia (`docs/adr/0012-observability.md`, rozstrzygnięcie wiążące 10): każdy proces wystawia `GET/HEAD /health/live` (proces żyje, bez zależności, < 50 ms) i `GET/HEAD /health/ready` (wynik lekkich kontroli z pamięci ≤ 30 s, 200 albo 503 z listą nazw nieudanych kontroli, bez szczegółów) na swoim porcie HTTP albo porcie metryk; `/metrics` na porcie metryk procesu. Kontrole `doctor` składnika (`nexus_builder/kontrole/`): `baza`, `valkey`, `jwks`, `magazyn blobów` (zapis próbny), `caddy ask` (odpowiedź 404 dla nazwy nieznanej), `pomocnik` (`sudo -n -l` zwraca dokładnie jeden wpis), `certyfikaty` (najbliższe wygaśnięcie > 14 dni), `instancje` (brak `failed` dłużej niż 10 min), `kolejka event_outbox` (najstarszy niewysłany < 5 min), `audit_forwarder` (zaległość < 15 min), `nftables` (zestaw reguł `builder-instances` załadowany).

### 14.1 Wpis Buildera w rejestrze obserwowalności

Builder ma proces hostingu z ruchem publicznym, proces roboczy z zadaniami cyklicznymi i instancje aplikacji klientów (`docs/adr/0012-observability.md`, rozdział „Rejestr składników, procesów, typów i portów metryk”, wiersz składnika `builder`; decyzja „jednostki systemd z prefiksem danaco-”). Wpis w rejestrze `nexus-platform/uslugi/skladniki.json`:

| Pole | Wartość |
|---|---|
| `id` / repozytorium / prefiks | `builder` / `nexus-builder` / `nexus_builder_` |
| typy | API (`danaco-nexus-builder`), API publiczne hostingu (`danaco-nexus-builder-hosting`), worker (`danaco-nexus-builder-worker`), wsadowy (pomocnik — kolektor plików tekstowych) |
| porty metryk | 9411 (API), 9414 (hosting, nasłuch HTTP 9412), 9413 (worker); przedsionek składnika 9416 i porty z puli 9460–9499 |
| adresy zdrowia | `http://127.0.0.1:<port>/health/ready` (API), `http://127.0.0.1:<port>/health/ready` (hosting), `http://127.0.0.1:<port>/health/ready` (worker) |
| sondy blackbox | `https://<adres testowy>.<domena-hostingu>/` (strona kontrolna konta systemowego, oczekiwane 200 i treść znacznika) i `https://preview.<domena-hostingu>/` (oczekiwane 404 bez tokenu — sprawdza TLS i trasę bez wystawiania `/health/*` przez Caddy) |
| kontrole `doctor` typu worker | `kolejka event_outbox`, ostatni sukces zadań: `domain_verify`, `retire`, `usage_report`, `blob_gc`, `instance_health`, `audit_forward` |
| alerty własne | `BuilderHostingErrors` (5xx hostingu > 1% przez 10 min), `BuilderCertificateExpiring` (< 14 dni), `BuilderInstanceFailed` (`status=failed` > 10 min), `BuilderPurgeIncomplete` (`purge` > 1 h), `BuilderHelperDenied` (wzrost `helper_runs_total{result="denied"}`) |
| instancje | bez własnych celów Prometheus (kod obcy, liczność nieograniczona); stan zbiorczy z procesu roboczego |

Krok `r12.32` (`docs/adr/0012-observability.md`, 2,5 osd) jest standardem i kryterium odbioru kroku „Obserwowalność i audyt” (3 osd); dopłata r12 = 0 (reguła odliczania nakładu r12).

## 15. Bezpieczeństwo i limity


### 15.1 Zasady

- Zakres `nexus.builder`; agent działa tokenem delegowanym przebiegu; publikacja, cofnięcie i założenie instancji wymagają akcji użytkownika (agent tylko prosi) — zasada z obecnego `site_publish` rozszerzona na nowe działania.
- Izolacja kont: każdy odczyt filtrowany `user_id`/`org_id`; obiekt innego konta — 404 (jak dziś `SiteError("… nie istnieje")`).
- Treść stron: strony klientów na osobnej domenie hostingu, CSP z `sandbox`; brak dostępu stron do API Nexus Home; podgląd na osobnym pochodzeniu.
- Ścieżki i typy plików: walidacja z `check_path`/`check_file_path` bez zmian; dowiązania symboliczne odrzucane przy imporcie archiwów i `files:batch`.
- Domeny: dowód TXT, rewizja co 24 h, `ask` tylko dla zweryfikowanych — ochrona przed przejęciem i przed wyczerpaniem limitów wystawcy; lista zablokowanych nazw (domeny Nexus, znane marki do ręcznego zatwierdzenia).
- Nadużycia (phishing, złośliwe pliki): zgłoszenie `POST /api/builder/v1/abuse-reports` (publiczne, z limitem szybkości), zawieszenie strony przez operatora (`suspended_reason`, `audit_log`, zdarzenie `builder.site.unpublished` z `reason=abuse`); skan ClamAV plików binarnych przy imporcie — wzorzec z `nexus-cloud`, do uzgodnienia.
- Instancje: konto systemowe na instancję, utwardzona jednostka, baza z uprawnieniami tylko do siebie, sekrety 0600, pomocnik sudo czytający parametry z bazy.
- `audit_log` według modelu `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w nexus-security)”, działania z rozdziału „audit_log — działania rejestrowane” tego dokumentu (minimum `docs/adr/0013-security-and-gdpr.md`: `site.published`, `site.unpublished`, `site.deleted`, `domain.attached`; dodatkowo `instance.deleted`).
- Retencja: wersje — 50 na stronę; po utracie Premium — karencja i retencja według `r13`/`r14`; usunięcie konta — kontrakt prywatności (rozdział „Kontrakt prywatności”).
- Typ E w ASVS `docs/adr/0013-security-and-gdpr.md` (wykonanie kodu niezaufanego): strony użytkownika i instancje aplikacji; plik `docs/bezpieczenstwo/asvs-l2.md` i `docs/bezpieczenstwo/zagrozenia.md` w repozytorium (kontrola jakości `r11`).
- Licencje wzorcowych aplikacji (do potwierdzenia w plikach `LICENSE` wydań): WordPress/WooCommerce GPL, EspoCRM AGPL-3.0, QloApps OSL-3.0, Odoo i OCA LGPL-3.0/AGPL-3.0 (moduły OCA), Medusa MIT, PocketBase MIT; hosting AGPL bez zmian w kodzie nie rodzi obowiązku publikacji, każda łatka Danaco do AGPL wymaga udostępnienia źródeł użytkownikom instancji.

### 15.2 Kontrakt prywatności (`docs/adr/0013-security-and-gdpr.md`, rozdziały „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i „Eksport danych (art. 15 ust. 3 i art. 20 RODO)”)

Builder jest odbiorcą fazy 1 procedury usunięcia konta prowadzonej przez `nexus-identity` (wpis `builder` w tabeli `deletion_consumers`: `phase=1`, `required=true`) oraz uczestnikiem eksportu koordynowanego przez `nexus-identity` (rozstrzygnięcia wiążące 4 i 5, `docs/architecture/overview.md` 9.4). Moduł `privacy` i plik `uczestnicy.yaml` w `nexus-home` są wycofane i Builder od nich nie zależy.

| Element | Ustalenie Builder |
|---|---|
| Wejście usunięcia | zdarzenie `identity.account.deleted` (`id`, `subject`, `data.deletion_id`, `data.organization_ids`) odbierane z szyny w grupie `builder.events`; konto jest już zablokowane; procedura idempotentna po `deletion_id` (`privacy_requests`) |
| Kolejność usuwania (dane pochodne — główne — zewnętrzne) | 1) wycofanie publikacji wszystkich stron konta (`deployments` — `unpublished`, unieważnienie wpisów `Host` w Valkey — strona przestaje być serwowana w ≤ 60 s); 2) odłączenie domen (`status=removed`, `ask` — 404, `caddy-sync`); 3) zatrzymanie i usunięcie instancji przez pomocnik (`delete`: jednostka, konto systemowe, baza, rola, użytkownik ACL Valkey, fragment Caddy, katalog instancji, klient OIDC w `nexus-identity`); 4) usunięcie stron (kaskada: `site_files`, `site_versions`, `site_version_files`, `publish_requests`, `deployments`, `builds`), `workspace_links`, prośby i raporty zużycia już wysłane; 5) usunięcie katalogu blobów konta `<BUILDER_DATA_DIR>/blobs/<user_id>/` i wierszy `blobs`; 6) wpis `audit_log` `account.purged` (`actor_type=system`) |
| Strony w przestrzeni organizacji | strona należąca do usuwanego konta jest usuwana także wtedy, gdy była dołączona do przestrzeni zespołu (zasób nie jest kopiowany — `docs/architecture/workspace.md`); przekazanie strony innemu członkowi przed usunięciem konta — NIEZNANE, do decyzji `r13` (dziś brak funkcji przekazania) |
| Potwierdzenie | wiążące dla `nexus-identity`: `POST /api/identity/v1/internal/deletions/{sub}/receipts/builder` z `{"deletion_id","result":"deleted"}` dopiero po zakończeniu kroków 1–6; także dla konta nieznanego. Informacyjne (obserwowalność): metryka `nexus_builder_account_purges_total` i przy błędzie `builder.account.purge_failed` z `error_code` i `retryable`; przy błędzie zdarzenie wraca do ponowienia w grupie, a po 24 h bez potwierdzenia `nexus-identity` publikuje je ponownie |
| Wpisy pozostające | `audit_log` (pseudonimizacja `subject_sub` w fazie 2 — po `identity.account.purged` — wykonuje `platforma`), `usage_reports` przekazane do `nexus-billing` (dane rozliczeniowe, retencja `platnosci`) — usuwane z `builder` po potwierdzeniu wysyłki |
| Kopie zapasowe | Builder nie tworzy kopii; dane usunięte znikają z kopii automatyzacji właściciela po jej okresie retencji (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”: 14 dni) |
| Eksport (`identity.account.export_requested` z `builder` w `required_parts`) | część `builder` składana w `$TMPDIR` procesu roboczego i zapisywana jako ZIP trasą `PUT /api/identity/v1/internal/exports/{id}/parts/builder` z nagłówkiem `Repr-Digest`, w terminie 72 h; zawartość: `strony.zip` — na każdą stronę katalog `<adres>/szkic/` (pliki szkicu), `<adres>/opublikowana/` (pliki aktywnego wdrożenia), `<adres>/meta.json` (tytuł, opis, adresy, domeny, lista wersji z datami, bez treści wersji niewdrożonych); `instancje.json` (typ, wersja, adres, domeny, daty); dane biznesowe instancji (zamówienia, klienci sklepu, leady CRM, rezerwacje) — zrzut bazy instancji poleceniem pomocnika `export` do `instancje/<nazwa>.sql.zst` **na żądanie użytkownika w eksporcie**, nie jako kopia zapasowa; włączenie zrzutu instancji do eksportu art. 20 — NIEZNANE, do decyzji `r13` (Danaco jest tu podmiotem przetwarzającym danych klientów końcowych — czynność przetwarzania „strony użytkownika”) |
| Potwierdzenie eksportu | przyjęcie części przez `nexus-identity` (odpowiedź `201` trasy `parts/builder`); limit części: rozmiar sum stron konta + zrzutów instancji, bez limitu planu (magazyn eksportów poza przestrzenią planu) |
| Kryterium | test kontraktowy `testy-kontraktowe/prywatnosc` z `nexus-platform` zielony w kontroli jakości repozytorium (krok „Kontrakt prywatności”) |

### 15.3 Pomocnik `danaco-builder-instancja` i instancje klientów — wymagania bezpieczeństwa

Pomocnik z sudo i instancje z kodem obcym (WordPress, PrestaShop/QloApps, EspoCRM, Odoo, Medusa, PocketBase) to świadome odstępstwo od zasady „programy serwera wyłącznie jako zadania `nexus-agent`” (`docs/architecture/overview.md`, rozdział „Warstwa Premium z Agentem Nexus”; decyzja „pomocnik uprzywilejowany danaco-builder-instancja”). Model zagrożeń `docs/adr/0013-security-and-gdpr.md`, rozdział „Model zagrożeń STRIDE” nie zawiera dziś tych pozycji — zgłoszenie do `docs/adr/0013-security-and-gdpr.md` nowych wierszy STRIDE (granice: Internet — serwer Caddy, izolacja kont, wykonanie kodu — nazwy granic z rozdziału „Model zagrożeń STRIDE”; numeracja do nadania przez `docs/adr/0013-security-and-gdpr.md`):

| Zagrożenie (S/T/R/I/D/E) | Przeciwdziałanie w Builder | Sprawdzenie (kryterium maszynowe) |
|---|---|---|
| S — przejęcie domeny: klient usuwa stronę, a CNAME zostaje; inne konto podpina tę samą nazwę | domena przypięta do konta przez TXT `_nexus-builder.<hostname>` z losowym tokenem na każde dodanie; po `removed` nowe dodanie wymaga nowego tokenu; rewizja dobowa, 3 porażki — `failed` i `ask` 404; nazwy domen Nexus i lista zablokowanych odrzucane | test: konto B dodaje nazwę konta A bez nowego TXT — `pending_dns` i `ask` 404; po usunięciu CNAME przez 3 rewizje — `failed` |
| D — nadużycie TLS na żądanie (zalew nazw, wyczerpanie limitów Let's Encrypt) | `ask` 200 wyłącznie dla nazw `verified`/`active` i subdomen hostingu z aktywną stroną; limit 10 nowych domen na minutę na konto i 50 na dobę na konto; zapasowy wystawca ZeroSSL | test: 1000 zapytań `ask` o losowe nazwy — 0 odpowiedzi 200; 11. domena w minucie — 429 |
| E — wstrzyknięcie do pomocnika (argumenty, zmienne środowiska, ścieżki) | sudoers: `nexus-builder ALL=(root) NOPASSWD: danaco-builder-instancja` bez symboli wieloznacznych w ścieżce, `Defaults!danaco-builder-instancja env_reset, secure_path=…, !setenv`; pomocnik przyjmuje dokładnie 2 argumenty, polecenie z zamkniętej listy, `instance_id` zgodny z `^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`; wszystkie pozostałe parametry (program, wersja, port, nazwy kont i baz) czyta z bazy własną rolą `builder_helper` (tylko `SELECT` na `app_instances`) i ponownie waliduje wzorcami (`bi-[0-9a-f]{8}`, port 30000–39999, `program_name` z katalogu receptur); polecenia zewnętrzne jako lista argumentów, nigdy przez powłokę; plik pomocnika `root:root 0755`, katalog nadrzędny nie do zapisu przez konto usługi | test `tests/security/test_pomocnik.py`: `instance_id` z `;`, `$(…)`, `` ` ``, `../`, spacją, znakiem nowej linii, 37 znakami, nieistniejący UUID → kod wyjścia 2, zero zmian w systemie (porównanie `getent passwd`, listy baz, `<katalog konfiguracji Caddy>/builder/`), wpis `helper.denied`; `sudo -l -U nexus-builder` zwraca dokładnie jeden wpis; `visudo -cf deploy/sudoers/nexus-builder` kod 0; pomocnik uruchomiony z `LD_PRELOAD`/`PATH` ustawionymi przez wołającego nie dziedziczy ich (`env` w procesie potomnym) |
| E — instancja przejęta przez podatność aplikacji (na przykład wtyczka WordPress) atakuje serwer | jednostka utwardzona (rozdział „Izolacja na klienta”) z dodatkowo `ProtectKernelTunables`, `ProtectKernelModules`, `ProtectControlGroups`, `ProtectProc=invisible`, `SystemCallFilter=@system-service`, `CapabilityBoundingSet=` (puste), `LockPersonality`, `MemoryDenyWriteExecute` tam, gdzie interpreter na to pozwala (PHP z JIT wyłączonym; Node — wyjątek opisany w recepturze); filtr `nftables` ruchu do adresów wewnętrznych; brak dostępu do `<katalog projektów>`, `/danaco/dane` poza katalogiem instancji | `systemd-analyze security danaco-nexus-builder-instance@<id>` ≤ 3,0; z konta instancji: `curl 127.0.0.1:<port API Nexus>` — odmowa połączenia, `cat <katalog projektów>/...` — `EACCES`/`ENOENT` |
| I — instancja A czyta dane instancji B | osobne konto systemowe, katalog 0750, baza i rola na instancję, gniazda bazy z uwierzytelnieniem `peer`, ACL Valkey z prefiksem | test 2 instancji: pliki, baza, klucze Valkey i port HTTP drugiej instancji niedostępne (`EACCES`, `permission denied`, `NOPERM`, odmowa połączenia) |
| T — podmienione wydanie wzorcowe aplikacji | kopia kodu z `<katalog programów>/web/<program>` (root, tylko odczyt) z sumą SHA-256 zapisaną w katalogu receptur; pomocnik porównuje sumę przed `create` i `update` (`docs/adr/0013-security-and-gdpr.md` STRIDE nr 39) | test: zmieniony plik wydania — `create` odmawia, kod 3 |
| R — działania pomocnika bez śladu | każde wywołanie: wpis w dzienniku JSON (`request_id`, polecenie, wynik), metryka `helper_runs_total`, odmowy w `audit_log` (`helper.denied`) | test: każde polecenie tworzy wpis dziennika z `request_id` przekazanym w zmiennej `BUILDER_REQUEST_ID` (jedyna przepuszczona zmienna, walidowana wzorcem) |
| Zgodność licencyjna (AGPL-3.0: EspoCRM, moduły OCA) | brak łatek w kodzie aplikacji AGPL; konfiguracja wyłącznie ustawieniami i rozszerzeniami; stopka panelu z odnośnikiem do źródeł wydania; wykaz licencji w `instances/catalog.py` z polem `license` i `source_url` | test: katalog receptur ma `license` i `source_url` dla każdego `app_type`; skrypt porównuje sumy plików instancji AGPL z wydaniem wzorcowym (bez różnic poza katalogami danych) |

Warunek uruchomienia instancji dla klientów: akceptacja tych wierszy przez `docs/adr/0013-security-and-gdpr.md` (dopisanie do STRIDE i do kroku `r13.13`) i przegląd bezpieczeństwa pomocnika przed krokiem „Pomocnik danaco-builder-instancja” (decyzja „pomocnik uprzywilejowany danaco-builder-instancja”).

## 16. Bezpieczeństwo i dane osobowe — wymagania `docs/adr/0013-security-and-gdpr.md` dla składnika

Wymagania z opracowania r13 (`docs/adr/0013-security-and-gdpr.md`), odfiltrowane do wierszy dotyczących składnika. Zasady wspólne dla wszystkich usług (izolacja kont, `audit_log`, retencja, procedura usunięcia konta i eksportu) — rozdział „Ujednolicenia przy scaleniu” i temat r13.

### 16.1 Model zagrożeń STRIDE (`docs/adr/0013-security-and-gdpr.md`, rozdział „Model zagrożeń STRIDE”)

| Nr | Granica | S/T/R/I/D/E | Zagrożenie | Przeciwdziałanie | Składnik odpowiedzialny | Sprawdzenie | Audyt |
|---|---|---|---|---|---|---|---|
| 28 | piaskownica — internet | S | SSRF z narzędzi sieciowych poza proxy | jedna implementacja kontroli adresu (biblioteka w `nexus-platform`), używana przez proxy, `research`, `search`, `mail`, `builder` (pobieranie zasobów) | `platforma`, `ai`, `search` | test: adres własny serwera, 10.0.0.0/8, 127.0.0.0/8, `[::1]`, adres po przekierowaniu — odmowa | §4.12 |
| 43 | instancje klientów Builder — serwer | E | wstrzyknięcie argumentów lub ścieżek do pomocnika `sudo` (`danaco-builder-instancja`) przez pola instancji | pomocnik przyjmuje wyłącznie `<polecenie> <instance_id>` (UUID), parametry czyta z bazy; wpis `sudoers` z pełną ścieżką i wzorcem argumentów `^(create\|start\|stop\|update\|delete\|caddy-sync) [0-9a-f-]{36}$`; pomocnik należy do `root:root` 0755 w `<katalog narzędzi serwera>`; `system_user` i `data_path` walidowane wzorcem przed użyciem | `builder`, `platforma` | test: `sudo -n danaco-builder-instancja create 'x; id'` — odmowa sudo; rekord z `data_path='/etc'` — pomocnik kończy kodem ≠ 0 bez zmian w systemie; `visudo -c` i porównanie wpisu ze wzorcem w `doctor` | — (`docs/architecture/builder.md` 10.1) |
| 44 | instancje klientów Builder — serwer | I | instancja klienta (podatna wtyczka WordPress, Odoo) sięga do usług wewnętrznych przez pętlę zwrotną (PostgreSQL Nexusa, Valkey, Qdrant, API `/internal/*`) | jednostka instancji: `IPAddressDeny=localhost link-local multicast 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 100.64.0.0/10 fc00::/7`, baza i Valkey wyłącznie przez gniazdo uniksowe z prawami grupy instancji; `RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6`; nasłuch instancji tylko dla Caddy przez `IPAddressAllow` po stronie gniazda | `builder`, `platforma` | test z wnętrza instancji (`systemd-run -p User=bi-test …`): `curl 127.0.0.1:<port>`, `:6335`, `:8940`, `10.77.0.1` — błąd połączenia; `psql` przez gniazdo do cudzej bazy `bi_<inny>` — odmowa | — |
| 45 | instancje klientów Builder — serwer | E | instancja odczytuje pliki innej instancji lub usługi Builder | konto `bi-<id>` bez powłoki, katalog 0750, `ProtectSystem=strict`, `ProtectHome`, `ReadWritePaths` tylko katalog instancji, `NoNewPrivileges`, `PrivateTmp`, `UMask=0077`; `secrets.env` 0600 | `builder` | test: proces instancji A czyta `instances/<B>/secrets.env` — `EACCES`; `systemd-analyze security nexus-builder-instance@test` ≤ 4,0 („OK”) | — |
| 46 | instancje klientów Builder — serwer | T | aktualizacja instancji psuje dane klienta bez możliwości cofnięcia | aktualizacja `minor` tylko z punktem cofnięcia z zatwierdzonej automatyzacji kopii (`docs/architecture/builder.md` 10.2–10.3); zapis `instance.updated` w `audit_log` | `builder` | test: brak `rollback_point_ref` — aktualizacja `minor` odrzucona; `patch` z migracją schematu odrzucona | — |
| 47 | domena klienta — serwer Caddy | S | przejęcie domeny klienta po zmianie DNS (wiszący rekord) i wystawienie certyfikatu dla cudzej nazwy | dowód TXT `_nexus-builder.<host>`, rewizja co 24 h, `ask` zwraca 200 wyłącznie dla `verified`/`active`, 3 porażki — `failed` i 404 w `ask`; lista nazw zablokowanych (domeny Nexus, znane marki do ręcznego zatwierdzenia) | `builder` | test: domena bez TXT — `ask` 404; usunięcie TXT — po 3 rewizjach (czas symulowany) `ask` 404 i zdarzenie `builder.domain.failed`; `ask` dla `*.danaco-nexus.pl` — 404 | — |
| 48 | domena klienta — serwer Caddy | D | wyczerpanie limitów wystawcy ACME (Let's Encrypt: certyfikaty na domenę, nieudane walidacje) masowym dodawaniem domen | limit `ask` 10 nowych domen na minutę na konto i globalny licznik w Valkey; wystawca zapasowy ZeroSSL; alarm `nexus_builder_certificate_expiry_seconds` < 14 dni | `builder`, `platforma` | test: 11. domena w minucie — `ask` 429 bez kontaktu z ACME | — |
| 50 | domena klienta — serwer Caddy | I | strona klienta czyta ciasteczka sesji Nexus Home (strona „same-site”) | strony i instancje na osobnej domenie rejestrowalnej (`<domena-hostingu>`), nie poddomenie `danaco-nexus.pl`; do zakupu — warunek `docs/architecture/builder.md` 9.2 (żadne ciasteczko z `Domain=danaco-nexus.pl`) | `builder`, `tozsamosc` | test: `Set-Cookie` wszystkich odpowiedzi `nexus-identity` i `nexus-home` bez atrybutu `Domain`; skrypt strony klienta nie widzi `document.cookie` z sesją | — |

### 16.2 Katalog działań rejestrowanych (minimum) (`docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)”)

| Składnik | `action` |
|---|---|
| `builder` | `site.published`, `site.unpublished`, `site.deleted`, `site.suspended` (nadużycie, z `reason`), `deployment.rolled_back`, `domain.added`, `domain.verified`, `domain.removed`, `domain.revoked` (3 porażki rewizji DNS), `instance.created`, `instance.updated` (z `from_version`, `to_version`, kanałem), `instance.update_reverted`, `instance.suspended`, `instance.deleted`, `instance.admin_link_issued`, `sudo_helper.invoked` (polecenie, `instance_id`, kod wyjścia) |

### 16.3 Retencja danych na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”)

| Składnik | Dane | Okres | Mechanizm / podstawa |
|---|---|---|---|
| `builder` | strony, publikacje `/s/…` | do wycofania publikacji / usunięcia | czynność przetwarzania „strony użytkownika” |
| `builder` | wersje strony | 50 na stronę | `docs/architecture/builder.md` 7 |
| `builder` | domeny (`domains`), także `removed` | rekord `removed` 90 dni (ochrona przed ponownym przejęciem nazwy), potem usunięcie (nowe) | zagrożenie 47 |
| `builder` | instancje aplikacji, bazy `bi_<id>`, sekrety instancji | do usunięcia przez użytkownika; po utracie Premium według rozdz. 8.1; usunięcie bazy, roli, konta `bi-<id>`, fragmentu Caddy i katalogu instancji | `docs/architecture/builder.md` 10–11 |
| `builder` | dzienniki hostingu z IP odwiedzających strony klienta | 14 dni (jak dzienniki serwera Caddy) | art. 6 ust. 1 lit. f |
| `builder` | `usage_reports` | 5 lat (podstawa rozliczenia) | jak `platnosci` |

### 16.4 Utrata Premium — jedna oś czasu dla wszystkich usług Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”)

| Dzień | Stan | Powiadomienie (r07) | Dotyczy |
|---|---|---|---|
| 0 | dane tylko do odczytu, eksport i usuwanie dostępne; przetwarzanie zatrzymane (indeksowanie, automatyzacje `paused`/`plan_inactive`, przebiegi odrzucane 402); publikacje Builder wycofane po karencji z `r14`, instancje `suspended` | e-mail i centrum powiadomień: termin usunięcia, odnośnik do eksportu | `memory`, `agents`, `agent-nexus`, `builder`, `workspace`, `studio`, `video`, `audio`, `ai` |

### 16.5 Kontrakt prywatności — trasy i zdarzenia na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Co usuwa każdy odbiorca”)

| Trasa / zdarzenie | Wołający | Odpowiedź |
|---|---|---|
| `POST /api/<id>/v1/internal/accounts/{sub}/stop-runs` | `nexus-identity` (krok 2 procedury z `docs/architecture/overview.md` 9.4) | tylko `agent-nexus` i `agents` |
| zdarzenie `identity.account.deleted` — `POST /api/identity/v1/internal/deletions/{sub}/receipts/<id>` | każdy składnik jako konsument (krok 4) | potwierdzenie `{"deletion_id","result":"deleted"}` |

| Składnik | Odbiorca usunięcia | usuwa (konsument `identity.account.deleted`) | `stop-runs` | Część eksportu (zawartość, formaty) | Trasa użytkownika w opracowaniu (zostaje) | Potwierdzenie informacyjne |
|---|---|---|---|---|---|---|
| `builder` | faza 1 | strony, wersje, wdrożenia, bloby bez odwołań, domeny (rekord `removed`), instancje (pomocnik `delete`: baza, rola, konto `bi-*`, fragment Caddy, katalog); potwierdzenie `receipts/builder` | — | strony ZIP (ostatnia wersja i szkic), wykaz domen, dane instancji: zrzut bazy instancji (SQL) i katalog przesłanych plików (ZIP, `parts/builder`) | `POST /api/builder/v1/sites/{site_id}/export` (rozdział „REST /api/builder/v1”) | — |

### 16.6 Rejestr czynności — nowy układ (`docs/adr/0013-security-and-gdpr.md`, rozdział „Rejestr czynności”)

| Czynność (dziś) | Nowa czynność | Składnik | Zmiana |
|---|---|---|---|
| Strony użytkownika | Hosting stron Nexus Builder | `builder` | + sklepy, CRM, PMS jako instancje aplikacji klientów (`app_instances`, bazy `bi_<id>`), domeny własne (`domains`), dzienniki hostingu z IP odwiedzających: Danaco jako podmiot przetwarzający danych klientów końcowych użytkownika — wymagana umowa powierzenia w regulaminie Builder; kategorie: dane klientów sklepów, gości obiektów (PMS), kontaktów CRM |

## 17. Obserwowalność — standard `docs/adr/0012-observability.md` dla składnika

Wymagania z opracowania r12 (`docs/adr/0012-observability.md`), odfiltrowane do wierszy dotyczących składnika; porty metryk według rozdziału „Umiejscowienie w infrastrukturze ekosystemu”, punkty gotowości `/health/live` i `/health/ready` na porcie HTTP, `/metrics` na porcie wewnętrznym (rozstrzygnięcie wiążące 10).

### 17.1 Rejestr składników, procesów, typów i portów metryk (`docs/adr/0012-observability.md`, rozdział „Rejestr składników, procesów, typów i portów metryk”)

| `n` | Id | Repozytorium | Prefiks metryk | Procesy (jednostka) — typ — port metryk produkcji | Pulpit |
|---|---|---|---|---|---|
| 21 | `builder` | `nexus-builder` | `nexus_builder_` | `danaco-nexus-builder` — API — 9411; `danaco-nexus-builder-worker` (domeny, certyfikaty, instancje, zużycie, magazyn) — worker + zdarzenia — 9413; `danaco-nexus-builder-hosting` — hosting — 9414; `danaco-nexus-builder-instance@<id>` — bez portu, stan zbiorczo z workera (decyzja 19) | Builder |

### 17.2 Metryki procesów usług Premium (zgodność z opracowaniami `docs/architecture/ai.md`–`docs/architecture/video.md`) (`docs/adr/0012-observability.md`, rozdział „Metryki procesów usług Premium (zgodność z architekturami usług Premium)”)

| Składnik | Proces — port | Metryki własne z opracowania (zachowane) | Dopisane przez standard r12 | Zmiana w opracowaniu |
|---|---|---|---|---|
| `builder` | API — 9411 | `deployments_total{result}`, `builds_duration_seconds{result}` | zestaw API | `docs/architecture/builder.md`, rozdział „Obserwowalność”: `http_requests_total{route,status}` — `{method,route,status_class}` |
| `builder` | hosting `danaco-nexus-builder-hosting` — 9414 | `hosting_requests_total{kind,status}`, `hosting_egress_bytes_total` | `hosting_request_duration_seconds{kind}` (SLO TTFB p95 < 200 ms z `docs/architecture/builder.md` nie ma dziś metryki źródłowej), `hosting_host_lookup_failures_total` (brak wdrożenia dla `Host`) | `docs/architecture/builder.md`: dopisać histogram TTFB; `hosting_requests_total{status}` — `{status_class}` |
| `builder` | worker `danaco-nexus-builder-worker` — 9413 | `domains{status}`, `certificate_expiry_seconds` (najbliższe wygaśnięcie), `instances{app_type,status}`, `instance_updates_total{app_type,result}`, `blob_store_bytes` | zestaw worker (`last_success_timestamp_seconds{kind}` dla `domain_revision`, `certificate_check`, `usage_report`, `blob_gc`, `instance_update`); `certificates_expiring{within="14d"\|"3d"}` (liczba certyfikatów, nie tylko najbliższy); `instance_probe_failures_total{app_type}` (sonda HTTP instancji przez worker co 1 min); zestaw zdarzenia | `docs/architecture/builder.md`, rozdział „Obserwowalność”: przypisać metryki do procesów, dopisać trzy metryki z tej kolumny |
| `builder` | instancje `danaco-nexus-builder-instance@<id>` | — | brak portu i brak instrumentacji kodu aplikacji klientów (WooCommerce, Odoo, EspoCRM i in.); stan zbiorczo z workera; sonda blackbox `tls_connect` na stronę wzorcową hostingu i na `preview.<domena-hostingu>` | brak |

### 17.3 Certyfikaty (`docs/adr/0012-observability.md`, rozdział „Certyfikaty”)

| Źródło | Metryka / sonda | Zakres |
|---|---|---|
| hosting Buildera (subdomeny i domeny klientów, TLS na żądanie Caddy) | `nexus_builder_certificate_expiry_seconds`, `nexus_builder_certificates_expiring{within}`, `last_success_timestamp_seconds{kind="certificate_check"}` (proces `domains/monitor.py`) | wszystkie certyfikaty wystawione przez `on_demand_tls` dla domen `verified`/`active`; nazwa domeny klienta tylko w bazie i w `doctor`, nie w etykiecie |
| certyfikat wieloznaczny hostingu (`*.<domena-hostingu>`, DNS-01 przez `caddy-dns/ovh`) | sonda blackbox `tls_connect` na stronę wzorcową | krok „Domena hostingu” |

### 17.4 SLO (`docs/adr/0012-observability.md`, rozdział „SLO”)

| Usługa | Wskaźnik (SLI) | Cel | Budżet błędów (30 dni) | Źródło metryki |
|---|---|---|---|---|
| API usług Premium (`ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents`, API `nexus-agent`) | odsetek odpowiedzi nie-5xx | 99,5% | 3 h 36 min | `nexus_<x>_http_requests_total` |
| Nexus Builder | hosting stron — odpowiedzi nie-5xx (`docs/architecture/builder.md`, rozdział „Obserwowalność”) | 99,9% | 43 min | `nexus_builder_hosting_requests_total` |
| Nexus Builder | TTFB hostingu p95 z serwera | < 200 ms | — | `nexus_builder_hosting_request_duration_seconds` |

### 17.5 Alerty (`docs/adr/0012-observability.md`, rozdział „Alerty”)

| Alert | Wyrażenie / próg | Czas trwania | Ważność | Adresat |
|---|---|---|---|---|
| `BuilderHostingErrors` | 5xx hostingu > 1% ruchu (`docs/architecture/builder.md`, krok „Obserwowalność i audyt”) | 10 min | krytyczny | `danaco-powiadom@` |
| `BuilderCertificateExpiring` | `nexus_builder_certificates_expiring{within="14d"} > 0`; `{within="3d"} > 0` | 1 h | ostrzeżenie; < 3 dni — krytyczny | raport zbiorczy / `danaco-powiadom@` |
| `BuilderInstanceFailed` | `nexus_builder_instances{status="failed"} > 0` lub `increase(nexus_builder_instance_probe_failures_total[10m]) >= 5` | 10 min | krytyczny | `danaco-powiadom@` |

## 18. Rejestr decyzji

| Nr | Decyzja | Uzasadnienie | Odwracalność | Odstępstwo od kontraktu `docs/architecture/overview.md` |
|---|---|---|---|---|
| Decyzja 1 | Pliki stron w magazynie Buildera (bloby adresowane treścią + manifesty w PostgreSQL), nie w Nexus Cloud; Cloud służy do importu i eksportu (`Nexus/Builder/`) | hosting wymaga szybkiego, niezmiennego dostępu do plików i atomowego przełączania wersji; WebDAV Nextcloud się do tego nie nadaje; manifesty usuwają pełne kopie 50 wersji | odwracalna | tak — kontrakt „wyniki w `Nexus/<Usługa>/` w Cloud”; spełniony przez eksport |
| D2 | Publikacja i cofnięcie jako zmiana wskaźnika wdrożenia w transakcji zamiast kopiowania katalogów | atomowość, cofnięcie < 3 s, brak katalogów `.nowa`/`.stara` | odwracalna | nie |
| Decyzja 3 | Cofnięcie dotyczy publikacji (nowe wdrożenie starszej wersji), a przywrócenie wersji — szkicu; oba w API | dziś istnieje tylko przywrócenie szkicu; kryterium E2E wymaga cofnięcia publikacji | odwracalna | nie |
| Decyzja 4 | Osobna domena rejestrowalna hostingu stron i podglądu; nazwa do decyzji właściciela | izolacja ciasteczek i pochodzenia od Nexus Home | odwracalna (przekierowania) | nie |
| Decyzja 5 | Domeny własne przez TLS na żądanie Caddy z `ask` i weryfikację TXT; certyfikaty wieloznaczne przez DNS-01 OVH po przebudowie Caddy | moduł `tls.permission.http` jest w Caddy 2.11.4, `dns.providers.ovh` brak | odwracalna | nie |
| Decyzja 6 | Na domenie hostingu CSP strony z `sandbox allow-same-origin` (dostęp do `localStorage`, Service Worker) | izolację zapewnia osobna domena; dziś zakaz w `strona.md` wynika z dzielenia pochodzenia z aplikacją | odwracalna | nie |
| Decyzja 7 | Budowa stron Web Kit jako zadanie `kind=program` (`program=pnpm`, skrypt `build` ustawiany przez Builder, `site_mode=build`) z listy dozwolonej usługi `builder`; bez nowego rodzaju zadania | `docs/architecture/agent-nexus.md` zna cztery rodzaje zadań, `program` przyjmuje `site_id` i ma listę dozwoloną na usługę; budowa to jedno wywołanie programu; zastępuje `kind=builder.site.build` | odwracalna | nie (wymaga rozszerzenia `payload` w `docs/architecture/agent-nexus.md` — „Uzgodnienia”) |
| Decyzja 8 | Zakładanie, aktualizacja i usuwanie instancji przez pomocnik uprzywilejowany `danaco-builder-instancja` (sudo tylko na ten plik), nie jako zadanie agenta; warunkiem wydania instancji klientom są wymagania z rozdziału „Pomocnik danaco-builder-instancja i instancje klientów — wymagania bezpieczeństwa” przyjęte przez `docs/adr/0013-security-and-gdpr.md` (STRIDE, `r13.13`) i przegląd pomocnika | operacje wymagają roota (konta systemowe, bazy, jednostki, Caddy, nftables); bwrap ich nie wykona; instancje to usługi długotrwałe, nie zadania | odwracalna | tak — kontrakt „programy serwera wyłącznie jako zadania `nexus-agent`”; dotyczy tylko infrastruktury instancji |
| Decyzja 9 | Programy bazowe: WooCommerce (sklep domyślny), Medusa (sklep z frontem Web Kit), EspoCRM (CRM), QloApps (PMS hotelowy), Odoo + OCA pms (PMS nieruchomości), PocketBase (zaplecze aplikacji) | kryteria z rozdziału „Typy projektów i program serwera bazowy”: kopie PostgreSQL, lekkość, język polski, licencje | odwracalna (receptury) | nie |
| Decyzja 10 | Znaczenie „PMS” — hotel (QloApps) jako domyślne | zlecenie nie rozstrzyga; QloApps to jedyny gotowy PMS hotelowy na serwerze | **do decyzji właściciela** | nie |
| Decyzja 11 | Builder nie tworzy własnych kopii; punkt cofnięcia przed aktualizacją instancji tylko z automatyzacji zatwierdzonej przez właściciela; bez niej aktualizacje z migracją schematu nie startują automatycznie | zasada właściciela (zakaz samodzielnych kopii) | — | nie |
| Decyzja 12 | Typy z MariaDB (WooCommerce, QloApps) nie trafią do klientów, dopóki zrzuty MariaDB nie wejdą do `danaco-kopia-przed.sh` | dziś zrzuty obejmują PostgreSQL, Qdrant, Valkey | odwracalna | nie |
| Decyzja 13 | Właścicielem kodu `app_from_template` jest `workspace` (pakiet `nexus_workspace_agent_tools`, `docs/architecture/agent-nexus.md`, wiersz `app_from_template` rejestru „Rejestr narzędzi i ich składniki docelowe” i decyzja „Przypisania sporne”, `docs/architecture/workspace.md`); Builder ma katalog `app_templates` i wystawia archiwum szablonu trasą `GET /api/builder/v1/internal/app-templates/{template_id}/archive` dla `nexus-workspace`; Builder hostuje wynik budowy aplikacji (`site_deploy_build`); pakiet `nexus_builder_agent_tools` liczy 18 narzędzi | projekt kodu należy do Workspace (`docs/architecture/overview.md`, rozdział „Warstwy i składniki”), więc narzędzie, które go zakłada, też; rejestr `docs/architecture/agent-nexus.md` jest źródłem przypisań; zastępuje wcześniejsze przypisanie („właściciel `builder`”), które błędnie powoływałoo się na `docs/architecture/agent-nexus.md` | odwracalna | nie |
| Decyzja 14 | Nazwy narzędzi agenta (`site_*`, `site_kit_catalog`, `app_templates`) zostają | ciągłość trybu `strona` i zachowania modelu | odwracalna | nie |
| Decyzja 15 | Adres strony pozostaje globalnie unikalny (48 znaków, ten sam wzorzec) | adres jest subdomeną hostingu; zgodność z istniejącymi `/s/<adres>/` | — | nie |
| Decyzja 16 | Wartości limitów domen, instancji i retencji po utracie Premium — NIEZNANE, do `r14`/`r13` | cennik i retencja należą do `docs/adr/0014-pricing-and-funnel.md` i `docs/adr/0013-security-and-gdpr.md` | — | nie |
| Decyzja 17 | (zmienione 2026-10-04 według rozstrzygnięć wiążących „Nazwy zdarzeń”, „Usunięcie konta” i „Eksport danych”) Zdarzenia odbierane według `docs/architecture/overview.md`, rozdział „Zdarzenia”: `billing.entitlements.changed` (zmiana planu i utrata Premium), `identity.account.deleted` i `identity.account.export_requested` z szyny (grupa `builder.events`), `workspace.*`, `agent.task.*` | spójność z `docs/architecture/overview.md` 9.4, `docs/architecture/workspace.md`, `docs/architecture/agent-nexus.md`; `billing.subscription.changed` nie niesie stanu uprawnień | odwracalna | nie |
| Decyzja 18 | Bloby adresowane treścią w obrębie konta (`blobs` z PK `(user_id, sha256)`, katalog na konto) zamiast magazynu wspólnego | brak kanału bocznego „plik istnieje u innego konta”, proste i weryfikowalne usuwanie konta (katalog na konto), RLS na `blobs` | odwracalna (migracja danych) | nie |
| Decyzja 19 | Funkcja podawania plików w piaskownicy CSP (`SITE_CSP`, `_site_response`, `_not_found`) jako moduł `static_sandbox` pakietu `nexus-security` w `nexus-platform`, nie pakiet `nexus-builder` (odpowiedź na sprawę otwartą `docs/architecture/workspace.md`) | Workspace nie zależy w czasie działania od wydań Buildera; jedna implementacja nagłówków dla dwóch składników | odwracalna | nie |
| Decyzja 20 | Dostęp do zasobów Builder z przestrzeni przez `workspace_links` zasilane zdarzeniami `workspace.resource.*` i rolę z `GET /api/workspace/v1/internal/access`; kolumna `sites.workspace_id` usunięta | zasób może być dołączony do wielu przestrzeni (`docs/architecture/workspace.md`: UNIQUE na parę przestrzeń–zasób); jedno źródło prawdy o członkostwie w `docs/architecture/workspace.md` | odwracalna | nie |
| Decyzja 21 | Builder ma trzy procesy własne (API, hosting, worker) z `/health/live`, `/health/ready` i osobnymi portami metryk (9411, 9414, 9413); instancje bez celów Prometheus, stan zbiorczy z procesu roboczego | hosting ma ruch publiczny i inne SLO niż API; zadania cykliczne nie są programami serwera; liczność instancji nieograniczona (zakaz etykiet o dużej liczności `docs/adr/0012-observability.md`) | odwracalna | tak — wobec `docs/adr/0012-observability.md`, rozdział „Rejestr składników, procesów, typów i portów metryk” (typ „API”, brak workera); zgłoszone w rozdziale „Wpis Buildera w rejestrze obserwowalności” |
| Decyzja 22 | Zrzut bazy instancji w eksporcie RODO tylko na żądanie użytkownika w procedurze eksportu (polecenie pomocnika `export`), nigdy jako kopia zapasowa; włączenie do eksportu art. 20 — do decyzji `r13` | dane biznesowe instancji należą do klienta (administratora), Danaco przetwarza je (czynność przetwarzania „strony użytkownika”); zasada właściciela zakazuje kopii z własnej inicjatywy — eksport jest działaniem zleconym przez użytkownika | odwracalna | nie |
| Decyzja 23 | Jednostki systemd z prefiksem `danaco-`: `danaco-nexus-builder`, `danaco-nexus-builder-hosting`, `danaco-nexus-builder-worker`, szablon `danaco-nexus-builder-instance@`; pomocnik `danaco-builder-instancja` bez zmian | zasady serwera (jednostki z prefiksem `danaco-`), `docs/adr/0012-observability.md` R5 i wzorzec `danaco-nexus-<repo>-<proces>`; warunek jednostki kontroli i `OnFailure=` z `docs/adr/0012-observability.md` | odwracalna (zmiana nazw przed pierwszym wydaniem) | nie |
| Decyzja 24 | (zmienione 2026-10-04 według rozstrzygnięcia wiążącego „Usunięcie konta”) Jedynym wyzwalaczem usunięcia danych konta w Builder jest zdarzenie `identity.account.deleted` (konsument w grupie `builder.events`); potwierdzeniem jest `POST /api/identity/v1/internal/deletions/{sub}/receipts/builder` | jeden koordynator (`nexus-identity`), jedna nazwa sygnału usunięcia (`docs/architecture/overview.md` 9.4) | odwracalna | nie |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

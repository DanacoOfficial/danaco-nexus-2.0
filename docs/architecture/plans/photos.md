<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Plan wykonawczy — Nexus Photos (`photos`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/plans/photos.md` (para: `docs/architecture/photos.md`) |
| Składnik | `photos` — Nexus Photos, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-photos/kod` (repozytorium wewnętrzne aplikacji `nexus-photos`; w `repozytorium danaco-nexus-2.0` jako `nexus-photos/` przez git subtree) |
| Pozycja w tabeli składników | `n = 10` (rozdział „Identyfikatory składników” w `docs/architecture/overview.md`); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” w `docs/architecture/photos.md` |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne i oznaczenia

Plan stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”) oraz kontrakt aplikacji Free i transport zdarzeń z `docs/adr/0004-shared-data-and-sync.md`; wartości składnika podaje rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” w `docs/architecture/photos.md`. Kroki mają identyfikatory od kroku „Repozytorium nexus-photos z szablonu, kontrola jakości i szkielet usługi” do kroku „Budowa główna” (w tabeli kroków zachowane jako klucze); zależności od innych planów zapisano identyfikatorami ich kroków, kroki rozwiązań przekrojowych — od kroku „Schematy” i kroku „Schemat deklaracji premium-extensions.schema.json” do kroku „Schemat notifications” (rozdział „Oznaczenia kroków planów” w `docs/architecture/overview.md`).

## 1. Kroki

| Nr | Krok | Wynik | Kryterium ukończenia (maszynowe) | Zależność | Nakład (osobodni) |
|---|---|---|---|---|---|
| `photos.01` | Repozytorium `nexus-photos` z szablonu, kontrola jakości i szkielet usługi `docs/adr/0004-shared-data-and-sync.md`, rozdział „Wymagania dla usług Premium jako dostawców działań” | szkielet `service/`, `web/`, `extensions/premium.json`, baza `nexus_photos` z migracją początkową, `event_outbox`, `processed_events`, `GET /health/live`, `GET /health/ready` na porcie 9300 (rozstrzygnięcie „Kontrola stanu i metryki”), błędy z katalogu `problemy.json` | `nexus-wydania repozytorium sprawdz` → 0; kontrola jakości zielona; `alembic upgrade head` i `downgrade base` bez błędów; `conformance/service` zielony; `ready` = 503 po zatrzymaniu bazy; `rg -n "healthz|readyz" service/src` → 0 | kroki „Szkielet repozytorium”, „doctor/”, „Miejsca dla aplikacji Free i usług Premium (19 składników), wyłącznie własne instancje Nexusa 2.0”, „Pakiety klienckie nexus-identity-client”, „events-python”, „Zestaw zgodności conformance/service szkieletu usługi”, „Wpięcie kontraktu w szablon repozytorium” | 3 |
| `photos.02` | Folder zdjęć i dostęp do Cloud | konsument `cloud.account.provisioned` zakłada `/Zdjęcia`; `cloud_client.py` (trasy usługowe, klient `nexus-photos-service`) | test integracyjny na przedsionku: nowe konto → folder `/Zdjęcia` w Cloud ≤ 30 s; odczyt oryginału trasą usługową 200, cudzy `sub` → 404, plik spoza źródeł → 404 | kroki „Zakładanie kont i tabela cloud_accounts”, „Trasy usługowe dla aplikacji”, „Rejestr klientów i serwerów zasobów w bazie” | 2,5 |
| `photos.03` | Indeksowanie i EXIF | `indexing/` (grupa `photos.ingest`, metadane, pełna reindeksacja) | zestaw wzorcowy (JPEG z EXIF i GPS, HEIC z iPhone'a, PNG bez EXIF, MP4, MOV, JPEG z błędnym EXIF): oczekiwane `taken_at`, wymiary, orientacja, `has_location`; przeniesienie pliku w Cloud → `cloud_path` zaktualizowany; usunięcie → `deleted_at`; usunięcie folderu źródłowego → wszystkie zdjęcia oznaczone; reindeksacja 5000 zdjęć < 10 min | kroki „Folder zdjęć i dostęp do Cloud”, „Most Nextclouda i zdarzenia cloud.*” | 6 |
| `photos.04` | Nazwa miejsca offline | `geo_places`, `indexing/places.py`, ładowanie GeoNames z sumą | 20 współrzędnych wzorcowych → oczekiwana miejscowość (100%); punkt na morzu > 50 km od lądu → `place_name` NULL; czas wyszukania p95 < 5 ms | krok „Indeksowanie i EXIF” | 1,5 |
| `photos.05` | Miniatury i podglądy | `renditions/` (libvips, ramka filmu), magazyn poza Cloud, sprzątanie sierot | `thumb` ≤ 40 KB i `preview` ≤ 400 KB dla zestawu; brak metadanych EXIF w wyniku; plik 30000×30000 odrzucony; p95 generowania `thumb` < 300 ms dla JPEG 12 Mpx; usunięcie oryginału → brak plików miniatur ≤ 60 s | krok „Indeksowanie i EXIF” | 4 |
| `photos.06` | API osi czasu, zdjęć, ulubionych, albumów | `api/timeline.py`, `photos.py`, `albums.py`, OpenAPI, `@nexus/photos-api-client` | testy kontraktowe; izolacja kont (cudze identyfikatory → 404); kursor stabilny przy dopisywaniu zdjęć; strefa czasowa z preferencji Nexus Home | kroki „Indeksowanie i EXIF”, „Profil” | 6 |
| `photos.07` | Udostępnianie z usuwaniem lokalizacji | `sharing/`, `api/shares.py`, `api/public.py` | test zestawu wzorcowego: żadna odpowiedź publiczna nie zawiera znaczników lokalizacji (Pillow, `ffprobe`) ani pól `place_*`; hasło Argon2id; 11. błędna próba → 429; link po terminie → 404; wpisy `audit_log` | kroki „Miniatury i podglądy”, „API osi czasu, zdjęć, ulubionych, albumów” | 5 |
| `photos.08` | Przesyłanie z telefonu (API i PWA) | `api/uploads.py`, `upload_intents`, przesyłanie wielu plików w `web/`, odczyt `GET /api/cloud/v1/quota` przed paczką; wymagania przesyłania z telefonu (rozdział „Bezpieczeństwo, prywatność i limity Free” w `docs/architecture/photos.md`) przekazane do rozstrzygnięcia „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” (`docs/adr/0009-mobile-and-desktop-clients.md`) | E2E: 30 plików z przeglądarki w trybie emulacji telefonu, przerwanie sieci w połowie i wznowienie → 30 zdjęć w osi czasu, brak duplikatów po ponownym wysłaniu; brak miejsca → 429 `limit-planu` (schemat `docs/adr/0004-shared-data-and-sync.md`, rozdział „Egzekwowanie”) przekazany bez zmian i wstrzymanie kolejki; `available_bytes` mniejsze niż paczka → komunikat przed wysłaniem; `photos.upload.completed` po paczce | kroki „API osi czasu, zdjęć, ulubionych, albumów”, „Składowa cloud licznika”, „Kwota dynamiczna Nextclouda”, „Przesyłanie wznawialne” | 4 |
| `photos.09` | Interfejs webowy Photos | oś czasu z wirtualizacją, przeglądarka zdjęć, albumy, udostępnianie, przesyłanie, strona publiczna; stany ładowania, pusty, błędu, braku miejsca; rejestracja w powłoce | `vitest` zielone; Playwright: przegląd osi czasu, album, link; axe-core bez naruszeń WCAG 2.2 AA; 10 000 zdjęć w osi czasu przewijane bez spadku poniżej 50 kl./s (pomiar Playwright `performance`) | kroki od „API osi czasu, zdjęć, ulubionych, albumów” do „Przesyłanie z telefonu (API i PWA)”, „@nexus/design-styles + @nexus/design-react”, „@nexus/design-shell”, „Rejestr, stan aplikacji i panel startowy” | 10 |
| `photos.10` | Zdarzenia `photos.*` i dokumenty Search | `event_outbox`, typy w rejestrze `docs/adr/0004-shared-data-and-sync.md` (PR do `nexus-platform`), `search-documents` (rozdział „Dokumenty dla indeksu Search” w `docs/architecture/photos.md`) | `nexus-contract check-events` → 0; walidacja koperty (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Koperta (wiążąca)”, `source` = `nexus-photos/worker`) i `data` schematami (brak pól z `forbidden-fields.json`, brak `path`, `place_*`); `photos.photo.created` ≤ 10 s od `cloud.file.created`; `photos.share.deleted` przy odwołaniu i wygaśnięciu linku; testy `packages/search-contract` zielone; `used_by_source.photos` w `GET /api/cloud/v1/quota` zgodne z sumą `photos.size_bytes` folderu `/Zdjęcia` ± 1% (kontrola spójności, bez raportu Photos) | kroki „Indeksowanie i EXIF”, „Rejestr typów”, „nexus-contract check-events w kontroli jakości nadawcy i konsumenta”, „Pakiet kontraktu dla aplikacji”, „Składowa cloud licznika” | 2,5 |
| `photos.11` | Punkty rozszerzeń Premium | `extensions/premium.json` (rozdział „Punkty rozszerzeń Premium” w `docs/architecture/photos.md`), sloty `@nexus/design-shell`, `POST /api/photos/v1/premium-extension-events` | `nexus-contract check-extensions --manifest` → 0; `free-no-ai` zielone; `premium-free-guard.spec.ts` zielony (`teaser` → `{home}/premium?from=<extension_id>`, `hidden` bez węzła DOM); strażnik wyjścia — 0 naruszeń; kontrola jakości „brak rozpoznawania treści” (rozdział „Punkty rozszerzeń Premium” w `docs/architecture/photos.md`) zielona; zdarzenia `photos.premium_extension.*` zgodne z rejestrem | kroki „Interfejs webowy Photos”, od „Schemat deklaracji premium-extensions.schema.json” do „Strażnik wyjścia HTTP”, „API 2.6 + fragment openapi/openapi.json”, „@nexus/design-shell” | 1,5 |
| `photos.12` | Cykl życia konta: konsument usunięcia i część eksportu (rozstrzygnięcia „Usunięcie konta” i „Eksport danych”) | `lifecycle/`, grupa `photos.events` (`identity.account.deleted`, `identity.account.export_requested`), `deletion_runs`, `export_runs` | zestawy `conformance/account-deletion` i `account-export` zielone: koperta `identity.account.deleted` → potwierdzenie `receipts` ≤ 15 min; brak wierszy i katalogu `renditions/<user_id>`; konto nieznane → potwierdzenie `deleted`, powtórzenie → bez drugiego skutku; token usuniętego `sub` → 401 `konto-nieaktywne`; `albums.json` z odwołaniami do ścieżek części `cloud/`, `Repr-Digest` zgodny, część pusta (ZIP z `README.txt`) dla konta bez albumów | kroki „API osi czasu, zdjęć, ulubionych, albumów”, „Usunięcie”, „Eksport”, „Procedura usunięcia konta” | 2 |
| `photos.13` | E2E i wydajność na przedsionku repozytorium | pełny zestaw Playwright, test obciążenia indeksowania | E2E zielone; 10 000 zdjęć zindeksowanych < 20 min na przedsionku; p95 `GET /timeline` < 250 ms | kroki od „Interfejs webowy Photos” do „Cykl życia konta” | 3,5 |
| `photos.14` | Wydanie: przedsionek repozytorium → produkcja wewnętrzna | artefakt w rejestrze, dane do runbooka dla `docs/adr/0015-support-and-operations.md` | kontrole z rozdziału „Wydanie: przedsionek repozytorium → produkcja wewnętrzna → budowa główna → produkcja publiczna” (etapy od „Kontrola jakości (gałąź kroku przed scaleniem do main)” do „Produkcja wewnętrzna”) zielone | kroki „E2E i wydajność na przedsionku repozytorium”, „Wydanie” w `docs/architecture/plans/cloud.md`, „Przedsionek repozytorium”, „Promocja do produkcji wewnętrznej” | 1,5 |
| `photos.15` | Budowa główna: przedsionek ekosystemu → produkcja publiczna | wpis `photos` w `components.lock.json` przypięty razem z wersją `cloud` spełniającą kontrakt | kontrole z rozdziału „Wydanie: przedsionek repozytorium → produkcja wewnętrzna → budowa główna → produkcja publiczna” (etapy od „Budowa główna” do „Produkcja publiczna”) zielone; próba cofnięcia składnika `photos` zielona | kroki „Wydanie”, „Budowa główna” w `docs/architecture/plans/cloud.md`, „Budowa główna”, „Przedsionek ekosystemu test.danaco-nexus.pl”, „Promocja publiczna i cofnięcie” | 1,5 |

## 2. Suma nakładu

| Zakres | Osobodni |
|---|---|
| kroki od „Repozytorium nexus-photos z szablonu, kontrola jakości i szkielet usługi” do „Budowa główna” | **54,5** |

Pozycje powyżej 10 osobodni: brak. Krok „Interfejs webowy Photos” (10 osobodni): pełny interfejs od nowa z wirtualizowaną osią czasu, przeglądarką zdjęć i filmów, albumami, udostępnianiem, stroną publiczną i przesyłaniem, wraz z testami dostępności i wydajności.

## 3. Wymagania migracyjne (poza planem 2.0)

> Migracja danych z Nexusa 1.0 jest poza planem budowy Nexusa 2.0 (decyzja właściciela 07.10.2026; ewentualnie osobny projekt). Rozdział zostaje wyłącznie jako materiał informacyjny i nie jest zależnością żadnego kroku.

| Nr | Co | Skąd | Dokąd | Kolejność / warunek |
|---|---|---|---|---|
| P1 | Zdjęcia klientów | brak istniejącej galerii; zdjęcia mogą leżeć w Cloud klientów (stan 2026-10-03: brak plików klientów w Nextcloud) | indeks `nexus-photos` | po M1–M4 (Cloud) w oknie przełączenia migracji: chmura, AI, strony, witryna (`migracja.20`): `POST /reindex` dla każdego konta z folderem `/Zdjęcia` |
| P2 | Folder `Photos` konta `admin` (pliki przykładowe Nextcloud) | `uzytkownicy/chmura/admin/files/Photos` | usunięcie albo przeniesienie do `/Zdjęcia` właściciela — decyzja właściciela | razem z M2 |
| P3 | Albumy Nextcloud Photos (`oc_photos_albums`) | baza Nextcloud | albumy `nexus_photos` | tylko jeśli istnieją przed wyłączeniem aplikacji `photos` (kontrola: `SELECT count(*) FROM oc_photos_albums` = 0, inaczej import nazw i pozycji przez DAV `photos/<uid>/albums`) |
| P4 | Zdjęcia z modułu „Pliki” i rozmów Nexus AI | `uzytkownicy/pliki` | pliki rozmów trafiają do folderu `Nexus AI/` w Cloud (`docs/architecture/plans/cloud.md` M8), nie do folderu zdjęć | bez osobnego kroku — Photos indeksuje wyłącznie foldery źródłowe (domyślnie `/Zdjęcia`) |

## 4. Ryzyka i blokady zewnętrzne

| Ryzyko / blokada | Wpływ | Przeciwdziałanie |
|---|---|---|
| Personal Standard (100 MB) to kilkadziesiąt zdjęć z telefonu (HEIC 2–4 MB, JPEG 3–8 MB); Free bez miejsca | szybkie zapełnienie miejsca | kopia automatyczna z aparatu domyślnie wyłączona w Free (wymaganie „ustawienia użytkownika” z rozdziału „Bezpieczeństwo, prywatność i limity Free” w `docs/architecture/photos.md`); komunikat zajętości przed włączeniem; tryb „tylko wybrane”; bez obietnicy „więcej miejsca w Premium” (decyzja „Komunikat przy pełnej przestrzeni” w `docs/architecture/cloud.md`) |
| Opóźnienia zdarzeń `cloud.*` (webhooki Nextcloud realizowane przez zadania w tle) | zdjęcie pojawia się w osi czasu z opóźnieniem | przesyłanie przez Photos indeksuje natychmiast (`complete`); dla zapisów WebDAV — tryb dostarczania webhooków sprawdzany w kroku „Most Nextclouda i zdarzenia cloud.*”; przy opóźnieniu > 60 s uzgodnienie przyrostowe co 5 min |
| Kodeki filmów z telefonu (HEVC) nieodtwarzane w części przeglądarek | brak odtwarzania w webie | w Free odtwarzanie oryginału, gdy przeglądarka obsługuje; w innym wypadku ramka podglądu i pobranie; transkodowanie poza Free |
| Pakiety Pythona `pyvips`, `pillow-heif`, `piexif` | zależność od PyPI | zależności w `.venv` repozytorium z blokadą `uv.lock`; biblioteki systemowe libvips/libheif już są; brak nowych pakietów systemowych (straż pakietów) |
| Dane GeoNames (zasób zewnętrzny, licencja CC BY 4.0) | brak nazw miejsc przy niedostępności pobrania | plik przypięty sumą SHA-256 w artefakcie; wzmianka o źródle w interfejsie; bez pliku — `place_name` NULL, reszta działa |
| Rozbieżność nazw zdarzeń z `docs/architecture/search.md` i `docs/adr/0004-shared-data-and-sync.md` | indeksator nie odczyta zdarzeń Photos | nazwy z rozdziału „Zdarzenia” w `docs/architecture/photos.md` w rejestrze `docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”, przed krokiem „Zdarzenia photos.* i dokumenty Search”; kontrola jakości `check-events` blokuje niezgodność |
| Sklepy aplikacji (Google Play, App Store) i podpisywanie | kopia z aparatu w aplikacji natywnej zależy od rozstrzygnięcia „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” | wydanie PWA niezależne od sklepów (krok „Przesyłanie z telefonu (API i PWA)”) |

## 5. Wydanie: przedsionek repozytorium → produkcja wewnętrzna → budowa główna → produkcja publiczna

| Etap | Kontrola przejścia |
|---|---|
| 1. Kontrola jakości (gałąź kroku przed scaleniem do `main`) | profil `python` + `web` + `free`: lint, typy, testy jednostkowe i kontraktowe, zestaw wzorcowy EXIF i usuwania lokalizacji, gitleaks, osv-scanner, `check-events`, `check-extensions`, `free-no-ai`, „brak rozpoznawania treści”, `conformance/*`, testy `search-contract` |
| 2. Budowa artefaktu | `<RRRRMMDD>-<GGMMSS>-<commit>`, niezmienny, podpisany; `meta/openapi.json`, `meta/premium-extensions.json`, plik GeoNames z sumą |
| 3. Przedsionek repozytorium (`photos.przedsionek.danaco-nexus.pl`, porty 9305–9306) | wymaga przedsionka `nexus-cloud` w wersji spełniającej kontrakt `@nexus/cloud-api-client`; `/health/ready?rodzaj=lekka` = 200 (test dymny potoku); test dymny z logowaniem OIDC; E2E zielone; test usuwania lokalizacji na żywych linkach; reindeksacja konta testowego; obserwacja 30 min |
| 4. Produkcja wewnętrzna | `nexus-wydania promuj` → kanał `wewnetrzna`; migracje Alembic wyłącznie `expand`; PR `ekosystem aktualizuj` do `nexus-home` |
| 5. Budowa główna | wersja `photos` przypięta w `components.lock.json` razem z wersją `cloud` spełniającą kontrakt (kontrola `oasdiff` klienta Cloud używanego przez Photos) |
| 6. Przedsionek ekosystemu (`photos.test.danaco-nexus.pl`, porty 9307–9308) | testy dymne swoiste Photos: przesłanie zdjęcia przez powłokę → widoczne w osi czasu ≤ 10 s; link publiczny bez lokalizacji; rozbicie `used_by_source.photos` w `GET /api/cloud/v1/quota` wzrosło o rozmiar zdjęcia; wyszukanie zdjęcia po nazwie miejsca w Nexus Search; obserwacja 30 min |
| 7. Produkcja publiczna | `ekosystem promuj`; migracje `contract` po oknie cofnięcia; test dymny produkcji; cofnięcie `ekosystem cofnij --skladnik photos` (miniatury zgodne wstecz — format WebP i ścieżki bez zmian) |

## 6. Kroki innych składników i kroki, na które czekają inni

### 6.1 Kroki innych składników używane w tym pliku

| Odwołanie | Plan źródłowy | Wynik kroku |
|---|---|---|
| kroki „Szkielet repozytorium”, od „Przedsionek repozytorium” do „Promocja publiczna i cofnięcie” | `docs/architecture/plans/platform.md`, część „Potok repozytoriów i wydań, budowa główna” | szablon repozytorium i kontrola jakości; przedsionek repozytorium; promocja do produkcji wewnętrznej; budowa główna; przedsionek ekosystemu; promocja publiczna |
| kroki „doctor/”, „Miejsca dla aplikacji Free i usług Premium (19 składników), wyłącznie własne instancje Nexusa 2.0” | `docs/architecture/plans/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora” | `doctor` i kontrakt gotowości; miejsca aplikacji Free (konta, bazy, jednostki) |
| kroki „Rejestr klientów i serwerów zasobów w bazie”, „Pakiety klienckie nexus-identity-client”, „Procedura usunięcia konta” | `docs/architecture/plans/identity.md` | rejestr klientów i `client_credentials`; pakiety klienckie JWKS; procedura usuwania i eksportu |
| kroki „Profil”, „Rejestr, stan aplikacji i panel startowy” | `docs/architecture/plans/home.md` | profil i preferencje; rejestr aplikacji i panel startowy |
| kroki „@nexus/design-styles + @nexus/design-react”, „@nexus/design-shell” | `docs/architecture/plans/design.md` | `@nexus/design-react`; `@nexus/design-shell` |
| krok „API 2.6 + fragment openapi/openapi.json” | `docs/architecture/plans/billing.md`, część „Model uprawnień Free/Premium” | API uprawnień |
| kroki „Zakładanie kont i tabela cloud_accounts”, „Składowa cloud licznika”, „Kwota dynamiczna Nextclouda”, „Przesyłanie wznawialne”, „Trasy usługowe dla aplikacji”, „Most Nextclouda i zdarzenia cloud.*”, „Wydanie”, „Budowa główna” | `docs/architecture/plans/cloud.md` | konta Nextcloud; składowa licznika i `GET /quota`; kwota dynamiczna; przesyłanie wznawialne; trasy usługowe; zdarzenia `cloud.*`; wydania Cloud |
| kroki „Rejestr typów”, „events-python”, „nexus-contract check-events w kontroli jakości nadawcy i konsumenta”, „Usunięcie”, „Eksport” | `docs/adr/0004-shared-data-and-sync.md`, rozdział „Kroki wdrożenia” | rejestr typów; biblioteka szyny Python; `check-events`; zestawy usuwania i eksportu |
| kroki od „Schemat deklaracji premium-extensions.schema.json” do „Strażnik wyjścia HTTP”, „Zestaw zgodności conformance/service szkieletu usługi”, „Wpięcie kontraktu w szablon repozytorium” | `docs/adr/0004-shared-data-and-sync.md`, rozdział „Kontrakt aplikacji Free” | deklaracja i slot; `check-extensions`; generator E2E; strażnik wyjścia; `conformance/service`; szablon wpięcia kontraktu |
| `search.08` | `docs/architecture/plans/search.md` | pakiet `search-contract` |

### 6.2 Kroki Nexus Photos, na które czekają inni

| Wynik | Krok | Kto czeka |
|---|---|---|
| API przesyłania z telefonu (wymagania przesyłania z telefonu) | krok „Przesyłanie z telefonu (API i PWA)” | `r09.02`, `r09.03` |
| zdarzenia `photos.*` i `search-documents` Photos | krok „Zdarzenia photos.* i dokumenty Search” | kroki „Odwzorowania sześciu źródeł”, „Pełny katalog źródeł” |
| punkty rozszerzeń Photos | krok „Punkty rozszerzeń Premium” | `docs/adr/0014-pricing-and-funnel.md` (katalog lejka), usługi Premium (dostawcy działań) |
| produkcja wewnętrzna `nexus-photos` | krok „Wydanie” | `migracja.20` |

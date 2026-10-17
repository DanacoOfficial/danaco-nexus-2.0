# Plan wykonawczy — Nexus Photos (`photos`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy okien O1–O3, kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `plan-wykonawczy-photos.md` (para: `architektura-photos.md`) |
| Składnik | `photos` — Nexus Photos, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-photos/kod` (repozytorium wewnętrzne aplikacji `nexus-photos`; w `DanacoGroup/danaco-nexus-2.0` jako `nexus-photos/` przez git subtree) |
| Pozycja w tabeli składników | `n = 10` (`architektura-nexus.md` rozdz. 0.3); wartości — `architektura-photos.md` rozdz. 0 |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne i oznaczenia

Plan stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A) oraz kontrakt aplikacji Free i transport zdarzeń z `solutions/04-r04.md`; wartości składnika podaje `architektura-photos.md` rozdz. 0. Kroki mają identyfikatory `photos.01` …; zależności od innych planów zapisano identyfikatorami ich kroków, kroki rozwiązań przekrojowych — `r04.R01`, `r04.K01`, `r07.01` … (`architektura-nexus.md` rozdz. 0.5).

## 1. Kroki

| Nr | Krok | Wynik | Kryterium ukończenia (maszynowe) | Zależność | Nakład (osobodni) |
|---|---|---|---|---|---|
| `photos.01` | Repozytorium `nexus-photos` z szablonu, kontrola jakości i szkielet usługi `solutions/04-r04.md` rozdz. 15.3 | szkielet `service/`, `web/`, `extensions/premium.json`, baza `nexus_photos` z migracją początkową, `event_outbox`, `processed_events`, `GET /health/live`, `GET /health/ready` na porcie 9300 (rozstrzygnięcie 10), błędy z katalogu `problemy.json` | `nexus-wydania repozytorium sprawdz` → 0; kontrola jakości zielona; `alembic upgrade head` i `downgrade base` bez błędów; `conformance/service` zielony; `ready` = 503 po zatrzymaniu bazy; `rg -n "healthz|readyz" service/src` → 0 | `platforma.W06`, `platforma.E17`, `platforma.E24`, `tozsamosc.07`, `r04.R04`, `r04.K07`, `r04.K08` | 3 |
| `photos.02` | Folder zdjęć i dostęp do Cloud | konsument `cloud.account.provisioned` zakłada `/Zdjęcia`; `cloud_client.py` (trasy usługowe, klient `nexus-photos-service`) | test integracyjny na przedsionku: nowe konto → folder `/Zdjęcia` w Cloud ≤ 30 s; odczyt oryginału trasą usługową 200, cudzy `sub` → 404, plik spoza źródeł → 404 | `cloud.05`, `cloud.12`, `tozsamosc.05` | 2,5 |
| `photos.03` | Indeksowanie i EXIF | `indexing/` (grupa `photos.ingest`, metadane, pełna reindeksacja) | zestaw wzorcowy (JPEG z EXIF i GPS, HEIC z iPhone'a, PNG bez EXIF, MP4, MOV, JPEG z błędnym EXIF): oczekiwane `taken_at`, wymiary, orientacja, `has_location`; przeniesienie pliku w Cloud → `cloud_path` zaktualizowany; usunięcie → `deleted_at`; usunięcie folderu źródłowego → wszystkie zdjęcia oznaczone; reindeksacja 5000 zdjęć < 10 min | `photos.02`, `cloud.13` | 6 |
| `photos.04` | Nazwa miejsca offline | `geo_places`, `indexing/places.py`, ładowanie GeoNames z sumą | 20 współrzędnych wzorcowych → oczekiwana miejscowość (100%); punkt na morzu > 50 km od lądu → `place_name` NULL; czas wyszukania p95 < 5 ms | `photos.03` | 1,5 |
| `photos.05` | Miniatury i podglądy | `renditions/` (libvips, ramka filmu), magazyn poza Cloud, sprzątanie sierot | `thumb` ≤ 40 KB i `preview` ≤ 400 KB dla zestawu; brak metadanych EXIF w wyniku; plik 30000×30000 odrzucony; p95 generowania `thumb` < 300 ms dla JPEG 12 Mpx; usunięcie oryginału → brak plików miniatur ≤ 60 s | `photos.03` | 4 |
| `photos.06` | API osi czasu, zdjęć, ulubionych, albumów | `api/timeline.py`, `photos.py`, `albums.py`, OpenAPI, `@nexus/photos-api-client` | testy kontraktowe; izolacja kont (cudze identyfikatory → 404); kursor stabilny przy dopisywaniu zdjęć; strefa czasowa z preferencji Nexus Home | `photos.03`, `home.04` | 6 |
| `photos.07` | Udostępnianie z usuwaniem lokalizacji | `sharing/`, `api/shares.py`, `api/public.py` | test zestawu wzorcowego: żadna odpowiedź publiczna nie zawiera znaczników lokalizacji (Pillow, `ffprobe`) ani pól `place_*`; hasło Argon2id; 11. błędna próba → 429; link po terminie → 404; wpisy `audit_log` | `photos.05`, `photos.06` | 5 |
| `photos.08` | Przesyłanie z telefonu (API i PWA) | `api/uploads.py`, `upload_intents`, przesyłanie wielu plików w `web/`, odczyt `GET /api/cloud/v1/quota` przed paczką; wymagania T1–T9 przekazane do r09 | E2E: 30 plików z przeglądarki w trybie emulacji telefonu, przerwanie sieci w połowie i wznowienie → 30 zdjęć w osi czasu, brak duplikatów po ponownym wysłaniu; brak miejsca → 429 `limit-planu` (schemat `solutions/04-r04.md` rozdz. 6.3) przekazany bez zmian i wstrzymanie kolejki; `available_bytes` mniejsze niż paczka → komunikat przed wysłaniem; `photos.upload.completed` po paczce | `photos.06`, `cloud.06`, `cloud.07`, `cloud.09` | 4 |
| `photos.09` | Interfejs webowy Photos | oś czasu z wirtualizacją, przeglądarka zdjęć, albumy, udostępnianie, przesyłanie, strona publiczna; stany ładowania, pusty, błędu, braku miejsca; rejestracja w powłoce | `vitest` zielone; Playwright: przegląd osi czasu, album, link; axe-core bez naruszeń WCAG 2.2 AA; 10 000 zdjęć w osi czasu przewijane bez spadku poniżej 50 kl./s (pomiar Playwright `performance`) | `photos.06`–`photos.08`, `design.06`, `design.10`, `home.07` | 10 |
| `photos.10` | Zdarzenia `photos.*` i dokumenty Search | `event_outbox`, typy w rejestrze `solutions/04-r04.md` (PR do `nexus-platform`), `search-documents` (architektura rozdz. 5.4) | `nexus-contract check-events` → 0; walidacja koperty (`solutions/04-r04.md` rozdz. 5.4, `source` = `nexus-photos/worker`) i `data` schematami (brak pól z `forbidden-fields.json`, brak `path`, `place_*`); `photos.photo.created` ≤ 10 s od `cloud.file.created`; `photos.share.deleted` przy odwołaniu i wygaśnięciu linku; testy `packages/search-contract` zielone; `used_by_source.photos` w `GET /api/cloud/v1/quota` zgodne z sumą `photos.size_bytes` folderu `/Zdjęcia` ± 1% (kontrola spójności, bez raportu Photos) | `photos.03`, `r04.R02`, `r04.R06`, `search.08`, `cloud.06` | 2,5 |
| `photos.11` | Punkty rozszerzeń Premium | `extensions/premium.json` (architektura rozdz. 9), sloty `@nexus/design-shell`, `POST /api/photos/v1/premium-extension-events` | `nexus-contract check-extensions --manifest` → 0; `free-no-ai` zielone; `premium-free-guard.spec.ts` zielony (`teaser` → `{home}/premium?from=<extension_id>`, `hidden` bez węzła DOM); strażnik wyjścia — 0 naruszeń; kontrola jakości „brak rozpoznawania treści” (architektura rozdz. 9) zielona; zdarzenia `photos.premium_extension.*` zgodne z rejestrem | `photos.09`, `r04.K01`, `r04.K02`, `r04.K03`, `r04.K04`, `r04.K05`, `platnosci.U04`, `design.10` | 1,5 |
| `photos.12` | Cykl życia konta: konsument usunięcia i część eksportu (rozstrzygnięcia 4 i 5) | `lifecycle/`, grupa `photos.events` (`identity.account.deleted`, `identity.account.export_requested`), `deletion_runs`, `export_runs` | zestawy `conformance/account-deletion` i `account-export` zielone: koperta `identity.account.deleted` → potwierdzenie `receipts` ≤ 15 min; brak wierszy i katalogu `renditions/<user_id>`; konto nieznane → potwierdzenie `deleted`, powtórzenie → bez drugiego skutku; token usuniętego `sub` → 401 `konto-nieaktywne`; `albums.json` z odwołaniami do ścieżek części `cloud/`, `Repr-Digest` zgodny, część pusta (ZIP z `README.txt`) dla konta bez albumów | `photos.06`, `r04.R10`, `r04.R11`, `tozsamosc.16` | 2 |
| `photos.13` | E2E i wydajność na przedsionku repozytorium | pełny zestaw Playwright, test obciążenia indeksowania | E2E zielone; 10 000 zdjęć zindeksowanych < 20 min na przedsionku; p95 `GET /timeline` < 250 ms | `photos.09`–`photos.12` | 3,5 |
| `photos.14` | Wydanie: przedsionek repozytorium → produkcja wewnętrzna | artefakt w rejestrze, dane do runbooka dla `solutions/15-r15.md` | kontrole z rozdz. 5 (etapy 1–4) zielone | `photos.13`, `cloud.20`, `platforma.W08`, `platforma.W09` | 1,5 |
| `photos.15` | Budowa główna: przedsionek ekosystemu → produkcja publiczna | wpis `photos` w `components.lock.json` przypięty razem z wersją `cloud` spełniającą kontrakt | kontrole z rozdz. 5 (etapy 5–7) zielone; próba cofnięcia składnika `photos` zielona | `photos.14`, `cloud.21`, `platforma.W10`, `platforma.W11`, `platforma.W12` | 1,5 |

## 2. Suma nakładu

| Zakres | Osobodni |
|---|---|
| `photos.01`–`photos.15` | **54,5** |

Pozycje powyżej 10 osobodni: brak. `photos.09` (10 osobodni): pełny interfejs od nowa z wirtualizowaną osią czasu, przeglądarką zdjęć i filmów, albumami, udostępnianiem, stroną publiczną i przesyłaniem, wraz z testami dostępności i wydajności.

## 3. Wymagania migracyjne (poza planem 2.0)

> Migracja danych z Nexusa 1.0 jest poza planem budowy Nexusa 2.0 (decyzja właściciela 07.10.2026; ewentualnie osobny projekt). Rozdział zostaje wyłącznie jako materiał informacyjny i nie jest zależnością żadnego kroku.

| Nr | Co | Skąd | Dokąd | Kolejność / warunek |
|---|---|---|---|---|
| P1 | Zdjęcia klientów | brak istniejącej galerii; zdjęcia mogą leżeć w Cloud klientów (stan 2026-10-03: brak plików klientów w Nextcloud) | indeks `nexus-photos` | po M1–M4 (Cloud) w oknie O3 (`migracja.20`): `POST /reindex` dla każdego konta z folderem `/Zdjęcia` |
| P2 | Folder `Photos` konta `admin` (pliki przykładowe Nextcloud) | `uzytkownicy/chmura/admin/files/Photos` | usunięcie albo przeniesienie do `/Zdjęcia` właściciela — decyzja właściciela | razem z M2 |
| P3 | Albumy Nextcloud Photos (`oc_photos_albums`) | baza Nextcloud | albumy `nexus_photos` | tylko jeśli istnieją przed wyłączeniem aplikacji `photos` (kontrola: `SELECT count(*) FROM oc_photos_albums` = 0, inaczej import nazw i pozycji przez DAV `photos/<uid>/albums`) |
| P4 | Zdjęcia z modułu „Pliki” i rozmów Nexus AI | `uzytkownicy/pliki` | pliki rozmów trafiają do folderu `Nexus AI/` w Cloud (`plan-wykonawczy-cloud.md` M8), nie do folderu zdjęć | bez osobnego kroku — Photos indeksuje wyłącznie foldery źródłowe (domyślnie `/Zdjęcia`) |

## 4. Ryzyka i blokady zewnętrzne

| Ryzyko / blokada | Wpływ | Przeciwdziałanie |
|---|---|---|
| Personal Standard (100 MB) to kilkadziesiąt zdjęć z telefonu (HEIC 2–4 MB, JPEG 3–8 MB); Free bez miejsca | szybkie zapełnienie miejsca | kopia automatyczna z aparatu domyślnie wyłączona w Free (T5); komunikat zajętości przed włączeniem; tryb „tylko wybrane”; bez obietnicy „więcej miejsca w Premium” (D-C3) |
| Opóźnienia zdarzeń `cloud.*` (webhooki Nextcloud realizowane przez zadania w tle) | zdjęcie pojawia się w osi czasu z opóźnieniem | przesyłanie przez Photos indeksuje natychmiast (`complete`); dla zapisów WebDAV — tryb dostarczania webhooków sprawdzany w `cloud.13`; przy opóźnieniu > 60 s uzgodnienie przyrostowe co 5 min |
| Kodeki filmów z telefonu (HEVC) nieodtwarzane w części przeglądarek | brak odtwarzania w webie | w Free odtwarzanie oryginału, gdy przeglądarka obsługuje; w innym wypadku ramka podglądu i pobranie; transkodowanie poza Free |
| Pakiety Pythona `pyvips`, `pillow-heif`, `piexif` | zależność od PyPI | zależności w `.venv` repozytorium z blokadą `uv.lock`; biblioteki systemowe libvips/libheif już są; brak nowych pakietów systemowych (straż pakietów) |
| Dane GeoNames (zasób zewnętrzny, licencja CC BY 4.0) | brak nazw miejsc przy niedostępności pobrania | plik przypięty sumą SHA-256 w artefakcie; wzmianka o źródle w interfejsie; bez pliku — `place_name` NULL, reszta działa |
| Rozbieżność nazw zdarzeń z `architektura-search.md` i `solutions/04-r04.md` | indeksator nie odczyta zdarzeń Photos | nazwy z architektury rozdz. 5.3 w rejestrze `solutions/04-r04.md` rozdz. 5.10 przed `photos.10`; kontrola jakości `check-events` blokuje niezgodność |
| Sklepy aplikacji (Google Play, App Store) i podpisywanie | kopia z aparatu w aplikacji natywnej zależy od r09 | wydanie PWA niezależne od sklepów (`photos.08`) |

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
| `platforma.W06`, `platforma.W08`–`platforma.W12` | `plan-wykonawczy-platforma.md` część W | szablon repozytorium i kontrola jakości; przedsionek repozytorium; promocja do produkcji wewnętrznej; budowa główna; przedsionek ekosystemu; promocja publiczna |
| `platforma.E17`, `platforma.E24` | `plan-wykonawczy-platforma.md` część E | `doctor` i kontrakt gotowości; miejsca aplikacji Free (konta, bazy, jednostki) |
| `tozsamosc.05`, `tozsamosc.07`, `tozsamosc.16` | `plan-wykonawczy-tozsamosc.md` | rejestr klientów i `client_credentials`; pakiety klienckie JWKS; procedura usuwania i eksportu |
| `home.04`, `home.07` | `plan-wykonawczy-home.md` | profil i preferencje; rejestr aplikacji i panel startowy |
| `design.06`, `design.10` | `plan-wykonawczy-design.md` | `@nexus/design-react`; `@nexus/design-shell` |
| `platnosci.U04` | `plan-wykonawczy-platnosci.md` część U | API uprawnień |
| `cloud.05`, `cloud.06`, `cloud.07`, `cloud.09`, `cloud.12`, `cloud.13`, `cloud.20`, `cloud.21` | `plan-wykonawczy-cloud.md` | konta Nextcloud; składowa licznika i `GET /quota`; kwota dynamiczna; przesyłanie wznawialne; trasy usługowe; zdarzenia `cloud.*`; wydania Cloud |
| `r04.R02`, `r04.R04`, `r04.R06`, `r04.R10`, `r04.R11` | `solutions/04-r04.md` rozdz. 9 | rejestr typów; biblioteka szyny Python; `check-events`; zestawy usuwania i eksportu |
| `r04.K01`–`r04.K05`, `r04.K07`, `r04.K08` | `solutions/04-r04.md` rozdz. 15 | deklaracja i slot; `check-extensions`; generator E2E; strażnik wyjścia; `conformance/service`; szablon wpięcia kontraktu |
| `search.08` | `plan-wykonawczy-search.md` | pakiet `search-contract` |

### 6.2 Kroki Nexus Photos, na które czekają inni

| Wynik | Krok | Kto czeka |
|---|---|---|
| API przesyłania z telefonu (T1–T9) | `photos.08` | `r09.02`, `r09.03` |
| zdarzenia `photos.*` i `search-documents` Photos | `photos.10` | `search.09`, `r07.09` |
| punkty rozszerzeń Photos | `photos.11` | `solutions/14-r14.md` (katalog lejka), usługi Premium (dostawcy działań) |
| produkcja wewnętrzna `nexus-photos` | `photos.14` | `migracja.20` |

# Plan wykonawczy — Nexus Contacts (`contacts`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy okien O1–O3, kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `plan-wykonawczy-contacts.md` (para: `architektura-contacts.md`) |
| Składnik | `contacts` — Nexus Contacts, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-contacts/kod` (repozytorium wewnętrzne aplikacji `nexus-contacts`; w `DanacoGroup/danaco-nexus-2.0` jako `nexus-contacts/` przez git subtree) |
| Pozycja w tabeli składników | `n = 12` (`architektura-nexus.md` rozdz. 0.3); wartości — `architektura-contacts.md` rozdz. 0 |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne i oznaczenia

Plan stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A) oraz kontrakt aplikacji Free i transport zdarzeń z `solutions/04-r04.md`; wartości składnika podaje `architektura-contacts.md` rozdz. 0. Kroki mają identyfikatory `contacts.01` …; zależności od innych planów zapisano identyfikatorami ich kroków, kroki rozwiązań przekrojowych — `r04.R01`, `r04.K01`, `r07.01` … (`architektura-nexus.md` rozdz. 0.5).

## 1. Kroki

| Nr | Krok | Wynik | Kryterium ukończenia (maszynowe) | Zależność | Nakład (osobodni) |
|---|---|---|---|---|---|
| `contacts.01` | Repozytorium `nexus-contacts` z szablonu, kontrola jakości (profil `node` + `free`, `check-events`, `check-extensions`, `free-no-ai`), ADR K1–K8, OpenAPI, schematy `data` zdarzeń `contacts.*.v1.json` i PR z wpisami do `registry.json` | repozytorium, `openapi/openapi.json`, `contracts/zdarzenia`, `docs/adr` | kontrola jakości zielona przed scaleniem gałęzi kroku; `redocly lint` bez błędów; test negatywny schematów (pole `email` albo `name` w `data` → odrzucone, lista `forbidden-fields.json`); artefakt `<RRRRMMDD>-<GGMMSS>-<commit 8>` w skrzynce przyjęć | `platforma.W06`, `r04.K08`, `r04.R02`, `platforma.E24` | 2 |
| `contacts.02` | Rdzeń API i BFF: tokeny, klucz usługowy Stalwarta `svc-contacts-api` (K4), dwa nasłuchy, `/health/live` i `/health/ready`, leniwe zakładanie książki domyślnej (K8), książki adresowe, kontakty CRUD, zdjęcia z kontrolą przestrzeni przez `@nexus/entitlements`; BFF `apps/web` na `@nexus/bff` | `apps/api`, BFF w `apps/web` | testy integracyjne na Stalwarcie 0.16.24: CRUD pełnej karty (adresy, daty, zdjęcie), `412 warunek-niespelniony` przy nieaktualnym `If-Match`, 404 dla cudzej karty; konto bez adresu e-mail (`architektura-mail.md` D21) → książka domyślna utworzona przy pierwszym żądaniu, dokładnie jedna przy 10 równoległych żądaniach; **429**: atrapa `GET /api/billing/v1/entitlements/{sub}` z `used` = `limit` − 1 KiB → `PUT /contacts/{id}/photo` → 429 `limit-planu` zgodny ze schematem problemu, a `PATCH /contacts/{id}` (tekst) → 200; atrapa niedostępna → zdjęcie przyjęte; zdjęcie z EXIF GPS → zapisane bez EXIF; `/health/ready?rodzaj=lekka` → 503 po zatrzymaniu bazy; logowanie przez BFF `@nexus/bff` (sesja `__Host-`, `/api/contacts/v1/jmap/*` bez sesji → 401); żądanie z tokenem konta A nie zmienia kart konta B mimo wspólnego klucza `svc-contacts-api`; `conformance/service` zielony; pokrycie ≥ 85% | `tozsamosc.05`, `tozsamosc.07`, `mail.03`, `mail.21` (konto bez adresu, trasa `GET …/stalwart-accounts/{sub}`, klucz `svc-contacts-api`), `mail.07`, `mail.08`, `mail.16`, `r04.K07`, `platnosci.U08` (atrapa w testach; miękka), `platforma.E17` | 5,5 |
| `contacts.03` | Grupy | `/groups*` | test: grupa z 3 członkami widoczna w CardDAV jako vCard 4 `KIND:group` z `MEMBER` (`curl REPORT`); usunięcie kontaktu usuwa go z `members` | `contacts.02` | 2 |
| `contacts.04` | Import i eksport vCard/CSV | `/imports`, `/exports.vcf`, `contacts-domain` (CSV Google/Outlook) | zestaw próbek (vCard 3.0 z Apple, vCard 4.0 z Thunderbirda, CSV Google, CSV Outlook): liczba kart przyjętych = oczekiwana; eksport → import daje równoważne karty (porównanie JSON); wstrzyknięcie formuły w CSV neutralizowane; import przy przekroczeniu przestrzeni → karty przyjęte, `photos_skipped_quota` = liczba zdjęć w próbce | `contacts.02` | 4 |
| `contacts.05` | Podpowiedzi adresów: moduł `contacts-events` (indeks kart), `address_suggestions`, `GET /suggestions`, `POST /suggestions/usage` (K5), `suggest-client` | indeks i API | test wydajności: 5000 kart, `GET /suggestions?q=an` p95 < 50 ms (k6 na przedsionku); kontakt dodany przez CardDAV pojawia się w podpowiedziach ≤ 60 s **bez otwartej aplikacji** (klucz `svc-contacts-indexer`); grupa jako pozycja rozwijana; token z `nexus.contacts.read` → 200, bez zakresu → `403 brak-uprawnien`; `POST /suggestions/usage` z 3 adresami → pozycje `recent` na początku wyników dla `q` z ich prefiksem; 101 adresów → 422 `walidacja`; przeszukanie `nexus:events:*` na przedsionku: 0 wpisów z adresami e-mail | `contacts.02`, `r04.R05`, `mail.03` (klucz `svc-contacts-indexer`) | 5,5 |
| `contacts.06` | Aplikacja webowa: lista z literami, wyszukiwanie, karta, edycja, grupy, import/eksport, duplikaty, tryb offline na `@nexus/sync`, powłoka; **panel gotowy do przejęcia z webmaila** (warunek `mail.06`) | `apps/web` | Playwright E2E: 8 scenariuszy (lista, wyszukiwanie, dodanie, edycja, grupa, import, eksport, scalenie) i scenariusz panelu przeniesiony z `nexus-mail/tests/e2e/contacts.spec.ts`; scenariusz offline (`context.setOffline(true)`): edycja karty bez sieci → po powrocie zmiana w Stalwarcie ≤ 10 s; konflikt tej samej właściwości (zmiana przez CardDAV w czasie offline) → wygrywa serwer, łatka lokalna nakładana ponownie (`r04.R12`); axe-core 0 naruszeń AA w obu motywach | `contacts.02`–`contacts.04`, `contacts.07` (tylko widok duplikatów), `design.06`, `design.10`, `mail.16`, `mail.17` (tylko scenariusz offline; miękka), `r04.R12` | 9 |
| `contacts.07` | Duplikaty: wykrywanie i scalanie | `/duplicates*`, reguły w `contacts-domain` | testy jednostkowe reguł (e-mail bez rozróżniania wielkości liter, telefon E.164, imię + organizacja); scalenie 3 kart → 1 karta z sumą adresów, członkostwa grup przeniesione, źródła usunięte — jedno żądanie JMAP (asercja na nagranym żądaniu); para odrzucona nie wraca | `contacts.02`, `contacts.03` | 4 |
| `contacts.08` | Zdarzenia `contacts.*` (outbox, jedyny nadawca — K6) i dokumenty wyszukiwania | moduł `contacts-events`, `outbox-relay`, `/internal/search-documents*` | walidator koperty zielony dla wszystkich typów (`source` = `nexus-contacts/worker` albo `nexus-contacts/api`, `data.object_id` = `<accountId>:<id>`); `check-events` zielony; testy kontraktowe `search-contract` (`architektura-search.md`) zielone; zmiana z CardDAV daje dokładnie jedno zdarzenie ≤ 60 s, a w `nexus:events:mail` 0 wpisów dla kart; test przekrojowy `r04.R07` dla kontaktów zielony; restart `worker` → brak utraty i duplikatów | `contacts.05`, `r04.R05`, `r04.R06`, `r04.R07`, `search.08`, `mail.05` (filtr typów kontaktów w module `events` — `architektura-mail.md` D11) | 2,5 |
| `contacts.09` | Punkty rozszerzeń Premium (architektura rozdz. 10): `extensions/premium.json`, sloty `@nexus/design-shell`, `premium-extension-events` | deklaracja, sloty w 4 punktach | `check-extensions` (warstwa 3) i `free-no-ai` (warstwy 1–2) zielone; `premium-free-guard.spec.ts` na przedsionku: 0 żądań do celów Premium, `teaser` → `{home}/premium?from=<extension_id>`; `POST /premium-extension-events` z `kind: "activated"` → `contacts.premium_extension.activated` w `event_outbox`; warstwa 5 bez naruszeń | `r04.K01`, `r04.K02`, `r04.K03`, `r04.K04`, `r04.K05`, `design.10`, `platnosci.U09` | 2 |
| `contacts.10` | Zgodność CardDAV i integracja z Mail | `tests/interop`, PR do `nexus-mail` (`architektura-mail.md`, `mail.06`) z `suggest-client` | Thunderbird (maszyna `linux`): kontakt i grupa dwukierunkowo; DAVx5 (maszyna `android`): synchronizacja dwukierunkowa; Apple Kontakty: protokół testu ręcznego; w `nexus-mail` test `contacts.spec.ts` „suggests a recipient” zielony na `GET /api/contacts/v1/suggestions`; wysłanie wiadomości w webmailu przedsionka → jedno wywołanie `POST /suggestions/usage` i adresat w `address_suggestions` ze źródłem `recent` | `contacts.05`, `mail.05`, `mail.06` (zmiana webmaila), `mail.12` (publikacja CardDAV) | 4 |
| `contacts.11` | Wydanie: przedsionek repozytorium → produkcja wewnętrzna, runbook (architektura rozdz. 12) | artefakt w rejestrze, aktualizacja wpisu aplikacji w zamku ekosystemu | kontrole z rozdz. 5 (etapy 1–4) zielone; `smoke.login == "ok"`; `nexus-doctor --skladnik contacts` zielony | `platforma.W07`, `platforma.W08`, `platforma.W09`, `platforma.E22` | 2 |
| `contacts.12` | Narzędzie migracji `packages/migration` (CLI `nexus-contacts-migrate contacts-from-nextcloud`) dla skryptu `kalendarze-kontakty` (`migracja.09`) | CLI z trybem `--sprawdz` | na danych syntetycznych próby A (`migracja.16`): liczba vCard i zbiór `UID` źródło = cel; ponowne uruchomienie: 0 nowych kart; odmowa zapisu, gdy kolekcje Nextclouda przyjmują zapis (W-C1) | `contacts.02`, `migracja.01`, `migracja.04` | 1 |
| `contacts.13` | Cykl życia konta (architektura rozdz. 13): konsument `identity.account.deleted` (grupa `contacts.events`), część eksportu `.vcf` | moduł `account-lifecycle` w `api` i `worker` | zestaw `conformance/account-deletion` (`r04.R10`) zielony: potwierdzenie `receipts` ≤ 15 min, 0 wierszy dla `sub` (w tym `recent`), konto nieznane → potwierdzenie `deleted`, powtórzenie → bez drugiego skutku, token usuniętego `sub` → `401 konto-nieaktywne`; `conformance/account-export` (`r04.R11`) zielony: `PUT` → 201, powtórzenie → 200, `Repr-Digest` zgodny, `.vcf` parsowalny `vobject`, liczba kart = liczba w Stalwarcie, konto puste → część pusta (ZIP z `README.txt`) | `contacts.08`, `r04.R10`, `r04.R11`, `tozsamosc.16` | 2 |
| `contacts.14` | Budowa główna i produkcja publiczna (rozdz. 5, etapy 5–7) | wersja `contacts` w `components.lock.json`, przedsionek ekosystemu, produkcja publiczna | `ekosystem sprawdz` zielony (w tym `meta/premium-extensions.json`); testy dymne swoiste przedsionka ekosystemu z rozdz. 5 zielone (podpowiedź i „ostatnio używane” w webmailu, podpowiedź konta w Nexus Chat, CardDAV), obserwacja 30 min; próby dymne produkcji po `ekosystem promuj` zielone; próba `ekosystem cofnij --skladnik contacts` na przedsionku ekosystemu zielona | `contacts.11`, `platforma.W10`, `platforma.W11`, `platforma.W12` | 1,5 |

`contacts.06` i `contacts.07` biegną równolegle: widok duplikatów w `contacts.06` powstaje po zakończeniu `contacts.07`, pozostałe widoki na niego nie czekają.

## 2. Suma nakładu

**47 osobodni** (2 + 5,5 + 2 + 4 + 5,5 + 9 + 4 + 2,5 + 2 + 4 + 2 + 1 + 2 + 1,5).

Calendar z notatkami (80) i Contacts (47) razem: 127 osobodni.

## 3. Wymagania migracyjne (poza planem 2.0)

> Migracja danych z Nexusa 1.0 jest poza planem budowy Nexusa 2.0 (decyzja właściciela 07.10.2026; ewentualnie osobny projekt). Rozdział zostaje wyłącznie jako materiał informacyjny i nie jest zależnością żadnego kroku.

| Dane | Źródło | Cel | Kolejność i warunki |
|---|---|---|---|
| Kontakty skrzynek `@nexus.mail.pl` | produkcyjny Stalwart `nexus-ai/deploy/poczta` (RocksDB `/danaco-nexus/danaco-mail/server/dane/`) | Stalwart z planem Nexus Mail | przenoszone razem z kontem pocztowym przez `mail` (bez osobnego kroku Contacts); po przeniesieniu `worker --rebuild` dla przeniesionych kont |
| Kontakty Nexus AI | brak modułu kontaktów | — | brak migracji |
| Karty CardDAV w Nextcloud (inwentarz migracja z Nexusa 1.0 – poza planem 2.0: `oc_cards` 2, konto techniczne) | Nextcloud `/remote.php/dav/addressbooks/` | Stalwart, książka domyślna konta wskazanego przez właściciela (sprawa W7 migracja z Nexusa 1.0 – poza planem 2.0) | w oknie O2 (`migracja.19`) skryptem `kalendarze-kontakty` (`migracja.09`) wywołującym `nexus-contacts-migrate contacts-from-nextcloud` (`contacts.12`); zapis CardDAV Nextclouda zablokowany od startu O2, odczyt 30 dni, wyłączenie po `migracja.22` — ta sama kolejność co kalendarze (`plan-wykonawczy-calendar.md` rozdz. 3) |
| Kontakty Nexus One (Chromium Sync) | Sync przechowuje autouzupełnianie formularzy, nie kontakty | — | brak migracji; ewentualny import adresów z autouzupełniania — poza zakresem v1 |
| Kontakty Nexus Mail (stos deweloperski) | dane testowe | — | brak migracji |
| Liczba kart do przeniesienia | **NIEZNANE — do ustalenia w (migracja z Nexusa 1.0 – poza planem 2.0)**: zapytanie `ContactCard/query` kontem administracyjnym na produkcyjnym Stalwarcie (liczba kart na konto) przed oknem przełączenia | | |

## 4. Ryzyka i blokady zewnętrzne

| Ryzyko lub blokada | Skutek | Środek |
|---|---|---|
| Grupy Apple (`X-ADDRESSBOOKSERVER-KIND`) a JSContact `kind: group` w Stalwarcie | grupy niewidoczne w Apple Kontakty | test w `contacts.10`; **blokada zewnętrzna**: urządzenie Apple albo macOS w CI dostawcy zewnętrznego |
| Biblioteki `@nexus/bff` (`mail.16`) i `@nexus/sync` (`mail.17`) później niż `contacts.02` i `contacts.06` | opóźnienie BFF i trybu offline | jak w `plan-wykonawczy-calendar.md` rozdz. 4: przypięta wersja `0.x`, scenariusz offline osobnym PR |
| `trustContacts: true` — masowy import obniża skuteczność filtra spamu | spam od adresów z importu przechodzi | opis w pomocy (`solutions/15-r15.md`); czy karty z importu mają podnosić zaufanie nadawcy, rozstrzyga `architektura-mail.md` (wariant: oznaczenie kart z importu własną właściwością JSContact i wyłączenie ich z `trustContacts`, jeżeli Stalwart to umożliwia — **NIEZNANE — do sprawdzenia**) |
| Normalizacja telefonów (biblioteka spoza obecnych zależności) | fałszywe duplikaty | testy reguł; jeżeli biblioteka odpadnie w `contacts.01` — normalizacja ograniczona do cyfr z prefiksem kraju z ustawień konta |
| Rekordy SRV `_carddavs._tcp` | autokonfiguracja klientów | DNS strefy domeny — **zewnętrzne**, prowadzi `mail` |

## 5. Wydanie: przedsionek repozytorium → produkcja wewnętrzna → produkcja publiczna

| Etap | Kontrola przejścia |
|---|---|
| 1. Gałąź kroku przed scaleniem do `main` | kontrola jakości zielona (w tym `check-events`, `check-extensions`, `conformance/*`); `oasdiff breaking` = 0 wobec wersji na kanale `wewnetrzna` (podpowiedzi to kontrakt dla `mail`, `calendar`, `chat`); migracje `expand` tylko dodające (kontrola jakości nr 20, `architektura-platforma.md` część W) |
| 2. Budowa artefaktu | `<RRRRMMDD>-<GGMMSS>-<commit 8>`: `web`, `api`, `worker`, `migrations/`, `contracts/`, `meta/premium-extensions.json`, `meta/openapi.json`, SBOM (`platforma.W07`) |
| 3. Przedsionek repozytorium (`contacts.przedsionek.danaco-nexus.pl`, `…-przedsionek`, baza `nexus_contacts_przedsionek`) | migracje jednostką `-migracje`; `/health/ready?rodzaj=ciezka` = 200; dym z logowaniem; E2E (8 scenariuszy + panel z webmaila) i `premium-free-guard.spec.ts` zielone; test wydajności podpowiedzi p95 < 50 ms; test webmaila „suggests a recipient” na przedsionku zielony; obserwacja 30 min (`platforma.W08`) |
| 4. Produkcja wewnętrzna | `nexus-wydania promuj`: kanał `wewnetrzna`, tag, aktualizacja wpisu aplikacji w zamku ekosystemu z zielonym `ekosystem sprawdz` (`platforma.W09`); cofnięcie — kanał `wewnetrzna-poprzednie` |
| 5. Budowa główna | wersja `contacts` w `components.lock.json`; `provides`: `contacts.api`, `contacts.suggestions` (kontrakt dla `mail`, `calendar`, `chat`), `events.contacts`; `requires`: `mail.jmap`, `identity.oidc`, `contracts.app-free`; testy kontraktowe budowy głównej zielone (`platforma.W10`) |
| 6. Przedsionek ekosystemu (`contacts.test.danaco-nexus.pl`, `…-test`, baza `nexus_contacts_test`) | migracje `expand` przed przełączeniem; dym swoisty: logowanie → `GET /api/contacts/v1/suggestions?q=a` 200; webmail przedsionka podpowiada adresata z kontaktów i po wysłaniu dopisuje go do `recent`; Nexus Chat przedsionka podpowiada konto Nexus; `PROPFIND /.well-known/carddav` → 301/207; obserwacja 30 min (`platforma.W11`) |
| 7. Produkcja publiczna | `ekosystem promuj`; dym produkcji kontem dymnym potoku; migracje `data`/`contract` tylko poza oknem cofnięcia; cofnięcie `ekosystem cofnij` z `rollback_floor` (`platforma.W12`) |

## 6. Kroki innych składników i kroki, na które czekają inni

### 6.1 Kroki innych składników używane w tym pliku

Opis kroków `mail.*`, `search.08`, `r04.*`, `tozsamosc.*`, `platnosci.*`, `design.*`, `platforma.*` i `migracja.*` — `plan-wykonawczy-calendar.md` rozdz. 6.1 (te same kroki). Dodatkowo:

| Odwołanie | Plan | Treść kroku | Do czego potrzebne |
|---|---|---|---|
| `mail.06` | `plan-wykonawczy-mail.md` | webmail na `suggest-client` i `POST /suggestions/usage` | integracja podpowiedzi (`contacts.10`) |
| `chat.10`, `chat.13` | `plan-wykonawczy-chat.md` | podpowiedzi rozmówców w czacie | odbiorca `GET /suggestions?context=chat` |

### 6.2 Kroki Nexus Contacts, na które czekają inni

| Kto czeka | Krok | Co dostarcza krok |
|---|---|---|
| `mail.06` (przejęcie panelu i podpowiedzi) | `contacts.05`, `contacts.06` | `GET /suggestions`, `POST /suggestions/usage`, `suggest-client`; widok „Kontakty” |
| `calendar.08` (uczestnicy wydarzeń) | `contacts.05` | `GET /suggestions?context=calendar` |
| `chat.10`, `chat.13` (podpowiedzi w czacie) | `contacts.05` | `GET /suggestions?context=chat`, zakres `nexus.contacts.read` |
| `search.09` (włączenie źródeł) | `contacts.08` | `search-documents*` i zdarzenia `contacts.*` |
| `r04.R07`, `r04.R12` (testy przekrojowe) | `contacts.08`, `contacts.06` | źródło zdarzeń Stalwarta; konflikty kart |
| `tozsamosc.16` (koordynator usuwania i eksportu) | `contacts.13` | potwierdzenie `receipts/contacts`, część eksportu `contacts` |
| `migracja.09` | `contacts.12` | narzędzie `nexus-contacts-migrate` |
| `agent-nexus.13` (łączniki) | `contacts.02`–`contacts.05` | API REST `nexus-contacts` |

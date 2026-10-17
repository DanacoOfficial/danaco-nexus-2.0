# Plan wykonawczy — Nexus Chat (`chat`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy okien O1–O3, kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `plan-wykonawczy-chat.md` (para: `architektura-chat.md`) |
| Składnik | `chat` — Nexus Chat, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-chat/kod` (repozytorium wewnętrzne aplikacji `nexus-chat`; w `DanacoGroup/danaco-nexus-2.0` jako `nexus-chat/` przez git subtree) |
| Pozycja w tabeli składników | `n = 15` (`architektura-nexus.md` rozdz. 0.3); wartości — `architektura-chat.md` rozdz. 0 |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne i oznaczenia

Plan stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A) oraz kontrakt aplikacji Free i transport zdarzeń z `solutions/04-r04.md`; wartości składnika podaje `architektura-chat.md` rozdz. 0. Kroki mają identyfikatory `chat.01` …; zależności od innych planów zapisano identyfikatorami ich kroków, kroki rozwiązań przekrojowych — `r04.R01`, `r04.K01`, `r07.01` … (`architektura-nexus.md` rozdz. 0.5).

## 1. Kroki

Treść kroków innych składników — rozdz. 6.1.

| Nr | Krok | Wynik | Kryterium ukończenia (maszynowe) | Zależność | Nakład (osobodni) |
|---|---|---|---|---|---|
| `chat.01` | Szkielet repozytorium `nexus-chat` z szablonu | backend FastAPI na szkielecie `nexus-app-contract` (S1–S15), `web/`, `packages/chat-protocol/`, `extensions/premium.json` (pusta deklaracja), kontrola jakości (ruff, mypy `--strict`, pytest, eslint, tsc, vitest, gitleaks, osv-scanner, semgrep, zadanie `free-no-ai`, `nexus-contract check-events`, `check-extensions`) | potok CI na `main` zielony; `nexus-wydania repozytorium sprawdz` → 0; `pytest tests/api/test_health.py` → 200 dla `/health/live`, 503 dla `/health/ready` przy zatrzymanym PostgreSQL | `platforma.W06`, `r04.K08` | 2 |
| `chat.02` | BFF, uwierzytelnienie i zakresy | moduł `bff` (logowanie `nexus-chat-web`, sesja w Valkey, ciasteczko `__Host-nexus_chat_session`, `/shell/context`), weryfikacja przez `nexus-identity-client`, zakresy `nexus.chat.write`, `nexus.chat.read`, `nexus.chat.internal` z `x-nexus-clients`, błędy RFC 9457, klient usługowy `nexus-chat-service` | `pytest tests/api/test_auth.py`: token bez zakresu → 403 `brak-uprawnien`, wygasły → 401, obcy wystawca → 401, klucz spoza JWKS → 401, `alg: none` → 401; `POST` bez `X-Nexus-Request` → 403; odpowiedzi BFF bez tokenów; trasa wewnętrzna z klientem spoza listy → 403; `conformance/service` S1–S3 zielony | `chat.01`, `tozsamosc.05`, `tozsamosc.07`, `home.15` | 3 |
| `chat.03` | Model danych i migracje | tabele z architektury rozdz. 6 z `event_outbox` i `processed_events` (DDL `architektura-nexus.md` zał. A.5), Alembic, role `nexus_chat_app`, `nexus_chat_migrator` | `alembic upgrade head && alembic downgrade base && alembic upgrade head` bez błędów na PostgreSQL 18; testy ograniczeń `UNIQUE (conversation_id, seq)`, `(sender_id, client_msg_id)`, `direct_key`; `psql -Atc "select rolsuper from pg_roles where rolname='nexus_chat_app'"` → `f` | `chat.01`, `platforma.E12` | 3 |
| `chat.04` | API rozmów i członków | trasy rozmów, członków, ról, wyjścia, prośby o rozmowę (`chat.request.created`), `users/lookup`, limit `chat.group_members` | `pytest tests/api/test_conversations.py` ≥ 40 przypadków; dwie próby utworzenia rozmowy `direct` tej samej pary równolegle → jedna rozmowa; nie-członek → 404; 51. członek przy limicie 50 → 429 `limit-planu`; `users/lookup` z adresem nieistniejącym i istniejącym — ten sam czas odpowiedzi ± 20 ms (mediana 100 prób) | `chat.02`, `chat.03`, `tozsamosc.05`, `platnosci.U07` | 4 |
| `chat.05` | API wiadomości i numeracja | wysyłka idempotentna, edycja, usuwanie, historia po `seq`, zapis `chat.message.created` / `.edited` / `.deleted` do `event_outbox` w tej samej transakcji | `tests/api/test_sequence.py`: 1000 równoległych wysyłek do jednej rozmowy z 20 klientów → `seq` 1…1000 bez luk i powtórzeń i dokładnie 1000 wierszy `event_outbox`; powtórzony `client_msg_id` → ten sam `message_id`, brak drugiego wpisu outboksu; po usunięciu `body` puste w bazie | `chat.04` | 4 |
| `chat.06` | Pośrednik WebSocket na wielu procesach | protokół z architektury rozdz. 5.2 (przeglądarka — ciasteczko sesji przy `Upgrade`, klient natywny — token w `hello`), heartbeat, `reauth`, przeciwciśnienie, rozsyłanie przez Valkey ulotny, pakiet `@nexus/chat-protocol` | `pytest tests/gateway/test_multiprocess.py`: dwa procesy uvicorn, klient A na procesie 1, klient B na procesie 2 → 500 wiadomości doręczonych w kolejności `seq`, p95 opóźnienia < 200 ms; brak `ping` przez 60 s → 4408; ramka > 64 KiB → 4413; wpis `identity:cofniete:<sid>` → 4401 w ≤ 60 s; `Upgrade` z obcym `Origin` → odrzucenie; użytkownik ACL `nexus_chat` przy `GET home:x` → `NOPERM` | `chat.05`, `platforma.E13` | 6 |
| `chat.07` | Wznowienie po zerwaniu | `resume_from`, `resync_required`, synchronizacja REST, wykrywanie luk w kliencie | **test wznowienia** `tests/gateway/test_resume.py`: klient B rozłączony na 30 s, w tym czasie 500 wiadomości w 5 rozmowach → po wznowieniu dokładnie 500, bez duplikatów, `seq` ciągłe; wariant z `kill -9` procesu pośrednika klienta B; wariant z restartem Valkey ulotnego (`FLUSHALL` na instancji testowej) → `resync_required` i komplet 500 przez REST | `chat.06` | 3 |
| `chat.08` | Odczyt, obecność, „pisze…” | kursory odczytu i dostarczenia, ustawienia prywatności, obecność z wygasaniem, `chat.conversation.read` z ograniczeniem częstości | `pytest tests/gateway/test_receipts.py`: odczyt przez B → zdarzenie `receipt.updated` u A ≤ 500 ms; B z `read_receipts = false` → brak zdarzeń w obie strony; obecność znika ≤ 90 s po utracie połączenia; 20 przesunięć kursora w 5 s → najwyżej 1 wpis `chat.conversation.read` w outboksie | `chat.06` | 3 |
| `chat.09` | Załączniki jako przekaz (decyzja właściciela 04.10.2026) | przebieg z architektury rozdz. 6.1: przekaz w katalogu danych z terminem 7 dni, skan `clamd` (`zINSTREAM`), limit pojedynczego pliku `chat.attachment_max_bytes` (Free 10 MB), pobieranie z `Range`, zapis kopii w Cloud odbiorcy, wygaszanie co 15 min | test: plik 10 MB + 1 B na koncie Free → 429 `limit-planu` z `upgrade_url`; plik 10 MB → odbiorca pobiera, po pobraniu przez wszystkich plik znika z dysku; po 7 dniach (zegar wstrzyknięty) `state=expired` i 404; plik EICAR → 422; „Zapisz w Nexus Cloud” na koncie Free → 429 z propozycją planu; miejsce w Nexus Cloud nadawcy bez zmian po wysłaniu | `chat.05`; `cloud.12` (zapis kopii w Cloud odbiorcy); `platnosci.U07`; `r04.K07` | 4 |
| `chat.10` | Moderacja i ochrona przed spamem | blokady, zgłoszenia (`chat.report.created`), rozstrzygnięcia i sankcje przez trasy `/api/chat/v1/internal/reports*` dla panelu operatora, prośby o rozmowę, limity okienkowe | `pytest tests/api/test_moderation.py`: 61. wiadomość w minucie przy limicie 60 → 429 z `Retry-After`; zablokowany nie może pisać 1:1 (404) i nie trafia do `recipient_ids` blokującego; zgłoszenie zapisuje kopię treści i `chat.report.created`; rozstrzygnięcie `suspend` przez `POST …/internal/reports/{id}/resolution` → zamknięcie gniazda 4403; trasy `reports*` z klientem innym niż `nexus-platform-service` → 403 | `chat.05`, `chat.06`, `r15.11` | 4 |
| `chat.11` | Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień | przekaźnik outboksu, wpisy `chat.*` w rejestrze zdarzeń, konsument grupy `chat.events`, trasy `search-documents`, `search-acl-groups`, `notification-previews` | `nexus-contract check-events` → 0; `pytest tests/contract/test_events.py`: każde zdarzenie przechodzi walidację koperty i schematu ładunku `solutions/04-r04.md`, `source` pasuje do `^nexus-chat/`, żadne nie zawiera pól `body`, `title`, `name`; to samo zdarzenie konsumowane 2 razy → jeden skutek; `search-documents` i `search-acl-groups` zgodne z testami pakietu `search-contract`, grupa `chat:conversation:<id>` = aktywni członkowie; `notification-previews` zgodne z kontraktem `solutions/07-r07.md`, ≤ 120 znaków, z `recipient_active` | `chat.05`, `r04.R02`, `r04.R04`, `r04.R06`, `search.08`, `r07.10` | 3 |
| `chat.12` | Cykl życia konta: usuwanie i eksport, retencja | grupa `chat.events`, procedura z architektury rozdz. 8.1, część eksportu (rozdz. 8.2), zadanie `retention run` | `conformance/account-deletion` (`r04.R10`) zielony: potwierdzenie `receipts/chat` z `result=deleted` ≤ 15 min, 0 wierszy z `body` autora, 0 członkostw, ponowne zdarzenie → bez drugiego skutku, konto nieznane → to samo potwierdzenie, token usuniętego `sub` → 401 `konto-nieaktywne`; `conformance/account-export` (`r04.R11`) zielony (`Repr-Digest` zgodny, `README.txt` i `conversations.json` zgodne ze schematem, konto bez rozmów → sam `README.txt`); `pytest tests/test_retention.py` z przesuniętym zegarem: nagrobek starszy niż 30 dni usunięty | `chat.11`, `r04.R10`, `r04.R11`, `tozsamosc.16` | 3 |
| `chat.13` | Aplikacja web w powłoce `@nexus/design-shell` | lista rozmów, wątek, redakcja, grupy i członkowie, załączniki (z „Zapisz w Nexus Cloud”), prośby, blokowanie i zgłaszanie, ustawienia prywatności; stany ładowania, pusty, błędu, braku miejsca (429 `limit-planu`); WCAG 2.2 AA | `vitest` komponentów; `playwright test tests/e2e/ui` (12 scenariuszy); `axe` bez naruszeń poziomu A i AA; zrzuty wizualne bez różnic powyżej progu | `chat.08`, `chat.09`, `chat.10`, `design.06`, `design.10`, `home.07` | 8 |
| `chat.14` | Punkty rozszerzeń Premium | deklaracja z architektury rozdz. 7, `ExtensionSlot`, trasa `premium-extension-events`, dane testowe rozmowy wzorcowej | `nexus-contract check-extensions` (warstwa 3) i `--manifest` → 0; zadanie `free-no-ai` (warstwy 1–2) → 0; wygenerowany `premium-free-guard.spec.ts` (warstwa 4) zielony: konto Free → `teaser` widoczny, `hidden` bez węzła DOM, 0 żądań do celów z `premium-targets.json`, zdarzenie `activated` do `/api/chat/v1/premium-extension-events`, przejście na `{home}/premium?from=<extension_id>`; testy integracyjne z `NEXUS_PREMIUM_EGRESS_GUARD=fail` → licznik naruszeń 0 | `chat.13`, `r04.K01`–`r04.K05`, `platnosci.U09` | 2 |
| `chat.15` | Testy obciążeniowe połączeń | skrypty `k6` w `tests/load/` | `k6 run tests/load/connections.js` na przedsionku ekosystemu: 10 000 równoczesnych połączeń na 2 procesach przez 10 min, 200 wiadomości/s; p95 zapis → doręczenie < 300 ms; błędy < 0,1%; brak zamknięć 1013; pamięć procesu < 2 GB; opóźnienie outboksu (`chat-outbox-lag`) < 5 s; wynik zapisany jako artefakt CI | `chat.07`, `chat.08` | 3 |
| `chat.16` | E2E dwóch klientów | `tests/e2e/two_clients.spec.ts` (Playwright, dwa konteksty przeglądarki, dwa konta testowe) | 1:1 i grupa trzech kont: wysłanie, odbiór ≤ 2 s, potwierdzenie odczytu, obecność, załącznik, edycja, usunięcie u wszystkich; zerwanie sieci klienta B (`context.setOffline`) na 20 s → po powrocie komplet wiadomości; zielone na przedsionku repozytorium | `chat.13` | 2 |
| `chat.17` | Wdrożenie i dane do runbooka | szablony `danaco-nexus-chat@.service` z przyrostkami środowisk, timer retencji, jednostka migracji, trasy Caddy z rejestru, kontrole `doctor` z architektury rozdz. 11, metryki (`solutions/12-r12.md`), `docs/runbook.md` (`solutions/15-r15.md`) | `systemd-analyze verify` szablonów bez błędów; `nexus-platform doctor` → zielone `chat-ready`, `chat-valkey-acl`, `chat-outbox-lag`; `caddy validate`; `curl` WebSocket przez Caddy → `ready`; `runbook-kontrola docs/runbook.md` → 0 | `chat.06`, `platforma.E15`, `platforma.E17`, `platforma.E24` | 2 |
| `chat.18` | Wydanie: przedsionek repozytorium → produkcja wewnętrzna | artefakt `<RRRRMMDD>-<GGMMSS>-<commit>` przyjęty do rejestru, przedsionek repozytorium, promocja do kanału `wewnetrzna`, PR `aktualizacja/chat` do `nexus-home` | kontrole etapów 3–5 z rozdz. 5 zielone | `chat.15`, `chat.16`, `chat.17`, `platforma.W08`, `platforma.W09` | 1 |
| `chat.19` | Budowa główna → przedsionek ekosystemu → produkcja publiczna | wpis w `components.lock.json`, kontrakty w `ekosystem sprawdz`, test dymny czatu na przedsionku ekosystemu, migracje produkcji, przełączenie i procedura cofnięcia | kontrole etapów 6–8 z rozdz. 5 zielone; próba cofnięcia na przedsionku ekosystemu (`ekosystem cofnij --skladnik chat`) → poprzednia wersja obsługuje bazę po migracji `expand` (test zgodności wstecznej schematu) | `chat.18`, `platforma.W10`, `platforma.W11`, `platforma.W12` | 1 |

## 2. Suma nakładu

**61 osobodni** (`chat.02` obejmuje BFF z sesją serwerową i kontekstem powłoki). Pozycje powyżej 5 osobodni: `chat.06` (6) — pośrednik WebSocket na wielu procesach z przeciwciśnieniem i pakietem klienta wspólnym dla web i natywnych; `chat.13` (8) — pełny interfejs komunikatora z grupami, załącznikami, moderacją i dostępnością. Ścieżka krytyczna: `chat.01` → `chat.03` → `chat.04` → `chat.05` → `chat.06` → `chat.07` → `chat.15` → `chat.18` → `chat.19` (27 osobodni) równolegle z gałęzią `chat.08` → `chat.13` → `chat.14` → `chat.16` (15 osobodni) i `chat.09` → `chat.11` → `chat.12` (10 osobodni). Poza sumą: moduł czatu w klientach natywnych (`r09.02`, `r09.03`) i ewentualne rozmowy szyfrowane E3 (ok. 30 osobodni, decyzja właściciela). Wpięcie kontraktu `solutions/04-r04.md` jest zawarte w `chat.01`, `chat.11`, `chat.12`, `chat.14`.

## 3. Wymagania migracyjne (poza planem 2.0)

> Migracja danych z Nexusa 1.0 jest poza planem budowy Nexusa 2.0 (decyzja właściciela 07.10.2026; ewentualnie osobny projekt). Rozdział zostaje wyłącznie jako materiał informacyjny i nie jest zależnością żadnego kroku.

Brak danych do przeniesienia: żaden obecny projekt nie ma czatu między kontami. Wymagania: (1) konta Nexus Home muszą istnieć z ostatecznym `sub` przed otwarciem czatu (krok przeniesienia kont `tozsamosc.10`, okno O1 `migracja.18`); (2) rozmowy z agentem z Nexus AI (`conversations`, `messages`) nie trafiają do `nexus_chat`; (3) instancja szyny `danaco-nexus-valkey-events` i trasy usługowe Cloud (`cloud.12`) działają przed włączeniem załączników.

## 4. Ryzyka i blokady

| Ryzyko lub blokada | Skutek | Środek zaradczy |
|---|---|---|
| Valkey bez ACL i dzielony z przedsionkiem (audyt 06) | odczyt strumieni czatu przez inne procesy, `FLUSHALL` z przedsionka | warunek wejścia `chat.06`: `platforma.E13` (ACL, `user default off`) i osobny Valkey przedsionka (`platforma.E05`) |
| Restarty Valkey ulotnego | utrata strumieni skrzynek | `resync_required` + REST (test `chat.07`); PostgreSQL jest prawdą |
| Instancja szyny nie powstała na czas (`r04.R03`) | brak zdarzeń dla Search i `notifier` | zdarzenia czekają w `event_outbox` (zapis wiadomości niezależny od szyny); wydanie `chat.18` możliwe, `chat.19` wymaga szyny |
| Jeden serwer dla 10 000+ połączeń | wyczerpanie deskryptorów lub pamięci | `LimitNOFILE`, pomiar w `chat.15`, `MemoryMax` z pomiaru |
| Nadużycia (spam, treści nielegalne, złośliwe załączniki) | ryzyko prawne i reputacyjne | prośby o rozmowę, limity, skan antywirusowy `clamd` przy przyjęciu, termin 7 dni w przekazie, zgłoszenia z kopią, panel operatora; wymogi prawne w `solutions/13-r13.md` |
| Oczekiwanie użytkowników na E2E | zarzut słabszej prywatności niż komunikatory z E2E | jawny komunikat (architektura rozdz. 3), decyzja o E3 |
| Zewnętrzne | brak — powiadomienia mobilne (FCM/APNs) są blokadą centrum powiadomień (`solutions/07-r07.md`), nie czatu | — |

## 5. Wydanie: od repozytorium do produkcji publicznej

Etapy według `architektura-platforma.md` część W; nazwa wersji `<RRRRMMDD>-<GGMMSS>-<commit>`, plik przypięcia `components.lock.json` w `nexus-home`; przedsionek składnika `chat.przedsionek.danaco-nexus.pl`, przedsionek ekosystemu `chat.test.danaco-nexus.pl`; porty — architektura rozdz. 0.1.

| Etap | Kontrola przejścia | Polecenie | Warunek |
|---|---|---|---|
| 1–2. Gałąź kroku i `main` | kontrola jakości | `repozytorium/wydania/budowa/kontrola-kroku.sh` na serwerze (profile python, node, free), scalenie lokalne | lint, typy, testy jednostkowe i API, gitleaks, osv, semgrep, `check-events`, `check-extensions`, `free-no-ai` — zielone |
| 3. Przyjęcie do rejestru | artefakt | `nexus-wydania przyjmij` | podpis, sumy, `meta/premium-extensions.json` i `meta/openapi.json` obecne i poprawne (`check-extensions --manifest`, walidacja OpenAPI 3.1) |
| 4. Przedsionek repozytorium | migracje | `danaco-nexus-chat-migracje-przedsionek` | kod 0; wyłącznie migracje `expand` |
| | zdrowie | `curl -fsS 127.0.0.1:9355/health/ready` | 200 |
| | E2E dwóch klientów | `playwright test tests/e2e/two_clients.spec.ts --project=przedsionek` | zielone |
| | wznowienie | `pytest tests/gateway/test_resume.py --target=przedsionek` | zielone |
| | strażnik Premium | `playwright test tests/e2e/premium-free-guard.spec.ts` | zielone, zero naruszeń |
| | obserwacja | `nexus-wydania przedsionek` | ≥ 30 min bez alertów |
| 5. Produkcja wewnętrzna | promocja | `nexus-wydania promuj chat` | warunki 4 + zgodność kontraktów (zdarzenia `chat.*` w rejestrze, OpenAPI bez zmian łamiących — `oasdiff`) z kanałem `wewnetrzna` pozostałych składników |
| 6. Budowa główna | przypięcie | PR `aktualizacja/chat` z `components.lock.json`, `ekosystem sprawdz` | zakresy `nexus.chat*` zarejestrowane w `nexus-identity`; grupa `chat.events` i konsumenci `chat.*` zgodni z rejestrem zdarzeń; deklaracje scalone bez duplikatów `extensions[].id` (`r04.K06`) |
| 7. Przedsionek ekosystemu | migracje | `danaco-nexus-chat-migracje-test` | kod 0 |
| | dym czatu | scenariusz E2E przekrojowy: logowanie w Nexus Home → przełącznik → Nexus Chat → wiadomość między dwoma kontami → powiadomienie w centrum Nexus Home → trafienie w Nexus Search | zielony |
| | obciążenie skrócone | `k6 run tests/load/connections.js -e VUS=500 -e DURATION=2m` na porcie 9357 | p95 < 300 ms, błędy < 0,1% |
| | obserwacja | `nexus-wydania ekosystem przedsionek` | ≥ 30 min bez alertów |
| 8. Produkcja publiczna | migracje produkcji | `danaco-nexus-chat-migracje` (`expand`) przed przełączeniem; `contract` dopiero w następnym wydaniu po upływie okna cofnięcia (`platforma.W12`) | kod 0 |
| | przełączenie | `nexus-wydania ekosystem promuj`; instancje `@1`, `@2` restartowane kolejno (ramka 1012, ponowne połączenie klientów) | `/health/ready` obu instancji (9350, 9352) 200 ≤ 60 s od restartu; `resync_required`/min < 1% połączeń |
| | dym po przełączeniu | ten sam scenariusz co w etapie 7 kontem testowym produkcji | zielony; porażka → automatyczne cofnięcie całości |
| | cofnięcie | `nexus-wydania ekosystem cofnij --skladnik chat` | poprzednia wersja działa na schemacie po `expand` (sprawdzone w `chat.19`) |

## 6. Kroki innych składników i kroki, na które czekają inni

### 6.1 Kroki innych składników używane w tym pliku

| Odwołanie | Plan | Treść kroku | Do czego potrzebne |
|---|---|---|---|
| `platforma.W06`, `platforma.W08`–`platforma.W12` | `plan-wykonawczy-platforma.md` część W | szablon i kontrola jakości; przedsionek repozytorium; produkcja wewnętrzna; budowa główna; przedsionek ekosystemu; promocja publiczna i cofnięcie | `chat.01`, `chat.18`, `chat.19` |
| `platforma.E05`, `platforma.E12`, `platforma.E13`, `platforma.E15`, `platforma.E17`, `platforma.E24` | `plan-wykonawczy-platforma.md` część E | osobny Valkey przedsionków; role PostgreSQL; Valkey z ACL; Caddy z rejestru; `doctor`; miejsce składnika | `chat.03`, `chat.06`, `chat.17` |
| `tozsamosc.05`, `tozsamosc.07`, `tozsamosc.10`, `tozsamosc.16`, `tozsamosc.20` | `plan-wykonawczy-tozsamosc.md` | rejestr klientów (`nexus-chat-web`, `nexus-chat-service`, `nexus.chat.internal`); `nexus-identity-client`; przeniesienie kont; koordynator usunięcia i eksportu; wymiana tokenu | `chat.02`, `chat.04`, `chat.12`, `chat.14` |
| `home.07`, `home.15` | `plan-wykonawczy-home.md` | rejestr aplikacji i panel; kontekst powłoki | `chat.02`, `chat.13` |
| `platnosci.U07`, `platnosci.U09` | `plan-wykonawczy-platnosci.md` | biblioteka `nexus-entitlements`; oświadczenia `nexus_plan` w tokenie | `chat.04`, `chat.09`, `chat.14` |
| `cloud.12` | `plan-wykonawczy-cloud.md` | trasa usługowa zapisu kopii do `/Nexus Chat/Zapisane/` odbiorcy | `chat.09` |
| `search.08` | `plan-wykonawczy-search.md` | pakiet `search-contract` | `chat.11` |
| `r04.R02`, `r04.R04`, `r04.R06`, `r04.R10`, `r04.R11`, `r04.K01`–`r04.K08` | `solutions/04-r04.md` | rejestr typów, `nexus-events`, `check-events`, zestawy usuwania i eksportu; kontrakt aplikacji Free | `chat.01`, `chat.11`, `chat.12`, `chat.14` |
| `r07.10` | `solutions/07-r07.md` | kontrakt `notification-previews` | `chat.11` |
| `r15.11` | `solutions/15-r15.md` | panel operatora — moduł zgłoszeń czatu | `chat.10` |
| `design.06`, `design.10` | `plan-wykonawczy-design.md` | `@nexus/design-react`; `@nexus/design-shell` z `ExtensionSlot` | `chat.13`, `chat.14` |

### 6.2 Kroki Nexus Chat, na które czekają inni

| Kto czeka | Krok | Co dostarcza krok |
|---|---|---|
| `search.09` (włączenie źródła `chat`) | `chat.11` | zdarzenia `chat.*`, `search-documents`, `search-acl-groups` |
| `r07.09` (źródła powiadomień) | `chat.11` | zdarzenia i trasa podglądu |
| `r15.11` (panel operatora) | `chat.10` | trasy `/api/chat/v1/internal/reports*`, `chat.report.created` |
| `tozsamosc.16` (koordynator) | `chat.12` | potwierdzenie `receipts/chat`, część eksportu `chat` |
| `r09.02`, `r09.03` (klienci natywni) | `chat.06` | pakiet `@nexus/chat-protocol` |
| `agent-nexus` (działania Premium) | `chat.14` | deklaracja `extensions/premium.json` |

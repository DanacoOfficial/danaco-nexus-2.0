<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/chat-api/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# chat-api

## Cel
Usługa API Nexus Chat (FastAPI, Python 3.12). Port API (domyślnie 9350) obsługuje `/health/*` i `/api/chat/v1/*`; port wewnętrzny (domyślnie 9351) obsługuje `/metrics` i `/api/chat/v1/internal/*`. Obydwa nasłuchują wyłącznie na `127.0.0.1`. Kod pakietu `nexus_chat` ma warstwy `routes`, `service` i `repository`; trasy nie importują modułów `repository`.

Trasy użytkownika wymagają tokenu `nexus-identity` z odbiorcą `nexus-chat` i zakresem `nexus.chat.read` (odczyt) albo `nexus.chat.write` (zmiany):

| Metoda | Trasa | Opis |
|---|---|---|
| GET, POST | `/conversations` | lista rozmów od najnowszej aktywności (kursor, `limit` 1–100) z liczbą nieprzeczytanych i podglądem ostatniej widocznej wiadomości (`last_message`: nadawca, rodzaj, do 140 znaków treści, znacznik usunięcia; wiadomości ukryte „u mnie” są pomijane); utworzenie rozmowy `direct` (istniejąca para — 200) albo `group` (tytuł, do 50 członków — inaczej 429 `plan-limit-exceeded`, `limit_name=chat.group_members`) |
| GET, PATCH, DELETE | `/conversations/{id}` | szczegóły; tytuł grupy (właściciel, administrator); ukrycie u siebie, a dla właściciela grupy zamknięcie grupy |
| GET, POST | `/conversations/{id}/members` | członkowie; dodanie członków grupy (właściciel, administrator) |
| PATCH, DELETE | `/conversations/{id}/members/{user_id}` | zmiana roli (właściciel); usunięcie członka albo wyjście (`user_id` = własny; wychodzący właściciel przekazuje grupę administratorowi albo najstarszemu członkowi) |
| PATCH | `/conversations/{id}/membership` | własne `muted_until`, `notify_level` (`all`, `mentions`, `none`), `archived` |
| POST | `/conversations/{id}/request/accept`, `/request/decline` | decyzja adresata prośby o rozmowę |
| GET, POST | `/conversations/{id}/messages` | historia według `seq` (`before_seq`, `after_seq`, `limit` 1–200; nowy członek widzi wiadomości od dołączenia); wysłanie (`client_msg_id` — ponowienie zwraca 200 i tę samą wiadomość, treść 1–4000 znaków, `mentions` zawężone do członków) |
| PATCH, DELETE | `/messages/{id}` | edycja własnej wiadomości w oknie `DANACO_NEXUS_2_CHAT_EDIT_WINDOW_SECONDS`; usunięcie `scope=me` (ukrycie u siebie) albo `scope=all` (nagrobek; nadawca albo administrator grupy) |
| POST | `/conversations/{id}/read` | przesunięcie kursora odczytu wyłącznie do przodu, najwyżej do ostatniej wiadomości |
| GET, POST | `/blocks` | lista własnych blokad; zablokowanie konta (`user_id`; nowa blokada 201, istniejąca 204, własne konto 422) |
| DELETE | `/blocks/{user_id}` | zdjęcie blokady |
| POST | `/reports` | zgłoszenie nadużycia (`conversation_id`, `message_ids` do 20, `reported_user_id`, `reason`: `spam`, `harassment`, `illegal`, `other`, `comment` do 1000 znaków); zgłoszenie dotyczy jednej innej osoby i zapisuje kopię wiadomości (`evidence`) |
| GET, PUT | `/settings` | `read_receipts`, `presence_visible`, `last_seen_visible`, `who_can_message` (`contacts_and_requests`, `contacts_only` — do czasu integracji z Nexus Contacts nowa rozmowa `direct` z takim kontem jest odrzucana kodem 409) |
| POST | `/premium-extension-events` | zdarzenie lejka Premium (`extension_id` z `contracts/schemas/chat/premium-extensions.json`, `kind`: `viewed`, `activated`, `surface`, `session_id`); `viewed` publikowane raz na kartę, limit 60 żądań na minutę (429 `too-many-requests`) |

Trasy wewnętrzne panelu operatora (port wewnętrzny, zakres `nexus.chat.internal`, klient `nexus-platform-service`): `GET /api/chat/v1/internal/reports?state=&cursor=&limit=`, `GET /api/chat/v1/internal/reports/{id}` (z `evidence`) i `POST /api/chat/v1/internal/reports/{id}/resolution` (`decision`: `dismiss`, `remove_content`, `mute`, `suspend`; `reason`; `until`; nagłówek `X-Nexus-Operator` obowiązkowy). `remove_content` usuwa zgłoszone wiadomości u wszystkich, `mute` blokuje wysyłanie (409), a `suspend` dodatkowo zamyka broker WebSocket kodem 4403 przy powitaniu. Rozstrzygnięte zgłoszenie odpowiada 409 przy ponownym rozstrzygnięciu.

Trasy wewnętrzne dla Nexus Search (klient `nexus-search-service`): `GET /api/chat/v1/internal/search-documents/{message_id}?user_id=` zwraca `SearchDocument` (`source` = `chat`, `kind` = `message`, `acl.groups` = `chat:conversation:<id>`, `deep_link` = `/c/<id>?seq=<seq>`) tylko autorowi nieusuniętej wiadomości, inaczej 404; `GET /api/chat/v1/internal/search-documents?user_id=&cursor=&limit=` (do 500) pozwala na pełną reindeksację wiadomości autora; `GET /api/chat/v1/internal/search-acl-groups?user_id=` zwraca klucze grup konta, a bez `user_id` pary `{group_key, member_user_id}` z kursorem do uzgadniania nocnego. Trasa dla centrum powiadomień (klient `nexus-home-service`): `GET /api/chat/v1/internal/notification-previews/{object_id}?user_id=&kind=` zwraca podgląd wiadomości (treść skrócona do 120 znaków, `recipient_active` z obecności w brokerze) albo prośby o rozmowę (`kind=chat.request.created`, `object_id` = rozmowa), z `Cache-Control: no-store`; odbiorca bez dostępu dostaje 404. Pola `people` i `actor` są puste do czasu integracji z profilem konta `nexus-identity`.

## Proces roboczy
`nexus-chat-worker` (moduł `src/nexus_chat/worker.py`) publikuje wiersze `event_outbox` w strumieniu `nexus:events:chat` szyny zdarzeń (relay zdarzeń z pakietu `nexus-events`, budzenie przez `pg_notify`) i kończy pracę po `SIGTERM`. Konsument grupy `chat.events` (`identity.account.deleted`, `identity.account.export_requested`, `identity.session.revoked`, `identity.device.revoked`, `identity.account.disabled`) powstaje razem z konfiguracją tożsamości.

Rozmowa `direct` z nowym kontem jest prośbą: adresat ma stan `request`, widzi wiadomości, ale pisze dopiero po przyjęciu. Blokada w dowolną stronę odrzuca nową rozmowę i wysyłkę (409). Odmowy zależne od roli w rozmowie mają typ `conflict` (`conflict=state`), bo katalog problemów nie ma powodu `forbidden` dla ról członków. Zmiany zapisują zdarzenia `chat.conversation.created`, `chat.request.created`, `chat.member.added`, `chat.member.removed`, `chat.message.created`, `chat.message.edited`, `chat.message.deleted` i `chat.conversation.read` do `event_outbox` w tej samej transakcji; zdarzenia nie niosą treści wiadomości ani tytułów. `chat.conversation.read` powstaje najwyżej raz na 5 s na parę (konto, rozmowa) i tylko przy znaczniku `chat:notified:{sub}:{conversation_id}` w Valkey.

## Broker WebSocket `/api/chat/v1/ws`
Pierwsza ramka klienta to `hello` (limit 10 s); token przychodzi w nagłówku `Authorization` przy `Upgrade` (BFF, klient natywny) albo w polu `hello.token` (klient natywny), nigdy w adresie URL. Serwer odpowiada `ready` (`connection_id`, `session_resumed`, `heartbeat_s: 25`). Ramka `send` wywołuje tę samą funkcję co `POST /conversations/{id}/messages` i dostaje `ack` (`client_msg_id`, `message_id`, `seq`); ponowienie z tym samym `client_msg_id` zwraca ten sam `ack`. Ramki `read`, `typing` (`started`, `stopped`), `ping` (odpowiedź `pong`) i `reauth` obsługuje moduł `src/nexus_chat/broker/dispatch.py`; błędna ramka daje `error` (`code`, `detail`) bez zamykania połączenia.

Po zatwierdzeniu transakcji trasy REST i broker dopisują zdarzenie (`message.sent`, `message.edited`, `message.deleted`, `member.added`, `member.removed`, `conversation.updated`, `receipt.updated`) do strumienia `chat:inbox:{sub}` każdego odbiorcy (`MAXLEN ~ 2000`, wygaśnięcie po 7 dniach) i publikują `wake` na kanale `chat.wake.{sub}`; proces trzymający połączenie czyta strumień od ostatniego wysłanego `stream_id`. `hello.resume_from` wznawia odczyt od wskazanego wpisu; przycięty albo utracony strumień daje `resync_required` (`stream_trimmed`, `stream_lost`) i klient synchronizuje się przez REST. Ramki `typing` i `presence` idą kanałem `chat.wake.{sub}` bez zapisu w strumieniu; obecność (`chat:presence:{sub}`, 90 s) i potwierdzenia odczytu respektują ustawienia `presence_visible`, `last_seen_visible` i `read_receipts`.

| Kod zamknięcia | Przyczyna |
|---|---|
| 4401 | brak `hello` w 10 s, pierwsza ramka innego typu, brak albo nieważny token, token wygasł (kontrola co 60 s), `reauth` z tokenem innego konta |
| 4408 | brak `ping` przez 60 s |
| 4413 | ramka ponad 64 KiB (ramki ponad 1 MiB odrzuca biblioteka WebSocket kodem 1009) |
| 4429 | ponad 120 ramek w 10 s |
| 1013 | przepełniona kolejka wysyłki (1000 ramek) |
| 1012 | restart procesu (`SIGTERM`): kolejki są opróżniane najwyżej 5 s |

## Wymagania
- Python 3.12 i `uv`;
- pakiety kontraktów z korzenia repozytorium: `packages/api-contracts-python`, `packages/app-contract-python`, `packages/events-python` (obszar roboczy `uv` w korzeniu);
- PostgreSQL dostępny pod adresem z pliku wskazanego zmienną `DANACO_NEXUS_2_CHAT_DATABASE_URL_FILE`, ze schematem z migracji `databases/migrations/chat`;
- Valkey szyny zdarzeń (gniazdo `DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET`), opcjonalnie ulotna instancja Valkey brokera (gniazdo `DANACO_NEXUS_2_CHAT_VALKEY_SOCKET`) i wystawca tokenów `nexus-identity` (JWKS);
- biblioteka `websockets` (zależność pakietu; uvicorn obsługuje broker implementacją `websockets-sansio`).

## Szybki start
```
uv sync --all-packages
DANACO_NEXUS_2_ENVIRONMENT=development \
DANACO_NEXUS_2_CHAT_DATABASE_URL_FILE=/ścieżka/do/pliku-z-adresem-bazy \
uv run nexus-chat-api
```

## Budowa i testy
Polecenia uruchamia się w katalogu `services/chat-api`:
```
uv run pytest
uv run ruff check .
uv run mypy
uv run python ../../tools/chat-generate-openapi.py
```
Ostatnie polecenie zapisuje `contracts/schemas/chat/openapi.json`; test `tests/contract/test_openapi.py` sprawdza, czy plik zgadza się z kodem. Testy `tests/api/test_conversations.py`, `tests/api/test_messages.py`, `tests/api/test_socket.py` (prawdziwy serwer uvicorn na wolnym porcie) i `tests/test_migrations.py` uruchamiają własny klaster PostgreSQL (`initdb`, `pg_ctl` w `PATH`, na przykład `PATH=/usr/lib/postgresql/18/bin:$PATH`), `valkey-server` i lokalny serwer JWKS; bez tych programów są pomijane.

## Zmienne środowiska
| Zmienna | Znaczenie | Domyślnie |
|---|---|---|
| `DANACO_NEXUS_2_ENVIRONMENT` | nazwa środowiska (wymagana) | brak |
| `DANACO_NEXUS_2_CHAT_DATABASE_URL_FILE` | plik z adresem bazy; ścieżka względna liczona od `CREDENTIALS_DIRECTORY` (wymagana) | brak |
| `DANACO_NEXUS_2_ISSUER` | adres wystawcy tokenów `nexus-identity` (wymagana) | brak |
| `DANACO_NEXUS_2_JWKS_URL` | adres kluczy JWKS | `<wystawca>/.well-known/jwks.json` |
| `DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET` | gniazdo Valkey szyny zdarzeń (wymagana) | brak |
| `DANACO_NEXUS_2_EVENTS_VALKEY_USERNAME`, `DANACO_NEXUS_2_EVENTS_VALKEY_PASSWORD_FILE` | konto Valkey szyny zdarzeń | brak |
| `DANACO_NEXUS_2_CHAT_VALKEY_SOCKET` | gniazdo ulotnej instancji Valkey brokera (skrzynki, kanały budzenia, obecność, znaczniki); bez niej broker używa instancji szyny zdarzeń | brak |
| `DANACO_NEXUS_2_CHAT_VALKEY_USERNAME`, `DANACO_NEXUS_2_CHAT_VALKEY_PASSWORD_FILE` | konto ulotnej instancji Valkey | brak |
| `DANACO_NEXUS_2_CHAT_EDIT_WINDOW_SECONDS` | czas na edycję wiadomości (sekundy) | 900 |
| `DANACO_NEXUS_2_CHAT_API_PORT` | port API (1024-65535) | 9350 |
| `DANACO_NEXUS_2_CHAT_INTERNAL_PORT` | port wewnętrzny (1024-65535, różny od portu API) | 9351 |
| `DANACO_NEXUS_2_CHAT_VERSION` | wersja zgłaszana w metrykach | wersja pakietu |
| `CREDENTIALS_DIRECTORY` | katalog plików z sekretami | pusty |

## Układ
| Ścieżka | Rola |
|---|---|
| `src/nexus_chat/` | kod usługi: konfiguracja, baza, aplikacje, trasy, usługi, repozytoria |
| `tests/` | testy jednostkowe (`unit`, `api`) i kontraktowe (`contract`); `support/` — pomocnicze fabryki |
| `pyproject.toml`, `ruff.toml` | pakiet `nexus-chat-api`, konfiguracja testów, typów i reguł ruff |

Kontrakty usługi leżą w `contracts/schemas/chat/` (`openapi.json`, `events.json`, `premium-extensions.json`, `app-manifest.json`).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

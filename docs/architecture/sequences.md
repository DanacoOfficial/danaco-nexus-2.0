# Diagramy sekwencji

## Logowanie hasłem z MFA (TOTP lub passkey)

```mermaid
sequenceDiagram
  autonumber
  actor U as Użytkownik
  participant B as Przeglądarka / portal
  participant A as nexus-account
  participant R as Redis
  participant DB as PostgreSQL
  U->>B: e-mail + hasło
  B->>A: POST /v1/auth/login
  A->>R: limit prób (IP, konto)
  A->>DB: użytkownik, hash Argon2id, blokada
  alt hasło błędne
    A->>DB: failed_login_count++ (blokada po 10 próbach na 15 min)
    A-->>B: 401 problem+json invalid_credentials
  else konto ma MFA
    A->>R: challenge MFA (TTL 5 min, 1 użycie)
    A-->>B: 200 { mfaRequired, challengeId, methods: [totp, passkey, recovery] }
    U->>B: kod TOTP
    B->>A: POST /v1/auth/mfa/totp { challengeId, code }
    A->>DB: sekret TOTP (odszyfrowanie), last_used_step
    A->>A: RFC 6238, okno ±1 krok, odrzucenie powtórzonego kroku
    A->>DB: sesja + urządzenie + rodzina refresh tokenów
    A->>DB: audit: login.succeeded
    A-->>B: 200 { accessToken (JWT 10 min), refreshToken (30 dni) }
  end
```

## Odświeżenie tokenu z wykrywaniem ponownego użycia

```mermaid
sequenceDiagram
  participant B as Klient
  participant A as nexus-account
  participant DB as PostgreSQL
  B->>A: POST /v1/auth/token/refresh { refreshToken }
  A->>DB: SELECT … FOR UPDATE WHERE token_hash = sha256(token)
  alt token już użyty (used_at != null)
    A->>DB: unieważnienie całej rodziny i sesji
    A->>DB: audit: refresh.reuse_detected
    A-->>B: 401 refresh_token_reused
  else token ważny
    A->>DB: used_at = now(), nowy token w tej samej rodzinie
    A-->>B: 200 { accessToken, refreshToken }
  end
```

## Synchronizacja (commit i pobranie zmian)

```mermaid
sequenceDiagram
  participant P1 as Profil A (Chromium sync)
  participant S as nexus-account /sync/command/
  participant DB as PostgreSQL
  participant P2 as Profil B
  P1->>S: ClientToServerMessage COMMIT (Bearer JWT, zakres sync)
  S->>S: weryfikacja JWT, store_birthday
  S->>S: typ wrażliwy bez EntitySpecifics.encrypted → odrzucenie
  S->>DB: transakcja: wersja encji == oczekiwana? nowa wersja z sekwencji konta
  S-->>P1: ClientToServerResponse commit: SUCCESS / CONFLICT per encja
  P2->>S: GET_UPDATES from_progress_marker(typ)
  S->>DB: encje typu z version > marker (limit 1000)
  S-->>P2: entries + new_progress_marker + changes_remaining
  P2->>P2: odszyfrowanie frazą (Nigori, scrypt) i zastosowanie zmian
```

## Upload do Nexus Cloud (wieloczęściowy, wznawialny)

```mermaid
sequenceDiagram
  participant B as Przeglądarka / portal
  participant C as nexus-cloud
  participant S3 as Magazyn S3
  participant AV as ClamAV
  B->>C: POST /v1/uploads { name, size, parentId }
  C->>C: limit planu (zajętość + size)
  C->>S3: CreateMultipartUpload (SSE)
  C-->>B: { uploadId, partSize, parts: n }
  loop każda część (także po wznowieniu: GET /v1/uploads/{id} zwraca przesłane części)
    B->>C: PUT /v1/uploads/{id}/parts/{n} (bajty)
    C->>S3: UploadPart
    C-->>B: { etag }
  end
  B->>C: POST /v1/uploads/{id}/complete
  C->>S3: CompleteMultipartUpload
  C->>C: kolejka skanu (Redis)
  C->>AV: INSTREAM (strumień obiektu)
  alt zainfekowany
    C->>S3: przeniesienie do kwarantanny
    C-->>B: zdarzenie: scan_status=infected (plik niedostępny do pobrania)
  else czysty
    C-->>B: scan_status=clean
  end
```

## Zapytanie do asystenta z panelu przeglądarki

```mermaid
sequenceDiagram
  actor U as Użytkownik
  participant W as WebUI nexus://assistant
  participant BP as Proces przeglądarki (AssistantPageContext)
  participant T as Karta strony
  participant G as nexus-copilot
  participant M as Dostawca modelu
  U->>W: „Podsumuj tę stronę”
  W->>BP: Mojo GetPageContent() — jawne żądanie użytkownika
  BP->>T: skrypt w izolowanym świecie: tekst główny, tytuł, URL
  T-->>BP: treść (limit 200 tys. znaków)
  BP-->>W: PageContent
  alt tryb lokalny
    W->>M: Ollama localhost /api/chat (stream)
  else tryb konta
    W->>G: POST /v1/assistant/conversations/{id}/messages (Accept: text/event-stream)
    G->>G: limit planu, kolejka, wybór modelu
    G->>M: żądanie strumieniowe (timeout, fallback na model zapasowy)
    M-->>G: fragmenty
    G-->>W: SSE: event delta / event done / event error
  end
  W-->>U: Markdown z podświetlonym kodem
```

## Aktualizacja przeglądarki (Omaha 4)

```mermaid
sequenceDiagram
  participant UP as Nexus Updater
  participant US as update-server
  participant S3 as Pakiety
  UP->>US: POST /service/update2/json { app: appid, version, ap: kanał, cohort }
  US->>US: CUP: weryfikacja nonce, podpis ECDSA odpowiedzi
  US->>US: kanał + rollout (hash urządzenia < procent) + wstrzymania z polityki
  alt dostępna aktualizacja
    US-->>UP: updatecheck ok: url, pakiet pełny + łatka różnicowa (zucchini) względem wersji klienta
    UP->>S3: pobranie łatki (lub pakietu pełnego, gdy łatki brak)
    UP->>UP: weryfikacja SHA-256 i podpisu, instalacja
    UP->>US: ping: eventtype=3, eventresult=1
  else rollback (targetversionprefix + rollback_allowed)
    US-->>UP: wcześniejsza wersja
  else brak aktualizacji
    US-->>UP: noupdate
  end
```

## Notatka w panelu Nexus (ADR-0038)

```mermaid
sequenceDiagram
  participant U as Użytkownik
  participant W as chrome://nexus-sidebar (renderer)
  participant BP as NexusSidebarPageHandler (proces przeglądarki)
  participant IM as IdentityManager
  participant C as nexus-cloud
  participant AV as ClamAV
  U->>W: tytuł i treść, „Zapisz”
  W->>BP: Mojo SaveNote(noteId?, title, text)
  BP->>IM: token konta, konsument kNexusCloud (zakres cloud)
  IM-->>BP: access token
  BP->>C: GET /v1/nodes (folder Nexus, potem Notatki, brakujące przez POST /v1/folders)
  BP->>C: POST /v1/uploads { parentId, name: tytuł.md, size, targetNodeId? }
  BP->>C: PUT /v1/uploads/{id}/parts/1 (treść Markdown)
  BP->>C: POST /v1/uploads/{id}/complete
  C->>AV: skan INSTREAM
  AV-->>C: clean
  C-->>BP: węzeł pliku (nowa wersja bieżąca)
  opt zmieniony tytuł istniejącej notatki
    BP->>C: PATCH /v1/nodes/{id} { name }
  end
  BP-->>W: CloudNode albo Failure(kod)
  W-->>U: „Zapisano” i odświeżona lista notatek
```

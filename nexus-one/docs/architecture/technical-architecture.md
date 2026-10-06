# Technical Architecture Document — Nexus One

Wersja 1.0 · 2026-09-29 · Decyzje: [DECISIONS.md](../../DECISIONS.md)

## 1. Kontekst (C4, poziom 1)

```mermaid
C4Context
  title Nexus One — kontekst systemu
  Person(user, "Użytkownik", "Prywatny, firmowy lub dziecko w profilu rodzinnym")
  Person(admin, "Administrator IT", "Polityki i aktualizacje w firmie")
  System(browser, "Nexus One Browser", "Przeglądarka na Chromium 154")
  System(platform, "Platforma Nexus", "Konto, synchronizacja, chmura, asystent, aktualizacje")
  System_Ext(idp, "Dostawcy tożsamości", "Google, Microsoft, Apple, GitHub, IdP firmowe (OIDC/SAML)")
  System_Ext(ai, "Dostawcy modeli AI", "OpenAI, Anthropic, Google Gemini, OpenRouter")
  System_Ext(cws, "Chrome Web Store", "Rozszerzenia i ich aktualizacje")
  System_Ext(pay, "Dostawca płatności", "Subskrypcje")
  System_Ext(mail, "Serwer SMTP", "E-maile weryfikacyjne")
  Rel(user, browser, "Przegląda strony")
  Rel(user, platform, "Portal konta i chmury", "HTTPS")
  Rel(admin, platform, "Polityki organizacji", "HTTPS")
  Rel(browser, platform, "Logowanie, sync, pliki, asystent, aktualizacje", "HTTPS / TLS 1.3")
  Rel(browser, cws, "Instalacja i aktualizacje rozszerzeń", "HTTPS")
  Rel(platform, idp, "OIDC / SAML")
  Rel(platform, ai, "Zapytania do modeli", "HTTPS")
  Rel(platform, pay, "Płatności", "HTTPS + webhooki")
  Rel(platform, mail, "Wysyłka", "SMTP/TLS")
```

## 2. Kontenery (C4, poziom 2)

```mermaid
C4Container
  title Platforma Nexus — kontenery
  Person(user, "Użytkownik")
  System_Boundary(client, "Urządzenie użytkownika") {
    Container(browser, "Nexus One Browser", "C++ / Chromium, WebUI TS+Lit", "Rama Views, strony nexus://, silnik sync Chromium, klient updatera")
    Container(ollama, "Ollama (opcjonalnie)", "lokalny serwer modeli", "Tryb lokalny asystenta")
  }
  System_Boundary(platform, "Platforma Nexus (region)") {
    Container(edge, "Nginx", "reverse proxy", "TLS 1.3, nagłówki bezpieczeństwa, limity")
    Container(portal, "Portal", "React + Tailwind (statyczny)", "Konto, chmura, asystent w przeglądarce")
    Container(account, "nexus-account", "NestJS", "Konta, auth, MFA, passkeys, sesje, subskrypcje, serwer Sync")
    Container(cloud, "nexus-cloud", "NestJS", "Pliki, wersje, udostępnianie, kopie zapasowe")
    Container(assistant, "nexus-copilot (assistant)", "NestJS", "Brama modeli, rozmowy, analiza dokumentów")
    Container(updates, "update-server", "Go", "Omaha 4 dla //chrome/updater, kanały, rollout")
    ContainerDb(pg, "PostgreSQL 17", "baza relacyjna", "Osobna baza per usługa")
    ContainerDb(redis, "Redis 7", "pamięć", "Limity, kolejki, blokady")
    ContainerDb(s3, "Magazyn S3", "MinIO / S3", "Pliki, kopie, pakiety aktualizacji")
    Container(clam, "ClamAV", "clamd", "Skanowanie uploadów")
  }
  Rel(user, browser, "Używa")
  Rel(browser, edge, "HTTPS")
  Rel(browser, ollama, "HTTP localhost")
  Rel(edge, portal, "statyczne pliki")
  Rel(edge, account, "/api/account, /sync")
  Rel(edge, cloud, "/api/cloud")
  Rel(edge, assistant, "/api/assistant")
  Rel(edge, updates, "/service/update2")
  Rel(account, pg, "SQL")
  Rel(cloud, pg, "SQL")
  Rel(assistant, pg, "SQL")
  Rel(account, redis, "limity, blokady")
  Rel(cloud, redis, "kolejka skanów")
  Rel(assistant, redis, "kolejka zapytań, limity")
  Rel(cloud, s3, "S3 API")
  Rel(cloud, clam, "INSTREAM")
  Rel(updates, s3, "pakiety")
  Rel(cloud, account, "JWKS (weryfikacja tokenów)")
  Rel(assistant, account, "JWKS, klucze użytkownika")
```

## 3. Komponenty (C4, poziom 3)

### 3.1. nexus-account

```mermaid
flowchart LR
  subgraph account[nexus-account]
    auth[AuthModule<br/>hasło Argon2id, OIDC, SAML]
    mfa[MfaModule<br/>TOTP, kody zapasowe]
    webauthn[PasskeyModule<br/>WebAuthn L3]
    tokens[TokenModule<br/>JWT ES256, JWKS, refresh z rotacją]
    sessions[SessionModule<br/>sesje, urządzenia]
    users[UserModule<br/>profil, awatar, RODO]
    billing[SubscriptionModule<br/>plany, limity, webhooki]
    sync[SyncModule<br/>protokół Chromium Sync]
    audit[AuditModule<br/>zdarzenia bezpieczeństwa]
    limits[RateLimitModule<br/>Redis, blokada kont]
  end
  auth --> tokens
  auth --> mfa
  auth --> webauthn
  auth --> sessions
  auth --> audit
  auth --> limits
  mfa --> audit
  webauthn --> audit
  sessions --> tokens
  users --> audit
  sync --> tokens
  billing --> users
```

### 3.2. nexus-cloud

```mermaid
flowchart LR
  subgraph cloud[nexus-cloud]
    files[FilesModule<br/>drzewo, wersje, kosz]
    uploads[UploadModule<br/>multipart, wznawianie]
    shares[ShareModule<br/>linki, uprawnienia, wygaśnięcie]
    backups[BackupModule<br/>kopie profilu]
    scan[ScanModule<br/>ClamAV, kwarantanna]
    storage[StorageModule<br/>S3, SSE]
    quota[QuotaModule<br/>limity z planu]
  end
  uploads --> storage
  uploads --> scan
  uploads --> quota
  files --> storage
  shares --> files
  backups --> uploads
```

### 3.3. nexus-copilot (assistant)

```mermaid
flowchart LR
  subgraph assistant[nexus-copilot]
    chat[ChatModule<br/>rozmowy, SSE]
    gateway[ModelGateway<br/>wybór, fallback, timeouty]
    providers[Adaptery ModelProvider<br/>OpenAI, Anthropic, Gemini, Ollama, OpenRouter]
    keys[ProviderKeyModule<br/>klucze użytkownika, szyfrowanie]
    docs[DocumentModule<br/>PDF, DOCX, tekst]
    quota2[UsageModule<br/>limity tokenów, kolejka]
  end
  chat --> gateway
  chat --> quota2
  docs --> gateway
  gateway --> providers
  gateway --> keys
```

### 3.4. Nexus One Browser (nakładka)

```mermaid
flowchart TB
  subgraph browserproc[Proces przeglądarki]
    identity[NexusAccountService<br/>logowanie, tokeny, dostawca tożsamości]
    syncsvc[SyncService Chromium<br/>adres Nexus, token Nexus]
    sidebar["Panele boczne Chromium<br/>asystent, Nexus, zakładki, lista czytelnicza<br/>szerokość, przypięcie, skróty"]
    ws[WorkspaceService<br/>grupy kart, sesje]
    cloudc["NexusSidebarPageHandler<br/>historia lokalna, chmura, notatki, kolekcje, ADR-0038"]
    asst[AssistantPageContext<br/>ekstrakcja treści na żądanie]
    upd[Updater Chromium<br/>serwer Omaha Nexus]
  end
  subgraph webui[Renderery WebUI nexus://]
    ntp[New Tab / Home]
    settings[Settings / Profile / Accounts]
    asstui[Assistant]
    cloudui[Panel Nexus<br/>historia, chmura, notatki, kolekcje]
    lists[History / Bookmarks / Downloads / Passwords / Collections / Workspaces / Extensions]
  end
  asstui -- Mojo --> asst
  cloudui -- Mojo --> cloudc
  sidebar --> cloudui
  sidebar --> asstui
  settings -- Mojo --> identity
  lists -- Mojo --> ws
  identity --> syncsvc
```

## 4. Przekroje

| Obszar | Rozwiązanie |
|---|---|
| Uwierzytelnianie między usługami | access token JWT (ES256) wydany przez `nexus-account`; usługi weryfikują podpis przez JWKS (`/.well-known/jwks.json`) z pamięcią podręczną i rotacją kluczy |
| Autoryzacja | zakresy w tokenie (`scope`): `account`, `sync`, `cloud`, `assistant`; plan i limity w roszczeniu `plan` |
| Błędy | RFC 9457 `application/problem+json` z polem `code` (stabilny kod domenowy) |
| Obserwowalność | pino JSON → stdout; OpenTelemetry OTLP (traces, metrics) → kolektor; identyfikator żądania `traceparent` |
| Konfiguracja | zmienne środowiskowe walidowane schematem `zod` przy starcie; brak wartości domyślnych dla sekretów |
| Sekrety | Kubernetes Secrets z szyfrowaniem etcd / zewnętrzny menedżer (Vault) — w kodzie tylko odczyt zmiennych |
| Szyfrowanie at rest | PostgreSQL na wolumenach szyfrowanych; pola wrażliwe (sekret TOTP, klucze dostawców AI, klucze prywatne JWT) szyfrowane AES-256-GCM kluczem z `NEXUS_DATA_ENCRYPTION_KEY` (koperta z identyfikatorem klucza — rotacja bez przestoju); S3 z SSE |
| Multi-region | region macierzysty użytkownika, repliki odczytu, `NEXUS_REGION` (ADR-0006) |
| Wersjonowanie API | prefiks `/v1`; zmiany łamiące tylko w nowej wersji; OpenAPI 3.1 w artefaktach |

## 5. Wdrożenie

```mermaid
flowchart LR
  dev[Deweloper] -->|PR| gh[GitHub Actions]
  gh -->|obrazy OCI| reg[Rejestr kontenerów]
  gh -->|pakiety przeglądarki| s3u[S3: pakiety aktualizacji]
  reg --> k8s[Kubernetes: Helm chart nexus-platform]
  s3u --> upd[update-server]
  k8s --> svc[Usługi Nexus]
```

Szczegóły: `nexus-infra/docs/deployment.md`.

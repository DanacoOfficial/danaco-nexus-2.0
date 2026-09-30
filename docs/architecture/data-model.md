# Model danych

Wszystkie identyfikatory to UUIDv7, czasy `timestamptz` (UTC). Każda usługa ma własną bazę; brak złączeń między bazami.

## nexus-account

```mermaid
erDiagram
  users ||--o{ user_identities : "logowanie zewnętrzne"
  users ||--o| totp_factors : "MFA"
  users ||--o{ recovery_codes : "kody zapasowe"
  users ||--o{ passkeys : "WebAuthn"
  users ||--o{ devices : ""
  users ||--o{ sessions : ""
  sessions ||--o{ refresh_tokens : "rodzina rotacji"
  devices ||--o{ sessions : ""
  users ||--o{ audit_events : ""
  users ||--o| subscriptions : ""
  organizations ||--o{ organization_members : ""
  users ||--o{ organization_members : ""
  organizations ||--o{ sso_connections : ""
  users ||--o{ email_tokens : "weryfikacja, reset"
  users ||--o{ data_exports : "RODO"
  families ||--o{ family_members : "ADR-0037"
  users ||--o| family_members : "co najwyżej jedna rodzina"
  families ||--o{ family_invitations : ""
  users ||--o| child_settings : "ustawienia dziecka"
  organizations ||--o| organization_browser_policies : "zasady Chromium"
  family_members {
    uuid family_id FK
    uuid user_id PK
    text role "parent, child"
  }
  family_invitations {
    text token_hash PK
    uuid family_id FK
    citext email
    text role
    timestamptz expires_at
    timestamptz accepted_at
  }
  child_settings {
    uuid user_id PK
    text mode "allowlist, blocklist"
    text_array allowed_sites
    text_array blocked_sites
    boolean safe_search
  }
  organization_browser_policies {
    uuid organization_id PK
    jsonb policies "podzbiór zasad Chromium"
  }
  users {
    uuid id PK
    citext email UK
    timestamptz email_verified_at
    citext username UK
    text password_hash "Argon2id, null gdy tylko SSO"
    text display_name
    text avatar_key "klucz obiektu w Cloud"
    text locale
    text home_region
    text status "active, locked, pending_deletion"
    int failed_login_count
    timestamptz locked_until
    timestamptz created_at
    timestamptz deleted_at
  }
  user_identities {
    uuid id PK
    uuid user_id FK
    text provider "google, microsoft, apple, github, oidc:org, saml:org"
    text subject
  }
  totp_factors {
    uuid user_id PK
    bytea secret_encrypted "AES-256-GCM"
    timestamptz confirmed_at
    bigint last_used_step "ochrona przed powtórzeniem"
  }
  recovery_codes {
    uuid id PK
    uuid user_id FK
    text code_hash
    timestamptz used_at
  }
  passkeys {
    uuid id PK
    uuid user_id FK
    bytea credential_id UK
    bytea public_key "COSE"
    bigint sign_count
    text[] transports
    boolean backup_eligible
    boolean backup_state
    text name
    timestamptz last_used_at
  }
  devices {
    uuid id PK
    uuid user_id FK
    text name
    text platform
    text client_version
    timestamptz last_seen_at
  }
  sessions {
    uuid id PK
    uuid user_id FK
    uuid device_id FK
    text auth_methods "pwd, otp, passkey, sso"
    inet ip
    text user_agent
    timestamptz last_seen_at
    timestamptz revoked_at
  }
  refresh_tokens {
    uuid id PK
    uuid session_id FK
    uuid family_id
    text token_hash UK "SHA-256"
    uuid replaced_by
    timestamptz expires_at
    timestamptz used_at
  }
  signing_keys {
    text kid PK
    text algorithm "ES256"
    jsonb public_jwk
    bytea private_key_encrypted
    timestamptz activated_at
    timestamptz retired_at
  }
  audit_events {
    uuid id PK
    uuid user_id FK
    text type
    inet ip
    jsonb details
    timestamptz created_at
  }
  subscriptions {
    uuid user_id PK
    text plan "free, plus, business"
    text status
    text provider_customer_id
    timestamptz current_period_end
  }
```

### Synchronizacja (moduł Sync w nexus-account)

```mermaid
erDiagram
  sync_accounts ||--o{ sync_entities : ""
  sessions ||--o{ browser_credentials : "przeglądarka (ADR-0023)"
  sync_accounts {
    uuid user_id PK
    text store_birthday "zmieniany przez CLEAR_SERVER_DATA"
    bigint version "licznik wersji encji konta"
    bytea keystore_key_encrypted "AES-256-GCM"
  }
  sync_entities {
    uuid user_id PK
    text id PK "<numer_pola>_<id>"
    int data_type_id "numer pola EntitySpecifics"
    bigint version
    text parent_id
    text name
    text server_tag "encje stałe"
    text client_tag_hash
    text originator_cache_guid
    text originator_client_item_id
    bigint ctime
    bigint mtime
    boolean deleted
    boolean folder
    boolean permanent
    boolean encrypted
    bytea specifics "nieprzezroczyste bajty; typy wrażliwe wyłącznie zaszyfrowane (ADR-0022)"
    bytea unique_position
    bytea collaboration
  }
  browser_credentials {
    uuid id PK
    uuid session_id FK
    text token_hash UK "SHA-256"
    timestamptz last_used_at
  }
```

## nexus-cloud

```mermaid
erDiagram
  nodes ||--o{ nodes : "folder"
  nodes ||--o{ file_versions : ""
  nodes ||--o{ shares : ""
  uploads ||--o{ upload_parts : ""
  nodes {
    uuid id PK
    uuid owner_id
    uuid parent_id FK
    text name
    text kind "folder, file"
    uuid current_version_id
    bigint size
    timestamptz trashed_at
    timestamptz updated_at
  }
  file_versions {
    uuid id PK
    uuid node_id FK
    text object_key
    bigint size
    text sha256
    text content_type
    text scan_status "pending, clean, infected, error"
    timestamptz created_at
  }
  uploads {
    uuid id PK
    uuid owner_id
    uuid parent_id
    uuid target_node_id "nowa wersja istniejącego pliku"
    text name
    bigint size
    int part_size
    text s3_upload_id
    text status "open, completing, completed, aborted"
    timestamptz expires_at
  }
  upload_parts {
    uuid upload_id PK
    int part_number PK
    text etag
    bigint size
  }
  shares {
    uuid id PK
    uuid node_id FK
    text token_hash UK
    text permission "view, download"
    text password_hash
    timestamptz expires_at
    timestamptz revoked_at
  }
  backups {
    uuid id PK
    uuid owner_id
    text device_name
    text profile_name
    uuid node_id FK
    timestamptz created_at
  }
```

## nexus-copilot (assistant)

```mermaid
erDiagram
  conversations ||--o{ messages : ""
  conversations {
    uuid id PK
    uuid user_id
    text title
    text provider
    text model
    text system_prompt
    timestamptz created_at
    timestamptz updated_at
    timestamptz deleted_at
  }
  messages {
    uuid id PK
    uuid conversation_id FK
    text role "user, assistant, system"
    text content
    text provider
    text model
    int input_tokens
    int output_tokens
    text finish_reason
    timestamptz created_at
  }
  provider_keys {
    uuid user_id PK
    text provider PK
    bytea key_encrypted
    text key_hint "ostatnie 4 znaki"
    timestamptz created_at
  }
  usage_daily {
    uuid user_id PK
    date day PK
    bigint input_tokens
    bigint output_tokens
    int requests
  }
```

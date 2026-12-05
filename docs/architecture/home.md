<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/home.md -->
<!-- Responsibility:   Documents home.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus Home (`home`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/home.md` (para: plan wykonawczy `home` (poza repozytorium)) |
| Składnik | `home` — Nexus Home: konto, panel startowy, ustawienia wspólne, przełącznik aplikacji, ekrany logowania `/zaloguj*`; część `panel-konta` aplikacji `nexus-home` (`docs/architecture/overview.md`, rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”) |
| Repozytorium | `nexus-home/kod/panel-konta` (repozytorium wewnętrzne aplikacji `nexus-home`; w `repozytorium danaco-nexus-2.0` jako `nexus-home/` przez git subtree); zamek ekosystemu `components.lock.json` w `materialy/potok/wydania/ecosystem/`, E2E przekrojowe w `repozytorium/testy-e2e` |
| Pozycja w tabeli składników | `n = 0` (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”); blok portów 9200–9209 |
| Warstwa | fundament (warstwa 1): Nexus Home, tożsamość, platforma, płatności, system projektowy, witryna, migracja |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów, kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi i rejestr pakietów. Kontraktów nie powtarza się tutaj; tabela podaje wyłącznie wartości tego składnika.

| Element | Wartość dla `home` |
|---|---|
| Identyfikator kodu, pozycja `n` | `home`, 0 |
| Repozytorium | `nexus-home/kod/panel-konta` — część aplikacji `nexus-home`, wydawanej w całości (`docs/architecture/overview.md`, rozstrzygnięcie „Wydanie całej aplikacji”) |
| Porty produkcji | 9200 HTTP (BFF, trasy publiczne `/api/home/v1/*`, `/health/*`), 9201 wewnętrzny (`/api/home/v1/internal/*`, `/metrics`), 9202 i 9203 — procesy `notifier@1` i `notifier@2` centrum powiadomień (`docs/adr/0007-notifications.md`) |
| Porty przedsionków | przedsionek składnika 9205 / 9206, przedsionek ekosystemu 9207 / 9208; `notifier` w obu przedsionkach z puli 9460–9499 |
| Konta, bazy, Valkey | `nexus-home`, `nexus-home-test`, `nexus-home-przedsionek`; bazy `nexus_home`, `nexus_home_test`, `nexus_home_przedsionek`; role `nexus_home_app`, `nexus_home_migrator`; klucze `home:*` |
| Jednostki | `danaco-nexus-home`, `danaco-nexus-home-events`, `danaco-nexus-home-notifier@1`, `@2`, `danaco-nexus-home-migracje` (warianty `-test`, `-przedsionek`) |
| Hosty (wariant poddomen) | `home.danaco-nexus.pl`, `home.test.danaco-nexus.pl`, `home.przedsionek.danaco-nexus.pl`; ekran `/zaloguj` zawsze na hoście wystawcy |
| Tokeny | `aud` = `nexus-home`; zakresy `nexus.home.read`, `nexus.home.write`; zakres wewnętrzny `nexus.home.internal`; klienci `nexus-home-web`, `nexus-home-service` |
| Zdarzenia | wydawca `home.*` (strumień `nexus:events:home`); grupy odbiorcze `home.events`, `home.notifier` |

Numeracja rozdziałów jest wspólna dla pary plików: rozdziały „Rola, zakres Free/Premium i ochrona danych”, „Architektura”, „Rejestr decyzji i sprawy do decyzji właściciela” i „Styki” są w tym pliku, rozdział „Plan wykonawczy” — w plan wykonawczy `home` (poza repozytorium). Kroki planu mają identyfikatory `home.01` … `home.17`; kroki innych planów zapisuje się `<składnik>.<numer>` (`docs/architecture/overview.md` rozdz. 0.5).

## 1. Rola, zakres Free/Premium i ochrona danych

### 1.1 Rola

Nexus Home jest aplikacją konta całego ekosystemu. Dla klienta: rejestracja i logowanie (ekrany `/zaloguj*` podawane na hoście wystawcy, kod w `nexus-home/kod/panel-konta/apps/home-login`), panel startowy z kaflami aplikacji z rejestru, ustawienia wspólne (motyw, język, strefa czasowa, aplikacja startowa), urządzenia, bezpieczeństwo konta, plan i płatności (widok nad `nexus-billing`), eksport i usunięcie konta, udostępnianie (`POST /share-target`). Dla ekosystemu: kontekst powłoki dla każdej aplikacji (`GET /api/<id>/v1/shell/context`, wewnętrznie `GET /api/home/v1/internal/accounts/{sub}/shell-context`), rejestr aplikacji i rozszerzeń składany w budowie głównej; wersje aplikacji przypina zamek ekosystemu `components.lock.json` w `materialy/potok/wydania/ecosystem/`.

### 1.2 Zakres Free i Premium

| Obszar | Free | Premium |
|---|---|---|
| Konto, logowanie, MFA, urządzenia | pełne | pełne |
| Panel startowy | kafle 10 aplikacji Free; usługi Premium jako kafle `locked` z odsyłaczem do zakupu | kafle aplikacji Free i usług Premium; karta `home.dashboard.agent` (punkt `dashboard_card`, dostarcza `agent-nexus`) |
| Ustawienia wspólne i ustawienia aplikacji | pełne | pełne |
| Plan i płatności | podgląd planu Free, zakup Premium (Stripe przez `nexus-billing`) | zarządzanie subskrypcją, Nexus Wallet, kredyty |
| Funkcje AI | brak (Free bez AI) — Nexus Home nie zawiera kodu AI | karta agenta i działania z `extensions.json` usług Premium |

Rejestr aplikacji: pola `product_name`, `summary`, `required_scope`, `category`; `status` ∈ {`available`, `planned`}; stan kafla `state` ∈ {`available`, `locked`, `maintenance`, `hidden`}. Motyw `theme` ∈ {`system`, `light`, `dark`}; `amoled` to wariant urządzenia; klucz `localStorage` `nexus:preferences`. Rejestracja z witryny: `GET {home}/api/home/v1/auth/login?screen=register&plan=&tier=&app=&source=&return_to=`; powrót klienta `{home}/api/home/v1/auth/callback`; ekrany `/zaloguj/rejestracja`, `/zaloguj/mfa`, `/zaloguj/zgoda`, `/zaloguj/potwierdzenie`, `/zaloguj/odzyskiwanie`, `/zaloguj/nowe-haslo`, `/zaloguj/blad`.

### 1.3 Bezpieczeństwo i RODO w skrócie

- Usunięcie konta rozpoczyna Nexus Home (`POST /api/identity/v1/me/deletion` z ekranu „Usuń konto”, świeże uwierzytelnienie, słowo `USUWAM`); Nexus Home jako odbiorca `identity.account.deleted` usuwa profil, preferencje, ustawienia aplikacji, układ kafli, stan wdrożenia, powiadomienia i udostępnienia, a potem potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/home`.
- Eksport: Nexus Home uruchamia `POST /api/identity/v1/me/exports` i jako składnik zapisuje własną część `PUT /api/identity/v1/internal/exports/{id}/parts/home`.
- Sesja BFF `nexus-home-web` (poufny, `private_key_jwt`), ciasteczko `__Host-nexus_home_session`, ochrona CSRF `X-Nexus-Request: 1` + `Origin`; Nexus Home nie przechowuje haseł ani tokenów dostawcy.

Co Nexus Home przejmuje z obecnych projektów — rozdział „Stan wyjściowy i przypisanie istniejącego kodu” (kod Nexus AI i Nexus Mail z przypisaniem „przechodzi / wydzielić / zbudować / wygasić”).

## 2. Architektura

### 2.1 Cel i miejsce w ekosystemie

Nexus Home jest pierwszym ekranem każdego użytkownika i odpowiada na pytanie ze zlecenia: „Co dostaję po założeniu konta?”. Aplikacja:

1. prowadzi ekran interakcji logowania i rejestracji `/zaloguj` (logowanie hasłem, passkey, kontem zewnętrznym i SSO organizacji, wyzwanie MFA, zgoda, rejestracja, potwierdzenie adresu, odzyskiwanie hasła) — logika i dane należą do `nexus-identity` (decyzja `docs/architecture/identity.md`: ekran logowania i rejestracji jako kod `nexus-home`), Nexus Home dostarcza wyłącznie interfejs (`apps/home-login`);
2. pokazuje i pozwala zmienić dane konta (profil), wspólne preferencje ekosystemu (w tym język i strefę czasową) i ustawienia poszczególnych aplikacji;
3. daje ekrany bezpieczeństwa konta (hasło, drugi składnik, passkeys, konta zewnętrzne, sesje i urządzenia) — dane i operacje należą do `nexus-identity`;
4. prowadzi ekran „Plan i płatności” (`features/plan`) na API `nexus-billing` — jedyna ścieżka zakupu i zmiany planu w ekosystemie;
5. prowadzi przepływy interfejsu eksportu i usunięcia konta (procedury koordynuje `nexus-identity`);
6. wyświetla panel startowy z kafelkami 10 aplikacji Free i sekcją Nexus Premium (w Free nieaktywną, bez jakiegokolwiek wywołania AI);
7. jest osadzona w powłoce nawigacji z `nexus-design` i dostarcza powłokom wszystkich aplikacji dane konta: sama przez `GET /api/home/v1/shell/context`, innym BFF przez `GET /api/home/v1/internal/accounts/{sub}/shell-context`.

Budowę główną — zamek ekosystemu `components.lock.json` (`materialy/potok/wydania/ecosystem/`), `obserwacja.toml` i `registry/` (wynik budowy, `materialy/potok/wydania/ecosystem/<wersja>/`, `docs/architecture/overview.md`, rozstrzygnięcie „Nazwy w kodzie i układ wnętrza repozytoriów”, pkt 5) oraz E2E przekrojowe (`repozytorium/testy-e2e`) — opisuje `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna” (styk `docs/architecture/platform.md`, ta sama część, rozdział „Styki części W z innymi składnikami”, wiersz `home`); żaden z tych elementów nie leży w `nexus-home/kod`. Ten dokument obejmuje wyłącznie kod aplikacji Nexus Home (`nexus-home/kod/panel-konta`).

### 2.2 Stan wyjściowy i przypisanie istniejącego kodu

Dziś funkcje konta są rozproszone w trzech miejscach Nexus AI (portal klienta pod `/portal/konto` z ekranami logowania i rejestracji, moduł „Ustawienia” `/m/ustawienia`, moduł „Urządzenia”, widoki płatności `frontend/src/platnosci`) i w Nexus Mail (`apps/account-center`, Next.js 16 na porcie 13101, z panelem bezpieczeństwa korzystającym z `nexus-mail-accounts` przez `/v1/me/*`). Preferencje konta istnieją jako jeden dokument JSON na konto w tabeli `ustawienia_konta` (`models/ustawienia.py`), z wykazem dozwolonych kluczy `POLA` (`konto.py`, w. 44–53: `motyw` ∈ {`system`, `dark`, `light`} domyślnie `dark`, `ograniczony_ruch`, `wysylka` ∈ {`enter`, `ctrl-enter`}, `modul_startowy` domyślnie `chat`, `glos`) i kopią w `localStorage` (`preferencje.ts`, klucz `nexus:preferencje`). Ekrany konta portalu przyjmują dziś parametry `?widok=rejestracja|odzyskiwanie`, `?next=`, `?token=` (nowe hasło) i `?potwierdzenie=` (potwierdzenie adresu) — `Konto.tsx` w. 56–62, 87–99.

Oznaczenia kolumny „Decyzja”: **przenieść** — kod przechodzi do `nexus-home` z dostosowaniem; **wydzielić** — część pliku przechodzi do `nexus-home`, reszta do innego składnika; **inny składnik** — w całości poza Nexus Home; **od nowa** — w Nexus Home budowane od zera, istniejący kod jest tylko specyfikacją zachowania; **wygasić** — kod zostaje w Nexus AI do przełączenia i jest usuwany w ramach migracji (migracja z Nexusa 1.0 — poza planem 2.0).

#### 2.2.1 Nexus AI — backend

| Ścieżka źródłowa | Co robi dziś | Decyzja | Miejsce docelowe |
|---|---|---|---|
| `backend/nexus/api/modules/konto.py` `GET /api/konto` (w. 106–130) | profil zalogowanego: nazwa, e-mail, firma, plan, gość, potwierdzenie adresu | przenieść | `apps/home-api/home_api/profile/routes.py` — `GET /api/home/v1/me`; nazwa i e-mail z `GET /api/identity/v1/me`, firma i awatar z `account_profile`, język i strefa z `shared_preferences`; plan z kontekstu powłoki (rozdział „Trasy REST Nexus Home”) |
| `konto.py` `PATCH /api/konto` (w. 133–148) | zmiana nazwy wyświetlanej i firmy | wydzielić | ekran — `apps/home-web/src/features/profile/ProfileForm.tsx`; nazwa — `PATCH /api/identity/v1/me`; firma — `account_profile.company` w Nexus Home (dane nabywcy dla `nexus-billing` przez `home.profile.changed`); limity 120/200 znaków (`konto.py` w. 97–98) zachowane w walidacji BFF |
| `konto.py` `POST /api/konto/haslo` (w. 151–198) | zmiana hasła, koniec pozostałych sesji, cofnięcie haseł aplikacji chmury, wiadomość „hasło zmienione” | inny składnik + ekran | logika — `nexus-identity` `POST /api/identity/v1/me/password` (`docs/architecture/identity.md`, naprawa audytu 06 „zmiana hasła nie unieważnia kluczy urządzeń”); ekran — `apps/home-web/src/features/security/PasswordForm.tsx` |
| `konto.py` `GET/PUT /api/konto/preferencje` (w. 201–224), `POLA`, `_oczysc` | dokument preferencji z walidacją kluczy | przenieść i rozdzielić | `motyw` — `shared_preferences.theme`, `ograniczony_ruch` — `reduced_motion`, `modul_startowy` — `start_app` (odwzorowanie wartości w rozdziale „Odwzorowanie `ustawienia_konta` i `portal_users.company` przy migracji (wejście dla poza planem 2.0)”); `wysylka`, `glos` — `app_settings` aplikacji `ai` (Premium); walidacja wykazem — schemat JSON (`preferences/schema.py`, `app_settings_schema`) |
| `konto.py` `GET /api/konto/sesje`, `POST /sesje/zakoncz-pozostale` (w. 227–267) | lista zalogowanych przeglądarek, wylogowanie pozostałych | inny składnik + ekran | dane i operacje — `nexus-identity` `GET /api/identity/v1/me/sessions`, `POST …/sessions/revoke-others`; ekran — `features/devices/SessionsList.tsx` |
| `konto.py` `GET /api/konto/eksport` (w. 270–300) | profil, preferencje i spis rozmów w JSON (RODO art. 20) | od nowa | koordynacja eksportu — `nexus-identity` (rozstrzygnięcie „Eksport danych”: `identity.account.export_requested` — części — `identity.account.export_ready`); w Nexus Home: przepływ interfejsu `features/privacy/ExportFlow.tsx` i budowa części `home` w `home_api/account/export_part.py`; spis rozmów — część eksportu `nexus-ai`/`nexus-memory` (usługi Premium, `docs/adr/0013-security-and-gdpr.md`) |
| `backend/nexus/api/modules/urzadzenia.py` `GET/POST/DELETE /api/urzadzenia` | klucze urządzeń `nxd_…`, urządzenia OIDC Nexus One, cofanie z końcem sesji okna i hasła aplikacji chmury | inny składnik + ekran | dane, wydawanie i cofanie — `nexus-identity` `GET/PATCH/DELETE /api/identity/v1/me/devices*`, `POST /api/identity/v1/me/device-keys` (`docs/architecture/identity.md`); lista i cofanie w interfejsie — `features/devices/DevicesList.tsx` |
| `backend/nexus/models/ustawienia.py` (`ustawienia_konta`: `owner_id` PK, `dane` JSON, `updated_at`) | jeden wiersz preferencji na konto | przenieść (dane) | tabele `nexus_home.shared_preferences` i `nexus_home.app_settings` (rozdział „Model danych”); skrypt (migracja z Nexusa 1.0 – poza planem 2.0) według odwzorowania z rozdziału „Odwzorowanie `ustawienia_konta` i `portal_users.company` przy migracji (wejście dla poza planem 2.0)” |
| `backend/nexus/models/portal.py` `portal_users` (w. 70–85: `id`, `email`, `name`, `company`, `plan`, `email_confirmed_at`, `last_login_at`) | konto klienta | wydzielić | konto, `email`, `name`, potwierdzenie — `nexus-identity` (migracja z Nexusa 1.0 — poza planem 2.0); `company` — `nexus_home.account_profile.company`; `plan` — `nexus-billing` |
| `backend/nexus/api/modules/portal.py` router `konto` `/api/portal/konto/*` (w. 54, 660–949): `rejestracja`, `logowanie`, `wylogowanie`, `ja`, `sesja`, `profil`, `haslo`, `usuniecie`, `potwierdzenie`, `odzyskiwanie` | konto klienta portalu | inny składnik + ekran | logika — `nexus-identity` (`/api/identity/v1/registrations*`, `/sessions*`, `/password-resets*`, `/me*`); ekrany rejestracji, logowania, potwierdzenia, odzyskiwania — `apps/home-login/src/screens/` (rozdział „Ekran logowania `/zaloguj`”); `profil` — `features/profile`; `usuniecie` (w. 818–869: hasło, słowo potwierdzenia, 409 przy opłacanym planie, `usun_dane_konta`) — procedura `POST /api/identity/v1/me/deletion`, przepływ interfejsu `features/account/DeleteAccountFlow.tsx` |
| `backend/nexus/usuwanie_konta.py` `usun_dane_konta` (w. 76) | kasuje rozmowy, pliki, wiedzę, strony, projekty, skrzynki, kalendarze, chmurę | inny składnik | odbiorcy `identity.account.deleted` w każdym składniku (rozstrzygnięcie „Usunięcie konta”); w Nexus Home konsument `home_api/events/consumers.py` kasuje dane Home i potwierdzają w `nexus-identity` |
| `backend/nexus/api/modules/push.py` `/api/push/*` | subskrypcje Web Push przeglądarki | przenieść (moduł rozwiązania „Powiadomienia w ekosystemie Nexus”) | moduł `home_api/notifications` w `nexus-home` (rozdział „Centrum powiadomień”, `docs/adr/0007-notifications.md`); dane `push_subscriptions` przenosi skrypt migracji (migracja z Nexusa 1.0 — poza planem 2.0) do tabeli `notification_devices` |
| `backend/nexus/oidc/klienci.py` (`ZAKRESY`, `KLIENCI`) | dwa klienty publiczne Nexus One, zakresy `nexus.sync`, `nexus.assistant`, … | inny składnik | `nexus-identity` (`clients/clients.json`); Nexus Home zgłasza tam klientów `nexus-home-web` i `nexus-home-service` (rozdział „Klienci OIDC i zakresy”) |
| `backend/nexus/platnosci/*` (`klient.py`, `plany.py`, Stripe, kredyty, Grupa) | logika płatności | inny składnik | `nexus-billing` (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”); Nexus Home woła jego API przez pakiet `nexus-billing-client` (`docs/architecture/overview.md`, załącznik „Rejestr pakietów”) — bez kopii logiki |

#### 2.2.2 Nexus AI — frontend

| Ścieżka źródłowa | Co robi dziś | Decyzja | Miejsce docelowe |
|---|---|---|---|
| `frontend/src/modules/ustawienia/index.tsx` sekcje „Konto” (w. 123–259), „Wygląd i ruch” (265–293), „Praca” (327–353), „Bezpieczeństwo i dane” (500–525) | ustawienia konta | wydzielić | `apps/home-web/src/features/profile/`, `features/preferences/AppearanceSection.tsx`, `features/preferences/StartAppSection.tsx`, `features/preferences/LanguageRegionSection.tsx`, `features/security/`, `features/privacy/` |
| `ustawienia/index.tsx` sekcje „Edytor kodu” (301–308), „Rozmowa głosowa” (385–416), „Co nowego” (559–580), „Pozostałe ustawienia” (599–614) | ustawienia funkcji Nexus AI | inny składnik | `nexus-ai` / `nexus-workspace` (usługi Premium) jako ustawienia aplikacji zapisywane przez `PATCH /api/home/v1/apps/{app_id}/settings`; „Co nowego” — witryna lub centrum pomocy (rozwiązanie „Wsparcie i eksploatacja”) |
| `ustawienia/index.tsx` sekcja „Powiadomienia” (446–457) | Web Push tej przeglądarki | wydzielić | preferencje powiadomień (rozdział „Synchronizacja ustawień”) — `features/preferences/NotificationsSection.tsx`; subskrypcja kanału — komponent rozwiązania „Powiadomienia w ekosystemie Nexus” |
| `ustawienia/__tests__/Naglowek.test.tsx`, `EdytorKodu.test.tsx` | testy | przenieść / inny składnik | nagłówek — `apps/home-web/src/features/settings/__tests__`; edytor — usługi Premium |
| `frontend/src/modules/urzadzenia/DevicesPage.tsx` (436 w.), `Qr.tsx`, `index.tsx` | lista urządzeń, cofanie, formularz kluczy, instalatory | wydzielić | lista i cofanie — `features/devices/DevicesList.tsx`; formularz wydawania kluczy `nxd_` — `features/devices/DeviceKeyDialog.tsx` na `POST /api/identity/v1/me/device-keys` wyłącznie do wygaszenia kluczy `nxd_` (warunek `docs/architecture/identity.md` rozdz. B.4), potem usunięty; instalatory i kod QR — strona `/download` witryny (`docs/architecture/website.md`) i rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” |
| `frontend/src/preferencje.ts` (117 w.) | preferencje: kopia lokalna, zapis optymistyczny, zdarzenie `nexus:preferencje-zmiana`, ograniczony ruch | przenieść | `packages/preferences-client/src/` — pakiet npm `@nexus/preferences-client` dla wszystkich aplikacji (rozdział „Jak aplikacje czytają i zapisują ustawienia”); `ograniczonyRuch`, `zastosujRuch` — tamże |
| `frontend/src/theme.ts` (56 w.) | wybór motywu w `localStorage` | inny składnik | **jedno miejsce:** `nexus-design` `packages/shell/src/theme.ts`, eksport `@nexus/design-shell/theme` (`docs/architecture/design.md`, rozdział „Model danych”, zmiana `.dark` — `data-theme`, skrypt `theme-boot.js`); `@nexus/preferences-client` ponownie eksportuje `applyTheme` i nie ma własnego `theme.ts` |
| `frontend/src/portal/strony/Konto.tsx` (846 w.): widoki logowanie, rejestracja, odzyskiwanie, nowe hasło, potwierdzenie adresu (w. 187–440) | ekrany konta klienta portalu | przenieść (do Nexus Home) | `apps/home-login/src/screens/` — `LoginScreen.tsx`, `RegisterScreen.tsx`, `RecoverScreen.tsx`, `NewPasswordScreen.tsx`, `VerifyEmailScreen.tsx` (rozdział „Ekran logowania `/zaloguj`”) na komponentach `@nexus/design-react/auth`; wywołania przepisane z `portalApi.konto.*` na `/api/identity/v1/*`; zachowanie „potwierdzenie bez wypełniania pól idzie na serwer od razu” (w. 381) i „klient z wezwania zakupu trafia od razu do rejestracji” (w. 87) przechodzi jako wymaganie |
| `Konto.tsx` „Dane konta” (w. 480), „Zmiana hasła” (538), „Usunięcie konta” (601), „Dostęp” (735) | profil, hasło, usunięcie | przenieść | `features/profile/ProfileForm.tsx`, `features/security/PasswordForm.tsx`, `features/account/DeleteAccountFlow.tsx`; zachowanie „po usunięciu zastąp karty potwierdzeniem” (komentarz w. 3–6, 651) przechodzi jako wymaganie |
| `frontend/src/portal/strony/konto.test.tsx` (312 w.), `zgoda.test.tsx` | testy konta i zgody regulaminu | przenieść | przypadki logowania, rejestracji, zgody regulaminu, odzyskiwania, potwierdzenia — `apps/home-login/src/screens/__tests__`; profilu, hasła, usunięcia — `apps/home-web/src/features/{profile,security,account}/__tests__`; przypadki serwerowe (kody odpowiedzi) — testy API `nexus-identity` |
| `frontend/src/portal/strony/PanelKlienta.tsx` (163 w.): karty „Subskrypcja”, „Konto”, „Skróty” | panel klienta portalu | przenieść | „Subskrypcja” — `features/dashboard/PlanCard.tsx` (dane z kontekstu powłoki, odsyłacz do `/billing`); „Konto” — `features/profile/AccountCard.tsx`; „Skróty” — zastąpione kafelkami panelu startowego `features/dashboard/` |
| `frontend/src/portal/api.ts` `portalApi.konto.*` (w. 156–193) | klient API konta portalu | od nowa | `apps/home-web/src/lib/api/home.ts` (klient `/api/home/v1/*`), `apps/home-login/src/lib/identity-api.ts` (klient tras interakcji `/api/identity/v1/*`, pakiet `@nexus/identity-client`), `lib/api/problems.ts` (RFC 9457) |
| `frontend/src/portal/dane.ts` (hook `Zasob<T>`: wczytywanie, błąd, odświeżenie) | wzorzec stanów | przenieść | `apps/home-web/src/lib/resource.ts` |
| `frontend/src/portal/ui.tsx` (karty, formularze, komunikaty) | elementy interfejsu portalu | inny składnik | `nexus-design` (`@nexus/design-react`, `docs/architecture/design.md`); Nexus Home używa komponentów pakietu |
| `frontend/src/portal/Portal.tsx`, `trasy.ts`, `seo.ts`, `tresc*.ts`, `okladki.ts`, `sprzedawca.ts`, `strony/{Glowna,Oferta,Funkcje,Narzedzia,Zastosowania,Cennik,Kontakt,Dokumentacja,ListaWpisow,Wpis,Szukaj,Regulamin,Prywatnosc,Cookies,Rozwijany,wstepy}`, `NieZnaleziono.tsx` i ich testy | treści i strony publiczne portalu | inny składnik | `nexus-website` (`docs/architecture/website.md`) |
| `frontend/src/portal/strony/PanelAdministratora.tsx` (408 w.), `panel-administratora.test.tsx` | zarządzanie treścią, wiadomości, klienci | inny składnik | panel operatora `nexus-platform` (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”) i redakcja treści witryny (`docs/architecture/website.md`) |
| `frontend/src/platnosci/MojaSubskrypcja.tsx`, `StanPlanu.tsx`, `PasekPlanu.tsx`, `Plany.tsx`, `Kredyty.tsx`, `ZgodyPrzedKasa.tsx`, `api.ts` i testy | widoki planu i płatności | **przenieść**  | `apps/home-web/src/features/plan/`: `PlanPage.tsx` (z `MojaSubskrypcja.tsx`), `PlanStatus.tsx` (z `StanPlanu.tsx`), `PlanBar.tsx` (z `PasekPlanu.tsx`, używany też w `PlanCard`), `PlanPicker.tsx` (z `Plany.tsx`), `CreditsSection.tsx` (z `Kredyty.tsx`), `ConsentsBeforeCheckout.tsx` (z `ZgodyPrzedKasa.tsx`: `accept_terms`, `immediate_performance`), `plan-api.ts` (z `api.ts`, przepisany na `/api/home/v1/plan/*`), testy — `features/plan/__tests__`; `packages/billing-ui` w `nexus-billing` nie powstaje |
| `frontend/src/platnosci/Grupa.tsx` | członkowie i zaproszenia dzisiejszej Grupy | wygasić | widok miejsc wygasa (plan grupowy nie istnieje, `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); członkowie organizacji Business — `nexus-workspace` (`GET /api/home/v1/plan/group/seats` nie powstaje); członkowie, role i zaproszenia — `nexus-workspace` (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, decyzja „Organizacje Business”, usługi Premium) |
| `frontend/src/shell/EkranStartowy.tsx`, `ModuleNav.tsx`, `Paleta.tsx` | ekran uruchomienia, nawigacja modułów, paleta poleceń | inny składnik | `nexus-design` (`@nexus/design-shell`, `docs/architecture/design.md`); Nexus Home używa ekranu uruchomienia z pakietu |
| `frontend/src/modules/registry.ts`, `metadane.tsx` | rejestr modułów Nexus AI (`/m/<id>`, leniwe ładowanie) | wzorzec | wzorzec leniwego ładowania sekcji w `apps/home-web/src/app/routes.tsx`; rejestr aplikacji ekosystemu to dane `docs/architecture/overview.md` (`registry/apps.json`) |
| cel udostępniania PWA `/share-target` (manifest PWA Nexus AI) | przyjęcie plików i tekstu z systemu do rozmowy | od nowa | `POST /share-target` w BFF Home i ekran `features/share/ShareTargetPage.tsx` z wyborem miejsca (Nexus Cloud, Nexus Mail; Agent Nexus tylko w Premium) — przekierowanie 308 ze starego adresu wykonuje (migracja z Nexusa 1.0 – poza planem 2.0) |

#### 2.2.3 Nexus Mail

| Ścieżka źródłowa | Co robi dziś | Decyzja | Miejsce docelowe |
|---|---|---|---|
| `nexus-mail/apps/account-center/src/components/security-panel.tsx` (231 w.) + `security-panel.test.tsx` (118 w.) | TOTP (rozpoczęcie, potwierdzenie, wyłączenie), kody zapasowe, lista urządzeń i cofnięcie | przenieść (zachowanie i testy jako specyfikacja) | `apps/home-web/src/features/security/TwoFactorSection.tsx`, `BackupCodesDialog.tsx`, `features/devices/DevicesList.tsx`; przepisane na stos React 19 + Vite i komponenty `@nexus/design-react` |
| `account-center/src/server/security.ts` (90 w.) + `security.test.ts` | wywołania `/v1/me/mfa`, `/mfa/totp`, `/mfa/totp/confirm`, `/mfa/totp/disable`, `/mfa/backup-codes`, `/devices`, `/devices/{id}` z tokenem `urn:nexus:accounts`; przekazanie `type` i `title` z RFC 9457 | przenieść (wzorzec) | `apps/home-api/home_api/security/` na pakiecie `nexus-identity-client` — te same operacje na `nexus-identity` `/api/identity/v1/me/*` (`docs/architecture/identity.md`, rozdział „API `/api/identity/v1/me` — konto zalogowanego”) |
| `account-center/src/server/handlers.ts` `securityRoute` (w. 170), `rate-limit.ts` (28 w.) | trasa bezpieczeństwa, limit żądań | przenieść (wzorzec) | `home_api/security/routes.py`, `home_api/rate_limit.py` (Valkey) |
| `account-center/src/components/{mailbox-manager,alias-editor,domain-wizard,group-manager}.tsx`, `server/mailboxes.ts`, trasy `api/mailboxes`, `api/domains`, `api/groups`, `api/availability` | skrzynki, aliasy, domeny, grupy pocztowe | inny składnik | `nexus-mail` — ustawienia poczty są ustawieniami aplikacji Mail; Nexus Home linkuje do nich z kafelka Mail |
| `account-center/src/app/auth/{login,callback,logout}/route.ts`, `src/proxy.ts` | logowanie BFF do Nexus Accounts | od nowa | `home_api/auth/` na kliencie `nexus-home-web` dostawcy `nexus-identity` |
| `nexus-mail/packages/bff/src/session.ts` (148 w.), `crypto.ts` (39 w.), `csp.ts` (32 w.), `oidc.ts` (152 w.) | sesja BFF w Valkey (klucz sesji, zaszyfrowane tokeny, odświeżanie 30 s przed wygaśnięciem — `REFRESH_MARGIN_MS`), nagłówki CSP | przenieść (wzorzec, przepisanie na Python) | `home_api/auth/session.py`, `home_api/auth/crypto.py`, `home_api/security_headers.py` |
| `account-center/src/i18n/messages.ts` | teksty interfejsu | od nowa | `apps/home-web/src/i18n/pl.ts`, `en.ts`; `apps/home-login/src/i18n/pl.ts`, `en.ts` (pl domyślny) |
| `account-center` jako całość (Next.js 16, port 13101) | centrum konta poczty | wygasić | po przełączeniu adres centrum konta przekierowuje na Nexus Home `/security` albo ustawienia Mail; kolejność w (migracja z Nexusa 1.0 – poza planem 2.0) |

#### 2.2.4 Podsumowanie

| Kategoria | Elementy |
|---|---|
| Przechodzi do `nexus-home` | ekrany logowania, rejestracji, potwierdzenia adresu, odzyskiwania i nowego hasła z `Konto.tsx` (w. 187–440) i ich testy ( — `apps/home-login`); ekrany profilu, hasła i usunięcia z `Konto.tsx`; widoki planu i płatności z `frontend/src/platnosci` ( — `features/plan`); preferencje i ich walidacja wykazem; `preferencje.ts` ( — `@nexus/preferences-client`); karty `PanelKlienta.tsx`; panel bezpieczeństwa i testy z `account-center`; wzorzec sesji BFF i CSP z `packages/bff`; kolumna `portal_users.company` ( — `account_profile.company`) |
| Do wydzielenia z Nexus AI | `konto.py` (profil — Home + identity, hasło i sesje — identity, eksport — identity + część Home), `ustawienia/index.tsx` (sekcje konta — Home, sekcje funkcji — usługi Premium), `DevicesPage.tsx` (lista — Home, wydawanie — identity), `Grupa.tsx` (wygasa; członkowie organizacji Business — `nexus-workspace`), `portal_users` (konto — identity, firma — Home) |
| Do innych składników (bez kopii w Home) | `theme.ts` — `@nexus/design-shell/theme`, `backend/nexus/platnosci/*` — `nexus-billing`, `portal_users` (bez `company`) — `nexus-identity` |
| Od nowa | BFF `home-api`, tabele Home, kontekst powłoki `/api/home/v1/shell/context` i jego wersja wewnętrzna, flaga przerwy technicznej aplikacji, panel startowy z sekcją Premium i punktem rozszerzenia, rejestr zdarzeń punktów Premium, synchronizacja preferencji (API, zdarzenia, pakiet klienta), część eksportu `home`, odbiorca usunięcia konta, stan wdrożenia konta, trasa rejestracji z witryny, cel udostępniania |
| Wygasić | moduł „Ustawienia” i „Urządzenia” Nexus AI, `/api/konto/*`, `/api/urzadzenia` (po przeniesieniu do identity), `/api/portal/konto/*`, `portal/strony/Konto.tsx` i `PanelKlienta.tsx`, `frontend/src/platnosci` w Nexus AI (po przeniesieniu do `features/plan`), `apps/account-center` Nexus Mail |

### 2.3 Repozytorium i moduły

#### 2.3.1 Układ katalogów `nexus-home/kod/panel-konta`

```
panel-konta/
├── README.md                       opis repozytorium (wymóg zlecenia: README.md, nie OPIS.md)
├── .python-version                 3.12 (rozstrzygnięcie „Python”)
├── .nvmrc, .npmrc                  Node z nexus-platform/wersje-narzedzi.toml; @nexus:registry=http://<adres rejestru npm>/ (`docs/architecture/overview.md`, załącznik „Rejestr pakietów”)
├── package.json, turbo.json       obszar roboczy Turborepo: zadania build, lint, typecheck, test z pamięcią wyników (`docs/architecture/overview.md`, załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”)
├── pnpm-workspace.yaml             apps/home-*, packages/preferences-client, packages/native-bridge
├── app.manifest.json               wpis rejestru aplikacji dla Nexus Home (kształt `docs/architecture/overview.md`, załącznik „Rejestr aplikacji”, kind = home)
├── extensions/
│   └── premium.json                deklaracja punktu Premium home.dashboard.agent (rozstrzygnięcie „Punkty Premium w aplikacjach Free”)
├── apps/
│   ├── web/                        aplikacja Nexus Home (React PWA), baza {home}/
│   │   ├── index.html
│   │   ├── vite.config.ts          wyjście dist/ (artefakt web/app)
│   │   ├── public/                 manifest PWA (share_target → /share-target), ikony z @nexus/design-icons
│   │   ├── e2e/                    Playwright aplikacji: playwright.config.ts, specs/, fixtures/
│   │   │                           (konta Free potwierdzone i niepotwierdzone, konto próbne, Personal Standard, Personal Premium, Business)
│   │   ├── src/
│   │   │   ├── main.tsx            start aplikacji, rejestracja service workera
│   │   │   ├── app/                routes.tsx, AppShell.tsx (osadzenie <NexusShell> z @nexus/design-shell/react), ErrorBoundary.tsx
│   │   │   ├── features/
│   │   │   │   ├── dashboard/      panel startowy: AppTiles, PremiumSection, OnboardingChecklist, PlanCard, NoticeBanner
│   │   │   │   ├── profile/        ProfileForm, AccountCard, AvatarUpload
│   │   │   │   ├── preferences/    AppearanceSection, LanguageRegionSection, StartAppSection, RegionFormatSection,
│   │   │   │   │                   NotificationsSection
│   │   │   │   ├── settings/       ustawienia aplikacji: AppSettingsPage (formularz ze schematu JSON aplikacji)
│   │   │   │   ├── security/       PasswordForm, TwoFactorSection, PasskeysSection, BackupCodesDialog, ConnectedAccounts
│   │   │   │   ├── devices/        DevicesList, SessionsList, RevokeDialog, DeviceKeyDialog (do wygaszenia nxd_)
│   │   │   │   ├── plan/           PlanPage, PlanStatus, PlanBar, PlanPicker, CreditsSection, ConsentsBeforeCheckout,
│   │   │   │   │                   PeriodSwitch (miesiąc / rok), PriceWithVat, UpgradeBanner, InvoicesList, plan-api.ts (z frontend/src/platnosci)
│   │   │   │   ├── privacy/        ExportFlow, DataOverview
│   │   │   │   ├── account/        DeleteAccountFlow
│   │   │   │   ├── organization/   JoinOrganizationPage (przyjęcie zaproszenia do organizacji Business)
│   │   │   │   └── share/          ShareTargetPage (wybór miejsca dla udostępnionych plików)
│   │   │   ├── lib/
│   │   │   │   ├── api/            home.ts (klient /api/home/v1), problems.ts (RFC 9457), csrf.ts (X-Nexus-Request: 1)
│   │   │   │   ├── resource.ts     stany ładowania/błędu/odświeżenia (z portal/dane.ts)
│   │   │   │   └── shell-context.ts stan kontekstu powłoki, ponowne pobranie po zmianie planu
│   │   │   └── i18n/               pl.ts, en.ts
│   │   └── tests/                  testy jednostkowe komponentów (Vitest + Testing Library)
│   └── login/                      ekran /zaloguj na hoście wystawcy , osobny punkt wejścia budowy
│       ├── index.html              baza /zaloguj/
│       ├── vite.config.ts          wyjście dist/ (artefakt web/login), bez service workera
│       ├── e2e/                    Playwright ekranu: logowanie, MFA, passkey, rejestracja, odzyskiwanie
│       └── src/
│           ├── main.tsx            start bez powłoki
│           ├── screens/            LoginScreen, RegisterScreen, MfaChallengeScreen, MfaEnrollScreen, ConsentScreen,
│           │                       VerifyEmailScreen, RecoverScreen, NewPasswordScreen, InteractionErrorScreen
│           ├── lib/                identity-api.ts (@nexus/identity-client), view-from-query.ts (wybór widoku z parametrów)
│           └── i18n/               pl.ts, en.ts
├── services/
│   └── home-api/                   BFF Nexus Home (FastAPI)
│       ├── pyproject.toml          requires-python ==3.12.*; indeks nexus dla pakietów nexus-* (`docs/architecture/overview.md`, załącznik „Rejestr pakietów”)
│       ├── home_api/
│       │   ├── main.py             aplikacja HTTP na 127.0.0.1:<port>: trasy publiczne /api/home/v1/*, wewnętrzne
│       │   │                       /api/home/v1/internal/*, /health/live, /health/ready; middleware request_id
│       │   ├── metrics_main.py     /metrics na 127.0.0.1:<port>
│       │   ├── config.py           ustawienia ze zmiennych środowiskowych (DANACO_NEXUS_2_HOME_*)
│       │   ├── problems.py         odpowiedzi application/problem+json (katalog nexus-platform/contracts/problemy.json)
│       │   ├── csrf.py             X-Nexus-Request: 1 + Origin z listy pochodzeń rejestru
│       │   ├── health.py           /health/live, /health/ready (bez tokenu, tylko pętla zwrotna)
│       │   ├── auth/               oidc.py (klient nexus-home-web, private_key_jwt), session.py (Valkey), crypto.py,
│       │   │                       routes.py (login, register, callback, logout), fresh_auth.py, return_to.py
│       │   ├── shell/              routes.py (GET /shell/context, PATCH /shell/preferences), assembler.py
│       │   ├── profile/            routes.py, service.py (nazwa → nexus-identity; firma, awatar → Home), avatars.py
│       │   ├── preferences/        routes.py, schema.py (wspólne klucze), service.py (wersje, scalanie)
│       │   ├── settings/           routes.py, schemas.py (rejestr schematów ustawień aplikacji)
│       │   ├── apps/               loader.py (registry/apps.json z budowy głównej), state.py (stan per konto),
│       │   │                       maintenance.py (flaga przerwy technicznej), routes.py (GET /apps, PUT /apps/layout)
│       │   ├── dashboard/          routes.py, assembler.py (rejestr + uprawnienia + wdrożenie + komunikaty)
│       │   ├── onboarding/         routes.py, steps.py
│       │   ├── premium_points/     routes.py (POST /premium-extension-events), manifest.py (extensions/premium.json)
│       │   ├── security/           routes.py (proxy do nexus-identity)
│       │   ├── devices/            routes.py (proxy do nexus-identity)
│       │   ├── plan/               routes.py (trasy /api/home/v1/plan/*), service.py (nexus-billing-client)
│       │   ├── account/            export.py (zlecenie i stan przez nexus-identity), export_part.py (część home),
│       │   │                       deletion.py (przepływ interfejsu), deletion_consumer.py (odbiorca identity.account.deleted)
│       │   ├── share/              routes.py (POST /share-target), storage.py
│       │   ├── internal/           routes.py (API serwis–serwis), queues.py (kolejki dla panelu operatora)
│       │   ├── clients/            identity.py, billing.py (nexus-identity-client, nexus-billing-client;
│       │   │                       X-Request-Id, ponowienia, tokeny usług)
│       │   ├── events/             outbox.py, publisher.py, consumers.py, inbox.py
│       │   ├── db/                 models.py, session.py
│       │   └── rate_limit.py
│       ├── migrations/             Alembic (env.py, versions/)
│       └── tests/                  pytest: unit, api (httpx.AsyncClient), contract (schematy zdarzeń, problem+json)
├── packages/
│   ├── preferences-client/         pakiet npm @nexus/preferences-client: odczyt preferencji, ruch, cache lokalny,
│                                   kolejka offline (motyw: ponowny eksport @nexus/design-shell/theme)
│   └── native-bridge/              pakiet @nexus/native — most powłok natywnych (`docs/adr/0009-mobile-and-desktop-clients.md`)
├── openapi/openapi.json            generowany z FastAPI (konwencja `docs/architecture/overview.md`, rozdział „Adresy, format, opis” załącznika „Konwencje API”); zgodność sprawdzana w kontroli jakości
├── contracts/
│   ├── zdarzenia/                  schematy JSON zdarzeń home.* (publikowane) i kopie schematów odbieranych
│   ├── ustawienia-aplikacji/       schematy JSON ustawień aplikacji przekazane przez repozytoria składowe
│   └── przekierowania/konto.json     mapa starych adresów konta → trasy Nexus Home (wejście dla migracja z Nexusa 1.0 – poza planem 2.0)
├── deploy/
│   └── home/                       home, home-events (szablony dla `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”),
│                                   wpis składnika dla rejestru nexus-platform/uslugi/skladniki.json (rozdział „Wdrożenie na platformie”)
```

Rozdzielenie E2E: `apps/home-web/e2e/` i `apps/home-login/e2e/` to testy Nexus Home na przedsionku repozytorium (krok „Testy E2E Playwright” planu); `repozytorium/testy-e2e` to E2E przekrojowe budowy głównej (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, rozdział „Budowa główna”) — scenariusze Nexus Home nie są tam powielane.

#### 2.3.2 Moduły i odpowiedzialności

| Moduł | Odpowiedzialność | Właściciel danych |
|---|---|---|
| `apps/home-login` | ekran `/zaloguj` na hoście wystawcy; wywołania przeglądarki do `/api/identity/v1/*` (to samo pochodzenie co ciasteczko `__Host-nexus_id`) | `nexus-identity` |
| `apps/home-web` | interfejs Nexus Home: panel startowy, profil, preferencje, ustawienia aplikacji, bezpieczeństwo, urządzenia, plan i płatności, eksport, usunięcie, organizacja Business, udostępnianie | — |
| `home_api.auth` | logowanie i rejestracja BFF (kod autoryzacji + PKCE, `private_key_jwt`), sesja w Valkey, odświeżanie tokenów dla odbiorców `nexus-home`, `nexus-identity`, `nexus-billing`, wylogowanie, świeże uwierzytelnienie, walidacja `return_to` | sesja BFF (Valkey) |
| `home_api.shell` | kontekst powłoki i zapis motywu z powłoki dla Nexus Home; ten sam kształt dla BFF pozostałych aplikacji przez API wewnętrzne | — (składa z identity, billing, Home) |
| `home_api.profile` | awatar i firma; nazwa przekazywana do `nexus-identity` | `account_profile` |
| `home_api.preferences` | wspólne preferencje ekosystemu (z językiem i strefą czasową), wersje, zdarzenie zmiany | `shared_preferences` |
| `home_api.settings` | ustawienia per aplikacja z walidacją schematem aplikacji | `app_settings`, `app_settings_schema` |
| `home_api.apps` + `dashboard` | stan aplikacji dla konta (`available`, `locked`, `maintenance`, `hidden`), układ kafelków, przerwa techniczna, złożenie panelu startowego | `app_tile_layout`, `app_maintenance`; rejestr — dane `docs/architecture/overview.md` |
| `home_api.onboarding` | stan wdrożenia konta, komunikaty konta | `onboarding_state`, `onboarding_step`, `account_notice` |
| `home_api.premium_points` | przyjęcie zdarzeń wyświetlenia i kliknięcia punktu Premium w panelu (lejek rozwiązania „Cennik i lejek”) — bez wywołań warstwy 3 | `event_outbox` |
| `home_api.security`, `devices` | proxy do API `nexus-identity` (bez własnych danych) | `nexus-identity` |
| `home_api.plan` | trasy ekranu planu i płatności na API `nexus-billing` (bez własnych danych planu) | `nexus-billing` |
| `home_api.account` | przepływy interfejsu eksportu i usunięcia; budowa części `home` eksportu; odbiorca usunięcia konta | `export_part`; procedury — `nexus-identity` |
| `home_api.share` | przyjęcie plików z celu udostępniania PWA, przechowanie do 1 h | `share_item` |
| `home_api.internal` | odczyt i zapis preferencji, odczyt ustawień i kontekstu powłoki przez inne aplikacje (serwis–serwis), rejestracja schematów ustawień, przerwa techniczna, kolejki operatora | — |
| `home_api.events` | outbox i publikacja `home.*`, idempotentny odbiór `identity.*`, `billing.*` | `event_outbox`, `processed_events` |
| `packages/preferences-client` | biblioteka `@nexus/preferences-client` dla wszystkich aplikacji web: pierwsza klatka z cache, ruch, nasłuch zmian, kolejka offline; motyw przez `@nexus/design-shell/theme` | — |

#### 2.3.3 Stos technologiczny i uzasadnienie

| Warstwa | Wybór | Uzasadnienie względem stanu istniejącego |
|---|---|---|
| Interfejs | React 19.3, TypeScript 7, Vite 8, Tailwind 4, `vite-plugin-pwa` 1.3, `workbox-window` 7.4; pnpm 12.4.2, Node z `nexus-platform/wersje-narzedzi.toml` (`docs/architecture/overview.md`, załącznik „Wersje narzędzi”) | dokładnie stos Nexus AI (`frontend/package.json`, w. 46–62): przenoszony kod (`preferencje.ts`, `Konto.tsx`, `PanelKlienta.tsx`, `ustawienia/index.tsx`, `frontend/src/platnosci`) działa bez przepisywania warstwy; ten sam stos ma `@nexus/design-shell/react` i `@nexus/design-react` (`docs/architecture/design.md`); PWA daje instalację i pracę przy chwilowym braku sieci; artefakt statyczny podawany przez Caddy — prosty do wersjonowania wzorcem `deploy/wydania` |
| Pakiety fundamentu | `@nexus/design-shell` (`/core`, `/theme`, `/react`, `/theme-boot.js`), `@nexus/design-react` (z `/auth` dla `apps/home-login`), `@nexus/design-tokens`, `@nexus/design-tailwind`, `@nexus/design-icons` (`docs/architecture/design.md`); `@nexus/identity-client` (`docs/architecture/identity.md`); `@nexus/api-contracts` (`docs/architecture/overview.md`, załącznik „Kontrakty wspólne — treść pełna”); Python: `nexus-api-contracts`, `nexus-identity-client`, `nexus-billing-client`, `nexus-entitlements` | rejestr pakietów `docs/architecture/overview.md`, załącznik „Rejestr pakietów” (Verdaccio `<adres rejestru npm>`, indeks PEP 503 `<adres prywatnego indeksu pakietów>`); jeden system projektowy; wersje przypięte w `pnpm-lock.yaml` i `uv.lock`, aktualizowane PR |
| Odrzucona alternatywa | Next.js 16 (`account-center`) | SSR nie jest potrzebny (Nexus Home jest za logowaniem, ekran logowania jest statyczny, strony publiczne należą do `nexus-website`); drugi framework w fundamencie zwiększa koszt `nexus-design`; z `account-center` przechodzi zachowanie i testy, nie framework |
| Testy interfejsu | Vitest 5, Testing Library 16, jsdom, `axe-core` 4.13 | jak w Nexus AI; `axe-core` już jest zależnością (`package.json` w. 35) |
| E2E | Playwright | wymóg zadania; Playwright jest już używany w Nexus AI (`extension/e2e`, `deploy/seo/render_kontrola.py`) i w Nexus Mail (E2E 20/20) |
| BFF | Python 3.12 (`.python-version` = `3.12`, rozstrzygnięcie „Python”), FastAPI ≥ 0.141, SQLAlchemy 2.0 async, asyncpg, Pydantic 2, httpx; uv | ten sam stos co `nexus-identity` i `nexus-billing` wydzielane z Nexus AI (`backend/pyproject.toml` w. 9–20): wspólna obsługa błędów RFC 9457, `request_id`, tokenów usług i koperty zdarzeń; przenoszona walidacja `_oczysc` i testy `test_konto.py`, `test_usuwanie_konta.py` są w Pythonie |
| Migracje schematu | Alembic | Nexus AI zakłada schemat przez `create_all` i ręczne `ALTER TABLE ADD COLUMN` (`db.py` w. 305–311) — przy osobnym repozytorium i osobnej bazie potrzebne są wersjonowane, odwracalne migracje sprawdzane w kontroli jakości |
| Baza | PostgreSQL 18 (klastry `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Usługi wspólne (w posiadaniu platforma)”), baza `nexus_home`, rola `nexus_home_app`, migracje rolą `nexus_home_migrator` (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Tabela docelowa: 26 składników”); przedsionek repozytorium `nexus_home_przedsionek`, przedsionek ekosystemu `nexus_home_test` | rozstrzygnięcie „Środowiska” i konwencja `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Konwencja środowisk”; bez superużytkownika (audyt 06) |
| Sesje i limity | Valkey (instancja z `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”), użytkownik ACL `nexus_home`, prefiks kluczy `home:` (przedsionek ekosystemu `test:home:`) | wzorzec `packages/bff/src/session.ts` (Valkey przez `ioredis` w `account-center`); ACL z kroku „Valkey z ACL na środowisko” (plan wykonawczy `platform` (poza repozytorium)) |
| Jednostki i porty | `danaco-nexus-home` (BFF: 127.0.0.1:<port> HTTP, 9201 port wewnętrzny z metrykami), `danaco-nexus-home-events` (outbox i konsumenci), `danaco-nexus-home-notifier@1`, `@2` (9202, 9203); przedsionek repozytorium `-przedsionek` (9205, 9206); przedsionek ekosystemu `-test` | rozstrzygnięcia „Porty” i „Środowiska” (porty od 9200, `home` pierwszy w tabeli 2.2); konwencja `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Konwencja środowisk”; porty `-test` — rozdział „Wdrożenie na platformie” |

### 2.4 Interfejsy

#### 2.4.1 Trasy REST Nexus Home

Zasady wspólne (`docs/architecture/overview.md`, załącznik „Konwencje API” z rozstrzygnięciami 2026-10-04):

- Prefiks publiczny `/api/home/v1/…`, wewnętrzny `/api/home/v1/internal/…` (rozstrzygnięcie „Prefiks tras”). Odpowiedzi JSON w snake_case.
- Błędy `application/problem+json` z `type` = `danaco-nexus.pl/problemy/<kod>` i polem `request_id`. Kody z rozstrzygnięcia „Błędy HTTP”: `wymagane-logowanie` 401 (z `login_url`), `brak-uprawnien` 403, `wymagany-premium` 402, `limit-planu` 429, `zbyt-wiele-zadan` 429, `konflikt` 409; pozostałe z katalogu `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”: `wymagane-logowanie` 401, `konto-nieaktywne` 401, `nie-znaleziono` 404 (także dla zasobów innego konta), `warunek-niespelniony` 412, `za-duze` 413, `typ-nieobslugiwany` 415, `walidacja` 422, `usluga-niedostepna` 503, `blad-wewnetrzny` 500.
- `X-Request-Id` nadaje Caddy; BFF przekazuje go do `nexus-identity` i `nexus-billing` i zapisuje w kopercie zdarzeń.
- Ochrona przed CSRF: każda trasa zmieniająca stan wywoływana z przeglądarki wymaga nagłówka `X-Nexus-Request: 1` i nagłówka `Origin` z listy pochodzeń (adres Home etapu z `urls.<etap>.json`); brak lub niezgodność — 403 `brak-uprawnien`. Ciasteczko sesji `SameSite=Lax`.
- `POST` tworzące zasób przyjmują `Idempotency-Key` (`docs/architecture/overview.md`, rozdział „Idempotencja (Idempotency-Key)” załącznika „Konwencje API”).
- Adres bazowy `{home}` zależy od decyzji rozwiązania „System projektowy i nawigacja między aplikacjami” (sprawa właściciela „Adres Nexus Home”): wariant ścieżek `danaco-nexus.pl/home`, wariant poddomen `https://home.danaco-nexus.pl` (`docs/architecture/overview.md`, rozdział „Adresy (decyzja właściciela nr 1, rozstrzygnięcie wiążące 18)”); trasy API są względne wobec hosta Home, ekran `/zaloguj` zawsze na hoście wystawcy (rozdział „Ekran logowania /zaloguj (apps/home-login)”).

**Uwierzytelnianie BFF i kontekst powłoki**

| Metoda | Trasa | Opis | Odpowiedź |
|---|---|---|---|
| GET | `/api/home/v1/auth/login` | parametry: `return_to` (adres z rejestru albo ścieżka Home), `prompt` ∈ {`login`, `none`}, `max_age`; zapis stanu logowania w Valkey `home:login:<state>` (`return_to`, `code_verifier`, `nonce`) | 302 do `/oauth/authorize` wystawcy |
| GET | `/api/home/v1/auth/login?screen=register` | rejestracja z witryny (`docs/architecture/website.md`, rozdział „Logowanie i rejestracja (nexus-identity, Nexus Home)”, decyzja o atrybucji rejestracji): wyłącznie `plan` ∈ {`free`, `premium`}, `app` (`id` z rejestru), `tier` (kod z `GET /api/billing/v1/catalog`), `source` (`^witryna-[a-z0-9-]{1,72}$`), `return_to`; inne parametry ignorowane, wartości spoza reguł zastępowane brakiem bez błędu; parametry w `home:login:<state>`, a `{plan, app, tier, source}` przekazane do wystawcy parametrem `nexus_signup` (trafia do `signup_context` w `identity.account.created`, `docs/architecture/identity.md`) | 302 do `/oauth/authorize` z `prompt=create` |
| GET | `/api/home/v1/auth/callback` | adres powrotu klienta `nexus-home-web`; wymiana kodu z `private_key_jwt`, sesja w Valkey, ciasteczko `__Host-nexus_home_session` | 302: przy rejestracji z `plan=premium` — `/premium?tier=<tier>&from=website:<source bez prefiksu witryna->` (oferta, bez obciążenia; `docs/adr/0014-pricing-and-funnel.md`, rozdział „Strony cennika i oferty”), z `app` — `url` aplikacji z rejestru, inaczej `return_to` (po walidacji) albo `/` |
| POST | `/api/home/v1/auth/logout` | usunięcie sesji BFF i rodziny tokenów (`/oauth/revoke`), adres wylogowania u dostawcy (`/oauth/end-session` z `post_logout_redirect_uri` = `{home}/`) | 200 `{ "logout_url" }` |
| GET | `/api/home/v1/shell/context` | kontekst powłoki dla zalogowanego konta (rozdział „Dane i kontekst powłoki”); schemat `nexus-platform/contracts/shell-context.schema.json` | 200 `{ "user": { "sub", "name", "email", "email_verified", "picture" }, "plan": "free"\|"standard"\|"premium", "active": bool, "tier": str, "org_id": uuid\|null, "paid_state": "none"\|"active"\|"grace", "upgrade_to": str\|null, "services": ["agent", …], "limits": { … }, "preferences": { "version", "theme", "reduced_motion", "language", "time_zone", "start_app", "date_format", "week_start" }, "registry_version", "apps": [{ "id", "state": "available"\|"locked"\|"maintenance", "pinned": bool, "position": int }], "links": { "home", "account", "security", "devices", "billing", "help", "premium", "logout": "/api/home/v1/auth/logout" }, "degraded": ["billing"] }`; 401 `wymagane-logowanie` |
| PATCH | `/api/home/v1/shell/preferences` | zapis z powłoki (przełącznik motywu i ruchu w menu konta, `docs/architecture/design.md` `nexus-theme-change`): `{ "theme"?, "reduced_motion"? }`, `If-Match` opcjonalny | 200 `{ "version", "theme", "reduced_motion" }`; 412; 422 dla innych kluczy |

Wpisy `apps` w kontekście odwołują się po `id` do statycznego `registry/apps.json` budowy głównej (pobieranego przez powłokę jako zasób statyczny); kontekst nie powtarza nazw, adresów i ikon. Wpisy rejestru ze `status=planned` i aplikacje ukryte przez użytkownika (`hidden`) są w `apps` kontekstu pominięte — przełącznik powłoki pokazuje wszystkie aplikacje dostępne; ukrywanie dotyczy wyłącznie panelu (`GET /api/home/v1/apps`).

**Profil**

| Metoda | Trasa | Opis | Odpowiedź |
|---|---|---|---|
| GET | `/api/home/v1/me` | profil: `GET /api/identity/v1/me` (nazwa, adres, potwierdzenie) + `account_profile` (firma, awatar) + `shared_preferences` (język, strefa) | 200 `{ "sub", "email", "email_verified", "name", "company", "language", "time_zone", "avatar_url", "created_at" }` |
| PATCH | `/api/home/v1/me` | `{ "name"?, "company"? }`: `name` — `PATCH /api/identity/v1/me`; `company` — `account_profile.company` + `home.profile.changed`; język i strefa zmieniają się przez `PATCH /preferences` | 200 jak `GET /me`; 422 (nazwa > 120, firma > 200 znaków — limity `konto.py` w. 97–98) |
| PUT | `/api/home/v1/me/avatar` | obraz `image/png`, `image/jpeg`, `image/webp` ≤ 2 MB; przeskalowanie do 256 × 256 WebP, zapis w katalogu danych składnika (`<środowisko>/home/dane/awatary/`) | 200 `{ "avatar_url" }`; 413; 415 |
| DELETE | `/api/home/v1/me/avatar` | usunięcie awatara | 204 |
| GET | `{home}/avatars/{sub}/{hash}.webp` | plik awatara (adres z niezgadywalnym skrótem treści, `Cache-Control: public, max-age=31536000, immutable`) — wartość oświadczenia `picture` | 200; 404 |

**Preferencje wspólne, ustawienia aplikacji i panel aplikacji**

| Metoda | Trasa | Opis | Odpowiedź |
|---|---|---|---|
| GET | `/api/home/v1/preferences` | wspólne preferencje ekosystemu (rozdział „Synchronizacja ustawień”) | 200 `{ "version", "updated_at", "theme", "reduced_motion", "language", "time_zone", "start_app", "date_format", "week_start", "single_key_shortcuts", "notifications": {…} }`, nagłówek `ETag: "<version>"` |
| PATCH | `/api/home/v1/preferences` | scalenie przesłanych kluczy; `If-Match` opcjonalny | 200 pełny dokument; 412 `warunek-niespelniony` z `current_etag` i aktualnym dokumentem w `current`; 422 nieznany klucz albo wartość (`language` ∉ {`pl`, `en`}, strefa spoza bazy IANA, `theme` ∉ {`system`, `light`, `dark`}) |
| GET | `/api/home/v1/apps/{app_id}/settings` | ustawienia aplikacji konta | 200 `{ "app_id", "schema_version", "version", "settings": {…} }`; 404 nieznana aplikacja; 402 `wymagany-premium` dla usługi spoza `services` |
| PATCH | `/api/home/v1/apps/{app_id}/settings` | scalenie kluczy, walidacja schematem JSON aplikacji | 200; 412; 422; 402 |
| GET | `/api/home/v1/apps/{app_id}/settings/schema` | schemat formularza ustawień (do renderowania w Nexus Home) | 200 schemat JSON |
| GET | `/api/home/v1/apps` | panel: aplikacje z rejestru ze stanem konta (wyłącznie dla interfejsu Nexus Home, `docs/architecture/overview.md`, załącznik „Rejestr aplikacji”) | 200 `{ "registry_version", "items": [{ "id", "product_name", "kind", "category", "summary", "url", "icon", "required_scope", "plan", "order", "status", "platforms", "state": "available"\|"locked"\|"maintenance"\|"hidden", "reason": null\|"plan_without_ai"\|"plan_not_business"\|"account_unverified"\|"account_trial"\|"subscription_ended", "maintenance_message": str\|null, "pinned", "position" }] }` |
| PUT | `/api/home/v1/apps/layout` | kolejność, przypięcie i ukrycie kafelków `{ "items": [{ "app_id", "position", "pinned", "hidden" }] }` | 200 w kształcie `GET /apps`; 422 (aplikacja spoza rejestru) |

**Panel startowy, wdrożenie, komunikaty, punkt Premium**

| Metoda | Trasa | Opis | Odpowiedź |
|---|---|---|---|
| GET | `/api/home/v1/dashboard` | treść panelu poza kontekstem powłoki i listą aplikacji (rozdział „Panel startowy i rejestr aplikacji”) | 200 `{ "greeting_name", "premium": { "available": bool, "paid_state", "upgrade_to", "services": [{ "id", "state", "reason" }], "agent_point": bool }, "onboarding": {…}\|null, "usage": { "storage_bytes": { "used", "limit" }, "devices": { "used", "limit" } }\|null, "credits": { "balance", "reserved" }\|null, "security": { "mfa_enabled", "devices_count" }\|null, "notices": [{ "id", "kind", "data" }], "degraded": ["billing"\|"identity"] }` |
| GET | `/api/home/v1/onboarding` | stan „pierwszych kroków” | 200 `{ "stage", "steps": [{ "id", "done", "completed_at" }] }` |
| POST | `/api/home/v1/onboarding/steps/{step_id}/complete` | oznaczenie kroku (`profile`, `mail_opened`, `cloud_opened`, `security_2fa`, `agent_opened`) | 200 stan; 404 nieznany krok |
| POST | `/api/home/v1/onboarding/dismiss` | ukrycie listy kroków | 200 |
| POST | `/api/home/v1/notices/{id}/dismiss` | zamknięcie komunikatu konta | 204; 404 |
| POST | `/api/home/v1/premium-extension-events` | zapis wyświetlenia albo kliknięcia punktu Premium w panelu (kontrakt rozstrzygnięcia „Punkty Premium w aplikacjach Free”): `{ "extension_id", "kind": "viewed"\|"activated", "surface", "session_id" }` (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”), `extension_id` z deklaracji `extensions/premium.json` repozytorium `nexus-home` (na przykład działania punktu `home.dashboard.agent`); publikacja `home.premium_extension.viewed` / `.activated`; limit 1 zdarzenie `viewed` na działanie i dzień | 202; 422 `walidacja` dla `extension_id` spoza deklaracji |

**Bezpieczeństwo i urządzenia (proxy do `nexus-identity` `/api/identity/v1/me/*`, `docs/architecture/identity.md`, rozdział „API /api/identity/v1/me — konto zalogowanego”)**

| Metoda | Trasa Home | Trasa `nexus-identity` | Odpowiedź |
|---|---|---|---|
| GET | `/api/home/v1/security` | `GET /me/mfa`, `GET /me/passkeys`, `GET /me/external-identities` (złożone) | 200 `{ "totp_enabled", "recovery_codes_left", "passkeys": [...], "external_identities": [...], "password_set" }` |
| POST | `/api/home/v1/security/password` * | `POST /me/password` z `sign_out_other_devices` (pole wyboru „Wyloguj pozostałe urządzenia”, domyślnie zaznaczone) | 200; 422 |
| POST | `/api/home/v1/security/email` * | `POST /me/email` | 202 |
| POST | `/api/home/v1/security/totp` * | `POST /me/mfa/totp` | 200 `{ "secret", "otpauth_uri" }` |
| POST | `/api/home/v1/security/totp/confirm` | `POST /me/mfa/totp/confirm` | 200 `{ "recovery_codes": [] }` |
| DELETE | `/api/home/v1/security/totp` * | `DELETE /me/mfa/totp` | 204 |
| POST | `/api/home/v1/security/recovery-codes` * | `POST /me/mfa/recovery-codes` | 200 `{ "recovery_codes": [] }` |
| POST | `/api/home/v1/security/passkeys/options` * | `POST /me/passkeys/options` | 200 opcje WebAuthn |
| POST | `/api/home/v1/security/passkeys` | `POST /me/passkeys` | 201 |
| PATCH | `/api/home/v1/security/passkeys/{id}` | `PATCH /me/passkeys/{id}` | 200; 404 |
| DELETE | `/api/home/v1/security/passkeys/{id}` * | `DELETE /me/passkeys/{id}` | 204; 404 |
| GET | `/api/home/v1/security/external/{provider}/link` * | `GET /me/external-identities/{provider}/link` | 302 do dostawcy |
| DELETE | `/api/home/v1/security/external/{provider}` * | `DELETE /me/external-identities/{provider}` | 204; 409 `konflikt` (jedyna metoda logowania) |
| GET | `/api/home/v1/security/events` | `GET /me/security-events` (kursor) | 200 `{ "items", "next_cursor" }` |
| GET | `/api/home/v1/devices` | `GET /me/devices` + `GET /me/sessions` (złożone) | 200 `[{ "id", "kind": "browser"\|"oidc"\|"device_key", "name", "client_id", "platform", "created_at", "last_used_at", "current", "revokes_window" }]` |
| PATCH | `/api/home/v1/devices/{id}` | `PATCH /me/devices/{id}` | 200; 404 |
| DELETE | `/api/home/v1/devices/{id}` | `DELETE /me/devices/{id}` albo `DELETE /me/sessions/{id}` | 204; 404 (cudze lub nieistniejące) |
| POST | `/api/home/v1/devices/revoke-others` | `POST /me/sessions/revoke-others` | 200 `{ "revoked": n }` |
| POST | `/api/home/v1/devices/keys` * | `POST /me/device-keys` (tylko do wygaszenia `nxd_`, sprawa „Formularz wydawania kluczy urządzeń `nxd_`” z rozdziału „Sprawy do decyzji właściciela”) | 201 `{ "key" }` (pokazany raz) |

**Świeże uwierzytelnienie (operacje oznaczone \*, także usunięcie konta i eksport).** Jedna wartość: `auth_time` nie starszy niż **600 s** (`docs/architecture/overview.md`, rozdział „Adresy, format, opis” załącznika „Konwencje API”, `docs/architecture/identity.md`, rozdział „API /api/identity/v1/me — konto zalogowanego” — `nexus-identity` rozstrzyga ostatecznie). BFF sprawdza `auth_time` z tokenu identyfikującego przed wywołaniem, żeby nie wysyłać żądania skazanego na odmowę, a odmowę `nexus-identity` przekazuje bez zmiany kodu. Typ problemu: **401 `wymagane-logowanie`** z `reason=reauthentication` (`docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”), rozszerzeniami `max_age` = 600 i `login_url` = `/api/home/v1/auth/login?prompt=login&max_age=600&return_to=<bieżący ekran>`. Interfejs na ten typ przechodzi pod `login_url` i po powrocie ponawia operację.

**Plan i płatności (`features/plan`, moduł BFF `plan`).** Nexus Home ma własne widoki i trasy planu; BFF woła `nexus-billing` przez pakiet `nexus-billing-client` tokenem użytkownika `aud=nexus-billing` (zakres `nexus.billing.read` albo `nexus.billing.write`, rozdział „Klienci OIDC i zakresy”), z `X-Request-Id` i `Idempotency-Key`. Logika (Stripe, katalog, kredyty, księga, subskrypcje) i jej nakład należą do `platnosci` (rozstrzygnięcie „Nakład liczony raz”); Home liczy wyłącznie ekrany i trasy pośrednie.

| Metoda | Trasa Home | Trasa `nexus-billing` (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Trasy klienta /api/billing/v1/...”, prefiks według rozstrzygnięcia „Prefiks tras”) | Ciało / odpowiedź |
|---|---|---|---|
| GET | `/api/home/v1/plan` | `GET /api/billing/v1/subscription` + `GET /api/billing/v1/entitlements/me` | 200 `{ "plan", "active", "tier", "paid_state", "period", "current_period_end", "cancel_at_period_end", "org_id", "services", "limits", "usage", "upgrade_to" }` |
| GET | `/api/home/v1/plan/catalog` | `GET /api/billing/v1/catalog` | 200 plany z `cennik.json` (ceny tylko z `nexus-billing`) |
| POST | `/api/home/v1/plan/checkout` | `POST /api/billing/v1/checkout-sessions` | ciało **`{ "tier", "period", "coupon"?, "accept_terms", "immediate_performance" }`** (`period` ∈ {`month`, `year`}) przekazane bez zmiany; ekran przed wywołaniem pokazuje kwotę netto, VAT 23% i kwotę z VAT z `GET /api/home/v1/plan/catalog` — 200 `{ "url", "mode" }`; 422 bez `accept_terms=true` lub `immediate_performance=true` (zgody z `ZgodyPrzedKasa.tsx`) |
| POST | `/api/home/v1/plan/checkout/{session_id}/sync` | `POST /api/billing/v1/checkout-sessions/{session_id}/sync` | 200 stan planu |
| POST | `/api/home/v1/plan/changes/preview` | `POST /api/billing/v1/plan-changes/preview` | `{ "tier", "period" }` — 200 kwoty netto i z VAT |
| POST | `/api/home/v1/plan/changes` | `POST /api/billing/v1/plan-changes` | `{ "tier", "period", "token" }` — 200 |
| POST | `/api/home/v1/plan/portal` | `POST /api/billing/v1/portal-sessions` | `{ "flow": null\|"cancel"\|"payment_method_update" }` — 200 `{ "url" }` |
| POST | `/api/home/v1/plan/coupons/validate` | `POST /api/billing/v1/coupons/validate` | `{ "code" }` |
| GET | `/api/home/v1/plan/invoices`, `/plan/invoices/{invoice_id}` | `GET /api/billing/v1/invoices*` | lista kursorowa; szczegół |
| GET | `/api/home/v1/plan/credits`, `/plan/credits/ledger` | `GET /api/billing/v1/credits*` | saldo; księga kursorowa |
| POST | `/api/home/v1/plan/top-ups` | `POST /api/billing/v1/top-ups` | `{ "amount_minor", "currency" }` — 200 `{ "url" }` |
| GET | `/api/home/v1/plan/payment-methods` | `GET /api/billing/v1/payment-methods` | lista |

Adresy powrotu Checkoutu i Portalu Stripe (wejście dla `docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Adresy powrotu ze Stripe”: `DANACO_NEXUS_2_BILLING_HOME_URL` = adres Nexus Home etapu z `urls.<etap>.json`): sukces `{home}/billing?checkout=success&session_id={CHECKOUT_SESSION_ID}` (ekran wywołuje `…/checkout/{session_id}/sync`), anulowanie `{home}/billing?checkout=cancel`, doładowanie `{home}/billing?checkout=success&kind=top_up`, Portal `{home}/billing`.

**Eksport i usunięcie konta (koordynuje `nexus-identity`, rozstrzygnięcia „Usunięcie konta” i „Eksport danych”)**

| Metoda | Trasa | Opis | Odpowiedź |
|---|---|---|---|
| POST | `/api/home/v1/account/export` * | zlecenie eksportu — `POST /api/identity/v1/me/exports` (limit 1 na 24 h egzekwuje identity); identity publikuje `identity.account.export_requested`, każdy składnik (także Home) dostarcza część | 202 `{ "export_id", "status": "requested", "status_url": "/api/home/v1/account/export/{export_id}" }`; 429 `zbyt-wiele-zadan` |
| GET | `/api/home/v1/account/export/{export_id}` | stan z `GET /api/identity/v1/me/exports/{export_id}` (`docs/architecture/identity.md`, rozdział „API /api/identity/v1/me — konto zalogowanego”) | 200 `{ "export_id", "status": "requested"\|"collecting"\|"ready"\|"failed", "parts": [{ "component", "status" }], "download_url"\|null, "expires_at" }`; 404 |
| GET | `/api/home/v1/account/deletion/preflight` | warunki: opłacany plan (z `GET /api/home/v1/plan`) — blokada, jak `portal.py` w. 843–853 | 200 `{ "allowed": bool, "blockers": [{ "code", "message" }] }` |
| POST | `/api/home/v1/account/deletion` * | `{ "confirmation": "USUWAM" }` (`portal/konta.py` w. 50) — `POST /api/identity/v1/me/deletion` | 202 `{ "status": "requested", "status_url": "/api/home/v1/account/deletion" }`; 409 `konflikt` z `conflict=state` (opłacany plan) albo `conflict=runs_in_progress` (przebiegi agenta, `docs/architecture/identity.md`, rozdział „Usunięcie konta — jedna procedura (kontrakt docs/architecture/overview.md zał. A.7)”); 401 `wymagane-logowanie` |
| GET | `/api/home/v1/account/deletion` | stan procedury (`GET /api/identity/v1/me/deletion`) | 200 |

**Organizacja Business, udostępnianie**

| Metoda | Trasa | Opis | Odpowiedź |
|---|---|---|---|
| GET (ekran) | `{home}/organization/join?invitation=<token>` | ekran przyjęcia zaproszenia do organizacji Business (wymaga planu Business w domenie organizacji, inaczej oferta planu Business; cel przekierowania migracja z Nexusa 1.0 – poza planem 2.0 z `/portal/grupa?zaproszenie=`); wymaga zalogowania; po potwierdzeniu przeglądarka przechodzi na adres przyjęcia zaproszenia właściciela zaproszeń (`nexus-workspace` według `docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, decyzja „Organizacje Business”) — backend Home nie wywołuje warstwy 3 | — |
| POST | `{home}/share-target` | cel udostępniania PWA (`multipart/form-data`: `title`, `text`, `url`, `files[]`; ≤ 20 MB łącznie, ≤ 10 plików); bez sesji — zapis do 15 min pod kluczem jednorazowym i logowanie; zapis `share_item` z ważnością 1 h | 303 — `{home}/share?id=<id>`; 413; 415 |
| GET | `/api/home/v1/share/{id}` | lista elementów do udostępnienia | 200 `{ "id", "title", "text", "url", "files": [{ "name", "type", "size" }], "targets": ["cloud", "mail"], "expires_at" }`; 404 |
| POST | `/api/home/v1/share/{id}/deliver` | `{ "target": "cloud"\|"mail" }`: `cloud` — zapis plików do folderu `/Udostępnione/` trasą usługową `POST /api/cloud/v1/internal/users/{sub}/files` (klient `nexus-home-service`, krok „Trasy usługowe dla aplikacji (port wewnętrzny)” w plan wykonawczy `cloud` (poza repozytorium)); `mail` — szkic wiadomości z załącznikami trasą `POST /api/mail/v1/internal/share-drafts` (klient `nexus-home-service`, krok „control-plane” w plan wykonawczy `mail` (poza repozytorium)), `redirect_url` = `compose_url`; cel `mail` widoczny tylko dla konta ze skrzynką; cel `agent` nie jest obsługiwany przez backend Home — ekran przekazuje go przeglądarce do usługi Premium tylko przy `plan=premium ∧ active ∧ "agent" ∈ services` | 200 `{ "redirect_url" }`; 404; 422 nieznany cel |

**API wewnętrzne (port wewnętrzny 127.0.0.1:<port>, razem z `/metrics`; Caddy nigdy nie kieruje ruchu na ten port i zwraca 404 dla `/api/home/v1/internal/*` i `/health/*` z zewnątrz)**

Uwierzytelnienie: token klienta usługi (`client_credentials` + `private_key_jwt`, `aud=nexus-home`, `docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”) z zakresem **`nexus.home.internal`** (rozstrzygnięcie „Tokeny”); Każda trasa ma w OpenAPI listę `x-nexus-clients` (kolumna „Klienci”); klient spoza listy dostaje `403 brak-uprawnien` z `reason=client_not_allowed`.

| Metoda | Trasa | Klienci | Opis | Odpowiedź |
|---|---|---|---|---|
| GET | `/api/home/v1/internal/accounts/{sub}/preferences` | `nexus-<id>-service` każdej aplikacji i usługi, `nexus-identity-service` | wspólne preferencje dla backendu innej aplikacji | 200 jak `GET /preferences`; 404 konto nieznane |
| PATCH | `/api/home/v1/internal/accounts/{sub}/preferences` | `nexus-<id>-service` aplikacji z powłoką | zapis z powłoki innej aplikacji (jej `PATCH /api/<id>/v1/shell/preferences`): tylko `theme`, `reduced_motion`; `If-Match` opcjonalny | 200; 412; 422 dla innych kluczy |
| GET | `/api/home/v1/internal/accounts/{sub}/profile` | `nexus-billing-service` | firma i adres awatara konta (dane nabywcy) | 200 `{ "company", "avatar_url" }`; 404 |
| GET | `/api/home/v1/internal/accounts/{sub}/apps/{app_id}/settings` | `nexus-<id>-service` — wyłącznie własne `app_id`; jedyny wyjątek: `nexus-audio-service` czyta `app_id=ai` (głos początkowy modułu Audio, `docs/architecture/audio.md`, decyzja „Głos wybrany przez użytkownika”) | ustawienia aplikacji | 200; 403 `brak-uprawnien` dla innej aplikacji |
| GET | `/api/home/v1/internal/accounts/{sub}/shell-context` | `nexus-<id>-service` aplikacji z interfejsem web | ten sam kształt co `GET /api/home/v1/shell/context` dla gospodarza powłoki ustalanego z klienta tokenu `nexus-<id>-service` (bez parametru; `links.logout` = `/api/<id>/v1/auth/logout`, `user.picture_url` = `/api/<id>/v1/shell/avatar`, `from=<id>` w `links.premium` i `links.support`); BFF aplikacji podaje go własnej powłoce pod `GET /api/<id>/v1/shell/context` | 200; 404 |
| GET | `/api/home/v1/internal/accounts/{sub}/avatar` | `nexus-<id>-service` aplikacji z interfejsem web | plik awatara dla trasy BFF `GET /api/<id>/v1/shell/avatar` (`docs/adr/0008-design-system-and-navigation.md`, rozdział „Trasy BFF wymagane w każdej aplikacji z interfejsem”) | 200 `image/webp`; 404 — powłoka pokazuje inicjały |
| PUT | `/api/home/v1/internal/apps/{app_id}/settings-schema` | `nexus-platform-pipeline-service` | rejestracja schematu ustawień aplikacji przy wdrożeniu (potok `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”) | 200 `{ "schema_version" }`; 409 `konflikt` (niezgodność wsteczna) |
| PUT | `/api/home/v1/internal/apps/{app_id}/maintenance` | `nexus-platform-service` | flaga przerwy technicznej: `{ "enabled": bool, "message": str\|null, "until": str\|null }`; `X-Nexus-Operator` do dziennika | 200; 404 nieznana aplikacja; stan `maintenance` widoczny w kontekście ≤ 60 s |
| GET | `/api/home/v1/internal/queues`, `…/queues/{kolejka}/items`; POST `…/items/{id}/retry`, `…/items/{id}/discard` | `nexus-platform-service` | kolejki `outbox` i `export_parts` dla panelu operatora (kształt `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Kontrakt kolejek (dla panelu operatora)”) | 200; 404 |
| GET | `/health/live` (port 9200) | bez tokenu; tylko `127.0.0.1`; żądanie z `X-Forwarded-For`, `Forwarded` albo `Via` — 403 | proces żyje (rozstrzygnięcie „Kontrola stanu i metryki”) | 200 `{ "status": "ok" }` |
| GET | `/health/ready?rodzaj=lekka\|ciezka` (port 9200) | jak wyżej | kontrole: baza `nexus_home` (`SELECT 1`), Valkey (`PING` użytkownikiem `nexus_home`), JWKS wystawcy w pamięci, `registry/apps.json` wczytany i zgodny ze schematem; (`ciezka`) token usługi z `nexus-identity`, `GET /health/ready` `nexus-billing` | 200 / 503 `{ "skladnik": "home", "wersja", "kontrole": [{ "nazwa", "ok", "ostrzezenie", "szczegoly" }] }` |
| GET | `/metrics` (port 9201) | bez tokenu, `127.0.0.1` | Prometheus; nazwy `nexus_home_<miara>_<jednostka>` (na przykład `nexus_home_http_request_duration_seconds`, `nexus_home_outbox_pending_total`) | 200 |

#### 2.4.2 Zdarzenia

Koperta według rozstrzygnięcia „Koperta zdarzeń”: `id` (UUIDv7), `type`, `source` = `nexus-home/<proces>` (`nexus-home/home-api` dla zdarzeń z żądań, `nexus-home/home-events` dla zadań w tle), `subject` = `sub`, `time` (RFC 3339 UTC), `data_version`, `request_id`, `data`. Zapis w tabeli `event_outbox` (rozstrzygnięcie „Tabela wychodząca”) w tej samej transakcji co zmiana, wysyłka przez `danaco-nexus-home-events`; transport — `docs/adr/0004-shared-data-and-sync.md`. `data` bez danych osobowych poza identyfikatorami i wartościami preferencji.

**Publikowane**

| Typ | Kiedy | `data` (`data_version` = 1) | Odbiorcy |
|---|---|---|---|
| `home.preferences.changed` | zapis `shared_preferences` (z Home, z powłoki dowolnej aplikacji albo z migracji) | `{ "version", "changed": [podzbiór kluczy], "preferences": { "language", "theme": "system"\|"light"\|"dark", "time_zone", "reduced_motion", "start_app", "date_format", "week_start", "single_key_shortcuts", "notifications": {…} } }` — pełny dokument (kształt `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”) | `nexus-identity` (kopia `accounts.locale` — `language`, `accounts.time_zone` — `time_zone` dla oświadczeń `locale`, `zoneinfo`); wszystkie aplikacje Free i usługi Premium |
| `home.settings.changed` | zapis ustawień aplikacji | `{ "app_id", "version", "schema_version", "changed": [] }` (bez wartości; aplikacja pobiera je API wewnętrznym) | aplikacja lub usługa `app_id` |
| `home.profile.changed` | zmiana firmy albo awatara | `{ "changed": ["company"\|"avatar"], "avatar_url"\|null }` (bez nazwy firmy; `nexus-billing` pobiera ją trasą `GET /api/home/v1/internal/accounts/{sub}/profile`) | `nexus-billing` (dane nabywcy), `mail`, `chat`, `contacts` (awatar) |
| `home.onboarding.completed` | wszystkie kroki wdrożenia wykonane albo lista odrzucona | `{ "completed_steps": [], "dismissed": bool }` | `nexus-billing` (lejek rozwiązania „Cennik i lejek”) |
| `home.premium_extension.viewed` | wyświetlenie sekcji Premium lub punktu `home.dashboard.agent` (raz na punkt i dzień) | `{ "extension_id", "kind": "viewed", "surface", "session_id", "plan": "free"\|"premium" }` | lejek (`nexus-billing`, grupa `billing.funnel`) |
| `home.premium_extension.activated` | kliknięcie „Zobacz plany” albo działania w punkcie | `{ "extension_id", "kind": "activated", "surface", "session_id", "plan" }` | lejek (`nexus-billing`) |
| `home.premium_offer.viewed` | wejście na stronę oferty `{home}/premium` (także z parametrem `from=<extension_id>` z aplikacji Free) | `{ "from"\|null, "surface", "plan" }` | lejek (`nexus-billing`), `docs/adr/0014-pricing-and-funnel.md` |

Uwaga do `home.profile.changed`: firma nie trafia do `data` (dane osobowe poza identyfikatorami są zakazane); `nexus-billing` pobiera ją trasą wewnętrzną `GET /api/home/v1/internal/accounts/{sub}/profile` (`docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”; klient `nexus-billing-service`).

Atrybucję rejestracji niesie `signup_context` w `identity.account.created` (`docs/architecture/website.md`, decyzja o atrybucji rejestracji); układ kafelków nie jest częścią `home.preferences.changed`, bo dotyczy tylko panelu Home.

**Konsumowane**

| Typ | Źródło | Reakcja Nexus Home |
|---|---|---|
| `identity.account.created` | `nexus-identity` | założenie `account_profile`, `shared_preferences` (`language` z pola `locale` zdarzenia, `time_zone` = `Europe/Warsaw`, motyw `system`), `onboarding_state` (`stage` = `new`); przy `method=migration` — `account_notice` rodzaju `migrated` (baner `migracja.15`) i pominięcie wartości domyślnych, jeśli skrypt (migracja z Nexusa 1.0 – poza planem 2.0) już zapisał preferencje |
| `identity.account.updated` | `nexus-identity` | unieważnienie `home:cache:context:<sub>` przy zmianie `name`; zmiany `locale`/`time_zone` pochodzące z kopii (echo `home.preferences.changed`) są ignorowane — źródłem jest Home |
| `identity.account.email_changed`, `identity.account.email_verified` | `nexus-identity` | unieważnienie kontekstu; usunięcie komunikatu „adres niepotwierdzony” |
| `identity.account.disabled`, `identity.account.enabled` | `nexus-identity` | usunięcie sesji BFF konta (`disabled`); odrzucanie zapisów 401 `konto-nieaktywne` |
| `identity.account.deleted` | `nexus-identity` (żądanie usunięcia, konto zablokowane — rozstrzygnięcie „Usunięcie konta”) | usunięcie wierszy konta ze wszystkich tabel Home, awatara, części eksportu, elementów udostępniania i sesji BFF w jednej transakcji bazy + sprzątanie plików; następnie potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/home` z `{ "deletion_id", "result": "deleted" }` tokenem `nexus-home-service` (zakres `nexus.identity.internal`, `Idempotency-Key`) |
| `identity.account.purged` | `nexus-identity` | kontrola braku resztek (`SELECT count(*)` po `sub` we wszystkich tabelach = 0, wynik do dziennika); usunięcie wpisów `processed_events` konta |
| `identity.account.export_requested` | `nexus-identity` | zadanie w kolejce `export_parts`: część `home.json` (profil Home, preferencje, ustawienia aplikacji, układ, wdrożenie, komunikaty) zgodna ze schematem `contracts/zdarzenia/export-part-home.v1.json` — `PUT /api/identity/v1/internal/exports/{export_id}/parts/home` |
| `identity.account.export_ready` | `nexus-identity` | `account_notice` rodzaju `export_ready` z adresem pobrania od identity |
| `identity.session.revoked` | `nexus-identity` | usunięcie sesji BFF powiązanych z `session_id`/`family_id` (indeks `home:family:<id>` — klucze sesji) |
| `identity.credentials.changed` | `nexus-identity` | unieważnienie pamięci podręcznej `GET /security`; `account_notice` rodzaju `credentials_changed` |
| `identity.device.registered`, `identity.device.revoked` | `nexus-identity` | unieważnienie pamięci podręcznej `GET /devices` i `usage.devices` |
| `identity.organization.membership_changed` | `nexus-identity` | unieważnienie kontekstu (pole `org_id`) |
| `billing.entitlements.changed` | `nexus-billing` (pola `sub`, `plan`, `active`, `limits` — rozstrzygnięcie „Uprawnienia Free/Premium” — oraz pełny schemat `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”, z `org_id`, `paid_state`, `services`, `version`) | unieważnienie `home:cache:context:<sub>` i `home:cache:dashboard:<sub>` (zdarzenie z `version` ≤ zapamiętanej pomijane); znacznik w sesji BFF wymuszający odświeżenie tokenu przy następnym żądaniu; interfejs pobiera ponownie kontekst po powrocie do karty i co 60 s przy otwartym panelu |
| `billing.subscription.changed` | `nexus-billing` | unieważnienie kontekstu (`paid_state`, `tier`, `upgrade_to`) |
| `billing.usage.threshold_reached` | `nexus-billing` | `account_notice` rodzaju `usage_threshold` (80 % / 100 %) |
| `billing.credits.low`, `billing.credits.exhausted`, `billing.payment.failed` | `nexus-billing` | `account_notice` rodzaju `credits_low`, `credits_exhausted`, `payment_failed` z odsyłaczem do `/billing` |
| `identity.organization.membership_changed` | `nexus-identity` | unieważnienie kontekstu członka organizacji Business |

Odbiór idempotentny po `id` koperty (tabela `processed_events`, grupa `home.events`). Konto przeniesione przez migrację ogłasza `identity.account.created` z `method=migration`.

#### 2.4.3 Klienci OIDC i zakresy

Zgodnie z `docs/architecture/overview.md`, załącznikami „Tokeny użytkownika i oświadczenia planu” i „Uwierzytelnianie między usługami” oraz rozstrzygnięciem „Tokeny” (odbiorca `aud` = `nexus-<id>`, zakresy `nexus.<id>.<czynność>`, wewnętrzne `nexus.<id>.internal`):

| Klient | Typ | Uwierzytelnienie klienta | Przepływ | Przekierowania | Zakresy | Odbiorcy (`aud`) |
|---|---|---|---|---|---|---|
| `nexus-home-web` | poufny, pierwszej strony (`first_party=true`, bez ekranu zgody) | `private_key_jwt` (RFC 7523): klucz ES256 w pliku 0600 konta `nexus-home` (`LoadCredential`, katalog `konfiguracja/` etapu), publiczny w rejestrze; rotacja przez dwa aktywne klucze | kod autoryzacji + PKCE (S256), `refresh_token` (`offline_access`) | **`<adres Home>/api/home/v1/auth/callback`**; po wylogowaniu `<adres Home>/` | `openid`, `profile`, `email`, `offline_access`, `nexus.home.read`, `nexus.home.write`, `nexus.identity.read`, `nexus.identity.write`, `nexus.billing.read`, `nexus.billing.write` | `nexus-home`, `nexus-identity`, `nexus-billing` — token dla odbiorcy uzyskiwany odświeżeniem z parametrem `resource` (RFC 8707, `docs/architecture/identity.md`, rozdział „Trasy OIDC/OAuth (bez prefiksu /api, port publiczny 9210)”) |
| `nexus-home-service` | poufny, usługa | `private_key_jwt` | `client_credentials` | — | `nexus.identity.internal` (minimalny profil konta, potwierdzenia usunięcia, części eksportu), `nexus.billing.internal` (migawka uprawnień `GET /api/billing/v1/entitlements/{sub}`) | `nexus-identity`, `nexus-billing` |

Zakres aplikacji `nexus.home` jest równoważny parze `nexus.home.read` + `nexus.home.write` (`docs/architecture/overview.md`, załącznik „Tokeny użytkownika i oświadczenia planu”). Rozróżnienie operacji w ramach jednego zakresu wewnętrznego robi usługa docelowa listą klientów trasy (tabela „API wewnętrzne”). Katalog zakresów prowadzi `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”.

Nexus Home jako serwer zasobów (`aud=nexus-home`):

| Zakres | Uprawnia do | Klienci |
|---|---|---|
| `nexus.home.read` | trasy `GET /api/home/v1/*` | wyłącznie `nexus-home-web` |
| `nexus.home.write` | trasy zmieniające stan `/api/home/v1/*` | wyłącznie `nexus-home-web` |
| `nexus.home.internal` | `/api/home/v1/internal/*` z ograniczeniem operacji do klientów z listy | `nexus-<id>-service` aplikacji i usług, `nexus-identity-service`, `nexus-billing-service`, `nexus-platform-pipeline-service`, `nexus-platform-service` |

### 2.5 Model danych

Baza `nexus_home` (PostgreSQL 18), rola `nexus_home_app` (prawa DML, bez DDL; migracje rolą `nexus_home_migrator`); przedsionek repozytorium `nexus_home_przedsionek`, przedsionek ekosystemu `nexus_home_test`. Klucz konta: `sub` (UUID, dla kont istniejących równy `portal_users.id` — migracja z Nexusa 1.0 – poza planem 2.0, rozdział „Trasy REST Nexus Home”). Brak kluczy obcych do innych baz. Nexus Home nie przechowuje pól tożsamości (nazwa, adres e-mail, potwierdzenie, czynniki logowania); przechowuje firmę, awatar, język i strefę czasową.

| Tabela | Klucz główny | Kolumny | Indeksy i ograniczenia |
|---|---|---|---|
| `account_profile` | `sub` uuid | `company` varchar(200) null, `avatar_object_key` text null, `avatar_hash` varchar(64) null, `created_at` timestamptz, `updated_at` timestamptz | — |
| `shared_preferences` | `sub` uuid | `theme` varchar(8) not null default 'system', `reduced_motion` boolean not null default false, `language` varchar(5) not null default 'pl', `time_zone` varchar(64) not null default 'Europe/Warsaw', `start_app` varchar(32) not null default 'home', `date_format` varchar(16) not null default 'dd.mm.rrrr', `week_start` smallint not null default 1, `single_key_shortcuts` boolean not null default true (WCAG 2.1.4: wyłącza skrót `/` w polu wyszukiwania powłoki, krok „Preferencja single_key_shortcuts w shared_preferences” w plan wykonawczy `home` (poza repozytorium)), `notifications` jsonb not null default '{}', `version` bigint not null default 1, `updated_at` timestamptz, `updated_by` varchar(32) (identyfikator aplikacji, która zapisała, albo `migration`) | check `theme in ('system','light','dark')`; check `language in ('pl','en')`; check `week_start in (1,6,7)`; check `date_format in ('dd.mm.rrrr','rrrr-mm-dd','mm/dd/rrrr')`; `time_zone` sprawdzany w aplikacji względem bazy IANA (`zoneinfo.available_timezones`); `start_app` sprawdzany względem rejestru |
| `app_settings` | (`sub`, `app_id`) | `schema_version` int not null, `settings` jsonb not null default '{}', `version` bigint not null default 1, `updated_at` timestamptz | check `octet_length(settings::text) <= 16384` |
| `app_settings_schema` | (`app_id`, `schema_version`) | `json_schema` jsonb not null, `registered_at` timestamptz, `component_version` varchar(40) (wersja artefaktu `<RRRRMMDD>-<GGMMSS>-<commit>`) | indeks (`app_id`, `schema_version` desc) |
| `app_tile_layout` | (`sub`, `app_id`) | `position` smallint not null, `pinned` boolean not null default false, `hidden` boolean not null default false, `updated_at` timestamptz | unikalny (`sub`, `position`) odroczony |
| `app_maintenance` | `app_id` varchar(32) | `enabled` boolean not null, `message` varchar(300) null, `until` timestamptz null, `set_by` varchar(64) (`sub` operatora z `X-Nexus-Operator`), `updated_at` timestamptz | — (≤ 26 wierszy; odczyt z pamięci procesu odświeżanej co 30 s) |
| `onboarding_state` | `sub` uuid | `stage` varchar(16) not null check in ('new','in_progress','completed','dismissed'), `created_at`, `updated_at` | — |
| `onboarding_step` | (`sub`, `step_id`) | `completed_at` timestamptz not null | — |
| `account_notice` | `id` uuid | `sub` uuid not null, `kind` varchar(32) not null check in ('credentials_changed','payment_failed','credits_low','credits_exhausted','usage_threshold','export_ready','migrated'), `data` jsonb not null default '{}', `source_event_id` uuid null, `created_at`, `dismissed_at` null, `expires_at` null | indeks (`sub`) where `dismissed_at is null`; unikalny `source_event_id` |
| `export_part` | `export_id` uuid | `sub` uuid not null, `status` varchar(12) not null check in ('queued','building','delivered','failed'), `attempts` int not null default 0, `last_error` text null, `created_at`, `delivered_at` null | indeks (`status`) where `status in ('queued','failed')`; kolejka `export_parts` dla panelu operatora |
| `share_item` | `id` uuid | `sub` uuid not null, `title` varchar(300) null, `text` text null, `url` text null, `files` jsonb not null default '[]' (`name`, `type`, `size`, `object_key`), `created_at`, `expires_at` not null | indeks (`expires_at`); sprzątanie co 15 min w `danaco-nexus-home-events` |
| `idempotency_record` | (`sub`, `route`, `key`) | `request_hash` bytea, `response_status` smallint, `response_body` jsonb, `created_at` | wygasa po 24 h (`docs/architecture/overview.md`, rozdział „Idempotencja (Idempotency-Key)” załącznika „Konwencje API”) |
| `event_outbox` | `id` uuid (= `id` koperty, UUIDv7) | `stream` varchar(64) not null (strumień wydawcy `home`; nazwa według rozwiązania „Wspólne dane i synchronizacja”), `envelope` jsonb not null (pełna koperta), `attempts` int not null default 0, `last_error` text null, `created_at` timestamptz not null, `published_at` timestamptz null | indeks częściowy `published_at is null` (kolumny według rozstrzygnięcia „Tabela wychodząca”) |
| `processed_events` | (`group_name`, `event_id`) | `processed_at` timestamptz not null default now | czyszczenie po 8 dniach (`docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”) |


Pliki (katalog danych składnika `<środowisko>/home/dane/`, układ `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Układ katalogów docelowy”): `awatary/<sub>/<hash>.webp`, `eksport/<export_id>/home.json` (do potwierdzenia przyjęcia części przez identity), `udostepnianie/<id>/` (1 h).

Valkey (użytkownik `nexus_home`, bez wymaganej trwałości): `home:session:<id>` (zaszyfrowane tokeny, TTL = ważność sesji), `home:family:<family_id>` — zbiór kluczy sesji, `home:login:<state>` (TTL 10 min; `return_to`, `code_verifier`, `nonce`, parametry rejestracji), `home:cache:context:<sub>` (TTL 60 s), `home:cache:dashboard:<sub>` (TTL 60 s), `home:rate:<trasa>:<sub|ip>`.

Dane, których Nexus Home **nie** przechowuje: konto i pola tożsamości, hasła, czynniki MFA, passkeys, sesje dostawcy, klucze urządzeń, stan procedur usunięcia i eksportu (`nexus-identity`); plan, subskrypcje, faktury, kredyty (`nexus-billing`); rejestr aplikacji (`docs/architecture/overview.md`, budowa główna `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”).

### 2.6 Synchronizacja ustawień

#### 2.6.1 Podział ustawień i właściciele

| Ustawienie | Zakres | Źródło dziś | Właściciel i klucz | Kto czyta |
|---|---|---|---|---|
| Język interfejsu | wspólne | brak (interfejs tylko po polsku) | **Nexus Home `shared_preferences.language`** (`pl`, `en`); kopia `nexus-identity` `accounts.locale` | wszystkie aplikacje: `preferences.language` w kontekście powłoki, zdarzenie `home.preferences.changed`, oświadczenie OIDC `locale` (z kopii identity) |
| Strefa czasowa | wspólne | brak | **Nexus Home `shared_preferences.time_zone`** (IANA); kopia `nexus-identity` `accounts.time_zone` | wszystkie aplikacje, szczególnie Calendar: `preferences.time_zone`, `home.preferences.changed`, oświadczenie `zoneinfo` |
| Motyw | wspólne | `POLA.motyw`, `theme.ts`, `localStorage` | Nexus Home `shared_preferences.theme` (`system`, `light`, `dark`); wariant `amoled` wyłącznie lokalny w urządzeniu (`@nexus/design-shell/theme`) | wszystkie aplikacje web, WebUI Nexus One, klienci natywni |
| Ograniczony ruch | wspólne | `POLA.ograniczony_ruch` | Nexus Home `reduced_motion` | wszystkie aplikacje (atrybut na korzeniu dokumentu — `applyReducedMotion` z `@nexus/design-shell/theme`) |
| Format daty, pierwszy dzień tygodnia | wspólne | brak | Nexus Home `date_format`, `week_start` | Calendar, Mail, Cloud, Photos |
| Aplikacja startowa | wspólne | `POLA.modul_startowy` (domyślnie `chat`) | Nexus Home `start_app` (domyślnie `home`; w Free tylko aplikacje Free) | Nexus Home (przekierowanie po logowaniu), Nexus One (strona startowa) |
| Preferencje powiadomień | wspólne (tylko preferencje) | brak (dziś tylko subskrypcja push) | Nexus Home `notifications` = `{ "enabled": bool, "quiet_hours": { "from": "22:00", "to": "07:00" } \| null, "apps": { "<app_id>": { "enabled": bool, "categories": { "<kategoria>": bool } } } }` | moduł `notifications` (rozdział „Centrum powiadomień”) — kanały i urządzenia w schemacie `notifications` |
| Układ kafelków (kolejność, przypięcie, ukrycie) | tylko panel Home | brak | Nexus Home `app_tile_layout` | Nexus Home; kontekst powłoki niesie `pinned` i `position` |
| Wysyłanie Enter / Ctrl+Enter | aplikacja `ai` (Premium) | `POLA.wysylka` | `app_settings[ai].send_key` | Nexus AI |
| Głos odpowiedzi | aplikacja `ai` (Premium) | `POLA.glos` | `app_settings[ai].voice` | Nexus AI |
| Silnik edytora kodu | aplikacja `workspace` (Premium) | `ustawienia/index.tsx` w. 301–308 (`localStorage`) | `app_settings[workspace].code_editor` | Nexus Workspace |
| Ustawienia poczty (podpis, odpowiedź automatyczna, skrzynki, aliasy) | aplikacja `mail` | `account-center` (skrzynki, aliasy, domeny) i Stalwart | poza Nexus Home — dane zostają w `nexus-mail`; w `app_settings[mail]` tylko preferencje interfejsu (na przykład gęstość listy, podgląd) | Nexus Mail |

**Język i strefa czasowa — jedno źródło, jeden kierunek.** Źródłem jest Nexus Home (`shared_preferences.language`, `time_zone`). `nexus-identity` trzyma kopię (`accounts.locale`, `accounts.time_zone`) wyłącznie na potrzeby oświadczeń `locale`/`zoneinfo` w tokenie identyfikującym i wiadomości wysyłanych przez identity (potwierdzenie adresu, odzyskiwanie hasła); kopię aktualizuje konsument `home.preferences.changed` w identity, a `PATCH /api/identity/v1/me` tych pól nie przyjmuje. Kierunek:

1. Rejestracja: ekran `/zaloguj` przekazuje język przeglądarki do `POST /api/identity/v1/registrations` — identity zapisuje wartość początkową i publikuje ją w `identity.account.created` (`locale`) — Home zakłada `shared_preferences` z `language` = ta wartość, `time_zone` = `Europe/Warsaw`, i publikuje `home.preferences.changed` (wersja 1) — od tej chwili jedynym zapisującym jest Home.
2. Zmiana: ekran „Język i region” — `PATCH /api/home/v1/preferences { "language", "time_zone" }` — `home.preferences.changed` — identity aktualizuje kopię (nowe tokeny niosą nowe oświadczenia po odświeżeniu) i pozostałe aplikacje odświeżają pamięć.
3. Odczyt: kontekst powłoki (`preferences.language`, `preferences.time_zone`), API wewnętrzne preferencji, zdarzenie; oświadczenia OIDC jako wartość pierwszej klatki przed pobraniem kontekstu.

Zasada podziału: do `shared_preferences` trafia ustawienie, które ma ten sam sens w co najmniej dwóch aplikacjach i nie jest polem tożsamości. Dane domenowe aplikacji (skrzynki, kalendarze, zakładki) zostają w magazynie aplikacji (rozwiązanie „Wspólne dane i synchronizacja”); `app_settings` to wyłącznie preferencje interfejsu aplikacji.

#### 2.6.2 Jak aplikacje czytają i zapisują ustawienia

| Droga | Kto | Opis |
|---|---|---|
| Kontekst powłoki `GET /api/<id>/v1/shell/context` | powłoka w każdej aplikacji web (`@nexus/design-shell/core`, domyślny `contextUrl` = `/api/${currentApp}/v1/shell/context`) | `preferences` (motyw, ruch, język, strefa, aplikacja startowa, formaty, skróty jednoklawiszowe) i `apps` w jednym żądaniu do BFF tej samej aplikacji; w Nexus Home `GET /api/home/v1/shell/context`, w pozostałych BFF składa odpowiedź z `GET /api/home/v1/internal/accounts/{sub}/shell-context` (pomocnik w `nexus-api-contracts` / `@nexus/api-contracts`) |
| Pakiet `@nexus/preferences-client` | interfejsy web wszystkich aplikacji | `getPreferences` zwraca od razu kopię z `localStorage["nexus:preferences"]` (następca `nexus:preferencje`), `loadPreferences(fetcher)` pobiera z backendu aplikacji, `applyMotion`, `onPreferencesChange`; motyw stosuje `applyTheme` ponownie eksportowany z `@nexus/design-shell/theme` (jedno miejsce kodu motywu, `docs/architecture/design.md`, rozdział „Model danych”); zmiana między kartami tego samego pochodzenia przez `BroadcastChannel('nexus-preferences')` |
| API wewnętrzne `GET /api/home/v1/internal/accounts/{sub}/preferences` | backend (BFF) każdej aplikacji | odczyt przy założeniu sesji aplikacji; wynik przekazywany do interfejsu aplikacji |
| Zdarzenie `home.preferences.changed` | backend każdej aplikacji i `nexus-identity` | aktualizacja pamięci podręcznej (zastąpienie tylko przy `version` większym od posiadanego); interfejs otwarty w aplikacji dostaje zmianę własnym kanałem aplikacji (SSE/WebSocket) albo przy następnym pobraniu kontekstu |
| Oświadczenia OIDC `locale`, `zoneinfo` | każda aplikacja przy logowaniu | pierwsza klatka w poprawnym języku i strefie bez dodatkowego żądania (z kopii identity) |
| Zapis pełnych preferencji | wyłącznie ekran ustawień Nexus Home (`PATCH /api/home/v1/preferences`, zakres `nexus.home.write` ma tylko `nexus-home-web`) | wszystkie klucze |
| Zapis z powłoki | powłoka w dowolnej aplikacji (`nexus-theme-change` — `dataSource.savePreferences({ theme })`) | w Nexus Home `PATCH /api/home/v1/shell/preferences`; w innej aplikacji `PATCH /api/<id>/v1/shell/preferences` jej BFF — `PATCH /api/home/v1/internal/accounts/{sub}/preferences` (tylko `theme`, `reduced_motion`); wynik i zdarzenie jak przy zapisie w Home |

#### 2.6.3 Konflikty

1. Każdy dokument (`shared_preferences`, `app_settings`) ma licznik `version`, zwiększany przy każdym zapisie w tej samej transakcji co wpis do `event_outbox`.
2. `PATCH` scala na poziomie kluczy (jak `zapisz_preferencje` w `konto.py` w. 210–224). Bez `If-Match` — zapis ostatni wygrywa dla przesłanych kluczy, pozostałe klucze nie są nadpisywane. Z `If-Match` niezgodnym z bieżącą wersją — 412 z aktualnym dokumentem; interfejs Nexus Home i powłoka zawsze wysyłają `If-Match` i po 412 nakładają własne zmienione klucze na `current` i ponawiają raz.
3. Zmiany offline (PWA bez sieci): `@nexus/preferences-client` trzyma kolejkę zmienionych kluczy z czasem zmiany; po powrocie sieci wysyła jeden `PATCH` bez `If-Match` (zapis ostatni wygrywa per klucz). Zmiana zapisana na serwerze później niż czas lokalnej zmiany nie jest nadpisywana: klient porównuje `updated_at` z odpowiedzi `GET` przed wysłaniem kolejki.
4. Kolejność zdarzeń: odbiorca (w tym `nexus-identity` dla kopii `locale`/`time_zone`) ignoruje `home.preferences.changed` z `version` mniejszym lub równym posiadanemu (dostarczanie co najmniej raz, możliwa zmiana kolejności).
5. Zapis z dwóch aplikacji naraz (motyw z powłoki Mail i z ekranu Home): oba idą przez jedną tabelę Home z `If-Match`; drugi dostaje 412 i scala — nie ma drugiego magazynu, więc nie ma rozjazdu.
6. Zmiana schematu ustawień aplikacji: nowe `schema_version` musi być wstecznie zgodne (tylko nowe klucze z domyślnymi wartościami); niezgodna zmiana — 409 przy rejestracji schematu i migracja dokumentów skryptem w repozytorium aplikacji, uruchamianym przez potok (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”).
7. Kopia w identity nie jest źródłem konfliktów: identity nigdy nie zmienia `locale`/`time_zone` z własnej inicjatywy po rejestracji.

#### 2.6.4 Odwzorowanie `ustawienia_konta` i `portal_users.company` przy migracji (wejście dla poza planem 2.0)

> Migracja danych z Nexusa 1.0 jest poza planem budowy Nexusa 2.0 (decyzja właściciela 07.10.2026; ewentualnie osobny projekt). Rozdział zostaje wyłącznie jako materiał informacyjny i nie jest zależnością żadnego kroku.

Skrypt `nexus-platform/migrations/home/przenies.py` (rola `nexus_home_migrator` z prawem zapisu tylko w pierwszym oknie przełączenia migracji (tożsamość, płatności i profil Home), `migracja.23`; droga zapisu — migracja z Nexusa 1.0 – poza planem 2.0, rozdział „Model danych”) używa schematu z `apps/home-api/home_api/preferences/schema.py`:

| Klucz źródłowy | Tabela i kolumna docelowa | Przekształcenie wartości |
|---|---|---|
| `ustawienia_konta.dane.motyw` | `shared_preferences.theme` | `system`/`dark`/`light` bez zmiany; brak klucza — `dark` (dzisiejsza wartość domyślna `POLA`, żeby klient nie zobaczył zmiany wyglądu) |
| `dane.ograniczony_ruch` | `shared_preferences.reduced_motion` | bez zmiany |
| `dane.modul_startowy` | `shared_preferences.start_app` | `chat` — `ai` dla konta z `nexus_plan=premium` w chwili migracji, inaczej `home`; `poczta` — `mail`; `cloud`, `pliki` — `cloud`; `kalendarz` — `calendar`; `wiedza` — `memory`, `kod` — `workspace`, `strony` — `builder`, `obrazy`, `studio`, `wycinanie` — `studio`, `agenci` — `agents` (te tylko dla Premium, inaczej `home`); inne — `home` |
| `dane.wysylka` | `app_settings(sub, 'ai').settings.send_key` | bez zmiany (`enter`, `ctrl-enter`); `schema_version` = 1 |
| `dane.glos` | `app_settings(sub, 'ai').settings.voice` | bez zmiany |
| — | `shared_preferences.language`, `time_zone` | `pl`, `Europe/Warsaw` (dziś brak danych) |
| `ustawienia_konta.updated_at` | `shared_preferences.updated_at`, `updated_by` = `migration` | `version` = 1 |
| `portal_users.company` | `account_profile.company` | bez zmiany; pusty napis — `null` |

### 2.7 Panel startowy i rejestr aplikacji

#### 2.7.1 Dane i kontekst powłoki

Rejestr aplikacji jest danymi `docs/architecture/overview.md`, załącznik „Rejestr aplikacji”: plik `registry/apps.json` składany przez budowę główną `nexus-home` z `app.manifest.json` składników (krok „Rejestr aplikacji i rozszerzeń w budowie głównej” w plan wykonawczy `platform` (poza repozytorium)), walidowany schematem `nexus-platform/contracts/rejestr-aplikacji.schema.json`. Nexus Home nie utrzymuje kopii edycyjnej: `home_api/apps/loader.py` wczytuje plik z artefaktu budowy głównej i odmawia gotowości (`/health/ready` 503) przy niezgodności ze schematem. Używane pola wpisu (`docs/architecture/overview.md`, załącznik „Rejestr aplikacji”): `id`, `product_name`, `kind` (`home`/`free`/`premium`), `category`, `summary`, `url`, `icon`, `required_scope`, `plan`, `order`, `status`, `platforms`.

**Statusy i stany (`docs/architecture/overview.md`, załącznik „Rejestr aplikacji”).** `status` wpisu rejestru ∈ {`available`, `planned`} — ustawia budowa główna. `state` aplikacji dla konta liczy Nexus Home (`home_api/apps/state.py`):

| Warunek (w kolejności) | `state` | `reason` |
|---|---|---|
| `status=planned` | — (wpis pominięty w kontekście i w panelu; decyzja właściciela 04.10.2026: nic „w przygotowaniu” — budujemy na gotowo; klient widzi wyłącznie produkty wydane) | — |
| `app_maintenance.enabled` dla `id` | `maintenance` (kafelek z `maintenance_message`, bez odsyłacza) | — |
| `kind ∈ {home, free}` | `available` | — |
| `kind=premium`, `plan=premium`, `active=true`, `id ∈ services` | `available` | — |
| `kind=premium`, w pozostałych przypadkach | `locked` | z migawki uprawnień: `plan_without_ai`, `plan_not_business`, `account_unverified`, `account_trial`, `subscription_ended` (`docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”) |
| `app_tile_layout.hidden` | `hidden` — wyłącznie w `GET /api/home/v1/apps` (panel); w kontekście powłoki nie występuje | — |

`plan`, `active`, `tier`, `org_id`, `paid_state`, `services`, `limits`, `usage` pochodzą z `nexus-billing` **`GET /api/billing/v1/entitlements/{sub}`** (rozstrzygnięcie „Uprawnienia Free/Premium”; zakres `nexus.billing.internal`, token `nexus-home-service`); `upgrade_to` z katalogu planów (`plans.upgrade_to`). Przy niedostępności `nexus-billing` (`docs/architecture/overview.md`, załącznik „Tokeny użytkownika i oświadczenia planu”): migawka z pamięci Home nie starsza niż 24 h, inaczej `plan=free`, `tier=free`, `active` z danych konta (`email_verified`, rodzaj konta), `services` = pusta lista, `degraded: ["billing"]`.

Kontekst ma kształt `ShellContext` v1 (`docs/adr/0008-design-system-and-navigation.md`, rozdział „Schemat `ShellContext` v1 (jedyny)”): pełne wpisy `apps[]` (`ShellApp` z polami rejestru oraz `state`, `maintenance_message`, `position`, `pinned`), `extensions[]` z `registry/extensions.json` filtrowane po `services` (konto Free: pusta lista), `unread_count` z modułu powiadomień (albo `null`), `user.initials` wyliczane przez Home, `links` z `urls.<etap>.json` — `links.billing` = `{home}/billing`, `links.premium` = `{home}/premium?from=shell`, `links.support` = `{home}/support?from=<id gospodarza>`. Pola `sub`, `org`, `picture` i `limits` nie występują w kontekście (schemat je odrzuca); `limits` i `usage` czyta tylko panel Home (`GET /api/home/v1/apps`, widok planu).

Kontekst w innych aplikacjach: powłoka każdej aplikacji pyta `GET /api/<id>/v1/shell/context` na pochodzeniu swojej aplikacji; BFF aplikacji odpowiada pomocnikiem z `nexus-api-contracts` / `@nexus/api-contracts`, który woła `GET /api/home/v1/internal/accounts/{sub}/shell-context` tokenem usługi z zakresem `nexus.home.internal`. Tokeny nie trafiają do przeglądarki (`docs/architecture/overview.md`, rozdział „Tożsamość: jeden dostawca OIDC”), a powłoka nie robi wywołań między pochodzeniami.

#### 2.7.2 Zawartość panelu

Warunek sekcji Premium i punktu rozszerzenia (`docs/architecture/overview.md`, załączniki „Tokeny użytkownika i oświadczenia planu” i „Punkty rozszerzeń Premium”, niezmiennik **`nexus_plan=premium ⇒ nexus_active=true`**): sekcja Premium jest dostępna i punkt `home.dashboard.agent` aktywny wtedy i tylko wtedy, gdy `plan=premium ∧ active=true ∧ "agent" ∈ services`. Okresu próbnego nie ma (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów”).

| Stan konta (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Stany konta i przejścia”) | `plan` / `active` / `paid_state` | Sekcja Premium | Kafelki usług | Punkt `home.dashboard.agent` |
|---|---|---|---|---|
| Free potwierdzone | `free` / `true` / `none` | zablokowana: 9 usług, przycisk „Zobacz plany z Agentem Nexus” | `locked`, `reason=plan_without_ai` | nieaktywny; manifest rozszerzeń i skrypty Premium niepobierane |
| Personal Standard | `standard` / `true` / `active` | jak Free | `locked`, `reason=plan_without_ai` | nieaktywny |
| Free z niepotwierdzonym adresem | `free` / `false` / `none` | zablokowana + komunikat „Potwierdź adres” | `locked`, `reason=account_unverified` | nieaktywny |
| Konto próbne (`kind=trial`) | `free` / `false` / `none` | zablokowana + „Załóż pełne konto” | `locked`, `reason=account_trial` | nieaktywny |
| Plan z AI opłacony (Personal Premium, Professional, Business, Ultra AI) | `premium` / `true` / `active` | dostępna | `available` dla `id ∈ services` | aktywny, gdy `"agent" ∈ services` |
| Plan z AI — okres łaski | `premium` / `true` / `grace` | dostępna + komunikat `payment_failed` | `available` | aktywny |
| Plan z AI zakończony | `free` / `true` / `none` | zablokowana, tekst „Plan wygasł” + propozycja planu | `locked`, `reason=subscription_ended` | nieaktywny |

| Sekcja | Free i Personal Standard | Plany z AI |
|---|---|---|
| Powitanie i plan | „Nexus Home” + imię, odznaka z nazwą planu („Free”, „Personal Standard”) | odznaka z nazwą planu („Personal Premium”, „Professional”, „Business”, „Ultra AI”), stan okresu (miesiąc albo rok) |
| Komunikaty konta | adres niepotwierdzony (przycisk ponownej wysyłki — `POST /api/identity/v1/registrations/verify/resend`), zmiana danych logowania, przeniesienie konta, eksport gotowy, przekroczenie limitu z propozycją wyższego planu | jak obok + nieudana płatność, wykorzystany zakres pracy (bez liczb kredytów) z propozycją planu albo przedłużenia |
| Pierwsze kroki (`onboarding`) | lista kroków: uzupełnij profil, otwórz Nexus Mail (adres `@nexus.mail.pl`), w Personal Standard otwórz Nexus Cloud, włącz drugi składnik; znika po wykonaniu lub odrzuceniu | jak obok + krok „poznaj Agenta Nexus” (odsyłacz z rejestru, wpis `agent`) |
| „Co dostajesz z kontem” — kafelki 10 aplikacji | Mail, One, Cloud, Photos, Calendar (z notatkami), Contacts, Password, Wallet, Chat, Search — `product_name` i `summary` z rejestru, odsyłacz `url`; w Free Cloud i Photos otwierają baner z propozycją planu Personal Standard; wpisy `planned` pominięte (sprawa „Kafelki aplikacji Free w stanie `planned` w panelu”); `maintenance` — komunikat przerwy | to samo, Cloud i Photos dostępne |
| Plany z Agentem Nexus | 9 usług w stanie `locked`: nazwa i `summary` z rejestru, tekst według `reason`, przycisk „Zobacz plany” — `/premium` (cennik z `GET /api/home/v1/plan/catalog`: ceny netto „+ 23% VAT”, przełącznik miesiąc / rok); zapis `home.premium_extension.viewed` / `.activated`; żadnych podglądów generowanych przez AI | 9 usług ze stanem z tabeli wyżej; punkt `home.dashboard.agent` |
| Miejsce i urządzenia | Free: zajętość poczty (50 MB) i biletów (10 MB); Personal Standard: zajętość miejsca planu; liczba urządzeń z `usage` migawki uprawnień, skróty do `/billing` i `/devices`; przy progu 80 % i 100 % baner z propozycją wyższego planu (`upgrade_to`) | zajętość miejsca planu + zakres pracy (pasek „wykorzystano x %” z `GET /api/home/v1/plan/credits`, bez liczb kredytów) |
| Bezpieczeństwo | skrót „stan bezpieczeństwa” (drugi składnik włączony/wyłączony, liczba urządzeń) | to samo |

Punkt rozszerzenia `home.dashboard.agent` jest deklarowany w **`extensions/premium.json`** repozytorium `nexus-home` w formacie `docs/adr/0004-shared-data-and-sync.md` rozdz. 15.1.2 (rozstrzygnięcie „Punkty Premium w aplikacjach Free”): wpis z polami `id` = `home.dashboard.agent`, `app` = `home`, `place.placement` = `dashboard_card` (karta w siatce panelu startowego), `data` = `[]`, `required_scopes` zawierające `nexus.agent`, `free_behavior`, `funnel`, `premium_provider`, `status`. Działanie w punkcie rejestruje `nexus-agent` w swoim `extensions.json` (`extension_id` = `home.dashboard.agent`); Nexus Home umieszcza tylko komponent `ExtensionSlot` z `@nexus/design-shell/react` i nie importuje kodu warstwy 3. Przycisk „Zobacz plany” jest drugim, wyłącznie informacyjnym wpisem `home.dashboard.premium` (bez działań usług — tylko zdarzenia lejka `home.premium_extension.viewed` / `.activated`, `POST /api/home/v1/premium-extension-events`).

#### 2.7.3 Stany interfejsu

| Stan | Zachowanie |
|---|---|
| Ładowanie | szkielety kafelków (`Skeleton` z `@nexus/design-react`) w układzie docelowym, bez przeskoku układu; powłoka ze stanem `loading` (`docs/architecture/design.md`, rozdział „Zachowanie offline i przy błędzie”); ekran uruchomienia tylko przy pierwszym starcie PWA |
| Pusty | konto nowe: lista „Pierwsze kroki” na górze; wszystkie kafelki ukryte przez użytkownika — komunikat „Wszystkie aplikacje są ukryte” z przyciskiem „Przywróć układ” (`PUT /apps/layout` z pustą listą) |
| Błąd całkowity | `GET /api/home/v1/shell/context` albo `GET /dashboard` nie odpowiada: komunikat „Nie udało się wczytać panelu. Sprawdź połączenie i spróbuj ponownie.” z przyciskiem ponowienia; kafelki 10 aplikacji z `registry/apps.json` z pamięci service workera (rejestr jest statyczny dla wersji), jeśli istnieje |
| Błąd częściowy | `nexus-billing` niedostępny: `degraded: ["billing"]`, sekcja przestrzeni pokazuje „Informacje o planie są chwilowo niedostępne”, kafelki działają; sekcja Premium według migawki z pamięci albo jako Free; `nexus-identity` niedostępny przy odczycie profilu: `degraded: ["identity"]`, sekcja bezpieczeństwa ukryta z komunikatem |
| Przerwa techniczna aplikacji | kafelek w stanie `maintenance` z komunikatem operatora i godziną `until`; przełącznik powłoki pokazuje ten sam stan |
| Brak sieci | powłoka w stanie `offline`; panel z kopii service workera, przyciski zmieniające stan nieaktywne z opisem „Wymaga połączenia z internetem”; zmiany preferencji trafiają do kolejki `@nexus/preferences-client` |
| Sesja wygasła | 401 `wymagane-logowanie` — przejście pod `login_url` z powrotem na bieżący ekran |
| Sukces | pełny panel; zmiana planu (`billing.entitlements.changed`) przełącza sekcję Premium bez przeładowania po ponownym pobraniu kontekstu |

#### 2.7.4 Free bez AI

1. `home-api` nie ma klienta HTTP do `nexus-agent`, `nexus-ai`, `nexus-memory` ani żadnej usługi warstwy 3 i proxy modeli; zależności Pythona i npm nie zawierają SDK modeli. Kontrola jakości repozytorium uruchamia profil `free` z listą `nexus-platform/contracts/free-bez-ai.json` oraz wyszukanie adresów usług warstwy 3 w `services/`, `apps/home-web/src` i `apps/home-login/src`.
2. Punkt `home.dashboard.agent` w `features/dashboard/PremiumSection.tsx` jest komponentem slotu `@nexus/design-shell`; renderuje się i pobiera rejestr działań wyłącznie, gdy kontekst ma `plan=premium`, `active=true` i `"agent" ∈ services`. W Free w DOM nie powstaje węzeł slotu, a żaden kod warstwy 3 nie jest pobierany (test E2E sprawdza rejestr żądań).
3. Opisy usług Premium w panelu Free pochodzą z rejestru (`summary`, tekst statyczny), nie z modelu. Zdarzenia `home.premium_extension.*` zapisuje Home we własnej bazie — bez wywołań warstwy 3.
4. `GET /api/home/v1/shell/context`, `GET /apps` i `GET /dashboard` dla konta Free nie wykonują żadnego wywołania poza `nexus-identity`, `nexus-billing` i bazą Home — sprawdzane testem kontraktowym z atrapami klientów HTTP, które rejestrują każde wywołanie.
5. Cel udostępniania z wyborem „Agent Nexus” jest dostępny tylko przy `plan=premium ∧ active ∧ "agent" ∈ services`; backend Home nie przekazuje plików do warstwy 3.

### 2.8 Ekran logowania `/zaloguj` (`apps/home-login`)

#### 2.8.1 Miejsce i podawanie

- Ekran jest osobną aplikacją repozytorium (`apps/home-login`) i osobnym katalogiem artefaktu `web/login`. Caddy podaje go zawsze na **hoście wystawcy** pod jedną ścieżką `/zaloguj` (`danaco-nexus.pl/zaloguj`, przedsionek ekosystemu `https://test.danaco-nexus.pl/zaloguj`) niezależnie od wariantu adresów (poddomeny albo ścieżki), bo trasy interakcji `/api/identity/v1/*` działają z ciasteczkiem `__Host-nexus_id` przypisanym do hosta wystawcy i ochroną CSRF przez nagłówek `X-Nexus-Request: 1`. Przeglądarka woła `nexus-identity` bezpośrednio z tego samego pochodzenia; BFF Home nie uczestniczy w interakcji i nie widzi haseł.
- Ekran nie osadza powłoki (użytkownik nie jest zalogowany); używa `@nexus/design-react/auth`, `@nexus/design-tokens`, `@nexus/design-shell/theme-boot.js`. Bez service workera. CSP: `default-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; form-action 'self' https://accounts.google.com https://login.microsoftonline.com https://appleid.apple.com https://github.com` (dostawcy zewnętrzni — lista z `docs/architecture/identity.md`).
- Kolizja z witryną: `nexus-website` nie ma stron `/zaloguj` ani `/rejestracja` (`docs/architecture/website.md`, rozdział „Mapa stron (pełna)”); ścieżka `/logowanie/*` nie istnieje.

#### 2.8.2 Widoki, wejścia i wywołania `nexus-identity`

Jedna ścieżka `/zaloguj`; widok wybiera `apps/home-login/src/lib/view-from-query.ts` z parametrów zapytania i z kroku interakcji zwróconego przez `GET /api/identity/v1/interactions/{id}`. Rejestracja to ta sama ścieżka przy interakcji z `prompt=create`.

| Wejście (adres) | Widok | Wywołania (`/api/identity/v1/…`, `docs/architecture/identity.md`, rozdział „API interakcji logowania `/api/identity/v1` (bez tokenu) dla ekranów `/zaloguj…`”) | Wyjście |
|---|---|---|---|
| `/zaloguj?interakcja=<id>` (302 z `/oauth/authorize` bez sesji, `docs/architecture/identity.md`, rozdziały „Trasy OIDC/OAuth (bez prefiksu `/api`, port publiczny 9210)” i „Przepływ logowania (aplikacja webowa z BFF)”), krok `password` | logowanie | `GET /interactions/{id}` (klient, zakresy, krok `password`/`register`/`mfa`/`consent`/`enroll_mfa`); `GET /external/providers`; hasło — `POST /sessions` `{ "interaction_id", "email", "password" }`; passkey bez hasła — `POST /sessions/passkey/options`, `POST /sessions/passkey`; SSO — `POST /sso/discover` `{ "email" }` — nawigacja `GET /sso/{connection_id}/start?interaction_id=`; konto zewnętrzne — nawigacja `GET /external/{provider}/start?interaction_id=` (`google`, `microsoft`, `apple`, `github`) | krok `mfa` — widok wyzwania; `consent` — widok zgody; `enroll_mfa` — konfiguracja MFA; sukces — adres kontynuacji z odpowiedzi (powrót do `/oauth/authorize`, a stamtąd do `redirect_uri` klienta) |
| `/zaloguj?interakcja=<id>`, krok `register` (interakcja z `prompt=create`, na przykład z `GET /api/home/v1/auth/login?screen=register`) | rejestracja | `POST /registrations` `{ "interaction_id", "email", "password", "display_name", "locale": <język przeglądarki pl\|en>, "accept_terms": true }`; `signup_context` przekazuje wystawca z parametru `nexus_signup` interakcji — ekran go nie przesyła (min. 12 znaków hasła — `portal/konta.py:44`; captcha według sprawy „Dostawca captcha przy rejestracji i resecie” (`docs/architecture/identity.md`), pole renderowane, gdy interakcja to zgłosi) | informacja o wysłanej wiadomości potwierdzającej, kontynuacja interakcji (konto bez potwierdzonego adresu działa z banerem) |
| `/zaloguj?interakcja=<id>`, krok `mfa` (`challenge_id`, `methods` z odpowiedzi) | wyzwanie MFA | TOTP — `POST /sessions/mfa/totp` `{ "challenge_id", "code" }`; kod zapasowy — `POST /sessions/mfa/recovery-code`; passkey — `POST /sessions/mfa/passkey/options`, `POST /sessions/mfa/passkey` | jak wyżej |
| `/zaloguj?interakcja=<id>`, krok `enroll_mfa` | konfiguracja MFA (organizacja wymaga) | `POST /sessions/mfa/enroll/totp` (sekret, `otpauth://`, potwierdzenie kodem) | 10 kodów zapasowych pokazanych raz z przyciskiem „Zapisałem kody”, potem kontynuacja |
| `/zaloguj?interakcja=<id>`, krok `consent` | zgoda (klient strony trzeciej) | `POST /interactions/{id}/consent` `{ "scopes": [] }`; `POST /interactions/{id}/abort` | kontynuacja albo powrót `error=access_denied` |
| `/zaloguj` bez parametrów (odsyłacz „Zaloguj się”, stary `/zaloguj?next=`) | przekierowanie | — | nawigacja na `{home}/api/home/v1/auth/login?return_to=<next albo brak>` — `/oauth/authorize` — powrót z `interakcja` |
| `/zaloguj/potwierdzenie?token=<t>` | potwierdzenie adresu (odsyłacz z wiadomości; dziś `?potwierdzenie=` w `Konto.tsx` w. 62) | `POST /registrations/verify` `{ "token" }` od razu po wejściu (zachowanie `Konto.tsx` w. 381); „Wyślij ponownie” — `POST /registrations/verify/resend` | komunikat sukcesu z przyciskiem „Przejdź do Nexus Home” |
| `/zaloguj/odzyskiwanie` | odzyskiwanie hasła | `POST /password-resets` `{ "email" }` — zawsze ta sama odpowiedź (audyt 06: brak zdradzania istnienia konta) | komunikat „Jeśli konto istnieje, wysłaliśmy wiadomość” |
| `/zaloguj/nowe-haslo?token=<t>` | nowe hasło (dziś `?token=` w `Konto.tsx`) | `POST /password-resets/complete` `{ "token", "password", "sign_out_everywhere" }` — pole wyboru „Wyloguj wszystkie urządzenia”, domyślnie zaznaczone | komunikat i przycisk „Zaloguj się” |
| `/zaloguj?blad=<kod>` | błąd interakcji (wygasła — 15 min, przerwana, nieznany dostawca) | — | opis po polsku i przycisk „Zacznij od nowa” |

Wspólne zachowanie: każdy błąd z `nexus-identity` pokazany z `detail` problemu (bez danych technicznych); 429 `zbyt-wiele-zadan` z odliczaniem z `retry_after_seconds`; 401 `konto-nieaktywne` z komunikatem według `reason`; pola z `autocomplete` (`username`, `current-password`, `new-password`, `one-time-code`); passkey przez `navigator.credentials` z wykryciem braku obsługi; całość obsługiwana klawiaturą, `axe-core` 0 naruszeń A/AA.

#### 2.8.3 Parametry z witryny i walidacja `return_to`

Kontrakt `docs/architecture/website.md`, rozdział „Logowanie i rejestracja (`nexus-identity`, Nexus Home)” i decyzja „Wezwania do działania prowadzą do jednej trasy BFF Nexus Home”: witryna nie celuje w ekran `/zaloguj`, tylko w trasy BFF Nexus Home — `GET {home}/api/home/v1/auth/login?return_to=` i `GET {home}/api/home/v1/auth/login?screen=register&plan=&app=&tier=&source=&return_to=`. Nazwy parametrów są angielskie i jednakowe w witrynie, BFF i `signup_context`. Przetwarzanie:

1. BFF (`auth/routes.py`, `auth/return_to.py`) waliduje autorytatywnie: `return_to` dopuszczony tylko, gdy jest ścieżką względną Home albo adresem bezwzględnym, którego pochodzenie i prefiks ścieżki odpowiadają `url` wpisu `registry/apps.json` bieżącego etapu (`status=available`); `app` musi być `id` z rejestru; `tier` musi występować w `GET /api/billing/v1/catalog` jako plan możliwy do zakupu; `source` wzorzec `^witryna-[a-z0-9-]{1,72}$`; `plan` ∈ {`free`, `premium`}. Niezgodny parametr jest pomijany i zapisywany w dzienniku z `request_id` (bez wartości), przepływ trwa; `return_to=https://example.com` — powrót na panel Home.
2. Parametry trafiają do `home:login:<state>`, a `{plan, app, tier, source}` do wystawcy parametrem `nexus_signup` — `signup_context` w `identity.account.created` (`docs/architecture/identity.md`, `docs/architecture/website.md`, rozdział „Logowanie i rejestracja (`nexus-identity`, Nexus Home)”).
3. Po `GET /api/home/v1/auth/callback` BFF kieruje: `plan=premium` — `/premium?tier=<tier>&from=website:<source bez prefiksu witryna->` (oferta Premium z wybranym planem, bez automatycznego obciążenia), `app` — `url` aplikacji z rejestru, inaczej `return_to` albo `/`.
4. `nexus-identity` waliduje `redirect_uri` swoich klientów niezależnie (`docs/architecture/identity.md`, rozdział „Rejestr klientów OIDC (25 repozytoriów)”); walidacja `return_to` w Home dotyczy tylko powrotu po zalogowaniu do Home.

Wymagania do `docs/architecture/identity.md` wynikające z ekranu: obsługa `prompt=create` w `/oauth/authorize` z przekierowaniem na `/zaloguj?interakcja=<id>` i krokiem `register`; parametr `nexus_signup` — `signup_context`; pole `locale` w `POST /registrations`; adres kontynuacji interakcji w odpowiedzi sukcesu `POST /sessions*`.

### 2.9 Zależności, wdrożenie i bezpieczeństwo

#### 2.9.1 Zależności od innych składników

| Składnik | Co Nexus Home bierze | Kontrakt |
|---|---|---|
| `nexus-identity` (`docs/architecture/identity.md`) | klienci `nexus-home-web`, `nexus-home-service`, JWKS, tokeny z oświadczeniami planu; API interakcji logowania i rejestracji (A.4.2); API konta `/api/identity/v1/me/*` (A.4.3); procedury usunięcia i eksportu (`/me/deletion`, `/me/exports`, `receipts`, `exports/{id}/parts/home`); zdarzenia `identity.*`; konsument `home.preferences.changed` (kopia `locale`, `time_zone`) | `docs/architecture/identity.md`, rozstrzygnięcia „Usunięcie konta” i „Eksport danych” |
| `docs/architecture/billing.md`, część „Model uprawnień Free/Premium” | znaczenie `nexus_plan`, `nexus_active`, `nexus_tier`; stany konta (rozdział „Stany konta i przejścia”); `reason` z katalogu; migawka `GET /api/billing/v1/entitlements/{sub}` z `services`, `limits`, `usage`, `paid_state`, `org_id`; klucze `storage.bytes`, `home.devices` | rozwiązanie „Model uprawnień Free/Premium”, rozstrzygnięcie „Uprawnienia Free/Premium” |
| `nexus-billing` (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”) | trasy `/api/billing/v1/*` dla ekranu planu (pakiet `nexus-billing-client`); warunek „opłacany plan blokuje usunięcie”; zdarzenia `billing.*`; adres powrotu Checkoutu z `DANACO_NEXUS_2_BILLING_HOME_URL` | rozwiązanie „Rozliczenia i płatności” |
| `nexus-design` (`docs/architecture/design.md`) | `@nexus/design-shell` (`/core`, `/theme`, `/react`, `/theme-boot.js`), `@nexus/design-react` (z `/auth`), `@nexus/design-tokens`, `@nexus/design-tailwind`, `@nexus/design-icons`; `Skeleton`, komponent slotu rozszerzeń, ekran uruchomienia | rozwiązanie „System projektowy i nawigacja między aplikacjami” |
| `nexus-platform` (`docs/architecture/platform.md`, części „Usługi serwera, środowiska, izolacja, panel operatora” i „Potok repozytoriów i wydań, budowa główna”) | PostgreSQL, Valkey z ACL, Caddy z rejestru `skladniki.json`, sekrety (`LoadCredential`), jednostki systemd, porty; potok kontrola jakości — przedsionek repozytorium — produkcja wewnętrzna; `registry/apps.json` z budowy głównej; rejestr pakietów; pakiety `nexus-api-contracts`, `@nexus/api-contracts`; katalog problemów | rozwiązanie „Potok repozytoriów i wydań” |
| `docs/architecture/overview.md` | schemat rejestru, `shell-context.schema.json`, katalog problemów, koperta zdarzeń, kontrakt punktu rozszerzenia, topologia adresów (`urls.<etap>.json`) | `docs/architecture/overview.md` |
| (migracja z Nexusa 1.0 – poza planem 2.0) | przeniesienie `ustawienia_konta` i `portal_users.company` według rozdziału „Odwzorowanie `ustawienia_konta` i `portal_users.company` przy migracji”; przekierowania starych adresów na trasy Home | rozwiązanie „Start bez migracji danych z Nexusa 1.0” |
| r04 | transport zdarzeń (biblioteka szyny, instancja Valkey szyny) | `docs/adr/0004-shared-data-and-sync.md` |
| r07 | moduł `notifications` w tym samym repozytorium (rozdział „Centrum powiadomień”) | `docs/adr/0007-notifications.md` |
| r13 | format części eksportu ze wszystkich aplikacji | `docs/adr/0013-security-and-gdpr.md` |

#### 2.9.2 Wdrożenie na platformie (wejście dla `docs/architecture/platform.md`, części „Usługi serwera, środowiska, izolacja, panel operatora”)

| Element | Ustalenie |
|---|---|
| Jednostki produkcji | `danaco-nexus-home` (BFF: `uvicorn home_api.main` — trasy publiczne i `/health/*` na `127.0.0.1:<port>`, trasy wewnętrzne i `/metrics` na `127.0.0.1:<port>`), **`danaco-nexus-home-events`** (outbox — transport rozwiązania „Wspólne dane i synchronizacja”, konsumenci zdarzeń, kolejka `export_parts`, sprzątanie `share_item` i `idempotency_record`; bez portu HTTP) |
| Przedsionek repozytorium | `danaco-nexus-home-przedsionek`, `danaco-nexus-home-events-przedsionek`; konto `nexus-home-przedsionek`; baza `nexus_home_przedsionek`; porty 9205 (HTTP), 9206 (wewnętrzny); host `home.przedsionek.danaco-nexus.pl`; wystawca OIDC przedsionka ekosystemu (`https://test.danaco-nexus.pl`, `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Usługi wspólne (w posiadaniu `platforma`)”) |
| Przedsionek ekosystemu | `danaco-nexus-home-test`, `danaco-nexus-home-events-test`; konto `nexus-home-test`; baza `nexus_home_test`; prefiks Valkey `test:home:`; host `home.test.danaco-nexus.pl`, ekran `/zaloguj` na `test.danaco-nexus.pl`; porty 9207 (HTTP), 9208 (wewnętrzny); wersja z `components.lock.json` budowy głównej (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”) |
| Konto, baza, Valkey produkcji | `nexus-home`, `nexus_home` / `nexus_home_app`, `nexus_home_migrator`, użytkownik Valkey `nexus_home` (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Tabela docelowa: 26 składników”) |
| Pliki statyczne | `pliki/web/app` (aplikacja) i `pliki/web/login` (ekran `/zaloguj`) wersji z rejestru artefaktów (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”) — `file_server` |
| Limity jednostek | `danaco-nexus-home`: `MemoryMax=512M`, `TasksMax=256`; `-events`: `MemoryMax=256M`, `TasksMax=64` (wartości do rejestru `skladniki.json`) |

Trasy Caddy (jedno źródło: wpis `home` w `nexus-platform/uslugi/skladniki.json`, render `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Caddy: jedno źródło konfiguracji”; artefakt nie niesie fragmentu Caddy). Strona główna `danaco-nexus.pl/` należy do witryny:

| Wariant adresów | Host | Ścieżki Nexus Home | Uwagi |
|---|---|---|---|
| oba | `danaco-nexus.pl` (wystawca) | `/zaloguj` — `file_server` `web/login` z `try_files {path} /zaloguj/index.html` | obsługa przed witryną |
| ścieżki | `danaco-nexus.pl` | `/home`, `/home/*` — `file_server` `web/app` z `try_files` na `/home/index.html`; `/home/share-target`, `/home/avatars/*`, `/api/home/v1/*` — `reverse_proxy 127.0.0.1:<port>` | strona główna `/` i pozostałe ścieżki należą do witryny (ostatni `handle`) |
| poddomeny (rekomendacja `docs/architecture/overview.md`) | `home.danaco-nexus.pl` | `/share-target`, `/avatars/*`, `/api/home/v1/*` — `127.0.0.1:<port>`; reszta — `file_server` `web/app` z `try_files` na `/index.html` | własny blok z `import nexus-naglowki` i `handle_errors` (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Repozytorium i moduły `nexus-platform` (część eksploatacyjna)”) |
| oba | każdy host Home | `/api/home/v1/internal/*`, `/health/*`, `/metrics` — `respond 404` | port wewnętrzny 9201 nie jest celem Caddy |

#### 2.9.3 Bezpieczeństwo i limity

| Obszar | Ustalenie |
|---|---|
| Sesja | ciasteczko `__Host-nexus_home_session` (`Secure`, `HttpOnly`, `SameSite=Lax`, `Path=/`), wartość losowa 256 bitów; tokeny tylko po stronie BFF, zaszyfrowane AES-GCM kluczem z sekretu (wzorzec `packages/bff/src/crypto.ts`); odświeżanie 30 s przed wygaśnięciem (`REFRESH_MARGIN_MS`); przeglądarka nigdy nie widzi tokenów. W wariancie ścieżek (host wspólny z witryną) ciasteczko `__Host-` z `Path=/` jest wysyłane do całego `danaco-nexus.pl`; odrębność zapewnia unikalna nazwa, a BFF Home przyjmuje je tylko na swoich trasach |
| Uwierzytelnienie klienta | `private_key_jwt` dla `nexus-home-web` i `nexus-home-service`; brak sekretów współdzielonych |
| CSRF | `SameSite=Lax` + wymagany nagłówek **`X-Nexus-Request: 1`** + zgodny nagłówek **`Origin`** (lista pochodzeń z rejestru etapu) dla metod zmieniających stan; `POST /share-target` (bez nagłówka — wysyła system) przyjmowany tylko z `Sec-Fetch-Site` ∈ {`same-origin`, `none`} |
| Nagłówki | CSP bez `unsafe-inline` dla skryptów (wzorzec `packages/bff/src/csp.ts`, `theme-boot.js` jako plik), `Strict-Transport-Security`, `X-Content-Type-Options`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy` (audyt 06: nagłówki bezpieczeństwa — `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, dla Caddy, `import nexus-naglowki`) |
| Trasy wewnętrzne | `/api/home/v1/internal/*` wyłącznie na porcie 9201, token z zakresem `nexus.home.internal`, `aud=nexus-home` i klient z listy `x-nexus-clients`; Caddy zwraca 404; `/health/*` (port 9200) i `/metrics` (port 9201) bez tokenu, tylko `127.0.0.1`, odrzucenie żądań z nagłówkami proxy |
| Izolacja kont | każde zapytanie filtrowane po `sub` z sesji; cudze `export_id`, `device_id`, `share_id`, `notice_id` — 404 `nie-znaleziono` |
| Operacje wrażliwe | świeże uwierzytelnienie ≤ 600 s dla hasła, adresu, MFA, passkeys, kont zewnętrznych, kluczy urządzeń, usunięcia konta i eksportu; 401 `wymagane-logowanie` z `max_age` i `login_url` |
| `return_to` | tylko ścieżki względne Nexus Home lub adresy z `registry/apps.json` bieżącego etapu (ochrona przed otwartym przekierowaniem); walidacja w BFF |
| Limity żądań (Valkey) | `PATCH /preferences`, `/shell/preferences` i `/apps/*/settings`: 60/min na konto; `security/*`: 10/min na konto; `account/export`: 1/24 h (egzekwuje też identity); `account/deletion`: 5/h; `auth/login` i `auth/login?screen=register`: 30/min na IP; `POST /share-target`: 10/h na konto; `premium-extension-events`: 60/h na konto; przekroczenie — 429 `zbyt-wiele-zadan` z `Retry-After`; limity ekranu `/zaloguj` egzekwuje `nexus-identity` (licznik po koncie i IP — audyt 06) |
| Rozmiary | `app_settings.settings` ≤ 16 KB; awatar ≤ 2 MB; udostępnianie ≤ 20 MB i ≤ 10 plików; `notifications.apps` tylko identyfikatory z rejestru |
| Dzienniki | JSON z `request_id`, `sub` jako skrót; bez wartości preferencji, bez parametrów `return_to`/`source` i bez treści błędów identity zawierających dane osobowe |
| Eksport | część `home.json` przechowywana do potwierdzenia przyjęcia przez identity, potem usuwana; archiwum całości i odnośnik podpisany prowadzi `nexus-identity` |
| AI | brak wywołań modeli w jakiejkolwiek ścieżce Free (rozdział „Free bez AI”) |

### 2.10 Centrum powiadomień (moduł `notifications`, rozwiązanie „Powiadomienia w ekosystemie Nexus”)

Centrum powiadomień ekosystemu działa w repozytorium `nexus-home`; projekt szczegółowy, katalog źródeł, kanały i kroki wdrożenia (rozdział „Kroki wdrożenia”) są w `docs/adr/0007-notifications.md`. Nakład liczony jest raz, w temacie rozwiązania „Powiadomienia w ekosystemie Nexus” (plan wykonawczy `overview` (poza repozytorium), rozdział „Tematy przekrojowe (liczone raz, poza sumami składników)”), nie w krokach `home.*`.

| Element | Ustalenie |
|---|---|
| Kod | moduł `apps/home-api/home_api/notifications/` (API, katalog `catalog.json`, kanały Web Push, FCM, APNs, e-mail, w aplikacji) i proces `dispatcher` uruchamiany jako `danaco-nexus-home-notifier@1`, `@2` |
| Porty | `notifier@1` 9202, `notifier@2` 9203 (`/health/*`, `/metrics`); w przedsionkach z puli 9460–9499 |
| Szyna | grupa `home.notifier` na strumieniach wydawców z katalogu; jedna instancja aktywna dzięki blokadzie doradczej PostgreSQL `home.notifier`; strumień martwych zdarzeń `nexus:events:dead:home.notifier` |
| Dane | schemat `notifications` w bazie `nexus_home`: `notification_devices`, `notification_settings`, `notification_channel_preferences`, `notifications`, `notification_deliveries`, `notification_email_queue`; preferencje ogólne zostają w `shared_preferences.notifications` (rozdział „Podział ustawień i właściciele”) |
| API | `/api/home/v1/notifications*` na porcie 9200 (sesja BFF albo token `aud=nexus-home`); ekrany `{home}/notifications` i `{home}/notifications/preferences` |
| Podglądy treści | `GET /api/<id>/v1/internal/notification-previews/{id}` aplikacji Free tokenem `nexus-home-service`; wobec usług Premium wyłącznie tekst z szablonu i pól `data` (Free bez AI) |
| Usunięcie i eksport konta | dane schematu `notifications` usuwa ten sam konsument `identity.account.deleted` co dane Home (jedno potwierdzenie `receipts/home`); część eksportu `home` zawiera ustawienia powiadomień i historię z ostatnich 90 dni |

---

### 2.11 Wymagania `docs/adr/0013-security-and-gdpr.md` wykonywane w `nexus-home`

| Krok | Element |
|---|---|
| `r13.11` | części eksportu `tozsamosc`, `billing` i 9 usług Premium w `required_parts`; trasa `GET /api/home/v1/account/deletion/preflight` |
| Obowiązek informacyjny o dostawcy modelu | tabela `app.legal_acknowledgement` (`id`, `sub`, `kind` ∈ {`premium-model-info`, `agent-model-info`, `app-grant-info`, `browser-agent-info`, `voice-clone-info`}, `document`, `document_version`, `acknowledged_at`, `client_id`; unikalny (`sub`, `kind`, `document_version`); retencja 6 lat z pseudonimizacją po usunięciu konta); trasy `GET /api/home/v1/legal/{dokument}`, `POST /api/home/v1/legal/acknowledgements`, wewnętrzna `GET /api/home/v1/internal/accounts/{sub}/legal-acknowledgements?kind=` (klienci `nexus-agent-service`, `nexus-agents-service`, `nexus-audio-service`, `nexus-billing-service`; brak potwierdzenia — `403 wymagana-zgoda` z `consent=agent-model-info`); `GET /api/home/v1/activity?cursor=&limit=` — `GET /api/platform/v1/internal/audit/accounts/{sub}` (dziennik bezpieczeństwa konta) — `docs/adr/0013-security-and-gdpr.md`, rozdziały „Umiejscowienie i przepływ” i „Interfejsy” |
| Rejestr czynności przetwarzania | rejestr czynności `docs/zgodnosc/rejestr-czynnosci.yaml` (CZ-1…CZ-29), kontrola 37, DPIA Agent + Memory, CZ-18, CZ-19 |
| E2E usunięcia konta i eksportu na całym ekosystemie | E2E `e2e/usuniecie-konta.spec.ts` i `e2e/eksport.spec.ts` na przedsionku ekosystemu |

## 4. Rejestr decyzji i sprawy do decyzji właściciela

### 4.1 Decyzje przyjęte w zadaniu

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| 1 | Interfejs Nexus Home na stosie React 19 + Vite + PWA z Nexus AI, nie Next.js z `account-center` | przenoszony kod i testy w tym stosie; ten sam stos ma `@nexus/design-shell/react`; SSR zbędny | tak (przed krokiem „Profil”) |
| 2 | BFF w Pythonie (FastAPI), wzorzec sesji z `packages/bff` przepisany | wspólna biblioteka z `nexus-identity` i `nexus-billing` | tak (przed krokiem „Uwierzytelnianie BFF”) |
| 3 | Alembic zamiast `create_all` + `ALTER TABLE` | osobna baza i potok wymagają wersjonowanych migracji z cofaniem | tak |
| 4 | Pola tożsamości (nazwa, adres, potwierdzenie) należą do `nexus-identity`; Nexus Home trzyma firmę (`account_profile.company`) i awatar | jedno źródło oświadczeń tożsamości; firma jest danymi konta dla płatności, nie oświadczeniem | tak |
| 5 | Preferencje rozdzielone na wspólne (`shared_preferences`) i per aplikacja (`app_settings` ze schematem rejestrowanym przez aplikację) | `POLA` mieszały ustawienia konta z ustawieniami czatu; walidacja wykazem zachowana jako schemat | tak |
| 6 | Domyślna aplikacja startowa `home` zamiast `chat`; przy migracji `chat` — `ai` tylko dla Premium | Free nie ma AI; punkt startowy to Nexus Home (zlecenie) | tak |
| 7 | Jeden magazyn wspólnych preferencji w Nexus Home; zapis z ekranu Home i z powłoki każdej aplikacji (przez API wewnętrzne), odczyt przez kontekst powłoki, API wewnętrzne, zdarzenie i `@nexus/preferences-client` (zapis z powłoki innych aplikacji tylko dla `theme` i `reduced_motion`) | jedno źródło prawdy, brak rozjazdu motywu między aplikacjami | tak |
| 8 | Konflikty: scalanie per klucz, `version` + `If-Match`/412 w interfejsie Home i powłoce, zapis ostatni wygrywa dla zmian offline | preferencje to małe, niezależne klucze; pełne CRDT zbędne | tak |
| 9 | Ustawienia poczty (skrzynki, aliasy, domeny, grupy) z `account-center` idą do `nexus-mail`, nie do Nexus Home | to dane domenowe aplikacji Mail | tak |
| 10 | Punkt `home.dashboard.agent` (`place.placement` = `dashboard_card`) w pliku `extensions/premium.json`, slot `@nexus/design-shell`, bez importu kodu `nexus-agent` w Home | rozstrzygnięcie „Punkty Premium w aplikacjach Free”; jeden mechanizm rozszerzeń; „Free bez AI” sprawdzalne testem sieci | tak |
| 11 | Eksport koordynuje `nexus-identity`; Home dostarcza część `home` i prowadzi przepływ interfejsu | rozstrzygnięcie „Eksport danych” | tak |
| 12 | Ekran logowania i rejestracji jest kodem `nexus-home` w osobnej aplikacji `apps/home-login`, podawanym na hoście wystawcy pod jedną ścieżką `/zaloguj` | `docs/architecture/identity.md`, decyzja „Ekrany logowania, rejestracji, MFA, zgody, odzyskiwania i limitu urządzeń należą do `nexus-home`”; ciasteczko `__Host-nexus_id` i CSRF identity wymagają tego samego pochodzenia | tak |
| 13 | Klient `nexus-home-web`: `private_key_jwt`, powrót `<adres Home>/api/home/v1/auth/callback`, zakresy `openid profile email offline_access nexus.home.read nexus.home.write nexus.identity.read nexus.identity.write nexus.billing.read nexus.billing.write`, odbiorcy `nexus-home`, `nexus-identity`, `nexus-billing`; `nexus-home-service` z `nexus.identity.internal`, `nexus.billing.internal` | rozstrzygnięcia „Prefiks tras” i „Tokeny” | tak |
| 14 | Świeże uwierzytelnienie: 600 s, problem 401 `wymagane-logowanie` z `reason=reauthentication`, `max_age` i `login_url` | wartość egzekwuje `nexus-identity` | tak |
| 15 | Język (`language`) i strefa czasowa (`time_zone`) w `shared_preferences` Nexus Home; kopia w `nexus-identity` (`accounts.locale`, `time_zone`) przez `home.preferences.changed` dla oświadczeń; wartość początkowa z `identity.account.created` | jedno źródło preferencji wspólnych, kopia tylko dla oświadczeń tokenu | tak |
| 16 | Kontekst powłoki `GET /api/home/v1/shell/context` i `PATCH /api/home/v1/shell/preferences`; wersja wewnętrzna `GET /api/home/v1/internal/accounts/{sub}/shell-context`; `GET /api/home/v1/apps` tylko dla panelu; `status` rejestru `available`/`planned`, `state` konta `available`/`locked`/`maintenance`/`hidden` | `docs/architecture/overview.md`, załącznik „Rejestr aplikacji”; zapis tras według rozstrzygnięcia „Prefiks tras” | tak |
| 17 | `theme` ∈ {`system`, `light`, `dark`} w CHECK; `amoled` jako wariant urządzenia w `@nexus/design-shell/theme`; jedno miejsce kodu motywu, `@nexus/preferences-client` go ponownie eksportuje | `docs/architecture/design.md`, rozdział „Model danych” | tak |
| 18 | Widoki płatności w `nexus-home/nexus-home-app/apps/home-web/src/features/plan/` (przeniesione `frontend/src/platnosci`), moduł BFF `plan` z trasami `/api/home/v1/plan/*`, ciało checkoutu `{tier, period, coupon?, accept_terms, immediate_performance}`, kwota z VAT na ekranie przed zakupem; `packages/billing-ui` i `billing_proxy` nie powstają | ekran planu jest częścią konta; logika płatności zostaje w `nexus-billing` | tak |
| 19 | Sekcja Premium i punkt `home.dashboard.agent` zależą od `plan=premium ∧ active=true ∧ service ∈ services`; okresu próbnego nie ma (załącznik „Oferta, ceny i limity planów”) | `docs/architecture/overview.md`, załącznik „Tokeny użytkownika i oświadczenia planu” (niezmiennik `nexus_plan=premium ⇒ nexus_active=true`) | tak |
| 20 | Jednostka `danaco-nexus-home-events`; kontrola stanu `/health/live`, `/health/ready`, metryki `/metrics` na 9201; Caddy: Home tylko `/home*` (ścieżki) albo `home.` (poddomeny) oraz `/zaloguj` na hoście wystawcy — strona główna należy do witryny | rozstrzygnięcie „Kontrola stanu i metryki” | tak |
| 21 | Awatar w katalogu danych składnika Home, nie w Nexus Cloud | brak zależności fundamentu od aplikacji Free | tak |
| 22 | Usunięcie konta: konsument `identity.account.deleted` z potwierdzeniem `receipts/home`; Nexus Home nie publikuje własnych zdarzeń o usunięciu konta | rozstrzygnięcie „Usunięcie konta”, `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu” | tak |
| 23 | Trasy SPA Home zgodne z przekierowaniami (migracja z Nexusa 1.0 – poza planem 2.0): `/account`, `/security`, `/devices`, `/settings`, `/billing`, `/premium`, `/support`, `/notifications`, `/notifications/preferences`, `/share-target`, `/organization/join` (względem `{home}`) | jeden zestaw adresów dla migracji i aplikacji | tak |
| 24 | Zapis tras według rozstrzygnięcia „Prefiks tras” (`/api/home/v1/…`, `/api/home/v1/internal/…`), trasy innych składników w tym samym zapisie (`/api/identity/v1/…`, `/api/billing/v1/…`) | `docs/architecture/overview.md`, załącznik „Kontrakty wspólne — treść pełna”, rozdział „Adresy, format, opis” | tak (zmiana prefiksu w jednym miejscu routera) |
| 25 | Porty 9200 (HTTP: trasy publiczne, `/health/*`), 9201 (wewnętrzny: `/api/home/v1/internal/*`, `/metrics`), 9202–9203 (`notifier`), przedsionek składnika 9205/9206, przedsionek ekosystemu 9207/9208 | rozstrzygnięcie „Porty”; `home` ma `n = 0` | tak |
| 26 | Zakres wewnętrzny jeden: `nexus.home.internal`, z listą klientów per operacja | rozstrzygnięcie „Tokeny” (`nexus.<id>.internal`) | tak |
| 27 | Kody błędów według rozstrzygnięcia „Błędy HTTP” (`wymagane-logowanie`, `brak-uprawnien`, `wymagany-premium`, `limit-planu`, `zbyt-wiele-zadan`, `konflikt`), pozostałe z katalogu `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)” | jedna wersja nazw w ekosystemie | tak |
| 28 | Rejestracja z witryny przez `GET /api/home/v1/auth/login?screen=register` z `plan`, `app`, `tier`, `source`, `return_to`; atrybucja w `signup_context` zdarzenia identity; `signup_attribution` i `home.signup.attributed` usunięte | `docs/architecture/website.md`, decyzja „Wezwania do działania prowadzą do jednej trasy BFF Nexus Home”, plan wykonawczy `overview` (poza repozytorium) | tak |
| 29 | Zdarzenia lejka punktów Premium `home.premium_extension.viewed` / `.activated` przez `POST /api/home/v1/premium-extension-events` | rozstrzygnięcie „Punkty Premium w aplikacjach Free” | tak |
| 30 | Środowiska: przedsionek repozytorium `-przedsionek` / `_przedsionek` / `home.przedsionek.danaco-nexus.pl`; przedsionek ekosystemu `-test` / `_test` / `home.test.danaco-nexus.pl` | rozstrzygnięcie „Środowiska”, `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Konwencja środowisk” | tak (przed założeniem kont) |
| 31 | Koperta z `id` UUIDv7 i `source` = `nexus-home/<proces>`; `event_outbox` z kolumnami `id`, `stream`, `envelope`, `attempts`, `last_error`, `created_at`, `published_at` | rozstrzygnięcia „Koperta zdarzeń” i „Tabela wychodząca” | tak (przed krokiem „Model danych i migracje”) |

### 4.2 Sprawy do decyzji właściciela

| Nr | Sprawa | Warianty | Rekomendacja |
|---|---|---|---|
| 1 | Okres karencji przy usunięciu konta | (a) usunięcie natychmiast po żądaniu, jak dziś (`portal.py` w. 818–869); (b) 14 dni na odwołanie, konto zablokowane | (b) — chroni przed pomyłką i przejęciem sesji; wymaga zgody `docs/architecture/identity.md` i zmiany regulaminu. NIEZNANE — do decyzji właściciela |
| 2 | Język interfejsu poza polskim | (a) tylko `pl` w pierwszym wydaniu; (b) `pl` + `en` | (a), z kluczem `language` i plikami `i18n` gotowymi na `en` |
| 3 | Awatar użytkownika | (a) bez awatara (inicjały); (b) awatar w katalogu danych Nexus Home (decyzja „Awatar w katalogu danych składnika Home, nie w Nexus Cloud”) | (b) — wspólny dla Mail, Chat, Contacts przez oświadczenie `picture`; jeśli (a), krok „Profil” krótszy o 0,5 osobodnia |
| 4 | Ukrywanie kafelków aplikacji Free przez użytkownika | (a) dozwolone; (b) zawsze widoczne wszystkie 10 | (a) w panelu, przełącznik powłoki pokazuje zawsze wszystkie dostępne |
| 5 | Formularz wydawania kluczy urządzeń `nxd_` (rozszerzenie, Nexus Desktop) | (a) w Nexus Home na stałe; (b) wygaszenie kluczy na rzecz logowania OIDC aplikacji natywnych (rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) według warunku `docs/architecture/identity.md` rozdz. B.4 | (b), formularz w Home tylko do wygaszenia — decyzja razem z `docs/architecture/identity.md` i rozwiązaniem „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” |
| 6 | Kafelki aplikacji Free w stanie `planned` w panelu | (a) pokazać „Wkrótce”; (b) ukryć do wydania | **rozstrzygnięte 04.10.2026:** (b) — nic „w przygotowaniu”, klient widzi tylko produkty wydane |
| 7 | Adres Nexus Home (rozwiązanie „System projektowy i nawigacja między aplikacjami”: poddomeny czy ścieżki — rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji”) | (a) `https://home.danaco-nexus.pl`; (b) `danaco-nexus.pl/home` | (a) — rekomendacja `docs/architecture/overview.md` i rozstrzygnięcia „Poddomeny czy ścieżki dla aplikacji”: osobne pochodzenie, własny service worker i CSP; ekran `/zaloguj` w obu wariantach na hoście wystawcy |

---

## 5. Styki

### 5.1 Z fundamentem

| Składnik | Nexus Home oddaje | Nexus Home oczekuje |
|---|---|---|
| `tozsamosc` (`nexus-identity`) | ekran `/zaloguj` (rozdział „Ekran logowania `/zaloguj`”) na trasach interakcji `docs/architecture/identity.md`, rozdział „API interakcji logowania `/api/identity/v1` (bez tokenu) dla ekranów `/zaloguj…`”; ekrany konta na trasach z rozdziału „API `/api/identity/v1/me` — konto zalogowanego”; wpisy klientów `nexus-home-web` i `nexus-home-service` do `clients/clients.json` (rozdział „Klienci OIDC i zakresy”); potwierdzenie usunięcia `receipts/home`; część eksportu `home`; zdarzenie `home.preferences.changed` jako źródło kopii `locale` i `time_zone` | klient `nexus-home-web` z powrotem `/api/home/v1/auth/callback`, zakresami z rozdziału „Klienci OIDC i zakresy” i odbiorcami `nexus-home`, `nexus-identity`, `nexus-billing` (parametr `resource`); klient `nexus-home-service`; `prompt=create` — `/zaloguj?interakcja=<id>` z krokiem `register`; parametr `nexus_signup` — `signup_context` w `identity.account.created`; pole `locale` w `POST /registrations`; adres kontynuacji w odpowiedzi sukcesu `POST /sessions*`; `PATCH /api/identity/v1/me` bez `locale`, `time_zone`, `company`; konsument `home.preferences.changed`; trasa `GET /api/identity/v1/me/exports/{export_id}`; procedury usunięcia i eksportu według `docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych” |
| `platnosci`, część „Model uprawnień Free/Premium” | odczyt `services` i `reason` jako warunku stanów aplikacji; ekran listy urządzeń dla metryki `home.devices` | `GET /api/billing/v1/entitlements/{sub}` z `plan`, `active`, `tier`, `org_id`, `paid_state`, `services`, `limits`, `usage`; `reason` z katalogu `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”; katalog zakresów z `nexus.home.read`, `nexus.home.write`, `nexus.home.internal` |
| `platnosci`, część „Płatności, kredyty i rozliczenia” | ekran planu `features/plan` i trasy `/api/home/v1/plan/*`; adresy powrotu Checkoutu i Portalu (rozdział „Trasy REST Nexus Home”); `home.profile.changed` i trasa `GET /api/home/v1/internal/accounts/{sub}/profile` (firma jako dane nabywcy); zdarzenia lejka `home.premium_extension.*`, `home.premium_offer.viewed`, `home.onboarding.completed` | trasy `/api/billing/v1/*` dla ekranu planu i pakiet `nexus-billing-client`; ciało checkoutu `{tier, period, coupon?, accept_terms, immediate_performance}`; `upgrade_to` w katalogu; zdarzenia `billing.*`; trasa przyjęcia zaproszenia do organizacji Business (`nexus-workspace`); `nexus-billing` bez pakietu `billing-ui` |
| `design` | kontekst powłoki `GET /api/home/v1/shell/context`, `PATCH /api/home/v1/shell/preferences` i jego wersja wewnętrzna dla BFF innych aplikacji; klucz `theme` ∈ {`system`, `light`, `dark`}; `@nexus/preferences-client` | domyślny `contextUrl` powłoki = `/api/${currentApp}/v1/shell/context`; pole `state` (`available`, `locked`, `maintenance`) w `apps` kontekstu; warunek slotu `agent`: `plan=premium ∧ active=true ∧ "agent" ∈ services`; `ExtensionSlot` z miejscem `dashboard_card` |
| `witryna` | trasy `GET {home}/api/home/v1/auth/login` i `GET {home}/api/home/v1/auth/login?screen=register` z `plan`, `app`, `tier`, `source`, `return_to` (rozdział „Parametry z witryny i walidacja `return_to`”) | adresy wezwań w `adresy.<srodowisko>.json` witryny w tym zapisie; strona cennika i pobierania jako cel przycisków panelu; brak stron `/zaloguj` w witrynie |
| `platforma`, część „Usługi serwera, środowiska, izolacja, panel operatora” | jednostki `danaco-nexus-home`, `danaco-nexus-home-events`, `danaco-nexus-home-notifier@` w trzech środowiskach, limity, wpis `home` w `skladniki.json` (porty i trasy Caddy z rozdziału „Wdrożenie na platformie”), kolejki `outbox` i `export_parts` dla panelu operatora | środowiska według `docs/architecture/overview.md`, załącznik „Konwencja środowisk”; blokada `^/api/[a-z]+/v1/internal/` i `/health/*` w Caddy; `/zaloguj` na hoście wystawcy kierowany do `web/login` |
| `platforma`, część „Potok repozytoriów i wydań, budowa główna” | artefakty `nexus-home` (`web/app`, `web/login`, koło `home-api`) i `@nexus/preferences-client`; `app.manifest.json`, `extensions/premium.json`; kryteria kontroli jakości z kroków „Szkielet repozytorium nexus-home/kod poza elementami budowy głównej” i „Wydanie”; podział testów `apps/*/e2e` (aplikacja) i `e2e/` (przekrojowe budowy głównej) | szablon CI, rejestr produkcji wewnętrznej, budowa główna z `registry/apps.json` i `registry/extensions.json`, klient `nexus-platform-pipeline-service` do rejestracji schematów ustawień, test dymny na `/health/ready` i z logowaniem |
| `migracja` | odwzorowanie `ustawienia_konta` i `portal_users.company` (rozdział „Odwzorowanie `ustawienia_konta` i `portal_users.company` przy migracji”); trasy SPA (`/account`, `/security`, `/devices`, `/settings`, `/billing`, `/share-target` z 308, `/organization/join`) i mapa `contracts/przekierowania/konto.json`; komunikat `migrated` przy `identity.account.created` z `method=migration` | przekierowania: `/zaloguj` — bez przekierowania (`next` — `return_to` przez `auth/login`); `/wyprobuj` — `{home}/api/home/v1/auth/login?screen=register&source=witryna-wyprobuj`; `/portal/konto?token=<t>` — `/zaloguj/nowe-haslo?token=<t>`; `/portal/konto?potwierdzenie=<t>` — `/zaloguj/potwierdzenie?token=<t>`; `/portal/konto` — `{home}/account`; `/portal/grupa?zaproszenie=<t>` — `{home}/organization/join?invitation=<t>`; `/m/platnosci` — `{home}/billing` |
| `docs/architecture/overview.md` (kontrakty) | kształt kontekstu powłoki i jego wersji wewnętrznej; zdarzenia `home.*` w katalogu załącznika „Katalog zdarzeń fundamentu”; trasa `GET /api/home/v1/internal/accounts/{sub}/profile` w załączniku „Uwierzytelnianie między usługami” | kontrakty załącznika „Kontrakty wspólne — treść pełna” bez wariantów |

### 5.2 Z aplikacjami Free

| Odbiorca | Nexus Home oddaje | Nexus Home oczekuje |
|---|---|---|
| wszystkie 10 aplikacji | `@nexus/preferences-client`, API wewnętrzne preferencji (odczyt i zapis motywu z powłoki), ustawień i kontekstu powłoki (`/api/home/v1/internal/*`, zakres `nexus.home.internal`), zdarzenia `home.preferences.changed` (z `language`, `time_zone`), `home.settings.changed`, kafelki w panelu, głębokie odsyłacze, flaga przerwy technicznej w kontekście | schemat JSON ustawień interfejsu aplikacji rejestrowany przy wdrożeniu; `app.manifest.json`; kategorie powiadomień aplikacji (dla `notifications.apps`); w BFF aplikacji trasy `GET /api/<id>/v1/shell/context` i `PATCH /api/<id>/v1/shell/preferences` (pomocnik biblioteki wspólnej); `extensions/premium.json` z punktami aplikacji |
| `nexus-mail` | odsyłacze z kafelka do ustawień skrzynek; przekazanie funkcji skrzynek, aliasów, domen i grup z `account-center`; cel `mail` udostępniania | ekrany zarządzania skrzynkami w Nexus Mail; API szkicu wiadomości z załącznikami |
| `nexus-cloud` | cel `cloud` udostępniania | API przyjęcia plików tokenem użytkownika; zgłaszanie zajętości do `nexus-billing` (licznik miejsca planu w panelu) |
| `nexus-one` | `start_app`, `theme`, `language` dla WebUI i strony startowej przeglądarki | odczyt preferencji przez API wewnętrzne Home (serwer Sync jako klient `nexus-one-service`) |
| `nexus-calendar` | `time_zone`, `week_start`, `date_format` jako jedno źródło | odczyt z kontekstu albo zdarzenia; brak własnej kopii strefy w ustawieniach Calendar |
| eksport i usunięcie (wszystkie aplikacje) | — | części eksportu do `PUT /api/identity/v1/internal/exports/{id}/parts/{skladnik}` po `identity.account.export_requested`; usunięcie danych po `identity.account.deleted` z potwierdzeniem `receipts/{skladnik}` w `nexus-identity` (`docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”); Nexus Home nie przyjmuje części innych składników |
| r04 | `event_outbox` i koperty zdarzeń `home.*` (rozstrzygnięcia „Koperta zdarzeń” i „Tabela wychodząca”) | transport, gwarancje dostarczenia, nazwa strumienia dla kolumny `stream` |
| r07 | `notifications` z rozdziału „Podział ustawień i właściciele” jako jedyne źródło preferencji powiadomień; przeniesienie `push_subscriptions` do centrum powiadomień (migracja z Nexusa 1.0 — poza planem 2.0) | komponent subskrypcji push tej przeglądarki do osadzenia w `NotificationsSection`; licznik nieprzeczytanych dla powłoki |
| r14 | zdarzenia `home.onboarding.completed`, `home.premium_extension.viewed`, `home.premium_extension.activated`; punkty styku w panelu (przycisk „Zobacz plany”), banery propozycji planu przy limitach | treść i ceny planów (przez `nexus-billing`, załącznik „Oferta, ceny i limity planów”) |
| r15 | odsyłacz „Pomoc” w menu konta, strony typów problemów | adres centrum pomocy i strony stanu usług |

### 5.3 Z usługami Nexus Premium

| Odbiorca | Nexus Home oddaje | Nexus Home oczekuje |
|---|---|---|
| `nexus-agent` (Agent Nexus) | punkt rozszerzenia `home.dashboard.agent` (`extensions/premium.json`, `place.placement` = `dashboard_card`), pokazywany przy `plan=premium ∧ active=true ∧ "agent" ∈ services` ; `language` i `time_zone` przez kontekst i `home.preferences.changed`; cel `agent` udostępniania tylko w przeglądarce | rejestracje działań dla punktu `home.dashboard.agent` (na przykład „Zapytaj Agenta Nexus”, „Ostatnie zadania”) w kontrakcie `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”; brak jakiegokolwiek kodu w budowie Free |
| `nexus-ai`, `nexus-workspace` | `app_settings` dla `send_key`, `voice`, `code_editor` (przeniesione z `POLA` i `ustawienia/index.tsx`) | schematy ustawień tych aplikacji |
| `nexus-workspace` | ekran `/organization/join` przekazujący przeglądarkę z tokenem zaproszenia | adres przyjęcia zaproszenia do organizacji Business; członkowie i role organizacji w Workspace |
| `nexus-memory` | — | obsługa `identity.account.deleted` i `identity.account.export_requested` (część eksportu) |
| r13 | przepływ interfejsu eksportu i usunięcia, część `home` eksportu | format części eksportu i procedura usunięcia we wszystkich aplikacjach (koordynacja `nexus-identity`) |
| r09 | ekran `/zaloguj` jako wspólny dla klientów natywnych (przeglądarka systemowa) | decyzja o kluczach urządzeń i aplikacjach natywnych (sprawa „Formularz wydawania kluczy urządzeń `nxd_`” z rozdziału „Sprawy do decyzji właściciela”) |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0009-mobile-and-desktop-clients.md -->
<!-- Responsibility:   Documents 0009-mobile-and-desktop-clients.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Klasa dokumentu | rozwiązanie tego tematu (warstwa: klienci wszystkich warstw; wykonawca główny `home`) |
| Zlecenie | `docs/architecture/product-vision.md` (właściciel, 2026-10-03) |
| Podstawa | `docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”, rozdziały „Tożsamość: jeden dostawca OIDC”, „System projektowy, powłoka i rejestr aplikacji” i „Klienci natywni”; `docs/architecture/ecosystem-structure.md` rozdz. o nośnikach; plan wykonawczy `overview` (poza repozytorium) (etap „Agent Nexus i usługi Premium”, decyzje „Repozytoria klientów natywnych” i „Płatność Premium w aplikacjach sklepowych”); `docs/architecture/ai.md`, rozdział „Migracja kodu” i plan wykonawczy `ai` (poza repozytorium), rozdział „Klienci natywni” (pierwsza wersja tego rozwiązania); `docs/architecture/platform.md`, rozdziały „Klienci natywni i rozszerzenie — miejsce w potoku” i „Sekrety potoku i środowisk, uprawnienia kont potoku”; `docs/architecture/one.md` (serwer aktualizacji, porty 9280–9288); `docs/architecture/identity.md`, rozdział „Rejestr klientów OIDC (25 repozytoriów)” (rejestr klientów); `docs/architecture/agent-nexus.md` (narzędzia `pc_*`, decyzja „Przypisania sporne narzędzi”) |
| Stan faktyczny sprawdzony | 2026-10-04, odczyt repozytoriów: kod Nexusa AI 1.0, katalog `aplikacja` kodu Nexus Mail 1.0, `nexus-one-1` (dziś `<katalog repozytoriów>/nexus-one`; bez zmian w repozytoriach) |
| Autor | Danaco Official |
| Data | 2026-10-04 |
| Hierarchia przy sprzeczności | `docs/architecture/product-vision.md` — rozstrzygnięcia wiążące — `docs/architecture/overview.md` i dokumenty fundamentu (`docs/architecture/platform.md`, `docs/architecture/identity.md`, `docs/architecture/home.md`) — ten dokument — `docs/architecture/ai.md`, rozdział „Migracja kodu” |

## Spis treści

1. Wynik w skrócie
2. Stan wyjściowy klientów (fakty)
3. Ocena stosów i decyzja
4. Architektura: powłoka natywna Nexus Home z modułami aplikacji
5. Interfejsy: most `@nexus/native`, API, zdarzenia, schematy danych
6. Tożsamość i tokeny w klientach natywnych
7. Free bez AI w klientach
8. Repozytoria, potok i wejście do budowy głównej
9. Aktualizacje przez serwer aktualizacji Nexus One
10. Sklepy i podpisywanie
11. Rozszerzenie przeglądarki
12. Nexus One w ekosystemie klientów
13. Wpływ na aplikacje i usługi
14. Kroki wdrożenia z kryteriami ukończenia i nakładem
15. Ryzyka i blokady zewnętrzne
16. Decyzje właściciela (otwarte, z rekomendacją)
17. Ujednolicenia względem innych dokumentów (do scalenia)
18. Rejestr decyzji tego rozwiązania

---

## 1. Wynik w skrócie

| Sprawa | Rozstrzygnięcie |
|---|---|
| Jeden stos klientów | **jeden kod interfejsu web** (aplikacje React z `@nexus/design` i `@nexus/design-shell`, każda budowana w swoim repozytorium) uruchamiany w trzech nośnikach: **przeglądarka (PWA)**, **Capacitor 8** (Android, iOS), **Tauri 2** (Windows, macOS, Linux); różnice platform zamyka jedna umowa mostu **`@nexus/native`** |
| Powłoka natywna | **jedna aplikacja „Nexus”** w każdym sklepie (`pl.danaco.nexus`): logowanie Nexus Home, panel startowy, przełącznik aplikacji i 10 aplikacji Free wbudowanych w paczkę; usługi Premium dociągane po potwierdzeniu planu |
| Nexus One | zostaje **osobną aplikacją** (Chromium 154); łączy się z ekosystemem panelem bocznym i kontem, nie jest powłoką dla innych aplikacji |
| Wygaszane nośniki | Nexus Desktop (Electron 44, `nexus-ai/desktop`), Nexus Mail mobile (Expo 57, `nexus-mail/apps/mobile`), Nexus Mail desktop jako osobna aplikacja (Tauri 2, `nexus-mail/apps/desktop` — kod przechodzi do powłoki desktop), dzisiejsze klucze urządzeń `nxd_…` |
| Repozytoria | `nexus-mobile` (Capacitor), `nexus-desktop` (Tauri 2), most `@nexus/native` w `nexus-home/packages/native-bridge`; rozszerzenie w `nexus-ai/clients/extension`; serwer aktualizacji zostaje w `nexus-one/update-server` (decyzja właściciela „Repozytoria klientów natywnych” — rekomendacja wariant C, 25 — 27 repozytoriów) |
| Dostęp do API z powłoki | wywołania API wyłącznie przez warstwę natywną (`net.fetch`, `net.stream`, `net.socket`), która dokłada token dostępu z odbiorcą `nexus-<id>`; **tokeny nigdy nie trafiają do JavaScriptu** — ta sama zasada co „tokeny tylko po stronie serwera” w BFF przeglądarkowych |
| Aktualizacje | moduły web: z każdą promocją budowy głównej (podpisana lista modułów); kod natywny: sklepy oraz serwer aktualizacji `nexus-one` (nowe trasy `/api/one/v1/updates/...`), kanały `dev` — `beta` — `stable` z rolloutem 10 — 50 — 100% |
| Płatności w sklepach | **zakup w aplikacji** (decyzja właściciela 04.10.2026 „Płatność Premium w aplikacjach sklepowych”): Google Play Billing w Androidzie, StoreKit 2 w iOS; weryfikacja i uprawnienia w `nexus-billing` (kroki „Sprzedaż w Google Play” i „Sprzedaż w App Store” planu `platnosci`); w witrynie i Nexus Home dalej Stripe; jedna aktywna subskrypcja na konto niezależnie od kanału |
| Nakład | **93,5 osobodnia** (pierwsza wersja tego rozwiązania: 75; +14,5 za warstwę sieciową mostu, tryb tokenowy BFF i dostosowanie 19 interfejsów — rozdział „Kroki wdrożenia z kryteriami ukończenia i nakładem”; +4 za zakup w aplikacji (krok „Zakup w aplikacji”), decyzja właściciela 04.10.2026) |

---

## 2. Stan wyjściowy klientów (fakty z repozytoriów, 2026-10-04)

| Klient | Ścieżka | Stos (z plików) | Co robi | Stan |
|---|---|---|---|---|
| Nexus (Android) | `nexus-ai/android` | `@capacitor/android` i `@capacitor/core` 8.5.2; `capacitor.config.json`: `appId` `pl.danaco.nexus`, `server.url` `danaco-nexus.pl`, `appendUserAgent` `NexusAndroid/1` | WebView z witryną produkcyjną; moduły Kotlin w `android/app/src/main/java/pl/danaco/nexus/`: `voice` (rozmowa w tle, VAD, kafelek), `assist` (`NexusRecognitionService`, `NexusSession`, odczyt ekranu), `overlay` (`EdgeTabService`, zrzut ekranu), `access`, `sms`, `notify`, `panel`, `api` (`NexusApi`, `Sse`), `config/DeviceKeyStore.kt` (klucz `nxd_`) | APK spoza sklepu, testy JUnit/Robolectric (`ProtocolTest`, `VadTest`, `WavTest`, `SentencesTest`, `SseParserTest`, `NexusApiTest`, `AndroidSmokeTest`) |
| Nexus Desktop | `nexus-ai/desktop` | `electron` ^44.4.3, `electron-builder` ^26.15.3 (`--win nsis`) | okno, zasobnik, wysuwany panel (`panel.js`, `overlay.js`), pobieranie, agent komputera `src/agent/{connection,tools,paths,powershellPolicy}.js`, okno potwierdzeń `confirm.js` | tylko Windows x64; `podpisz.sh` (osslsigncode) bez certyfikatu; brak automatycznych aktualizacji |
| Rozszerzenie | `nexus-ai/extension` | Manifest wersji 3, `minimum_chrome_version` 116, uprawnienia `storage`, `contextMenus`, `scripting`, `clipboardWrite`, `activeTab`; esbuild, vitest, E2E Playwright | panel na stronie, streszczenia, tłumaczenie, wstawianie w pola; klucz urządzenia wklejany ręcznie | „Załaduj rozpakowane”, brak publikacji |
| PWA | `nexus-ai/frontend` | Vite PWA, service worker, Web Push (VAPID) | instalacja z przeglądarki | produkcyjna |
| Nexus Mail desktop | `nexus-mail/nexus-mail/apps/desktop/src-tauri` | `tauri` 2, `tauri-plugin-notification` 2, `tauri-plugin-opener` 2; `lib.rs` + `main.rs` | okno webmaila, powiadomienia, odnośniki w przeglądarce systemowej | brak paczek i podpisu |
| Nexus Mail mobile | `nexus-mail/nexus-mail/apps/mobile` | Expo 57, React Native 0.86.3 | logowanie PKCE, skrzynka, czytnik, pisanie (JMAP) | wczesny, niewydany |
| Nexus One | `nexus-one-1` | Chromium 154 z łatkami; serwer aktualizacji Go `nexus-infra/update-server` (`/service/update2/json` Omaha 4, `GET /health/live`, `GET /health/ready`, `GET /metrics` w `internal/server/server.go`; `catalog_cmd.go`) | przeglądarka z kontem i Sync | Linux i Windows budowane; Android (faza Androida Nexus One) nierozpoczęty |

Wniosek: dziś są trzy aplikacje Android (jedna wydana spoza sklepu), dwie desktop na dwóch stosach, zero iOS, a każda ma własne logowanie (klucze `nxd_`, PKCE Nexus Mail, OIDC Nexus One).

---

## 3. Ocena stosów i decyzja

### 3.1 Kryteria i wynik (skala 1–5, waga × ocena; maksimum 155)

Ocena przeniesiona z `docs/architecture/ai.md`, rozdział „Co zostaje w repozytorium `nexus-ai` po wydzieleniu 25 składników” i sprawdzona względem faktów z rozdziału „Stan wyjściowy klientów (fakty z repozytoriów, 2026-10-04)”.

| Kryterium | Waga | PWA | Capacitor 8 (mobile) | Electron 44 | Tauri 2 (desktop) | Tauri 2 (mobile) | Expo / RN | Chromium (Nexus One) jako powłoka |
|---|---|---|---|---|---|---|---|---|
| Wspólny kod interfejsu z webem | 5 | 5 | 5 | 5 | 5 | 5 | 2 | 4 |
| Dostęp natywny (usługa w tle z mikrofonem, asystent systemowy, autouzupełnianie haseł, push, skojarzenia plików, zasobnik) | 5 | 1 | 4 | 5 | 4 | 3 | 4 | 3 |
| Kod, który już działa | 4 | 5 | 5 | 4 | 3 | 1 | 2 | 4 |
| Zasoby urządzenia (RAM, rozmiar instalatora) | 3 | 5 | 4 | 2 | 5 | 4 | 3 | 1 |
| Aktualizacje kodu i paczek | 4 | 5 | 4 | 3 | 5 | 3 | 4 | 5 |
| Sklepy | 3 | 2 | 5 | 4 | 4 | 4 | 5 | 2 |
| Bezpieczeństwo (powierzchnia ataku, model uprawnień) | 4 | 5 | 4 | 2 | 5 | 5 | 4 | 4 |
| Testy E2E w strefach serwera (`android`, `windows`, `linux`) | 3 | 5 | 4 | 4 | 4 | 3 | 3 | 2 |
| **Wynik** | | **126** | **136** | **116** | **136** | **109** | **103** | **102** |

### 3.2 Decyzja

**Jeden stos: interfejs web + most `@nexus/native` + dwa nośniki natywne (Capacitor 8 na mobile, Tauri 2 na desktop).**

| Stos | Rola w Nexus 2.0 | Uzasadnienie |
|---|---|---|
| PWA | kanał web wszystkich aplikacji i baza paczek wbudowywanych w powłoki | jedyny kod interfejsu; sama PWA nie daje rozmowy w tle, asystenta systemowego, autouzupełniania Nexus Password ani obecności w App Store |
| Capacitor 8 | powłoka Android i iOS | najwyższy wynik w klasie mobile; moduły Kotlin z `nexus-ai/android` przechodzą jako wtyczki; aktualizacja dzisiejszej aplikacji tym samym `appId` i kluczem |
| Tauri 2 | powłoka Windows, macOS, Linux | najwyższy wynik w klasie desktop; instalator 5–15 MB zamiast 90–150 MB; model `capabilities` domyślnie odmawiający; wbudowany `updater` z obowiązkowym podpisem; punkt startu — szkielet `nexus-mail/apps/desktop` |
| Electron 44 | wygaszony | ta sama rola co Tauri 2 przy 3–10 razy większym zużyciu zasobów; Node w procesie głównym obok agenta komputera z PowerShellem; drugi stos desktop = drugi podpis i drugi kanał aktualizacji |
| Expo / React Native | wygaszony | wymagałby drugiej implementacji widoków 10 aplikacji i 9 usług; aplikacja Nexus Mail mobile ma 6 modułów i nie była wydana |
| Tauri 2 na mobile | odrzucony | mniej dojrzałe wtyczki push i usług pierwszoplanowych; działające moduły Kotlin są napisane pod Capacitor (`BridgeActivity`) |
| Chromium Nexus One | osobna aplikacja usługowa | własny cykl budowy Chromium (godziny); jest przeglądarką, nie kontenerem dla Poczty czy Chmury |

---

## 4. Architektura: powłoka natywna Nexus Home z modułami aplikacji

### 4.1 Model działania

```
                 ┌───────────────────────── paczka „Nexus” (sklep / serwer aktualizacji) ──────────────────────────┐
                 │  warstwa natywna (Kotlin/Swift w nexus-mobile, Rust w nexus-desktop)                            │
                 │   auth (PKCE, Keystore/Keychain/keyring) · net (fetch/stream/socket z tokenem) · push · files    │
                 │   links · updates · modules (lista podpisana, SHA-256, katalog web) · premium: voice/assist/pc   │
                 │──────────────────────────── most @nexus/native (TypeScript) ───────────────────────────────────│
                 │  WebView (Android System WebView / WKWebView / WebView2 / WebKitGTK)                            │
                 │   /apps/home/   powłoka Nexus Home (logowanie, panel, przełącznik)       ← wbudowane (Free)     │
                 │   /apps/mail/ /apps/cloud/ … /apps/search/  10 aplikacji Free           ← wbudowane (Free)     │
                 │   /apps/ai/ /apps/agent/ … 9 usług Premium                               ← dociągane po planie  │
                 └──────────────────────────────────────────────────────────────────────────────────────────────────┘
                           │ net.fetch("mail", "/api/mail/v1/…")  → HTTPS + Authorization: Bearer (aud nexus-mail)
                           ▼
              BFF/API aplikacji (`/api/<id>/v1/...`) — ten sam kod co dla przeglądarki, tryb tokenowy (rozdział „Tryb tokenowy BFF”)
```

| Element | Ustalenie |
|---|---|
| Jednostka interfejsu | aplikacja web z artefaktu produkcji wewnętrznej swojego repozytorium (katalog `web/` zbudowany z `base: './'`) z plikiem `app.manifest.json` rozszerzonym o sekcję `native` (rozdział „Sekcja `native` w `app.manifest.json`”); nie powstaje osobny format modułu |
| Przełączanie aplikacji | pełna nawigacja WebView między lokalnymi ścieżkami `/apps/<id>/`; pasek z przełącznikiem rysuje `@nexus/design-shell` w każdej aplikacji (jak w webie, rozstrzygnięcie „System projektowy i nawigacja między aplikacjami”), dane z `GET /api/<id>/v1/shell/context` przez `net.fetch` |
| Odnośniki między aplikacjami | adresy z `registry/apps.json` (na przykład `https://mail.danaco-nexus.pl/...`) przechwytuje warstwa natywna i zamienia na `/apps/mail/...`; adresy spoza rejestru otwiera przeglądarka systemowa |
| Wbudowane w paczkę | powłoka Nexus Home i 10 aplikacji Free w wersjach z ostatniej promocji publicznej (`components.lock.json` kanału `produkcja`) w chwili budowy klienta — start bez sieci możliwy |
| Dociągane | nowsze wersje modułów Free (po promocji budowy głównej) i moduły Premium (tylko po potwierdzeniu planu) z listy podpisanej (rozdział „Lista modułów i paczki modułów”) |
| Składanie katalogu web | Android/iOS: warstwa natywna składa katalog `files/web/<generacja>/` (wbudowane + zweryfikowane pobrane) i przełącza go metodą `WebView.setServerBasePath()` z `@capacitor/core`, następnie `persistServerBasePath()`; Tauri: własny schemat `nexus-app://` (`register_asynchronous_uri_scheme_protocol`) serwujący pliki z zasobów paczki albo z katalogu danych aplikacji po weryfikacji skrótu |
| Dane offline aplikacji | bez nowej warstwy w powłoce; aplikacje używają własnych mechanizmów (na przykład `packages/sync` Nexus Mail na IndexedDB) według rozstrzygnięcia „Wspólne dane i synchronizacja” |
| Izolacja | wszystkie moduły to kod pierwszej strony z jednego pochodzenia WebView; ochrona: CSP `script-src 'self'` (bez skryptów zdalnych i `eval`), wyłącznie moduły z podpisanej listy, `net.*` dopuszcza tylko hosty z rejestru aplikacji |

### 4.2 Macierz aplikacja × platforma

Oznaczenia: **W** — wbudowana w powłokę, **D** — dociągana po uprawnieniu Premium, **A** — osobna aplikacja, **P** — panel boczny Nexus One, **—** — brak.

| Aplikacja / usługa | Plan | Web | Android | iOS | Windows | macOS | Linux | Nexus One | Rozszerzenie |
|---|---|---|---|---|---|---|---|---|---|
| Nexus Home | Free | W | W | W | W | W | W | P | — |
| Mail | Free | W | W | W | W (+ `mailto:`, `.eml`) | W (+ `mailto:`) | W (+ `mailto:`) | P | — |
| One | Free | — | A (krok „Android (faza budowy Androida linii 1)” planu `one`) | — (silnik WebKit wymagany w App Store; poza zakresem) | A | A (decyzja „Kolejność platform Nexus One”) | A | — | — |
| Cloud | Free | W | W (+ udostępnianie, SAF) | W (+ Files) | W | W | W | P | — |
| Photos | Free | W | W (+ kopia z aparatu) | W (+ kopia z aparatu) | W | W | W | P | — |
| Calendar (z notatkami) | Free | W | W (+ `.ics`) | W (+ `.ics`) | W (+ `.ics`) | W | W | P | — |
| Contacts | Free | W | W (+ `.vcf`) | W (+ `.vcf`) | W (+ `.vcf`) | W | W | P | — |
| Password | Free | W | W (+ `AutofillService`) | W (+ AutoFill Credential Provider) | W | W | W | menedżer haseł One | — |
| Wallet | Free | W | W | W | W | W | W | P | — |
| Chat | Free | W | W (+ FCM) | W (+ APNs) | W | W | W | P | — |
| Search | Free | W | W | W | W | W | W | pole adresu One | — |
| Agent Nexus | Premium | D | D (+ asystent systemowy, języczek) | D (+ skróty App Intents) | D (+ skrót globalny, wykonawca `pc_*`) | D (+ `pc_*`) | D (+ `pc_*`) | P (karta „Zapytaj Nexus”) | — |
| AI | Premium | D | D (+ rozmowa w tle; szkice SMS tylko w `fullApk`) | D (+ rozmowa w tle) | D (+ wysuwany panel) | D | D | P | A (Chrome, Edge) |
| Memory, Workspace, Builder, Studio, Video, Audio, Agents | Premium | D | D | D | D | D | D | Memory i Agents: P | — |

### 4.3 Paczki na platformę

| Platforma | Paczka | Repozytorium | Kanał dystrybucji | Aktualizacja kodu natywnego |
|---|---|---|---|---|
| Android | AAB wariantu `play`; APK wariantu `fullApk` (`READ_SMS`, `REQUEST_INSTALL_PACKAGES`) | `nexus-mobile` | Google Play; `fullApk` z `/download` | Play; `fullApk` — serwer aktualizacji (`/api/one/v1/updates/android/...`) i `PackageInstaller` |
| iOS | IPA | `nexus-mobile` | App Store | App Store |
| Windows | MSI (WiX) i EXE (NSIS), x64 i arm64 | `nexus-desktop` | pobranie + Microsoft Store (aplikacja Win32) | `updater` Tauri (paczka spoza Store); Store dla wersji ze Store |
| macOS | DMG uniwersalna (Developer ID, notaryzacja) | `nexus-desktop` | pobranie | `updater` Tauri |
| Linux | `.deb`, `.rpm`, AppImage | `nexus-desktop` | pobranie, repozytorium pakietów (układ jak `nexus-one`: `dists/stable`, `pool/main`, `rpm/repodata`) | apt/dnf; AppImage przez `updater` |
| Chrome, Edge | ZIP MV3 | `nexus-ai` (`clients/extension`) | Chrome Web Store, Microsoft Edge Add-ons | sklepy |

---

## 5. Interfejsy

### 5.1 Umowa mostu `@nexus/native` (pakiet `nexus-home/packages/native-bridge`)

Jedna definicja TypeScript, trzy implementacje: web (w pakiecie), Capacitor (wtyczki w `nexus-mobile`), Tauri (polecenia Rust w `nexus-desktop`), plus atrapa do testów modułów. Wersja umowy: `bridge` semver; każdy obszar ma własną wersję (`auth@1`, `net@1` …).

| Obszar | Metody | Web | Android | iOS | Desktop (Tauri) | Plan |
|---|---|---|---|---|---|---|
| `runtime@1` | `runtime.info(): {carrier: "web"\|"android"\|"ios"\|"desktop", shellVersion, bridge, areas: Record<string,number>, installId}` | stałe | `BuildConfig` | `Bundle` | `tauri::App` | Free |
| `auth@1` | `auth.status()`, `auth.login({prompt?})`, `auth.logout()`, `auth.onChange(cb)`; **brak** metody zwracającej token | sesja BFF (`/api/<id>/v1/auth/*`) | Custom Tabs + App Links; refresh token w Android Keystore (`EncryptedFile`) | `ASWebAuthenticationSession`; Keychain (`kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly`) | przeglądarka systemowa + pętla zwrotna RFC 8252; `keyring` (Credential Manager, Keychain, Secret Service) | Free |
| `net@1` | `net.fetch(appId, path, init) → Response`, `net.stream(appId, path, init, onEvent) → close()` (SSE), `net.socket(appId, path) → {send, close, onMessage}` (WebSocket) | `fetch` do BFF tej samej aplikacji (ciasteczko) | OkHttp z nagłówkiem `Authorization`, strumień przez `PluginCall.setKeepAlive` i `notifyListeners` | `URLSession` (`bytes(for:)`), `URLSessionWebSocketTask` | `reqwest` + `tokio-tungstenite`, zdarzenia przez `tauri::ipc::Channel` | Free |
| `push@1` | `push.register()`, `push.unregister()`, `push.onOpen(cb)` | Web Push (VAPID) według rozstrzygnięcia „Powiadomienia w ekosystemie Nexus” | FCM | APNs | `tauri-plugin-notification` + kanał w aplikacji (bez zewnętrznego push) | Free |
| `files@1` | `files.pick(opts)`, `files.share({files, text, url})`, `files.openWith(path)`, `files.onShared(cb)` | `<input type=file>`, Web Share, cel udostępniania PWA (`POST {home}/share-target`) | SAF, intencja `ACTION_SEND` | `UIDocumentPicker`, Share Extension | okno dialogowe, skojarzenia `.ics`, `.vcf`, `.eml` | Free |
| `links@1` | `links.onOpen(cb)` (`mailto:`, `nexus://`, `.ics`, `.vcf`, adresy z `registry/apps.json`) | — | App Links | Universal Links | `tauri-plugin-deep-link`, `fileAssociations` | Free |
| `updates@1` | `updates.check()`, `updates.apply()`, `updates.onModulesChanged(cb)` | service worker | Play In-App Updates (`play`), serwer aktualizacji (`fullApk`) | App Store (tylko informacja) | `tauri-plugin-updater` | Free |
| `passwords@1` | `passwords.autofillStatus()`, `passwords.openSettings()` | — | `AutofillService` (dane z Nexus Password) | AutoFill Credential Provider | — | Free |
| `voice@1` | `voice.start(conversationId)`, `voice.stop()`, `voice.onState(cb)` | `VoiceMode` tylko na otwartej karcie | usługa pierwszoplanowa `VoiceService` (z `nexus-ai/android/voice`) | `AVAudioSession` w tle | proces natywny z mikrofonem | Premium |
| `assistant@1` | `assistant.setEnabled(bool)` | — | `VoiceInteractionService`, `EdgeTabService` | App Intents | skrót globalny (`tauri-plugin-global-shortcut`), wysuwany panel | Premium |
| `pc@1` | `pc.connect()`, `pc.disconnect()`, `pc.status()` | — | — | — | polecenia Rust (port `desktop/src/agent`), połączenie z `GET /api/agent/v1/devices/ws` | Premium |

Zasady wspólne mostu:
- metoda obszaru nieobecnego w `runtime.info().areas` zwraca błąd `NativeUnavailable`; moduł pokazuje wariant web albo ukrywa funkcję;
- metody obszarów Premium przy koncie bez uprawnienia zwracają `NativePremiumRequired` (warstwa natywna sprawdza oświadczenia `nexus_plan=premium` i `nexus_active=true` w bieżącym tokenie Nexus Home);
- `net.*` przyjmuje wyłącznie `appId` obecne w `registry/apps.json` i ścieżki zaczynające się od `/api/<appId>/v1/` (wyjątek: `/api/home/v1/notifications/` dla `home`); inne — `NativeForbiddenTarget`;
- odpowiedzi błędów API przechodzą bez zmian (RFC 9457, `application/problem+json`, kody z rozstrzygnięcia wiążącego „Błędy HTTP”, na przykład `wymagany-premium` 402).

### 5.2 Lista modułów i paczki modułów (`nexus-home`)

| Metoda | Trasa | Opis | Uwierzytelnienie | Odpowiedzi |
|---|---|---|---|---|
| GET | `/api/home/v1/native/modules?carrier=android\|ios\|desktop&shell_version=` | podpisana lista modułów bieżącej promocji publicznej (plik z budowy głównej, zwracany bez zmian) | token `aud=nexus-home` | 200 `application/jose` (JWS ES256, nagłówek `kid`); 304 przy `If-None-Match` |
| GET | `/api/home/v1/native/modules/{app_id}/{version}/bundle` | paczka modułu (`tar.zst`) | token `aud=nexus-home` | 200 z `Repr-Digest: sha-256=…`; 402 `wymagany-premium` dla modułu `plan=premium` bez uprawnienia (`GET /api/billing/v1/entitlements/{sub}`); 404 nieznany moduł |
| POST | `/api/home/v1/native/crash-reports` | raport awarii powłoki lub modułu bez danych osobowych | token `aud=nexus-home` albo brak (przed logowaniem; limit 20/h na `install_id`) | 202; 429 `zbyt-wiele-zadan` |

Schemat ładunku listy modułów (`nexus-platform/contracts/natywne/native-modules.schema.json`):

```json
{
  "ecosystem_version": "2026.10.20-1",
  "issued_at": "2026-10-20T10:00:00Z",
  "min_supported_shell": {"android": "1.4.0", "ios": "1.4.0", "desktop": "1.4.0"},
  "modules": [
    {
      "app_id": "mail",
      "version": "2026.10.18-0930-ab12cd3",
      "plan": "free",
      "entry": "index.html",
      "sha256": "9f2c…",
      "size": 2843311,
      "native": {"requires": {"auth": 1, "net": 1, "push": 1, "links": 1}, "min_shell_version": "1.2.0"}
    }
  ]
}
```

Klucz podpisu: ES256 `nexus-home-native-modules` w `<katalog konfiguracji serwera>/nexus-home/runners/release-secrets/` (0600, `nexus-wydania`), publiczny wbudowany w powłokę (`kid` + zapasowy klucz następny, rotacja przez wydanie powłoki z dwoma kluczami). Decyzja powłoki dla każdego modułu: wymagania `native.requires` spełnione przez `runtime.areas` i `min_shell_version` ≤ wersja powłoki — pobranie i weryfikacja SHA-256 — nowy katalog web aktywny przy następnym starcie; w przeciwnym razie zostaje wersja wbudowana albo poprzednio pobrana. Wersja powłoki poniżej `min_supported_shell` — ekran „Zaktualizuj aplikację Nexus” z odnośnikiem do sklepu albo `updates.apply()`.

### 5.3 Sekcja `native` w `app.manifest.json` (każde repozytorium z interfejsem)

| Pole | Typ | Znaczenie |
|---|---|---|
| `native.embed` | bool | `true` dla 10 aplikacji Free i `home`; `false` dla usług Premium (nigdy nie wbudowywane) |
| `native.requires` | obiekt `obszar → wersja` | obszary mostu, bez których moduł nie działa |
| `native.optional` | lista obszarów | obszary używane, gdy są (na przykład `files`) |
| `native.min_shell_version` | semver | najstarsza powłoka, w której moduł działa |
| `native.link_hosts` | lista hostów | hosty przechwytywane na ten moduł (z `url` rejestru; przy wariancie ścieżek z decyzji 18 — prefiks ścieżki) |

Schemat: rozszerzenie `nexus-platform/contracts/rejestr-aplikacji.schema.json`; budowa główna przenosi sekcję do `registry/apps.json`.

### 5.4 Tryb tokenowy BFF (wymaganie dla 19 aplikacji z interfejsem)

| Element | Ustalenie |
|---|---|
| Uwierzytelnienie żądania | BFF przyjmuje ciasteczko `__Host-nexus_<id>_session` (przeglądarka) **albo** `Authorization: Bearer` z tokenem `aud=nexus-<id>`, `azp` ∈ {`nexus-home-android`, `nexus-home-ios`, `nexus-home-desktop`}; inny `azp` — 401 `wymagane-logowanie` |
| Implementacja | jedna funkcja w pakietach kontraktowych: `nexus_api_contracts.auth.authenticate(request)` (Python) i `authenticate(req)` w `@nexus/api-contracts` (TypeScript); aplikacja nie pisze własnej |
| CSRF | wymóg `X-Nexus-Request` + `Origin` tylko dla ciasteczka; dla `Bearer` pomijany (brak ciasteczka = brak CSRF) |
| CORS | bez zmian — żądania z powłoki idą z warstwy natywnej, nie z JavaScriptu WebView |
| Klient API w interfejsie | aplikacje wywołują API wyłącznie przez klienta `@nexus/api-contracts` z transportem wstrzykiwanym (`createClient({transport})`): w webie `fetch`, w powłoce `net.fetch`/`net.stream`/`net.socket` |
| Kontrola jakości | test zgodności z `nexus-platform/conformance/service` „token natywny przyjęty, token `azp` spoza listy odrzucony”; `rg -n "\bfetch\(\|new EventSource\|new WebSocket" web/src --glob '!**/api-client/**'` — 0 trafień |

### 5.5 Trasy innych składników używane przez klientów natywnych

| Trasa | Składnik | Użycie |
|---|---|---|
| `/oauth/authorize`, `/oauth/token` (`grant_type=authorization_code\|refresh_token`, `resource=nexus-<id>` RFC 8707), `/oauth/revoke`, `/.well-known/jwks.json` | `nexus-identity` | logowanie i tokeny powłoki |
| `GET /api/home/v1/shell/context`, `GET /api/<id>/v1/shell/context` | `nexus-home`, aplikacje | dane paska i stan planu |
| `POST /api/home/v1/notifications/devices` (`token`, `platform` `fcm\|apns`, `app_id` `pl.danaco.nexus`, `environment`), `DELETE` przy wylogowaniu, `GET /api/home/v1/notifications/{id}` po wiadomości danych | `nexus-home` (`notifier`, rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) | push natywny bez treści w ładunku |
| `GET /api/home/v1/devices`, `DELETE /api/home/v1/devices/{id}` | `nexus-home` | lista urządzeń; cofnięcie urządzenia unieważnia rodzinę refresh tokenów powłoki |
| `GET /api/agent/v1/devices/ws` (WebSocket), `GET /api/agent/v1/devices` | `nexus-agent` | przekaźnik `pc_*` (Premium) |
| `GET /api/ai/v1/extension/config`, `POST /api/ai/v1/extension/quick-actions` | `nexus-ai` | rozszerzenie (Premium) |
| `GET /api/one/v1/updates/desktop/...`, `GET /api/one/v1/updates/android/...` | `nexus-one` (serwer aktualizacji) | rozdział „Aktualizacje przez serwer aktualizacji Nexus One” |

### 5.6 Zdarzenia

Klienci natywni nie publikują zdarzeń na szynę (nie mają `event_outbox`). Konsumują przez API skutki istniejących zdarzeń; nowych typów zdarzeń to rozwiązanie nie wprowadza.

| Zdarzenie (koperta `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”) | Konsument po stronie serwera | Skutek w kliencie |
|---|---|---|
| `billing.entitlements.changed` (`sub`, `plan`, `active`, `limits`) | `nexus-home` `notifier` — powiadomienie „ciche” `kind=entitlements` do urządzeń konta; `nexus-agent` — zamknięcie połączeń `pc_*` konta | powłoka odświeża token; przy utracie Premium usuwa katalogi modułów Premium, wyłącza komponenty natywne Premium (rozdział „Free bez AI w klientach”), zamyka `pc@1` |
| `identity.device.revoked` | `nexus-identity` unieważnia rodzinę refresh tokenów | następne odświeżenie — `invalid_grant` — powłoka czyści Keystore/Keychain/keyring i pokazuje logowanie |
| `identity.account.deleted` | `notifier` usuwa `notification_devices` konta (potwierdzenie `receipts/home`) | wylogowanie przy następnym odświeżeniu tokenu |
| `platform.ecosystem.promoted` | potok publikuje nową listę modułów (`native-modules.jws`) | `updates.onModulesChanged` przy następnym sprawdzeniu (start aplikacji, co 6 h na pierwszym planie) |

### 5.7 Schematy danych

| Miejsce | Tabela / plik | Klucz | Pola | Retencja |
|---|---|---|---|---|
| `nexus_home` (PostgreSQL) | `native_crash_report` | `id` UUIDv7 | `install_id` (UUID losowy instalacji, nie `sub`), `carrier`, `shell_version`, `os_version`, `module_id`, `module_version`, `signature_sha256` (skrót znormalizowanego stosu), `count`, `first_seen`, `last_seen`; unikalność (`signature_sha256`, `shell_version`) | 30 dni |
| `nexus-identity` (rejestr klientów) | wiersze `clients` | `client_id` | `nexus-home-android`, `nexus-home-ios`, `nexus-home-desktop`: publiczne, `token_endpoint_auth_method=none`, `grant_types` `authorization_code`, `refresh_token`; rotacja refresh tokenów z wykrywaniem ponownego użycia; `first_party=true` | — |
| `notifier` | `notification_devices` (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) | `id` | bez zmian; `app_id=pl.danaco.nexus`, `channel` `fcm\|apns` | według rozstrzygnięcia „Powiadomienia w ekosystemie Nexus” |
| `nexus-one/update-server` katalog | `apps[].channels[].Release` | (`appId`, kanał, `version`, `platform`, `arch`) | nowe wartości `platform`: `windows-msi`, `windows-nsis`, `darwin-universal`, `linux-appimage`, `android-apk`; nowe pola: `signature` (minisign, dla Tauri), `version_code` i `min_supported_version_code` (Android) | według katalogu |
| urządzenie | `files/web/<generacja>/` (Android, iOS), `<app_data>/modules/<app_id>/<version>/` (desktop), `modules-state.json` | — | `{active_generation, modules: [{app_id, version, sha256, source: "embedded"\|"downloaded"}], list_etag, checked_at}` | do odinstalowania; moduły Premium usuwane po utracie planu |

Metryki (rozstrzygnięcie wiążące „Kontrola stanu i metryki”): `nexus_home_native_crash_reports_total{carrier,shell_version}`, `nexus_home_native_module_downloads_total{app_id,result}`, `nexus_one_update_checks_total{app,channel,platform}`, `nexus_one_update_served_total{app,channel,platform}`.

---

## 6. Tożsamość i tokeny w klientach natywnych

| Element | Ustalenie |
|---|---|
| Klienci OIDC | `nexus-home-android`, `nexus-home-ios`, `nexus-home-desktop` (wzorzec `nexus-<id>-<platforma>`, `docs/architecture/overview.md`, rozdział „Ustalenia” w rozdziale „Tożsamość: jeden dostawca OIDC”); zastępują `nexus-ai-android`, `nexus-ai-desktop`, `nexus-mail-desktop`, `nexus-mail-mobile` (zmiana danych rejestru, przewidziana w `docs/architecture/identity.md`, rozdział „Rejestr klientów OIDC (25 repozytoriów)”) |
| Powrót | Android i iOS: `danaco-nexus.pl/oauth/native/callback` (App Links i Universal Links na domenie wystawcy; pliki `/.well-known/assetlinks.json` i `/.well-known/apple-app-site-association` serwowane przez Caddy z szablonu `nexus-platform`); desktop: `http://127.0.0.1/oauth/callback` (port dowolny, RFC 8252 §7.3) |
| Zakresy | `openid profile email offline_access` + zakresy aplikacji Free według rozstrzygnięcia wiążącego „Tokeny” (`nexus.home.read`, `nexus.home.write`, `nexus.mail.read`, `nexus.mail.write`, … dla 10 aplikacji); zakresy usług Premium (`nexus.agent.*`, `nexus.ai.*`, …) wydawane tylko przy `nexus_plan=premium` (jak `nexus.agent` u `nexus-one-desktop`) |
| Odbiorcy | jeden refresh token; tokeny dostępu osobno na odbiorcę przez `refresh_token` + `resource=nexus-<id>` (RFC 8707), przechowywane wyłącznie w pamięci warstwy natywnej do `exp` |
| Urządzenie | logowanie powłoki rejestruje urządzenie w `nexus-identity` (limit `home.devices`, Free 5); nazwa urządzenia z systemu, widoczna w `GET /api/home/v1/devices` |
| Wylogowanie | `auth.logout()` — `/oauth/revoke` refresh tokenu — `DELETE /api/home/v1/notifications/devices/{id}` — wyczyszczenie magazynu kluczy i katalogu modułów Premium |
| Klucze `nxd_` | nowa powłoka nie używa; `POST /api/home/v1/devices/keys` działa tylko do wygaszenia (krok „Wygaszenie”); po 30 dniach bez aktywnych kluczy `nxd_` trasa zostaje usunięta (krok „Wygaszenie `nexus-mail-accounts` i funkcji kont `nexus-account`” planu `tozsamosc`, warunek wejścia wygaszenia) |

---

## 7. Free bez AI w klientach

| Nośnik | Mechanizm | Sprawdzenie maszynowe |
|---|---|---|
| Paczka powłoki | moduły z `plan=premium` nigdy nie są wbudowywane (`native.embed=false`) | kontrola jakości `nexus-mobile` i `nexus-desktop`: skrypt `scripts/sprawdz-free-bez-ai.mjs` porównuje katalog web paczki z `registry/apps.json` — 0 plików modułów Premium |
| Pobieranie | `/api/home/v1/native/modules/{app_id}/{version}/bundle` — 402 `wymagany-premium` bez uprawnienia; powłoka nie wysyła żądania bez `nexus_plan=premium` w tokenie | test API tokenem Free; E2E `free-bez-ai` w strefach: zero żądań do `/api/ai/`, `/api/agent/`, `/api/memory/` i zero pobrań modułów Premium |
| Android | komponenty Premium w `AndroidManifest.xml` z `android:enabled="false"` (`VoiceService`, `NexusVoiceInteractionService`, `NexusRecognitionService`, `EdgeTabService`, `NexusAccessibilityService`, aktywność SMS); włączenie `PackageManager.setComponentEnabledSetting` po potwierdzeniu Premium, wyłączenie po utracie | strefa `android`: konto Free — `adb shell dumpsys package pl.danaco.nexus` pokazuje komponenty wyłączone; aplikacji brak na liście asystentów cyfrowych |
| iOS | skróty App Intents Premium rejestrowane warunkowo; tryb audio w tle uruchamiany wyłącznie przez `voice@1` | XCUITest na runnerze macOS (blokada zewnętrzna) |
| Desktop | `pc@1` i skrót globalny panelu nieaktywne; brak połączenia z `/api/agent/v1/devices/ws`; serwer odrzuca je 402 | test Rust `pc_disabled_without_premium`; strefa `windows`: `Get-NetTCPConnection` procesu powłoki bez połączeń do przekaźnika |
| Rozszerzenie | całe rozszerzenie jest usługą Premium; Nexus Home Free go nie oferuje | `GET /api/ai/v1/extension/config` tokenem Free — 402 |

---

## 8. Repozytoria, potok i wejście do budowy głównej

### 8.1 Repozytoria

| Repozytorium | Rodzaj (`nexus-release.toml`) | Zawartość | Właściciel | Źródło |
|---|---|---|---|---|
| `nexus-mobile` | `client` | `android/` (Gradle, Kotlin 2.2, minSdk 29, targetSdk 36), `ios/` (Xcode, Swift), `plugins/{auth,net,push,files,links,updates,passwords,voice,assistant,overlay,access,sms}`, `web-bundle.lock.json`, `native-manifest.json`, `scripts/` | `home` | przeniesienie `nexus-ai/android` z historią (`git filter-repo --path android/`) |
| `nexus-desktop` | `client` | `src-tauri/` (Rust: `auth`, `net`, `modules`, `pc`, `tray`, `shortcuts`, `deep_link`, `updates`), `capabilities/*.json`, `tauri.conf.json`, `web-bundle.lock.json`, `native-manifest.json`, `scripts/podpisz.sh` | `home` | `nexus-mail/apps/desktop/src-tauri` (punkt startu), port `nexus-ai/desktop/src/agent` |
| `nexus-home/packages/native-bridge` | pakiet `@nexus/native` | definicje TS, implementacja web, atrapa | `home` | od nowa |
| `nexus-ai/clients/extension` | część artefaktu `ai` | rozszerzenie MV3 | `ai` | przeniesienie `nexus-ai/extension` |
| `nexus-one/update-server` | część artefaktu `one` | serwer aktualizacji z nowymi trasami | `one` | bez przenoszenia (rozdział „Aktualizacje przez serwer aktualizacji Nexus One”) |

Przy wariancie A decyzji „Repozytoria powłok” (powłoki w `nexus-home/clients/*`) zmieniają się wyłącznie ścieżki źródeł; umowa mostu, `native-manifest.json` i kanały są takie same.

### 8.2 Przebieg potoku (wzorzec `docs/architecture/platform.md`, rozdział „Klienci natywni i rozszerzenie — miejsce w potoku”: rodzaj `client`)

| Etap | `nexus-mobile` / `nexus-desktop` | Kryterium przejścia |
|---|---|---|
| Kontrola jakości repozytorium | mobile: `./gradlew testReleaseUnitTest lintRelease`, `xcodebuild test` (gdy runner macOS); desktop: `cargo test`, `cargo clippy -- -D warnings`, `cargo audit`; wspólnie: `vitest` warstwy TS, gitleaks, osv-scanner, Trivy `fs`, `sprawdz-free-bez-ai.mjs` | wszystkie kontrole zielone |
| Pobranie modułów | `web-bundle.lock.json` = wersje `home` i 10 aplikacji Free z `rejestr/ekosystem/kanaly/produkcja/components.lock.json`; skrypt `scripts/pobierz-moduly.mjs` pobiera katalogi `web/` z `rejestr/skladniki/<id>/wersje/<w>/` i sprawdza SHA-256 | zgodność skrótów |
| Przedsionek repozytorium | paczki debug podpisane kluczem testowym (`pl.danaco.nexus.dev`); E2E w strefach `android`, `windows`, `linux`; publikacja w kanale `dev` serwera aktualizacji (`platform.release.staged`) | E2E zielone, dym: logowanie testowe, otwarcie Mail i Cloud, Premium wyłączone dla Free |
| Produkcja wewnętrzna | budowa wydania i podpis w potoku wydań na serwerze, konto `nexus-wydania` (sekrety tylko tam); pakiety w `pliki/pobieranie/` + `MANIFEST.json` (nazwa, rozmiar, sha256, `pominiete` z powodem) + `native-manifest.json`; kanał `beta` serwera aktualizacji (`platform.release.promoted`); Play — ścieżka testów wewnętrznych, TestFlight, Partner Center — wersja próbna | podpisy zweryfikowane (rozdział „Podpisywanie”); niepodpisany pakiet — `pominiete` |
| Budowa główna | wpisy `mobile` i `desktop` w `components.lock.json`; kontrola zgodności: każdy moduł wbudowany i z listy ma `native.requires` ⊆ `native-manifest.json.areas` i `min_shell_version` ≤ `shellVersion`; podpis listy modułów `native-modules.jws` | kontrola zgodności zielona; E2E macierzy (krok „E2E macierzy”) na binariach z kanału `beta` |
| Produkcja publiczna | promocja tych samych binariów bez ponownej budowy (`platform.ecosystem.promoted`): kanał `stable` z rolloutem 10% — 50% (24 h) — 100% (kolejne 24 h); Play produkcja z wydaniem etapowym; App Store; Microsoft Store | sumy SHA-256 w katalogu `stable` = sumy z produkcji wewnętrznej |
| Cofnięcie | `update-server catalog rollout --rollout 0` dla wadliwej wersji i wydanie `n+1`; sklepy — wstrzymanie wydania etapowego; moduły web wracają z cofnięciem ekosystemu (poprzednia lista modułów) | — |

`native-manifest.json` (artefakt klienta):

```json
{"carrier": "android", "shellVersion": "1.4.0", "bridge": "1.2.0",
 "areas": {"runtime": 1, "auth": 1, "net": 1, "push": 1, "files": 1, "links": 1, "updates": 1, "passwords": 1, "voice": 1, "assistant": 1},
 "embedded": [{"app_id": "mail", "version": "2026.10.18-0930-ab12cd3", "sha256": "…"}],
 "variants": ["play", "fullApk"]}
```

---

## 9. Aktualizacje przez serwer aktualizacji Nexus One

Serwer zostaje w `nexus-one/update-server` (własność `one`, użycie przez potok — `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, `docs/architecture/one.md`, decyzja „Serwer aktualizacji zostaje w `nexus-one/update-server`”); to rozwiązanie nie przenosi go do `nexus-platform`, bo jedyną zmianą są dwie trasy i nowe platformy w tym samym katalogu. Jednostki i porty bez zmian: `danaco-nexus-one-update` 9282 (trasy publiczne, `/health/live`, `/health/ready`), 9283 (`/metrics`, `/api/one/v1/internal/*`), przedsionek 9287/9288.

| Metoda | Trasa (Caddy: `/api/one/v1/updates/*` — 9282, reszta `/api/one/v1/*` — 9280) | Klient | Odpowiedź |
|---|---|---|---|
| POST | `/service/update2/json` | Nexus One (Omaha 4, CUP-ECDSA) | bez zmian |
| GET | `/api/one/v1/updates/desktop/{app_id}/{target}/{arch}/{current_version}?channel=stable\|beta\|dev` | `tauri-plugin-updater` (`endpoints` z szablonem `{{target}}`, `{{arch}}`, `{{current_version}}`; nagłówek `X-Nexus-Install-Id`) | 204 brak nowszej; 200 `{"version","notes","pub_date","url","signature"}` (podpis minisign); wybór rolloutu: `sha256(install_id ‖ version) mod 100 < rollout` |
| GET | `/api/one/v1/updates/android/{app_id}/latest?channel=&version_code=` | wariant `fullApk` | 200 `{"version_name","version_code","url","sha256","min_supported_version_code"}`; 204 brak nowszej |

Publikacja wyłącznie z potoku: `update-server catalog publish --app pl.danaco.nexus --platform windows-msi|windows-nsis|darwin-universal|linux-appimage|android-apk --channel dev|beta|stable --version <w> --url <adres> --sha256 <skrót> [--signature <minisign>]` i `update-server catalog rollout … --rollout 10|50|100`. Pakiety serwowane z magazynu `…/update/repo/` (układ z `docs/architecture/one.md`, rozdział „Model danych”). Obniżenie wersji nie jest wspierane (jak w Omaha) — cofnięcie przez `n+1`.

---

## 10. Sklepy i podpisywanie

### 10.1 Konta i zasoby zewnętrzne

| Zasób | Do czego | Stan | Blokuje |
|---|---|---|---|
| Google Play Console (organizacja, weryfikacja firmy) | `pl.danaco.nexus`, Play App Signing | brak (blokada zewnętrzna Nexus One: konto organizacji w Google Play) | krok „Karty sklepów” (Play) |
| Apple Developer Program (organizacja, D-U-N-S) | App Store, Developer ID, notaryzacja, APNs | brak | krok „Powłoka iOS”, macOS w kroku „`nexus-desktop`”, krok „Karty sklepów” |
| Runner macOS z Xcode | budowa i podpis iOS/macOS | brak; strefy serwera to `windows`, `android`, `linux` | krok „Powłoka iOS”, DMG |
| Microsoft Partner Center | Microsoft Store | brak | krok „Karty sklepów” (Store) |
| Podpis Authenticode | MSI/EXE | brak certyfikatu (`podpisz.sh` gotowy) | produkcja wewnętrzna `nexus-desktop` dla Windows |
| Chrome Web Store, Edge Add-ons | rozszerzenie | brak | krok „`nexus-ai/clients/extension`” (publikacja) |
| Firebase (projekt FCM) | push Android | brak | push w kroku „`nexus-mobile`” |
| Klucz APNs `.p8` | push iOS | z konta Apple | push w kroku „Powłoka iOS” |

Android, Windows, Linux i web nie czekają na konta Apple ani runner macOS.

### 10.2 Podpisywanie (sekrety wyłącznie w `<katalog konfiguracji serwera>/nexus-home/runners/release-secrets/`, 0700 `nexus-wydania`, pliki 0600)

| Platforma | Klucz | Narzędzie w potoku wydań | Weryfikacja w potoku |
|---|---|---|---|
| Android | dzisiejszy klucz wydania `nexus-release.jks` (alias `nexus`) jako klucz aplikacji w Play App Signing; osobny klucz przesyłania | `apksigner`, `bundletool` | `apksigner verify --print-certs` (odcisk = odcisk klucza dzisiejszej APK) |
| iOS | Apple Distribution + profil App Store | `xcodebuild -exportArchive` | `xcrun altool --validate-app` |
| macOS | Developer ID Application, notaryzacja | `codesign`, `xcrun notarytool submit --wait`, `xcrun stapler staple` | `spctl --assess --type install` |
| Windows | Authenticode (decyzja „Podpis Windows”) | `osslsigncode sign` (`scripts/podpisz.sh` z `nexus-ai/desktop/podpisz.sh`) | `osslsigncode verify` |
| Aktualizacje Tauri | para minisign (`tauri signer generate`), publiczny w `tauri.conf.json` | `tauri build` z `TAURI_SIGNING_PRIVATE_KEY` | `minisign -V` |
| Linux | klucz OpenPGP repozytorium pakietów (osobny od Nexus One) | `dpkg-sig`/`rpm --addsign`, podpis `InRelease` | `gpgv` w czystym kontenerze |
| Lista modułów | ES256 `nexus-home-native-modules` | budowa główna | weryfikacja JWS w teście powłoki |

Przed krokiem „`nexus-mobile`” klucz Android z dzisiejszego miejsca budowy (`nexus-ai/.tmp/android/keystore`) przechodzi do katalogu sekretów wydań; bez niego dzisiejsze instalacje nie dostaną aktualizacji.

### 10.3 Zasady sklepów wpływające na produkt

| Sklep | Ograniczenie | Rozstrzygnięcie |
|---|---|---|
| App Store 3.1.1 / 3.1.3 | sprzedaż subskrypcji cyfrowej w aplikacji wymaga IAP | zakup przez StoreKit 2 (krok „Zakup w aplikacji”, krok „Sprzedaż w App Store” planu `platnosci`); `appAccountToken` = `sub` konta |
| App Store 2.5.2, 4.2 | pobrany kod nie zmienia przeznaczenia aplikacji; aplikacja nie może być tylko opakowaniem strony | główna funkcja (konto i 10 aplikacji) wbudowana; moduły w WebKit; funkcje natywne: APNs, Files, AutoFill, udostępnianie |
| Google Play — płatności | subskrypcje przez Play Billing | zakup przez Play Billing Library (krok „Zakup w aplikacji”, krok „Sprzedaż w Google Play” planu `platnosci`); `obfuscatedAccountId` = `sub` konta |
| Google Play — uprawnienia | `READ_SMS`, usługa dostępności, `SYSTEM_ALERT_WINDOW`, `REQUEST_INSTALL_PACKAGES` wymagają deklaracji | szkice SMS i samodzielna aktualizacja tylko w `fullApk`; usługa dostępności z deklaracją i nagraniem działania |
| Microsoft Store | Win32 z własnym instalatorem i podpisem dozwolone | `updater` wyłączony flagą budowy w paczce dla Store |

---

## 11. Rozszerzenie przeglądarki

| Element | Ustalenie |
|---|---|
| Miejsce | `nexus-ai/clients/extension` (usługa Premium Nexus AI, nie element struktury ekosystemu) |
| Przeglądarki | Chrome i Edge (MV3, `minimum_chrome_version` 116); Firefox poza pierwszym wydaniem (decyzja „Firefox dla rozszerzenia”); w Nexus One zbędne (panel boczny) |
| Logowanie | `chrome.identity.launchWebAuthFlow` z klientem `nexus-ai-extension` (PKCE, powrót `https://<id>.chromiumapp.org/`), zakresy `openid nexus.ai.read nexus.ai.write`; refresh token z rotacją w `chrome.storage.local`, token dostępu tylko w `chrome.storage.session`; ręczny klucz `nxd_` usunięty |
| API | `GET /api/ai/v1/extension/config` (402 dla Free), `POST /api/ai/v1/extension/quick-actions` (zastępuje `/api/rozszerzenie/szybka-akcja`), panel `https://ai.danaco-nexus.pl/?widok=panel` w ramce |
| Uprawnienia manifestu | bez zmian względem dziś (`storage`, `contextMenus`, `scripting`, `clipboardWrite`, `activeTab`) + `identity` |
| Wydanie | ZIP z `clients/extension/buduj.sh` w artefakcie `ai`; publikacja w sklepach przy promocji publicznej; nazwa w sklepie „Nexus AI” (dziś „Danaco Nexus”) |

---

## 12. Nexus One w ekosystemie klientów

| Element | Ustalenie |
|---|---|
| Rola | osobna aplikacja usługowa Free (`nexus-one`), budowana i aktualizowana własnym potokiem (Omaha) |
| Logowanie | własni klienci `nexus-one-desktop`, `nexus-one-android` (bez zmian) |
| Panel boczny | ładuje powłokę Nexus Home w trybie osadzonym `https://home.danaco-nexus.pl/?widok=panel` (host z rozstrzygnięcia wiążącego „Poddomeny czy ścieżki dla aplikacji”); Free — aplikacje usługowe; Premium — także Agent Nexus i AI (karta „Zapytaj Nexus” tylko w Premium) |
| Hasła | menedżer haseł Chromium z Sync; Nexus Password w powłoce i autouzupełnianie systemowe korzystają z kontraktu `/api/one/v1/sync/*` (bez drugiego magazynu) |
| Powłoka natywna a Nexus One | brak zależności kodu; wspólne są: konto, serwer aktualizacji (inne `appId`), system projektowy |

---

## 13. Wpływ na aplikacje i usługi

| Składnik | Zmiana wynikająca z tego rozwiązania | Kto wykonuje |
|---|---|---|
| `home` (`nexus-home`) | pakiet `@nexus/native`; trasy `/api/home/v1/native/*`; tabela `native_crash_report`; podpis listy modułów w budowie głównej; własność `nexus-mobile` i `nexus-desktop` | kroki „`@nexus/native`”, „Trasy `/api/home/v1/native/modules*`” i „`nexus-home` (budowa główna)” |
| `tozsamosc` (`nexus-identity`) | trzy klienci publiczni `nexus-home-*`, wycofanie czterech klientów natywnych aplikacji; `resource` przy `refresh_token`; powrót `/oauth/native/callback` | dane rejestru w ramach kroku „Tokeny aplikacji natywnych” planu `tozsamosc`; bez osobnego nakładu |
| `platforma` (`nexus-platform`) | rodzaj `client` w potoku (krok „Kanały klientów” planu `platforma`); sekrety podpisu; `assetlinks.json` i `apple-app-site-association` w szablonie Caddy; schematy `native-modules.schema.json`, sekcja `native` w schemacie rejestru; tryb tokenowy w `nexus-api-contracts` | kroki „Sekrety podpisu” i „`nexus-platform` (pakiety kontraktowe, `conformance/service`, szablon Caddy, schematy)” |
| `one` (`nexus-one`) | dwie trasy aktualizacji i nowe platformy w katalogu | krok „`nexus-one/update-server`” |
| `agent-nexus` (`nexus-agent`) | przekaźnik `pc_*` pod `/api/agent/v1/devices/ws` przyjmuje token `azp=nexus-home-desktop` | krok „Rejestr narzędzi z pakietów składników” planu `agent-nexus` (bez zmian nakładu) + krok „Port agenta komputera” po stronie powłoki |
| `ai` (`nexus-ai`) | rozszerzenie; usunięcie `android/` i `desktop/`; komponenty natywne AI jako wtyczki w `nexus-mobile` | kroki „`nexus-ai/clients/extension`” i „Wygaszenie” |
| 10 aplikacji Free i 9 usług Premium z interfejsem | sekcja `native` w `app.manifest.json`; budowa `web/` z `base: './'`; wywołania API wyłącznie przez klienta `@nexus/api-contracts`; BFF z `authenticate()` z pakietu (tryb tokenowy) | krok „Sekcja `native` w `app.manifest.json`” (0,5 osd na repozytorium) |
| `mail` (`nexus-mail`) | usunięcie `apps/desktop` i `apps/mobile` z planu (fazy klientów natywnych Nexus Mail i Nexus One), identyfikatory `pl.danacocore.nexusmail` niewydane — bez migracji | krok „Wygaszenie” |
| rozstrzygnięcie „Powiadomienia w ekosystemie Nexus” (`notifier`) | adaptery FCM/APNs (krok „FCM i APNs” tego rozstrzygnięcia) — liczone w tym rozstrzygnięciu | — |
| r13 | karty Data safety i App Privacy z rejestru czynności; polityka prywatności w witrynie | liczone w tym rozstrzygnięciu |

---

## 14. Kroki wdrożenia z kryteriami ukończenia i nakładem

Okno w harmonogramie całości: etap „Agent Nexus i usługi Premium”, dni 17–162 (plan wykonawczy `overview` (poza repozytorium), wariant zalecany). Kroki „`nexus-mobile`”, „`nexus-desktop`”, „Port agenta komputera” i „`nexus-home` (budowa główna)” startują po decyzji „Repozytoria powłok”.

| Krok | Repozytorium | Zakres | Zależności | Kryterium ukończenia (maszynowe) | Osd |
|---|---|---|---|---|---|
| `r09.01` | `nexus-home/packages/native-bridge` | `@nexus/native`: definicje 11 obszarów (rozdział „Umowa mostu `@nexus/native`”), implementacja web, atrapa, testy; publikacja do Verdaccio | `design`, `home` (`packages/`) | `vitest run` zielony; moduły `home` i `mail` budują się z importem `@nexus/native` bez błędów `tsc --noEmit`; pakiet w rejestrze | 4 |
| `r09.14` | `nexus-platform` (pakiety kontraktowe, `conformance/service`, szablon Caddy, schematy) | `authenticate()` z trybem tokenowym (Python i TS), transport wstrzykiwany w kliencie `@nexus/api-contracts`, test zgodności, `native-modules.schema.json`, sekcja `native` w schemacie rejestru, `assetlinks.json` i `apple-app-site-association` | rozstrzygnięcie „Potok repozytoriów i wydań” (szablon), krok „Kontrakty SSO po stronie identity” planu `tozsamosc` | `pytest` i `vitest` pakietów zielone; test zgodności: token `azp=nexus-home-android` przyjęty, `azp=nexus-mail-web` jako Bearer odrzucony 401; `curl danaco-nexus.pl/.well-known/assetlinks.json` na przedsionku zwraca odcisk klucza Play | 3 |
| `r09.02` | `nexus-mobile` | repozytorium z potokiem rodzaju `client`; przeniesienie `nexus-ai/android` z historią; powłoka zamiast `server.url`; wtyczki `auth`, `net` (OkHttp, SSE, WebSocket), `push` (FCM), `files`, `links`, `updates`, `passwords`; wtyczki Premium z modułów Kotlin; warianty `play` i `fullApk`; `web-bundle.lock.json` i `pobierz-moduly.mjs` | kroki „`@nexus/native`” i „`nexus-platform` (pakiety kontraktowe, `conformance/service`, szablon Caddy, schematy)”, plan `tozsamosc` (klient `nexus-home-android`), rozstrzygnięcie „Powiadomienia w ekosystemie Nexus” (`POST /api/home/v1/notifications/devices`), rozstrzygnięcie „Potok repozytoriów i wydań” | `./gradlew testReleaseUnitTest lintRelease` zielone (w tym przeniesione testy z rozdziału „Stan wyjściowy klientów (fakty z repozytoriów, 2026-10-04)”); strefa `android`: instalacja, logowanie testowe, otwarcie Mail i Cloud, ponowny start w trybie samolotowym (`adb shell cmd connectivity airplane-mode enable`) otwiera Mail z pamięci; `adb shell dumpsys package` — komponenty Premium wyłączone dla Free; artefakt z `native-manifest.json` w rejestrze | 11 |
| `r09.03` | `nexus-mobile` | powłoka iOS: Keychain, `net` (`URLSession`), APNs, Universal Links, Files, Share Extension, AutoFill Credential Provider | krok „`nexus-mobile`”; blokady: konto Apple, runner macOS | `xcodebuild test -scheme Nexus -destination 'platform=iOS Simulator,name=iPhone 16'` zielony; IPA przechodzi `xcrun altool --validate-app` | 8 |
| `r09.05` | `nexus-desktop` | repozytorium z potokiem; Tauri 2: okno powłoki, schemat `nexus-app://`, `auth` (pętla zwrotna, `keyring`), `net` (`reqwest`, SSE, WebSocket), zasobnik, powiadomienia, `deep-link` (`nexus://`, `mailto:`), skojarzenia `.ics`/`.vcf`/`.eml`, `updater`, `capabilities` minimalne; paczki MSI/NSIS, DMG, deb/rpm/AppImage; kod z `nexus-mail/apps/desktop/src-tauri` | kroki „`@nexus/native`” i „`nexus-platform` (pakiety kontraktowe, `conformance/service`, szablon Caddy, schematy)”, plan `tozsamosc` (klient `nexus-home-desktop`), rozstrzygnięcie „Potok repozytoriów i wydań” | `cargo test` i `cargo clippy -- -D warnings` zielone; strefa `linux`: `tauri-driver` + WebKitWebDriver pod Xvfb — logowanie testowe i otwarcie Mail; strefa `windows`: `msiexec /i … /qn`, uruchomienie, zrzut ekranu z oknem powłoki, `mailto:` otwiera pisanie w Mail | 9 |
| `r09.04` | `nexus-home`, `nexus-mobile`, `nexus-desktop` | trasy `/api/home/v1/native/modules*`, podpis listy w budowie głównej, pobieranie i weryfikacja paczek w powłokach, składanie katalogu web (`setServerBasePath` / `nexus-app://`), usuwanie modułów Premium po `billing.entitlements.changed`, włączanie i wyłączanie komponentów natywnych Premium | kroki „`nexus-mobile`” i „`nexus-desktop`”, plan `platnosci` (`billing.entitlements.changed`) | E2E `free-bez-ai` na web, Android i desktop zielone; paczka ze zmienionym bajtem odrzucona; lista z obcym podpisem odrzucona; konto Premium — utrata planu — katalog modułów Premium pusty w ≤ 60 s od powiadomienia | 5 |
| `r09.06` | `nexus-desktop` | port agenta komputera (`desktop/src/agent`: `connection.js`, `tools.js`, `paths.js`, `powershellPolicy.js`; okno `confirm.js`) do poleceń Rust; połączenie z `GET /api/agent/v1/devices/ws` tokenem `aud=nexus-agent` | krok „`nexus-desktop`”, krok „Rejestr narzędzi z pakietów składników” planu `agent-nexus` | testy `powershellPolicy.test.js`, `paths.test.js`, `tools.test.js` przeniesione jako testy Rust z tymi samymi przypadkami — zielone; strefa `windows`: `pc_info` po potwierdzeniu wykonane, polecenie spoza polityki odrzucone, wpis w `agent.audit_log` | 8 |
| `r09.07` | `nexus-ai/clients/extension` | logowanie `launchWebAuthFlow`, nowe trasy `/api/ai/v1/extension/*`, usunięcie klucza `nxd_`, paczka sklepowa | krok „Wydzielenie interfejsu czatu do pakietu `@nexus/ai`” planu `ai`, plan `tozsamosc` (`nexus-ai-extension`); blokada: konta sklepów (tylko publikacja) | `npm test`, `npm run typecheck`, E2E `extension/e2e` (Chromium, Playwright) zielone; `rg -n "nxd_" clients/extension/src` — 0; ZIP przyjęty w trybie roboczym sklepu | 5 |
| `r09.08` | `nexus-platform` | sekrety podpisu (Android, Authenticode, minisign, OpenPGP pakietów, ES256 listy modułów; Apple po zdjęciu blokady) w katalogu sekretów wydań; kroki podpisu w potoku wydań na serwerze | kroki „`nexus-mobile`” i „`nexus-desktop`”, krok „Kanały klientów” planu `platforma`; blokady: decyzja „Podpis Windows”, konto Apple | `apksigner verify`, `osslsigncode verify`, `minisign -V`, `gpgv` zwracają 0 w potoku; gitleaks `nexus-mobile`, `nexus-desktop`, `nexus-home` bez znalezisk; prawa plików sekretów `stat -c %a` = 600 | 4 |
| `r09.09` | `nexus-one/update-server` | trasy `/api/one/v1/updates/desktop/…` i `/android/…`, nowe platformy i pola katalogu, rollout po `install_id`, metryki, reguła Caddy | kroki „`nexus-desktop`” i „Sekrety podpisu”, krok „Serwer aktualizacji na platformie” planu `one` | `go test -coverpkg=./internal/... ./...` ≥ 95% (nowe testy tras i rolloutu); strefa `windows`: powłoka N aktualizuje się do N+1 z kanału `beta`; zmieniony podpis — aktualizacja odrzucona | 5 |
| `r09.13` | `nexus-home` (budowa główna) | wpisy `mobile`, `desktop` w `components.lock.json`; kontrola zgodności `native-manifest.json` z sekcjami `native`; publikacja `native-modules.jws`; promocja binariów do `stable` i sklepów bez ponownej budowy | kroki „`nexus-mobile`”, „`nexus-desktop`”, „Sekrety podpisu” i „`nexus-one/update-server`”, kroki od „Budowa główna” do „Promocja publiczna i cofnięcie” planu `platforma` | moduł z `min_shell_version` wyższym niż `shellVersion` przypiętej powłoki — budowa główna odrzucona; promocja publiczna publikuje pakiety o sumach równych produkcji wewnętrznej | 3 |
| `r09.15` | 19 repozytoriów z interfejsem | sekcja `native` w `app.manifest.json`, `web/` z `base: './'`, klient API z transportem wstrzykiwanym, `authenticate()` z pakietu w BFF | krok „`nexus-platform` (pakiety kontraktowe, `conformance/service`, szablon Caddy, schematy)” | w każdym repozytorium: test zgodności z tym krokiem zielony, `rg` z rozdziału „Tryb tokenowy BFF” — 0 trafień, aplikacja otwiera się w powłoce (dym w strefie `linux`) | 9,5 |
| `r09.10` | `nexus-mobile`, `nexus-desktop` | karty sklepów, zrzuty (programy dziedziny `mobilne`), deklaracje uprawnień, Data safety, App Privacy, testy wewnętrzne Play, TestFlight, Partner Center | kroki „`nexus-mobile`”, „Powłoka iOS”, „`nexus-desktop`” i „Sekrety podpisu”, rozstrzygnięcie „Bezpieczeństwo i RODO ekosystemu Nexus”; blokady: konta sklepów | Google Play Developer API `edits.tracks.get` (ścieżka `internal`) i App Store Connect API `builds` pokazują wersję; Partner Center — zgłoszenie w stanie „w certyfikacji” | 6 |
| `r09.11` | `nexus-home` (`e2e/natywne`) | E2E macierzy z rozdziału „Macierz aplikacja × platforma” na binariach z kanału `beta`: logowanie, przełącznik, każda aplikacja Free, powiadomienie testowe, Premium: Nexus AI i jedna wiadomość | kroki od „`nexus-mobile`” do „`nexus-ai/clients/extension`” oraz „`nexus-home` (budowa główna)”, krok „Strumień i sterowanie przebiegiem w kliencie” planu `ai` | raport JUnit: wszystkie komórki W i D dla web, Android, Windows, Linux zielone; iOS i macOS po zdjęciu blokady runnera | 6 |
| `r09.12` | `nexus-ai`, `nexus-mail`, `nexus-identity` (dane), `migracja` | wygaszenie: ostatnia wersja Electron z komunikatem o nowej aplikacji i datą końca; APK Nexus AI — aktualizacja do powłoki tym samym kluczem i `versionCode` > 2; Expo i Tauri Nexus Mail usunięte z planu; klienci `nexus-ai-android`, `nexus-ai-desktop`, `nexus-mail-desktop`, `nexus-mail-mobile` z `enabled=false`; brak nowych kluczy `nxd_` | kroki „`nexus-mobile`” i „`nexus-desktop`”, rozstrzygnięcie „Start bez migracji danych z Nexusa 1.0” | strefa `android`: dzisiejsza APK (`versionCode 2`), potem `adb install -r` nowej powłoki — kod 0 i ekran logowania PKCE; `POST /api/home/v1/devices/keys` dla `kind=android\|desktop` — 404; `test ! -d android -a ! -d desktop` w `nexus-ai` | 3 |
| `r09.16` | `nexus-mobile` | zakup w aplikacji: wtyczka `billing` — Play Billing Library 8 (Android) i StoreKit 2 (iOS); ekran planów w powłoce (ceny ze sklepu, plany z `GET /api/billing/v1/catalog`); `obfuscatedAccountId` / `appAccountToken` = `sub`; po zakupie `POST /api/billing/v1/store-purchases` z tokenem zakupu; przywracanie zakupów; zarządzanie subskrypcją odsyła do sklepu | kroki „`nexus-mobile`” i „Powłoka iOS”, kroki „Sprzedaż w Google Play” i „Sprzedaż w App Store” planu `platnosci` | testy: zakup testowy Play (licencja testowa) i Sandbox App Store — migawka uprawnień z planem w ≤ 30 s; ponowny zakup przy aktywnej subskrypcji Stripe — komunikat z miejscem zarządzania; przywrócenie zakupu na nowym urządzeniu | 4 |
| **Razem** | | | | | **93,5** |

Podział nakładu (liczony raz, poza planami składników — rozstrzygnięcie wiążące „Nakład liczony raz”): `home` 61 (kroki od „`@nexus/native`” do „Port agenta komputera”, „Karty sklepów”, „E2E macierzy”, „`nexus-home` (budowa główna)” oraz 1 osd z kroku „Wygaszenie”), `platforma` 7 (kroki „Sekrety podpisu” i „`nexus-platform` (pakiety kontraktowe, `conformance/service`, szablon Caddy, schematy)”), `one` 5 (krok „`nexus-one/update-server`”), `ai` 6 (krok „`nexus-ai/clients/extension`” oraz 1 osd z kroku „Wygaszenie”), `migracja` 1 (z kroku „Wygaszenie”), aplikacje 9,5 (krok „Sekcja `native` w `app.manifest.json`”); razem 89,5. Przekaźnik `pc_*` po stronie serwera liczony wyłącznie w kroku „Rejestr narzędzi z pakietów składników” planu `agent-nexus`. Różnica względem pierwszej wersji (75): „`@nexus/native`” +1, „`nexus-mobile`” +1, „`nexus-desktop`” +1, „`nexus-home` (budowa główna)” −1, „`nexus-platform` (pakiety kontraktowe, `conformance/service`, szablon Caddy, schematy)” +3, „Sekcja `native` w `app.manifest.json`” +9,5; krok „`nexus-one/update-server`” przeniesiony z `platforma` do `one` bez zmiany nakładu.

Kolejność i ścieżka krytyczna: „`@nexus/native`” — „`nexus-platform` (pakiety kontraktowe, `conformance/service`, szablon Caddy, schematy)” — „`nexus-mobile`” ∥ „`nexus-desktop`” — „Trasy `/api/home/v1/native/modules*`” — „Sekrety podpisu” — „`nexus-one/update-server`” — „`nexus-home` (budowa główna)” — „E2E macierzy” — (sklepy) „Karty sklepów” — „Wygaszenie”. Równolegle: „Port agenta komputera” (po kroku „Rejestr narzędzi z pakietów składników” planu `agent-nexus`), „`nexus-ai/clients/extension`”, „Sekcja `native` w `app.manifest.json`”, „Powłoka iOS” (po zdjęciu blokady Apple).

Kamienie milowe:

| Kamień | Warunek | Sprawdzenie |
|---|---|---|
| Powłoki na przedsionku | kroki „`nexus-mobile`” i „`nexus-desktop`” w kanale `dev` | E2E stref zielone |
| Free bez AI w klientach | krok „Trasy `/api/home/v1/native/modules*`” | E2E `free-bez-ai` web, Android, desktop |
| Klienci w budowie głównej | kroki „`nexus-home` (budowa główna)” i „E2E macierzy” | raport macierzy |
| Sklepy i wygaszenie | kroki „Karty sklepów” i „Wygaszenie” | API sklepów; 0 aktywnych kluczy `nxd_` przez 30 dni |

---

## 15. Ryzyka i blokady zewnętrzne

| Ryzyko | Wpływ | Postępowanie |
|---|---|---|
| Odrzucenie iOS (opakowanie strony, zakup poza aplikacją) | brak iOS | aplikacje Free wbudowane, funkcje natywne, brak cen i przycisku zakupu (decyzja „Płatność Premium w aplikacjach sklepowych”) |
| Polityka Play dla SMS, dostępności i instalacji pakietów | odrzucenie paczki `play` | te uprawnienia tylko w `fullApk`; deklaracje z nagraniem |
| Różnice silników (WebKitGTK, WebView2, WKWebView, Android WebView) | błędy renderowania modułów | E2E macierzy na czterech silnikach; moduły testowane w Playwright na Chromium i WebKit |
| Utrata klucza Android | brak aktualizacji dzisiejszych instalacji | przeniesienie do sekretów wydań przed krokiem „`nexus-mobile`”; kryterium kroku „Sekrety podpisu” sprawdza odcisk |
| Brak runnera macOS i konta Apple | brak iOS i macOS | blokada zewnętrzna; pozostałe platformy nie czekają |
| Strumienie przez warstwę natywną (SSE, WebSocket) | opóźnienia, zerwania przy uśpieniu | wznowienie z `Last-Event-ID` (SSE agenta) i ponowne połączenie z wykładniczym odstępem; testy przerwania sieci w strefie `android` |
| Moduł wymagający nowszej powłoki niż u użytkownika | funkcja niedostępna do aktualizacji | stara wersja modułu zostaje; API zachowuje zgodność 180 dni dla klientów natywnych (`docs/architecture/overview.md`, wersjonowanie); `min_supported_shell` wymusza aktualizację |
| Wspólne pochodzenie WebView dla wszystkich modułów | błąd XSS w jednym module dotyka innych | CSP bez skryptów zdalnych, tokeny poza JavaScriptem, `net.*` ograniczone do hostów rejestru |
| Rozstrzygnięcie wiążące „Poddomeny czy ścieżki dla aplikacji” | zmiana `native.link_hosts`, `assetlinks.json` i hosta panelu Nexus One | sekcja `native` przyjmuje oba warianty; przy ścieżkach jeden host i prefiksy |

---

## 16. Decyzje właściciela (otwarte, z rekomendacją)

| Nr | Sprawa | Warianty | Rekomendacja | Blokuje |
|---|---|---|---|---|
| Sprawa 17 | Repozytoria powłok | C: `nexus-mobile` + `nexus-desktop` (27 repozytoriów); A: `nexus-home/clients/*` | C | kroki „`nexus-mobile`”, „`nexus-desktop`”, „Port agenta komputera” i „`nexus-home` (budowa główna)” |
| Sprawa 28 | Płatność Premium w aplikacjach sklepowych | IAP / wyłącznie witryna i Nexus Home | wyłącznie witryna i Nexus Home | krok „Karty sklepów” |
| Podpis Windows | Sposób podpisu plików wykonywalnych Windows | certyfikat OV na tokenie sprzętowym / usługa podpisu w chmurze / EV | usługa podpisu w chmurze (brak tokenu USB przy runnerze na serwerze) | produkcja wewnętrzna Windows |
| iOS w pierwszym wydaniu | Termin wydania aplikacji iOS | tak (runner macOS i konto Apple przed dniem 100) / po wydaniu Free | po wydaniu Free; Android, Windows, Linux najpierw | krok „Powłoka iOS” |
| Firefox dla rozszerzenia | Termin wsparcia Firefoksa | w pierwszym wydaniu / później | później | — |
| Sprawa 29 | Kolejność platform Nexus One | według planu całości | bez zmian (desktop — Android — macOS) | krok „Android (faza budowy Androida linii 1)” planu `one` |

---

## 17. Stan ujednolicenia innych dokumentów

Ustalenia tego rozwiązania są naniesione w plikach składników (2026-10-04):

| Sprawa | Wersja obowiązująca | Pliki |
|---|---|---|
| opis klientów natywnych w Nexus AI | `docs/architecture/ai.md`, rozdział „Klienci natywni ekosystemu” i plan wykonawczy `ai` (poza repozytorium), rozdział „Klienci natywni” odsyłają do tego dokumentu i podają wyłącznie elementy `ai` (krok „`nexus-ai/clients/extension`”, część kroku „Wygaszenie”) | `docs/architecture/ai.md`, plan wykonawczy `ai` (poza repozytorium) |
| budowa binariów | w potoku wydań na serwerze po scaleniu do `main` repozytorium wewnętrznego aplikacji klienta (`docs/architecture/platform.md`, rozdział „Klienci natywni i rozszerzenie — miejsce w potoku”); budowa główna przypina i sprawdza zgodność | `docs/architecture/ai.md` 10.4.2, `docs/architecture/platform.md` |
| moduły w powłoce | sekcja `native` w `app.manifest.json`; `GET /api/home/v1/native/modules`, `/api/home/v1/native/modules/{app_id}/{version}/bundle` | `docs/architecture/ai.md`, rozdział „Powłoka natywna Nexus Home z modułami aplikacji” |
| kanały | `dev` = przedsionek repozytorium, `beta` = produkcja wewnętrzna, `stable` = produkcja publiczna | `docs/architecture/ai.md` 10.4.2 |
| serwer aktualizacji | własność `one`, trasy `/api/one/v1/updates/…` | `docs/architecture/ai.md`, rozdział „Sklepy, podpisywanie i aktualizacje”, `docs/architecture/one.md` |
| metryka awarii | `nexus_home_native_crash_reports_total` | `docs/architecture/ai.md`, rozdział „Sklepy, podpisywanie i aktualizacje” |
| klienci OIDC | `nexus-home-android`, `nexus-home-ios`, `nexus-home-desktop`; `nexus-ai-android`, `nexus-ai-desktop`, `nexus-mail-desktop`, `nexus-mail-mobile` przejściowo do kroku „Wygaszenie”; `nexus-ai-extension` bez zmian | `docs/architecture/identity.md`, rozdział „Rejestr klientów OIDC (25 repozytoriów)”, plan wykonawczy `identity` (poza repozytorium) (kroki „Rejestr klientów i serwerów zasobów w bazie” i „Tokeny aplikacji natywnych”), `docs/adr/0001-single-sign-on-and-identity.md`, rozdział „Rejestr klientów” |
| sekrety podpisu klientów | `<katalog konfiguracji serwera>/nexus-home/runners/release-secrets/` (0700 `nexus-wydania`, pliki 0600) | `docs/architecture/platform.md` |
| nakład | to rozwiązanie: 89,5 osd według rozdziału „Kroki wdrożenia z kryteriami ukończenia i nakładem” | plan wykonawczy `overview` (poza repozytorium), rozdział „Tematy przekrojowe (liczone raz, poza sumami składników)”, plan wykonawczy `ai` (poza repozytorium) |
| numeracja decyzji podpisu | w planie całości: podpis Windows = decyzja „Podpis Windows”, klucz Android = sprawa kroku „Sekrety podpisu” (numery D platformy pozostają lokalne) | plan wykonawczy `overview` (poza repozytorium) |

---

## 18. Rejestr decyzji tego rozwiązania

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| Jeden kod interfejsu | Jeden kod interfejsu web + `@nexus/native` + Capacitor 8 (mobile) i Tauri 2 (desktop) | najwyższe wyniki w klasach; jeden interfejs na aplikację; działający kod Kotlin i szkielet Tauri | tak (nośnik wymienny bez zmian w modułach) |
| Jedna aplikacja w sklepach | Jedna aplikacja „Nexus” w każdym sklepie zamiast aplikacji per produkt | zasada „użytkownik nie myśli kategoriami produktów”; jeden podpis, jedne aktualizacje; Nexus One wyjątkiem jako przeglądarka | tak |
| Tokeny w warstwie natywnej | Tokeny tylko w warstwie natywnej; API przez `net.*` | spójność z zasadą „tokeny nigdy w JavaScripcie/`localStorage`”; brak CORS dla wielu hostów | tak |
| Moduły jako artefakty web | Moduły = artefakty `web/` aplikacji + sekcja `native` w `app.manifest.json` | brak drugiego formatu i drugiej budowy interfejsu | tak |
| Binaria w potoku klienta | Binaria budowane w potoku repozytorium klienta, budowa główna przypina i sprawdza zgodność | zgodność z `docs/architecture/platform.md`, rozdział „Klienci natywni i rozszerzenie — miejsce w potoku” (fundament nadrzędny); te same binaria od produkcji wewnętrznej do publicznej | tak |
| Serwer aktualizacji w nexus-one | Serwer aktualizacji zostaje w `nexus-one`, nowe trasy pod `/api/one/v1/updates/` | zgodność z dokumentami fundamentu i `docs/architecture/one.md`; zmiana mieści się w jednym module Go | tak |
| Moduły Premium poza paczką | Moduły Premium nigdy w paczce, pobierane po uprawnieniu z 402 po stronie serwera | „Free bez AI” sprawdzalne na binariach | tak |
| Wygaszenie Electron, Expo i kluczy nxd_ | Wygaszenie Electron, Expo, osobnego Tauri Nexus Mail i kluczy `nxd_` | jeden stos; tokeny OIDC zamiast kluczy | **nie** po kroku „Wygaszenie” (usunięcie klientów i katalogów; dane użytkowników bez zmian) |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

# Indeks decyzji architektonicznych

| ADR | Decyzja |
|---|---|
| [0001](docs/adr/0001-chromium-overlay-model.md) | Przeglądarka to nakładka (łatki + `src/nexus` + nadpisania) na przypięty tag Chromium, nie fork drzewa. |
| [0002](docs/adr/0002-browser-ui-views-webui.md) | Rama w Views (C++), strony `nexus://` w WebUI (TypeScript + Lit) z komunikacją Mojo. |
| [0003](docs/adr/0003-no-electron.md) | Electron nie jest używany — każda funkcja realizowalna w Chromium lub w portalu webowym. |
| [0004](docs/adr/0004-portals-react-tailwind.md) | Portale w React + Tailwind na wspólnych tokenach; klienci API generowani z OpenAPI. |
| [0005](docs/adr/0005-sync-server-chromium-protocol.md) | Serwer protokołu Chromium Sync jako moduł `nexus-account`, wydzielalny tym samym obrazem. |
| [0006](docs/adr/0006-backend-nestjs-stack.md) | NestJS/Fastify, PostgreSQL, Redis, Drizzle, zod, Problem Details, pino, OpenTelemetry; region macierzysty użytkownika. |
| [0007](docs/adr/0007-updater.md) | `//chrome/updater` z serwerem Omaha 4 na Windows i macOS (nie Sparkle); APT/RPM z GPG i AppImage z zsync na Linux. |
| [0008](docs/adr/0008-extensions-mv3-cws.md) | Pełny system rozszerzeń MV3 i instalacja z Chrome Web Store (jedyny zachowany kontakt z Google). |
| [0009](docs/adr/0009-assistant-naming.md) | Ryzyko znaku „Copilot” istotne: identyfikator techniczny `assistant`, nazwa wyświetlana z jednego zasobu. |
| [0010](docs/adr/0010-no-google-services.md) | Brak kluczy i usług Google: Gaia, Sync, UMA, Variations, podpowiedzi — zastąpione lub wyłączone. |
| [0011](docs/adr/0011-workspace-repositories.md) | Zastąpiona przez ADR-0052. Sześć niezależnych repozytoriów obok repozytorium dokumentacji przekrojowej. |
| [0012](docs/adr/0012-container-runtime-podman.md) | Na hoście deweloperskim bezrootowy podman z gniazdem zgodnym z Docker API. |
| [0013](docs/adr/0013-proprietary-media-widevine.md) | Widevine i kodeki własnościowe domyślnie wyłączone; procedura włączenia po licencji. |
| [0014](docs/adr/0014-sync-custom-passphrase-mandatory.md) | Dane wrażliwe synchronizowane wyłącznie w trybie Custom Passphrase; serwer odrzuca niezaszyfrowane. |
| [0015](docs/adr/0015-logo-direction.md) | Zastąpiona przez ADR-0019 (monogram N na kafelku). |
| [0016](docs/adr/0016-license.md) | Kod własny na licencji zastrzeżonej Danaco; noty licencyjne stron trzecich w artefaktach. |
| [0017](docs/adr/0017-typescript-toolchain.md) | TypeScript 6.0 (limit typescript-eslint), Node ≥ 24 z uruchamianiem .ts, pnpm 12, Vitest 5. |
| [0018](docs/adr/0018-validation-standard-schema.md) | Walidacja i OpenAPI 3.1 przez Standard Schema (zod 4) natywne w NestJS 12 zamiast nestjs-zod (brak zgodności z v12). |
| [0020](docs/adr/0020-identity-federation.md) | OAuth/OIDC i SSO organizacji: jednorazowy kod we fragmencie adresu, wiązanie kont tylko po potwierdzonym adresie, domena SSO potwierdzana TXT. |
| [0021](docs/adr/0021-billing-and-privacy.md) | Stripe Checkout + Portal przez REST z podpisanymi webhookami; eksport RODO jako gzip JSON, usunięcie konta po 30 dniach karencji. |
| [0022](docs/adr/0022-sync-server-semantics.md) | Sync: specifics jako nieprzezroczyste bajty, semantyka LoopbackServer z wykrywaniem konfliktów, dane wrażliwe tylko z frazą użytkownika. |
| [0023](docs/adr/0023-browser-account-token-bridge.md) | Przeglądarka: poświadczenia urządzenia i punkt `/oauth2/v4/token` zgodny z Google; konto zasilane przez AccountsMutator. |
| [0019](docs/adr/0019-logo-danaco-nexus-family.md) | Znak w rodzinie Danaco Nexus: superelipsa n = 4,6, Aurora, łuk z „jedynką” (28 pkt wobec 25, 24, 24), logotyp Figtree. |
| [0024](docs/adr/0024-cloud-storage-encryption-and-scanning.md) | Cloud: SSE-S3 AES-256 wymuszone w kodzie, upload wieloczęściowy wznawialny, SHA-256 i ClamAV w jednym przebiegu (fail-closed), linki jako skróty tokenów. |
| [0025](docs/adr/0025-assistant-model-gateway.md) | Asystent: własne adaptery na `fetch` (4 formaty strumieni), klucz użytkownika → serwerowy, model zapasowy przed pierwszym fragmentem, limity miesięczne w PostgreSQL, SSE do klienta. |
| [0026](docs/adr/0026-browser-signin-page.md) | Logowanie przeglądarki: `chrome://nexus-signin` (Lit + Mojo), API Account wołane z procesu przeglądarki (tokeny poza rendererem), konto `kSync` + fraza synchronizacji; adresy usług z argumentów GN. |
| [0027](docs/adr/0027-updater-client-identity.md) | Updater: tożsamość Nexus One i nowe GUID, serwer aktualizacji Nexus także dla komponentów, klucz CUP z argumentów GN (oficjalne budowy wymagają klucza). |
| [0028](docs/adr/0028-assistant-side-panel.md) | Panel boczny asystenta: WebUI top-chrome (Lit + Mojo), konsument OAuth `kNexusAssistant` (zakres `assistant`), SSE czytane w procesie przeglądarki, tekst strony tylko na żądanie; napisy z `nexus_strings.grd` (pl). |
| [0029](docs/adr/0029-nexus-url-scheme-alias.md) | Alias `nexus://`: poprawiacz adresów i klasyfikator omniboksu przepisują `nexus://` na `chrome://`, pasek adresu wyświetla strony wewnętrzne jako `nexus://`; schemat bezpieczeństwa WebUI bez zmian. |
| [0030](docs/adr/0030-assistant-local-mode.md) | Tryb lokalny asystenta: proces przeglądarki rozmawia z Ollamą wyłącznie na pętli zwrotnej (NDJSON → zdarzenia panelu), bez konta i usług Nexus; historia w pamięci panelu, ustawienia w `localStorage` profilu. |
| [0031](docs/adr/0031-product-name-in-ui-strings.md) | Nazwa produktu w napisach interfejsu: `scripts/rebrand-strings.py` zamienia „Chromium” w `*_chromium_strings.grd` i przenosi tłumaczenia `.xtb` pod nowe identyfikatory wyliczone parserem GRIT. |
| [0032](docs/adr/0032-terraform-kubernetes-layer.md) | Terraform: warstwa niezależna od dostawcy od klastra w górę (przestrzeń nazw, sekrety z kontraktu wykresu, katalog wydań, certyfikat TLS, wydanie Helm); zasoby zarządzane jako zmienne, moduł dostawcy po wskazaniu infrastruktury (B8). |
| [0033](docs/adr/0033-workspaces-saved-tab-groups.md) | Workspaces to zapisane grupy kart Chromium (`TabGroupSyncService`, sync `SAVED_TAB_GROUP`); strona `nexus://workspaces` do otwierania, usuwania i zapisu okna jako workspace. |
| [0034](docs/adr/0034-nexus-new-tab-page.md) | Własna strona nowej karty `chrome://nexus-newtab` dla profili zwykłych (wyszukiwanie przez proces przeglądarki, kafelki z TopSites, bez sieci przy otwarciu); budżet NF-2 w teście. |
| [0035](docs/adr/0035-webui-localization.md) | Lokalizacja stron Nexus: napisy w `nexus_strings.grd` (en źródłowy), `loadTimeData`/`I18nMixinLit`, tłumaczenia w JSON → `.xtb` przez `scripts/update-translations.py` z kontrolą pokrycia. |
| [0036](docs/adr/0036-privacy-defaults.md) | Ekran wyboru wyszukiwarki przy pierwszym uruchomieniu we wszystkich regionach (bez wstępnie wybranego Google); kolejne domyślne ustawienia prywatności z ADR-0010 w łatce 0009. |
| [0037](docs/adr/0037-profile-kinds-and-policies.md) | Rodzaje profili z konta Nexus (prywatny, firmowy, rodzinny): rodziny i ustawienia dziecka oraz zasady organizacji w Account; `GET /v1/browser/profile-policy` stosowane w przeglądarce przez własnego dostawcę zasad w `ProfilePolicyConnector`. |
| [0038](docs/adr/0038-sidebar-modules.md) | Zakładki i lista czytelnicza z paneli Chromium; historia (lokalna, bez Journeys), chmura, notatki (Markdown) i kolekcje (JSON) w jednym panelu `chrome://nexus-sidebar.top-chrome` z danymi w Nexus Cloud (wersje, skan, szyfrowanie); ten sam kontroler jako pełne strony `nexus://cloud` i `nexus://collections`; skróty Alt+Shift+K i Alt+Shift+S. |
| [0039](docs/adr/0039-linux-packages.md) | Pakiety deb/rpm `nexus-one` z celów `//chrome/installer/linux` (nadpisane `chromium-browser.info`, łatka 0012 z nazwą pakietu); test instalacji w czystym kontenerze Debiana. |
| [0040](docs/adr/0040-downloads-and-profile-backup.md) | CL-3: zapis pobrań do `Nexus/Pobrane` wysyłką wieloczęściową z dysku; kopia profilu (zakładki, lista ustawień, rozszerzenia) szyfrowana AES-256-GCM kluczem scrypt z frazy synchronizacji, bez haseł, ciasteczek i historii; przywracanie zakładek i ustawień. |
| [0041](docs/adr/0041-no-gcm-sync-polling.md) | Klient GCM wyłączony (łatka 0013, funkcja `NexusGcmClient`) — bez połączeń z Google przy starcie; Sync przez odpytywanie z interwałem z serwera (`SYNC_POLL_INTERVAL_SECONDS`, domyślnie 120 s); Web Push niedostępny. |
| [0042](docs/adr/0042-danaco-nexus-integration.md) | Nexus One częścią Danaco Nexus: jedno konto (OIDC Nexusa), chmura Nextcloud, asystent = agent Nexusa, baner zakupu dla kont bez usługi; w Nexus One zostają Sync i serwer aktualizacji; wdrożenie systemd + Caddy na danaco-nexus. |
| [0043](docs/adr/0043-platforms-and-android.md) | Pierwsze wydanie: Linux, Windows, macOS i Android (rdzeń + usługi; Google Play i własny APK) — Android jako faza F15. |
| [0044](docs/adr/0044-malicious-site-protection.md) | Ochrona przed złośliwymi stronami: domyślnie otwarte listy dystrybuowane przez Nexus (sprawdzanie lokalne), Google Safe Browsing do włączenia przez użytkownika. |
| [0045](docs/adr/0045-release-signing-keys.md) | Klucze CUP (ECDSA P-256, v1) i OpenPGP repozytoriów (RSA 4096) wygenerowane na danaco-nexus; publiczne w repozytorium, prywatne w `~/.sekrety/nexus-one`. |
| [0046](docs/adr/0046-logo-satellite-laguna.md) | Znak Nexus One: „satelita” — „o” z punktem Nexusa w przerwie, gradient Laguna (przyciemniony); napis „**nexus** one” jak Nexus Mail; zastępuje znak z ADR-0019. |
| [0047](docs/adr/0047-browser-window-and-new-tab.md) | Okno według zatwierdzonego projektu: rama w barwach tokenów, przypięte Asystent/Panel Nexus/Rozszerzenia, Workspaces w pasku kart; nowa karta z trybami Zapytaj Nexus / Szukaj w sieci / Szukaj w Cloud, skrótami z ikonami stron i 4 kartami; elementy bez źródła danych ukryte. |
| [0048](docs/adr/0048-new-tab-weather-open-meteo.md) | Pogoda na nowej karcie z Open-Meteo pobierana bezpośrednio przez proces przeglądarki; miasto wybiera użytkownik (bez geolokalizacji), odświeżanie co 30 min, podpis CC BY 4.0. |
| [0049](docs/adr/0049-nexus-agentic-ai.md) | Nexus (w Nexusie i w Nexus One) pełni rolę agentowej AI: wykonuje zadania, w przeglądarce także czynności na stronach, z dziennikiem kroków, przerwaniem i potwierdzeniem czynności wrażliwych. |
| [0050](docs/adr/0050-browser-signin-nexus-oidc.md) | Logowanie przeglądarki kontem Danaco Nexus: OIDC z PKCE w zwykłej karcie, powrót przejmowany przez throttle; tokeny Chromium przez warstwę zgodności w serwerze Sync (łączenie odświeżeń) i łatkę zapisującą zrotowany token odświeżania. |
| [0051](docs/adr/0051-windows-build-and-install-identity.md) | Windows budowany z Linuksa (MSVC + SDK z `/danaco/programy/kod/msvc`), wariant `win_x64_dev`; tożsamość instalacji Danaco Group\Nexus One z własnymi GUID/CLSID (łatka 0018), odrębna od innych kompilacji. |
| [0052](docs/adr/0052-single-repository.md) | Jedno repozytorium git całego projektu z historią komponentów w podkatalogach, zdalne na GitHubie (DanacoGroup, prywatne); CI w `.github/workflows/` na komponent; zastępuje ADR-0011. |

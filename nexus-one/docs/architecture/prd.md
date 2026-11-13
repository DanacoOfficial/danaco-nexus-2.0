# Product Requirements Document — Nexus One

Wersja 1.0 · 2026-09-29

## 1. Cel produktu

Nexus One to przeglądarka desktopowa oparta na Chromium, funkcjonalnie porównywalna z Microsoft Edge, z własnym
kontem, synchronizacją szyfrowaną end-to-end, chmurą plików i asystentem AI z wyborem dostawcy modeli —
bez zależności od usług Google poza aktualizacjami rozszerzeń z Chrome Web Store.

## 2. Użytkownicy

| Persona | Potrzeby | Kluczowe funkcje |
|---|---|---|
| Użytkownik prywatny | szybka przeglądarka, prywatność, synchronizacja między komputerami | sync E2E, hasła i passkeys, kolekcje, asystent w trybie lokalnym |
| Pracownik firmy | oddzielenie pracy od życia prywatnego, logowanie firmowe | profil biznesowy, SSO (OIDC/SAML), polityki, workspace'y |
| Administrator IT | kontrola konfiguracji i aktualizacji | polityki, kanały aktualizacji, wstrzymanie wersji |
| Rodzic | bezpieczeństwo dziecka | profil rodzinny, filtrowanie treści, lista dozwolonych stron |

## 3. Wymagania funkcjonalne

| Obszar | Wymaganie | Priorytet |
|---|---|---|
| Przeglądarka | Pełna zgodność ze standardami webowymi Chromium 154, Site Isolation, sandbox bez osłabień | musi |
| Przeglądarka | Strony wewnętrzne pod `nexus://` (New Tab, Settings, History, Bookmarks, Downloads, Passwords, Collections, Workspaces, Assistant, Cloud) | musi |
| Przeglądarka | Sidebar z modułami: asystent, zakładki, historia, kolekcje, notatki, chmura; zmiana szerokości, przypinanie, skróty | musi |
| Przeglądarka | Profile prywatne, biznesowe, rodzinne — osobne dane, rozszerzenia, ustawienia i konto sync | musi |
| Przeglądarka | Workspaces: grupy kart i sesje zapisywane, odtwarzane i synchronizowane | musi |
| Przeglądarka | Rozszerzenia MV3, instalacja z Chrome Web Store | musi |
| Przeglądarka | Menedżer haseł i passkeys zsynchronizowane E2E | musi |
| Przeglądarka | Automatyczne aktualizacje w kanałach Stable/Beta/Dev z rollbackiem | musi |
| Konto | Rejestracja e-mail z weryfikacją; logowanie hasłem, OIDC (Google, Microsoft, Apple, GitHub), SSO firmowe (OIDC, SAML 2.0) | musi |
| Konto | MFA: TOTP z kodami zapasowymi, passkeys (WebAuthn L3) | musi |
| Konto | Urządzenia i aktywne sesje z unieważnianiem; eksport i usunięcie danych (RODO art. 15, 17, 20) | musi |
| Konto | Subskrypcje: plany Free, Plus, Business z limitami chmury i asystenta | musi |
| Sync | Typy: zakładki, hasła, historia, ustawienia, kolekcje, workspace'y, otwarte karty, rozszerzenia, profile | musi |
| Sync | Hasła i dane wrażliwe szyfrowane po stronie klienta; serwer nie zna treści | musi |
| Cloud | Upload wieloczęściowy wznawialny, wersje, kosz, udostępnianie linkiem z uprawnieniem i wygaśnięciem | musi |
| Cloud | Skanowanie antywirusowe, szyfrowanie at rest, limity wg planu | musi |
| Cloud | Zapis pobrań do chmury, kopia zapasowa profilu | musi |
| Asystent | Czat ze streamingiem, Markdown, kod z podświetlaniem, historia rozmów na koncie | musi |
| Asystent | Dostawcy: OpenAI, Anthropic, Google Gemini, Ollama, OpenRouter; klucze serwerowe i własne | musi |
| Asystent | Podsumowanie strony, analiza PDF i dokumentów, tłumaczenie; treść strony tylko na jawne żądanie | musi |
| Asystent | Tryb lokalny (Ollama) bez wysyłania danych poza urządzenie | musi |

## 4. Wymagania niefunkcjonalne

| Wymaganie | Miara |
|---|---|
| Zimny start przeglądarki | < 2 s (mediana, scenariusz z `docs/performance`) |
| Otwarcie nowej karty | < 300 ms do pierwszego wyrenderowania New Tab |
| Pamięć | mniejsze RSS niż Microsoft Edge w tym samym scenariuszu |
| Dostępność | WCAG 2.2 AA we wszystkich widokach i motywach; brak naruszeń axe serious/critical |
| Bezpieczeństwo | OWASP ASVS 5.0 poziom 2; zero ustaleń High/Critical w skanach |
| Dostępność usług | 99,9% miesięcznie na region; RPO 15 min, RTO 1 h |
| API | p95 < 200 ms dla operacji konta i sync przy 1000 żądań/s na instancję |
| Lokalizacja | pl i en w przeglądarce i portalach |

## 5. Poza zakresem wersji 1.0

Przeglądarka mobilna, własny sklep rozszerzeń, VPN, portfel kryptowalut, gry.

## 6. Metryki sukcesu (za zgodą użytkownika)

Aktywni użytkownicy 7-dniowi, odsetek kont z włączoną synchronizacją, odsetek awarii na 1000 godzin użycia,
mediana czasu startu z telemetrii opt-in.

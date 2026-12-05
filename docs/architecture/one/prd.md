<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/prd.md -->
<!-- Responsibility:   Documents prd.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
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

| ID | Obszar | Wymaganie | Priorytet |
|---|---|---|---|
| BR-1 | Przeglądarka | Pełna zgodność ze standardami webowymi Chromium 154, Site Isolation, sandbox bez osłabień | musi |
| BR-2 | Przeglądarka | Strony wewnętrzne pod `nexus://` (New Tab, Settings, History, Bookmarks, Downloads, Passwords, Collections, Workspaces, Assistant, Cloud) | musi |
| BR-3 | Przeglądarka | Sidebar z modułami: asystent, zakładki, historia, kolekcje, notatki, chmura; zmiana szerokości, przypinanie, skróty | musi |
| BR-4 | Przeglądarka | Profile prywatne, biznesowe, rodzinne — osobne dane, rozszerzenia, ustawienia i konto sync | musi |
| BR-5 | Przeglądarka | Workspaces: grupy kart i sesje zapisywane, odtwarzane i synchronizowane | musi |
| BR-6 | Przeglądarka | Rozszerzenia MV3, instalacja z Chrome Web Store | musi |
| BR-7 | Przeglądarka | Menedżer haseł i passkeys zsynchronizowane E2E | musi |
| BR-8 | Przeglądarka | Automatyczne aktualizacje w kanałach Stable/Beta/Dev z rollbackiem | musi |
| AC-1 | Konto | Rejestracja e-mail z weryfikacją; logowanie hasłem, OIDC (Google, Microsoft, Apple, GitHub), SSO firmowe (OIDC, SAML 2.0) | musi |
| AC-2 | Konto | MFA: TOTP z kodami zapasowymi, passkeys (WebAuthn L3) | musi |
| AC-3 | Konto | Urządzenia i aktywne sesje z unieważnianiem; eksport i usunięcie danych (RODO art. 15, 17, 20) | musi |
| AC-4 | Konto | Subskrypcje: plany Free, Plus, Business z limitami chmury i asystenta | musi |
| SY-1 | Sync | Typy: zakładki, hasła, historia, ustawienia, kolekcje, workspace'y, otwarte karty, rozszerzenia, profile | musi |
| SY-2 | Sync | Hasła i dane wrażliwe szyfrowane po stronie klienta; serwer nie zna treści | musi |
| CL-1 | Cloud | Upload wieloczęściowy wznawialny, wersje, kosz, udostępnianie linkiem z uprawnieniem i wygaśnięciem | musi |
| CL-2 | Cloud | Skanowanie antywirusowe, szyfrowanie at rest, limity według planu | musi |
| CL-3 | Cloud | Zapis pobrań do chmury, kopia zapasowa profilu | musi |
| AS-1 | Asystent | Czat ze streamingiem, Markdown, kod z podświetlaniem, historia rozmów na koncie | musi |
| AS-2 | Asystent | Dostawcy: OpenAI, Anthropic, Google Gemini, Ollama, OpenRouter; klucze serwerowe i własne | musi |
| AS-3 | Asystent | Podsumowanie strony, analiza PDF i dokumentów, tłumaczenie; treść strony tylko na jawne żądanie | musi |
| AS-4 | Asystent | Tryb lokalny (Ollama) bez wysyłania danych poza urządzenie | musi |

## 4. Wymagania niefunkcjonalne

| ID | Wymaganie | Miara |
|---|---|---|
| NF-1 | Zimny start przeglądarki | < 2 s (mediana, scenariusz z `docs/performance`) |
| NF-2 | Otwarcie nowej karty | < 300 ms do pierwszego wyrenderowania New Tab |
| NF-3 | Pamięć | mniejsze RSS niż Microsoft Edge w tym samym scenariuszu |
| NF-4 | Dostępność | WCAG 2.2 AA we wszystkich widokach i motywach; brak naruszeń axe serious/critical |
| NF-5 | Bezpieczeństwo | OWASP ASVS 5.0 poziom 2; zero ustaleń High/Critical w skanach |
| NF-6 | Dostępność usług | 99,9% miesięcznie na region; RPO 15 min, RTO 1 h |
| NF-7 | API | p95 < 200 ms dla operacji konta i sync przy 1000 żądań/s na instancję |
| NF-8 | Lokalizacja | pl i en w przeglądarce i portalach |

## 5. Poza zakresem wersji 1.0

Przeglądarka mobilna, własny sklep rozszerzeń, VPN, portfel kryptowalut, gry.

## 6. Metryki sukcesu (za zgodą użytkownika)

Aktywni użytkownicy 7-dniowi, odsetek kont z włączoną synchronizacją, odsetek awarii na 1000 godzin użycia,
mediana czasu startu z telemetrii opt-in.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/extended-features.md -->
<!-- Responsibility:   Documents extended-features.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Nexus One — funkcje rozszerzone (zakres zgłoszony przez właściciela 01.10.2026)

Faza funkcji rozszerzonych. Każda grupa przed wdrożeniem dostaje projekt (makietę) do akceptacji właściciela i ADR. Funkcje
oznaczone „agent” wymagają asystenta Nexusa w przeglądarce (Agent Nexus, `dokumentacja/architektura-one.md`).

## 1. Karty i okna

| Funkcja | Uwagi |
|---|---|
| Grupowanie kart jako opcja w ustawieniach | włączenie i wyłączenie grup kart (Workspaces) w ustawieniach Nexus |
| Pionowe karty w panelu bocznym | pionowy pasek kart Chromium 154 (`VerticalTabStrip`) z wyglądem Nexus |
| Podzielony widok | dwie strony obok siebie (`split view` Chromium) |
| Podgląd karty po najechaniu | podgląd Chromium (`TabHoverCard` z obrazem) |
| Usypianie nieużywanych kart | oszczędzanie pamięci (`Memory Saver`) z ustawieniem w Nexus |

## 2. Asystent w stronie i przy kursorze (agent)

| Funkcja | Uwagi |
|---|---|
| Menu kontekstowe (prawy przycisk) z opcjami AI | „Zapytaj Nexus”, „Wyjaśnij”, „Przetłumacz”, „Streść”, „Popraw tekst” dla zaznaczenia, obrazu, odnośnika i pola tekstowego |
| Aktywne funkcje Nexusa przy kursorze | pływający pasek przy zaznaczeniu tekstu (Wyjaśnij / Przetłumacz / Streść / Zapytaj) |
| Nexus w wynikach wyszukiwania | panel odpowiedzi Nexusa obok wyników wyszukiwarki (dowolnej, nie tylko Google) |
| Tłumaczenie całej strony przez Nexus | zamiast Tłumacza Google (ADR-0010) |
| Tryb czytania z podsumowaniem | widok czytania Chromium + streszczenie Nexusa |

## 3. Nexus steruje przeglądarką (agent)

| Funkcja | Uwagi |
|---|---|
| Wykonywanie czynności na stronach | wypełnianie pól, klikanie, przewijanie, przeszukiwanie strony na polecenie użytkownika; podstawa: framework `chrome/browser/actor` Chromium 154 |
| Polecenia głosowe | wymaga usługi rozpoznawania mowy bez Google (ADR-0010) — do decyzji: moduł głosowy Nexusa |
| Automatyzacje i skrypty na żądanie | zapisane scenariusze (na przykład cykliczne pobieranie raportu), uruchamiane przez użytkownika |
| Pobieranie plików i instalacja pobranych programów | instalacja wyłącznie po potwierdzeniu użytkownika w oknie systemowym; bez cichej instalacji |
| Porady optymalizacji | Nexus podpowiada ustawienia (pamięć, rozszerzenia, prywatność) |
| Wyszukiwanie tańszych ofert w sklepach | porównanie ofert (na przykład Allegro) dla oglądanego produktu |

Zasady bezpieczeństwa agenta (do ADR przed wdrożeniem): każda czynność widoczna dla użytkownika i możliwa do
przerwania; potwierdzenie przed płatnością, wysłaniem formularza z danymi osobowymi, pobraniem i uruchomieniem
programu; brak dostępu agenta do haseł i danych płatniczych; dziennik czynności w panelu asystenta.

## 4. Narzędzia

| Funkcja | Uwagi |
|---|---|
| Zrzut ekranu z adnotacjami | narzędzie zrzutów Chromium + zapis do Cloud |
| Notatki przypięte do strony | notatki Nexus (Cloud) powiązane z adresem |
| Edytor PDF | adnotacje w przeglądarce PDF Chromium |
| Zapis strony do Cloud jednym kliknięciem | PDF lub archiwum strony w `Nexus/Zapisane` (po przejściu na chmurę Nexusa) |

## 5. Prywatność, wygoda, rozszerzenia, ustawienia

| Funkcja | Uwagi |
|---|---|
| Rozszerzenia i wtyczki | Chrome Web Store (ADR-0008) — strona rozszerzeń w wyglądzie Nexus, polecane rozszerzenia |
| Wbudowane blokowanie reklam i śledzenia | listy filtrów (na przykład EasyList, EasyPrivacy) w silniku Chromium (`subresource_filter`) |
| Panel prywatności strony | blokady, uprawnienia, ciasteczka strony w jednym miejscu |
| Menedżer haseł z oceną siły | menedżer haseł Chromium (Sync z frazą, ADR-0014) w wyglądzie Nexus |
| Tryb skupienia | ukrycie rozpraszaczy, blokada wybranych stron na czas pracy |
| Rozbudowane ustawienia przeglądarki | sekcje Nexus w `chrome://settings` (konto, asystent, wygląd, prywatność, karty) |
| Wyłączenie „Trybu AI” Google w omniboksie | ADR-0010 |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

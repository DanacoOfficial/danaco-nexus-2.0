<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0030-assistant-local-mode.md -->
<!-- Responsibility:   Documents 0030-assistant-local-mode.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0030: Tryb lokalny asystenta (Ollama na urządzeniu)

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Wymaganie PRD „Tryb lokalny (Ollama) bez wysyłania danych poza urządzenie” wymaga trybu lokalnego (Ollama), w którym dane nie opuszczają urządzenia. Usługa `nexus-copilot` obsługuje
Ollamę jako dostawcę serwerowego (ADR-0025), ale wtedy treść rozmowy przechodzi przez serwery Nexus. Tego wymaganie PRD „Tryb lokalny (Ollama) bez wysyłania danych poza urządzenie”
zabrania. Panel asystenta (ADR-0028) prowadzi całą komunikację z procesu przeglądarki, więc to proces
przeglądarki może rozmawiać bezpośrednio z Ollamą na urządzeniu.

## Decyzja

- Przełącznik „Tryb lokalny” i wybrany model zapisuje strona panelu w `localStorage` swojego pochodzenia
  (`nexus.assistant.localMode`, `nexus.assistant.localModel`). Ten magazyn jest częścią profilu i nie jest
  synchronizowany, bo tryb dotyczy konkretnego urządzenia. Nie wymaga też rejestracji preferencji w
  `browser_prefs.cc`.
- Adres Ollamy to `http://127.0.0.1:11434`. Przełącznik `--nexus-ollama-url` służy testom i przyjmuje wyłącznie
  adresy pętli zwrotnej (`127.0.0.0/8`, `::1`, `localhost`). Tryb lokalny z definicji nie może wysłać danych
  poza urządzenie, także przez błędną konfigurację.
- Lista modeli pochodzi z `GET /api/tags`. Rozmowa używa `POST /api/chat` ze strumieniem NDJSON, który proces
  przeglądarki zamienia na te same zdarzenia `Page` co w trybie chmurowym (`OnStreamStart/Delta/Done/Error`).
- Historia rozmowy lokalnej jest w pamięci panelu i nie trafia do konta Nexus ani do synchronizacji. Zamknięcie
  panelu kończy rozmowę. Trwała historia lokalna wymagałaby szyfrowanego magazynu profilu i jest poza zakresem
  tej decyzji.
- W trybie lokalnym panel nie wymaga zalogowania i nie pobiera tokenu konta.
- „Podsumuj stronę” i „Przetłumacz stronę” działają tak samo: tekst karty trafia wyłącznie do lokalnego modelu.

## Konsekwencje

- Brak limitów planu i rozliczeń dla trybu lokalnego, bo koszt ponosi urządzenie użytkownika.
- Gdy Ollama nie działa, panel pokazuje błąd `local_unavailable` z instrukcją uruchomienia. Przeglądarka nie
  instaluje Ollamy.
- Test E2E: serwer w formacie Ollama na `127.0.0.1` (NDJSON). Test sprawdza przebieg rozmowy bez usług Nexus
  i bez logowania.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

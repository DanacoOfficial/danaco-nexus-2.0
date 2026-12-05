<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0036-privacy-defaults.md -->
<!-- Responsibility:   Documents 0036-privacy-defaults.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0036: Domyślne ustawienia prywatności i wyszukiwarki

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

ADR-0010 wymaga, żeby przy pierwszym uruchomieniu nie była wstępnie wybrana wyszukiwarka Google, a usługi
Google były domyślnie wyłączone. Test strony nowej karty (ADR-0034) pokazał, że domyślną wyszukiwarką jest
Google, a Chromium pokazuje ekran wyboru wyszukiwarki tylko w budowach Google Chrome i tylko w regionie EOG.

## Decyzja

- Łatka `0009-nexus-privacy-defaults.patch`:
  - `SearchEngineChoiceDialogServiceFactory`: ekran wyboru jak w budowach Chrome (`g_is_chrome_build`);
  - `SearchEngineChoiceService::GetStaticChoiceScreenConditions`: bez warunku regionu, więc ekran wyboru
    działa we wszystkich krajach. Lista wyszukiwarek pochodzi z listy regionalnej Chromium, a wybór należy
    do użytkownika.
  - `Profile::RegisterProfilePrefs`: `search.suggest_enabled` domyślnie `false`, czyli bez wysyłania wpisywanego
    tekstu do wyszukiwarki podczas pisania. Użytkownik może włączyć podpowiedzi w ustawieniach.
- Sprawdzanie pisowni online (`spellcheck.use_spelling_service`) jest w Chromium domyślnie wyłączone, a UMA
  wymaga zgody (budowy bez marki Google jej nie pytają i nie wysyłają raportów), więc nie wymagają zmian.
- Safe Browsing zostaje włączone. Chromium sprawdza adresy według list pobieranych lokalnie. Wyłączenie
  ochrony przed zastąpieniem jej listą Nexus (przegląd bezpieczeństwa) obniżyłoby bezpieczeństwo użytkowników (wymaganie PRD „Bezpieczeństwo”: OWASP ASVS 5.0 poziom 2, zero ustaleń High/Critical w skanach).

## Konsekwencje

- Tryb automatyzacji (`--no-first-run`) pomija ekran wyboru, jak w Chromium. Testy E2E działają bez zmian.
- Przy pierwszym interaktywnym uruchomieniu profil nie ma wyszukiwarki, dopóki użytkownik jej nie wybierze.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

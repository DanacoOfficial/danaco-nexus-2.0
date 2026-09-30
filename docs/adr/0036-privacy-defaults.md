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
- Pozostałe ustawienia z ADR-0010 (podpowiedzi omniboksu, Safe Browsing Google, sprawdzanie pisowni online,
  UMA, Variations) będą wyłączane zmianą wartości domyślnych preferencji w kolejnych częściach tej łatki.
  Każda zmiana z testem przeglądarkowym.

## Konsekwencje

- Tryb automatyzacji (`--no-first-run`) pomija ekran wyboru, jak w Chromium. Testy E2E działają bez zmian.
- Przy pierwszym interaktywnym uruchomieniu profil nie ma wyszukiwarki, dopóki użytkownik jej nie wybierze.

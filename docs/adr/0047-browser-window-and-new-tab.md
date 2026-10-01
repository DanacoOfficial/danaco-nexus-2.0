# ADR-0047: Okno przeglądarki i strona nowej karty według zatwierdzonego projektu

- Status: przyjęta
- Data: 2026-10-01
- Uzupełnia: ADR-0034 (strona nowej karty), ADR-0038 (panele), ADR-0046 (znak)

## Kontekst

Zrzut budowy z 30.09 pokazał ramę Chromium bez barw Nexus One, zastępczy kwadrat zamiast znaku na nowej karcie
i pasek narzędzi bez przycisków funkcji Nexus (panele otwierały wyłącznie skróty klawiszowe). Właściciel
zatwierdził projekt okna 01.10.2026 (makieta: `nexus-design-system/docs/design-system/okno/`), odrzucając
wariant „centrum dowodzenia” z siatką widżetów jako przeładowany.

## Decyzja (właściciel, 2026-10-01)

- **Rama** (≤ 88 px): barwy z tokenów `@nexus/tokens` (`bg.canvas`, `bg.surface`, `border.default`, akcent
  tylko na elementach aktywnych) w motywie jasnym i ciemnym, przez mikser kolorów Chromium na wartościach
  z `nexus_theme_tokens.h`.
- **Pasek narzędzi** domyślnie: Rozszerzenia (zawsze widoczne), Panel Nexus, Asystent Nexus (glif „satelita”),
  awatar konta, menu. Użytkownik może odpiąć każdy przycisk. Workspaces jako przełącznik po lewej stronie
  paska kart.
- **Nowa karta**: godzina i data; znak z napisem „nexus one”; pole z trybami **Zapytaj Nexus**, **Szukaj
  w sieci**, **Szukaj w Cloud** (bez ramki wokół, obramowane samo pole); odpowiedź Nexusa w polu z akcjami;
  szybkie akcje (Streść kartę, Przetłumacz, Napisz e-mail, Nowa notatka); 8 skrótów z ikonami stron
  (favicony pobierane przez przeglądarkę); 4 karty: najbliższe wydarzenie, Workspace, Notatka, Cloud;
  przycisk „Dostosuj”. Plakietka pogody w prawym górnym rogu.
- **Nazwy**: w interfejsie „Asystent Nexus” / „Nexus Assistant” (ADR-0009), tryb pola „Zapytaj Nexus”.

## Etapy i zależności

| Element | Źródło danych | Kiedy |
|---|---|---|
| rama, pasek narzędzi, znak, zegar, tryby pola, Szukaj w sieci, skróty, karta Workspace, Dostosuj | lokalne | teraz |
| Zapytaj Nexus, szybkie akcje | klient asystenta w procesie przeglądarki; odpowiedź w polu i baner 402 po przełączeniu na agenta Nexusa | teraz / po E1 |
| Szukaj w Cloud, karty Notatka i Cloud | klient chmury; Nextcloud po E2 | po E2 |
| karta „Następne” (kalendarz) | API kalendarza Nexusa — nowy etap kontraktu | po wdrożeniu w Nexusie |
| plakietka pogody | wymaga decyzji o źródle (propozycja: punkt Nexus One pośredniczący do Open-Meteo, bez IP użytkownika) | po decyzji |

Element bez źródła danych nie jest wyświetlany (brak atrap).

## Wdrożenie (01.10.2026)

- Rama: `nexus/browser/ui/color/nexus_color_mixer.cc` (łatka 0014) na `nexus_theme_tokens.h`
  (`scripts/import-design-tokens.sh`); tylko motyw domyślny — motyw, kolor użytkownika, GTK/Qt, wysoki kontrast
  i incognito zostają przy barwach Chromium.
- Pasek narzędzi: Panel Nexus (`kDockToRightIcon`) i asystent przypięte domyślnie (`kPinnedActions`); ikona
  asystenta to jednobarwny sygnet — kafel z wyciętym „o” i punktem, bo sam pierścień z punktem przy 20 dp
  czytał się jak przycisk „Odśwież”. Przycisk rozszerzeń widoczny także bez rozszerzeń (okno przeglądarki).
- Workspaces: przycisk menu zapisanych grup kart Chromium (STG „everything menu”) włączony także w poziomym
  pasku kart — ikona zamiast etykiety z nazwą workspace'u z makiety.
- Nowa karta: „Zapytaj Nexus” odkłada pytanie dla panelu asystenta (`AssistantPromptQueue`) i otwiera panel;
  odpowiedź w polu po E1. Podpowiedzi wstawiają początek pytania do pola: „Streść tekst”, „Przetłumacz”,
  „Napisz e-mail”, „Zaplanuj dzień” (zamiast „Streść kartę” i „Nowa notatka” z makiety — na nowej karcie nie ma
  strony do streszczenia, a notatki przechodzą na chmurę Nexusa w E2). „Szukaj w Cloud”, karty Notatka, Cloud
  i „Następne” oraz pogoda — nie są wyświetlane do czasu źródeł danych (tabela wyżej). Fokus startowy ma pole
  strony, nie omniboks. Znak słowny Figtree (WOFF2) z `@nexus/brand`.

## Konsekwencje

- Nowe łatki: mikser kolorów ramy, domyślne przypięcia i akcja asystenta, przełącznik Workspaces w pasku kart.
- Strona nowej karty: nowe napisy w `nexus_strings.grd` (pl/en, ADR-0035); budżet FCP 300 ms (NF-2) bez zmian.

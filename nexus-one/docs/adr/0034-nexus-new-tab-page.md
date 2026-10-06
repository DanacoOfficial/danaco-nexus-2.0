# ADR-0034: Strona nowej karty Nexus

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

BR-2 wymaga własnej strony New Tab pod `nexus://`. NF-2 wymaga pierwszego wyrenderowania nowej karty w czasie
poniżej 300 ms. Chromium wybiera stronę nowej karty w `search::NewTabURLDetails::ForProfile`:
`chrome://new-tab-page` (moduły WebUI, doodle, karty zdalne) przy wyszukiwarce Google, w innym przypadku
`chrome://new-tab-page-third-party` albo stronę nowej karty dostawcy wyszukiwania. Pomiar F11 na budowie
deweloperskiej: FCP 708 ms (`docs/performance/pomiary-f11.md`).

## Decyzja

- Własna strona `chrome://nexus-newtab` (Lit + Mojo, alias `nexus://newtab`). Zawiera znak Nexus One, pole
  wyszukiwania domyślnej wyszukiwarki profilu, kafelki najczęściej odwiedzanych stron (`history::TopSites`,
  dane lokalne) i skróty do Workspaces. Nie ma modułów zdalnych ani wywołań sieciowych przy otwarciu.
- Łatka zmienia wynik `NewTabURLDetails::ForProfile` dla profili zwykłych na `chrome://nexus-newtab`,
  niezależnie od wyszukiwarki. Profile incognito i gościa zachowują stronę Chromium.
- Zapytanie z pola wyszukiwania zamienia na adres proces przeglądarki: `TemplateURLService`, domyślna
  wyszukiwarka i `ReplaceSearchTerms`. Strona nie zna szablonów adresów.
- Budżet NF-2 jest częścią testu przeglądarkowego strony (FCP od startu nawigacji).

## Konsekwencje

- Rozszerzenia z `chrome_url_overrides.newtab` nadal zastępują stronę, jak w Chromium.
- Ustawienie „Po otwarciu nowej karty” w ustawieniach Chromium dotyczy stron startowych, nie tej strony.

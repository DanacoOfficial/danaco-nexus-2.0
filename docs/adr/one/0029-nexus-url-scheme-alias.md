<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0029-nexus-url-scheme-alias.md -->
<!-- Responsibility:   Documents 0029-nexus-url-scheme-alias.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0029: Alias schematu `nexus://` dla stron wewnętrznych

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

PRD (wymaganie „Strony wewnętrzne pod `nexus://`”) wymaga stron pod `nexus://`, np. `nexus://settings` lub `nexus://nexus-signin`. W Chromium strony WebUI działają pod schematem `chrome://`. Ten schemat jest
zakodowany w bezpieczeństwie procesu (`ChildProcessSecurityPolicy`), rejestrze WebUI, polityce CSP
i w setkach testów. Rozważone warianty:

1. Nowy schemat WebUI rejestrowany jako standardowy i uprzywilejowany. Wymaga zmian w `content/`, w logice
   uprawnień procesów i we wszystkich kontrolerach WebUI. Duża łatka, a każdy błąd otwiera obejście izolacji
   stron wewnętrznych.
2. Alias w warstwie omniboksu (model Brave: `brave://`). Adres wpisany jako `nexus://…` jest poprawiany do
   `chrome://…` przed nawigacją, a pasek adresu wyświetla `chrome://…` jako `nexus://…`. Schemat
   bezpieczeństwa pozostaje bez zmian.

## Decyzja

Wariant „Alias w warstwie omniboksu”. Łatka `0006-nexus-url-scheme-alias.patch` zmienia cztery miejsca:

- `components/url_formatter/url_fixer.cc` — schemat `nexus` jest traktowany jak `about`/`chrome` i
  przepisywany na `chrome://` (także bez hosta, np. `nexus:` → `chrome://version`);
- `ChromeAutocompleteSchemeClassifier::GetInputTypeForScheme` — `nexus` jest klasyfikowany jako URL, a nie
  zapytanie do wyszukiwarki;
- `ChromeLocationBarModelDelegate::FormattedStringWithEquivalentMeaning` — wyświetlany adres `chrome://…`
  otrzymuje prefiks `nexus://`. Wartość jest równoważna dla poprawiacza adresów, więc edycja i ponowne
  zatwierdzenie adresu działa;
- `StartupTabProvider` — adres startowy `nexus://…` z wiersza poleceń lub skrótu na pulpicie przechodzi przez
  poprawiacz adresów. Chromium pomija ten krok dla adresów, które `GURL` uznaje za poprawne, a `nexus://version`
  jest składniowo poprawny.

Stałe schematu są w `nexus/common/nexus_url_constants.h`.

## Konsekwencje

- Odnośniki `nexus://` w treści stron internetowych nie działają. To zamierzone: strony WWW nie mogą
  nawigować do stron wewnętrznych, tak jak dziś nie mogą do `chrome://`.
- Rzeczywisty schemat w historii, zakładkach i polityce bezpieczeństwa to nadal `chrome://`. Rozszerzenia
  i polityki przedsiębiorstwa (URLBlocklist) używają `chrome://`.
- Test przeglądarkowy `test/e2e/nexus-scheme.mjs`: adres startowy `nexus://version` otwiera stronę wersji
  z marką Nexus One, a `nexus://collections` pełną stronę kolekcji panelu Nexus (ADR-0038). Omniboks używa
  tego samego poprawiacza adresów.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

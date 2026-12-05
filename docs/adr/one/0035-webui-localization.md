<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0035-webui-localization.md -->
<!-- Responsibility:   Documents 0035-webui-localization.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0035: Lokalizacja stron Nexus (pl, en)

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Wymaganie PRD „Lokalizacja” wymaga polskiego i angielskiego interfejsu w przeglądarce i portalach. Strony Nexus (`nexus-signin`,
`nexus-assistant`, `nexus-workspaces`, `nexus-newtab`) miały teksty wpisane po polsku w szablony Lit. Chromium
lokalizuje WebUI przez napisy GRIT przekazywane stronie jako `loadTimeData` (`strings.m.js`). Tłumaczenia są
w plikach `.xtb`, a ich identyfikatory to odciski treści angielskiej.

## Decyzja

- Wszystkie teksty stron Nexus trafiają do `nexus/app/nexus_strings.grd`. Językiem źródłowym jest angielski,
  zgodnie z konwencją Chromium. Kontroler WebUI przekazuje je stronie (`AddLocalizedStrings`,
  `UseStringsJs`), a szablony odczytują je przez `I18nMixinLit` (`this.i18n('klucz')`).
- Tłumacze utrzymują `nexus/app/translations/nexus_strings_<język>.json` (nazwa komunikatu — tekst,
  symbole zastępcze jako `$NAZWA`). `scripts/update-translations.py` generuje z nich pliki `.xtb`,
  wyliczając identyfikatory parserem GRIT. Skrypt kończy się błędem, gdy tłumaczenia brakuje albo wskazuje
  nieistniejący komunikat, więc każdy język ma pełne pokrycie.
- Formy liczby mnogiej (na przykład „1 karta / 2 karty / 5 kart”) używają składni ICU plural w komunikacie.
  Polskie reguły (one, few, many) zapisuje tłumaczenie.

## Konsekwencje

- Język strony wynika z języka interfejsu przeglądarki. Języki bez tłumaczenia pokazują tekst angielski
  (`fallback_to_english`).
- Testy przeglądarkowe uruchamiają przeglądarkę z `--lang=pl`, więc asercje na polskich tekstach są
  deterministyczne niezależnie od ustawień hosta.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

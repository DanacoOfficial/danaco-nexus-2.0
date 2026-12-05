<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0031-product-name-in-ui-strings.md -->
<!-- Responsibility:   Documents 0031-product-name-in-ui-strings.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0031: Nazwa produktu w napisach interfejsu

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Plik `BRANDING` (ADR-0019) ustawia nazwę produktu w metadanych binarki, pliku `.desktop` i `--version`.
Interfejs (strona `chrome://version`, okna dialogowe, menu, powiadomienia) bierze nazwę z napisów GRIT:
`chrome/app/chromium_strings.grd` (ok. 500 komunikatów z „Chromium”) i
`components/components_chromium_strings.grd`, przetłumaczonych na ok. 80 języków w plikach `.xtb`.
Identyfikator tłumaczenia to odcisk treści komunikatu (`tclib.GenerateMessageId`). Zmiana tekstu w `.grd`
odcina więc wszystkie tłumaczenia, a interfejs wraca do angielskiego.

Rozważone warianty:

1. Łatka na `.grd` i ok. 160 plików `.xtb`. Łatka rzędu dziesiątek tysięcy wierszy byłaby do odtworzenia
   przy każdej aktualizacji Chromium.
2. Własne pliki napisów zamiast `chromium_strings.grd`. Wymaga przepięcia wszystkich celów budowy i
   utrzymywania tłumaczeń od zera.
3. Skrypt generujący zmianę na czystym drzewie przy nakładaniu nakładki (model Brave).

## Decyzja

Wariant „Skrypt generujący zmianę”: `scripts/rebrand-strings.py`, wywoływany przez `scripts/apply-patches.sh` po łatkach.

- W treści komunikatów „Chromium” — „Nexus One”. Wyjątkiem są komunikaty o autorach i prawach autorskich
  (`IDS_ABOUT_VERSION_COMPANY_NAME`, `IDS_ABOUT_VERSION_COPYRIGHT`, `IDS_ABOUT_TERMS_OF_SERVICE`), gdzie
  „Chromium” — „Danaco”. „Chromium OS” (napisy ChromeOS) pozostaje bez zmian.
- Stare i nowe identyfikatory wylicza parser GRIT z drzewa Chromium, więc skrypt stosuje dokładnie tę
  samą normalizację tekstu co budowa. Do każdego pliku `.xtb` trafia tłumaczenie pod nowym identyfikatorem,
  z tą samą zamianą nazwy.
- Skrypt kończy się błędem, gdy zmieni się lista komunikatów, na przykład po aktualizacji Chromium z nowym formatem
  `.grd`.

## Konsekwencje

- Formy fleksyjne: „Nexus One” jest nieodmienne tak jak „Chromium”, więc tłumaczenia pozostają gramatycznie
  poprawne. Dotyczy to też polskiego.
- Budowa z `apply-patches.sh` jest powtarzalna: skrypt działa na czystym drzewie przypiętego tagu.
- Test przeglądarkowy `test/e2e/nexus-scheme.mjs` sprawdza nazwę „Nexus One” na stronie `nexus://version`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           apps/one-browser/scripts/import-brand-assets.sh
# Responsibility:   Implements import-brand-assets.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
# Przenosi assety marki z @nexus/brand (ADR-0019, znak z ADR-0046) do overrides/ nakładki: ikony produktu Chromium
# (chrome/app/theme/chromium) w rozmiarach i formatach oczekiwanych przez drzewo przypiętej wersji.
# Źródło: katalog assets z pakietu marki repozytorium nexus-design (zmienna DANACO_NEXUS_2_BRAND_ASSETS).
set -euo pipefail
repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
brand="${DANACO_NEXUS_2_BRAND_ASSETS:?Ustaw DANACO_NEXUS_2_BRAND_ASSETS na katalog assets z pakietu marki nexus-design}"
theme="${repo_dir}/overrides/src/chrome/app/theme/chromium"
theme100="${repo_dir}/overrides/src/chrome/app/theme/default_100_percent/chromium"
theme200="${repo_dir}/overrides/src/chrome/app/theme/default_200_percent/chromium"
[[ -f "${brand}/favicon/favicon-16.png" ]] || { echo "Brak assetów marki w ${brand}" >&2; exit 1; }

mkdir -p "${theme}/linux" "${theme100}" "${theme200}"
icon() { cp -- "${brand}/linux/hicolor/${1}x${1}/apps/nexus-one.png" "${2}"; }
for size in 16 24 48 64 128 256; do icon "${size}" "${theme}/product_logo_${size}.png"; done
for size in 24 48 64 128 256; do icon "${size}" "${theme}/linux/product_logo_${size}.png"; done
magick "${brand}/linux/hicolor/32x32/apps/nexus-one.png" "${theme}/linux/product_logo_32.xpm"
cp -- "${brand}/logo/symbol.svg" "${theme}/product_logo.svg"
# Ikona jednobarwna 22 px: czarny glif na przezroczystym tle (maska szablonu, kolor nadaje system).
rsvg-convert -w 22 -h 22 "${brand}/logo/glyph-mono.svg" -o "${theme}/product_logo_22_mono.png"
icon 16 "${theme100}/product_logo_16.png"
icon 32 "${theme100}/product_logo_32.png"
icon 32 "${theme200}/product_logo_16.png"
icon 64 "${theme200}/product_logo_32.png"
# Windows (ADR-0051): ikona programu, skojarzonych dokumentów HTML/PDF i listy aplikacji z jednego pliku .ico marki
# (16–256 px); kafelki menu Start w rozmiarach drzewa Chromium (600 i 176 px).
mkdir -p "${theme}/win/tiles"
for name in chromium chromium_doc chromium_pdf app_list; do cp -- "${brand}/windows/app.ico" "${theme}/win/${name}.ico"; done
rsvg-convert -w 600 -h 600 "${brand}/logo/symbol.svg" -o "${theme}/win/tiles/Logo.png"
rsvg-convert -w 176 -h 176 "${brand}/logo/symbol.svg" -o "${theme}/win/tiles/SmallLogo.png"
# Strona nowej karty (ADR-0047): sygnet i Figtree znaku słownego w WOFF2 (format obsługiwany przez źródła WebUI).
newtab="${repo_dir}/src/browser/resources/newtab"
fonttools="${DANACO_NEXUS_2_FONTTOOLS_PYTHON:-python3}"
cp -- "${brand}/logo/symbol.svg" "${newtab}/nexus_symbol.svg"
cp -- "${brand}/logo/symbol.svg" "${repo_dir}/src/browser/resources/assistant/nexus_symbol.svg"
# Skrót wbudowany „Nexus” (ADR-0047): znak macierzysty Danaco Nexus (kopia wzorca w @nexus/brand).
cp -- "$(dirname "${brand}")/src/logo/reference/danaco-nexus-symbol.svg" "${newtab}/danaco_nexus_symbol.svg"
fonts="$(dirname "${brand}")/fonts"
for weight in bold medium; do
  "${fonttools}" -m fontTools.ttLib.woff2 compress -o "${newtab}/figtree_${weight}.woff2" \
    "${fonts}/Figtree-${weight^}.ttf"
done
echo "Assety marki przeniesione do ${repo_dir}/overrides/src/chrome/app/theme i ${newtab}"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl

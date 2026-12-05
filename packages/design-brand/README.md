<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/design-brand/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/design-brand

## Cel
Znaki Nexusa: geometria sygnetów (kafel superelipsa n = 4,6, siatka 84 j., kreska 12 j.), definicje 22 znaków, generator zasobów (SVG, rastry, ikony systemowe) i `manifest.json` z wykazem plików.

## Kto korzysta
Wszystkie interfejsy, witryna i budowy natywne (zasoby `assets/<id>/`), rejestr aplikacji (`icons/app/<id>.svg`), potok wydań `nexus-releases` (rastry w katalogu wersji rejestru).

## Wykaz
| Plik/katalog | Rola |
|---|---|
| `README.md` | opis katalogu |
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | konfiguracja pakietu i budowy |
| `src/geometry/` | kafel, ścieżki, model glifu |
| `src/marks/` | definicje znaków (`<id>.ts`) |
| `src/render/` | składanie SVG: sygnet, logo poziome, plansze |
| `src/generator/` | plan zasobów, manifest, zapis do `dist/` |
| `src/raster/` | rastry i kontenery ikon (PNG, ICO, ICNS, Android, iOS) |
| `fonts/` | Figtree 500 i 700 (licencja OFL) do konturów napisu w logo |
| `tests/` | testy geometrii, kontrastu, generatora |
| `dist/` | wynik budowy: `assets/<id>/`, `icons/app/`, `manifest.json` |

## Sprzątanie
`dist/` odtwarza się poleceniem `pnpm build`. Rastry (ok. 40 MB) nie wchodzą do paczki npm.

## Wymagania
Node.js 26 (`>=26 <27`), pnpm 12, zależności zainstalowane w korzeniu repozytorium (`pnpm install`).

## Polecenia
- `pnpm --filter @nexus/design-brand run build` — `tsc -p tsconfig.build.json && node dist/cli.js build`
- `pnpm --filter @nexus/design-brand run typecheck` — `tsc -p tsconfig.json --noEmit`

## Zmienne środowiska
Brak; konfiguracja nie zależy od środowiska.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

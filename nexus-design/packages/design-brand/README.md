<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# @nexus/design-brand

## Cel
Znaki Nexusa: geometria sygnetów (kafel superelipsa n = 4,6, siatka 84 j., kreska 12 j.), definicje 22 znaków, generator zasobów (SVG, rastry, ikony systemowe) i `manifest.json` z wykazem plików.

## Kto korzysta
Wszystkie interfejsy, witryna i budowy natywne (zasoby `assets/<id>/`), rejestr aplikacji (`icons/app/<id>.svg`), potok wydań `nexus-releases` (rastry w katalogu wersji rejestru).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | konfiguracja pakietu i budowy | danaco-official | tak |
| `src/geometry/` | kafel, ścieżki, model glifu | danaco-official | tak |
| `src/marks/` | definicje znaków (`<id>.ts`) | danaco-official | tak |
| `src/render/` | składanie SVG: sygnet, logo poziome, plansze | danaco-official | tak |
| `src/generator/` | plan zasobów, manifest, zapis do `dist/` | danaco-official | tak |
| `src/raster/` | rastry i kontenery ikon (PNG, ICO, ICNS, Android, iOS) | danaco-official | tak |
| `fonts/` | Figtree 500 i 700 (licencja OFL) do konturów napisu w logo | danaco-official | tak |
| `tests/` | testy geometrii, kontrastu, generatora | danaco-official | tak |
| `dist/` | wynik budowy: `assets/<id>/`, `icons/app/`, `manifest.json` | `pnpm build` | nie (`.gitignore`) |

## Sprzątanie
`dist/` odtwarza się poleceniem `pnpm build`. Rastry (ok. 40 MB) nie wchodzą do paczki npm.

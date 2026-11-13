# @nexus/design-brand

## Cel
Znaki Nexusa: geometria sygnetów (kafel superelipsa n = 4,6, siatka 84 j., kreska 12 j.), definicje 22 znaków, generator zasobów (SVG, rastry, ikony systemowe) i `manifest.json` z wykazem plików.

## Kto korzysta
Wszystkie interfejsy, witryna i budowy natywne (zasoby `assets/<id>/`), rejestr aplikacji (`icons/app/<id>.svg`), potok wydań `nexus-releases` (rastry w katalogu wersji rejestru).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „@nexus/design-brand” | tak |
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | konfiguracja pakietu i budowy | krok „@nexus/design-brand” | tak |
| `src/geometry/` | kafel, ścieżki, model glifu | krok „@nexus/design-brand” | tak |
| `src/marks/` | definicje znaków (`<id>.ts`) | krok „@nexus/design-brand” | tak |
| `src/render/` | składanie SVG: sygnet, logo poziome, plansze | krok „@nexus/design-brand” | tak |
| `src/generator/` | plan zasobów, manifest, zapis do `dist/` | krok „@nexus/design-brand” | tak |
| `src/raster/` | rastry i kontenery ikon (PNG, ICO, ICNS, Android, iOS) | krok „@nexus/design-brand” | tak |
| `fonts/` | Figtree 500 i 700 (licencja OFL) do konturów napisu w logo | krok „@nexus/design-brand” | tak |
| `tests/` | testy geometrii, kontrastu, generatora | krok „@nexus/design-brand” | tak |
| `dist/` | wynik budowy: `assets/<id>/`, `icons/app/`, `manifest.json` | `pnpm build` | nie (`.gitignore`) |

## Sprzątanie
`dist/` odtwarza się poleceniem `pnpm build`. Rastry (ok. 40 MB) nie wchodzą do paczki npm.

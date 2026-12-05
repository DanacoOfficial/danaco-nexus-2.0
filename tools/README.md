<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# tools

## Cel

Narzędzia deweloperskie i generatory repozytorium, które nie należą do żadnej aplikacji, usługi ani pakietu i nie trafiają do wydania. Każde narzędzie leży we własnym podkatalogu `tools/<nazwa>/` z plikiem `README.md` opisującym cel, wymagania, uruchomienie i zmienne środowiska.

## Wymagania

Wymagania zależą od narzędzia i są opisane w jego `README.md`. Skrypty powłoki wymagają bash w wersji 4 lub nowszej, skrypty Pythona wymagają Pythona 3.12 lub nowszego, skrypty Node.js wymagają Node.js 22 lub nowszego.

## Szybki start

Z korzenia repozytorium uruchamia się narzędzie ścieżką względną, na przykład `tools/<nazwa>/<skrypt>`. Narzędzia nie czytają niczego spoza repozytorium poza zmiennymi środowiska wymienionymi w ich opisach.

## Wykaz

| Katalog | Rola |
|---|---|
| `tools/<nazwa>/` | narzędzie lub generator z własnym `README.md`; wykaz podkatalogów uzupełnia się razem z dodaniem narzędzia |

Hooki gita repozytorium leżą w katalogu `.githooks/` w korzeniu, a nie w tym katalogu.

## Polecenia budowy i testów

Narzędzia mają testy w `tools/<nazwa>/tests/`; polecenie testów podaje `README.md` narzędzia.

## Zmienne środowiska

Zmienne środowiska narzędzia, ich wartości domyślne i znaczenie opisuje `README.md` narzędzia; wzór wartości leży w pliku `.env.example` w korzeniu repozytorium.

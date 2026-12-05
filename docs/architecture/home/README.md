<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/home/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# docs/architecture/home

## Cel
Aplikacja Nexus Home: platforma główna Nexusa 2.0 (strona, konta, plany i płatności, panel konta); katalog `nexus-home` repozytorium `<repozytorium>`. Aplikację wydaje się jako całość.

## Kto korzysta
Konto `danaco-official`, zespół budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `nexus-release.toml` | deklaracja wydania aplikacji z listą części (`parts`) | danaco-official | tak |
| `strona/` | witryna produktu (dawne `nexus-website`) | danaco-official | tak |
| `konta/` | konta, logowanie i sesje (dawne `nexus-identity`) | danaco-official | tak |
| `plany-i-platnosci/` | plany, kredyty i płatności (dawne `nexus-billing`) | danaco-official | tak |
| `panel-konta/` | panel konta i aplikacji (dawne `nexus-home-app`) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git. Każda część ma własny opis `README.md` i deklarację kontroli jakości `nexus-release.toml`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

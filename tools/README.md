<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# repositories/danaco-nexus-2.0/tools — narzędzia pracy z repozytorium

## Cel
Narzędzia obsługi repozytorium Nexusa 2.0, które nie są częścią żadnego elementu ani wydania: hooki gita
uruchamiane przy pracy z klonem (`core.hooksPath = tools/git-hooks`).

## Kto korzysta
Git w klonie `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0` (hook `pre-push` przy
każdym push, także przez `sudo danaco-git-push`), sesje Danaco Agent prowadzące rozwój.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten opis | danaco-official | tak |
| `git-hooks/` | hooki gita repozytorium (`core.hooksPath`); `pre-push` według wzorca `/danaco-nexus/danaco-config/danaco-server-config/projects/template-monorepo/repository/pre-push`: push do `main` tylko z sesji odblokowanej, bez nadpisywania historii, gitleaks = 0 | danaco-official | tak |

## Sprzątanie
Nic nie przyrasta; zmiany przez commit w repozytorium.

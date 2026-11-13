# nexus-home/kod

## Cel
Repozytorium wewnętrzne aplikacji Nexus Home: platforma główna Nexusa 2.0 (strona, konta, plany i płatności, panel konta). Aplikację wydaje się jako całość (rozstrzygnięcie „Wydanie całej aplikacji”); kopia trafia do `repozytorium/nexus-home` repozytorium `DanacoGroup/danaco-nexus-2.0` (rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”).

## Kto korzysta
Budowa Nexus 2.0 (kroki `witryna.*`, `tozsamosc.*`, `platnosci.*`, `home.*`), potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `nexus-release.toml` | deklaracja wydania aplikacji z listą części (`parts`) | budowa Nexus 2.0 | tak |
| `strona/` | witryna produktu (dawne `nexus-website`) | kroki `witryna.*` | tak |
| `konta/` | konta, logowanie i sesje (dawne `nexus-identity`) | kroki `tozsamosc.*` | tak |
| `plany-i-platnosci/` | plany, kredyty i płatności (dawne `nexus-billing`) | kroki `platnosci.*` | tak |
| `panel-konta/` | panel konta i aplikacji (dawne `nexus-home-app`) | kroki `home.*` | tak |

## Sprzątanie
Zawartość zarządzana przez git. Każda część ma własny opis `README.md` i deklarację kontroli jakości `nexus-release.toml`.

# nexus-home/strona/apps/web/inputs

## Cel
Wejścia budowy pobierane z innych składników; poza gitem.

## Kto korzysta
Kontrole jakości (`tools/checks`) i budowa witryny.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pricing.json` | cennik z artefaktu części `plany-i-platnosci` (opcjonalny do czasu jej wydania) | potok | nie |
| `pricing.source.json` | pochodzenie cennika: component, version, sha256 | potok | nie |
| `reserved-routes.json` | lista tras zarezerwowanych z `repozytorium/umowy/contracts/routes.json` (uzupełnia contracts/expectations) | potok | nie |
| `app-registry.json` | rejestr aplikacji z ekosystemu | potok | nie |
| `content.json` | eksport treści `version: 2` z modułu pomocy (przed jego publikacją: adapter z migawki portalu) | potok albo `tools/content/prepare-inputs.mjs` | nie |
| `problems.json` | katalog typów problemów z `repozytorium/umowy/contracts/problems.json` | potok albo `tools/content/prepare-inputs.mjs` | nie |
| `media/` | katalog mediów witryny (film, kampania, ruch, znak) z manifestem sum `deploy/media.json`; publikowany do `public/media` przez `tools/media/publish.mjs` | krok dostarczania | nie |

## Sprzątanie
Zawartość zarządzana przez potok; pliki poza gitem.

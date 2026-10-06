# nexus-website/apps/web/inputs

## Cel
Wejścia budowy pobierane z innych składników; poza gitem.

## Kto korzysta
Kontrole bramki (`tools/checks`) i budowa witryny.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pricing.json` | cennik z artefaktu nexus-billing (opcjonalny do czasu publikacji billing) | potok | nie |
| `pricing.source.json` | pochodzenie cennika: component, version, sha256 | potok | nie |
| `reserved-routes.json` | lista tras zarezerwowanych z nexus-platform (uzupełnia contracts/expectations) | potok | nie |
| `app-registry.json` | rejestr aplikacji z ekosystemu | potok | nie |

## Sprzątanie
Zawartość zarządzana przez potok; pliki poza gitem.

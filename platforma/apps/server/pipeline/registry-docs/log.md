<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# environments/pipeline/wydania/log

## Cel
Dzienniki rejestru wydań: zdarzenia `platform.*` i operacje potoku.

## Kto korzysta
`nexus-pipeline` (zapis), agenci budowy Nexus 2.0 i panel operatora (odczyt przez konto właściciela serwera), właściciel serwera.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki” | tak |
| `events.jsonl` | zdarzenia `platform.release.accepted` i `platform.release.rejected`, tylko dopisywanie (`chattr +a`), `nexus-pipeline` 0640 | krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki”, wpisy: `nexus-releases accept` | tak |
| `operations.jsonl` | dziennik operacji potoku | `nexus-releases` (krok „Artefakt i rejestr”) | nie (powstaje przy pierwszej operacji potoku) |

## Sprzątanie
Plików nie czyści żaden proces. Zmiana atrybutu `a` wymaga roota.

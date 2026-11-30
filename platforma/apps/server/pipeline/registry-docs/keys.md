<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# environments/pipeline/wydania/keys

## Cel
Klucze publiczne podpisu wydań (`release-signing.pub`), czytelne dla każdego konta, które weryfikuje wersję przed przełączeniem. Klucz prywatny leży poza projektem, w `/etc/danaco/secrets/danaco-nexus-2.0/pipeline/secrets/`.

## Kto korzysta
`nexus-releases` (weryfikacja `cosign verify-blob`), `nexus-platform` (`services switch`), właściciel serwera.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki” | tak |
| `release-signing.pub` | klucz publiczny podpisu rejestru, 0644: kopia `/etc/danaco/secrets/danaco-nexus-2.0/pipeline/release-signing.pub` | instalacja narzędzia potoku (`pipeline/tool_install.py`, krok „Artefakt i rejestr”) | nie (powstaje przy instalacji narzędzia potoku) |

## Sprzątanie
Plików nie czyści żaden proces; rotacja kluczy według zasad potoku.

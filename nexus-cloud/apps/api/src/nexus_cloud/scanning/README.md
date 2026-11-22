<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus_cloud/scanning

## Cel
Klient demona ClamAV używany przez kontrolę gotowości; skan strumieni (`zINSTREAM`) i rejestr incydentów.

## Kto korzysta
Kontrola gotowości (`readiness/`), trasy usługowe i zapisu plików.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `clamd.py` | `ping` demona przez gniazdo uniksowe | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik dopisuje się do wykazu.

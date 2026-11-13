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

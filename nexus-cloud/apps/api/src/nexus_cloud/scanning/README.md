# nexus_cloud/scanning

## Cel
Klient demona ClamAV używany przez kontrolę gotowości; skan strumieni (`zINSTREAM`) i rejestr incydentów dopisują kolejne kroki planu.

## Kto korzysta
Kontrola gotowości (`readiness/`), trasy usługowe i zapisu plików.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `clamd.py` | `ping` demona przez gniazdo uniksowe | krok „Szkielet usługi” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik dopisuje się do wykazu.

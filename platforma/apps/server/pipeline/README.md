# nexus-platform/apps/server/pipeline

## Cel
Konta, grupy, uprawnienia `sudo` i reguły sieci potoku wydań, runnerów i rejestru pakietów (`architektura-platforma.md` część E rozdz. 5.8, krok `platforma.E29`).

## Kto korzysta
`python -m server.install potok` (właściciel serwera, root), kroki `platforma.E30`–`E33`, `E35`, `W05`, `W07`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E29` | tak |
| `__init__.py` | oznaczenie pakietu | krok `platforma.E29` | tak |
| `pipeline-accounts.json` | sześć kont (UID 1400–1405), grupy `nexus-intake`, `nexus-releases-read`, członkostwa, katalogi domowe pod `/danaco-projects/nexus-home/`, znacznik runnera | krok `platforma.E29` | tak |
| `pipeline_accounts.py` | wczytanie opisu, kontrola kolizji z rejestrem składników i obecnym systemem, plan kont | krok `platforma.E29` | tak |
| `sudoers.py` | render, sprawdzenie `visudo -cf` i zapis `/etc/sudoers.d/danaco-nexus-pipeline` (0440) | krok `platforma.E29` | tak |
| `network.py` | render `/etc/nftables.d/danaco-nexus-runners.nft` (tabela `inet danaco_nexus_runners`) i jednostki `danaco-nexus-runners-nft.service` | krok `platforma.E29` | tak |
| `command.py` | podpolecenie `potok` instalatora | krok `platforma.E29` | tak |

## Polecenia
- `python -m server.install potok` wypisuje polecenia kont i nic nie zmienia.
- `python -m server.install potok --wykonaj` (root) zakłada grupy i konta, zapisuje sudoers po kontroli `visudo`, zapisuje tabelę nftables i jednostkę, włącza ją i ładuje.

## Sieć
Tabela jest własna i wczytywana bez `flush ruleset`, więc reguły ufw i innych tabel zostają. Usługa `nftables.service` pozostaje wyłączona.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

# nexus-platform/serwer/potok

## Cel
Konta, grupy, uprawnienia `sudo` i reguły sieci potoku wydań, runnerów i rejestru pakietów (`architektura-platforma.md` część E rozdz. 5.8, krok `platforma.E29`).

## Kto korzysta
`python -m serwer.instaluj potok` (właściciel serwera, root), kroki `platforma.E30`–`E33`, `E35`, `W05`, `W07`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E29` | tak |
| `__init__.py` | oznaczenie pakietu | krok `platforma.E29` | tak |
| `konta-potoku.json` | sześć kont (UID 1400–1405), grupy `nexus-przyjecia`, `nexus-rejestr-odczyt`, członkostwa, katalogi domowe, znacznik runnera | krok `platforma.E29` | tak |
| `konta_potoku.py` | wczytanie opisu, kontrola kolizji z rejestrem składników i obecnym systemem, plan kont | krok `platforma.E29` | tak |
| `sudoers.py` | render, sprawdzenie `visudo -cf` i zapis `/etc/sudoers.d/danaco-nexus-potok` (0440) | krok `platforma.E29` | tak |
| `siec.py` | render `/etc/nftables.d/danaco-nexus-runnery.nft` (tabela `inet danaco_nexus_runnery`) i jednostki `danaco-nexus-runnery-nft.service` | krok `platforma.E29` | tak |
| `polecenie.py` | podpolecenie `potok` instalatora | krok `platforma.E29` | tak |

## Polecenia
- `python -m serwer.instaluj potok` wypisuje polecenia kont i nic nie zmienia.
- `python -m serwer.instaluj potok --wykonaj` (root) zakłada grupy i konta, zapisuje sudoers po kontroli `visudo`, zapisuje tabelę nftables i jednostkę, włącza ją i ładuje.

## Sieć
Tabela jest własna i wczytywana bez `flush ruleset`, więc reguły ufw i innych tabel zostają. Usługa `nftables.service` pozostaje wyłączona.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

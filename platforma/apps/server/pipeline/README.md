# platforma/apps/server/pipeline

## Cel
Konta, grupy, uprawnienia `sudo` i reguły sieci potoku wydań, kont kontroli jakości (runnerów) i rejestru pakietów (`architektura-platforma.md` część E rozdz. 5.8, kroki `platforma.E29` i `platforma.E30`) oraz katalogi rejestru wydań, skrzynka przyjęć i jednostki jej obsługi.

## Kto korzysta
`python -m server.install potok` i `registry` (właściciel serwera, root), kroki `platforma.E31`–`E33`, `E35`, `W05`, `W07`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E29` | tak |
| `__init__.py` | oznaczenie pakietu | krok `platforma.E29` | tak |
| `pipeline-accounts.json` | sześć kont (UID 1400–1405), grupy `danaco-nexus-intake`, `nexus-releases-read`, członkostwa, katalogi domowe pod `/danaco-nexus/danaco-projects/danaco-nexus-2.0/`, znacznik runnera | krok `platforma.E29` | tak |
| `pipeline_accounts.py` | wczytanie opisu, kontrola kolizji z rejestrem składników i obecnym systemem, plan kont | krok `platforma.E29` | tak |
| `sudoers.py` | render, sprawdzenie `visudo -cf` i zapis `/etc/sudoers.d/danaco-nexus-pipeline` (0440) | krok `platforma.E29` | tak |
| `network.py` | render `/etc/nftables.d/danaco-nexus-runners.nft` (tabela `inet danaco_nexus_runners`) i jednostki `danaco-nexus-2-runners-nft.service` | krok `platforma.E29` | tak |
| `command.py` | podpolecenia `potok` i `registry` instalatora | krok `platforma.E29`, `platforma.E30` | tak |
| `registry_layout.py` | katalogi `environments/pipeline/wydania/{incoming,apps,ecosystem,log,keys}`, `environments/pipeline/rejestry/{npm,python}` i `environments/pipeline/locks` z właścicielami, trybami i bez ACL; dziennik `events.jsonl` z `chattr +a`; zapis opisów katalogów | krok `platforma.E30` | tak |
| `registry_units.py` | `danaco-nexus-2-releases-intake.{path,service,timer}` i `danaco-nexus-2-releases-intake-cleanup.{service,timer}` | krok `platforma.E30` | tak |
| `seal.py` | nakładka `danaco-nexus-releases-seal` (root przez sudo): `--prepare <składnik>`, `<składnik> <wersja>`, `--ecosystem <wersja>`; dowiązania twarde do poprzedniej wersji, właściciel `root`, odebrany zapis, `rename(2)`; plik samodzielny kopiowany do `/usr/local/sbin` | krok `platforma.W07` | tak |
| `tool_install.py` | środowisko `environments/pipeline/tool/venv` z koła `../wydania`, wywołanie `/usr/local/bin/nexus-releases`, kopia nakładki i klucz publiczny w `environments/pipeline/wydania/keys/` | krok `platforma.W07` | tak |
| `registry-docs/` | treści `README.md` katalogów `incoming`, `log` i `keys` | krok `platforma.E30` | tak |

## Polecenia
- `python -m server.install potok` wypisuje polecenia kont i nic nie zmienia.
- `python -m server.install potok --wykonaj` (root) zakłada grupy i konta, zapisuje sudoers po kontroli `visudo`, zapisuje tabelę nftables i jednostkę, włącza ją i ładuje.

- `python -m server.install registry` wypisuje katalogi z prawami i jednostki, nic nie zmienia.
- `python -m server.install tool` wypisuje, co zostanie zainstalowane; `tool --wykonaj` (root) buduje koło `nexus-releases`, zakłada środowisko `environments/pipeline/tool/venv`, zapisuje `/usr/local/bin/nexus-releases` i `/usr/local/sbin/danaco-nexus-releases-seal` oraz kopiuje klucz publiczny podpisu do `environments/pipeline/wydania/keys/`.
- `python -m server.install registry --wykonaj` (root; wymaga wcześniejszego `potok --wykonaj`) zakłada katalogi pod `/danaco-nexus/danaco-projects/danaco-nexus-2.0`, zapisuje opisy katalogów, zakłada dziennik zdarzeń z `chattr +a`, zapisuje jednostki i włącza ścieżkę oraz oba timery.

## Skrzynka przyjęć
`nexus-releases artifact build` zapisuje przesyłkę aplikacji w `environments/pipeline/wydania/incoming/work/nexus-<aplikacja>--<wersja>/` i przenosi ją `rename(2)` do `incoming/ready/`. Niepusty `ready/` uruchamia usługę przyjęcia jako `nexus-pipeline`; pusta skrzynka pomija uruchomienie. Polecenie `nexus-releases accept --all` i nakładkę utwardzającą instaluje `python -m server.install tool --wykonaj` (krok `platforma.W07`); bez zainstalowanego narzędzia usługa kończy się błędem po wpisaniu nazwy przyjęcia do dziennika systemd, a po awarii czeka 5 s, żeby jednostka ścieżki nie przekroczyła limitu uruchomień. Sprzątanie `work/` (wpisy starsze niż 6 h, przez kosz serwera) działa co godzinę.

## Sieć
Tabela jest własna i wczytywana bez `flush ruleset`, więc reguły ufw i innych tabel zostają. Usługa `nftables.service` pozostaje wyłączona.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

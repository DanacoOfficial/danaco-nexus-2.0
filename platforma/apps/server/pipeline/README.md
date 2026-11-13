# platforma/apps/server/pipeline

## Cel
Konta, grupy, uprawnienia `sudo` i reguły sieci potoku wydań, kont kontroli jakości (runnerów) i rejestru pakietów (`architektura-platforma.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Potok i runnery: konta, jednostki, rejestr, klaster testowy”, kroki „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć” i „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki”) oraz katalogi rejestru wydań, skrzynka przyjęć i jednostki jej obsługi.

## Kto korzysta
`python -m server.install potok` i `registry` (właściciel serwera, root), kroki „Jednostki runnerów jednorazowych z limitami”, „Klaster PostgreSQL testowy CI”, „Miejsca klucza podpisu i tokenów”, „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)”, „Runnery własne GitHuba” oraz „Artefakt i rejestr”.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć” | tak |
| `__init__.py` | oznaczenie pakietu | krok „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć” | tak |
| `pipeline-accounts.json` | sześć kont (UID 1400–1405), grupy `danaco-nexus-intake`, `nexus-releases-read`, członkostwa, katalogi domowe pod `/danaco-nexus/danaco-projects/danaco-nexus-2.0/`, znacznik runnera | krok „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć” | tak |
| `pipeline_accounts.py` | wczytanie opisu, kontrola kolizji z rejestrem składników i obecnym systemem, plan kont | krok „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć” | tak |
| `sudoers.py` | render, sprawdzenie `visudo -cf` i zapis `/etc/sudoers.d/danaco-nexus-pipeline` (0440) | krok „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć” | tak |
| `network.py` | render `/etc/nftables.d/danaco-nexus-runners.nft` (tabela `inet danaco_nexus_runners`) i jednostki `danaco-nexus-2-runners-nft.service` | krok „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć” | tak |
| `command.py` | podpolecenia `potok` i `registry` instalatora | kroki „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć” oraz „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki” | tak |
| `registry_layout.py` | katalogi `environments/pipeline/wydania/{incoming,apps,ecosystem,log,keys}`, `environments/pipeline/rejestry/{npm,python}` i `environments/pipeline/locks` z właścicielami, trybami i bez ACL; dziennik `events.jsonl` z `chattr +a`; zapis opisów katalogów | krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki” | tak |
| `registry_units.py` | `danaco-nexus-2-releases-intake.{path,service,timer}` i `danaco-nexus-2-releases-intake-cleanup.{service,timer}` | krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki” | tak |
| `seal.py` | nakładka `danaco-nexus-releases-seal` (root przez sudo): `--prepare <składnik>`, `<składnik> <wersja>`, `--ecosystem <wersja>`; dowiązania twarde do poprzedniej wersji, właściciel `root`, odebrany zapis, `rename(2)`; plik samodzielny kopiowany do `/usr/local/sbin` | krok „Artefakt i rejestr” | tak |
| `tool_install.py` | środowisko `environments/pipeline/tool/venv` z koła `../wydania`, wywołanie `/usr/local/bin/nexus-releases`, kopia nakładki i klucz publiczny w `environments/pipeline/wydania/keys/` | krok „Artefakt i rejestr” | tak |
| `registry-docs/` | treści `README.md` katalogów `incoming`, `log` i `keys` | krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki” | tak |

## Polecenia
- `python -m server.install potok` wypisuje polecenia kont i nic nie zmienia.
- `python -m server.install potok --wykonaj` (root) zakłada grupy i konta, zapisuje sudoers po kontroli `visudo`, zapisuje tabelę nftables i jednostkę, włącza ją i ładuje.

- `python -m server.install registry` wypisuje katalogi z prawami i jednostki, nic nie zmienia.
- `python -m server.install tool` wypisuje, co zostanie zainstalowane; `tool --wykonaj` (root) buduje koło `nexus-releases`, zakłada środowisko `environments/pipeline/tool/venv`, zapisuje `/usr/local/bin/nexus-releases` i `/usr/local/sbin/danaco-nexus-releases-seal` oraz kopiuje klucz publiczny podpisu do `environments/pipeline/wydania/keys/`.
- `python -m server.install registry --wykonaj` (root; wymaga wcześniejszego `potok --wykonaj`) zakłada katalogi pod `/danaco-nexus/danaco-projects/danaco-nexus-2.0`, zapisuje opisy katalogów, zakłada dziennik zdarzeń z `chattr +a`, zapisuje jednostki i włącza ścieżkę oraz oba timery.

## Skrzynka przyjęć
`nexus-releases artifact build` zapisuje przesyłkę aplikacji w `environments/pipeline/wydania/incoming/work/nexus-<aplikacja>--<wersja>/` i przenosi ją `rename(2)` do `incoming/ready/`. Niepusty `ready/` uruchamia usługę przyjęcia jako `nexus-pipeline`; pusta skrzynka pomija uruchomienie. Polecenie `nexus-releases accept --all` i nakładkę utwardzającą instaluje `python -m server.install tool --wykonaj` (krok „Artefakt i rejestr”); bez zainstalowanego narzędzia usługa kończy się błędem po wpisaniu nazwy przyjęcia do dziennika systemd, a po awarii czeka 5 s, żeby jednostka ścieżki nie przekroczyła limitu uruchomień. Sprzątanie `work/` (wpisy starsze niż 6 h, przez kosz serwera) działa co godzinę.

## Sieć
Tabela jest własna i wczytywana bez `flush ruleset`, więc reguły ufw i innych tabel zostają. Usługa `nftables.service` pozostaje wyłączona.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

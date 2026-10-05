# nexus-platform/potok

## Cel
Wspólna logika potoku wydań w Pythonie 3.12 (pakiet `nexus_wydania`): atomowe dowiązania kanałów, blokada kanału na cały przebieg, niezmienne wersje z manifestem SHA-256, lista wersji i sprzątanie rejestru. Zastępuje logikę skryptów `deploy/wydania` obecnego Nexusa AI, tak by 25 repozytoriów korzystało z jednego, przetestowanego kodu.

## Kto korzysta
Potok `nexus-platform` (polecenia przedsionka, promocji i cofnięcia), panel operatora (odczyt wersji i kanałów), agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.W03` | tak |
| `nexus_wydania/dowiazania.py` | `przestaw` (symlink obok i `os.replace`), lista poprzednich 1-5 | krok `platforma.W03` | tak |
| `nexus_wydania/blokada.py` | blokada `flock` z limitem `NEXUS_PROMOCJA_CZEKAJ_S` (900 s), dziedziczona przez cofnięcie | krok `platforma.W03` | tak |
| `nexus_wydania/magazyn.py` | układ wersji, kanałów i blokad składnika albo ekosystemu | krok `platforma.W03` | tak |
| `nexus_wydania/kanaly.py` | przestawienie kanału i cofnięcie pod blokadą | krok `platforma.W03` | tak |
| `nexus_wydania/wersja.py` | manifest sum SHA-256, weryfikacja, utwardzenie, `<wersja>.tmp` na `<wersja>` | krok `platforma.W03` | tak |
| `nexus_wydania/wersje.py` | lista wersji z kanałami i danymi z manifestu | krok `platforma.W03` | tak |
| `nexus_wydania/sprzataj.py` | plan i wykonanie sprzątania przez kosz serwera | krok `platforma.W03` | tak |
| `nexus_wydania/cli.py`, `__main__.py` | `python -m nexus_wydania` | krok `platforma.W03` | tak |
| `nexus_wydania/bledy.py` | wyjątki z kodami wyjścia (1 - odmowa, 2 - błąd użycia) | krok `platforma.W03` | tak |
| `tests/` | testy pytest pakietu | krok `platforma.W03` | tak |

## Uruchamianie
- Testy i pokrycie: `pytest potok/` oraz `pytest potok/ --cov=nexus_wydania --cov-branch` (próg 90% w `pyproject.toml`).
- Polecenie: `python -m nexus_wydania --rejestr <katalog> --blokady <katalog> --skladnik <id> przestaw|cofnij|wersje|sprzataj` (zamiast `--skladnik` także `--ekosystem`; katalogi także ze zmiennych `NEXUS_REJESTR_DIR` i `NEXUS_BLOKADY_DIR`).
- Ścieżki rejestru i blokad są parametrami; pakiet nie zakłada miejsca na dysku.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

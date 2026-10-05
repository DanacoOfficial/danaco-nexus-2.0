# nexus-platform/potok

## Cel
Wspólna logika potoku wydań w Pythonie 3.12 (pakiet `nexus_releases`): atomowe dowiązania kanałów, blokada kanału na cały przebieg, niezmienne wersje z manifestem SHA-256, lista wersji, kontrola integralności i sprzątanie rejestru. Zastępuje logikę skryptów `deploy/wydania` obecnego Nexusa AI, tak by 25 repozytoriów korzystało z jednego, przetestowanego kodu.

## Kto korzysta
Potok `nexus-platform` (polecenia przedsionka, promocji i cofnięcia), panel operatora (odczyt wersji i kanałów), agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.W03` | tak |
| `nexus_releases/symlinks.py` | `przestaw` (symlink obok i `os.replace`), lista poprzednich 1-5 | krok `platforma.W03` | tak |
| `nexus_releases/lock.py` | blokada `flock` z limitem `NEXUS_PROMOTION_WAIT_S` (900 s), dziedziczona przez cofnięcie | krok `platforma.W03` | tak |
| `nexus_releases/storage.py` | układ wersji, kanałów i blokad składnika albo ekosystemu | krok `platforma.W03` | tak |
| `nexus_releases/channels.py` | przestawienie kanału i cofnięcie pod blokadą | krok `platforma.W03` | tak |
| `nexus_releases/version.py` | manifest sum SHA-256, weryfikacja, utwardzenie, `<wersja>.tmp` na `<wersja>` | krok `platforma.W03` | tak |
| `nexus_releases/versions.py` | lista wersji z kanałami i danymi z manifestu | krok `platforma.W03` | tak |
| `nexus_releases/prune.py` | plan i wykonanie sprzątania przez kosz serwera; ochrona wersji z kanałów i zamków okna cofnięcia ekosystemu | krok `platforma.W03`, `platforma.W17` | tak |
| `nexus_releases/release_integrity.py` | kontrola sum każdej wersji wskazanej kanałem (składniki i ekosystem) | krok `platforma.W17` | tak |
| `nexus_releases/cli.py`, `__main__.py` | `python -m nexus_releases` | krok `platforma.W03` | tak |
| `nexus_releases/errors.py` | wyjątki z kodami wyjścia (1 - odmowa, 2 - błąd użycia) | krok `platforma.W03` | tak |
| `nexus_releases/gate/` | bramka jakości wspólna dla repozytoriów Nexusa: silnik z profilami, raport `gate-report.json`, polecenie `nexus-releases gate` | krok `platforma.W04` | tak |
| `nexus_releases/gate/checks/` | kontrole 1 i 3-31 bramki, po jednym module na grupę kontroli | krok `platforma.W04` | tak |
| `tests/` | testy pytest pakietu | krok `platforma.W03`, `platforma.W17` | tak |
| `tests/gate/` | testy bramki, w tym repozytorium próbne z 11 celowymi błędami | krok `platforma.W04` | tak |

## Uruchamianie
- Testy i pokrycie: `pytest apps/pipeline/` oraz `pytest apps/pipeline/ --cov=nexus_releases --cov-branch` (próg 90% w `pyproject.toml`).
- Polecenie: `python -m nexus_releases --releases <katalog> --locks <katalog> --component <id> set|rollback|versions|prune|check` (zamiast `--component` także `--ecosystem`; katalogi także ze zmiennych `NEXUS_RELEASES_DIR` i `NEXUS_LOCKS_DIR`; `prune --keep-latest N --execute`; `--all check [--json]` kontroluje wszystkie składniki i ekosystem, kod 1 przy rozbieżności). Opis rejestru i kontroli: `docs/releases-registry.md`.
- Układ w katalogu wydań: `apps/<id>/versions/<wersja>/files/`, `apps/<id>/channels/{staging,internal}` i `<kanał>-previous/<n>`; ekosystem: wersje w `ecosystem/<wersja>/`, kanały `test` i `production` w `channels/`. Blokady: `<locks>/staging/<id>.lock` składnika i `<locks>/<kanał>.lock` ekosystemu. Polecenie kosza ze zmiennej `NEXUS_TRASH_RM`.
- Ścieżki wydań i blokad są parametrami (na serwerze `/danaco-projects/nexus-home/releases` i `/danaco-projects/nexus-home/pipeline/locks`); pakiet nie zakłada miejsca na dysku.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# tools/release-pipeline

## Cel
Pakiet `nexus_releases` (Python 3.12, dystrybucja `nexus-releases`, polecenie `nexus-releases`): kontrola jakości repozytoriów, składanie artefaktu i przyjęcie wersji aplikacji, rejestr wydań (wersje niezmienne z manifestem SHA-256, kanały z blokadą, kontrola integralności, sprzątanie) oraz szkielet repozytorium aplikacji (`../repository-template`). Jednostką wydania jest aplikacja; wydaje się ją z czystego, zatwierdzonego drzewa gałęzi `main`.

## Wymagania
Python 3.12 i `uv`. Do przyjęcia wydania i podpisu potrzebne są programy `cosign`, `zstd` i `syft`; testy, które ich wymagają, są pomijane, gdy programów brak.

## Szybki start
```sh
uv sync --package nexus-releases
uv run --package nexus-releases pytest tools/release-pipeline/tests
uv run --package nexus-releases nexus-releases --help
```

## Układ
| Ścieżka | Rola |
|---|---|
| `src/nexus_releases/gate/` | wspólna kontrola jakości: silnik z profilami, raport `gate-report.json`, polecenie `nexus-releases gate`; kontrole w `gate/checks/` |
| `src/nexus_releases/repository/` | szkielet repozytorium: rejestr `config/repositories.toml`, render szablonu, kontrola układu i dryfu, polecenia `repository create\|check\|size` |
| `src/nexus_releases/channels.py`, `storage.py`, `version.py`, `versions.py`, `symlinks.py`, `lock.py` | rejestr wersji i kanałów: układ, manifest sum, przestawianie dowiązań, blokada `flock` |
| `src/nexus_releases/prune.py`, `release_integrity.py` | sprzątanie wersji i kontrola integralności |
| `src/nexus_releases/artifact*.py`, `archive.py`, `submission.py` | `artifact build`: archiwum `tar` + `zstd`, SBOM, manifest, przesyłka |
| `src/nexus_releases/intake*.py`, `signing.py`, `sealing.py`, `venv.py`, `events.py` | `accept`: kontrola przesyłki, rozpakowanie, podpis, utwardzenie, dziennik zdarzeń |
| `config/` | rejestr repozytoriów i wersje narzędzi kontroli |
| `tests/` | testy pytest: rejestr, kanały, kontrola jakości, artefakt, przyjęcie, szkielet |

## Zmienne środowiska
Konfiguracja przychodzi wyłącznie ze zmiennych środowiska (wzór w `.env.example` w korzeniu repozytorium).

| Zmienna | Znaczenie |
|---|---|
| `NEXUS_RELEASES_DIR` | katalog rejestru wydań |
| `NEXUS_RELEASES_LOCKS_DIR` | katalog blokad rejestru |
| `NEXUS_RELEASES_PUBLISHED_FILE` | plik z wykazem opublikowanych wersji |
| `NEXUS_RELEASES_SOURCES_DIR` | katalog z drzewami źródłowymi aplikacji |
| `NEXUS_RELEASES_SIGNING_KEY` | klucz podpisu wydań (ścieżka) |
| `NEXUS_RELEASES_SIGNING_PASSWORD` | hasło klucza podpisu (wartość z magazynu sekretów środowiska) |
| `NEXUS_RELEASES_PUBLIC_KEY` | klucz publiczny do weryfikacji podpisu; domyślnie `<rejestr>/keys/release-signing.pub` |
| `NEXUS_RELEASES_SEAL_COMMAND` | program utwardzający przyjęte wersje |
| `NEXUS_RELEASES_REMOVE_COMMAND` | polecenie usuwania (kosz) przy sprzątaniu |
| `NEXUS_RELEASES_WAIT_S` | limit oczekiwania na blokadę w sekundach (domyślnie 900) |
| `NEXUS_RELEASES_NPM_REGISTRY` | adres rejestru pakietów npm |
| `NEXUS_RELEASES_PYTHON_INDEX` | adres indeksu pakietów Pythona |
| `NEXUS_RELEASES_TEST_TIMEOUT_S` | limit czasu testów w kontroli jakości |
| `NEXUS_RELEASES_FREE_LIST` | lista aplikacji bez zależności od AI |
| `NEXUS_RELEASES_TOOL_VERSIONS` | plik z wersjami narzędzi kontroli |
| `NEXUS_RELEASES_TEMPLATE_DIR` | katalog szablonu repozytorium (domyślnie `tools/repository-template/files`) |
| `NEXUS_RELEASES_PIPELINE_ACCOUNT` | konto potoku, któremu nakładka `seal` przekazuje własność wersji |
| `NEXUS_RELEASES_LANGUAGETOOL_URL` | adres usługi LanguageTool dla kontroli języka |
| `NEXUS_RELEASES_SEMGREP_CONFIGS` | lista reguł semgrep (po przecinku) |
| `NEXUS_RELEASES_REPOSITORIES` | plik rejestru repozytoriów |

## Polecenia
- Rejestr: `nexus-releases --releases <katalog> --locks <katalog> --component <id> set|rollback|versions|prune|check`; `--all check [--json]` kontroluje wszystkie aplikacje.
- Artefakt: `nexus-releases artifact build --report <gate-report.json> [--directory <kod>] [--incoming <skrzynka>] [--published <wykaz>]` składa przesyłkę z czystego, zatwierdzonego drzewa; raport musi pochodzić z `nexus-releases gate --event push` i być zielony.
- Przyjęcie: `nexus-releases accept --all` sprawdza przesyłki w skrzynce, rozpakowuje je, weryfikuje sumy i podpis oraz utwardza wersję.
- Kontrola jakości: `nexus-releases gate --event pr|push`.
- Pokrycie testów: `pytest --cov=nexus_releases --cov-branch`.

## Wersja
Wersja nadawana przez potok to `RRRRMMDD-GGMMSS-<commit 8>` z czasu budowy w UTC; archiwum jest deterministyczne.

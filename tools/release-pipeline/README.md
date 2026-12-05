<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tools/release-pipeline/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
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
| `DANACO_NEXUS_2_RELEASES_DIR` | katalog rejestru wydań |
| `DANACO_NEXUS_2_RELEASES_LOCKS_DIR` | katalog blokad rejestru |
| `DANACO_NEXUS_2_RELEASES_PUBLISHED_FILE` | plik z wykazem opublikowanych wersji |
| `DANACO_NEXUS_2_RELEASES_SOURCES_DIR` | katalog z drzewami źródłowymi aplikacji |
| `DANACO_NEXUS_2_RELEASES_SIGNING_KEY` | klucz podpisu wydań (ścieżka) |
| `DANACO_NEXUS_2_RELEASES_SIGNING_PASSWORD_FILE` | hasło klucza podpisu (wartość z magazynu sekretów środowiska) |
| `DANACO_NEXUS_2_RELEASES_PUBLIC_KEY` | klucz publiczny do weryfikacji podpisu; domyślnie `<rejestr>/keys/release-signing.pub` |
| `DANACO_NEXUS_2_RELEASES_SEAL_COMMAND` | program utwardzający przyjęte wersje |
| `DANACO_NEXUS_2_RELEASES_REMOVE_COMMAND` | polecenie usuwania (kosz) przy sprzątaniu |
| `DANACO_NEXUS_2_RELEASES_WAIT_S` | limit oczekiwania na blokadę w sekundach (domyślnie 900) |
| `DANACO_NEXUS_2_RELEASES_NPM_REGISTRY` | adres rejestru pakietów npm |
| `DANACO_NEXUS_2_RELEASES_PYTHON_INDEX` | adres indeksu pakietów Pythona |
| `DANACO_NEXUS_2_RELEASES_TEST_TIMEOUT_S` | limit czasu testów w kontroli jakości |
| `DANACO_NEXUS_2_RELEASES_FREE_LIST` | lista aplikacji bez zależności od AI |
| `DANACO_NEXUS_2_RELEASES_TOOL_VERSIONS` | plik z wersjami narzędzi kontroli |
| `DANACO_NEXUS_2_RELEASES_TEMPLATE_DIR` | katalog szablonu repozytorium (domyślnie `tools/repository-template/files`) |
| `DANACO_NEXUS_2_RELEASES_PIPELINE_ACCOUNT` | konto potoku, któremu nakładka `seal` przekazuje własność wersji |
| `DANACO_NEXUS_2_RELEASES_LANGUAGETOOL_URL` | adres usługi LanguageTool dla kontroli języka |
| `DANACO_NEXUS_2_RELEASES_SEMGREP_CONFIGS` | lista reguł semgrep (po przecinku) |
| `DANACO_NEXUS_2_RELEASES_REPOSITORIES` | plik rejestru repozytoriów |

## Polecenia
- Rejestr: `nexus-releases --releases <katalog> --locks <katalog> --component <id> set|rollback|versions|prune|check`; `--all check [--json]` kontroluje wszystkie aplikacje.
- Artefakt: `nexus-releases artifact build --report <gate-report.json> [--directory <kod>] [--incoming <skrzynka>] [--published <wykaz>]` składa przesyłkę z czystego, zatwierdzonego drzewa; raport musi pochodzić z `nexus-releases gate --event push` i być zielony.
- Przyjęcie: `nexus-releases accept --all` sprawdza przesyłki w skrzynce, rozpakowuje je, weryfikuje sumy i podpis oraz utwardza wersję.
- Kontrola jakości: `nexus-releases gate --event pr|push`.
- Pokrycie testów: `pytest --cov=nexus_releases --cov-branch`.

## Wersja
Wersja nadawana przez potok to `RRRRMMDD-GGMMSS-<commit 8>` z czasu budowy w UTC; archiwum jest deterministyczne.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

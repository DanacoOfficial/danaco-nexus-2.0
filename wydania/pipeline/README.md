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
| `nexus_releases/gate/checks/` | kontrole 1-31 bramki, po jednym module na grupę kontroli | krok `platforma.W04` | tak |
| `nexus_releases/repository/` | szkielet repozytorium: rejestr `config/repositories.toml` (`registry.py`), renderowanie szablonu (`template.py`), kontrola układu, deklaracji i dryfu (`check.py`), zakładanie (`create.py`), polecenie `nexus-releases repository create\|check` (`cli.py`) | krok `platforma.W06` | tak |
| `nexus_releases/gate/checks/template_files.py` | kontrola 2 bramki: `repository check` na klonie repozytorium | krok `platforma.W06` | tak |
| `nexus_releases/manifest.py` | manifest wersji `nexus-release-manifest/1` (schemat bez pól dodatkowych, walidacja, nazwa wersji) | krok `platforma.W07` | tak |
| `nexus_releases/artifact.py`, `artifact_files.py`, `artifact_manifest.py`, `artifact_packages.py` | `artifact build`: pliki składnika, blokady, `requirements.lock`, SBOM, pakiety `[[packages]]`, składanie manifestu z raportu bramki | krok `platforma.W07` | tak |
| `nexus_releases/archive.py`, `submission.py` | archiwum `tar` + `zstd`, sumy przesyłki, przeniesienie `work/` do `ready/` | krok `platforma.W07` | tak |
| `nexus_releases/intake.py`, `intake_checks.py` | `accept`: kontrole przesyłki, rozpakowanie, sumy, podpis, utwardzenie, zdarzenia | krok `platforma.W07` | tak |
| `nexus_releases/github.py`, `signing.py`, `sealing.py`, `venv.py`, `events.py` | `gh api` tokenem do odczytu, `cosign`, wywołanie nakładki utwardzającej, `.venv` z blokady, dziennik zdarzeń i operacji | krok `platforma.W07` | tak |
| `nexus_releases/release_cli.py` | wiersz poleceń `artifact build` i `accept` | krok `platforma.W07` | tak |
| `tests/` | testy pytest pakietu | krok `platforma.W03`, `platforma.W17` | tak |
| `tests/release/` | testy artefaktu i przyjęcia: repozytorium próbne z commitem, prawdziwy `cosign`, `zstd`, `syft` i nakładka utwardzająca | krok `platforma.W07` | tak |
| `tests/repository/` | testy szkieletu: rejestr, szablon, kontrola, polecenia, pierwszy PR repozytorium próbnego `trial` z pełną bramką | krok `platforma.W06` | tak |
| `tests/gate/` | testy bramki, w tym repozytorium próbne z 11 celowymi błędami | krok `platforma.W04` | tak |

## Uruchamianie
- Testy i pokrycie: `pytest apps/pipeline/` oraz `pytest apps/pipeline/ --cov=nexus_releases --cov-branch` (próg 90% w `pyproject.toml`).
- Polecenie: `python -m nexus_releases --releases <katalog> --locks <katalog> --component <id> set|rollback|versions|prune|check` (zamiast `--component` także `--ecosystem`; katalogi także ze zmiennych `NEXUS_RELEASES_DIR` i `NEXUS_LOCKS_DIR`; `prune --keep-latest N --execute`; `--all check [--json]` kontroluje wszystkie składniki i ekosystem, kod 1 przy rozbieżności). Opis rejestru i kontroli: `docs/releases-registry.md`.
- Układ w katalogu wydań: `apps/<id>/versions/<wersja>/files/`, `apps/<id>/channels/{staging,internal}` i `<kanał>-previous/<n>`; ekosystem: wersje w `ecosystem/<wersja>/`, kanały `test` i `production` w `channels/`. Blokady: `<locks>/staging/<id>.lock` składnika i `<locks>/<kanał>.lock` ekosystemu. Polecenie kosza ze zmiennej `NEXUS_TRASH_RM`.
- Ścieżki wydań i blokad są parametrami (na serwerze `/danaco-projects/danaco-nexus-2.0/materialy/potok/wydania` i `/danaco-projects/danaco-nexus-2.0/materialy/potok/locks`); pakiet nie zakłada miejsca na dysku.

## Artefakt i przyjęcie
- `nexus-releases artifact build --report <gate-report.json> [--directory <repozytorium>] [--incoming <skrzynka>] [--published <wykaz>]` z czystego, zatwierdzonego drzewa składa przesyłkę `incoming/work/<repozytorium>--<wersja>/` (`artifact.tar.zst`, `manifest.json`, `sbom.cdx.json`, `gate-report.json`, `SHA256SUMS`, przy `[[packages]]` także `packages/`) i przenosi ją `rename(2)` do `incoming/ready/`. Raport musi pochodzić z `nexus-releases gate --event push` na tym samym commicie (pole `commit` raportu), być zielony, nie być podglądem i mieć kontrole 3, 5, 16, 17, 25 i 26. Wersja to `RRRRMMDD-GGMMSS-<commit 8>` z czasu budowy w UTC. Archiwum jest deterministyczne: te same pliki i ten sam czas commita dają te same bajty.
- `nexus-releases accept --all` (albo `accept <katalog przesyłki>`) przyjmuje przesyłki jako konto `nexus-pipeline`. Odmowa z powodem (zdarzenie `platform.release.rejected`, wpis `reject`, przesyłka do kosza) następuje przy: sumie niezgodnej z `SHA256SUMS`, manifeście ze schematu spoza 1 (np. `caddy_fragment`, `smoke.ready`, `smoke.public_probes`), `preview: true`, składniku spoza rejestru repozytoriów, commicie spoza scalonego PR do `main` (`gh api repos/<repo>/commits/<commit>/pulls`), raporcie bramki niezielonym albo z innego commita, `gate.tests.full_run != true` albo `executed != collected - deselected`, zmienionym bajcie archiwum, sumie listy plików różnej od `files_manifest_sha256`, liczbie blokad w archiwum różnej od `gate.osv.lockfiles`, pakiecie z `consumes` spoza wykazu wydanych, migracji `contract` bez `rollback_floor`, wersji, która już istnieje.
- Przyjęta wersja: `releases/apps/<składnik>/versions/<wersja>/` z `files/`, `manifest.json`, `manifest.json.bundle` (`cosign sign-blob --use-signing-config=false --tlog-upload=false`), `sbom.cdx.json`, `gate-report.json`, `MANIFEST.sha256`, `SHA256SUMS`; po utwardzeniu przez `danaco-nexus-releases-seal` (właściciel `root:root`, bez prawa zapisu, dowiązania twarde do niezmienionych plików poprzedniej wersji) i zdarzeniu `platform.release.accepted` w `releases/log/events.jsonl`. Wersje Pythona dostają `files/.venv` zbudowane z `requirements.lock` (`uv pip install --require-hashes`); `.venv` nie wchodzi do `MANIFEST.sha256`, a jego zgodność z listą wymagań sprawdza `venv.check_conformance`.
- Deklaracja w `nexus-release.toml` (sekcje opcjonalne): `[build] command|include`, `[contracts.provides]` i `[contracts.requires]`, `[smoke] health|login|probes|legacy_health`, `[[migrations]] database|id|phase|file`, `rollback_floor`, `[[packages]] ecosystem|path`, `[accessibility] paths`, `[registry_files]`, `[inputs]`, `content_only`, `client_version`.
- Ścieżki serwera: wydania `/danaco-projects/danaco-nexus-2.0/materialy/potok/wydania` (albo `NEXUS_RELEASES_DIR`), blokady `/danaco-projects/danaco-nexus-2.0/materialy/potok/locks` (`NEXUS_LOCKS_DIR`), klucz podpisu i token do odczytu w `/etc/danaco/nexus-home/pipeline/secrets/` zgodnie z `apps/server/secrets_manifest.py`.
- Publikacja pakietów `[[packages]]` w rejestrach npm i Python należy do kroku `platforma.W18`; przyjęcie sprawdza tylko pliki i sumy pakietów.

## Szkielet repozytorium
- `nexus-releases repository create <id> [--directory <katalog>] [--no-remote]` renderuje `packages/repository-template/files` dla wpisu z `config/repositories.toml`, zakłada blokady `uv.lock` i `pnpm-lock.yaml`, zatwierdza pierwszy commit na `main` i wywołuje `gh repo create DanacoGroup/<repozytorium> --private --source . --push`. Id `trial` zakłada repozytorium próbne tylko lokalnie.
- `nexus-releases repository check [--directory <katalog>]` zwraca kod 1, gdy na najwyższym poziomie jest katalog spoza zał. A.13 (np. `backend/`), katalog układu nie ma `README.md`, `nexus-release.toml` różni się od rejestru albo plik zarządzany szkieletem (`.npmrc`, indeks `nexus` w `pyproject.toml`) różni się od szablonu. To samo wykonuje kontrola 2 bramki. Wersje interpretera (`.python-version`, `.nvmrc`, `requires-python`, `engines`) sprawdza kontrola 1. `nexus-platform` jest źródłem szablonu, więc dryfu plików nie sprawdza się w nim samym.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

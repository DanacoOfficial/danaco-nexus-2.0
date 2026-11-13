# wydania/pipeline

## Cel
Pakiet `nexus_releases` (Python 3.12, polecenie `nexus-releases`): kontrola jakości, artefakt i przyjęcie wersji aplikacji, rejestr wydań (wersje niezmienne z manifestem SHA-256, kanały z blokadą, kontrola integralności, sprzątanie) oraz szkielet repozytoriów wewnętrznych `kod/`. Jednostką wydania jest aplikacja (rozstrzygnięcie „Wydanie całej aplikacji”); wydaje się ją bez PR i bez GitHuba, z `main` repozytorium wewnętrznego.

## Kto korzysta
Agenci budowy Nexus 2.0 (`wydania/budowa/kontrola-kroku.sh`, `scal-krok.sh`), konta potoku na serwerze (`nexus-releases accept`), `nexus-platform services` (kanał `staging`, podpis, sumy), właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Repozytorium nexus-platform, pakiet nexus_wydania” | tak |
| `nexus_releases/symlinks.py` | `przestaw` (dowiązanie obok i `os.replace`), dowiązania względne, listy poprzednich wersji | krok „Repozytorium nexus-platform, pakiet nexus_wydania” | tak |
| `nexus_releases/lock.py` | blokada `flock` z limitem `NEXUS_PROMOTION_WAIT_S` (900 s), dziedziczona przez cofnięcie | krok „Repozytorium nexus-platform, pakiet nexus_wydania” | tak |
| `nexus_releases/storage.py` | układ wersji, kanałów i blokad aplikacji albo ekosystemu w rejestrze | krok „Repozytorium nexus-platform, pakiet nexus_wydania” | tak |
| `nexus_releases/channels.py` | przestawienie kanału i cofnięcie pod blokadą | krok „Repozytorium nexus-platform, pakiet nexus_wydania” | tak |
| `nexus_releases/version.py` | manifest sum SHA-256, weryfikacja, utwardzenie, `<wersja>.tmp` na `<wersja>` | krok „Repozytorium nexus-platform, pakiet nexus_wydania” | tak |
| `nexus_releases/versions.py` | lista wersji z kanałami i danymi z manifestu | krok „Repozytorium nexus-platform, pakiet nexus_wydania” | tak |
| `nexus_releases/prune.py` | plan i wykonanie sprzątania przez kosz serwera; ochrona wersji z kanałów i zamków ekosystemu | kroki „Repozytorium nexus-platform, pakiet nexus_wydania” oraz „Kontrola cykliczna integralności rejestru” | tak |
| `nexus_releases/release_integrity.py` | kontrola sum każdej wersji wskazanej kanałem (aplikacje i ekosystem) | krok „Kontrola cykliczna integralności rejestru” | tak |
| `nexus_releases/cli.py`, `__main__.py` | `python -m nexus_releases` i `nexus-releases` | krok „Repozytorium nexus-platform, pakiet nexus_wydania” | tak |
| `nexus_releases/errors.py` | wyjątki z kodami wyjścia (1 - odmowa, 2 - błąd użycia) | krok „Repozytorium nexus-platform, pakiet nexus_wydania” | tak |
| `nexus_releases/application.py` | aplikacja jako jednostka wydania: deklaracja z korzenia `kod/` i części z pola `parts` | rozstrzygnięcie „Wydanie całej aplikacji” | tak |
| `nexus_releases/gate/` | wspólna kontrola jakości repozytoriów Nexusa: silnik z profilami, raport `gate-report.json`, polecenie `nexus-releases gate` | krok „Wspólna kontrola jakości” | tak |
| `nexus_releases/gate/checks/` | kontrole jakości zarejestrowane w `gate/registry.py` (bez wycofanej kontroli przepływów GitHub Actions), po jednym module na grupę kontroli | krok „Wspólna kontrola jakości” | tak |
| `nexus_releases/repository/` | szkielet repozytorium: rejestr `../config/repositories.toml` (`registry.py`), render szablonu (`template.py`), kontrola układu, deklaracji i dryfu (`check.py`), dogrywanie plików (`scaffold.py`), zakładanie (`create.py`), rozmiar kodu (`size.py`), polecenia `repository create\|check\|size` (`cli.py`) | krok „Szkielet repozytorium” | tak |
| `nexus_releases/manifest.py` | manifest wersji `nexus-release-manifest/1` (schemat bez pól dodatkowych, walidacja, nazwa wersji) | krok „Artefakt i rejestr” | tak |
| `nexus_releases/artifact.py`, `artifact_files.py`, `artifact_manifest.py`, `artifact_packages.py` | `artifact build`: pliki aplikacji, blokady, `requirements.lock`, SBOM, pakiety `[[packages]]`, manifest z raportów kontroli jakości | krok „Artefakt i rejestr” | tak |
| `nexus_releases/archive.py`, `submission.py` | archiwum `tar` + `zstd`, sumy przesyłki, przeniesienie `work/` do `ready/` | krok „Artefakt i rejestr” | tak |
| `nexus_releases/intake.py`, `intake_checks.py` | `accept`: kontrole przesyłki, rozpakowanie, sumy, podpis, utwardzenie, zdarzenia | krok „Artefakt i rejestr” | tak |
| `nexus_releases/signing.py`, `sealing.py`, `venv.py`, `events.py` | `cosign`, wywołanie nakładki utwardzającej, `.venv` z blokady, dziennik zdarzeń i operacji | krok „Artefakt i rejestr” | tak |
| `nexus_releases/release_cli.py` | wiersz poleceń `artifact build` i `accept` | krok „Artefakt i rejestr” | tak |
| `tests/` | testy pytest pakietu (rejestr, kanały, sprzątanie, integralność) | kroki „Repozytorium nexus-platform, pakiet nexus_wydania” oraz „Kontrola cykliczna integralności rejestru” | tak |
| `tests/gate/` | testy kontroli jakości, w tym repozytorium próbne z 11 celowymi błędami | krok „Wspólna kontrola jakości” | tak |
| `tests/release/` | testy aplikacji, artefaktu i przyjęcia: repozytorium próbne, prawdziwy `cosign`, `zstd`, `syft` i nakładka utwardzająca | krok „Artefakt i rejestr” | tak |
| `tests/repository/` | testy szkieletu: rejestr, szablon, kontrola, dogrywanie, polecenia, pierwsza zmiana repozytorium próbnego `trial` z pełną kontrolą jakości | krok „Szkielet repozytorium” | tak |

## Uruchamianie
- Testy: `pytest` w `../../platforma` (obejmuje `../wydania/pipeline/tests`); pokrycie: `pytest --cov=nexus_releases --cov-branch`.
- Rejestr: `python -m nexus_releases --releases <katalog> --locks <katalog> --component <id> set|rollback|versions|prune|check` (zamiast `--component` także `--ecosystem`; katalogi także ze zmiennych `NEXUS_RELEASES_DIR` i `NEXUS_LOCKS_DIR`; `--all check [--json]` kontroluje wszystkie aplikacje i ekosystem). Na serwerze: `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania` i `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/locks`; polecenie kosza ze zmiennej `NEXUS_TRASH_RM`. Opis rejestru: `../../platforma/docs/releases-registry.md`.

## Artefakt i przyjęcie
- `nexus-releases artifact build --report <gate-report.json> [--directory <kod>] [--incoming <skrzynka>] [--published <wykaz>]` z czystego, zatwierdzonego drzewa aplikacji składa przesyłkę `incoming/work/nexus-<aplikacja>--<wersja>/` (`artifact.tar.zst`, `manifest.json`, `sbom.cdx.json`, `gate-report.json`, `SHA256SUMS`, przy `[[packages]]` także `packages/`) i przenosi ją `rename(2)` do `incoming/ready/`. Aplikacja z polem `parts` wymaga zielonej kontroli jakości każdej części na tym samym commicie; części trafiają do podkatalogów artefaktu. Raport musi pochodzić z `nexus-releases gate --event push`, być zielony, nie być podglądem i mieć kontrole „Sekrety w historii”, „Podatności zależności”, „Testy”, „Liczba testów”, „Skan artefaktu” i „SBOM”. Wersja to `RRRRMMDD-GGMMSS-<commit 8>` z czasu budowy w UTC; archiwum jest deterministyczne.
- `nexus-releases accept --all` (albo `accept <katalog przesyłki>`) przyjmuje przesyłki jako konto `danaco-nexus-pipeline`. Odmowa z powodem (zdarzenie `platform.release.rejected`, przesyłka do kosza) następuje m.in. przy: sumie niezgodnej z `SHA256SUMS`, manifeście spoza schematu 1, `preview: true`, wpisie spoza rejestru repozytoriów albo niewydawalnym, gałęzi innej niż `main`, polu `pull_request` innym niż puste, commicie spoza `main` w `<element>/kod`, raporcie kontroli jakości niezielonym albo z innego commita, niepełnym przebiegu testów, zmienionym bajcie archiwum, liczbie blokad różnej od `gate.osv.lockfiles`, pakiecie z `consumes` spoza wykazu wydanych, migracji `contract` bez `rollback_floor`, wersji, która już istnieje.
- Przyjęta wersja trafia do rejestru `environments/pipeline/wydania/apps/<aplikacja>/versions/<wersja>/` (`files/`, `manifest.json`, `manifest.json.bundle`, `sbom.cdx.json`, `gate-report.json`, `MANIFEST.sha256`, `SHA256SUMS`), po utwardzeniu przez `danaco-nexus-releases-seal` i zdarzeniu `platform.release.accepted` w `log/events.jsonl`. Wersje Pythona dostają `files/.venv` z `requirements.lock` (`uv pip install --require-hashes`); `.venv` nie wchodzi do `MANIFEST.sha256`.
- Deklaracja `kod/nexus-release.toml` (sekcje opcjonalne): `parts`, `[build] command|include`, `[contracts.provides]` i `[contracts.requires]`, `[smoke] health|login|probes|legacy_health`, `[[migrations]] database|id|phase|file`, `rollback_floor`, `[[packages]] ecosystem|path`, `[accessibility] paths`, `[registry_files]`, `[inputs]`, `content_only`, `client_version`.
- Klucz podpisu w `/etc/danaco/secrets/danaco-nexus-2.0/pipeline/secrets/` (manifest: `../../platforma/apps/server/secrets_manifest.py`).

## Szkielet repozytorium
- `nexus-releases repository create <id> [--directory <katalog>]` renderuje `../repository-template/files` dla wpisu z `../config/repositories.toml` w nowym albo istniejącym katalogu (np. `kod/` z samym README): dopisuje brakujące pliki szablonu, nie nadpisuje plików już obecnych, zakłada brakujące blokady `uv.lock` i `pnpm-lock.yaml`, w razie potrzeby `git init -b main` i zatwierdza tylko dopisane pliki jednym commitem. Repozytorium zostaje lokalne, bez zdalnego (rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”). Id `trial` zakłada repozytorium próbne.
- `nexus-releases repository check [--directory <katalog>] [--fix]` zwraca kod 1, gdy na najwyższym poziomie jest katalog spoza załącznika „Układ repozytorium i struktura kodu (model Vercel / Turborepo)” (np. `backend/`, `.github/`), katalog układu nie ma `README.md`, `nexus-release.toml` różni się od rejestru albo plik zarządzany szkieletem różni się od szablonu; `--fix` dogrywa pliki szkieletu. To samo wykonuje kontrola jakości „Pliki szablonu”. Platforma (`id = "platform"`) jest źródłem szablonu, więc dryfu plików nie sprawdza się w niej samej.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

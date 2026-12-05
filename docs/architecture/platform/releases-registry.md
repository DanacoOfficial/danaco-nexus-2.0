<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/platform/releases-registry.md -->
<!-- Responsibility:   Documents releases-registry.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Rejestr wydań

## Cel
Opis rejestru wydań aplikacji Nexus 2.0 (rozstrzygnięcie „Wydanie całej aplikacji”): katalog rejestru `<ścieżka środowiska>` (poza git), katalogi wersji i środowisk w elementach aplikacji, niezmienność wersji, kontrola integralności i sprzątanie. Kod: pakiet `nexus_releases` w `../../wydania/pipeline/` i polecenie `nexus-platform services` w `../apps/services/`.

## Kto korzysta
Potok wydań (przyjęcie, przedsionek, produkcja, cofnięcie), kontrola cykliczna, właściciel serwera.

## Jednostka wydania
Wydaje się całą aplikację, czyli element z jednym repozytorium wewnętrznym `kod/`: 16 aplikacji (`home`, `ai`, `mail`, `one`, `chat`, `cloud`, `calendar`, `contacts`, `photos`, `search`, `password`, `wallet`, `desktop`, `mobile`, `design`, `brand`), każda z jedną wersją `RRRRMMDD-GGMMSS-<skrót commita>`. Części aplikacji (na przykład `identity`, `billing`, `website` w `nexus-home`) mają wpisy w `../../wydania/config/repositories.toml` tylko dla kontroli jakości; wydawalny jest wpis o identyfikatorze aplikacji. Platforma nie jest aplikacją i nie przechodzi przez rejestr.

## Układ
| Ścieżka | Zawartość |
|---|---|
| `environments/pipeline/wydania/incoming/{work,ready}/` | skrzynka przyjęć przesyłek `nexus-<aplikacja>--<wersja>/` |
| `environments/pipeline/wydania/apps/<aplikacja>/versions/<wersja>/` | wersja przyjęta przez `nexus-releases accept`: `files/`, `MANIFEST.sha256`, `manifest.json` z podpisem `manifest.json.bundle`, `sbom.cdx.json`, `gate-report.json`, `SHA256SUMS` |
| `environments/pipeline/wydania/apps/<aplikacja>/channels/{staging,internal}` | kanały rejestru; `<kanał>-previous/1..5` to poprzednie wersje kanału |
| `environments/pipeline/wydania/ecosystem/<wersja>/components.lock.json` | podpisany zamek ekosystemu: wersje aplikacji (nie części) |
| `environments/pipeline/wydania/log/events.jsonl` | zdarzenia `platform.release.accepted` i `platform.release.rejected` |
| `environments/pipeline/wydania/keys/release-signing.pub` | klucz publiczny podpisu wydań |
| `<element>/wersje/<wersja>/files/` | wersja aplikacji, z której działają środowiska |
| `<element>/przedsionek/aplikacja`, `<element>/produkcja/aplikacja` | dowiązanie względne `../wersje/<wersja>/files`; obok `konfiguracja/` i `dane/` (część aplikacji ma dane w `dane/<składnik>`) |
| `<element>/przywracanie/1…20` | poprzednie wersje produkcji, od najnowszej; przedsionek nie ma punktów cofnięcia |
| `<element>/przywracanie/bazowy` | pierwsza wersja produkcyjna, nie przesuwa się |

Wersja jest niezmienna: po przyjęciu należy do roota i nie ma prawa zapisu (`danaco-nexus-releases-seal`); pliki niezmienione względem poprzedniej wersji są dowiązaniami twardymi. Przestawienie środowiska zmienia jedno dowiązanie jednym `rename(2)` i restartuje usługi wszystkich składników aplikacji (`nexus-platform services switch`, opis w `../apps/services/README.md`). Środowisko `test` jest wstrzymane (rozstrzygnięcie „Wydanie całej aplikacji”, punkt o wstrzymanym środowisku `test`).

## Kontrola integralności
`python -m nexus_releases --releases <katalog> --locks <katalog> --all check [--json]` przelicza sumy każdej wersji wskazanej kanałem rejestru albo listą poprzednich (`--component <id>` zawęża kontrolę do jednej aplikacji, `--ecosystem` do ekosystemu).

| Sprawdzane | Czerwony wynik |
|---|---|
| plik z `files/` względem `MANIFEST.sha256` | zmieniony bajt, brakujący albo nadmiarowy plik |
| `MANIFEST.sha256` względem `files_manifest_sha256` z `manifest.json` | podmieniony manifest |
| wersja wskazana kanałem | brak katalogu wersji, manifestu albo `files/` |
| wersja ekosystemu wskazana kanałem | brak albo niepoprawny `components.lock.json` |

Polecenie niczego nie zapisuje, kończy się kodem 1 przy rozbieżności i wypisuje wszystkie rozbieżności. Jest przeznaczone do uruchamiania z timera co godzinę; jednostki timera nie ma jeszcze w repozytorium.

## Sprzątanie rejestru
`python -m nexus_releases --component <id> prune [--keep-latest N] [--execute]` bez `--execute` tylko pokazuje plan. Zostaje wersja:
- wskazana kanałem rejestru albo jego poprzednimi 1-5,
- przypięta w `components.lock.json` wersji ekosystemu wskazanej kanałami `test` i `production` albo ich poprzednimi 1-5,
- jedna z `N` najnowszych (domyślnie 20).

Brak `components.lock.json` w wersji ekosystemu wskazanej kanałem przerywa sprzątanie błędem integralności. Plan i usuwanie biegną pod blokadami kanałów, więc promocja nie przestawi kanału w trakcie. Usuwanie idzie przez kosz serwera (`DANACO_NEXUS_2_TRASH_RM`), utwardzone wersje przez `sudo -n`.

## Sprzątanie
Wersje usuwa wyłącznie `prune`; blokady kanałów zostają w `environments/pipeline/locks`. Plik zmienia się razem z układem rejestru w kodzie.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

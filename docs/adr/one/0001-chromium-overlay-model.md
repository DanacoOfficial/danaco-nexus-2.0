<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0001-chromium-overlay-model.md -->
<!-- Responsibility:   Documents 0001-chromium-overlay-model.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0001: Nakładka na Chromium zamiast kopii drzewa

- Status: przyjęta
- Data: 2026-09-29

## Kontekst i problem

Chromium wydaje nową wersję Stable co 4 tygodnie (Extended Stable co 8). Drzewo `src` ma ok. 40 mln linii
i ponad 400 tysięcy plików. Przeglądarka Nexus One musi nadążać za poprawkami bezpieczeństwa Chromium w ciągu
dni, nie miesięcy. Trzeba wybrać sposób przechowywania zmian Nexus względem Chromium.

## Czynniki decyzji

- czas i ryzyko przejścia na nową wersję Chromium (rebase),
- czytelność zakresu zmian Nexus (przegląd bezpieczeństwa, audyt licencji),
- rozmiar repozytorium i czas klonowania w CI,
- zgodność z narzędziami Chromium (`gclient`, GN, siso).

## Rozważone warianty

1. **Nakładka** (wzorzec `brave-core`, `ungoogled-chromium`): repozytorium zawiera kod Nexus, łatki
   `git diff` na drzewo Chromium, katalog plików nadpisujących i własne cele GN; drzewo pobierane przez `gclient`
   w wersji z `CHROMIUM_VERSION`.
2. **Pełny fork** drzewa `chromium/src` z gałęzią Nexus i scalaniem kolejnych tagów.
3. **Embedding** przez Chromium Embedded Framework / content shell — własna powłoka nad `//content`.

## Wynik decyzji

Wariant „Nakładka”. Struktura `nexus-one-browser`:

| Ścieżka | Zawartość |
|---|---|
| `CHROMIUM_VERSION` | przypięty tag Chromium |
| `patches/` | łatki `git format-patch` nakładane w kolejności z `patches/series` |
| `overrides/` | pliki kopiowane do drzewa 1:1 (na przykład zasoby brandingu `chrome/app/theme/nexus`) |
| `nexus/` | kod Nexus montowany jako `src/nexus` (własne cele GN, komponenty C++, WebUI) |
| `build/args/` | `args.gn` dla platform |
| `scripts/` | `sync.sh`, `apply-patches.sh`, `build.sh`, `package.sh` |

Łatki są minimalne: dotykają tylko punktów zaczepienia (rejestracja cel GN, fabryki WebUI, adresy usług),
a logika leży w `src/nexus`. Każda łatka ma nagłówek z uzasadnieniem.

### Konsekwencje pozytywne

- Przejście na nową wersję to zmiana `CHROMIUM_VERSION` i odświeżenie łatek, które się nie nakładają (`git apply --3way`).
- Repozytorium ma rozmiar megabajtów; przegląd zmian Nexus jest kompletny i czytelny.

### Konsekwencje negatywne

- Łatki trzeba utrzymywać przy każdej wersji; im mniej łatek, tym taniej — reguła: nowy kod w `src/nexus`, łatka tylko zaczepia.
- Budowa wymaga dwóch kroków (sync + apply) — ukryte w `scripts/build.sh`.

## Porównanie wariantów

| Kryterium | Nakładka | Pełny fork | Embedding (CEF) |
|---|---|---|---|
| Koszt aktualizacji Chromium | niski (odświeżenie łatek) | wysoki (scalanie tysięcy commitów) | średni (API CEF opóźnione o wersje) |
| Czytelność zmian Nexus | pełna | niska (zmiany rozproszone w historii) | pełna |
| Rozmiar repozytorium | MB | dziesiątki GB | MB |
| Funkcje przeglądarki (profile, sync, rozszerzenia, updater) | wszystkie z `//chrome` | wszystkie | brak — trzeba pisać od zera |
| Zgodność z Chrome Web Store | pełna | pełna | ograniczona |
| Wzorce rynkowe | Brave, ungoogled-chromium, Thorium | Edge (zasoby Microsoft) | Spotify, gry |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

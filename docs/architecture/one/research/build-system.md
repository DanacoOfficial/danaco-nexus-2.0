<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/research/build-system.md -->
<!-- Responsibility:   Documents build-system.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# System budowy

| Element | Opis | Ścieżki |
|---|---|---|
| GN | generator plików budowy; `BUILDCONFIG.gn` definiuje toolchainy i domyślne konfiguracje | `.gn`, `build/config/BUILDCONFIG.gn` |
| Siso | domyślny wykonawca budowy (zastępuje Ninja, zgodny z plikami `.ninja`); lokalnie lub zdalnie (RBE) | `build/toolchain/siso.gni`, `build/config/siso/main.star` |
| Ninja | nadal generowane `build.ninja`; `autoninja` wybiera siso albo ninja | `depot_tools/autoninja.py` |
| Toolchain | clang/lld/rust z drzewa (`third_party/llvm-build`, `third_party/rust-toolchain`), sysroot Debiana | `build/toolchain/linux/BUILD.gn`, `build/toolchain/sysroot.gni` |
| Argumenty | `declare_args()` w plikach `.gni`; `gn args --list` | na przykład `build/config/features.gni`, `third_party/widevine/cdm/widevine.gni` |
| Branding | `chrome/app/theme/chromium/BRANDING` (nazwy produktu, identyfikator pakietu macOS) | `chrome/app/theme/chromium/BRANDING` |

## Pomiary na hoście (32 rdzenie, 125 GiB RAM)

Uzupełniane po pierwszej budowie `linux_x64_dev` (czas pełnej budowy, czas budowy przyrostowej po zmianie w `src/nexus`).

## Ustalenia z pierwszej budowy

- Generator Dawn/Tint uruchamia Go z `third_party/dawn/tools/golang`; zmienna `GOROOT` hosta powoduje błąd
  „compile: version go1.26.0 does not match go tool version” — `scripts/build.sh` usuwa `GOROOT` przed budową.
- `gsutil` z depot_tools zapisuje stan w `~/.gsutil`; na hostach z katalogiem domowym tylko do odczytu trzeba ustawić
  `BOTO_CONFIG` z `[GSUtil] state_dir` wskazującym katalog zapisywalny.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

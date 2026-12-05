<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0016-license.md -->
<!-- Responsibility:   Documents 0016-license.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0016: Licencja kodu własnego — zastrzeżona (Danaco)

- Status: przyjęta
- Data: 2026-09-29

## Kontekst

Kod Nexus jest własnością Danaco. Nakładka łączy się z kodem Chromium (BSD-3-Clause i licencje składników
`third_party`), który zachowuje własne licencje.

| Kryterium | Zastrzeżona | MPL-2.0 (jak Brave) | BSD-3-Clause |
|---|---|---|---|
| Odwracalność decyzji | otwarcie kodu później możliwe | zamknięcie po publikacji niemożliwe | jak MPL |
| Zgodność z licencjami Chromium | tak (BSD pozwala) | tak | tak |
| Ochrona usług backendowych | pełna | wymaga udostępniania zmian w plikach MPL | brak |

## Wynik decyzji

Wszystkie repozytoria: licencja zastrzeżona Danaco (`LICENSE`). Artefakty wydania zawierają `THIRD_PARTY_NOTICES`
generowane z `about:credits` Chromium (`tools/licenses/licenses.py`) i z zależności npm (`pnpm licenses list`).
Otwarcie kodu wymaga osobnej decyzji właściciela.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

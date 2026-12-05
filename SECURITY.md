<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           SECURITY.md -->
<!-- Responsibility:   Documents SECURITY.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Zasady bezpieczeństwa

## Zgłaszanie podatności
Podejrzenie podatności zgłasza się e-mailem na support@danaco-group.pl z tematem zaczynającym się od
`[security] danaco-nexus-2.0`, nie w publicznym zgłoszeniu, pull requeście ani dyskusji.

Zgłoszenie zawiera, w miarę możliwości:
- składnik (`apps/`, `services/`, `packages/`) oraz wersję lub commit, którego dotyczy;
- opis problemu i jego skutków;
- kroki odtworzenia albo dowód koncepcji;
- znane sposoby ograniczenia skutków.

## Zakres
- usługi serwerowe (`services/`), bazy i migracje (`databases/`);
- aplikacje (`apps/`), w tym przeglądarka Nexus One i jej serwery synchronizacji i aktualizacji;
- kontrakty i pakiety wspólne (`contracts/`, `packages/`);
- konfiguracja ciągłej integracji tego repozytorium (`.github/`).

## Sekrety
W repozytorium nie ma sekretów. Wartości tajne przychodzą ze zmiennych środowiska opisanych w `.env.example` (bez wartości).
Hak `pre-commit`, hak `pre-push` i kontrola PR uruchamiają gitleaks; odciski zatwierdzonych fałszywych trafień
(dane testowe) leżą w `.gitleaksignore`.

## Obsługa zgłoszenia
Potwierdzenie odbioru w ciągu 3 dni roboczych. Poprawka trafia do nowego wydania; zgłaszający dostaje informację
o wydaniu z poprawką.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

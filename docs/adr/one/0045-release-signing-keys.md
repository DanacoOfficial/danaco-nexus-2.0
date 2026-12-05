<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# ADR-0045: Klucze CUP i podpisu repozytoriów pakietów generowane na danaco-nexus

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Blokady „Klucz CUP serwera aktualizacji” (klucz CUP serwera aktualizacji) i „Repozytorium apt/yum Nexus One” (klucz OpenPGP repozytorium apt/yum) czekały na klucze od
właściciela, z zaleceniem HSM/KMS.

## Decyzja (właściciel, 2026-09-30)

Klucze generuje wykonawca na danaco-nexus:

- CUP: ECDSA P-256, wersja 1, PKCS#8 w `~/.sekrety/nexus-one/cup-v1.pem` (0600); klucz publiczny (SPKI DER
  base64) w `nexus_cup_public_key` w `nexus-one-browser/nexus/build/config.gni`.
- Repozytoria apt/yum: RSA 4096 (zgodność z rpm w RHEL 8), tylko podpis, ważny 3 lata,
  UID `Nexus One Packages <pakiety@danaco-nexus.pl>`, odcisk `7C4451FFB9725FF69ED679983D712EB6999B16F0`;
  pęk kluczy w `~/.sekrety/nexus-one/gnupg` (0700), certyfikat unieważnienia w `openpgp-revocs.d`, klucz
  publiczny w `nexus-one-browser/nexus/installer/linux/nexus-one-archive-keyring.asc`.

## Konsekwencje

- Budowy oficjalne przechodzą `gn gen` z kluczem CUP; wymaganie PRD „Automatyczne aktualizacje” (kanały Stable/Beta/Dev z rollbackiem) można walidować end-to-end.
- Klucze bez sprzętowej ochrony: bezpieczeństwo zależy od konta admin na danaco-nexus i kopii zapasowej
  `~/.sekrety`. Zmiana klucza CUP wymaga nowej wersji (`nexus_cup_key_version`) i wydania przeglądarki.
- Przedłużenie klucza OpenPGP przed 2029-09-29.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0014-sync-custom-passphrase-mandatory.md -->
<!-- Responsibility:   Documents 0014-sync-custom-passphrase-mandatory.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0014: Obowiązkowe szyfrowanie end-to-end danych wrażliwych w synchronizacji

- Status: przyjęta
- Data: 2026-09-29

## Kontekst i problem

Chromium domyślnie szyfruje dane synchronizacji kluczem Nigori typu Keystore — klucz zna serwer
(`keystore_encryption_key` w odpowiedzi `GetKeystoreKeys`). Wymaganie: serwer nie zna treści haseł i danych wrażliwych.

## Wynik decyzji

- Hasła, dane autouzupełniania i metody płatności, klucze passkeys (`WEBAUTHN_CREDENTIAL`) wymagają trybu
  `CUSTOM_PASSPHRASE` (klucz z frazy użytkownika, `scrypt`, sól losowa w Nigori) — klucz nie opuszcza urządzenia.
- Serwer odrzuca `commit` elementu tych typów bez pola `encrypted` oraz nigdy nie wydaje kluczy Keystore dla kont
  z włączonym E2E (flaga konta `sync_e2e_required`, domyślnie `true`).
- Utrata frazy = utrata danych zaszyfrowanych; reset synchronizacji (`ClearServerData`) usuwa dane i pozwala ustawić nową frazę.
  Interfejs przeglądarki prowadzi przez utworzenie frazy przy pierwszym włączeniu synchronizacji.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

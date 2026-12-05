<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# contracts/fixtures/shell-context

## Cel
Pliki wzorcowe dla schematu `shell-context.schema.json` (`ShellContext` v1, dokument „System projektowy i nawigacja między aplikacjami”, rozdział „Schemat `ShellContext` v1 (jedyny)”). Każdy plik z `valid/` musi przejść walidację schematem, każdy plik z `invalid/` musi zostać odrzucony. Odpowiedzi atrapy BFF galerii `@nexus/design-shell` i test kontraktowy BFF aplikacji biorą kontekst z `valid/`.

## Kto korzysta
Test `tests/contract/test_shell_context.py`, galeria i testy powłoki `nexus-design`, testy tras `shell/context` aplikacji.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `valid/free.json` | konto Free z potwierdzonym adresem | danaco-official | tak |
| `valid/trial.json` | konto próbne (`tier=free`, bez licznika powiadomień, Nexus Mail zablokowany) | danaco-official | tak |
| `valid/unverified.json` | konto z niepotwierdzonym adresem (`email_verified=false`) | danaco-official | tak |
| `valid/personal-premium.json` | konto indywidualne z planem Premium, usługi `agent` i `ai`, rozszerzenie punktu `mail.thread.summarize`, awatar | danaco-official | tak |
| `valid/business-member.json` | członek organizacji Business (`org_id`, `paid_state=grace`, motyw ciemny) | danaco-official | tak |
| `valid/degraded-billing.json` | `degraded: ["billing"]` (rozliczenia niedostępne, powłoka bez odznaki planu) | danaco-official | tak |
| `invalid/*.json` | konteksty odrzucane; nazwa pliku opisuje wadę (pole `sub`, `org`, `picture`, `limits`, `plan=premium` z `active=false`, adres inny niż `https:`, wylogowanie poza pochodzeniem aplikacji, rozszerzenia bez usług, brak `degraded` i tak dalej) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git. Nowa reguła schematu dostaje co najmniej jeden plik w `valid/` albo `invalid/`.

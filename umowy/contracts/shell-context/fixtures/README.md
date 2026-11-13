# umowy/contracts/shell-context/fixtures

## Cel
Pliki wzorcowe dla schematu `shell-context.schema.json` (`ShellContext` v1, dokument „System projektowy i nawigacja między aplikacjami”, rozdział „Schemat `ShellContext` v1 (jedyny)”). Każdy plik z `valid/` musi przejść walidację schematem, każdy plik z `invalid/` musi zostać odrzucony. Odpowiedzi atrapy BFF galerii `@nexus/design-shell` i test kontraktowy BFF aplikacji biorą kontekst z `valid/`.

## Kto korzysta
Test `umowy/tests/test_shell_context.py`, galeria i testy powłoki `nexus-design`, testy tras `shell/context` aplikacji.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok schematu kontekstu powłoki w planie systemu projektowego | tak |
| `valid/free.json` | konto Free z potwierdzonym adresem | krok schematu kontekstu powłoki w planie systemu projektowego | tak |
| `valid/trial.json` | konto próbne (`tier=free`, bez licznika powiadomień, Nexus Mail zablokowany) | krok schematu kontekstu powłoki w planie systemu projektowego | tak |
| `valid/unverified.json` | konto z niepotwierdzonym adresem (`email_verified=false`) | krok schematu kontekstu powłoki w planie systemu projektowego | tak |
| `valid/personal-premium.json` | konto indywidualne z planem Premium, usługi `agent` i `ai`, rozszerzenie punktu `mail.thread.summarize`, awatar | krok schematu kontekstu powłoki w planie systemu projektowego | tak |
| `valid/business-member.json` | członek organizacji Business (`org_id`, `paid_state=grace`, motyw ciemny) | krok schematu kontekstu powłoki w planie systemu projektowego | tak |
| `valid/degraded-billing.json` | `degraded: ["billing"]` (rozliczenia niedostępne, powłoka bez odznaki planu) | krok schematu kontekstu powłoki w planie systemu projektowego | tak |
| `invalid/*.json` | konteksty odrzucane; nazwa pliku opisuje wadę (pole `sub`, `org`, `picture`, `limits`, `plan=premium` z `active=false`, adres inny niż `https:`, wylogowanie poza pochodzeniem aplikacji, rozszerzenia bez usług, brak `degraded` itd.) | krok schematu kontekstu powłoki w planie systemu projektowego | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu. Nowa reguła schematu dostaje co najmniej jeden plik w `valid/` albo `invalid/`.

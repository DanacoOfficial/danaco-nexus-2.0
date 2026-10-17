# danaco-nexus-2.0 — repozytorium Nexus 2.0

Jedyne repozytorium GitHub projektu Nexus 2.0 (decyzja właściciela 06.10.2026, rozstrzygnięcie 28 w `dokumentacja/architektura-nexus.md`). Na serwerze: `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0`.

| Katalog | Zawartość |
|---|---|
| `nexus-home/`, `nexus-ai/`, … `nexus-brand/` | kod elementów z historią, przenoszony git subtree z `<element>/kod` (repozytorium wewnętrzne na serwerze) po każdym scaleniu; nie edytować tutaj |
| `platforma/` | platforma: serwer, usługi, Caddy, jednostki, kontrole, migracje (dawne `nexus-platform`) |
| `umowy/` | kontrakty API i zdarzeń oraz pakiety kontraktowe Python i TypeScript |
| `testy-e2e/` | testy przekrojowe (dawne `nexus-quality`) |
| `dokumentacja/` | architektura, plany wykonawcze, karty kroków (dawne `nexus-docs`) |
| `wydania/` | potok wydań `nexus-releases` (kontrola jakości, artefakty, rejestr), szablon repozytorium, skrypty budowy (`budowa/`) |
| `.gitignore`, `.gitleaksignore` | wyniki budowy i sekrety lokalne poza gitem; odciski gitleaks danych testowych (sprawdzone 07.10.2026) |

Testy platformy, umów i wydań: `cd platforma && uv sync --all-groups && uv run pytest` (konfiguracja obejmuje `../wydania` i `../umowy`).

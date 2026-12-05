<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# databases/migrations/ai/workspace/versions

## Cel
Rewizje Alembic schematu `workspace`, numerowane kolejno (`0001_<opis>.py`).

## Kto korzysta
Polecenie `nexus-workspace-migrate`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `0001_workspaces_members_invitations.py` | tabele `workspaces`, `members`, `invitations`, `workspace_resources` | danaco-official | tak |
| `0002_code_projects_sessions.py` | tabele `code_projects`, `code_sessions` | danaco-official | tak |
| `0003_audit_events_privacy.py` | tabele `audit_log`, `event_outbox`, `processed_events`, `privacy_requests` | danaco-official | tak |
| `0004_row_level_security_and_roles.py` | funkcje pomocnicze, polityki RLS i uprawnienia ról `nexus_workspace_app`, `nexus_workspace_maintenance` (role zakłada platforma) | danaco-official | tak |
| `NNNN_<opis>.py` | kolejne rewizje schematu | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.

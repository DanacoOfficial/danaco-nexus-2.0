# nexus-ai/migrations/workspace/versions

## Cel
Rewizje Alembic schematu `workspace`, numerowane kolejno (`0001_<opis>.py`).

## Kto korzysta
Polecenie `nexus-workspace-migrate`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Baza nexus_workspace” planu workspace | tak |
| `0001_workspaces_members_invitations.py` | tabele `workspaces`, `members`, `invitations`, `workspace_resources` | krok „Baza nexus_workspace” planu workspace | tak |
| `0002_code_projects_sessions.py` | tabele `code_projects`, `code_sessions` | krok „Baza nexus_workspace” planu workspace | tak |
| `0003_audit_events_privacy.py` | tabele `audit_log`, `event_outbox`, `processed_events`, `privacy_requests` | krok „Baza nexus_workspace” planu workspace | tak |
| `0004_row_level_security_and_roles.py` | funkcje pomocnicze, polityki RLS i uprawnienia ról `nexus_workspace_app`, `nexus_workspace_maintenance` (role zakłada platforma) | krok „Baza nexus_workspace” planu workspace | tak |
| `NNNN_<opis>.py` | kolejne rewizje schematu | kroki planu | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

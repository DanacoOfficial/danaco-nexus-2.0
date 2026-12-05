<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# databases/migrations/ai/builder/versions

## Cel
Rewizje Alembic schematu `builder`, numerowane kolejno (`0001_<opis>.py`).

## Kto korzysta
Polecenie `nexus-builder-migrate`, kontrola jakości 20.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `0001_sites_and_files.py` | tabele `sites`, `blobs`, `site_files`, `site_versions`, `site_version_files`, `publish_requests`, `deployments` | danaco-official | tak |
| `0002_builds_domains_instances.py` | tabele `builds`, `app_instances`, `app_instance_updates`, `domains` (z wyzwalaczem celu domeny), `usage_reports` | danaco-official | tak |
| `0003_workspace_audit_events.py` | tabele `workspace_links`, `audit_log`, `event_outbox`, `processed_events`, `privacy_requests` | danaco-official | tak |
| `0004_row_level_security_and_roles.py` | funkcja `builder.current_subject()`, polityki RLS i uprawnienia ról `builder_app`, `builder_hosting`, `nexus_builder_maintenance`, `builder_helper` (role zakłada platforma) | danaco-official | tak |
| `NNNN_<opis>.py` | kolejne rewizje schematu | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.

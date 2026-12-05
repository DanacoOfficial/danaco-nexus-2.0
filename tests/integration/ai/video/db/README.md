<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tests/integration/ai/video/db/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# tests/integration/ai/video/db

## Cel
Testy migracji i schematu `media` oraz `app`: `alembic upgrade head`, `downgrade base`, indeksy, ograniczenia CHECK, klucze obce, RLS i zgodność modeli z migracją. Fixture w `conftest.py` uruchamia tymczasowy klaster PostgreSQL (`initdb`, `pg_ctl` z PATH) na gnieździe uniksowym i zatrzymuje go po testach.

## Kto korzysta
Moduł video, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `conftest.py` | klaster i baza na test, konfiguracja Alembic, wstawianie wierszy | danaco-official | tak |
| `test_video_migrations.py` | migracja w górę i w dół na czystej bazie | danaco-official | tak |
| `test_projects_schema.py` | tabele projects, timelines, clips | danaco-official | tak |
| `test_renders_schema.py` | tabele renders, render_tasks | danaco-official | tak |
| `test_voices_transcripts_schema.py` | tabele voice_consents, voices, transcripts, transcript_segments | danaco-official | tak |
| `test_accounting_schema.py` | tabele workspace_links, privacy_requests, audit_log, usage_outbox oraz schemat app | danaco-official | tak |
| `test_video_row_level_security.py` | polityki RLS na rolę aplikacji bez BYPASSRLS | danaco-official | tak |
| `test_models_match_migrations.py` | zgodność modeli SQLAlchemy ze schematem z migracji | danaco-official | tak |

## Sprzątanie
Klaster i bazy są w katalogu tymczasowym pytest i znikają po testach.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

# nexus-ai/tests/video/db

## Cel
Testy migracji i schematu `media` oraz `app`: `alembic upgrade head`, `downgrade base`, indeksy, ograniczenia CHECK, klucze obce, RLS i zgodność modeli z migracją. Fixture w `conftest.py` uruchamia tymczasowy klaster PostgreSQL (`initdb`, `pg_ctl` z PATH) na gnieździe uniksowym i zatrzymuje go po testach.

## Kto korzysta
Moduł video, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok video.03 | tak |
| `conftest.py` | klaster i baza na test, konfiguracja Alembic, wstawianie wierszy | krok video.03 | tak |
| `test_video_migrations.py` | migracja w górę i w dół na czystej bazie | krok video.03 | tak |
| `test_projects_schema.py` | tabele projects, timelines, clips | krok video.03 | tak |
| `test_renders_schema.py` | tabele renders, render_tasks | krok video.03 | tak |
| `test_voices_transcripts_schema.py` | tabele voice_consents, voices, transcripts, transcript_segments | krok video.03 | tak |
| `test_accounting_schema.py` | tabele workspace_links, privacy_requests, audit_log, usage_outbox oraz schemat app | krok video.03 | tak |
| `test_video_row_level_security.py` | polityki RLS na rolę aplikacji bez BYPASSRLS | krok video.03 | tak |
| `test_models_match_migrations.py` | zgodność modeli SQLAlchemy ze schematem z migracji | krok video.03 | tak |

## Sprzątanie
Klaster i bazy są w katalogu tymczasowym pytest i znikają po testach.

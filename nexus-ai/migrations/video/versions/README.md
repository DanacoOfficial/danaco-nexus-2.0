# nexus-ai/migrations/video/versions

## Cel
Rewizje Alembic schematu `media` modułu video.

## Kto korzysta
Polecenie migracji modułu video, testy `tests/video/db`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `000N_*.py` | rewizje schematu w kolejności numerów (projekty i osie czasu, rendery, głosy i transkrypcje, prywatność i zużycie, skrzynka zdarzeń, RLS) | kroki „Schemat media”, „nexus_media.ffmpeg” i „nexus_media.frames” planu video | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowa rewizja dostaje kolejny numer.

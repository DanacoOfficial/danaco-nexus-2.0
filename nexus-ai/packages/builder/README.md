# nexus-ai/packages/builder

## Cel
Moduł `builder` aplikacji Nexus AI: strony WWW i aplikacje biznesowe. Pakiety modułu: `domain/`, `api/`, `ui/`.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `domain/` | pakiet `nexus-builder-domain` (opis w `domain/README.md`) | krok „Repozytorium nexus-builder” planu builder | tak |
| `api/` | pakiet `nexus-builder-api` (opis w `api/README.md`) | krok „Repozytorium nexus-builder” planu builder | tak |
| `ui/` | pakiet `@nexus/builder-ui` (opis w `ui/README.md`) | krok „Repozytorium nexus-builder” planu builder | tak |
| `domain/src/nexus_builder_domain/storage/` | walidacja adresów i ścieżek (`paths.py`), limity (`limits.py`), błąd (`errors.py`), bloby na dysku adresowane treścią w obrębie konta (`blobs.py`) | krok „Magazyn” planu builder | tak |
| `api/src/nexus_builder_api/storage/` | strony (`sites.py`), szkic jako drzewo `site_files` (`drafts.py`), wersje jako manifesty z limitem 50 i ochroną wersji wdrożonych (`versions.py`), sprzątanie blobów (`cleanup.py`) | krok „Magazyn” planu builder | tak |


## Magazyn stron
Treść plików leży w blobach `<BUILDER_BLOB_STORE_PATH>/<user_id>/<sha[0:2]>/<sha[2:4]>/<sha256>`; szkic i wersje
to wiersze (`site_files`, `site_version_files`) wskazujące blob, więc migawka nie kopiuje plików.
Klasy z pakietu `api` pracują na połączeniu PostgreSQL przekazanym przez wywołującego, który ustawia rolę
i `app.sub` (RLS) oraz zatwierdza transakcję. Zapis pliku najpierw rejestruje blob w bazie, potem zapisuje
go na dysku; sprzątanie (rola `nexus_builder_maintenance`) oznacza bloby bez odwołań, a po 24 h usuwa
plik i wiersz oraz pliki bez wiersza starsze niż 24 h. Wersje z wdrożeniem nie są usuwane, więc przy
samych wersjach wdrożonych liczba wersji może przekroczyć limit 50.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

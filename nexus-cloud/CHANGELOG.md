# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/pl/1.1.0/), wersjonowanie semantyczne.

## [1.0.0] — 2026-09-30

### Dodane

- Drzewo plików i folderów: tworzenie, zmiana nazwy, przenoszenie z kontrolą cykli, unikalne nazwy w folderze.
- Upload wieloczęściowy wznawialny na S3 multipart, SHA-256 i skan ClamAV w jednym przebiegu (fail-closed).
- Pobieranie z obsługą `Range`, wersje plików z przywracaniem i okresem przechowywania z planu.
- Kosz z przywracaniem poddrzew i automatycznym czyszczeniem.
- Linki udostępniania: tokeny przechowywane jako skróty, hasło (Argon2id), wygaśnięcie, tryb tylko do podglądu.
- Kopie zapasowe profilu przeglądarki z rotacją do 5 ostatnich na parę urządzenie/profil.
- API wewnętrzne awatarów dla Nexus Account (token usługowy przypisany do konta).
- Limity planów z Nexus Account, szyfrowanie SSE-S3 wymuszone w kodzie, OpenAPI 3.1, obraz kontenera, CI.

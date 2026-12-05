<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0040-downloads-and-profile-backup.md -->
<!-- Responsibility:   Documents 0040-downloads-and-profile-backup.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0040: Zapis pobrań w chmurze i kopia zapasowa profilu (wymaganie PRD „Zapis pobrań do chmury, kopia zapasowa profilu”)

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Wymaganie PRD „Zapis pobrań do chmury, kopia zapasowa profilu” wymaga zapisu pobranych plików w chmurze i kopii zapasowej profilu. Nexus Cloud ma:

- wysyłkę wieloczęściową (`POST /v1/uploads`, części `PUT …/parts/:n`, `POST …/complete`) z limitami planu
  (`file_too_large`, `quota_exceeded`) i skanem ClamAV;
- API kopii profilu: `POST /v1/backups` otwiera wysyłkę do folderu `Kopie zapasowe`,
  `POST /v1/backups/:uploadId/commit` rejestruje kopię (urządzenie, profil) i zostawia ostatnie kopie,
  `GET /v1/backups` zwraca listę z `nodeId`, którego treść pobiera `GET /v1/nodes/:id/content`.

Kontrakt usługi (`backups.service.ts`) zakłada, że archiwum jest szyfrowane w przeglądarce kluczem pochodnym
z frazy synchronizacji. Pliki w Cloud serwer może odczytać (SSE), a ADR-0014 i ADR-0022 obiecują, że serwer nie
zna haseł ani danych szyfrowanych frazą.

## Decyzja

### Zapis pobrań

- Sekcja „Chmura” panelu Nexus (ADR-0038) pokazuje ostatnie ukończone pobrania profilu, których plik nadal
  istnieje (`DownloadManager`, stan `COMPLETE`). „Zapisz w chmurze” wysyła plik do folderu `Nexus/Pobrane`.
- Wysyłka jest wieloczęściowa zgodnie z `partSize` i `partCount` odpowiedzi `POST /v1/uploads`. Każda część
  jest czytana z dysku (`SimpleURLLoader::AttachFileForUpload` z przesunięciem i długością), więc duży plik
  nie trafia w całości do pamięci. Błędy limitów planu panel pokazuje jako komunikaty.

### Kopia zapasowa profilu

- Zawartość archiwum (zip):
  - `manifest.json` — wersja schematu, wersja przeglądarki, urządzenie, profil, czas;
  - `bookmarks.html` — zakładki w formacie eksportu przeglądarki;
  - `settings.json` — ustawienia z zamkniętej listy preferencji (strona startowa, wyszukiwarka, wygląd, język,
    prywatność), a nie surowy plik `Preferences`;
  - `extensions.json` — identyfikator, nazwa i wersja zainstalowanych rozszerzeń.
- Archiwum nie zawiera haseł, ciasteczek, danych autouzupełniania ani historii. Te dane synchronizuje Sync
  szyfrowany frazą (ADR-0014).
- Szyfrowanie: klucz AES-256-GCM z frazy synchronizacji przez scrypt (N = 2^15, r = 8, p = 1) z losową solą.
  Plik `.nxbackup` to nagłówek `NXBK1` z parametrami KDF, solą i nonce oraz szyfrogram zip. Fraza jest wpisywana
  przy tworzeniu i przywracaniu kopii. Przeglądarka jej nie zapisuje.
- Wysyłka przez `POST /v1/backups` (urządzenie: nazwa hosta, profil: nazwa profilu), części i commit.
- Przywracanie z listy `GET /v1/backups` po podaniu frazy:
  - zakładki trafiają do osobnego folderu importu (importer plików HTML przeglądarki), więc nie nadpisują
    bieżących zakładek;
  - ustawienia z listy są stosowane ponownie;
  - rozszerzenia z kopii panel wyświetla z odnośnikiem „Zainstaluj” do Chrome Web Store.
- Logika archiwum, szyfrowania i przywracania jest w osobnej klasie `nexus/browser/cloud/profile_backup`.
  Handler panelu tylko ją wywołuje.

## Konsekwencje

- Utrata frazy synchronizacji oznacza utratę dostępu do kopii. Tak samo jest z danymi Sync.
- Kopia działa bez względu na stan Sync. Służy do odtworzenia profilu na nowym urządzeniu albo po usunięciu
  danych, także gdy użytkownik wyłączył synchronizację niektórych typów.
- Folder `Nexus/Pobrane` podlega limitom planu jak pozostałe pliki. Plik większy niż `maxFileBytes` jest odrzucany
  przed wysyłką części.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

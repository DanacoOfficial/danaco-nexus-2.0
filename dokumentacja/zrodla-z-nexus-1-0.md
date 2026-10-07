# Źródła odczytane z Nexusa 1.0

Stan z 07.10.2026, tylko informacyjnie — nie są zależnością żadnego kroku planu Nexusa 2.0. Nexus 2.0 jest całkowicie samodzielny: nie czyta ani nie zapisuje zasobów Nexusa 1.0, nie migruje danych i nie wygasza jego produkcji (decyzja właściciela 07.10.2026). Dokumenty planu odsyłają tu zamiast podawać ścieżki Nexusa 1.0; jest to jedyne miejsce w dokumentacji ze ścieżkami Nexusa 1.0.

Nazwy w pierwszej kolumnie (np. „kod Nexusa AI 1.0”) są używane w innych dokumentach; ścieżki bez przedrostka w tabelach tych dokumentów są względne wobec wskazanego korzenia.

## Źródła odczytane z Nexusa 1.0 (stan z 07.10.2026)

| Ścieżka 1.0 | Co z niej odczytano | Dokument 2.0, który się na nią powołuje |
|---|---|---|
| `/danaco-projects/danaco-nexus-1.0/README.md` | opis drzewa projektu 1.0 | `ZLECENIE.md` |
| aplikacja 1.0: `/danaco-projects/danaco-nexus-1.0/nexus` | układ działającej aplikacji (produkcja, przedsionek, wydania) jako wzorzec układu wydań | `ZLECENIE.md`, `architektura-nexus.md`, `struktura-ekosystemu.md` |
| produkcja 1.0: `/danaco-projects/danaco-nexus-1.0/nexus/{produkcja,przedsionek,wersje}` | układ monolitu: wersje niezmienne, dowiązania `biezaca`, `poprzednie/1…5`, katalogi `konfiguracja`, `dane`, `logi`, `uzytkownicy`; format nazwy wersji `<RRRRMMDD>-<GGMMSS>-<commit>` | `architektura-platforma.md` |
| `/danaco-projects/danaco-nexus-1.0/nexus/{produkcja,przedsionek}/konfiguracja` | miejsce wartości produkcyjnych zmiennych `NEXUS_RESEARCH_SEARXNG_URL`, `NEXUS_OIDC_WYSTAWCA`, `NEXUS_PUBLIC_URL` (pliki `nexus.env`, `produkcja.env`; odczyt 2026-10-03, bez wartości sekretów) | `architektura-design.md`, `plan-wykonawczy-search.md`, `solutions/06-r06.md` |
| `/danaco-projects/danaco-nexus-1.0/nexus/produkcja/uzytkownicy/{chmura,chmura-konta}` | stan danych chmury: 72 MB, tylko konto `admin`, katalog `Konta` pusty (odczyt 2026-10-03) | `architektura-cloud.md` |
| `/danaco-projects/danaco-nexus-1.0/nexus/produkcja/dane/nextcloud/nextcloud/{version.php,apps}` | wersja Nextcloud 34.0.4 i wykaz zainstalowanych aplikacji | `architektura-cloud.md`, `architektura-photos.md` |
| witryna 1.0 (wydania): `/danaco-projects/danaco-nexus-1.0/nexus/witryna/{wersje,przedsionek,produkcja,kontrola}` | układ wydań i dowiązań witryny, stan wersji z 28.09.2026 | `architektura-witryna.md`, `architektura-nexus.md` |
| kod Nexusa AI 1.0: `/danaco-projects/danaco-nexus-1.0/nexus/kod` | inwentarz repozytorium `danaco-nexus` (`backend/`, `frontend/`, `deploy/`, `docs/`) jako podstawa podziału na składniki 2.0 | `architektura-ai.md`, `architektura-audio.md`, `architektura-calendar.md`, `architektura-cloud.md`, `architektura-nexus.md`, `architektura-photos.md`, `architektura-studio.md`, `architektura-tozsamosc.md`, `architektura-video.md`, `architektura-wallet.md`, `architektura-workspace.md`, `plan-wykonawczy-nexus.md`, `struktura-ekosystemu.md`, `ZLECENIE.md`, `solutions/03-r03.md`, `solutions/09-r09.md`, `solutions/11-r11.md`, `solutions/12-r12.md`, `solutions/13-r13.md` |
| `/danaco-projects/danaco-nexus-1.0/nexus/kod/deploy/wydania` | skrypty wydań (17 plików, 2402 wiersze `.sh`): kopia budowy, bramka, wypchnięcie, cofnięcie | `solutions/11-r11.md` |
| kod witryny 1.0: `/danaco-projects/danaco-nexus-1.0/nexus/kod/witryna` | kod witryny w Astro, źródło kodu `nexus-home/kod/strona` | `architektura-witryna.md`, `architektura-platforma.md`, `ZLECENIE.md` |
| kod Nexus Mail 1.0: `/danaco-projects/danaco-nexus-1.0/nexus-mail/kod` | inwentarz repozytoriów `nexus-mail-*`: `aplikacja/`, `docs/adr`, `docs/testy-e2e.md`, `docs/security/skany/` | `architektura-calendar.md`, `architektura-mail.md`, `struktura-ekosystemu.md`, `ZLECENIE.md`, `solutions/09-r09.md` |
| Nexus One linia 2: `/danaco-projects/danaco-nexus-1.0/nexus-one/kod` | porównanie linii 1 i 2, wzorce chmury (`chmura/`), stos wdrożeniowy `infrastruktura/deploy/stos` (porty 8980–8992) | `architektura-one.md`, `architektura-cloud.md`, `architektura-photos.md`, `architektura-platforma.md`, `struktura-ekosystemu.md`, `ZLECENIE.md` |
| platforma 1.0: `/danaco-projects/danaco-nexus-1.0/repozytorium/platforma/{caddy,jednostki/szablony}` | brama Caddy z `forward_auth` i szablony jednostek chmury | `architektura-cloud.md` |

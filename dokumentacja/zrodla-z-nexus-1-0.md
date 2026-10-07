# Źródła odczytane z Nexusa 1.0

Stan z 07.10.2026, tylko informacyjnie — nie są zależnością żadnego kroku planu Nexusa 2.0. Nexus 2.0 jest całkowicie samodzielny; migracja danych i wygaszanie produkcji Nexusa 1.0 są poza planem budowy 2.0 (decyzja właściciela 07.10.2026). Dokumenty planu odsyłają tu zamiast podawać ścieżki Nexusa 1.0.

| Źródło w Nexusie 1.0 | Ścieżka (stan z 07.10.2026) | Do czego służyło w dokumentacji 2.0 | Dokument odsyłający |
|---|---|---|---|
| działająca aplikacja (monolit Nexus AI) | `/danaco-projects/danaco-nexus-1.0/nexus` | wzorzec układu wersji i dowiązań | `plan-wykonawczy-nexus.md` |
| układ monolitu: produkcja, przedsionek, wersje | `/danaco-projects/danaco-nexus-1.0/nexus/{produkcja,przedsionek,wersje}` | porównanie z układem `aplikacja/srodowiska/` | `architektura-platforma.md` |
| wersje płaskie i `produkcja/poprzednie/1…5` monolitu | `/danaco-projects/danaco-nexus-1.0/nexus/wersje/<wersja>` | dawny zakres przeniesienia na rejestr (usunięty z planu) | `architektura-platforma.md` |
| układ witryny | `/danaco-projects/danaco-nexus-1.0/nexus/witryna/{wersje,przedsionek,produkcja,kontrola}` | wzorzec dowiązań witryny | `architektura-platforma.md` |
| kod repozytorium `danaco-nexus` | `/danaco-projects/danaco-nexus-1.0/nexus/kod` | źródło wydzielenia modułów | `plan-wykonawczy-nexus.md` |
| kod witryny (repozytorium `danaco-nexus-witryna`) | `/danaco-projects/danaco-nexus-1.0/nexus/kod/witryna` | źródło kodu `nexus-home/kod/strona` | `plan-wykonawczy-witryna.md` |

# Pomiary wydajności przeglądarki

Scenariusz i polecenie: `apps/browser/test/e2e/perf-metrics.mjs <chrome> [próby]`. Skrypt zwraca JSON,
a przy przekroczeniu budżetu zimnego startu lub nowej karty kończy się kodem 1.

| Metryka | Definicja | Budżet (PRD) |
|---|---|---|
| zimny start | od uruchomienia procesu na nowym profilu do gotowości CDP i załadowania pierwszej karty; mediana z 7 prób | < 2000 ms |
| nowa karta | First Contentful Paint `chrome://newtab` liczony od startu nawigacji (Paint Timing API); mediana z 7 prób | < 300 ms |
| pamięć | suma PSS drzewa procesów po otwarciu 10 kart z lokalnego serwera stron (200 akapitów, 20 SVG, skrypt) | mniej niż Edge w tym samym scenariuszu |

## Wyniki — 2026-09-30, budowa `linux_x64_dev`

Warunki: AMD Ryzen 9 9950X (32 wątki), tryb bez okna (`--headless`, renderowanie programowe), budowa
deweloperska: `is_official_build=false`, `dcheck_always_on=true`, bez ThinLTO i PGO. Host był współdzielony
z inną kompilacją Chromium.

| Metryka | Mediana | Próbki | Budżet |
|---|---|---|---|
| zimny start | 1282 ms | 1192–1363 ms | spełniony |
| nowa karta (FCP) | 708 ms | 652–736 ms | przekroczony w tej konfiguracji |
| pamięć, 10 kart | 1080 MB PSS | — | porównanie z Edge: blokada porównania z Microsoft Edge (brak zainstalowanego Edge) |

## Wnioski

- Budżet zimnego startu jest spełniony już w budowie deweloperskiej, z zapasem ok. 35%.
- Pomiar nowej karty w tej konfiguracji mierzy standardową stronę nowej karty Chromium (`chrome://new-tab-page`, moduły
  WebUI i wyszukiwarka) renderowaną programowo w budowie bez optymalizacji. Budowy z `dcheck_always_on`
  i bez PGO bywają wolniejsze o kilkadziesiąt procent. Na tej podstawie nie wolno jednak deklarować spełnienia
  budżetu nowej karty. Rozstrzygają dwa działania:
  1. pomiar na budowie wydania (`linux_x64_official`: ThinLTO, PGO) z renderowaniem GPU na hoście z
     wyświetlaczem — kontrola fazy testów całości (E2E);
  2. własna strona nowej karty Nexus (faza stron Nexus WebUI; strony wewnętrzne pod `nexus://`): lekki szablon Lit bez modułów zdalnych, z budżetem
     wydajności w teście.
- Pamięć: wynik bazowy do porównania z Microsoft Edge na tym samym scenariuszu (blokada porównania z Microsoft Edge).

## Porównanie z Microsoft Edge — 2026-09-30, host bez obciążenia (load 8–9)

Ten sam skrypt i scenariusz, 7 prób, tryb bez okna. Microsoft Edge ze stabilnego pakietu deb, rozpakowany do
`logs/edge` (bez instalacji w systemie). Wyniki surowe: `logs/perf-nexus-b10.json`, `logs/perf-edge-b10.json`.

| Metryka | Nexus One `linux_x64_dev` | Microsoft Edge (wydanie) |
|---|---|---|
| zimny start, mediana | 520 ms (483–559) | 295 ms (289–446) |
| nowa karta (FCP), mediana | 80 ms (72–92) | 420 ms (392–556) |
| pamięć, 10 kart | 1004 MB PSS | 952 MB PSS |

- Budżety zimnego startu i nowej karty są spełnione. Nowa karta Nexus (ADR-0034) renderuje się ok. 5 razy szybciej niż strona Edge.
  Wcześniejsze 708 ms dotyczyło strony Chromium mierzonej na obciążonym hoście.
- Budżet pamięci nie jest spełniony w tej konfiguracji: Nexus One zużywa o 52 MB (5,5%) więcej pamięci. Porównanie nie
  jest jednak równoprawne. Budowa deweloperska ma `dcheck_always_on` (dodatkowe struktury kontrolne w każdym
  procesie), nie ma ThinLTO ani PGO i ma większe sekcje kodu współdzielone między procesami. Edge jest budową
  wydania. Rozstrzyga pomiar `linux_x64_official` na tym samym scenariuszu. Wymaga on klucza CUP (blokada „Klucz CUP serwera aktualizacji”): budowa
  oficjalna bez klucza zatrzymuje się w `gn gen`. Do tego czasu budżet pamięci ma status „niespełnione”.

## Budowa pomiarowa `linux_x64_perf` wobec Edge — 2026-09-30, host bez obciążenia (load 6–9)

Budowa z optymalizacjami wydania (`is_official_build`, ThinLTO, PGO, `symbol_level = 0`) z jednorazowym testowym
kluczem CUP spoza repozytorium (`nexus/build/args/linux_x64_perf.gn`). Ten sam skrypt i scenariusz, 7 prób.
Wyniki surowe: `logs/perf-nexus-perfbuild.json`, `logs/perf-edge-b10b.json`.

| Metryka | Nexus One `linux_x64_perf` | Microsoft Edge (wydanie) | Budżet |
|---|---|---|---|
| zimny start, mediana | 243 ms | 289 ms | < 2000 ms — spełniony |
| nowa karta (FCP), mediana | 40 ms | 420 ms | < 300 ms — spełniony |
| pamięć, 10 kart | 640 MB PSS | 945 MB PSS | mniej niż Edge — spełniony (−32%) |

Przy porównywalnych optymalizacjach Nexus One zużywa o 305 MB mniej pamięci niż Edge i startuje szybciej.
Nadwyżka z budowy deweloperskiej wynikała z `dcheck_always_on` i braku optymalizacji. Budowa oficjalna
(`linux_x64_official`) ma te same flagi optymalizacji i różni się kluczem CUP (blokada „Klucz CUP serwera aktualizacji”), który nie wpływa na pamięć.

# Pomiary wydajności przeglądarki (F11)

Scenariusz i polecenie: `nexus-one-browser/test/e2e/perf-metrics.mjs <chrome> [próby]`. Skrypt zwraca JSON,
a przy przekroczeniu budżetu NF-1 lub NF-2 kończy się kodem 1.

| Metryka | Definicja | Budżet (PRD) |
|---|---|---|
| NF-1 zimny start | od uruchomienia procesu na nowym profilu do gotowości CDP i załadowania pierwszej karty; mediana z 7 prób | < 2000 ms |
| NF-2 nowa karta | First Contentful Paint `chrome://newtab` liczony od startu nawigacji (Paint Timing API); mediana z 7 prób | < 300 ms |
| NF-3 pamięć | suma PSS drzewa procesów po otwarciu 10 kart z lokalnego serwera stron (200 akapitów, 20 SVG, skrypt) | mniej niż Edge w tym samym scenariuszu |

## Wyniki — 2026-09-30, budowa `linux_x64_dev`

Warunki: AMD Ryzen 9 9950X (32 wątki), tryb bez okna (`--headless`, renderowanie programowe), budowa
deweloperska: `is_official_build=false`, `dcheck_always_on=true`, bez ThinLTO i PGO. Host był współdzielony
z inną kompilacją Chromium.

| Metryka | Mediana | Próbki | Budżet |
|---|---|---|---|
| NF-1 zimny start | 1282 ms | 1192–1363 ms | spełniony |
| NF-2 nowa karta (FCP) | 708 ms | 652–736 ms | przekroczony w tej konfiguracji |
| NF-3 pamięć, 10 kart | 1080 MB PSS | — | porównanie z Edge: B10 |

## Wnioski

- NF-1 jest spełniony już w budowie deweloperskiej, z zapasem ok. 35%.
- NF-2 w tej konfiguracji mierzy standardową stronę nowej karty Chromium (`chrome://new-tab-page`, moduły
  WebUI i wyszukiwarka) renderowaną programowo w budowie bez optymalizacji. Budowy z `dcheck_always_on`
  i bez PGO bywają wolniejsze o kilkadziesiąt procent. Na tej podstawie nie wolno jednak deklarować spełnienia
  NF-2. Rozstrzygają dwa działania:
  1. pomiar na budowie wydania (`linux_x64_official`: ThinLTO, PGO) z renderowaniem GPU na hoście z
     wyświetlaczem — bramka F14;
  2. własna strona nowej karty Nexus (F9, BR-2): lekki szablon Lit bez modułów zdalnych, z budżetem
     wydajności w teście.
- NF-3: wynik bazowy do porównania z Microsoft Edge na tym samym scenariuszu (B10).

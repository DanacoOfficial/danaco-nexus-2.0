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

## Porównanie z Microsoft Edge — 2026-09-30, host bez obciążenia (load 8–9)

Ten sam skrypt i scenariusz, 7 prób, tryb bez okna. Microsoft Edge ze stabilnego pakietu deb, rozpakowany do
`logs/edge` (bez instalacji w systemie). Wyniki surowe: `logs/perf-nexus-b10.json`, `logs/perf-edge-b10.json`.

| Metryka | Nexus One `linux_x64_dev` | Microsoft Edge (wydanie) |
|---|---|---|
| NF-1 zimny start, mediana | 520 ms (483–559) | 295 ms (289–446) |
| NF-2 nowa karta (FCP), mediana | 80 ms (72–92) | 420 ms (392–556) |
| NF-3 pamięć, 10 kart | 1004 MB PSS | 952 MB PSS |

- NF-1 i NF-2 są spełnione. Nowa karta Nexus (ADR-0034) renderuje się ok. 5 razy szybciej niż strona Edge.
  Wcześniejsze 708 ms dotyczyło strony Chromium mierzonej na obciążonym hoście.
- NF-3 nie jest spełnione w tej konfiguracji: Nexus One zużywa o 52 MB (5,5%) więcej pamięci. Porównanie nie
  jest jednak równoprawne. Budowa deweloperska ma `dcheck_always_on` (dodatkowe struktury kontrolne w każdym
  procesie), nie ma ThinLTO ani PGO i ma większe sekcje kodu współdzielone między procesami. Edge jest budową
  wydania. Rozstrzyga pomiar `linux_x64_official` na tym samym scenariuszu. Wymaga on klucza CUP (B11): budowa
  oficjalna bez klucza zatrzymuje się w `gn gen`. Do tego czasu NF-3 ma status „niespełnione”.

## Budowa pomiarowa `linux_x64_perf` wobec Edge — 2026-09-30, host bez obciążenia (load 6–9)

Budowa z optymalizacjami wydania (`is_official_build`, ThinLTO, PGO, `symbol_level = 0`) z jednorazowym testowym
kluczem CUP spoza repozytorium (`nexus/build/args/linux_x64_perf.gn`). Ten sam skrypt i scenariusz, 7 prób.
Wyniki surowe: `logs/perf-nexus-perfbuild.json`, `logs/perf-edge-b10b.json`.

| Metryka | Nexus One `linux_x64_perf` | Microsoft Edge (wydanie) | Budżet |
|---|---|---|---|
| NF-1 zimny start, mediana | 243 ms | 289 ms | < 2000 ms — spełniony |
| NF-2 nowa karta (FCP), mediana | 40 ms | 420 ms | < 300 ms — spełniony |
| NF-3 pamięć, 10 kart | 640 MB PSS | 945 MB PSS | mniej niż Edge — spełniony (−32%) |

Przy porównywalnych optymalizacjach Nexus One zużywa o 305 MB mniej pamięci niż Edge i startuje szybciej.
Nadwyżka z budowy deweloperskiej wynikała z `dcheck_always_on` i braku optymalizacji. Budowa oficjalna
(`linux_x64_official`) ma te same flagi optymalizacji i różni się kluczem CUP (B11), który nie wpływa na pamięć.

## NF-7: API Nexus Account (p95 < 200 ms przy 1000 żądań/s)

Polecenie: `node scripts/load/run-account-load.mjs` (k6, `constant-arrival-rate` 1000/s przez 60 s, mieszanka
`/v1/me`, `/v1/me/sessions`, `/.well-known/jwks.json` z tokenem; jedna instancja usługi, PostgreSQL i Redis
w podmanie na tym samym hoście). Wynik k6: `logs/load/account-summary.json`.

| Bieg | Żądania/s | p95 | p99 | Błędy | Próg |
|---|---|---|---|---|---|
| przed optymalizacją | 980 | 367 ms | 1,33 s | 0% | niespełniony |
| po optymalizacji | 999 | 9,3 ms | 34,7 ms | 0% | spełniony |
| powtórzenie 2026-09-30, host bez obciążenia (load 5) | 998 | 6,4 ms | 58,8 ms | 0% (59 940 żądań) | spełniony |

Profil CPU (`--cpu-prof`) wskazał dwa koszty stałe każdego żądania:

- synchroniczny zapis linii logu na stdout (`writev`, ok. 14% czasu CPU) — logger pino pisze teraz przez
  bufor (`pino.destination({ sync: false, periodicFlush: 1000 })`), opróżniany co sekundę i synchronicznie
  przy wyjściu procesu — przy małym ruchu wpisy trafiają do logów najpóźniej po 1 s;
- import klucza publicznego JWK przy każdej weryfikacji tokenu (ok. 7%) — `TokenService` trzyma zbiór
  kluczy zbudowany raz na wersję listy z pamięci podręcznej `SigningKeyService`; rotacja klucza tworzy
  nową listę, więc zbiór odświeża się bez opóźnienia (test rotacji w `mfa-and-me.test.ts`).

Pierwszy bieg wykonany równolegle z testami E2E przeglądarki i z `nice -n 19` osiągnął tylko 360 żądań/s —
pomiar NF-7 wymaga hosta bez innego obciążenia.

# Motion system

## Zasady

1. Animowane są wyłącznie `transform` (także `translate`, `scale`, `rotate`) i `opacity` — właściwości kompozytora
   (cc, patrz `docs/research/rendering-pipeline.md`), bez layoutu i paint w wątku głównym. `overlay`/`display` tylko jako
   przejścia dyskretne (`allow-discrete`) odraczające zdjęcie elementu z top layer.
   Egzekwowane: `findMotionViolations` przy budowie `@nexus/styles` i w testach.
2. Wejście hamuje (`easing.enter`), wyjście przyspiesza (`easing.exit`), ruch w miejscu — `easing.standard`.
3. Wyjście jest krótsze lub równe wejściu; nic nie trwa dłużej niż 360 ms.
4. `prefers-reduced-motion: reduce` → wszystkie `motion.duration.*` = 0 ms (tokeny) i `animation/transition-duration: 0ms`
   dla `.nx-control`; wskaźnik ładowania przestaje się obracać, zostaje pełny okrąg.

## Krzywe i czasy

| Token                      | Wartość                         | Użycie                                                                   |
| -------------------------- | ------------------------------- | ------------------------------------------------------------------------ |
| `motion.easing.standard`   | `cubic-bezier(0.2, 0, 0, 1)`    | zmiana w miejscu (wskaźnik karty)                                        |
| `motion.easing.enter`      | `cubic-bezier(0, 0, 0, 1)`      | wejście (dialog, menu, panel)                                            |
| `motion.easing.exit`       | `cubic-bezier(0.3, 0, 1, 1)`    | wyjście                                                                  |
| `motion.easing.emphasized` | `cubic-bezier(0.3, 0, 0, 1.15)` | małe elementy z przestrzeleniem (kciuk przełącznika, znacznik checkboxa) |
| `motion.duration.fast`     | 120 ms                          | hover, wciśnięcie, przełącznik                                           |
| `motion.duration.moderate` | 200 ms                          | menu, dialog, wskaźnik karty                                             |
| `motion.duration.slow`     | 280 ms                          | sidebar, toasty                                                          |
| `motion.duration.page`     | 360 ms                          | przejście widoku (panel karty ustawień)                                  |

## Choreografia

| Sytuacja                   | Ruch                                                                                                                |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Przejście widoku           | nowy panel: `opacity 0→1` + `translateY(12px→0)`, `page`, `enter`; stary znika natychmiast (brak nakładania treści) |
| Hover                      | przycisk: zmiana koloru bez animacji; karta interaktywna: `translateY(-2px)` + warstwa cienia `opacity 0→1`, `fast` |
| Wciśnięcie                 | `scale(0.97)`, `fast`                                                                                               |
| Otwarcie panelu / sidebaru | `translateX(100%→0)` + `opacity`, `slow`, `enter`; zamknięcie odwrotnie z `exit`                                    |
| Menu kontekstowe           | `translateY(-4px) scale(0.98)→none` + `opacity`, `moderate`; punkt odniesienia `transform-origin: top left`         |
| Dialog                     | `scale(0.96→1)` + `opacity`, tło `opacity 0→1`, `moderate`                                                          |
| Lista elementów            | opóźnienie `motion.stagger.item` (24 ms) na element, maks. 8 elementów (≤ 192 ms)                                   |

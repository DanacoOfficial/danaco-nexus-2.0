<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0025-assistant-model-gateway.md -->
<!-- Responsibility:   Documents 0025-assistant-model-gateway.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0025: Asystent — proxy modeli, klucze użytkownika, model zapasowy i limity w PostgreSQL

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Wymagania PRD dla asystenta:

- „Czat ze streamingiem”.
- „Dostawcy”: pięciu dostawców (OpenAI, Anthropic, Google Gemini, Ollama, OpenRouter), klucze serwerowe i klucze
  użytkownika.
- „Podsumowanie strony, analiza PDF i dokumentów, tłumaczenie”: analiza stron i dokumentów tylko na jawne żądanie.
- „Tryb lokalny (Ollama) bez wysyłania danych poza urządzenie”: tryb lokalny Ollama.
- „Subskrypcje”: limity planów Free, Plus i Business (limity chmury i asystenta).

Dostawcy mają cztery różne formaty strumieni:

- Chat Completions (OpenAI, OpenRouter);
- Messages SSE (Anthropic);
- `streamGenerateContent` SSE (Gemini);
- NDJSON (Ollama).

## Rozważone opcje

| Kryterium | A: SDK każdego dostawcy | B: biblioteka pośrednia (na przykład warstwa zgodności OpenAI) | C: własne adaptery na `fetch` |
|---|---|---|---|
| Zależności i łańcuch dostaw | 4 SDK, częste wydania | jedna, ale obca abstrakcja | brak |
| Kontrola przerwań i limitów czasu | różna per SDK | ograniczona | pełna (`AbortSignal`, limit przerwy między fragmentami) |
| Zużycie tokenów | różne pola per SDK | zależne od biblioteki | z końcowego fragmentu odpowiedzi każdego dostawcy |
| Testowalność | atrapy SDK | atrapy biblioteki | serwery HTTP w formacie przewodowym dostawcy |

## Decyzja

Opcja C: jeden interfejs `ModelProvider.stream()` i cztery adaptery na `fetch` (OpenAI i OpenRouter dzielą
format).

- **Klucze.** Kolejność wyboru:
  1. klucz użytkownika (AES-256-GCM, dane powiązane `provider-key:<użytkownik>:<dostawca>`, format koperty jak
     w Nexus Account, rotacja kluczy przez `DANACO_NEXUS_2_DATA_ENCRYPTION_KEYS`);
  2. klucz serwerowy z konfiguracji;
  3. `503 provider_unavailable`.

  Klucza użytkownika nie da się odczytać przez API — wraca tylko podpowiedź z 4 ostatnimi znakami.
- **Limity.** Tokeny modeli serwerowych są sumowane za miesiąc kalendarzowy (UTC) w `usage_daily`, przez upsert
  z inkrementacją w PostgreSQL, i porównywane z `assistantMonthlyTokens` z `GET /v1/plans` Account. Kontrola
  odbywa się przed zapisem wiadomości (`429 quota_exceeded`). Zużycie na kluczu użytkownika nie obciąża planu.
  Usługa nie używa Redisa: liczniki mają jedno źródło prawdy, a ostatnie żądanie może nieznacznie przekroczyć
  limit — dopuszczalne, bo limit jest miesięczny.
- **Model zapasowy.** `ASSISTANT_FALLBACK_MODELS` włącza się, gdy dostawca zawiedzie przed pierwszym
  fragmentem odpowiedzi, przy błędzie powtarzalnym:
  - HTTP 408/425/429/5xx/529;
  - błąd połączenia;
  - przekroczony limit czasu;
  - zdarzenie błędu w strumieniu.

  Przełączenie działa wyłącznie między modelami serwerowymi Nexus. Rozmowa prowadzona na własnym kluczu
  użytkownika nie trafia do innego dostawcy, a model zapasowy dostępny tylko przez klucz użytkownika jest
  pomijany — wybór dostawcy przez użytkownika jest wiążący (prywatność).

  Po wysłaniu treści do klienta nie następuje przełączenie: odpowiedź kończy się zdarzeniem `error`
  i zostaje zapisana z `finish_reason = error` (bez udziału w kontekście kolejnych pytań).
- **Streaming do klienta.** SSE ze zdarzeniami `start`, `delta`, `done` i `error`. Zamknięcie połączenia przez
  klienta przerywa żądanie do dostawcy, a odpowiedź częściowa zostaje zapisana jako `cancelled`. Błędy wstępne
  (rozmowa, limit, dostawca) są zwracane jako `problem+json` przed nagłówkami strumienia.
- **Treść zewnętrzna.** Strona i dokument trafiają do modelu wyłącznie w polu `context` żądania, ujęte w
  `<source>` i oznaczone jako materiał źródłowy, a nie polecenia (ograniczenie wstrzykiwania poleceń). Dokumenty
  (PDF przez `unpdf`, DOCX przez `mammoth`, tekst, HTML) nie są przechowywane — usługa zwraca wyłącznie tekst.
- **Tryb lokalny (wymaganie PRD „Tryb lokalny (Ollama) bez wysyłania danych poza urządzenie”).** Przeglądarka łączy się z Ollamą na `localhost` bezpośrednio, a dane nie opuszczają
  urządzenia. Adapter Ollama w usłudze obsługuje wyłącznie serwer Ollama w infrastrukturze Nexus.

## Konsekwencje

- Nowy dostawca to jeden adapter i atrapa formatu przewodowego w testach.
- Zmiana formatu API dostawcy wymaga zmiany adaptera. Testy na atrapach formatów wykrywają regresje po naszej
  stronie, ale nie zmiany po stronie dostawcy. Test dymny z prawdziwymi kluczami trafia do kontroli jakości wydania.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

# ADR-0025: Asystent — pośrednik modeli, klucze użytkownika, model zapasowy i limity w PostgreSQL

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Wymagania asystenta:

- AS-1: czat ze streamingiem.
- AS-2: pięciu dostawców (OpenAI, Anthropic, Google Gemini, Ollama, OpenRouter), klucze serwerowe i klucze
  użytkownika.
- AS-3: analiza stron i dokumentów tylko na jawne żądanie.
- AS-4: tryb lokalny Ollama.
- AC-4: limity planów.

Dostawcy mają cztery różne formaty strumieni:

- Chat Completions (OpenAI, OpenRouter);
- Messages SSE (Anthropic);
- `streamGenerateContent` SSE (Gemini);
- NDJSON (Ollama).

## Rozważone opcje

| Kryterium | A: SDK każdego dostawcy | B: biblioteka pośrednia (np. warstwa zgodności OpenAI) | C: własne adaptery na `fetch` |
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
     w Nexus Account, rotacja kluczy przez `NEXUS_DATA_ENCRYPTION_KEYS`);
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
- **Tryb lokalny (AS-4).** Przeglądarka łączy się z Ollamą na `localhost` bezpośrednio, a dane nie opuszczają
  urządzenia. Adapter Ollama w usłudze obsługuje wyłącznie serwer Ollama w infrastrukturze Nexus.

## Konsekwencje

- Nowy dostawca to jeden adapter i atrapa formatu przewodowego w testach.
- Zmiana formatu API dostawcy wymaga zmiany adaptera. Testy na atrapach formatów wykrywają regresje po naszej
  stronie, ale nie zmiany po stronie dostawcy. Test dymny z prawdziwymi kluczami trafia do F14.

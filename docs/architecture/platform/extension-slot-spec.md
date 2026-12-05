<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/platform/extension-slot-spec.md -->
<!-- Responsibility:   Documents extension-slot-spec.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Specyfikacja zachowania slotu punktów rozszerzeń

Dokument opisuje zachowanie komponentów `ExtensionSlot` (React) i `nx-extension-slot` (Lit) z pakietu `@nexus/design-shell`, które sprawdzają testy kontraktowe z `packages/app-contract-ts/src/testing/`. Źródła: `architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”, `architektura-design.md`, rozdział „Komponent slotu punktów rozszerzeń (`ExtensionSlot` / `nx-extension-slot`)”, `solutions/08-r08.md`, rozstrzygnięcie „`ExtensionSlot` ma trzy tryby”, `solutions/04-r04.md`, rozdział „Składniki kontraktu” (obowiązki „Wyłącznie komponent `ExtensionSlot`…” oraz „Lejek…”) i rozdział „Pięć warstw ochrony „Free bez AI”” (warstwa „Przeglądarka”). Implementację komponentów wykonuje krok „@nexus/design-shell”; ta specyfikacja i zestaw testów są od niej niezależne.

## Wejście

| Dane | Źródło |
|---|---|
| `declaration` | wpis z `extensions/premium.json` aplikacji (`id`, `app`, `place`, `free_behavior`, `funnel`, `data`) |
| `context` | kontekst powłoki `ShellContext` v1 z BFF aplikacji gospodarza (`plan`, `services`, `apps`, `extensions`, `links`) |
| `point` | `declaration.id` |
| `contextType`, `contextId` | zasób, którego dotyczy punkt; wyłącznie identyfikator |

## Wybór trybu

Punkt jest widoczny (tryb aktywny), gdy `context.plan = "premium"`, a `context.extensions` zawiera wpis z `point` równym punktowi i `service` należącym do `context.services`. W pozostałych przypadkach tryb wynika z deklaracji: `free_behavior = "teaser"` daje zaślepkę, `free_behavior = "hidden"` brak węzła. Wpis w `context.extensions` nie wystarcza do pokazania działania koncie bez planu `premium` ani bez usługi w `services`.

| Konto | `free_behavior` | Tryb |
|---|---|---|
| Premium z usługą punktu i wpisem w `extensions` | dowolne | aktywny |
| Free albo Premium bez usługi punktu | `teaser` | zaślepka |
| Free albo Premium bez usługi punktu | `hidden` | brak węzła |

## Zachowanie w trybach

| Tryb | DOM | Żądania |
|---|---|---|
| Brak węzła | element gospodarza nie ma potomków (`childElementCount = 0`), nie ma tekstu, a `shadowRoot` (jeśli istnieje) nie ma potomków | brak żądań |
| Zaślepka | co najmniej jeden aktywny przycisk z tekstem deklaracji i odznaką „Premium” | jedno `viewed` na sesję karty przeglądarki dla punktu; `activated` po kliknięciu; wszystkie żądania wyłącznie do własnego BFF aplikacji |
| Aktywny | pozycja z etykietą z wpisu `context.extensions` | przy wyświetleniu brak żądań; po wyborze dokładnie jedno `POST` działania |

## Lejek zaślepki

- Żądanie: `POST {pochodzenie aplikacji}/api/<app>/v1/premium-extension-events`, ciało `{extension_id, kind, surface, session_id}`, `kind` to `viewed` albo `activated`, `surface` równe `place.surface`, nagłówek `X-Nexus-Request: 1`, `credentials: "include"`.
- `session_id` jest stały w obrębie jednej karty przeglądarki i różny między kartami.
- `viewed` jest wysyłane raz na sesję karty i punkt, także przy ponownym zamontowaniu komponentu i przy kilku egzemplarzach tego samego punktu na stronie. Nowa karta wysyła je ponownie.
- Kliknięcie zaślepki wysyła `activated` i przenosi przeglądarkę na adres `context.links.premium` z parametrem `from` równym `declaration.id` (istniejący parametr `from` zostaje zastąpiony, pozostałe parametry zachowane).
- Błąd żądania lejka (odpowiedź 5xx albo błąd sieci) nie blokuje przejścia na ofertę i nie kończy się nieobsłużonym wyjątkiem.
- Zaślepka nie wysyła żadnego żądania do usług Premium.

## Wykonanie działania (tryb aktywny)

- Wybór pozycji wysyła zdarzenie `nexus-extension-invoke` (bąbelkujące, przechodzące przez cień, możliwe do anulowania) ze `detail` `{extensionId, point, context: {app, type, id}}`.
- Jeśli nikt nie anulował zdarzenia, komponent wykonuje dokładnie jedno `POST` na `new URL(action.path, apps[id = service].url)` z `credentials: "include"`, niepustym `Idempotency-Key`, `X-Nexus-Request: 1` i ciałem `{extension_id, context: {app, type, data}, input}`, gdzie `data` zawiera identyfikator zasobu. Anulowane zdarzenie nie wysyła żądania.
- Konto Free nie wysyła nigdy żądania do pochodzenia usługi Premium, także gdy kontekst błędnie zawiera wpis `extensions`.

## Sprawdzenie

Zestaw `defineSlotContract` z `@nexus/app-contract/testing` uruchamia opisane zachowania na adapterze `SlotHarness`. Adaptery dla React i Lit dostarczy galeria `nexus-design` (plan design); w tym repozytorium adapter odniesienia w `jsdom` sprawdza sam zestaw: zgodny przechodzi, a każde z naruszeń wymienionych w `packages/app-contract-ts/test/` zostaje wykryte.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

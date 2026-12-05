<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           contracts/schemas/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# contracts/schemas

## Cel
Kontrakty wspólne ekosystemu Nexus 2.0 w postaci danych: katalog typów błędów, schematy zdarzeń, trasy, lista „Free bez AI”, schemat kontekstu powłoki wraz z plikami wzorcowymi, schematy rejestru aplikacji, adresów etapu i rozszerzeń Premium oraz wzorce nazw wycofanych. Źródło dla bibliotek `nexus-api-contracts` i `@nexus/api-contracts` oraz dla kontroli jakości.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `problems.json` | katalog 19 typów błędów RFC 9457 (`architektura-nexus.md`, załącznik „Katalog typów błędów (RFC 9457)”) | danaco-official | tak |
| `events/` | koperta, pola zakazane, rejestr typów `registry.json` i schematy `<typ>.v1.json` zdarzeń fundamentu (`architektura-nexus.md`, załączniki „Koperta zdarzeń i publikacja” oraz „Katalog zdarzeń fundamentu”) i aplikacji Free | danaco-official | tak |
| `routes.json` | prefiksy `/api/<id>/` i porty 23 składników z HTTP w trzech środowiskach (`architektura-nexus.md`, załączniki „Konwencje API”, „Konwencja środowisk” oraz „Porty, konta i bazy 26 składników”) | danaco-official | tak |
| `free-without-ai.json` | jedna lista „Free bez AI”: pakiety zakazane, adresy i porty usług Premium (`architektura-nexus.md`, rozdział „Reguła „Free bez AI””) | danaco-official | tak |
| `shell-context.schema.json` | schemat `ShellContext` v1 odpowiedzi `shell/context` | danaco-official | tak |
| `shell-context/fixtures/` | pliki wzorcowe `ShellContext` v1: 6 poprawnych (Free, konto próbne, niepotwierdzone, Personal Premium, członek organizacji Business, `degraded: ["billing"]`) i odrzucane (`sub`, `org`, `picture`, `plan=premium` z `active=false`, adres `javascript:` i tak dalej) | danaco-official | tak |
| `native/native-modules.schema.json` | schemat ładunku podpisanej listy modułów natywnych `GET /api/home/v1/native/modules` (dokument klientów mobilnych i desktop, rozdział „Lista modułów i paczki modułów”) | danaco-official | tak |
| `native/native-modules.example.json` | przykładowy ładunek listy modułów (aplikacja Free i usługa Premium) | danaco-official | tak |
| `app-registry.schema.json` | schemat rejestru aplikacji `apps.<etap>.json` (`#/$defs/wpis`) i manifestu repozytorium `app.manifest.json` (`#/$defs/manifest`), `architektura-nexus.md`, załącznik „Rejestr aplikacji” | danaco-official | tak |
| `examples/apps.json` | przykład rejestru 20 aplikacji (Home, 10 Free, 9 Premium), wszystkie `planned`; wzorzec przed pierwszą budową główną | danaco-official | tak |
| `examples/app.manifest.json` | szablon manifestu repozytorium z interfejsem (wypełniony dla Nexus Mail) | danaco-official | tak |
| `urls.schema.json` | schemat plików adresów etapu `urls.<etap>.json`: `issuer`, `website`, `apps.<id>`, `hosting.builder` (symbole `{wystawca}`, `{witryna}`, `{home}`, `{app:<id>}`, `{hosting:builder}`) | danaco-official | tak |
| `examples/urls-subdomains/` | `urls.production.json` i `urls.preview.json` wariantu poddomen | danaco-official | tak |
| `examples/urls-paths/` | `urls.production.json` i `urls.preview.json` wariantu ścieżek (zapis rozważanego wariantu) | danaco-official | tak |
| `extensions/premium-extensions.schema.json` | schemat `extensions/premium.json` aplikacji Free i Nexus Home: punkty rozszerzeń Premium (`architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”) | danaco-official | tak |
| `extensions/extensions.schema.json` | schemat `extensions.json` usługi Premium: rejestracja działań dla punktów (`architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”) | danaco-official | tak |
| `examples/premium-extensions.mail.json` | przykładowa deklaracja 5 punktów Nexus Mail (architektura-mail.md, rozdział „Punkty rozszerzeń Premium”) | danaco-official | tak |
| `examples/premium-extensions.<id>.json` | wzorcowe deklaracje punktów Premium 10 aplikacji Free (`mail`, `one`, `cloud`, `photos`, `calendar`, `contacts`, `password`, `wallet`, `chat`, `search`; razem 50 punktów) i Nexus Home (`home.dashboard.agent`), według rozdziałów „Punkty rozszerzeń Premium” architektur aplikacji | danaco-official | tak |
| `examples/premium-targets.json` | lista celów usług Premium wygenerowana z `examples/apps.json` poleceniem `nexus-contract premium-targets`; wzorzec przed pierwszą budową główną | danaco-official | tak |
| `extensions/premium-targets.schema.json` | schemat `premium-targets.json` (hosty, ścieżki bazowe i prefiksy tras 9 usług Premium) | danaco-official | tak |
| `extensions/fixtures/` | pliki wzorcowe poprawnych i niepoprawnych deklaracji punktów Premium | danaco-official | tak |
| `extensions/README.md` | opis katalogu schematów rozszerzeń | danaco-official | tak |
| `extensions/extensions-registry.schema.json` | schemat rejestru rozszerzeń `registry/extensions.json` składanego przez budowę główną (`architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”) | danaco-official | tak |
| `extensions/funnel-catalog.schema.json` | schemat katalogu punktów styku lejka Free do Premium (dokument „Cennik i lejek”, rozdział „Punkty styku w aplikacjach”) | danaco-official | tak |
| `examples/README.md`, `native/README.md`, `shell-context/README.md` | opisy katalogów | danaco-official | tak |
| `examples/extensions.agent.json` | przykładowa rejestracja działań Agenta Nexus dla punktów Nexus Mail | danaco-official | tak |
| `retired-names.txt` | wzorce nazw wycofanych (`architektura-nexus.md`, rozdział „Kontrola zgodności dokumentacji i kodu”), jedno wyrażenie na wiersz | danaco-official | tak |
| `retired-names-exceptions.txt` | wyjątki kontroli nazw wycofanych: pliki blokad, negatywne materiały testów, liczby bez związku z portami | danaco-official | tak |


## Sprzątanie
Zawartość zarządzana przez git.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

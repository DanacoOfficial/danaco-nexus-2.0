# umowy/contracts

## Cel
Kontrakty wspólne ekosystemu Nexus 2.0 w postaci danych: katalog typów błędów, schematy zdarzeń, trasy, lista „Free bez AI”, schemat kontekstu powłoki wraz z plikami wzorcowymi, schematy rejestru aplikacji, adresów etapu i rozszerzeń Premium oraz wzorce nazw wycofanych. Źródło dla bibliotek `nexus-api-contracts` i `@nexus/api-contracts` oraz dla kontroli jakości.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `problems.json` | katalog 19 typów błędów RFC 9457 (`architektura-nexus.md` zał. A.2) | krok `platforma.K01` | tak |
| `events/` | koperta, pola zakazane, rejestr typów `registry.json` i schematy `<typ>.v1.json` zdarzeń fundamentu (zał. A.5, A.6) i aplikacji Free | kroki `platforma.K01`, `r04.R01`, `r04.R02` | tak |
| `routes.json` | prefiksy `/api/<id>/` i porty 23 składników z HTTP w trzech środowiskach (zał. A.1.1, A.12, B) | krok `platforma.K01` | tak |
| `free-without-ai.json` | jedna lista „Free bez AI”: pakiety zakazane, adresy i porty warstwy 3 (rozdz. 4) | krok `platforma.K01` | tak |
| `shell-context.schema.json` | schemat `ShellContext` v1 odpowiedzi `shell/context` | kroki `platforma.K01`, `design.18` | tak |
| `shell-context/fixtures/` | pliki wzorcowe `ShellContext` v1: 6 poprawnych (Free, konto próbne, niepotwierdzone, Personal Premium, członek organizacji Business, `degraded: ["billing"]`) i odrzucane (`sub`, `org`, `picture`, `plan=premium` z `active=false`, adres `javascript:` itd.) | krok `design.18` | tak |
| `native/native-modules.schema.json` | schemat ładunku podpisanej listy modułów natywnych `GET /api/home/v1/native/modules` (`solutions/09-r09.md` rozdz. 5.2) | krok `r09.14` | tak |
| `native/native-modules.example.json` | przykładowy ładunek listy modułów (aplikacja Free i usługa Premium) | krok `r09.14` | tak |
| `app-registry.schema.json` | schemat rejestru aplikacji `apps.<etap>.json` (`#/$defs/wpis`) i manifestu repozytorium `app.manifest.json` (`#/$defs/manifest`), zał. A.9 | krok `platforma.K02` | tak |
| `examples/apps.json` | przykład rejestru 20 aplikacji (Home, 10 Free, 9 Premium), wszystkie `planned`; wzorzec przed pierwszą budową główną | krok `platforma.K02` | tak |
| `examples/app.manifest.json` | szablon manifestu repozytorium z interfejsem (wypełniony dla Nexus Mail) | krok `platforma.K02` | tak |
| `app-registry.example.json` | dowiązanie do `examples/apps.json` (nazwa używana w `architektura-platforma.md` W 2.7.3) | krok `platforma.K02` | tak |
| `urls.schema.json` | schemat plików adresów etapu `urls.<etap>.json`: `issuer`, `website`, `apps.<id>`, `hosting.builder` (symbole `{wystawca}`, `{witryna}`, `{home}`, `{app:<id>}`, `{hosting:builder}`) | krok `platforma.K02` | tak |
| `examples/urls-subdomains/` | `urls.production.json` i `urls.preview.json` wariantu poddomen (decyzja 04.10.2026) | krok `platforma.K02` | tak |
| `examples/urls-paths/` | `urls.production.json` i `urls.preview.json` wariantu ścieżek (zapis rozważanego wariantu) | krok `platforma.K02` | tak |
| `extensions/premium-extensions.schema.json` | schemat `extensions/premium.json` aplikacji Free i Nexus Home: punkty rozszerzeń Premium (zał. A.8) | krok `platforma.K02` | tak |
| `extensions/extensions.schema.json` | schemat `extensions.json` usługi Premium: rejestracja działań dla punktów (zał. A.8) | krok `platforma.K02` | tak |
| `examples/premium-extensions.mail.json` | przykładowa deklaracja 5 punktów Nexus Mail (architektura-mail.md rozdz. 8) | krok `platforma.K02` | tak |
| `examples/premium-extensions.<id>.json` | wzorcowe deklaracje punktów Premium 10 aplikacji Free (`mail`, `one`, `cloud`, `photos`, `calendar`, `contacts`, `password`, `wallet`, `chat`, `search`; razem 50 punktów) i Nexus Home (`home.dashboard.agent`), wg rozdziałów „Punkty rozszerzeń Premium” architektur aplikacji | krok `r04.K01` | tak |
| `examples/premium-targets.json` | lista celów warstwy 3 wygenerowana z `examples/apps.json` poleceniem `nexus-contract premium-targets`; wzorzec przed pierwszą budową główną | krok `r04.K01` | tak |
| `extensions/premium-targets.schema.json` | schemat `premium-targets.json` (hosty, ścieżki bazowe i prefiksy tras 9 usług Premium) | krok `r04.K01` | tak |
| `extensions/fixtures/` | pliki wzorcowe poprawnych i niepoprawnych deklaracji punktów Premium | krok `r04.K01` | tak |
| `extensions/README.md` | opis katalogu schematów rozszerzeń | krok `r04.K01` | tak |
| `extensions/extensions-registry.schema.json` | schemat rejestru rozszerzeń `registry/extensions.json` składanego przez budowę główną (zał. A.8) | krok `r04.K06` | tak |
| `extensions/funnel-catalog.schema.json` | schemat katalogu punktów styku lejka Free do Premium (`solutions/14-r14.md` rozdz. 6.4) | krok `r04.K06` | tak |
| `examples/README.md`, `native/README.md`, `shell-context/README.md` | opisy katalogów | budowa Nexus 2.0 | tak |
| `examples/extensions.agent.json` | przykładowa rejestracja działań Agenta Nexus dla punktów Nexus Mail | krok `platforma.K02` | tak |
| `retired-names.txt` | wzorce nazw wycofanych (rozdz. 18), jedno wyrażenie na wiersz | krok `platforma.E27` | tak |
| `retired-names-exceptions.txt` | wyjątki kontroli nazw wycofanych: pliki blokad, negatywne materiały testów, liczby bez związku z portami | krok `platforma.E27` | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

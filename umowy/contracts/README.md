# umowy/contracts

## Cel
Kontrakty wspólne ekosystemu Nexus 2.0 w postaci danych: katalog typów błędów, schematy zdarzeń, trasy, lista „Free bez AI”, schemat kontekstu powłoki wraz z plikami wzorcowymi, schematy rejestru aplikacji, adresów etapu i rozszerzeń Premium oraz wzorce nazw wycofanych. Źródło dla bibliotek `nexus-api-contracts` i `@nexus/api-contracts` oraz dla kontroli jakości.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `problems.json` | katalog 19 typów błędów RFC 9457 (`architektura-nexus.md`, załącznik „Katalog typów błędów (RFC 9457)”) | krok kontraktów wspólnych platformy | tak |
| `events/` | koperta, pola zakazane, rejestr typów `registry.json` i schematy `<typ>.v1.json` zdarzeń fundamentu (`architektura-nexus.md`, załączniki „Koperta zdarzeń i publikacja” oraz „Katalog zdarzeń fundamentu”) i aplikacji Free | kroki kontraktów wspólnych platformy oraz schematów koperty i rejestru typów zdarzeń | tak |
| `routes.json` | prefiksy `/api/<id>/` i porty 23 składników z HTTP w trzech środowiskach (`architektura-nexus.md`, załączniki „Konwencje API”, „Konwencja środowisk” oraz „Porty, konta i bazy 26 składników”) | krok kontraktów wspólnych platformy | tak |
| `free-without-ai.json` | jedna lista „Free bez AI”: pakiety zakazane, adresy i porty usług Premium (`architektura-nexus.md`, rozdział „Reguła „Free bez AI””) | krok kontraktów wspólnych platformy | tak |
| `shell-context.schema.json` | schemat `ShellContext` v1 odpowiedzi `shell/context` | kroki kontraktów wspólnych platformy oraz schematu kontekstu powłoki w planie systemu projektowego | tak |
| `shell-context/fixtures/` | pliki wzorcowe `ShellContext` v1: 6 poprawnych (Free, konto próbne, niepotwierdzone, Personal Premium, członek organizacji Business, `degraded: ["billing"]`) i odrzucane (`sub`, `org`, `picture`, `plan=premium` z `active=false`, adres `javascript:` itd.) | krok schematu kontekstu powłoki w planie systemu projektowego | tak |
| `native/native-modules.schema.json` | schemat ładunku podpisanej listy modułów natywnych `GET /api/home/v1/native/modules` (dokument klientów mobilnych i desktop, rozdział „Lista modułów i paczki modułów”) | krok pakietów kontraktowych klientów natywnych | tak |
| `native/native-modules.example.json` | przykładowy ładunek listy modułów (aplikacja Free i usługa Premium) | krok pakietów kontraktowych klientów natywnych | tak |
| `app-registry.schema.json` | schemat rejestru aplikacji `apps.<etap>.json` (`#/$defs/wpis`) i manifestu repozytorium `app.manifest.json` (`#/$defs/manifest`), `architektura-nexus.md`, załącznik „Rejestr aplikacji” | krok kontraktu rejestru aplikacji i adresów etapów | tak |
| `examples/apps.json` | przykład rejestru 20 aplikacji (Home, 10 Free, 9 Premium), wszystkie `planned`; wzorzec przed pierwszą budową główną | krok kontraktu rejestru aplikacji i adresów etapów | tak |
| `examples/app.manifest.json` | szablon manifestu repozytorium z interfejsem (wypełniony dla Nexus Mail) | krok kontraktu rejestru aplikacji i adresów etapów | tak |
| `app-registry.example.json` | dowiązanie do `examples/apps.json` (nazwa używana w `architektura-platforma.md`, część W, rozdział „Składanie ekosystemu”) | krok kontraktu rejestru aplikacji i adresów etapów | tak |
| `urls.schema.json` | schemat plików adresów etapu `urls.<etap>.json`: `issuer`, `website`, `apps.<id>`, `hosting.builder` (symbole `{wystawca}`, `{witryna}`, `{home}`, `{app:<id>}`, `{hosting:builder}`) | krok kontraktu rejestru aplikacji i adresów etapów | tak |
| `examples/urls-subdomains/` | `urls.production.json` i `urls.preview.json` wariantu poddomen (decyzja 04.10.2026) | krok kontraktu rejestru aplikacji i adresów etapów | tak |
| `examples/urls-paths/` | `urls.production.json` i `urls.preview.json` wariantu ścieżek (zapis rozważanego wariantu) | krok kontraktu rejestru aplikacji i adresów etapów | tak |
| `extensions/premium-extensions.schema.json` | schemat `extensions/premium.json` aplikacji Free i Nexus Home: punkty rozszerzeń Premium (`architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”) | krok kontraktu rejestru aplikacji i adresów etapów | tak |
| `extensions/extensions.schema.json` | schemat `extensions.json` usługi Premium: rejestracja działań dla punktów (`architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”) | krok kontraktu rejestru aplikacji i adresów etapów | tak |
| `examples/premium-extensions.mail.json` | przykładowa deklaracja 5 punktów Nexus Mail (architektura-mail.md, rozdział „Punkty rozszerzeń Premium”) | krok kontraktu rejestru aplikacji i adresów etapów | tak |
| `examples/premium-extensions.<id>.json` | wzorcowe deklaracje punktów Premium 10 aplikacji Free (`mail`, `one`, `cloud`, `photos`, `calendar`, `contacts`, `password`, `wallet`, `chat`, `search`; razem 50 punktów) i Nexus Home (`home.dashboard.agent`), wg rozdziałów „Punkty rozszerzeń Premium” architektur aplikacji | krok schematu deklaracji rozszerzeń Premium i generatora listy celów | tak |
| `examples/premium-targets.json` | lista celów usług Premium wygenerowana z `examples/apps.json` poleceniem `nexus-contract premium-targets`; wzorzec przed pierwszą budową główną | krok schematu deklaracji rozszerzeń Premium i generatora listy celów | tak |
| `extensions/premium-targets.schema.json` | schemat `premium-targets.json` (hosty, ścieżki bazowe i prefiksy tras 9 usług Premium) | krok schematu deklaracji rozszerzeń Premium i generatora listy celów | tak |
| `extensions/fixtures/` | pliki wzorcowe poprawnych i niepoprawnych deklaracji punktów Premium | krok schematu deklaracji rozszerzeń Premium i generatora listy celów | tak |
| `extensions/README.md` | opis katalogu schematów rozszerzeń | krok schematu deklaracji rozszerzeń Premium i generatora listy celów | tak |
| `extensions/extensions-registry.schema.json` | schemat rejestru rozszerzeń `registry/extensions.json` składanego przez budowę główną (`architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”) | krok poleceń `validate-manifest` i `build-registry` | tak |
| `extensions/funnel-catalog.schema.json` | schemat katalogu punktów styku lejka Free do Premium (dokument „Cennik i lejek”, rozdział „Punkty styku w aplikacjach”) | krok poleceń `validate-manifest` i `build-registry` | tak |
| `examples/README.md`, `native/README.md`, `shell-context/README.md` | opisy katalogów | budowa Nexus 2.0 | tak |
| `examples/extensions.agent.json` | przykładowa rejestracja działań Agenta Nexus dla punktów Nexus Mail | krok kontraktu rejestru aplikacji i adresów etapów | tak |
| `retired-names.txt` | wzorce nazw wycofanych (`architektura-nexus.md`, rozdział „Kontrola zgodności dokumentacji i kodu”), jedno wyrażenie na wiersz | krok kontroli nazw wycofanych | tak |
| `retired-names-exceptions.txt` | wyjątki kontroli nazw wycofanych: pliki blokad, negatywne materiały testów, liczby bez związku z portami | krok kontroli nazw wycofanych | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

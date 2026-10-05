# nexus-platform/contracts

## Cel
Kontrakty wspólne ekosystemu Nexus 2.0 w postaci danych: katalog typów błędów, schematy zdarzeń, trasy, lista „Free bez AI”, schemat kontekstu powłoki, schematy rejestru aplikacji, adresów etapu i rozszerzeń Premium oraz wzorce nazw wycofanych. Źródło dla bibliotek `nexus-api-contracts` i `@nexus/api-contracts` oraz dla bramki.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `problemy.json` | katalog 19 typów błędów RFC 9457 (`architektura-nexus.md` zał. A.2) | krok `platforma.K01` | tak |
| `zdarzenia/` | koperta, pola zakazane, rejestr typów `registry.json` i schematy `<typ>.v1.json` zdarzeń fundamentu (zał. A.5, A.6) i aplikacji Free | kroki `platforma.K01`, `r04.R01`, `r04.R02` | tak |
| `trasy.json` | prefiksy `/api/<id>/` i porty 23 składników z HTTP w trzech środowiskach (zał. A.1.1, A.12, B) | krok `platforma.K01` | tak |
| `free-bez-ai.json` | jedna lista „Free bez AI”: pakiety zakazane, adresy i porty warstwy 3 (rozdz. 4) | krok `platforma.K01` | tak |
| `shell-context.schema.json` | schemat `ShellContext` v1 odpowiedzi `shell/context` | krok `platforma.K01` | tak |
| `rejestr-aplikacji.schema.json` | schemat rejestru aplikacji `apps.<etap>.json` (`#/$defs/wpis`) i manifestu repozytorium `app.manifest.json` (`#/$defs/manifest`), zał. A.9 | krok `platforma.K02` | tak |
| `przyklady/apps.json` | przykład rejestru 20 aplikacji (Home, 10 Free, 9 Premium), wszystkie `planned`; wzorzec przed pierwszą budową główną | krok `platforma.K02` | tak |
| `przyklady/app.manifest.json` | szablon manifestu repozytorium z interfejsem (wypełniony dla Nexus Mail) | krok `platforma.K02` | tak |
| `rejestr-aplikacji.przyklad.json` | dowiązanie do `przyklady/apps.json` (nazwa używana w `architektura-platforma.md` W 2.7.3) | krok `platforma.K02` | tak |
| `urls.schema.json` | schemat plików adresów etapu `urls.<etap>.json`: `issuer`, `website`, `apps.<id>`, `hosting.builder` (symbole `{wystawca}`, `{witryna}`, `{home}`, `{app:<id>}`, `{hosting:builder}`) | krok `platforma.K02` | tak |
| `przyklady/adresy-poddomeny/` | `urls.production.json` i `urls.preview.json` wariantu poddomen (decyzja 04.10.2026) | krok `platforma.K02` | tak |
| `przyklady/adresy-sciezki/` | `urls.production.json` i `urls.preview.json` wariantu ścieżek (zapis rozważanego wariantu) | krok `platforma.K02` | tak |
| `rozszerzenia/premium-extensions.schema.json` | schemat `extensions/premium.json` aplikacji Free i Nexus Home: punkty rozszerzeń Premium (zał. A.8) | krok `platforma.K02` | tak |
| `rozszerzenia/rozszerzenia.schema.json` | schemat `extensions.json` usługi Premium: rejestracja działań dla punktów (zał. A.8) | krok `platforma.K02` | tak |
| `przyklady/premium-extensions.mail.json` | przykładowa deklaracja 5 punktów Nexus Mail (architektura-mail.md rozdz. 8) | krok `platforma.K02` | tak |
| `przyklady/premium-extensions.<id>.json` | wzorcowe deklaracje punktów Premium 10 aplikacji Free (`mail`, `one`, `cloud`, `photos`, `calendar`, `contacts`, `password`, `wallet`, `chat`, `search`; razem 50 punktów) i Nexus Home (`home.dashboard.agent`), wg rozdziałów „Punkty rozszerzeń Premium” architektur aplikacji | krok `r04.K01` | tak |
| `przyklady/premium-targets.json` | lista celów warstwy 3 wygenerowana z `przyklady/apps.json` poleceniem `nexus-contract premium-targets`; wzorzec przed pierwszą budową główną | krok `r04.K01` | tak |
| `rozszerzenia/premium-targets.schema.json` | schemat `premium-targets.json` (hosty, ścieżki bazowe i prefiksy tras 9 usług Premium) | krok `r04.K01` | tak |
| `rozszerzenia/fixtures/` | pliki wzorcowe poprawnych i niepoprawnych deklaracji punktów Premium | krok `r04.K01` | tak |
| `przyklady/rozszerzenia.agent.json` | przykładowa rejestracja działań Agenta Nexus dla punktów Nexus Mail | krok `platforma.K02` | tak |
| `wycofane-nazwy.txt` | wzorce nazw wycofanych (rozdz. 18), jedno wyrażenie na wiersz | krok `platforma.E27` | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

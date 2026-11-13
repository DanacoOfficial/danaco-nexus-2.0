# platforma/apps/server

## Cel
Wartości serwera, sekrety składników (zapis, rotacja, kontrola, `LoadCredential`) oraz instalator: programy z przypiętymi sumami SHA-256, konta i grupy usług z rejestru, katalogi gniazd (`tmpfiles.d`) i parametry jądra (`sysctl`).

## Kto korzysta
Renderery z `apps/services/`, instalator serwera, `doctor` (kontrole `sekrety` i `sumy programów`), właściciel serwera przy zakładaniu i rotacji sekretów, kroki „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/”, „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć”, „Jednostki runnerów jednorazowych z limitami” oraz „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)”.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Szkielet nexus-platform” | tak |
| `__init__.py` | oznaczenie pakietu | krok „Sekrety” | tak |
| `secrets.py` | polecenie `python -m server.secrets`: `zaloz`, `rotuj` (z `--generuj` dla kluczy klientów usług), `usun` (koniec okresu nakładania), `sprawdz`, `poswiadczenia`, `przenies`; od kroku „Miejsca klucza podpisu i tokenów” także miejsca potoku (`pipeline`, `releases` zamiast ID składnika) i `przygotuj-pipeline`; zapis tylko jako root, restart składnika po zapisie, kody wyjścia 2, 3, 4, 5 | kroki „Sekrety”, „Miejsca klucza podpisu i tokenów” oraz „Sekrety (manifest deploy/sekrety.json, LoadCredential w jednostkach, runbook rotacji)” | tak |
| `secrets_manifest.py` | manifest nazw sekretów z rejestru: ścieżki w `/etc/danaco/secrets/danaco-nexus-2.0/<production|test|staging>/<id>/secrets/` (poza projektem), właściciele plików, okresy rotacji | krok „Sekrety” | tak |
| `secrets_write.py` | zapis atomowy pliku 0600 w katalogu 0700 przy `umask 077`, filtr znaków `$`, `` ` ``, `\`, `"` | krok „Sekrety” | tak |
| `secrets_check.py` | kontrola `sekrety`: obecność nazw, prawa, właściciel, wiek, plik poza manifestem, sekret w `.env` | krok „Sekrety” | tak |
| `secrets_pipeline.py` | miejsca klucza podpisu wydań i tokenów potoku pod `/etc/danaco/secrets/danaco-nexus-2.0/`: `pipeline/secrets/` (0700 `nexus-pipeline`), `runners/release-secrets/` (0700 `nexus-releases`, klucze podpisu klientów), klucz publiczny `pipeline/release-signing.pub` (0644 root); przygotowanie katalogów, zapis i kontrola (manifest w `secrets_manifest.py`) | krok „Miejsca klucza podpisu i tokenów” | tak |
| `secrets_patterns.py` | wzorce wartości z `deploy/secrets.json` bieżącego wydania składnika | krok „Sekrety (manifest deploy/sekrety.json, LoadCredential w jednostkach, runbook rotacji)” | tak |
| `secrets_restart.py` | restart `target` składnika bez `sudo` i czekanie na `GET /health/ready` po zmianie sekretu | krok „Sekrety (manifest deploy/sekrety.json, LoadCredential w jednostkach, runbook rotacji)” | tak |
| `secrets_migrate.py` | przeniesienie plików z `produkcja/konfiguracja` obecnego systemu (domyślnie sam plan) | krok „Sekrety” | tak |
| `service_keys.py` | generowanie klucza ES256 klienta usługi bez wypisywania klucza prywatnego | krok „Sekrety” | tak |
| `credentials.py` | wiersze `LoadCredential=` jednostek systemd z manifestu sekretów | krok „Sekrety” | tak |
| `programs.lock.json` | 16 programów usług: wersja, adres HTTPS, rozmiar, SHA-256, format, katalog `/danaco-nexus/danaco-services/<program>/<wersja>` | krok „serwer/: programy z przypiętymi sumami” | tak |
| `programs.py` | wczytanie i walidacja pliku blokady | krok „serwer/: programy z przypiętymi sumami” | tak |
| `install.py` | `python -m server.install programy\|konta\|ustawienia\|potok\|registry\|environments`; suma sprawdzana przed rozpakowaniem (kod 3) | krok „serwer/: programy z przypiętymi sumami” | tak |
| `archive.py` | rozpakowanie tar i zip bez wyjścia poza katalog docelowy | krok „serwer/: programy z przypiętymi sumami” | tak |
| `program_checksums.py` | `python -m server.program_checksums`: sumy zainstalowanych plików względem znacznika i blokady | krok „serwer/: programy z przypiętymi sumami” | tak |
| `accounts.py` | plan kont i grup z rejestru, rozbieżności, polecenia `groupadd`, `useradd`, `usermod` | krok „serwer/: programy z przypiętymi sumami” | tak |
| `system_settings.py` | render `tmpfiles.d` gniazd i `sysctl` (`90-danaco-nexus.conf`) | krok „serwer/: programy z przypiętymi sumami” | tak |
| `valkey_acl.py` | `python -m server.valkey_acl hasla\|render\|kontrola\|zaladuj`: hasła użytkowników Valkey, `users.acl` ze skrótów haseł, kontrola `valkey acl`, `ACL LOAD` | krok „Valkey z ACL na środowisko” | tak |
| `valkey_acl_check.py` | kontrola `valkey acl`: `default` wyłączony, prefiksy kluczy i kanałów, skróty haseł, prawa gniazda, `NOAUTH` na `PING` | krok „Valkey z ACL na środowisko” | tak |
| `valkey_client.py` | minimalny klient RESP2 przez gniazdo uniksowe (hasło tylko przez AUTH) | krok „Valkey z ACL na środowisko” | tak |
| `values-valkey-production.env`, `values-valkey-staging.env` | wartości szablonu `apps/services/templates/valkey-ecosystem/valkey.conf.template` instancji wspólnych | krok „Valkey z ACL na środowisko” | tak |
| `event_bus_acl.py` | `python -m server.event_bus_acl passwords\|render\|check\|load`: hasła, `users.acl` szyny zdarzeń, kontrola, `ACL LOAD` | krok „Instancje szyny” | tak |
| `event_bus_check.py` | kontrola „szyna zdarzeń”: plik ACL względem rejestru typów, prawa gniazda, `CONFIG GET`, skuteczne uprawnienia przez `ACL DRYRUN`; polecenie `python -m server.event_bus_check --environment production\|test\|staging` | krok „Instancje szyny” | tak |
| `event_bus_paths.py` | ścieżki instancji szyny: `users.acl`, hasło administratora, gniazdo | krok „Instancje szyny” | tak |
| `values-valkey-events-production.env`, `values-valkey-events-staging.env` | wartości szablonów `apps/services/templates/valkey-events/` instancji szyny | krok „Instancje szyny” | tak |
| `qdrant.py` | `python -m server.qdrant key create\|token issue\|check`: klucz administratora instancji, token JWT składnika `memory`, kontrola `qdrant` | krok „Qdrant przedsionków 6345 i tokeny” | tak |
| `qdrant_tokens.py` | klucz administratora, JWT HS256 z dostępem `rw` do nazwanych kolekcji środowiska, prefiksy kolekcji (`nexus_`, `test_`, `staging_` + `<id>_`) | krok „Qdrant przedsionków 6345 i tokeny” | tak |
| `qdrant_check.py` | kontrola `qdrant`: 401 bez klucza, prawa klucza, zakres i termin tokenu, 403 na kolekcjach innych środowisk, odrzucenie tokenu przez drugą instancję | krok „Qdrant przedsionków 6345 i tokeny” | tak |
| `qdrant_client.py` | minimalny klient HTTP Qdranta na pętli zwrotnej | krok „Qdrant przedsionków 6345 i tokeny” | tak |
| `values-qdrant-production.env`, `values-qdrant-staging.env` | wartości szablonu `apps/services/templates/qdrant-ecosystem/config.yaml.template` (porty 6355/6356 i 6345/6346) | krok „Qdrant przedsionków 6345 i tokeny” | tak |
| `values-units-staging.env` | wartości szablonów `apps/services/templates/ecosystem-units/` (konto `danaco-nexus-platform-test`, katalogi staging, programy) | krok „Qdrant przedsionków 6345 i tokeny” | tak |
| `database.py` | `python -m server.database render\|create\|check`: `pg_hba.conf` i `pg_ident.conf` z rejestru, role i bazy składnika, kontrola `rola bazy` | krok „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)” | tak |
| `database_clusters.py` | klastry PostgreSQL produkcji (5436) i przedsionków (5434), bazy składników z rejestru | krok „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)” | tak |
| `ci_cluster.py` | klaster testowy CI (port 5435): `pg_hba.conf`, `pg_ident.conf`, rola `nexus_ci` z `CREATEDB`, SQL sprzątania baz starszych niż 6 godzin | krok „Klaster PostgreSQL testowy CI” | tak |
| `ci_cluster_ops.py` | inicjalizacja danych klastra CI (`initdb`), zapis konfiguracji, rola, kontrola | krok „Klaster PostgreSQL testowy CI” | tak |
| `ci_cluster_command.py` | `python -m server.ci_cluster_command render\|prepare\|role\|cleanup\|check` | krok „Klaster PostgreSQL testowy CI” | tak |
| `database_access.py` | render `pg_hba.conf` i `pg_ident.conf` (mapa konto → rola, brak wpisu = odmowa) | krok „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)” | tak |
| `database_sql.py` | zakładanie ról i baz bez superużytkownika, schemat `app`, prawa DML dla roli aplikacji i DDL dla roli migracji | krok „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)” | tak |
| `database_psql.py` | wywołania `psql` przez gniazdo uniksowe | krok „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)” | tak |
| `database_check.py` | kontrola `rola bazy`: superużytkownicy, uprawnienia, role i bazy poza rejestrem, reguły `pg_hba` | krok „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)” | tak |
| `values-postgres-production.env` | wartości szablonu jednostki klastra PostgreSQL produkcji Nexusa 2.0 (port 5436, bez sekretów) | porządki platformy | tak |
| `values-indeks-python.env` | wartości szablonu jednostki indeksu pakietów Pythona (127.0.0.1:4874) | krok „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)” | tak |
| `values-postgres-staging.env` | wartości szablonu jednostki klastra PostgreSQL przedsionków (bez sekretów) | krok „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)” | tak |
| `values-postgres-ci.env` | wartości szablonów jednostek klastra PostgreSQL testowego CI (bez sekretów) | krok „Klaster PostgreSQL testowy CI” | tak |
| `environments_layout.py` | katalogi aplikacji `nexus-<aplikacja>/{wersje,przedsionek,produkcja,przywracanie}` (rozstrzygnięcia „Układ projektu i repozytoriów Nexus 2.0” oraz „Wydanie całej aplikacji”) | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |
| `environments_command.py` | podpolecenie `environments` instalatora | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |
| `pipeline/` | konta potoku i kont kontroli jakości, sudoers, tabela nftables, katalogi rejestru wydań i skrzynka przyjęć (opis w `pipeline/README.md`) | kroki „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć”, „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki” oraz „Artefakt i rejestr” | tak |
| `errors.py` | wyjątki i kody wyjścia (1 błąd, 2 argumenty i blokada, 3 suma) | krok „serwer/: programy z przypiętymi sumami” | tak |

## Polecenia
- `python -m server.install programy [program …] [--korzen KATALOG] [--archiwum NAZWA=PLIK]` pobiera archiwum, sprawdza rozmiar i SHA-256, dopiero potem rozpakowuje w katalogu tymczasowym obok celu i przenosi go jednym `rename(2)`; w katalogu programu zapisuje `.sumy-programu.json` (suma archiwum i sumy plików).
- `python -m server.install konta [--wykonaj]` bez `--wykonaj` wypisuje polecenia i niczego nie zmienia; z `--wykonaj` wymaga roota i odmawia przy konflikcie UID, GID lub członków grup gniazd.
- `python -m server.install potok [--wykonaj]` zakłada konta potoku (UID 1400–1405), sudoers `danaco-nexus-pipeline` i tabelę nftables runnerów `danaco-nexus-runners.nft` (root).
- `python -m server.install registry [--wykonaj]` zakłada katalogi rejestru wydań i skrzynki przyjęć pod `/danaco-nexus/danaco-projects/danaco-nexus-2.0`, dziennik zdarzeń tylko do dopisywania i jednostki przyjęcia `danaco-nexus-2-releases-intake*` (root).
- `python -m server.install environments [--korzen KATALOG] [--wykonaj]` zakłada w każdym z 16 elementów aplikacji `wersje/` (`nexus-pipeline`), `przedsionek/` i `produkcja/` z `konfiguracja/` i `dane/` oraz `przywracanie/` (root 0755, bez ACL); bez `--wykonaj` tylko wypisuje plan.
- `python -m server.install ustawienia [--katalog-etc /etc] [--aktywuj]` zapisuje `tmpfiles.d/danaco-nexus-sockets.conf` i `sysctl.d/90-danaco-nexus.conf`.
- `python -m server.program_checksums` kończy się kodem 1 przy rozbieżności; niezainstalowane programy są tylko wymienione.

- `python -m server.database render [--cluster production|staging] --to KATALOG [--check]` zapisuje `pg_hba.conf` i `pg_ident.conf` (0640) z rejestru; z `--check` niczego nie zapisuje i kończy się kodem 1 przy różnicy.
- `python -m server.database create ID --environment ŚRODOWISKO [--no-sudo]` zakłada role (`LOGIN NOSUPERUSER`, bez `CREATEDB`, `CREATEROLE`, `REPLICATION`, `BYPASSRLS`), bazę, prawa połączenia i schemat `app`; ponowne wywołanie niczego nie psuje.
- `python -m server.database check [--cluster …] [--no-sudo]` to kontrola `rola bazy` (kod 1 przy problemie).

- `python -m server.valkey_acl hasla INSTANCJA [--wykonaj]` zakłada brakujące hasła (48 znaków szesnastkowych): użytkowników z `/etc/danaco/secrets/danaco-nexus-2.0/<środowisko>/<id>/secrets/valkey-haslo` i administratora instancji z `/etc/danaco/secrets/danaco-nexus-2.0/<production|staging>/shared/secrets/valkey-admin`; istniejących nie zmienia. Instancje: `produkcja` (środowisko `produkcja`) i `przedsionki` (`test` i `przedsionek`).
- `python -m server.valkey_acl render INSTANCJA [-o PLIK] [--sprawdz] [--grupa GRUPA]` zapisuje `nexus-home/<produkcja|przedsionek>/dane/valkey/users.acl` (0640): `user default off`, administrator `nexus_admin` bez kluczy i kanałów (tylko `ACL LOAD`), użytkownik składnika z `~<prefiks><id>:*`, `&<prefiks><id>.*` i poleceniami `+@all -@admin -@dangerous`. W pliku są wyłącznie skróty SHA-256; plik nie może zawierać komentarzy (Valkey odrzuca taki plik przy starcie).
- `python -m server.valkey_acl kontrola INSTANCJA [--plik PLIK] [--gniazdo GNIAZDO]` to kontrola `valkey acl` (kod 1 przy problemie); z `--gniazdo` sprawdza też prawa gniazda (najwyżej 0770) i `NOAUTH` na `PING`.
- `python -m server.valkey_acl zaladuj INSTANCJA --gniazdo GNIAZDO` wykonuje `ACL LOAD` jako administrator. Rotacja hasła składnika: `server.secrets rotuj <id> valkey-haslo --srodowisko <srod>`, `render`, `zaladuj`, restart `target` składnika.
- Konfiguracja instancji: `python -m services.render konfiguracja apps/services/templates/valkey-ecosystem/valkey.conf.template -w apps/server/values-valkey-<production|staging>.env -o <valkey.conf>`. Jednostka `danaco-nexus-2-valkey-staging` (krok „Qdrant przedsionków 6345 i tokeny”) ładuje plik ACL; hasła składników czytają same składniki, serwer zna tylko skróty z `users.acl`.

- `python -m server.qdrant key create production|staging` zakłada klucz administratora instancji w `/etc/danaco/secrets/danaco-nexus-2.0/<production|staging>/shared/secrets/qdrant-api-key` (0600, root); istniejącego nie zastępuje, bo zmiana klucza unieważnia wszystkie tokeny instancji.
- `python -m server.qdrant token issue ID --environment produkcja|test|przedsionek [--collection NAZWA] [--port PORT]` wystawia token JWT składnika w `/etc/danaco/secrets/danaco-nexus-2.0/<środowisko>/<id>/secrets/qdrant-token`. Qdrant 1.19 nie przyjmuje wzorców nazw w tokenie i nie pozwala kolekcją z tokenu założyć nowej kolekcji, dlatego token obejmuje kolekcje istniejące na instancji z prefiksem środowiska oraz nazwy podane `--collection`; kolekcje zakłada platforma kluczem administratora. Ważność: okres rotacji (90 dni) i 14 dni zapasu.
- `python -m server.qdrant check [production|staging] [--port INSTANCJA=PORT]` to kontrola `qdrant` (kod 1 przy błędzie): `/collections` bez klucza daje 401, klucz administratora ma prawa 0600, token wymienia wyłącznie kolekcje swojego środowiska i nie wygasł, token dostaje 403 na kolekcjach pozostałych środowisk i jest odrzucany przez drugą instancję.
- Konfiguracja instancji Qdrant: `python -m services.render konfiguracja apps/services/templates/qdrant-ecosystem/config.yaml.template -w apps/server/values-qdrant-<production|staging>.env -o <config.yaml>`. Jednostki staging: `python -m services.render jednostki --szablony apps/services/templates/ecosystem-units --wartosci apps/server/values-units-staging.env --do <katalog>` daje `danaco-nexus-2-qdrant-staging.service` (klucz administratora przez `LoadCredential`) i `danaco-nexus-2-valkey-staging.service` (plik ACL z kroku „Valkey z ACL na środowisko”).

### Szyna zdarzeń (krok „Instancje szyny”)
- `python -m server.event_bus_acl passwords INSTANCE [--execute]` zakłada brakujące hasła składników (te same pliki `valkey-haslo` co w Valkey ekosystemu) i administratora szyny `/etc/danaco/secrets/danaco-nexus-2.0/<production|staging>/shared/secrets/valkey-events-admin`. `INSTANCE` to `production` albo `staging` (instancja `staging` obsługuje `test` i `przedsionek`).
- `python -m server.event_bus_acl render INSTANCE [-o PLIK] [--check] [--group GRUPA]` zapisuje `nexus-home/<produkcja|przedsionek>/dane/valkey-events/users.acl` (0640). Uprawnienia składnika wynikają z rejestru typów: `XADD` tylko do `nexus:events:<id>`, odczyt strumieni typów konsumowanych przez jego grupy, `XADD` do `nexus:events:dead:<grupa>`, `SET` na `nexus:dedup:<id>.*`; każde uprawnienie to osobny selektor ACL, bo klucze zwykłego użytkownika obowiązują dla wszystkich jego poleceń. Prefiks środowiska (`test:`, `staging:`) dostają użytkownicy instancji `staging`. Administrator `nexus_admin` ma tylko `ACL`, `PING`, `INFO` i `CONFIG GET`.
- `python -m server.event_bus_acl check INSTANCE [--file PLIK] [--socket GNIAZDO]` porównuje plik z rejestrem; z `--socket` sprawdza też prawa gniazda, `NOAUTH`, `CONFIG GET` (`appendonly`, `appendfsync`, `maxmemory-policy`, `port`, `maxmemory`) i macierz uprawnień przez `ACL DRYRUN`.
- `python -m server.event_bus_acl load INSTANCE [--socket GNIAZDO]` wykonuje `ACL LOAD` jako administrator szyny.
- `python -m server.event_bus_check --environment production|test|staging` to kontrola „szyna zdarzeń” dla `doctor` (kod 1 przy problemie); dla `test` i `staging` sprawdza instancję `staging`, ale tylko użytkowników danego środowiska.
- Konfiguracja i jednostka: `python -m services.render konfiguracja apps/services/templates/valkey-events/valkey-events.conf.template -w apps/server/values-valkey-events-<production|staging>.env -o <plik>` oraz to samo dla `valkey-events.service.template`.

## Wymiana wersji programu
Zmiana wersji to zmiana wpisu w `programs.lock.json`: nowy adres, rozmiar i SHA-256 obliczone z pobranego archiwum (przy sumie wydawcy — porównane z nią). Programu bez sumy wydawcy (`languagetool`) nie wolno przypiąć bez własnego obliczenia sumy.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

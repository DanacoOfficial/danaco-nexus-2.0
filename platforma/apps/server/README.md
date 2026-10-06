# nexus-platform/apps/server

## Cel
Wartości serwera, sekrety składników (zapis, rotacja, kontrola, `LoadCredential`) oraz instalator: programy z przypiętymi sumami SHA-256, konta i grupy usług z rejestru, katalogi gniazd (`tmpfiles.d`) i parametry jądra (`sysctl`).

## Kto korzysta
Renderery z `apps/services/`, instalator serwera, `doctor` (kontrole `sekrety` i `sumy programów`), właściciel serwera przy zakładaniu i rotacji sekretów, kroki `platforma.E28`, `E29`, `E31`, `E35`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E10` | tak |
| `values-ns341156.env` | wartości serwera ns341156 bez sekretów (UID, ścieżki, montowanie, programy) | krok `platforma.E10` | tak |
| `__init__.py` | oznaczenie pakietu | krok `platforma.E16` | tak |
| `secrets.py` | polecenie `python -m server.secrets`: `zaloz`, `rotuj` (z `--generuj` dla kluczy klientów usług), `usun` (koniec okresu nakładania), `sprawdz`, `poswiadczenia`, `przenies`; od kroku `platforma.E33` także miejsca potoku (`pipeline`, `runners`, `releases` zamiast ID składnika) i `przygotuj-pipeline`; zapis tylko jako root, restart składnika po zapisie, kody wyjścia 2, 3, 4, 5 | krok `platforma.E16`, `platforma.E33`, `platnosci.P14` | tak |
| `secrets_manifest.py` | manifest nazw sekretów z rejestru: ścieżki w `/etc/danaco/nexus-home/<production|test|staging>/<id>/secrets/` (poza projektem), właściciele plików, okresy rotacji | krok `platforma.E16` | tak |
| `secrets_write.py` | zapis atomowy pliku 0600 w katalogu 0700 przy `umask 077`, filtr znaków `$`, `` ` ``, `\`, `"` | krok `platforma.E16` | tak |
| `secrets_check.py` | kontrola `sekrety`: obecność nazw, prawa, właściciel, wiek, plik poza manifestem, sekret w `.env` | krok `platforma.E16` | tak |
| `secrets_pipeline.py` | miejsca klucza podpisu wydań i tokenów potoku pod `/etc/danaco/nexus-home/`: `pipeline/secrets/` (0700 `nexus-pipeline`), `runners/secrets/` (0700 root), `runners/release-secrets/` (0700 `nexus-releases`), klucz publiczny `pipeline/release-signing.pub` (0644 root); przygotowanie katalogów, zapis i kontrola (manifest w `secrets_manifest.py`) | krok `platforma.E33` | tak |
| `secrets_patterns.py` | wzorce wartości z `deploy/secrets.json` bieżącego wydania składnika | krok `platnosci.P14` | tak |
| `secrets_restart.py` | restart `target` składnika bez `sudo` i czekanie na `GET /health/ready` po zmianie sekretu | krok `platnosci.P14` | tak |
| `secrets_migrate.py` | przeniesienie plików z `produkcja/konfiguracja` obecnego systemu (domyślnie sam plan) | krok `platforma.E16` | tak |
| `service_keys.py` | generowanie klucza ES256 klienta usługi bez wypisywania klucza prywatnego | krok `platforma.E16` | tak |
| `credentials.py` | wiersze `LoadCredential=` jednostek systemd z manifestu sekretów | krok `platforma.E16` | tak |
| `programs.lock.json` | 17 programów usług: wersja, adres HTTPS, rozmiar, SHA-256, format, katalog `/danaco/uslugi/<program>/<wersja>` | krok `platforma.E11` | tak |
| `programs.py` | wczytanie i walidacja pliku blokady | krok `platforma.E11` | tak |
| `install.py` | `python -m server.install programy\|konta\|ustawienia\|potok\|registry\|environments`; suma sprawdzana przed rozpakowaniem (kod 3) | krok `platforma.E11` | tak |
| `archive.py` | rozpakowanie tar i zip bez wyjścia poza katalog docelowy | krok `platforma.E11` | tak |
| `program_checksums.py` | `python -m server.program_checksums`: sumy zainstalowanych plików względem znacznika i blokady | krok `platforma.E11` | tak |
| `accounts.py` | plan kont i grup z rejestru, rozbieżności, polecenia `groupadd`, `useradd`, `usermod` | krok `platforma.E11` | tak |
| `system_settings.py` | render `tmpfiles.d` gniazd i `sysctl` (`90-danaco-nexus.conf`) | krok `platforma.E11` | tak |
| `valkey_acl.py` | `python -m server.valkey_acl hasla\|render\|kontrola\|zaladuj`: hasła użytkowników Valkey, `users.acl` ze skrótów haseł, kontrola `valkey acl`, `ACL LOAD` | krok `platforma.E13` | tak |
| `valkey_acl_check.py` | kontrola `valkey acl`: `default` wyłączony, prefiksy kluczy i kanałów, skróty haseł, prawa gniazda, `NOAUTH` na `PING` | krok `platforma.E13` | tak |
| `valkey_client.py` | minimalny klient RESP2 przez gniazdo uniksowe (hasło tylko przez AUTH) | krok `platforma.E13` | tak |
| `values-valkey-production.env`, `values-valkey-staging.env` | wartości szablonu `apps/services/templates/valkey-ecosystem/valkey.conf.template` instancji wspólnych | krok `platforma.E13` | tak |
| `event_bus_acl.py` | `python -m server.event_bus_acl passwords\|render\|check\|load`: hasła, `users.acl` szyny zdarzeń, kontrola, `ACL LOAD` | krok `r04.R03` | tak |
| `event_bus_check.py` | kontrola „szyna zdarzeń”: plik ACL względem rejestru typów, prawa gniazda, `CONFIG GET`, skuteczne uprawnienia przez `ACL DRYRUN`; polecenie `python -m server.event_bus_check --environment production\|test\|staging` | krok `r04.R03` | tak |
| `event_bus_paths.py` | ścieżki instancji szyny: `users.acl`, hasło administratora, gniazdo | krok `r04.R03` | tak |
| `values-valkey-events-production.env`, `values-valkey-events-staging.env` | wartości szablonów `apps/services/templates/valkey-events/` instancji szyny | krok `r04.R03` | tak |
| `qdrant.py` | `python -m server.qdrant key create\|token issue\|check`: klucz administratora instancji, token JWT składnika `memory`, kontrola `qdrant` | krok `platforma.E14` | tak |
| `qdrant_tokens.py` | klucz administratora, JWT HS256 z dostępem `rw` do nazwanych kolekcji środowiska, prefiksy kolekcji (`nexus_`, `test_`, `staging_` + `<id>_`) | krok `platforma.E14` | tak |
| `qdrant_check.py` | kontrola `qdrant`: 401 bez klucza, prawa klucza, zakres i termin tokenu, 403 na kolekcjach innych środowisk, odrzucenie tokenu przez drugą instancję | krok `platforma.E14` | tak |
| `qdrant_client.py` | minimalny klient HTTP Qdranta na pętli zwrotnej | krok `platforma.E14` | tak |
| `values-qdrant-production.env`, `values-qdrant-staging.env` | wartości szablonu `apps/services/templates/qdrant-ecosystem/config.yaml.template` (porty 6335/6336 i 6345/6346) | krok `platforma.E14` | tak |
| `values-units-staging.env` | wartości szablonów `apps/services/templates/ecosystem-units/` (konto `nexus-platform-test`, katalogi staging, programy) | krok `platforma.E14` | tak |
| `database.py` | `python -m server.database render\|create\|check\|transfer`: `pg_hba.conf` i `pg_ident.conf` z rejestru, role i bazy składnika, kontrola `rola bazy`, przeniesienie baz przedsionka monolitu (domyślnie sam plan) | krok `platforma.E12` | tak |
| `database_clusters.py` | klastry PostgreSQL 5433 i 5434, bazy składników z rejestru, bazy monolitu przenoszone do klastra przedsionków | krok `platforma.E12` | tak |
| `ci_cluster.py` | klaster testowy CI (port 5435): `pg_hba.conf`, `pg_ident.conf`, rola `nexus_ci` z `CREATEDB`, SQL sprzątania baz starszych niż 6 godzin | krok `platforma.E32` | tak |
| `ci_cluster_ops.py` | inicjalizacja danych klastra CI (`initdb`), zapis konfiguracji, rola, kontrola | krok `platforma.E32` | tak |
| `ci_cluster_command.py` | `python -m server.ci_cluster_command render\|prepare\|role\|cleanup\|check` | krok `platforma.E32` | tak |
| `database_access.py` | render `pg_hba.conf` i `pg_ident.conf` (mapa konto → rola, brak wpisu = odmowa) | krok `platforma.E12` | tak |
| `database_sql.py` | zakładanie ról i baz bez superużytkownika, schemat `app`, prawa DML dla roli aplikacji i DDL dla roli migracji | krok `platforma.E12` | tak |
| `database_psql.py` | wywołania `psql` przez gniazdo uniksowe | krok `platforma.E12` | tak |
| `database_check.py` | kontrola `rola bazy`: superużytkownicy, uprawnienia, role i bazy poza rejestrem, reguły `pg_hba` | krok `platforma.E12` | tak |
| `database_transfer.py` | przeniesienie baz `nexus_przedsionek` i `nextcloud_test` między klastrami (`pg_dump`, `pg_restore`, porównanie liczby wierszy) | krok `platforma.E12` | tak |
| `values-postgres-staging.env` | wartości szablonu jednostki klastra PostgreSQL przedsionków (bez sekretów) | krok `platforma.E12` | tak |
| `values-postgres-ci.env` | wartości szablonów jednostek klastra PostgreSQL testowego CI (bez sekretów) | krok `platforma.E32` | tak |
| `environments_layout.py` | katalogi `environments/{production,test,staging}` (root 0755, bez ACL, bez zapisu dla `nexus-pipeline`) i ich opisy | krok `platforma.E28` | tak |
| `environments_command.py` | podpolecenie `environments` instalatora | krok `platforma.E28` | tak |
| `environments-docs/` | treść `README.md` katalogów środowisk (`production.md`, `test.md`, `staging.md`) | krok `platforma.E28` | tak |
| `apps/pipeline/` | konta potoku i runnerów, sudoers, tabela nftables (opis w `apps/pipeline/README.md`) | krok `platforma.E29` | tak |
| `errors.py` | wyjątki i kody wyjścia (1 błąd, 2 argumenty i blokada, 3 suma) | krok `platforma.E11` | tak |

## Polecenia
- `python -m server.install programy [program …] [--korzen KATALOG] [--archiwum NAZWA=PLIK]` pobiera archiwum, sprawdza rozmiar i SHA-256, dopiero potem rozpakowuje w katalogu tymczasowym obok celu i przenosi go jednym `rename(2)`; w katalogu programu zapisuje `.sumy-programu.json` (suma archiwum i sumy plików).
- `python -m server.install konta [--wykonaj]` bez `--wykonaj` wypisuje polecenia i niczego nie zmienia; z `--wykonaj` wymaga roota i odmawia przy konflikcie UID, GID lub członków grup gniazd.
- `python -m server.install potok [--wykonaj]` zakłada konta potoku (UID 1400–1405), sudoers `danaco-nexus-pipeline` i tabelę nftables runnerów `danaco-nexus-runners.nft` (root).
- `python -m server.install registry [--wykonaj]` zakłada katalogi rejestru wydań i skrzynki przyjęć pod `/danaco-projects/danaco-nexus-2.0`, dziennik zdarzeń tylko do dopisywania i jednostki przyjęcia `danaco-nexus-releases-intake*` (root).
- `python -m server.install environments [--korzen KATALOG] [--wykonaj]` ustawia katalogi `environments/production`, `test` i `staging` na roota 0755 bez ACL i zapisuje ich `README.md` (root); katalogów wewnątrz środowisk nie zmienia.
- `python -m server.install ustawienia [--katalog-etc /etc] [--aktywuj]` zapisuje `tmpfiles.d/danaco-nexus-sockets.conf` i `sysctl.d/90-danaco-nexus.conf`.
- `python -m server.program_checksums` kończy się kodem 1 przy rozbieżności; niezainstalowane programy są tylko wymienione.

- `python -m server.database render [--cluster production|staging] --to KATALOG [--check]` zapisuje `pg_hba.conf` i `pg_ident.conf` (0640) z rejestru; z `--check` niczego nie zapisuje i kończy się kodem 1 przy różnicy.
- `python -m server.database create ID --environment ŚRODOWISKO [--no-sudo]` zakłada role (`LOGIN NOSUPERUSER`, bez `CREATEDB`, `CREATEROLE`, `REPLICATION`, `BYPASSRLS`), bazę, prawa połączenia i schemat `app`; ponowne wywołanie niczego nie psuje.
- `python -m server.database check [--cluster …] [--no-sudo]` to kontrola `rola bazy` (kod 1 przy problemie).
- `python -m server.database transfer --source-socket-dir KATALOG --source-port PORT --source-role ROLA [--source-account KONTO] [--execute]` bez `--execute` wypisuje sam plan; z `--execute` odtwarza `nexus_przedsionek` i `nextcloud_test` w klastrze przedsionków i porównuje liczby wierszy. Źródło jest tylko czytane.

- `python -m server.valkey_acl hasla INSTANCJA [--wykonaj]` zakłada brakujące hasła (48 znaków szesnastkowych): użytkowników z `/etc/danaco/nexus-home/<środowisko>/<id>/secrets/valkey-haslo` i administratora instancji z `/etc/danaco/nexus-home/<production|staging>/shared/secrets/valkey-admin`; istniejących nie zmienia. Instancje: `produkcja` (środowisko `produkcja`) i `przedsionki` (`test` i `przedsionek`).
- `python -m server.valkey_acl render INSTANCJA [-o PLIK] [--sprawdz] [--grupa GRUPA]` zapisuje `environments/<production|staging>/shared/valkey/users.acl` (0640): `user default off`, administrator `nexus_admin` bez kluczy i kanałów (tylko `ACL LOAD`), użytkownik składnika z `~<prefiks><id>:*`, `&<prefiks><id>.*` i poleceniami `+@all -@admin -@dangerous`. W pliku są wyłącznie skróty SHA-256; plik nie może zawierać komentarzy (Valkey odrzuca taki plik przy starcie).
- `python -m server.valkey_acl kontrola INSTANCJA [--plik PLIK] [--gniazdo GNIAZDO]` to kontrola `valkey acl` (kod 1 przy problemie); z `--gniazdo` sprawdza też prawa gniazda (najwyżej 0770) i `NOAUTH` na `PING`.
- `python -m server.valkey_acl zaladuj INSTANCJA --gniazdo GNIAZDO` wykonuje `ACL LOAD` jako administrator. Rotacja hasła składnika: `server.secrets rotuj <id> valkey-haslo --srodowisko <srod>`, `render`, `zaladuj`, restart `target` składnika.
- Konfiguracja instancji: `python -m services.render konfiguracja apps/services/templates/valkey-ecosystem/valkey.conf.template -w apps/server/values-valkey-<production|staging>.env -o <valkey.conf>`. Jednostka `danaco-nexus-valkey-staging` (krok `platforma.E14`) ładuje plik ACL; hasła składników czytają same składniki, serwer zna tylko skróty z `users.acl`.

- `python -m server.qdrant key create production|staging` zakłada klucz administratora instancji w `/etc/danaco/nexus-home/<production|staging>/shared/secrets/qdrant-api-key` (0600, root); istniejącego nie zastępuje, bo zmiana klucza unieważnia wszystkie tokeny instancji.
- `python -m server.qdrant token issue ID --environment produkcja|test|przedsionek [--collection NAZWA] [--port PORT]` wystawia token JWT składnika w `/etc/danaco/nexus-home/<środowisko>/<id>/secrets/qdrant-token`. Qdrant 1.19 nie przyjmuje wzorców nazw w tokenie i nie pozwala kolekcją z tokenu założyć nowej kolekcji, dlatego token obejmuje kolekcje istniejące na instancji z prefiksem środowiska oraz nazwy podane `--collection`; kolekcje zakłada platforma kluczem administratora. Ważność: okres rotacji (90 dni) i 14 dni zapasu.
- `python -m server.qdrant check [production|staging] [--port INSTANCJA=PORT]` to kontrola `qdrant` (kod 1 przy błędzie): `/collections` bez klucza daje 401, klucz administratora ma prawa 0600, token wymienia wyłącznie kolekcje swojego środowiska i nie wygasł, token dostaje 403 na kolekcjach pozostałych środowisk i jest odrzucany przez drugą instancję.
- Konfiguracja instancji Qdrant: `python -m services.render konfiguracja apps/services/templates/qdrant-ecosystem/config.yaml.template -w apps/server/values-qdrant-<production|staging>.env -o <config.yaml>`. Jednostki staging: `python -m services.render jednostki --szablony apps/services/templates/ecosystem-units --wartosci apps/server/values-units-staging.env --do <katalog>` daje `danaco-nexus-qdrant-staging.service` (klucz administratora przez `LoadCredential`) i `danaco-nexus-valkey-staging.service` (plik ACL z kroku `platforma.E13`).

### Szyna zdarzeń (`r04.R03`)
- `python -m server.event_bus_acl passwords INSTANCE [--execute]` zakłada brakujące hasła składników (te same pliki `valkey-haslo` co w Valkey ekosystemu) i administratora szyny `/etc/danaco/nexus-home/<production|staging>/shared/secrets/valkey-events-admin`. `INSTANCE` to `production` albo `staging` (instancja `staging` obsługuje `test` i `przedsionek`).
- `python -m server.event_bus_acl render INSTANCE [-o PLIK] [--check] [--group GRUPA]` zapisuje `environments/<production|staging>/shared/valkey-events/users.acl` (0640). Uprawnienia składnika wynikają z rejestru typów: `XADD` tylko do `nexus:events:<id>`, odczyt strumieni typów konsumowanych przez jego grupy, `XADD` do `nexus:events:dead:<grupa>`, `SET` na `nexus:dedup:<id>.*`; każde uprawnienie to osobny selektor ACL, bo klucze zwykłego użytkownika obowiązują dla wszystkich jego poleceń. Prefiks środowiska (`test:`, `staging:`) dostają użytkownicy instancji `staging`. Administrator `nexus_admin` ma tylko `ACL`, `PING`, `INFO` i `CONFIG GET`.
- `python -m server.event_bus_acl check INSTANCE [--file PLIK] [--socket GNIAZDO]` porównuje plik z rejestrem; z `--socket` sprawdza też prawa gniazda, `NOAUTH`, `CONFIG GET` (`appendonly`, `appendfsync`, `maxmemory-policy`, `port`, `maxmemory`) i macierz uprawnień przez `ACL DRYRUN`.
- `python -m server.event_bus_acl load INSTANCE [--socket GNIAZDO]` wykonuje `ACL LOAD` jako administrator szyny.
- `python -m server.event_bus_check --environment production|test|staging` to kontrola „szyna zdarzeń” dla `doctor` (kod 1 przy problemie); dla `test` i `staging` sprawdza instancję `staging`, ale tylko użytkowników danego środowiska.
- Konfiguracja i jednostka: `python -m services.render konfiguracja apps/services/templates/valkey-events/valkey-events.conf.template -w apps/server/values-valkey-events-<production|staging>.env -o <plik>` oraz to samo dla `valkey-events.service.template`.

## Wymiana wersji programu
Zmiana wersji to zmiana wpisu w `programs.lock.json` przez PR: nowy adres, rozmiar i SHA-256 obliczone z pobranego archiwum (przy sumie wydawcy — porównane z nią). Programu bez sumy wydawcy (`languagetool`) nie wolno przypiąć bez własnego obliczenia sumy.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

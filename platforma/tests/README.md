# platforma/tests

## Cel
Testy platformy: rejestr składników i renderery z `apps/services/`, jednostki systemd Nexusa 2.0 (klastry PostgreSQL, indeks Pythona, powiadomienia), przestawianie środowisk aplikacji, sekrety i instalator serwera z `apps/server/`. Testy kontraktów leżą w `../umowy/tests`, testy potoku wydań w `../wydania/pipeline/tests` (uruchamia je ten sam `pytest`).

## Kto korzysta
Agenci budowy Nexus 2.0, kontrola jakości `nexus-releases gate` (kontrole testów), właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `test_retired_names.py` | testy kontroli nazw wycofanych i czystość repozytorium | krok `platforma.E27` | tak |
| `paths.py` | ścieżki, mapa katalog szablonów → plik wartości i jednostki 2.0 wyrenderowane z nich | krok `platforma.E10` | tak |
| `test_registry.py` | rejestr: 26 składników, konwencja środowisk, porty, UID, nazwy, limity, `OnFailure` | krok `platforma.E10` | tak |
| `test_registry_functions.py` | funkcje modułu `apps/services/registry.py` | krok `platforma.E10` | tak |
| `test_render.py` | nagłówek renderu, układ katalogu szablonów i polecenie `jednostki` dla każdego katalogu szablonów 2.0 | krok `platforma.E10` | tak |
| `test_render_command.py` | polecenie `python -m services.render` | krok `platforma.E10` | tak |
| `test_values.py`, `test_values_templates.py` | pliki wartości serwera (powłoka i renderer czytają to samo) i zgodność symboli szablonów | krok `platforma.E10` | tak |
| `test_units_renderer.py`, `test_units_layout.py`, `test_units_paths.py`, `test_units_staging.py` | renderer jednostek, układ wyrenderowanych jednostek 2.0 (brak ścieżek i kont 1.0, powiadomienie o awarii), ścieżki klastra produkcji, rozdzielenie klastrów | krok `platforma.E10` | tak |
| `test_configs_renderer.py` | renderer plików usług | krok `platforma.E10` | tak |
| `test_secrets.py` | zapis atomowy, `umask 077`, filtr znaków, `zaloz`, `rotuj`, `--generuj` | krok `platforma.E16` | tak |
| `billing_secrets/` | sekrety Stripe składnika billing: wymagania z audytu nr 25 (`test_billing_stripe.py`), rotacja sekretu webhooka, wzorce manifestu, restart po zapisie (`test_webhook_rotation.py`) | krok `platnosci.P14` | tak |
| `test_secrets_pipeline.py` | miejsca klucza podpisu wydań, tokenu publikacji i kluczy klientów: katalogi, zapis, kontrola, polecenie `secrets` | krok `platforma.E33` | tak |
| `test_secrets_manifest.py`, `test_secrets_check.py`, `test_secrets_migrate.py`, `test_secrets_credentials.py` | manifest, kontrola `sekrety`, przeniesienie z `produkcja/konfiguracja`, `LoadCredential` | krok `platforma.E16` | tak |
| `archives.py` | składanie archiwów i pliku blokady w testach instalatora | krok `platforma.E11` | tak |
| `test_programs_lock.py` | `programs.lock.json`: 64-znakowe sumy, adresy HTTPS, walidacja wpisów, odmowa przed rozpakowaniem | krok `platforma.E11` | tak |
| `test_install.py` | instalator programów: suma przed rozpakowaniem, instalacja atomowa, pobieranie | krok `platforma.E11` | tak |
| `test_archive.py` | rozpakowanie tar i zip, odmowa ścieżek i dowiązań spoza celu | krok `platforma.E11` | tak |
| `test_program_checksums.py` | kontrola sum zainstalowanych programów | krok `platforma.E11` | tak |
| `test_accounts.py` | plan kont i grup z rejestru, polecenia, rozbieżności | krok `platforma.E11` | tak |
| `test_registry_layout.py` | katalogi rejestru i potoku, ACL, dziennik zdarzeń, opisy katalogów, polecenie `registry` | krok `platforma.E30` | tak |
| `test_registry_units.py` | jednostki skrzynki przyjęć, warunek niepustej skrzynki, zapis | krok `platforma.E30` | tak |
| `test_system_settings.py` | tmpfiles.d gniazd, sysctl, polecenia `konta` i `ustawienia` | krok `platforma.E11` | tak |
| `test_valkey_acl.py` | użytkownicy ACL z rejestru, prefiksy, skróty haseł, kontrola `valkey acl` | krok `platforma.E13` | tak |
| `test_valkey_acl_command.py` | polecenie `python -m server.valkey_acl` i konfiguracja instancji z plików wartości | krok `platforma.E13` | tak |
| `test_valkey_instance.py` | prawdziwy `valkey-server` z `users.acl`: `NOAUTH`, `NOPERM`, `ACL LOAD` (pomijany bez `valkey-server` w PATH) | krok `platforma.E13` | tak |
| `test_event_bus_acl.py` | generator `users.acl` szyny: prawa z rejestru typów, selektory, prefiksy środowisk, skróty haseł | krok `r04.R03` | tak |
| `test_event_bus_templates.py` | szablony szyny, wartości, limity i jednostki w rejestrze, kontrola pliku, polecenia `passwords` i `render` | krok `r04.R03` | tak |
| `test_event_bus_instance.py` | prawdziwy `valkey-server` szyny: `CONFIG GET`, `NOAUTH`, `NOPERM`, trwałość AOF, `ACL LOAD`, kontrola szyny (pomijany bez `valkey-server` w PATH) | krok `r04.R03` | tak |
| `qdrant_helpers.py` | uruchamianie prawdziwych instancji Qdranta z szablonu `qdrant-ecosystem` w testach | krok `platforma.E14` | tak |
| `test_qdrant_tokens.py` | klucz administratora, JWT, prefiksy i wybór kolekcji tokenu, polecenie `key create` | krok `platforma.E14` | tak |
| `test_qdrant_instance.py` | dwie prawdziwe instancje Qdranta (`production`, `staging`): 401 bez klucza, tokeny `memory`, 403 na obcych kolekcjach, kontrola `qdrant` (pomijany bez programu `qdrant`) | krok `platforma.E14` | tak |
| `test_qdrant_check.py` | ustalenia kontroli `qdrant` na prawdziwej instancji: zakres i termin tokenu, prawa i poprawność klucza, druga instancja przyjmująca token albo niedostępna | krok `platforma.E14` | tak |
| `test_ecosystem_units.py` | jednostki `danaco-nexus-2-qdrant-staging` i `danaco-nexus-2-valkey-staging` oraz konfiguracja Qdranta: render, limity, utwardzenie, spójność wartości | krok `platforma.E14` | tak |
| `sandbox_cluster.py` | prawdziwy klaster PostgreSQL 18 na gnieździe w katalogu tymczasowym (pomijany bez programów PostgreSQL) | krok `platforma.E12` | tak |
| `ci_sandbox.py` | klaster próbny z plikami konfiguracji klastra CI (konto systemowe zastąpione kontem testu) | krok `platforma.E32` | tak |
| `test_database_access.py` | klastry, nazwy ról i baz z rejestru (tabela 5.1.1), `pg_hba` i `pg_ident` | krok `platforma.E12` | tak |
| `test_database_sql.py` | zakładanie ról i baz na klastrze próbnym: odmowy `pg_hba`, prawa DML i DDL | krok `platforma.E12` | tak |
| `test_database_check.py` | kontrola `rola bazy` na klastrze próbnym | krok `platforma.E12` | tak |
| `test_database_command.py` | polecenie `python -m server.database` | krok `platforma.E12` | tak |
| `test_staging_cluster_unit.py` | jednostka klastra PostgreSQL przedsionków: konto, gniazda, ścieżki i limity | krok `platforma.E12` | tak |
| `test_production_cluster_unit.py` | jednostka klastra PostgreSQL produkcji 2.0 (port 5436): konto, gniazda, ścieżki, limity, brak kolizji z 1.0 | porządki platformy | tak |
| `test_index_python_unit.py` | jednostka indeksu pakietów Pythona `danaco-nexus-2-indeks-python` (127.0.0.1:4874, tylko odczyt) | krok `platforma.E35` | tak |
| `test_ci_cluster.py` | pliki klastra CI: `pg_hba`, `pg_ident`, rola, SQL sprzątania, polecenie `render` | krok `platforma.E32` | tak |
| `test_ci_cluster_unit.py` | jednostki klastra CI i sprzątania: konto, port, gniazdo, limity, ścieżki, timer | krok `platforma.E32` | tak |
| `test_ci_cluster_database.py` | klaster próbny: rola `nexus_ci`, odmowy `pg_hba`, usuwanie starych baz, kontrola | krok `platforma.E32` | tak |
| `test_pipeline_accounts.py` | konta i grupy potoku, sudoers `danaco-nexus-pipeline`, tabela nftables runnerów, polecenie `potok` instalatora | krok `platforma.E29` | tak |
| `switch_fixtures.py` | rejestr wydań, zamki, podpisy i atrapy poleceń do testów `services` | krok `platforma.E28` | tak |
| `test_services_switch.py` | `services switch`: odmowy (wersja, podpis, zamek, sumy, środowisko), dowiązanie `aplikacja`, `przywracanie/1…20` i `bazowy`, przerwanie przed `rename`, staging, `--ecosystem`, `--caddy` | krok `platforma.E28` | tak |
| `test_services_migrate.py` | `services migrate`, `run-migration`, jednostka migracji; `SELECT current_user` rolą `_migrator` na klastrze próbnym | krok `platforma.E28` | tak |
| `test_services_signature.py` | `cosign verify-blob` na prawdziwym podpisie (pomijany bez `cosign`) | krok `platforma.E28` | tak |
| `test_native_links_template.py` | szablon Caddy z `assetlinks.json` i `apple-app-site-association`: render, brak wartości zatrzymuje render, `caddy adapt` (pomijany bez `caddy`) | krok `r09.14` | tak |
| `test_services_components.py` | render jednostek dla każdego składnika i środowiska, nazwy jednostek | krok `platforma.E28` | tak |
| `test_environments_layout.py` | katalogi aplikacji root 0755, polecenie `environments` | krok `platforma.E28` | tak |
| `test_application_layout.py` | układ aplikacji: wersje, środowiska i punkty cofnięcia elementu (rozstrzygnięcia 28 i 29) | krok `platforma.E28` | tak |
| `test_release_paths.py` | domyślne ścieżki potoku wydań zgodne z manifestem sekretów i układem rejestru | krok `platforma.W07` | tak |
| `test_release_seal.py` | nakładka utwardzająca wersje: dowiązania twarde, prawa, `rename`, odmowy | krok `platforma.W07` | tak |
| `test_release_tool_install.py` | instalacja `nexus-releases` i nakładki utwardzającej (bez zapisu do `/usr/local`) | krok `platforma.W07` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

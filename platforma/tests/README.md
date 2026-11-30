<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# platforma/tests

## Cel
Testy platformy: rejestr składników i renderery z `apps/services/`, jednostki systemd Nexusa 2.0 (klastry PostgreSQL, indeks Pythona, powiadomienia), przestawianie środowisk aplikacji, sekrety i instalator serwera z `apps/server/`. Testy kontraktów leżą w `../umowy/tests`, testy potoku wydań w `../wydania/pipeline/tests` (uruchamia je ten sam `pytest`).

## Kto korzysta
Agenci budowy Nexus 2.0, kontrola jakości `nexus-releases gate` (kontrole testów), właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `test_retired_names.py` | testy kontroli nazw wycofanych i czystość repozytorium | danaco-official | tak |
| `paths.py` | ścieżki, mapa katalog szablonów → plik wartości i jednostki 2.0 wyrenderowane z nich | danaco-official | tak |
| `test_registry.py` | rejestr: 26 składników, konwencja środowisk, porty, UID, nazwy, limity, `OnFailure` | danaco-official | tak |
| `test_registry_functions.py` | funkcje modułu `apps/services/registry.py` | danaco-official | tak |
| `test_render.py` | nagłówek renderu, układ katalogu szablonów i polecenie `jednostki` dla każdego katalogu szablonów 2.0 | danaco-official | tak |
| `test_render_command.py` | polecenie `python -m services.render` | danaco-official | tak |
| `test_values.py`, `test_values_templates.py` | pliki wartości serwera (powłoka i renderer czytają to samo) i zgodność symboli szablonów | danaco-official | tak |
| `test_units_renderer.py`, `test_units_layout.py`, `test_units_paths.py`, `test_units_staging.py` | renderer jednostek, układ wyrenderowanych jednostek 2.0 (brak ścieżek i kont 1.0, powiadomienie o awarii), ścieżki klastra produkcji, rozdzielenie klastrów | danaco-official | tak |
| `test_configs_renderer.py` | renderer plików usług | danaco-official | tak |
| `test_secrets.py` | zapis atomowy, `umask 077`, filtr znaków, `zaloz`, `rotuj`, `--generuj` | danaco-official | tak |
| `billing_secrets/` | sekrety Stripe składnika billing: wymagania audytu 06 wobec zapisu sekretów Stripe (naprawa `deploy/zapisz-stripe.sh`; `test_billing_stripe.py`), rotacja sekretu webhooka, wzorce manifestu, restart po zapisie (`test_webhook_rotation.py`) | danaco-official | tak |
| `test_secrets_pipeline.py` | miejsca klucza podpisu wydań, tokenu publikacji i kluczy klientów: katalogi, zapis, kontrola, polecenie `secrets` | danaco-official | tak |
| `test_secrets_manifest.py`, `test_secrets_check.py`, `test_secrets_migrate.py`, `test_secrets_credentials.py` | manifest, kontrola `sekrety`, przeniesienie z `produkcja/konfiguracja`, `LoadCredential` | danaco-official | tak |
| `archives.py` | składanie archiwów i pliku blokady w testach instalatora | danaco-official | tak |
| `test_programs_lock.py` | `programs.lock.json`: 64-znakowe sumy, adresy HTTPS, walidacja wpisów, odmowa przed rozpakowaniem | danaco-official | tak |
| `test_install.py` | instalator programów: suma przed rozpakowaniem, instalacja atomowa, pobieranie | danaco-official | tak |
| `test_archive.py` | rozpakowanie tar i zip, odmowa ścieżek i dowiązań spoza celu | danaco-official | tak |
| `test_program_checksums.py` | kontrola sum zainstalowanych programów | danaco-official | tak |
| `test_accounts.py` | plan kont i grup z rejestru, polecenia, rozbieżności | danaco-official | tak |
| `test_registry_layout.py` | katalogi rejestru i potoku, ACL, dziennik zdarzeń, opisy katalogów, polecenie `registry` | danaco-official | tak |
| `test_registry_units.py` | jednostki skrzynki przyjęć, warunek niepustej skrzynki, zapis | danaco-official | tak |
| `test_system_settings.py` | tmpfiles.d gniazd, sysctl, polecenia `konta` i `ustawienia` | danaco-official | tak |
| `test_valkey_acl.py` | użytkownicy ACL z rejestru, prefiksy, skróty haseł, kontrola `valkey acl` | danaco-official | tak |
| `test_valkey_acl_command.py` | polecenie `python -m server.valkey_acl` i konfiguracja instancji z plików wartości | danaco-official | tak |
| `test_valkey_instance.py` | prawdziwy `valkey-server` z `users.acl`: `NOAUTH`, `NOPERM`, `ACL LOAD` (pomijany bez `valkey-server` w PATH) | danaco-official | tak |
| `test_event_bus_acl.py` | generator `users.acl` szyny: prawa z rejestru typów, selektory, prefiksy środowisk, skróty haseł | danaco-official | tak |
| `test_event_bus_templates.py` | szablony szyny, wartości, limity i jednostki w rejestrze, kontrola pliku, polecenia `passwords` i `render` | danaco-official | tak |
| `test_event_bus_instance.py` | prawdziwy `valkey-server` szyny: `CONFIG GET`, `NOAUTH`, `NOPERM`, trwałość AOF, `ACL LOAD`, kontrola szyny (pomijany bez `valkey-server` w PATH) | danaco-official | tak |
| `qdrant_helpers.py` | uruchamianie prawdziwych instancji Qdranta z szablonu `qdrant-ecosystem` w testach | danaco-official | tak |
| `test_qdrant_tokens.py` | klucz administratora, JWT, prefiksy i wybór kolekcji tokenu, polecenie `key create` | danaco-official | tak |
| `test_qdrant_instance.py` | dwie prawdziwe instancje Qdranta (`production`, `staging`): 401 bez klucza, tokeny `memory`, 403 na obcych kolekcjach, kontrola `qdrant` (pomijany bez programu `qdrant`) | danaco-official | tak |
| `test_qdrant_check.py` | ustalenia kontroli `qdrant` na prawdziwej instancji: zakres i termin tokenu, prawa i poprawność klucza, druga instancja przyjmująca token albo niedostępna | danaco-official | tak |
| `test_ecosystem_units.py` | jednostki `danaco-nexus-2-qdrant-staging` i `danaco-nexus-2-valkey-staging` oraz konfiguracja Qdranta: render, limity, utwardzenie, spójność wartości | danaco-official | tak |
| `sandbox_cluster.py` | prawdziwy klaster PostgreSQL 18 na gnieździe w katalogu tymczasowym (pomijany bez programów PostgreSQL) | danaco-official | tak |
| `ci_sandbox.py` | klaster próbny z plikami konfiguracji klastra CI (konto systemowe zastąpione kontem testu) | danaco-official | tak |
| `test_database_access.py` | klastry, nazwy ról i baz z rejestru (tabela z rozdziału „Konwencja środowisk”), `pg_hba` i `pg_ident` | danaco-official | tak |
| `test_database_sql.py` | zakładanie ról i baz na klastrze próbnym: odmowy `pg_hba`, prawa DML i DDL | danaco-official | tak |
| `test_database_check.py` | kontrola `rola bazy` na klastrze próbnym | danaco-official | tak |
| `test_database_command.py` | polecenie `python -m server.database` | danaco-official | tak |
| `test_staging_cluster_unit.py` | jednostka klastra PostgreSQL przedsionków: konto, gniazda, ścieżki i limity | danaco-official | tak |
| `test_production_cluster_unit.py` | jednostka klastra PostgreSQL produkcji 2.0 (port 5436): konto, gniazda, ścieżki, limity, brak kolizji z 1.0 | danaco-official | tak |
| `test_index_python_unit.py` | jednostka indeksu pakietów Pythona `danaco-nexus-2-indeks-python` (127.0.0.1:4874, tylko odczyt) | danaco-official | tak |
| `test_ci_cluster.py` | pliki klastra CI: `pg_hba`, `pg_ident`, rola, SQL sprzątania, polecenie `render` | danaco-official | tak |
| `test_ci_cluster_unit.py` | jednostki klastra CI i sprzątania: konto, port, gniazdo, limity, ścieżki, timer | danaco-official | tak |
| `test_ci_cluster_database.py` | klaster próbny: rola `nexus_ci`, odmowy `pg_hba`, usuwanie starych baz, kontrola | danaco-official | tak |
| `test_pipeline_accounts.py` | konta i grupy potoku, sudoers `danaco-nexus-pipeline`, tabela nftables runnerów, polecenie `potok` instalatora | danaco-official | tak |
| `switch_fixtures.py` | rejestr wydań, zamki, podpisy i atrapy poleceń do testów `services` | danaco-official | tak |
| `test_services_switch.py` | `services switch`: odmowy (wersja, podpis, zamek, sumy, środowisko), dowiązanie `aplikacja`, `przywracanie/1…20` i `bazowy`, przerwanie przed `rename`, staging, `--ecosystem`, `--caddy` | danaco-official | tak |
| `test_services_migrate.py` | `services migrate`, `run-migration`, jednostka migracji; `SELECT current_user` rolą `_migrator` na klastrze próbnym | danaco-official | tak |
| `test_services_signature.py` | `cosign verify-blob` na prawdziwym podpisie (pomijany bez `cosign`) | danaco-official | tak |
| `test_native_links_template.py` | szablon Caddy z `assetlinks.json` i `apple-app-site-association`: render, brak wartości zatrzymuje render, `caddy adapt` (pomijany bez `caddy`) | danaco-official | tak |
| `test_services_components.py` | render jednostek dla każdego składnika i środowiska, nazwy jednostek | danaco-official | tak |
| `test_environments_layout.py` | katalogi aplikacji root 0755, polecenie `environments` | danaco-official | tak |
| `test_application_layout.py` | układ aplikacji: wersje, środowiska i punkty cofnięcia elementu (rozstrzygnięcia „Układ projektu i repozytoriów Nexus 2.0” oraz „Wydanie całej aplikacji”) | danaco-official | tak |
| `test_release_paths.py` | domyślne ścieżki potoku wydań zgodne z manifestem sekretów i układem rejestru | danaco-official | tak |
| `test_release_seal.py` | nakładka utwardzająca wersje: dowiązania twarde, prawa, `rename`, odmowy | danaco-official | tak |
| `test_release_tool_install.py` | instalacja `nexus-releases` i nakładki utwardzającej (bez zapisu do `/usr/local`) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.

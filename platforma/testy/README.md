# nexus-platform/testy

## Cel
Testy rejestru składników, rendererów z `uslugi/`, wzorców renderu serwera ns341156 oraz sekretów i instalatora serwera z `serwer/`.

## Kto korzysta
Bramka repozytorium, agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E10` | tak |
| `sciezki.py` | ścieżki i wartości wspólne testów | krok `platforma.E10` | tak |
| `test_rejestr.py` | rejestr: 26 składników, konwencja środowisk, porty, UID, nazwy, limity, `OnFailure` | krok `platforma.E10` | tak |
| `test_rejestr_funkcje.py` | funkcje modułu `uslugi/rejestr.py` | krok `platforma.E10` | tak |
| `test_renderuj.py` | render ns341156 równy wzorcom | krok `platforma.E10` | tak |
| `test_renderuj_polecenie.py` | polecenie `python -m uslugi.renderuj` | krok `platforma.E10` | tak |
| `test_wartosci.py`, `test_wartosci_szablony.py` | plik wartości serwera i zgodność symboli szablonów | krok `platforma.E10` | tak |
| `test_jednostki_renderer.py`, `test_jednostki_uklad.py`, `test_jednostki_sciezki.py`, `test_jednostki_przedsionek.py` | renderer jednostek i układ wyrenderowanych jednostek | krok `platforma.E10` | tak |
| `test_konfiguracje_renderer.py`, `test_konfiguracje_wzorce.py` | renderer plików usług i ich wzorce | krok `platforma.E10` | tak |
| `test_sekrety.py` | zapis atomowy, `umask 077`, filtr znaków, `zaloz`, `rotuj`, `--generuj` | krok `platforma.E16` | tak |
| `test_sekrety_manifest.py`, `test_sekrety_kontrola.py`, `test_sekrety_przenies.py`, `test_sekrety_poswiadczenia.py` | manifest, kontrola `sekrety`, przeniesienie z `produkcja/konfiguracja`, `LoadCredential` | krok `platforma.E16` | tak |
| `archiwa.py` | składanie archiwów i pliku blokady w testach instalatora | krok `platforma.E11` | tak |
| `test_programy_lock.py` | `programy.lock.json`: 64-znakowe sumy, adresy HTTPS, walidacja wpisów, odmowa przed rozpakowaniem | krok `platforma.E11` | tak |
| `test_instaluj.py` | instalator programów: suma przed rozpakowaniem, instalacja atomowa, pobieranie | krok `platforma.E11` | tak |
| `test_archiwum.py` | rozpakowanie tar i zip, odmowa ścieżek i dowiązań spoza celu | krok `platforma.E11` | tak |
| `test_sumy_programow.py` | kontrola sum zainstalowanych programów | krok `platforma.E11` | tak |
| `test_konta.py` | plan kont i grup z rejestru, polecenia, rozbieżności | krok `platforma.E11` | tak |
| `test_ustawienia.py` | tmpfiles.d gniazd, sysctl, polecenia `konta` i `ustawienia` | krok `platforma.E11` | tak |
| `test_valkey_acl.py` | użytkownicy ACL z rejestru, prefiksy, skróty haseł, kontrola `valkey acl` | krok `platforma.E13` | tak |
| `test_valkey_acl_polecenie.py` | polecenie `python -m serwer.valkey_acl` i konfiguracja instancji z plików wartości | krok `platforma.E13` | tak |
| `test_valkey_instancja.py` | prawdziwy `valkey-server` z `users.acl`: `NOAUTH`, `NOPERM`, `ACL LOAD` (pomijany bez `valkey-server` w PATH) | krok `platforma.E13` | tak |
| `wzorce/` | wzorce renderu serwera ns341156 | krok `platforma.E10` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

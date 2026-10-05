# nexus-platform/serwer

## Cel
Wartości serwera, sekrety składników (zapis, rotacja, kontrola, `LoadCredential`) oraz instalator: programy z przypiętymi sumami SHA-256, konta i grupy usług z rejestru, katalogi gniazd (`tmpfiles.d`) i parametry jądra (`sysctl`).

## Kto korzysta
Renderery z `uslugi/`, instalator serwera, `doctor` (kontrole `sekrety` i `sumy programów`), właściciel serwera przy zakładaniu i rotacji sekretów, kroki `platforma.E28`, `E29`, `E31`, `E35`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E10` | tak |
| `wartosci-ns341156.env` | wartości serwera ns341156 bez sekretów (UID, ścieżki, montowanie, programy) | krok `platforma.E10` | tak |
| `__init__.py` | oznaczenie pakietu | krok `platforma.E16` | tak |
| `sekrety.py` | polecenie `python -m serwer.sekrety`: `zaloz`, `rotuj` (z `--generuj` dla kluczy klientów usług), `sprawdz`, `poswiadczenia`, `przenies` | krok `platforma.E16` | tak |
| `sekrety_manifest.py` | manifest nazw sekretów z rejestru: ścieżki w `aplikacja/srodowiska/<srod>/<id>/sekrety/`, właściciele plików, okresy rotacji | krok `platforma.E16` | tak |
| `sekrety_zapis.py` | zapis atomowy pliku 0600 w katalogu 0700 przy `umask 077`, filtr znaków `$`, `` ` ``, `\` | krok `platforma.E16` | tak |
| `sekrety_kontrola.py` | kontrola `sekrety`: obecność nazw, prawa, właściciel, wiek, plik poza manifestem, sekret w `.env` | krok `platforma.E16` | tak |
| `sekrety_przenies.py` | przeniesienie plików z `produkcja/konfiguracja` obecnego systemu (domyślnie sam plan) | krok `platforma.E16` | tak |
| `klucze_uslugi.py` | generowanie klucza ES256 klienta usługi bez wypisywania klucza prywatnego | krok `platforma.E16` | tak |
| `poswiadczenia.py` | wiersze `LoadCredential=` jednostek systemd z manifestu sekretów | krok `platforma.E16` | tak |
| `programy.lock.json` | 17 programów usług: wersja, adres HTTPS, rozmiar, SHA-256, format, katalog `/danaco/uslugi/<program>/<wersja>` | krok `platforma.E11` | tak |
| `programy.py` | wczytanie i walidacja pliku blokady | krok `platforma.E11` | tak |
| `instaluj.py` | `python -m serwer.instaluj programy\|konta\|ustawienia`; suma sprawdzana przed rozpakowaniem (kod 3) | krok `platforma.E11` | tak |
| `archiwum.py` | rozpakowanie tar i zip bez wyjścia poza katalog docelowy | krok `platforma.E11` | tak |
| `sumy_programow.py` | `python -m serwer.sumy_programow`: sumy zainstalowanych plików względem znacznika i blokady | krok `platforma.E11` | tak |
| `konta.py` | plan kont i grup z rejestru, rozbieżności, polecenia `groupadd`, `useradd`, `usermod` | krok `platforma.E11` | tak |
| `ustawienia.py` | render `tmpfiles.d` gniazd i `sysctl` (`90-danaco-nexus.conf`) | krok `platforma.E11` | tak |
| `valkey_acl.py` | `python -m serwer.valkey_acl hasla\|render\|kontrola\|zaladuj`: hasła użytkowników Valkey, `users.acl` ze skrótów haseł, kontrola `valkey acl`, `ACL LOAD` | krok `platforma.E13` | tak |
| `valkey_acl_kontrola.py` | kontrola `valkey acl`: `default` wyłączony, prefiksy kluczy i kanałów, skróty haseł, prawa gniazda, `NOAUTH` na `PING` | krok `platforma.E13` | tak |
| `valkey_klient.py` | minimalny klient RESP2 przez gniazdo uniksowe (hasło tylko przez AUTH) | krok `platforma.E13` | tak |
| `wartosci-valkey-produkcja.env`, `wartosci-valkey-przedsionki.env` | wartości szablonu `uslugi/szablony/valkey-ekosystem/valkey.conf.szablon` instancji wspólnych | krok `platforma.E13` | tak |
| `potok/` | konta potoku i runnerów, sudoers, tabela nftables (opis w `potok/README.md`) | krok `platforma.E29` | tak |
| `bledy.py` | wyjątki i kody wyjścia (1 błąd, 2 argumenty i blokada, 3 suma) | krok `platforma.E11` | tak |

## Polecenia
- `python -m serwer.instaluj programy [program …] [--korzen KATALOG] [--archiwum NAZWA=PLIK]` pobiera archiwum, sprawdza rozmiar i SHA-256, dopiero potem rozpakowuje w katalogu tymczasowym obok celu i przenosi go jednym `rename(2)`; w katalogu programu zapisuje `.sumy-programu.json` (suma archiwum i sumy plików).
- `python -m serwer.instaluj konta [--wykonaj]` bez `--wykonaj` wypisuje polecenia i niczego nie zmienia; z `--wykonaj` wymaga roota i odmawia przy konflikcie UID, GID lub członków grup gniazd.
- `python -m serwer.instaluj potok [--wykonaj]` zakłada konta potoku (UID 1400–1405), sudoers `danaco-nexus-potok` i tabelę nftables runnerów (root).
- `python -m serwer.instaluj ustawienia [--katalog-etc /etc] [--aktywuj]` zapisuje `tmpfiles.d/danaco-nexus-gniazda.conf` i `sysctl.d/90-danaco-nexus.conf`.
- `python -m serwer.sumy_programow` kończy się kodem 1 przy rozbieżności; niezainstalowane programy są tylko wymienione.

- `python -m serwer.valkey_acl hasla INSTANCJA [--wykonaj]` zakłada brakujące hasła (48 znaków szesnastkowych): użytkowników z `<srod>/<id>/sekrety/valkey-haslo` i administratora instancji z `wspolne/sekrety/valkey-admin-<instancja>`; istniejących nie zmienia. Instancje: `produkcja` (środowisko `produkcja`) i `przedsionki` (`test` i `przedsionek`).
- `python -m serwer.valkey_acl render INSTANCJA [-o PLIK] [--sprawdz] [--grupa GRUPA]` zapisuje `wspolne/<instancja>/valkey/users.acl` (0640): `user default off`, administrator `nexus_admin` bez kluczy i kanałów (tylko `ACL LOAD`), użytkownik składnika z `~<prefiks><id>:*`, `&<prefiks><id>.*` i poleceniami `+@all -@admin -@dangerous`. W pliku są wyłącznie skróty SHA-256; plik nie może zawierać komentarzy (Valkey odrzuca taki plik przy starcie).
- `python -m serwer.valkey_acl kontrola INSTANCJA [--plik PLIK] [--gniazdo GNIAZDO]` to kontrola `valkey acl` (kod 1 przy problemie); z `--gniazdo` sprawdza też prawa gniazda (najwyżej 0770) i `NOAUTH` na `PING`.
- `python -m serwer.valkey_acl zaladuj INSTANCJA --gniazdo GNIAZDO` wykonuje `ACL LOAD` jako administrator. Rotacja hasła składnika: `serwer.sekrety rotuj <id> valkey-haslo --srodowisko <srod>`, `render`, `zaladuj`, restart `target` składnika.
- Konfiguracja instancji: `python -m uslugi.renderuj konfiguracja uslugi/szablony/valkey-ekosystem/valkey.conf.szablon -w serwer/wartosci-valkey-<instancja>.env -o <valkey.conf>`. Jednostki instancji (`danaco-nexus-valkey-przedsionki` w kroku `platforma.E14`) przekazują hasła przez `LoadCredential`; serwer czyta tylko skróty z `users.acl`.

## Wymiana wersji programu
Zmiana wersji to zmiana wpisu w `programy.lock.json` przez PR: nowy adres, rozmiar i SHA-256 obliczone z pobranego archiwum (przy sumie wydawcy — porównane z nią). Programu bez sumy wydawcy (`languagetool`) nie wolno przypiąć bez własnego obliczenia sumy.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

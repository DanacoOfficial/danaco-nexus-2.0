# nexus-platform/serwer

## Cel
Wartości serwera, sekrety składników (zapis, rotacja, kontrola, `LoadCredential`) i, w kolejnych krokach, instalacja programów, kont i katalogów na serwerze.

## Kto korzysta
Renderery z `uslugi/`, instalator serwera, `doctor` (kontrola `sekrety`), właściciel serwera przy zakładaniu i rotacji sekretów.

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

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

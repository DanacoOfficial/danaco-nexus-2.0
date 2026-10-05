# nexus-platform/testy

## Cel
Testy rejestru składników i rendererów z `uslugi/` oraz wzorce renderu serwera ns341156.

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
| `wzorce/` | wzorce renderu serwera ns341156 | krok `platforma.E10` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

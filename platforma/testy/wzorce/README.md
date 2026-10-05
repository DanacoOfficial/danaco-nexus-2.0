# nexus-platform/testy/wzorce

## Cel
Wzorce renderu dla serwera ns341156: jednostki systemd i pliki usług wyrenderowane z szablonów i wartości repozytorium nexus-ai (main, commit 422d801f), bez nagłówka o pochodzeniu. Testy sprawdzają, że render z `uslugi/` jest z nimi identyczny.

## Kto korzysta
`testy/test_renderuj.py`, `testy/test_konfiguracje_wzorce.py`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E10` | tak |
| `ns341156/jednostki/` | 21 jednostek systemd | krok `platforma.E10` | tak |
| `ns341156/konfiguracje/` | pliki usług: PostgreSQL, Valkey, Qdrant, chmura | krok `platforma.E10` | tak |

## Sprzątanie
Wzorce zmienia się wyłącznie razem ze zmianą szablonu albo wartości serwera i jej uzasadnieniem w PR.

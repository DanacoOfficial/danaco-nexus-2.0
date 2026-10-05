# nexus-platform/tests/reference

## Cel
Wzorce renderu dla serwera ns341156: jednostki systemd i pliki usług wyrenderowane z szablonów i wartości repozytorium nexus-ai (main, commit 422d801f), bez nagłówka o pochodzeniu. Testy sprawdzają, że render z `apps/services/` jest z nimi identyczny.

## Kto korzysta
`tests/test_render.py`, `tests/test_configs_reference.py`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E10` | tak |
| `ns341156/units/` | 21 jednostek systemd | krok `platforma.E10` | tak |
| `ns341156/configs/` | pliki usług: PostgreSQL, Valkey, Qdrant, chmura | krok `platforma.E10` | tak |

## Sprzątanie
Wzorce zmienia się wyłącznie razem ze zmianą szablonu albo wartości serwera i jej uzasadnieniem w PR.

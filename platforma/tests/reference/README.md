# platforma/tests/reference

## Cel
Wzorce renderu usług wspólnych serwera ns341156: jednostki systemd i pliki usług wyrenderowane z szablonów i wartości repozytorium nexus-ai (main, commit 422d801f), bez nagłówka o pochodzeniu. Wzorce jednostek monolitu Nexusa 1.0 usunięto razem z ich szablonami. Testy sprawdzają, że render z `apps/services/` jest z nimi identyczny.

## Kto korzysta
`tests/test_render.py`, `tests/test_configs_reference.py`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E10` | tak |
| `ns341156/units/` | 6 jednostek systemd usług wspólnych | krok `platforma.E10` | tak |
| `ns341156/configs/` | pliki usług: PostgreSQL, Valkey, Qdrant | krok `platforma.E10` | tak |

## Sprzątanie
Wzorce zmienia się wyłącznie razem ze zmianą szablonu albo wartości serwera, z uzasadnieniem w opisie commita.

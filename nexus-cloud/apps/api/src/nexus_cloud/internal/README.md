# nexus_cloud/internal

## Cel
Trasy portu wewnętrznego 9291: `/metrics` i trasy `/api/cloud/v1/internal/*` uwierzytelniane tokenem usługi.

## Kto korzysta
Aplikacja wewnętrzna (`app.py`), Prometheus.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Szkielet usługi” | tak |
| `metrics.py` | `GET /metrics` w formacie Prometheus; wskaźniki szyny odświeżane przy odczycie | krok „Szkielet usługi” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik dopisuje się do wykazu.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus_cloud/internal

## Cel
Trasy portu wewnętrznego 9291: `/metrics` i trasy `/api/cloud/v1/internal/*` uwierzytelniane tokenem usługi.

## Kto korzysta
Aplikacja wewnętrzna (`app.py`), Prometheus.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `metrics.py` | `GET /metrics` w formacie Prometheus; wskaźniki szyny odświeżane przy odczycie | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik dopisuje się do wykazu.

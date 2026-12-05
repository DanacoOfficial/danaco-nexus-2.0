<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus_cloud/api

## Cel
Trasy HTTP API na porcie 9290: kontrola stanu (`/health/*`, poza prefiksem) i trasy `/api/cloud/v1/*`.

## Kto korzysta
Aplikacja API (`app.py`), generator opisu OpenAPI.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `health.py` | `GET /health/live` i `GET /health/ready` bez tokenu, z odrzuceniem żądań z nagłówkami proxy | danaco-official | tak |
| `me.py` | `GET /api/cloud/v1/me`: konto z tokenu, trasa próby logowania w teście dymnym | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik dopisuje się do wykazu.

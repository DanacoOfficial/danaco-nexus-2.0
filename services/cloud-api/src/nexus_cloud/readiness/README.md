<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/cloud-api/src/nexus_cloud/readiness/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# nexus_cloud/readiness

## Cel
Kontrole gotowości usługi dla `GET /health/ready?kind=light|heavy`: każda z limitem czasu, awaria daje `ok=false` bez treści wyjątku.

## Kto korzysta
Trasa `api/health.py`, `nexus-doctor`, test dymny potoku.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `report.py` | kształt odpowiedzi i status HTTP | danaco-official | tak |
| `runner.py` | uruchomienie kontroli równolegle, rodzaje `light` i `heavy` | danaco-official | tak |
| `dependencies.py` | PostgreSQL, Nextcloud (`status.php`), JWKS, demon ClamAV | danaco-official | tak |
| `event_bus.py` | Valkey, wiek outboksu, opóźnienie grup `cloud.*` | danaco-official | tak |
| `storage_probe.py` | zapis, odczyt i usunięcie pliku próbnego przez WebDAV (tylko `heavy`) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik dopisuje się do wykazu.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

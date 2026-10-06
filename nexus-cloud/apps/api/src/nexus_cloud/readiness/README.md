# nexus_cloud/readiness

## Cel
Kontrole gotowości usługi dla `GET /health/ready?kind=light|heavy`: każda z limitem czasu, awaria daje `ok=false` bez treści wyjątku.

## Kto korzysta
Trasa `api/health.py`, `nexus-doctor`, test dymny potoku.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `cloud.02` | tak |
| `report.py` | kształt odpowiedzi i status HTTP | krok `cloud.02` | tak |
| `runner.py` | uruchomienie kontroli równolegle, rodzaje `light` i `heavy` | krok `cloud.02` | tak |
| `dependencies.py` | PostgreSQL, Nextcloud (`status.php`), JWKS, demon ClamAV | krok `cloud.02` | tak |
| `event_bus.py` | Valkey, wiek outboksu, opóźnienie grup `cloud.*` | krok `cloud.02` | tak |
| `storage_probe.py` | zapis, odczyt i usunięcie pliku próbnego przez WebDAV (tylko `heavy`) | krok `cloud.02` | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik dopisuje się do wykazu.

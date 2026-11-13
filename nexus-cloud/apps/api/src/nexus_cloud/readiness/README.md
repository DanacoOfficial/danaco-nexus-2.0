# nexus_cloud/readiness

## Cel
Kontrole gotowości usługi dla `GET /health/ready?kind=light|heavy`: każda z limitem czasu, awaria daje `ok=false` bez treści wyjątku.

## Kto korzysta
Trasa `api/health.py`, `nexus-doctor`, test dymny potoku.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Szkielet usługi” | tak |
| `report.py` | kształt odpowiedzi i status HTTP | krok „Szkielet usługi” | tak |
| `runner.py` | uruchomienie kontroli równolegle, rodzaje `light` i `heavy` | krok „Szkielet usługi” | tak |
| `dependencies.py` | PostgreSQL, Nextcloud (`status.php`), JWKS, demon ClamAV | krok „Szkielet usługi” | tak |
| `event_bus.py` | Valkey, wiek outboksu, opóźnienie grup `cloud.*` | krok „Szkielet usługi” | tak |
| `storage_probe.py` | zapis, odczyt i usunięcie pliku próbnego przez WebDAV (tylko `heavy`) | krok „Szkielet usługi” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik dopisuje się do wykazu.

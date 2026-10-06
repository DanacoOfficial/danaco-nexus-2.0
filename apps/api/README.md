# nexus-cloud/apps/api

## Cel
Usługa API Nexus Cloud (`/api/cloud/v1`, Python 3.12, FastAPI). Szkielet z portami składnika; trasy, zdrowie, outbox i integrację z Nextcloud dodają kolejne kroki planu (`cloud.02` i dalsze).

## Kto korzysta
Autorzy składnika, potok budowy artefaktu, interfejs `apps/web`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `cloud.01` | tak |
| `pyproject.toml` | pakiet `nexus-cloud-api`, członek obszaru roboczego `uv` | krok `cloud.01` | tak |
| `src/nexus_cloud/` | kod pakietu; `ports.py` trzyma porty 9290-9292 i prefiks tras | krok `cloud.01` | tak |
| `tests/` | testy jednostkowe usługi | krok `cloud.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.

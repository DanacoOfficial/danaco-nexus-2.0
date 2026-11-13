# nexus_cloud/api

## Cel
Trasy HTTP API na porcie 9290: kontrola stanu (`/health/*`, poza prefiksem) i trasy `/api/cloud/v1/*`.

## Kto korzysta
Aplikacja API (`app.py`), generator opisu OpenAPI.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Szkielet usługi” | tak |
| `health.py` | `GET /health/live` i `GET /health/ready` bez tokenu, z odrzuceniem żądań z nagłówkami proxy | krok „Szkielet usługi” | tak |
| `me.py` | `GET /api/cloud/v1/me`: konto z tokenu, trasa próby logowania w teście dymnym | krok „Szkielet usługi” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik dopisuje się do wykazu.

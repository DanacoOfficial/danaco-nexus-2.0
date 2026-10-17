# wydania/config

## Cel
Dane deklaratywne potoku wydań bez kodu: wersje narzędzi i rejestr repozytoriów kontroli jakości.

## Kto korzysta
Kontrola jakości `nexus-releases gate` (kontrole 1, 2 i 6), `nexus-releases repository create|check`, przyjęcie wersji (`accept`), instalator platformy (lista aplikacji), agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `tool-versions.toml` | jedyne źródło wersji Pythona, Node.js, `uv`, `pnpm`, `turbo` i PostgreSQL dla kontroli jakości 1 i szablonu repozytoriów | krok `platforma.W04` | tak |
| `repositories.toml` | rejestr 28 wpisów: `id` składnika z `components.json`, `repository` = element aplikacji (rozstrzygnięcie 29), warstwa, rodzaje i profile kontroli jakości; wydawalny jest wpis o identyfikatorze aplikacji | krok `platforma.W06` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

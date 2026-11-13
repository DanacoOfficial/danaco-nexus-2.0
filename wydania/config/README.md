# wydania/config

## Cel
Dane deklaratywne potoku wydań bez kodu: wersje narzędzi i rejestr repozytoriów kontroli jakości.

## Kto korzysta
Kontrola jakości `nexus-releases gate` (kontrole „Wersje narzędzi”, „Pliki szablonu” i „Zależności Free bez AI”), `nexus-releases repository create|check`, przyjęcie wersji (`accept`), instalator platformy (lista aplikacji), agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `tool-versions.toml` | jedyne źródło wersji Pythona, Node.js, `uv`, `pnpm`, `turbo` i PostgreSQL dla kontroli jakości „Wersje narzędzi” i szablonu repozytoriów | krok „Wspólna kontrola jakości” | tak |
| `repositories.toml` | rejestr 28 wpisów: `id` składnika z `components.json`, `repository` = element aplikacji (rozstrzygnięcie „Wydanie całej aplikacji”), warstwa, rodzaje i profile kontroli jakości; wydawalny jest wpis o identyfikatorze aplikacji | krok „Szkielet repozytorium” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

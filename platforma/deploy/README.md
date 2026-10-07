# platforma/deploy

## Cel
Szablony wdrożeniowe platformy: fragmenty Caddy renderowane przez `python -m services.render konfiguracja`.

## Kto korzysta
`services.render`, instalator serwera, test `tests/test_native_links_template.py`, agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `caddy/native-links.caddy.template` | fragment hosta wystawcy: `/.well-known/assetlinks.json` i `/.well-known/apple-app-site-association` dla adresu powrotu powłoki natywnej; wartości `ANDROID_PACKAGE`, `ANDROID_PLAY_CERT_SHA256`, `ANDROID_FULL_APK_CERT_SHA256`, `IOS_TEAM_ID`, `IOS_BUNDLE_ID`; bez któregokolwiek render się zatrzymuje; renderuje `services.render konfiguracja` | krok `r09.14` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

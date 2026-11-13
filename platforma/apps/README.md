# platforma/apps

## Cel
Programy platformy: instalator serwera i rejestr składników z rendererami plików serwera.

## Kto korzysta
Właściciel serwera (instalacja jako root), potok wydań (`nexus-platform services …`), agenci budowy Nexus 2.0, testy w `../tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `server/` | instalator serwera: programy, konta, sekrety, ustawienia, bazy, Valkey, Qdrant, szyna zdarzeń, konta potoku i rejestr wydań | kroki od „serwer/: programy z przypiętymi sumami” do „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)” oraz „Instancje szyny” | tak |
| `services/` | rejestr składników `components.json`, renderery jednostek i plików usług, przestawienie środowisk aplikacji | kroki „Szkielet nexus-platform” oraz „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

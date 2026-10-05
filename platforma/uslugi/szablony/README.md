# nexus-platform/uslugi/szablony

## Cel
Szablony jednostek systemd serwera ns341156 (monolit Nexus AI i usługi wspólne). Symbole `@NAZWA@` i wiersze warunkowe `@?NAZWA@` wypełnia `uslugi/renderuj.py jednostki` wartościami z `serwer/wartosci-ns341156.env`.

## Kto korzysta
`uslugi/renderuj.py`, instalator serwera, testy w `testy/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E10` | tak |
| `danaco-nexus-*.service.szablon` | usługi Nexusa: API, worker, przedsionek, PostgreSQL, Valkey, Qdrant, LanguageTool, chmura, kontrola cykliczna, raport marży | krok `platforma.E10` (przeniesione z nexus-ai) | tak |
| `danaco-nexus-*.timer.szablon` | zegary chmury, kontroli cyklicznej i raportu marży | krok `platforma.E10` | tak |
| `danaco-nexus.target.szablon` | cel uruchamiający usługi Nexusa | krok `platforma.E10` | tak |
| `danaco-powiadom@.service.szablon` | powiadomienie e-mail o awarii jednostki | krok `platforma.E10` | tak |
| `valkey-ekosystem/` | szablon konfiguracji instancji Valkey z plikiem ACL (ekosystem Nexus 2.0) | krok `platforma.E13` | tak |
| `konfiguracje/` | szablony plików usług (symbole `{{NAZWA}}`) | krok `platforma.E10` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

# nexus-home — repozytorium główne Nexus 2.0

## Cel
Cały projekt Nexus 2.0 w jednym drzewie (decyzja właściciela 05.10.2026: wszystko, co dotyczy projektu, leży w katalogu projektu). Repozytorium główne skleja wydanie całości: zamek wersji `components.lock.json` i podmoduły wszystkich repozytoriów.

Zasady układu:
- drabinka: korzeń → obszar → (podobszar) → folder, w którym są wyłącznie repozytoria (obszary z kodem) albo katalogi aplikacji (obszary działające);
- obszary według rodzaju pracy, nie ceny ani dziedziny; nazwy angielskie: zbiór w liczbie mnogiej (`products`, `models`), dziedzina pracy w pojedynczej (`platform`, `design`, `delivery`, `quality`);
- obszary działające (`environments`, `releases`, `registries`, `pipeline`, `build`) nie są w git;
- nazwa katalogu repozytorium = nazwa repozytorium na GitHubie; kod nie zawiera ścieżek bezwzględnych.

Pełny kod: `git clone --recurse-submodules https://github.com/DanacoGroup/nexus-home.git`. Obecny system (`danaco-nexus.pl`) działa dalej bez zmian i nie jest częścią tego drzewa.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `.gitmodules` | lista repozytoriów | git | tak |
| `.gitignore` | obszary działające poza git | orkiestracja | tak |
| `products/` | co dostaje użytkownik: apps/ (12 aplikacji), native/, sites/ | orkiestracja | tak |
| `platform/` | Części wspólne, z których korzystają wszystkie aplikacje | orkiestracja | tak |
| `design/` | Wygląd: system projektowy i marka | orkiestracja | tak |
| `content/` | Treści publikowane | orkiestracja | tak |
| `marketing/` | Materiały promocyjne | orkiestracja | tak |
| `delivery/` | Dostarczanie: co, w jakiej wersji i gdzie działa | orkiestracja | tak |
| `quality/` | Jakość całego ekosystemu | orkiestracja | tak |
| `operations/` | Eksploatacja: serwer, DNS, monitoring, runbooki | orkiestracja | tak |
| `models/` | Modele AI: katalog, licencje, ewaluacje | orkiestracja | tak |
| `documentation/` | Dokumentacja całości | orkiestracja | tak |
| `environments/` | Działające środowiska Nexus 2.0 (poza git) | potok i agenci | tak |
| `releases/` | Wydania niezmienne (poza git) | potok i agenci | tak |
| `registries/` | Gotowe paczki (poza git) | potok i agenci | tak |
| `pipeline/` | Potok wydań w działaniu (poza git) | potok i agenci | tak |
| `build/` | Budowa Nexus 2.0 przez agentów (poza git) | potok i agenci | tak |

## Sprzątanie
Zawartość zarządzana przez git.

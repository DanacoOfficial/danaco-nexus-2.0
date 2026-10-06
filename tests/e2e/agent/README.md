# nexus-ai/tests/e2e/agent

## Cel
Próba izolacji piaskownicy modułu agent dla bramki przedsionka.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `agent-nexus.01` | tak |
| `sandbox_isolation.py` | dwa tymczasowe konta: konto A tworzy, konto B nie widzi; piaskownica terminala Kod | krok `agent-nexus.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

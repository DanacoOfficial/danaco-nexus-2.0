# environments/pipeline/wydania/keys

## Cel
Klucze publiczne podpisu wydań (`release-signing.pub`), czytelne dla każdego konta, które weryfikuje wersję przed przełączeniem. Klucz prywatny leży poza projektem, w `/danaco-nexus/danaco-config/secrets/danaco-nexus-2.0/pipeline/secrets/`.

## Kto korzysta
`nexus-releases` (weryfikacja `cosign verify-blob`), `nexus-platform` (`services switch`), właściciel serwera.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E30` | tak |
| `release-signing.pub` | klucz publiczny podpisu rejestru, 0644: kopia `/danaco-nexus/danaco-config/secrets/danaco-nexus-2.0/pipeline/release-signing.pub` | instalacja narzędzia potoku (`pipeline/tool_install.py`, krok `platforma.W07`) | nie (powstaje przy instalacji narzędzia potoku) |

## Sprzątanie
Plików nie czyści żaden proces; rotacja kluczy według zasad potoku.

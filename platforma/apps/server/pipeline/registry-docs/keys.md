# materialy/potok/wydania/keys

## Cel
Klucze publiczne podpisu wydań (`release-signing.pub`), czytelne dla każdego konta, które weryfikuje wersję przed przełączeniem. Klucz prywatny leży poza projektem, w `/etc/danaco/nexus-home/pipeline/secrets/`.

## Kto korzysta
`nexus-releases` (weryfikacja `cosign verify-blob`), `nexus-platform` (`services switch`), właściciel serwera.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E30` | tak |
| `release-signing.pub` | klucz publiczny podpisu rejestru, 0644 | właściciel serwera, krok `platforma.W07` | tak |

## Sprzątanie
Plików nie czyści żaden proces; rotacja kluczy według zasad potoku.

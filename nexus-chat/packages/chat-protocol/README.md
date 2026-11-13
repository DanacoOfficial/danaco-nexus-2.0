# nexus-chat/packages/chat-protocol

## Cel
Pakiet `@nexus/chat-protocol`: typy ramek, kodek i klient protokołu brokera WebSocket (architektura chat, rozdział „Protokół brokera WebSocket”), wspólny dla aplikacji web i klientów natywnych.

## Kto korzysta
`apps/web`, klienci natywni, autorzy składnika.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json`, `tsconfig.json` | konfiguracja pakietu i kompilatora | krok „szkielet repozytorium `nexus-chat` z szablonu” | tak |
| `src/frames.ts` | typy ramek klienta i serwera, stałe protokołu | krok „szkielet repozytorium `nexus-chat` z szablonu” | tak |
| `src/codec.ts` | kodowanie i dekodowanie ramek z kontrolą koperty | krok „szkielet repozytorium `nexus-chat` z szablonu” | tak |
| `src/client.ts` | klient WebSocket: `hello`, heartbeat, wznowienie od ostatniego strumienia | krok „szkielet repozytorium `nexus-chat` z szablonu” | tak |
| `src/reconnect.ts` | opóźnienia ponownego łączenia i kody kończące próby | krok „szkielet repozytorium `nexus-chat` z szablonu” | tak |
| `src/index.ts` | publiczny punkt wejścia | krok „szkielet repozytorium `nexus-chat` z szablonu” | tak |
| `test/` | testy vitest | krok „szkielet repozytorium `nexus-chat` z szablonu” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

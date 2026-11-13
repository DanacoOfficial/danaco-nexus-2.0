# nexus-chat/packages/chat-protocol

## Cel
Pakiet `@nexus/chat-protocol`: typy ramek, kodek i klient protokołu brokera WebSocket (architektura chat, rozdział „Protokół brokera WebSocket”), wspólny dla aplikacji web i klientów natywnych.

## Kto korzysta
`apps/web`, klienci natywni, autorzy składnika.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json`, `tsconfig.json` | konfiguracja pakietu i kompilatora | danaco-official | tak |
| `src/frames.ts` | typy ramek klienta i serwera, stałe protokołu | danaco-official | tak |
| `src/codec.ts` | kodowanie i dekodowanie ramek z kontrolą koperty | danaco-official | tak |
| `src/client.ts` | klient WebSocket: `hello`, heartbeat, wznowienie od ostatniego strumienia | danaco-official | tak |
| `src/reconnect.ts` | opóźnienia ponownego łączenia i kody kończące próby | danaco-official | tak |
| `src/index.ts` | publiczny punkt wejścia | danaco-official | tak |
| `test/` | testy vitest | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.

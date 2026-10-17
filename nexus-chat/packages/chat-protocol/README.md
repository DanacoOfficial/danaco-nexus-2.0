# nexus-chat/packages/chat-protocol

## Cel
Pakiet `@nexus/chat-protocol`: typy ramek, kodek i klient protokołu pośrednika WebSocket (architektura chat, rozdz. 5.2), wspólny dla aplikacji web i klientów natywnych.

## Kto korzysta
`apps/web`, klienci natywni, autorzy składnika.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json`, `tsconfig.json` | konfiguracja pakietu i kompilatora | krok `chat.01` | tak |
| `src/frames.ts` | typy ramek klienta i serwera, stałe protokołu | krok `chat.01` | tak |
| `src/codec.ts` | kodowanie i dekodowanie ramek z kontrolą koperty | krok `chat.01` | tak |
| `src/client.ts` | klient WebSocket: `hello`, heartbeat, wznowienie od ostatniego strumienia | krok `chat.01` | tak |
| `src/reconnect.ts` | opóźnienia ponownego łączenia i kody kończące próby | krok `chat.01` | tak |
| `src/index.ts` | publiczny punkt wejścia | krok `chat.01` | tak |
| `test/` | testy vitest | krok `chat.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

# nexus-chat/apps/web

## Cel
Aplikacja web Nexus Chat (React, TypeScript, Vite) pod adresem `chat.danaco-nexus.pl`: szkielet łączący się z pośrednikiem WebSocket przez `@nexus/chat-protocol`. Osadzenie w powłoce `@nexus/design-shell` i pełny interfejs dostarcza krok `chat.13`.

## Kto korzysta
Autorzy składnika, użytkownicy końcowi (po zbudowaniu).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json`, `tsconfig.json`, `vite.config.ts` | konfiguracja pakietu, kompilatora i budowy | krok `chat.01` | tak |
| `index.html` | dokument startowy | krok `chat.01` | tak |
| `src/` | kod aplikacji: `main.tsx`, `root.tsx`, `app.tsx`, `gateway-url.ts`, `connection-status.ts` | krok `chat.01` | tak |
| `test/` | testy vitest | krok `chat.01` | tak |

## Sprzątanie
Katalog `dist/` powstaje przy budowie i jest pomijany przez git.

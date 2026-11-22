<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-chat/apps/web

## Cel
Aplikacja web Nexus Chat (React, TypeScript, Vite) pod adresem `chat.danaco-nexus.pl`: szkielet łączący się z brokerem WebSocket przez `@nexus/chat-protocol`. Osadzenie w powłoce `@nexus/design-shell` i pełny interfejs dostarcza krok „aplikacja web w powłoce `@nexus/design-shell`”.

## Kto korzysta
Autorzy składnika, użytkownicy końcowi (po zbudowaniu).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json`, `tsconfig.json`, `vite.config.ts` | konfiguracja pakietu, kompilatora i budowy | danaco-official | tak |
| `index.html` | dokument startowy | danaco-official | tak |
| `src/` | kod aplikacji: `main.tsx`, `root.tsx`, `app.tsx`, `gateway-url.ts`, `connection-status.ts` | danaco-official | tak |
| `test/` | testy vitest | danaco-official | tak |

## Sprzątanie
Katalog `dist/` powstaje przy budowie i jest pomijany przez git.

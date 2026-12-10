<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/mail-jmap-client/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/mail-jmap-client

## Cel

Klient JMAP (RFC 8620 i 8621) aplikacji Nexus Mail, Nexus Calendar i Nexus Contacts. Pakiet nie zależy od przeglądarki ani od frameworka; wymaga tylko funkcji `fetch`. Obejmuje pocztę, kalendarze, kontakty, notatki, delegowanie dostępu, hasła aplikacji, powiadomienia (strumień zdarzeń i Web Push) oraz przesył załączników fragmentami. Kod przeniesiono z pakietu `packages/nexus-mail-jmap-client` repozytorium Nexus 1.0.

## Kto korzysta

- aplikacja `apps/mail-web` i usługa `services/mail-api` (konto danych Stalwarta);
- pakiet `packages/mail-domain` (typy wiadomości i zdarzeń kalendarza).

## Zakres

| Obszar | Wejście | Uwagi |
|---|---|---|
| poczta (foldery, listy, wiadomości, szkice, wysyłka, kategorie, słowa kluczowe) | `MailApi` | okno cofnięcia wysyłki to `HOLDFOR`, wysyłka o wybranej godzinie to `HOLDUNTIL`; wiadomość nieprzeczytana, przypięta i odłożona to słowa kluczowe |
| kalendarze i zadania | `CalendarApi` (`src/calendars.ts`) | JSCalendar; zakres powtarzania, goście, zaproszenia |
| kontakty | `ContactsApi` (`src/contacts.ts`) | RFC 9610 |
| notatki | `NotesApi` | wiadomość HTML w drzewie folderu `Notes`; format metadanych w `src/note-format.ts` |
| ustawienia i szablony | `SettingsApi`, `TemplatesApi` | dokumenty w folderach przechowujących (`FolderDocuments`) |
| osoby, grupy, sale | `PrincipalsApi` | wyszukiwanie i dostępność |
| delegowanie dostępu | `SharingApi` | poziom „odczyt” albo „odczyt i wysyłanie” |
| hasła aplikacji | `AppPasswordsApi` | obiekty zarządzania Stalwarta (`x:…`) |
| przesył załączników | `uploadFile` | fragmenty, rejestr wznawiania, `UploadTooLargeError` |
| powiadomienia | `subscribe` (strumień `text/event-stream`), `WebPushApi` | bez treści wiadomości |

## Wykaz

| Plik/katalog | Rola | Trwały |
|---|---|---|
| `README.md` | ten opis | tak |
| `package.json` | nazwa `@nexus/mail-jmap-client`, wejście `dist/index.js` | tak |
| `tsconfig.json`, `tsconfig.build.json`, `tsconfig.base.json` | sprawdzanie typów i budowa do `dist/` | tak |
| `vitest.config.ts` | testy i próg pokrycia 90 procent | tak |
| `src/` | kod pakietu | tak |
| `tests/` | testy jednostkowe na atrapie `fetch` | tak |
| `dist/` | wynik budowy (`pnpm build`) | nie, nie wchodzi do gita |

## Polecenia

```bash
pnpm --filter @nexus/mail-jmap-client typecheck
pnpm --filter @nexus/mail-jmap-client test
pnpm --filter @nexus/mail-jmap-client build
```

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

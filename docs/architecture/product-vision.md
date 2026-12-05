<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/product-vision.md -->
<!-- Responsibility:   Documents product-vision.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Zlecenie właściciela: Nexus 2.0 — ekosystem pod kontem Nexus Home

Źródło: polecenie Danaco Official.

## Cel
Przeorganizować całą markę usługową Nexus (dziś osobne produkty: Nexus AI, Nexus One 1, Nexus One 2, Nexus Mail, chmura) w jeden ekosystem działający jak Google: fundamentem i punktem startowym klienta nie jest asystent AI, tylko konto użytkownika — **Nexus Home** (odpowiednik Google Account). Od konta zaczyna się dostęp do aplikacji, które dla użytkownika nie są odrębnymi produktami, lecz zespołem aplikacji połączonych („naczynia połączone”), a korzyść daje używanie całego pakietu.

To nie jest zmiana obecnego projektu witryny. To przeorganizowanie struktury całego organizmu Nexus, w tym połączenie obecnych projektów (nexus-ai, nexus-mail, nexus-one-1, nexus-one-2, chmura) w ekosystem pod kontem Nexus Home.

## Zasada
Użytkownik nie myśli kategoriami produktów, tylko: „Co dostaję po założeniu konta?”. Od tego zaczyna się ekosystem.

- Nexus jest marką i środowiskiem cyfrowym użytkownika — nie aplikacją, nie AI, nie pocztą, nie chmurą.
- Nexus Home to fundament: każdy użytkownik zaczyna tutaj i otrzymuje tożsamość w ekosystemie.
- W darmowej wersji NIE MA AI. Darmowy użytkownik dostaje „Nexus = środowisko cyfrowe”, nie „Nexus = AI”.
- Nexus Premium nie jest „większą skrzynką” ani „więcej GB”; odblokowuje **Nexus Agent**: jednego asystenta, jedną pamięć, jeden kontekst, jedną historię, jedną inteligencję działającą we wszystkich produktach.
- Różnica względem Google: Google = konto + usługi + AI jako dodatek; Nexus = Nexus Home + usługi + AI jako warstwa premium.

## Nexus Home (Free) — co dostaje użytkownik
- Tożsamość: Nexus Home, login, profil, ustawienia, synchronizacja.
- Komunikacja: Nexus Mail, adres `@nexus.mail.pl`.
- Internet: Nexus One (przeglądarka).
- Dane: Nexus Cloud, 50 MB przestrzeni.
- Organizacja: Nexus Calendar, Nexus Contacts, Nexus Notes.
- Bezpieczeństwo: Nexus Password.
- Finanse: Nexus Wallet.
- Społeczność: Nexus Chat.
- Wyszukiwanie: Nexus Search.
- Zdjęcia: Nexus Photos.

## Nexus Premium — 9 usług
Agent Nexus, Nexus AI (czat, głos, analiza plików, OCR, multimedia), Nexus Memory (pamięć: projekty, dokumenty, rozmowy, preferencje), Nexus Workspace (przestrzenie projektowe), Nexus Studio (grafika, logo, projekty), Nexus Video (wideo, animacje), Nexus Audio (muzyka, lektor, audio), Nexus Builder (strony WWW, sklepy, CRM, PMS, aplikacje), Nexus Agents (agenci specjalistyczni).

## Docelowa struktura
```
NEXUS
│
├── Nexus Home
│
├── Mail
├── One
├── Cloud
├── Photos
├── Calendar
├── Contacts
├── Password
├── Wallet
├── Chat
├── Search
│
└── Nexus Premium
    ├── Agent Nexus
    ├── AI
    ├── Memory
    ├── Workspace
    ├── Builder
    ├── Studio
    ├── Video
    ├── Audio
    └── Agents
```
Razem: Nexus Home, 10 aplikacji usługowych (Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search; Notes wchodzi w organizację Free — orkiestracja rozstrzyga, czy jako osobna aplikacja, czy część Calendar/Contacts) oraz 9 usług Premium.

## Wymagania wykonawcze
- Każda aplikacja i każdy element struktury to **osobne repozytorium**, budowane pod głównym repozytorium **nexus-home**.
- Każde repozytorium składowe przepuszcza gotowy produkt przez **przedsionek** i wypycha go na **produkcję wewnętrzną**: jako gotowy element składowy, który jest dla `nexus-home` składnikiem budowy głównej.
- Budowa `nexus-home` buduje kompletny ekosystem końcowy, w tym całą platformę i witrynę: **przedsionek — produkcja końcowa publiczna**.
- Plan ma nie tylko zaprojektować merytorycznie całe przedsięwzięcie, lecz także przygotować plan wykonania całości wraz z poszczególnymi aplikacjami i usługami — z konkretnymi krokami, a nie ogólnikami.

## Wymagane pliki wynikowe
- `docs/architecture/overview.md`
- `docs/architecture/ecosystem-structure.md`
- `architektura-<aplikacja lub usługa>.md` — dla każdej pojedynczej aplikacji i usługi składowej
- plan wykonawczy `overview` (poza repozytorium)
- `plan-wykonawczy-<aplikacja lub usługa>.md` — dla każdej pojedynczej aplikacji i usługi składowej
- oraz opracowania konkretnych rozwiązań dla portfolio Nexus (15 tematów) w `docs/adr/`.
- Opis katalogu, jeżeli powstaje, nazywa się `README.md` (nie `OPIS.md`).

## Stan wyjściowy (do przeczytania, tylko odczyt)
- Źródła z Nexusa 1.0: opis drzewa projektu; Nexus AI (backend FastAPI, frontend React PWA, Android, desktop, rozszerzenie, chmura Nextcloud, poczta Stalwart, wydania przez przedsionek: `deploy/wydania`); Nexus Mail (repozytoria `nexus-mail-*`); Nexus One linii 2; witryna rodziny produktów (Astro); działająca aplikacja (produkcja, przedsionek, wydania).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

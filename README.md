# nexus-home — repozytorium główne Nexus 2.0

## Cel
Jedno repozytorium całego ekosystemu Nexus 2.0 w układzie Vercel/Turborepo (`architektura-nexus.md` rozdz. 15.1, zał. A.13): własny kod Nexus Home (`apps/home-web`, `apps/home-login`, `apps/home-api`, `packages/*`) i wszystkie składniki jako podmoduły git. `git clone --recurse-submodules https://github.com/DanacoGroup/nexus-home.git` daje pełny kod ekosystemu.

Obecny system (`danaco-nexus.pl`, repozytorium `danaco-nexus` w `/danaco/nexus/nexus-ai`) działa dalej bez zmian i nie jest częścią tego repozytorium (rozstrzygnięcie wiążące 21).

## Kto korzysta
Agenci orkiestracji Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis repozytorium | orkiestracja Nexus 2.0 | tak |
| `.gitmodules` | lista podmodułów | git | tak |
| `apps/` | programy Nexus Home i podmoduły składników | kroki planu | tak |
| `packages/` | biblioteki Nexus Home i podmoduł `design` | kroki planu | tak |
| `openapi/`, `contracts/`, `migrations/`, `config/`, `tests/`, `tools/`, `deploy/`, `docs/` | części repozytorium według zał. A.13 (opis w `README.md` każdego katalogu) | kroki planu | tak |
| `apps/identity/` | Tożsamość: konta, logowanie OIDC, sesje, urządzenia, MFA, organizacje (repozytorium `nexus-identity`) | podmoduł git | tak |
| `apps/platform/` | Platforma: potok wydań, bramka, rejestr artefaktów, środowiska, kontrakty wspólne, panel operatora (repozytorium `nexus-platform`) | podmoduł git | tak |
| `apps/billing/` | Płatności i uprawnienia: plany, Stripe, Google Play, App Store, kredyty, limity (repozytorium `nexus-billing`) | podmoduł git | tak |
| `packages/design/` | System projektowy: tokeny, komponenty, powłoka aplikacji, znaki (repozytorium `nexus-design`) | podmoduł git | tak |
| `apps/website/` | Witryna produktu (Astro): strony, cennik, pomoc (repozytorium `nexus-website`) | podmoduł git | tak |
| `apps/mail/` | Nexus Mail: poczta, webmail, Stalwart (repozytorium `nexus-mail`) | podmoduł git | tak |
| `apps/one/` | Nexus One: przeglądarka, serwer Sync, serwer aktualizacji (repozytorium `nexus-one`) | podmoduł git | tak |
| `apps/cloud/` | Nexus Cloud: pliki, udostępnianie, dysk z gośćmi (repozytorium `nexus-cloud`) | podmoduł git | tak |
| `apps/photos/` | Nexus Photos: zdjęcia, albumy, miniatury (repozytorium `nexus-photos`) | podmoduł git | tak |
| `apps/calendar/` | Nexus Calendar: kalendarze, zadania, notatki (repozytorium `nexus-calendar`) | podmoduł git | tak |
| `apps/contacts/` | Nexus Contacts: kontakty (repozytorium `nexus-contacts`) | podmoduł git | tak |
| `apps/password/` | Nexus Password: menedżer haseł (repozytorium `nexus-password`) | podmoduł git | tak |
| `apps/wallet/` | Nexus Wallet: bilety, karty, płatności konta (repozytorium `nexus-wallet`) | podmoduł git | tak |
| `apps/chat/` | Nexus Chat: rozmowy, pokoje, przekaz plików (repozytorium `nexus-chat`) | podmoduł git | tak |
| `apps/search/` | Nexus Search: wyszukiwanie w sieci i w danych konta (repozytorium `nexus-search`) | podmoduł git | tak |
| `apps/agent/` | Agent Nexus: przebiegi, zadania w tle, piaskownica, narzędzia (repozytorium `nexus-agent`) | podmoduł git | tak |
| `apps/ai/` | Nexus AI: czat, głos, analiza plików, OCR, tłumaczenie (repozytorium `nexus-ai`) | podmoduł git | tak |
| `apps/memory/` | Nexus Memory: pamięć, wiedza, zgody (repozytorium `nexus-memory`) | podmoduł git | tak |
| `apps/workspace/` | Nexus Workspace: przestrzenie i projekty kodu (repozytorium `nexus-workspace`) | podmoduł git | tak |
| `apps/agents/` | Nexus Agents: własni agenci i automatyzacje (repozytorium `nexus-agents`) | podmoduł git | tak |
| `apps/builder/` | Nexus Builder: strony WWW i aplikacje biznesowe (repozytorium `nexus-builder`) | podmoduł git | tak |
| `apps/studio/` | Nexus Studio: grafika, logo, identyfikacja wizualna (repozytorium `nexus-studio`) | podmoduł git | tak |
| `apps/video/` | Nexus Video: montaż i animacja (repozytorium `nexus-video`) | podmoduł git | tak |
| `apps/audio/` | Nexus Audio: mowa, transkrypcja, dźwięk (repozytorium `nexus-audio`) | podmoduł git | tak |
| `apps/mobile/` | Aplikacja „Nexus” na Androida i iOS (Capacitor), zakup w aplikacji (repozytorium `nexus-mobile`) | podmoduł git | tak |
| `apps/desktop/` | Aplikacja „Nexus” na komputer (Tauri 2) (repozytorium `nexus-desktop`) | podmoduł git | tak |

Repozytorium `nexus-one` istniało wcześniej (obecna przeglądarka testerów): podmoduł `apps/one` śledzi gałąź `nexus-2`, `main` zostaje bez zmian do etapu przełączenia.

## Sprzątanie
Zawartość zarządzana przez git (repozytorium `nexus-home` i podmoduły).

## Dokumentacja
Architektura i plany: `/danaco/nexus/materialy/nexus-2/` (plan główny `plan-wykonawczy-nexus.md`).

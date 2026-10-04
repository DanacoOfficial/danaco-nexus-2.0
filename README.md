# nexus-home — repozytorium główne Nexus 2.0

## Cel
Główne drzewo ekosystemu Nexus 2.0. Każdy katalog to osobna aplikacja albo usługa z własnym repozytorium (podmoduł git). Repozytorium główne skleja z nich jedno wydanie ekosystemu (zamek wersji `components.lock.json`, budowa główna). Pełny kod pobiera jedno polecenie: `git clone --recurse-submodules https://github.com/DanacoGroup/nexus-home.git`.

Obecny system (`danaco-nexus.pl`, repozytorium `danaco-nexus`) działa dalej bez zmian i nie jest częścią tego drzewa.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis repozytorium | orkiestracja Nexus 2.0 | tak |
| `.gitmodules` | lista repozytoriów aplikacji | git | tak |
| `home/` | Nexus Home: konto, logowanie, plan, panel aplikacji (kod w tym repozytorium) — fundament; część tego repozytorium | orkiestracja Nexus 2.0 | tak |
| `identity/` | tożsamość: konta, OIDC, sesje, urządzenia — fundament; repozytorium `nexus-identity` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `platform/` | platforma: potok wydań, środowiska, kontrakty wspólne — fundament; repozytorium `nexus-platform` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `billing/` | płatności i uprawnienia: Stripe, Google Play, App Store, kredyty — fundament; repozytorium `nexus-billing` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `design/` | system projektowy: tokeny, komponenty, powłoka — fundament; repozytorium `nexus-design` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `website/` | witryna produktu — fundament; repozytorium `nexus-website` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `mail/` | Nexus Mail — Free; repozytorium `nexus-mail` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `one/` | Nexus One — przeglądarka (gałąź `nexus-2` istniejącego repozytorium `nexus-one`) — Free; repozytorium `nexus-one` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `cloud/` | Nexus Cloud — Free; repozytorium `nexus-cloud` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `photos/` | Nexus Photos — Free; repozytorium `nexus-photos` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `calendar/` | Nexus Calendar — Free; repozytorium `nexus-calendar` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `contacts/` | Nexus Contacts — Free; repozytorium `nexus-contacts` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `password/` | Nexus Password — Free; repozytorium `nexus-password` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `wallet/` | Nexus Wallet — Free; repozytorium `nexus-wallet` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `chat/` | Nexus Chat — Free; repozytorium `nexus-chat` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `search/` | Nexus Search — Free; repozytorium `nexus-search` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `agent/` | Agent Nexus — Premium; repozytorium `nexus-agent` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `ai/` | Nexus AI — Premium; repozytorium `nexus-ai` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `memory/` | Nexus Memory — Premium; repozytorium `nexus-memory` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `workspace/` | Nexus Workspace — Premium; repozytorium `nexus-workspace` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `agents/` | Nexus Agents — Premium; repozytorium `nexus-agents` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `builder/` | Nexus Builder — Premium; repozytorium `nexus-builder` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `studio/` | Nexus Studio — Premium; repozytorium `nexus-studio` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `video/` | Nexus Video — Premium; repozytorium `nexus-video` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `audio/` | Nexus Audio — Premium; repozytorium `nexus-audio` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `mobile/` | aplikacja „Nexus” na Androida i iOS — klient natywny; repozytorium `nexus-mobile` (podmoduł git) | orkiestracja Nexus 2.0 | tak |
| `desktop/` | aplikacja „Nexus” na komputer — klient natywny; repozytorium `nexus-desktop` (podmoduł git) | orkiestracja Nexus 2.0 | tak |

## Sprzątanie
Zawartość zarządzana przez git.

## Dokumentacja
Architektura i plany: `/danaco/nexus/materialy/nexus-2/` (plan główny `plan-wykonawczy-nexus.md`).

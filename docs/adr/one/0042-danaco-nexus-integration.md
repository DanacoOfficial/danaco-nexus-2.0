<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0042-danaco-nexus-integration.md -->
<!-- Responsibility:   Documents 0042-danaco-nexus-integration.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0042: Nexus One jako część Danaco Nexus — jedno konto, chmura Nextcloud, agent Nexusa

- Status: przyjęta
- Data: 2026-09-30
- Zastępuje częściowo: ADR-0020 (miejsce implementacji), ADR-0021, ADR-0024, ADR-0025, ADR-0032

## Kontekst

Nexus One powstał z własnymi usługami konta (`nexus-account`), chmury (`nexus-cloud`) i proxy modeli
(`nexus-copilot`) pod osobną domeną. Właściciel wdraża już na Nexus 1.0 usługę **Danaco Nexus**: konta
klientów z portalu, plany i płatności Stripe, chmurę osobistą Nextcloud (`cloud.danaco-nexus.pl`) i agenta AI.
Klienci Nexusa mają dostawać także przeglądarkę, więc dwa systemy kont oznaczałyby dwa loginy, dwie płatności
i dwie chmury dla tej samej osoby.

## Decyzja (właściciel, 2026-09-30)

- **Konto**: jedynym systemem kont jest Nexus. Konto Nexus One zakłada się tak samo jak konto Nexusa.
  Przeglądarka loguje się przez dostawcę OIDC Nexusa (authorization code + PKCE).
- **Funkcje konta** zbudowane w `nexus-account` (TOTP, passkeys, logowanie Google/Microsoft/Apple/GitHub, SSO
  organizacji OIDC/SAML, rodziny i zasady organizacji) przechodzą do Nexusa dla wszystkich jego klientów.
  Wdraża je zespół Nexusa na podstawie implementacji referencyjnej i testów z `nexus-account`.
- **Chmura**: Nextcloud Nexusa przez WebDAV; `nexus-cloud` wycofany.
- **Asystent**: panel przeglądarki rozmawia z agentem Nexusa, rozliczanym kredytami planu; `nexus-copilot`
  wycofany jako proxy modeli. Tryb lokalny z Ollamą (ADR-0030) zostaje.
- **Konto bez usługi Nexus**: asystent i chmura pozostają widoczne; każda próba użycia pokazuje baner o braku
  aktywnej usługi Nexus z propozycją zakupu (odpowiedź 402 z `zakup_url`).
- **Zostaje w Nexus One**: serwer Chromium Sync (ufa tokenom Nexusa przez JWKS) i serwer aktualizacji.
- **Wdrożenie**: konwencja Nexusa na Nexus 1.0 — jednostki systemd, Caddy hosta, przedsionek przed produkcją;
  adresy pod `api.danaco-nexus.pl/nexus-one/…`. Compose, Helm, Terraform i nginx z `nexus-infra` schodzą
  do roli referencyjnej.

Kontrakt z Nexusem 2.0: `dokumentacja/architektura-one.md` (dokument linii 1 `integracja-nexus.md` zastąpiony).

## Konsekwencje

- Blokady „OAuth / SSO” i „Płatności” przechodzą do Nexusa (Nexus ma już Stripe); blokada „Klucze dostawców AI” znika (agent Nexusa nie używa kluczy API); blokada „Hosting usług Nexus One”
  sprowadza się do dwóch tras Caddy i bazy w klastrze PostgreSQL Nexusa.
- Rejestracja, logowanie i płatności w `nexus-account`, cały `nexus-cloud` i proxy `nexus-copilot` przestają
  być kodem produkcyjnym; testy tych części przestają być częścią kontroli jakości wydania.
- Łatki przeglądarki 0002/0003 (logowanie), 0005 (asystent), 0011 i wymaganie PRD „Zapis pobrań do chmury, kopia zapasowa profilu” (chmura) wymagają przełączenia na API
  Nexusa; E2E przechodzą na przedsionek tożsamości Nexusa.
- Postęp zależy od wdrożenia dostawcy OIDC w Nexusie.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

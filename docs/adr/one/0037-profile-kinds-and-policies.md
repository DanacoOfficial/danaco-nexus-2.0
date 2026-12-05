<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0037-profile-kinds-and-policies.md -->
<!-- Responsibility:   Documents 0037-profile-kinds-and-policies.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0037: Rodzaje profili (prywatny, firmowy, rodzinny) i zasady przeglądarki

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Wymaganie PRD „Profile prywatne, biznesowe, rodzinne” wymaga profili prywatnych, biznesowych i rodzinnych. Każdy ma mieć osobne dane, rozszerzenia,
ustawienia i konto synchronizacji. Rodzic potrzebuje filtrowania treści i listy dozwolonych stron (persona
„Rodzic”), a organizacja zasad dla profili firmowych. Chromium ma już osobne profile, więc dane,
rozszerzenia, ustawienia i konto synchronizacji są rozdzielone per profil. Brakuje rodzaju profilu i
zasad wynikających z konta Nexus.

Chromium stosuje zasady przez dostawców `ConfigurationPolicyProvider`. Zasady w chmurze pochodzą z serwera
DMServer Google, protokołu, którego Nexus nie odtwarza (ADR-0010).

## Decyzja

- Rodzaj profilu wynika z konta Nexus zalogowanego w profilu:
  - **firmowy**: konto należy do organizacji (członkostwo, SSO, ADR-0020);
  - **rodzinny**: konto jest dzieckiem w rodzinie Nexus;
  - **prywatny**: pozostałe konta.
- Nexus Account:
  - rodziny: `families`, `family_members` (rola `parent` albo `child`), zaproszenia przez e-mail z tokenem.
    Dziecko dołącza przez zaakceptowanie zaproszenia na swoim koncie;
  - ustawienia dziecka (`child_settings`) edytowane przez rodzica: lista dozwolonych stron (tryb „tylko
    dozwolone”) albo lista blokowanych, wymuszone SafeSearch, brak trybu incognito;
  - zasady organizacji (`organization_browser_policies`): podzbiór zasad Chromium o nazwach 1:1
    (`URLBlocklist`, `URLAllowlist`, `IncognitoModeAvailability`, `PasswordManagerEnabled`,
    `ExtensionInstallBlocklist`, `ExtensionInstallForcelist`, `ForceGoogleSafeSearch`, `BrowserSignin`),
    walidowany schematem; ustawia je administrator organizacji;
  - `GET /v1/browser/profile-policy` (token przeglądarki konta) zwraca rodzaj profilu i zasady Chromium.
    Dla dziecka zasady powstają z ustawień rodzica, dla członka organizacji z zasad organizacji.
    Członkostwo w organizacji ma pierwszeństwo przed rodziną.
- Przeglądarka: dostawca zasad Nexus w `ProfilePolicyConnector` profilu zalogowanego kontem Nexus pobiera
  `profile-policy` przy logowaniu i co 3 godziny. Zasady stosuje jako `POLICY_LEVEL_MANDATORY` /
  `POLICY_SCOPE_USER` / `POLICY_SOURCE_CLOUD`, więc Chromium egzekwuje je swoim kodem (blokady adresów,
  incognito, rozszerzenia). Rodzaj profilu jest pokazywany w interfejsie (menu profilu, strona ustawień).

## Konsekwencje

- Zasady organizacji i rodziny działają w każdym profilu zalogowanym danym kontem. Obejście przez
  wylogowanie jest możliwe, dopóki Nexus nie wymusza logowania (`BrowserSignin` dla organizacji). Dla dziecka
  profil rodzinny powinien być profilem domyślnym urządzenia. Ta decyzja nie obejmuje blokady systemowej.
- Nexus nie implementuje protokołu DMServer. Zarządzanie flotą urządzeń (zasady maszyny) pozostaje
  w zasadach platformy (GPO, plik JSON w `/etc`), które Chromium już obsługuje.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

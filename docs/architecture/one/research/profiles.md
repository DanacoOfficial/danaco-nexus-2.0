<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/research/profiles.md -->
<!-- Responsibility:   Documents profiles.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# System profili

| Element | Opis | Ścieżki |
|---|---|---|
| `Profile` / `BrowserContext` | katalog danych, preferencje, usługi, osobne magazyny (cookies, historia, hasła) | `chrome/browser/profiles/profile_impl.cc`, `content/public/browser/browser_context.h` |
| `ProfileManager` | tworzenie, ładowanie, usuwanie profili, ostatnio używany profil | `chrome/browser/profiles/profile_manager.cc` |
| Metadane profili | nazwa, awatar, kolor, konto — w `Local State` | `chrome/browser/profiles/profile_attributes_storage.cc` |
| Usługi per profil | fabryki `KeyedService` z grafem zależności | `components/keyed_service/content/browser_context_keyed_service_factory.h` |
| Profil gościa / incognito | `OffTheRecordProfile` | `chrome/browser/profiles/off_the_record_profile_impl.cc` |

## Typy profili Nexus

| Typ | Realizacja | Źródło ustawień |
|---|---|---|
| Prywatny | zwykły `Profile` | użytkownik |
| Biznesowy | `Profile` z polityką chmurową/lokalną przypisaną do konta firmowego (SSO), `ProfilePolicyConnector` | serwer polityk Nexus (konto organizacji) |
| Rodzinny | `Profile` z nadzorem: `SupervisedUserService` (filtrowanie URL, lista dozwolonych, kategorie) | panel rodzica w Nexus Account |

Typ profilu zapisywany jest w metadanych (`ProfileAttributesEntry`) jako preferencja Nexus
`nexus.profile.kind` — łatka dodaje pole i wyświetlanie znaczka w menu profili.

## Wnioski

- Każdy profil ma osobne konto synchronizacji — naturalne dla Chromium (tożsamość jest per profil).
- Usługi Nexus (asystent, chmura, workspace'y) to `KeyedService` z fabrykami w `src/nexus/browser/`, zależne od
  `IdentityManager` profilu — dzięki temu profil biznesowy nie widzi danych prywatnych.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

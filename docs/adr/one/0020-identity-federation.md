<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0020-identity-federation.md -->
<!-- Responsibility:   Documents 0020-identity-federation.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0020: Federacja tożsamości — OAuth 2.1 / OIDC dostawców publicznych i SSO organizacji

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Nexus Account ma przyjmować logowanie kontami Google, Microsoft, Apple i GitHub oraz logowanie kontem firmowym
(OIDC, SAML 2.0) dla profili biznesowych. Trzy pytania wymagały rozstrzygnięcia: jak przekazać wynik logowania
do portalu i przeglądarki, kiedy wiązać tożsamość zewnętrzną z istniejącym kontem oraz jak zapobiec logowaniu
IdP jednej organizacji na konta spoza jej domeny.

## Rozważone opcje

| Kryterium | A: tokeny Nexus w przekierowaniu | B: ciasteczko sesji na domenie API | C: jednorazowy kod we fragmencie adresu |
|---|---|---|---|
| Tokeny w historii przeglądarki i logach proxy | tak | nie | nie (fragment nie trafia do serwera) |
| Działa dla portalu i klienta natywnego | tak | tylko portal | tak |
| Obsługa MFA konta po logowaniu zewnętrznym | trudna | możliwa | naturalna (wymiana zwraca wyzwanie) |

Wiązanie kont: (1) zawsze po adresie, (2) nigdy automatycznie, (3) tylko po adresie potwierdzonym przez dostawcę.

## Decyzja

- **Przekazanie wyniku: opcja C.** Powrót od dostawcy kończy się przekierowaniem na `PORTAL_ORIGIN/oauth/complete#code=…`;
  kod jest jednorazowy (Redis, 2 minuty) i wymieniany `POST /v1/auth/oauth/exchange` na sesję albo wyzwanie MFA.
  Ten sam mechanizm obsługuje SSO organizacji.
- **Przepływ:** kod autoryzacyjny z PKCE (S256), `state` i `nonce` w Redis, jednorazowe; Apple z `response_mode=form_post`
  i sekretem klienta JWT ES256 generowanym na każde żądanie; GitHub jako OAuth 2.0 (nie OIDC) z adresem z `/user/emails`.
- **Wiązanie: opcja 3.** Konto z tym samym adresem wiąże się tylko, gdy dostawca potwierdził adres (`email_verified`);
  w przeciwnym razie `oauth_link_required`. Nowe konto z niepotwierdzonym adresem musi potwierdzić go linkiem Nexus.
- **SSO organizacji:** domena organizacji potwierdzana rekordem TXT `_nexus-verification.<domena>`; adres z IdP musi
  należeć do tej domeny (`sso_domain_mismatch`). Potwierdzona domena jest dowodem własności adresu, więc konto z tym
  adresem jest wiązane automatycznie; nowe konta powstają just-in-time jako członkowie organizacji w planie `business`.
  SAML: SP-initiated, wymagany podpis asercji, `InResponseTo` śledzone w Redis (działa przy wielu replikach),
  metadane SP pod `/v1/auth/sso/{id}/saml/metadata`. Ustawienia połączeń (w tym sekret klienta OIDC) szyfrowane
  kopertą AES-256-GCM z AAD `sso:<id>`.
- Dostawcy publiczni są włączani zmiennymi środowiskowymi; brak zmiennych = dostawca niedostępny (BLOCKERS.md, blokada „OAuth / SSO”).

## Konsekwencje

- Tokeny Nexus nigdy nie pojawiają się w adresie URL.
- Konto z MFA wymaga drugiego składnika także po logowaniu zewnętrznym (`amr` = `sso` + metoda MFA).
- Testy integracyjne używają lokalnego IdP OIDC (discovery, JWKS, id_token ES256) i IdP SAML z podpisem xml-crypto;
  zgodność z konkretnymi dostawcami produkcyjnymi weryfikuje się po rejestracji aplikacji (blokada „OAuth / SSO”).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

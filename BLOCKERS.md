# Blokady zewnętrzne

Elementy, których nie da się ukończyć w środowisku wykonawczym. Każdy wpis: co jest gotowe, czego brakuje,
jedyny brakujący krok. Stan pozycji „gotowe” aktualizowany wraz z postępem faz.

| # | Element | Brakujący zasób | Stan przygotowania | Jedyny brakujący krok |
|---|---|---|---|---|
| B1 | Buildy Windows x64 / ARM64 | host Windows z Visual Studio 2022 i Windows SDK | w przygotowaniu (F8/F12) | rejestracja self-hosted runnera Windows |
| B2 | Buildy macOS x64 / arm64 | host macOS z Xcode | w przygotowaniu (F8/F12) | rejestracja self-hosted runnera macOS |
| B3 | Podpis Authenticode | certyfikat EV Authenticode | w przygotowaniu (F12) | wgranie certyfikatu do sekretów CI |
| B4 | Podpis i notaryzacja macOS | Apple Developer ID, konto notaryzacji | w przygotowaniu (F12) | wgranie certyfikatu i danych `notarytool` do sekretów CI |
| B5 | Klucze dostawców AI | klucze OpenAI, Anthropic, Google, OpenRouter | gotowe: adaptery czterech formatów strumieni, model zapasowy, klucze użytkownika, limity planów; testy na atrapach formatów przewodowych (ADR-0025). Bez kluczy serwerowych działa tryb „własny klucz” i Ollama | `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY` w sekretach wdrożenia i test dymny z prawdziwymi kluczami (F14) |
| B6 | OAuth / SSO | identyfikatory klientów Google, Microsoft, Apple, GitHub | gotowe: przepływy OAuth 2.1/OIDC (PKCE, state, nonce, Apple form_post z sekretem JWT, GitHub API), SSO organizacji OIDC i SAML 2.0 z weryfikacją domeny TXT; testy na lokalnym IdP OIDC i SAML (ADR-0020). SSO organizacji nie wymaga zasobów zewnętrznych — konfiguruje je administrator organizacji | rejestracja aplikacji u dostawców i ustawienie `OAUTH_<DOSTAWCA>_*` |
| B7 | Widevine, kodeki własnościowe | licencja Widevine, licencje kodeków | build bez nich jest domyślny (ADR-0013) | uzyskanie licencji i przełączenie flag GN |
| B8 | Domena, DNS, serwery produkcyjne | dostęp do infrastruktury docelowej | w przygotowaniu (nexus-infra) | wskazanie klastra i domeny, `terraform apply` |
| B9 | Płatności subskrypcji | konto dostawcy płatności (Stripe) | gotowe: Checkout, Customer Portal, podpisane i idempotentne webhooki, plany i limity; testy na atrapie API Stripe (ADR-0021) | `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PRICE_PLUS`, `STRIPE_PRICE_BUSINESS` i rejestracja adresu webhooka `/v1/billing/stripe/webhook` |
| B10 | Porównanie RAM z Microsoft Edge (NF-3) | brak zasobu zewnętrznego — budowa pomiarowa `linux_x64_perf` (optymalizacje wydania, testowy klucz CUP spoza repozytorium) | gotowe: pomiar 1:1 z Edge (`perf-metrics.mjs`); budowa deweloperska: 1004 MB wobec 952 MB Edge (`docs/performance/pomiary-f11.md`) | ukończenie budowy `linux_x64_perf` (w toku, `logs/build-perf.log`) i powtórzenie pomiaru; potwierdzenie na `linux_x64_official` po B11 |
| B12 | Repozytorium apt/yum Nexus One | klucz OpenPGP podpisu repozytorium od właściciela, adres hostingu pakietów (B8) | gotowe: pakiety deb/rpm `nexus-one` (ADR-0039) — pakiet deb zainstalowany w czystym kontenerze Debiana (`scripts/verify-linux-package.sh`), potok `release-linux` z artefaktami i SHA-256 | wygenerowanie klucza podpisu repozytorium i wskazanie hostingu pakietów |
| B11 | Klucz CUP serwera aktualizacji | para kluczy ECDSA P-256 wygenerowana przez właściciela (HSM/KMS) | gotowe: serwer Omaha 4 z podpisem CUP-ECDSA, klient z kluczem z argumentów GN (ADR-0027); budowa oficjalna bez klucza jest zatrzymywana w `gn gen` | wygenerowanie klucza, `cup.pem` w Secret `nexus-update-server`, `nexus_cup_public_key` (base64 SPKI) w `nexus/build/args/*_official.gn` |

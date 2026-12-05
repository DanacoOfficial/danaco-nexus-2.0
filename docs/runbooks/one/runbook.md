<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/runbooks/one/runbook.md -->
<!-- Responsibility:   Documents runbook.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Podręcznik operacyjny platformy Nexus One

Dokument dla operatora wdrożenia produkcyjnego: usługi Nexus Account, Cloud, Assistant, serwer aktualizacji
przeglądarki. Szczegóły decyzji są w ADR, a polecenia deweloperskie w `CLAUDE.md`.

## 1. Wymagania infrastruktury

| Zasób | Wymaganie | Uwagi |
|---|---|---|
| Klaster Kubernetes | ≥ 1.30, kontroler ingress (nginx), cert-manager z `ClusterIssuer` | Pod Security Admission `restricted` w przestrzeni `nexus` |
| PostgreSQL | 17, osobna baza i rola na usługę (`nexus_account`, `nexus_cloud`, `nexus_assistant`) | PITR (wymaganie PRD „Dostępność usług”: RPO 15 min, RTO 1 h), TLS |
| Redis | 7, dla Account (limity prób, unieważnione sesje, wyzwania MFA) | persistence AOF |
| S3 | bucket z SSE-KMS (ADR-0024), wersjonowanie wyłączone (wersje prowadzi Cloud) | reguła cyklu życia dla przerwanych uploadów wieloczęściowych: 7 dni |
| SMTP | nadawca z SPF, DKIM i DMARC | wiadomości: weryfikacja e-mail, reset hasła, zaproszenia rodzinne |
| DNS | rekordy A z wyjścia `terraform output dns_records` | `account`, `cloud`, `assistant`, `updates` |

## 2. Wdrożenie

1. Warstwa dostawcy chmury: klaster, bazy, Redis, bucket, strefa DNS. Moduł dostawcy powstaje po wskazaniu
   infrastruktury (blokada „Hosting usług Nexus One”).
2. Warstwa Kubernetes (`nexus-infra/terraform`, ADR-0032):
   ```bash
   terraform init -backend-config=<zdalny backend z szyfrowaniem>
   terraform apply -var-file=production.tfvars
   ```
   Plik zmiennych zawiera sekrety (`account_secrets`, `cloud_secrets`, `assistant_secrets`,
   `cup_private_key_pem`). Nie trafia do repozytorium. Stan Terraform zawiera sekrety, więc backend musi
   mieć szyfrowanie i kontrolę dostępu.
3. Migracje baz uruchamiają się przy starcie usług (Drizzle, `drizzle/NNNN_*.sql`). Wdrożenie `atomic` wycofuje
   wydanie, gdy migracja albo sonda gotowości się nie powiedzie.
4. Kontrola po wdrożeniu:
   - `GET https://account.<domena>/health/ready` (i odpowiedniki usług) — 200;
   - `GET https://account.<domena>/.well-known/jwks.json` — aktywny klucz podpisu;
   - `POST https://updates.<domena>/service/update2/json` z żądaniem testowym — odpowiedź z nagłówkiem
     `X-Cup-Server-Proof`.

## 3. Sekrety i rotacja kluczy

| Sekret | Gdzie | Rotacja |
|---|---|---|
| `DANACO_NEXUS_2_DATA_ENCRYPTION_KEYS` (Account, Assistant) | `<kid>:<32 B base64>[,…]`, pierwszy klucz szyfruje | dopisz nowy klucz na początku listy, wdroż; stare koperty odszyfrowuje dalszy klucz; po ponownym zaszyfrowaniu danych usuń stary klucz |
| Klucze podpisu JWT (Account) | tabela `signing_keys`, prywatne zaszyfrowane kluczem danych | automatyczna rotacja usługi; JWKS publikuje klucz aktywny i wycofane do wygaśnięcia tokenów |
| Klucz CUP serwera aktualizacji | `nexus-update-server/cup.pem` | nowa para kluczy = nowa wersja `CUP_KEY_VERSION` i nowy `nexus_cup_public_key` w budowie przeglądarki; stary klucz obsługuje klientów do czasu ich aktualizacji (blokada „Klucz CUP serwera aktualizacji”) |
| Klucze dostawców AI (Assistant) | `nexus-assistant` | wymiana wartości i restart wdrożenia |
| Stripe (Account) | `nexus-account` | zgodnie z panelem Stripe; sekret webhooka zmieniany razem z punktem |

## 4. Wydania przeglądarki

1. CI buduje warianty `*_official` (ThinLTO, PGO), podpisuje pakiety (Authenticode — blokada „Podpis Authenticode”, notaryzacja — blokada „Podpis i notaryzacja macOS”) i liczy
   SHA-256. Linux x64: kolejno `apps/one-browser/scripts/{sync,apply-patches,build,verify-linux-package}.sh` na hoście budowy (zmienne `DANACO_NEXUS_2_CHROMIUM_ROOT`, `DANACO_NEXUS_2_CUP_KEY_VERSION` i sekret `DANACO_NEXUS_2_CUP_PUBLIC_KEY`)
   budują pakiety deb i rpm `nexus-one`; deb jest przed publikacją instalowany w czystym kontenerze Debiana.
2. Katalog wydań (`catalog.json`, format w `update-server/internal/catalog`) otrzymuje wydanie w kanale
   `dev` — `beta` — `stable` z `rollout` 1–100. Zmianę wykonuje polecenie serwera aktualizacji, które waliduje
   katalog i zapisuje go atomowo:
   `update-server catalog publish --catalog catalog.json --app <appId> --channel beta --version <wersja>
   --platform linux --arch x64 --url <adres pakietu> --file <pakiet CRX3> --run-path <instalator> --rollout 10`,
   a kolejne etapy rolloutu: `update-server catalog rollout … --rollout 100`.
3. Publikacja: aktualizacja ConfigMap `nexus-update-catalog` (Terraform jej nie nadpisuje). Serwer wczytuje
   zmiany w ciągu `CATALOG_RELOAD_SECONDS`. Błędny katalog nie zastępuje poprawnego (odrzucenie z logiem).
4. Wycofanie: obniżenie `rollout` do 0 albo wpis z `rollback_allowed` i niższą wersją docelową.

## 5. Kopie zapasowe i odtwarzanie (wymaganie PRD „Dostępność usług”: RPO 15 min, RTO 1 h)

- PostgreSQL: PITR operatora bazy. Test odtworzenia raz w miesiącu do bazy tymczasowej i uruchomienie
  usług na odtworzonej bazie (sondy gotowości).
- S3: replikacja do drugiego regionu. Obiekty są zaszyfrowane SSE-KMS, więc klucz KMS musi być dostępny
  w regionie zapasowym.
- Redis: dane odtwarzalne (limity, sesje unieważnione wygasają). Utrata Redis nie wymaga odtwarzania.
- Sekrety: w menedżerze sekretów, poza klastrem.

## 6. Monitorowanie

- Metryki Prometheus: `/metrics` serwera aktualizacji; usługi Node eksportują OpenTelemetry (telemetria za
  zgodą, ADR-0010).
- Alarmy: wskaźnik błędów 5xx > 1% przez 5 min, p95 API > 200 ms (wymaganie PRD „API”: p95 poniżej 200 ms przy 1000 żądań/s na instancję), brak skanera ClamAV (Cloud odrzuca
  uploady, bo działa w trybie fail-closed), nieudane zadania CronJob konserwacji.

## 7. Bezpieczeństwo operacyjne

- Skany przed wydaniem: `scripts/security-scan.sh` i DAST `node scripts/dast/run-zap.mjs account`
  (`tools/one-security-scan.sh`). Wydanie wymaga braku ustaleń o wadze wysokiej i krytycznej (wymaganie PRD „Bezpieczeństwo”: OWASP ASVS 5.0 poziom 2, zero ustaleń High/Critical w skanach).
- Dostęp administracyjny do klastra i baz: konta imienne z MFA, dziennik audytu.
- Incydent z wyciekiem klucza danych: rotacja według sekcji 3 i ponowne zaszyfrowanie. Tokeny linków Cloud
  i poświadczenia przeglądarki są przechowywane jako skróty, więc wyciek bazy nie ujawnia ich wartości.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

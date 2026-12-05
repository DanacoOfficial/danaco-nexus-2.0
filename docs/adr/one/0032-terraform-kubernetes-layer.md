<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0032-terraform-kubernetes-layer.md -->
<!-- Responsibility:   Documents 0032-terraform-kubernetes-layer.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0032: Terraform — warstwa wdrożenia na klaster Kubernetes

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Usługi Nexus wdraża wykres Helm `nexus-platform`. Wykres oczekuje istniejących obiektów Secret, ConfigMap
katalogu wydań i Secret TLS. Docelowa infrastruktura (dostawca chmury, klaster, zarządzane PostgreSQL, Redis,
S3, strefa DNS) nie jest jeszcze wskazana (blokada „Hosting usług Nexus One”). Kod zależny od konkretnego dostawcy (AWS, GCP, Hetzner, OVH)
napisany teraz byłby zgadywaniem, a jego wymiana później kosztowna.

## Decyzja

- `nexus-infra/terraform` obejmuje warstwę niezależną od dostawcy, czyli wszystko od istniejącego klastra
  w górę: przestrzeń nazw (Pod Security Admission `restricted`), sekrety usług o nazwach z kontraktu wykresu,
  ConfigMap katalogu wydań, certyfikat TLS cert-managera dla wszystkich hostów oraz wydanie Helm (`atomic`).
- Zasoby zarządzane (PostgreSQL, Redis, S3, SMTP) wchodzą jako adresy i poświadczenia w zmiennych z walidacją
  wymaganych kluczy. Warstwa dostawcy (klaster, bazy, bucket, DNS) to osobny moduł dodawany po wskazaniu
  infrastruktury. Jego wyjścia zasilają zmienne tego modułu.
- Katalog wydań: Terraform tworzy ConfigMap z pustym katalogiem, a treść aktualizuje potok wydań
  (`ignore_changes`), żeby `terraform apply` nie cofał opublikowanych wersji.
- Wyjścia: adresy usług (argumenty GN `nexus_*_url` budowy przeglądarki) i rekordy DNS do utworzenia u
  dostawcy strefy.
- Walidacja w CI: `terraform fmt -check`, `terraform init -backend=false`, `terraform validate` (obraz
  `hashicorp/terraform`).

## Konsekwencje

- `kubernetes_manifest` (Certificate) wymaga dostępu do klastra z CRD cert-managera już przy `plan`.
- Sekrety trafiają do stanu Terraform. Stan musi leżeć w zdalnym backendzie z szyfrowaniem i kontrolą dostępu.
  Tam, gdzie działa menedżer sekretów (External Secrets, Vault), zasoby `kubernetes_secret_v1` zastępuje
  jego synchronizacja, a nazwy obiektów pozostają te same.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0024-cloud-storage-encryption-and-scanning.md -->
<!-- Responsibility:   Documents 0024-cloud-storage-encryption-and-scanning.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0024: Nexus Cloud — szyfrowanie w spoczynku, upload wznawialny i skanowanie antywirusowe

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Nexus Cloud przechowuje pliki użytkowników, archiwa kopii zapasowych profilu przeglądarki i awatary kont.
Wymagania zlecenia: szyfrowanie danych w spoczynku, upload dużych plików odporny na przerwania, skanowanie
złośliwego oprogramowania, limity miejsca wynikające z planu, wersje i kosz.

## Rozważone opcje

| Kryterium | A: szyfrowanie w aplikacji (AES-GCM na strumieniu) | B: SSE-S3 (AES-256 po stronie magazynu) | C: SSE-KMS z kluczem per konto |
|---|---|---|---|
| Zgodność z MinIO i AWS S3 | pełna | pełna | wymaga KMS po obu stronach |
| Pobieranie zakresami bajtów (`Range`) | trudne (bloki, nonce) | natywne | natywne |
| Upload wieloczęściowy | własny format części | natywny | natywny |
| Ochrona przed wyciekiem nośników i kopii magazynu | tak | tak | tak |
| Złożoność operacyjna | wysoka (rotacja kluczy w aplikacji) | niska | średnia |

## Decyzja

Opcja B, wymuszona w kodzie.

- Każdy zapis do magazynu (`PutObject`, `CreateMultipartUpload`) żąda `ServerSideEncryption: AES256`;
  MinIO działa z kluczem KMS (`MINIO_KMS_SECRET_KEY` albo KES), AWS S3 szyfruje natywnie. Polityka zasobnika
  odrzuca zapisy bez nagłówka SSE (Terraform w `nexus-infra`).
- Dane, których nie powinien czytać operator (archiwa profilu przeglądarki), są dodatkowo szyfrowane po
  stronie przeglądarki kluczem pochodnym z frazy synchronizacji — Cloud przechowuje nieprzezroczyste bajty.
- Upload: części o stałym rozmiarze (domyślnie 8 MiB) wysyłane w dowolnej kolejności na S3 multipart;
  stan części w PostgreSQL pozwala wznowić przerwany upload (`GET /v1/uploads/:id`). Przeterminowane uploady
  przerywa zadanie konserwacyjne.
- Po złożeniu obiektu jeden przebieg strumienia liczy SHA-256 i skanuje treść w ClamAV (`zINSTREAM`).
  Wynik inny niż „czysty”, także brak odpowiedzi skanera, odrzuca plik i usuwa obiekt (fail-closed).
- Limity miejsca i rozmiaru pliku oraz okres przechowywania wersji pochodzą z `GET /v1/plans` Nexus Account
  (ADR-0021). Licznik zajętego miejsca obejmuje wszystkie przechowywane wersje i jest aktualizowany w tej samej
  transakcji co wersja.
- Linki udostępniania: losowy token 192-bitowy przechowywany wyłącznie jako skrót SHA-256, opcjonalne hasło
  (Argon2id) przesyłane w nagłówku, data wygaśnięcia, odwołanie.

## Konsekwencje

- Pobieranie zakresami i wznawianie pobierania działa bez dodatkowego kodu kryptograficznego.
- Ochrona przed operatorem magazynu obejmuje tylko dane szyfrowane po stronie klienta (kopie profilu);
  pozostałe pliki chroni kontrola dostępu i szyfrowanie nośników. Pełne szyfrowanie end-to-end plików
  użytkownika jest odnotowane jako możliwe rozszerzenie (wymaga klienta szyfrującego w przeglądarce).
- Niedostępność ClamAV blokuje kończenie uploadów (503) — skaner jest usługą krytyczną z monitoringiem.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

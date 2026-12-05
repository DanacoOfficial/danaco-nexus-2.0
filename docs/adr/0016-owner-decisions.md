<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0016-owner-decisions.md -->
<!-- Responsibility:   Documents 0016-owner-decisions.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR 0016 — Decyzje właściciela

| Pole | Wartość |
|---|---|
| Status | obowiązuje |
| Zakres | rozstrzygnięcia Danaco Official z 04.10.2026 i 07.10.2026 dotyczące repozytoriów, adresów, rejestrów pakietów, planów i limitów, klientów natywnych, danych i dostawców |
| Źródło | rozdział „Decyzje właściciela” dawnego planu głównego (usunięty jako dokument fazowy; wersja pierwotna w historii repozytorium) |

Tabela zawiera wyłącznie rozstrzygnięcia. Terminy, kroki blokowane i rekomendacje dawnego harmonogramu nie należą do decyzji i zostały pominięte. Wiersze „Usunięte z planu” pozostają jako ślad, że sprawa przestała obowiązywać, bo Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (`0010-start-without-data-migration.md`).

| Numer | Sprawa | Rozstrzygnięcie |
|---|---|---|
| Sprawa 1 | Konto GitHub i repozytoria | **rozstrzygnięte 04.10.2026:** obecne konto `DanacoGroup` na obecnym planie właściciela, bez organizacji i planu Team; każdy składnik ma własne repozytorium git na serwerze i na GitHubie, całość także jako jedno repozytorium w układzie Vercel/Turborepo (`nexus-home` z aplikacjami w osobnych katalogach najwyższego poziomu (`nexus-<id>/`, podmoduły git), `docs/architecture/overview.md`, rozdział „Repozytoria” i załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”); podpisane commity — bez zmian do czasu kluczy właściciela. Układ repozytoriów zastąpiony przez `docs/architecture/overview.md`, rozstrzygnięcia „Układ projektu i repozytoriów Nexus 2.0” i „Wydanie całej aplikacji” (repozytoria wewnętrzne aplikacji, jedno repozytorium GitHub `repozytorium danaco-nexus-2.0`, bez podmodułów) |
| D2 | Adresy aplikacji | **rozstrzygnięte 04.10.2026:** poddomeny `<id>.danaco-nexus.pl`; wystawca i `/zaloguj` na `danaco-nexus.pl`; adresy skrzynek w osobnej domenie `@nexus.mail.pl` |
| Sprawa 3 | DNS i certyfikaty | **rozstrzygnięte 04.10.2026:** rekordy wieloznaczne `*.test`, `*.przedsionek` i poddomeny produkcji zakłada potok przez API OVH; certyfikaty na nazwę HTTP-01; podglądy `test` i przedsionków za hasłem właściciela (`docs/architecture/overview.md`, rozdział „Dostęp do podglądów (`test` i przedsionki)”) |
| Sprawa 4 | Rola serwer pomocniczy | **przyjęte 04.10.2026 według rekomendacji:** brak roli do czasu decyzji; kandydat na runner `nexus-build` |
| Sprawa 5 | Instalacja Verdaccio i indeksu PEP 503 (straż pakietów) | **przyjęte 04.10.2026 według rekomendacji:** zgoda; po stronie właściciela pozostaje tylko czynność: zatwierdzenie pakietów poleceniem `sudo danaco-zatwierdz-pakiet` (straż pakietów — wyłącznie właściciel) |
| Sprawa 6 | Pakiety systemowe: obserwowalność, `libseccomp`, Qdrant ≥ 1.11 | **przyjęte 04.10.2026 według rekomendacji:** zgoda; po stronie właściciela pozostaje tylko czynność: zatwierdzenie pakietów poleceniem `sudo danaco-zatwierdz-pakiet` (wyłącznie właściciel) |
| Sprawa 7 | Obsada | **rozstrzygnięte 04.10.2026:** wykonanie przez orkiestrację agentów Claude Code, do 47 agentów naraz (jedno stanowisko = jeden agent), model Sonnet 5.5, zapis pracy na bieżąco do plików i commitów, wznawianie po przerwaniu sesji (rozdział „Tryb wykonania: orkiestracja agentów”) |
| Sprawa 8 | Cofanie kluczy urządzeń przy zmianie hasła (`docs/architecture/identity.md`, sprawa „Cofanie kluczy urządzeń przy zmianie hasła”) | **rozstrzygnięte 04.10.2026 (właściciel):** wybór użytkownika — pole wyboru „Wyloguj pozostałe urządzenia” przy zmianie hasła (i „wszystkie” przy resecie), domyślnie zaznaczone |
| Sprawa 9 | Sieć prywatna vRack i WireGuard | **przyjęte 04.10.2026 według rekomendacji:** potwierdzić stan po awarii 03.10 |
| Sprawa 10 | Nexus One w Free | **rozstrzygnięte:** wpuścić potwierdzone konta `free` (okresu próbnego nie ma — załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) |
| Sprawa 11 | Serwer Sync Nexus One w procedurze usuwania (`docs/architecture/identity.md`, sprawa „Serwer Sync Nexus One w procedurze usuwania”) | **przyjęte 04.10.2026 według rekomendacji:** odbiorca `identity.account.deleted` w `nexus-one` |
| Sprawa 12 | Okresy wycofania API | **przyjęte 04.10.2026 według rekomendacji:** 90 i 180 dni |
| Sprawa 13 | Cennik i plany | **rozstrzygnięte 04.10.2026:** `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” (Free, Personal Standard 8,50 zł, Personal Premium 89 zł, Professional 249 zł, Business 449 zł, Ultra AI 889 zł netto + 23% VAT; rok = 11 miesięcy; bez okresu próbnego; bez mapowania planów) |
| Sprawa 14 | Limity Free | **rozstrzygnięte 04.10.2026:** bez plików i zdjęć, poczta 50 MB, bilety 10 MB, plik w czacie 10 MB; pozostałe wartości z propozycji (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) |
| Sprawa 15 | VAT (`platnosci` S2) i tryb live Stripe (S4) | **rozstrzygnięte 04.10.2026 (właściciel):** Stripe live od razu na środowisku testerów (od kroku „Wydanie” części płatności, dzień 95); testerzy płacą prawdziwymi kartami; VAT według `docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Do decyzji właściciela” |
| Sprawa 16 | Znaki marki aplikacji (kroki planu `docs/architecture/plans/design.md` od „Repozytorium nexus-design/kod z szablonu” do „@nexus/design-shell”) | **przyjęte 04.10.2026 według rekomendacji:** akceptacja znaków Home, Premium i 10 aplikacji; po stronie właściciela pozostaje tylko czynność: obejrzenie znaków przy kroku „@nexus/design-shell”; brak uwag = akceptacja |
| Sprawa 17 | Repozytoria klientów natywnych (`docs/adr/0009-mobile-and-desktop-clients.md`) | **przyjęte 04.10.2026 według rekomendacji:** wariant C: `nexus-mobile` (Capacitor) i `nexus-desktop` (Tauri 2) + `nexus-home/packages/native-bridge` |
| Sprawa 18 | Konto Stalwarta bez skrzynki | **przyjęte 04.10.2026 według rekomendacji:** `accounts.nexus.invalid`, jeśli Stalwart przyjmie |
| Sprawa 19 | Wyszukiwanie w sieci bez AI | **przyjęte 04.10.2026 według rekomendacji:** płatne API z przekierowaniem jako rezerwą, limit i budżet |
| Sprawa 20 | Dostęp do modeli Claude i pojemność serwera (bez kolejki — decyzja 04.10.2026) | **przyjęte:** Claude Agent SDK rozliczany kluczem API (`docs/architecture/overview.md`, rozstrzygnięcie „Dostęp do modeli Claude”) z limitami wydatków (globalnym, na aplikację, na użytkownika) i rozliczeniem zużycia na użytkownika i aplikację w `nexus-billing`; pamięć serwera dobrana tak, by zajętość nie przekraczała 70% |
| Sprawa 21 | Domena hostingu stron klientów Builder i klucz DNS-01 (OVH, ograniczony do `_acme-challenge`) | **przyjęte 04.10.2026 według rekomendacji:** zakup osobnej domeny; po stronie właściciela pozostaje tylko czynność: zakup domeny (płatność) |
| Sprawa 22 | Znaczenie „PMS” | **przyjęte 04.10.2026 według rekomendacji:** system hotelowy (QloApps) |
| Sprawa 23 | Licencje modeli generatywnych, C2PA | **przyjęte 04.10.2026 według rekomendacji:** tylko wagi `commercial_ok=true`; oznaczanie IPTC |
| Sprawa 24 | Mapowanie planów obecnych klientów i retencje (90 dni po utracie Premium; usunięcie konta bez karencji; dzienniki 14/30 dni, `audit_log` 24 miesiące; nieaktywne konta Free) | **przyjęte 04.10.2026 według rekomendacji:** bez mapowania planów (brak płacących klientów, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); retencje jak w opracowaniach |
| Sprawa 25 | Dostawca Google Cloud TTS/STT | **przyjęte 04.10.2026 według rekomendacji:** wyłączony do umowy powierzenia |
| Sprawa 26 | Klony głosu | **rozstrzygnięte 04.10.2026 (właściciel):** od pierwszego wydania; zgoda polem wyboru przy rejestracji (regulamin obejmuje głos i wizerunek), dla głosu innej osoby pole wyboru oświadczenia |
| Sprawa 27 | Umowy powierzenia (Anthropic, Google, Stripe, dostawca serwera), IOD, DPIA Agent + Memory | **przyjęte 04.10.2026 według rekomendacji:** warunek sprzedaży Premium; po stronie właściciela pozostaje tylko czynność: podpisanie umów |
| Sprawa 28 | Płatność Premium w aplikacjach sklepowych | **rozstrzygnięte 04.10.2026 (właściciel):** sprzedaż Premium także w Google Play i App Store (zakup w aplikacji); start sprzedaży komercyjnej w sklepach; ceny brutto jak w witrynie, w App Store najbliższy próg cenowy nie niższy (kroki „Sprzedaż w Google Play”, „Sprzedaż w App Store”, „nexus-mobile” — zakup w aplikacji) |
| Sprawa 29 | Kolejność platform Nexus One, Widevine | **przyjęte 04.10.2026 według rekomendacji:** desktop Linux + Windows — Android — macOS; bez zmian w licencjach |
| Sprawa 30 | Kopie zapasowe i punkt cofnięcia „zrzut `nexus`”, „stan Stripe” | **Usunięte z planu** decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0) |
| Sprawa 31 | Kopia danych produkcji na przedsionek ekosystemu (punkt cofnięcia „kopia danych produkcji”, próba B) | **Usunięte z planu** decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0) |
| Sprawa 32 | Migawka magazynu Stalwarta (punkt cofnięcia „migawka magazynu Stalwarta”) | **Usunięte z planu** decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0) |
| Sprawa 33 | Rozmowy szyfrowane Nexus Chat; punkt cofnięcia „zrzut `nextcloud`” usunięty z planu | **przyjęte 04.10.2026 według rekomendacji:** Chat bez E2E w pierwszym wydaniu; część o punkcie cofnięcia „zrzut `nextcloud`” usunięta z planu decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0) |
| Sprawa 34 | Usunięcie tabel źródłowych (sprawa „Usunięcie tabel źródłowych” z architektury składnika `migracja`) | **Usunięte z planu** decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0) |
| Sprawa 35 | Okna w niedziele 03:00–05:00 co 7 dni; tekst prawny komunikatów (sprawy „Okna w niedziele” i „Tekst prawny komunikatów” z architektury składnika `migracja`) | **Usunięte z planu** decyzją właściciela 07.10.2026 (Nexus 2.0 bez migracji z 1.0) |
| Sprawa 36 | Historia Nexus One w Search, przepustki Wallet w Search | **przyjęte 04.10.2026 według rekomendacji:** wyłącznie lokalnie; poza indeksem |
| Sprawa 37 | Passkeys w Nexus Password, historia wersji notatek | **przyjęte 04.10.2026 według rekomendacji:** etap 1: wykaz i usuwanie; bez historii w pierwszym wydaniu |
| Sprawa 38 | Konta zewnętrzne IMAP użytkowników Nexus AI | **przyjęte 04.10.2026 według rekomendacji:** informacja i wygaszenie dla Free; źródła danych Agenta w Premium |
| Sprawa 39 | SLA i dyżury wsparcia | **przyjęte 04.10.2026 według rekomendacji:** wartości `docs/adr/0015-support-and-operations.md`, publikacja po 30 dniach pomiaru |
| Sprawa 40 | Sprawy witryny (osiem spraw w `docs/architecture/website.md`, rozdział „Sprawy do decyzji właściciela”) | **przyjęte 04.10.2026 według rekomendacji:** sprawa „teksty AI” = wariant a (teksty AI tylko na `/premium`), sprawa „artykuły pomocy” = wariant b (szybka ścieżka dla artykułów pomocy); pozostałe sprawy jak rozstrzygnięto |
| Sprawa 41 | Potwierdzenie rozstrzygnięć planu głównego (rozdział „Rejestr decyzji planu głównego”) i rejestrów decyzji plików składników | **przyjęte 04.10.2026 według rekomendacji:** potwierdzić |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

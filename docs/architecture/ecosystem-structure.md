<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/ecosystem-structure.md -->
<!-- Responsibility:   Documents ecosystem-structure.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Struktura ekosystemu Nexus 2.0 — perspektywa użytkownika i oferty

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/ecosystem-structure.md` — struktura ekosystemu z perspektywy użytkownika i oferty |
| Zlecenie | `docs/architecture/product-vision.md` (właściciel, 2026-10-03) |
| Podstawa | rozstrzygnięcia wiążące (`docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”), pliki `architektura-<id>.md` i `plan-wykonawczy-<id>.md` 26 składników, rozwiązania `docs/adr/0001-single-sign-on-and-identity.md`–`docs/adr/0015-support-and-operations.md` |
| Pliki powiązane | `docs/architecture/overview.md` (architektura całości), plan wykonawczy `overview` (poza repozytorium) (harmonogram całości) |
| Data | 2026-10-04 |
| Hierarchia przy sprzeczności | `docs/architecture/product-vision.md` — rozstrzygnięcia wiążące — `docs/architecture/overview.md` — pliki składników — ten dokument |

## Spis treści

1. Zasada i odpowiedź na pytanie „Co dostaję po założeniu konta?”
2. Struktura docelowa
3. Konto Free — co dostaje użytkownik
4. Nexus Premium — co dokłada
5. Mapa aplikacji i usług
6. Usługi wspólne widziane przez użytkownika
7. Naczynia połączone — przepływy między aplikacjami
8. Ścieżki użytkownika
9. Nawigacja
10. Punkty rozszerzeń Premium w aplikacjach Free
11. Nazewnictwo
12. Adresy i domeny
13. Mapowanie obecnych produktów na nową strukturę
14. Stan ujednolicenia plików
15. Kolejność udostępniania aplikacji i zależności
16. Decyzje właściciela dotyczące struktury i oferty

---

## 1. Zasada i odpowiedź na pytanie „Co dostaję po założeniu konta?”

| Zasada (zlecenie) | Jak wygląda w strukturze |
|---|---|
| Nexus jest marką i środowiskiem cyfrowym, nie aplikacją, nie AI, nie pocztą, nie chmurą | witryna `danaco-nexus.pl` opowiada kolejno: konto — 10 aplikacji w obszarach — połączenia między nimi — Premium — cennik (`docs/architecture/website.md` 5.1); żaden ekran Free nie pokazuje AI poza ramką oferty Premium |
| Nexus Home jest fundamentem i punktem startu | każde logowanie kończy się w Nexus Home (`{home}/`); konto, profil, ustawienia, urządzenia, plan i płatności, eksport i usunięcie konta są tylko tam (`docs/architecture/home.md` 2.1) |
| Free nie ma AI | żadna z 10 aplikacji i Nexus Home nie wywołuje Agenta Nexus, modeli ani proxy modeli; repozytoria Free nie zawierają kodu AI (rozstrzygnięcie wiążące 14); kontrola jakości `free-no-ai` w każdym repozytorium |
| Premium odblokowuje Agenta Nexus, nie „więcej GB” | oferta Premium (cennik, strony, banery, Wallet) nie wymienia przestrzeni ani skrzynek; limity techniczne Premium istnieją tylko w katalogu uprawnień `nexus-billing` |
| Aplikacje działają jak naczynia połączone | jedno konto i jedno logowanie, wspólne dane bez kopii (poczta, kalendarz, kontakty i notatki w jednym Stalwarcie; pliki i zdjęcia w jednym Nextcloud), jeden licznik miejsca planu, jedno wyszukiwanie, jedno centrum powiadomień, jedna powłoka nawigacji (rozdz. 6–7) |

**Odpowiedź dla użytkownika** (tekst do witryny i panelu Nexus Home, do akceptacji właściciela):

> Po założeniu konta dostajesz konto Nexus z profilem i synchronizacją, skrzynkę `@nexus.mail.pl`, przeglądarkę Nexus One, kalendarz z zadaniami i notatkami, kontakty, menedżer haseł, portfel z planem, fakturami i przepustkami, czat i wyszukiwarkę. Miejsce na pliki i zdjęcia daje plan Personal Standard (100 MB) i wyższe. Wszystko za darmo, pod jednym logowaniem. Nexus Premium dodaje Agenta Nexus — jednego asystenta z jedną pamięcią, który pracuje we wszystkich tych aplikacjach.

## 2. Struktura docelowa

```
NEXUS (marka, środowisko cyfrowe)
│
├── Nexus Home ............ Tożsamość: konto, logowanie, profil, ustawienia, synchronizacja,
│                           panel startowy, przełącznik aplikacji, centrum powiadomień,
│                           plan i płatności, eksport i usunięcie konta
│
├── Mail ................... Komunikacja      (skrzynka @nexus.mail.pl)
├── One .................... Internet         (przeglądarka Chromium)
├── Cloud .................. Dane             (od planu Personal Standard)
├── Photos ................. Zdjęcia          (oryginały w Cloud)
├── Calendar ............... Organizacja      (kalendarz, zadania, notatki = Nexus Notes)
├── Contacts ............... Organizacja
├── Password ............... Bezpieczeństwo
├── Wallet ................. Finanse          (plan, faktury, przepustki)
├── Chat ................... Społeczność
├── Search ................. Wyszukiwanie     (dane użytkownika + sieć)
│
└── Nexus Premium .......... warstwa nad aplikacjami, nie osobny świat
    ├── Agent Nexus ........ jeden asystent, jedna pamięć, jeden kontekst, jedna historia
    ├── AI ................. czat, głos, analiza plików, OCR, multimedia
    ├── Memory ............. projekty, dokumenty, rozmowy, preferencje, zgody
    ├── Workspace .......... przestrzenie projektowe (osoba, projekt, zespół)
    ├── Builder ............ strony WWW, sklepy, CRM, PMS, aplikacje
    ├── Studio ............. grafika, logo, projekty
    ├── Video .............. wideo, animacje
    ├── Audio .............. muzyka, lektor, audio
    └── Agents ............. agenci specjalistyczni i automatyzacje
```

Rozstrzygnięcie Nexus Notes: notatki są częścią Nexus Calendar (repozytorium `nexus-calendar`), nie osobną aplikacją. W magazynie leżą w Stalwarcie obok kalendarzy i zadań (skrzynka `Notes`, zgodność z notatkami IMAP Apple i Thunderbird); panel boczny Nexus One czyta i pisze je przez API `nexus-calendar`. W przełączniku aplikacji pozycji „Notatki” nie ma — kafelek Calendar ma opis „Kalendarz, zadania i notatki”.

Pod spodem pracuje 7 elementów fundamentu, których użytkownik nie widzi jako produktów: `nexus-identity` (logowanie), `nexus-billing` (plan, płatności, uprawnienia), `nexus-design` (wygląd i powłoka), `nexus-website` (witryna), `nexus-platform` (budowa, wydania, serwer, wsparcie), migracja (skrypty w `nexus-platform/migracje`) i sam `nexus-home`. Razem 26 składników, 25 repozytoriów (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”; liczba repozytoriów rośnie do 27 przy decyzji o klientach natywnych — rozdział „Decyzje właściciela dotyczące struktury i oferty”, pozycja „repozytoria klientów natywnych”).

## 3. Konto Free — co dostaje użytkownik

### 3.1 Aplikacje Free

| Obszar | Aplikacja | Co dostaje użytkownik Free (bez AI) | Gdzie leżą dane | Plik szczegółowy |
|---|---|---|---|---|
| Tożsamość | Nexus Home | konto, logowanie hasłem, passkey, kontem Google/Microsoft/Apple/GitHub, MFA (TOTP, kody zapasowe), lista urządzeń z cofaniem, profil, ustawienia wspólne (motyw, język, strefa czasowa, aplikacja startowa, ciche godziny), ustawienia aplikacji, panel startowy z 10 kafelkami, centrum powiadomień, „Plan i płatności” (zakup Premium), eksport i usunięcie konta | `nexus_identity` (konto, poświadczenia), `nexus_home` (profil, preferencje, układ kafli) | `docs/architecture/home.md`, `docs/architecture/identity.md` |
| Komunikacja | Nexus Mail | 1 skrzynka `@nexus.mail.pl` zakładana samoobsługowo z kontrolą dostępności nazwy; webmail z wątkami, wyszukiwaniem z operatorami, bezpiecznym czytnikiem HTML, cofnięciem i planowaniem wysyłki, regułami Sieve, odpowiedzią automatyczną, pracą offline; IMAP 993 i Submission 465/587 z hasłami aplikacji, autokonfiguracja; odświeżanie na żywo (JMAP push); eksport skrzynki do Nexus Cloud | Stalwart 0.16.24 (RocksDB `<katalog serwera poczty>/server/dane`), `nexus_mail` | `docs/architecture/mail.md` |
| Internet | Nexus One | przeglądarka Chromium (Linux i Windows; Android i macOS w kolejnych etapach) z logowaniem kontem Nexus Home; Sync zakładek, haseł, ustawień, grup kart, listy czytelniczej i otwartych kart z frazą synchronizacji (szyfrowanie end-to-end); nowa karta i panel boczny jako nośnik ekosystemu (przełącznik aplikacji, notatki z Calendar, najbliższe wydarzenia, pole „Szukaj w Nexus”, licznik powiadomień); kopia profilu w Nexus Cloud; ochrona przed złośliwymi stronami; zasady profili rodzinnych i firmowych; aktualizacje automatyczne | serwer Chromium Sync, baza `nexus_one` | `docs/architecture/one.md` |
| Dane | Nexus Cloud | od planu Personal Standard (w Free baner z propozycją planu); pliki i foldery, przesyłanie wznawialne, kosz, linki publiczne z hasłem i datą wygaśnięcia, udostępnianie kontom Nexus, WebDAV i programy synchronizacji Nextcloud (logowanie przez Login Flow v2 z kontem Nexus), skan antywirusowy każdego zapisu | Nextcloud na FrankenPHP (konto `uid` = `sub`), `nexus_cloud` | `docs/architecture/cloud.md` |
| Zdjęcia | Nexus Photos | oś czasu z EXIF, albumy, ulubione i ukryte, miniatury i podglądy (także HEIC), filmy z telefonu, nazwa miejsca offline (GeoNames), udostępnianie albumu lub zdjęcia z usuwaniem lokalizacji zawsze, przesyłanie z telefonu z deduplikacją | oryginały w Nexus Cloud (`/Zdjęcia`, miejsce planu; w Free baner z propozycją planu), indeks `nexus_photos` | `docs/architecture/photos.md` |
| Organizacja | Nexus Calendar (z notatkami) | kalendarze (dzień, tydzień, miesiąc, agenda), wydarzenia z serią i wyjątkami, zaproszenia iTIP/iMIP, udostępnianie, odnośniki ICS, wolny/zajęty, import i eksport ICS, zadania, notatki Markdown z folderami, CalDAV dla telefonów i programów, przypomnienia przez centrum powiadomień | Stalwart (kalendarze, zadania, skrzynka `Notes`), `nexus_calendar` | `docs/architecture/calendar.md` |
| Organizacja | Nexus Contacts | kontakty, książki adresowe, grupy, import i eksport vCard 3.0/4.0 i CSV (Google, Outlook), wykrywanie i scalanie duplikatów regułami, podpowiedzi adresów w Mail, Calendar i Chat, CardDAV | Stalwart (książki adresowe), `nexus_contacts` | `docs/architecture/contacts.md` |
| Bezpieczeństwo | Nexus Password | sejf haseł i notatek zaszyfrowany frazą synchronizacji (wiedza zerowa), autouzupełnianie w Nexus One, generator haseł i fraz, kontrola słabych, powtórzonych i starych haseł, sprawdzanie wycieków (k-anonimowość, usługa własna), import z Chrome, Bitwarden, 1Password i eksport, kod odzyskiwania, wykaz i usuwanie passkeys | szyfrogramy na serwerze Sync Nexus One, `nexus_password` (ustawienia, koperty odzyskiwania) | `docs/architecture/password.md` |
| Finanse | Nexus Wallet | plan i stan konta, metoda płatności (widok), faktury (PDF, zapłata zaległej na stronie Stripe), historia transakcji ekosystemu, przepustki: karty lojalnościowe, członkowskie, kupony, bilety (kody QR i kreskowe, `.pkpass`, PDF biletu w Cloud), przypomnienia o wydarzeniu i ważności; zakup, zmiana karty i rezygnacja wykonuje Nexus Home | płatności w `nexus-billing` i Stripe (Wallet nie trzyma danych finansowych), przepustki w `nexus_wallet` (pola szyfrowane) | `docs/architecture/wallet.md` |
| Społeczność | Nexus Chat | rozmowy 1:1 i grupowe między kontami Nexus, prośby o rozmowę od nieznajomych, pliki do 10 MB w Free (przekaz z urządzenia na urządzenie, bez zapisu w chmurze), potwierdzenia odczytu i obecność z ustawieniami prywatności, blokowanie i zgłaszanie; pierwsze wydanie bez szyfrowania end-to-end, z jawnym komunikatem | `nexus_chat`; załączniki w Nexus Cloud nadawcy (`/Nexus Chat/`) | `docs/architecture/chat.md` |
| Wyszukiwanie | Nexus Search | jedno pole w powłoce każdej aplikacji i strona wyników: poczta, pliki, zdjęcia (metadane), kontakty, wydarzenia, zadania, notatki, rozmowy czatu, z polską odmianą i bez znaków diakrytycznych; wyszukiwanie w sieci z limitem dziennym | indeks pochodny `nexus_search` (odtwarzalny ze źródeł) | `docs/architecture/search.md` |

Poza indeksem Nexus Search zawsze: Nexus Password (całość), dane finansowe Wallet, zakładki Nexus One. Historia Nexus One i przepustki Wallet — poza indeksem do decyzji właściciela (rozdz. 16, sprawa „historia Nexus One i przepustki Wallet w Search”).

### 3.2 Funkcje Free, które wyglądają na „inteligentne”, a działają bez modeli

| Funkcja | Mechanizm deterministyczny | Aplikacja |
|---|---|---|
| filtr spamu | reguły i progi Stalwarta | Mail |
| podpowiedzi adresów | indeks trygramowy (`pg_trgm`) i częstość użycia | Contacts — Mail, Calendar, Chat |
| wyszukiwanie po polsku | pełnotekstowe PostgreSQL ze słownikiem polskim | Search |
| ocena siły hasła | `zxcvbn` lokalnie w przeglądarce | Password |
| duplikaty kontaktów | reguły porównania pól | Contacts |
| miniatury i nazwa miejsca | libvips, lokalne dane GeoNames | Photos |
| moderacja czatu | reguły i liczniki | Chat |

W Free nie istnieje kod rozpoznawania twarzy, obiektów i scen, OCR, transkrypcji, tłumaczenia maszynowego ani streszczeń. Te funkcje są działaniami Premium w punktach rozszerzeń (rozdz. 10).

### 3.3 Limity Free

Wartości są wyłącznie w katalogu uprawnień `nexus-billing` (`catalog/tiers.yaml`); aplikacje czytają je z `GET /api/billing/v1/entitlements/{sub}` i nie mają ich w kodzie. Przekroczenie limitu w API REST = 429 `limit-planu` (pole `limit_name`); kod 507 występuje wyłącznie w odpowiedziach WebDAV Nextclouda.

| Klucz | Wartość Free | Dotyczy | Status |
|---|---|---|---|
| `storage.bytes` | 0 — bez plików i zdjęć; wejście do Cloud i Photos pokazuje baner z propozycją planu Personal Standard | Cloud, Photos | decyzja właściciela 04.10.2026 (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) |
| `mail.bytes` | 52 428 800 (50 MB) z załącznikami | Mail, Calendar, Contacts (dane w Stalwarcie) | decyzja właściciela 04.10.2026 |
| `wallet.files_bytes` | 10 485 760 (10 MB) — bilety i karty PDF | Wallet | decyzja właściciela 04.10.2026 |
| `chat.attachment_max_bytes` | 10 MB na plik (przekaz z urządzenia na urządzenie) | Chat | decyzja właściciela 04.10.2026 |
| `mail.mailboxes` | 1 (we wszystkich planach) | Mail | decyzja właściciela 04.10.2026 |
| `mail.send_per_day` | 100; konto młodsze niż 14 dni: 20 | Mail | decyzja właściciela (decyzja „Limity wysyłki poczty Free i domeny własne w Premium” w `docs/architecture/billing.md`) |
| `home.devices` | 5 aktywnych urządzeń | Nexus Home, One | decyzja właściciela (decyzja „Liczba urządzeń Free / Premium” w `docs/architecture/billing.md`) |
| `calendar.calendars` | 10 | Calendar | decyzja właściciela (sprawa „limity Free”, rozdz. 16) |
| `contacts.entries` | 5 000 | Contacts | decyzja właściciela (decyzja „Limity Calendar, Contacts, Password (współdzielenie), Chat, Search” w `docs/architecture/billing.md`) |
| `chat.group_members` | 50 | Chat | decyzja właściciela (sprawa „limity Free”, rozdz. 16) |
| `wallet.passes` | 100 | Wallet | decyzja właściciela (sprawa „limity Free”, rozdz. 16) |
| `search.web_per_day` | 200 | Search | decyzja właściciela (sprawa „limity Free”, rozdz. 16) |
| `password.entries` | bez limitu | Password | propozycja `docs/architecture/billing.md` |
| usługi Premium | brak zakresu | wszystkie | ze zlecenia |

Przekroczenie dowolnego limitu — w Free i w każdym planie płatnym — pokazuje baner z propozycją wyższego planu (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”).

Rejestracja Free nie wymaga karty. Skrzynka Free działa po potwierdzeniu adresu kontaktowego, a młode konto ma niższy limit wysyłki — to ochrona domeny `nexus.mail.pl` przed kontami masowymi i warunek wejścia poczty do oferty Free.

## 4. Nexus Premium — co dokłada

### 4.1 Usługi

| Usługa | Repozytorium | Co daje użytkownikowi | Związek z aplikacjami Free | Plik |
|---|---|---|---|---|
| Agent Nexus | `nexus-agent` | jeden asystent, jedna historia rozmów, jedna kolejka pracy w tle z piaskownicą; jedyny punkt ekosystemu, który wywołuje model (Claude Agent SDK rozliczany kluczem API) | działa we wszystkich 10 aplikacjach przez punkty rozszerzeń; czyta dane aplikacji tokenem delegowanym po zgodzie w Memory | `docs/architecture/agent-nexus.md` |
| Nexus AI | `nexus-ai` | czat, rozmowa głosowa i dyktowanie, analiza plików, OCR, tłumaczenie, tryb badawczy, rozmowa z dokumentami, opis obrazu | załączniki z Cloud; działania `cloud.file.summarize`, `cloud.file.extract_text`, `photos.photo.describe`, `chat.message.translate` | `docs/architecture/ai.md` |
| Nexus Memory | `nexus-memory` | pamięć projektów, dokumentów, rozmów i preferencji; katalog zgód agenta na dane aplikacji z dziennikiem dostępu (cofnięcie zgody działa w ≤ 60 s) | Password i Wallet poza katalogiem zgód; wyszukiwanie semantyczne w Search i Photos | `docs/architecture/memory.md` |
| Nexus Workspace | `nexus-workspace` | przestrzenie `personal`, `project`, `team` z członkami i rolami, folderem w Cloud, pamięcią przestrzeni, rozmowami i projektami kodu (git, terminal) | prowadzi przestrzeń zespołu organizacji Business (konta Business tej samej domeny) | `docs/architecture/workspace.md` |
| Nexus Builder | `nexus-builder` | strony WWW, sklepy, CRM, PMS i aplikacje budowane przez Agenta, publikowane pod subdomeną hostingu albo własną domeną | strony opublikowane działają dla odwiedzających bez konta | `docs/architecture/builder.md` |
| Nexus Studio | `nexus-studio` | generowanie obrazów, logo i identyfikacja, ikony, edycja (tło, powiększanie, kadrowanie, edycja opisem), eksport | działania `cloud.image.edit_assist`, `photos.photo.edit_assist`, `photos.people.group_faces` | `docs/architecture/studio.md` |
| Nexus Video | `nexus-video` | montaż ze zdjęć i klipów z Cloud, operacje na nagraniu, animacje z szablonów | film z albumu Photos lub zaznaczonych plików Cloud | `docs/architecture/video.md` |
| Nexus Audio | `nexus-audio` | synteza mowy, transkrypcja i napisy, spoty, muzyka, obróbka dźwięku, klony głosu za zgodą | dostawca mowy dla trybu głosowego Nexus AI i lektora Video | `docs/architecture/audio.md` |
| Nexus Agents | `nexus-agents` | agenci specjalistyczni z wersjami, automatyzacje uruchamiane harmonogramem lub zdarzeniem z aplikacji, zadania w przeglądarce Nexus One z potwierdzeniami | konsumuje zdarzenia aplikacji tylko w imieniu kont Premium; działanie `one.browser.actor` | `docs/architecture/agents.md` |

Zasady obowiązujące w całej warstwie Premium:

| Zasada | Skutek dla użytkownika |
|---|---|
| jeden silnik | każda rozmowa i każda praca (z Nexus AI, z punktu w Mail, z Builder) trafia do jednej historii i jednego rozliczenia |
| działania nieodwracalne tylko po zatwierdzeniu | wysyłkę poczty i czatu, usunięcie wydarzenia, scalenie kontaktów agent przygotowuje jako prośbę; wykonuje użytkownik |
| Agent nie dostaje haseł bez wskazania | Nexus Password i Nexus Wallet są poza katalogiem zgód stałych; Agent dostaje wyłącznie wpisy i obiekty wskazane przez użytkownika w danym działaniu (odwołanie jawne, `grant_kind=explicit_ref`; Password — udział `agent-shares`) |
| kierunek wywołań jeden | usługa Premium woła API aplikacji Free tokenem z wymiany; serwer aplikacji Free nigdy nie woła usługi Premium |

### 4.2 Plany i ceny (decyzja właściciela 04.10.2026)

Wartości wiążące — `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”; jedyne źródło cen w kodzie: `nexus-billing/config/catalog/cennik.json` (artefakt czytany przez witrynę, Nexus Home i Wallet), limity — `tiers.yaml`. Ceny Stripe porównywane z plikiem przy starcie `nexus-billing` — rozjazd blokuje sprzedaż planu.

| Parametr | Free | Personal Standard | Personal Premium | Professional | Business | Ultra AI |
|---|---|---|---|---|---|---|
| `nexus_plan` / `nexus_tier` | `free` / `free` | `standard` / `standard` | `premium` / `premium` | `premium` / `professional` | `premium` / `business` | `premium` / `ultra` |
| cena netto / mies. (+ 23% VAT) | 0 zł | 8,50 zł | 89 zł | 249 zł | 449 zł | 889 zł |
| cena netto / rok (12 miesięcy w cenie 11) | — | 93,50 zł | 979 zł | 2 739 zł | 4 939 zł | 9 779 zł |
| zawartość | Nexus Home + 10 aplikacji (Cloud i Photos bez miejsca) | Nexus Home + 10 aplikacji | + Agent Nexus i 8 usług | jak Personal Premium | jak Professional + własna domena poczty i łączenie usług z kontami Business tej samej domeny | jak Professional |
| miejsce | poczta 50 MB, bilety 10 MB | 100 MB | 1 GB | 2 GB | 4 GB | 2 GB |
| zakres pracy Agenta (kredyty, wewnętrznie) | — | — | 4 000 / okres | 20 000 | 20 000 | 80 000 |

Wspólne: bez okresu próbnego; bez sprzedaży miejsc; 1 skrzynka na użytkownika; liczba zadań Agenta naraz bez limitu (ogranicza ją zakres pracy); przedłużenie dostępu 20, 50, 100, 150, 200 zł netto w planach z AI. Kredyty są wewnętrzną jednostką pracy Agenta Nexus: żadna treść dla klienta nie pokazuje słowa „kredyt” ani liczb — Nexus Home i Wallet pokazują udział zużycia (pasek), cennik opisuje zakres słownie („×5”, „×20”). Ceny na witrynie i banerach — netto z dopiskiem „+ 23% VAT”; kwota z VAT na ekranie zakupu i w kasie. Kod wewnętrzny poza sprzedażą: `internal_unlimited` (konto właściciela instalacji).

### 4.3 Stany konta widziane przez użytkownika

Niezmiennik wiążący: `nexus_plan=premium ⇒ nexus_active=true`; okresu próbnego nie ma.

| Stan | `nexus_plan` / `nexus_active` | Co widzi w Nexus Home | Usługi Premium |
|---|---|---|---|
| konto niepotwierdzone | `free` / `false` | aplikacje Free bez skrzynki i bez Nexus One, komunikat „Potwierdź adres” | zablokowane |
| Free | `free` / `true` | 10 kafelków (Cloud i Photos z banerem propozycji planu), sekcja planów z Agentem Nexus z przyciskiem „Zobacz plany” | zablokowane, jedna pozycja oferty w przełączniku |
| Personal Standard | `standard` / `true` | 10 kafelków z miejscem 100 MB, sekcja planów z Agentem Nexus | zablokowane |
| plan z AI (Personal Premium, Professional, Business, Ultra AI) | `premium` / `true` | odznaka z nazwą planu, karta Agenta na panelu | dostępne |
| plan płatny — rezygnacja do końca okresu | według planu / `true` | baner z datą przejścia na Free | dostępne do końca okresu |
| plan płatny — zaległa płatność (okres łaski) | według planu / `true` | komunikat „Płatność nie przeszła” | dostępne |
| plan zakończony | `free` / `true` | „Plan wygasł” + propozycja planu | zablokowane; dane Premium zamrożone (rozdz. 4.4) |
| członek organizacji Business | `premium` / `true` | jak plan z AI + wspólne usługi organizacji (dysk, czat, pokoje, przestrzeń `team`) | dostępne; własne kredyty |

### 4.4 Utrata Premium

| Element | Zachowanie |
|---|---|
| aplikacje Free i ich dane | bez zmian |
| działania w punktach rozszerzeń | wracają do stanu Free (`hidden` albo zaślepka) przy najbliższym odświeżeniu kontekstu powłoki |
| rozmowy, pamięć, projekty Premium | zamrożone, tylko odczyt i eksport; usunięcie po 90 dniach z powiadomieniami w dniach 0, 60, 76, 89 (`docs/adr/0013-security-and-gdpr.md` rozdz. 9.4) |
| miejsce ponad limit planu (w Free każdy plik po zmianie planu) | stan „nad limitem” z banerem propozycji wyższego planu: odczyt, pobieranie i usuwanie działają, nowe pliki zablokowane; bez automatycznego usuwania |
| prawa nabyte obecnych klientów (przestrzeń, skrzynki z dzisiejszych planów) | zachowane, dopóki trwa subskrypcja; pokazywane w Wallet jako „Warunki Twojej dotychczasowej subskrypcji” |

## 5. Mapa aplikacji i usług

Adresy w wariancie poddomen (rekomendacja; decyzja właściciela — rozdział „Adresy i domeny”). Porty według rozstrzygnięcia wiążącego „Porty” (`docs/architecture/overview.md`, załącznik „Porty, konta i bazy 26 składników”): blok `9200 + 10·n`, produkcja `+0` API i `+1` port wewnętrzny, przedsionek składnika `+5`/`+6`, przedsionek ekosystemu `+7`/`+8`.

| `n` | Id | Nazwa | Rodzaj | Obszar (`category` rejestru) | Repozytorium | Adres (poddomeny) | Blok portów | Działania Premium |
|---|---|---|---|---|---|---|---|---|
| 0 | `home` | Nexus Home | fundament | Tożsamość | `nexus-home/kod/panel-konta` | `home.danaco-nexus.pl` | 9200–9209 | 1 (`home.dashboard.agent`) |
| 7 | `mail` | Nexus Mail | Free | Komunikacja | `nexus-mail` | `mail.danaco-nexus.pl` | 9270–9279 | 5 |
| 8 | `one` | Nexus One | Free | Internet | `nexus-one` | `one.danaco-nexus.pl` (strona, API i Sync) | 9280–9289 | 8 |
| 9 | `cloud` | Nexus Cloud | Free | Dane | `nexus-cloud` | `cloud.danaco-nexus.pl` (istnieje) | 9290–9299 | 6 |
| 10 | `photos` | Nexus Photos | Free | Zdjęcia | `nexus-photos` | `photos.danaco-nexus.pl` | 9300–9309 | 5 |
| 11 | `calendar` | Nexus Calendar | Free | Organizacja | `nexus-calendar` | `calendar.danaco-nexus.pl` | 9310–9319 | 7 |
| 12 | `contacts` | Nexus Contacts | Free | Organizacja | `nexus-contacts` | `contacts.danaco-nexus.pl` | 9320–9329 | 4 |
| 13 | `password` | Nexus Password | Free | Bezpieczeństwo | `nexus-password` | `password.danaco-nexus.pl` (wymagany w każdym wariancie) | 9330–9339 | 3 |
| 14 | `wallet` | Nexus Wallet | Free | Finanse | `nexus-wallet` | `wallet.danaco-nexus.pl` | 9340–9349 | 4 |
| 15 | `chat` | Nexus Chat | Free | Społeczność | `nexus-chat` | `chat.danaco-nexus.pl` | 9350–9359 | 4 |
| 16 | `search` | Nexus Search | Free | Wyszukiwanie | `nexus-search` | `search.danaco-nexus.pl` | 9360–9369 | 4 |
| 17 | `agent-nexus` | Agent Nexus | Premium | Nexus Premium | `nexus-agent` | `agent.danaco-nexus.pl` | 9370–9379 | dostawca |
| 18 | `ai` | Nexus AI | Premium | Nexus Premium | `nexus-ai` | `ai.danaco-nexus.pl` | 9380–9389 | dostawca |
| 19 | `memory` | Nexus Memory | Premium | Nexus Premium | `nexus-memory` | `memory.danaco-nexus.pl` | 9390–9399 | dostawca |
| 20 | `workspace` | Nexus Workspace | Premium | Nexus Premium | `nexus-workspace` | `workspace.danaco-nexus.pl` | 9400–9409 | — |
| 21 | `builder` | Nexus Builder | Premium | Nexus Premium | `nexus-builder` | `builder.danaco-nexus.pl` + domena hostingu stron klientów (decyzja „domena hostingu stron Builder”, rozdz. 16) | 9410–9419 | — |
| 22 | `studio` | Nexus Studio | Premium | Nexus Premium | `nexus-studio` | `studio.danaco-nexus.pl` | 9420–9429 | dostawca |
| 23 | `video` | Nexus Video | Premium | Nexus Premium | `nexus-video` | `video.danaco-nexus.pl` | 9430–9439 | — |
| 24 | `audio` | Nexus Audio | Premium | Nexus Premium | `nexus-audio` | `audio.danaco-nexus.pl` | 9440–9449 | — |
| 25 | `agents` | Nexus Agents | Premium | Nexus Premium | `nexus-agents` | `agents.danaco-nexus.pl` | 9450–9459 | dostawca (`one.browser.actor`) |

Elementy fundamentu bez interfejsu dla klienta: `tozsamosc` (`nexus-identity`, n = 1, trasy na hoście wystawcy `danaco-nexus.pl`), `platforma` (`nexus-platform`, n = 2, panel operatora tylko tunelem SSH do `127.0.0.1:<port>`), `platnosci` (`nexus-billing`, n = 3), `design` (`nexus-design`, n = 4, dokumentacja komponentów `design.przedsionek.danaco-nexus.pl`), `witryna` (`nexus-website`, n = 5, `danaco-nexus.pl`), `migracja` (n = 6, katalog `nexus-platform/migracje`). Porty 8930–8999 i 9180 zostają dla obecnego Nexusa, Nexus One Sync i diagnostyki serwera.

Kolumna „Działania Premium”: liczba działań zadeklarowanych przez aplikację w `extensions/premium.json` (razem 50 w 10 aplikacjach i 1 w Nexus Home); „dostawca” — usługa Premium rejestruje implementacje działań w `extensions.json`.

### 5.1 Wspólne magazyny danych (dlaczego aplikacje „wiedzą o sobie”)

| Magazyn | Właściciel | Aplikacje, które z niego korzystają | Protokoły |
|---|---|---|---|
| Stalwart 0.16.24, jedna instancja (adopcja produkcyjnej na miejscu) | `nexus-mail` (plan NDJSON, `control-plane` jedynym zarządcą kont) | Calendar (kalendarze, zadania, notatki), Contacts | JMAP, CalDAV, CardDAV, IMAP, SMTP Submission |
| Nextcloud na FrankenPHP (konto `uid` = `sub`, kwota dynamiczna) | `nexus-cloud` | Photos (`/Zdjęcia`), Chat (`/Nexus Chat/`), Wallet (`/Wallet/`), Mail (`/Nexus Mail/`), One (`/Kopie zapasowe/Nexus One`), usługi Premium (`Nexus/AI`, `Nexus/Studio`, `Nexus/Video`, `Nexus/Audio`) | WebDAV, trasy usługowe `/api/cloud/v1/internal/users/{sub}/files*` |
| serwer Chromium Sync (`nexus_one`) | `nexus-one` | Password (szyfrogramy haseł i passkeys) | protokół Sync (przeglądarka), REST `/api/one/v1/sync/*` (Password) |
| licznik przestrzeni `storage.bytes` | `nexus-billing` | składowe raportują `nexus-cloud` i `nexus-mail` | `PUT /api/billing/v1/internal/entitlements/{sub}/usage/storage.bytes` |
| indeks przekrojowy (pochodny) | `nexus-search` | zasilany przez Mail, Cloud, Photos, Calendar, Contacts, Chat | zdarzenia + `GET /api/<id>/v1/internal/search-documents/{id}` |
| profil i preferencje | `nexus-home` | wszystkie aplikacje (motyw, język, strefa czasowa, ciche godziny) | zdarzenie `home.preferences.changed`, pakiet `@nexus/preferences-client` |

Każde konto Nexus Home ma konto Stalwarta od chwili założenia — także bez adresu `@nexus.mail.pl` — żeby Calendar i Contacts działały bez skrzynki pocztowej.

## 6. Usługi wspólne widziane przez użytkownika

| Usługa | Co widzi użytkownik | Dostawca | Interfejs |
|---|---|---|---|
| Logowanie jednokrotne | jeden ekran logowania `danaco-nexus.pl/zaloguj`; przejście między aplikacjami bez ponownego logowania | `nexus-identity` (logika), `nexus-home/nexus-home-app/apps/home-login` (ekrany) | OIDC (wystawca `danaco-nexus.pl`), sesja dostawcy `__Host-nexus_id`, w aplikacjach sesje BFF `__Host-nexus_<id>_session` po `prompt=none` |
| Powłoka | ten sam pasek górny w Nexus Home i każdej aplikacji | `nexus-design` (`@nexus/design-shell`, React i Lit) | `GET /api/<id>/v1/shell/context` na pochodzeniu aplikacji (BFF pyta Nexus Home `GET /api/home/v1/internal/accounts/{sub}/shell-context`) |
| Wyszukiwanie | pole „Szukaj” w pasku każdej aplikacji (`/` lub Ctrl K), wstępny filtr bieżącej aplikacji | `nexus-search` | strona wyników `{search}/?q=` |
| Powiadomienia | dzwonek z licznikiem w pasku, centrum powiadomień w Nexus Home, Web Push, powiadomienia natywne (FCM/APNs bez treści w ładunku), e-mail z `noreply@`; ciche godziny i preferencje na aplikację | moduł `notifier` w `nexus-home` (temat „Powiadomienia w ekosystemie Nexus”) | aplikacja publikuje zdarzenie; `notifier` pobiera podgląd `GET /api/<id>/v1/internal/notification-previews/{object_id}` |
| Miejsce | pasek zajętości miejsca planu (w Free — poczty i biletów) w panelu Nexus Home i w Cloud; przy progach 80 % i 100 % baner z propozycją wyższego planu | `nexus-billing` (licznik), `nexus-cloud` i `nexus-mail` (pomiar) | `billing.usage.threshold_reached` |
| Plan i płatności | ekran „Plan i płatności” w Nexus Home (zakup, zmiana karty, rezygnacja); widok faktur i historii w Wallet | `nexus-billing` + Stripe | Stripe Checkout, Customer Portal |
| Pomoc | pozycja „Pomoc” w menu konta każdej aplikacji (zawsze w tym samym miejscu), centrum pomocy `danaco-nexus.pl/help/<aplikacja>` | `nexus-website` (strony), eksport treści tematu „Wsparcie i eksploatacja” | — |
| Zgłoszenia | „Zgłoś problem” w menu konta, formularz `/contact` w witrynie, zgłoszenie nadużycia w czacie | moduł `support` w `nexus-platform` (`docs/adr/0015-support-and-operations.md`) | `POST /api/platform/v1/support/kontakt`, zdarzenie `chat.report.created` |
| Stan usług | kafelek „Przerwa w działaniu” w panelu i przełączniku, strona stanu | Nexus Home (`app_maintenance`), temat „Wsparcie i eksploatacja” | rekomendacja tego tematu: `status.danaco-nexus.pl` |
| Eksport i usunięcie konta | jeden przycisk w Nexus Home dla wszystkich aplikacji | `nexus-identity` koordynuje, każdy składnik wykonuje | rozdz. 8.5–8.6 |

## 7. Naczynia połączone — przepływy między aplikacjami

Przepływ = to, co użytkownik widzi jako „aplikacje działają razem”. Żaden przepływ Free nie przechodzi przez Agenta Nexus. Trasy wewnętrzne (`/api/<id>/v1/internal/…`) są wystawione wyłącznie na porcie wewnętrznym i wymagają tokenu usługi z zakresem `nexus.<id>.internal`. Kroki w zapisie `<składnik>.<numer>` według planów wykonawczych.

| Nr | Z — do | Akcja użytkownika | Mechanizm | Kroki (dostawca — odbiorca) |
|---|---|---|---|---|
| Przepływ 01 | Mail — Cloud | „Zapisz załącznik w Cloud” | BFF webmaila pobiera blob przez JMAP i zapisuje go trasą `POST /api/cloud/v1/internal/users/{sub}/files` w folderze `/Nexus Mail/`; skan antywirusowy, rezerwacja przestrzeni; brak miejsca — 429 `limit-planu` | „Trasy usługowe dla aplikacji” (Cloud) — „Webmail w powłoce Nexus Home” (Mail) |
| Przepływ 02 | Cloud — Mail | „Wyślij odnośnik” | `POST /api/cloud/v1/shares` (link z hasłem i datą) — adres `https://cloud.danaco-nexus.pl/s/<token>` w szkicu webmaila | „Kosz, wersje, udostępnianie” (Cloud) — „Webmail w powłoce Nexus Home” (Mail) |
| Przepływ 03 | Mail — Calendar | zaproszenie w wiadomości — „Odpowiedz” / „Otwórz w kalendarzu” | Stalwart przetwarza iTIP; Calendar czyta zaproszenia (`GET /api/calendar/v1/invitations`), odpowiedź `POST /api/calendar/v1/events/{event_id}/rsvp` | „Środowiska planu `production`, `test`, `przedsionek` w `stalwart-plan`” (Mail) — „Zaproszenia iTIP/iMIP” (Calendar) — „Webmail w powłoce Nexus Home” (Mail) |
| Przepływ 04 | Calendar — Mail | zaproszenie uczestników | `POST /api/calendar/v1/events` z `invite: true` — iMIP przez SMTP Stalwarta | „Środowiska planu `production`, `test`, `przedsionek` w `stalwart-plan`” (Mail) — „Zaproszenia iTIP/iMIP” (Calendar) |
| Przepływ 05 | Contacts — Mail, Calendar, Chat | podpowiedź adresu | `GET /api/contacts/v1/suggestions?q=&context=mail\|calendar\|chat` przez pakiet `suggest-client` (p95 < 50 ms) | „Podpowiedzi adresów” (Contacts) — „Webmail w powłoce Nexus Home” (Mail), „Aplikacja webowa” (Calendar), „Aplikacja web w powłoce `@nexus/design-shell`” (Chat) |
| Przepływ 06 | Mail — Contacts | „Dodaj nadawcę do kontaktów” | `POST /api/contacts/v1/contacts/from-address`, idempotentne po adresie | „Podpowiedzi adresów” (Contacts) — „Webmail w powłoce Nexus Home” (Mail) |
| Przepływ 07 | Photos — Cloud | każde zdjęcie jest plikiem w Cloud | oryginały w `/Zdjęcia`; Photos konsumuje `cloud.file.*` (grupa `photos.ingest`) i czyta oryginał `GET /api/cloud/v1/internal/users/{sub}/files/{file_id}/content`; usunięcie w Photos = kosz Cloud | „Zakładanie kont i tabela `cloud_accounts`” (Cloud), „Trasy usługowe dla aplikacji” (Cloud), „Most Nextclouda i zdarzenia `cloud.*`” (Cloud) — „Folder zdjęć i dostęp do Cloud” (Photos), „Indeksowanie i EXIF” (Photos) |
| Przepływ 08 | telefon — Photos | wysłanie zdjęć z telefonu | zamiar przesłania z SHA-256 (deduplikacja) — kawałki przesyłaniem wznawialnym Cloud — zatwierdzenie; `photos.upload.completed` — powiadomienie | „Składowa `cloud` licznika” (Cloud), „Przesyłanie wznawialne” (Cloud) — „Przesyłanie z telefonu (API i PWA)” (Photos) |
| Przepływ 09 | One — Password | hasła zapisane w przeglądarce widoczne i edytowalne w Nexus Password | magazyn = serwer Sync (szyfrogramy, odszyfrowanie tylko u klienta); Password używa kontraktu REST `/api/one/v1/sync/*` (odbiorca `nexus-one`); reset danych Sync — `one.sync.reset` | „Kontrakt REST dla Nexus Password” (One) — „BFF i dostęp do Sync” (Password), „Testy kontraktu dostępu do Sync po stronie Nexus Password” (Password); „Pierwsze wydanie serwera Sync do produkcji wewnętrznej” (One) — „Wydanie do produkcji wewnętrznej” (Password) |
| Przepływ 10 | One — Calendar | notatki w panelu bocznym przeglądarki | łatka panelu: `GET /api/calendar/v1/notes`, `POST /notes` (`Idempotency-Key`), `PUT /notes/{note_id}` (`If-Match`, 412 — konflikt w panelu); migracja plików `Nexus/Notatki/*.md` narzędziem `notes-from-nextcloud` | „Notatki” (Calendar), „Kontrakt dla Nexus One i Nexus Home” (Calendar), „Wydanie” (Calendar) — „Notatki panelu bocznego przez API `nexus-calendar`” (One) |
| Przepływ 11 | Calendar — One, Nexus Home | karta „Następne” na nowej karcie i na panelu startowym | `GET /api/calendar/v1/upcoming` | „Rdzeń API i BFF” (Calendar) — „Chmura i kalendarz w przeglądarce na API aplikacji Free” (One), „Rejestr, stan aplikacji i panel startowy” (Nexus Home) |
| Przepływ 12 | Wallet — `nexus-billing` — Nexus Home | widok planu i faktur; zakup Premium, zmiana karty | Wallet czyta `/api/billing/v1/*` (odbiorca `nexus-billing`, tylko `GET`); zapisy wykonuje Nexus Home; zdarzenia `billing.subscription.changed`, `billing.entitlements.changed`, `billing.invoice.paid`, `billing.payment.failed` — Wallet i `notifier` | kroki od „Paczka kontraktowa dla usług Premium” (Płatności) do „Klienci dla ekranów” (Płatności) — kroki od „Odczyt `nexus-billing` i testy kontraktowe” (Wallet) do „Zdarzenia i cykl życia konta” (Wallet) |
| Przepływ 13 | Wallet — Cloud | import biletu PDF | zapis w `/Wallet/` trasą usługową Cloud; plik liczy się do limitu biletów w Free (10 MB) albo do miejsca planu; Wallet sprawdza miejsce `GET /api/cloud/v1/internal/users/{sub}/quota` | „Trasy usługowe dla aplikacji” (Cloud) — „Przepustki” (Wallet) |
| Przepływ 14 | Chat — Cloud | wysłanie pliku w rozmowie | załącznik w Cloud nadawcy, folder `/Nexus Chat/`, trasa usługowa zapisu z prawem trwałego usunięcia; skan i kwota Nextclouda | „Trasy usługowe dla aplikacji” (Cloud), „Most Nextclouda i zdarzenia `cloud.*`” (Cloud) — „Załączniki jako przekaz” (Chat) |
| Przepływ 15 | One — Search | zapytanie z paska adresu i nowej karty | „Nexus Search” na liście wyszukiwarek (`{search}/?q={searchTerms}`); pole `<nexus-search-box>` z `GET /api/search/v1/suggest`, wyniki lokalne historii i zakładek dokładane w przeglądarce, bez wysyłania na serwer | „Interfejs” (Search) — „Nexus Search w przeglądarce” (One) — „Osadzenie w powłoce i w Nexus One” (Search) |
| Przepływ 16 | wszystkie — Search | „Szukaj wszędzie” | zdarzenia zmian — indeksator (grupa `search.indexer`) — `GET /api/<id>/v1/internal/search-documents/{id}`; włączanie źródeł: mail — cloud — contacts — calendar — photos — chat | „Zdarzenia i trasy dla innych składników” (Mail), „Most Nextclouda i zdarzenia `cloud.*`” (Cloud), „Dokumenty dla indeksu Search” (Cloud), „Zdarzenia `contacts.*`” (Contacts), „Proces `worker`” (Calendar), „Dokumenty wyszukiwania” (Calendar), „Zdarzenia `photos.*` i dokumenty Search” (Photos), „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień” (Chat) — „Odwzorowania sześciu źródeł” (Search) |
| Przepływ 17 | wszystkie — powiadomienia | nowa poczta, przypomnienie, wiadomość czatu, płatność, nowe logowanie | zdarzenie na szynie Valkey Streams — `notifier` (grupa `home.notifier`) — kanały według preferencji; treść tylko przez trasę podglądu aplikacji | źródła — kroki tematu „Powiadomienia w ekosystemie Nexus”: „Pełny katalog źródeł”, „Kontrakt `notification-previews`” |
| Przepływ 18 | Contacts — Calendar | wybór uczestników | `GET /api/contacts/v1/suggestions?context=calendar`, grupy rozwijane do adresów | „Podpowiedzi adresów” (Contacts) — „Aplikacja webowa” (Calendar) |
| Przepływ 19 | Mail — Cloud | eksport skrzynki (na żądanie i przed skasowaniem po 30 dniach karencji) | `POST /api/mail/v1/exports` — archiwum w `/Nexus Mail/`; brak miejsca — archiwum do pobrania `GET /api/mail/v1/exports/{id}/download` | „Trasy usługowe dla aplikacji” (Cloud) — „`control-plane`” (Mail) |
| Przepływ 20 | One — Cloud | panel plików, zapis pobrań, kopia profilu przeglądarki | WebDAV z hasłem aplikacji urządzenia `POST /api/cloud/v1/devices/{device_id}/webdav-credentials`; kopia profilu ≤ 1 MiB, 3 kopie na konto | „Poświadczenia WebDAV urządzeń” (Cloud) — „Chmura i kalendarz w przeglądarce na API aplikacji Free” (One), „Kopia profilu w granicach przestrzeni Free” (One) |
| Przepływ 21 | Mail, Cloud, Chat, Photos, Wallet, One — Nexus Home | pasek przestrzeni | jeden licznik `storage.bytes` w `nexus-billing`; składowe raportują `nexus-cloud` i `nexus-mail`; progi — `billing.usage.threshold_reached` | „Składowa `cloud` licznika” (Cloud), „Kwota dynamiczna Nextclouda” (Cloud), „Zdarzenia i trasy dla innych składników” (Mail) — „Rejestr, stan aplikacji i panel startowy” (Nexus Home) |
| Przepływ 22 | Nexus Home — wszystkie | zmiana imienia, języka, strefy czasowej, motywu | `home.preferences.changed`, `home.settings.changed`, `home.profile.changed` + `@nexus/preferences-client` | „Profil” (Nexus Home), „Pakiet `@nexus/preferences-client`” (Nexus Home) — aplikacje |
| Przepływ 23 | Mail — Contacts | „Ostatnio używane” adresy | BFF webmaila po wysyłce woła `POST /api/contacts/v1/suggestions/usage` z adresami odbiorców | „Podpowiedzi adresów” (Contacts) — „Webmail w powłoce Nexus Home” (Mail) (rozbieżność w `docs/architecture/contacts.md` — rozdz. 14 poz. „ostatnio używane” adresy) |
| P24 | Chat, Nexus Home, witryna — wsparcie | „Zgłoś problem”, zgłoszenie nadużycia | formularz — moduł `support` w `nexus-platform`; `chat.report.created` | „Moderacja i ochrona przed spamem” (Chat), „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień” (Chat) — „Moduł `support`” (temat „Wsparcie i eksploatacja”) |
| Przepływ 25 | Nexus Home — Cloud, Mail | „Udostępnij do Nexus” z telefonu lub innej aplikacji | `POST {home}/share-target` (cel udostępniania PWA i powłok natywnych) — dostarczenie do Cloud albo Mail; w Premium także do rozmowy z Agentem | „Organizacja Business i udostępnianie” (Nexus Home) — „Trasy usługowe dla aplikacji” (Cloud), „Webmail w powłoce Nexus Home” (Mail) |

Przepływy wyłącznie Premium (Agent Nexus jako „jedna inteligencja”):

| Nr | Przepływ | Mechanizm |
|---|---|---|
| Przepływ 1 | „Zapytaj Agenta Nexus” w kontekście obiektu dowolnej aplikacji | slot powłoki — `POST {agent}/api/agent/v1/actions` do BFF Agenta (`extension_id`, `context` z samymi identyfikatorami, `input`); Agent czyta treść przez API aplikacji tokenem delegowanym wydanym przez `nexus-identity` po decyzji `allow` w Memory |
| Przepływ 2 | Agent przygotowuje szkic odpowiedzi w Mail, wydarzenie w Calendar z wiadomości, zadania z notatki | wynik jako prośba do zatwierdzenia (`agent.interactions`, `kind=approval`); zapis wykonuje aplikacja po decyzji użytkownika |
| Przepływ 3 | jedna pamięć między aplikacjami | Memory składa kontekst `GET /api/memory/v1/context`; zgody per aplikacja w trybach `on_demand` i `indexed`; dziennik dostępu w Memory |
| Przepływ 4 | automatyzacje na zdarzeniach aplikacji | Nexus Agents konsumuje zdarzenia szyny tylko dla kont Premium (na przykład nowa faktura w Mail — przepustka w Wallet) |
| Przepływ 5 | film lub grafika z Photos i Cloud | działania `photos.*`, `cloud.*` rejestrowane przez Agenta; render w kolejce `nexus-agent`, wynik w `Nexus/Video` albo `Nexus/Studio` w Cloud użytkownika |
| Przepływ 6 | Agent w przeglądarce | panel boczny i karta „Zapytaj Nexus” w Nexus One; zadania w przeglądarce z potwierdzeniami (`one.browser.actor`, Nexus Agents) |

## 8. Ścieżki użytkownika

### 8.1 Rejestracja — Nexus Home — pierwsze uruchomienie aplikacji

| Krok | Gdzie | Co widzi użytkownik | Co dzieje się technicznie | Kryterium (E2E) |
|---|---|---|---|---|
| 1 | witryna, na przykład `danaco-nexus.pl/apps/mail` | „Załóż konto” | `GET {home}/api/home/v1/auth/login?screen=register&plan=free&app=mail&source=witryna-<strona>` — `/oauth/authorize?prompt=create` | krok „Wezwania do działania” (Witryna): przycisk kończy się na ekranie rejestracji z kontekstem `plan=free&app=mail` |
| 2 | `danaco-nexus.pl/zaloguj/rejestracja?interakcja=<id>` | formularz: imię, adres kontaktowy, hasło (min. 12 znaków), zgody | `POST /api/identity/v1/registrations`; `identity.account.created` z `signup_context` | konto w `nexus_identity`, zdarzenie w strumieniu `nexus:events:identity` |
| 3 | wiadomość e-mail | odnośnik potwierdzenia | `/zaloguj/potwierdzenie?token=<t>` — `POST /api/identity/v1/registrations/verify`; `identity.account.email_verified` — `nexus_active=true` | po potwierdzeniu token zawiera zakresy `nexus.mail`, `nexus.one` |
| 4 | Nexus Home `{home}/` | panel: 10 kafelków, sekcja Nexus Premium (zablokowana, jedna oferta), pasek zajętości poczty („0 MB z 50 MB”), lista „Pierwsze kroki” (profil, adres `@nexus.mail.pl`, drugi składnik) | rejestr aplikacji `registry/apps.json` + migawka uprawnień | krok „Testy E2E Playwright” (Nexus Home) (E2E 1): rejestracja z witryny — panel Free — 10 kafelków, 9 usług zablokowanych |
| 5 | Nexus Mail (pierwsze wejście albo karta w Home) | wybór adresu `@nexus.mail.pl` z podpowiedziami i sprawdzaniem dostępności | `GET /api/mail/v1/mailbox/availability?local_part=`, `POST /api/mail/v1/mailbox` (druga skrzynka w Free — odmowa z limitu `mail.mailboxes`); `control-plane` zakłada skrzynkę w istniejącym koncie Stalwarta i zapisuje adres w `nexus-identity`; `mail.mailbox.created`; wiadomość powitalna | krok „Webmail w powłoce Nexus Home” (Mail): założenie adresu — wysyłka i odbiór |
| 6 | Calendar, Contacts | domyślny kalendarz „Kalendarz”, lista „Zadania”, książka adresowa | obiekty zakładane leniwie przy pierwszym żądaniu (10 równoległych żądań — jeden komplet) | kroki „Rdzeń API i BFF” (Calendar), „Rdzeń API i BFF” (Contacts) |
| 7 | Cloud, Photos | w Free baner z propozycją planu Personal Standard; od planu Standard pusta przestrzeń i folder `/Zdjęcia` | konto Nextcloud zakładane idempotentnie (`cloud.provisioning` albo przy pierwszym żądaniu); `cloud.account.provisioned` — Photos zakłada `/Zdjęcia` | krok „Zakładanie kont i tabela `cloud_accounts`” (Cloud) (20 równoczesnych żądań — jedno konto), krok „Folder zdjęć i dostęp do Cloud” (Photos) (≤ 30 s) |
| 8 | przejście do dowolnej aplikacji | aplikacja otwiera się bez ekranu logowania | BFF aplikacji: OIDC kod + PKCE z `prompt=none` przy aktywnej sesji dostawcy | E2E: Home — Mail bez ekranu logowania |
| 9 | Cloud na komputerze i telefonie | „Połącz komputer” z kodem QR | Login Flow v2 Nextclouda z `user_oidc` (klient `nexus-cloud-web`); dzisiejsze `forward_auth` i `user_saml` wygaszane | krok „Logowanie do Nextcloud przez `user_oidc` z klientem `nexus-cloud-web`” (Cloud) |
| 10 | Nexus One | instalacja z `danaco-nexus.pl/download`, logowanie kontem Nexus, fraza synchronizacji (≥ 12 znaków) | OIDC z PKCE (klient `nexus-one-desktop`, odbiorca `nexus-one`); `one.device.registered` | kroki „Przeglądarka” (One), „Fraza synchronizacji” (One) |

### 8.2 Przełączanie aplikacji

| Element | Zachowanie |
|---|---|
| przełącznik | kafel Nexus w lewym rogu paska otwiera panel „Twoje aplikacje”: Nexus Home i 10 aplikacji z etykietą obszaru; pod spodem sekcja „Nexus Premium” |
| sesja | jedno logowanie u dostawcy; każda aplikacja ma własną sesję BFF zdobytą bez ekranu logowania |
| kontekst | przejście z obiektu do obiektu (na przykład z wyniku wyszukiwania do wiadomości) przez adres głęboki aplikacji docelowej z rejestru, nie przez kopię danych |
| stan aplikacji | `planned` — pominięte (klient widzi wyłącznie produkty wydane, decyzja właściciela 04.10.2026); `maintenance` — „Przerwa techniczna” z godziną; `hidden` — pominięte |

### 8.3 Przejście do Premium

| Krok | Gdzie | Zachowanie |
|---|---|---|
| 1 | działanie `teaser` w aplikacji Free | zaślepka z banerem; wyświetlenie (raz na sesję i punkt) i kliknięcie idą wyłącznie do własnego API aplikacji `POST /api/<id>/v1/premium-extension-events` — `<id>.premium_extension.viewed` / `.activated`; zero żądań do usług Premium |
| 2 | Nexus Home, oferta Premium z parametrem `from=<id działania>` | ceny z `cennik.json`; świeże uwierzytelnienie (`auth_time` ≤ 10 min) przed płatnością |
| 3 | Stripe Checkout | plan i okres (miesiąc albo rok), kwota z VAT przed zapłatą |
| 4 | `nexus-billing` — `nexus-identity` | webhook — nowa migawka — `billing.entitlements.changed`; przy odświeżeniu tokenu `nexus_plan=premium`, zakresy usług Premium |
| 5 | wszystkie aplikacje | działania aktywne bez przeładowania konta i bez migracji danych; w Premium slot wywołuje `POST {agent}/api/agent/v1/actions` (BFF Agenta); karta `home.dashboard.agent` na panelu; usługi Premium w przełączniku |
| rezygnacja | Nexus Home — portal Stripe | do końca okresu pełne Premium, potem stan „Premium zakończone” (rozdz. 4.3–4.4) |

### 8.4 Zmiana profilu i ustawień

| Dane | Właściciel | Jak aplikacje się dowiadują |
|---|---|---|
| imię, adres kontaktowy, hasło, MFA, passkeys, urządzenia | `nexus-identity` | oświadczenia tokenu, `identity.account.updated` |
| awatar, motyw, język, strefa czasowa, ciche godziny, aplikacja startowa | `nexus-home` (zapis z `If-Match`, 412 przy konflikcie) | `home.preferences.changed`, `@nexus/preferences-client` |
| ustawienia aplikacji (na przykład głos Nexus AI) | `nexus-home` `app_settings[<id>]` ze schematem `contracts/ustawienia-aplikacji/<id>.json` | `home.settings.changed` |

### 8.5 Eksport danych

`POST /api/identity/v1/me/exports` z Nexus Home — `identity.account.export_requested` — każdy składnik zapisuje swoją część `PUT /api/identity/v1/internal/exports/{id}/parts/{skladnik}` (termin 72 h) — `identity.account.export_ready` — powiadomienie; archiwum dostępne 7 dni. Eksport nie jest funkcją AI — konto Free eksportuje także zamrożone dane Premium.

### 8.6 Usunięcie konta

| Krok | Zachowanie |
|---|---|
| 1 | Nexus Home — Ustawienia — „Usuń konto”: podsumowanie, co zniknie w każdej aplikacji, propozycja eksportu, świeże uwierzytelnienie, słowo `USUWAM`; `POST /api/identity/v1/me/deletion` |
| 2 | `nexus-identity` synchronicznie zatrzymuje przebiegi Premium `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` (409 `konflikt` przerywa procedurę) |
| 3 | jedna transakcja: konto zablokowane, sesje, tokeny i klucze cofnięte, wiersze `deletion_receipts`, zdarzenie `identity.account.deleted` (= żądanie usunięcia) |
| 4 | każdy składnik (10 aplikacji, Nexus Home, `nexus-billing` z anonimizacją przy zachowaniu faktur, usługi Premium) usuwa dane jako konsument zdarzenia i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` |
| 5 | po komplecie potwierdzeń `identity.account.purged`; ponawianie co 24 h bez limitu; `doctor` ostrzega po 6 h, błąd po 48 h |

## 9. Nawigacja

### 9.1 Powłoka (kierunek „kafel i obszary”, `docs/architecture/design.md` 4.2)

| Element paska (od lewej) | Zachowanie |
|---|---|
| „Przejdź do treści” | widoczny przy fokusie (WCAG) |
| kafel Nexus | otwiera panel aplikacji: ≥ 768 px — panel 360 px z siatką 3 kolumn pod paskiem; < 768 px — arkusz na całą wysokość z listą |
| znak i nazwa bieżącej aplikacji | z rejestru (`product_name`, ikona `app-<id>`) |
| pole wyszukiwania | Nexus Search; na wąskim ekranie przycisk otwierający pole na całą szerokość |
| przyciski aplikacji (`actions`) | maks. 3; na wąskim ekranie w menu „Więcej” |
| Agent Nexus (`shell.bar.agent`) | element powłoki, tylko przy `plan=premium` i `agent` w `services`; w Free węzeł nie powstaje |
| powiadomienia | dzwonek z licznikiem nieprzeczytanych, przejście do centrum w Nexus Home |
| konto | imię, adres, plan („Nexus Free” / „Nexus Premium”), Profil, Bezpieczeństwo, Urządzenia, Motyw (Jasny, Ciemny, Zgodny z systemem), Pomoc, Wyloguj |
| pod paskiem | baner 402 `wymagany-premium` / `limit-planu` z przyciskiem do oferty albo strony przestrzeni |

Panel aplikacji: sekcja „Twoje aplikacje” (Nexus Home i 10 aplikacji z etykietą obszaru i jednozdaniowym opisem) i sekcja „Nexus Premium”. Konto Free widzi w sekcji Premium jedną pozycję „Nexus Premium — Agent Nexus i 8 usług” prowadzącą do oferty, bez dziewięciu zablokowanych ikon. Konto Premium widzi usługi z `services`. Kolejność: ustawienie użytkownika, a bez niego `order` rejestru. Powłoka nie pobiera danych z innych pochodzeń i nie widzi tokenów — jedno żądanie do BFF własnej aplikacji.

### 9.2 Panel startowy Nexus Home

Sekcje: powitanie i plan — komunikaty konta (adres niepotwierdzony, eksport gotowy, próg przestrzeni, nieudana płatność, koniec próby) — „Pierwsze kroki” — „Co dostajesz z kontem” (10 kafelków) — „Nexus Premium” (9 usług: w Free i Personal Standard zablokowane z przyciskiem „Zobacz plany”; w planach z AI dostępne z kartą Agenta `home.dashboard.agent`) — przestrzeń i urządzenia — stan bezpieczeństwa. Stany: ładowanie (szkielety kafelków), pusty, błąd całkowity (kafelki z pamięci service workera), błąd częściowy (`degraded: ["billing"]`), brak sieci, sesja wygasła (`docs/architecture/home.md` 2.7.3).

### 9.3 Nawigacja witryny

Pasek: znak Nexus, „Aplikacje”, „Premium”, „Cennik”, „Pomoc”, „Pobierz”; po prawej „Zaloguj się” i „Załóż konto” (oba prowadzą do tras BFF Nexus Home). Stopka: Aplikacje (10), Premium, Konto i plany, Pomoc (pomoc, wiedza, blog, kontakt, stan usług), wiersz prawny bez adresu siedziby (decyzja właściciela 29.09.2026; adres tylko na `/contact` i w dokumentach prawnych).

### 9.4 Nośniki poza przeglądarką

| Nośnik | Co widzi użytkownik | Źródło |
|---|---|---|
| PWA każdej aplikacji | instalacja z przeglądarki; przy poddomenach osobna PWA na aplikację z własną ikoną | `docs/architecture/design.md` 4.3 |
| aplikacja „Nexus” (Android, iOS — Capacitor 8) | jedna aplikacja w sklepie (`pl.danaco.nexus`): konto Nexus Home i wszystkie aplikacje jako moduły tego samego kodu web; aktualizacja dzisiejszej aplikacji Android (ten sam identyfikator i klucz) | `docs/adr/0009-mobile-and-desktop-clients.md` |
| Nexus na komputer (Windows, macOS, Linux — Tauri 2) | ta sama powłoka i moduły; zasobnik, powiadomienia, skojarzenia `mailto:`, `.ics`, `.vcf` | jak wyżej |
| Nexus One | osobna aplikacja (Chromium) z panelem bocznym Nexus Home: przełącznik, notatki, wydarzenia, wyszukiwanie, powiadomienia; w Premium karta „Zapytaj Nexus” i panel Agenta | `docs/architecture/one.md` |

Wygaszane nośniki: Nexus Desktop (Electron), Nexus Mail mobile (Expo), Nexus Mail desktop jako osobna aplikacja (Tauri — kod przechodzi do powłoki). Płatność Premium wyłącznie w witrynie i Nexus Home; aplikacje sklepowe odblokowują Premium po zalogowaniu (`docs/adr/0009-mobile-and-desktop-clients.md`, decyzja właściciela „płatność Premium w aplikacjach sklepowych”, rozdz. 16).

## 10. Punkty rozszerzeń Premium w aplikacjach Free

### 10.1 Model

| Pojęcie | Kto definiuje | Gdzie |
|---|---|---|
| działanie w miejscu interfejsu (`<id>.<miejsce>.<działanie>`) | aplikacja Free (i Nexus Home dla panelu startowego) | `extensions/premium.json` w korzeniu repozytorium, lista `extensions[]` z polami `id`, `app`, `place` (`surface`, `view`, `anchor`, `placement`, `route`, `trigger`), `action`, `title_key`, `data` (wyłącznie identyfikatory), `user_input`, `required_scopes`, `free_behavior` (`hidden` / `teaser`), `funnel`, `premium_provider`, `status` (`planned` / `active`); schemat `nexus-platform/contracts/rozszerzenia/premium-extensions.schema.json` (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”) |
| rejestracja działania | usługa Premium | `extensions.json` w repozytorium usługi: `extension_id` = identyfikator działania aplikacji, `action` (`method`, `path`, `kind`), `requires` |
| złożenie | budowa główna | `registry/extensions.json`; kontekst powłoki zawiera pole `extensions` filtrowane po stronie serwera — konto Free dostaje pustą listę |

### 10.2 Zachowanie

| Stan | Zachowanie |
|---|---|
| Free, `hidden` | slot nie tworzy węzła DOM, nie wysyła zdarzenia |
| Free, `teaser` | zaślepka z `data-testid` = `trigger` punktu; zdarzenia lejka do własnego API aplikacji; przejście do oferty Premium w Nexus Home z `from=<id działania>` |
| Premium | slot powłoki wysyła `POST {agent}/api/agent/v1/actions` do BFF Agenta (ciasteczko sesji Agenta, CORS dla pochodzeń z rejestru aplikacji); wynik w panelu Agenta powłoki; tekst prośby użytkownika (`user_input: true`) zbiera panel powłoki, nie aplikacja |
| serwer aplikacji Free | nigdy nie woła usług Premium |
| kontrola | pięć warstw „Free bez AI” (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Pięć warstw ochrony „Free bez AI””): zależności i kod (`nexus-contract check-extensions`, lista `nexus-platform/contracts/free-bez-ai.json`), deklaracja i budowa główna, test E2E konta Free generowany z deklaracji, strażnik wyjścia HTTP serwera |

### 10.3 Katalog działań (50 w aplikacjach + 1 w Nexus Home)

| Aplikacja | Działania (`teaser` pogrubione) | Dostawcy |
|---|---|---|
| Nexus Home | `home.dashboard.agent` | Agent Nexus |
| Mail (5) | **`mail.compose.draft_assist`**, **`mail.thread.summarize`**, **`mail.message.reply_draft`**, `mail.message.extract_actions`, `mail.inbox.prioritize` | Agent Nexus |
| One (8) | `one.newtab.ask`, **`one.sidebar.agent`**, `one.page.ask`, `one.page.selection_bar`, `one.page.translate`, `one.page.summarize`, `one.search.answer`, `one.browser.actor` | Agent Nexus; `one.browser.actor` — Nexus Agents |
| Cloud (6) | **`cloud.file.summarize`**, **`cloud.file.ask`**, **`cloud.file.send_to_agent`**, **`cloud.folder.ask`**, `cloud.file.extract_text`, `cloud.image.edit_assist` | Agent Nexus, Nexus AI, Nexus Studio |
| Photos (5) | **`photos.library.search_by_content`**, **`photos.album.auto_create`**, `photos.people.group_faces`, `photos.photo.describe`, **`photos.photo.enhance`** | Nexus Memory, Agent Nexus, Nexus Studio, Nexus AI |
| Calendar (7) | **`calendar.event.schedule_assist`**, `calendar.week.plan_assist`, `calendar.event.prepare_brief`, **`calendar.task.plan_day`**, **`calendar.note.summarize`**, `calendar.note.extract_tasks`, `calendar.event.delete_approval` | Agent Nexus |
| Contacts (4) | **`contacts.contact.enrich`**, `contacts.duplicates.resolve_assist`, `contacts.group.suggest`, **`contacts.contact.relationship_brief`** | Agent Nexus |
| Password (3) | **`password.audit.explain`**, `password.audit.change_plan`, `password.generator.site_rules` | Agent Nexus (wpisy wyłącznie wskazane przez użytkownika — odwołanie jawne) |
| Wallet (4) | **`wallet.spending.analyze`**, **`wallet.pass.import_from_mail`**, `wallet.subscriptions.review`, `wallet.invoice.explain` | Agent Nexus (odwołanie jawne) |
| Chat (4) | **`chat.thread.summarize`**, **`chat.message.translate`**, `chat.compose.draft_assist`, `chat.conversation.ask_agent` | Agent Nexus, Nexus AI |
| Search (4) | **`search.results.answer`**, **`search.results.semantic`**, `search.box.ask_agent`, `search.result.summarize` | Agent Nexus, Nexus Memory |

Razem 23 działania `teaser` i 27 `hidden` w aplikacjach oraz `home.dashboard.agent` (`hidden`). Katalog jest wiążący w deklaracjach aplikacji; zestawienie z dostawcami — `docs/architecture/agent-nexus.md`, rozdział „Katalog działań Agenta w aplikacjach Free”. Wszystkie działania mają w deklaracjach `status: planned`; przejście na `active` następuje po rejestracji dostawcy w `extensions.json` (rozdz. 15).

## 11. Nazewnictwo

| Warstwa | Zasada | Przykłady |
|---|---|---|
| marka | „Nexus” zawsze jako marka i środowisko, nigdy jako nazwa asystenta | „konto Nexus”, „środowisko Nexus” |
| nazwy produktów | wyłącznie ze zlecenia: Nexus Home, Nexus Mail, Nexus One, Nexus Cloud, Nexus Photos, Nexus Calendar, Nexus Contacts, Nexus Password, Nexus Wallet, Nexus Chat, Nexus Search, Nexus Premium, Agent Nexus, Nexus AI, Nexus Memory, Nexus Workspace, Nexus Builder, Nexus Studio, Nexus Video, Nexus Audio, Nexus Agents | „Agent Nexus” (szyk ze zlecenia), nie „Nexus Agent” |
| nazwy w przełączniku | druga część nazwy produktu | Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| nazwy planów w interfejsie | „Nexus Free”, „Personal Standard”, „Personal Premium”, „Professional”, „Business”, „Ultra AI” | odznaka z nazwą planu |
| obszary (`category`) | etykiety ze zlecenia | Tożsamość, Komunikacja, Internet, Dane, Organizacja, Bezpieczeństwo, Finanse, Społeczność, Wyszukiwanie, Zdjęcia, Nexus Premium |
| Nexus Notes | nie jest nazwą aplikacji; w interfejsie „Notatki” jako sekcja Nexus Calendar | opis kafelka „Kalendarz, zadania i notatki” |
| identyfikatory składników | małe litery, angielskie, równe końcówce repozytorium (wyjątki: `agent-nexus` — `nexus-agent`, `tozsamosc` — `nexus-identity`, `platnosci` — `nexus-billing`, `platforma` — `nexus-platform`, `witryna` — `nexus-website`) | `mail`, `calendar`, `agent`, `billing` |
| repozytoria | `nexus-<id>` w organizacji GitHub `DanacoGroup` | `nexus-mail`, `nexus-calendar`, `nexus-home` |
| zdarzenia | `<id-składnika>.<obiekt>.<czynność w czasie przeszłym>`; tożsamość `identity.*`, płatności `billing.*` | `mail.mailbox.created`, `identity.account.deleted`, `billing.entitlements.changed` |
| trasy API | publiczne `/api/<id>/v1/...`, wewnętrzne `/api/<id>/v1/internal/...` | `/api/calendar/v1/notes` |
| zakresy OIDC | `nexus.<id>.<czynność>`, wewnętrzne `nexus.<id>.internal`; odbiorca `aud` = `nexus-<id>` | `nexus.mail.read`, `nexus.cloud.write` |
| błędy | RFC 9457, `type` = `danaco-nexus.pl/problemy/<kod>`; strona opisu dla klienta pod tym adresem | `wymagany-premium` 402, `limit-planu` 429 |
| jednostki i konta systemowe | `danaco-nexus-<id>[-<rola>]`, konto `nexus-<id>`, baza `nexus_<id>`; środowiska `-test` (przedsionek ekosystemu), `-przedsionek` (przedsionek składnika) | `danaco-nexus-mail`, `nexus_calendar_przedsionek` |
| pakiety | npm `@nexus/*` (Verdaccio <adres rejestru npm>), Python `nexus-*` (indeks <adres prywatnego indeksu pakietów>) | `@nexus/design-shell`, `nexus-entitlements` |
| teksty interfejsu | po polsku, bez nazw technicznych, identyfikatorów i słowa „kredyt”; komunikat błędu mówi, co się stało i co zrobić | „Brak miejsca na koncie. Usuń niepotrzebne pliki.” (wariant rekomendowany `docs/adr/0014-pricing-and-funnel.md` r14-D7) |

Nazwy wycofane (nie używać w interfejsie i dokumentach): Nexus AI jako nazwa całości ekosystemu, plany Osobisty/Pro/Grupa, „Nexus Premium dla grupy”, okres próbny planów, „konto próbne” z AI (`/wyprobuj`), Nexus Desktop, `nexus-copilot`, `nexus-mail-copilot`, `nexus-account`, `nexus-mail-accounts`.

## 12. Adresy i domeny

### 12.1 Zasady niezależne od wariantu

| Zasada | Wartość |
|---|---|
| witryna | zawsze `danaco-nexus.pl/` (obsługa domyślna w Caddy) |
| wystawca OIDC i ekran logowania | `danaco-nexus.pl` (bez zmiany; `/.well-known/*`, `/oauth/*`, `/api/identity/v1/*`, `/zaloguj*`) |
| Nexus Home | nigdy pod `/` domeny głównej |
| API aplikacji | zawsze `/api/<id>/v1/` na pochodzeniu aplikacji |
| adresy pocztowe | `@nexus.mail.pl` (MX `mail.danaco-nexus.pl`) |
| przedsionek składnika | `<id>.przedsionek.danaco-nexus.pl` |
| przedsionek ekosystemu | `test.danaco-nexus.pl` (witryna i wystawca przedsionka) |
| jedno miejsce zmiany adresów | pliki `urls.<etap>.json` (pole `url` rejestru aplikacji); mapa przekierowań i `redirect_uris` są z nich generowane |

### 12.2 Wariant adresów aplikacji — decyzja właściciela (rozstrzygnięcie wiążące 18)

| | Poddomeny (rekomendacja) | Ścieżki |
|---|---|---|
| Nexus Home | `home.danaco-nexus.pl` | `danaco-nexus.pl/home/` |
| aplikacje Free i usługi Premium | `<id>.danaco-nexus.pl` (na przykład `mail.`, `agent.`) | `danaco-nexus.pl/<id>/` (bez `/premium/`) |
| przedsionek ekosystemu | `home.test.`, `<id>.test.danaco-nexus.pl` | `test.danaco-nexus.pl/<id>/` |
| izolacja | pochodzenie na aplikację: Password i Wallet oddzielone od aplikacji z treścią osób trzecich (Mail, Chat, One) | jedno pochodzenie: błąd XSS w jednej aplikacji działa na sesje pozostałych |
| koszt | rekordy DNS i certyfikaty (2 × 20 nazw albo rekord wieloznaczny), kontrola `Origin` + `X-Nexus-Request: 1` w każdym API zmieniającym | przebudowa service workera Nexus AI, reguły Caddy dla 20 przedrostków obok witryny |
| Nexus Password | `password.danaco-nexus.pl` | **niedopuszczalne** — sejf odszyfrowywany w przeglądarce wymaga osobnego pochodzenia; Password dostaje poddomenę w każdym wariancie |
| Nexus Cloud | `cloud.danaco-nexus.pl` (istnieje) | interfejs pod ścieżką, WebDAV i linki `/s/<token>` zostają na `cloud.danaco-nexus.pl` |

Termin decyzji: najpóźniej dzień 30 harmonogramu (plan wykonawczy `overview` (poza repozytorium), decyzja „Adresy aplikacji”; konfiguracja przedsionka ekosystemu, mapa 301, `redirect_uris`). Po wydaniu publicznym zmiana wymaga ponownej instalacji PWA, nowych adresów powrotu i drugiej rundy przekierowań.

### 12.3 Adresy specjalne

| Adres | Przeznaczenie |
|---|---|
| `mail.danaco-nexus.pl` | webmail i `/api/mail/v1/*`; ten sam host podaje JMAP (`/.well-known/jmap`), DAV Stalwarta i certyfikat portów 25/465/587/993 |
| `/.well-known/caldav`, `/.well-known/carddav` + rekordy SRV `_caldavs._tcp`, `_carddavs._tcp` | autokonfiguracja Calendar i Contacts w telefonach |
| `mta-sts.`, `autoconfig.` | po rekordach DNS strefy `nexus.mail.pl` (krok „Bezpieczeństwo poczty” planu Mail) |
| `one.danaco-nexus.pl/nexus-one/*` | Sync i aktualizacje Nexus One (proxy, bez przekierowań) |
| `chat.danaco-nexus.pl/api/chat/v1/ws` | WebSocket Nexus Chat |
| `{search}/?q=` | adres wyszukiwarki dla ekranu wyboru w Nexus One |
| `danaco-nexus.pl/help/<aplikacja>/<adres>` | centrum pomocy |
| `danaco-nexus.pl/problemy/<kod>` | opis typu błędu dla klienta |
| `status.danaco-nexus.pl` | strona stanu usług (rekomendacja tematu „Wsparcie i eksploatacja”: host niezależny od aplikacji) |
| domena hostingu stron Builder | osobna domena rejestrowalna (decyzja właściciela „domena hostingu stron Builder”); `/s/<adres>` — 301 na host hostingu po kroku „Migracja stron z Nexus AI” (Builder) |

### 12.4 Mapa stron witryny

| Adres | Treść |
|---|---|
| `/` | „Co dostajesz po założeniu konta”: konto, 10 aplikacji w obszarach, naczynia połączone, Premium, cennik w skrócie, pobieranie |
| `/nexus-home` | Nexus Home |
| `/apps`, `/apps/<id>` (10) | przegląd i strony aplikacji Free |
| `/premium`, `/premium/<id>` (9), `/premium/agent/tools` | Nexus Premium, strony usług, katalog narzędzi Agenta |
| `/cennik` | Free 0 zł i Premium z `cennik.json` |
| `/help`, `/help/search`, `/help/<aplikacja>[/<adres>]`, `/wiedza`, `/blog` | pomoc i treści (eksport tematu „Wsparcie i eksploatacja”) |
| `/download` | Nexus One, aplikacja Nexus (mobile, desktop), instalacja PWA |
| `/contact`, `/privacy`, `/regulamin`, `/cookies` | kontakt (jedyne miejsce z adresem siedziby poza dokumentami prawnymi) i dokumenty prawne |

Witryna nie ma stron `/zaloguj` ani `/rejestracja`; ścieżki `/home`, `/<id>` 19 aplikacji i usług, `/oauth/`, `/zaloguj`, `/api/*` są zarezerwowane (`nexus-platform/contracts/trasy-zarezerwowane.json`) niezależnie od wariantu.

## 13. Mapowanie obecnych produktów na nową strukturę

### 13.1 Produkty i projekty

| Dziś | Co to jest | Dokąd przechodzi w Nexus 2.0 |
|---|---|---|
| Nexus AI (kod Nexusa AI 1.0; aplikacja `danaco-nexus.pl`) | produkt AI z portalem, kontem, płatnościami, chmurą i pocztą | rozpad na składniki: konto i portal — `nexus-home`, `nexus-identity`; płatności i lejek — `nexus-billing`; wydania i serwer — `nexus-platform`; landing i portal treści — `nexus-website`; marka — `nexus-design`; moduł cloud i Nextcloud — `nexus-cloud`; moduł poczty i Stalwart produkcji — `nexus-mail`; moduł kalendarza — `nexus-calendar`; agent, kolejka, narzędzia, MCP — `nexus-agent`; czat, głos, OCR, tłumacz, research — `nexus-ai`; wiedza — `nexus-memory`; grupy i kod — `nexus-workspace`; strony — `nexus-builder`; obrazy i studio — `nexus-studio`, `nexus-video`, `nexus-audio`; agenci — `nexus-agents` |
| Nexus Mail (kod Nexus Mail 1.0, 6 repozytoriów) | poczta z JMAP, kalendarzami, kontaktami, notatkami | `nexus-mail` (webmail, Stalwart, `control-plane`); kalendarze, zadania, notatki — `nexus-calendar`; kontakty — `nexus-contacts`; `nexus-mail-accounts` wygaszony (jedno OIDC); `nexus-mail-copilot` wygaszony (Agent Nexus); `nexus-mail-admin` — panel operatora `nexus-platform`; `nexus-mail-infra` — wzorzec monitoringu w `nexus-platform` |
| Nexus One 1 i 2 (linia 1 przejęta 06.10.2026 do `<katalog repozytoriów>/nexus-one`; linia 2 w kodzie Nexus One linii 2) | przeglądarka Chromium z kontem i Sync | `nexus-one` (linia 1 wiążąca); `nexus-account` (serwer Sync) zostaje w `nexus-one` z tokenami Nexus Home; `nexus-cloud` (S3) zastąpiony przez Nexus Cloud; `nexus-copilot` — Agent Nexus; `nexus-design-system` — `nexus-design`; serwer aktualizacji — `nexus-one`; `dist/` i budowa Windows z linii 2 — pakowanie `nexus-one` |
| chmura (Nextcloud w Nexus AI) | pliki klientów, SSO `forward_auth` | Nexus Cloud na tej samej instancji (adopcja na miejscu), logowanie OIDC zamiast `forward_auth` |
| witryna `danaco-nexus-pl` (Astro) | strona rodziny produktów | `nexus-website`: strona ekosystemu; przełączenie publiczne dopiero po porównaniu treści 1:1 i akceptacji właściciela |
| aplikacja działająca 1.0 | wydania, produkcja, przedsionek | wzorzec układu wydań w `nexus-platform`; środowiska `aplikacja/srodowiska/<srod>/<id>/biezaca` |
| klienci natywni | Android (Capacitor), Nexus Desktop (Electron), rozszerzenie, Nexus Mail Tauri i Expo | jedna aplikacja „Nexus” (Capacitor mobile, Tauri desktop) z modułami; rozszerzenie przeglądarki — Nexus AI (Premium); Electron i Expo wygaszone |

### 13.2 Trzy systemy wspólne — jeden

| Dziś | Nexus 2.0 |
|---|---|
| 3 systemy kont (Nexus AI OIDC, `nexus-mail-accounts`, `nexus-account`) | jedno OIDC Nexus Home (`nexus-identity`) na bazie produkcyjnego kodu Nexus AI; MFA, passkeys, logowanie zewnętrzne przeniesione |
| 3 systemy projektowe | jeden `nexus-design` (tokeny DTCG, React i Lit, znaki, powłoka) |
| 2 proxy modeli + agent CLI | jeden Agent Nexus |
| 2 chmury | jedna Nexus Cloud na Nextcloud |
| 2 Stalwarty | jeden Stalwart z planem Nexus Mail |

### 13.3 Plany cenowe i klienci

| Dziś | Po migracji | Cena |
|---|---|---|
| konto klienta portalu z dowolnym planem i stanem | Nexus Free | 0 zł |
| `bez_limitu` (konto właściciela) | `internal_unlimited` | poza Stripe |
| konto gościa `/wyprobuj` | nie migruje; `/wyprobuj` — rejestracja Free | — |

Płacących klientów nie ma, więc planów nie mapuje się i nie ma praw nabytych (decyzja właściciela 04.10.2026).

### 13.4 Dzisiejsze adresy aplikacji — nowe (wybór, pełna tabela poza planem 2.0 4.3)

> Migracja danych z Nexusa 1.0 jest poza planem budowy Nexusa 2.0 (decyzja właściciela 07.10.2026; ewentualnie osobny projekt). Rozdział zostaje wyłącznie jako materiał informacyjny i nie jest zależnością żadnego kroku.

| Dziś | Nowy adres (poddomeny) | Okno |
|---|---|---|
| `/zaloguj` | bez zmiany — ekran logowania Nexus Home na hoście wystawcy | tożsamość, płatności, profil Home |
| `/wyprobuj` | `{home}/api/home/v1/auth/login?screen=register&plan=free&source=witryna-wyprobuj` | tożsamość, płatności, profil Home |
| `/portal/konto`, `/portal/panel`, `/m/ustawienia`, `/m/urzadzenia`, `/m/platnosci` | `{home}/account`, `{home}/`, `{home}/settings`, `{home}/devices`, `{home}/billing` | tożsamość, płatności, profil Home |
| `/m/poczta`, `/m/kalendarz` | `mail.danaco-nexus.pl`, `calendar.danaco-nexus.pl` | poczta, kalendarze, MX `nexus.mail.pl` |
| `/m/cloud`, `/cloud`, `/chmura`, `/m/pliki` | `cloud.danaco-nexus.pl` | chmura, AI, strony, witryna |
| `/czat`, `/c/<id>`, `/m/tlumacz`, `/m/research` | `ai.danaco-nexus.pl` (Premium; konto Free — odczyt i eksport historii) | chmura, AI, strony, witryna |
| `/m/wiedza`, `/m/kod`, `/m/strony`, `/m/obrazy`, `/m/studio`, `/m/agenci` | `memory.`, `workspace.`, `builder.`, `studio.`, `agents.danaco-nexus.pl` | chmura, AI, strony, witryna |
| `/portal/*` treści, `/nexus` | strony witryny (`/blog`, `/wiedza`, `/help`, `/premium`) | chmura, AI, strony, witryna |
| `/api/*`, `/oauth/*`, `/.well-known/*`, Sync Nexus One | bez przekierowań (proxy) | — |

Okna przełączenia (migracja z Nexusa 1.0 — poza planem 2.0): okno tożsamości i płatności — tożsamość, płatności, profil Home; okno poczty — poczta, kalendarze, MX `nexus.mail.pl`; okno chmury i AI — chmura, AI, strony, witryna. Rekomendacja: niedziele 03:00–05:00 co 7 dni (sprawa „Okna w niedziele”). Klienci dostają wiadomość co najmniej 14 dni przed zmianą warunków umowy.

## 14. Stan ujednolicenia plików

Sprawy rozbieżne między plikami zostały ujednolicone 2026-10-04; obowiązuje wersja z ostatniej kolumny. Sprawy wymagające decyzji właściciela są w rozdz. 16.

| Nr | Sprawa | Wersja obowiązująca | Gdzie zapisana |
|---|---|---|---|
| Sprawa 1 | adres oferty Premium w Nexus Home | `{home}/premium?from=<extension_id>` (z powłoki `from=shell`, z banera `from=banner:<id>`) | `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”, `docs/architecture/design.md`, `docs/architecture/billing.md`, część „Model uprawnień Free/Premium” |
| Sprawa 2 | trasy, porty i zakresy usług Premium | `/api/<id>/v1/…`, `/health/*`, blok `9200 + 10·n` (agent 9370 … agents 9450), `nexus.<id>.internal`, `wymagany-premium`, `extensions/premium.json` | pliki usług Premium, `docs/architecture/overview.md`, załącznik „Porty, konta i bazy 26 składników” |
| Sprawa 3 | pakiety kontraktu | `@nexus/events`, `@nexus/app-contract`, `@nexus/design-shell` z Verdaccio | `docs/architecture/overview.md`, załącznik „Rejestr pakietów” |
| Sprawa 4 | oświadczenia adresu pocztowego | `nexus_mail_account` (nazwa logowania w Stalwarcie, w tokenie `aud=nexus-mail`) i `nexus_mailbox` (adres skrzynki w profilu konta) — dwa pola o różnym znaczeniu | `docs/architecture/mail.md`, decyzja „Nazwa użytkownika w Stalwarcie = oświadczenie `nexus_mail_account`”, `docs/architecture/identity.md` |
| Sprawa 5 | trasy centrum powiadomień | `/api/home/v1/notifications/*` | `docs/adr/0007-notifications.md`, decyzja „Prefiks tras `/api/home/v1/notifications/*`”, `docs/architecture/one.md` |
| Sprawa 6 | „ostatnio używane” adresy | `POST /api/contacts/v1/suggestions/usage` z BFF webmaila | `docs/architecture/contacts.md`, decyzja o zasilaniu „ostatnio używanych” adresów trasą `POST /api/contacts/v1/suggestions/usage`, `docs/architecture/mail.md`, decyzja „Brak zdarzenia `mail.message.sent`” |
| Sprawa 7 | usuwanie konta w `calendar`, `contacts`, `wallet` | konsument `identity.account.deleted` + `receipts/{skladnik}` (rozstrzygnięcie 4) | pliki tych składników |
| Sprawa 8 | metadane Stripe | `nexus_sub` | `docs/architecture/billing.md`, pliki aplikacji |
| Sprawa 9 | okres przechowania danych Premium po utracie planu | 90 dni z powiadomieniami w dniach 0, 60, 76, 89 (`docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”) | decyzja „okres przechowania danych Premium po utracie planu” (rozdział „Decyzje właściciela dotyczące struktury i oferty”) potwierdza tę wartość |
| Sprawa 10 | wersje plików w Free | do decyzji właściciela (sprawa „wersje plików w Free”), rekomendacja: tak | rozdz. 16, sprawa „wersje plików w Free” |
| Sprawa 11 | ekran przestrzeni | sekcja „Przestrzeń i urządzenia” panelu Nexus Home ze skrótem do `{home}/billing` (`docs/architecture/home.md` rozdz. 2.7) | `docs/architecture/home.md` |
| Sprawa 12 | identyfikatory punktów | wiążąca jest deklaracja aplikacji (`extensions/premium.json`); usługi Premium rejestrują `extension_id` = identyfikator działania | `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium” |
| Sprawa 13 | zakres Agenta w deklaracjach | `required_scopes` zawsze `nexus.agent` + zakres wąski aplikacji | `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium” |
| Sprawa 14 | okres próbny | brak w każdym planie (decyzja właściciela 04.10.2026) | `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” |

## 15. Kolejność udostępniania aplikacji i zależności

### 15.1 Kolejność udostępniania (harmonogram plan wykonawczy `overview` (poza repozytorium), wariant zalecany)

| Etap | Co użytkownik dostaje | Składniki | Dzień roboczy | Kryterium przejścia |
|---|---|---|---|---|
| 0 | nic widocznego — fundament | `nexus-platform` (potok, szyna zdarzeń, pakiety kontraktu), `nexus-identity`, `nexus-billing` (uprawnienia i licznik), `nexus-design`, `nexus-home` z `notifier` | 0–97,5 | token OIDC przedsionka z `nexus_plan`; repozytorium próbne przechodzi kontrolę jakości i przedsionek; zdarzenie testowe przechodzi szynę; kontrakt aplikacji Free 1.0 (krok „Potok pakietów kontraktu i szyny” tematu „Wspólne dane i synchronizacja”) |
| 1 | testerzy: konto, logowanie, plan i płatności prawdziwą kartą na `beta.danaco-nexus.pl` (obecny system działa dalej) | Nexus Home, `nexus-identity`, `nexus-billing` | 97,5 | zakup planu kartą na `test` — plan w migawce |
| 2 | aplikacje Free kolejno w produkcji wewnętrznej | Cloud (104,5), Calendar (115), Wallet (119), Mail (121,5), Contacts (126,5), Photos (128), Search (132,5), One (135), Chat (140), Password (143) | 104,5–143 | kroki „Wydanie” (Cloud), „Wydanie” (Calendar), „Wydanie” (Wallet), „Wydanie” (Mail), „Wydanie” (Contacts), „Wydanie” (Photos), „Wydanie” (Search), „Potok wszystkich artefaktów do produkcji publicznej” (One), „Wydanie” (Chat), „Wydanie do produkcji wewnętrznej” (Password); przepływy z rozdz. 7 na przedsionku ekosystemu |
| 3 | sprzedaż w Google Play i App Store | `nexus-billing`, aplikacja „Nexus” | 161,5 | zakup testowy w obu sklepach — plan w migawce |
| 4 | 10 aplikacji Free dla testerów | wszystkie aplikacje Free | 146,5 | E2E „konto Free przechodzi przez 10 aplikacji” na `test` |
| 5 | Nexus Premium i nowa witryna dla testerów; przełączenie `danaco-nexus.pl` — etap przełączenia na polecenie właściciela | 9 usług Premium; aktywacja działań (`status: active`) | 150,5 | każde działanie `active` ma dostawcę; konto Free nie wywołuje usług Premium |

Ścieżki krytyczne (plan wykonawczy `overview` (poza repozytorium) rozdz. 5): fundament — łańcuch `nexus-platform` — `nexus-billing` — uprawnienia — Nexus Home do okna przełączenia „tożsamość, płatności, profil Home” (dzień 103); aplikacje Free — Nexus One — Nexus Password (dzień 148, przy 6-tygodniowym audycie kryptograficznym 160,5); Premium — `nexus-agent` — Memory — Nexus AI do okna przełączenia „chmura, AI, strony, witryna” (dzień 155,5); Nexus One na Androidzie — dzień 160. Nakład 10 aplikacji: 738 osd (732,5 bez kroków warunkowych „Indeks historii dla Nexus Search za zgodą” (One), „Dokumenty dla Nexus Search” (Wallet)).

### 15.2 Zależności aplikacji widoczne dla użytkownika

| Aplikacja | Nie działa bez | Działa gorzej bez |
|---|---|---|
| wszystkie | Nexus Home (konto, powłoka), `nexus-identity`, `nexus-billing` (uprawnienia; przy awarii migawka do 24 h, potem plan Free) | `notifier` (brak powiadomień), Search (brak „Szukaj wszędzie”) |
| Calendar, Contacts | Stalwart (`nexus-mail`) | — |
| Photos | Nexus Cloud | — |
| Chat | — | Nexus Cloud (załączniki), Contacts (podpowiedzi) |
| Password | serwer Sync (`nexus-one`) | — |
| Wallet | `nexus-billing` | Nexus Cloud (PDF biletów) |
| Search | — | każde źródło osobno (wyłączenie źródła usuwa jego wyniki) |
| One | — | Calendar (notatki panelu), Cloud (kopia profilu, pliki), Search |

## 16. Decyzje właściciela dotyczące struktury i oferty

Pełna lista: plan wykonawczy `overview` (poza repozytorium), rozdział „Decyzje właściciela” i `docs/architecture/overview.md`, rozdział „Sprawy do decyzji właściciela”. Tu sprawy, które zmieniają to, co widzi użytkownik.

| Nr | Sprawa | Warianty | Rekomendacja | Blokuje | Decyzja w plan wykonawczy `overview` (poza repozytorium) |
|---|---|---|---|---|---|
| Sprawa 1 | adresy aplikacji (rozstrzygnięcie 18) | poddomeny / ścieżki | poddomeny | przedsionek ekosystemu, mapa 301, `redirect_uris`; najpóźniej dzień 30 | decyzja 2 „Adresy aplikacji” |
| D2 | cena i parametry Premium | **rozstrzygnięte 04.10.2026:** `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” | jak rozdz. 4.2 | `cennik.json`, strony cennika, Wallet | decyzja 13 „Cennik i plany” |
| Sprawa 3 | poczta w Free | **rozstrzygnięte 04.10.2026:** osobny limit 50 MB w Free; w planach płatnych poczta w miejscu planu | osobna metryka `mail.bytes` | kwota Stalwarta, komunikaty oferty | decyzja 14 „Limity Free” |
| Sprawa 4 | repozytoria klientów natywnych (`docs/architecture/overview.md` rozdz. 19 nr 12) | osobne `nexus-mobile` i `nexus-desktop` / w `nexus-home/clients/*` | osobne repozytoria (25 — 27) | aplikacja „Nexus” w sklepach | decyzja 17 „Repozytoria klientów natywnych” |
| Sprawa 5 | limity Free (decyzje z `docs/architecture/billing.md`: „Liczba urządzeń Free / Premium”, „Limity wysyłki poczty Free i domeny własne w Premium”, „Synchronizacja chmury z komputerem w Free”, „Limity Calendar, Contacts, Password (współdzielenie), Chat, Search”) | wartości z rozdz. 3.3 | jak w tabeli | `tiers.yaml` | decyzja 14 „Limity Free” |
| Sprawa 6 | wersje plików w Free | tak / nie | tak — Premium odblokowuje Agenta, nie funkcje magazynu | krok „Kosz, wersje, udostępnianie” (Cloud) | decyzja 14 „Limity Free” |
| Sprawa 7 | domena hostingu stron Builder | osobna domena rejestrowalna | zakup przed krokiem „Domena hostingu” (Builder) | publikacja stron klientów | decyzja 21 „Domena hostingu stron klientów Builder i klucz DNS-01” |
| Sprawa 8 | historia Nexus One i przepustki Wallet w Search | lokalnie / indeks serwerowy za zgodą | lokalnie i poza indeksem w etapie 1 | „Indeks historii dla Nexus Search za zgodą” (One), „Dokumenty dla Nexus Search” (Wallet) | decyzja 36 „Historia Nexus One w Search, przepustki Wallet w Search” |
| Sprawa 9 | okres przechowania danych Premium po utracie planu (rozdz. 14) | 90 dni | 90 dni dla utraty Premium | regulamin, komunikaty | decyzja 24 „Mapowanie planów obecnych klientów i retencje” |
| Sprawa 10 | płatność Premium w aplikacjach sklepowych | zakup w aplikacji / wyłącznie witryna i Nexus Home | wyłącznie witryna i Nexus Home | publikacja w sklepach | decyzja 28 „Płatność Premium w aplikacjach sklepowych” |
| Sprawa 11 | wyszukiwanie w sieci bez AI | płatne API / SearXNG / tylko przekierowanie | płatne API z limitem dziennym i budżetem z wyłącznikiem | krok „Wyszukiwanie w sieci” (Search) | decyzja 19 „Wyszukiwanie w sieci bez AI” |
| Sprawa 12 | rozmowy szyfrowane w Chat | bez E2E / opcjonalne 1:1 (ok. 30 osd) | bez E2E w pierwszym wydaniu, z jawnym komunikatem | nakład Chat | decyzja 33 „Rozmowy szyfrowane Nexus Chat” |
| Sprawa 13 | znaczenie punktu w znaku marki | punkt = „Twoja AI” / punkt = „Ty” | „Ty”; AI wyraża osobny znak Agenta Nexus | znaki aplikacji (krok „`@nexus/design-brand`” planu Design) | decyzja 16 „Znaki marki aplikacji” |
| Sprawa 14 | kopie zapasowe | brak / automatyzacja zatwierdzona przez właściciela | decyzja wyłącznie właściciela; ryzyko utraty poczty i plików przy awarii dysku | okna przełączenia „poczta, kalendarze, MX `nexus.mail.pl`” i „chmura, AI, strony, witryna” | decyzja 30 „Kopie zapasowe i punkt cofnięcia” (usunięta z planu decyzją właściciela 07.10.2026) |
| Sprawa 15 | teksty dla użytkownika | odpowiedź z rozdz. 1, opisy kafelków, strona główna witryny | do akceptacji właściciela (porównanie treści 1:1 przed podmianą strony publicznej) | wydanie publiczne witryny | decyzja 13 „Cennik i plany”, kroki „Porównanie treści 1:1” (Witryna) do „Akceptacja właściciela” (Witryna) |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

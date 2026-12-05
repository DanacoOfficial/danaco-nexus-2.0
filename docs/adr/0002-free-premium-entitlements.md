<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0002-free-premium-entitlements.md -->
<!-- Responsibility:   Documents 0002-free-premium-entitlements.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Model uprawnień Free/Premium

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków migracji, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Temat | oświadczenia planu w tokenie, zakresy OIDC na aplikację, API uprawnień, limity Free, punkty rozszerzeń Premium, organizacje Business, konta próbne i gość, odpowiedzi 402/429 i baner braku usługi Premium |
| Warstwa | fundament |
| Składnik właściwy | `platnosci` (repozytorium `nexus-billing`, moduł `apps/api/src/nexus_billing/entitlements/`); współwykonawcy: `tozsamosc` (`nexus-identity`), `design` (`nexus-design`), `home` (`nexus-home`), `platforma` (`nexus-platform`) |
| Źródła | `docs/architecture/product-vision.md`; `docs/architecture/overview.md`, rozdziały „Rozstrzygnięcia wiążące (2026-10-04)”, „Reguła „Free bez AI””, „Oświadczenia planu w tokenie”, „Uprawnienia Free/Premium, płatności i kredyty” i „Kontrakty wspólne”; `docs/architecture/ecosystem-structure.md`, rozdziały o limitach Free i ofercie Premium; `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”; plan wykonawczy `billing` (poza repozytorium), część „Model uprawnień Free/Premium”; `docs/architecture/identity.md`, rozdział „Interfejsy”; `docs/adr/0001-single-sign-on-and-identity.md` (rozstrzygnięcie „Jednolite logowanie i tożsamość”); `docs/adr/0004-shared-data-and-sync.md`, rozdział „Składniki kontraktu” (kontrakt aplikacji Free); `docs/adr/0014-pricing-and-funnel.md` (rozstrzygnięcie „Cennik i lejek”); kod Nexus AI `1166b63a` |
| Data | 2026-10-04 |
| Stan | rozwiązanie gotowe do wdrożenia; wartości liczbowe limitów i sprawy oznaczone „decyzja właściciela” czekają na rozstrzygnięcie (rozdział „Ryzyka, rozbieżności do ujednolicenia, decyzje właściciela”) |
| Nakład | liczony wyłącznie w plan wykonawczy `billing` (poza repozytorium) część „Model uprawnień Free/Premium” (35,5 osobodnia, rozstrzygnięcie wiążące „Nakład liczony raz”); wpięcie w aplikacje liczą plany aplikacji (ok. 20 osobodni łącznie). Ten dokument nie dodaje osobodni |

## Spis treści

1. Problem i stan wyjściowy
2. Decyzje projektowe
3. Architektura: trzy warstwy egzekwowania
4. Katalog uprawnień i limity
5. Oświadczenia w tokenie
6. Zakresy OIDC na aplikację
7. Stany konta i przejścia
8. API uprawnień
9. Zdarzenia
10. Model danych
11. Biblioteki klienckie i wzorzec egzekwowania
12. Limity Free — egzekwowanie każdej metryki
13. Odpowiedzi 402 i 429, baner „brak usługi Premium”
14. Punkty rozszerzeń Premium w aplikacjach Free
15. Organizacje Business
16. Konta próbne i gość
17. Wpływ na aplikacje i usługi
18. Co przechodzi, co wydzielić, co zbudować, co wygasić
19. Kroki wdrożenia
20. Ryzyka, rozbieżności do ujednolicenia, decyzje właściciela

---

## 1. Problem i stan wyjściowy

Zlecenie: Free = Nexus Home + 10 aplikacji **bez AI**; Premium odblokowuje 9 usług z Agentem Nexus. Dziś plan sprawdza się w kilku miejscach, różnymi regułami i w trzech kształtach odpowiedzi.

| Fakt w kodzie (Nexus AI `1166b63a`) | Skutek dla Nexus 2.0 |
|---|---|
| `backend/nexus/oidc/roszczenia.py`: `nexus_plan` = kod planu handlowego (`osobisty`, `pro`, `zespol`, `bez_limitu`) albo `null`; `nexus_active=true` tylko przy opłaconej subskrypcji (`aktywna`, `zalegla`); okres próbny i konto próbne (`PortalUser.plan == "probny"`) mają `false` | Nexus One jest dziś tylko dla płacących, a zlecenie stawia go w Free — trzeba zmienić znaczenie `nexus_active` bez zerwania wydanych przeglądarek |
| `backend/nexus/oidc/usluga.py` `wymagaj_uslugi`: 402 `{"kod":"wymagana_usluga_nexus","zakup_url","komunikat"}`, adres `…/portal/cennik?z=nexus-one`; podpięte także pod chmurę (`api/modules/cloud.py` w. 62) | chmura jest w Nexus 2.0 aplikacją Free; format odpowiedzi nie jest RFC 9457 |
| Limity: `platnosci/uprawnienia.py` (`limity_planu`), `api/files.py` (`zajete_miejsce`, blokada procesu `_blokada_przestrzeni`), `skrzynki/uslugi.py` (402), `api/conversations.py` (409 przy zadaniach naraz), 413 przy braku miejsca | limity w pięciu modułach, kody 402/409/413 dla tej samej sytuacji; blokada przestrzeni nie działa między usługami |
| `api/auth.py` `POST /api/auth/gosc`: konto próbne `probny`, domena `goscie.danaco-nexus.local`, 2 dni, z agentem („Gość dostaje to samo okno co klient płacący”) | konto próbne uruchamia AI bez rejestracji — sprzeczne z „Free bez AI” |
| Nexus Mail (`nexus-mail-server/apps/control-plane`) nie zna planów: 3 skrzynki samoobsługowe, 15 GB, 409 `mailbox-limit`; serwer Sync Nexus One sprawdza tylko zakres `nexus.sync` | limity aplikacji muszą pochodzić z jednego katalogu |
| Brak limitu urządzeń (`models/oidc.py`), `automatyzacje` i `konta` z planów nigdzie niesprawdzane | limity istnieją tylko w cenniku |

---

## 2. Decyzje projektowe

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| Decyzja 1 | Jedna usługa uprawnień w `nexus-billing` (moduł `entitlements`); `nexus-identity` jest jej klientem przy wydawaniu tokenów | tam jest stan subskrypcji i kredytów; jedna baza `nexus_billing`, jedna tabela `event_outbox`; dostawca OIDC zostaje mały i nie dzieli awarii z zapisami zużycia; rozstrzygnięcie wiążące „Uprawnienia Free/Premium” | tak |
| D2 | Dwa poziomy: `nexus_plan` ∈ {`free`, `premium`}. Plan handlowy (`nexus_tier`) zmienia tylko wartości limitów wewnątrz Premium, nigdy listę usług | „Premium nie jest większą skrzynką” (zlecenie); jedna reguła dostępu do 9 usług niezależna od liczby planów handlowych | tak |
| Decyzja 3 | `nexus_active` = konto potwierdzone, nie próbne i plan obowiązuje; Free potwierdzone — `true`; niezmiennik `nexus_plan=premium ⇒ nexus_active=true` | Nexus One w Free i Standard | tak |
| Decyzja 4 | Zakresy Premium w tokenie = zgoda ∩ zakresy klienta ∩ plan, liczone przy `/authorize`, wymianie kodu i każdym odświeżeniu | zakup Premium bez ponownego logowania; utrata Premium działa przy najbliższym odświeżeniu (≤ 15 min), nie po 30 dniach tokenu odświeżania | tak |
| Decyzja 5 | Liczby limitów wyłącznie w `entitlements/catalog/tiers.yaml`; aplikacje czytają je z migawki, nie mają ich w kodzie; `cennik.json` bez limitów | jedno miejsce każdej liczby; zmiana limitu = zmiana danych, nie kodu 26 repozytoriów | tak |
| Decyzja 6 | Egzekwowanie w trzech warstwach (token, API uprawnień, usługa docelowa), każda wystarczająca dla usług Premium | token jest ważny do 15 min po utracie Premium; usługa sama musi odrzucić żądanie | tak |
| Decyzja 7 | Błędy wyłącznie RFC 9457 z katalogu `nexus-platform/contracts/problemy.json`: 402 `wymagany-premium`, 402 `brak-kredytow`, 429 `limit-planu`, 429 `zbyt-wiele-zadan`, 403 `brak-uprawnien`, 403 `wymagana-zgoda`, 401 `wymagane-logowanie`, 401 `konto-nieaktywne` | rozstrzygnięcie wiążące „Błędy HTTP”; ujednolica trzy obecne kształty | tak |
| Decyzja 8 | Twarde limity ilościowe przez rezerwacje (`limit_reservations`) z `Idempotency-Key`; liczniki stanu przez pomiary z systemów źródłowych | blokada procesu nie działa między repozytoriami; magazyny prawdy (Nextcloud, Stalwart) zostają u aplikacji | tak |
| Decyzja 9 | Konto próbne (`accounts.kind='trial'`) bez AI, bez skrzynki i bez Nexus One; rekomendacja: wygasić konta próbne, `/wyprobuj` prowadzi do rejestracji Free | „brak ścieżki, w której Free uruchamia AI”; okresu próbnego planów nie ma (decyzja właściciela 04.10.2026) | tak — decyzja właściciela „usunięcie kont próbnych bez rejestracji (`/wyprobuj`)” |
| Decyzja 10 | Gość bez konta nie ma migawki ani tokenu; dostęp do udostępnionych zasobów (link Cloud, zaproszenie Calendar, strona Builder) jest rozliczany na koncie właściciela zasobu | limit i plan zawsze należą do konta, które coś udostępnia; brak nowego rodzaju konta | tak |
| Decyzja 11 | Organizacja jako jeden byt (`group`, `business`); organizacje Business (jedna na domenę) w `nexus-identity`, bez miejsc w `nexus-billing` | SSO i role są tożsamością; każde konto płaci własny plan | tak |
| Decyzja 12 | Aplikacja Free tylko **deklaruje** punkt rozszerzenia (`extensions/premium.json`); działanie dostarcza usługa Premium (`extensions.json`), uruchamia przeglądarka konta `premium` bezpośrednio wobec API warstwy 3 | serwer aplikacji Free nigdy nie woła AI (rozstrzygnięcia wiążące „Aplikacje Free bez AI” i „Punkty Premium w aplikacjach Free”) | tak |
| Decyzja 13 | Przy awarii `nexus-billing` aplikacje Free działają na podstawie tokenu, usługi Premium na podstawie `nexus_plan` z tokenu, rezerwacje zwracają 503 | awaria płatności nie może odciąć Free; bez rezerwacji nie da się przekroczyć limitu | tak |
| Decyzja 14 | Adres oferty z odpowiedzi 402/429 i z punktów: `<adres Nexus Home>/premium?from=<id aplikacji albo id działania>`; parametr `z` tylko dla wejść z witryny | jedna taksonomia lejka z rozstrzygnięcia „Cennik i lejek” (`docs/adr/0014-pricing-and-funnel.md`); adres Nexus Home zależy od rozstrzygnięcia wiążącego „Poddomeny czy ścieżki dla aplikacji” | tak |

---

## 3. Architektura: trzy warstwy egzekwowania

| Warstwa | Co rozstrzyga | Gdzie | Czas reakcji na zmianę planu |
|---|---|---|---|
| Token (oświadczenia, zakresy) | czy klient w ogóle rozmawia z usługą (`nexus.<id>`); decyzja bez sieci | wydaje `nexus-identity`, sprawdza każda usługa | do najbliższego odświeżenia; po zdarzeniu powłoka wymusza odświeżenie |
| API uprawnień | stan bieżący, limity, zużycie, rezerwacje | `nexus-billing` moduł `entitlements` | sekundy (unieważnienie pamięci zdarzeniem) |
| Usługa docelowa | usługa Premium odrzuca konto bez uprawnienia niezależnie od interfejsu | 9 repozytoriów warstwy 3 | sekundy |

```mermaid
flowchart LR
    stripe[Stripe] -->|webhook| billing[nexus-billing<br/>moduł entitlements]
    identity[nexus-identity] -->|identity.account.*<br/>identity.organization.membership_changed| billing
    billing -->|billing.entitlements.changed<br/>event_outbox → Valkey| bus((szyna zdarzeń))
    bus --> identity
    bus --> apps[aplikacje Free<br/>usługi Premium<br/>nexus-home]
    identity -->|GET /api/billing/v1/entitlements/{sub}<br/>port wewnętrzny 9231| billing
    identity -->|token: nexus_plan, nexus_active,<br/>nexus_tier, nexus_org, nexus_ent_v, scope| client[przeglądarka / klient natywny]
    client -->|token aud=nexus-id| apps
    apps -->|snapshot, reserve, report_usage<br/>token usługi nexus.billing.internal| billing
    home[nexus-home BFF] -->|GET /api/billing/v1/entitlements/me| billing
    client -->|GET /api/home/v1/shell/context| home
```

Przebieg wydania tokenu: `nexus-identity` pobiera migawkę (pamięć Valkey + `entitlement_snapshots`, unieważniana zdarzeniem), oblicza `allowed_scopes(snapshot)` z pakietu `nexus-entitlements`, wpisuje oświadczenia. Przebieg żądania: usługa weryfikuje token (JWKS), zakres, dla tras Premium `require_service`, własność zasobu, dla działań zwiększających zużycie rezerwację limitu.

Porty `nexus-billing` (`n = 3`): 9230 API, 9231 port wewnętrzny (metryki, trasy `/internal/` i `GET /api/billing/v1/entitlements/{sub}`), 9232 webhooki Stripe; przedsionek składnika 9235/9236, przedsionek ekosystemu `test` 9237/9238.

---

## 4. Katalog uprawnień i limity

Klucz cechy: `<id>.<cecha>`; dla limitów ilościowych ten sam klucz jest nazwą metryki zużycia, kluczem w `tiers.yaml`, kluczem w `limits` migawki i zdarzenia oraz wartością `limit_name` w problemie `limit-planu`. `-1` = bez limitu.

### 4.1 Nexus Home i aplikacje Free

| Aplikacja | Repozytorium | Klucze i wartości Free | Status wartości |
|---|---|---|---|
| Nexus Home | `nexus-home` | `home.devices` = 5 aktywnych urządzeń (Premium 10) | decyzja właściciela „urządzenia Free / Premium” |
| Nexus Mail | `nexus-mail` | `mail.mailboxes` = 1 (`@nexus.mail.pl`, po potwierdzeniu adresu); `mail.aliases` = 0; `mail.custom_domain` = nie (tylko Business); `mail.send_per_day` = 100 (konto młodsze niż 14 dni: 20); `mail.bytes` = 52 428 800 (50 MB z załącznikami) | 1 skrzynka na użytkownika i poczta 50 MB w Free (decyzja właściciela 04.10.2026); wysyłka — sprawa „wysyłka poczty Free; domeny własne w Premium” |
| Nexus One | `nexus-one` | `one.sync` = tak; urządzenia liczone w `home.devices` | ze zlecenia; wymaga decyzji „Nexus One w Free” |
| Nexus Cloud | `nexus-cloud` | `storage.bytes` = 0 w Free (bez plików; wejście pokazuje baner z propozycją planu Personal Standard); plany płatne — miejsce z `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”; `cloud.desktop_sync`, `cloud.share_links`, `cloud.versions` w planach płatnych | decyzja właściciela 04.10.2026 |
| Nexus Photos | `nexus-photos` | zdjęcia w `storage.bytes`; `photos.face_grouping` = nie (działanie Premium) | wynika z „Free bez AI” |
| Nexus Calendar (z Notes) | `nexus-calendar` | `calendar.calendars` = 10; `calendar.shared_calendars` = tak | Sprawa 16 |
| Nexus Contacts | `nexus-contacts` | `contacts.entries` = 5 000 | sprawa „limity Calendar, Contacts, Password (współdzielenie), Chat, Wallet, Search” |
| Nexus Password | `nexus-password` | `password.entries` = -1; `password.sharing` = do decyzji | sprawa „limity Calendar, Contacts, Password (współdzielenie), Chat, Wallet, Search” |
| Nexus Wallet | `nexus-wallet` | `wallet.passes` = 100; saldo kredytów w Free = 0 | Sprawa 16 |
| Nexus Chat | `nexus-chat` | `chat.group_members` = 50; załączniki w `storage.bytes` | Sprawa 16 |
| Nexus Search | `nexus-search` | `search.web_per_day` = 200; indeks własnych danych bez limitu | Sprawa 16, sprawa 07 |

### 4.2 Usługi Premium

Każda usługa Premium ma w `features.yaml` cechę dostępu z `premium_only: true`; plan poziomu `free` ma dla niej 0 / `false`.

| Usługa | Repozytorium | Zakres | Limity Premium (wartości według `nexus_tier`) |
|---|---|---|---|
| Agent Nexus | `nexus-agent` | `nexus.agent` (alias `nexus.assistant` ≥ 180 dni) | kredyty (księga `nexus-billing`, część „Płatności, kredyty i rozliczenia”); bez limitu przebiegów i zadań w toku (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); pułap kredytów na przebieg |
| Nexus AI | `nexus-ai` | `nexus.ai` | kredyty wspólne z Agentem; `ai.voice`, `ai.ocr` = tak |
| Nexus Memory | `nexus-memory` | `nexus.memory` | `memory.items` (sprawa „limity Memory, Workspace, Studio, Video, Audio”); zgody na aplikacje (rozstrzygnięcie „Pamięć agenta między aplikacjami (Nexus Memory)”) |
| Nexus Workspace | `nexus-workspace` | `nexus.workspace` | `workspace.spaces` (sprawa „limity Memory, Workspace, Studio, Video, Audio”) |
| Nexus Builder | `nexus-builder` | `nexus.builder` | `builder.published_sites`; zużycie `builder.storage_gb_hours` bez limitu (wycena w rozstrzygnięciu „Cennik i lejek”) |
| Nexus Studio | `nexus-studio` | `nexus.studio` | kredyty; `studio.render_max_px` (sprawa „limity Memory, Workspace, Studio, Video, Audio”) |
| Nexus Video | `nexus-video` | `nexus.video` | kredyty; `video.render_minutes_month` (sprawa „limity Memory, Workspace, Studio, Video, Audio”) |
| Nexus Audio | `nexus-audio` | `nexus.audio` | kredyty; `audio.tts_minutes_month` (sprawa „limity Memory, Workspace, Studio, Video, Audio”) |
| Nexus Agents | `nexus-agents` | `nexus.agents` | `agents.custom`, `agents.automations` (Personal Premium 20; Professional, Business, Ultra AI 100; po raz pierwszy egzekwowane) |

### 4.3 Pliki katalogu

`nexus-billing/apps/api/src/nexus_billing/entitlements/catalog/features.yaml`:

```yaml
version: 1
features:
  storage.bytes:        {service: cloud,  kind: quota,  unit: B,     premium_only: false}
  mail.mailboxes:       {service: mail,   kind: quota,  unit: count, premium_only: false}
  mail.send_per_day:    {service: mail,   kind: rate,   unit: count, premium_only: false}
  home.devices:         {service: home,   kind: quota,  unit: count, premium_only: false}
  search.web_per_day:   {service: search, kind: rate,   unit: count, premium_only: false}
  agent.access:         {service: agent,  kind: access, unit: bool,  premium_only: true}
  mail.bytes:           {service: mail,   kind: quota,  unit: B,     premium_only: false}
  wallet.files_bytes:   {service: wallet, kind: quota,  unit: B,     premium_only: false}
  chat.attachment_max_bytes: {service: chat, kind: quota, unit: B, premium_only: false}
  builder.storage_gb_hours: {service: builder, kind: metered, unit: GBh, premium_only: true}
  # … pozostałe klucze z tabel 4.1 i 4.2
```

`…/catalog/tiers.yaml` — pełny plik z wartościami decyzji właściciela z 04.10.2026: `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział o pliku `tiers.yaml` (plany `free`, `standard`, `premium`, `professional`, `business`, `ultra`, `internal_unlimited`; w Free `storage.bytes` 0, `mail.bytes` 50 MB, `wallet.files_bytes` 10 MB, `chat.attachment_max_bytes` 10 MB; bez cech liczby prac w toku).

Reguła zgodności (test `tests/entitlements/test_catalog.py`, krok „Katalog cech `entitlements/catalog/features.yaml` + schemat JSON; liczby limitów w `entitlements/catalog/tiers.yaml`”): klucze `tiers.yaml` ⊆ klucze `features.yaml`; cecha `premium_only` nie ma w planach `free` i `standard` wartości > 0 ani `true`; każdy plan `level: premium` obejmuje 9 usług; `catalog/cennik.json` nie ma pola `limits`; `dist/catalog/cennik.json` dla witryny dostaje limity z `tiers.yaml` przy budowie.

---

## 5. Oświadczenia w tokenie

Obecne w `id_token`, `userinfo` i tokenie dostępu, niezależnie od zakresów.

| Oświadczenie | Typ | Znaczenie |
|---|---|---|
| `nexus_plan` | `"free"` \| `"premium"` | `premium`, gdy konto potwierdzone ma (samo albo przez miejsce w organizacji) subskrypcję w stanie opłacenia `trial`, `active` albo `grace`; w każdym innym przypadku `free` |
| `nexus_active` | bool | `true`: `accounts.status=active`, adres potwierdzony, `accounts.kind≠'trial'` i obowiązujący plan działa; `false`: konto próbne i niepotwierdzone |
| `nexus_tier` | napis | kod planu handlowego z `tiers.yaml` (`free` dla Free i konta próbnego) |
| `nexus_org` | UUID \| `null` | organizacja konta; jawny `null`, gdy brak |
| `nexus_ent_v` | liczba całkowita | `subject_entitlements.version`; klient odrzuca starszy wpis pamięci podręcznej |
| `nexus_mail_account` | napis | konto Stalwarta: adres skrzynki albo adres techniczny `u<sub bez myślników>@accounts.nexus.invalid`; w każdym tokenie z `aud` = `nexus-mail` (`docs/adr/0001-single-sign-on-and-identity.md`, decyzja „Oświadczenie konta pocztowego: `nexus_mail_account`”) |
| `nexus_mailbox` | napis | adres skrzynki `@nexus.mail.pl` albo brak oświadczenia; tylko gdy `aud` = `nexus-mail` |

Stan opłacenia (`paid_state` ∈ {`none`, `trial`, `active`, `grace`}) **nie** trafia do tokenu — jest w migawce i zdarzeniu; korzystają z niego tylko banery Nexus Home.

Przykład tokenu dostępu konta Free dla Nexus Mail:

```json
{
  "iss": "danaco-nexus.pl",
  "sub": "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b",
  "aud": "nexus-mail",
  "scope": "openid email nexus.mail nexus.mail.read nexus.mail.write",
  "exp": 1791155704,
  "nexus_plan": "free",
  "nexus_active": true,
  "nexus_tier": "free",
  "nexus_org": null,
  "nexus_ent_v": 3,
  "nexus_mailbox": "jan.kowalski@nexus.mail.pl"
}
```

Czas życia bez zmian: token dostępu i `id_token` 15 min, token odświeżania 30 dni (`oidc/tokeny.py`). Opóźnienie zmiany planu skraca zdarzenie, nie krótszy token.

| Zdarzenie | Token | API | Najdłuższe opóźnienie |
|---|---|---|---|
| zakup albo zmiana planu | nowe oświadczenia i zakresy przy odświeżeniu; powłoka wymusza odświeżenie po `billing.entitlements.changed` (kanał z rozstrzygnięcia „Powiadomienia w ekosystemie Nexus”) | natychmiast | sekundy; bez szyny 15 min |
| utrata Premium | zakresy Premium znikają przy odświeżeniu | usługi Premium odrzucają 402 mimo ważnego tokenu | sekundy |
| potwierdzenie adresu, zamiana konta próbnego na zwykłe | `nexus_active` — `true` | natychmiast | sekundy |
| blokada, żądanie usunięcia | brak nowych tokenów, sesje cofnięte (`tozsamosc`) | migawka `state=disabled` — 401 `konto-nieaktywne` | według `tozsamosc` |

Awaria `nexus-billing` widziana z `nexus-identity`: migawka nie starsza niż 24 h — jej wartości; starsza albo brak — `nexus_plan=free`, `nexus_active` z danych konta w `nexus-identity` (nie `false`, żeby nie odciąć Free od Nexus One).

---

## 6. Zakresy OIDC na aplikację

Zasada (rozstrzygnięcie wiążące 9): `aud` = `nexus-<id>`; zakres aplikacji `nexus.<id>`; zakresy wąskie `nexus.<id>.<czynność>`; zakres wewnętrzny `nexus.<id>.internal` tylko dla tokenów usług.

| Składnik | `aud` | Zakres aplikacji | Zakresy wąskie (przykłady wiążące) | Warunek planu |
|---|---|---|---|---|
| Nexus Home | `nexus-home` | `nexus.home` | `nexus.home.read` | każde konto |
| płatności (Home, Wallet) | `nexus-billing` | `nexus.billing` | — | każde konto (konto Free kupuje Premium) |
| Nexus Mail | `nexus-mail` | `nexus.mail` | `nexus.mail.read`, `nexus.mail.write` | `nexus_active=true` |
| Nexus One | `nexus-one` | `nexus.one` | `nexus.one.sync`, `nexus.one.policy` (aliasy `nexus.sync`, `nexus.browser_policy` ≥ 180 dni) | `nexus_active=true` |
| Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search | `nexus-<id>` | `nexus.<id>` | `nexus.<id>.read`, `nexus.<id>.write` | każde konto (także próbne i niepotwierdzone) |
| 9 usług Premium | `nexus-<id>` | `nexus.agent`, `nexus.ai`, `nexus.memory`, `nexus.workspace`, `nexus.builder`, `nexus.studio`, `nexus.video`, `nexus.audio`, `nexus.agents` | według architektur usług Premium | `nexus_plan=premium` |

Reguła `allowed_scopes(snapshot)`:

| Migawka | Zakresy dozwolone przez plan |
|---|---|
| `nexus_active=false` (konto próbne, niepotwierdzone) | `openid`, `profile`, `email`, `offline_access`, `nexus.home*`, `nexus.billing`, zakresy aplikacji Free bez `nexus.one*` i `nexus.mail*` |
| `nexus_plan=free`, `nexus_active=true` | powyższe + `nexus.one*`, `nexus.mail*` |
| `nexus_plan=premium` | powyższe + 9 zakresów Premium + alias `nexus.assistant` |

Zgoda na zakres Premium może istnieć przy koncie Free, ale zakres trafia do tokenu dopiero przy `premium`. `nexus.billing.internal` i każdy `nexus.<id>.internal` nigdy nie trafiają do tokenu użytkownika.

Działanie Agenta Nexus w imieniu konta: wymiana tokenu RFC 8693 (`subject_token` z `nexus.agent`, `actor_token` usługi warstwy 3, `audience` = `nexus-<id aplikacji Free>`, zakres wąski). `nexus-identity` odrzuca wymianę dla konta `free` (`400 invalid_target`) i bez zgody z rozstrzygnięcia „Pamięć agenta między aplikacjami (Nexus Memory)” (`400 invalid_scope`). Aplikacja Free przyjmuje taki token jak każdy inny i zapisuje `act.sub` w dzienniku dostępu.

---

## 7. Stany konta i przejścia

| Stan (`state`) | Warunek | `nexus_plan` | `nexus_active` | `nexus_tier` | `paid_state` | Dostęp |
|---|---|---|---|---|---|---|
| `trial_account` | `accounts.kind='trial'` | `free` | `false` | `free` | `none` | Nexus Home i aplikacje Free bez skrzynki i Nexus One; wygasa po 2 dniach; bez AI |
| `unverified` | `kind='regular'`, adres niepotwierdzony | `free` | `false` | `free` | dowolny | jak wyżej; subskrypcja czeka na potwierdzenie |
| `free` | potwierdzone, bez subskrypcji | `free` | `true` | `free` | `none` | Home + 10 aplikacji z limitami Free (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) |
| `plan_active` | `active` | `standard` albo `premium` (według poziomu planu) | `true` | kod planu | `active` | poziom planu |
| `plan_canceling` | `active` + `cancel_at_period_end` | jak wyżej | `true` | kod planu | `active` | pełne do `current_period_end`, baner w Home |
| `plan_grace` | `past_due` | jak wyżej | `true` | kod planu | `grace` | pełne; baner „Płatność nie przeszła” |
| `free` (po planie płatnym) | `canceled`, `incomplete` | `free` | `true` | `free` | `none` | Free; dane ponad limity Free tylko do odczytu i eksportu przez 90 dni, baner z propozycją planu |
| członek organizacji Business | własny plan `business` + rola w `org_roles` | `premium` | `true` | `business` | własny | wspólne usługi organizacji; własne kredyty |
| `disabled` | `accounts.status ∈ {disabled, deleting}` | — | — | — | — | brak tokenów; migawka `state=disabled` — 401 `konto-nieaktywne` |

```mermaid
stateDiagram-v2
    [*] --> Niepotwierdzone: identity.account.created (kind=regular)
    [*] --> KontoProbne: identity.account.created (kind=trial)
    Niepotwierdzone --> Free: identity.account.email_verified
    KontoProbne --> Free: identity.account.updated (kind=regular)
    KontoProbne --> [*]: po 2 dniach (identity.account.deleted)
    Free --> PlanAktywny: billing.subscription.changed (active)
    PlanAktywny --> Anulowanie: cancel_at_period_end
    Anulowanie --> PlanAktywny: wznowienie
    Anulowanie --> Free: koniec okresu
    PlanAktywny --> Zaleglosc: past_due
    Zaleglosc --> PlanAktywny: płatność przyjęta
    Zaleglosc --> Free: koniec okresu łaski
    PlanAktywny --> CzlonekBusiness: identity.organization.membership_changed (tier=business)
    CzlonekBusiness --> PlanAktywny: membership_changed z role=null
    Free --> Zablokowane: identity.account.disabled / identity.account.deleted
```

Pierwszeństwo źródeł: miejsce w organizacji z subskrypcją uprawniającą — własna subskrypcja — Free (jak dziś `roszczenia.py`). Dwa źródła Premium: `nexus_tier` i limity z wyższego `sort_order`, kredyty z puli organizacji. Nadpisania operatora (`entitlement_overrides`) nakładane na końcu, `source=override`. Każde przejście zwiększa `version` i zapisuje `billing.entitlements.changed` w `event_outbox` w tej samej transakcji.

---

## 8. API uprawnień

Wszystkie odpowiedzi błędów: `application/problem+json` z `request_id`; nagłówek `X-Request-Id`. Odpowiedzi z migawką: `ETag: "<sub>:<version>"`, `Cache-Control: private, max-age=30`.

### 8.1 Migawka

```json
{
  "sub": "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b",
  "plan": "free",
  "active": true,
  "tier": "free",
  "org_id": null,
  "version": 3,
  "state": "free",
  "paid_state": "none",
  "source": "own",
  "services": [],
  "limits": {"storage.bytes": 0, "mail.bytes": 52428800, "wallet.files_bytes": 10485760, "mail.mailboxes": 1, "mail.send_per_day": 100, "home.devices": 5, "search.web_per_day": 200},
  "usage": {"mail.bytes": {"used": 31457280, "limit": 52428800}},
  "upgrade_url": "danaco-nexus.pl/premium?from=home"
}
```

### 8.2 Trasy konta (token użytkownika, `aud=nexus-billing`, zakres `nexus.billing` albo `nexus.home`; port 9230)

| Metoda i trasa | 2xx | Błędy |
|---|---|---|
| `GET /api/billing/v1/entitlements/me` | 200 migawka; 304 przy zgodnym `If-None-Match` | 401 |
| `GET /api/billing/v1/entitlements/me/services/{service}` | 200 `{service, allowed: true, plan, tier, version}` | 401, 402 `wymagany-premium`, 404 `nie-znaleziono` |
| `POST /api/billing/v1/entitlements/me/check` | 200 `{results: [{feature, allowed, limit, used, reason}]}` (≤ 50 cech) | 401, 422 `walidacja` |
| `GET /api/billing/v1/entitlements/me/limits` | 200 `{limits, tier, version}` | 401 |
| `GET /api/billing/v1/entitlements/me/usage` | 200 `{metrics: {"storage.bytes": {used, limit, components: {cloud, mail, agent_files, chat}}, …}, measured_at}` | 401 |
| `GET /api/billing/v1/entitlements/catalog` | 200 cechy z poziomami Free/Premium (bez cen), publiczna | — |

Powłoka w przeglądarce nie woła tych tras bezpośrednio: czyta `GET /api/home/v1/shell/context` (`nexus-home`), który składa `plan`, `active`, `services`, `limits`, `usage` z `/me`. Ograniczenie `/me*`: 60 żądań/min na konto (429 `zbyt-wiele-zadan`, `limit_scope=account`).

### 8.3 Trasy usług (token `client_credentials` + `private_key_jwt`, `aud=nexus-billing`, zakres `nexus.billing.internal`; port wewnętrzny 9231, poza Caddy)

| Metoda i trasa | Grupa | Treść | 2xx | Błędy |
|---|---|---|---|---|
| `GET /api/billing/v1/entitlements/{sub}` | odczyt | — | 200 migawka | 404 |
| `POST /api/billing/v1/internal/entitlements/lookups` | odczyt (tylko `nexus-identity-service`, `nexus-platform-migrations-service`) | `{subs: [...]}` ≤ 500 | 200 `{snapshots}` | 422 |
| `POST /api/billing/v1/internal/entitlements/{sub}/reservations` | rezerwacje | `{metric, amount, ttl_s ≤ 900}` + `Idempotency-Key` | 201 `{reservation_id, expires_at, remaining}`; powtórzenie — 200 | 429 `limit-planu`, 402 `wymagany-premium`, 422 `klucz-idempotencji-uzyty`, 503 `usluga-niedostepna` |
| `POST …/reservations/{id}/commit` | rezerwacje | `{amount}` ≤ zarezerwowanej | 200 `{metric, used}` | 404, 409 `konflikt` |
| `DELETE …/reservations/{id}` | rezerwacje | — | 204 | 404 |
| `PUT /api/billing/v1/internal/entitlements/{sub}/usage/{metric}` | pomiary | `{component, value, measured_at}` | 204 | 409 (pomiar starszy) |
| `POST …/usage/{metric}/increments` | pomiary | `{quantity, period_start, period_end}` + `Idempotency-Key` | 201 | 422 |
| `PUT` / `DELETE /api/billing/v1/internal/entitlements/{sub}/overrides/{feature}` | operator (`nexus-platform-service`, `nexus-billing-cli`) | `{value, reason, expires_at?}` | 200 / 204; wpis `audit_log` | 422 / 404 |

Lista klientów na grupę tras: `entitlements/callers.py` (sprawdzana po `client_id`; klient spoza listy — 403 `brak-uprawnien`, `client_not_allowed`):

| Grupa | Klienci |
|---|---|
| odczyt | `nexus-identity-service`, backend każdego składnika (`nexus-<id>-service`) |
| rezerwacje | `nexus-cloud-service`, `nexus-mail-service`, `nexus-photos-service`, `nexus-chat-service`, `nexus-search-service`, `nexus-builder-service`, `nexus-agents-service`, `nexus-identity-service` |
| pomiary | jak rezerwacje + `nexus-agent-service` i usługi Premium z zużyciem mierzonym |
| operator | `nexus-platform-service`, `nexus-billing-cli` |

Stan organizacji Business (członkowie, role, domena) czyta się z `nexus-identity`; `nexus-billing` nie prowadzi subskrypcji organizacji ani miejsc.

Trasa zastępowana: Nexus AI `GET /api/nexus-one/uprawnienia` — adapter na `GET /api/billing/v1/entitlements/me` do wydania Nexus One na nowej trasie.

---

## 9. Zdarzenia

Koperta wiążąca: `id` (UUIDv7), `type`, `source` = `nexus-billing/api` albo `nexus-billing/worker`, `subject` (`sub`), `time`, `data_version`, `request_id`, `data`. Zapis w `event_outbox` w transakcji zmiany; transport szyny zdarzeń (rozstrzygnięcie „Wspólne dane i synchronizacja”; `XADD nexus:events:billing`). Zdarzenia członków organizacji wysyłane osobno do każdego członka.

`billing.entitlements.changed`, `data_version` 1 (schemat `nexus-platform/contracts/zdarzenia/billing.entitlements.changed.v1.json`):

```json
{
  "id": "0192f3a4-5b6c-7d8e-9f00-112233445566",
  "type": "billing.entitlements.changed",
  "data_version": 1,
  "source": "nexus-billing/worker",
  "subject": "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b",
  "time": "2026-10-03T21:15:04Z",
  "request_id": "a3c1e2d4-5f60-4718-8a9b-0c1d2e3f4a5b",
  "data": {
    "sub": "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b",
    "plan": "premium",
    "active": true,
    "tier": "premium",
    "org_id": null,
    "version": 4,
    "state": "plan_active",
    "paid_state": "active",
    "source": "own",
    "services": ["agent", "ai", "memory", "workspace", "builder", "studio", "video", "audio", "agents"],
    "limits": {"storage.bytes": 1073741824, "mail.mailboxes": 1, "home.devices": 10},
    "previous": {"plan": "free", "active": true, "tier": "free", "org_id": null, "state": "free", "paid_state": "none"},
    "changed_features": ["storage.bytes", "home.devices", "agent.access"],
    "reason": "subscription",
    "effective_at": "2026-10-03T21:15:03Z"
  }
}
```

`reason` ∈ {`account_created`, `account_status`, `subscription`, `org_membership`, `override`, `catalog`, `migration`}. Odbiorca pomija zdarzenie z `version` ≤ zapamiętanej.

| Zdarzenie publikowane | `data` | Odbiorcy |
|---|---|---|
| `billing.entitlements.changed` | jak wyżej | `nexus-identity` (migawka, wymuszenie odświeżenia), `nexus-home` (powłoka, banery), wszystkie aplikacje i usługi (pamięć podręczna), powiadomienia (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) |
| `billing.usage.threshold_reached` | `{sub, metric, used, limit, threshold: 80 \| 100, plan}` | powiadomienia (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”), `nexus-home` |
| `<id>.premium_extension.viewed` / `.activated` (publikuje aplikacja) | `{extension_id, surface, session_id}`; `object_id` = id działania | grupa `billing.funnel` (lejek z rozstrzygnięcia „Cennik i lejek”) |

| Zdarzenie konsumowane | Skutek |
|---|---|
| `billing.subscription.changed` (wewnątrz `nexus-billing`) | przeliczenie migawki właściciela subskrypcji |
| `identity.account.created` | `account_projection` (`kind`) i migawka Free |
| `identity.account.updated`, `identity.account.email_verified` | przeliczenie (`reason=account_status`) |
| `identity.account.disabled` / `enabled` | `state=disabled` albo przeliczenie |
| `identity.account.deleted` (żądanie usunięcia) | `state=disabled`; usunięcie `usage_counters`, `limit_reservations`, `entitlement_overrides`; potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/billing` raz za składnik |
| `identity.account.purged` | usunięcie `subject_entitlements`, `account_projection` |
| `identity.device.revoked` | zwolnienie `home.devices` |
| `identity.organization.membership_changed` | projekcja `org_roles` — przeliczenie członka |

---

## 10. Model danych (PostgreSQL 18, baza `nexus_billing`, jeden łańcuch Alembic)

| Tabela | Klucz | Kolumny | Uwagi |
|---|---|---|---|
| `plans` | `code` | kolumny części P + `level` (`free`\|`premium`), `sort_order`, `limits jsonb` | `level`, `sort_order`, `limits` wyłącznie z `tiers.yaml` przy starcie; `free` jest wierszem (`sellable=false`) |
| `entitlement_features` | `key` | `service`, `kind` (`access`\|`quota`\|`rate`\|`metered`), `unit`, `premium_only`, `description` | odtwarzana z `features.yaml` |
| `subject_entitlements` | `sub` | `plan`, `active`, `tier_code` (FK `plans.code`), `org_id`, `state`, `paid_state`, `source`, `version bigint`, `limits jsonb`, `computed_at` | jedyne źródło tras i zdarzenia |
| `entitlement_overrides` | (`sub`, `feature_key`) | `value`, `reason`, `set_by`, `expires_at`, `created_at` | zastępuje plan `bez_limitu` dla pojedynczych kont |
| `account_projection` | `account_sub` | `kind` (`regular`\|`trial`\|`operator`), `status`, `email_verified`, `created_at`, `source_event_id`, `updated_at` | projekcja zdarzeń `identity.account.*`; wspólna z lejkiem |
| `limit_reservations` | `id` UUID | `sub`, `metric`, `amount`, `state` (`held`\|`committed`\|`released`\|`expired`), `idempotency_key` (UNIQUE z `sub`), `expires_at`, `created_at` | wygaszanie co minutę w `danaco-nexus-billing-worker` |
| `usage_counters` | (`sub`, `metric`, `component`, `period_start`) | `org_id`, `value numeric`, `period_end`, `measured_at`, `source_service`, `updated_at` | metryki stanu `period_start='-infinity'`; okresowe — doba albo okres rozliczeniowy |
| `org_roles` | (`org_id`, `member_sub`) | `role` (`owner`\|`admin`\|`member`), `source_event_id`, `updated_at` | UNIQUE `member_sub` |
| `event_outbox`, `processed_events`, `idempotency_requests` | według rozstrzygnięć | — | mechanizm części P |

W `nexus-identity`: `entitlement_snapshots` (kopia migawki do wydawania tokenów, ≤ 24 h przy awarii), `consents`, `devices`.

Nie powstają: `tiers`, `tier_values`, `org_billing`, `org_members`, `usage_records`, `outbox`, `event_outbox`, `reservations`.

---

## 11. Biblioteki klienckie i wzorzec egzekwowania

| Pakiet | Ścieżka | Rejestr | Odbiorcy |
|---|---|---|---|
| `nexus-entitlements` (Python 3.12) | `nexus-billing/packages/entitlements-python` | PEP 503 <adres prywatnego indeksu pakietów> | FastAPI: `nexus-home`, `nexus-identity`, `nexus-cloud`, `nexus-search`, `nexus-wallet`, 9 usług Premium |
| `@nexus/entitlements` (TypeScript ESM, Node 26.8.2) | `nexus-billing/packages/entitlements-ts` | Verdaccio <adres rejestru npm> | NestJS: `nexus-mail`, `nexus-chat`, `nexus-password`, `nexus-calendar`, `nexus-contacts`, `nexus-photos`; `@nexus/entitlements/browser` — typy problemów i kontekst powłoki dla React i WebUI Nexus One |

Interfejs (te same nazwy w obu językach): `EntitlementsClient(base_url, token_provider, cache)`, `snapshot(sub)`, `require_service(service)`, `allowed_scopes(snapshot)`, `reserve(sub, metric, amount, key)` (kontekst `with`/`using`: `commit` przy sukcesie, `release` przy wyjątku), `report_usage(...)`, `report_increment(...)`, `on_changed(handler)`, `problem_premium_required(...)`, `problem_plan_limit(...)`. Token usługi pobiera pakiet `nexus-platform/pakiety/api-python` / `api-ts`.

Pamięć podręczna: LRU 10 000 kont, TTL 60 s; wpis usuwany po `billing.entitlements.changed` z wyższą `version`; wpis odrzucany, gdy `nexus_ent_v` w tokenie > zapamiętanej.

| Awaria `nexus-billing` | Zachowanie |
|---|---|
| wpis w pamięci | używany do 15 min ponad TTL |
| brak wpisu | cechy Free: dostęp z tokenu (`nexus_active=true`); usługi Premium: decyzja z `nexus_plan` w tokenie; rezerwacje: 503 `usluga-niedostepna` |

Kolejność sprawdzeń (jedna dla 25 repozytoriów):

| Krok | Sprawdzenie | Odmowa |
|---|---|---|
| 1 | token: podpis, wystawca, `aud` | 401 `wymagane-logowanie` |
| 2 | migawka `state=disabled` | 401 `konto-nieaktywne` |
| 3 | zakres `nexus.<id>` / wąski | 403 `brak-uprawnien` (`required_scope`) |
| 4 | trasa usługi Premium: `require_service(<id>)` | 402 `wymagany-premium` |
| 5 | zasób należy do konta albo organizacji z rolą | 404 `nie-znaleziono` |
| 6 | działanie zwiększające zużycie: `reserve` — zapis — `commit` | 429 `limit-planu` |

```python
# nexus-agent, FastAPI
router = APIRouter(
    prefix="/api/agent/v1/runs",
    dependencies=[Depends(require_scope("nexus.agent")), Depends(entitlements.require_service("agent"))],
)

# nexus-cloud, wysyłka pliku
async with entitlements.reserve(sub, "storage.bytes", upload.size, key=upload.idempotency_key) as rezerwacja:
    plik = await nextcloud.zapisz(sub, upload)
    await rezerwacja.commit(plik.size)
```

```ts
// nexus-mail, control-plane NestJS
@UseGuards(ScopeGuard('nexus.mail.write'))
@Post('/api/mail/v1/mailboxes')
async createForSelf(@Sub() sub: string, @Headers('Idempotency-Key') key: string) {
  return this.entitlements.reserve(sub, 'mail.mailboxes', 1, key, () => this.mailboxes.create(sub));
}
```

Trasy aplikacji Free nie mają kroku 4.

---

## 12. Limity Free — egzekwowanie każdej metryki

| Metryka | Składowe | Kto mierzy | Jak trafia do licznika | Egzekwowanie |
|---|---|---|---|---|
| `storage.bytes` (jeden licznik na konto) | `cloud` (pliki, zdjęcia Photos, załączniki Chat, bilety Wallet, kopie profilu One), `mail` (tylko gdy sprawa 09 = wariant a), `agent_files` (Premium) | `nexus-cloud`, `nexus-mail`, `nexus-agent`, `nexus-chat` | `PUT …/usage/storage.bytes` po zmianie > 1 MB + uzgodnienie dobowe | rezerwacja przed zapisem (REST 429 `limit-planu`); kwota Nextcloud ustawiona na limit (WebDAV zachowuje 507 protokołu); stan „nad limitem” blokuje zapis, nie usuwa danych |
| `mail.bytes` (wariant b sprawa 09, rekomendowany) | skrzynka Stalwarta | `nexus-mail` (control-plane, kwota skrzynki) | pomiar dobowy | kwota Stalwarta; poczta przychodząca nieodrzucana poniżej pełnego limitu |
| `mail.mailboxes` | skrzynki `@nexus.mail.pl` | `nexus-mail` | rezerwacja przed `createForSelf` | 429 `limit-planu` (zastępuje 409 `mailbox-limit` i 402 z `skrzynki/uslugi.py`) |
| `mail.send_per_day` | wysłane wiadomości | `nexus-mail` (licznik w Valkey) | raport co godzinę | lokalnie w ścieżce wysyłki; 429 z `Retry-After` do następnej doby UTC |
| `home.devices` | urządzenia OIDC, klucze `nxd_`, instalacje natywne | `nexus-identity` (`devices`, `revoked_at IS NULL`) | rezerwacja przy rejestracji nowej instalacji, zwolnienie przy `identity.device.revoked` | 429 `limit-planu` — ekran listy urządzeń Nexus Home; ponowne logowanie tej samej instalacji nie zużywa limitu |
| `search.web_per_day` | zapytania do wyszukiwarki sieciowej | `nexus-search` | licznik dobowy | lokalnie, 429 z `Retry-After` |
| `calendar.calendars`, `contacts.entries`, `chat.group_members`, `wallet.passes` | obiekty aplikacji | aplikacja | sprawdzenie wartości z migawki przed utworzeniem | 429 `limit-planu` |

Progi 80% i 100% publikują `billing.usage.threshold_reached`. Rozmiar pojedynczego żądania ponad limit techniczny serwera (nie plan) — 413 `za-duze`.

---

## 13. Odpowiedzi 402 i 429, baner „brak usługi Premium”

### 13.1 Problemy

```json
{
  "type": "danaco-nexus.pl/problemy/wymagany-premium",
  "title": "Ta funkcja wymaga wyższego planu",
  "status": 402,
  "detail": "Agent Nexus jest dostępny w planach Personal Premium i wyższych.",
  "instance": "/api/agent/v1/runs",
  "request_id": "6f1c2d3e-4a5b-4c6d-8e7f-90a1b2c3d4e5",
  "service": "agent",
  "reason": "plan_without_ai",
  "required_tier": "premium",
  "upgrade_url": "danaco-nexus.pl/premium?from=mail.thread.summarize"
}
```

`reason` ∈ {`plan_without_ai`, `plan_not_business`, `account_unverified`, `account_trial`, `subscription_ended`}; `required_tier` — najniższy plan dający funkcję. Dla `account_unverified` `upgrade_url` wskazuje ekran potwierdzenia adresu w Nexus Home. W okresie przejściowym (2 wydania Nexus One) problem niesie dodatkowo `"kod": "wymagana_usluga_nexus"`.

```json
{
  "type": "danaco-nexus.pl/problemy/limit-planu",
  "title": "Przekroczono limit planu",
  "status": 429,
  "detail": "Skrzynka pocztowa w planie Free jest pełna. Usuń niepotrzebne wiadomości albo wybierz plan Personal Standard.",
  "instance": "/api/cloud/v1/files",
  "request_id": "0c7d3a9e-1f2b-4c5d-8e9f-a0b1c2d3e4f5",
  "limit_name": "mail.bytes",
  "limit": 52428800,
  "used": 52101120,
  "requested": 1048576,
  "unit": "B",
  "plan": "free",
  "upgrade_url": "danaco-nexus.pl/premium?from=cloud"
}
```

Limity stanu (`storage.bytes`, `mail.mailboxes`, `home.devices`) — bez `Retry-After`; limity dobowe — `Retry-After` do początku następnej doby UTC. Dla `plan=premium` `upgrade_url` wskazuje zmianę planu handlowego w Nexus Home, a `detail` nie wspomina przejścia na Premium.

| Sytuacja | Kod i typ | Rozszerzenia |
|---|---|---|
| brak usługi Premium | 402 `wymagany-premium` | `service`, `reason`, `upgrade_url` |
| brak kredytów (Premium) | 402 `brak-kredytow` (wydaje `nexus-billing`) | `required`, `balance`, `reserved`, `top_up_url` |
| limit planu | 429 `limit-planu` | `limit_name`, `limit`, `used`, `requested`, `unit`, `plan`, `upgrade_url` |
| zadania naraz | 429 `zbyt-wiele-zadan` + `Retry-After` | `limit_scope=jobs`, `kind`, `limit`, `in_progress` |
| brak zgody agenta na dane aplikacji | 403 `wymagana-zgoda` | `consent`, `consent_url` |
| konto zablokowane / usuwane | 401 `konto-nieaktywne` | — |

Teksty `title` i `detail` po polsku, bez nazw silnika, modelu i dostawcy (test jak dziś `backend/tests/test_kredyty.py`).

### 13.2 Baner — kontrakt komponentu (`nexus-design`)

| Element | Kontrakt |
|---|---|
| Komponenty | React: `PremiumRequiredBanner`, `PlanLimitBanner`; Lit (WebUI Nexus One): `<nexus-premium-required>`, `<nexus-plan-limit>` |
| Wejście | `problem` (obiekt `wymagany-premium` albo `limit-planu`) albo `service`, `reason`, `upgradeUrl`; `variant` ∈ {`inline`, `page`, `dialog`}; `source` (id aplikacji); `onDismiss?` |
| Mapowanie | jedna funkcja `bannerPropsFromProblem(problem)` w `@nexus/entitlements/browser` |
| Treść | nazwa usługi ze słownika zlecenia, jedno zdanie korzyści, przycisk z nazwą proponowanego planu („Zobacz plany” / „Przejdź na Personal Standard” …); `account_unverified` — „Potwierdź adres e-mail”; `account_trial` — „Załóż bezpłatne konto”; `plan_not_business` — „Przejdź na Business”; `limit-planu` — pasek `used/limit`, „Zwolnij miejsce” i propozycja wyższego planu (każdy plan, każdy limit) |
| Zakazy | baner nie wywołuje usług Premium, nie importuje `@nexus/agent*`, nie pokazuje cen |
| Dostępność | `role="status"` dla `inline`; `role="dialog"` z pułapką fokusu dla `dialog`; WCAG 2.2 AA |
| Test | migawka renderu dla każdego `reason` i obu typów; test braku zależności od `@nexus/agent*` |

Obsługa w kliencie: każdy klient HTTP aplikacji (pakiet `@nexus/api-contracts`) przechwytuje 402/429 z `type` z katalogu i oddaje problem komponentowi; aplikacja nie buduje własnego tekstu.

---

## 14. Punkty rozszerzeń Premium w aplikacjach Free

### 14.1 Deklaracja w aplikacji Free — `extensions/premium.json` (w artefakcie `meta/premium-extensions.json`)

```json
{
  "schema_version": 1,
  "app": "mail",
  "extensions": [
    {
      "id": "mail.thread.summarize",
      "place": {"placement": "toolbar"},
      "data": {"thread_id": {"type": "jmap-id", "required": true}},
      "required_scopes": ["nexus.agent", "nexus.mail.read"],
      "free_behavior": "teaser",
      "funnel": true,
      "premium_provider": "agent",
      "status": "planned"
    }
  ]
}
```

`placement` ∈ {`toolbar`, `context_menu`, `side_panel`, `empty_state`, `search_results`, `dashboard_card`}; `data` wyłącznie identyfikatory (`uuid`, `jmap-id`, `nextcloud-file-id`, `chromium-entity-id`, `iso-date`, `enum`, `integer`); `required_scopes` zawsze `nexus.agent` + zakres aplikacji.

Minimum punktów (lista wiążąca: `docs/architecture/ecosystem-structure.md`, rozdział o punktach rozszerzeń Premium, i deklaracje `extensions/premium.json` aplikacji Free według `docs/adr/0004-shared-data-and-sync.md`, rozdział „Składniki kontraktu”): `home.dashboard.agent`, `mail.message.actions`, `mail.compose.assist`, `mail.thread.summarize`, `cloud.file.actions`, `photos.photo.actions`, `calendar.event.actions`, `one.newtab.ask`, `one.sidepanel.agent`, `search.results.actions`, `password.audit.explain`. `shell.bar.agent` jest elementem powłoki, nie punktem.

### 14.2 Rejestracja działania w usłudze Premium — `extensions.json`

```json
{
  "service": "agent",
  "extensions": [
    {
      "extension_id": "mail.thread.summarize",
      "action": "POST /api/agent/v1/actions",
      "requires": {"plan": "premium", "service": "agent", "scopes": ["nexus.agent", "nexus.mail.read"], "consent": "mail.read"}
    }
  ]
}
```

Budowa główna scala oba pliki z przypiętych wersji (`components.lock.json`) w `registry/extensions.json`; kontrola jakości odrzuca działanie bez deklaracji, `premium_provider` ≠ `service` i punkt `status: active` bez rejestracji.

### 14.3 Działanie

| Element | Ustalenie |
|---|---|
| Warunek pokazania (powłoka) | `plan="premium"` ∧ `active=true` ∧ `requires.service ∈ services` z `GET /api/home/v1/shell/context` |
| Free i konto próbne | `hidden`: brak węzła DOM, brak zdarzenia; `teaser`: zaślepka z `PremiumRequiredBanner`, bez pobierania manifestu i skryptów Premium |
| Komponent | `ExtensionSlot` (React) / `nx-extension-slot` (Lit) z `nexus-design`; aplikacja nie ma własnego komponentu |
| Wywołanie | przeglądarka — `POST /api/agent/v1/actions` z `extension_id`, `context`, `Idempotency-Key` — 202 `run_id`, `status_url`, `events_url` (SSE), `presentation`; wynik w panelu Agenta powłoki, aplikacja Free go nie odbiera |
| Odmowy w usłudze Premium | 402 `wymagany-premium`, 403 `wymagana-zgoda`, 402 `brak-kredytow`, 429 `zbyt-wiele-zadan` |
| Dostęp do danych | usługa Premium czyta dane aplikacji tokenem z wymiany (rozdział „Zakresy OIDC na aplikację”); serwer aplikacji Free nigdy nie woła usługi Premium |
| Lejek | `POST /api/<id>/v1/premium-extension-events` `{extension_id, kind: "viewed"\|"activated", surface, session_id}` — `<id>.premium_extension.viewed` / `.activated`; przejście `<adres Nexus Home>/premium?from=<extension_id>` |

### 14.4 Kontrola maszynowa „Free bez AI”

| Poziom | Kontrola | Właściciel |
|---|---|---|
| zależności | profil kontroli jakości `free` według jednej listy `nexus-platform/contracts/free-bez-ai.json` w 16 repozytoriach warstw 1, 2, 4 | `platforma` |
| tokeny | `contract/entitlements/cases/claims.json`: konto `free` prosi o `nexus.agent` — token bez zakresu; wymiana tokenu — `400 invalid_target` | `platnosci`, `tozsamosc` |
| API | zadanie CI `entitlements-contract` w każdym repozytorium: `free` — 402 w warstwie 3 | `platnosci` |
| sieć | jednostki usług Free bez dostępu do portów i baz warstwy 3 (`IPAddressDeny=`), kontrola `doctor` | `platforma` |
| interfejs | zadanie `free-no-ai-e2e` na przedsionku ekosystemu: konto `free` i `trial_account` przez 10 aplikacji, 0 żądań do hostów i tras warstwy 3 | `platnosci` (przypadki), `platforma` (uruchomienie) |

---

## 15. Organizacje Business

| Element | Ustalenie (decyzja właściciela 04.10.2026, `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) |
|---|---|
| Byt | organizacja `kind=business` — jedna na zweryfikowaną domenę poczty firmowej; plan grupowy i miejsca nie istnieją |
| Własność danych | `nexus-identity`: `organizations`, `organization_members`, `sso_connections`; `nexus-workspace`: zaproszenia i przestrzeń `team`; `nexus-billing`: projekcja `org_roles` |
| Role | `owner` (zakłada po weryfikacji domeny), `admin` (członkowie i wspólne usługi), `member` |
| Członkostwo | wyłącznie konta z własnym planem `business` i adresem w domenie organizacji; każde konto płaci za siebie; inne konto — 402 `reason=plan_not_business` |
| Dziedziczenie | brak: organizacja nie daje planu ani kredytów; daje wspólne usługi (dysk, czat firmowy, pokoje dyskusyjne, przestrzeń `team`, agenci organizacji) |
| Przynależność | najwyżej jedna organizacja na konto (UNIQUE `org_roles.member_sub`) |
| SSO | `nexus-identity`: weryfikacja domeny (DNS TXT), OIDC/SAML organizacji, wymuszenie SSO dla adresów domeny |
| Zdarzenia | wejście `identity.organization.membership_changed` — projekcja `org_roles` i migawka z `org_id`; utrata `tier=business` — `nexus-identity` usuwa członkostwo |

---

## 16. Konta próbne i gość

| Rodzaj | Ustalenie |
|---|---|
| Konto próbne (`accounts.kind='trial'`) | jedna wartość w całym fundamencie (`guest`, `is_trial` wycofane); `nexus_plan=free`, `nexus_active=false`, `nexus_tier=free`, `state=trial_account`; dostęp: Nexus Home i aplikacje Free bez skrzynki i bez Nexus One; **bez AI** (brak rezerwacji kredytów, klucz `gosc` z `pulapy.py` wygasa); wygasa po 2 dniach, sprzątanie przez `identity.account.deleted`; zamiana na konto zwykłe zachowuje `sub` (`identity.account.updated`, `kind=regular`) |
| Trasa | do decyzji „usunięcie kont próbnych bez rejestracji (`/wyprobuj`)”: `POST /api/identity/v1/trial-accounts` (dziś `POST /api/auth/gosc`; `/wyprobuj` zakłada konto dopiero po kliknięciu „Zacznij”), limit na adres IP; rekomendacja: wygasić, `/wyprobuj` — rejestracja Free (konto Free jest bezpłatne i natychmiastowe); okresu próbnego planów nie ma (decyzja właściciela 04.10.2026) |
| Migracja | konta gościa nie migrują (`docs/architecture/ecosystem-structure.md`, mapowanie projektów) |
| Gość bez konta | odbiorca linku udostępnienia Cloud, uczestnik zaproszenia Calendar, odwiedzający stronę Builder: brak tokenu, migawki i zakresów; dostęp sprawdza aplikacja według uprawnień zasobu; transfer i przestrzeń liczone na koncie właściciela zasobu; gość nigdy nie widzi punktów Premium; zaproszenie do organizacji Business wymaga konta z planem Business |

---

## 17. Wpływ na aplikacje i usługi

| Repozytorium | Co wdraża | Krok planu właściwego |
|---|---|---|
| `nexus-identity` | oświadczenia z rozdziału „Oświadczenia w tokenie”, `allowed_scopes`, `entitlement_snapshots` + Valkey, odmowa wymiany tokenu dla `free`, rezerwacja `home.devices`, `POST /api/identity/v1/trial-accounts` do decyzji „usunięcie kont próbnych bez rejestracji (`/wyprobuj`)” | kroki planu `tozsamosc`: „Oświadczenia planu” (4 osd), „Kontrakty SSO po stronie identity”; kroki planu `platnosci`: „Reguła zakresów i przypadki oświadczeń dla `nexus-identity`”, „Rezerwacja `home.devices` w `nexus-identity`” |
| `nexus-home` | `GET /api/home/v1/shell/context`, panel planu, zużycia i urządzeń, banery `paid_state`, strona `/premium`, punkt `home.dashboard.agent` | kroki planu `home`: „Rejestr, stan aplikacji i panel startowy”, „Kontekst powłoki i API wewnętrzne powłoki” |
| `nexus-design` | `PremiumRequiredBanner`, `PlanLimitBanner`, warianty Lit, `ExtensionSlot` | plan `design` |
| `nexus-platform` | `problemy.json`, schemat zdarzenia, `free-bez-ai.json`, zadania CI `entitlements-contract` i `free-no-ai-e2e` w szablonie kontroli jakości, nadpisania w panelu operatora | kroki planu `platforma`: „Wspólna kontrola jakości”, „Szkielet repozytorium”, „Panel operatora — API” |
| `nexus-mail` | rezerwacja `mail.mailboxes`, licznik `mail.send_per_day`, pomiar `storage.bytes`/`mail.bytes`, kwota Stalwarta z migawki, 429 zamiast 409 `mailbox-limit`, `extensions/premium.json`, trasa lejka | plan `mail` |
| `nexus-cloud` | rezerwacja `storage.bytes` przy wysyłce, kwota Nextcloud = limit, konto Nextcloud dla każdego Free (wygaszony warunek `synchronizacja`), 429 w REST / 507 w WebDAV | plan `cloud` |
| `nexus-one` | dostęp przy `nexus_active`, asystent przy `nexus_plan=="premium"`, etykieta z `nexus_tier`, zakresy `nexus.one*` z aliasami, banery Lit, punkty `one.newtab.ask`, `one.sidepanel.agent` | plan `one`; krok „Migracja oświadczeń bez zrywania Nexus One. Etap A” planu `platnosci` |
| `nexus-photos`, `nexus-chat`, `nexus-search` | pomiary i rezerwacje (`storage.bytes`, `chat.group_members`, `search.web_per_day`), punkty rozszerzeń | plany aplikacji |
| `nexus-calendar`, `nexus-contacts`, `nexus-password`, `nexus-wallet` | sprawdzenie limitów z migawki, punkty rozszerzeń, middleware | plany aplikacji |
| 9 usług Premium | `require_service` na każdej trasie, 402 dla `free`, `extensions.json`, rezerwacje kredytów (część „Płatności, kredyty i rozliczenia”), pomiary zużycia mierzonego | plany usług Premium |
| Nexus AI (okres przejściowy) | adapter: `limity_uzytkownika` i `plan_i_aktywnosc` czytają migawkę; `/api/nexus-one/uprawnienia` z `/me` | krok „Adapter w Nexus AI na czas migracji” planu `platnosci` |

Wpięcie biblioteki w jedno repozytorium: 0,5–1,5 osobodnia (łącznie ok. 20, liczone w planach aplikacji).

---

## 18. Co przechodzi, co wydzielić, co zbudować, co wygasić

| Źródło (Nexus AI) | Miejsce docelowe | Działanie |
|---|---|---|
| `oidc/roszczenia.py` `plan_i_aktywnosc`, `PLANY_UPRAWNIAJACE`, `STATUSY_OPLACONE` | `nexus-billing/apps/api/src/nexus_billing/entitlements/engine.py`; `roszczenia_konta` — `nexus-identity` (odczyt migawki) | przechodzi z nową regułą `nexus_active` |
| `platnosci/uprawnienia.py` (`limity_planu`, `limity_uzytkownika`, `LimitPrzekroczony`, `komunikat_braku_miejsca`) | `entitlements/engine.py`, `entitlements/problems.py`; `limit_stron` — `nexus-builder` | przechodzi; `LimitPrzekroczony` — 429 `limit-planu` |
| `platnosci/plany.py` (`KATALOG`, `PLAN_BEZ_LIMITU`, `limity_pozycji`) | liczby — `tiers.yaml`; cechy — `features.yaml`; ceny — `catalog/cennik.json` | wydzielić liczby od cen; `bez_limitu` — plan `internal` albo nadpisania |
| `platnosci/grupy.py`, `models/grupy.py` | członkostwo — `nexus-identity`; miejsca — `nexus-billing` (`org_*`); dziedziczenie — `engine.py` | wydzielić |
| `oidc/usluga.py` (`wymagaj_uslugi`, `OdmowaUslugi`) | `require_service`, problem `wymagany-premium` | zastąpić; alias `kod` przez 2 wydania Nexus One |
| `api/files.py` `zajete_miejsce`, `_blokada_przestrzeni` | `usage_counters` + `limit_reservations` | zastąpić |
| `skrzynki/uslugi.py` `powod_odmowy`, `limit_planu` | `nexus-mail` + rezerwacja `mail.mailboxes` | przechodzi do `nexus-mail` (plan `mail`) |
| `chmura_konta.py` warunek `synchronizacja`; `api/modules/cloud.py` w. 62 `wymagaj_uslugi` | `nexus-cloud` | wygasić (Cloud w Free) |
| `api/auth.py` `POST /api/auth/gosc`, `GOSC_*`; `usuwanie_konta.py` `_wygasle_konta_probne` | `nexus-identity` `trial-accounts` do decyzji „usunięcie kont próbnych bez rejestracji (`/wyprobuj`)” | wygasić po decyzji |
| `GET /api/nexus-one/uprawnienia` | `GET /api/billing/v1/entitlements/me` | adapter do wydania Nexus One |
| Nexus Mail `config.ts` (`NEW_ACCOUNT_*`, limit 3 skrzynek, 15 GB) | wartości z migawki; wzorzec konta młodego zostaje dla `mail.send_per_day` | zastąpić liczby |
| — | trasy uprawnień, rezerwacje, liczniki, zdarzenie, biblioteki, testy kontraktowe, przypadki „Free bez AI”, banery | zbudować od nowa |

---

## 19. Kroki wdrożenia

Kroki = część „Model uprawnień Free/Premium” w plan wykonawczy `billing` (poza repozytorium) (identyfikatory kroków `platnosci.U01`–`U16` w kolumnie definicji tabeli poniżej; tam nakład, tu bez podwójnego liczenia). Kontrola jakości `nexus-billing`: pytest na PostgreSQL 18, Python 3.12.14, ruff, mypy `--strict`, vitest, gitleaks, osv-scanner.

| Krok | Zakres | Zależność | Kryterium ukończenia (maszynowe) | Osd |
|---|---|---|---|---|
| `platnosci.U01` | `features.yaml`, `tiers.yaml`, schemat, reguła zgodności, wczytanie do `plans` | kroki „Szkielet `nexus-billing`”, „Katalog” | `pytest tests/entitlements/test_catalog.py`; `check-jsonschema`; `cennik.json` bez `limits`; `dist/catalog/cennik.json` = `tiers.yaml` | 2 |
| `platnosci.U02` | modele tabel z rozdziału „Model danych (PostgreSQL 18, baza `nexus_billing`, jeden łańcuch Alembic)” do jednego łańcucha Alembic | kroki „Szkielet `nexus-billing`”, „Model danych” | `alembic check` bez różnic; test `information_schema`: brak tabel wycofanych | 1 |
| `platnosci.U03a` | silnik migawki: stany bez organizacji, reguła `nexus_active`, nadpisania, wersje | kroki „Model danych”, „Subskrypcje” | `test_engine_states.py` ≥ 24 przypadki; niezmiennik `premium ⇒ active` w każdym | 3 |
| `platnosci.U03b` | silnik: organizacje, miejsca, pierwszeństwo źródeł | kroki „Silnik migawki dla stanów konta i subskrypcji”, „Organizacje Business” | `test_engine_orgs.py` ≥ 10 przypadków | 1 |
| `platnosci.U04` | API z rozdziału „API uprawnień”, `callers.py`, OpenAPI | kroki „Silnik migawki dla stanów konta i subskrypcji”, „Silnik migawki dla organizacji Business”; krok „Rejestr klientów i serwerów zasobów w bazie” planu `tozsamosc` | `schemathesis run contract/openapi.yaml`; 401/402/403/404/422/429 dla każdej trasy; każdy `type` w `problemy.json` | 4 |
| `platnosci.U05` | rezerwacje limitów, liczniki, wygaszanie, progi 80/100% | krok „API 2.6 + fragment `openapi/openapi.json`; `entitlements/callers.py`” | 50 równoległych rezerwacji `storage.bytes` nie przekracza limitu; idempotencja; pomiar starszy — 409; limit dobowy z `Retry-After` | 3 |
| `platnosci.U06` | `billing.entitlements.changed`, `billing.usage.threshold_reached`, konsumpcja zdarzeń wejściowych | krok „Zdarzenia, integracja z `entitlements` i usuwanie konta”; rozstrzygnięcie „Wspólne dane i synchronizacja” | walidacja schematem; jedno zdarzenie na zmianę stanu konta z rosnącą `version`; `identity.account.deleted` — `disabled` i brak `usage_counters` | 1,5 |
| `platnosci.U07` | `nexus-entitlements` (Python) | kroki od „API 2.6 + fragment `openapi/openapi.json`; `entitlements/callers.py`” do „Treść i wyzwalacze `billing.entitlements.changed`” | pokrycie ≥ 90%; testy awarii; pakiet w rejestrze 4874 | 3 |
| `platnosci.U08` | `@nexus/entitlements` (TS) | kroki od „API 2.6 + fragment `openapi/openapi.json`; `entitlements/callers.py`” do „Treść i wyzwalacze `billing.entitlements.changed`” | `vitest` na wspólnych przypadkach = wynik Pythona; `tsc --noEmit`; pakiet w 4873 | 3 |
| `platnosci.U09` | `allowed_scopes` + `contract/entitlements/cases/claims.json` | krok „Biblioteka `nexus-entitlements`”; wpięcie w krok „Oświadczenia planu” planu `tozsamosc` | `free` + `nexus.agent` — brak; `plan_active` z planem z AI — 9 zakresów; `standard` — brak zakresów Premium; `trial_account` bez `nexus.one*`, `nexus.mail*`; `*.internal` nigdy w tokenie | 1 |
| `platnosci.U10` | migracja oświadczeń: etap A (`nexus_tier`, `nexus_org`, `nexus_ent_v`, stare znaczenia) — wydanie Nexus One — etap B (`free`/`premium`, nowe `nexus_active`) | krok „Oświadczenia planu” planu `tozsamosc`; plan `one`; decyzja „Nexus One w Free” | E2E `nexus-one-browser/test/e2e/nexus-oidc.mjs` na etapie A i B; konto Free na etapie B: przeglądarka i Sync działają, panel agenta pusty, 0 żądań do warstwy 3 | 2 |
| `platnosci.U11` | typy problemów i `bannerPropsFromProblem` | plan `design` (krok „Kontrakt banerów z `docs/architecture/design.md`” dotyczy tej pozycji) | migawki renderu dla każdego `reason`; brak zależności od `@nexus/agent*` | 1 |
| `platnosci.U12` | generator testów kontraktowych i zadanie CI `entitlements-contract` dla 25 repozytoriów | kroki „Biblioteka `nexus-entitlements`”, „Biblioteka `@nexus/entitlements`”; kroki „Wspólna kontrola jakości” i „Szkielet repozytorium” planu `platforma` | w każdym repozytorium: `free` — Premium 402, Free 200; `trial_account` — One i Mail 403; plan z AI — 200; `standard` — Premium 402; limit — 429 | 4 |
| `platnosci.U13` | przypadki `free-no-ai-e2e`, walidacja `extensions/premium.json` | krok „Testy kontraktowe uprawnień dla każdej aplikacji”; krok „Wspólna kontrola jakości” planu `platforma`; plan `design` | zadanie zielone na przedsionku ekosystemu; celowy punkt z kodem Premium w gałęzi testowej czerwieni zadanie | 1 |
| `platnosci.U14` | rezerwacja `home.devices` w `nexus-identity` | kroki „Oświadczenia planu”, „Kontrakty SSO po stronie identity” planu `tozsamosc`; krok „Biblioteka `nexus-entitlements`” | szóste urządzenie Free — 429 `limit_name=home.devices`; ta sama instalacja nie zużywa limitu; cofnięcie zwalnia | 1 |
| `platnosci.U15` | adapter w Nexus AI na czas migracji | kroki „Biblioteka `nexus-entitlements`”, „Migracja oświadczeń bez zrywania Nexus One. Etap A” | dotychczasowe `backend/tests` przechodzą (zmiana tylko formatu 402/429) | 3 |
| `platnosci.U16` | wydanie: przedsionek `billing.przedsionek.danaco-nexus.pl` — produkcja wewnętrzna razem z częścią P; migawki istniejących kont (`lookups`, `reason=migration`, skrypt w `nexus-platform/migracje`) | krok „Wydanie” (część „Płatności, kredyty i rozliczenia”); plan `migracja` | dym przedsionka: `/me` dla każdego stanu z danych próbnych; wiersze `subject_entitlements` = liczba aktywnych kont | 1 |
| | **Razem (liczone w `platnosci`)** | | | **35,5** |

Kolejność: „Katalog cech `entitlements/catalog/features.yaml` + schemat JSON; liczby limitów w `entitlements/catalog/tiers.yaml`” — „Modele SQLAlchemy tabel uprawnień” — „Silnik migawki dla stanów konta i subskrypcji” — „API 2.6 + fragment `openapi/openapi.json`; `entitlements/callers.py`” — („Silnik migawki dla organizacji Business” po kroku „Organizacje Business”) — „Rezerwacje limitów i liczniki” — „Treść i wyzwalacze `billing.entitlements.changed`” — „Biblioteka `nexus-entitlements`” ∥ „Biblioteka `@nexus/entitlements`” — „Reguła zakresów i przypadki oświadczeń dla `nexus-identity`” — „Kontrakt banerów z `docs/architecture/design.md`” — „Testy kontraktowe uprawnień dla każdej aplikacji” — „Przypadki „Free bez AI” dla scenariusza E2E przedsionka ekosystemu” — „Rezerwacja `home.devices` w `nexus-identity`” — „Adapter w Nexus AI na czas migracji” — „Migracja oświadczeń bez zrywania Nexus One. Etap A” (etap A wcześnie, etap B po wydaniu Nexus One i decyzji „Nexus One w Free”) — „Wydanie”. Kamień plan wykonawczy `overview` (poza repozytorium) M3 „Płatności i uprawnienia”: zadanie CI `entitlements-contract` zielone w każdym repozytorium; limity Free i 402/429 w warstwie 3 działają na przedsionku ekosystemu `test`.

Wydanie: artefakt `nexus-billing` `<RRRRMMDD>-<GGMMSS>-<commit>` przez kontrolę jakości i przedsionek składnika (baza `nexus_billing_przedsionek`, porty 9235/9236) do produkcji wewnętrznej (`rejestr/skladniki/billing/kanaly/wewnetrzna`); biblioteki w rejestrze pakietów, przypinane w `components.lock.json` (zamek ekosystemu).

---

## 20. Ryzyka, rozbieżności do ujednolicenia, decyzje właściciela

### 20.1 Ryzyka

| Ryzyko | Skutek | Środek |
|---|---|---|
| Nexus One wydawany rzadziej niż usługi | stare przeglądarki czytają stare znaczenie `nexus_active` i stary 402 | etapy A/B (krok „Migracja oświadczeń bez zrywania Nexus One. Etap A”), alias `kod` w 402 przez 2 wydania, aliasy zakresów ≥ 180 dni |
| Skrzynka Free a spam domeny `nexus.mail.pl` | blokada domeny dotyka wszystkich | skrzynka tylko przy `nexus_active=true`, limit wysyłki konta młodego |
| Szyna zdarzeń (rozstrzygnięcie „Wspólne dane i synchronizacja”) niegotowa | zmiana planu widoczna po ≤ 15 min | TTL i `nexus_ent_v`; zdarzenie przyspiesza, nie warunkuje poprawności |
| Awaria `nexus-billing` | brak nowych rezerwacji | Free działa z tokenu; rezerwacje 503; identity używa migawki ≤ 24 h |
| Brak decyzji o kodach i wartościach planów / rozstrzygnięcia „Cennik i lejek” | `tiers.yaml` z obecnymi kodami | model nie zależy od liczby planów; zmiana = dane |
| Free bez miejsca na pliki (decyzja właściciela 04.10.2026) | konto Free nie zapisze plików w Cloud i Photos | baner z propozycją planu Personal Standard; poczta i bilety z osobnymi limitami |
| krok „Organizacje Business” później niż „Silnik migawki dla stanów konta i subskrypcji” | migawki członków niegotowe | podział na kroki „Silnik migawki dla stanów konta i subskrypcji” i „Silnik migawki dla organizacji Business”; identity startuje po pierwszym z nich |
| Zewnętrzne | brak (Stripe obsługuje część „Płatności, kredyty i rozliczenia”) | — |

### 20.2 Stan ujednolicenia plików składników

Ustalenia naniesione w `docs/architecture/billing.md`, plan wykonawczy `billing` (poza repozytorium), `docs/architecture/overview.md`, `docs/architecture/mail.md` i `docs/architecture/ecosystem-structure.md` (2026-10-04):

| Sprawa | Wersja obowiązująca |
|---|---|
| odmowa dla konta zablokowanego lub usuwanego | `401 konto-nieaktywne` (`reason` ∈ {`deleted`, `disabled`, `pending_deletion`}); `401 wymagane-logowanie` wyłącznie dla braku sesji, nieważnego tokenu i świeżego uwierzytelnienia (`docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”) |
| wystawienie `GET /api/billing/v1/entitlements/{sub}` | tylko port wewnętrzny 9231, poza Caddy |
| pamięć migawki w aplikacji | 60 s, unieważnianie zdarzeniem `billing.entitlements.changed`, do 15 min ponad termin tylko przy niedostępności `nexus-billing` |
| zadania naraz | `credit_reservations` (część „Płatności, kredyty i rozliczenia”), jedna rezerwacja na przebieg |
| adres oferty | `<adres Nexus Home>/premium?from=<id>`; parametr `z` tylko z witryny |
| rodzaje zdarzeń lejka | `viewed` / `activated` (rozstrzygnięcie wiążące „Punkty Premium w aplikacjach Free”) |
| komponent slotu i kontekst powłoki | `ExtensionSlot` / `nx-extension-slot`; `GET /api/home/v1/shell/context` (rozstrzygnięcie wiążące „Prefiks tras”) |
| `cloud.versions` w Free | decyzja właściciela o wersjach plików Cloud w Free (plan główny, decyzja decyzja 14 — brak źródła definicji) |
| przechowanie danych Premium po utracie planu | 90 dni (plan główny, decyzja decyzja 24 — brak źródła definicji) |
| oświadczenia skrzynki | `nexus_mail_account` w każdym tokenie `aud` = `nexus-mail`, `nexus_mailbox` opcjonalne (`docs/adr/0001-single-sign-on-and-identity.md`, decyzja „Oświadczenie konta pocztowego: `nexus_mail_account`”) |
| tabela wychodząca | `event_outbox` (rozstrzygnięcie wiążące „Tabela wychodząca”) |

### 20.3 Decyzje właściciela

| Nr | Sprawa | Rekomendacja | Blokuje | Decyzja planu głównego |
|---|---|---|---|---|
| Sprawa 1 | usunięcie kont próbnych bez rejestracji (`/wyprobuj`) | tak; `/wyprobuj` — rejestracja Free (okresu próbnego planów nie ma) | wygaszenie `trial-accounts` | Decyzja 10, decyzja 13 |
| Sprawa 9 | Nexus One w Free (zmiana decyzji z 30.09 w `oidc/roszczenia.py`) | wpuścić potwierdzone konta Free; konto próbne bez Nexus One | krok „Migracja oświadczeń bez zrywania Nexus One. Etap A” (etap B) | decyzja 10 z rozdziału „Decyzje projektowe” |
| Sprawa 09 | poczta w Free | **rozstrzygnięte 04.10.2026:** osobny limit 50 MB z załącznikami; w planach płatnych poczta w miejscu planu | krok „Katalog cech `entitlements/catalog/features.yaml` + schemat JSON; liczby limitów w `entitlements/catalog/tiers.yaml`” | Decyzja 14 |
| Sprawa 10 | wersje plików Cloud w Free | do decyzji (warianty: nie / tak) | krok „Katalog cech `entitlements/catalog/features.yaml` + schemat JSON; liczby limitów w `entitlements/catalog/tiers.yaml`” | Decyzja 14 |
| Sprawa 3 | urządzenia Free / Premium | 5 / 10 | kroki „Katalog cech…” i „Rezerwacja `home.devices` w `nexus-identity`” | Decyzja 14 |
| Sprawa 4 | wysyłka poczty Free; domeny własne w Premium | 100/dobę (konto < 14 dni: 20); domeny własne w Premium | krok „Katalog cech…” | Decyzja 14 |
| Sprawa 5 | synchronizacja chmury z komputerem w Free | tak | plan `cloud` | Decyzja 14 |
| Sprawa 6, sprawa 16 | limity Calendar, Contacts, Password (współdzielenie), Chat, Wallet, Search | wartości z tabeli „Nexus Home i aplikacje Free” | krok „Katalog cech…” | Decyzja 14 |
| Sprawa 7 | limity Memory, Workspace, Studio, Video, Audio | ustalić w rozstrzygnięciu „Cennik i lejek” razem z kredytami | krok „Katalog cech…” (Premium) | decyzja 13 (brak źródła definicji decyzji planu głównego) |
| Sprawa 8 | organizacja `business` bez Premium | tak, jako ścieżka sprzedaży do firm | krok „Silnik migawki dla organizacji Business” | decyzja 41 (brak źródła definicji decyzji planu głównego) |
| Sprawa 22 | kody i wartości planów | **rozstrzygnięte 04.10.2026:** `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” | `tiers.yaml` | decyzja 13 (brak źródła definicji decyzji planu głównego) |
| 12 | poddomeny czy ścieżki (adres Nexus Home w `upgrade_url`) | poddomeny | budowa `upgrade_url`, `redirect_uris` | decyzja 2 (brak źródła definicji decyzji planu głównego) |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

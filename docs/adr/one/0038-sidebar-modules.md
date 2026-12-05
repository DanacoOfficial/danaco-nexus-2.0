<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0038-sidebar-modules.md -->
<!-- Responsibility:   Documents 0038-sidebar-modules.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0038: Moduły panelu bocznego — historia, chmura, notatki, kolekcje

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Wymaganie PRD „Sidebar z modułami” wymaga panelu bocznego z modułami: asystent, zakładki, historia, kolekcje, notatki, chmura. Wymaga też
zmiany szerokości, przypinania i skrótów. W Chromium 154:

- panele zakładek (`chrome://bookmarks-side-panel.top-chrome`) i listy czytelniczej
  (`chrome://read-later.top-chrome`) są wpisami `SidePanelEntry` z akcjami paska narzędzi;
- panel historii (`chrome://history-side-panel.top-chrome`) działa tylko z funkcją Journeys
  (`HistorySidePanelUIConfig::IsWebUIEnabled`), która grupuje historię modelami pobieranymi z usług Google
  (optimization guide) — wbrew ADR-0010;
- zmianę szerokości daje `SidePanelResizeArea`, a przypinanie akcji na pasku narzędzi —
  `SidePanelToolbarPinningController`;
- panel asystenta działa według ADR-0028;
- strony WebUI z Mojo nie mają dostępu do sieci (ADR-0026).

Nexus Cloud udostępnia foldery, pliki z wersjami, kosz, udostępnianie, skan antywirusowy i szyfrowanie
(ADR-0024). Wysyłka `POST /v1/uploads` z `targetNodeId` zapisuje nową wersję istniejącego pliku.

## Decyzja

- Zakładki i lista czytelnicza pozostają panelami Chromium. Nakładka ich nie kopiuje, a działanie w budowie
  Nexus sprawdza test `test/e2e/native-side-panels.mjs`. Zmiana szerokości i przypinanie działają
  mechanizmami Chromium dla wszystkich paneli, także Nexus.
- Historia jest sekcją panelu Nexus: ostatnie wizyty i wyszukiwanie z lokalnej usługi historii
  (`history::HistoryService::QueryHistory`), bez sieci i bez Journeys.
- Historia, chmura, notatki i kolekcje to jeden panel Nexus: `chrome://nexus-sidebar.top-chrome` (Lit + Mojo)
  z czterema sekcjami. Panel ma jeden nowy wpis `SidePanelEntryId`, jedną akcję paska narzędzi i jedną nazwę WebUI.
  Łatka dotyka tych samych miejsc co panel asystenta: rejestracji wpisu, akcji, listy nazw WebUI i zasobów.
- Dane modułów przechowuje Nexus Cloud, bez nowych tabel i API:
  - notatki to pliki Markdown (`text/markdown`) w folderze `Nexus/Notatki`; zapis tworzy nową wersję pliku
    (`targetNodeId`), więc historia zmian i przywracanie działają jak dla innych plików;
  - kolekcje to dokumenty JSON (`application/json`, `{"title", "items": [{"url", "title", "addedAt"}]}`) w
    folderze `Nexus/Kolekcje`; „Dodaj bieżącą kartę” dopisuje pozycję i zapisuje nową wersję;
  - sekcja „Chmura” przegląda foldery i pliki konta. Pobranie pliku wykonuje menedżer pobierania przeglądarki
    z nagłówkiem `Authorization`, więc token nie trafia do strony.
- Token z zakresem `cloud` pobiera proces przeglądarki przez nowego konsumenta
  `OAuthConsumerId::kNexusCloud`. Adres usługi daje argument GN `nexus_cloud_url`, a w testach przełącznik
  `--nexus-cloud-url`.
- Skróty klawiszowe: `Alt+Shift+K` przełącza panel asystenta, `Alt+Shift+S` panel Nexus (komendy
  `IDC_NEXUS_TOGGLE_ASSISTANT_PANEL` i `IDC_NEXUS_TOGGLE_SIDEBAR`). W `chrome/browser/ui/accelerator_table.cc`
  Chromium 154 kombinacje Alt+Shift zajmują litery A, B, C, I, N, P, R, T, W, X i Z, więc K i S są wolne.
  Skróty sprawdza test `sidebar-shortcuts.mjs`. Przeglądarka działa w nim z oknem na serwerze Xvfb, a klawisze
  wysyła xdotool, bo zdarzenia klawiatury z DevTools nie docierają do tabeli skrótów przeglądarki. Otwarcie,
  przełączenie i zamknięcie panelu test odczytuje z histogramów `SidePanel.*`. Stan widoczności dokumentu i cel
  DevTools nie nadają się do tego, bo zawartość WebUI panelu zostaje w pamięci podręcznej po zamknięciu.
- Pełne strony `nexus://cloud` i `nexus://collections` (alias ADR-0029 dla `chrome://cloud` i
  `chrome://collections`) używają tego samego kontrolera WebUI co panel. Kontroler rejestruje źródło danych
  pod hostem adresu, a interfejs otwiera sekcję wynikającą z hosta.

## Konsekwencje

- Notatki i kolekcje korzystają z wersjonowania, kosza, udostępniania, skanu ClamAV i szyfrowania Cloud.
  Przegląd bezpieczeństwa (faza przeglądu bezpieczeństwa) obejmuje je bez dodatkowego zakresu.
- Zapis notatki albo kolekcji kończy się dopiero po skanie ClamAV (Cloud skanuje przy zakończeniu wysyłki,
  fail-closed). Gdy skaner jest niedostępny, zapis się nie udaje (`scan_unavailable`), a panel pokazuje błąd i
  zachowuje treść w formularzu.
- Zmiana tytułu istniejącej notatki zapisuje nową wersję pliku i zmienia jego nazwę (`PATCH /v1/nodes/:id`).
- Użytkownik widzi pliki notatek i kolekcji w zwykłym widoku chmury (na przykład w portalu). Nazwy folderów są stałe
  i opisane w przewodniku użytkownika.
- Test E2E panelu Nexus uruchamia Account i Cloud (PostgreSQL, MinIO z KMS, ClamAV) jak testy usługi Cloud.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

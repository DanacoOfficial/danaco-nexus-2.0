<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0028-assistant-side-panel.md -->
<!-- Responsibility:   Documents 0028-assistant-side-panel.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0028: Panel boczny asystenta w Nexus One

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

PRD wymaga panelu bocznego z asystentem (wymagania PRD „Sidebar z modułami”, „Czat ze streamingiem” i „Podsumowanie strony, analiza PDF i dokumentów, tłumaczenie”). W Chromium 154:

- panele boczne to wpisy `SidePanelEntry` rejestrowane w `SidePanelHelper::PopulateGlobalEntries`, z akcją
  paska narzędzi w `BrowserActions`;
- identyfikator `SidePanelEntryId::kAssistant` i akcja `kActionSidePanelShowAssistant` istnieją, ale nie są
  używane na desktopie;
- tokeny dostępu do usług wydaje `IdentityManager` dla zarejestrowanych konsumentów (`OAuthConsumerId`,
  `oauth_consumer_registry.cc`) z określonymi zakresami;
- strony WebUI z Mojo nie mają dostępu do sieci (ADR-0026).

## Decyzja

- Strona `chrome://nexus-assistant.top-chrome` (Lit + Mojo, `TopChromeWebUIController`) w widoku
  `SidePanelWebUIViewT`. Wpis `kAssistant` i akcja `kActionSidePanelShowAssistant` (ikona `chat_spark`, możliwa do
  przypięcia) są zasilane kodem `nexus/`. Łatka dopisuje tylko wywołania i źródła do celu
  `//chrome/browser/ui/views/side_panel`, więc nie powstaje zależność cykliczna.
- Nowy konsument `OAuthConsumerId::kNexusAssistant` z zakresem `assistant` (mapowanym w Nexus Account). Token
  pobiera proces przeglądarki (`PrimaryAccountAccessTokenFetcher`) i nigdy nie przekazuje go stronie.
- Rozmowy, dostawcy i limity pochodzą z API `nexus-copilot`. Odpowiedź SSE czyta proces przeglądarki
  (`SimpleURLLoader::DownloadAsStream`) i przekazuje stronie zdarzenia `OnStreamStart/Delta/Done/Error`.
  Przerwanie przez użytkownika zamyka połączenie, a usługa zapisuje odpowiedź częściową jako `cancelled`.
- „Podsumuj stronę” i „Przetłumacz stronę” pobierają tekst bieżącej karty (`content_extraction::GetInnerText`)
  wyłącznie po kliknięciu (wymaganie PRD „Podsumowanie strony, analiza PDF i dokumentów, tłumaczenie”: treść strony tylko na jawne żądanie). Tekst trafia do usługi w polu `context` jako materiał źródłowy.
- Adres usługi: argument GN `nexus_assistant_url`, a w testach przełącznik `--nexus-assistant-url`.
- Napisy interfejsu (nazwa asystenta, tytuł, podpowiedź, wpisy menedżera zadań) pochodzą z własnego zasobu GRIT
  `nexus/app/nexus_strings.grd` z tłumaczeniem polskim (ADR-0009).

## Konsekwencje

- Tryb lokalny Ollama (wymaganie PRD „Tryb lokalny (Ollama) bez wysyłania danych poza urządzenie”) jest osobną ścieżką w etapie stron `nexus://`. Wymaga połączenia
  z `localhost` z procesu przeglądarki i ustawienia w panelu.
- Nazwa WebUI `NexusAssistant` jest dopisana do wariantów `WebUIName` w
  `tools/metrics/histograms/metadata/page/histograms.xml`. Z tej listy generowany jest `webui_name_variants.h`,
  a `WebUIContentsWrapperT` sprawdza nazwę asercją podczas kompilacji.
- Łatki dotykają `side_panel_helper.cc`, `browser_actions.cc`, rejestru konsumentów OAuth i list zasobów. Przy
  aktualizacji Chromium to miejsca do sprawdzenia w pierwszej kolejności.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

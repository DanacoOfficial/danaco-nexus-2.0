<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/research/multiprocess-architecture.md -->
<!-- Responsibility:   Documents multiprocess-architecture.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura wieloprocesowa

## Procesy

| Proces | Rola | Uprawnienia | Punkty wejścia w drzewie |
|---|---|---|---|
| Browser | UI (Views), stan kart, profile, sieć przez usługę, zarządzanie procesami potomnymi | pełne uprawnienia użytkownika | `chrome/app/chrome_main.cc`, `content/browser/browser_main_loop.cc` |
| Renderer | Blink + V8, jeden lub więcej na „site” (Site Isolation) | sandbox o najwyższej restrykcji | `content/renderer/renderer_main.cc`, `content/browser/renderer_host/render_process_host_impl.cc` |
| GPU | rasteryzacja, kompozycja Viz, dekodowanie wideo sprzętowe | sandbox GPU | `content/gpu/gpu_main.cc`, `content/browser/gpu/gpu_process_host.cc` |
| Network Service | cały ruch HTTP(S), cookies, cache HTTP | sandbox sieciowy (Windows, Linux) | `services/network/network_service.cc` |
| Utility | usługi izolowane: audio, storage, dekodowanie danych, rozpakowywanie CRX | sandbox według typu usługi | `content/utility/utility_main.cc` |
| Plugin/PPAPI | usunięte w aktualnych wersjach | — | — |

## Komunikacja: Mojo

- Interfejsy `.mojom` — generowane wiązania C++/TS/Java. Połączenia przez `mojo::Remote`/`mojo::Receiver`.
- Przeglądarka rejestruje, które interfejsy może otworzyć dany proces (`BinderMap`):
  `content/browser/browser_interface_binders.cc`, dla `chrome/` — `chrome/browser/chrome_browser_interface_binders.cc`.
- WebUI: `MojoWebUIController` i `WebUIConfig` (`chrome/browser/ui/webui/chrome_web_ui_configs.cc`) —
  strona wewnętrzna dostaje wyłącznie interfejsy zarejestrowane dla jej kontrolera.

## Punkty rozszerzenia dla Nexus

| Potrzeba Nexus | Mechanizm | Plik |
|---|---|---|
| Własne zachowanie przeglądarki (URL-e, uprawnienia, polityki) | `ContentBrowserClient` — `ChromeContentBrowserClient`; Nexus nie tworzy podklasy, dopina się w miejscach delegowanych | `content/public/browser/content_browser_client.h`, `chrome/browser/chrome_content_browser_client.cc` |
| Strony `nexus://` | rejestracja `WebUIConfig` | `chrome/browser/ui/webui/chrome_web_ui_configs.cc` |
| Interfejsy Mojo stron Nexus (asystent, chmura) | binder dla ramki WebUI | `chrome/browser/chrome_browser_interface_binders.cc` |

## Wnioski

- Kod Nexus w procesie przeglądarki: `src/nexus/browser/`; w rendererze — tylko przez WebUI (TS), bez nowego kodu C++ w procesie renderera
  (mniejsza powierzchnia ataku, brak zmian w sandboxie).
- Ekstrakcja treści strony dla asystenta: przez istniejący mechanizm `content::RenderFrameHost` + skrypt izolowany
  (`ExecuteJavaScriptInIsolatedWorld`) wywoływany z procesu przeglądarki na jawne żądanie użytkownika.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

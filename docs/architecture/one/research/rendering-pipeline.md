<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/research/rendering-pipeline.md -->
<!-- Responsibility:   Documents rendering-pipeline.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Pipeline renderowania: Blink → cc → Viz

| Etap | Co się dzieje | Ścieżki |
|---|---|---|
| Parsowanie, DOM, styl | HTML/CSS → DOM, obliczanie stylu | `third_party/blink/renderer/core/dom/`, `third_party/blink/renderer/core/css/` |
| Layout (LayoutNG) | geometria fragmentów | `third_party/blink/renderer/core/layout/layout_view.cc` |
| Paint | lista operacji rysowania (`PaintArtifact`) | `third_party/blink/renderer/core/paint/paint_layer_painter.cc` |
| Kompozycja w Blink | podział na warstwy, drzewa właściwości | `third_party/blink/renderer/platform/graphics/compositing/paint_artifact_compositor.cc` |
| cc (wątek kompozytora) | commit drzewa warstw, kafelkowanie, rasteryzacja (GPU raster w procesie GPU), animacje na wątku kompozytora | `cc/trees/layer_tree_host.cc`, `cc/trees/layer_tree_host_impl.cc` |
| Viz | agregacja `CompositorFrame` z wielu klientów (strony, UI przeglądarki), wyświetlenie | `components/viz/service/frame_sinks/frame_sink_manager_impl.cc`, `components/viz/service/display/display.cc` |

## Znaczenie dla Nexus

- Animacje interfejsu wyłącznie na `transform` i `opacity` (motion system) — te właściwości cc animuje na wątku
  kompozytora bez ponownego layoutu i paint w wątku głównym; to jest źródłem wymogu z design systemu.
- Rama Views rysuje przez `ui/compositor` do tego samego Viz — sidebar i pasek kart nie potrzebują osobnego procesu.
- Brak zmian w Blink/cc/Viz w nakładce: każda zmiana tu kosztowałaby rebase przy każdej wersji i ryzyko regresji wydajności.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->

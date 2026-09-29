// Testy używają act() z React — deklaracja środowiska testowego wyłącza ostrzeżenia i włącza synchroniczne opróżnianie.
(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

import tokensCss from '@nexus/tokens/css/tokens.css?inline';
import { allComponentCss } from '@nexus/styles';

for (const [id, css] of [
  ['nexus-tokens', tokensCss],
  ['nexus-components', allComponentCss],
] as const) {
  if (!document.getElementById(id)) {
    const style = document.createElement('style');
    style.id = id;
    style.textContent = css;
    document.head.append(style);
  }
}

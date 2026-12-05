// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/newtab/newtab_customize.css.ts
// Responsibility:   Implements newtab_customize.css.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — style panelu „Dostosuj” strony nowej karty (ADR-0047); ciąg dalszy arkusza z newtab_app.css.ts,
// ładowany po nim.

import {css} from '//resources/lit/v3_0/lit.rollup.js';

export function getCustomizeCss() {
  return css`
    .customize {
      position: fixed;
      right: 24px;
      bottom: 20px;
    }
    .customize > button {
      display: flex;
      align-items: center;
      gap: 6px;
      padding: 6px 12px;
      border-radius: 999px;
      border: 1px solid var(--border);
      font: inherit;
      font-size: 12px;
      color: var(--muted);
      background: var(--surface);
      cursor: pointer;
    }
    .customize fieldset {
      position: absolute;
      right: 0;
      bottom: 40px;
      min-width: 200px;
      margin: 0;
      padding: 12px 14px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--surface);
      box-shadow: 0 8px 24px 0 #16151f24;
      display: grid;
      gap: 8px;
    }
    .customize legend {
      float: left;
      padding: 0 0 4px;
      font-weight: 600;
    }
  `;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/signin/signin_app.css.ts
// Responsibility:   Implements signin_app.css.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — style strony chrome://nexus-signin (kolory Nexus Design System jako zmienne z wartościami domyślnymi).

import {css} from '//resources/lit/v3_0/lit.rollup.js';

export function getCss() {
  return css`
    :host {
      display: grid;
      place-items: center;
      min-height: 100vh;
      font: 15px/1.5 system-ui, sans-serif;
      color: var(--nexus-text, #1b1d23);
      background: var(--nexus-surface, #f5f6fa);
    }
    @media (prefers-color-scheme: dark) {
      :host {
        color: var(--nexus-text, #eceef4);
        background: var(--nexus-surface, #111318);
      }
    }
    form {
      display: grid;
      gap: 12px;
      width: min(380px, 90vw);
      padding: 32px;
      border-radius: 16px;
      background: var(--nexus-card, rgba(127, 127, 127, 0.08));
    }
    h1 {
      margin: 0 0 8px;
      font-size: 22px;
    }
    label {
      display: grid;
      gap: 4px;
      font-weight: 500;
    }
    input {
      font: inherit;
      padding: 10px 12px;
      border: 1px solid rgba(127, 127, 127, 0.4);
      border-radius: 10px;
      background: transparent;
      color: inherit;
    }
    button {
      font: inherit;
      font-weight: 600;
      padding: 10px 12px;
      border: 0;
      border-radius: 10px;
      color: #fff;
      background: var(--nexus-accent, #4f5bd5);
      cursor: pointer;
    }
    button[disabled] {
      opacity: 0.6;
      cursor: progress;
    }
    [role='alert'] {
      color: #c2263b;
    }
    p {
      margin: 0;
    }
  `;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

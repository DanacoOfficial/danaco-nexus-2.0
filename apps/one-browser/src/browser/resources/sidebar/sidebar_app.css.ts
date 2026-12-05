// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/sidebar/sidebar_app.css.ts
// Responsibility:   Implements sidebar_app.css.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — style panelu Nexus według projektu okna (ADR-0047): barwy z @nexus/tokens w motywie jasnym i ciemnym,
// zakładki sekcji jako segmenty, wiersze list z ikoną, przyciski główne w gradiencie Laguna (ADR-0046).

import {css} from '//resources/lit/v3_0/lit.rollup.js';

export function getCss() {
  return css`
    :host {
      --canvas: #f7f7fb;
      --surface: #ffffff;
      --subtle: #eeeef5;
      --border: #dcdbe7;
      --text: #16151f;
      --muted: #4e4c63;
      --faint: #5f5d75;
      --accent-subtle: #eceafe;
      --on-accent-subtle: #3627a6;
      --danger: #c0262d;
      --laguna: linear-gradient(135deg, #16ddab 0%, #12a4c9 40%, #1761ff 75%, #5932ff 100%);
      display: flex;
      flex-direction: column;
      gap: 10px;
      height: 100%;
      box-sizing: border-box;
      padding: 10px 12px 12px;
      font: 13px/1.45 system-ui, sans-serif;
      color: var(--text);
      background: var(--surface);
    }
    @media (prefers-color-scheme: dark) {
      :host {
        --canvas: #121118;
        --surface: #1b1a23;
        --subtle: #2c2b38;
        --border: #34333f;
        --text: #f2f1f8;
        --muted: #b9b7cb;
        --faint: #a3a1b8;
        --accent-subtle: #2a2550;
        --on-accent-subtle: #d6d1ff;
        --danger: #ff8a8f;
      }
    }
    nav {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 4px;
      padding-bottom: 10px;
      border-bottom: 1px solid var(--border);
    }
    section {
      display: flex;
      flex-direction: column;
      gap: 8px;
      min-height: 0;
      flex: 1;
    }
    header, .inline {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    form.note {
      display: grid;
      gap: 8px;
    }
    input, select, textarea {
      flex: 1;
      min-width: 0;
      font: inherit;
      color: inherit;
      background: transparent;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 6px 8px;
      background: var(--canvas);
    }
    textarea {
      resize: vertical;
    }
    /* W kolumnie sekcji pole zachowuje naturalną wysokość; miejsce zajmuje lista. */
    section > input, section > select {
      flex: none;
    }
    section > .list {
      flex: 1;
    }
    button {
      font: inherit;
      border: 0;
      border-radius: 999px;
      padding: 6px 12px;
      color: var(--text);
      background: var(--subtle);
      cursor: pointer;
    }
    button.primary {
      font-weight: 600;
      color: #fff;
      background: var(--laguna);
    }
    button[disabled] {
      opacity: 0.5;
      cursor: default;
    }
    nav button {
      border-radius: 8px;
      padding: 6px 0;
      font-size: 12px;
      font-weight: 500;
      color: var(--muted);
      background: transparent;
    }
    nav button[aria-selected='true'] {
      color: var(--on-accent-subtle);
      background: var(--accent-subtle);
    }
    .list {
      list-style: none;
      margin: 0;
      padding: 0;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 2px;
    }
    .row {
      display: grid;
      grid-template-columns: auto 1fr;
      column-gap: 10px;
      align-items: center;
      width: 100%;
      padding: 8px 10px;
      border-radius: 10px;
      text-align: start;
      background: transparent;
    }
    .row > :not(.glyph) {
      grid-column: 2;
    }
    .row:hover, .row:focus-visible, .row[aria-current='true'] {
      background: var(--subtle);
    }
    .glyph {
      grid-row: span 2;
      width: 32px;
      height: 32px;
      display: grid;
      place-items: center;
      border-radius: 8px;
      color: var(--muted);
      background: var(--subtle);
    }
    .glyph svg {
      width: 18px;
      height: 18px;
      fill: none;
      stroke: currentColor;
      stroke-width: 1.7;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
    .title {
      font-weight: 500;
      overflow-wrap: anywhere;
    }
    .meta {
      font-size: 11px;
      color: var(--faint);
      overflow-wrap: anywhere;
    }
    .path {
      overflow-wrap: anywhere;
    }
    .error {
      color: var(--danger);
      margin: 0;
    }
    .status, .empty {
      margin: 0;
      color: var(--faint);
    }
    h2, h3 {
      margin: 8px 0 0;
      font-size: 11px;
      font-weight: 600;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      color: var(--faint);
    }
    .signin {
      display: grid;
      gap: 12px;
      text-align: center;
      flex: 0;
    }
  `;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

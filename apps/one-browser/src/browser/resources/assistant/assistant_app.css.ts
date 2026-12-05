// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/assistant/assistant_app.css.ts
// Responsibility:   Implements assistant_app.css.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — style panelu asystenta według projektu okna (ADR-0047): barwy z @nexus/tokens w motywie jasnym
// i ciemnym, dymki rozmowy, pole wiadomości z przyciskiem w gradiencie Laguna (ADR-0046).

import {css} from '//resources/lit/v3_0/lit.rollup.js';

export function getCss() {
  return css`
    :host {
      --canvas: #f7f7fb;
      --surface: #ffffff;
      --raised: #ffffff;
      --subtle: #eeeef5;
      --border: #dcdbe7;
      --text: #16151f;
      --muted: #4e4c63;
      --faint: #5f5d75;
      --accent-subtle: #eceafe;
      --on-accent-subtle: #3627a6;
      --danger: #c0262d;
      --shadow: 0 1px 2px 0 #16151f0f;
      --laguna: linear-gradient(135deg, #16ddab 0%, #12a4c9 40%, #1761ff 75%, #5932ff 100%);
      display: flex;
      flex-direction: column;
      gap: 12px;
      height: 100%;
      box-sizing: border-box;
      padding: 12px 12px 12px 14px;
      font: 13px/1.5 system-ui, sans-serif;
      color: var(--text);
      background: var(--surface);
    }
    @media (prefers-color-scheme: dark) {
      :host {
        --canvas: #121118;
        --surface: #1b1a23;
        --raised: #24232e;
        --subtle: #2c2b38;
        --border: #34333f;
        --text: #f2f1f8;
        --muted: #b9b7cb;
        --faint: #a3a1b8;
        --accent-subtle: #2a2550;
        --on-accent-subtle: #d6d1ff;
        --danger: #ff8a8f;
        --shadow: 0 1px 2px 0 #0000004c;
      }
    }
    button {
      font: inherit;
      cursor: pointer;
    }
    button[disabled] {
      opacity: 0.5;
      cursor: default;
    }
    header {
      display: flex;
      align-items: center;
      gap: 6px;
    }
    header select {
      flex: 1;
      min-width: 0;
      padding: 6px 8px;
      border-radius: 10px;
      border: 1px solid var(--border);
      font: inherit;
      color: var(--text);
      background: var(--canvas);
    }
    .icon {
      width: 30px;
      height: 30px;
      flex: none;
      display: grid;
      place-items: center;
      border: 0;
      border-radius: 50%;
      font-size: 18px;
      line-height: 1;
      color: var(--muted);
      background: transparent;
    }
    .icon:hover,
    .icon:focus-visible {
      background: var(--subtle);
    }
    .messages {
      flex: 1;
      overflow-y: auto;
      list-style: none;
      margin: 0;
      padding: 4px 0;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }
    .messages li {
      white-space: pre-wrap;
      line-height: 1.55;
    }
    .messages .user {
      align-self: flex-end;
      max-width: 85%;
      padding: 9px 12px;
      border-radius: 14px 14px 4px 14px;
      color: var(--on-accent-subtle);
      background: var(--accent-subtle);
    }
    .error {
      margin: 0;
      color: var(--danger);
    }
    .composer {
      display: grid;
      gap: 10px;
      padding: 10px 12px;
      border-radius: 16px;
      border: 1px solid var(--border);
      background: var(--raised);
      box-shadow: var(--shadow);
    }
    .composer:focus-within {
      border-color: #12a4c9;
    }
    textarea {
      width: 100%;
      box-sizing: border-box;
      min-height: 44px;
      resize: none;
      border: 0;
      outline: none;
      padding: 0;
      font: inherit;
      color: var(--text);
      background: transparent;
    }
    textarea::placeholder {
      color: var(--faint);
    }
    .composer-row {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .pill {
      padding: 3px 9px;
      border-radius: 999px;
      border: 0;
      font-size: 11px;
      color: var(--muted);
      background: var(--subtle);
    }
    .send {
      width: 30px;
      height: 30px;
      margin-inline-start: auto;
      display: grid;
      place-items: center;
      border: 0;
      border-radius: 50%;
      color: #fff;
      background: var(--laguna);
    }
    .send svg {
      width: 15px;
      height: 15px;
      fill: none;
      stroke: currentColor;
      stroke-width: 2;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
    .send.stop {
      background: var(--muted);
    }
    .signin {
      margin: auto 2px;
      padding: 20px 18px;
      border-radius: 16px;
      border: 1px solid var(--border);
      background: var(--raised);
      box-shadow: 0 2px 8px 0 #16151f1a;
      display: grid;
      gap: 10px;
      justify-items: center;
      text-align: center;
    }
    .signin img {
      width: 52px;
      height: 52px;
    }
    .signin h1 {
      margin: 0;
      font-size: 16px;
    }
    .signin p {
      margin: 0;
      color: var(--muted);
    }
    .cta {
      padding: 10px 18px;
      border: 0;
      border-radius: 999px;
      font-weight: 600;
      color: #fff;
      background: var(--laguna);
    }
    .status {
      margin: auto;
      color: var(--muted);
    }
    .mode {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 11px;
      color: var(--faint);
    }
  `;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

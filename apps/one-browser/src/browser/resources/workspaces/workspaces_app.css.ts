// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/workspaces/workspaces_app.css.ts
// Responsibility:   Implements workspaces_app.css.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — style strony Workspaces (kolory Nexus Design System jako zmienne z wartościami domyślnymi).

import {css} from '//resources/lit/v3_0/lit.rollup.js';

export function getCss() {
  return css`
    :host {
      display: block;
      min-height: 100vh;
      font: 14px/1.5 system-ui, sans-serif;
      color: var(--nexus-text, #1b1d23);
      background: var(--nexus-surface, #f6f7fb);
    }
    @media (prefers-color-scheme: dark) {
      :host {
        color: var(--nexus-text, #eceef4);
        background: var(--nexus-surface, #16181d);
      }
    }
    main {
      max-width: 880px;
      margin: 0 auto;
      padding: 32px 24px;
    }
    h1 {
      margin: 0 0 4px;
      font-size: 28px;
    }
    .intro, .empty, .meta {
      opacity: 0.75;
    }
    form {
      display: flex;
      gap: 8px;
      margin: 20px 0;
    }
    input {
      flex: 1;
      font: inherit;
      color: inherit;
      background: transparent;
      border: 1px solid rgba(127, 127, 127, 0.4);
      border-radius: 8px;
      padding: 8px 10px;
    }
    button {
      font: inherit;
      font-weight: 600;
      border: 0;
      border-radius: 8px;
      padding: 8px 14px;
      color: #fff;
      background: var(--nexus-accent, #4f5bd5);
      cursor: pointer;
    }
    button.secondary {
      color: inherit;
      background: rgba(127, 127, 127, 0.16);
    }
    .error {
      color: #c2263b;
    }
    .workspaces {
      list-style: none;
      margin: 0;
      padding: 0;
      display: grid;
      gap: 12px;
    }
    .workspace {
      display: grid;
      gap: 8px;
      padding: 14px 16px;
      border-radius: 12px;
      border-left: 6px solid var(--group-color, #9aa0a6);
      background: rgba(127, 127, 127, 0.08);
    }
    .workspace[data-color="blue"] { --group-color: #4f7ef7; }
    .workspace[data-color="red"] { --group-color: #e0474c; }
    .workspace[data-color="yellow"] { --group-color: #e8b21f; }
    .workspace[data-color="green"] { --group-color: #2f9e5b; }
    .workspace[data-color="pink"] { --group-color: #e0569c; }
    .workspace[data-color="purple"] { --group-color: #8e5ce0; }
    .workspace[data-color="cyan"] { --group-color: #1fa6b8; }
    .workspace[data-color="orange"] { --group-color: #ef7b32; }
    .summary {
      display: flex;
      align-items: baseline;
      gap: 12px;
    }
    h2 {
      margin: 0;
      font-size: 17px;
    }
    .tabs {
      margin: 0;
      padding-left: 18px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .tabs li {
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .actions {
      display: flex;
      gap: 8px;
    }
  `;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

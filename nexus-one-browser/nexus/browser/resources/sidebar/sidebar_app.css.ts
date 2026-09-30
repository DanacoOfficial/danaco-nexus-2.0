// Nexus One — style panelu Nexus (kolory Nexus Design System jako zmienne z wartościami domyślnymi).

import {css} from '//resources/lit/v3_0/lit.rollup.js';

export function getCss() {
  return css`
    :host {
      display: flex;
      flex-direction: column;
      gap: 8px;
      height: 100%;
      box-sizing: border-box;
      padding: 12px;
      font: 14px/1.5 system-ui, sans-serif;
      color: var(--nexus-text, #1b1d23);
      background: var(--nexus-surface, #ffffff);
    }
    @media (prefers-color-scheme: dark) {
      :host {
        color: var(--nexus-text, #eceef4);
        background: var(--nexus-surface, #16181d);
      }
    }
    nav {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 4px;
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
      border: 1px solid rgba(127, 127, 127, 0.4);
      border-radius: 8px;
      padding: 6px 8px;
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
      border-radius: 8px;
      padding: 6px 10px;
      color: inherit;
      background: rgba(127, 127, 127, 0.14);
      cursor: pointer;
    }
    button.primary {
      font-weight: 600;
      color: #fff;
      background: var(--nexus-accent, #4f5bd5);
    }
    button[disabled] {
      opacity: 0.5;
      cursor: default;
    }
    nav button[aria-selected='true'] {
      font-weight: 600;
      color: #fff;
      background: var(--nexus-accent, #4f5bd5);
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
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      width: 100%;
      text-align: start;
      background: transparent;
    }
    .row:hover, .row:focus-visible, .row[aria-current='true'] {
      background: rgba(127, 127, 127, 0.14);
    }
    .title {
      overflow-wrap: anywhere;
    }
    .meta {
      font-size: 12px;
      opacity: 0.75;
      overflow-wrap: anywhere;
    }
    .path {
      overflow-wrap: anywhere;
    }
    .error {
      color: #c2263b;
      margin: 0;
    }
    @media (prefers-color-scheme: dark) {
      .error {
        color: #ff8a9a;
      }
    }
    .status, .empty {
      margin: 0;
      opacity: 0.8;
    }
    h2, h3 {
      margin: 8px 0 0;
      font-size: 14px;
    }
    .signin {
      display: grid;
      gap: 12px;
      text-align: center;
      flex: 0;
    }
  `;
}

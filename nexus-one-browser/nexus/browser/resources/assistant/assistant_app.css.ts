// Nexus One — style panelu asystenta (kolory Nexus Design System jako zmienne z wartościami domyślnymi).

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
    header, .page-actions, form {
      display: flex;
      gap: 8px;
    }
    select, textarea {
      flex: 1;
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
    button {
      font: inherit;
      font-weight: 600;
      border: 0;
      border-radius: 8px;
      padding: 6px 12px;
      color: #fff;
      background: var(--nexus-accent, #4f5bd5);
      cursor: pointer;
    }
    button[disabled] {
      opacity: 0.5;
      cursor: default;
    }
    .page-actions button {
      flex: 1;
      color: inherit;
      background: rgba(127, 127, 127, 0.14);
    }
    .messages {
      flex: 1;
      overflow-y: auto;
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .messages li {
      white-space: pre-wrap;
      padding: 8px 10px;
      border-radius: 10px;
    }
    .messages .user {
      align-self: flex-end;
      background: rgba(79, 91, 213, 0.14);
    }
    .messages .assistant {
      background: rgba(127, 127, 127, 0.1);
    }
    .error {
      color: #c2263b;
      margin: 0;
    }
    .signin {
      display: grid;
      gap: 12px;
      margin: auto 0;
      text-align: center;
    }
    .signin h1 {
      margin: 0;
      font-size: 18px;
    }
    .status {
      margin: auto;
    }
    .mode {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 13px;
    }
  `;
}

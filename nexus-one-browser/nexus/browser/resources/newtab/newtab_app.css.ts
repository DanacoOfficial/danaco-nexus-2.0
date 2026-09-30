// Nexus One — style strony nowej karty (kolory Nexus Design System jako zmienne z wartościami domyślnymi).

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
      max-width: 720px;
      margin: 0 auto;
      padding: 18vh 24px 48px;
      display: grid;
      gap: 28px;
      justify-items: center;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 12px;
      margin: 0;
      font-size: 34px;
      font-weight: 700;
      letter-spacing: -0.02em;
    }
    .mark {
      width: 36px;
      height: 36px;
      border-radius: 10px;
      background: linear-gradient(135deg, var(--nexus-accent, #4f5bd5), #22b8cf);
    }
    .search {
      width: 100%;
    }
    .profile-kind {
      margin: -16px 0 0;
      padding: 4px 12px;
      border-radius: 12px;
      font-size: 13px;
      background: rgba(79, 91, 213, 0.12);
    }
    .search input {
      box-sizing: border-box;
      width: 100%;
      font: inherit;
      font-size: 16px;
      color: inherit;
      background: var(--nexus-field, rgba(127, 127, 127, 0.1));
      border: 1px solid rgba(127, 127, 127, 0.3);
      border-radius: 24px;
      padding: 12px 20px;
      outline: none;
    }
    .search input:focus-visible {
      border-color: var(--nexus-accent, #4f5bd5);
      box-shadow: 0 0 0 3px rgba(79, 91, 213, 0.25);
    }
    .tiles {
      display: grid;
      grid-template-columns: repeat(4, 112px);
      gap: 12px;
    }
    .tile {
      display: grid;
      justify-items: center;
      gap: 8px;
      padding: 14px 8px;
      border-radius: 12px;
      color: inherit;
      text-decoration: none;
    }
    .tile:hover, .tile:focus-visible {
      background: rgba(127, 127, 127, 0.12);
    }
    .tile span {
      max-width: 100%;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      font-size: 13px;
    }
    .shortcuts {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: center;
    }
    .shortcuts a {
      color: inherit;
      text-decoration: none;
      padding: 6px 12px;
      border-radius: 16px;
      background: rgba(127, 127, 127, 0.12);
    }
    .shortcuts a:hover, .shortcuts a:focus-visible {
      background: rgba(127, 127, 127, 0.2);
    }
  `;
}

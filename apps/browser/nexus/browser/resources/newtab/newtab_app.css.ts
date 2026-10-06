// Nexus One — style strony nowej karty według zatwierdzonego projektu okna (ADR-0047); barwy z @nexus/tokens
// (motyw jasny i ciemny), znak i gradient Laguna z @nexus/brand (ADR-0046).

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
      --accent: #4f3fe0;
      --accent-subtle: #eceafe;
      --on-accent-subtle: #3627a6;
      --shadow: 0 1px 2px 0 #16151f0f;
      --laguna: linear-gradient(135deg, #16ddab 0%, #12a4c9 40%, #1761ff 75%, #5932ff 100%);
      display: block;
      font: 14px/1.45 system-ui, sans-serif;
      color: var(--text);
      background: var(--canvas);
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
        --accent: #9a8fff;
        --accent-subtle: #2a2550;
        --on-accent-subtle: #d6d1ff;
        --shadow: 0 1px 2px 0 #0000004c;
      }
    }
    .top {
      position: fixed;
      inset: 18px 24px auto;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .when {
      display: flex;
      align-items: baseline;
      gap: 8px;
      color: var(--muted);
      font-size: 13px;
    }
    .when time {
      font-family: 'Figtree', system-ui, sans-serif;
      font-weight: 700;
      font-size: 22px;
      color: var(--text);
      letter-spacing: -0.02em;
    }
    .top-end {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .weather {
      display: flex;
      align-items: center;
      gap: 8px;
      margin: 0;
      padding: 5px 12px 5px 8px;
      border-radius: 999px;
      border: 1px solid var(--border);
      font: inherit;
      font-size: 12px;
      color: var(--muted);
      background: var(--surface);
    }
    button.weather {
      padding: 5px 12px;
      cursor: pointer;
    }
    .weather b {
      font-size: 14px;
      color: var(--text);
    }
    .profile-kind {
      margin: 0;
      padding: 5px 12px;
      border-radius: 999px;
      font-size: 12px;
      color: var(--muted);
      background: var(--surface);
      border: 1px solid var(--border);
    }
    main {
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 0 24px 80px;
    }
    .ask {
      width: min(660px, 100%);
    }
    .modes {
      display: flex;
      justify-content: center;
      gap: 4px;
      margin-bottom: 10px;
    }
    .modes button {
      display: inline-flex;
      align-items: center;
      gap: 7px;
      padding: 7px 13px;
      border: 0;
      border-radius: 999px;
      font: inherit;
      font-size: 13px;
      color: var(--muted);
      background: transparent;
      cursor: pointer;
    }
    .modes button[aria-pressed='true'] {
      font-weight: 500;
      color: var(--text);
      background: var(--subtle);
    }
    .modes svg {
      width: 15px;
      height: 15px;
      fill: none;
      stroke: currentColor;
      stroke-width: 1.7;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
    .modes button[aria-pressed='true'] svg {
      stroke: #12a4c9;
    }
    form {
      display: flex;
      align-items: center;
      gap: 10px;
      height: 52px;
      padding: 6px 6px 6px 16px;
      box-sizing: border-box;
      border-radius: 18px;
      background: var(--surface);
      border: 1px solid var(--border);
      box-shadow: var(--shadow);
    }
    form:focus-within {
      border-color: var(--accent);
    }
    input {
      flex: 1;
      min-width: 0;
      border: 0;
      outline: none;
      font: inherit;
      font-size: 15px;
      color: var(--text);
      background: transparent;
    }
    input::placeholder {
      color: var(--faint);
    }
    .send {
      width: 40px;
      height: 40px;
      flex: none;
      display: grid;
      place-items: center;
      border: 0;
      border-radius: 12px;
      color: #fff;
      background: var(--laguna);
      cursor: pointer;
    }
    .send svg {
      width: 18px;
      height: 18px;
      fill: none;
      stroke: currentColor;
      stroke-width: 2;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
    .starters {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: 8px;
      margin-top: 14px;
    }
    .starters button {
      padding: 5px 11px;
      border-radius: 999px;
      border: 1px solid var(--border);
      font: inherit;
      font-size: 12px;
      color: var(--muted);
      background: var(--surface);
      cursor: pointer;
    }
    .starters button:hover,
    .starters button:focus-visible {
      color: var(--text);
    }
    .tiles {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: 14px;
      max-width: 820px;
      margin-top: 26px;
    }
    .tile {
      width: 88px;
      box-sizing: border-box;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 8px;
      padding: 14px 4px 10px;
      border-radius: 14px;
      color: var(--muted);
      font-size: 12px;
      text-decoration: none;
    }
    .tile:hover,
    .tile:focus-visible {
      background: var(--subtle);
    }
    .tile-wrap {
      position: relative;
    }
    button.tile {
      border: 0;
      font: inherit;
      font-size: 12px;
      background: transparent;
      cursor: pointer;
    }
    .tile.add .icon {
      font-size: 18px;
      color: var(--faint);
    }
    .tile-wrap .remove {
      position: absolute;
      top: 4px;
      right: 8px;
      width: 20px;
      height: 20px;
      border: 0;
      border-radius: 50%;
      font-size: 14px;
      line-height: 1;
      color: var(--muted);
      background: var(--surface);
      opacity: 0;
      cursor: pointer;
    }
    .tile-wrap:hover .remove,
    .tile-wrap:focus-within .remove {
      opacity: 1;
    }
    .add-form {
      display: flex;
      flex-wrap: wrap;
      align-items: end;
      justify-content: center;
      gap: 8px;
      height: auto;
      margin-top: 12px;
      padding: 12px 14px;
    }
    .add-form label,
    .city label {
      display: grid;
      gap: 4px;
      font-size: 12px;
      color: var(--muted);
    }
    .add-form input,
    .city input {
      padding: 6px 8px;
      border-radius: 8px;
      border: 1px solid var(--border);
      font-size: 13px;
      background: var(--canvas);
    }
    .add-form button,
    .city button,
    .city-result {
      padding: 6px 12px;
      border-radius: 999px;
      border: 1px solid var(--border);
      font: inherit;
      font-size: 12px;
      color: var(--text);
      background: var(--surface);
      cursor: pointer;
    }
    .city {
      display: flex;
      align-items: end;
      gap: 8px;
      height: auto;
      padding: 0;
      border: 0;
      box-shadow: none;
      background: transparent;
    }
    .city-result {
      text-align: start;
    }
    .error {
      flex-basis: 100%;
      margin: 0;
      font-size: 12px;
      color: #c0262d;
    }
    .hint {
      margin: 0;
      font-size: 11px;
      color: var(--faint);
    }
    .tile .icon {
      width: 44px;
      height: 44px;
      display: grid;
      place-items: center;
      border-radius: 12px;
      background: var(--surface);
      border: 1px solid var(--border);
      box-shadow: var(--shadow);
    }
    .tile span {
      max-width: 100%;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .cards {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: 14px;
      margin-top: 24px;
    }
    .card {
      width: 180px;
      padding: 14px;
      border-radius: 14px;
      background: var(--surface);
      border: 1px solid var(--border);
      color: inherit;
      font: inherit;
      text-align: start;
      cursor: pointer;
    }
    .card .kind {
      display: flex;
      align-items: center;
      gap: 6px;
      margin-bottom: 6px;
      font-size: 11px;
      font-weight: 600;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      color: var(--faint);
    }
    .card .dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
    }
    .card .title {
      display: block;
      font-size: 13px;
    }
    .card .detail {
      display: block;
      font-size: 13px;
      color: var(--faint);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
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

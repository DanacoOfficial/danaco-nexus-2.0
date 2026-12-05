// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/src/shell-lit.ts
// Responsibility:   Implements shell-lit.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, render } from "lit";
import "@nexus/design-lit";
import { createShellDataSource } from "@nexus/design-shell/core";
import "@nexus/design-shell/element";
import {
  callDemoApi,
  declarations,
  readParams,
  recordShellEvents,
  TEASER_LABELS,
} from "./shell-demo.ts";
import "./shell-demo.css";

recordShellEvents();

const { app } = readParams();
const dataSource = createShellDataSource({ currentApp: app, allowLocalhost: true });

function view() {
  return html`<nexus-shell current-app=${app} .dataSource=${dataSource}></nexus-shell>
    <main id="content" class="host" tabindex="-1">
      <h1>Galeria powłoki</h1>
      <p id="host-status" role="status"></p>
      <div class="host__row">
        <nx-button
          data-testid="call-premium"
          @click=${() => {
            void callDemoApi(app, "premium");
          }}
          >Użyj funkcji Premium</nx-button
        >
        <nx-button
          data-testid="call-limit"
          @click=${() => {
            void callDemoApi(app, "limit");
          }}
          >Dodaj kolejny element</nx-button
        >
      </div>
      <div class="host__slots">
        ${declarations.map((declaration) => {
          const slot = html`<div data-testid=${`slot-${declaration.place.placement}`}>
            <nx-extension-slot
              point=${declaration.id}
              placement=${declaration.place.placement}
              context-type="message"
              context-id="m-1"
              teaser-label=${TEASER_LABELS[declaration.id] ?? "Premium"}
              .declaration=${declaration}
            ></nx-extension-slot>
          </div>`;
          return html`<section class="host__slot" aria-label=${declaration.place.placement}>
            <span class="host__slot-name">${declaration.place.placement}</span>
            ${
              declaration.place.placement === "context_menu"
                ? html`<div role="menu" aria-label="Menu kontekstowe">
                    <button type="button" role="menuitem" class="nx-menu__item nx-focusable">
                      Kopiuj
                    </button>
                    ${slot}
                  </div>`
                : slot
            }
          </section>`;
        })}
      </div>
    </main>`;
}

const root = document.getElementById("root");
if (root !== null) render(view(), root);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

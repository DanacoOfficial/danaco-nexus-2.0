// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/src/shell-react.tsx
// Responsibility:   Implements shell-react.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { StrictMode, useMemo } from "react";
import { createRoot } from "react-dom/client";
import { Button } from "@nexus/design-react";
import { createShellDataSource } from "@nexus/design-shell/core";
import { ExtensionSlot, NexusShell } from "@nexus/design-shell/react";
import {
  callDemoApi,
  declarations,
  readParams,
  recordShellEvents,
  TEASER_LABELS,
} from "./shell-demo.ts";
import "./shell-demo.css";

recordShellEvents();

type Declaration = (typeof declarations)[number];

function HostSlot({ declaration }: { declaration: Declaration }) {
  const { placement } = declaration.place;
  const teaserLabel = TEASER_LABELS[declaration.id];
  const slot = (
    <div data-testid={`slot-${placement}`}>
      <ExtensionSlot
        point={declaration.id}
        placement={placement}
        contextType="message"
        contextId="m-1"
        declaration={declaration}
        {...(teaserLabel === undefined ? {} : { teaserLabel })}
      />
    </div>
  );
  return (
    <section className="host__slot" aria-label={placement}>
      <span className="host__slot-name">{placement}</span>
      {placement === "context_menu" ? (
        <div role="menu" aria-label="Menu kontekstowe">
          <button type="button" role="menuitem" className="nx-menu__item nx-focusable">
            Kopiuj
          </button>
          {slot}
        </div>
      ) : (
        slot
      )}
    </section>
  );
}

function Host() {
  const { app } = readParams();
  const dataSource = useMemo(
    () => createShellDataSource({ currentApp: app, allowLocalhost: true }),
    [app],
  );
  return (
    <>
      <NexusShell currentApp={app} dataSource={dataSource} />
      <main id="content" className="host" tabIndex={-1}>
        <h1>Galeria powłoki</h1>
        <p id="host-status" role="status"></p>
        <div className="host__row">
          <Button
            data-testid="call-premium"
            onClick={() => {
              void callDemoApi(app, "premium");
            }}
          >
            Użyj funkcji Premium
          </Button>
          <Button
            data-testid="call-limit"
            onClick={() => {
              void callDemoApi(app, "limit");
            }}
          >
            Dodaj kolejny element
          </Button>
        </div>
        <div className="host__slots">
          {declarations.map((declaration) => (
            <HostSlot key={declaration.id} declaration={declaration} />
          ))}
        </div>
      </main>
    </>
  );
}

const root = document.getElementById("root");
if (root !== null) {
  createRoot(root).render(
    <StrictMode>
      <Host />
    </StrictMode>,
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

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
          {declarations.map((declaration) => {
            const slot = (
              <div data-testid={`slot-${declaration.place.placement}`}>
                <ExtensionSlot
                  point={declaration.id}
                  placement={declaration.place.placement}
                  contextType="message"
                  contextId="m-1"
                  declaration={declaration}
                  {...(TEASER_LABELS[declaration.id] === undefined
                    ? {}
                    : { teaserLabel: TEASER_LABELS[declaration.id] as string })}
                />
              </div>
            );
            return (
              <section
                key={declaration.id}
                className="host__slot"
                aria-label={declaration.place.placement}
              >
                <span className="host__slot-name">{declaration.place.placement}</span>
                {declaration.place.placement === "context_menu" ? (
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
          })}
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

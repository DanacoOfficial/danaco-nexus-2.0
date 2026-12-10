// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/root.tsx
// Responsibility:   Implements root.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useMemo } from "react";
import { ToastProvider } from "@nexus/design-react";
import { createShellDataSource } from "@nexus/design-shell/core";
import { NexusShell } from "@nexus/design-shell/react";
import manifest from "../package.json" with { type: "json" };
import { ChatApi } from "./api/client.ts";
import { App } from "./app.tsx";
import { gatewayUrl } from "./gateway-url.ts";
import { LiveHub } from "./live/live-hub.ts";
import { LiveContext } from "./live/use-live.ts";
import { loginUrl } from "./session.ts";

function toLogin(): void {
  window.location.assign(loginUrl(window.location));
}

/** Komponent osadza aplikację w powłoce Nexusa z powiadomieniami, klientem API i połączeniem z brokerem. */
export function Root() {
  const dataSource = useMemo(() => createShellDataSource({ currentApp: "chat" }), []);
  const api = useMemo(() => new ChatApi((input, init) => fetch(input, init), toLogin), []);
  const hub = useMemo(
    () => new LiveHub({ url: gatewayUrl(window.location), client: { name: manifest.name, version: manifest.version } }),
    [],
  );
  useEffect(() => {
    hub.start();
    return () => hub.stop();
  }, [hub]);
  return (
    <ToastProvider>
      <LiveContext.Provider value={hub}>
        <NexusShell currentApp="chat" dataSource={dataSource} />
        <App api={api} />
      </LiveContext.Provider>
    </ToastProvider>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

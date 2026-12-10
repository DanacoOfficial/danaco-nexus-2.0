// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/root.tsx
// Responsibility:   Implements root.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

import { useMemo } from "react";
import { ToastProvider } from "@nexus/design-react";
import { createShellDataSource } from "@nexus/design-shell/core";
import { NexusShell } from "@nexus/design-shell/react";
import { AgentApi } from "./api/client.ts";
import { App } from "./app.tsx";
import { loginUrl } from "./session.ts";

function toLogin(): void {
  window.location.assign(loginUrl(window.location));
}

/** Komponent osadza aplikację Nexus Agent w powłoce Nexusa z powiadomieniami i klientem API. */
export function Root() {
  const dataSource = useMemo(() => createShellDataSource({ currentApp: "agent" }), []);
  const api = useMemo(() => new AgentApi((input, init) => fetch(input, init), toLogin), []);
  return (
    <ToastProvider>
      <NexusShell currentApp="agent" dataSource={dataSource} />
      <App api={api} />
    </ToastProvider>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

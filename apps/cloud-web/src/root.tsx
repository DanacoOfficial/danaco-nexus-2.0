// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/root.tsx
// Responsibility:   Implements root.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useMemo } from "react";
import { ToastProvider } from "@nexus/design-react";
import { createShellDataSource } from "@nexus/design-shell/core";
import { NexusShell } from "@nexus/design-shell/react";
import { CloudApi } from "./api/client.ts";
import { App } from "./app.tsx";
import { loginUrl } from "./session.ts";

/** Komponent osadza aplikację w powłoce Nexusa z regionem powiadomień i klientem API. */
export function Root() {
  const dataSource = useMemo(() => createShellDataSource({ currentApp: "cloud" }), []);
  const api = useMemo(
    () =>
      new CloudApi(
        (input, init) => fetch(input, init),
        () => window.location.assign(loginUrl(window.location)),
      ),
    [],
  );
  return (
    <ToastProvider>
      <NexusShell currentApp="cloud" dataSource={dataSource} />
      <App api={api} />
    </ToastProvider>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

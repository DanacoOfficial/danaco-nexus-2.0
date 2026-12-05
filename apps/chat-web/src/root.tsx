// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/root.tsx
// Responsibility:   Implements root.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { ChatClient, type ConnectionState } from "./protocol/index.ts";
import { useEffect, useState } from "react";
import manifest from "../package.json" with { type: "json" };
import { App } from "./app.tsx";
import { gatewayUrl } from "./gateway-url.ts";

export function Root() {
  const [state, setState] = useState<ConnectionState>("closed");
  useEffect(() => {
    const client = new ChatClient(
      { url: gatewayUrl(window.location), client: { name: manifest.name, version: manifest.version } },
      { onFrame: () => undefined, onState: setState },
    );
    client.connect();
    return () => client.close();
  }, []);
  return <App state={state} />;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

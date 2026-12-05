// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/app.tsx
// Responsibility:   Implements app.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { ConnectionState } from "./protocol/index.ts";
import { statusLabel } from "./connection-status.ts";

export function App({ state }: { state: ConnectionState }) {
  return (
    <main>
      <h1>Rozmowy</h1>
      <p role="status">{statusLabel(state)}</p>
      <p>Nie masz jeszcze żadnych rozmów.</p>
    </main>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

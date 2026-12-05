// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/account-panel-login/src/main.tsx
// Responsibility:   Implements main.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "./app/app";

const container = document.getElementById("root");
if (!container) {
  throw new Error("Brak elementu #root w index.html");
}
createRoot(container).render(
  <StrictMode>
    <App />
  </StrictMode>,
);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

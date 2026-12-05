// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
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

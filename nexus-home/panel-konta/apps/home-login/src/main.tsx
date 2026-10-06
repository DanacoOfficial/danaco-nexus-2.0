import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "./app/App";

const container = document.getElementById("root");
if (!container) {
  throw new Error("Brak elementu #root w index.html");
}
createRoot(container).render(
  <StrictMode>
    <App />
  </StrictMode>,
);

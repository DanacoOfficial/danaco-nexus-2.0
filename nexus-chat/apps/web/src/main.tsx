import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Root } from "./root.tsx";

const container = document.getElementById("root");
if (container === null) {
  throw new Error("Brak elementu #root w index.html.");
}
createRoot(container).render(
  <StrictMode>
    <Root />
  </StrictMode>,
);

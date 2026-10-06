import type { ConnectionState } from "@nexus/chat-protocol";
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

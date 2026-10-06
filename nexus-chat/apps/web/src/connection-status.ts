import type { ConnectionState } from "@nexus/chat-protocol";

const LABELS: Record<ConnectionState, string> = {
  connecting: "Łączenie z czatem…",
  open: "Połączono",
  closed: "Brak połączenia z czatem",
};

export function statusLabel(state: ConnectionState): string {
  return LABELS[state];
}

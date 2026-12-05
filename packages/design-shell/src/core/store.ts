// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import type { ShellContext } from "./types.ts";

/** Kontekst powłoki widoczny dla slotów i paneli osadzonych w aplikacji obok paska. */
export interface ShellSnapshot {
  currentApp: string | null;
  context: ShellContext | null;
}

type Listener = (snapshot: ShellSnapshot) => void;

let snapshot: ShellSnapshot = { currentApp: null, context: null };
const listeners = new Set<Listener>();

export function publishShell(next: ShellSnapshot): void {
  if (next.currentApp === snapshot.currentApp && next.context === snapshot.context) return;
  snapshot = next;
  for (const listener of [...listeners]) listener(snapshot);
}

export function getShellSnapshot(): ShellSnapshot {
  return snapshot;
}

export function subscribeShell(listener: Listener): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

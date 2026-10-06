import { useEffect, useRef, useState } from "react";

export type CopyState = "idle" | "copied" | "failed";

const RESET_DELAY_MS = 2500;

/** Kopiowanie tekstu do schowka z krótkotrwałym stanem „skopiowano” albo „nie udało się”. */
export function useClipboardCopy(): { state: CopyState; copy: (text: string) => Promise<void> } {
  const [state, setState] = useState<CopyState>("idle");
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  useEffect(
    () => () => {
      clearTimeout(timer.current);
    },
    [],
  );
  const copy = async (text: string) => {
    clearTimeout(timer.current);
    try {
      await navigator.clipboard.writeText(text);
      setState("copied");
    } catch {
      setState("failed");
    }
    timer.current = setTimeout(() => {
      setState("idle");
    }, RESET_DELAY_MS);
  };
  return { state, copy };
}

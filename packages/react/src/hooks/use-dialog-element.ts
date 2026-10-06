import { useEffect, useRef, type RefObject } from "react";

/**
 * Otwiera i zamyka natywny `<dialog>` zgodnie z `open`. Przeglądarka dostarcza zasłonę,
 * pułapkę fokusu i klawisz Esc; po zamknięciu fokus wraca do elementu, który go miał.
 */
export function useDialogElement(open: boolean): RefObject<HTMLDialogElement | null> {
  const dialog = useRef<HTMLDialogElement>(null);
  const returnFocusTo = useRef<HTMLElement | null>(null);

  useEffect(() => {
    const element = dialog.current;
    if (!element) return;
    if (open && !element.open) {
      returnFocusTo.current =
        document.activeElement instanceof HTMLElement ? document.activeElement : null;
      if (typeof element.showModal === "function") element.showModal();
      else element.setAttribute("open", "");
      element.querySelector<HTMLElement>("[data-autofocus]")?.focus();
    }
    if (!open && element.open) {
      element.close();
      const target = returnFocusTo.current;
      returnFocusTo.current = null;
      if (target?.isConnected) target.focus();
    }
  }, [open]);

  return dialog;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/hooks/use-dialog-element.ts
// Responsibility:   Implements use-dialog-element.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useRef, type RefObject } from "react";

function openDialog(element: HTMLDialogElement): HTMLElement | null {
  const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null;
  if (typeof element.showModal === "function") element.showModal();
  else element.setAttribute("open", "");
  element.querySelector<HTMLElement>("[data-autofocus]")?.focus();
  return previous;
}

function closeDialog(element: HTMLDialogElement, target: HTMLElement | null): void {
  element.close();
  if (target?.isConnected) target.focus();
}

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
      returnFocusTo.current = openDialog(element);
    }
    if (!open && element.open) {
      const target = returnFocusTo.current;
      returnFocusTo.current = null;
      closeDialog(element, target);
    }
  }, [open]);

  return dialog;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

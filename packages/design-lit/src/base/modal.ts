// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/base/modal.ts
// Responsibility:   Implements modal.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/** Otwiera i zamyka natywny `<dialog>` zgodnie z `open`; po zamknięciu fokus wraca tam, gdzie był. */
export class ModalSync {
  #returnFocusTo: HTMLElement | null = null;

  sync(dialog: HTMLDialogElement | null, open: boolean): void {
    if (!dialog) return;
    if (open && !dialog.open) this.#show(dialog);
    if (!open && dialog.open) this.#hide(dialog);
  }

  #show(dialog: HTMLDialogElement): void {
    const active = document.activeElement;
    this.#returnFocusTo = active instanceof HTMLElement ? active : null;
    if (typeof dialog.showModal === "function") dialog.showModal();
    else dialog.setAttribute("open", "");
    dialog.querySelector<HTMLElement>("[data-autofocus]")?.focus();
  }

  #hide(dialog: HTMLDialogElement): void {
    dialog.close();
    const target = this.#returnFocusTo;
    this.#returnFocusTo = null;
    if (target?.isConnected) target.focus();
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

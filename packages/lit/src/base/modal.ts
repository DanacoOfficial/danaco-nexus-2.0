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

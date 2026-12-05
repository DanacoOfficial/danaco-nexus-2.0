// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/base/nx-element.ts
// Responsibility:   Implements nx-element.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { LitElement } from "lit";
import { ensureComponentStyles, registerHostDisplay } from "./styles.ts";

let counter = 0;

const registered = new Set<string>();

/** Funkcja zwraca nazwy elementów `nx-*` zarejestrowanych przez ten pakiet (bez `nx-icon` z pakietu ikon). */
export function registeredElements(): readonly string[] {
  return [...registered];
}

/** Funkcja zwraca kolejny unikalny identyfikator do powiązań ARIA (`aria-labelledby`, `for`). */
export function nextId(prefix = "nx"): string {
  counter += 1;
  return `${prefix}-${String(counter)}`;
}

/**
 * Klasa jest bazą elementów `nx-*`. Znaczniki powstają w drzewie światła (bez Shadow DOM), więc powiązania
 * `for` i `aria-*` działają między elementami, a menedżery haseł widzą natywne pola. Dzieci
 * zapisane w znaczniku są przy pierwszym podłączeniu zbierane i wstawiane tam, gdzie szablon
 * wywoła `slotted()` (odpowiednik `<slot>`; nazwane przez atrybut `slot`).
 */
export class NxElement extends LitElement {
  /** `false` dla elementów, które same są polem układu i zostawiają dzieci w miejscu. */
  static projectsContent = true;

  readonly #slots = new Map<string, Node[]>();
  #captured = false;

  protected override createRenderRoot(): HTMLElement {
    const root = this.getRootNode();
    ensureComponentStyles(root instanceof ShadowRoot ? root : this.ownerDocument);
    return this;
  }

  override connectedCallback(): void {
    this.#capture();
    super.connectedCallback();
  }

  #capture(): void {
    if (this.#captured) return;
    this.#captured = true;
    if (!(this.constructor as typeof NxElement).projectsContent) return;
    for (const node of [...this.childNodes]) {
      const name = node instanceof Element ? (node.getAttribute("slot") ?? "") : "";
      this.#slots.set(name, [...(this.#slots.get(name) ?? []), node]);
    }
    this.replaceChildren();
  }

  /** Metoda zwraca węzły przekazane w znaczniku elementu, w kolejności zapisu. */
  protected slotted(name = ""): Node[] {
    return this.#slots.get(name) ?? [];
  }

  /** Czy w gnieździe jest cokolwiek poza białymi znakami i znacznikami szablonu. */
  protected hasSlotted(name = ""): boolean {
    return this.slotted(name).some(
      (node) =>
        node instanceof Element || (node.nodeType === 3 && (node.textContent ?? "").trim() !== ""),
    );
  }

  /** Zdarzenie niestandardowe `nx-*`: wynosi zmianę stanu do aplikacji. */
  protected emit(type: string, detail?: unknown): boolean {
    return this.dispatchEvent(
      new CustomEvent(type, {
        detail,
        bubbles: true,
        composed: true,
        cancelable: true,
      }),
    );
  }

  /** Element, który dostaje fokus po `focus()` na hoście. */
  protected focusTarget(): HTMLElement | null {
    return this.querySelector<HTMLElement>("input, textarea, button, [tabindex]");
  }

  /** Fokus na kontrolce wewnątrz; przed pierwszym rysowaniem czeka, aż kontrolka powstanie. */
  override focus(options?: FocusOptions): void {
    const target = this.focusTarget();
    if (target) target.focus(options);
    else if (this.hasUpdated) super.focus(options);
    else {
      void this.updateComplete.then(() => {
        (this.focusTarget() ?? this).focus(options);
      });
    }
  }
}

type ElementClass = CustomElementConstructor;

/** Rejestruje element i jego reguły układu; powtórne wczytanie modułu nie rejestruje drugi raz. */
export function defineElement(
  tag: string,
  constructor: ElementClass,
  display: "contents" | "none" | null = "contents",
): void {
  registered.add(tag);
  if (display !== null) registerHostDisplay(tag, display);
  if (!customElements.get(tag)) customElements.define(tag, constructor);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

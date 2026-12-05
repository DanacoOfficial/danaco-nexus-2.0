// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/layout.ts
// Responsibility:   Implements layout.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { nothing } from "lit";
import { isReducedMotion, staggerDelayValue } from "../base/motion.ts";
import { defineElement, NxElement } from "../base/nx-element.ts";

/**
 * Elementy układu są polem układu same: nadają sobie klasę `.nx-*`, a dzieci zostają
 * w miejscu, bez przenoszenia do szablonu.
 */
class NxLayoutElement extends NxElement {
  static override projectsContent = false;

  override render(): typeof nothing {
    return nothing;
  }

  protected setGap(variable: string, gap: string): void {
    if (gap) this.style.setProperty(variable, `var(--nx-space-${gap})`);
    else this.style.removeProperty(variable);
  }

  protected setData(name: string, value: string): void {
    if (value) this.setAttribute(`data-${name}`, value);
    else this.removeAttribute(`data-${name}`);
  }
}

/** Układ pionowy z jednolitym odstępem; `gap` to nazwa tokenu `--nx-space-*` bez przedrostka. */
export class NxStack extends NxLayoutElement {
  static override properties = { gap: { type: String }, align: { type: String } };

  declare gap: string;
  declare align: "start" | "center" | "end" | "";

  constructor() {
    super();
    this.gap = "";
    this.align = "";
  }

  protected override willUpdate(): void {
    this.classList.add("nx-stack");
    this.setGap("--nx-stack-gap", this.gap);
    this.setData("align", this.align);
  }
}

/** Element jest rzędem elementów zawijanym do kolejnych wierszy. */
export class NxCluster extends NxLayoutElement {
  static override properties = { gap: { type: String }, justify: { type: String } };

  declare gap: string;
  declare justify: "start" | "center" | "end" | "between" | "";

  constructor() {
    super();
    this.gap = "";
    this.justify = "";
  }

  protected override willUpdate(): void {
    this.classList.add("nx-cluster");
    this.setGap("--nx-cluster-gap", this.gap);
    this.setData("justify", this.justify);
  }
}

/**
 * Element jest przejściem między widokami. Zmiana `view-key` uruchamia animację wejścia od nowa;
 * `transition(update)` wykonuje podmianę treści w View Transitions API, gdy przeglądarka je ma
 * i ruch nie jest ograniczony, a w innym razie od razu.
 */
export class NxPageTransition extends NxLayoutElement {
  static override properties = { viewKey: { type: String, attribute: "view-key" } };

  declare viewKey: string;
  #previousKey: string | null = null;

  constructor() {
    super();
    this.viewKey = "";
  }

  async transition(update: () => void | Promise<void>): Promise<void> {
    if (!isReducedMotion() && typeof document.startViewTransition === "function") {
      await document.startViewTransition(update).updateCallbackDone;
      return;
    }
    await update();
  }

  protected override willUpdate(): void {
    this.classList.add("nx-page-transition");
  }

  protected override updated(): void {
    const changed = this.#previousKey !== null && this.#previousKey !== this.viewKey;
    this.#previousKey = this.viewKey;
    if (!changed || isReducedMotion()) return;
    this.classList.remove("nx-page-transition");
    this.getBoundingClientRect();
    this.classList.add("nx-page-transition");
  }
}

/** Kaskada wejścia: kolejne dzieci dostają rosnące opóźnienie, od piątego wchodzą razem z czwartym. */
export class NxStagger extends NxLayoutElement {
  readonly #observer = new MutationObserver(() => {
    this.#apply();
  });

  override connectedCallback(): void {
    super.connectedCallback();
    this.#apply();
    this.#observer.observe(this, { childList: true });
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    this.#observer.disconnect();
  }

  #apply(): void {
    [...this.children].forEach((child, index) => {
      if (!(child instanceof HTMLElement)) return;
      child.classList.add("nx-stagger-item");
      child.style.setProperty("--nx-stagger-delay", staggerDelayValue(index));
    });
  }
}

defineElement("nx-stack", NxStack, null);
defineElement("nx-cluster", NxCluster, null);
defineElement("nx-page-transition", NxPageTransition, null);
defineElement("nx-stagger", NxStagger, null);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/tests/support/dom.ts
// Responsibility:   Implements dom.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { LitElement } from "lit";
import { afterEach } from "vitest";

afterEach(() => {
  document.body.replaceChildren();
  document.documentElement.removeAttribute("data-reduced-motion");
});

/** Czeka, aż element i wszystkie zagnieżdżone elementy `nx-*` skończą rysowanie. */
export async function settle(root: Element): Promise<void> {
  for (let pass = 0; pass < 4; pass += 1) {
    const elements = [root, ...root.querySelectorAll("*")].filter(
      (node): node is LitElement => "updateComplete" in node,
    );
    await Promise.all(elements.map((element) => element.updateComplete));
  }
}

/** Montuje znacznik w dokumencie testowym i czeka na rysowanie. */
export async function mount(markup: string): Promise<HTMLElement> {
  const host = document.createElement("div");
  host.innerHTML = markup;
  document.body.append(host);
  const element = host.firstElementChild as HTMLElement;
  await settle(host);
  return element;
}

type ElementClass<T> = abstract new () => T;

/** Pierwszy element pasujący do selektora; z podanym typem test pada, gdy element ma inny typ. */
export function q<T extends Element>(scope: ParentNode, selector: string, type: ElementClass<T>): T;
export function q(scope: ParentNode, selector: string): HTMLElement;
export function q(scope: ParentNode, selector: string, type?: ElementClass<Element>): Element {
  const element = scope.querySelector(selector);
  if (!element) throw new Error(`Brak elementu: ${selector}`);
  if (type && !(element instanceof type)) throw new Error(`Element ${selector} ma inny typ`);
  return element;
}

export function click(element: Element, init: MouseEventInit = {}): void {
  element.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, ...init }));
}

export function key(element: Element, name: string, init: KeyboardEventInit = {}): KeyboardEvent {
  const event = new KeyboardEvent("keydown", {
    key: name,
    bubbles: true,
    cancelable: true,
    ...init,
  });
  element.dispatchEvent(event);
  return event;
}

export function input(element: HTMLInputElement | HTMLTextAreaElement, value: string): void {
  element.value = value;
  element.dispatchEvent(new Event("input", { bubbles: true }));
}

/** Zbiera zdarzenia o danej nazwie z elementu. */
export function listen<T = unknown>(
  element: Element,
  type: string,
): { details: T[]; events: CustomEvent<T>[] } {
  const events: CustomEvent<T>[] = [];
  element.addEventListener(type, (event) => {
    events.push(event as CustomEvent<T>);
  });
  return {
    events,
    get details() {
      return events.map((event) => event.detail);
    },
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

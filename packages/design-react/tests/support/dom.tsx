// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/tests/support/dom.tsx
// Responsibility:   Implements dom.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { act, type ReactElement } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach } from "vitest";

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

export interface Mounted {
  container: HTMLElement;
  rerender: (element: ReactElement) => void;
  unmount: () => void;
}

const roots: { root: Root; container: HTMLElement }[] = [];

/** Montuje element w dokumencie testowym i zwraca uchwyt do ponownego rysowania. */
export function mount(element: ReactElement): Mounted {
  const container = document.createElement("div");
  document.body.appendChild(container);
  const root = createRoot(container);
  roots.push({ root, container });
  act(() => {
    root.render(element);
  });
  return {
    container,
    rerender: (next) => {
      act(() => {
        root.render(next);
      });
    },
    unmount: () => {
      act(() => {
        root.unmount();
      });
    },
  };
}

afterEach(() => {
  for (const { root, container } of roots.splice(0)) {
    act(() => {
      root.unmount();
    });
    container.remove();
  }
  document.body.innerHTML = "";
  document.documentElement.removeAttribute("data-reduced-motion");
});

type ElementClass<T extends Element> = abstract new () => T;

/** Pierwszy element pasujący do selektora; test pada, gdy go nie ma albo ma inny typ niż oczekiwany. */
export function q<T extends Element = HTMLElement>(
  selector: string,
  type?: ElementClass<T>,
  scope: ParentNode = document,
): T {
  const element = scope.querySelector(selector);
  if (!element) throw new Error(`Brak elementu: ${selector}`);
  if (type && !(element instanceof type)) throw new Error(`Element ${selector} ma inny typ`);
  return element as T;
}

export function qa<T extends Element = HTMLElement>(
  selector: string,
  type?: ElementClass<T>,
  scope: ParentNode = document,
): T[] {
  const elements = [...scope.querySelectorAll(selector)];
  if (type && !elements.every((element) => element instanceof type)) {
    throw new Error(`Elementy ${selector} mają inny typ`);
  }
  return elements as T[];
}

export function click(element: Element, init: MouseEventInit = {}): void {
  act(() => {
    element.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, ...init }));
  });
}

export function key(element: Element, name: string, init: KeyboardEventInit = {}): KeyboardEvent {
  const event = new KeyboardEvent("keydown", {
    key: name,
    bubbles: true,
    cancelable: true,
    ...init,
  });
  act(() => {
    element.dispatchEvent(event);
  });
  return event;
}

/** Wpisuje wartość tak, jak zrobiłaby to przeglądarka: przez natywny setter i zdarzenie `input`. */
export function typeInto(element: HTMLInputElement | HTMLTextAreaElement, value: string): void {
  const prototype =
    element instanceof HTMLTextAreaElement
      ? HTMLTextAreaElement.prototype
      : HTMLInputElement.prototype;
  act(() => {
    Reflect.set(prototype, "value", value, element);
    element.dispatchEvent(new Event("input", { bubbles: true }));
  });
}

export function fire(element: Element, event: Event): void {
  act(() => {
    element.dispatchEvent(event);
  });
}

export function pointerEvent(type: string, init: PointerEventInit = {}): Event {
  return new MouseEvent(type, { bubbles: true, cancelable: true, ...init });
}

export function matchMedia(matches: boolean): void {
  window.matchMedia = ((query: string) => ({
    matches,
    media: query,
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  })) as unknown as typeof window.matchMedia;
}

/** Wskazanie kursorem: React składa `onPointerEnter` ze zdarzenia `pointerover`. */
export function hover(element: Element): void {
  act(() => {
    element.dispatchEvent(new MouseEvent("pointerover", { bubbles: true, relatedTarget: null }));
  });
}

export function unhover(element: Element): void {
  act(() => {
    element.dispatchEvent(new MouseEvent("pointerout", { bubbles: true, relatedTarget: null }));
  });
}

/** Fokus: React składa `onFocusCapture` ze zdarzenia `focusin`. */
export function focusIn(element: Element): void {
  act(() => {
    element.dispatchEvent(new FocusEvent("focusin", { bubbles: true }));
  });
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

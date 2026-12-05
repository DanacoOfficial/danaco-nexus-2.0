// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/tests/auth/support.tsx
// Responsibility:   Implements support.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { act } from "react";
import { fire, q } from "../support/dom.tsx";

export function submitForm(form: HTMLFormElement): void {
  fire(form, new Event("submit", { bubbles: true, cancelable: true }));
}

export function input(selector: string): HTMLInputElement {
  return q(selector, HTMLInputElement);
}

export async function flush(): Promise<void> {
  await act(async () => {
    await Promise.resolve();
  });
}

export function pasteInto(element: Element): ClipboardEvent {
  const event = new ClipboardEvent("paste", { bubbles: true, cancelable: true });
  fire(element, event);
  return event;
}

export function stubWebAuthn(get: (options: CredentialRequestOptions) => Promise<unknown>): void {
  Object.defineProperty(window, "PublicKeyCredential", {
    configurable: true,
    value: { isConditionalMediationAvailable: () => Promise.resolve(false) },
  });
  Object.defineProperty(navigator, "credentials", { configurable: true, value: { get } });
}

export function clearWebAuthn(): void {
  Reflect.deleteProperty(window, "PublicKeyCredential");
  Reflect.deleteProperty(navigator, "credentials");
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

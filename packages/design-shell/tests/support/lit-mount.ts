// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/tests/support/lit-mount.ts
// Responsibility:   Implements lit-mount.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { settle } from "../../../design-lit/tests/support/dom.ts";

/** Montuje element z właściwościami JS (kontekst, źródło danych) i czeka na rysowanie. */
export async function mountElement<T extends HTMLElement>(
  tag: string,
  props: Record<string, unknown> = {},
  attributes: Record<string, string> = {},
  children = "",
): Promise<T> {
  const element = document.createElement(tag) as T;
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  Object.assign(element, props);
  element.innerHTML = children;
  document.body.append(element);
  await settle(element);
  return element;
}

export async function update(element: Element): Promise<void> {
  await settle(element);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/base/inline-style.ts
// Responsibility:   Implements inline-style.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { nothing } from "lit";
import {
  AsyncDirective,
  directive,
  PartType,
  type ElementPart,
  type PartInfo,
} from "lit/async-directive.js";

export type StyleRecord = Readonly<Record<string, string | number | null | undefined>>;

/**
 * Style wstawiane przez CSSOM (`style.setProperty`), nie atrybutem `style`: polityka CSP aplikacji
 * (`style-src 'self'`, bez `unsafe-inline`) blokuje atrybut, ale nie interfejs obiektowy.
 */
class InlineStyleDirective extends AsyncDirective {
  #applied = new Set<string>();
  #element: HTMLElement | null = null;

  constructor(info: PartInfo) {
    super(info);
    if (info.type !== PartType.ELEMENT) {
      throw new Error("inlineStyle działa tylko jako dyrektywa elementu.");
    }
  }

  render(styles: StyleRecord): typeof nothing {
    const style = this.#element?.style;
    if (!style) return nothing;
    const next = new Set<string>();
    for (const [name, value] of Object.entries(styles)) {
      if (value === null || value === undefined) continue;
      next.add(name);
      style.setProperty(name, String(value));
    }
    for (const name of this.#applied) {
      if (!next.has(name)) style.removeProperty(name);
    }
    this.#applied = next;
    return nothing;
  }

  override update(part: ElementPart, [styles]: [StyleRecord]): typeof nothing {
    this.#element = part.element as HTMLElement;
    return this.render(styles);
  }
}

export const inlineStyle = directive(InlineStyleDirective);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

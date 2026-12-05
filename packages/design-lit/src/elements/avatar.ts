// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/avatar.ts
// Responsibility:   Implements avatar.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, type TemplateResult } from "lit";
import { initialsOf } from "@nexus/design-styles";
import { defineElement, NxElement } from "../base/nx-element.ts";

/** Awatar: obraz z `src` albo inicjały z `name`; `name` jest też tekstem alternatywnym. */
export class NxAvatar extends NxElement {
  static override properties = {
    name: { type: String },
    src: { type: String },
    size: { type: String },
  };

  declare name: string;
  declare src: string | null;
  declare size: "sm" | "md" | "lg";

  constructor() {
    super();
    this.name = "";
    this.src = null;
    this.size = "md";
  }

  override render(): TemplateResult {
    return html`<span class="nx-avatar" data-size=${this.size}>
      ${
        this.src
          ? html`<img class="nx-avatar__image" src=${this.src} alt=${this.name} />`
          : html`<span role="img" aria-label=${this.name}>${initialsOf(this.name)}</span>`
      }
    </span>`;
  }
}

defineElement("nx-avatar", NxAvatar);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/kbd.ts
// Responsibility:   Implements kbd.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { type TemplateResult } from "lit";
import type { Shortcut } from "@nexus/design-styles";
import { defineElement, NxElement } from "../base/nx-element.ts";
import { kbd, shortcutConverter } from "../base/template.ts";

/** Element wyświetla skrót klawiszowy: `<nx-kbd keys="Ctrl,K">`. */
export class NxKbd extends NxElement {
  static override properties = {
    keys: { converter: shortcutConverter },
    variant: { type: String },
  };

  declare keys: Shortcut;
  declare variant: "default" | "inverse" | "on-accent";

  constructor() {
    super();
    this.keys = [];
    this.variant = "default";
  }

  override render(): TemplateResult {
    return kbd(this.keys, this.variant);
  }
}

defineElement("nx-kbd", NxKbd);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

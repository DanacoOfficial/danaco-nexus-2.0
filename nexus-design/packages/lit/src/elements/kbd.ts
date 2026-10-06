import { type TemplateResult } from "lit";
import type { Shortcut } from "@nexus/design-styles";
import { defineElement, NxElement } from "../base/nx-element.ts";
import { kbd, shortcutConverter } from "../base/template.ts";

/** Skrót klawiszowy: `<nx-kbd keys="Ctrl,K">`. */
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

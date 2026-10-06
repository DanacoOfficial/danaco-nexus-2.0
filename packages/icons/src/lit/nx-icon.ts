import { css, LitElement, nothing, svg, type TemplateResult } from "lit";
import { unsafeSVG } from "lit/directives/unsafe-svg.js";
import { iconNodes } from "../generated/icon-nodes.ts";
import { isIconName } from "../names.ts";
import { renderNodes } from "../svg.ts";

export class NxIcon extends LitElement {
  static override styles = css`
    :host {
      display: inline-flex;
      flex: none;
      line-height: 0;
    }
  `;

  static override properties = {
    name: { type: String },
    size: { type: Number },
    label: { type: String },
  };

  declare name: string;
  declare size: number;
  declare label: string;

  constructor() {
    super();
    this.name = "";
    this.size = 24;
    this.label = "";
  }

  override render(): TemplateResult | typeof nothing {
    if (!isIconName(this.name)) {
      return nothing;
    }
    const labelled = this.label !== "";
    return svg`<svg
      xmlns="http://www.w3.org/2000/svg"
      width=${this.size}
      height=${this.size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      stroke-width="2"
      stroke-linecap="round"
      stroke-linejoin="round"
      focusable="false"
      role=${labelled ? "img" : nothing}
      aria-label=${labelled ? this.label : nothing}
      aria-hidden=${labelled ? nothing : "true"}
    >${unsafeSVG(renderNodes(iconNodes[this.name]))}</svg>`;
  }
}

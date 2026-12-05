// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-icons/src/lit/nx-icon.ts
// Responsibility:   Implements nx-icon.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { css, LitElement, nothing } from "lit";
import { iconNodes } from "../generated/icon-nodes.ts";
import { isIconName } from "../names.ts";
import type { IconNode } from "../svg.ts";

const SVG_NAMESPACE = "http://www.w3.org/2000/svg";

function svgElement(tag: string, attributes: Readonly<Record<string, string>>): SVGElement {
  const element = document.createElementNS(SVG_NAMESPACE, tag);
  for (const [name, value] of Object.entries(attributes)) {
    element.setAttribute(name, value);
  }
  return element;
}

/**
 * Ikona jako węzły DOM zamiast szablonu `svg`: ten sam kod działa z Lit z Chromium
 * (`//resources/lit/v3_0/lit.rollup.js`), który nie eksportuje `svg` ani dyrektyw.
 */
function buildIcon(nodes: readonly IconNode[], size: number, label: string): SVGElement {
  const labelled = label !== "";
  const root = svgElement("svg", {
    width: String(size),
    height: String(size),
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    "stroke-width": "2",
    "stroke-linecap": "round",
    "stroke-linejoin": "round",
    focusable: "false",
    ...(labelled ? { role: "img", "aria-label": label } : { "aria-hidden": "true" }),
  });
  root.append(...nodes.map(([tag, attributes]) => svgElement(tag, attributes)));
  return root;
}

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

  override render(): SVGElement | typeof nothing {
    if (!isIconName(this.name)) {
      return nothing;
    }
    return buildIcon(iconNodes[this.name], this.size, this.label);
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

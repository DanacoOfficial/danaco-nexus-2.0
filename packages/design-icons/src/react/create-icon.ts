// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-icons/src/react/create-icon.ts
// Responsibility:   Implements create-icon.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { createElement, type ReactElement, type SVGProps } from "react";
import { iconNodes } from "../generated/icon-nodes.ts";
import type { IconName } from "../names.ts";
import { toCamelCaseAttribute, toPascalCase } from "../svg.ts";

export interface IconProps extends Omit<SVGProps<SVGSVGElement>, "ref"> {
  size?: number | string;
  title?: string;
}

export type IconComponent = {
  (props: IconProps): ReactElement;
  displayName: string;
};

function toReactAttributes(attributes: Readonly<Record<string, string>>): Record<string, string> {
  return Object.fromEntries(
    Object.entries(attributes).map(([name, value]) => [toCamelCaseAttribute(name), value]),
  );
}

export function renderIcon(name: IconName, { size = 24, title, ...rest }: IconProps): ReactElement {
  const children = iconNodes[name].map(([tag, attributes], index) =>
    createElement(tag, { key: index, ...toReactAttributes(attributes) }),
  );
  return createElement(
    "svg",
    {
      xmlns: "http://www.w3.org/2000/svg",
      width: size,
      height: size,
      viewBox: "0 0 24 24",
      fill: "none",
      stroke: "currentColor",
      strokeWidth: 2,
      strokeLinecap: "round",
      strokeLinejoin: "round",
      focusable: false,
      role: title === undefined ? undefined : "img",
      "aria-hidden": title === undefined ? true : undefined,
      ...rest,
    },
    title === undefined ? null : createElement("title", null, title),
    ...children,
  );
}

export function createIcon(name: IconName): IconComponent {
  const Icon: IconComponent = Object.assign((props: IconProps) => renderIcon(name, props), {
    displayName: `Icon${toPascalCase(name)}`,
  });
  return Icon;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

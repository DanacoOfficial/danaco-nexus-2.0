// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import type { ReactElement } from "react";
import { isIconName, type IconName } from "../names.ts";
import { renderIcon, type IconProps } from "./create-icon.ts";

export { iconNames, type IconName } from "../names.ts";
export type { IconComponent, IconProps } from "./create-icon.ts";
export * from "../generated/react-icons.ts";

export interface NamedIconProps extends Omit<IconProps, "name"> {
  name: IconName | (string & {});
}

export function Icon({ name, ...props }: NamedIconProps): ReactElement | null {
  return isIconName(name) ? renderIcon(name, props) : null;
}

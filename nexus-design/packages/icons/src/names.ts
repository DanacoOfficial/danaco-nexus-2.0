import { iconNodes } from "./generated/icon-nodes.ts";

export type IconName = keyof typeof iconNodes;

export const iconNames = Object.keys(iconNodes) as IconName[];

export function isIconName(value: string): value is IconName {
  return Object.hasOwn(iconNodes, value);
}

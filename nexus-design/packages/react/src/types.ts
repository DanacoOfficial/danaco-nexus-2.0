import type { ReactNode } from "react";

export type ControlSize = "sm" | "md" | "lg";
export type Tone = "neutral" | "accent" | "success" | "warning" | "danger" | "info" | "ai";
export type { Shortcut } from "@nexus/design-styles";
export type IconSlot = ReactNode;

export interface BaseProps {
  className?: string | undefined;
  "data-testid"?: string | undefined;
}

export { ariaKeyshortcuts, cx, shortcutLabel, tokenMs } from "@nexus/design-styles";

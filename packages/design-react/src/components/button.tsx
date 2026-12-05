// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/button.tsx
// Responsibility:   Implements button.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { forwardRef, type ButtonHTMLAttributes, type MouseEvent, type ReactNode } from "react";
import {
  ariaKeyshortcuts,
  cx,
  type BaseProps,
  type ControlSize,
  type IconSlot,
  type Shortcut,
} from "../types.ts";
import { Kbd } from "./kbd.tsx";
import { Spinner } from "./progress.tsx";
import { Tooltip } from "./tooltip.tsx";

export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger" | "ai";

type NativeButtonProps = Omit<
  ButtonHTMLAttributes<HTMLButtonElement>,
  "className" | "type" | "children"
>;

export interface ButtonProps extends BaseProps, NativeButtonProps {
  variant?: ButtonVariant;
  size?: ControlSize;
  iconStart?: IconSlot;
  iconEnd?: IconSlot;
  shortcut?: Shortcut;
  loading?: boolean;
  /** Etykieta w formie ciągłej podczas ładowania, na przykład „Zapisuję”. */
  loadingLabel?: string;
  disabled?: boolean;
  /** Powód wyłączenia; przycisk zostaje w kolejności tabulacji (aria-disabled) i dostaje dymek. */
  disabledReason?: string;
  fullWidth?: boolean;
  type?: "button" | "submit";
  children: ReactNode;
}

type ClickHandler = ((event: MouseEvent<HTMLButtonElement>) => void) | undefined;

/** Kliknięcie przycisku wyłączonego albo ładującego jest ignorowane, a nie tylko wyszarzone. */
function guardClick(inert: boolean, onClick: ClickHandler) {
  return (event: MouseEvent<HTMLButtonElement>) => {
    if (inert) {
      event.preventDefault();
      return;
    }
    onClick?.(event);
  };
}

const BUTTON_CLASSES = "nx-button nx-focusable nx-pressable nx-transition";

function keyshortcutsOf(shortcut: Shortcut | undefined): string | undefined {
  return shortcut ? ariaKeyshortcuts(shortcut) : undefined;
}

function stateAttributes(disabled: boolean, loading: boolean, softDisabled: boolean) {
  return {
    disabled: disabled && !softDisabled ? true : undefined,
    "aria-disabled": disabled || loading ? true : undefined,
    "aria-busy": loading ? true : undefined,
  };
}

function leadingContent(loading: boolean, iconStart: IconSlot | undefined): ReactNode {
  if (loading) return <Spinner />;
  return iconStart ? <span className="nx-button__icon">{iconStart}</span> : null;
}

function labelContent(
  loading: boolean,
  loadingLabel: string | undefined,
  children: ReactNode,
): ReactNode {
  return loading && loadingLabel ? loadingLabel : children;
}

function shortcutHint(shortcut: Shortcut | undefined, loading: boolean, variant: ButtonVariant) {
  if (!shortcut || loading) return null;
  const onAccent = variant !== "secondary" && variant !== "ghost";
  return <Kbd keys={shortcut} variant={onAccent ? "on-accent" : "default"} />;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  {
    variant = "secondary",
    size = "md",
    iconStart,
    iconEnd,
    shortcut,
    loading = false,
    loadingLabel,
    disabled = false,
    disabledReason,
    fullWidth,
    type = "button",
    className,
    children,
    onClick,
    ...rest
  },
  ref,
) {
  const button = (
    <button
      ref={ref}
      type={type}
      className={cx(BUTTON_CLASSES, className)}
      data-variant={variant}
      data-size={size}
      data-full-width={fullWidth ? "" : undefined}
      {...stateAttributes(disabled, loading, Boolean(disabledReason))}
      aria-keyshortcuts={keyshortcutsOf(shortcut)}
      onClick={guardClick(disabled || loading, onClick)}
      {...rest}
    >
      {leadingContent(loading, iconStart)}
      <span>{labelContent(loading, loadingLabel, children)}</span>
      {shortcutHint(shortcut, loading, variant)}
      {iconEnd ? <span className="nx-button__icon">{iconEnd}</span> : null}
    </button>
  );
  return disabledReason ? <Tooltip content={disabledReason}>{button}</Tooltip> : button;
});

export interface IconButtonProps extends Omit<
  ButtonProps,
  "children" | "iconStart" | "iconEnd" | "loadingLabel" | "fullWidth"
> {
  icon: IconSlot;
  /** Pole zawiera `aria-label` i treść dymka. */
  label: string;
  /** Pole włącza tryb przełącznika narzędzia. */
  pressed?: boolean;
  tooltipSide?: "top" | "right" | "bottom" | "left";
  /** Dymek pomijany, gdy nazwa jest widoczna obok. */
  hideTooltip?: boolean;
}

function iconButtonState(pressed: boolean | undefined, disabled: boolean, loading: boolean) {
  return {
    "data-pressed": pressed === undefined ? undefined : String(pressed),
    "aria-pressed": pressed,
    "aria-busy": loading ? true : undefined,
    "aria-disabled": disabled || loading ? true : undefined,
    disabled: disabled || undefined,
  };
}

export const IconButton = forwardRef<HTMLButtonElement, IconButtonProps>(function IconButton(
  {
    icon,
    label,
    pressed,
    tooltipSide = "top",
    hideTooltip,
    variant = "ghost",
    size = "md",
    shortcut,
    loading = false,
    disabled = false,
    disabledReason,
    className,
    onClick,
    ...rest
  },
  ref,
) {
  const button = (
    <button
      ref={ref}
      type="button"
      onClick={guardClick(disabled || loading, onClick)}
      className={cx(
        "nx-icon-button nx-focusable nx-pressable nx-transition nx-touch-target",
        className,
      )}
      data-variant={variant}
      data-size={size}
      aria-label={label}
      {...iconButtonState(pressed, disabled, loading)}
      aria-keyshortcuts={keyshortcutsOf(shortcut)}
      {...rest}
    >
      {loading ? <Spinner /> : <span className="nx-icon-button__icon">{icon}</span>}
    </button>
  );
  if (hideTooltip) return button;
  return (
    <Tooltip content={disabledReason ?? label} shortcut={shortcut} side={tooltipSide}>
      {button}
    </Tooltip>
  );
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl

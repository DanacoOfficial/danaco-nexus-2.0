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
  /** Etykieta w formie ciągłej podczas ładowania, np. „Zapisuję”. */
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
    fullWidth = false,
    type = "button",
    className,
    children,
    onClick,
    ...rest
  },
  ref,
) {
  const softDisabled = disabled && Boolean(disabledReason);
  const inert = disabled || loading;
  const button = (
    <button
      ref={ref}
      type={type}
      className={cx(BUTTON_CLASSES, className)}
      data-variant={variant}
      data-size={size}
      data-full-width={fullWidth ? "" : undefined}
      disabled={disabled && !softDisabled ? true : undefined}
      aria-disabled={inert ? true : undefined}
      aria-busy={loading ? true : undefined}
      aria-keyshortcuts={shortcut ? ariaKeyshortcuts(shortcut) : undefined}
      onClick={guardClick(inert, onClick)}
      {...rest}
    >
      {loading ? (
        <Spinner />
      ) : iconStart ? (
        <span className="nx-button__icon">{iconStart}</span>
      ) : null}
      <span>{loading && loadingLabel ? loadingLabel : children}</span>
      {shortcut && !loading ? (
        <Kbd
          keys={shortcut}
          variant={variant === "secondary" || variant === "ghost" ? "default" : "on-accent"}
        />
      ) : null}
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
  /** `aria-label` i treść dymka. */
  label: string;
  /** Tryb przełącznika narzędzia. */
  pressed?: boolean;
  tooltipSide?: "top" | "right" | "bottom" | "left";
  /** Dymek pomijany, gdy nazwa jest widoczna obok. */
  hideTooltip?: boolean;
}

export const IconButton = forwardRef<HTMLButtonElement, IconButtonProps>(function IconButton(
  {
    icon,
    label,
    pressed,
    tooltipSide = "top",
    hideTooltip = false,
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
      data-pressed={pressed === undefined ? undefined : String(pressed)}
      aria-label={label}
      aria-pressed={pressed}
      aria-busy={loading ? true : undefined}
      aria-disabled={disabled || loading ? true : undefined}
      disabled={disabled || undefined}
      aria-keyshortcuts={shortcut ? ariaKeyshortcuts(shortcut) : undefined}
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

import type { ReactNode } from "react";
import { IconStatusError } from "@nexus/design-icons/react";
import { cx, type BaseProps } from "../types.ts";

export interface FieldProps extends BaseProps {
  /** Identyfikator kontrolki, którą opisuje pole (`id` elementu w `children`). */
  id: string;
  label: string;
  /** Etykieta ukryta wzrokowo; kontrolka nadal ma nazwę dostępną. */
  hideLabel?: boolean | undefined;
  optional?: boolean | undefined;
  description?: string | undefined;
  error?: string | undefined;
  /** Dodatek po prawej w wierszu etykiety, np. licznik znaków. */
  labelAside?: ReactNode;
  /** `auto` zdejmuje domyślne rozciągnięcie na całą szerokość rodzica. */
  width?: "full" | "auto" | undefined;
  children: ReactNode;
}

/** Wartość `aria-describedby` dla kontrolki opisanej przez `Field`. */
export function describedBy(
  id: string,
  description?: string,
  error?: string,
  extra?: string,
): string | undefined {
  const parts = [
    description ? `${id}-description` : null,
    error ? `${id}-error` : null,
    extra ?? null,
  ];
  const joined = parts.filter(Boolean).join(" ");
  return joined || undefined;
}

/** Oprawa pola formularza: etykieta, znacznik „opcjonalne”, opis i komunikat błędu. */
export function Field({
  id,
  label,
  hideLabel = false,
  optional = false,
  description,
  error,
  labelAside,
  width = "full",
  className,
  children,
  ...rest
}: FieldProps) {
  return (
    <div className={cx("nx-field", className)} data-width={width} {...rest}>
      <div className={cx("nx-field__header", hideLabel && "nx-visually-hidden")}>
        <label className="nx-field__label" htmlFor={id}>
          {label}
        </label>
        {labelAside ?? (optional ? <span className="nx-field__optional">opcjonalne</span> : null)}
      </div>
      {children}
      {description ? (
        <p id={`${id}-description`} className="nx-field__description">
          {description}
        </p>
      ) : null}
      {error ? (
        <p id={`${id}-error`} className="nx-field__error">
          <IconStatusError size={14} />
          {error}
        </p>
      ) : null}
    </div>
  );
}
